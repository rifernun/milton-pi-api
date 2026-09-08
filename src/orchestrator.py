"""Orchestrator to run extract -> transform -> load and log progress.

This script is safe to run in `dry_run` mode: it will not write to the
database but will exercise extraction, mapping, cleaning and build the
upsert statements for inspection.
"""

import logging
import time
import json
import os
from datetime import datetime

from .extract_ms import fetch_ms_from_file, fetch_ms_all
from .extract_ans import download_csv_from_zip, stream_and_process
from .convert import map_records, load_config
from .mappings import get_mapping
from .transform_load import clean_dataframe, chunked_upsert
from sqlalchemy import create_engine


LOG_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'logs', 'pipeline.log'))


def setup_logging():
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    logging.basicConfig(level=logging.INFO,
                        format='[%(asctime)s] [%(levelname)s] %(message)s',
                        handlers=[logging.FileHandler(LOG_PATH, mode='a', encoding='utf-8'),
                                  logging.StreamHandler()])


def run_pipeline(dry_run: bool = True):
    start_time = datetime.utcnow()
    logging.info('Pipeline started')
    rows_inserted = 0
    status = 'SUCCESS'

    try:
        # Load config (optional) for endpoints
        try:
            cfg = load_config()
        except Exception:
            cfg = {}

        # --- Extraction ---
        records = []
        logging.info('Starting extraction')
        # Prefer configured sources from config_fontes.json
        ms_entry = None
        ans_entry = None
        try:
            fontes = cfg.get('projeto_integrador', {}).get('fontes_de_dados', [])
            for f in fontes:
                if f.get('id') == 'ms_dados_abertos':
                    ms_entry = f
                if f.get('id') == 'ans_pda':
                    ans_entry = f
        except Exception:
            ms_entry = ans_entry = None

        if ms_entry and ms_entry.get('tipo_conexao') == 'REST_API':
            base = ms_entry.get('url_base')
            pagination = ms_entry.get('pagination', {}) or {}
            page_param = pagination.get('page_param', 'page')
            page_size_param = pagination.get('page_size_param', 'limit')
            start_page = pagination.get('start_page', 1)
            page_size = pagination.get('page_size', 1000)
            pagination_style = pagination.get('style', 'page')
            offset_param = pagination.get('offset_param', 'offset')

            ms_datasets = ms_entry.get('datasets', [])
            records = []
            if ms_datasets:
                for ds in ms_datasets:
                    endpoint = ds.get('endpoint')
                    dataset_key = ds.get('dataset')
                    try:
                        logging.info('Fetching MS dataset %s from %s%s', dataset_key, base, endpoint)
                        ds_records = fetch_ms_all(base_url=base, path=endpoint, params=None,
                                                  page_param=page_param, page_size_param=page_size_param,
                                                  start_page=start_page, page_size=page_size,
                                                  pagination_style=pagination_style, offset_param=offset_param)
                        logging.info('MS dataset %s: %d records', dataset_key, len(ds_records))
                        # Process this dataset separately: map and load below
                        # We'll tag records with dataset_key for downstream selection
                        for r in ds_records:
                            if isinstance(r, dict):
                                r['_dataset'] = dataset_key
                        records.extend(ds_records)
                    except Exception as e:
                        logging.exception('Failed to fetch MS dataset %s: %s', dataset_key, e)
            else:
                logging.info('No MS datasets configured; using local sample')
                records = fetch_ms_from_file()
        else:
            logging.info('No MS REST config found; using local sample')
            records = fetch_ms_from_file()

        # Optionally fetch ANS CSVs if configured and process per dataset
        # prepare engine early so streaming callbacks can use it
        # Prefer explicit DATABASE_URL env var, else build from POSTGRES_* env vars
        db_url = os.environ.get('DATABASE_URL')
        if not db_url:
            user = os.environ.get('POSTGRES_USER') or os.environ.get('POSTGRES_USER', 'postgres')
            pwd = os.environ.get('POSTGRES_PASSWORD')
            db = os.environ.get('POSTGRES_DB') or os.environ.get('POSTGRES_DB', 'postgres')
            host = os.environ.get('POSTGRES_HOST', 'localhost')
            port = os.environ.get('POSTGRES_PORT', '5432')
            if user and pwd and db:
                db_url = f'postgresql+psycopg2://{user}:{pwd}@{host}:{port}/{db}'
        if db_url:
            try:
                engine = create_engine(db_url)
                logging.info('Using database engine %s', db_url)
            except Exception:
                logging.exception('Failed to create DB engine from %s, falling back to sqlite in-memory', db_url)
                engine = create_engine('sqlite:///:memory:')
        else:
            engine = create_engine('sqlite:///:memory:')

        # If running for real (not dry_run), perform a small write test and ensure capability
        if not dry_run:
            try:
                from .transform_load import ensure_unique_constraint
                def run_db_write_test():
                    import pandas as pd
                    test_table = 'pipetest'
                    test_df = pd.DataFrame([{'id': 1, 'val': 'a'}, {'id': 2, 'val': 'b'}])
                    # create table with PK for sqlite, or create empty table and add unique constraint on Postgres
                    try:
                        if engine.dialect.name.lower().startswith('sqlite'):
                            with engine.begin() as conn:
                                conn.execute(text(f'CREATE TABLE IF NOT EXISTS "{test_table}" (id INTEGER PRIMARY KEY, val TEXT)'))
                        else:
                            test_df.head(0).to_sql(test_table, engine, index=False)
                            try:
                                ensure_unique_constraint(engine, test_table, ['id'])
                            except Exception:
                                logging.exception('Failed to ensure unique constraint on test table')
                    except Exception:
                        logging.exception('Failed to create test table')
                    # insert rows
                    try:
                        from .transform_load import chunked_upsert
                        chunked_upsert(engine, test_df, test_table, pk_columns=['id'], chunk_size=1000, dry_run=False)
                    finally:
                        try:
                            with engine.begin() as conn:
                                conn.execute(text(f'DROP TABLE IF EXISTS "{test_table}"'))
                        except Exception:
                            pass

                run_db_write_test()
                logging.info('DB write test completed')
            except Exception:
                logging.exception('DB write test failed')

        if ans_entry and ans_entry.get('formato_esperado', '').upper().startswith('CSV'):
            try:
                ans_url = ans_entry.get('url_base')
                datasets = ans_entry.get('datasets', [])
                logging.info('Attempting to discover ANS datasets under %s', ans_url)
                if datasets:
                        from .extract_ans import stream_and_process
                        for ds in datasets:
                            path = ds.get('path')
                            dataset_key = ds.get('dataset')
                            try:
                                def _process_chunk(rows):
                                    # rows: list[dict]
                                    if not rows:
                                        return
                                    for r in rows:
                                        if isinstance(r, dict):
                                            r['_dataset'] = dataset_key
                                    # map, clean and upsert per chunk to avoid memory build-up
                                    mapping = get_mapping('ANS', dataset_key) or {}
                                    mapped_rows = [map_records([r], mapping)[0] for r in rows]
                                    import pandas as pd
                                    df_chunk = pd.DataFrame(mapped_rows)
                                    date_cols = [v for v in mapping.values() if 'date' in v or 'data' in v or 'vigencia' in v]
                                    int_cols = [v for v in mapping.values() if 'quantidade' in v or 'qt_' in v or 'id' in v or 'valor' in v]
                                    df_clean_chunk = clean_dataframe(df_chunk, mapping=None, date_columns=date_cols, int_columns=int_cols, fill_values={}, pk_columns=None)
                                    if df_clean_chunk is None or df_clean_chunk.shape[1] == 0:
                                        logging.warning('Chunk for dataset %s produced no columns; skipping chunk', dataset_key)
                                        return
                                    try:
                                        # create table if not exists for reflection in dry-run
                                        df_clean_chunk.head(0).to_sql(dataset_key, engine, index=False)
                                    except Exception:
                                        pass
                                    results = chunked_upsert(engine, df_clean_chunk, dataset_key, pk_columns=[c for c in df_clean_chunk.columns if 'id' in c][:2], chunk_size=1000, dry_run=dry_run)
                                    for r in results:
                                        nonlocal_total_rows[0] += r.get('rows', 0)

                                # keep a mutable counter to accumulate rows from callback
                                nonlocal_total_rows = [0]
                                stream_and_process(ans_url, path, process_chunk=_process_chunk, chunk_size=1000)
                                logging.info('ANS dataset %s: streamed chunks processed, rows=%d', dataset_key, nonlocal_total_rows[0])
                                # no need to add to records list; counts are tracked
                                total_rows += nonlocal_total_rows[0]
                            except Exception as e:
                                logging.exception('Failed to fetch ANS dataset %s at %s: %s', dataset_key, path, e)
            except Exception:
                logging.exception('ANS extraction failed or not applicable')

        # --- Mapping + per-dataset processing ---
        logging.info('Applying mapping and loading per dataset')
        mapped = []
        import pandas as pd
        # Use the previously-created in-memory engine for dry-run table creation and statement rendering

        # Group records by their tagged dataset if present
        by_dataset = {}
        for r in records:
            if isinstance(r, dict) and '_dataset' in r:
                k = r.pop('_dataset')
            else:
                # fallback heuristics
                if 'CNPJ' in r:
                    k = 'operadora'
                elif 'idMunicipio' in r or 'co_municipio_ibge' in r:
                    k = 'serie_temporal_mensal'
                else:
                    k = 'perfil_saude_publica'
            by_dataset.setdefault(k, []).append(r)

        # Process each dataset independently: map, clean, and upsert (dry-run)
        total_rows = 0
        for dataset_key, recs in by_dataset.items():
            mapping = get_mapping('ANS', dataset_key) or get_mapping('MS', dataset_key) or {}
            if not recs:
                continue
            logging.info('Processing dataset %s (%d rows)', dataset_key, len(recs))
            mapped_rows = [map_records([r], mapping)[0] for r in recs]
            df_ds = pd.DataFrame(mapped_rows)
            # Basic cleaning heuristic: try to detect date/int columns from mapping values
            date_cols = [v for v in mapping.values() if 'date' in v or 'data' in v or 'vigencia' in v]
            int_cols = [v for v in mapping.values() if 'quantidade' in v or 'qt_' in v or 'id' in v or 'valor' in v]
            df_clean = clean_dataframe(df_ds, mapping=None, date_columns=date_cols, int_columns=int_cols, fill_values={}, pk_columns=None)

            # Skip datasets that result in no columns (mapping missing or malformed file)
            if df_clean is None or df_clean.shape[1] == 0:
                logging.warning('Dataset %s produced no columns after mapping/cleaning; skipping', dataset_key)
                continue

            table_name = dataset_key
            # ensure table exists for reflection during dry-run
            try:
                df_clean.head(0).to_sql(table_name, engine, index=False)
            except Exception:
                logging.exception('Failed to create table for dataset %s; skipping upsert', dataset_key)
                continue

            results = chunked_upsert(engine, df_clean, table_name, pk_columns=[c for c in df_clean.columns if 'id' in c][:2], chunk_size=1000, dry_run=dry_run)
            for r in results:
                total_rows += r.get('rows', 0)

        rows_inserted = total_rows

        # --- Transform / Clean ---
        import pandas as pd
        df = pd.DataFrame(mapped)
        df_clean = clean_dataframe(df,
                      mapping=None,
                      date_columns=['date'],
                      int_columns=['new_cases', 'new_deaths'],
                      fill_values={'new_cases': 0, 'new_deaths': 0},
                      pk_columns=['municipio_id', 'date'])

        # --- Load (dry-run upsert) ---
        logging.info('Preparing upsert (dry_run=%s)', dry_run)
        # Use the existing in-memory engine created earlier

        # If cleaning produced no columns, skip final staging upsert
        if df_clean is None or df_clean.shape[1] == 0:
            logging.warning('Final staging DataFrame has no columns; skipping staging upsert')
        else:
            try:
                df_clean.head(0).to_sql('staging_table', engine, index=False)
            except Exception:
                logging.exception('Failed to create staging_table; skipping final upsert')
                raise

            results = chunked_upsert(engine, df_clean, 'staging_table', pk_columns=['municipio_id', 'date'], chunk_size=1000, dry_run=dry_run)
            for r in results:
                rows_inserted += r.get('rows', 0)

    except Exception as exc:
        logging.exception('Pipeline failed: %s', exc)
        status = 'ERROR'

    end_time = datetime.utcnow()
    duration = (end_time - start_time).total_seconds()
    # Write summary record
    summary = {
        'start_time': start_time.isoformat() + 'Z',
        'end_time': end_time.isoformat() + 'Z',
        'duration_seconds': duration,
        'rows_processed': rows_inserted,
        'status': status,
    }
    logging.info('Pipeline finished: %s', json.dumps(summary))
    return summary


def main():
    setup_logging()
    try:
        summary = run_pipeline(dry_run=False)
        print('Summary:', summary)
    except Exception as e:
        logging.exception('Uncaught error in orchestrator: %s', e)


if __name__ == '__main__':
    main()

"""Limited smoke-test orchestrator: fetch small samples from configured sources.

This runner intentionally limits work: MS -> first page only; ANS -> first configured path and first 50 rows.
It runs in dry-run mode and prints concise summaries.
"""

import logging
import os
import json
from .convert import load_config
from .extract_ms import fetch_ms_all, fetch_ms_from_file
from .extract_ans import discover_and_read_csvs
from .mappings import get_mapping
from .convert import map_records
from .transform_load import clean_dataframe, chunked_upsert
from sqlalchemy import create_engine


def run_limited_test():
    cfg = load_config()
    fontes = cfg.get('projeto_integrador', {}).get('fontes_de_dados', [])
    ms_entry = next((f for f in fontes if f.get('id') == 'ms_dados_abertos'), None)
    ans_entry = next((f for f in fontes if f.get('id') == 'ans_pda'), None)

    all_records = []

    # MS: first dataset only, first page only
    if ms_entry:
        base = ms_entry.get('url_base')
        ds = (ms_entry.get('datasets') or [])[:1]
        if ds:
            endpoint = ds[0].get('endpoint')
            try:
                recs = fetch_ms_all(base_url=base, path=endpoint, start_page=1, page_size=10, max_pages=1)
                for r in recs:
                    if isinstance(r, dict):
                        r['_dataset'] = ds[0].get('dataset')
                all_records.extend(recs)
            except Exception:
                # fallback local sample
                recs = fetch_ms_from_file()
                for r in recs:
                    r['_dataset'] = 'perfil_saude_publica'
                all_records.extend(recs)

    # ANS: first path only, slice to 50 rows
    if ans_entry:
        base = ans_entry.get('url_base')
        datasets = ans_entry.get('datasets') or []
        if datasets:
            p = datasets[0].get('path')
            dataset_key = datasets[0].get('dataset')
            try:
                recs = discover_and_read_csvs(base, [p])
                recs = recs[:50]
                for r in recs:
                    if isinstance(r, dict):
                        r['_dataset'] = dataset_key
                all_records.extend(recs)
            except Exception:
                pass

    # Process per-dataset as in orchestrator
    by_dataset = {}
    for r in all_records:
        k = r.pop('_dataset', 'unknown') if isinstance(r, dict) else 'unknown'
        by_dataset.setdefault(k, []).append(r)

    engine = create_engine('sqlite:///:memory:')
    for dataset_key, recs in by_dataset.items():
        mapping = get_mapping('ANS', dataset_key) or get_mapping('MS', dataset_key) or {}
        mapped_rows = [map_records([r], mapping)[0] for r in recs]
        import pandas as pd
        df = pd.DataFrame(mapped_rows)
        df_clean = clean_dataframe(df, mapping=None, date_columns=[c for c in df.columns if 'date' in c], int_columns=[c for c in df.columns if 'quantidade' in c or 'qt_' in c], fill_values={}, pk_columns=None)
        table_name = dataset_key
        df_clean.head(0).to_sql(table_name, engine, index=False)
        results = chunked_upsert(engine, df_clean, table_name, pk_columns=[c for c in df_clean.columns if 'id' in c][:2], chunk_size=500, dry_run=True)
        print({'dataset': dataset_key, 'rows': len(recs), 'upsert_chunks': len(results)})


if __name__ == '__main__':
    run_limited_test()

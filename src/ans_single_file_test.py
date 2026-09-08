"""Test runner: for each ANS dataset path configured, download first file and process first N rows.

Reads only a small sample (nrows) to avoid heavy downloads; runs mapping, cleaning
and dry-run upsert per dataset.
"""

import os
import re
import io
import requests
import zipfile
from sqlalchemy import create_engine

from .convert import load_config
from .mappings import get_mapping
from .convert import map_records
from .transform_load import clean_dataframe, chunked_upsert


def fetch_first_file_sample(base_url: str, path: str, nrows: int = 100, timeout: float = 30):
    session = requests.Session()
    url = base_url.rstrip('/') + '/' + path.lstrip('/')
    resp = session.get(url, timeout=timeout)
    resp.raise_for_status()
    text = resp.text
    links = re.findall(r'href=["\']([^"\']+)["\']', text, flags=re.IGNORECASE)
    candidates = [l for l in links if l.lower().endswith('.zip') or l.lower().endswith('.csv')]
    if not candidates:
        # If the URL itself points to a file, try it
        if url.lower().endswith('.zip') or url.lower().endswith('.csv'):
            file_url = url
        else:
            return []
    else:
        candidate = candidates[0]
        file_url = candidate if candidate.startswith('http') else url.rstrip('/') + '/' + candidate.lstrip('/')

    # Download and read only nrows with robust encoding/delimiter detection
    r = session.get(file_url, timeout=timeout)
    r.raise_for_status()

    def try_read_bytes(bcontent, nrows=nrows):
        import pandas as pd
        encodings = ['utf-8', 'latin1', 'cp1252']
        seps = [',', ';', '\t', '|']
        # Try common encodings + separators
        for enc in encodings:
            for sep in seps:
                try:
                    txt = bcontent.decode(enc, errors='replace')
                    df = pd.read_csv(io.StringIO(txt), dtype=str, nrows=nrows, sep=sep, engine='python')
                    # consider success if we read at least one column
                    if df.shape[1] >= 1 and df.shape[0] > 0:
                        return df.to_dict(orient='records')
                except Exception:
                    continue
            # Try pandas auto-detect (sep=None) with python engine
            try:
                txt = bcontent.decode(enc, errors='replace')
                df = pd.read_csv(io.StringIO(txt), dtype=str, nrows=nrows, sep=None, engine='python')
                if df.shape[1] >= 1 and df.shape[0] > 0:
                    return df.to_dict(orient='records')
            except Exception:
                continue
        return []

    if file_url.lower().endswith('.zip'):
        content = io.BytesIO(r.content)
        with zipfile.ZipFile(content) as z:
            # find first csv
            csvs = [n for n in z.namelist() if n.lower().endswith('.csv')]
            if not csvs:
                return []
            name = csvs[0]
            with z.open(name) as fh:
                b = fh.read()
                return try_read_bytes(b)
    else:
        return try_read_bytes(r.content)


def run():
    cfg = load_config()
    fontes = cfg.get('projeto_integrador', {}).get('fontes_de_dados', [])
    ans_entry = next((f for f in fontes if f.get('id') == 'ans_pda'), None)
    if not ans_entry:
        print('No ANS config found in config_fontes.json')
        return

    base = ans_entry.get('url_base')
    datasets = ans_entry.get('datasets', [])
    engine = create_engine('sqlite:///:memory:')

    for ds in datasets:
        path = ds.get('path')
        dataset_key = ds.get('dataset')
        print(f'Processing ANS dataset {dataset_key} path {path}')
        try:
            recs = fetch_first_file_sample(base, path, nrows=100)
            print(f'  fetched sample rows: {len(recs)}')
            if not recs:
                continue
            mapping = get_mapping('ANS', dataset_key) or {}
            mapped_rows = [map_records([r], mapping)[0] for r in recs]
            import pandas as pd
            df = pd.DataFrame(mapped_rows)
            date_cols = [v for v in mapping.values() if 'date' in v or 'data' in v or 'vigencia' in v]
            int_cols = [v for v in mapping.values() if 'quantidade' in v or 'qt_' in v or 'id' in v or 'valor' in v]
            df_clean = clean_dataframe(df, mapping=None, date_columns=date_cols, int_columns=int_cols, fill_values={}, pk_columns=None)
            # Skip datasets that result in no columns
            if df_clean is None or df_clean.shape[1] == 0:
                print(f'  skipping {dataset_key}: no columns after mapping/cleaning')
                continue
            table = dataset_key
            try:
                df_clean.head(0).to_sql(table, engine, index=False)
            except Exception as e:
                print(f'  error creating table {table}:', e)
                # if table already exists, continue to upsert attempt
            try:
                results = chunked_upsert(engine, df_clean, table, pk_columns=[c for c in df_clean.columns if 'id' in c][:2], chunk_size=500, dry_run=True)
                print(f'  dry-run chunks: {len(results)}, total_rows: {sum(r.get("rows",0) for r in results)}')
            except Exception as e:
                print('  error during chunked_upsert:', e)
        except Exception as e:
            print('  error:', e)


if __name__ == '__main__':
    run()

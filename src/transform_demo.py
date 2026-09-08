"""Demo runner for transformation and dry-run load.

This script performs cleaning on the mapped sample and prints the
generated upsert statements for inspection (no DB required).
"""

import json
import pandas as pd
from .extract_ms import fetch_ms_from_file
from .convert import map_records
from .mappings import dict_ms_to_db
from .transform_load import clean_dataframe, chunked_upsert
from sqlalchemy import create_engine


def demo_transform_dryrun():
    sample = fetch_ms_from_file()
    mapped = map_records(sample, dict_ms_to_db)
    df = pd.DataFrame(mapped)

    # Basic cleaning: parse date, ints
    df_clean = clean_dataframe(df,
                              mapping=None,
                              date_columns=['date'],
                              int_columns=['new_cases', 'new_deaths'],
                              fill_values={'new_cases': 0, 'new_deaths': 0},
                              pk_columns=['municipio_id', 'date'])

    # Create an in-memory SQLite engine only for schema reflection demo
    engine = create_engine('sqlite:///:memory:')

    # Create a temporary table matching df_clean columns (SQLite) so reflection works
    df_clean.head(0).to_sql('demo_table', engine, index=False)

    # Dry-run upsert: using pk columns that exist
    results = chunked_upsert(engine, df_clean, 'demo_table', pk_columns=['municipio_id', 'date'], chunk_size=1000, dry_run=True)
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    demo_transform_dryrun()

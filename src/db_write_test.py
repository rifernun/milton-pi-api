"""Small focused DB write test for ensuring unique constraints and upsert."""
from sqlalchemy import create_engine, text
import pandas as pd
import os

from .transform_load import ensure_unique_constraint, chunked_upsert


def get_engine():
    # Prefer POSTGRES env if present, otherwise use sqlite file
    db_url = os.environ.get('DATABASE_URL')
    if db_url:
        return create_engine(db_url)
    return create_engine('sqlite:///test_pipeline.db')


def run_test():
    engine = get_engine()
    test_table = 'pipetest'
    df = pd.DataFrame([{'id': 1, 'val': 'a'}, {'id': 2, 'val': 'b'}])
    # create table (empty) for pandas
    df.head(0).to_sql(test_table, engine, index=False, if_exists='replace')
    # ensure unique constraint/index on id
    ensure_unique_constraint(engine, test_table, ['id'])
    # upsert
    chunked_upsert(engine, df, test_table, pk_columns=['id'], chunk_size=1000, dry_run=False)
    print('DB write test completed')


if __name__ == '__main__':
    run_test()

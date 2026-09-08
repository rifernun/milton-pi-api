"""Transformation and load helpers for Phase 4.

Provides cleaning utilities and a PostgreSQL upsert (batch) implementation.
The upsert function supports a `dry_run` mode that builds the statements
but does not execute them (useful for local tests without a DB).
"""

from typing import Dict, List, Optional
import pandas as pd
import numpy as np
from sqlalchemy import create_engine, MetaData, Table
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy import inspect, text
import math


def clean_dataframe(df: pd.DataFrame,
                    mapping: Optional[Dict[str, str]] = None,
                    date_columns: Optional[List[str]] = None,
                    int_columns: Optional[List[str]] = None,
                    fill_values: Optional[Dict[str, object]] = None,
                    pk_columns: Optional[List[str]] = None) -> pd.DataFrame:
    """Apply mapping, normalize types, handle nulls, and drop duplicates.

    - `mapping`: rename mapping dict (source -> dest)
    - `date_columns`: list of columns to coerce to datetime
    - `int_columns`: list of columns to coerce to integers
    - `fill_values`: dict of column -> fill value for NaNs
    - `pk_columns`: if provided, drop_duplicates(subset=pk_columns)
    """
    df = df.copy()
    if mapping:
        df = df.rename(columns=mapping)

    # Strip strings and convert empty strings to NaN
    for col in df.select_dtypes(include=['object']).columns:
        df[col] = df[col].astype(str).str.strip()
        df.loc[df[col] == '' , col] = pd.NA

    if date_columns:
        for col in date_columns:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors='coerce')

    if int_columns:
        for col in int_columns:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce').astype('Int64')

    if fill_values:
        df = df.fillna(value=fill_values)

    if pk_columns:
        existing = [c for c in pk_columns if c in df.columns]
        if existing:
            df = df.drop_duplicates(subset=existing)

    return df


def chunked_upsert(engine, df: pd.DataFrame, table_name: str, pk_columns: List[str],
                    chunk_size: int = 1000, dry_run: bool = True):
    """Perform upsert (insert ... on conflict do update) in chunks.

    - `engine`: SQLAlchemy Engine
    - `df`: DataFrame with columns matching DB table
    - `table_name`: target table
    - `pk_columns`: list of columns forming the conflict target
    - `dry_run`: if True, statements are built and printed but not executed
    """
    # ensure unique constraint exists for ON CONFLICT targets (only for Postgres)
    try:
        ensure_unique_constraint(engine, table_name, pk_columns)
    except Exception:
        # best-effort: ignore errors creating constraints
        pass

    metadata = MetaData()
    metadata.reflect(bind=engine, only=[table_name])
    if table_name not in metadata.tables:
        raise RuntimeError(f"Table {table_name} not found in DB schema")

    table = metadata.tables[table_name]

    total = len(df)
    chunks = math.ceil(total / chunk_size) if total else 0
    results = []

    for i in range(chunks):
        start = i * chunk_size
        end = start + chunk_size
        chunk_df = df.iloc[start:end]
        records = chunk_df.replace({pd.NA: None}).to_dict(orient='records')

        stmt = pg_insert(table).values(records)
        update_cols = {c.name: getattr(stmt.excluded, c.name) for c in table.columns if c.name not in pk_columns}
        stmt = stmt.on_conflict_do_update(index_elements=pk_columns, set_=update_cols)

        if dry_run:
            # Avoid compiling/printing the full SQL for very large batches —
            # compiling can be slow and produce enormous output. Instead
            # return a concise summary for inspection.
            summary = f"DRYRUN upsert to {table.name} chunk {i+1}/{chunks} rows={len(records)}"
            print(summary)
            results.append({'chunk': i+1, 'rows': len(records), 'stmt_summary': summary})
        else:
            with engine.begin() as conn:
                conn.execute(stmt)
            results.append({'chunk': i+1, 'rows': len(records), 'stmt': None})

    return results


def ensure_unique_constraint(engine, table_name: str, pk_columns: List[str]):
    """Ensure a UNIQUE constraint exists on `table_name` for `pk_columns`.

    This only applies to Postgres (no-op for SQLite). The function inspects
    existing constraints and creates a UNIQUE constraint when missing.
    """
    dialect = engine.dialect.name.lower()
    inspector = inspect(engine)

    # check primary key first (if table exists)
    if table_name in inspector.get_table_names():
        pk = inspector.get_pk_constraint(table_name)
        pk_cols = set(pk.get('constrained_columns', []) if pk else [])
        if set(pk_columns) == pk_cols and pk_cols:
            return

        # check unique constraints / indexes
        if dialect.startswith('postgres'):
            uniques = inspector.get_unique_constraints(table_name)
            for u in uniques:
                cols = set(u.get('column_names', []))
                if cols == set(pk_columns):
                    return
            # create unique constraint on Postgres
            constraint_name = f'unq_{table_name}_' + '_'.join(pk_columns)
            cols_sql = ', '.join([f'"{c}"' for c in pk_columns])
            sql = f'ALTER TABLE "{table_name}" ADD CONSTRAINT "{constraint_name}" UNIQUE ({cols_sql})'
            with engine.begin() as conn:
                conn.execute(text(sql))
            return

        if dialect.startswith('sqlite'):
            # check existing indexes
            indexes = inspector.get_indexes(table_name)
            for idx in indexes:
                if idx.get('unique'):
                    cols = set(idx.get('column_names', []))
                    if cols == set(pk_columns):
                        return
            # create unique index for sqlite
            index_name = f'unq_{table_name}_' + '_'.join(pk_columns)
            cols_sql = ', '.join([f'"{c}"' for c in pk_columns])
            sql = f'CREATE UNIQUE INDEX IF NOT EXISTS "{index_name}" ON "{table_name}" ({cols_sql})'
            with engine.begin() as conn:
                conn.execute(text(sql))
            return

    # If table does not exist, nothing to do here — caller should create table first.
    return

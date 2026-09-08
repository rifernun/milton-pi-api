"""Simple conversion utility that applies field mappings to source records.

This module intentionally keeps execution logic separate from mapping
configuration. It reads `config_fontes.json` when needed but does not
embed mappings inside the logic.
"""

import json
import os
from typing import Any, Dict

from .mappings import get_mapping


def load_config(path: str = os.path.join(os.path.dirname(__file__), '..', 'config_fontes.json')) -> Dict[str, Any]:
    """Load `config_fontes.json` from workspace root by default."""
    path = os.path.abspath(path)
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def _deep_get(obj: Dict[str, Any], key: str):
    """Support simple dot-notation lookup (e.g. 'a.b.c')."""
    if key is None:
        return None
    parts = key.split('.')
    cur = obj
    for p in parts:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(p)
        if cur is None:
            return None
    return cur


def map_record(record: Dict[str, Any], mapping: Dict[str, str]) -> Dict[str, Any]:
    """Map a single record using a mapping dict (source_key -> dest_key).

    Values are copied as-is. This keeps mapping simple; transformation
    functions can be added later if needed.
    """
    out = {}
    for src_key, dest_key in mapping.items():
        out[dest_key] = _deep_get(record, src_key)
    return out


def map_records(records, mapping):
    return [map_record(r, mapping) for r in records]


if __name__ == '__main__':
    # Demo: map the sample file in samples/ms_mock.json using the MS mapping.
    sample_path = os.path.join(os.path.dirname(__file__), '..', 'samples', 'ms_mock.json')
    sample_path = os.path.abspath(sample_path)
    with open(sample_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    # Attempt to use MS mapping for a sensible dataset if present
    mapping = get_mapping('MS', 'serie_temporal_mensal')
    mapped = map_records(data if isinstance(data, list) else [data], mapping)
    print(json.dumps(mapped, ensure_ascii=False, indent=2))

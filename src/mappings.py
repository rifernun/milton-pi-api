"""Field mapping dictionaries (source -> destination column name).

This module implements simple Python dictionaries to map source API/CSV
fields to the target database column names. Keep these lightweight so the
pipeline logic can import them and remain decoupled from configuration.

Follow the project's Phase 2 instructions: mappings are native Python
dictionaries and separate from execution logic.
"""

import json
import os
from typing import Dict, Any


# Load De-Para dictionary from docs/Dicionarios_DePara_ETL.json if present
_DICT_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'docs', 'Dicionarios_DePara_ETL.json'))

_dicts: Dict[str, Any] = {}
if os.path.exists(_DICT_PATH):
    try:
        with open(_DICT_PATH, 'r', encoding='utf-8') as f:
            _dicts = json.load(f)
    except Exception:
        _dicts = {}


def get_mapping(source: str, dataset: str) -> Dict[str, str]:
    """Return mapping dict for a given source (e.g., 'ANS' or 'MS') and dataset key.

    If the mapping file is missing or the key not found, returns an empty dict.
    """
    try:
        return _dicts.get(source, {}).get(dataset, {}) or {}
    except Exception:
        return {}


__all__ = ["get_mapping"]

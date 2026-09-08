"""Small demo runner for extraction + mapping using local samples."""

import os
import json
from .extract_ms import fetch_ms_from_file
from .convert import map_records
from .mappings import dict_ms_to_db


def demo_ms_mapping():
    sample = fetch_ms_from_file()
    mapped = map_records(sample, dict_ms_to_db)
    print(json.dumps(mapped, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    demo_ms_mapping()

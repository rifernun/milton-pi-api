"""Module to extract data from Ministério da Saúde APIs with pagination.

Provides `fetch_ms_all()` which iterates pages until no more data.
Includes a `fetch_ms_from_file()` helper for local demo/testing using
the `samples/ms_mock.json` file.
"""

from typing import Any, Dict, List, Optional
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import time
import os
import json


def _create_session(retries: int = 3, backoff_factor: float = 0.5, status_forcelist=(429, 500, 502, 503, 504)):
    session = requests.Session()
    retry = Retry(total=retries, read=retries, connect=retries, backoff_factor=backoff_factor,
                  status_forcelist=status_forcelist, allowed_methods=frozenset(['GET', 'POST']))
    adapter = HTTPAdapter(max_retries=retry)
    session.mount('https://', adapter)
    session.mount('http://', adapter)
    return session


def fetch_ms_all(base_url: str, path: str = '', params: Optional[Dict[str, Any]] = None,
                 page_param: str = 'page', page_size_param: str = 'limit', start_page: int = 1,
                 page_size: int = 1000, timeout: float = 10.0, max_pages: int = 1000,
                 pagination_style: str = 'page', offset_param: str = 'offset') -> List[Dict[str, Any]]:
    """Fetch all pages from an MS-like API endpoint.

    This function is intentionally generic: it supports numeric page-based
    pagination and common JSON shapes. It will stop when an empty page is
    returned or when `max_pages` is reached.
    """
    session = _create_session()
    params = dict(params or {})
    page = start_page
    all_items = []

    url = base_url.rstrip('/') + ('/' + path.lstrip('/') if path else '')

    for _ in range(max_pages):
        if pagination_style == 'offset':
            offset = (page - 1) * page_size
            params.update({offset_param: offset, page_size_param: page_size})
        else:
            params.update({page_param: page, page_size_param: page_size})

        resp = session.get(url, params=params, timeout=timeout)
        resp.raise_for_status()
        payload = resp.json()

        # Try several common payload shapes
        if isinstance(payload, list):
            items = payload
        elif isinstance(payload, dict):
            if 'results' in payload and isinstance(payload['results'], list):
                items = payload['results']
            elif 'data' in payload and isinstance(payload['data'], list):
                items = payload['data']
            elif 'items' in payload and isinstance(payload['items'], list):
                items = payload['items']
            else:
                # If response is a single object, return it once and stop
                items = [payload]
        else:
            items = []

        if not items:
            break

        all_items.extend(items)
        if isinstance(payload, list) and len(items) < page_size:
            break
        page += 1
    return all_items


def fetch_ms_from_file(file_path: Optional[str] = None):
    """Demo helper: load a local JSON file as if it were an API response."""
    if not file_path:
        file_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'samples', 'ms_mock.json'))
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data if isinstance(data, list) else [data]


if __name__ == '__main__':
    # Quick demo when run directly: read local sample
    records = fetch_ms_from_file()
    print(f"Loaded {len(records)} records from local sample")

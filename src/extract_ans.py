"""Module to download ANS PDA files (ZIP/CSV) and read them into pandas.

Implements `download_csv_from_zip()` which streams the ZIP from a URL and
loads the first CSV found into a `pandas.DataFrame` without forcing a
full-disk extraction.
"""

from typing import Optional, Callable
import requests
import io
import zipfile
import tempfile
import shutil
import os
from pathlib import Path


def _create_session(retries: int = 3, backoff_factor: float = 0.5, status_forcelist=(429, 500, 502, 503, 504)):
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry
    session = requests.Session()
    retry = Retry(total=retries, read=retries, connect=retries, backoff_factor=backoff_factor,
                  status_forcelist=status_forcelist, allowed_methods=frozenset(['GET']))
    adapter = HTTPAdapter(max_retries=retry)
    session.mount('https://', adapter)
    session.mount('http://', adapter)
    return session


def download_csv_from_zip(url: str, timeout: float = 60.0, session: Optional[requests.Session] = None):
    """Download a ZIP from `url`, find the first CSV inside, return pandas.DataFrame."""
    if session is None:
        session = _create_session()

    resp = session.get(url, stream=True, timeout=timeout)
    resp.raise_for_status()

    content = io.BytesIO(resp.content)
    with zipfile.ZipFile(content) as z:
        # Find first csv-like file
        candidates = [n for n in z.namelist() if n.lower().endswith('.csv')]
        if not candidates:
            raise RuntimeError('No CSV file found inside ZIP archive')
        csv_name = candidates[0]
        with z.open(csv_name) as csvfile:
            import pandas as pd
            df = pd.read_csv(csvfile, dtype=str)
            return df


def stream_download_to_tempfile(url: str, session: Optional[requests.Session] = None, timeout: float = 60.0) -> str:
    """Stream-download a URL to a temporary file and return the file path."""
    if session is None:
        session = _create_session()
    resp = session.get(url, stream=True, timeout=timeout)
    resp.raise_for_status()
    tf = tempfile.NamedTemporaryFile(delete=False)
    try:
        for chunk in resp.iter_content(chunk_size=1024 * 64):
            if chunk:
                tf.write(chunk)
        tf.flush()
        tf.close()
        return tf.name
    except Exception:
        try:
            tf.close()
        except Exception:
            pass
        if os.path.exists(tf.name):
            os.remove(tf.name)
        raise


def _detect_encoding_sep_from_file(path: str, nbytes: int = 65536):
    """Sample start of file to heuristically detect encoding and separator."""
    encodings = ['utf-8', 'latin1', 'cp1252']
    seps = [',', ';', '\t', '|']
    sample = b''
    with open(path, 'rb') as f:
        sample = f.read(nbytes)
    for enc in encodings:
        try:
            txt = sample.decode(enc, errors='replace')
            # quick heuristic: count occurrences of separators in first lines
            first_lines = '\n'.join(txt.splitlines()[:5])
            for sep in seps:
                if first_lines.count(sep) >= 1:
                    return enc, sep
        except Exception:
            continue
    return 'utf-8', ','


def stream_csv_chunks_from_file(path: str, inner_csv: Optional[str] = None, chunk_size: int = 1000):
    """Yield DataFrame chunks from a CSV file on disk. If `inner_csv` is set, treat `path` as a zipfile and extract inner CSV to a temp file first."""
    import pandas as pd
    # If zip, extract inner csv to temp file
    csv_path = path
    temp_created = False
    if inner_csv is not None:
        # path is a zip; extract inner_csv to temp
        with zipfile.ZipFile(path, 'r') as z:
            names = [n for n in z.namelist() if n.lower().endswith('.csv')]
            if not names:
                return
            name = inner_csv if inner_csv in names else names[0]
            tf = tempfile.NamedTemporaryFile(delete=False)
            temp_created = True
            with z.open(name) as src, open(tf.name, 'wb') as dst:
                shutil.copyfileobj(src, dst)
            csv_path = tf.name

    enc, sep = _detect_encoding_sep_from_file(csv_path)
    try:
        for chunk in pd.read_csv(csv_path, dtype=str, encoding=enc, sep=sep, chunksize=chunk_size, iterator=True, engine='python'):
            yield chunk
    finally:
        if temp_created and os.path.exists(csv_path):
            os.remove(csv_path)


def stream_and_process(base_url: str, path: str, process_chunk: Callable[[list], None], chunk_size: int = 1000, timeout: float = 60.0):
    """Discover the first file for `path`, stream it to disk, and call `process_chunk(records)` for each chunk of rows.

    `process_chunk` receives a list of dict records for immediate processing (mapping + upsert).
    """
    import re
    session = _create_session()
    url = base_url.rstrip('/') + '/' + path.lstrip('/')
    resp = session.get(url, timeout=timeout)
    resp.raise_for_status()
    text = resp.text
    links = re.findall(r'href=["\']([^"\']+)["\']', text, flags=re.IGNORECASE)
    candidates = [l for l in links if l.lower().endswith('.zip') or l.lower().endswith('.csv')]
    file_url = None
    inner_csv = None
    if not candidates:
        if url.lower().endswith('.zip') or url.lower().endswith('.csv'):
            file_url = url
        else:
            return
    else:
        candidate = candidates[0]
        file_url = candidate if candidate.startswith('http') else url.rstrip('/') + '/' + candidate.lstrip('/')

    # Download to temp file
    tmp_path = stream_download_to_tempfile(file_url, session=session, timeout=timeout)
    try:
        if tmp_path.lower().endswith('.zip') or zipfile.is_zipfile(tmp_path):
            # stream chunks from inner csv
            # we will let stream_csv_chunks_from_file handle choosing inner file
            for df_chunk in stream_csv_chunks_from_file(tmp_path, inner_csv=None, chunk_size=chunk_size):
                process_chunk(df_chunk.to_dict(orient='records'))
        else:
            for df_chunk in stream_csv_chunks_from_file(tmp_path, inner_csv=None, chunk_size=chunk_size):
                process_chunk(df_chunk.to_dict(orient='records'))
    finally:
        # Attempt to remove temp file; on Windows a handle may remain briefly open.
        if os.path.exists(tmp_path):
            import time
            for _ in range(5):
                try:
                    os.remove(tmp_path)
                    break
                except PermissionError:
                    time.sleep(0.2)


def read_csv_from_fileobj(fileobj, **kwargs):
    import pandas as pd
    return pd.read_csv(fileobj, **kwargs)


if __name__ == '__main__':
    print('This module provides download_csv_from_zip(url)')

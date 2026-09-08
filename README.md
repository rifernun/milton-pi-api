# Phase 2: Mapping (De-Para)

This workspace contains simple mapping dictionaries and a tiny converter
demo that applies those mappings to a mock record.

Quick usage:

1. Run the demo mapping (requires Python 3.8+):

```bash
python -m src.convert
```

2. Adjust mappings in `src/mappings.py` to reflect the real field
   correlations.

Extraction modules (Fase 3):

- `src/extract_ms.py`: fetch_ms_all() implements paginated HTTP extraction with retries.
- `src/extract_ans.py`: download_csv_from_zip() streams ZIP files and reads CSV via `pandas`.
- `src/extract_demo.py`: small demo that reads the local `samples/ms_mock.json` and maps it.

Install requirements:

```bash
python -m pip install -r requirements.txt
```

Run extraction demo:

```bash
python -m src.extract_demo
```

Files added:
- `src/mappings.py`: example `dict_ms_to_db` and `dict_ans_to_db` dictionaries.
- `src/convert.py`: mapping helpers and a small demo runner.
- `samples/ms_mock.json`: tiny mock input for testing.

Next steps (optional):
- Add transformation functions for type casting/normalization.
- Implement CSV reader + mapping for ANS feeds.
- Implement live MS API calls using `fetch_ms_all()` with config-driven endpoints.

**Automation & Logs (Fase 5)**

- Orchestrator: `src/orchestrator.py` implements a pipeline runner that logs start/end times, row counts, duration and status. It runs in `dry_run` mode by default and appends logs to `logs/pipeline.log`.
- Scheduler example: `.github/workflows/etl.yml` will run the orchestrator daily at midnight (UTC) via GitHub Actions.

To run the orchestrator locally (dry-run):

```bash
python -m src.orchestrator
```

Log file path: `logs/pipeline.log`


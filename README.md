# job-feed-starter

A small Python job feed. `jobfeed/feed.py` cleans `data/jobs.json` (325 fictional posts) into a fresher-only feed
and exposes a search API. This repo does the **backend track** of the task (see `SPEC.md`).

## Setup

```bash
pip install -r requirements.txt
pytest -q          # 70 tests: original 3 + edge cases + HTTP
```

| File | Covers |
|------|--------|
| `tests/test_feed.py` | The 3 original tests (unchanged) |
| `tests/test_edge_cases.py` | `min_years`, `is_fresher`, `normalize_city`, `dedupe`, `fresher_feed`, `search` edge cases |
| `tests/test_server.py` | `GET /` and `GET /jobs` against a live server: filters, encoding, empty params, 404s |

## Run the API

```bash
python -m jobfeed.server            # http://127.0.0.1:8000  (or: python main.py)
```

When `PORT` is set (as on Railway), the server binds `0.0.0.0:$PORT`. `HOST` overrides the bind address.

## Deploy on Railway

No config needed: Railway's builder (Railpack) detects Python from `requirements.txt` and runs `python main.py`.

1. Push this repo to GitHub.
2. Railway → **New Project** → **Deploy from GitHub repo** → pick the repo.
3. Service → **Settings** → **Networking** → **Generate Domain**.
4. Open `https://<your-app>.up.railway.app/jobs?city=Pune&q=analyst`.

CLI alternative: `npm i -g @railway/cli`, then `railway login`, `railway init`, `railway up`, `railway domain`.

## Endpoint

`GET /` shows a short HTML page describing the API with example links.

`GET /jobs` returns a JSON array, newest first. Only fresher jobs (0–1 years accepted) are included.

| Param  | Meaning                                    | Example          |
|--------|--------------------------------------------|------------------|
| `city` | City, alias-aware and case-insensitive     | `Pune`, `bangalore` |
| `q`    | Substring of job title, case-insensitive   | `analyst`        |

```
http://127.0.0.1:8000/jobs
http://127.0.0.1:8000/jobs?city=Pune&q=analyst
http://127.0.0.1:8000/jobs?city=bangalore
```

## Use from Python

```python
from jobfeed.feed import load, search
search(load(), city="Pune", role_contains="analyst")
```

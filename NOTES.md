**Broke:** experience ranges like "0-2 yrs" / "1-3 years" were judged on the upper bound, so freshers were dropped.
**Broke:** city aliases ("Bangalore", "PUNE") and duplicate keys were case-sensitive, so cities split and duplicates slipped through.
**Broke:** plain `pytest -q` could not import `jobfeed`; added `pytest.ini` (`pythonpath = .`).
**Changed:** `min_years` takes the lowest number; `normalize_city` and `dedupe` compare with `casefold()`; dedupe ignores URL tracking params.
**Hardened:** `min_years` matches "fresher"/"intern" as whole words (not "International"), reads months and decimals ("6 months" = 0.5).
**Added:** `search(jobs, city, role_contains, fresher_only)` + `GET /jobs?city=Pune&q=analyst` on standard-library `http.server`.
**Added:** 66 edge-case tests (`tests/test_edge_cases.py`, `tests/test_server.py`); original `tests/test_feed.py` untouched.
**Changed:** `load()` resolves `data/jobs.json` relative to the package; the server reads `HOST`/`PORT` from env for deployment.
**Threw away:** the frozen dev `requirements.txt` (only `pytest` is needed) and committed `__pycache__` files (now in `.gitignore`).

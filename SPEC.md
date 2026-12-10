# SPEC: Fix and extend the job feed

Written definition of done for an engineer or coding agent working on this repo.
Sources: the hiring task (BEEP, "Fix and extend the repo") and `ISSUE.md`. Track chosen: **backend**.
Build from this file in a fresh session; review the result against it when done.

## Objective
Make the fresher job feed correct and expose it as a search API:
fix the three failing tests, add `search()` plus `GET /jobs`, cover edge cases with tests, document, push publicly.

## Constraints (not visible in the code)
- **Hidden tests** are run against this repo, so public names and signatures must not change:
  `load`, `normalize_city`, `min_years`, `is_fresher`, `dedupe`, `fresher_feed`, `search`.
- `tests/test_feed.py` is the reviewer's test file and **must not be edited**. New test files are allowed.
- Reviewers run plain `pytest -q` from the repo root, not `python -m pytest`.
- Only **one** track is required. Backend is chosen, so no frontend.
- `NOTES.md` is capped at **10 lines**.

## Commands
```bash
pip install -r requirements.txt               # only pytest
pytest -q                                     # full suite, must be green
pytest -q tests/test_feed.py                  # the 3 original task tests
pytest -q tests/test_edge_cases.py -k search  # one file / one group
python -m jobfeed.server                      # API on http://127.0.0.1:8000
curl "http://127.0.0.1:8000/jobs?city=Pune&q=analyst"
```

## Project structure
| Path | Role |
|------|------|
| `jobfeed/feed.py` | Pure functions: load, clean, filter, search |
| `jobfeed/server.py` | Standard-library `http.server` exposing `GET /jobs` |
| `data/jobs.json` | 325 fictional posts (`id, title, company, city, experience, posted_on, url`) |
| `tests/test_feed.py` | Original task tests (read-only) |
| `tests/test_edge_cases.py` | Edge cases for feed functions |
| `tests/test_server.py` | HTTP tests against a real server on a free port |
| `pytest.ini` | `pythonpath = .` so plain `pytest -q` can import `jobfeed` |

Style: plain functions, standard library only, no new runtime dependencies; match the existing code.

## Requirements

### R1: Fix the fresher bugs
Done when `pytest -q tests/test_feed.py` passes without editing that file.

| ID | Symptom | Expected behaviour |
|----|---------|--------------------|
| R1.1 | `"0-2 yrs"` / `"1-3 years"` judged on the upper bound | `min_years` returns the **lowest** number: `"0-2 yrs"` → 0, `"1-3 years"` → 1, `"5+ years"` → 5. `Fresher`, `Freshers welcome`, `Internship` → 0. No number → `None`. |
| R1.2 | City aliases case-sensitive | `normalize_city("bangalore")` / `("Bangalore")` → `Bengaluru`; `"PUNE"` → `Pune`. Aliases: bangalore→Bengaluru, gurgaon→Gurugram, delhi→New Delhi, navi mumbai→Mumbai. Whitespace stripped. |
| R1.3 | Duplicates slip through | `dedupe` key = company + title + normalized city, case-insensitive; URL / `?utm_*` ignored; first occurrence wins. |

Derived: `is_fresher(job)` ⇔ `min_years(job["experience"])` is not `None` and ≤ 1.
`fresher_feed(jobs)` = fresher jobs, deduped, `city` normalized.

### R2: `search()` in `jobfeed/feed.py`
```python
def search(jobs, city=None, role_contains=None, fresher_only=True) -> list[dict]
```
- `fresher_only=True` → start from `fresher_feed(jobs)`; else all jobs deduped with cities normalized.
- `city` → compared after `normalize_city`, case-insensitive (`bangalore` matches `Bengaluru`).
- `role_contains` → case-insensitive, trimmed substring of `title`.
- `None` / `""` filters are ignored. Input list is not mutated.
- Sorted by `posted_on` (ISO `YYYY-MM-DD`) **newest first**.

### R3: `GET /jobs` in `jobfeed/server.py`
- `GET /jobs?city=Pune&q=analyst` → `200`, `application/json`, body = `search(jobs, city=city, role_contains=q)`.
- `GET /` → `200` HTML page describing the API, its parameters and example links.
- CORS header `Access-Control-Allow-Origin: *`. Any other path → `404`.
- `PORT` env var (default 8000); when `PORT` is set, bind `0.0.0.0`, else `127.0.0.1`; `HOST` overrides.
- `main.py` at the root starts the server (Railpack runs it automatically).
- `load()` finds `data/jobs.json` from any working directory.

### R4: NOTES.md
At most 10 lines: what broke, what changed, what was thrown away.

### R5: Delivery
- `.gitignore` excludes `__pycache__/`, `.venv/`, `.pytest_cache/`, editor folders.
- `requirements.txt` lists only `pytest`.
- Public GitHub repo; deploy on **Railway** (deploy from GitHub repo, no config file; generate a public domain).

## Edge cases (test plan)
Each item must have a test in `tests/test_edge_cases.py` (E1–E5) or `tests/test_server.py` (E6).

**E1 `min_years` / `is_fresher`** (R1.1)
- Every format in the data: `Fresher`, `Freshers welcome`, `Internship`, `0 to 1 year`, `0-1 years`, `0-2 yrs`, `1-3 years`, `2+ years`, `3-5 years`, `5+ years`.
- Case-insensitive: `FRESHER` → 0.
- Whole words only: `International exposure, 5+ years` → 5; `Refresher training, 3 years` → 3.
- Months: `6 months` → 0.5 (fresher); `0-6 months` → 0.
- Decimals: `1.5 years` → 1.5 (not fresher).
- No number: `""`, `Not specified` → `None` (not fresher).
- Whole numbers are returned as `int`.

**E2 `normalize_city`** (R1.2)
- Aliases in any case, with whitespace: `"  bangalore  "` → Bengaluru, `NAVI MUMBAI` → Mumbai, `delhi` → New Delhi.
- Canonical names unchanged (`Bengaluru`; `new delhi` → New Delhi); others title-cased; `""` → `""`.
- Idempotent: `normalize_city(normalize_city(x)) == normalize_city(x)`.

**E3 `dedupe`** (R1.3)
- `[]` → `[]`; first occurrence wins; order preserved.
- Alias cities and case or whitespace in company/title count as duplicates; a different city or company does not.

**E4 `fresher_feed`**
- Cities normalized; input not mutated.
- Real data: 176 jobs, all fresher, no duplicates, only canonical cities.

**E5 `search`** (R2)
- No filters → fresher feed, newest first.
- City: case, alias, whitespace insensitive. `q`: case-insensitive, trimmed.
- Filters combine; `""` ignored; no match → `[]`; empty input → `[]`.
- `fresher_only=False` includes experienced posts; input not mutated.

**E6 HTTP** (R3)
- 200 + `application/json` + CORS; newest first.
- `?city=Pune&q=analyst`; `New%20Delhi` and `new+delhi`; empty `?city=&q=`; unknown city → `[]`.
- `/` → 200 HTML with example links; `/job`, `/jobs/extra`, `/hello` → 404.

## Workflow
1. **Explore**: read `ISSUE.md`, `jobfeed/`, `tests/`; run `pytest -q` to see the 3 failures.
2. **Plan**: map each requirement (R1–R5) and edge case (E1–E6) to the code and test that will cover it.
3. **Implement**: smallest change that satisfies the requirement. When a test exposes a bug, **fix the code, not the test**.
4. **Verify**: run `pytest -q` and keep going until it is green; hit the endpoint with `curl`.
5. **Report**: passed/failed per test file, bugs found and how each was fixed, and the exact commands run with their output.
6. **Review**: run the review prompt below in a fresh context, fix gaps, then commit.

## Boundaries
- ✅ **Always**: run `pytest -q` before saying done; keep public names and signatures; keep `NOTES.md` ≤ 10 lines.
- ⚠️ **Ask first**: pushing to GitHub or deploying (publishes code); adding a dependency or framework; changing the `/jobs` response shape.
- 🚫 **Never**: edit `tests/test_feed.py`; weaken or delete a test to make it pass; commit `__pycache__`, `.venv`, or secrets; edit `data/jobs.json`.

## Out of scope
- Frontend page (other track).
- Database, auth, pagination, caching.
- Rewriting the data or adding cities beyond the four aliases.

## Definition of done
- [ ] `pytest -q` green from the repo root, with output shown as evidence
- [ ] `tests/test_feed.py` unchanged (`git diff` empty for it)
- [ ] R1–R5 implemented; every E1–E6 item has a passing test
- [ ] `search()` has the exact signature in R2
- [ ] `curl "http://127.0.0.1:8000/jobs?city=Pune&q=analyst"` returns JSON, newest first
- [ ] `NOTES.md` ≤ 10 lines
- [ ] Test report delivered (per-file counts, bugs + fixes, commands + output)
- [ ] Public GitHub link (+ live URL if deployed)

## Review prompt
```text
Use a subagent to review the diff against SPEC.md: check every requirement R1–R5 is implemented,
every edge case E1–E6 has a passing test, and no boundary was crossed. Report gaps that affect
correctness and skip style.
```

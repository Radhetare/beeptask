# Notes

- **What broke:** `normalize_city` looked up `CITY_ALIASES` without lowercasing (`"Bangalore"` missed `"bangalore"`); `min_years` returned `nums[-1]` instead of the minimum number (`"0-2 yrs"` -> `2`, `"1-3 years"` -> `3`); `dedupe` was case-sensitive and ignored city aliases and URL tracking params (`?utm_source=feed`); `pytest -q` lacked repo root on `pythonpath`.
- **What changed:** Lowercased/normalized whitespace in `normalize_city`, changed `min_years` to `min(...)`, normalized company/title/city and stripped tracking params (`utm_*`, `ref`, `fbclid`, `gclid`) in `dedupe`, added `search(...)` in `jobfeed/feed.py`, added `GET /jobs` (and `GET /` status, `PORT`/`HOST` env support) in `jobfeed/server.py`, added `pytest.ini`, `tests/test_backend.py`, and deployment configs (`Procfile`, `requirements.txt`, `api/index.py` WSGI entrypoint).
- **Thrown away:** Nothing was discarded (`tests/test_feed.py` left untouched; frontend track excluded per request).

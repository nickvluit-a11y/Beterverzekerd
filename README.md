# Beterverzekerd

Compare Dutch health insurance policies on the quality of the care they contract — not just on price.

Beterverzekerd links three layers that are public today but never combined:
contract status per hospital × insurer/policy, hospital quality and volume indicators (Zorginzicht),
waiting times (NZa) — plus premiums. Data comes directly from the organisations that produce it, not from comparison platforms.

Status: launch-ready web application covering 132 Dutch hospital and independent clinic locations across hip replacement, knee replacement, and cataract surgery, linked to 2027 contracts and policies of the four largest insurer groups (Zilveren Kruis/Achmea, VGZ, CZ, Menzis). See `CLAUDE.md` for product context and `docs/bronnen.md` for official data sources.

## Structure
- `scrapers/` — one fetcher per source, writes to `data/raw/<source>/<date>/` (not committed; kept as workflow artifact)
  - `zorginzicht.py` — Zorginzicht MSZ open data (Excel)
  - `nza_wachttijden.py` — NZa waiting-times CSV
  - `contracts.py` — contract overviews hospitals publish, PDF or web page (`contracts_url` in `hospitals.csv`)
  - `cz_zorgvinder.py`, `vgz_zorgzoeker.py`, `menzis_zorgvinder.py`, `zk_zorgzoeker.py` — 2027 insurer care finders
  - `check_sources.py` — reachability + robots.txt report for every source
- `pipeline/` — normalise, build DuckDB (`build_db.py`), and link quality, waiting times, contracts, and policies
  - `reference.py` — hospital and label matching (aliases, fuzzy)
  - `zorginzicht_ingest.py`, `nza_ingest.py`, `contracts_parse.py` — raw → `data/processed/`
  - `quality.py`, `explain.py`, `score.py` — asymmetric funnel-plot verdicts (`80%`/`95%`) and per-policy coverage overview
- `data/manual/` — hand-maintained reference tables (`scope.csv`, `concerns_labels.csv`, `polissen_2027.csv`)
- `data/processed/` — pipeline output, committed by the `fetch-data` workflow
- `app/` — Streamlit web application ("Polder & Papier" editorial healthcare UI)
  - `app.py` — entry point (`streamlit run app/app.py`), search form, quick-try postcodes, cold-start preview
  - `theme.py` — WCAG AA+/AAA design tokens, React Aria & Markdown CSS overrides, monochrome SVGs, `compact_html()`
  - `data_access.py` — cached DuckDB/CSV loaders, bulk indicator queries, hospital name normaliser, contract/policy helpers
  - `components.py` — masthead, verdict banner, framed PyDeck map, hospital cards with `<details>` drawer, policy comparison, trust colophon
- `.github/workflows/` — `fetch-data` (Mon/Thu), `check-sources` (weekly), `tests` (every push: `pytest` + Docker healthcheck)

## Running locally
```bash
pip install -r requirements.txt
python -m pytest
python -m pipeline.build_db && python -m pipeline.export_web   # data for the website (web/data)
cd web && npm install && npm run build && cd ..               # the website itself (web/dist)
uvicorn web.server:app --port 8000                            # open http://localhost:8000
```
While working on the website: `uvicorn web.server:app --port 8000` in one terminal and `cd web && npm run dev` in another.
The old Streamlit app (`app/`) still runs with `streamlit run app/app.py`; the website reuses its data functions.

## Online (Railway)
Railway deploys `main` automatically using `Dockerfile`: a Node stage builds the Svelte site, the Python stage builds the database and the site's JSON, and `web/server.py` serves both (`/health` check).
Environment variables in Railway:
- `APP_PASSWORD` — optional password gate; several passwords separated by commas (one per person, remove one to withdraw that access). Leave empty for the public launch

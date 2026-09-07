# TasMap — Handoff for the next developer/agent

Read this first, then `README.md` and `INVENTORY.md`. This file is the
single source of truth for **where the project stands and how to continue**.

---

## 1. What TasMap is (one paragraph)
A field-verifiable business-intelligence platform for Tasmania. It maps every
business in the state, scores each on online visibility (0–100), predicts
which will spend money (the "oracle"), breaks down whole sectors, tracks a
sales pipeline, generates field-walking routes and printable reports, and
models the visitor-economy as a node-and-edge network. Pure **Python stdlib +
SQLite + Leaflet (CDN)** — no build step, no web framework, no ORM.

## 2. Hard environment constraints (do not fight these)
- **Windows** machine. Paths like `D:\kit300\tasmap`.
- **Stdlib only** for the core. Two optional features use libraries installed
  to a side dir `D:\pylibs` (imported via `sys.path.insert(0, r"D:\pylibs")`):
  - `duckdb` → Overture Maps ingest (`seed_overture.py`, `overture_*.py`)
  - `lxml`, `defusedxml` → the pptx deck generator only
  Install if missing: `pip install --target D:\pylibs duckdb lxml defusedxml`
- **No scraping of Google/booking sites** — this is a firm product rule
  (the moat is lawful/verified data). Google hours/reviews only come via the
  official **Google Places API** with the operator's own key. The key is read
  from `GOOGLE_MAPS_API_KEY`, never from the repository or database.
- `tasmap.db`, `abr_cache/`, `.cache_*`, `backups/` are **gitignored**
  (regenerable + the DB holds a `field_key` secret). A cloned repo has code
  but no data — regenerate with the seed scripts below.

## 3. Run it
```
python server.py                    # the whole app -> http://localhost:8765
python -m unittest discover tests   # 145 tests, must stay green
python daily_update.py              # the full refresh pipeline (also the 7:30am task)
```
The server is a single stdlib `http.server` in `server.py`. Routes are two
dicts near the bottom: `ROUTES` (GET) and `POST_ROUTES` (POST). Frontend is
`static/index.html` + `static/app.js` (one file, ~2500 lines) + `style.css`.
Views are `show*()` functions in app.js switched by top-bar buttons.

## 4. Regenerate the database from scratch (order matters)
```
python seed_osm.py            # OpenStreetMap businesses (Overpass)
python seed_overture.py       # Overture Places (needs D:\pylibs\duckdb)  -> ~23k businesses
python overture_localities.py # official locality names (spatial join)
python overture_buildings.py  # premises density
python abr_ingest.py          # ABR ABN bulk extract (national, ~1GB download, TAS filter)
python population.py          # ABS Census 2021
python people_flow.py         # BITRE airport data
python ingest_google_hours.py # operator Google-hours signal (.google_hours.csv)
python add_google_businesses.py
python -m oracle.run          # predictions
python -c "from db import init_db; from engine import rescore_all; rescore_all(init_db())"
```

## 5. Architecture map (what each layer owns)
- **Data ingest**: `seed_osm`, `seed_overture`, `overture_*`, `abr_*`,
  `population`, `people_flow`, `enrich` (crawls each business's own website),
  `backfill_osm_hours`, `ingest_google_hours`, `add_google_businesses`.
- **Scoring/engine**: `engine.py` (digital score v2.1.0, ladder TEACH/BUILD/
  GROW, gap patterns, lenses), `domesday.py` (opportunity/freshness scores,
  verification queue, ABN linkage, moat metrics), `abn_match.py`.
- **Intelligence**: `oracle/` (5 analyst agents → sector calls, warm leads,
  trends, 30-day proof loop via `grade_predictions.py`), `snapshots.py`,
  `sector_stats.py` (pure LQ/z-score/decomposition/shift-share/HHI — has
  tests), `sector_analysis.py`, `story.py` (has an invented-number guard),
  `visitor_flow.py`, `state_pulse.py`, `ecosystem.py` + `ecosystem_questions.py`
  + `ecosystem_answers.py`, `tas_facts.py` (53 sourced official figures behind
  the models; backed by `research/*.md`; served at `/api/facts`, SOURCES view).
- **Sales/ops**: `crm.py`, `routes.py` (field walk routes), `report.py`,
  `audit.py` (shareable owner audit), `digest.py`, `observations.py`,
  `backup.py`, `tunnel.py` + `tunnel_keeper.py`.
- **DB schema**: all `CREATE TABLE` live in `db.py`'s `init_db()`, plus
  idempotent `ALTER TABLE` migrations in the same function. Add columns there.

## 6. Current state — DONE (as of this handoff)
- 23,868 businesses mapped statewide; Overture ingest live.
- Scoring v2.1.0: opening-hours points credited if own listing OR Google-listed.
- Oracle predictions + 30-day grader; sector "In-and-Out" pages + story gen.
- CRM pipeline, walk routes, town/sector reports, shareable audit, weekly digest.
- Ecosystem network model (104 nodes / 401 edges) with shock simulator,
  cascade analysis, hidden dependencies, + a coverage matrix mapping a
  760-question research brief to live(291)/partial(247)/needs-data(222).
- Field app (`/field.html`), key-gated writes, observations.
- **Sourced-facts layer** (`tas_facts.py` + `research/`): 53 official figures
  with source/period/URL/status; SOURCES nav view. Repointed the ecosystem
  simulator's constants to these (fixed nights/visitor 4.0→9.2, spend→$2,700,
  food/retail shares→TSA Table 9). UNKNOWNs preserved, never invented.
- **Operator-intelligence overlay** (`operators/intel.py` + research/): observed
  data for ~64 named operators (live AI/web visibility, scraped site quality,
  named closures, grant/DA investment tiers). `apply_intel` region-guard-matches
  them to the spine and overrides digital, ai (multi-prompt-visible only —
  untested stays UNKNOWN, never 0), investment, and closure status. Closed
  operators leave the prospect queue & map. Operator ids are now stable
  (UPSERT on business_id) so field verifications survive pipeline re-runs.
- Official Google Places API (New) refresh: strict business matching, 25-record
  cap, 30-day cache expiry, and score refresh only while hours data is current.
- Data hygiene: current Oracle analysis uses a 30-day, de-duplicated evidence
  window; old signals expire after 120 days; unchanged Overture releases skip
  their expensive daily re-ingest.
- Tasmania data fabric: source registry + run ledger, `/api/data_health`, and
  Council visibility into source freshness plus ABR/contact/context/provenance/
  field-verification connection coverage.
- Test count is verified before every commit. Pushed to
  https://github.com/AlfinMathew777/TASMAP

## 7. Where we STOPPED / what to do next (priority order)
1. **Configure Google Places API** — create an API key in Google Cloud, enable
   Places API (New), set `GOOGLE_MAPS_API_KEY`, then run
   `python google_places.py --limit 25`. The integration is built; this is the
   lawful path to current hours/engagement for most businesses. NOT scraping.
2. **Pitch page & deck still show pre-Overture numbers** (4,427 / 68%). Refresh
   `static/pitch.html` and the deck to the current 23,868 / ~41% ABN coverage.
3. **The ecosystem model's 247 "partial" questions** become "live" with two
   feeds: Tourism-Tracer-style mobility data and aggregated transaction data.
   See `ecosystem_questions.py` for the exact per-section list.
4. **Shift-share & trend predictions** activate automatically as `snapshots`
   history accumulates (needs several days of the daily pipeline running).
5. **Field verification: 0 of 23,868 done** — this is human work, not code.
   The route generator + field app are built and waiting.
6. **Overture release-diff** (`overture_diff.py`) produces real openings/
   closures when `OVERTURE_RELEASE` in `seed_overture.py` is bumped to the
   next monthly release and re-ingested.

## 8. Gotchas that will bite you
- Server runs as a child process; it stops when the launching shell ends.
  Run it in its own terminal or as a Windows service for persistence.
- Re-running a scoring change requires `rescore_all()` (see §4 last line).
- `db.py` owns ALL schema — never `CREATE TABLE` elsewhere; add migrations there.
- Overture release string is hardcoded in `seed_overture.py` (`OVERTURE_RELEASE`);
  it goes stale monthly.
- A second dev session previously added `federal_*`, `premium_index`,
  `demand_rings`, `supply_watch`, `tasmania_segments`, MARKET view — keep
  edits to `server.py`/`app.js` serialized to avoid clobbering.
- Windows console can't print some Unicode in `__main__` blocks (cosmetic).

## 9. Test before every commit
`python -m unittest discover tests` must stay green (145 tests). New pure-logic
modules should get a `tests/test_*.py`. UI changes: verify in a browser tab
and check the console is clean.

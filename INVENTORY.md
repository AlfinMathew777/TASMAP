# TasMap — Full System Inventory

A field-verifiable business intelligence platform for Tasmania. Python stdlib
+ SQLite + Leaflet (no build step). Below is every module, the data, and how
to run it. All data is from lawful, open, or operator-transcribed sources —
no scraping.

## Run it
```
python server.py            # -> http://localhost:8765  (the whole app)
python daily_update.py      # the full refresh pipeline (also the 7:30am task)
python tunnel_keeper.py     # optional: public Cloudflare quick-tunnel + watchdog
python -m unittest discover tests   # 145 tests
```
Zero pip installs for the core app. Two optional pieces use libraries kept in
`D:\pylibs` (DuckDB for Overture, lxml/defusedxml for the deck) — see below.

## The data pipeline (sources → tables)
| Module | Pulls | Into |
|---|---|---|
| `seed_osm.py` | OpenStreetMap businesses (Overpass) | businesses |
| `seed_overture.py` | Overture Maps Places (DuckDB→S3) — needs D:\pylibs\duckdb | businesses (+website/phone/postcode/brand) |
| `overture_localities.py` | Overture division polygons (spatial join) | businesses.locality |
| `overture_buildings.py` | 472k building footprints | proxy_signals (premises density) |
| `abr_ingest.py` | ABR ABN Bulk Extract (national, TAS filter) | abr_entities, abr_names |
| `abr_classify.py` | name→category rules (ACT+CAN) | abr_entities.category |
| `abr_geo.py` | GeoNames postcode centroids | abr_postcodes (registered layer) |
| `population.py` | ABS Census 2021 SAL datapack | town_population |
| `people_flow.py` | BITRE monthly airport passengers | airport_traffic |
| `enrich.py` | each business's OWN website (robots-honoured) | website/phone/email/hours/socials |
| `backfill_osm_hours.py` | full OSM opening_hours set | businesses.opening_hours |
| `ingest_google_hours.py` | operator-transcribed Google hours (.google_hours.csv) | hours_on_google/google_status |
| `add_google_businesses.py` | list venues absent from the map | new businesses (town-centroid, flagged) |
| `oracle/sources.py` | Google News RSS + data.gov.au grants + ATO tax | signals, tax_entities |

## The intelligence layer
| Module | Does |
|---|---|
| `engine.py` | digital score, ladder stage, gap patterns, lenses (scoring v2.1.0) |
| `domesday.py` | entity IDs, opportunity/freshness scores, verification queue, ABN link, moat metrics |
| `abn_match.py` | tiered ABN matching (exact/local/stripped/contains/fuzzy, chain+gov guards) |
| `oracle/analysts.py`,`predict.py`,`run.py` | 5 analyst agents → sector calls, hidden ops, warm leads, trends |
| `snapshots.py` | daily metric history (feeds shift-share + trend predictions) |
| `grade_predictions.py` | the proof loop — grades predictions at their 30-day check date |
| `sector_stats.py` | pure stats: location quotient, z-score, decomposition, shift-share, HHI (adversarially verified) |
| `sector_analysis.py` | the 8-layer sector "In-and-Out" page builder |
| `sector_churn.py`,`value_ladder.py`,`demand_codes.py` | ABR churn, rice→biryani rungs, demand-codes (DRAFT) |
| `story.py` | Think-School story generator with an invented-number guard |
| `visitor_flow.py`,`state_pulse.py` | where visitors go (model), gateway in/out flow |
| `crm.py` | pipeline (contacted→quoted→won/lost); outcomes feed propensity |
| `routes.py` | nearest-neighbour walking routes for field verification |
| `report.py`,`audit.py`,`digest.py` | printable town/sector briefs, shareable owner audit, weekly digest |
| `observations.py` | Tas Darshan field observations (car counts, for-lease, etc.) |
| `backup.py`,`tunnel.py`,`tunnel_keeper.py` | nightly DB backup, tunnels |
| `data_fabric.py` | source registry, refresh ledger, source health and entity-connection coverage |

## Frontend (`static/`)
`index.html` + `app.js` + `style.css` — the map with views (MAP/ORACLE/COUNCIL/
STARTUPS/SECTORS/PIPELINE) and layers (registered ABR, people-flow+population,
high-income, open-now). `field.html`+`field.js` = phone verification app.
`pitch.html`, `methodology.html` (v2.1.0), `audit.html` via /audit, digest.html.

## Honesty ledger (limits stated in the UI, not hidden)
- Google Maps is **not** scraped (ToS). Hours-for-most-businesses needs the
  Google Places API with your own key — the only lawful path.
- ~5.5% of businesses have real hours in open data; the rest is Google's.
- Google-list additions (275) are town-centroid approximate, flagged in provenance.
- ABR extract has postcode not street; ATO tax covers only $100m+ entities.
- Overture has no hours field; building density is ±1km cells.
- Shift-share/trend predictions activate as snapshot history accumulates.
- Field verification: this is where code stops and the walk begins.

## Not in this zip (regenerate from source)
- `abr_cache/` (~1GB ABN extract zips) — `python abr_ingest.py` re-downloads
- `.cache_*` (ATO xlsx, census zip, airport csv, geonames) — each module re-fetches
- `node_modules/`, `deck/`, `backups/`, `logs/` — transient
- `D:\pylibs` (duckdb, lxml, defusedxml) — `pip install --target D:\pylibs duckdb lxml defusedxml`

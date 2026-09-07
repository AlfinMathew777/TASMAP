# TasMap — the brain for Tasmania's economy

**One living map of the island** — every Tasmanian business scored on digital
visibility, with a sourced visitor-economy intelligence stack and a
field-verifiable tourism-prospect layer on top. Started in Hobart; now statewide.

## What it does

- **The Map** (slide 5): drill down Island → Suburb → Street → Business, with the
  same five lenses at every level — Geography, People, Businesses, Challenges,
  Opportunities.
- **The Engine** (slide 6): `seed_osm.py` WATCHES OpenStreetMap live and COLLECTS
  every Hobart business into structured data; `engine.py` FINDS PATTERNS
  (e.g. "20 of 20 retail businesses in Sandy Bay don't list opening hours") and
  every reseed makes it smarter.
- **The Ladder** (slide 7): every business is scored 0–100 on digital visibility
  and placed on the TEACH (free audit) → BUILD ($300–1.2k) → GROW ($400+/mo) ladder,
  with the concrete next step shown on its detail page.
- **The Moat** (slide 8): everything lands in `tasmap.db` — clean, structured,
  queryable data about Tasmania's economy.

## Real numbers (statewide)

- **~23,868 real businesses mapped across all of Tasmania** (OpenStreetMap +
  Overture Maps), across nine regions from Greater Hobart to the Bass Strait
  Islands. ~41% linked to the national ABN register.
- **Digital-visibility scored** 0–100 (v2.1.0) with TEACH/BUILD/GROW ladder;
  opening-hours credit if the business lists its own hours **or** is Google-listed.
- **844 sector-level patterns** found by the engine.
- Drill-down is the full hierarchy:
  Island → Region → Town → Street → Business (`towns.py` gazetteer assigns
  every business to its nearest town; inner Hobart keeps suburb precision).

On top of the map sit four intelligence layers built from **named, dated public
sources** (all in `research/`, none invented):

1. **Sourced facts** (`tas_facts.py`, `SOURCES` view) — 76 official Tasmanian
   visitor-economy figures, each with source/period/URL and a verified/partial/
   **unknown** status. UNKNOWNs are kept blank, never guessed.
2. **Ecosystem model** (`ecosystem.py`, `ECOSYSTEM` view) — a 104-node /
   401-edge visitor-economy graph with a shock simulator, cascade analysis and
   hidden-dependency finder, running on the sourced constants (real ALOS 9.2,
   ASPV $2,700, TSA Table-9 spend shares).
3. **Scored operator layer** (`operators/`) — a field-verifiable prospect
   dataset (below).
4. **Operator intelligence** — observed AI/web visibility, scraped site
   quality, named closures, grant/DA investment, and verified official
   websites + socials, merged onto the operators.

## Accuracy — how we know what we claim (`accuracy.py`, ACCURACY view)

Most systems hide their uncertainty. TasMap publishes it. Every claim carries an
evidence grade, and the split is shown honestly at `/api/accuracy`:

| Grade | Meaning |
|---|---|
| **observed** | we measured it ourselves, on a date (site fetched, field-verified) |
| **sourced** | a named public source says so (`tas_facts` / `research/`) |
| **modelled** | derived or proxied — labelled, with the rule stated |
| **unknown** | nobody publishes it, so it stays blank — never guessed |

It also runs **integrity checks that can genuinely fail** — a check that cannot
fail proves nothing. They reconcile the sourced figures arithmetically and
enforce the operator layer's honesty rules:

```
[PASS] ALOS reconciles (nights / visitors)      9.20 vs published 9.2
[PASS] Spend per visitor reconciles             $2,700 vs published $2,700
[PASS] Interstate visitors <= all visitors      1,222,000 of 1,404,000
[PASS] Direct jobs <= total tourism jobs        20,949 of 32,025
[PASS] Closed operators never appear as prospects
[PASS] AI score only where actually measured
```

The uncomfortable truths it currently reports — deliberately visible rather than
buried — are that business existence is **~0% observed** (imported, not
verified), website liveness is only a few percent observed, and operator-grain
demand is **100% modelled**. The view ends with exactly what would fix each.

## DomesdayOS layer (the moat)

The blueprint's core patterns, implemented:

- **ABR identity spine** (`abr_ingest.py`): the national ABN Bulk Extract,
  filtered to Tasmania (322k entities, 137k active ABNs, 141k trading names).
  Coverage % on the Council dashboard is measured against *actively trading
  (GST-registered) TAS ABNs* — the honest denominator. Re-run monthly.
- **Registered layer** (`abr_geo.py` + the "◌ registered layer" toggle on the
  map): the ~55k GST-active businesses with no shopfront on the map, shown as
  postcode bubbles (GeoNames centroids — the ABR publishes postcode only).
  Click a bubble to see who's registered there: entity-type breakdown and
  names. This is the dark part of the map that field verification lights up.
- **Explainable, versioned scoring v2.0.0** (`domesday.py`): Presence,
  Opportunity (gap vs sector+region peers), and Freshness (183-day
  re-verification SLA, the 2GIS benchmark). Every score stores its inputs —
  reproducible by anyone. Public methodology at `/methodology.html`.
- **Verification queue**: every record never field-verified or past SLA gets
  a task, prioritised by opportunity score. Verify from the business page.
- **Mobile field app** (`/field.html`): phone-first verification for walking
  the streets — task queue filtered by town, tap a business, fix its details,
  one-tap verify / closed. The server listens on the LAN
  (`http://<pc-ip>:8765/field.html`, same Wi-Fi); phones must enter the
  6-digit field key (auto-provisioned on the PC, stored in `meta.field_key`)
  before they can write. Read endpoints stay open on the LAN; all writes from
  non-local devices require the key.
- **Self-claim portal with human-in-the-loop**: owners suggest updates;
  nothing touches the canonical record until approved on the Council view.
- **Provenance log**: every canonical change recorded (source, method, time).
- **Relationship graph**: chain links (same brand, star topology) +
  live competitor counts per sector/town.
- **Council dashboard** (`COUNCIL` button): moat metrics — coverage %,
  freshness %, verified-in-SLA %, queue depth, claims — plus per-region
  table and one-click CSV export (`/api/export/businesses.csv`).

## The scored operator layer (`operators/`)

A field-verifiable, four-score dataset of ~500 real Tasmanian **tourism**
operators (accommodation / experiences / food & drink), selected from the
business spine and scored on the two things that actually predict a sale:
*is demand flowing past this operator*, and *can it be found*.

- **Demand** — from real TVS regional visitors + nights (municipality-grain
  spend is unpublished, so nights are used as a labelled proxy) + attraction
  proximity.
- **Digital presence** — the engine visibility score, corrected by observed
  site quality (a dead/mill/absent site overrides it down).
- **AI Visibility Index** (the differentiator, `ai_sweep.py`) — asks 60
  region × category traveller prompts to an AI assistant via the Anthropic
  API and records whether each operator is named. Key-gated on
  `ANTHROPIC_API_KEY`: no key, no spend, and AI stays *unmeasured* — never a
  fake 0. An operator scores 0 only after a real multi-prompt test.
- **Investment intent** (tiers 0–3) — active socials, plus named EV-grant /
  DA / grant recipients from the research.
- **Opportunity** = `demand × (1 − combined_visibility)`. High demand + low
  visibility = prospect. Verified-visible operators correctly drop out;
  confirmed closures leave the list entirely.

Run it: `python -m operators.run` (add `--sweep` once a key is set). It writes
the `operators`, `scores`, `verification` and `operator_intel` tables and
serves `/api/prospects` and `/api/operators_geo` (the **◎ tourism prospects**
map layer). A mobile queue at **`/field-prospects.html`** lets you verify the
top prospects one-tap (Operating / Closed / Duplicate), ordered by opportunity.

A month-guarded **natural-experiment baseline** (`operators/zones.py`) snapshots
the Northern Midlands irrigation corridor into `zone_snapshots` — an append-only
"before" the daily task extends monthly, capturing the corridor ahead of the
2026–27 water rollout.

### Operator intelligence (observed, from `research/`)

`operators/intel.py` + `operators/online_presence.py` merge dated public
research onto the operators, region-guarded so a name can never match the wrong
town/region:

- **Live AI/web visibility** — who Gemini/ChatGPT/Google/Discover Tasmania
  actually name on traveller prompts.
- **Scraped site quality** — verified none / mill / 404 / moderate per operator.
- **Named 2025–26 closures** — set `closed`, excluded from prospects and the map.
- **Investment** — grant/DA tiers.
- **Verified online presence** — 52 flagship majors + 557 operators with
  confirmed official websites and social accounts (YES / PARTIAL), which fill
  in websites and lower the opportunity of anyone already well-presented.

The discipline throughout: **never invent**. Untested ≠ invisible; UNKNOWN stays
UNKNOWN; matches are region-guarded to avoid cross-town contamination.

### Collectors — TasMap gathers this itself (`operators/collect.py`)

So the intelligence layer stays fresh without hand-fed CSVs, TasMap wraps the
same tools the research used, inside the same firm rules (own-site + public
index only, robots.txt honoured, polite delay, **no Google/booking scraping**):

- **[Scrapling](https://github.com/D4Vinci/Scrapling)** — fetches an operator's
  **own** website (chrome-impersonating), extracting HTTP status, socials, and
  review counts **only** from the page's own JSON-LD `aggregateRating` (never
  invented). Falls back to `urllib` if Scrapling isn't installed.
- **[Agent-Reach](https://github.com/Panniantong/Agent-Reach) / yt-dlp** —
  public YouTube search for an operator's social reach (dedicated hits + views),
  no login.
- **[Sherlock](https://github.com/sherlock-project/sherlock)** — optional
  username OSINT to confirm an operator's own public handles across platforms
  (import-guarded; absent = graceful no-op).

Every tool is import-guarded and loaded from the `D:\pylibs` side-dir only when
used — importing the module stays side-effect-free. Install once:

```powershell
python -m pip install --target=D:\pylibs "scrapling[fetchers]" yt-dlp
python -m operators.collect            # own-site pass (30/day also runs in the daily task)
python -m operators.collect --reach    # + public YouTube reach
```

## Web enrichment (own-site facts, no third-party scraping)

`enrich.py` reads each business's **own website** (robots.txt honoured, one
page per site) and extracts schema.org JSON-LD, emails, phones, hours,
social links, and **ABNs printed in footers** (ground-truth links, tier
`website_footer`). For businesses without a website it probes candidate
domains (name + .com.au/.au/...) and keeps one only if the page provably
mentions the business and its locality. Empty fields fill directly with
provenance; conflicting values queue for human review (FR-21). Google Maps
and other third-party platforms are **not** scraped — their ToS prohibit it
and the moat is verified data, not scraped data.

## Google Places API (official, opt-in)

`google_places.py` uses the official **Places API (New)**, never browser
automation or scraping. Set a project API key in the process environment (do
not put it in this repository or `tasmap.db`), then run a deliberately small
refresh:

```powershell
$env:GOOGLE_MAPS_API_KEY = "your-key-for-this-shell"
python google_places.py --limit 25
```

It searches a business by its known name and location, accepts only a safe
name-and-distance match, and retrieves regular-hours availability, rating and
review count using an explicit field mask. Google-derived content is stored for
30 days only and is then deleted automatically; the stable Google place ID is
retained. Hours availability contributes to the existing 20-point hours signal
while fresh. No API request occurs when the key is unset.

```bash
python enrich.py 150 known      # fast: businesses with known websites
python enrich.py 60 discover    # slower: find missing websites
python enrich.py 150            # both (what the daily task runs)
```

## The Oracle (Market-Oracle-style intelligence layer)

`oracle/` ports the Market Oracle AI architecture to Tasmanian opportunity
prediction: live signals -> deterministic analyst agents vote -> ranked
predictions with causal chains and 30-day check-back dates (proof loop).

- **Signals watched**: Google News RSS (Tasmania business/economy/grants) +
  data.gov.au grant datasets — ~490 signals on first run.
- **Analyst agents**: funding, momentum, digital-gap, spend — each votes 0..1
  per sector; disagreement lowers confidence (consensus mechanism).
- **Predictions**: sector funding/growth calls, hidden opportunities
  (growing sector x invisible suburb), and per-business spend-propensity
  warm leads linked back to the map.
- **Tax**: ATO Corporate Tax Transparency 2023-24, filtered to Tasmanian-anchored
  large corporates (Grange Resources $31.4m tax, MyState $16.8m, ...). Small-business
  tax data is not public — the UI says so rather than inventing it.

## Hospitality view (Federal Group)

`/hospitality.html` — the visitor-economy slice of TasMap, packaged for
Tasmania's largest hospitality employer. `federal_group.py` curates Federal
Group's five flagship properties (Wrest Point, Country Club Tasmania,
MACq 01, The Henry Jones, Saffire Freycinet), matches them to mapped OSM
records where possible, and computes a competitive set around each one
(visitor-economy businesses within a per-property radius: competitor count,
% invisible online, average digital score, strongest digital competitors,
category mix). Served at `/api/federal`; the page adds the statewide
visitor-economy picture — TVS spend reference, airport seasonality, worst
findability towns, tourism-specialised towns (LQ), and oracle warm leads.
Curated facts are labeled curated; computed numbers come from `tasmap.db`.

`/federal.html` — the full **Sector In-and-Out template applied at company
level**: `federal_analysis.py` assembles all 8 layers for Federal Group
(definition & boundaries, money map with Federal Group's position at each
value-chain stage, players & 7 Powers, demand & seasonality, PESTLE +
2030 Strategy, benchmarks vs 165 statewide hotels, hidden patterns, and a
Think School story generated by `story.py` — whose digit guard refuses any
story number not computed in the layers). Served at `/api/federal_analysis`.
The page opens with the group **on the map**: the five properties as gold
diamonds linked into one network (star topology from Wrest Point), each with
its competitive-radius ring over the island-wide visitor-economy dots;
clicking a property opens its full competitive picture in place.
Profit pools are stated honestly: Federal Group is private and below/absent
from the ATO transparency extract, so no dollars are invented.

Micro-market proxy layers (ported from residential real-estate analysis):

- **Premium index** (`premium_index.py`, `/api/premium_index`): per-town
  affluence proxy from the F&B category mix (restaurants/bars 1.0,
  cafes/pubs 0.5, fast food 0). Labeled a proxy; small F&B samples flagged
  low-confidence. Tier guidance encodes the product-fit rule: premium
  localities reject budget product and vice versa.
- **Demand rings** (`demand_rings.py`, `/api/demand_rings`): 0–2 / 2–5 /
  5–10 km bands around Hobart CBD and each Federal Group property —
  business counts, invisibility, scores and premium index per ring (the
  income-band gradient, measured: CBD steps 69 → 57 → 48).
- **Supply wall** (`supply_watch.py`, `/api/supply_pipeline`): hospitality
  development pipeline from Google News RSS signals (council DA registers
  block automated readers — stated, not worked around). Room counts parsed
  from headlines; jobs are a labeled model (rooms × 0.8 staff). Runs in the
  daily update.
- **City benchmark**: curated Hobart-vs-mainland talent-attraction
  comparatives in Layer 5, deliberately qualitative, verify-before-quoting.

All the market-intelligence layers are also first-class citizens of the
main app: the **MARKET** button (index.html nav) opens a view with the
Tasmania 1/2/3 tiers, the demand-leak table, premium/value town lists and
the supply wall — every town clickable, drilling straight into the map
hierarchy (`goSuburb`). The Federal Group pages remain the
company-specific packaging of the same layers.

Consumer-tier layers (reverse-engineered from retail segmentation):

- **Tasmania 1/2/3** (`tasmania_segments.py`, `/api/segments`): towns
  tiered by where consuming-class spend concentrates — composite of
  premium index (50%), visitor-economy share (30%), business density per
  resident (20%); a scale gate keeps tiny hamlets out of tier 1. Labeled
  proxy. The **demand-leak optimizer** ranks towns by invisible
  visitor-economy businesses weighted by tier (Launceston leads at 156) —
  the "only optimize" discipline: fix findability where the spend is.
- **Brand codes** (curated, in `/api/federal_analysis`): Tasmanian
  societal codes (island crossing, provenance, wilderness-as-luxury,
  winter ritual, negotiated tradition), trip decision-makers per segment,
  one owned code per property (Saffire = quiet luxury), rituals.
- **Resilience**: computed portfolio concentration (60% of flagships in
  Greater Hobart) + curated lessons from Future Group's documented
  collapse (mall concentration, debt-funded creation without
  optimization) — analogies, not predictions.

## Pitch page

`/pitch.html` — a one-page website version of the pitch deck, same live
numbers and dark visual identity. Shareable through the tunnel:
`<tunnel-url>/pitch.html`.

## Mobile data access (Cloudflare tunnel)

`tunnel.py` opens a Cloudflare *quick tunnel* to the local server so the
field app works anywhere (no Cloudflare account needed):

```powershell
python D:\kit300\tasmap\tunnel.py
```

The public URL is printed and saved to `tunnel_url.txt` — open
`<url>/field.html` on the phone and enter the field key. The URL changes
each time the tunnel restarts (quick-tunnel limitation; a named tunnel with
a stable hostname requires logging into a Cloudflare account).

Security through the tunnel: requests arriving via cloudflared carry proxy
headers, so the server treats them as remote — the field key is required for
every write, `/api/fieldkey` refuses to reveal the key, and 8 failed key
attempts lock the source IP out for 15 minutes (`tests/test_server_auth.py`).
Read-only endpoints (map, lenses) are public to anyone who has the random
URL — don't share it beyond your verifiers.

## Automatic daily updates

`daily_update.py` refreshes the map from OpenStreetMap and reruns the full
oracle cycle. It is registered in Windows Task Scheduler as
**"TasMap Daily Update"** — every day at 7:30 AM (with catch-up if the
machine was asleep), running silently via `pythonw.exe`. Each run logs to
`logs/daily.log`; the Oracle view shows the last auto-run time.

```powershell
Start-ScheduledTask -TaskName "TasMap Daily Update"     # run now
Get-ScheduledTaskInfo -TaskName "TasMap Daily Update"   # last/next run
```

## Tasmania data fabric

TasMap treats every data feed as part of one connected system, not a collection
of scripts. `data_fabric.py` maintains a source registry and run ledger for
the daily pipeline; the Council dashboard shows each source's freshness and
whether it failed, is stale, or was intentionally skipped. The same view tracks
how many mapped businesses are connected to the ABR identity spine, contact
facts, locality context, provenance, and field verification.

The operational API is available at `/api/data_health`. This is the safe place
to add a future source: give it a source code and cadence in `SOURCE_CATALOG`,
record each run, preserve its raw provenance, and link it to existing entities
only when the identity match is defensible.

## Run it

```bash
python seed_osm.py        # OpenStreetMap ingest (needs internet)
python seed_overture.py   # Overture Places ingest (needs D:\pylibs\duckdb) -> ~23k
python -m oracle.run      # watch signals + tax, run analysts, store predictions
python -m operators.run   # build the scored operator / prospect layer
python server.py          # -> http://localhost:8765
```

Core is Python **stdlib + SQLite** only (the AI sweep calls the Anthropic API via
`urllib`; the Overture ingest and deck generator use libraries installed to a
side dir `D:\pylibs`). Frontend uses Leaflet + Google Fonts from CDN and a
keyless **Esri Dark Gray** basemap.

## Tests

```bash
python -m pytest -q       # 158 tests, must stay green
```

## Structure

| Path | Role |
|---|---|
| `db.py` | all schema + connections (`tasmap.db`) |
| `engine.py` / `domesday.py` | scoring, ladder, patterns, opportunity/freshness |
| `seed_osm.py` / `seed_overture.py` | business-spine ingest |
| `abr_*.py` / `abn_match.py` | ABN register spine + linkage |
| `tas_facts.py` | 76 sourced official figures (`/api/facts`, SOURCES view) |
| `ecosystem.py` | visitor-economy graph + shock simulator (ECOSYSTEM view) |
| `operators/` | scored operator layer: select · demand · scoring · ai_sweep · opportunity · verify · zones · **intel · online_presence** |
| `oracle/` | signals → analyst agents → predictions (proof loop) |
| `research/` | the dated public sources behind every sourced number |
| `server.py` | stdlib HTTP server: static frontend + JSON API |
| `static/` | the UI — Inter / IBM Plex Mono / Space Grotesk, world-class dark theme |
| `tests/` | unit tests (158) |

## Where it stands / next

1. **Run the AI sweep** — `export ANTHROPIC_API_KEY=… && python -m operators.run --sweep`
   to turn the AI Visibility Index from *unmeasured* into live scores.
2. **Google Places backfill** — completes the full digital rubric (GBP photos,
   reviews, booking) with your own Places key. No scraping.
3. **Field verification** — walk the top prospects via `/field-prospects.html`.
4. The ecosystem model's ~247 "partial" questions activate with mobility +
   transaction feeds (see `ecosystem_questions.py`).

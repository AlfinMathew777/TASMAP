# Tasmania Tourism Operator Intelligence
## Working report — 2 September 2026

**Mission:** Which *specific* Tasmanian tourism businesses have strong demand around them, but weak digital presence, weak AI visibility, or strong investment intent?

This is **not** another TVS statewide report. Statewide numbers below are **corridor/region context only**. They are never a business’s own demand score.

**Status:** Schema locked. Named-operator seed in (hotels). ATDW/Discover Tasmania harvest, digital scoring, and AI prompt tests are running. 500 complete scored rows are **not** claimed. UNKNOWN stays UNKNOWN.

---

## Scoring model (what “finished” looks like)

For each operator:

| Field | Rule |
|---|---|
| Demand Score | Local/corridor evidence. Region TVS is a **proxy** (`is_proxy: true`) until municipality/SA2/card-spend exists. |
| Digital Presence 0–100 | Website + GBP + reviews + booking + social, from observed pages. Website exists ≠ strong. |
| AI Visibility 0–100 | Only after **multiple** relevant prompts on a named test. One miss ≠ invisible. Score 0 only if tests were run. Untested = UNKNOWN, not 0. |
| Investment Intent 0–3 | Evidence required above 0. Proposed ≠ existing capacity. |
| Verification | UNVERIFIED until a dated ground or equivalent check. |
| Opportunity | High local demand + low digital/AI + (optional) investment intent. |

Fact record shape: `entity, entity_type, business_id, metric, value, unit, geography, period, source_name, source_url, source_date, accessed_date, source_type, confidence, is_proxy, proxy_reason, status, notes`.

---

## Seed operators (named, sourced — digital/AI **not yet scored**)

Brand ≠ owner. Rooms from ERA / GapMaps / press as cited in `opp/hotels-named.md`. Demand column is **region proxy only**.

### Hobart — operating

| Operator | Rooms | Owner (sourced) | Operator/brand | Region demand proxy (YE Mar 2026 TVS South 1.098m) | Digital | AI | Invest | OPP note |
|---|---|---|---|---|---|---|---|---|
| Salamanca Inn | 60 suites | Salamanca Inn Holdings Pty Ltd ABN 32 009 559 540; Fuglsang owner-operators | Independent | PROXY South | UNKNOWN | UNKNOWN | T0 until checked | Independent, no chain flag — **priority to score** |
| Old Woolstore Apartment Hotel | 242 | Super Woolstore Pty Ltd ABN 89 092 739 501 | Independent | PROXY South | UNKNOWN | UNKNOWN | T0 | Independent, large — **priority to score** |
| Best Western Hobart | 141 | Topstay HBT Pty Ltd ABN 39 633 806 327 | BW franchise | PROXY South | UNKNOWN | UNKNOWN | T0 | Franchisee ≠ global owner |
| Crowne Plaza Hobart | 241 | Kalis Hotels Pty Ltd ABN 50 145 089 247 | IHG managed | PROXY South | UNKNOWN | UNKNOWN | T0 | Local owner + chain flag — likely high digital; confirm |
| Vibe Hotel Hobart | 142 | Raadas Property | TFE | PROXY South | UNKNOWN | UNKNOWN | T0 | |
| MACq 01 | 114 | Federal Holdings Tasmania Pty Ltd ABN 30 097 627 677 | Federal owner-op | PROXY South | UNKNOWN | UNKNOWN | T0 | Famous cluster — likely **low OPP** after AI test |
| Henry Jones Art Hotel | 52+4 | Halsata / Federal | Federal | PROXY South | UNKNOWN | UNKNOWN | T0 | Same |
| Wrest Point | 271 | Australian National Hotels Pty Ltd | Federal | PROXY South | UNKNOWN | UNKNOWN | T0 | Same |
| ibis Styles Hobart | 296 | Fragrance TAS-Hobart Macquarie St Hotel Pty Ltd | Accor | PROXY South | UNKNOWN | UNKNOWN | T0 | Flag — likely high AI |
| DoubleTree by Hilton Hobart | 206 | Fragrance Group | Hilton | PROXY South | UNKNOWN | UNKNOWN | T0 | Opened Oct 2024 |
| Mövenpick Hotel Hobart | 221 | Freehold UNKNOWN; GP Hotel Elizabeth MGT | Accor | PROXY South | UNKNOWN | UNKNOWN | T0 | |
| The Tasman, Luxury Collection | 152 | Spirit Super (A$338m, Feb 2022) | Marriott | PROXY South | UNKNOWN | UNKNOWN | T0 | |
| Hotel Grand Chancellor Hobart | 244 | Hotel Grand Chancellor (Hobart) Pty Ltd | Grand Chancellor | PROXY South | UNKNOWN | UNKNOWN | T0 | |
| Citadines Elizabeth Street Pier | 98 | Freehold UNKNOWN | Ascott | PROXY South | UNKNOWN | UNKNOWN | T1/T3 new open Aug 2026 | New — visibility may lag |

**Adina Hobart (48 rooms):** not counted as operating stock. Press: due H2 2026, not open as at Feb 2026.

### Hobart pipeline — not capacity

| Project | Rooms | Status | Tier |
|---|---|---|---|
| Kangaroo Bay (Chambroad), Bellerive | 155 / $65m | TPC exhibited; **not approved** | T2 signal, not rooms |
| Hanging Garden (DarkLab/Riverlee) | ~150 | Proposed; no DA in sources | T1/T2 |
| ERA approved not commenced | 674 bedrooms | Approved, not built | T2 addresses not trading names |
| Hobart Airport hotel, Cambridge | 140 | Feasibility | T1 |
| St David’s Hotel | 36 | Approved | T2 |

### Launceston — operating (GapMaps 19 Mar 2025)

Study area ~1,400–1,500 rooms. Region demand proxy: TVS North 793k YE Mar 2026 (`is_proxy`).

| Operator | Rooms | OPP note |
|---|---|---|
| Hotel Grand Chancellor Launceston | 165 | Flag |
| Best Western Plus Launceston | 116 | Franchise |
| Peppers Silo | 106 | Accor; 2018 |
| Country Club Tasmania, Prospect Vale | 104 | Federal |
| Mantra Charles | 99 | Accor |
| Aspect Tamar Valley Resort | 97 | Regional — **priority to score** vs CBD flags |
| Leisure Inn Penny Royal | 93 | Independent-style |
| Hotel Verge | 86 | Independent, 2020 — **priority to score** |

Pipeline not stock: Boland St 134 approved **may not proceed**; Gorge 145 approved; Fragrance City Park 179; Paterson St 190 planned.

### Geographic holes (no named census yet)

Devonport / East Coast / West Coast / Tasman / Huon / Derwent **property counts: UNKNOWN**. Town nodes still required: Coles Bay, Swansea, Bicheno, Triabunna, St Helens, Queenstown, Strahan, Oatlands, Campbell Town, Richmond, Cradle, Port Arthur/Tasman, Devonport waterfront.

---

## Demand context (NOT business scores)

Use only as catchment proxies.

| Geography | Metric | Value | Period | Source | Attach to operator as |
|---|---|---|---|---|---|
| Tasmania TVS | Visitors / spend / nights | 1.404m / $3.791b / 12.91m | YE Mar 2026 | TT Snapshot | State context only |
| South | Visitors (multi-region) | 1.098m | YE Mar 2026 | TVS | PROXY for Hobart LGA operators |
| North | Visitors | 793k | YE Mar 2026 | TVS | PROXY Launceston |
| East Coast | Visitors; Jun STR occ | 445.6k; 44.1% | YE Mar 2026 / Jun 2026 | TVS / STR | PROXY Coles Bay–St Helens |
| West Coast | Visitors; STR | 216.7k; no data | YE Mar 2026 | TVS / STR | PROXY Strahan–Queenstown; occupancy UNKNOWN |
| Freycinet PWS | Visits | 287k | FY24–25 | PWS | PROXY Coles Bay operators |
| Port Arthur | Day visitors | 333,322 | FY24–25 | PAHSMA | PROXY Tasman operators |
| HBA | RPT pax | 2,821,811 | FY24–25 | BITRE | NOT visitors |
| Spirit | Pax | 398,814 | FY24/25 | TT-Line | Sea-arrival catchment |
| Cruise FY26 | Calls / pax | 97 / 164,021 | season | TasPorts | PROXY Hobart/Burnie/Port Arthur waterfront |
| Cruise 2023–24 spend | Direct onshore | $43m | 2023–24 | Cruise Action Plan | Do not attach to FY26 calls |

Municipality-level spend: **UNKNOWN**. SA2 visitor spend: **UNKNOWN**. Do not manufacture.

---

## What “opportunity” means before digital/AI tests finish

**Cannot yet say** “this cafe scores 72/100.” That would be invention.

**Can say (observed structure):**

1. **Official listing gap (industry, not firm):** TRA 6,490 tourism-related businesses vs ATDW 2,702 listings vs liquor 1,937. The unnamed remainder is the hunt set.
2. **Independents vs flags in the same catchment:** Salamanca Inn and Old Woolstore sit in the same South/Hobart demand proxy as MACq 01 / The Tasman / ibis Styles. If AI tests name only the flags, the independents become the first AI-gap candidates. **Not scored until tests land.**
3. **East Coast:** high annual visitors, winter STR 44.1%, no municipal spend, Saffire/Freycinet Lodge famous, other Coles Bay–Swansea F&B likely the digital/AI gap — **hypothesis until named rows exist.**
4. **West Coast:** 216.7k visitors and STR sample too thin to publish occupancy. Commercially invisible to the investor dashboard layer.
5. **Pass-through towns** (Oatlands, Campbell Town, Sorell, Triabunna): Tracer Linear East / Midland / Great Eastern Drive flow. Tourist share of AADT **UNKNOWN**. Business-level capture **UNKNOWN**.

---

## AI visibility rules in force

- Score 0 only after multiple relevant prompts.
- This model’s training memory is **not** an AI test of ChatGPT/Gemini.
- Tests being run: Google web results + Discover Tasmania features + Wikipedia presence, labelled by platform and date.
- Correlation (Wikipedia, ATDW, review volume) ≠ causation.

---

## Investment tiers (partial)

| Signal | Tier | Notes |
|---|---|---|
| Citadines ESP opened Aug 2026 | 3 | Operating new stock |
| DoubleTree opened Oct 2024 | 3 | Already open |
| Kangaroo Bay 155 rooms | 2 | Not approved |
| ERA 674 bedrooms approved not commenced | 2 | Not stock |
| Spirit IV/V + $493m Terminal 3 | 3 infrastructure | Not an operator |
| Short-stay 5% levy | 0 / policy | Not enacted |
| Named grant recipients | UNKNOWN pending hunt | |

---

## Verification

Status for all seed operators: **UNVERIFIED** on the ground. Checklist is being written (exists, open, signage, hours, booking advertised, Google correct, construction visible). Closed/broken listings are a first-class hunt, not an afterthought.

---

## Files

- `opp/hotels-named.md` — seed names
- `DEEP-PASS-ADDENDUM.md` — seats, Spirit, ownership, pipeline
- Harvest / digital / AI jsonl — in progress
- This report updates when scored rows exist

**Bottom line:** The product is a scored operator file. The seed names and the rules are locked. The first honest scores will be attached to these names and to the ATDW harvest — not to statewide averages.

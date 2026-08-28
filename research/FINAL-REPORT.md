# Tasmania Hotel & Visitor Economy Ecosystem
## Final research report (sourced layers compiled)

**For:** Alfin Mathew  
**Prepared:** 28 August 2026, Australia/Hobart  
**Rule:** No invented numbers. Every headline figure has a named official source. UNKNOWN means the dataset does not publish it.  
**Status:** Verified at state/region/gateway grain. Partial at named-business grain. Not a hotel-node census.

This is the compiled report. The six evidence layers sit beside it:

| Layer | File |
|---|---|
| Visitor demand (TVS / IVS / DoTS / cruise) | `01-visitor-demand.md` |
| Accommodation stock, occupancy, short-stay | `02-accommodation.md` |
| Airports, Spirit, cruise, Tracer | `03-gateways-transport.md` |
| TSA, jobs, leakage, tax | `04-economy-employment.md` |
| Attractions, events, capacity, sentiment | `05-attractions-events.md` |
| Dataset inventory and gap matrix | `06-data-inventory.md` / `06-gap-matrix.json` |
| Money-product split (TSA Table 9) | `bots/money.md` |

Research protocol (32-section Q-record) is the storage schema from this date forward. Worked example: **Q-VIS-001** in this chat. Records folder is being filled to the same form.

---

## 0. What this project is (and is not)

The defensible gap is **not another tourism dashboard**. Tasmania already measures visitors (TVS), domestic residents (DoTS), internationals (IVS), money and jobs (TRA SRTSA), hotel *performance* (STR sample), short-stay *listings* (CBOS), parks (PWS counters), and gateways (BITRE / TT-Line / TasPorts).

The gap is a **node-and-edge model** that can take a change at Node A and trace visitors, money, jobs and businesses at Nodes B, C and D.

Do **not** rebuild TVS, TSA or STR. Connect them.

### Series you must never add together

1. **TVS visitors** = interstate + international people leaving Tasmania on scheduled air and sea. **Excludes cruise and Tasmanian residents.**
2. **IVS internationals** are a different survey. IVS does **not** interview at Hobart. Do not add IVS 274,800 to TVS 1.404 million.
3. **DoTS** = Tasmanian residents (NVS ended December 2024; DoTS from 1 January 2025). Not TVS.
4. **Airport passengers** are two-way RPT (residents + visitors + return legs). HBA 2.82 million is **not** 2.82 million visitors.
5. **TRA 2024–25 SRTSA** (new sub-national model) must not be mixed with Tourism Tasmania’s still-quoted **2023–24 STSA** ($4.55b GSP / 50,800 jobs). The jobs drop to 32,025 is largely rest-of-Australia indirect stripped out, not a collapse.
6. **STR occupancy** and **Hospitality Tasmania occupancy** are different samples. Do not treat them as one series.
7. **PWS, PAHSMA, MONA, council estimates** are different counting systems.

---

## 1. System definition (clusters 1, 29–30)

**Include:** overnight and day visitors (interstate, international, intrastate); cruise as a *separate* flow; all accommodation types; attractions and events; F&B and retail; transport and gateways; booking platforms; suppliers; labour; government/funders; housing where it touches short-stay; visibility platforms.

**Exclude:** rebuilding official statistics; instantiating every Airbnb listing in v1; treating unnamed sampled visitors as person-nodes.

### v1 nodes (public / standard data only)

- 5 tourism regions + LGA / UCL / SA2
- Gateways: HBA, LST, DPO, Burnie, Spirit (Devonport–Geelong), cruise berths (Hobart, Burnie, Port Arthur)
- TVS origin markets (states, countries) — not persons
- ATDW product listings (named-business spine)
- Treasury liquor premises (1,936 as at 17 July 2026)
- PWS 14 reference sites (+ other parks as places without counts)
- Events Tasmania funded events
- Platform nodes: ATDW, Discover Tasmania, Google, Booking.com, Expedia, Airbnb, Vrbo, STR, AirDNA
- Government / regulator / funder nodes
- Companies only where ABR/ASIC match is clean

**Attributes, not extra nodes:** visitor segments, occupancy/ADR, TSA jobs and consumption.

**Do not instantiate every short-stay listing.** Treat short-stay as a stock node (CBOS) plus LGA counts.

### Edges v1 can actually carry

| Edge | Status | Source grain |
|---|---|---|
| ARRIVES_VIA / TRAVELS_TO (origin → region) | Observable as weights | TVS Analyser |
| ARRIVES_VIA (air vs Spirit) | Observed 90/10 | TVS Fast Facts YE Mar 2026 |
| STAYS_AT named hotel | Partnership-only | PMS / OTA / licensed STR census |
| BOOKS_THROUGH | Partnership-only | PMS / OTA |
| SPENDS_AT named merchant | Partnership-only statewide | Card spend (Hobart already licenses Spendmapp + CommBank iQ) |
| VISITS named park | Observed at 14 sites | PWS |
| EMPLOYS | Region totals only | TSA / Census |
| OWNS / OPERATES | Partial | ASIC for companies; trusts UNKNOWN |
| PAYS_COMMISSION_TO | Industry-typical rates only | Not Tasmania-measured |
| SUPPLIES / RECOMMENDS / REFERS_TO | Not measurable from public data | Interviews / POS / hotel recs |
| COMPETES_WITH / SUBSTITUTES_FOR | Qualitative (ERA: southern hotels at peak capacity) | No % substitution published |
| INFLUENCES_VISIBILITY_OF | Platform nodes exist; scores UNKNOWN | Google / OTA / ATDW |

---

## 2. Headline numbers (verified)

### Demand — Tasmanian Visitor Survey YE March 2026
Source: Tourism Tasmania / Roy Morgan Snapshot and Fast Facts. News 22 July 2026.  
https://www.tourismtasmania.com.au/news-and-events/news/ye-march-2026-data-now-available/

| Metric | Value | Notes |
|---|---|---|
| Visitors | **1.404 million** (+4.8%; 6.0% above YE Mar 2019) | Excludes cruise |
| Spend | **$3.791 billion** (+7.8%) | Record remains YE Mar 2023 $3.955b |
| Nights | **12.91 million** (+1.6%) | Record YE March |
| ALOS / ASPV / ASPN | **9.2 nights / $2,700 / $294** | |
| Interstate | **1.222 million** (≈87%); **$3.172b** | Record 12-month |
| IVS internationals (separate survey) | **274,800** (+10.1%); **$758.6m** (+36.2%) | Do not add to TVS |
| Holiday / VFR / business / conference | **52% / 28% / 14% / 4%** | Fast Facts |
| Victoria | 454,000 visitors; $847.2m; ALOS 6.6 | Largest by people |
| NSW | 328,000; **$913.4m** | Largest by spend |
| Queensland | 259,600 (record); $834.5m | Only top-3 past 2023 spend peak |
| USA (IVS) | 48,600 visitors | Top country by people |
| Hong Kong (IVS) | **$111.7m** | Top country by spend |
| China (IVS) | 31,800 (+58.9%) | |
| Regions visited (overlapping; sums exceed state) | South **1.098m**; North **793k** (record); NW **577.5k**; East Coast **445.6k**; West Coast **216.7k** | YE Mar 2026 |
| Quarters | Mar Q 2026 **494.3k** (record); Dec Q 2025 358.6k; Sep Q 2025 **243.9k** (trough); Jun Q 2025 307.4k | No monthly visitor table |
| Intrastate (DoTS, not TVS) | **1.820m** overnight trips ($1.150b); **4.53m** day trips (+5.0%) | |
| Cruise (TasPorts, not TVS) | FY26 season: **97** calls; **164,021** pax; 77,999 crew | 21 Oct 2025–26 Apr 2026 |

TVS sample n: UNKNOWN (only “more than 9,000 departing visitors per year”).

### Accommodation
No current statewide hotel-room census. ABS STA ended 2015–16.

| Metric | Value | Period | Source |
|---|---|---|---|
| Last ABS HMSA (15+ rooms) | 151 establishments; **6,863 rooms**; 18,842 bed spaces | Sep qtr 2015 | ABS STA |
| Greater Hobart hotels | **97 properties / 5,004 rooms** | as at ERA 1 Apr 2026 | ERA Advisory for City of Hobart |
| Hobart LGA rooms | **3,961 (79%)** | same | ERA |
| STR occupancy Tasmania | **65.9%** Jun 2026; **75%** YE | Jun 2026 | Tourism Tasmania / STR |
| STR occupancy Southern | **70.5%** Jun; **78%** YE | Jun 2026 | same |
| Peak STR occupancy | **88.4%** statewide | Feb 2026 | same |
| CBOS short-stay listings | **9,669** total; **4,719** whole-home | Q1 2026 | CBOS |
| Secondary residences | **4,750** statewide; Hobart LGA **725**; +52.5% vs late 2019 | Q2 2026 | CBOS via TasCOSS 14 Aug 2026 |
| AirDNA entire-place nights | YE Jun 2026 **1,006,700** (+4.8%) | YE Jun 2026 | TT / AirDNA |
| Caravan (2022 audit) | 70 parks; ~2,267 powered + 1,035 unpowered; 400+ campgrounds / ~6,000 sites | 2022 | TT / ERA plan Feb 2025 |

Largest Greater Hobart hotels (ERA): ibis Styles 296, Wrest Point 271 (Federal), Grand Chancellor 244, Old Woolstore 242, Crowne Plaza 241, Mövenpick 221, DoubleTree 206 (opened Oct 2024), The Tasman 152, Vibe 142, Best Western 141.

Federal Group is the concentrated owner-operator (Wrest Point, MACq 01, Henry Jones, Country Club, Saffire, Vantage). **The Tasman is Marriott-managed, Spirit Super owned, not Federal.** Citadines Elizabeth Street Pier opened August 2026 (98 studios). Adina Hobart 48 rooms due H2 2026.

ERA: Southern hotels are at or near capacity in peak summer; short-stay is peak supply in Hobart LGA. **No published % substitution.** No official Hobart→Richmond/Cambridge spillover statement. Statewide 2025–26 room stock: **UNKNOWN**.

### Gateways and movement

| Metric | Value | Period | Source |
|---|---|---|---|
| Hobart Airport RPT | **2,821,811** (dom 2,801,784 + int 20,097) | FY 2024–25 | BITRE via Wikipedia compilation (XLSX download failed this session) |
| HBA operator line | 2.8 million; **>60%** of travellers to the state | FY 2024–25 | Hobart Airport / DITRDCA |
| HBA rolling 12-month | first time **over 2.9 million** | as at Mar 2026 | COO via Pulse 18 Apr 2026 |
| Launceston Airport | **1.435 million** (BITRE 1,433,462) | FY 2024–25 | APAC / BITRE |
| Devonport Airport | **135,855** | FY2025 | TasPorts AR |
| Spirit passengers | **398,814** (vs 419,349 FY24; record 450,012 FY23) | FY 2024/25 | TT-Line AR |
| Spirit vehicles | **200,403** FY24; FY25 **UNKNOWN** | | TT-Line |
| Mode of departure (TVS) | **90% air / 10% sea** (Spirit; excludes cruise) | YE Mar 2026 | Fast Facts |
| HBA / LST of air | Fast Facts prints HBA **66%**, LST **30%** (likely of air) | YE Mar 2026 | Fast Facts |
| Sea visitors with own vehicle | **91%** | Access Strategy 2040 | Tourism Tasmania |
| Airline seats, seven major inbound routes | **4.92 million** | FY 2024–25 | Fast Facts citing BITRE |
| HBA international 2025–26 | seasonal **Air NZ Auckland only**; 0.7% of HBA | | BITRE / operator |
| Cruise FY26 | 97 calls (−29.8% vs 131); Hobart 64 / 103,266 pax; Burnie 19 / 26,167; Port Arthur 11 / 28,296 | season 21 Oct 2025–26 Apr 2026 | TasPorts |
| Geelong | Victorian terminal since 23 Oct 2022; new ships due **Oct 2026** | | TT-Line |

**Tourism Tracer (2016 GPS; 472 of ~1,000 tourists; eight itineraries — not a live feed):** Linear East 51% HBA→LST, 28% LST→HBA, 13% HBA→HBA. North Focus 77% LST in/out, 20% Spirit. Big Tour 52% Spirit, 38% HBA. Open-jaw 18%. Longer stay → Big Tour. **% remaining mainly in Hobart / mean regions visited: UNKNOWN** (not printed). Hire-car / camper / coach TVS %: UNKNOWN (Analyser only).

### Economy — TRA State and Regional TSA 2024–25 (use this, not old STSA)

| Metric | Value | Share of Tasmania |
|---|---|---|
| Tourism consumption | **$5.402 billion** | |
| Direct GSP | **$2.097 billion** | **4.74%** |
| Total in-state GSP (direct+indirect) | **$3.508 billion** | **7.92%** |
| Direct GVA | $1.815 billion | 4.39% |
| Total in-state GVA | $3.102 billion | 7.51% |
| Direct jobs | **20,949** | **6.74%** |
| Total in-state jobs | **32,025** | **10.31%** |
| Direct net taxes on products | **$282 million** | not a GST incidence study |
| Leakage of TAS demand to rest of Australia | **$960m GVA; 6,051 jobs** | ROA |
| Tourism Tasmania appropriation | $37.208 million FE | FY 2024–25 |
| Hobart & South vs regional consumption | **$2.713b vs $2.689b** | almost 50/50 |

Old STSA 2023–24 still quoted by Tourism Tasmania: $4.55b GSP; 50,800 jobs; 15.6%. **Do not add to 2024–25.**

**Per $100 of TSA consumption (Table 9, FY 2024–25):**

| Product | $ |
|---|---|
| Long-distance passenger transport | 20.12 |
| Takeaway and restaurant meals | 13.67 |
| Accommodation services | 10.32 |
| Food, alcohol and beverages (retail) | 10.27 |
| Fuel / vehicle repair | 9.74 |
| Shopping, gifts, souvenirs | 7.38 |
| Vacation-home rent (actual+imputed) | 7.15 |
| Travel agency / information | 6.19 |
| Recreation, culture, gambling | 5.06 |
| Motor vehicle hire | 2.97 |

Hotel-level P&L, OTA commission *leaving Tasmania*, B2B supplier graphs, parks fee revenue, GST/payroll-tax tourism incidence, TVS itemised spend: **UNKNOWN** at node grain.

### Attractions and events (do not mix series) — FY 2024–25 unless noted

| Place | Count | Source |
|---|---|---|
| Salamanca | “almost 800,000 annually” (no FY tag) | City of Hobart |
| kunanyi / Mt Wellington | 500,000 estimate; 700,000 projected | council / state |
| MONA Moorilla admissions | **354,000** (+8%; 15% below pre-COVID) | ABC citing company accounts, 5 Jun 2026 |
| MONA “state visitor figures” | **330,000** (3rd behind Salamanca and kunanyi) | ABC 15 Nov 2025 |
| Port Arthur day visitors | **333,322** (flat vs 333,068; below 357,411 in 2018–19) | PAHSMA AR 2024–25 |
| Freycinet | **287,000** (+2%) | PWS reference sites |
| Cradle Mountain (Dove Lake) | **268,000** (−1%) | PWS — Dove Lake, not whole park |
| Tasman Arch | 145,000 | PWS |
| Gordon River | 99,000 (YE Mar 2025 TVS, interstate/overseas only) | TVS via PWS table |
| Maria Island | **74,000** (+39%, record) | PWS |
| Three Capes | 13,000; cap **48/day** | PWS |
| Overland | 11,000; independent cap **34/day** (1 Oct–31 May) | PWS |
| 13-site PWS total (ex Mount Field) | **1.211 million** (+2%) | PWS |
| Dark Mofo 2025 unique audience | **119,196** (interstate 49,298) | official / Premier |
| Dark Mofo economic benefit | “over $67 million” | Premier |
| Dark Mofo hotel-nights | **UNKNOWN** | |
| Taste of Summer 2025–26 | >98,000 | official |
| MONA FOMA | cancelled 2024 | |
| Freycinet/Cradle general-entry people cap | **UNKNOWN** | shuttle: build 2026, open 2027 |
| Resident sentiment | **55%** agree tourism makes community a better place (South **48%**, North 65%, NW 58%) | EMRS / TT Feb 2026, n=1,000 |
| Top cited problem | housing/Airbnb **31%** of those citing problems | same |

---

## 3. Forty-cluster answerability

**Verified now (public official data):** 5 origin/demand at state and source-market grain; 6 purpose mix (not behaviour); 7 gateway volumes and 90/10 air/sea; 11 named attraction counters for ~14 parks + PAHSMA + MONA (two series); 19 jobs and GSP at state/region via TSA; 20 fiscal only as net taxes on products + agency appropriations; 21 intrastate via DoTS; 22 event *attendance* for a few events, not hotel-nights; 23 quarterly seasonality (not monthly); 24 short-stay listing stock (not hotel substitution %); 25 carrying capacity only where a published cap or official overcrowding statement exists; 27 dataset inventory (this report); 29–30 v1 node/edge design.

**Partial:** 2 accommodation (Hobart rooms yes; statewide stock no); 3–4 hotel competition/ownership (Federal cluster + a few named properties; not every hotel); 8 itineraries (Tracer 2016 only); 9 transport mode (air/sea yes; hire-car % no); 10 Spirit vehicles FY25 unpublished; 12–13 F&B/retail as TSA products not merchants; 16 $100 hotel as national benchmark only, not Tasmania P&L; 17 visitor money journey at TSA product grain, not trip-path; 32–33 simulation at state identity (`nights ≈ visitors × 9.2`) not hotel-node.

**Not publicly answerable (needs partnership or primary collection):** named STAYS_AT; OTA channel mix per hotel; restaurant referral from a hotel; supplier graphs; visibility scores; live GPS itineraries; establishment employment; trust ownership; statewide visitor-flagged card spend outside Hobart LGA; “what happens to Hotel B when Hotel A drops rate.”

That last set is exactly section 40: the questions that prove whether the *graph* is valuable. v1 can answer origin → region → gateway → TSA money. v1 **cannot** yet answer “where does a MACq 01 guest eat.”

---

## 4. Highest-value next dataset

**Collect / license statewide visitor-vs-resident card spend at SA2 × merchant category.** Hobart already buys Spendmapp + CommBank iQ. That is the shortest path from “TSA product mix” to named-place SPENDS_AT edges.

Runner-up: **licensed STR property census** for the hotel spine (rooms, brand, location) — not another occupancy dashboard.

Third: **PMS/OTA partnership** with a small set of Hobart and regional hotels for STAYS_AT and channel mix.

Tourism Tracer is 2016. It is a method proof, not a current feed.

---

## 5. First model rules that are actually supported

**RULE-VIS-001**  
`tvs_nights ≈ tvs_visitors × 9.2`  
Grain: state, YE Mar 2026. Confidence 4. Does not allocate to hotels.

**RULE-VIS-002**  
`tvs_spend ≈ tvs_visitors × 2700` (or nights × 294)  
Grain: state. Confidence 4. Identity, not a behavioural elasticity.

**RULE-GAT-001**  
TVS visitors arrive/depart ~90% air / 10% Spirit. Cruise is a separate layer. Confidence 5 on the TVS split.

**RULE-ECO-001**  
$100 TSA consumption → $20.12 long-distance transport, $13.67 meals, $10.32 rooms (FY 2024–25 Table 9). Confidence 5 as an accounts identity. Not a visitor-budget survey.

**RULE-ECO-002**  
Do not use old STSA 50,800 jobs with new SRTSA consumption. In-state jobs in the 2024–25 model are 32,025. Confidence 5 on the warning.

**RULE-ACC-001**  
Greater Hobart hotel rooms 5,004, 79% in Hobart LGA (ERA Apr 2026). Statewide rooms after 2015: no official census. Confidence 5 Hobart / 1 statewide.

**SIM-VIS-001 (illustrative, state grain only)**  
+10% TVS visitors, ALOS and ASPV held constant → ~140,400 extra visitors, ~1.29 million extra nights, ~$379 million extra TVS spend. Does **not** say which hotels, restaurants or regions. That allocation is the graph that does not yet exist.

---

## 6. Q-record standard (from 28 Aug 2026)

Every future finding is a 32-section record: question, sources, facts, entities, relationships, money/visitor flow, causal rule, simulation, validation, confidence 1–5, database table.

IDs: `Q-VIS` `Q-ACC` `Q-HOT` `Q-GAT` `Q-MOV` `Q-ATT` `Q-EVT` `Q-ECO` `Q-SST` `Q-SYS` `Q-CAP`.

Worked example already delivered: **Q-VIS-001**.

Bots assigned: TasDemand, TasStay, TasMove, TasMoney, TasPlace, TasGraph.

---

## 7. Bottom line

Tasmania does **not** lack visitor statistics. It lacks joins.

v1 can be stood up now from ATDW + TVS Analyser + liquor licences + SRTSA + PWS + gateway counts. That graph will answer origin, region, gateway, money-at-accounts-grain, and park counters.

It will **not** answer the section-40 proof questions until card spend (statewide), a hotel census, and a handful of PMS/OTA partnerships exist.

That is the accurate status of the research as at 28 August 2026.

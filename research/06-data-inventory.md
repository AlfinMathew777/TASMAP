# Tasmania tourism measurement stack — data inventory and connectability audit

**Prepared for:** Alfin Mathew  
**Date:** Friday 28 August 2026 (Hobart, AEST / UTC+10)  
**Purpose:** Document what existing Tasmanian and national tourism datasets actually publish, so a node-level ecosystem graph can *connect* them rather than rebuild official statistics.  
**Method:** Official product pages, methodology notes and current releases were checked on 28 August 2026. Capabilities not stated on those pages are marked **not verified** or **not published**. This audit does **not** invent dataset grain, identifiers or edges.

**Strategic frame (Alfin’s 40 clusters):** The Master Research Questions (28 Aug 2026) are numbered **1–40**. This inventory maps datasets to those clusters only where the product’s published grain actually supports an answer. Clusters 27–40 (data already available, missing data, graph design, simulation, privacy) are meta-questions; they are answered by the gap matrix, not by any single survey.

---

## How to read this inventory

| Field | Meaning |
| --- | --- |
| Official name | Exact product name on the owner’s site |
| URL | Canonical page checked |
| Latest release / cadence | What was live on 28 Aug 2026 |
| Spatial grain | Finest geography the product *publishes*, not what a modeller might wish |
| Entity grain | Visitor / region / business / unnamed / gateway |
| Graph role | Node table, edge table, or attribute on another node |
| Access | Public / request / paid / confidential |
| Clusters | Alfin sections 1–40 the product can actually inform |
| Limitations | Double-count, sample, coverage, series-break risks |

**Graph rule used throughout:** a source is a **node table** only if it can name a stable entity (a hotel, park, airport, town, platform, agency). It is an **edge table** only if it can join two named (or stably coded) entities. Sample surveys of unnamed visitors are **attributes or flow weights**, not visitor nodes.

---

## Cross-cutting double-count and comparability rules

These apply to almost every visitor-volume question (clusters 5, 7, 8, 10, 21, 23).

1. **TVS vs TRA domestic/international surveys.** Tourism Tasmania treats the Tasmanian Visitor Survey as the primary source for *interstate and international visitors to Tasmania*. TRA’s NVS (to Dec 2024) / DoTS (from Jan 2025) and IVS are the nationally comparable sources. They will not match TVS. Snapshot notes explicitly tell users not to treat small estimates as a census.
2. **NVS ended; DoTS started 1 January 2025.** TRA states NVS and DoTS are **not directly comparable**. DoTS back-casts exist from 2019; TRA and state tourism offices warn users to refresh history from the latest release. Any graph that mixes pre-2025 NVS with 2025+ DoTS as one series is invalid.
3. **TVS “total visitors” vs cruise.** Historical Tourism Tasmania snapshots state total visitors are interstate + international, **excluding Tasmanians and cruise ships**. TasPorts cruise pax are a separate flow. Adding TVS visitors to TasPorts cruise passengers without a rule double-counts anyone who both cruises and later departs via airport/Spirit, and under-counts cruise-only day visitors who never enter TVS.
4. **TVS excludes Tasmanians.** Intrastate (cluster 21) comes from TRA domestic statistics, not TVS. Snapshot YE Mar 2026 reported 4.53 million trips by Tasmanians around the state from the TRA stream.
5. **Airport passengers ≠ visitors.** BITRE and airport operator figures are two-way RPT movements (arrivals + departures, residents + visitors + transfer). They cannot be used as a visitor census.
6. **IVS does not interview at Hobart.** Tourism Tasmania’s snapshot methodology note: since 2023 IVS samples ~30,000 departing travellers at **eight international airports, not including seasonal flights from Hobart**. Tasmania international estimates in IVS are stopover/state-of-stay modelled, not a Hobart departure lounge sample.
7. **Spend concepts are not interchangeable.** TVS spend = what interviewed departing visitors say they spent *in Tasmania*. IVS spend-in-Australia is allocated to regions by TRA’s regional expenditure model (whole-trip spend, not stop-level). TSA “tourism consumption” is a national-accounts construct. Card-spend products measure merchant transactions, not visitor trips.
8. **STR vs AirDNA listing overlap.** Tourism Tasmania’s accommodation reports state both are samples, neither is 100% of stock, **duplication of listings across commercial and short-stay datasets can occur**, West Coast commercial occupancy is often unpublished due to insufficient STR participation, and VFR/shack nights are out of scope.
9. **TSA 2024–25 model break.** TRA replaced separate STSA and RTSA models with one sub-national TSA for 2024–25. Comparisons with previously published STSA/RTSA “should be used with caution.” Tourism Tasmania’s visitor-data page still cited TSA 2023–24 jobs (50,800) against YE Dec 2025 TVS visitors — mixed vintages.

---

## 1. Tasmanian Visitor Survey (TVS)

- **Official name:** Tasmanian Visitor Survey (TVS); public outputs: Tasmanian Tourism Snapshot / Visitor Data Snapshot, Fast Facts, TVS Analyser (also branded “Tasmanian Visitor Data” dashboard).
- **Owner:** Tourism Tasmania. Fieldwork: Roy Morgan Research.
- **URL:** https://www.tourismtasmania.com.au/research-and-insights/visitor-data ; analyser https://www.tvsanalyser.com.au/ ; YE Mar 2026 release note https://www.tourismtasmania.com.au/news-and-events/news/ye-march-2026-data-now-available/
- **Latest release / cadence:** Year ending March 2026 published **22 July 2026**. Quarterly snapshots; analyser updated with the same cycle. Interviews continuous; estimates rolling 12-month.
- **What it measures:** Exit-survey profile of characteristics, travel behaviour and expenditure of **interstate and international visitors leaving Tasmania**. Sample **more than 9,000 departing visitors per year**. Interviews at the state’s **four main airports** and the **Spirit of Tasmania terminal**.
- **Spatial grain:** State; Tourism Tasmania tourism regions (filterable in analyser: origin, demographics, activities, **regions visited**). Not business address. Not SA1.
- **Entity grain:** Unnamed sampled visitors, weighted to a visitor population. Not a person register.
- **Graph role:** **Attribute / flow-weight table**, not a visitor-node census. Can instantiate **origin-market nodes** (states, countries) and **weighted TRAVELS_TO / SENDS_VISITORS_TO edges** at region grain. Cannot name hotels, restaurants or booking platforms.
- **Access:** Public snapshots, Fast Facts, analyser. Microdata not published. Confidence-interval tables referenced on Tourism Tasmania research pages.
- **Clusters:** 1 (system totals), 5 (origin/demand), 6 (segments), 7 (entry mode at airport vs Spirit), 8 (regions visited — not GPS paths), 10 (Spirit as mode, not TT-Line ops), 11 (activities as survey items, not named POIs unless listed in the questionnaire — **named POI list not verified here**), 12–13 (spend categories, not merchants), 15 (accommodation *type*, not OTA), 17 (trip spend in TAS), 21 (no — Tasmanians excluded), 22 (events as activity if asked), 23 (seasonality via quarter), 25–26 (volume pressure at region grain), 27, 37.
- **Limitations:** Sample error; estimates **under 5,000** to be treated with caution; change ≤2% shown as steady. Excludes Tasmanians. Cruise generally excluded from headline visitor totals. Cannot identify STAYS_AT a named hotel. TVS spend will not equal TSA consumption or card spend.

**Headline figures the owner published (YE Mar 2026, TVS unless noted):** 1.404 million visitors (+4.8%); $3.791 billion spend (+7.8%); 12.91 million nights (+1.6%); ALOS 9.2 nights; ASPV about $2,700; interstate 1.222 million (record); international spend $758.6 million (+36.2%). Intrastate 4.53 million trips is TRA, not TVS.

---

## 2. National Visitor Survey (NVS) — historical

- **Official name:** National Visitor Survey (NVS).
- **Owner:** Tourism Research Australia (Austrade).
- **URL:** https://www.tra.gov.au/en/about-us/methodology/national-visitor-survey-methodology
- **Latest release / cadence:** Final NVS publication was **December 2024 reference period, released 26 March 2025**. Quarterly while live. Monthly NVS ceased after December 2023.
- **What it measured:** Travel by Australian residents aged 15+ (domestic overnight, day trips, outbound). CATI, random digit dialling; 2024 sample about 60,000 (down from 120,000 target). 70+ questions: destination, purpose, transport, activities, spend, accommodation, party, demographics.
- **Spatial grain:** National, state, tourism region; LGA profiles used multi-year averages. Spend collected for whole journey; regional spend **modelled**.
- **Entity grain:** Unnamed sampled residents / trips.
- **Graph role:** Historical **attribute/flow** only. Do not splice onto DoTS.
- **Access:** Historical TRA publications; TRA Online (paid) for custom tables; Statsline (first 2 hours free, then $330/hour incl. GST).
- **Clusters:** Historical 5, 6, 8, 13, 17, 21, 23. Current operations: **none** (replaced).
- **Limitations:** Series break 2018/19 (100% mobile). Falling sample 2022–24. **Do not compare NVS to DoTS.** Tasmania subsample is small relative to NSW/VIC/QLD.

---

## 3. Domestic Tourism Statistics (DoTS) — NVS successor

- **Official name:** Domestic Tourism Statistics collection (DoTS).
- **Owner:** TRA.
- **URL:** https://www.tra.gov.au/en/about-us/changes-to-the-australian-resident-tourism-statistics-collection-in-2025 ; domestic results listed under TRA Tourism statistics.
- **Latest release / cadence:** First release late June 2025 (March quarter 2025). Ongoing **quarterly**. Tourism SA notes a March 2026 release covering Apr 2025–Mar 2026 with back-cast 2019–2024. TRA also lists **Domestic mobility data** and **Domestic regional mobility data** as separate products — Tasmanian SA2 coverage **not independently verified** in this audit.
- **What it measures:** Australian-resident tourism using **face-to-face + online interviews (about 32,000/year per TRA methodology page) combined with large-scale mobile-phone mobility (TRA cites >5 billion mobility points/day)**. Survey content “largely unchanged” from NVS.
- **Spatial grain:** TRA says modelling uses mobility to improve geographic detail. Public state-level results are confirmed. Regional/purpose breakdowns: **state offices warn some early back-cast releases were state-only without regional or purpose splits** — confirm in the latest TRA table before using region edges.
- **Entity grain:** Unnamed trips + modelled mobility counts. Not device-level public data. Not business nodes.
- **Graph role:** **Flow weights** TRAVELS_TO / SENDS_VISITORS_TO at whatever geography TRA publishes; mobility products *may* support finer TRAVELS_TO later if licensed. Not visitor nodes.
- **Access:** Public quarterly summaries; TRA Online (paid) for custom IVS/DoTS tables. Spend in TRA Online “can only be used at the national level.”
- **Clusters:** 5, 6, 8, 9 (mode if published), 13, 17, 21 (intrastate — this is the source Tourism Tasmania uses), 23, 27, 38 (mobility is closer to near-real-time than NVS was; public cadence is still quarterly).
- **Limitations:** New collection; back-cast volatility in smaller states (TRA TSA notes). DoTS TAS visitor numbers will differ from TVS. Mobility is modelled/aggregated, not a GPS track of named tourists.

---

## 4. International Visitor Survey (IVS)

- **Official name:** International Visitor Survey (IVS).
- **Owner:** TRA.
- **URL:** Methodology https://www.tra.gov.au/en/about-us/methodology/international-visitor-survey-methodology ; results https://www.tra.gov.au/en/tourism-statistics/international-tourism-results
- **Latest release / cadence:** **Year ending March 2026** on the results page. Quarterly. Sample about 30,000 departing interviews/year since 2023 (was about 40,000 pre-COVID). Languages: English, Japanese, Mandarin, Korean. Weighted to Department of Home Affairs / ABS Overseas Arrivals and Departures.
- **What it measures:** International visitors’ travel *within Australia*: trips, nights, spend in Australia vs total spend (total includes offshore airfares etc.).
- **Spatial grain:** National, state/territory, tourism region (stopovers). Regional spend is **modelled** (whole-trip spend allocated), not collected per stop.
- **Entity grain:** Unnamed sampled departing visitors.
- **Graph role:** Origin-country nodes + weighted SENDS_VISITORS_TO Tasmania (state/region). Not hotel nodes.
- **Access:** Public summaries; TRA Online paid; Statsline.
- **Clusters:** 5, 6, 7 (state of arrival / airport of departure in weighting — not Hobart interviews), 8, 13, 17, 23, 27, 37.
- **Limitations:** **Hobart is not an IVS interview airport.** Tasmania estimates rest on visitors who stop in TAS but are interviewed elsewhere, plus OAD weighting. High relative standard error on small TAS cells (TRA’s own CI table: 100,000 visits ±9.9%; nights/spend CIs much wider). COVID imputation Mar 2020–mid 2022. Philippines/Vietnam split from Other Asia from 2023 (back-cast 2023 only).

**National IVS YE Mar 2026 (TRA):** 8.5 million international trips to Australia; spend in Australia figures on TRA page. **Tasmania international spend $758.6 million in YE Mar 2026 is a Tourism Tasmania/TVS figure**, not automatically the IVS TAS cell — do not substitute one for the other.

---

## 5. State and Regional Tourism Satellite Account (TRA)

- **Official name:** State and Regional Tourism Satellite Account (SRTSA). From the **2024–25** release this is a **single sub-national TSA model** replacing the former separate **State Tourism Satellite Account (STSA)** and **Regional Tourism Satellite Account (RTSA)**.
- **Owner:** TRA (uses ABS National TSA, Labour Accounts, Census, State Accounts, DoTS, IVS).
- **URL:** https://www.tra.gov.au/en/tourism-industry-analysis/state-and-regional-sta  
  Older STSA page still exists: https://www.tra.gov.au/en/tourism-industry-analysis/tourism-satellite-accounts/state-tsa  
  Tourism Tasmania pointer: https://www.tourismtasmania.com.au/research/reports/satellite-accounts/ (may lag the 2024–25 rename).
- **Latest release / cadence:** **2024–25**, annual. State time series back-cast 2018–19 to 2024–25; tourism-region series for 2023–24 and 2024–25. Five TAS region workbooks: East Coast; Hobart and the South; Launceston and the North; North West; West Coast.
- **What it measures:** Tourism consumption, output, GVA, GSP/GRP, **tourism filled jobs** (direct and indirect). New model reallocates *indirect* impacts to where production occurs (not where the visitor spent), and reports “rest of Australia” indirect separately. TAS 2024–25: tourism consumption **$5.4 billion** (+0.8%); direct tourism GSP **$2.1 billion** (+1.0%); indirect GSP **$1.4 billion**; direct filled jobs **20,900** (−1.4%); total filled jobs **32,000** (−0.2%). Hobart and the South consumption +2.7%; other TAS regional areas −1.1%. Two TAS regions had GRP decline; four had direct jobs decline (TRA text).
- **Spatial grain:** State; 76 Australian tourism regions (5 in Tasmania). Not LGA in the TRA SRTSA workbooks (LGA tourism value on economy.id is a **different model** — NIEIR — see dashboards).
- **Entity grain:** Unnamed regional economy. Not businesses.
- **Graph role:** **Attributes** on Region nodes (consumption, GSP, jobs). Can support DEPENDS_ON / EMPLOYS at *region* grain as modelled totals, not edges to firms.
- **Access:** Public Excel + dashboards on TRA site.
- **Clusters:** 1, 13, 17, 19 (region jobs), 20 (taxes only as TSA net taxes, not ATO), 25, 26, 27, 31 (only as accounting identities, not causal micro links).
- **Limitations:** Modelled; volatile for small regions; **not comparable to pre-2024–25 STSA/RTSA** without using TRA’s back-cast. Direct+indirect jobs will not match ABS Labour Force “Accommodation and Food Services” headcount. Tourism Tasmania still quoting 2023–24 jobs (50,800 total) on the visitor-data page — different vintage and likely old-model total.

---

## 6. Regional TSA — status

- **Official name:** Now folded into **State and Regional Tourism Satellite Account 2024–25** (above). Historical product name: Regional Tourism Satellite Account (RTSA), previously prepared with Deloitte for TRA.
- **Do not treat “Regional TSA” as a separate live collection.** Use the five TAS region xlsx files on the 2024–25 SRTSA page.
- **Not the same as:** economy.id / NIEIR “tourism value” at LGA (e.g. Hobart City 2024/25 total tourism sales $1,514.4m, value added $757.6m) or REMPLAN tourism modules.

---

## 7. ABS — arrivals, labour, census occupations, business counts

Treat as **four products**, not one.

### 7a. Overseas Arrivals and Departures (OAD)

- **Official name:** Overseas Arrivals and Departures, Australia (formerly 3401.0).
- **Owner:** ABS. Source admin data: Department of Home Affairs.
- **URL:** https://www.abs.gov.au/statistics/industry/tourism-and-transport/overseas-arrivals-and-departures-australia/latest-release
- **Latest / cadence:** **June 2026** monthly. Short-term visitor arrivals by **intended state of stay**.
- **Grain:** National; state of stay (Tasmania 5,100 short-term visitor arrivals in June 2026, +2.2% on June 2025). Not airport of TAS landing in the state table cited. Not visitor activities.
- **Graph role:** Attribute on Tasmania / month; calibrates IVS weights. Not visitor nodes.
- **Access:** Public.
- **Clusters:** 5, 7 (partial — intended state, not gateway), 23.
- **Limitations:** Intended address, not itinerary. Residents returning are not tourists. Does not equal TVS international visitors (different definition, period, and TVS is rolling 12-month exit interviews).

### 7b. Labour Force — hospitality industry

- **Official name:** Labour Force, Australia, Detailed (industry by state); plus ABS **Quarterly Tourism Labour Statistics** (tourism *ratios* from TSA × Labour Account).
- **Owner:** ABS.
- **URLs:** Labour Force detailed https://www.abs.gov.au/statistics/labour/employment-and-unemployment/labour-force-australia-detailed ; Quarterly Tourism Labour Statistics https://www.abs.gov.au/statistics/economy/national-accounts/quarterly-tourism-labour-statistics/latest-release (latest seen: March 2026; previously 5249.0.55.005).
- **Grain:** State × ANZSIC division (Accommodation and Food Services is Division H) for Labour Force; tourism filled jobs at **national** (and TSA-derived) for the quarterly tourism labour product. **Not hotel payroll.**
- **Graph role:** Attribute on State / industry. EMPLOYS edges only as region totals.
- **Access:** Public.
- **Clusters:** 19, 26.
- **Limitations:** Division H ≠ “tourism employment.” Includes local residents eating out. Sampling error at TAS × industry is material. Third-party republishers (e.g. CEIC) show TAS A&FS part-time (12,885 persons, Feb 2026) — use ABS cubes, not resellers, as the authority.

### 7c. Census of Population and Housing — tourism occupations

- **Official name:** Census of Population and Housing (2021; 2026 Census enumeration occurs in 2026 — **2026 occupation outputs were not yet a published tourism product on 28 Aug 2026**).
- **Owner:** ABS.
- **URL:** https://www.abs.gov.au/census
- **Grain:** SA1/SA2/LGA × ANZSCO occupation (waiters, chefs, kitchenhands, hotel service managers, etc.) and ANZSIC industry of employment. Place of work vs place of usual residence.
- **Graph role:** Attribute on Town/LGA (labour pool). Not a current employee register.
- **Access:** Public TableBuilder / Community Profiles.
- **Clusters:** 19, 1, 26.
- **Limitations:** Five-yearly; 2021 is stale for 2026 operations. Place of work is not a named hotel.

### 7d. Counts of Australian Businesses, including Entries and Exits (CABEE)

- **Official name:** Counts of Australian Businesses, including Entries and Exits.
- **Owner:** ABS (frame from ABR/ATO GST).
- **URL:** https://www.abs.gov.au/statistics/economy/business-indicators/counts-australian-businesses-including-entries-and-exits/latest-release
- **Latest / cadence:** Release covering **July 2022 – June 2026** was live on the “latest release” URL when checked. Annual. National: 2,814,778 actively trading businesses at 30 June 2026.
- **Grain:** State × ANZSIC (Accommodation and Food Services countable). Employment-size and turnover bands. **Not a named list of hotels.** economy.id Tasmania republishes: **2,444** Accommodation and Food Services businesses in Tasmania (2025 column on that page) and **44,115** total TAS businesses in 2025 — treat as ABS-derived, confirm in the ABS cube before locking a node count.
- **Graph role:** Attribute (stock of businesses by industry/size). Cannot instantiate hotel nodes.
- **Access:** Public.
- **Clusters:** 2 (counts only), 12 (F&B counts only), 18 (counts), 19, 24 (not short-stay dwellings), 27.
- **Limitations:** GST-registered entities, not establishments. Multi-location firms count poorly. Short-stay hosts often invisible. TRA’s **Tourism businesses in Australia** (https://www.tra.gov.au/en/tourism-industry-analysis/tourism-businesses-in-australia) is the tourism-characteristic/connected cut of the same register — still unnamed.

**National TSA (ABS, not TRA state):** Tourism Satellite Account, 2024–25 FY, released 17 Dec 2025, https://www.abs.gov.au/statistics/economy/national-accounts/tourism-satellite-account/latest-release — national GDP/jobs/consumption only. Formerly cat. 5249.0.

---

## 8. STR / CoStar hotel performance (paid)

- **Official name:** STR (CoStar Group) hotel performance / STR Benchmark; Tourism Tasmania public cut: **Tasmanian Accommodation Report** (commercial section).
- **Owner:** STR / CoStar. Tourism Tasmania licenses a **state/region aggregate** for monthly publication.
- **URLs:** CoStar/STR https://www.costar.com/products/str-benchmark ; Tourism Tasmania visitor data (accommodation performance) https://www.tourismtasmania.com.au/research-and-insights/visitor-data/ ; monthly PDFs under `/siteassets/documents/accomodation-reports/` (e.g. December 2025; **April 2026** report also published).
- **Latest / cadence:** STR collects daily/weekly/monthly from participating hotels globally (STR states about 94,000 hotels / 12 million rooms worldwide). Tourism Tasmania **monthly**. Latest TAS public pack seen: **April 2026**.
- **What public TAS reports actually publish:** Commercial occupancy (and related demand indicators) compiled by STR from **opt-in** operators: hotels, motels, lodges, holiday parks, **primarily properties with more than 10 rooms**. Regional figures only when the mix is representative. **West Coast: insufficient participation for occupancy reporting.**
- **What STR does *not* publish publicly:** Individual hotel, brand or company figures. STR FAQs: “We do not release individual hotel, brand or company-specific data.”
- **Census vs performance:** STR maintains a hotel **census/inventory** used inside CoStar. A destination or industry-partner licence can access inventory and pipeline that Tourism Tasmania’s PDF **does not** reprint. **This audit did not obtain a CoStar TAS census extract; do not invent a Tasmania room-count from STR.**
- **Spatial grain (public TAS):** State and tourism regions (West Coast often suppressed).
- **Entity grain (public):** Unnamed participating supply. **Paid/licensed:** property-level performance for *that property’s authorised users*; aggregated competitive sets; inventory for licensed destinations.
- **Graph role:** Public reports = **attributes on Region**. Licensed census = potential **Hotel nodes** (name, rooms, class, location). Licensed property performance = **attributes on Hotel**, not public edges.
- **Access:** Paid (STR/CoStar). Public: Tourism Tasmania monthly PDFs (aggregates only). Operators opt in via STR (TAS reports name a local STR contact; details withheld — contact STR directly).
- **Clusters:** 2 (capacity/occupancy at region if licensed census used), 3 (competition via compsets — confidential), 16 (hotel revenue metrics if participating), 23, 24 (commercial vs short-stay split at region), 26, 27.
- **Limitations:** Sample not census of all rooms. >10 rooms bias. Holiday parks mixed with hotels. Duplicates with AirDNA. Cannot build STAYS_AT from the public PDF.

---

## 9. AirDNA / Transparent / similar short-stay (paid)

- **Official name used in Tasmania:** **AirDNA** (Airbnb + Vrbo entire-place listings). Tourism Tasmania does **not** cite Transparent, Key Data or similar as a current source. Those vendors exist globally; **no TAS government publication checked in this audit uses them.**
- **Owner:** AirDNA. Public cut: Tourism Tasmania monthly accommodation report, short-stay section.
- **URL:** Same Tourism Tasmania accommodation reports as section 8.
- **Latest / cadence:** Monthly in TAS reports. AirDNA’s own dashboards are commercial, continuously updated.
- **What TAS reports publish:** Entire-place listings (kitchen, bathroom, bedrooms). **Demand = booked nights** (preferred over occupancy because listings enter/leave). April 2026 report: 87.9k short-stay nights booked in April 2026 (as stated on that report page).
- **Spatial grain (public):** State and regions.
- **Entity grain:** AirDNA’s commercial product is listing/property-level for subscribers. Public TAS output is **unnamed regional booked nights**.
- **Graph role:** Public = region attributes. Paid AirDNA = potential ShortStayListing nodes + occupancy attributes. Not guest identities. Not STAYS_AT to a named visitor.
- **Access:** Paid; TAS monthly aggregates public.
- **Clusters:** 2, 3 (short-stay vs hotel substitution — region only), 24, 23, 27.
- **Limitations:** Airbnb+Vrbo only in the TAS methodology note; Booking.com holiday rentals not claimed. Entire-place only. Duplication with STR. CBOS *Short Stay Accommodation Act* data is a **different**, regulatory listing census (see dashboards).

**Transparent:** not evidenced in Tourism Tasmania, City of Hobart, or TRA TAS outputs checked.

---

## 10. ATDW — Australian Tourism Data Warehouse

- **Official name:** Australian Tourism Data Warehouse (ATDW); operator portal ATDW-Online; distributor API **ATLAS**.
- **Owner:** ATDW (Tourism Australia + state/territory tourism organisations). Tasmania listings: Tourism Tasmania.
- **URLs:** Tourism Tasmania “Get listed” https://www.tourismtasmania.com.au/resources-for-industry/growing-your-business/building-foundations/get-listed-on-atdw/ ; portal https://www.atdw-online.com.au ; API https://developer.atdw.com.au/ATDWO-atlas.html ; support https://support.atdw.com.au/en/articles/64809-developer-api-integration-guide
- **Latest / cadence:** Live listings; operators must update at least every **12 months** or the profile expires. ATDW states **more than 50,000** tourism businesses nationally. **Tasmania listing count was not published as a census number on the pages checked.**
- **What it actually contains:** Marketing profiles: name, description, images, location, category/classification, attributes, indicative rates/ratings, events, accessibility tags. Categories include **Accommodation, Attractions, Events, Tours, Food & Drink, Transport, Hire**. Feeds Discover Tasmania, australia.com and “hundreds” of distributor sites. Optional Google Business Profile sync. Operators can see **page-view statistics** for their own listing (East Coast Tourism ATDW page).
- **What it does *not* contain:** Occupancy, ADR time series, booking volumes, commission, ownership, employment, POS spend.
- **Spatial grain:** Address / lat-long; ATDW region/area/suburb; polygon search in API.
- **Entity grain:** **Named product/business and event listings** (the best public *business-node* spine in Australia).
- **Graph role:** **Primary node table** for Accommodation, Attraction, FoodDrink, Tour, Event, Hire, Transport products. LOCATED_IN edges to suburb/region. MARKETS edges from Tourism Tasmania / ATDW distributors. Weak INFLUENCES_VISIBILITY_OF if listing analytics are shared (operator-level, not public dump).
- **Access:** **Free to list** for Tasmanian operators. Consumer pages public. **ATLAS API requires a distributor key** (request/partnership), JSON/XML. Not a fully open bulk dump without a key.
- **Clusters:** 1, 2 (inventory of *listed* product, not all rooms), 11, 12, 14 (discovery), 15 (presence of booking links, not channel mix), 22, 27, 29.
- **Limitations:** Opt-in marketing database, not a business census. Expires if stale. Food & Drink coverage is tourism-oriented, not all restaurants. No performance metrics.

---

## 11. Tourism Tasmania / Discover Tasmania digital

- **Official name:** Discover Tasmania website and app; Tourism Tasmania corporate digital reporting (annual report); internal Looker Studio/GA4 stack (agency case studies, not a public data product).
- **Owner:** Tourism Tasmania.
- **URLs:** https://www.discovertasmania.com.au/ ; annual reports https://www.tourismtasmania.com.au/about-us/strategy-and-reports/annual-reports/ ; What’s On https://www.discovertasmania.com.au/whats-on/
- **Latest / cadence:** Site live continuously. **2024–25 Annual Report** (public): Discover Tasmania website and app generated **461,000 leads to operators**; app **>117,000 lifetime downloads**; social reach 23.1 million users; newsletter >110,000 subscribers; PR 433 pieces / 725 million audience. An agency (Orchard) case study claims 37,203 average monthly digital leads and a HEART/Looker Studio stack with 166 event tags — **that is marketing collateral, not a downloadable research cube**.
- **What is public:** Aggregate lead/download/reach KPIs; ATDW-powered listings and events; trip planner UX. **What is not public:** Clickstream, operator-level leads time series, CDP segments, booked conversion.
- **Spatial grain:** Content is place-based; analytics public grain is **state totals**.
- **Entity grain:** Platform node (Discover Tasmania). Operator lead *counts* if Tourism Tasmania shares them (not found as a public node table).
- **Graph role:** **Platform node**. MARKETS / INFLUENCES_VISIBILITY_OF edges exist in reality; **data to weight them is confidential** except annual totals.
- **Access:** Consumer site public. Analytics confidential / partnership with Tourism Tasmania.
- **Clusters:** 14, 15 (leads ≠ bookings), 22 (What’s On), 27, 35, 38.
- **Limitations:** Leads are not bookings or spend. ATDW-fed, so listing bias. Do not scrape personal trip-planner accounts.

---

## 12. Tourism Tracer / UTAS mobility studies

- **Official name:** Tourism Tracer (origin: Sense-T “Sensing Tourist Travel in Tasmania”, University of Tasmania). Commercial licence to Tourism Research Technology (TRT) / Ionata Digital.
- **Owner / research lead:** University of Tasmania (Dr Anne Hardy / TRENd) for the research phases; TRT for commercialisation.
- **URLs:** https://tourismtracer.com/about/ ; dashboards https://tourismtracer.com/data-dashboards/ ; TAS dashboard link cited: http://tasmania.tourismtracer.com/
- **Latest / cadence:** **Historical research programme, not a current official TAS visitor statistic.** Phase 1 (2016): **472** complete trips. Later iteration: **about 1,000** tourists tracked with app + dashboard. Licensing announcements (c. 2018) said data would remain free for Tasmania and collection would continue; **this audit found no 2024–2026 TAS public dashboard update, and Tourism Tasmania’s current visitor-data stack does not cite Tracer.** Treat ongoing operational collection as **not verified**.
- **What it measured (when live):** GPS tracks + in-trip surveys: where visitors went, dwell, road use, dispersal by age/origin/length of stay. Wineglass Bay carpark and selected state-road driver-behaviour reports exist in UTAS eCite.
- **Spatial grain:** GPS / road / site — far finer than TVS. Sample of volunteers, not all visitors.
- **Entity grain:** Sampled unnamed tourists (app IDs). Not businesses except as visited locations in the GPS overlay.
- **Graph role:** Historical **TRAVELS_TO / SENDS_VISITORS_TO path edges** between places, if the 2016–17 extracts can be licensed from UTAS. Not a live node table.
- **Access:** Academic papers public; dashboard historically public; raw tracks research/confidential. Commercial product via TRT.
- **Clusters:** 8, 9, 10 (self-drive), 11 (dwell at sites), 25, 28, 38 (as a *template*, not a live feed).
- **Limitations:** Small sample; volunteer bias; **not current**. Do not present Tracer as Tasmania’s mobility system in 2026.

---

## 13. TT-Line (Spirit of Tasmania)

- **Official name:** TT-Line Company Pty Ltd trading as Spirit of Tasmania.
- **Owner:** Tasmanian Government business enterprise.
- **URL:** Annual reports https://www.spiritoftasmania.com.au/company-information/corporate-information/annual-reports/
- **Latest / cadence:** **2024/25 Annual Report is published** on that page. This audit **extracted passenger counts from the 2023/24 PDF only**.
- **What is public (2023/24 AR, official PDF):** **419,349 passengers** (2022/23: 450,012 record); **200,403 passenger vehicles**; **905 sailings**. Secondary commentary on 2024/25 financials exists (e.g. Forrest: revenue $309.6m) but is **not a substitute for the AR statistical tables**. ABC News (10 Nov 2025) reported passenger numbers **declined 4.9%** in the past financial year — secondary source; **use the 2024/25 AR tables, not this audit, for the locked FY25 pax figure.**
- **What is not public:** Booking-level origin/destination, cabin occupancy by sailing, yield, passenger microdata, international vs interstate split by sailing (parliament Hansard has ad hoc booking updates, e.g. 167,274 bookings to May 2025, 78% commencing on the mainland — snapshot, not a series).
- **Spatial grain:** Geelong–Devonport corridor. One gateway pair.
- **Entity grain:** Gateway operator node. Annual passenger **counts**, not named passengers.
- **Graph role:** **Gateway node**. ENTERS_VIA / TRAVELS_TO edge weights at annual (public) grain. Operational edges confidential.
- **Access:** Public AR; operational data confidential / GBE.
- **Clusters:** 7, 9, 10, 23, 26, 27.
- **Limitations:** Passengers include returning Tasmanians. Return trips mean unique visitors are much less than pax. TVS interviews at the terminal are a sample of *visitors*, not the TT-Line census. Do not add Spirit pax to airport pax and call it visitors.

---

## 14. Airport operator data vs BITRE

### BITRE (public, consistent, delayed)

- **Official names:** Australian domestic aviation activity (monthly and annual); **Airport traffic data** (monthly and FY scheduled RPT at selected airports); on-time performance.
- **Owner:** Bureau of Infrastructure and Transport Research Economics (Department of Infrastructure).
- **URLs:** https://www.bitre.gov.au/publications/ongoing/domestic_airline_activity-monthly_publications ; annual companion on BITRE site. Airport traffic data release noted **9 July 2026**. Monthly domestic activity files through **April 2026** (and later months listed on the monthly page).
- **What it publishes:** RPT passenger movements, aircraft movements, seats, load factors, RPKs/ASKs; top routes; top 10 domestic airports; top 50 regional airports; cargo where confidentiality allows.
- **Grain:** Airport × month. Route tables for competitive routes. **Not visitor vs resident. Not international split at TAS airports in the domestic publication.**
- **Access:** Public Excel/PDF.
- **Graph role:** Attributes on Airport nodes; TRAVELS_TO edges on published routes (pax movements, two-way).

### Airport operators (timelier, not a national standard)

- **Hobart Airport** (private): media/operator releases — rolling 12-month **>2.9 million** pax (first time, reported Apr 2026); Jan 2026 **>314,000**; Mar 2026 **271,000**. Not a BITRE cube.
- **Launceston Airport:** FY **2025–26** **1,478,925** pax (+3%), operator/media 1 Aug 2026.
- **Devonport Airport:** TasPorts 2024–25 AR: **nearly 136,000** travellers, **>3,500** flights (+11% pax). Earlier GBE evidence cited 119,616 pax / 3,796 flights in a 2024–25 performance statement — **reconcile to the AR, do not mix**.
- **Burnie / Wynyard, King Island, Flinders:** not verified as a public monthly passenger series in this audit.

**Clusters:** 7, 9, 23, 26, 27.  
**Limitations:** Operator vs BITRE timing and definitions differ. Two-way pax. Confidentiality suppresses thin routes. International capacity at Hobart is real operationally but **IVS still does not interview there**.

---

## 15. TasPorts cruise

- **Official name:** Tasmanian Ports Corporation (TasPorts) Annual Report; Trade Report (cruise chapter).
- **Owner:** TasPorts.
- **URLs:** https://tasports.com.au/news/tasports-2024-25-annual-report ; FY2024 trade report PDF on tasports.com.au; FY2023–24 AR PDF.
- **Latest / cadence:** **2024–25 Annual Report** public. Trade reports historically annual/quarterly.
- **What 2024–25 AR states:** Cruise sector **131 ship visits** and **more than 354,000 passengers and crew** statewide.  
  **FY2023–24 AR / trade report (excluding expedition cruise in some tables):** **144 visits** (+14%); Port of Hobart 83, Burnie 33, Port Arthur 19; Hansard/noting of that AR also cited **225,000 cruise passengers** and **97,000 crew**.  
  A May 2025 GBE statement used **126 cruise ships** and **>88,000 passengers** for 2024–25 — **conflicts with the AR’s 131 visits / 354,000 pax+crew**. Prefer the **Annual Report** definition (pax+crew combined vs pax-only vs excluding expedition). Do not invent a reconciliation.
- **Grain:** Port × year (Hobart, Burnie, Port Arthur, and smaller ports in the FY24 trade table). Not onshore itinerary. Not spend (unless a separate consultancy; not in the AR tables checked).
- **Entity grain:** Ship-visit counts; unnamed pax/crew.
- **Graph role:** **Port nodes** + SENDS_VISITORS_TO Tasmania/port attributes. Cruise line nodes possible from schedules (not a TasPorts research cube).
- **Access:** Public AR/trade reports. Booking manifests confidential.
- **Clusters:** 7, 9, 11 (ports as gateways), 23, 25 (congestion), 27.
- **Limitations:** TVS excludes cruise from headline visitors. Day-call passengers may spend without a TAS night. Crew ≠ tourists. Expedition vs mainstream definition shifts.

---

## 16. DSG / State Growth road traffic counters

- **Official name:** Department of State Growth traffic statistics; nationally **Harmonised Traffic Counts** (National Freight Data Hub).
- **Owner:** Department of State Growth (collection); NFDH/Department of Infrastructure (harmonised open subset).
- **URLs:** NFDH dataset https://catalogue.data.infrastructure.gov.au/dataset/harmonised-traffic-counts ; ArcGIS FeatureServer listed on that catalogue. TAS Geocounts portal: NFDH user guide (July 2023) states **“Geocounts are no longer publishing traffic counts information for Tasmania”** and **“Work is underway to incorporate the new data provider.”** State Growth tendered a replacement Traffic Statistics Service.
- **Latest / cadence:** NFDH API “updated weekly” when providers publish; TAS ingest **may be broken or lagged**. This audit **did not find a current public State Growth traffic-count dashboard URL that replaces Geocounts.**
- **What it measures when flowing:** Vehicle counts by station, sometimes Austroads 1–12 class. **Not visitor vs resident. Not tourism purpose.**
- **Grain:** Counter station (point). Hourly/monthly/annual depending on provider.
- **Graph role:** Attributes on RoadSegment / Gateway approach. Weak proxy for TRAVELS_TO.
- **Access:** Harmonised subset open; full TAS operational database — **request / not verified public**.
- **Clusters:** 8, 9, 25 (volume), 27 — only if TAS stations are actually in the current feed.
- **Limitations:** Tourism Tracer historically analysed four state roads with GPS; that is not the State Growth counter network. Do not assume 2026 TAS counts are in NFDH.

---

## 17. Google / Maps / OTA — scrapable vs licensed

**This audit does not provide scraping methods.** Public HTML is not an official statistic. Platform terms generally prohibit bulk harvesting.

| Source | What exists | Official stats? | Graph-legal path |
| --- | --- | --- | --- |
| Google Business Profile / Places | Named POIs, hours, ratings, categories | No | **Google Places API / GBP** — paid licensed. Tourism Tasmania notes ATDW can sync to GBP. |
| Google Maps popularity / “live” | Modelled wait times | No | Not a TAS government dataset. ToS / paid APIs only. |
| Booking.com, Expedia public property pages | Name, rate display, review scores | No | Affiliate / demand / connectivity **partnerships**. Not occupancy. |
| Airbnb/Vrbo public pages | Listing marketing | No | AirDNA (paid) is the industry extract TAS already uses at aggregate. |
| Discover Tasmania / ATDW pages | Official listings | Marketing, not stats | ATDW ATLAS API (key). |

- **Graph role:** OTAs and Google are **Platform nodes**. Listing URLs can support INFLUENCES_VISIBILITY_OF / BOOKS_THROUGH *existence*, not volumes, unless a licensed API returns them (typically they do not return true occupancy).
- **Access:** Licensed API or partnership. Scraping is not an acceptable v1 method.
- **Clusters:** 14, 15 — only as platform topology, not performance.
- **Limitations:** Rates on a webpage are offers, not transacted ADR. Reviews are selected. Never a substitute for STR/TVS.

---

## 18. Bank / card transaction spending (Spendmapp, Visa, NAB, Illion, Geografia)

**Did Hobart / Tasmania buy any? Yes for Hobart LGA; not evidenced statewide.**

- **City of Hobart** public **Invest in Hobart** page footnotes: **(3) CommBank iQ** for “Total Annual Local Spend”; **(4) Spendmapp by Geografia**. **State of the City** dashboards: https://www.hobartcity.com.au/Council/About-Council/Research-and-statistics/State-of-the-City
- **City of Hobart Economic Snapshot (PDF, August 2025 pack on site):** March 2025 quarter resident and visitor spending in the LGA **$412.3 million**; pubs/bars +12%, restaurants +10% yoy; night-time +2.6%; cohort shares (families, retirees, young adults). Sources in snapshot include CommBank / Council iQ. Visitation in that PDF still uses TRA + airport figures, not card.
- **2026 State of the City** exists (media: Hobart economy >$10 billion) — dashboards are the live vehicle.
- **Statewide Tourism Tasmania, Launceston, other LGAs:** **no Spendmapp / Visa / NAB / Illion purchase was found** in this audit. Absence of evidence is not a proof they never licensed internally.
- **Grain (typical for Spendmapp/iQ, as used by Australian councils):** suburb/LGA × merchant category × time, resident vs visitor **modelled**. **Not a named hotel till.** Hobart publishes LGA aggregates, not merchant IDs.
- **Graph role:** **Attributes on LGA/suburb / category.** Potential SPENDS_AT *category* edges. Not hotel-node spend.
- **Access:** Paid by the council; public as charts in snapshots/dashboards. Raw feed confidential.
- **Clusters:** 12, 13, 16–17 (Hobart LGA only), 21 (resident vs visitor split where the product provides it), 22 (event spikes if the snapshot comments), 23, 27.
- **Limitations:** Card panels miss cash, some schemes, and interstate cards depending on product. Visitor flag is modelled. Double-count with TVS spend if added.

---

## 19. Hotel PMS (Opera, Mews, Cloudbeds, etc.)

- **What exists:** Property management systems hold named-property occupancy, ADR, channel mix, guest origin — the true STAYS_AT / BOOKS_THROUGH / PAYS_COMMISSION_TO tables.
- **What is published for Tasmania:** **Nothing as a research product.** STR already captures a *subset* of PMS/central-res feeds via opt-in, then **aggregates**.
- **Access:** **Partnership only** (each hotel, brand, or RMS vendor). No TAS government PMS warehouse was found.
- **Graph role:** Would be the highest-fidelity **edge table** for hotels. Currently **not available**.
- **Clusters:** 2, 3, 15, 16, 23, 38 — all blocked at node grain without partnership.
- **Limitations:** Vendor fragmentation (Oracle Opera, Mews, Cloudbeds, SiteMinder channel, etc.). Independent motels may use none of the named systems.

---

## 20. Restaurant POS

- **What exists:** Square, Lightspeed, Toast, SwiftPOS, etc. hold itemised sales.
- **What is published for Tasmania:** **No statewide POS research feed.** Hobart card-category spend is the closest public proxy (not POS).
- **Access:** Partnership only (venue or POS vendor). Illion/Geografia products sometimes ingest aggregated card, not full POS.
- **Graph role:** Would instantiate SPENDS_AT at venue. **Not available.**
- **Clusters:** 12, 13, 16 — blocked at node grain.

---

## 21. Parks Tasmania counters

- **Official name:** Tasmania Parks and Wildlife Service — **Visitors to Selected Parks and Reserves (“Reference Sites”)**.
- **Owner:** PWS / NRE Tasmania.
- **URL:** https://parks.tas.gov.au/Documents/Visitors%20to%20Selected%20Parks%20and%20Reserves%20(REFERENCE%20SITES)%20-%202019-20%20to%202024-25%20financial%20year.PDF
- **Latest / cadence:** **2019–20 to 2024–25** financial years. Annual (or as revised).
- **What it actually publishes:** PWS “does not count visitors to every national park or reserve” (800+ reserves, 19 national parks). Estimates at **14 reference sites**. 2024–25: **1.211 million** visits/entries across the reported sites (**+2%**), with notes: **Mount Field 2024–25 unavailable (data error)** so the total is the other 13 sites; Gordon River is **TVS**, not a PWS counter, and **excludes Tasmanians**; Overland Track partial closure Feb 2025 (bushfires). Methods mix vehicle counters (visit vs entry). Rounding to thousands.
- **Named sites historically in the series:** Freycinet, Cradle Mountain (Dove Lake), Tasman Arch, Mount Field, Lake St Clair (Cynthia Bay), Gordon River, Mole Creek Karst, Narawntapu, Hastings Caves, Tamar Island Wetlands, Maria Island, Three Capes Track, Highfield House, Overland Track.
- **Grain:** Site × financial year. Not hourly public. Not visitor origin at site (except Gordon River via TVS).
- **Entity grain:** **Named attraction/park nodes** with annual visit attributes. Unnamed visitors.
- **Graph role:** **Attraction nodes** + visit **attributes**. Weak SENDS_VISITORS_TO from “visitors” as a cloud, not from hotels.
- **Access:** Public PDF.
- **Clusters:** 11, 8, 23, 25, 27.
- **Limitations:** 14 sites ≠ all parks. Vehicle-to-person factors. Counter faults (Freycinet 2019–20 was caveated historically). Double-count with TVS activities (TVS people also go to Freycinet). Locals included at PWS sites except Gordon River.

---

## 22. Events Tasmania

- **Official name:** Events Tasmania (grants and funding). Discover Tasmania **What’s On** (consumer calendar, ATDW-fed). 2026–27 Budget Paper No. 1: a new entity **Tourism, Events and Creative Tasmania** will absorb Events Tasmania, Tourism Tasmania, Brand Tasmania and others — **organisational change, not a new dataset**.
- **Owner:** Events Tasmania / Department of State Growth (until the new entity stands up).
- **URL:** https://www.eventstasmania.com/grants_and_funding/grant_recipients ; What’s On https://www.discovertasmania.com.au/whats-on/
- **Latest / cadence:** Grant recipient tables by program year (e.g. Marketing Grant **2025–26**, Championships Grant **2025–26**) with recipient, event name, approved grant. Not a visitor census. No statewide event-attendance statistical publication was found.
- **Grain:** Named event + recipient organisation + dollar amount.
- **Entity grain:** **Event nodes** (funded subset) and **FUNDS edges**. Attendance/spend **not in the grant table**.
- **Graph role:** Event nodes (partial universe); FUNDS from Events Tasmania; MARKETS via Discover Tasmania listings.
- **Access:** Public grant lists. Event impact studies exist ad hoc (not a series). Business Events Tasmania is a separate industry body (grant recipient).
- **Clusters:** 22, 20 (grants), 14, 23 (if linked to occupancy reports — Tourism Tasmania qualitative note that AFL/Supercars/Dark Mofo move occupancy).
- **Limitations:** Unfunded events missing. Grant ≠ economic impact. Foo Fighters Jan 2026 sell-out is anecdotal on a Tourism Tasmania events page, not a dataset.

---

## 23. ATO / ABS business taxation

- **Official names:** ATO Taxation Statistics; ABS CABEE / Business Register (see 7d). Possible ABS Business Indicators / IVA — **not hotel-level**.
- **Owner:** ATO / ABS.
- **URL:** ABN Lookup https://abr.business.gov.au/ ; Taxation Statistics on ato.gov.au (industry/postcode aggregates).
- **What is not available:** Hotel- or restaurant-node taxable income, GST, or payroll. Confidentiality and tax secrecy.
- **Grain:** Industry / postcode / state aggregates.
- **Graph role:** Attribute on industry or postcode, **never** a hotel node financial.
- **Access:** Public aggregates; unit records confidential.
- **Clusters:** 16, 20 — only as macro context.
- **Limitations:** Do not attempt to deanonymise. Trusts and GST-exempt hosts missing.

---

## 24. Listing sites: Booking.com, Expedia public pages

Covered under section 17. **Not official stats.** Review counts and scarcity widgets are marketing. May support **Platform nodes** and a manual/licensed **listed-on** edge to ATDW-matched hotels. No occupancy series.

---

## 25. ASIC / ABR for ownership

- **Official names:** Australian Business Register **ABN Lookup**; **ASIC** organisations and business names register / company extracts.
- **URLs:** https://abr.business.gov.au/ ; https://connectonline.asic.gov.au/
- **What is free:** ABN, entity name, status, GST, entity type, state of main business, registration date; ASIC search: name, ACN, type, registered office locality, document list.
- **What is paid:** ASIC current extract (directors, share structure, registered office) via ASIC Connect cart.
- **Grain:** Legal entity, not establishment. A hotel brand may sit under a Pty Ltd, a trust, or a staple of both.
- **Graph role:** **Organisation nodes** + **OWNS / OPERATES** for **companies**. **Trusts and discretionary beneficial owners: hard / often impossible** from public registers.
- **Access:** Public lookup; paid extracts; ABR web services for ABN validation.
- **Clusters:** 4 (partial), 18 (supplier firms if you already know the ABN), 20 (entity type only).
- **Limitations:** Trading name ≠ premises. Family trusts, SMSFs, overseas holding companies. Matching ATDW listing → ABN is a project, not a field ATDW publishes by default (**ATDW ABN field not verified on the public API docs skimmed**).

---

## 26. Liquor licensing / council food licences (restaurant universe)

### Liquor (statewide, named, public)

- **Official name:** Tasmanian liquor licences by location; LIST liquor licence layer.
- **Owner:** Department of Treasury and Finance — Liquor and Gaming Branch.
- **URL:** https://www.treasury.tas.gov.au/liquor-and-gaming/liquor/community-information/liquor-licence-data  
  Excel: **Tasmanian Liquor Licences as at 17 July 2026**. LIST monthly. ArcGIS layer: licence no., premise name, category, address.
- **Latest:** **17 July 2026** file; FY **2026** stock **1,936** licences (General 389, Special 718, Off 114, Club 199, Special Wine Producer 161, On 355).
- **Grain:** Named premise + address + licence category.
- **Graph role:** **Strong FoodDrink / Venue node table** (licensed subset). REGULATES edge from Treasury. Not sales.
- **Clusters:** 12, 1, 20, 27.
- **Limitations:** Cafes without liquor missing. Off-licences are bottle shops. Clubs are not all tourist restaurants. One group can hold many licences.

### Food businesses (council, fragmented)

- **Official basis:** *Food Act 2003* (Tas) s94 — each council **must keep a public register** of notified/registered food businesses, revised at least annually.
- **City of Hobart:** registration process public; **no statewide combined open data file was found**. Mobile food businesses register where the vehicle is garaged.
- **Graph role:** Would complete the restaurant universe **if 29 councils’ lists are obtained via request**. Not a single download.
- **Access:** Public in law; practically **request per council**.
- **Clusters:** 12, 20.
- **Limitations:** Includes school canteens, service stations, manufacturers. Matching to ATDW/Google is non-trivial.

---

## 27. Live Tasmania “tourism dashboards” (as of 28 Aug 2026)

| Dashboard | Owner | Live? | What it actually shows | Node-level? |
| --- | --- | --- | --- | --- |
| **TVS Analyser / Tasmanian Visitor Data** https://www.tvsanalyser.com.au/ | Tourism Tasmania / Roy Morgan | **Yes** | TVS filters: origin, demographics, activities, regions, time | No |
| **Tourism Tasmania visitor data page** (embedded analyser + snapshot + accommodation + TSA) | Tourism Tasmania | **Yes** | Same + links to monthly STR/AirDNA PDFs | No |
| **TRA State and Regional TSA dashboards** | TRA | **Yes** | Consumption, GSP, jobs by state/region 2024–25 | No |
| **TRA Australian tourism data dashboard** (listed on TRA home) | TRA | Listed | National TRA products — TAS custom still via TRA Online | No |
| **TRA Online** https://traonline.tra.gov.au/ | TRA | **Yes, paid** | Custom IVS/DoTS tables | No |
| **City of Hobart State of the City** | City of Hobart | **Yes** | Economy, visitors, night-time; Spendmapp/iQ/NIEIR/.id | No |
| **City of Hobart Economic Snapshot** (quarterly PDF) | City of Hobart | **Yes** | Spend, jobs, visitors, aviation | No |
| **economy.id Tasmania / Hobart / Launceston tourism modules** | .id / NIEIR, commissioned by councils/State Growth | **Yes** | Modelled tourism value, TRA visitor summary (domestic nights missing in some 2024/25 cells) | No |
| **REMPLAN** https://app.remplan.com.au/ | REMPLAN | Product live nationally | Economy/tourism modules for **subscribing** councils. **No Tasmania-wide public REMPLAN tourism dashboard was confirmed as the state’s official visitor dashboard.** Some TAS councils may subscribe — **not verified per LGA in this audit.** | No |
| **CBOS Short Stay Accommodation Act reports** | CBOS | **PDFs yes** (quarterly platform reports; Report 18 = Q1 2024 was on the index when searched). A live “interactive SSA dashboard” was **not independently opened** — treat as **not verified**. Raw data: request to Director of Building Control | Listing counts by area for compliance | Partial (premises for councils, not public names in the PDFs checked) |
| **Tourism Tracer TAS dashboard** | UTAS/TRT | Historical URL exists | 2016–17 sample | No (and not current) |
| **Discover Tasmania What’s On / listings** | Tourism Tasmania | **Yes** | Consumer, not stats | Listings = marketing nodes |
| **Parks reference-site PDF** | PWS | **Yes** (static) | 14 sites | Site nodes, annual |

**There is no live, official, node-level Tasmanian hotel–restaurant–visitor graph.** Everything above is regional or listing marketing.

---

## Gap matrix — relationship types

Status key: **observable** = can be built now from public or standard licensed research products already used in TAS; **estimable** = model/survey weights, not a true edge list; **partnership-only** = needs operator, platform, bank or agency microdata; **not realistically measurable** = legally, technically or economically out of reach for a v1–v2 graph.

| Relationship | Status | Evidence |
| --- | --- | --- |
| **STAYS_AT** | Partnership-only (named hotel). Estimable at **region × accommodation type** from TVS + STR/AirDNA aggregates | TVS type of stay; STR occupancy unnamed; PMS would be the real edge |
| **BOOKS_THROUGH** | Partnership-only | Channel mix lives in PMS/OTA. ATDW “book” links show *possibility*, not volume |
| **TRAVELS_TO** | Estimable (TVS regions, TRA stopovers, BITRE routes, PWS sites). Partnership/historical for GPS paths (Tracer, DoTS mobility if licensed at SA2) | No public itinerary of named visitors |
| **SPENDS_AT** | Partnership-only at merchant. Estimable at **category × region** (TVS items, TSA products). Observable at **Hobart LGA × category** (Spendmapp/iQ aggregates) | No statewide merchant feed |
| **SUPPLIES** | Not realistically measurable at scale | No public HORECA supplier graph. ABR can confirm a known ABN only |
| **EMPLOYS** | Estimable at region/industry (TSA filled jobs, Labour Force, Census). Partnership-only at establishment | No hotel payroll cube |
| **COMPETES_WITH** | Estimable | Same ATDW class + region + STR class. Compsets exist inside STR but are confidential |
| **SUBSTITUTES_FOR** | Estimable | Hotel vs entire-place at **region** (STR vs AirDNA). Not property-to-property |
| **RECOMMENDS** | Partnership-only / not realistic | Review sites ≠ a clean edge; ToS; selection bias |
| **REFERS_TO** | Partnership-only | Trade/wholesaler referrals unpublished |
| **PAYS_COMMISSION_TO** | Partnership-only | OTA/agency commission in PMS/contracts |
| **OWNS** | Observable for **companies** (ASIC extract). Hard for trusts | ABR/ASIC |
| **OPERATES** | Observable (weak) | ATDW listing + ABR match as “this entity markets this premises” |
| **REGULATES** | **Observable** | Liquor licences, food registers (per council), Parks, CBOS short-stay, liquor decisions |
| **FUNDS** | **Observable** | Events Tasmania grant tables; some State Growth RTI grant lists |
| **MARKETS** | Observable topology; weights partnership | ATDW distribution, Discover Tasmania, Tourism Tasmania campaigns (annual KPIs only) |
| **DEPENDS_ON** | Estimable | TSA indirect ratios; airport/Spirit as gateways; not a firm-to-firm bill of materials |
| **SENDS_VISITORS_TO** | Estimable origin→region (TVS/IVS/DoTS). Named business: no | Cruise/air/Spirit send to **ports/airports**, not to hotels |
| **SENDS_MONEY_TO** | Estimable (TSA, TVS spend). Named: partnership (card/PMS/POS) | Hobart LGA category spend only |
| **INFLUENCES_VISIBILITY_OF** | Estimable weakly | ATDW page views (operator); Discover leads (annual total); Google rank not a public TAS dataset |

---

## Minimum viable graph (v1)

### Design principles

1. **Connect, don’t rebuild.** TVS/TRA/TSA remain the official flow statistics. The graph holds **entities and join keys**, then hangs official numbers on Region and Gateway nodes.
2. **Do not instantiate visitor persons.** Segments are attributes or origin-market nodes.
3. **One spine of businesses:** ATDW product ID + liquor licence number + ABN (where matchable).
4. **Honesty about edges:** v1 edges are mostly LOCATED_IN, REGULATES, FUNDS, MARKETS, ENTERS_VIA, and survey-weighted TRAVELS_TO at region grain.

### Nodes to instantiate from public (and standard) data in v1

| Node type | Source | Notes |
| --- | --- | --- |
| **Accommodation product** | ATDW Accommodation (API key) | Individual listings. **Not** a room census. Do not label as “all hotels.” |
| **Hotel inventory (optional v1.1)** | STR/CoStar census **if licensed** | Only if a destination licence is bought. Public STR PDFs cannot name hotels. |
| **Food & drink product** | ATDW Food & Drink + Treasury liquor premises | Liquor list is closer to a universe of licensed venues; ATDW is the tourist-facing subset. OSM as a **gap-fill**, not an authority. Google Places only if licensed. |
| **Attraction / park** | ATDW Attractions + PWS 14 reference sites + remaining national parks as **place nodes without visit counts** | Only 14 sites have official visit attributes. |
| **Town / UCL / LGA / tourism region** | ABS ASGS (UCL, LGA, SA2) + TRA 2025 tourism region allocation file | Join spine for all spatial edges. TRA TAS regions PDF/xlsx 2025. |
| **Visitor origin** | TVS markets (Aus states; international countries that meet TVS reliability) | **Market nodes**, not people. Drop cells <5,000 or attach RSE. |
| **Gateway** | Hobart, Launceston, Devonport, Burnie/Wynyard airports; Spirit terminals (Devonport, Geelong); cruise ports (Hobart, Burnie, Port Arthur, others in TasPorts tables) | Attributes from BITRE / operators / TT-Line AR / TasPorts AR. |
| **Event** | ATDW Events + Events Tasmania grant recipients + Discover Tasmania What’s On | Deduplicate. Attendance empty unless a public study exists. |
| **Platform** | ATDW, Discover Tasmania, Booking.com, Expedia, Airbnb, Vrbo, Google, STR, AirDNA | Topology only. |
| **Government / regulator / funder** | Tourism Tasmania, Events Tasmania, PWS, State Growth, Treasury Liquor & Gaming, CBOS, TRA, ABS, BITRE, councils | REGULATES / FUNDS / MARKETS. |
| **Organisation (owner)** | ABR/ASIC for companies matched from ATDW/liquor names | Partial. |

**Short-stay dwellings:** do **not** instantiate every Airbnb as a v1 hotel-equivalent node from public data. Use AirDNA **region attributes** + CBOS SSA **counts**. Property-level only if AirDNA is licensed *and* privacy/housing ethics (cluster 39) are signed off.

### Attributes, not nodes

- Visitor purpose (holiday / VFR / business / education)
- Travel party, age band, first vs repeat
- Season / month
- Spend category shares (accommodation, food, tours, …)
- Occupancy, ADR, RevPAR, short-stay booked nights (**on Region**, or on Hotel if STR licensed)
- TSA consumption, GSP, filled jobs (**on Region/State**)
- Community sentiment (EMRS via Tourism Tasmania destination research — separate survey, not a node)

### Edges that can be built now

- `LOCATED_IN` business → suburb/SA2/LGA/tourism region/state (ATDW, liquor, ASGS)
- `INSTANCE_OF` product → ATDW classification (Hotel, B&B, Attraction, …)
- `REGULATES` Treasury → liquor premise; council → food business (if registers obtained); PWS → park; CBOS → short-stay (counts)
- `FUNDS` Events Tasmania → named event/recipient
- `MARKETS` Tourism Tasmania/ATDW/Discover Tasmania → listed product (unweighted, or annual lead total as a graph-level KPI)
- `ENTERS_VIA` OriginMarket → Gateway (TVS mode split; volumes on Gateway from BITRE/TT-Line)
- `TRAVELS_TO` OriginMarket → Region (TVS/IVS/DoTS weights)
- `VISITS` (aggregated) → PWS reference site (annual visits as attribute; edge from “visitors_cloud” if needed)
- `OWNS` / `OPERATES` where ASIC match succeeds
- `COMPETES_WITH` (weak, derived) same class + same SA2/region
- `SUBSTITUTES_FOR` (weak, derived) commercial vs short-stay **at region**

### Edges that wait

- `STAYS_AT`, `BOOKS_THROUGH`, `PAYS_COMMISSION_TO` — PMS/OTA
- `SPENDS_AT`, `SENDS_MONEY_TO` at merchant — card/POS; Hobart LGA category only for now
- `SUPPLIES`, `REFERS_TO` — no source
- `EMPLOYS` establishment — no source
- `RECOMMENDS` — not without a licensed review API and a quality model
- `SENDS_VISITORS_TO` hotel or itinerary — Tracer historical or new mobility panel
- `INFLUENCES_VISIBILITY_OF` weighted — Discover/ATDW operator analytics partnership

---

## Single highest-value missing dataset (evidence-based pick)

**Pick: a Tasmania-wide visitor-vs-resident card-spend feed at SA2 (preferably merchant-category, ideally hashed merchant) grain — the product class City of Hobart already buys from Spendmapp/Geografia and CommBank iQ.**

Why this, and not another PMS or GPS panel:

1. **The graph’s unpaid bill is money, not another visitor total.** TVS, DoTS, IVS and TSA already describe visitors and modelled consumption. They cannot attach a dollar to a named restaurant, attraction precinct or hotel cluster.
2. **The product already exists inside Tasmania.** Hobart publishes quarterly resident+visitor spend by category from these vendors. That is proof of procurement, privacy packaging, and usefulness. The gap is **the other LGAs / rest of state**.
3. **It is the only commercial dataset that simultaneously touches hotels (accommodation MCC), F&B, retail, pubs and attractions** — i.e. it creates `SPENDS_AT` / `SENDS_MONEY_TO` *category* edges across Alfin’s layers, not just occupancy for rooms.
4. **STR/AirDNA are already licensed at region grain by Tourism Tasmania.** Buying property-level STR is valuable for hotel nodes (do it in v1.1 if budget allows) but it does not connect restaurants, events or retail — the rest of the ecosystem graph.
5. **Tourism Tracer-style GPS is historically proven but is not currently an official feed;** rebuilding it is a research programme. Card data is a buyable subscription.
6. **Ethics:** card products used by Australian councils are aggregated (no named cardholder). That is compatible with cluster 39; PMS guest files are not.

**Do not pretend this is merchant-named POS.** Even the Hobart public output is LGA × category. The v1 use is: Suburb/SA2 + category nodes get spend attributes split resident/visitor/night-time, which then constrain simulations (clusters 31–36) when a hotel, event or Spirit shock hits a place.

**Runner-up (hotel-spine):** STR/CoStar **census + participating performance at property or tight geography**, licensed to the project, to turn ATDW hotels into capacity-aware nodes. Necessary, but narrower.

---

## v1 node list (concise)

1. Tourism regions (5) and LGAs / UCLs / SA2s (ABS/TRA)  
2. Gateways: HBA, LST, DPO, BWT + Spirit Devonport/Geelong + cruise ports  
3. Origin markets (TVS-reliable states/countries)  
4. ATDW products: accommodation, attractions, food & drink, tours, events, transport/hire  
5. Liquor-licensed premises (Treasury, 17 Jul 2026 file)  
6. PWS reference sites (14) plus other national parks as places without counts  
7. Events Tasmania funded events  
8. Platform nodes: ATDW, Discover Tasmania, Google, Booking.com, Expedia, Airbnb, Vrbo, STR, AirDNA  
9. Government nodes: Tourism Tasmania, Events Tasmania, PWS, State Growth, Treasury L&G, CBOS, TRA, ABS, BITRE, TasPorts, TT-Line, councils  
10. Company nodes where ABR/ASIC match is clean  

**Top 5 connectable public datasets:** (1) ATDW ATLAS listings, (2) TVS Analyser + snapshots, (3) Treasury liquor licences, (4) TRA SRTSA 2024–25 + tourism region boundaries, (5) PWS reference-site visitor PDF + BITRE airport traffic (tie for gateways).

**Top 5 true gaps:** (1) named-property STAYS_AT / channel mix, (2) statewide visitor-flagged card spend, (3) live mobility/itinerary (Tracer not current), (4) establishment employment and ownership (trusts), (5) restaurant universe + POS (food registers fragmented; no POS).

---

## Source log (checked 28 August 2026)

Tourism Tasmania visitor data, YE Mar 2026 news, snapshots, accommodation report methodology, annual report 2024–25, ATDW listing pages; tvsanalyser.com.au; TRA NVS/IVS/DoTS/SRTSA/services/regions maps/tourism businesses; ABS OAD, TSA 2024–25, CABEE, Quarterly Tourism Labour Statistics, Census; STR/CoStar FAQs; AirDNA-via-TAS reports; ATDW ATLAS docs; Discover Tasmania; Tourism Tracer site; TT-Line AR page and 2023–24 PDF; BITRE domestic aviation pages; TasPorts 2024–25 AR news and FY24 trade report; NFDH Harmonised Traffic Counts; Treasury liquor licence data (17 Jul 2026); Food Act s94; City of Hobart Invest / State of the City / Economic Snapshot; economy.id Tasmania/Hobart; Events Tasmania grant pages; CBOS Short Stay Accommodation Act page (index via search); ABR/ASIC; 2026–27 TAS Budget Paper No. 1 (Tourism, Events and Creative Tasmania). Secondary news used only where labelled (Pulse, ABC) and not as statistical authority.

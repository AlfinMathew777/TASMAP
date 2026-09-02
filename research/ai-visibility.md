# Tasmanian operator AI/web visibility — traveller-prompt test
**Date:** 2 Sep 2026 (AEST / UTC+10)  
**Method:** WebSearch + WebFetch only. ChatGPT was not logged in. **No Google AI Overview text was returned** by WebSearch or WebFetch on any of the 15 prompts — organic results and fetched page bodies only.  
**Rule:** Names below were read on a live page or a titled organic result. Nothing here is an invented “AI recommendation.”

**Tests run (all labelled):**
- **A. google-web** — traveller-worded WebSearch for each of 15 prompts; named businesses from top organic results + fetched editorials.
- **B. discover-tasmania** — official Tourism Tasmania / Discover Tasmania destination, story and ATDW-style listing pages for the same destinations.
- **C. wikipedia** — dedicated enwiki/Wikidata yes/no for named businesses (see `ai-tests.jsonl`).
- **D. TripAdvisor** — one page loaded: Blue Eye, Battery Point (`tripadvisor.co.uk` restaurant review). Rank on that page: **#1 of 6 restaurants in Battery Point**; one snippet also showed **#33 of 406 restaurants in Hobart**. Other TripAdvisor index/list pages were not fetched as full ranked lists.

**Prompt 10 caveat:** first query `best restaurants near Salamanca` resolved to **Salamanca, Spain**. Re-run as `best restaurants near Salamanca Place Hobart Tasmania` (valid, labelled in JSONL).

Source file: `/workspace/tas-tourism/opp/ai-tests.jsonl` (58 records: 15 google-web, 15 discover-tasmania, 28 wikipedia).

---

## 1. Frequency table — businesses in 3+ traveller prompts (AI/web visible)

Count = distinct prompts among the 15, across google-web **and** discover-tasmania. Landmarks that are not commercial operators are marked.

| Rank | Name | Prompts (n) | Platforms | Prompts seen in |
|---|---|---|---|---|
| 1 | **Coal River Farm** | 4 | google-web, DT | best wineries near Hobart; Richmond things to do; farm experiences; Hobart→Launceston stops |
| 2 | **Freycinet Marine Farm** | 4 | google-web, DT | where to eat near Freycinet; farm experiences; Hobart→Freycinet; luxury Freycinet (DT destination page) |
| 3 | **The Bay Restaurant / Freycinet Lodge** | 3 | google-web, DT | where to eat near Freycinet; Hobart→Freycinet (DT); luxury Freycinet |
| 4 | **Richmond Gaol** | 3 | google-web, DT | Richmond things to do; Hobart→Freycinet; Hobart→Launceston |

Only **four** names cleared 3+ prompts. Visibility is **spiky** (a name owns one query) more than **broad**.

### Near-visible (exactly 2 prompts) — merge obvious aliases

These are the next band. Not 3+, but they repeat across different traveller jobs.

| Name | Prompts | Notes |
|---|---|---|
| Pooley Wines | wineries Hobart; Richmond | Cheeky Vino + DT Richmond. No dedicated Wikipedia. |
| Every Man and His Dog Vineyard | wineries Hobart; Richmond | Same two pages. |
| Puddleduck Vineyard | wineries Hobart; Richmond (DT) | |
| Sullivans Cove Distillery | Richmond (DT); whisky | No dedicated Wikipedia (404). Covered on *Australian whisky* wiki. |
| Callington Mill Distillery | whisky; Hobart→Launceston | Wikipedia exists for **Callington Mill** (the 1837 mill), not a separate distillery title. |
| Belgrove Distillery | whisky; Hobart→Launceston | No dedicated Wikipedia. |
| Saffire Freycinet | romantic stay; luxury Freycinet | **Google-web only.** Not named on fetched DT Freycinet or DT romantic pages. No dedicated Wikipedia (Federal Group page only). |
| Devil's Corner | vineyard experience; Hobart→Freycinet | Operator + Soar and Savour (Mar 2026). Not on fetched DT Freycinet page. |
| Melshell Oyster Shack | romantic (DT); Hobart→Freycinet | Swansea/Dolphin Sands — one of the few named Swansea-adjacent F&B. |
| Richmond Bakery | Richmond; Hobart→Launceston | GrayLine + Australian Traveller + DT Richmond. |
| Pooseum | Richmond (DT); Hobart→Launceston | |
| Old Hobart Town | Richmond; Hobart→Launceston | |
| Bangor Vineyard Shed | vineyard experience; romantic (DT) | |
| Eagles Nest Retreat | romantic; Cradle stay (DT) | |
| LARK Distillery | wineries Hobart (Cheeky Vino bar); whisky + DT Pontville/The Still | Dedicated Wikipedia **yes**. |
| Moorilla / MONA | wineries Hobart; vineyard experience | Dedicated Wikipedia **yes** (Moorilla Estate + MONA). |
| Numie Cocoon / Numie Retreat | romantic; luxury Freycinet | Alias split in JSONL; same operator. No Wikipedia. |
| Brickendon | farm tour itinerary; Hobart→Launceston | World Heritage farm. |
| Oyster Bay Tours | eat Freycinet; Hobart→Freycinet (DT) | Tied to Freycinet Marine Farm. |

**Cradle Mountain cluster (1 prompt, but owns it):** Discovery Resorts Cradle Mountain, Cradle Mountain Lodge, Cradle Highlander, Cradle Mountain Hotel, Waldheim Cabins — all named on Lap of Tasmania editorial **and** DT Cradle accommodation hub. High *within-query* visibility, low *cross-query* visibility.

**Whisky cluster (1–2 prompts):** LARK, Hellyers Road, Launceston Distillery, Sullivans Cove, Overeem, Callington Mill, Belgrove, Turner Stillhouse. Google organics were mostly **operator homepages**, plus Liquor Loot 2026 ranking.

---

## 2. Top 15 most-visible names

Ranked by (a) distinct traveller prompts, then (b) whether both Google and Discover Tasmania named them, then (c) Wikipedia dedicated page as a correlation flag — **not** a quality score.

| # | Name | Prompts | Google | DT | Dedicated Wikipedia |
|---|---|---|---|---|---|
| 1 | Coal River Farm | 4 | yes | yes | no |
| 2 | Freycinet Marine Farm | 4 | yes | yes | no |
| 3 | Freycinet Lodge / The Bay Restaurant | 3 | yes | yes | no (Federal Group mention only) |
| 4 | Richmond Gaol | 3 | yes | yes | bridge has wiki; gaol as business not separately checked as dedicated |
| 5 | Pooley Wines | 2 | yes | yes | **no (404)** |
| 6 | Sullivans Cove Distillery | 2 | yes | yes | **no (404)**; mentioned on *Australian whisky* |
| 7 | LARK Distillery | 2 | yes | yes | **yes** |
| 8 | Saffire Freycinet | 2 | **yes (owns luxury + romantic SEO)** | **not on fetched DT pages** | no (Federal Group) |
| 9 | Devil's Corner | 2 | yes | not on fetched DT Freycinet page | no |
| 10 | Richmond Bakery | 2 | yes | yes | no |
| 11 | Callington Mill Distillery | 2 | yes | **not in DT whisky search titles** | mill page yes |
| 12 | Melshell Oyster Shack | 2 | yes | yes (romantic) | no |
| 13 | Moorilla / MONA | 2 | yes | Hobart DT names MONA, not cellar-door list | **yes** |
| 14 | Every Man and His Dog Vineyard | 2 | yes | yes | no |
| 15 | Discovery Resorts Cradle Mountain / Cradle Mountain Lodge | 1 (but #1–2 on the Cradle stay query + DT hub) | yes | yes | no |

---

## 3. Thin corridors — high-demand places with few named operators

These are the places the brief flagged. Counts are **named commercial operators in the 15-prompt set**, not a census of businesses that exist on the ground.

### Coles Bay eat
Google `where to eat near Freycinet` top organics were **operator homepages**, not a roundup: The Edge (Edge of the Bay), The Bay Restaurant / Freycinet Lodge, Geographe, Freycinet Marine Farm.  
DT listings add Granite Freycinet, Richardson's Bistro, Hazards Bar and Lounge, Mount Paul Lounge.  
**Missing from the traveller query:** independent Coles Bay cafes beyond Granite/Geographe; almost no **Swansea restaurant** names leaked into the Freycinet-eat query. Demand is Freycinet; names shown are lodge + marine farm + two town venues.

### Swansea
On `things to do between Hobart and Freycinet` (fetched Freycinet Experience Walk): **Milton Vineyard, Devil's Corner, Melshell Oyster Shack, East Coast Heritage Museum**. Town is a stop; **no sit-down restaurant brand** (Saltshaker etc.) appeared in the 15 prompts. A later corridor diagnostic hit `eastcoasttasmania.com` dining (Saltshaker, Piermont Homestead Restaurant) — **that was not one of the 15 traveller prompts**, so it is not counted as visibility.

### Triabunna
One named operator in the 15: **The Fish Van** (Freycinet Experience Walk). Gateway to Maria Island, otherwise unnamed F&B.

### Oatlands
On Hobart→Launceston (Australian Traveller, 2 Apr 2026): **Vintage on High** (cafe) and **Callington Mill Distillery**. DT Heritage Highway names Oatlands as a sandstone town **with zero F&B operators**. Thin for a 150-building Georgian stop.

### Queenstown
**No named Queenstown F&B or hotel** in any of the 15 google-web or DT prompt rows. DT romantic page names **Nelson Falls near Queenstown** (landscape) and Strahan operators (World Heritage Cruises, Gordon River Cruises, West Coast Wilderness Railway). Queenstown town is a hole.

### Richmond F&B
`best things to do near Richmond` Google organics were **heritage walk listings**, not restaurant lists. Commercial F&B that *did* get named (mostly DT Richmond destination page + AT Hobart→Launceston): Richmond Bakery, Sweets and Treats, Federation Artisan Chocolate, Wicked Cheese Company, Coal River Farm — **bakery / lolly / chocolate / cheese / farm**, not restaurants. No named Richmond restaurant or pub in the 15-prompt set.

### Other thin notes
- **Cheap Hobart stay:** five operator/OTA homepages (Argyle Motor Lodge, Waratah Hotel, Mayfair Plaza Motel, Waterfront Lodge Motel, Backpackers Imperial). No independent listicle. Chain flags absent from this query.
- **Hidden attractions:** returned Mole Creek caves, Tarkine, Port Davey, SW kayak expeditions — not small-town “hidden” operators.
- **Salamanca restaurants:** operator SEO (Ball & Chain, Rockwall, Peppina) after the Spain misfire. DT listings: Rockwall, Manky Sally's, Honey Badger, Waterman's, Lēoht. No shared “best of” editorial that both Google and DT agree on.

---

## 4. Correlation candidates (labelled CORRELATION, not causation)

Patterns in this pass. Do **not** treat as proof that Wikipedia or ATDW *causes* Google ranking.

| Signal | What showed up | What did not |
|---|---|---|
| **Dedicated Wikipedia = yes** | LARK Distillery; Hellyers Road Distillery; Overeem Whisky; Moorilla Estate; MONA; Callington Mill; Cataract Gorge; Salamanca Market | These are also high-brand / long-running. |
| **Dedicated Wikipedia = no, still web-visible** | Saffire Freycinet (owns romantic + luxury SEO); Pooley Wines; Sullivans Cove Distillery (404); Freycinet Marine Farm; Coal River Farm; Pumphouse Point (404); Freycinet Lodge; Curringa Farm; The Agrarian Kitchen | **CORRELATION candidate:** luxury/experience SEO and official DT listings can substitute for a Wikipedia page. |
| **Wikipedia mention-only (other article)** | Saffire + Freycinet Lodge + Cradle Mountain Chateau on *Federal Group*; Sullivans Cove on *Australian whisky*; Penny Royal inside *Cataract Gorge* | Mention is not a substitute for a dedicated page in this dataset. |
| **ATDW / Discover Tasmania listing** | DT Richmond is the richest named-operator page in the test. DT farm-experiences story names 20+ makers. DT Cradle hub names the four main stays. | **CORRELATION candidate:** ATDW listing predicts *DT search* visibility. It does **not** predict Google organic for “best X” (those were often operator homepages). DT whisky search titled LARK + Sullivans + Bogan Road — **not** Hellyers, Callington Mill, Belgrove, Overeem, Launceston Distillery, which Google *did* name. |
| **Official DT destination page vs Google SEO** | DT Freycinet names Marine Farm, Lodge/Bay Restaurant, Wineglass Bay Cruises, Freycinet Adventures, Freycinet Air. | **Saffire is absent** from the fetched DT Freycinet and DT romantic pages while being Google #1 for luxury and romantic. Inverse: DT Richmond names many F&B that Google “things to do Richmond” did not. |
| **Review volume (only one TA page loaded)** | Blue Eye: TA page loaded; #1/6 Battery Point, snippet #33/406 Hobart. | No full TA ranked index was fetched for other prompts — **do not infer TA ranks** for anyone else. |
| **Operator-homepage SEO** | “Best wineries / whisky / cheap stay / luxury Freycinet / Salamanca restaurant” queries return the business’s own site in positions 1–5. | **CORRELATION candidate:** paid/organic SEO on the exact traveller phrase. That is visibility, but it is not a third-party recommendation. |

Wikidata IDs confirmed this pass: MONA Q2353030; Hellyers Road Distillery Q23073609; Freycinet National Park Q930677. Saffire Wikidata hit Q7398700 is a **guitar quartet**, not the lodge.

---

## 5. Candidates looked for across multiple prompts that **never appeared**

Per the brief: a business is only marked AI/web-invisible here if it was a **named candidate we looked for** and it **did not appear** in google-web or discover-tasmania for the prompts below. Source of candidates: `/workspace/tas-tourism/opp/hotels-named.md` (independents / local flags) plus corridor F&B we expected.

**Not marked invisible:** anyone we did not actively look for.

| Candidate | Prompts checked | Result |
|---|---|---|
| Salamanca Inn | cheap Hobart stay; Salamanca restaurants; romantic TAS | **Never named** |
| The Old Woolstore Apartment Hotel | cheap Hobart stay; Salamanca/Hobart stay-adjacent | **Never named** |
| Best Western Hobart | cheap Hobart stay | **Never named** |
| Crowne Plaza Hobart | cheap Hobart stay | **Never named** |
| Vibe Hotel Hobart / Adina Hobart | cheap Hobart stay | **Never named** |
| Henry Jones Art Hotel | cheap Hobart; Salamanca; romantic | **Never named** |
| Wrest Point | cheap Hobart; romantic | **Never named** |
| DoubleTree by Hilton Hobart | cheap Hobart | **Never named** |
| Hotel Grand Chancellor Hobart | cheap Hobart | **Never named** |
| Citadines Elizabeth Street Pier | cheap Hobart stay | **Never named** |
| Country Club Tasmania (Prospect Vale) | family Launceston; Hobart→Launceston | **Never named** |
| Hotel Verge (Launceston) | family Launceston | **Never named** |
| Mantra Charles | family Launceston | **Never named** |
| Hotel Grand Chancellor Launceston | family Launceston | **Never named** |
| Aspect Tamar Valley Resort | vineyard experience; family Launceston | **Never named** |
| Peppers Silo | family Launceston; Hobart→Launceston | **Not in the glovebox guide or family listicles.** A *related* Australian Traveller “day trips from Hobart” block on the same Hobart→Launceston URL named Peppers Silo / Grain of the Silo — off-prompt sidebar, not counted as a hit. |
| ibis Styles Hobart / Mövenpick Hotel Hobart | cheap Hobart stay | **Not in cheap-stay top 5.** Same AT sidebar named both as Hobart bases — off-prompt, not counted. |
| MACq 01 | cheap Hobart; wineries Hobart (Cheeky Vino stay section) | Named in Cheeky Vino *where we stayed* (wineries-near-Hobart editorial), **not** in cheap/luxury/romantic stay prompts. Not invisible; not broadly visible either. |
| Saltshaker Restaurant (Swansea) | eat Freycinet; Hobart→Freycinet; romantic | **Never in the 15 prompts.** Only on a non-prompt eastcoasttasmania.com diagnostic. |
| Smelters Restaurant / Silver Hills (Queenstown) | hidden attractions; romantic; Hobart→Launceston (wrong road) | **Never named.** |
| The Kentish / Bunch (Oatlands) | Hobart→Launceston | **Never named.** Only Vintage on High + Callington Mill Distillery. |

---

## 6. Method limits (so this is not over-read)

- This is **Google organic + Discover Tasmania + Wikipedia**, not ChatGPT / Gemini / Perplexity logged-in answers.
- Absence of AI Overview text ≠ “Google has no AI answer”; the fetch tools simply did not return one.
- `cited: false` in JSONL means the name appeared on **the operator’s own ranking page**, not a third-party recommendation.
- Frequency ≠ quality. Coal River Farm and Freycinet Marine Farm win because they sit on **multiple itineraries** (wine, farm, Richmond, east coast), not because an AI “chose” them.
- Wikipedia 404s were fetched (Saffire, Pumphouse Point, Pooley Wines, Sullivans Cove Distillery). Mention-on-another-page is recorded separately.

---

## Return summary

**Top 15 most-visible:** Coal River Farm; Freycinet Marine Farm; Freycinet Lodge / The Bay Restaurant; Richmond Gaol; Pooley Wines; Sullivans Cove Distillery; LARK Distillery; Saffire Freycinet; Devil's Corner; Richmond Bakery; Callington Mill Distillery; Melshell Oyster Shack; Moorilla/MONA; Every Man and His Dog Vineyard; Discovery Resorts / Cradle Mountain Lodge (Cradle-query dominant).

**Thin corridors:** Coles Bay eat (lodge + marine farm + Geographe/Granite/Edge; no Swansea restaurants in-query); Swansea (wineries/oysters, no restaurant brands in the 15); Triabunna (Fish Van only); Oatlands (Vintage on High + mill distillery; DT names none); Queenstown (zero named town operators); Richmond F&B (bakery/lolly/chocolate/cheese/farm — no restaurants).

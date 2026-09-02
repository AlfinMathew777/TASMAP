# Tasmanian tourism opportunity ranking
**Date:** 2 September 2026 (Australia/Hobart)
**Marker:** CORRECTION APPLIED — Bayside / Pembroke / Campbell Town Hotel / Man O'Ross HAVE sites
**Status:** first scored pass on a locked 500-operator universe + tested digital overlay. Not a firm-level sales list.

## Inputs used (as they sat on disk)

| File | n | Role |
|---|---:|---|
| `operators.jsonl` | 500 | **Universe lock.** ATDW/Discover Tasmania harvest, mix-capped from 923 TAS-named extracts (200 stay / 150 F&B / 70 tours / 30 attraction / 50 hire). West Coast only **8** rows in the sample. |
| `digital-scores.jsonl` | 97 | Tested digital overlay (New Bot cited 43, then 78; **file now 97**). `review_count` / `rating` **all null**. |
| `hotels-named.md` | — | Named hotels/towns from TasStay. Hunches ≠ scores. |
| `investment.md` | — | DA / grant / hiring tiers. Spirit + Freycinet shuttle = infrastructure, not operator capex. |
| `ai-tests.jsonl` + live AI reports | — | AI 0 only if multi-prompt tested. Claude / Perplexity / Copilot untested ≠ invisible. |
| TVS Snapshot YE Mar 2026 / STR Jun 2026 / PWS 2024–25 | — | **Region/park/state demand only.** Always `is_proxy=true` when applied to a cafe or hotel. |

## Formula

Opportunity band for a **cluster** (place × business type):

1. **Demand (proxy):** TVS region visitors + nights, PWS counters, STR commercial occupancy (winter trough vs YE), gateway (HBA/LST/Spirit/cruise) if the place sits on that flow. Label `demand_grain` + `is_proxy=true`. Never copy a region or park total onto one venue as its covers.
2. **Low digital (tested names only):** share of *tested* names in that place that are `weak` or `none` in `digital-scores.jsonl`. Untested names stay **UNKNOWN**, never 0.
3. **Investment:** named DA/grant/tier from `investment.md` in that place. Infrastructure is gateway context, not operator intent.
4. **AI:** UNKNOWN unless that **name** was tested across **multiple** traveller prompts. Destination-prompt absence is not AI 0.

Band: **High** if strong proxy demand AND ≥2 live tested weak/none in the place; **Medium-high** if thinner; **Medium** otherwise. Independents with tested weak/none outrank chain-flag `moderate`. Composite is a band, not a fake 0–100. Missing pillar = UNKNOWN, not 5.

## Correction applied (New Bot, 2 Sep 2026)

**Do not score as digital-absent** (sites exist; `digital_strength=moderate` in the current jsonl):

- Bayside Hotel St Helens — `https://baysidehotel.com.au/` (2 Cecilia St). Earlier Prospect/Lauderdale discard was **wrong for this property**.
- Pembroke Hotel Sorell — `https://www.pembrokehotel.com.au/`
- Campbell Town Hotel & Motel — `https://tascampbelltownhotel.com.au/`
- Man O'Ross Hotel / The Ross Hotel — `https://therosshotel.com.au/`

**Hotel Verge** = weak-site (house-rules page), **not** invisible.

**Silver Hills Motel Queenstown** is `moderate` with a live site in the current 97-row file. It is **not** on the digital-absent list even though an earlier flag listed it.

Dropped contamination (not scored): Hub Derby ≠ Hub Seaside Binalong Bay; Cooinda ≠ Beachfront Bicheno; `die-aussicht.de`; Zhen Bao Port Sorell 7307 ≠ Sorell 7172; Spring Bay Eco ABN QLD; Queenstown NZ; Empire Deloraine ≠ Empire QT; Salamanca Galleria ≠ Salamanca Inn.

**Join to locked 500:** 9 of 97 digital rows matched a name+town in `operators.jsonl`. The 500 is a **capped sample** (West Coast n=8). **Not in the 500 ≠ off ATDW statewide.** Gap pubs are scored from the digital overlay, not from an ATDW-missing claim.

**Reviews:** `review_count` non-null in digital-scores = **0**. All treated as null. Do not invent.

---

## Top 10 opportunity clusters

### 1. East Coast F&B × Freycinet–Bay of Fires–Maria Island flow
- **Band:** High
- **Demand:** TVS East Coast YE Mar 2026: **445,600** visitors (+5.5%), **1.115m** nights (+10.6%), record for both (`01-visitor-demand.md` Snapshot p.7). PWS Freycinet **287,000** FY2024–25 (+2%, highest of 14 sites); PWS Maria Island **74,000** (+39%, record) (`05-attractions-events.md`). STR East Coast commercial occupancy **44.1%** Jun 2026 vs **66%** YE Jun 2026 (winter trough vs high annual). TasPorts FY26: Coles Bay **3** scenic cruise visits. Freycinet Lodge / Saffire are moderate (not the gap).
- **demand_grain:** TVS region East Coast + PWS Freycinet/Maria + STR East Coast + Coles Bay cruise calls
- **is_proxy:** `true`
- **Digital (tested):** Live weak: **Iluka Tavern** Coles Bay (no own site); **Granite Freycinet** (no site); **Le Coq Bicheno** + **Governors Bicheno** (thin brochure); **Trimboli's St Helens** (FB/aggregators); **Hub Seaside Binalong Bay** (DT only; Derby URL is contamination); **Spring Bay Hotel** Triabunna (thin/stale); **Tandara Motor Inn** Triabunna (official URL HTTP 404). Lodge/Saffire/Eastcoaster/Lobster Shack/Easy Tiger = moderate. **Bayside St Helens = moderate (HAS site) — not a gap.**
- **AI:** UNKNOWN at operator level for the gap names (not multi-prompt tested). Live Gemini/ChatGPT “eat near Freycinet” surfaced Freycinet Lodge / Marine Farm (visible, not gaps). Absence from that prompt family is not AI 0.
- **Investment:** Freycinet Visitor Gateway **abandoned 30 Jul 2026**; **$8.9m** of state money redirected to in-park works + **$5m** east/south projects. **Infrastructure, not pub capex.** Operator DAs for these F&B names: **UNKNOWN**.
- **Why:** Highest annual East Coast visitors on record, winter commercial occupancy in the 40s, record Maria Island counters, and a dense pocket of *tested* weak/none independents on the Coles Bay–Bicheno–St Helens–Triabunna string. Chain lodges already have sites.
- **Named examples:** Iluka Tavern; Granite Freycinet; Le Coq; Governors; Trimboli's; Hub Seaside; Spring Bay Hotel; Tandara Motor Inn

### 2. West Coast pubs/motels × Queenstown TAS / Lyell Hwy (not NZ)
- **Band:** High
- **Demand:** TVS West Coast YE Mar 2026: **216,700** visitors (+3.0%), **567,500** nights (+4.8%). STR West Coast occupancy: **no data**. Derwent Bridge sits on Hobart–Strahan / Overland pass-through (West Coast + South overlap; **do not add** region totals). WCWR + Empire QT are moderate.
- **demand_grain:** TVS region West Coast
- **is_proxy:** `true`
- **Digital (tested):** Live weak: **Railway Hotel Queenstown TAS** (no confirmed live operator site); **Hotel Queenifornia** (thin Mountain View Motel site); **Hungry Wombat Cafe** Derwent Bridge (mill/template URL); **Mimso Kitchen** (no site); **Paragon Theatre** (thin); **Central Hotel Zeehan** (no site). Hamer's + The Kitchen Strahan = weak as own brands (parent Strahan Village is moderate). **Silver Hills Motel = moderate — not a gap.** Empire QT, Penghana, WCWR, Strahan Village = moderate.
- **AI:** UNKNOWN. Queenstown queries must stay `Queenstown Tasmania`. NZ QT hits dropped. Gap names not multi-prompt tested.
- **Investment:** Operator DAs for these pubs: **UNKNOWN**. West Coast ATDW sample in the locked 500 is only **8** rows — a harvest-cap artefact, not a measured ATDW gap.
- **Why:** Real West Coast visitor volume, unpublished STR, and several *tested* Queenstown/Derwent Bridge independents with no or mill-quality sites. Do not treat Empire QT or Silver Hills as invisible.
- **Named examples:** Railway Hotel QT; Hotel Queenifornia; Hungry Wombat; Mimso Kitchen; Paragon Theatre; Central Hotel Zeehan

### 3. Midland / Heritage Highway stopover F&B (Sorell → Perth TAS)
- **Band:** High
- **Demand:** No TVS “Midlands” region. Proxy = **drive corridor** between South (**1.098m** visitors) and North (**793,000**). Fast Facts: air departures **Hobart Airport 66%**, **Launceston Airport 30%**. Visitor share of AADT: **UNKNOWN**. Do not paste South+North onto one pub.
- **demand_grain:** gateway HBA–LST highway corridor (not a TVS region)
- **is_proxy:** `true`
- **Digital (tested):** Live weak: **Gordon Highlander Hotel Sorell** (no operator site); **Ross Village Bakery and Inn** (dated site, stay URL 404); **Queens Head Inn Perth TAS** (no operator site; not Perth WA). **Tasmania Shop Campbell Town** scores weak because `thetasmaniashop.com.au` is the **St Helens** shop. **NOT gaps:** Pembroke, Campbell Town Hotel & Motel, Man O'Ross / The Ross Hotel, Kentish, Callington Mill, Belgrove, Old Kempton Distillery (all moderate with sites).
- **AI:** UNKNOWN. Prompt “Hobart to Launceston stops” was run; Coal River Farm / Richmond Gaol were visible. These pubs were not named across multiple prompts → not AI 0.
- **Investment:** Huntington Tavern Kempton vacant/for sale — **closed/dark, not live OPP**. The Imbibers Oatlands closed 2024. No live DA for Gordon Highlander / Queens Head / Ross bakery: **UNKNOWN**.
- **Why:** The HBA–LST drive is the state’s main land spine. Tested holes are the no-site Sorell tavern, thin Ross bakery/stay, and Perth TAS inn — not the hotels that now have sites.
- **Named examples:** Gordon Highlander; Ross Village Bakery and Inn; Queens Head Inn Perth TAS; Tasmania Shop Campbell Town (wrong-town URL)

### 4. Triabunna / Maria Island ferry-gate stay+pub
- **Band:** Medium-high
- **Demand:** TVS East Coast **445,600** visitors (is_proxy). PWS Maria Island **74,000** FY2024–25 (record). Ferry passenger census **UNKNOWN** in files opened for this pass. STR East Coast Jun **44.1%**.
- **demand_grain:** TVS East Coast + PWS Maria Island + town-as-ferry-gate
- **is_proxy:** `true`
- **Digital (tested):** **Tandara Motor Inn** — official URL HTTP 404 (Wix) on 2 Sep 2026. **Spring Bay Hotel** — thin/stale. Spring Bay Eco/Mill = moderate, not a gap. Do not use QLD ABN as a QLD hotel.
- **AI:** UNKNOWN (not multi-prompt tested).
- **Investment:** UNKNOWN for these two operators.
- **Why:** Two tested-broken/thin stay-pubs sitting on the Maria Island jump-off, inside a high-volume East Coast year, a record park counter, and a winter occupancy trough.
- **Named examples:** Tandara Motor Inn; Spring Bay Hotel

### 5. Derwent Bridge / Lyell Hwy pass-through cafe
- **Band:** Medium-high
- **Demand:** Place sits on Hobart–Strahan / Overland pass-through. Region proxy = West Coast **216,700** and/or South **1.098m** — **do not add them**. Operator covers: UNKNOWN.
- **demand_grain:** West Coast TVS (pass-through) / South overlap
- **is_proxy:** `true`
- **Digital (tested):** **Hungry Wombat Cafe** `weak` (mill URL `hungry-wombat-cafe.store`). Derwent Bridge Wilderness Hotel = moderate. Wall in the Wilderness cafe **permanently closed** — not live OPP.
- **AI:** UNKNOWN.
- **Investment:** UNKNOWN.
- **Why:** Last cafe before the park on a real pass-through, with no operator-quality site. One name, high place demand, tested weak digital.
- **Named examples:** Hungry Wombat Cafe

### 6. Coles Bay independent F&B in the shadow of listed lodges
- **Band:** Medium-high
- **Demand:** Same East Coast TVS **445,600** / PWS Freycinet **287,000** / STR **44.1%** Jun (is_proxy). Coles Bay 3 scenic cruise visits FY26. Freycinet Lodge + Saffire = moderate/high brand, **weak OPP**.
- **demand_grain:** TVS East Coast + PWS Freycinet + Coles Bay cruise
- **is_proxy:** `true`
- **Digital (tested):** **Iluka Tavern** — only licensed tavern in Coles Bay, no own website (sentence on BIG4 Iluka). **Granite Freycinet** — no marketing site. Ice Creamery / Ge'ographe / Marine Farm = moderate.
- **AI:** Lodge/Marine Farm visible on Freycinet eat prompts. Iluka + Granite **not** shown as multi-prompt recs → AI still UNKNOWN not 0.
- **Investment:** Gateway project **tier 0** as originally scoped; in-park **$8.9m** funded (infrastructure). No tavern DA: UNKNOWN.
- **Why:** Highest-intent East Coast node. The lodges are fine digitally. The tavern and a no-site F&B next to them are the gap.
- **Named examples:** Iluka Tavern; Granite Freycinet

### 7. Launceston independent hotel with a non-booking website
- **Band:** Medium
- **Demand:** TVS North YE Mar 2026: **793,000** visitors (+8.4%, record vs 2019 +11.7%), **2.358m** nights. STR Northern occupancy Jun 2026 **68.0%**, YE **78%**. Operator occupancy for Verge: UNKNOWN.
- **demand_grain:** TVS region North + STR Northern
- **is_proxy:** `true`
- **Digital (tested):** **Hotel Verge** `weak` — live page is guest-info / house-rules, not a marketing/booking homepage. Website exists ≠ strong. **Not invisible.** Peppers Silo, Grand Chancellor LTO, Country Club = moderate chain/resort, not gaps. Verge is **not** in the locked 500 sample (not proof off ATDW).
- **AI:** A YouTube video of Verge was kept as TAS (TAS-ONLY-FILTER). That is social, not a multi-prompt LLM rec. AI = UNKNOWN.
- **Investment:** Fragrance 179-room LTO hotel **under construction** (tier 3, $62m Examiner) — competitor supply, not Verge capex. Verge own invest: UNKNOWN.
- **Why:** Independent in a record North year whose site does not convert. Digital gap is quality, not absence.
- **Named examples:** Hotel Verge

### 8. Sorell highway tavern (Hobart–airport / Tasman Hwy edge)
- **Band:** Medium
- **Demand:** TVS South **1.098m** visitors (is_proxy). Sorell sits on the Hobart–airport / Tasman Peninsula / East Coast road mix. Town visitor count: UNKNOWN. PAHSMA Port Arthur is Tasman-corridor overlap, **not** Sorell covers.
- **demand_grain:** TVS South + highway town
- **is_proxy:** `true`
- **Digital (tested):** **Gordon Highlander Hotel** — no operator website; directories only. **Pembroke HAS a site** (moderate) — not a gap. Indian Chilli Club, Zhen Bao (Sorell 7172 not Port Sorell), Saigon Express, Schofield Distillery = moderate.
- **AI:** UNKNOWN.
- **Investment:** UNKNOWN.
- **Why:** One tested no-site tavern on the southern highway edge. Do not bundle Pembroke into the gap.
- **Named examples:** Gordon Highlander Hotel

### 9. Perth TAS + Ross Heritage Hwy inns (not Perth WA, not NSW Ross)
- **Band:** Medium
- **Demand:** Same HBA–LST corridor proxy as cluster 3. Town counts UNKNOWN.
- **demand_grain:** HBA–LST highway corridor
- **is_proxy:** `true`
- **Digital (tested):** **Queens Head Inn** Perth TAS 7300 — no operator site. **Ross Village Bakery and Inn** — thin site, stay 404. **Man O'Ross / The Ross Hotel HAS a site** (moderate) — not a gap. Adams Distillery Perth TAS = moderate.
- **AI:** UNKNOWN.
- **Investment:** UNKNOWN.
- **Why:** Two tested-thin names after subtracting the hotels that actually launched sites.
- **Named examples:** Queens Head Inn; Ross Village Bakery and Inn

### 10. Locked-universe ATDW sample vs tested overlay (method cluster, not a place)
- **Band:** Medium (watch)
- **Demand:** State TVS **1.404m** visitors YE Mar 2026 — **state proxy only**, not attachable to a cafe.
- **demand_grain:** state TVS
- **is_proxy:** `true`
- **Digital:** Tested overlay **97** names; **9** join to the locked 500. Strength mix in file: moderate 73, weak 22, none 2. **457** of the 500 have digital=UNKNOWN (not 0). Weak/none live names are almost all **outside** the 500 sample because the harvest mix-capped West Coast to 8 and did not take the liquor-seed pubs. That is a **coverage hole in the sample**, not a measured statewide ATDW miss.
- **AI:** Four names cleared 3+ traveller prompts in `ai-visibility.md` (Coal River Farm, Freycinet Marine Farm, Bay Restaurant/Freycinet Lodge, Richmond Gaol). None of those are digital-gap OPP.
- **Investment:** Citadines opened Aug 2026 (tier 3); Adina due Oct 2026 (tier 3); Kangaroo Bay hotel not approved (tier 2); Spirit IV/V commercial 31 Oct 2026 (infrastructure).
- **Why:** Next pass should digital-test the rest of the 500 (esp. East Coast 95 + North West 50 + West Coast 8) rather than inventing ATDW gaps for licence pubs.
- **Named examples:** (sample coverage, not a venue list)

---

## Named TAS businesses — digital-gap candidates (live)

Digital from `digital-scores.jsonl` only. Demand is region/corridor proxy (`is_proxy=true`). AI = UNKNOWN (not multi-prompt tested). `review_count` = null. ATDW column = match in **locked 500 sample**, not statewide ATDW.

| Name | Town | digital_strength | website | AI | in locked 500 | invest | opp note |
|---|---|---|---|---|---|---|---|
| Iluka Tavern | Coles Bay | weak | none | UNKNOWN | N (not in 500 sample) | UNKNOWN | no own site; BIG4 sentence only |
| Granite Freycinet | Coles Bay | weak | none | UNKNOWN | N | UNKNOWN | no marketing site |
| Le Coq Bicheno | Bicheno | weak | thin site | UNKNOWN | N | UNKNOWN | brochure page |
| Governors Bicheno | Bicheno | weak | thin site | UNKNOWN | N | UNKNOWN | one-line tagline |
| Trimboli's St Helens | St Helens | weak | none | UNKNOWN | N | UNKNOWN | FB/aggregators only |
| The Hub Seaside Binalong Bay | Binalong Bay | weak | none | UNKNOWN | N | UNKNOWN | DT only; Derby URL dropped |
| Spring Bay Hotel | Triabunna | weak | thin/stale | UNKNOWN | N | UNKNOWN | thin family-pub site |
| Tandara Motor Inn | Triabunna | weak | URL 404 | UNKNOWN | N | UNKNOWN | Wix ConnectYourDomain 404 |
| The Hungry Wombat Cafe | Derwent Bridge | weak | mill URL | UNKNOWN | N | UNKNOWN | not operator-quality |
| The Railway Hotel Queenstown Tasmania | Queenstown TAS | weak | none confirmed | UNKNOWN | N | UNKNOWN | no live operator site |
| Hotel Queenifornia | Queenstown TAS | weak | thin Mountain View site | UNKNOWN | N | UNKNOWN | incomplete rebrand |
| Mimso Kitchen | Queenstown TAS | weak | none | UNKNOWN | N | UNKNOWN | no site |
| The Paragon Theatre | Queenstown TAS | weak | thin | UNKNOWN | N | UNKNOWN | phone-only restaurant |
| Central Hotel | Zeehan | weak | none | UNKNOWN | N | UNKNOWN | no site |
| Gordon Highlander Hotel | Sorell | weak | none | UNKNOWN | N | UNKNOWN | directories only |
| Ross Village Bakery and Inn | Ross | weak | thin; stay 404 | UNKNOWN | N | UNKNOWN | broken booking path |
| The Queens Head Inn | Perth TAS | weak | none | UNKNOWN | N | UNKNOWN | not Perth WA |
| The Tasmania Shop Campbell Town | Campbell Town | weak | wrong-town URL | UNKNOWN | N | UNKNOWN | tasmaniashop.com.au is St Helens |
| Hotel Verge | Launceston | weak | house-rules site | UNKNOWN | N | UNKNOWN | weak-site, **not invisible** |
| Hamer's Hotel | Strahan | weak | parent-only | UNKNOWN | N | UNKNOWN | own brand rides Strahan Village |
| The Kitchen | Strahan | weak | parent-only | UNKNOWN | N | UNKNOWN | own brand rides Strahan Village |

## Named businesses that are NOT digital-absent (correction)

| Name | Town | digital_strength | website | note |
|---|---|---|---|---|
| Bayside Hotel St Helens | St Helens | moderate | https://baysidehotel.com.au/ | HAS site (2 Cecilia St). Earlier Prospect discard was wrong for this property. |
| Pembroke Hotel | Sorell | moderate | https://www.pembrokehotel.com.au/ | HAS site |
| Campbell Town Hotel & Motel | Campbell Town | moderate | https://tascampbelltownhotel.com.au/ | HAS site |
| Man O'Ross Hotel (The Ross Hotel) | Ross | moderate | https://therosshotel.com.au/ | HAS site |
| Silver Hills Motel | Queenstown TAS | moderate | https://www.silverhillsmotel.com.au/ | HAS site — not a gap in the current 97-row file |

## Closed / dark — do not rank as live OPP

| Name | Town | digital_strength | why |
|---|---|---|---|
| Huntington Tavern | Kempton | none | CRE 11 Apr 2025 vacant/for sale; site HTTP 500 |
| The Imbibers | Oatlands | none | Closed 15 Aug 2024 (Pulse); company deregistered 29 Oct 2025 |
| Orangepete's Rusty Iron | Queenstown TAS | weak | **Not an open restaurant operator.** HappyCow page loaded as CLOSED Aug 2025 (Rusty Iron Thai). Cafe continues on `mtlyellmotorinn.com` (do not copy that page's 4.8/101 into review_count). Licence brand has no live dedicated site. |
| The Wall in the Wilderness cafe | Derwent Bridge | n/a (parent moderate) | Cafe permanently closed on operator homepage |

## Chain / moderate — not digital-gap OPP

Crowne Plaza, Vibe, MACq 01, Henry Jones, Wrest Point, Accor/Hilton/Marriott (ibis, DoubleTree, Mövenpick, The Tasman), Grand Chancellor Hobart & Launceston, Peppers Silo, Country Club Tasmania, Freycinet Lodge, Saffire, Empire Hotel Queenstown TAS, Eastcoaster, Kentish, Callington Mill Distillery, Salamanca Inn, Old Woolstore, Citadines, Aspect Tamar Valley, Penghana B&B, WCWR, Strahan Village, Risby Cove, Lobster Shack, Easy Tiger, Belgrove, Bayside St Helens, Pembroke, Campbell Town Hotel, The Ross Hotel, Silver Hills Motel.

---

## Method notes

- Digital tested **97** / universe **500**. Join **9**. Untested 500-members digital = UNKNOWN.
- `operators.jsonl` is mix-capped (East Coast 95, North 94, North West 50, West Coast **8**, King 14, Flinders 8, Hobart and South 231). Licence-seed pubs were not a name source for the 500.
- Demand figures: TVS Snapshot YE Mar 2026 p.7; STR Jun 2026 regional occupancy; Fast Facts air split; TasPorts FY26 cruise; PWS 2024–25 Freycinet 287,000 / Maria Island 74,000. Regional spend: UNKNOWN.
- Live AI: Gemini 6/6, ChatGPT 5–6/6, Perplexity/Claude/Copilot **not tested**. Score 0 not assigned for untested models (`AI-VISIBILITY-LIVE-REPORT.md`).
- Iluka Tavern was named on Gemini+ChatGPT “eat near Freycinet” in an earlier live report — that is **AI-visible**, so Iluka is a **digital** gap not an AI gap. Still listed because own website is none.

## Do-not-invent register

- Review counts / Google or TripAdvisor ratings (all null in digital-scores).
- GBP for names not loaded.
- Operator-level occupancy, covers, or AADT visitor share.
- AI 0 for names not multi-prompt tested; AI 0 for Claude/Perplexity/Copilot.
- Digital 0 for the untested 457 in the 500, or any unnamed firm.
- Statewide “not on ATDW” from a miss on the capped 500.
- Queenstown NZ, Perth WA, Swansea NSW, Port Sorell as Sorell, Hub Derby as Binalong Bay.
- Grant/DA dollars not in `investment.md`.
- Named businesses not in `hotels-named.md`, `digital-scores.jsonl`, `operators.jsonl`, or licence seed.

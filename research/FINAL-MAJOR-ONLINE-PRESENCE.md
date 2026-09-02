# FINAL — Major Tasmanian tourism / visitor-economy online presence

**As at:** 2 Sep 2026, 12:02 PM AEST  
**Scope:** Tasmania only. Operating named hotels/lodges, flagship F&B, distilleries, major attractions.  
**Not majors:** ATDW holiday houses, STR stock, pipeline hotels, Spirit of Tasmania / airports (gateways, not operators).  
**Method:** Folded verified `social-accounts-tas.csv`, `scrapling-tas-fetch.jsonl`, `digital-scores.jsonl`, `hotels-named.md`. Official sites + footer socials via Scrapling Fetcher **0.4.15** `impersonate=chrome`. No IG/FB/X login. **Followers = UNKNOWN** (not invented). Review counts not invented.

## Counts

| Metric | n |
|---|---:|
| **Majors (operating)** | **52** |
| online_presence **YES** | 47 |
| online_presence **PARTIAL** | 3 |
| online_presence **NO** | 0 |
| online_presence **UNKNOWN** | 2 |
| hotel | 30 |
| f&b | 7 |
| distillery | 8 |
| attraction | 7 |

**Presence rules**

- **YES** — live own website (HTTP 200) **or** verified own social
- **PARTIAL** — listing-only or parent-only (Accor ALL, BIG4 park page). Parent-only is never YES
- **NO** — no site and no social
- **UNKNOWN** — untested / bot-wall / captcha this pass (not 200, not 404)

## Contamination dropped

- NZ Queenstown (any NZ Queenstown hotels/venues) — dropped
- Accor ALL brand pages — ibis Styles Hobart (all.accor.com/hotel/B040) and Mantra Charles (all.accor.com/hotel/B3K9) not counted as own websites
- BIG4 national socials / park page for Iluka Tavern (big4.com.au, big4holidayparks, big4Iluka) — parent-only
- Tasmania Shop St Helens identity mixup (thetasmaniashop.com.au is St Helens, not Campbell Town) — dropped
- Corowa NSW distillery — dropped
- Brunswick Melbourne — dropped
- 200 ATDW holiday houses — not treated as majors

## Pipeline appendix — NOT operating stock

Do not mix these into the majors table.

| Name | Town | Status |
|---|---|---|
| Adina Hobart | Hobart | Not open (due H2 2026 in Feb 2026 press); same complex as Vibe. Not trading. |
| Kangaroo Bay hotel (Chambroad) | Bellerive / Kangaroo Bay | Not approved / not trading. |
| Hanging Garden Hotel (DarkLab/Riverlee) | Hobart CBD | Proposed; no DA in sources. Not trading. |
| Fragrance City Park hotel Launceston 179 | Launceston CBD | Named pipeline; GapMaps inconsistent with open stock. Not trading. |
| The Gorge Hotel | Launceston | Approved (GapMaps). Not trading. |
| 4–6 Boland Street hotel | Launceston | Approved 2021; may not proceed. Not trading. |

## Full table

| Name | Town | Type | Website | Live | Instagram | Facebook | YouTube | TikTok | X | Presence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Salamanca Inn | Hobart | hotel | https://www.salamancainn.com.au/ | 200 | — | https://www.facebook.com/SalamancaInnHotel | — | — | — | **YES** | Instagram UNKNOWN this pass (not in footer). Facebook from verified social-accounts-tas.csv (Salamanca Inn Hobart). Prior fuzzy-match wrongly attached Birdsong FB — corrected. |
| Old Woolstore Apartment Hotel | Hobart | hotel | https://www.oldwoolstore.com.au/ | 200 | https://www.instagram.com/theoldwoolstore | https://www.facebook.com/TheOldWoolstore | — | — | — | **YES** |  |
| Best Western Hobart | Hobart | hotel | https://bestwesternhotelhobart.com.au/ | 200 | https://www.instagram.com/bestwesternhobart | https://www.facebook.com/BestWesternHobart | — | — | — | **YES** |  |
| Crowne Plaza Hobart | Hobart | hotel | https://hobart.crowneplaza.com/ | 200 | https://www.instagram.com/hobartcrowneplaza | https://www.facebook.com/HobartCrownePlaza | https://www.youtube.com/@crowneplazahobart413 | — | — | **YES** |  |
| Vibe Hotel Hobart | Hobart | hotel | https://vibehotels.com/book-accommodation/hobart/hotel-hobart/ | 200 | https://www.instagram.com/vibehotels | https://www.facebook.com/VibeHotels | — | — | — | **YES** | TFE property page HTTP 200 (36 Argyle St). Footer socials are Vibe Hotels brand-wide (vibehotels), not Hobart-only. |
| MACq 01 | Hobart | hotel | https://www.macq01.com.au/ | 200 | https://www.instagram.com/macq01 | https://www.facebook.com/macq01 | https://www.youtube.com/channel/UCAs8j_wAhVU0fnqkRIQLLmg | — | — | **YES** |  |
| Henry Jones Art Hotel | Hobart | hotel | https://www.thehenryjones.com/ | 200 | https://www.instagram.com/thehenryjones | https://www.facebook.com/thehenryjones | — | — | https://twitter.com/TheHenryJones | **YES** |  |
| Wrest Point | Hobart | hotel | https://wrestpoint.com.au/ | 200 | https://www.instagram.com/wrestpoint | https://www.facebook.com/wrestpoint | — | https://www.tiktok.com/@wrestpoint_tasmania | — | **YES** |  |
| ibis Styles Hobart | Hobart | hotel | — | — | — | — | — | — | — | **PARTIAL** | Accor ALL brand page dropped (all.accor.com/hotel/B040). No property-owned site used. Parent-only → PARTIAL not YES. |
| DoubleTree by Hilton Hobart | Hobart | hotel | https://www.hilton.com/en/hotels/hbamadi-doubletree-hobart/ | 403 | — | — | — | — | — | **UNKNOWN** | Hilton property URL HTTP 403 (Akamai/bot wall). No footer socials. Operating (opened Oct 2024) per hotels-named.md; presence untested this pass. |
| Mövenpick Hotel Hobart | Hobart | hotel | https://www.movenpick.com/en/australia-pacific/australia/hobart/hotel-hobart.html | 200 | https://www.instagram.com/movenpickhotels | https://www.facebook.com/MovenpickHotels | https://www.youtube.com/user/moevenpickhotels | — | https://twitter.com/movenpickhotels | **YES** | Property page HTTP 200; canonical movenpick.accor.com/.../hotel-hobart.html (not all.accor.com ALL aggregator). Footer socials are Mövenpick Hotels brand-wide, not a Hobart-only account. |
| The Tasman, a Luxury Collection Hotel | Hobart | hotel | https://www.marriott.com/en-us/hotels/hbalc-the-tasman-a-luxury-collection-hotel-hobart/overview/ | 200 | — | — | — | — | — | **YES** | Marriott property overview HTTP 200 but thin body (~2.6kB, likely bot-lite). No footer socials extracted. Not invented. |
| Hotel Grand Chancellor Hobart | Hobart | hotel | https://www.grandchancellorhotels.com/hotel-grand-chancellor-hobart | 200 | https://www.instagram.com/grandchancellorhobart | https://www.facebook.com/GrandChancellorHobart | — | — | — | **YES** | Property page HTTP 200. IG/FB extracted from on-page URLs (not href= footer; present in page HTML). |
| Citadines Elizabeth Street Pier | Hobart | hotel | https://www.discoverasr.com/en/citadines/australia/citadines-elizabeth-street-pier-hobart | 200 | https://www.instagram.com/DiscoverASR | https://www.facebook.com/discoverasr | https://www.youtube.com/DiscoverASR | https://www.tiktok.com/@discoverasr | https://twitter.com/DiscoverASR | **YES** | Ascott/Citadines property page HTTP 200 (opened Aug 2026). Footer socials are DiscoverASR/Ascott brand-wide, not a Hobart-only account. |
| Hotel Grand Chancellor Launceston | Launceston | hotel | https://www.grandchancellorhotels.com/hotel-grand-chancellor-launceston | 200 | https://www.instagram.com/hotelgrandchancellorlaunceston | https://www.facebook.com/HotelGrandChancellorLaunceston | — | — | — | **YES** | Property page HTTP 200. IG/FB extracted from on-page URLs (not href= footer; present in page HTML). |
| Best Western Plus Launceston | Launceston | hotel | https://bestwesternhotellaunceston.com.au/ | 200 | https://www.instagram.com/bestwesternpluslaunceston | https://www.facebook.com/BestWesternPlusLaunceston | — | — | — | **YES** |  |
| Peppers Silo | Launceston | hotel | https://www.pepperssilo.com.au/ | 200 | https://www.instagram.com/archiethesilodog | https://www.facebook.com/archiethesilodog | — | — | — | **YES** | Fetcher chrome verify=False (issuer-cert chain fail with default verify). Title Peppers Silo Hotel Launceston TAS. Footer socials are property mascot @archiethesilodog (not Peppers brand / not Accor ALL). |
| Country Club Tasmania | Prospect Vale | hotel | https://countryclubtasmania.com.au/ | 200 | https://www.instagram.com/countryclubtas | https://www.facebook.com/countryclubtas | — | — | — | **YES** |  |
| Mantra Charles Hotel | Launceston | hotel | — | — | — | — | — | — | — | **PARTIAL** | Accor ALL brand page dropped (all.accor.com/hotel/B3K9). mantracharleshotel.com.au SSL issuer-cert fail this pass; not credited. Parent-only → PARTIAL. |
| Aspect Tamar Valley Resort (Tamar Valley Resort Grindelwald) | Grindelwald | hotel | https://www.tamarvalleyresort.com.au/ | 200 | https://www.instagram.com/tamarvalleyresort | https://www.facebook.com/tamarvalley | — | — | — | **YES** | Trades as Tamar Valley Resort Grindelwald (Aspect still in DT slug). Official site HTTP 200. |
| Leisure Inn Penny Royal | Launceston | hotel | https://www.leisureinnpennyroyal.com.au/ | 200 | https://www.instagram.com/seibuprince | https://www.facebook.com/LeisureInnHotels | — | — | — | **YES** | Property page HTTP 200 (147 Paterson St, Launceston). Footer socials are Leisure Inn Hotels / Seibu Prince brand (LeisureInnHotels, seibuprince), not a Penny Royal-only account. |
| Hotel Verge | Launceston | hotel | https://hotelverge.com.au/ | 200 | https://www.instagram.com/hotelverge | https://www.facebook.com/hotelverge | — | — | — | **YES** |  |
| Saffire Freycinet | Coles Bay | hotel | https://www.saffire-freycinet.com.au/ | 200 | https://www.instagram.com/saffirefreycinet | https://www.facebook.com/SaffireTasmania | https://www.youtube.com/channel/UCwzo7fc0VoOMgyUUb0jNECQ | — | — | **YES** |  |
| Freycinet Lodge | Coles Bay | hotel | https://www.freycinetlodge.com.au/ | 200 | https://www.instagram.com/freycinetlodge | https://www.facebook.com/freycinetlodge | — | — | https://x.com/freycinetlodge | **YES** |  |
| Eastcoaster Tasmania | Orford | hotel | https://eastcoastertasmania.com.au/ | 200 | https://www.instagram.com/eastcoastertasmania | https://www.facebook.com/Eastcoastertasmania | — | — | — | **YES** | Orford TAS (1 Louisville Rd). TAS-only — not a mainland Eastcoaster. |
| Empire Hotel Queenstown TAS | Queenstown | hotel | https://www.empirehotel.net.au/ | 200 | https://www.instagram.com/empirehotelqueenstown | https://www.facebook.com/empirehotelqueenstown | — | — | — | **YES** |  |
| Peppers Cradle Mountain Lodge | Cradle Mountain | hotel | https://www.cradlemountainlodge.com.au/ | 403 | https://www.instagram.com/pepperscradlemountainlodge | https://www.facebook.com/PeppersCradleMountainLodge | — | — | — | **YES** | cradlemountainlodge.com.au HTTP 403 this pass. IG/FB from verified social-accounts-tas.csv (property handles). Presence YES via verified social. |
| Cradle Mountain Hotel | Cradle Mountain | hotel | https://www.cradlemountainhotel.com.au/ | 200 | https://www.instagram.com/cradlemountainhotel | https://www.facebook.com/cradlemountainhotel | — | — | — | **YES** |  |
| Peppina | Hobart | f&b | https://www.peppinarestaurant.com/ | 200 | https://www.instagram.com/peppinarestaurant | https://www.facebook.com/PeppinaRestaurant | — | — | — | **YES** |  |
| Freycinet Marine Farm | Coles Bay | f&b | https://www.freycinetmarinefarm.com/ | 200 | https://www.instagram.com/freycinetmarinefarm | https://www.facebook.com/freycinetmarinefarm | — | — | — | **YES** | IG handle from verified social-accounts-tas.csv (Scrapling earlier also saw a Facebook location URL — not used as the account). |
| Iluka Tavern | Coles Bay | f&b | — | — | — | — | — | — | — | **PARTIAL** | No tavern-owned site. BIG4 Iluka Holiday Centre facilities page only. BIG4 national socials not attributed. Parent-only → PARTIAL. |
| Coal River Farm | Cambridge | f&b | https://www.coalriverfarm.com.au/ | 200 | https://www.instagram.com/mr_coalriverfarm | https://www.facebook.com/coalriverfarm | — | — | — | **YES** | IG/FB from verified social-accounts-tas.csv (not in this pass's href footer). |
| Birdsong Restaurant & Bar | Hobart | f&b | https://birdsongrestaurant.com.au/ | 200 | — | https://www.facebook.com/birdsongrestaurant | — | — | — | **YES** | Facebook from verified social-accounts-tas.csv. Salamanca Inn is parent hotel, not this venue's only identity. |
| Le Coq Bicheno | Bicheno | f&b | https://www.lecoqbicheno.com/ | 200 | https://www.instagram.com/lecoqbicheno | https://www.facebook.com/lecoqbicheno | — | — | — | **YES** |  |
| The Paragon Theatre | Queenstown | f&b | https://www.theparagon.com.au/ | 200 | https://www.instagram.com/theparagontheatre | https://www.facebook.com/TheParagonTheatre | — | — | — | **YES** |  |
| Bayside Hotel St Helens | St Helens | hotel | https://baysidehotel.com.au/ | 200 | https://www.instagram.com/baysidehotelsthelens | https://www.facebook.com/baysidesthelens | — | — | — | **YES** |  |
| LARK Distillery | Hobart | distillery | https://larkdistillery.com/ | 200 | https://www.instagram.com/larkdistillery | https://www.facebook.com/LARKDistillingCo | https://www.youtube.com/channel/UCVqXGglP37sb5iQINCmDx_g | — | — | **YES** |  |
| Callington Mill Distillery | Oatlands | distillery | https://callingtonmilldistillery.com/ | 200 | https://www.instagram.com/callington_mill_distillery | https://www.facebook.com/CallingtonMillDistillery | https://www.youtube.com/channel/UCZCoDV30reVv-cf_yGTLSdQ | — | https://twitter.com/callington_mill | **YES** |  |
| Sullivans Cove Distillery | Cambridge | distillery | https://sullivanscove.com/ | 200 | https://www.instagram.com/sullivanscovewhisky | https://www.facebook.com/SullivansCoveWhisky | — | — | — | **YES** | Cellar door 1/10 Lamb Place, Cambridge TAS 7170 (not Hobart CBD). |
| Hellyers Road Distillery | Burnie | distillery | https://hellyersroaddistillery.com.au/ | 200 | https://www.instagram.com/hellyersroaddistillery | https://www.facebook.com/hellyersroaddistillery | https://www.youtube.com/@HellyersRoadDistillery | — | — | **YES** | Operator site 153 Old Surrey Rd Havenview (Burnie). Town kept as Burnie per seed; Havenview is the suburb. |
| Overeem Whisky | Huntingfield | distillery | https://overeemwhisky.com/ | UNKNOWN | — | — | — | — | — | **UNKNOWN** | Fetcher returned HTTP 202 SiteGround sgcaptcha meta-refresh (not a rendered operator page). No socials extracted this pass. Not classified 200/404. |
| Belgrove Distillery | Kempton | distillery | https://belgrovedistillery.com.au/ | 200 | https://www.instagram.com/belgrovewhisky | https://www.facebook.com/BelgroveWhisky | — | — | — | **YES** |  |
| Old Kempton Distillery | Kempton | distillery | https://oldkemptondistillery.com.au/ | 200 | https://www.instagram.com/oldkemptondistillery | https://www.facebook.com/oldkempton | — | — | — | **YES** |  |
| Forty Spotted Gin | Hobart | distillery | https://www.fortyspotted.com/ | 200 | https://www.instagram.com/fortyspottedgin | https://www.facebook.com/fortyspottedgin | — | — | — | **YES** | LARK brand/sibling. Apex fortyspotted.com SSL hostname mismatch; www.fortyspotted.com HTTP 200 (Fetcher chrome). Footer IG/FB fortyspottedgin. |
| MONA | Hobart | attraction | https://mona.net.au/ | 200 | https://www.instagram.com/monamuseum | https://www.facebook.com/MONAmuseum | https://www.youtube.com/c/MonaMuseum | — | — | **YES** |  |
| Port Arthur Historic Site | Port Arthur | attraction | https://portarthur.org.au/ | 200 | https://www.instagram.com/portarthurtas | https://www.facebook.com/portarthur | https://www.youtube.com/user/PortArthurTasmania | — | https://x.com/portarthur | **YES** |  |
| TMAG (Tasmanian Museum and Art Gallery) | Hobart | attraction | https://www.tmag.tas.gov.au/ | 200 | https://www.instagram.com/tasmuseum | https://www.facebook.com/tasmuseum | https://www.youtube.com/user/tasmanianmuseum | — | — | **YES** |  |
| Royal Tasmanian Botanical Gardens | Hobart | attraction | https://gardens.tas.gov.au/ | 200 | https://www.instagram.com/botanicalgardenstas | https://www.facebook.com/Royaltasmanianbotanicalgardens | — | — | — | **YES** |  |
| Bonorong Wildlife Sanctuary | Brighton | attraction | https://www.bonorong.com.au/ | 200 | https://www.instagram.com/bonorong | https://www.facebook.com/Bonorong | https://www.youtube.com/@bonorongwildlifesanctuaryh9851 | — | — | **YES** |  |
| Tasmanian Devil Unzoo | Taranna | attraction | https://tasmaniandevilunzoo.com.au/ | 200 | https://www.instagram.com/tasmaniandevilunzoo | https://www.facebook.com/TasmanianDevilUnzoo | — | — | — | **YES** |  |
| Gordon River Cruises | Strahan | attraction | https://www.gordonrivercruises.com.au/ | 200 | https://www.instagram.com/gordonrivercruises | https://www.facebook.com/GordonRiverCruises | — | — | — | **YES** |  |
| Strahan Village | Strahan | hotel | https://www.strahanvillage.com.au/ | 200 | https://www.instagram.com/strahanvillage | https://www.facebook.com/StrahanVillage | — | — | — | **YES** |  |

## Detail by type

### hotel (30)

**Salamanca Inn** — Hobart — `YES`
- website: https://www.salamancainn.com.au/ [200]
- instagram: —
- facebook: https://www.facebook.com/SalamancaInnHotel
- youtube: —
- tiktok: —
- x: —
- notes: Instagram UNKNOWN this pass (not in footer). Facebook from verified social-accounts-tas.csv (Salamanca Inn Hobart). Prior fuzzy-match wrongly attached Birdsong FB — corrected.

**Old Woolstore Apartment Hotel** — Hobart — `YES`
- website: https://www.oldwoolstore.com.au/ [200]
- instagram: https://www.instagram.com/theoldwoolstore
- facebook: https://www.facebook.com/TheOldWoolstore
- youtube: —
- tiktok: —
- x: —

**Best Western Hobart** — Hobart — `YES`
- website: https://bestwesternhotelhobart.com.au/ [200]
- instagram: https://www.instagram.com/bestwesternhobart
- facebook: https://www.facebook.com/BestWesternHobart
- youtube: —
- tiktok: —
- x: —

**Crowne Plaza Hobart** — Hobart — `YES`
- website: https://hobart.crowneplaza.com/ [200]
- instagram: https://www.instagram.com/hobartcrowneplaza
- facebook: https://www.facebook.com/HobartCrownePlaza
- youtube: https://www.youtube.com/@crowneplazahobart413
- tiktok: —
- x: —

**Vibe Hotel Hobart** — Hobart — `YES`
- website: https://vibehotels.com/book-accommodation/hobart/hotel-hobart/ [200]
- instagram: https://www.instagram.com/vibehotels
- facebook: https://www.facebook.com/VibeHotels
- youtube: —
- tiktok: —
- x: —
- notes: TFE property page HTTP 200 (36 Argyle St). Footer socials are Vibe Hotels brand-wide (vibehotels), not Hobart-only.

**MACq 01** — Hobart — `YES`
- website: https://www.macq01.com.au/ [200]
- instagram: https://www.instagram.com/macq01
- facebook: https://www.facebook.com/macq01
- youtube: https://www.youtube.com/channel/UCAs8j_wAhVU0fnqkRIQLLmg
- tiktok: —
- x: —

**Henry Jones Art Hotel** — Hobart — `YES`
- website: https://www.thehenryjones.com/ [200]
- instagram: https://www.instagram.com/thehenryjones
- facebook: https://www.facebook.com/thehenryjones
- youtube: —
- tiktok: —
- x: https://twitter.com/TheHenryJones

**Wrest Point** — Hobart — `YES`
- website: https://wrestpoint.com.au/ [200]
- instagram: https://www.instagram.com/wrestpoint
- facebook: https://www.facebook.com/wrestpoint
- youtube: —
- tiktok: https://www.tiktok.com/@wrestpoint_tasmania
- x: —

**ibis Styles Hobart** — Hobart — `PARTIAL`
- website: (none) [n/a]
- instagram: —
- facebook: —
- youtube: —
- tiktok: —
- x: —
- notes: Accor ALL brand page dropped (all.accor.com/hotel/B040). No property-owned site used. Parent-only → PARTIAL not YES.

**DoubleTree by Hilton Hobart** — Hobart — `UNKNOWN`
- website: https://www.hilton.com/en/hotels/hbamadi-doubletree-hobart/ [403]
- instagram: —
- facebook: —
- youtube: —
- tiktok: —
- x: —
- notes: Hilton property URL HTTP 403 (Akamai/bot wall). No footer socials. Operating (opened Oct 2024) per hotels-named.md; presence untested this pass.

**Mövenpick Hotel Hobart** — Hobart — `YES`
- website: https://www.movenpick.com/en/australia-pacific/australia/hobart/hotel-hobart.html [200]
- instagram: https://www.instagram.com/movenpickhotels
- facebook: https://www.facebook.com/MovenpickHotels
- youtube: https://www.youtube.com/user/moevenpickhotels
- tiktok: —
- x: https://twitter.com/movenpickhotels
- notes: Property page HTTP 200; canonical movenpick.accor.com/.../hotel-hobart.html (not all.accor.com ALL aggregator). Footer socials are Mövenpick Hotels brand-wide, not a Hobart-only account.

**The Tasman, a Luxury Collection Hotel** — Hobart — `YES`
- website: https://www.marriott.com/en-us/hotels/hbalc-the-tasman-a-luxury-collection-hotel-hobart/overview/ [200]
- instagram: —
- facebook: —
- youtube: —
- tiktok: —
- x: —
- notes: Marriott property overview HTTP 200 but thin body (~2.6kB, likely bot-lite). No footer socials extracted. Not invented.

**Hotel Grand Chancellor Hobart** — Hobart — `YES`
- website: https://www.grandchancellorhotels.com/hotel-grand-chancellor-hobart [200]
- instagram: https://www.instagram.com/grandchancellorhobart
- facebook: https://www.facebook.com/GrandChancellorHobart
- youtube: —
- tiktok: —
- x: —
- notes: Property page HTTP 200. IG/FB extracted from on-page URLs (not href= footer; present in page HTML).

**Citadines Elizabeth Street Pier** — Hobart — `YES`
- website: https://www.discoverasr.com/en/citadines/australia/citadines-elizabeth-street-pier-hobart [200]
- instagram: https://www.instagram.com/DiscoverASR
- facebook: https://www.facebook.com/discoverasr
- youtube: https://www.youtube.com/DiscoverASR
- tiktok: https://www.tiktok.com/@discoverasr
- x: https://twitter.com/DiscoverASR
- notes: Ascott/Citadines property page HTTP 200 (opened Aug 2026). Footer socials are DiscoverASR/Ascott brand-wide, not a Hobart-only account.

**Hotel Grand Chancellor Launceston** — Launceston — `YES`
- website: https://www.grandchancellorhotels.com/hotel-grand-chancellor-launceston [200]
- instagram: https://www.instagram.com/hotelgrandchancellorlaunceston
- facebook: https://www.facebook.com/HotelGrandChancellorLaunceston
- youtube: —
- tiktok: —
- x: —
- notes: Property page HTTP 200. IG/FB extracted from on-page URLs (not href= footer; present in page HTML).

**Best Western Plus Launceston** — Launceston — `YES`
- website: https://bestwesternhotellaunceston.com.au/ [200]
- instagram: https://www.instagram.com/bestwesternpluslaunceston
- facebook: https://www.facebook.com/BestWesternPlusLaunceston
- youtube: —
- tiktok: —
- x: —

**Peppers Silo** — Launceston — `YES`
- website: https://www.pepperssilo.com.au/ [200]
- instagram: https://www.instagram.com/archiethesilodog
- facebook: https://www.facebook.com/archiethesilodog
- youtube: —
- tiktok: —
- x: —
- notes: Fetcher chrome verify=False (issuer-cert chain fail with default verify). Title Peppers Silo Hotel Launceston TAS. Footer socials are property mascot @archiethesilodog (not Peppers brand / not Accor ALL).

**Country Club Tasmania** — Prospect Vale — `YES`
- website: https://countryclubtasmania.com.au/ [200]
- instagram: https://www.instagram.com/countryclubtas
- facebook: https://www.facebook.com/countryclubtas
- youtube: —
- tiktok: —
- x: —

**Mantra Charles Hotel** — Launceston — `PARTIAL`
- website: (none) [n/a]
- instagram: —
- facebook: —
- youtube: —
- tiktok: —
- x: —
- notes: Accor ALL brand page dropped (all.accor.com/hotel/B3K9). mantracharleshotel.com.au SSL issuer-cert fail this pass; not credited. Parent-only → PARTIAL.

**Aspect Tamar Valley Resort (Tamar Valley Resort Grindelwald)** — Grindelwald — `YES`
- website: https://www.tamarvalleyresort.com.au/ [200]
- instagram: https://www.instagram.com/tamarvalleyresort
- facebook: https://www.facebook.com/tamarvalley
- youtube: —
- tiktok: —
- x: —
- notes: Trades as Tamar Valley Resort Grindelwald (Aspect still in DT slug). Official site HTTP 200.

**Leisure Inn Penny Royal** — Launceston — `YES`
- website: https://www.leisureinnpennyroyal.com.au/ [200]
- instagram: https://www.instagram.com/seibuprince
- facebook: https://www.facebook.com/LeisureInnHotels
- youtube: —
- tiktok: —
- x: —
- notes: Property page HTTP 200 (147 Paterson St, Launceston). Footer socials are Leisure Inn Hotels / Seibu Prince brand (LeisureInnHotels, seibuprince), not a Penny Royal-only account.

**Hotel Verge** — Launceston — `YES`
- website: https://hotelverge.com.au/ [200]
- instagram: https://www.instagram.com/hotelverge
- facebook: https://www.facebook.com/hotelverge
- youtube: —
- tiktok: —
- x: —

**Saffire Freycinet** — Coles Bay — `YES`
- website: https://www.saffire-freycinet.com.au/ [200]
- instagram: https://www.instagram.com/saffirefreycinet
- facebook: https://www.facebook.com/SaffireTasmania
- youtube: https://www.youtube.com/channel/UCwzo7fc0VoOMgyUUb0jNECQ
- tiktok: —
- x: —

**Freycinet Lodge** — Coles Bay — `YES`
- website: https://www.freycinetlodge.com.au/ [200]
- instagram: https://www.instagram.com/freycinetlodge
- facebook: https://www.facebook.com/freycinetlodge
- youtube: —
- tiktok: —
- x: https://x.com/freycinetlodge

**Eastcoaster Tasmania** — Orford — `YES`
- website: https://eastcoastertasmania.com.au/ [200]
- instagram: https://www.instagram.com/eastcoastertasmania
- facebook: https://www.facebook.com/Eastcoastertasmania
- youtube: —
- tiktok: —
- x: —
- notes: Orford TAS (1 Louisville Rd). TAS-only — not a mainland Eastcoaster.

**Empire Hotel Queenstown TAS** — Queenstown — `YES`
- website: https://www.empirehotel.net.au/ [200]
- instagram: https://www.instagram.com/empirehotelqueenstown
- facebook: https://www.facebook.com/empirehotelqueenstown
- youtube: —
- tiktok: —
- x: —

**Peppers Cradle Mountain Lodge** — Cradle Mountain — `YES`
- website: https://www.cradlemountainlodge.com.au/ [403]
- instagram: https://www.instagram.com/pepperscradlemountainlodge
- facebook: https://www.facebook.com/PeppersCradleMountainLodge
- youtube: —
- tiktok: —
- x: —
- notes: cradlemountainlodge.com.au HTTP 403 this pass. IG/FB from verified social-accounts-tas.csv (property handles). Presence YES via verified social.

**Cradle Mountain Hotel** — Cradle Mountain — `YES`
- website: https://www.cradlemountainhotel.com.au/ [200]
- instagram: https://www.instagram.com/cradlemountainhotel
- facebook: https://www.facebook.com/cradlemountainhotel
- youtube: —
- tiktok: —
- x: —

**Bayside Hotel St Helens** — St Helens — `YES`
- website: https://baysidehotel.com.au/ [200]
- instagram: https://www.instagram.com/baysidehotelsthelens
- facebook: https://www.facebook.com/baysidesthelens
- youtube: —
- tiktok: —
- x: —

**Strahan Village** — Strahan — `YES`
- website: https://www.strahanvillage.com.au/ [200]
- instagram: https://www.instagram.com/strahanvillage
- facebook: https://www.facebook.com/StrahanVillage
- youtube: —
- tiktok: —
- x: —

### f&b (7)

**Peppina** — Hobart — `YES`
- website: https://www.peppinarestaurant.com/ [200]
- instagram: https://www.instagram.com/peppinarestaurant
- facebook: https://www.facebook.com/PeppinaRestaurant
- youtube: —
- tiktok: —
- x: —

**Freycinet Marine Farm** — Coles Bay — `YES`
- website: https://www.freycinetmarinefarm.com/ [200]
- instagram: https://www.instagram.com/freycinetmarinefarm
- facebook: https://www.facebook.com/freycinetmarinefarm
- youtube: —
- tiktok: —
- x: —
- notes: IG handle from verified social-accounts-tas.csv (Scrapling earlier also saw a Facebook location URL — not used as the account).

**Iluka Tavern** — Coles Bay — `PARTIAL`
- website: (none) [n/a]
- instagram: —
- facebook: —
- youtube: —
- tiktok: —
- x: —
- notes: No tavern-owned site. BIG4 Iluka Holiday Centre facilities page only. BIG4 national socials not attributed. Parent-only → PARTIAL.

**Coal River Farm** — Cambridge — `YES`
- website: https://www.coalriverfarm.com.au/ [200]
- instagram: https://www.instagram.com/mr_coalriverfarm
- facebook: https://www.facebook.com/coalriverfarm
- youtube: —
- tiktok: —
- x: —
- notes: IG/FB from verified social-accounts-tas.csv (not in this pass's href footer).

**Birdsong Restaurant & Bar** — Hobart — `YES`
- website: https://birdsongrestaurant.com.au/ [200]
- instagram: —
- facebook: https://www.facebook.com/birdsongrestaurant
- youtube: —
- tiktok: —
- x: —
- notes: Facebook from verified social-accounts-tas.csv. Salamanca Inn is parent hotel, not this venue's only identity.

**Le Coq Bicheno** — Bicheno — `YES`
- website: https://www.lecoqbicheno.com/ [200]
- instagram: https://www.instagram.com/lecoqbicheno
- facebook: https://www.facebook.com/lecoqbicheno
- youtube: —
- tiktok: —
- x: —

**The Paragon Theatre** — Queenstown — `YES`
- website: https://www.theparagon.com.au/ [200]
- instagram: https://www.instagram.com/theparagontheatre
- facebook: https://www.facebook.com/TheParagonTheatre
- youtube: —
- tiktok: —
- x: —

### distillery (8)

**LARK Distillery** — Hobart — `YES`
- website: https://larkdistillery.com/ [200]
- instagram: https://www.instagram.com/larkdistillery
- facebook: https://www.facebook.com/LARKDistillingCo
- youtube: https://www.youtube.com/channel/UCVqXGglP37sb5iQINCmDx_g
- tiktok: —
- x: —

**Callington Mill Distillery** — Oatlands — `YES`
- website: https://callingtonmilldistillery.com/ [200]
- instagram: https://www.instagram.com/callington_mill_distillery
- facebook: https://www.facebook.com/CallingtonMillDistillery
- youtube: https://www.youtube.com/channel/UCZCoDV30reVv-cf_yGTLSdQ
- tiktok: —
- x: https://twitter.com/callington_mill

**Sullivans Cove Distillery** — Cambridge — `YES`
- website: https://sullivanscove.com/ [200]
- instagram: https://www.instagram.com/sullivanscovewhisky
- facebook: https://www.facebook.com/SullivansCoveWhisky
- youtube: —
- tiktok: —
- x: —
- notes: Cellar door 1/10 Lamb Place, Cambridge TAS 7170 (not Hobart CBD).

**Hellyers Road Distillery** — Burnie — `YES`
- website: https://hellyersroaddistillery.com.au/ [200]
- instagram: https://www.instagram.com/hellyersroaddistillery
- facebook: https://www.facebook.com/hellyersroaddistillery
- youtube: https://www.youtube.com/@HellyersRoadDistillery
- tiktok: —
- x: —
- notes: Operator site 153 Old Surrey Rd Havenview (Burnie). Town kept as Burnie per seed; Havenview is the suburb.

**Overeem Whisky** — Huntingfield — `UNKNOWN`
- website: https://overeemwhisky.com/ [UNKNOWN]
- instagram: —
- facebook: —
- youtube: —
- tiktok: —
- x: —
- notes: Fetcher returned HTTP 202 SiteGround sgcaptcha meta-refresh (not a rendered operator page). No socials extracted this pass. Not classified 200/404.

**Belgrove Distillery** — Kempton — `YES`
- website: https://belgrovedistillery.com.au/ [200]
- instagram: https://www.instagram.com/belgrovewhisky
- facebook: https://www.facebook.com/BelgroveWhisky
- youtube: —
- tiktok: —
- x: —

**Old Kempton Distillery** — Kempton — `YES`
- website: https://oldkemptondistillery.com.au/ [200]
- instagram: https://www.instagram.com/oldkemptondistillery
- facebook: https://www.facebook.com/oldkempton
- youtube: —
- tiktok: —
- x: —

**Forty Spotted Gin** — Hobart — `YES`
- website: https://www.fortyspotted.com/ [200]
- instagram: https://www.instagram.com/fortyspottedgin
- facebook: https://www.facebook.com/fortyspottedgin
- youtube: —
- tiktok: —
- x: —
- notes: LARK brand/sibling. Apex fortyspotted.com SSL hostname mismatch; www.fortyspotted.com HTTP 200 (Fetcher chrome). Footer IG/FB fortyspottedgin.

### attraction (7)

**MONA** — Hobart — `YES`
- website: https://mona.net.au/ [200]
- instagram: https://www.instagram.com/monamuseum
- facebook: https://www.facebook.com/MONAmuseum
- youtube: https://www.youtube.com/c/MonaMuseum
- tiktok: —
- x: —

**Port Arthur Historic Site** — Port Arthur — `YES`
- website: https://portarthur.org.au/ [200]
- instagram: https://www.instagram.com/portarthurtas
- facebook: https://www.facebook.com/portarthur
- youtube: https://www.youtube.com/user/PortArthurTasmania
- tiktok: —
- x: https://x.com/portarthur

**TMAG (Tasmanian Museum and Art Gallery)** — Hobart — `YES`
- website: https://www.tmag.tas.gov.au/ [200]
- instagram: https://www.instagram.com/tasmuseum
- facebook: https://www.facebook.com/tasmuseum
- youtube: https://www.youtube.com/user/tasmanianmuseum
- tiktok: —
- x: —

**Royal Tasmanian Botanical Gardens** — Hobart — `YES`
- website: https://gardens.tas.gov.au/ [200]
- instagram: https://www.instagram.com/botanicalgardenstas
- facebook: https://www.facebook.com/Royaltasmanianbotanicalgardens
- youtube: —
- tiktok: —
- x: —

**Bonorong Wildlife Sanctuary** — Brighton — `YES`
- website: https://www.bonorong.com.au/ [200]
- instagram: https://www.instagram.com/bonorong
- facebook: https://www.facebook.com/Bonorong
- youtube: https://www.youtube.com/@bonorongwildlifesanctuaryh9851
- tiktok: —
- x: —

**Tasmanian Devil Unzoo** — Taranna — `YES`
- website: https://tasmaniandevilunzoo.com.au/ [200]
- instagram: https://www.instagram.com/tasmaniandevilunzoo
- facebook: https://www.facebook.com/TasmanianDevilUnzoo
- youtube: —
- tiktok: —
- x: —

**Gordon River Cruises** — Strahan — `YES`
- website: https://www.gordonrivercruises.com.au/ [200]
- instagram: https://www.instagram.com/gordonrivercruises
- facebook: https://www.facebook.com/GordonRiverCruises
- youtube: —
- tiktok: —
- x: —

## Source files folded (not wiped)

- `/workspace/tas-tourism/opp/social-accounts-tas.csv`
- `/workspace/tas-tourism/opp/digital-scores.jsonl`
- `/workspace/tas-tourism/opp/scrapling-tas-fetch.jsonl`
- `/workspace/tas-tourism/opp/hotels-named.md`

## Output

- `/workspace/tas-tourism/opp/FINAL-MAJOR-ONLINE-PRESENCE.md`
- `/workspace/tas-tourism/opp/FINAL-MAJOR-ONLINE-PRESENCE.csv`


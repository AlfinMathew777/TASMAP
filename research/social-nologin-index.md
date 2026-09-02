# Tasmanian tourism operators — public-index social (no login)

**Accessed:** 2 September 2026, ~10:15–10:40 AEST (UTC+10)  
**Rule:** Public indexes only. No Instagram/Facebook/X/Reddit login. No cookies. No feed scrape behind login walls. TASMANIA ONLY. Follower counts **UNKNOWN** unless written in the public snippet (none were). Empty index = `no_index_hit`, **not** score 0.  
**Outputs:** `/workspace/tas-tourism/opp/social-nologin-index.md` · `/workspace/tas-tourism/opp/social-nologin-index.jsonl`

Query pattern used: `site:<platform> "<Operator>" <TAS town or Tasmania>`  
Example: `site:reddit.com "Iluka Tavern" Coles Bay Tasmania`

---

## What worked

| method | result |
|---|---|
| **Public web index with `site:` operators** (Google-class index; HTML engines were blocked so this was the working public index) | **Worked.** Instagram returned operator-named TAS posts. Reddit and X/Twitter returned empty for every operator. |
| Scrapling **Fetcher.get** (D4Vinci `scrapling` **0.4.15**, confirmed GitHub D4Vinci/Scrapling — not a random other 0.4.x) on DuckDuckGo HTML | Ran. HTTP **202** anomaly/captcha challenge. No `result__a` results. |
| `curl` DuckDuckGo `https://html.duckduckgo.com/html/?q=...` | HTTP **202** anomaly. Lite + POST also 202. Instant Answer API 200 with empty `Results`. `d.js` 202 bot JS. |
| Scrapling Fetcher.get Google `gbv=1` HTML | HTTP 200, **JS wall** (“trouble accessing Google Search” / enablejs). No SERP links. |
| Google Lynx UA | HTTP 200 “Update your browser” — no results. |
| Headless Chrome (`/usr/bin/google-chrome`) on **search-engine pages only** (allowed because HTTP was blocked) | DDG still anomaly. Google still captcha. Not used on Instagram/Facebook. |
| Operator-site `/feed` or `/rss` | **Salamanca Inn only** publishes RSS (`application/rss+xml`). Content is leftover WordPress “Hello world!” (29 Sep 2020). All other watch-list `/feed` paths 404/403 or NXDOMAIN. |
| One public Nitter instance `nitter.net` | HTTP 200 page: **“nitter.net is offline.”** Status **UNKNOWN**. Did not brute-force other instances. |

### Engines tried that did **not** yield usable `site:` social hits

- **Bing HTML + Bing RSS:** HTTP 200, **ignores `site:reddit.com`**, returns generic Saffire/Tripadvisor/own-site pages. Not treated as Reddit hits.
- Mojeek: captcha. Startpage: Anubis challenge. Searx (tiekoetter, priv.au): 429. Brave: 429. Google Playwright: captcha.

---

## What returned empty (`no_index_hit`)

**Reddit (`site:reddit.com … Tasmania`) — all 15 operators empty.**  
Saffire Freycinet, Freycinet Lodge, Freycinet Marine Farm, Salamanca Inn Hobart, Old Woolstore Hobart, Hotel Verge Launceston, Peppina Hobart, LARK Distillery, Coal River Farm, Empire Hotel Queenstown TASMANIA, Iluka Tavern Coles Bay, Hungry Wombat Derwent Bridge, Railway Hotel Queenstown TASMANIA, Gordon Highlander Sorell, Granite Freycinet.

**X / Twitter (`site:x.com` and/or `site:twitter.com … Tasmania`) — all 15 operators empty.**  
Including extra `site:twitter.com "Saffire Freycinet" Tasmania` and `site:twitter.com "LARK Distillery" Tasmania` / `"Iluka Tavern" Coles Bay Tasmania`.

**Instagram index empty of TAS operator posts (after dropping contamination):**  
Salamanca Inn Hobart · Hungry Wombat Derwent Bridge · Railway Hotel Queenstown TASMANIA · Gordon Highlander Sorell · Granite Freycinet.

**Facebook extra probes (allowed method; not in the required 3-platform matrix):**  
`site:facebook.com` Hungry Wombat Derwent Bridge, Gordon Highlander Sorell, Granite Freycinet, Railway Hotel Queenstown Tasmania → no TAS operator posts (wildlife / other-state pubs only).

**Nitter:** UNKNOWN (offline), not empty-index.

---

## TAS hits kept (from public index snippets)

Followers **UNKNOWN** on every row. Dates only if present in the snippet.

| operator | platform | url | title / snippet (abridged) | TAS in snippet? | date |
|---|---|---|---|---|---|
| Saffire Freycinet | instagram | https://www.instagram.com/reel/DI4sDu0uvTz/ | Freycinet NP / Wineglass Bay / stay @saffirefreycinet @tasmania | yes — Freycinet NP, Tassie, @tasmania | UNKNOWN |
| Saffire Freycinet | instagram | https://www.instagram.com/ourismantravel/p/DF5tiw1T5X1/ | clients checking into @saffirefreycinet, Tasmania’s finest luxury lodge | yes — Tasmania, Freycinet Peninsula | UNKNOWN |
| Saffire Freycinet | instagram | https://www.instagram.com/p/DI4fFOUBjG0/ | Barney the Tasmanian devil @saffirefreycinet @tasmania | yes — Tasmanian devil, @tasmania | UNKNOWN |
| Freycinet Lodge | instagram | https://www.instagram.com/architects_tas/p/Csx-vwvuYbt/ | Architects Tasmania award: Coastal Pavilions, Freycinet Lodge | yes — Architects Tasmania, Freycinet Lodge | 2023 (award year) |
| Freycinet Marine Farm | instagram | https://www.instagram.com/eastcoasttasmania/p/DCNjx8Qt1KG/ | 2024 Tasmanian Tourism Awards bronze, @freycinetmarinefarm | yes — East Coast Tasmania, awards | 2024 |
| Old Woolstore Hobart | instagram | https://www.instagram.com/reel/DaClvPNh75Z/ | @theoldwoolstore family apartments; book Hobart | yes — Hobart | “3 days ago” on 2 Sep 2026 AEST ≈ 30 Aug 2026 |
| Hotel Verge Launceston | instagram | https://www.instagram.com/p/DISGJ_qNMKm/ | Hotel Verge Launceston events / hotelverge.com.au | yes — Launceston | UNKNOWN |
| Peppina Hobart | instagram | https://www.instagram.com/peppinarestaurant/p/CZiE4k9OyM8/ | Peppina breakfast; Tasmanian produce, Italian flavours | yes — Tasmanian produce | UNKNOWN |
| LARK Distillery | instagram | https://www.instagram.com/thewhiskyark/p/C84ZmXgS2tC/ | @larkdistillery Dark Lark at Sydney QVB; #tasmaniawhisky | yes — #tasmaniawhisky / @larkdistillery (retail venue is Sydney, not a TAS cellar door) | UNKNOWN |
| LARK Distillery | instagram | https://www.instagram.com/lucacollectionsau/p/C5rMZWphu7T/ | Dark Lark 2024 Tasmanian Single Malt | yes — Tasmanian Single Malt | 2024 release |
| Coal River Farm | instagram | https://www.instagram.com/coalriverfarm/p/DEnu4kGPJTE/ | Coal River Farm, TASMANIA — visit the farm (chocolate/cheese/wine) | yes — TASMANIA in title | UNKNOWN |
| Coal River Farm | instagram | https://www.instagram.com/coalriverfarm/p/C889yaGtMhW/ | TAS farm chocolates won Perth Royal Food Awards 2024 | yes — title TASMANIA; Perth is the *award*, not a CRF venue in this post | 2024 |
| Coal River Farm | instagram | https://www.instagram.com/coalriverfarm/reel/C5PJkYiBc2j/ | TAS farm at Sydney Royal Easter Show, heading home | yes — title TASMANIA | UNKNOWN |
| Empire Hotel Queenstown TASMANIA | instagram | https://www.instagram.com/empirehotelqueenstown/p/C8Y8mFPN-g7/ | THE EMPIRE HOTEL - QUEENSTOWN,TASMANIA; 1901; West Coast Wilderness Railway | yes — Queenstown, Tasmania (not NZ) | UNKNOWN |
| Iluka Tavern Coles Bay | instagram | https://www.instagram.com/foodscrazyblog/p/BhsybIlAond/ | Aloo Gobi at the Iluka Tavern in Coles Bay, Tasmania | yes — Coles Bay, Tasmania | UNKNOWN |
| Salamanca Inn Hobart | rss | https://www.salamancainn.com.au/feed/ | WP “Hello world!” on official Hobart site RSS | yes — Salamanca Inn Hobart | 29 Sep 2020 07:39 UTC = 17:39 AEST 29 Sep 2020 |

---

## Operator × platform matrix

`hit` = ≥1 TAS snippet kept. `no_index_hit` = public index empty or only dropped contamination.

| operator | reddit | x/twitter | instagram |
|---|---|---|---|
| Saffire Freycinet | no_index_hit | no_index_hit | **hit** (3) |
| Freycinet Lodge | no_index_hit | no_index_hit | **hit** (1) |
| Freycinet Marine Farm | no_index_hit | no_index_hit | **hit** (1) |
| Salamanca Inn Hobart | no_index_hit | no_index_hit | no_index_hit |
| Old Woolstore Hobart | no_index_hit | no_index_hit | **hit** (1) |
| Hotel Verge Launceston | no_index_hit | no_index_hit | **hit** (1) |
| Peppina Hobart | no_index_hit | no_index_hit | **hit** (1) |
| LARK Distillery | no_index_hit | no_index_hit | **hit** (2) |
| Coal River Farm | no_index_hit | no_index_hit | **hit** (3) |
| Empire Hotel Queenstown TASMANIA | no_index_hit | no_index_hit | **hit** (1) |
| Iluka Tavern Coles Bay | no_index_hit | no_index_hit | **hit** (1) |
| Hungry Wombat Derwent Bridge | no_index_hit | no_index_hit | no_index_hit |
| Railway Hotel Queenstown TASMANIA | no_index_hit | no_index_hit | no_index_hit |
| Gordon Highlander Sorell | no_index_hit | no_index_hit | no_index_hit |
| Granite Freycinet | no_index_hit | no_index_hit | no_index_hit |

---

## Contamination dropped (not TAS operator socials)

**NZ Queenstown / NZ West Coast / other Empire Hotels**
- Heritage Queenstown NZ; The Rees Hotel Queenstown NZ (Lake Wakatipu / Remarkables)
- Historic Empire Hotel, Ross, NZ (`westcoastnewzealand`)
- Empire Hotel North Bay (Canada); Empire Hotel Winnipeg; Empire Hotel Kings Cross
- Keesey Pub Adventures “Empire Hotel” (Arnau & Cindy, 1930s rebuild) — not Queenstown TAS 1901 / Dave & Kristy
- Railway Hotel Greymouth NZ

**Melbourne / Perth / other Australian non-TAS venues**
- Coal River Farm **Melbourne Block Arcade** post `p/DDNqqV1zvWb` (explicit drop)
- Railway Hotel / Harrison’s Railway Hotel **West Melbourne**
- Railway Hotel / Hotel Gearin **Katoomba NSW**
- Railway Hotel **Allora QLD**
- Iluka on Baywater **Sydney** (`#sydneyeats`)
- Club Iluka / The Iluka (darcyhospitality) — not Coles Bay TAS in snippet

**Other non-TAS or wrong operator**
- Peppina Pizza **Bangkok**
- Railway Hotel Fordingbridge UK; Hua Hin Thailand; Harrow & Wealdstone London
- 92nd Gordon Highlanders (South Africa 1881) — not Sorell pub
- Invisible Lodge / Freycinet Experience Walk (not Saffire / not Granite restaurant)
- Granite Freycinet query hit was Saffire landscape “pink granite” reel — not the restaurant
- Keep Tassie Wild “hungry wombat” skull post — not Derwent Bridge cafe
- Salamanca Place general / Lenna of Hobart / Manky Sally’s / Shacklife — not Salamanca Inn
- Launceston Central Apartment Hotel; Beulah House — not Hotel Verge
- Molto / Astor Grill / Farzi Hobart — not Peppina
- New Norfolk Distillery — not LARK
- Tasmanian Wool Centre Museum; Drill Hall Emporium — not Old Woolstore
- Instagram **login homepages** (`instagram.com/`, `www-fallback.instagram.com`)
- Instagram **location/explore** pages (Old Woolstore, Hotel Verge, LARK, Coal River Farm, Iluka food truck) — not scraped
- PWS / Tourism Brochure Exchange Facebook: Derwent Bridge / wombat wildlife, no Hungry Wombat cafe

**Bing `site:reddit.com` leakage (not counted as Reddit hits):** Saffire own site, Tripadvisor, Discover Tasmania, Hotel Guru, The AU Review.

**Perth note:** Coal River Farm post about **winning Perth Royal Food Awards** was **kept** (TAS farm in title). That is an award, not a Perth WA venue listing. The Melbourne Block Arcade store post was dropped.

---

## RSS / Nitter

| source | status |
|---|---|
| https://www.salamancainn.com.au/feed/ | 200 RSS — leftover WP Hello world! 29 Sep 2020 |
| saffire-freycinet.com.au /feed and /rss | 404 |
| freycinetlodge.com.au/feed | 403 |
| freycinetmarinefarm.com/feed, oldwoolstore, hotelverge, peppina, larkdistillery, coalriverfarm, empirehotel.net.au /feed | 404 |
| guessed hosts for Iluka / Hungry Wombat / Railway / Gordon Highlander / Granite | NXDOMAIN |
| nitter.net search Saffire Freycinet Tasmania | **UNKNOWN** (offline). One instance only. |

---

## Files

- `/workspace/tas-tourism/opp/social-nologin-index.md` (this file)
- `/workspace/tas-tourism/opp/social-nologin-index.jsonl` (one JSON object per line: `hit`, `no_index_hit`, `dropped`, `rss`, `nitter`, `run_meta`)

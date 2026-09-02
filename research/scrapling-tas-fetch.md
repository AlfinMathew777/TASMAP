# Scrapling TAS fetch — operator pages

**Fetched at:** 2026-09-02T10:24:31+10:00 (Australia/Hobart)
**Install:** `pip install "scrapling[fetchers]"` → scrapling 0.4.15. `scrapling install` **not run** (no Cloudflare challenge).
**Fetcher:** `Fetcher.get(url, impersonate='chrome')` first. StealthyFetcher not used.
**Rules:** robots.txt via Protego; ≥3.2s delay; no social logins; cookies not stored/scraped.
**Reviews:** `review_count`/`rating` only from operator-page JSON-LD `aggregateRating.reviewCount` / `ratingValue`. Widgets ignored. Never invented.
**Geography:** Tasmania / 7xxx only. Queenstown = Queenstown TAS 7467. Perth = Perth TAS 7300. Hub Derby / Empire Deloraine / thetasmaniashop.com.au St Helens not scored as the named gap venues.

## Totals

- Entities: **31**
- Unique URLs attempted: **33**
- HTTP 200 (after diagnostic where noted): **23**
- TAS address confirmed: **18**
- Dropped (wrong identity / contamination): **1**
- Cloudflare challenges: **0** (Spring Bay Hotel is SiteGround `sgcaptcha`, not CF)
- JSON-LD review counts found: **1**

## Summary table

| name | town | http | TAS | quality | reviews | rating | social n | url | notes |
|---|---|---|---|---|---|---|---|---|---|
| Iluka Tavern | Coles Bay | 200 | True | parent-only |  |  | 7 | https://www.big4.com.au/caravan-parks/tas/freycinet-east-coast/iluka-on-freycinet-holiday-park/facilities-and-activities/coles-bay-tavern | No standalone tavern website. BIG4 parent park facilities page HTTP 200 title 'Coles Bay Tavern / BIG4 Iluka on Freycinet Holiday Park'. parent-only. Social on page is park/BIG4/DM |
| Granite Freycinet | Coles Bay | 200 | True | none |  |  | 2 | https://www.discovertasmania.com.au/things-to-do/food-and-drink/granitefreycinet/ | No marketing website; Discover Tasmania listing only this pass.; jsonld_blocks=4; TAS postcode in JSON-LD/address; review_count=null (no operator-page JSON-LD aggregateRating.revie |
| Le Coq Bicheno | Bicheno | 200 | True | 200 |  |  | 2 | https://www.lecoqbicheno.com/ | jsonld_blocks=2; TAS postcode in JSON-LD/address; review_count=null (no operator-page JSON-LD aggregateRating.reviewCount); mill-template recast to 200 (operator site, not SEO mill |
| Governors Bicheno | Bicheno | ssl_error |  | timeout |  |  | 0 | https://governorsbicheno.com.au/ | Fetcher impersonate=chrome SSL_ERROR_SYSCALL on governorsbicheno.com.au:443 (HTTP redirects to HTTPS). Site unreachable this pass; not classified 404. review_count=null |
| Trimboli's St Helens | St Helens |  |  | none |  |  | 0 |  | No official website found. Third-party menu aggregators not fetched.; no structured address; review_count=null (no operator-page JSON-LD aggregateRating.reviewCount); tas_address u |
| The Hub Seaside Binalong Bay | Binalong Bay | 200 | True | none |  |  | 0 | https://www.discovertasmania.com.au/things-to-do/food-and-drink/the-hub---seaside/ | No own site. DT listing only. thehubderby.com.au is Hub Derby — not fetched.; jsonld_blocks=4; TAS postcode in JSON-LD/address; review_count=null (no operator-page JSON-LD aggregat |
| Spring Bay Hotel | Triabunna | 200 | True | 200 |  |  | 0 | https://springbayhotel.com.au/ | Bulk pass HTTP 202 empty; isolated Fetcher retry HTTP 200 WordPress (~29kB) with Yoast JSON-LD CollectionPage (name/description include 1 Charles St, Triabunna Tasmania, phone (03) |
| Tandara Motor Inn | Triabunna | 404 |  | 404 |  |  | 0 | https://www.tandaramotorinn.com.au/ | HTTP 404 Wix ConnectYourDomain Error. Domain not connected. review_count=null. TAS town Triabunna (input). |
| The Hungry Wombat Cafe | Derwent Bridge | 200 |  | mill-template |  |  | 0 | https://hungry-wombat-cafe.store/ | hungry-wombat-cafe.store loads (HTTP 200) as generic SEO/mill template (title 'Best Cafe in Derwent Bridge TAS 7140'). JSON-LD name/telephone/openingHours present; no PostalAddress |
| The Railway Hotel Queenstown TAS | Queenstown | 200 |  | mill-template |  |  | 0 | http://www.therailwayhotel.com.au/ | Queenstown TAS 7467 only. NZ Railway hotels not fetched. HTTP 200 but body is a 136-byte JS stub redirecting to /lander (domain parking/lander, not a hotel site). review_count=null |
| Hotel Queenifornia | Queenstown | 200 | True | 200 |  |  | 2 | https://mountainviewmotel.co/ | No live site under Hotel Queenifornia name. Trading site mountainviewmotel.co JSON-LD: Mountain View Motel, 1 Penghana Place, Queenstown, Tasmania, 7467. Queenstown TAS 7467 — not  |
| Mimso Kitchen | Queenstown |  |  | none |  |  | 0 |  | No operator website. Gold Rush Inn is parent motel, not Mimso brand.; no structured address; review_count=null (no operator-page JSON-LD aggregateRating.reviewCount); tas_address u |
| The Paragon Theatre | Queenstown | 200 | True | 200 |  |  | 2 | https://www.theparagon.com.au/ | Queenstown TAS 7467.; jsonld_blocks=2; TAS postcode in JSON-LD/address; review_count=null (no operator-page JSON-LD aggregateRating.reviewCount); mill-template recast to 200 (opera |
| Central Hotel Zeehan | Zeehan |  |  | none |  |  | 0 |  | No operator website found this pass.; no structured address; review_count=null (no operator-page JSON-LD aggregateRating.reviewCount); tas_address unconfirmed; entity is TAS-locked |
| Gordon Highlander Hotel | Sorell |  |  | none |  |  | 0 |  | No operator website. Cradle Highlander is a different venue — not fetched.; no structured address; review_count=null (no operator-page JSON-LD aggregateRating.reviewCount); tas_add |
| Ross Village Bakery and Inn | Ross | 200 |  | 200 |  |  | 0 | https://www.rossbakery.com.au/ | jsonld_blocks=0; no structured address; review_count=null (no operator-page JSON-LD aggregateRating.reviewCount); tas_address unconfirmed; entity is TAS-locked by input town |
| The Queens Head Inn Perth TAS | Perth |  |  | none |  |  | 0 |  | Perth TAS 7300, not Perth WA. No operator website found.; no structured address; review_count=null (no operator-page JSON-LD aggregateRating.reviewCount); tas_address unconfirmed;  |
| The Tasmania Shop Campbell Town | Campbell Town |  |  | none |  |  | 0 |  | No Campbell Town operator website. thetasmaniashop.com.au fetched: title 'Shop online at The Tasmania Shop in St Helens, Tasmania' (Cecilia St 7216) — different licensed shop, not  |
| Hotel Verge | Launceston | 200 | True | 200 |  |  | 4 | https://www.hotelverge.com.au/ | jsonld_blocks=1; TAS/Tasmania token in address; review_count=null (no operator-page JSON-LD aggregateRating.reviewCount) |
| Hamer's Hotel | Strahan | 200 | True | parent-only |  |  | 3 | https://www.strahanvillage.com.au/dining | No independent site. Strahan Village dining page HTTP 200 title 'Hamers Bar & Bistro / Relaxed Strahan Dining'. parent-only. DT listing address TAS. review_count=null |
| The Kitchen Strahan | Strahan | 200 |  | parent-only |  |  | 2 | https://www.strahanvillage.com.au/dining | No standalone site. Same Strahan Village dining page as Hamer's (title Hamers Bar & Bistro). parent-only. review_count=null |
| Saffire Freycinet | Coles Bay | 200 | True | 200 |  |  | 3 | https://www.saffire-freycinet.com.au/ | jsonld_blocks=2; TAS postcode in JSON-LD/address; review_count=null (no operator-page JSON-LD aggregateRating.reviewCount) |
| Freycinet Lodge | Coles Bay | 200 | True | 200 |  |  | 2 | https://www.freycinetlodge.com.au/ | jsonld_blocks=2; TAS postcode in JSON-LD/address; review_count=null (no operator-page JSON-LD aggregateRating.reviewCount) |
| Freycinet Marine Farm | Coles Bay | 200 | True | 200 |  |  | 2 | https://www.freycinetmarinefarm.com/ | jsonld_blocks=3; TAS postcode in JSON-LD/address; review_count=null (no operator-page JSON-LD aggregateRating.reviewCount); mill-template recast to 200 (operator site, not SEO mill |
| Salamanca Inn | Hobart | 200 |  | 200 |  |  | 0 | https://www.salamancainn.com.au/ | jsonld_blocks=0; no structured address; review_count=null (no operator-page JSON-LD aggregateRating.reviewCount); tas_address unconfirmed; entity is TAS-locked by input town |
| The Old Woolstore Apartment Hotel | Hobart | 200 | True | 200 |  |  | 2 | https://www.oldwoolstore.com.au/ | DT listing_url present in operators.jsonl.; jsonld_blocks=3; TAS postcode in JSON-LD/address; review_count=null (no operator-page JSON-LD aggregateRating.reviewCount); mill-templat |
| Peppina | Hobart | 200 | True | 200 |  |  | 2 | https://www.peppinarestaurant.com/ | DT listing_url present in operators.jsonl.; jsonld_blocks=3; TAS postcode in JSON-LD/address; review_count=null (no operator-page JSON-LD aggregateRating.reviewCount) |
| LARK Distillery | Hobart | 200 | True | 200 |  |  | 4 | https://www.larkdistillery.com/ | DT listing_url present in operators.jsonl.; jsonld_blocks=1; address filled from DT listing JSON-LD (not used for reviews); TAS postcode in JSON-LD/address; review_count=null (no o |
| Country Club Tasmania | Prospect Vale | 200 | True | 200 | 842 | 4.4 | 4 | https://countryclubtasmania.com.au/ | jsonld_blocks=5; TAS postcode 7250 Country Club Avenue, Prospect Vale. review_count=842 and rating=4.4 from THIS operator page JSON-LD AggregateRating on @type Resort (not copied f |
| The Empire Hotel Queenstown TAS | Queenstown | 200 | True | 200 |  |  | 2 | https://www.empirehotel.net.au/ | Queenstown TAS 7467. Empire Deloraine not fetched.; jsonld_blocks=2; TAS postcode in JSON-LD/address; review_count=null (no operator-page JSON-LD aggregateRating.reviewCount); mill |
| Bayside Hotel St Helens | St Helens | 200 | True | 200 |  |  | 2 | https://baysidehotel.com.au/ | Confirm 2 Cecilia St St Helens TAS. Do not mix Lauderdale sister hotels.; jsonld_blocks=0; address filled from DT listing JSON-LD (not used for reviews); visible_address=2 Cecilia  |

## Gap names still with no own site (none / parent-only / mill / 404 / SSL fail)

- **Iluka Tavern** (Coles Bay): quality=`parent-only` http=`200` url=`https://www.big4.com.au/caravan-parks/tas/freycinet-east-coast/iluka-on-freycinet-holiday-park/facilities-and-activities/coles-bay-tavern`
- **Granite Freycinet** (Coles Bay): quality=`none` http=`200` url=`https://www.discovertasmania.com.au/things-to-do/food-and-drink/granitefreycinet/`
- **Governors Bicheno** (Bicheno): quality=`timeout` http=`ssl_error` url=`https://governorsbicheno.com.au/`
- **Trimboli's St Helens** (St Helens): quality=`none` http=`None` url=`None`
- **The Hub Seaside Binalong Bay** (Binalong Bay): quality=`none` http=`200` url=`https://www.discovertasmania.com.au/things-to-do/food-and-drink/the-hub---seaside/`
- **Tandara Motor Inn** (Triabunna): quality=`404` http=`404` url=`https://www.tandaramotorinn.com.au/`
- **The Hungry Wombat Cafe** (Derwent Bridge): quality=`mill-template` http=`200` url=`https://hungry-wombat-cafe.store/`
- **The Railway Hotel Queenstown TAS** (Queenstown): quality=`mill-template` http=`200` url=`http://www.therailwayhotel.com.au/`
- **Mimso Kitchen** (Queenstown): quality=`none` http=`None` url=`None`
- **Central Hotel Zeehan** (Zeehan): quality=`none` http=`None` url=`None`
- **Gordon Highlander Hotel** (Sorell): quality=`none` http=`None` url=`None`
- **The Queens Head Inn Perth TAS** (Perth): quality=`none` http=`None` url=`None`
- **The Tasmania Shop Campbell Town** (Campbell Town): quality=`none` http=`None` url=`None`
- **Hamer's Hotel** (Strahan): quality=`parent-only` http=`200` url=`https://www.strahanvillage.com.au/dining`
- **The Kitchen Strahan** (Strahan): quality=`parent-only` http=`200` url=`https://www.strahanvillage.com.au/dining`

Gap names that **do** have an own HTTP 200 site this pass: Le Coq Bicheno, Spring Bay Hotel (intermittent sgcaptcha), Hotel Queenifornia via mountainviewmotel.co (TAS 7467), Paragon Theatre, Ross Village Bakery, Hotel Verge.

## Real JSON-LD review counts

- **Country Club Tasmania**: review_count=842 rating=4.4 from operator-page JSON-LD `{"@type": "AggregateRating", "ratingValue": "4.4", "reviewCount": "842"}` on https://countryclubtasmania.com.au/

No other operator page in this pass exposed `aggregateRating.reviewCount`. All other `review_count` values are **null** (including HotelsCombined/Tripadvisor/Google Hotels figures from prior notes — not copied).

## Dropped / contamination

- **The Tasmania Shop Campbell Town** — `thetasmaniashop.com.au` is St Helens (Cecilia St 7216), not Campbell Town 96 High St. Identity drop (still TAS).
- **The Hub Seaside Binalong Bay** — DT listing JSON-LD is Binalong Bay 66 Main Road TAS 7216 (kept). Social links on that DT page pointed at Hub Derby (`thehubderby` / Derby Facebook) — **stripped**, not scored as Binalong Bay.
- Queenstown NZ / Perth WA / Corowa / Melbourne / Fremantle: none of the fetched official sites resolved to those addresses. Empire Hotel JSON-LD is 2 Orr Street, Queenstown TAS 7467. Mountain View Motel JSON-LD is 1 Penghana Place, Queenstown TAS 7467. Paragon is 11 McNamara St, Queenstown TAS 7467.
- Bayside Hotel: **confirmed 2 Cecilia Street, St Helens, TAS 7216** on the official page. Lauderdale sister hotels not mixed.

## Watch-list official sites

- **Saffire Freycinet** http=200 quality=`200` TAS=True addr=`2352 Coles Bay Rd, Coles Bay, TA, 7215, AU` url=https://www.saffire-freycinet.com.au/
- **Freycinet Lodge** http=200 quality=`200` TAS=True addr=`Freycinet National Park Coles Bay TAS 7215` url=https://www.freycinetlodge.com.au/
- **Freycinet Marine Farm** http=200 quality=`200` TAS=True addr=`1784 Coles Bay Road, Coles Bay, TAS, 7215, AU` url=https://www.freycinetmarinefarm.com/
- **Salamanca Inn** http=200 quality=`200` TAS=None addr=`None` url=https://www.salamancainn.com.au/
- **The Old Woolstore Apartment Hotel** http=200 quality=`200` TAS=True addr=`1 Macquarie Street
Hobart, TAS, 7000
Australia` url=https://www.oldwoolstore.com.au/
- **Hotel Verge** http=200 quality=`200` TAS=True addr=`50 Tamar Street, Launceston, TAS, AU` url=https://www.hotelverge.com.au/
- **Peppina** http=200 quality=`200` TAS=True addr=`2b Salamanca Place, Hobart, Tasmania, 7000, AU` url=https://www.peppinarestaurant.com/
- **LARK Distillery** http=200 quality=`200` TAS=True addr=`None` url=https://www.larkdistillery.com/
- **Country Club Tasmania** http=200 quality=`200` TAS=True addr=`Country Club Avenue, Prospect Vale, TAS, 7250, AU` url=https://countryclubtasmania.com.au/
- **The Empire Hotel Queenstown TAS** http=200 quality=`200` TAS=True addr=`2 Orr Street, Queenstown, TAS, 7467, AU` url=https://www.empirehotel.net.au/
- **Bayside Hotel St Helens** http=200 quality=`200` TAS=True addr=`None` url=https://baysidehotel.com.au/

## Social URLs (operator/parent page only; DMO Discover Tasmania chrome stripped; no follower counts)

- **Iluka Tavern**: https://www.facebook.com/BIG4HolidayParks, https://twitter.com/big4holidaypark, https://www.youtube.com/user/big4holidayparks, https://instagram.com/big4holidayparks, https://x.com/big4holidaypark, https://facebook.com/ilukaholidaycentre, https://instagram.com/big4Iluka
- **Granite Freycinet**: https://www.facebook.com/granitebakery, https://www.instagram.com/granitebakerycafe
- **Le Coq Bicheno**: https://www.facebook.com/lecoqbicheno, https://www.instagram.com/lecoqbicheno
- **Hotel Queenifornia**: https://www.facebook.com/mtnviewmotel, https://www.instagram.com/mountainview.motel
- **The Paragon Theatre**: https://www.instagram.com/theparagontheatre, https://www.facebook.com/TheParagonTheatre
- **Hotel Verge**: https://www.facebook.com/hotelverge, https://www.instagram.com/hotelverge, https://www.facebook.com/hotelvergelaunceston, https://www.instagram.com/hotelvergelaunceston
- **Hamer's Hotel**: https://www.instagram.com/strahanvillage, https://www.facebook.com/StrahanVillage, https://x.com/StrahanVillage
- **The Kitchen Strahan**: https://www.instagram.com/strahanvillage, https://www.facebook.com/StrahanVillage
- **Saffire Freycinet**: https://www.facebook.com/SaffireTasmania, https://www.instagram.com/saffirefreycinet, https://www.youtube.com/channel/UCwzo7fc0VoOMgyUUb0jNECQ
- **Freycinet Lodge**: https://www.instagram.com/freycinetlodge, https://www.facebook.com/freycinetlodge
- **Freycinet Marine Farm**: https://www.facebook.com/freycinetmarinefarm, https://www.instagram.com/explore/locations/11807896/freycinet-marine-farm
- **The Old Woolstore Apartment Hotel**: https://www.facebook.com/TheOldWoolstore, https://www.instagram.com/theoldwoolstore
- **Peppina**: https://www.facebook.com/PeppinaRestaurant, https://www.instagram.com/peppinarestaurant
- **LARK Distillery**: https://www.instagram.com/larkdistillery, https://www.facebook.com/LARKDistillingCo, https://www.youtube.com/channel/UCVqXGglP37sb5iQINCmDx_g, https://www.facebook.com/Larkdistillery
- **Country Club Tasmania**: https://www.instagram.com/countryclubtas, https://www.facebook.com/countryclubtas, https://www.facebook.com/CountryClubTasmania, https://www.instagram.com/countryclubtasmania
- **The Empire Hotel Queenstown TAS**: https://www.facebook.com/empirehotelqueenstown, https://www.instagram.com/empirehotelqueenstown
- **Bayside Hotel St Helens**: https://www.facebook.com/baysidesthelens, https://www.instagram.com/baysidehotelsthelens

## Files

- `/workspace/tas-tourism/opp/scrapling-tas-fetch.jsonl`
- `/workspace/tas-tourism/opp/scrapling-tas-fetch.md`


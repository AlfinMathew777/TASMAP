"""Sourced facts — the official, dated figures behind TasMap's models.

Every number here comes from a named public source (see research/*.md). No
invented figures. Where the ecosystem model needs a constant, it should pull
it from here so the value carries its source, period and URL — and so the
UNKNOWNs stay UNKNOWN instead of being quietly guessed.

Compiled from the Tasmania Hotel & Visitor Economy Ecosystem research
(research date 28 Aug 2026):
    research/01-visitor-demand.md       TVS / IVS / DoTS / cruise
    research/02-accommodation.md        stock, occupancy, short-stay
    research/03-gateways-transport.md   airports, Spirit, cruise, Tracer
    research/04-economy-employment.md   TRA SRTSA, jobs, leakage, tax
    research/05-attractions-events.md   attractions, events, capacity
    research/06-data-inventory.md       dataset inventory / gap matrix
    research/FINAL-REPORT.md            compiled report

Run:  python tas_facts.py
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Optional

VERIFIED = "verified"   # named official source, current period
PARTIAL = "partial"     # official but limited grain / geography / age
UNKNOWN = "unknown"     # not published anywhere public


@dataclass(frozen=True)
class Fact:
    """One sourced figure. value is None for a preserved UNKNOWN."""
    key: str
    label: str
    value: Optional[float]
    unit: str
    period: str
    source: str
    url: str
    status: str = VERIFIED
    note: str = ""

    def as_dict(self) -> dict:
        return asdict(self)


# --------------------------------------------------------------------------
# Source shorthands (full URLs on each fact)
# --------------------------------------------------------------------------
_TVS = "Tourism Tasmania / Roy Morgan — Tasmanian Visitor Survey"
_TVS_URL = ("https://www.tourismtasmania.com.au/research-and-insights/visitor-data")
_TRA_SRTSA = "Tourism Research Australia — State & Regional TSA 2024-25"
_TRA_URL = "https://www.tra.gov.au/en/tourism-industry-analysis/state-and-regional-sta"
_ERA = "ERA Advisory for City of Hobart, 1 Apr 2026"
_ERA_URL = ("https://www.hobartcity.com.au/files/assets/public2/v/1/development-and-"
            "business/recent-development-activity/current-planning-scheme-amendments/"
            "era-advisory_report-on-visitor-accommodation-amendment_final-1-april-2026.pdf")
_STR = "Tourism Tasmania / STR — Accommodation Report June 2026"
_STR_URL = ("https://www.tourismtasmania.com.au/siteassets/3.-research-and-insights/"
            "3.2-visitor-statistics-tvs---latest-visitor-economy-data/"
            "tasmanian-accommodation-report-june-2026-pdf/")
_CBOS = "CBOS Short Stay Accommodation register via TasCOSS, 14 Aug 2026"
_CBOS_URL = "https://tascoss.org.au/state-of-housing/indicators/"
_BITRE = "BITRE Airport Traffic Data (FY 2024-25), release 9 Jul 2026"
_BITRE_URL = "https://www.bitre.gov.au/publications/ongoing/airport_traffic_data"
_TTLINE = "TT-Line Annual Report 2024/25"
_TTLINE_URL = ("https://www.spiritoftasmania.com.au/wp-content/uploads/2025/11/"
               "TT-Line_Annual_Report_2024-25.pdf")
_TASPORTS = "TasPorts Trade Report FY2026 Q4"
_TASPORTS_URL = "https://tasports.com.au/volumes/documents/TPO0089-Trade-Report-Q4-FY26_V6.3.pdf"
_PWS = "Parks & Wildlife Service — Reference Sites 2019-20 to 2024-25"
_PWS_URL = "https://parks.tas.gov.au/about-us/parks-visitation-and-tourism"


# --------------------------------------------------------------------------
# The facts, grouped by domain. Each group is a list[Fact].
# --------------------------------------------------------------------------
DEMAND = [
    Fact("tvs_visitors", "Total visitors (interstate + international)", 1_404_000,
         "visitors/yr", "YE Mar 2026", _TVS, _TVS_URL, VERIFIED,
         "+4.8% YoY; 6.0% above 2019. Excludes cruise and Tasmanian residents."),
    Fact("tvs_spend", "Total visitor spend", 3_791_000_000, "AUD/yr",
         "YE Mar 2026", _TVS, _TVS_URL, VERIFIED, "+7.8% YoY."),
    Fact("tvs_nights", "Total visitor nights", 12_910_000, "nights/yr",
         "YE Mar 2026", _TVS, _TVS_URL, VERIFIED, "+1.6% YoY; record for a year ending March."),
    Fact("aspv", "Average spend per visitor", 2_700, "AUD", "YE Mar 2026",
         _TVS, _TVS_URL, VERIFIED, "+$74 / +2.8% YoY."),
    Fact("aspn", "Average spend per night", 294, "AUD", "YE Mar 2026",
         _TVS, _TVS_URL, VERIFIED, "+$17 / +6.1% YoY."),
    Fact("alos", "Average length of stay", 9.2, "nights", "YE Mar 2026",
         _TVS, _TVS_URL, VERIFIED, "All TVS visitors; interstate 8.8, international (IVS) 18.5."),
    Fact("interstate_visitors", "Interstate visitors", 1_222_000, "visitors/yr",
         "YE Mar 2026", _TVS, _TVS_URL, VERIFIED, "~87% of TVS visitors; spend $3.172b."),
    Fact("intl_visitors_ivs", "International visitors (IVS, separate survey)", 274_800,
         "visitors/yr", "YE Mar 2026", "TRA International Visitor Survey", _TRA_URL,
         PARTIAL, "Do NOT add to TVS total — different survey, not interviewed at Hobart."),
    Fact("share_holiday", "Purpose: holiday", 52, "% of visitors", "YE Mar 2026",
         _TVS, _TVS_URL, VERIFIED, "VFR 28%, business 14%, conference 4%."),
    Fact("tvs_sample_n", "TVS annual sample size (exact n)", None, "interviews/yr",
         "YE Mar 2026", _TVS, _TVS_URL, UNKNOWN,
         'Only "more than 9,000 departing visitors per year" is published.'),
    Fact("monthly_visitors", "Month-by-month visitor counts", None, "visitors/month",
         "-", _TVS, "https://www.tvsanalyser.com.au", UNKNOWN,
         "TVS is published as quarters + rolling year-ending, not a monthly table."),
]

ECONOMY = [
    Fact("tourism_consumption", "Tourism consumption (TSA)", 5_402_000_000, "AUD/yr",
         "FY 2024-25", _TRA_SRTSA, _TRA_URL, VERIFIED, "+0.8% YoY."),
    Fact("direct_gsp", "Direct tourism GSP", 2_097_000_000, "AUD/yr", "FY 2024-25",
         _TRA_SRTSA, _TRA_URL, VERIFIED, "4.74% of Tasmanian GSP."),
    Fact("total_gsp", "Total (direct+indirect, in-state) tourism GSP", 3_508_000_000,
         "AUD/yr", "FY 2024-25", _TRA_SRTSA, _TRA_URL, VERIFIED, "7.92% of Tasmanian GSP."),
    Fact("direct_jobs", "Direct tourism filled jobs", 20_949, "jobs", "FY 2024-25",
         _TRA_SRTSA, _TRA_URL, VERIFIED, "6.74% of Tasmanian filled jobs; 55% part-time."),
    Fact("total_jobs", "Total (in-state) tourism filled jobs", 32_025, "jobs",
         "FY 2024-25", _TRA_SRTSA, _TRA_URL, VERIFIED,
         "10.31%. NOT comparable to old 2023-24 STSA 50,800 (rest-of-Aus indirect stripped out)."),
    Fact("output_multiplier", "Tourism output multiplier", 1.567, "x", "FY 2024-25",
         _TRA_SRTSA, _TRA_URL, VERIFIED, "Total output / direct output."),
    Fact("leakage_gva_roa", "Leakage of TAS tourism demand to rest of Australia",
         959_700_000, "AUD GVA/yr", "FY 2024-25", _TRA_SRTSA, _TRA_URL, VERIFIED,
         "6,051 jobs supported outside Tasmania. Not OTA/brand leakage."),
    # TSA Table 9 — per $100 of tourism consumption (purchasers' prices)
    Fact("spend_transport", "Per $100 consumption: long-distance transport", 20.12,
         "AUD/$100", "FY 2024-25", _TRA_SRTSA, _TRA_URL, VERIFIED, "TSA Table 9."),
    Fact("spend_meals", "Per $100 consumption: takeaway & restaurant meals", 13.67,
         "AUD/$100", "FY 2024-25", _TRA_SRTSA, _TRA_URL, VERIFIED, "TSA Table 9."),
    Fact("spend_accommodation", "Per $100 consumption: accommodation services", 10.32,
         "AUD/$100", "FY 2024-25", _TRA_SRTSA, _TRA_URL, VERIFIED, "TSA Table 9."),
    Fact("spend_food_retail", "Per $100 consumption: food/alcohol/beverage retail", 10.27,
         "AUD/$100", "FY 2024-25", _TRA_SRTSA, _TRA_URL, VERIFIED, "TSA Table 9."),
    Fact("spend_fuel", "Per $100 consumption: fuel / vehicle repair", 9.74,
         "AUD/$100", "FY 2024-25", _TRA_SRTSA, _TRA_URL, VERIFIED, "TSA Table 9."),
    Fact("spend_shopping", "Per $100 consumption: shopping/gifts/souvenirs", 7.38,
         "AUD/$100", "FY 2024-25", _TRA_SRTSA, _TRA_URL, VERIFIED, "TSA Table 9."),
    Fact("parks_revenue", "Parks-related revenue (NRE Tas)", 30_808_000, "AUD/yr",
         "FY 2024-25", "NRE Tas Annual Report 2024-25", "https://nre.tas.gov.au",
         VERIFIED, "Entry fees $15.406m + activity $11.715m + shops $3.687m = $30.808m "
         "(FY24 $28.807m), of dept sales $52.469m. Pay-&-Display >$1m. Deferred at "
         "30 Jun 2025 (NOT FY revenue): Three Capes $3.281m, passes $3.165m. Overland/"
         "Three Capes recognised revenue and camping-only still unpublished. "
         "Prices: Overland adult $312, Three Capes $650, daily vehicle $49.15."),
    Fact("tt_appropriation", "Tourism Tasmania appropriation (actual)", 40_678_000,
         "AUD/yr", "FY 2024-25", "Tourism Tasmania Annual Report 2024-25",
         "https://www.tourismtasmania.com.au/about-us/strategy-and-reports/annual-reports/",
         VERIFIED, "Audited actual (Budget $39.628m; FY24 $38.588m) — corrects the "
         "$37.208m forward estimate. Total income $42.229m; expenses $42.569m; "
         "advertising $24.000m; net result ($0.340m)."),
    Fact("labour_force_div_h", "ABS employed — Accommodation & Food Services (Div H)",
         19_386, "persons", "Feb 2026", "ABS Labour Force 6291.0.55.001 Table 05",
         "https://www.abs.gov.au/statistics/labour/employment-and-unemployment/labour-force-australia/latest-release",
         PARTIAL, "Industry-of-employment headcount (FT 6.501k / PT 12.885k; range "
         "Feb-24–Feb-26 18.75k–22.97k). NOT TSA tourism jobs (20,949) — different "
         "definition; never add the two."),
    Fact("accommodation_tiu", "Accommodation tourism inputs (TIU, derived)", 254_000_000,
         "AUD/yr", "FY 2024-25", "TRA SRTSA 2024-25 Tables 5-6", _TRA_URL, VERIFIED,
         "= output $505.3m − GVA $251.4m (50.3%). The closest hotel-input dollar; the "
         "Use table that would name food/linen/utilities suppliers is unpublished."),
    Fact("payroll_tax_rate", "Payroll tax (rate schedule only)", None, "%",
         "FY 2024-25 to 2026-27", "State Revenue Office Tasmania",
         "https://www.sro.tas.gov.au/payroll-tax/rates-thresholds", PARTIAL,
         "0% to $1.25m; 4% $1.25-2.0m; 6.1% above $2.0m. No tourism exemption. "
         "Payroll tax TAKE from tourism employers is UNKNOWN (no incidence study)."),
    Fact("hobart_card_spend", "Hobart LGA card spend (resident + visitor)", 412_300_000,
         "AUD/qtr", "Mar qtr 2025", "CommBank iQ / Spendmapp via City of Hobart", "",
         PARTIAL, "Pubs/bars +12%, restaurants +10% YoY. Not visitor-only; statewide "
         "Spendmapp not found."),
    Fact("qtls_national_jobs", "Tourism filled jobs (NATIONAL, QTLS)", 726_800, "jobs",
         "Mar qtr 2026", "ABS Quarterly Tourism Labour Statistics",
         "https://www.tra.gov.au", PARTIAL,
         "NATIONAL total (−1.1% q/q). TAS split UNKNOWN — do not use as a TAS figure."),
    Fact("afs_tsa_ratio_national", "A&FS tourism GVA ratio (NATIONAL)", 32.7, "%",
         "FY 2024-25", "ABS National TSA Table 3.4",
         "https://www.abs.gov.au/statistics/economy/national-accounts/tourism-satellite-account/latest-release",
         PARTIAL, "Whole economy 2.7%. NATIONAL ratio — do NOT apply to Tasmanian GVA."),
    Fact("hotel_pnl", "Tasmania hotel-level P&L (wage %, COGS, OTA commission)", None,
         "%", "-", "no public source (Horwath HTL survey is paid)", "", UNKNOWN,
         "Node-grain hotel economics need a partnership or paid survey."),
    Fact("ota_leakage", "OTA/brand commission leaving Tasmania", None, "AUD/yr", "-",
         "not Tasmania-measured (ABC 30 May 2026; trade pages)", "", UNKNOWN,
         "No Tasmanian OTA-mix study. Industry-typical rates only: Booking.com 12-15% "
         "(up to ~30% with incentives); Expedia 15-25%; Airbnb 15.5%; Stayz/Vrbo ~8%. "
         "The channel MIX and the $ leaving TAS are both unpublished. Do NOT multiply "
         "any rate by TSA accommodation $557.4m."),
]

ACCOMMODATION = [
    Fact("hobart_hotel_rooms", "Greater Hobart hotel rooms", 5_004, "rooms",
         "as at 1 Apr 2026", _ERA, _ERA_URL, VERIFIED, "97 properties; 79% in Hobart LGA."),
    Fact("hobart_lga_rooms", "Hobart LGA hotel rooms", 3_961, "rooms",
         "as at 1 Apr 2026", _ERA, _ERA_URL, VERIFIED, ""),
    Fact("occupancy_tas", "Commercial occupancy (STR), Tasmania", 65.9, "%",
         "Jun 2026", _STR, _STR_URL, VERIFIED, "YE 75%. Winter month; peak Feb 2026 88.4%."),
    Fact("occupancy_south", "Commercial occupancy (STR), Southern", 70.5, "%",
         "Jun 2026", _STR, _STR_URL, VERIFIED, "YE 78%."),
    Fact("occupancy_east_coast", "Commercial occupancy (STR), East Coast", 44.1, "%",
         "Jun 2026", _STR, _STR_URL, VERIFIED, "Sharp winter trough; YE 66%."),
    Fact("shortstay_listings", "Short-stay listings (CBOS register)", 9_669, "listings",
         "Q1 2026", "CBOS via ABC News, 14 May 2026",
         "https://www.abc.net.au/news/2026-05-14/tas-short-stay-accommodation-increases/106674936",
         VERIFIED, "4,719 whole-home + 4,950 primary-residence."),
    Fact("shortstay_secondary", "Secondary-residence short-stays", 4_750, "listings",
         "Q2 2026", _CBOS, _CBOS_URL, VERIFIED,
         "+52.5% vs late 2019. Hobart LGA 725; Glamorgan-Spring Bay 10.6% of dwellings."),
    Fact("airdna_nights", "Short-stay entire-place nights booked", 1_006_700, "nights/yr",
         "YE Jun 2026", "Tourism Tasmania / AirDNA", _STR_URL, VERIFIED, "+4.8%."),
    Fact("savills_gop_national", "Hotel GOP margin (NATIONAL benchmark)", 31.5, "%",
         "to Q3 2024", "Savills Australian Hotel Market Outlook Q3 2024", "", PARTIAL,
         "33.5% pre-COVID / 31.5% post. NATIONAL benchmark, not a Tasmanian USALI. "
         "Tasmania hotel wage%/GOP/COGS on a $100 room remain UNKNOWN (Horwath survey is paid)."),
    Fact("statewide_rooms", "Statewide hotel-room stock (2025-26)", None, "rooms", "-",
         "no ABS STA successor; TT publishes no rooms census", "", UNKNOWN,
         "Last census ABS STA 2015-16: 6,863 rooms (15+ room properties)."),
    Fact("hotel_substitution", "Hotel vs Airbnb substitution (% of hotel demand)", None,
         "%", "-", "ERA qualitative only", _ERA_URL, UNKNOWN,
         "No published quantitative displacement figure."),
    Fact("shortstay_levy", "5% short-stay levy revenue", None, "AUD/yr", "proposed",
         "Short Stay Levy Bill 13 of 2026 (no Royal Assent)",
         "https://www.parliament.tas.gov.au", UNKNOWN,
         "NOT law as at Aug 2026 — Bill 13 of 2026 has no Royal Assent. Treasurer "
         "modelling $8-10m p.a. is not actuals; commencement not confirmed for 1 Jan 2027."),
]

GATEWAYS = [
    Fact("hba_pax", "Hobart Airport RPT passengers", 2_821_811, "pax/yr",
         "FY 2024-25", _BITRE, _BITRE_URL, VERIFIED,
         "Two-way RPT (residents+visitors+returns) — NOT a visitor count. >60% of state travellers."),
    Fact("lst_pax", "Launceston Airport passengers", 1_433_462, "pax/yr",
         "FY 2024-25", _BITRE, _BITRE_URL, VERIFIED, "Operator line 1.435m."),
    Fact("dpo_pax", "Devonport Airport commercial passengers", 135_855, "pax/yr",
         "FY2025", "TasPorts Annual Report 2024-25",
         "https://tasports.com.au/volumes/documents/Annual-Reports/TasPorts-Annual-Report-2024-2025.pdf",
         VERIFIED, "+11%."),
    Fact("spirit_pax", "Spirit of Tasmania passengers", 398_814, "pax/yr",
         "FY 2024/25", _TTLINE, _TTLINE_URL, VERIFIED,
         "vs 419,349 FY24; record 450,012 FY23. Route Devonport-Geelong."),
    Fact("mode_air", "Mode of departure: air", 90, "% of TVS visitors", "YE Mar 2026",
         "Tourism Tasmania Fast Facts", _TVS_URL, VERIFIED, "10% sea (Spirit). Excludes cruise."),
    Fact("cruise_pax", "Cruise passengers", 164_021, "pax/season", "FY26 season",
         _TASPORTS, _TASPORTS_URL, VERIFIED,
         "97 calls (-29.8%); 77,999 crew. Separate flow — not in TVS."),
    Fact("spirit_vehicles_fy25", "Spirit passenger vehicles (FY25)", None, "vehicles/yr",
         "FY 2024/25", _TTLINE, _TTLINE_URL, UNKNOWN, "FY24 was 200,403; FY25 not in the AR."),
    Fact("gateway_region_matrix", "Gateway x region redistribution matrix", None, "%",
         "-", "not in TVS PDF snapshots (Analyser only)", "https://www.tvsanalyser.com.au",
         UNKNOWN, "Tracer 2016 gives itinerary shares, not a live matrix."),
]

ATTRACTIONS = [
    Fact("freycinet", "Freycinet visitors", 287_000, "visitors/yr", "FY 2024-25",
         _PWS, _PWS_URL, VERIFIED, "+2%; highest PWS reference site."),
    Fact("cradle_dove_lake", "Cradle Mountain (Dove Lake) visitors", 268_000,
         "visitors/yr", "FY 2024-25", _PWS, _PWS_URL, VERIFIED, "-1%; Dove Lake site, not whole park."),
    Fact("port_arthur", "Port Arthur day visitors", 333_322, "visitors/yr",
         "FY 2024-25", "PAHSMA Annual Report 2024-25",
         "https://assets.portarthur.org.au/uploads/2025/11/PAHSMA-Annual-Report-2024-25.pdf",
         VERIFIED, "Flat vs 333,068; below 357,411 in 2018-19."),
    Fact("mona_admissions", "MONA (Moorilla) admissions", 354_000, "admissions/yr",
         "FY 2024-25", "ABC citing company accounts, 5 Jun 2026",
         "https://www.abc.net.au/news/2026-06-05/mona-gallery-tasmania-reliant-on-gambling/106764322",
         PARTIAL, "State visitor figure 330,000 is a different series; 15% below pre-COVID."),
    Fact("pws_13_site_total", "PWS 13-site total (excl. Mount Field)", 1_211_000,
         "visits/yr", "FY 2024-25", _PWS, _PWS_URL, VERIFIED, "+2%."),
    Fact("dark_mofo_2025", "Dark Mofo 2025 unique audience", 119_196, "attendees",
         "Jun 2025", "Premier / ABC 3 Nov 2025",
         "https://www.abc.net.au/news/2025-11-03/dark-mofo-announces-2026-dates-interstate-visitor-numbers-drop/105964376",
         VERIFIED, 'Interstate 49,298. "Over $67m" economic benefit (not hotel-nights).'),
    Fact("resident_sentiment", "Residents agree tourism makes community better", 55,
         "% net agree", "Feb 2026", "EMRS / Tourism Tasmania, n=1,000",
         "https://www.tourismtasmania.com.au/research-and-insights/destination-research/",
         VERIFIED, "South 48% (lowest), North 65%, NW 58%. Top problem: housing/Airbnb 31%."),
    Fact("carrying_capacity", "Numeric people-cap for Freycinet / Cradle general entry",
         None, "people/day", "-", "no published cap", _PWS_URL, UNKNOWN,
         "Only Three Capes (48/day) and Overland (34/day independent) have caps."),
    Fact("tmag", "TMAG (Tas. Museum & Art Gallery) site visits", 281_995, "visits/yr",
         "FY 2024-25", "TMAG Annual Report 2024-25", "https://www.tmag.tas.gov.au",
         VERIFIED, ""),
    Fact("rtbg", "Royal Tasmanian Botanical Gardens visits", 410_000, "visits/yr",
         "FY 2024-25", "RTBG Annual Report 2024-25", "https://www.rtbg.tas.gov.au",
         VERIFIED, "Published as 'over 410,000'."),
    Fact("cellar_doors", "Cellar-door visits", 277_000, "visits/yr", "YE Mar 2025",
         "Wine Tasmania / TVS", "https://www.winetasmania.com.au", VERIFIED,
         "21% of visitors; avg spend $3,960; $1.099b total trip spend. "
         "Do NOT mix with the 2022-23 series."),
    Fact("event_hotel_nights", "Hotel-nights attributable to major events", None,
         "nights", "-", "not published by Events Tasmania / THA", "", UNKNOWN,
         "Attendance is published; room-night attribution is not. Dark Mofo 2025 "
         "hotel-nights unpublished; 2023 bed nights were ~189,000 (organiser DarkLab). "
         "Hotel-to-restaurant referral also UNKNOWN."),
]

BUSINESS_SPINE = [
    Fact("tra_tourism_businesses", "Tourism-related businesses", 6_490, "businesses",
         "Jun 2025", "TRA Tourism Businesses in Australia 2025 (Table D.31 geo)",
         "https://www.tra.gov.au/en/tourism-industry-analysis/tourism-businesses-in-australia",
         VERIFIED,
         "Geo cube: Hobart & South 3,479, North 1,625, North West 1,057, East 232, "
         "West 72. Composition (industry sheet B.36): cafes/takeaway 1,680, "
         "accommodation 484, clubs/pubs 281, travel 166, passenger transport 194. "
         "Industry-sheet total is 6,454 (ABS perturbation — report both). −3.2% vs "
         "June 2022 (6,708). National 361,270."),
    Fact("abs_cabee_fnb", "F&B businesses (ABS CABEE)", 1_884, "businesses",
         "30 Jun 2025", "ABS Counts of Australian Businesses (CABEE, cube 2)",
         "https://www.abs.gov.au/statistics/economy/business-indicators/counts-australian-businesses-including-entries-and-exits/jul2021-jun2025",
         VERIFIED, "Sum of named classes: cafes 1,020 + takeaway 583 + pubs 182 + "
         "clubs 99. Accommodation 488 (≈ TRA's 484). Division H class-sum 2,451 "
         "(perturbed); economy.id Division H 2,444. Class×state for Jun 2026 not public until Dec 2026."),
    Fact("liquor_licences", "Liquor licences", 1_937, "licences", "17 Jul 2026",
         "Tasmanian Liquor & Gaming", "https://www.treasury.tas.gov.au", VERIFIED,
         "Hobart 403, Launceston 232. Restaurant/Cafe special 287; brewery/distillery 77."),
    Fact("atdw_listings", "ATDW active listings (named-business spine)", 2_702,
         "listings", "as at 23 Jun 2026", "ATDW / Tourism Tasmania",
         "https://www.atdw.com.au", VERIFIED,
         "Down from 2,744. This IS the named-business spine — do NOT add regional "
         "operator counts on top. Three business-count universes differ and must not "
         "be reconciled: ATDW 2,702, other directories ~1,268, TRA TBIA 6,490/6,454."),
]

VISIBILITY = [
    Fact("discover_tas_users", "Discover Tasmania website users", 2_960_000,
         "users/yr", "FY 2024-25", "Tourism Tasmania — Discover Tasmania",
         "https://www.discovertasmania.com.au", VERIFIED,
         "The visibility controller we can actually measure."),
    Fact("atdw_contact_leads", "ATDW contact leads to operators", 461_000, "leads/yr",
         "FY 2024-25", "Tourism Tasmania — Discover Tasmania",
         "https://www.discovertasmania.com.au", VERIFIED,
         "Referral leads sent from Discover Tasmania to ATDW-listed operators."),
    Fact("google_gbp_reach", "Google Maps / Business Profile reach", None, "-", "-",
         "not published", "", UNKNOWN,
         "The other half of the visibility picture — no public Tasmanian figure."),
]

# NIEIR / .id — a DIFFERENT model (constant 2018-19 prices). Kept in its own
# group so nobody adds it to the TRA SRTSA series. Its value is LGA-grain
# tourism $ that TRA does not publish; that is why it is here at all.
ALT_MODELS = [
    Fact("nieir_tas", "Tourism sales — Tasmania (NIEIR/.id)", 6_957_200_000, "AUD/yr",
         "2024/25", "NIEIR via economy.id", "https://economy.id.com.au/tasmania/tourism-value",
         PARTIAL, "VA $3,324.6m; jobs 35,592 (direct 16,863 / indirect 18,728). "
         "Constant 2018-19 prices — DIFFERENT model. Never add to or splice onto "
         "TRA SRTSA ($5.402b consumption, 32,025 jobs) or TRA multipliers."),
    Fact("nieir_hobart", "Tourism sales — Hobart LGA (NIEIR/.id)", 1_514_400_000,
         "AUD/yr", "2024/25", "NIEIR via economy.id",
         "https://economy.id.com.au/hobart/tourism-value", PARTIAL,
         "VA $757.6m; jobs 9,907 (direct 3,673). LGA-grain that TRA does not publish."),
    Fact("nieir_launceston", "Tourism sales — Launceston LGA (NIEIR/.id)", 926_700_000,
         "AUD/yr", "2024/25", "NIEIR via economy.id",
         "https://economy.id.com.au/launceston/tourism-value", PARTIAL,
         "VA $464.6m; jobs 4,580 (direct 2,623). Same constant-price caveat."),
]

GROUPS = {
    "demand": DEMAND,
    "economy": ECONOMY,
    "accommodation": ACCOMMODATION,
    "gateways": GATEWAYS,
    "attractions": ATTRACTIONS,
    "business_spine": BUSINESS_SPINE,
    "visibility": VISIBILITY,
    "alt_models": ALT_MODELS,
}

# flat lookup: key -> Fact
INDEX: dict[str, Fact] = {f.key: f for g in GROUPS.values() for f in g}


def get(key: str) -> Fact:
    """Fetch one fact by key. Raises KeyError if unknown."""
    return INDEX[key]


def value(key: str) -> Optional[float]:
    """The numeric value (None for a preserved UNKNOWN)."""
    return INDEX[key].value


def all_facts() -> dict:
    """Everything, grouped, JSON-ready — for /api/facts."""
    counts = {"verified": 0, "partial": 0, "unknown": 0}
    groups = {}
    for name, facts in GROUPS.items():
        groups[name] = [f.as_dict() for f in facts]
        for f in facts:
            counts[f.status] = counts.get(f.status, 0) + 1
    return {
        "groups": groups,
        "counts": {"total": len(INDEX), **counts},
        "research_date": "2026-08-28",
        "rule": ("No invented numbers. Every figure names a public source; "
                 "UNKNOWN means no public dataset publishes it."),
        "note": ("Series that must never be added or cross-multiplied: TVS visitors vs "
                 "IVS internationals; airport RPT passengers vs visitors; 2024-25 SRTSA "
                 "vs old 2023-24 STSA; STR vs Hospitality Tasmania occupancy; ABS Labour "
                 "Force Div H (19,386) vs TSA tourism jobs (20,949); OTA commission rates "
                 "(12-15%) vs TSA accommodation $557.4m; ATDW listings vs regional "
                 "operator counts; cellar-door YE Mar 2025 vs the 2022-23 series; "
                 "NIEIR/.id tourism value (constant 2018-19 prices) vs TRA SRTSA; "
                 "QTLS national jobs (726,800) as a TAS figure."),
    }


if __name__ == "__main__":
    data = all_facts()
    print(f"tas_facts: {data['counts']['total']} facts "
          f"({data['counts']['verified']} verified, "
          f"{data['counts']['partial']} partial, "
          f"{data['counts']['unknown']} unknown)")
    for name, facts in GROUPS.items():
        print(f"\n[{name.upper()}]")
        for f in facts:
            v = "UNKNOWN" if f.value is None else f"{f.value:,g}".rstrip("0").rstrip(".") \
                if isinstance(f.value, float) else f"{f.value:,}"
            print(f"  {f.key:24} {v:>14} {f.unit:16} ({f.period}) [{f.status}]")

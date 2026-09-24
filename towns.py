"""Tasmanian towns gazetteer — (town, region, lat, lon).

Used to assign every business to a town + region. Coordinates are town
centres; assignment is nearest-town, so precision beyond ~1km is not needed.
"""
import math

TOWNS = [
    # Greater Hobart -- central, west-bank suburbs. These were missing, so
    # nearest_town snapped Salamanca/CBD businesses across the Derwent to
    # Bellerive (a straight line ignores the river). 2,265 records were
    # mislabelled. East-bank anchors (Bellerive, Lindisfarne, Howrah) stay.
    ("Hobart CBD", "Greater Hobart", -42.8826, 147.3257),
    ("Battery Point / Salamanca", "Greater Hobart", -42.8880, 147.3340),
    ("Sandy Bay", "Greater Hobart", -42.9030, 147.3280),
    ("South Hobart", "Greater Hobart", -42.8956, 147.3090),
    ("West Hobart", "Greater Hobart", -42.8820, 147.3120),
    ("North Hobart", "Greater Hobart", -42.8720, 147.3160),
    ("New Town", "Greater Hobart", -42.8577, 147.3050),
    ("Glebe", "Greater Hobart", -42.8770, 147.3270),
    ("Glenorchy", "Greater Hobart", -42.833, 147.276),
    ("Moonah", "Greater Hobart", -42.856, 147.297),
    ("Kingston", "Greater Hobart", -42.977, 147.308),
    ("Blackmans Bay", "Greater Hobart", -43.003, 147.318),
    ("Bellerive / Eastern Shore", "Greater Hobart", -42.874, 147.370),
    ("Lindisfarne", "Greater Hobart", -42.845, 147.360),
    ("Howrah / Rokeby", "Greater Hobart", -42.888, 147.408),
    ("Cambridge", "Greater Hobart", -42.840, 147.451),
    ("Claremont", "Greater Hobart", -42.782, 147.253),
    ("Bridgewater / Brighton", "Greater Hobart", -42.737, 147.224),
    ("New Norfolk", "Greater Hobart", -42.782, 147.058),
    ("Sorell", "Greater Hobart", -42.783, 147.563),
    ("Richmond", "Greater Hobart", -42.735, 147.437),
    ("Dodges Ferry", "Greater Hobart", -42.852, 147.620),
    ("Margate", "Greater Hobart", -43.028, 147.263),
    ("Snug", "Greater Hobart", -43.065, 147.254),
    # Huon & Channel
    ("Huonville", "Huon & Channel", -43.031, 147.048),
    ("Franklin", "Huon & Channel", -43.089, 147.009),
    ("Cygnet", "Huon & Channel", -43.155, 147.072),
    ("Geeveston", "Huon & Channel", -43.163, 146.916),
    ("Dover", "Huon & Channel", -43.313, 146.973),
    ("Kettering", "Huon & Channel", -43.127, 147.244),
    ("Woodbridge", "Huon & Channel", -43.156, 147.238),
    # South East / Tasman
    ("Dunalley", "South East", -42.888, 147.803),
    ("Nubeena", "South East", -43.106, 147.744),
    ("Port Arthur", "South East", -43.147, 147.851),
    ("Eaglehawk Neck", "South East", -43.017, 147.921),
    # East Coast
    ("Orford", "East Coast", -42.560, 147.870),
    ("Triabunna", "East Coast", -42.508, 147.911),
    ("Swansea", "East Coast", -42.123, 148.073),
    ("Coles Bay", "East Coast", -42.122, 148.288),
    ("Bicheno", "East Coast", -41.874, 148.303),
    ("Scamander", "East Coast", -41.454, 148.264),
    ("St Marys", "East Coast", -41.580, 148.190),
    ("St Helens", "East Coast", -41.320, 148.249),
    # Launceston & North
    ("Launceston", "Launceston & North", -41.434, 147.138),
    ("Legana", "Launceston & North", -41.365, 147.045),
    ("Hadspen", "Launceston & North", -41.500, 147.070),
    ("Perth", "Launceston & North", -41.572, 147.170),
    ("Evandale", "Launceston & North", -41.569, 147.251),
    ("Longford", "Launceston & North", -41.605, 147.120),
    ("Cressy", "Launceston & North", -41.690, 147.079),
    ("Westbury", "Launceston & North", -41.526, 146.837),
    ("Deloraine", "Launceston & North", -41.524, 146.658),
    ("Mole Creek", "Launceston & North", -41.573, 146.408),
    ("Exeter", "Launceston & North", -41.298, 146.951),
    ("Beaconsfield", "Launceston & North", -41.203, 146.818),
    ("Beauty Point", "Launceston & North", -41.160, 146.823),
    ("George Town", "Launceston & North", -41.106, 146.824),
    ("Lilydale", "Launceston & North", -41.248, 147.216),
    ("Scottsdale", "Launceston & North", -41.157, 147.517),
    ("Bridport", "Launceston & North", -41.003, 147.394),
    ("Derby", "Launceston & North", -41.148, 147.802),
    # Midlands & Highlands
    ("Campbell Town", "Midlands & Highlands", -41.928, 147.494),
    ("Ross", "Midlands & Highlands", -42.030, 147.492),
    ("Oatlands", "Midlands & Highlands", -42.300, 147.370),
    ("Kempton", "Midlands & Highlands", -42.531, 147.203),
    ("Bothwell", "Midlands & Highlands", -42.386, 147.007),
    ("Hamilton", "Midlands & Highlands", -42.556, 146.840),
    ("Miena", "Midlands & Highlands", -41.985, 146.729),
    # North West
    ("Devonport", "North West", -41.180, 146.351),
    ("Latrobe", "North West", -41.246, 146.426),
    ("Port Sorell", "North West", -41.166, 146.555),
    ("Railton", "North West", -41.346, 146.425),
    ("Sheffield", "North West", -41.383, 146.335),
    ("Wilmot", "North West", -41.410, 146.166),
    ("Forth", "North West", -41.213, 146.271),
    ("Turners Beach", "North West", -41.160, 146.240),
    ("Ulverstone", "North West", -41.158, 146.181),
    ("Penguin", "North West", -41.123, 146.073),
    ("Burnie", "North West", -41.055, 145.906),
    ("Somerset", "North West", -41.040, 145.830),
    ("Wynyard", "North West", -40.990, 145.727),
    ("Stanley", "North West", -40.762, 145.297),
    ("Smithton", "North West", -40.844, 145.123),
    ("Marrawah", "North West", -40.912, 144.708),
    # West Coast
    ("Waratah", "West Coast", -41.440, 145.531),
    ("Tullah", "West Coast", -41.735, 145.623),
    ("Rosebery", "West Coast", -41.780, 145.538),
    ("Zeehan", "West Coast", -41.884, 145.338),
    ("Queenstown", "West Coast", -42.081, 145.556),
    ("Strahan", "West Coast", -42.153, 145.328),
    # Bass Strait Islands
    ("Currie (King Island)", "Bass Strait Islands", -39.930, 143.853),
    ("Whitemark (Flinders Island)", "Bass Strait Islands", -40.124, 148.017),
    ("Lady Barron (Flinders Island)", "Bass Strait Islands", -40.211, 148.246),
]

RURAL_KM = 30  # farther than this from any town centre -> "Rural <region>"

_TOWN_BY_NAME = {t[0].casefold(): t for t in TOWNS}
# also match bare names like "flinders island" or "king island"
for _t in list(TOWNS):
    inner = _t[0].split("(")[-1].rstrip(")").casefold()
    _TOWN_BY_NAME.setdefault(inner, _t)


def _haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlam / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def nearest_town(lat, lon):
    """Return (town, region, distance_km) for the closest town centre."""
    best, best_d = None, float("inf")
    for name, region, tlat, tlon in TOWNS:
        d = _haversine_km(lat, lon, tlat, tlon)
        if d < best_d:
            best, best_d = (name, region), d
    return best[0], best[1], best_d


def town_by_name(name):
    """Look up a town by its OSM addr:city/addr:suburb value, or None."""
    hit = _TOWN_BY_NAME.get((name or "").strip().casefold())
    return (hit[0], hit[1]) if hit else None


def assign_place(lat, lon, tagged_city=None):
    """Return (town, region) for a coordinate, preferring the tagged name."""
    hit = town_by_name(tagged_city)
    if hit:
        return hit
    town, region, dist = nearest_town(lat, lon)
    if dist > RURAL_KM:
        return f"Rural {region}", region
    return town, region

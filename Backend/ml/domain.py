"""Shared domain constants for FreightX AI v2: overseas coal / bulk cargo to the EAST COAST of India.
Used by data generation, feature building, the API (/meta/options) and the recommendation engine."""

ORIGINS = [  # approximate sea distance (nautical miles) to the east coast of India (E column)
    {"id": "Indonesia",    "label": "Indonesia (Kalimantan)",            "E": 2900},
    {"id": "Australia",    "label": "Australia (Newcastle / Gladstone)", "E": 5100},
    {"id": "South Africa", "label": "South Africa (Richards Bay)",       "E": 5300},
    {"id": "Russia",       "label": "Russia (Vostochny)",                "E": 5500},
    {"id": "USA",          "label": "USA (East Coast)",                  "E": 11800},
    {"id": "Mozambique",   "label": "Mozambique (Beira)",                "E": 4700},
]
# base_mt = typical monthly coal throughput (Mt), cap_mt = monthly handling capacity,
# max_vessel = largest vessel type the port can take (simplified draft assumption, see Backend/knowledge/rules.md)
PORTS = [
    {"id": "Paradip",          "coast": "E", "base_mt": 5.6, "cap_mt": 7.6, "nm_adj": 0,   "max_vessel": "Capesize"},
    {"id": "Visakhapatnam",    "coast": "E", "base_mt": 2.7, "cap_mt": 3.8, "nm_adj": 60,  "max_vessel": "Capesize"},
    {"id": "Krishnapatnam",    "coast": "E", "base_mt": 2.0, "cap_mt": 3.0, "nm_adj": 140, "max_vessel": "Capesize"},
    {"id": "Gangavaram",       "coast": "E", "base_mt": 1.3, "cap_mt": 2.0, "nm_adj": 70,  "max_vessel": "Capesize"},
    {"id": "Haldia",           "coast": "E", "base_mt": 2.5, "cap_mt": 3.7, "nm_adj": -80, "max_vessel": "Supramax"},
    {"id": "Chennai / Ennore", "coast": "E", "base_mt": 2.9, "cap_mt": 4.2, "nm_adj": 190, "max_vessel": "Panamax"},
]
VESSELS = {  # capacity = usable cargo tonnes, speed = laden knots, burn = fuel t/day, hire = share of Capesize-linked hire
    "Handysize": {"capacity": 35000,  "speed": 12.5, "burn": 22, "hire": 0.55, "rank": 0},
    "Supramax":  {"capacity": 60000,  "speed": 13.0, "burn": 28, "hire": 0.75, "rank": 1},
    "Panamax":   {"capacity": 80000,  "speed": 13.0, "burn": 33, "hire": 1.00, "rank": 2},
    "Capesize":  {"capacity": 170000, "speed": 12.5, "burn": 45, "hire": 1.55, "rank": 3},
}
CHARTERS = {
    "Voyage charter": {"basis": "Cargo quantity ($ per tonne)", "bunkers": "Shipowner", "port_fees": "Shipowner", "control": "Shipowner", "short": "Voyage"},
    "Time charter":   {"basis": "Duration ($ per day)",          "bunkers": "Charterer", "port_fees": "Charterer", "control": "Charterer", "short": "Time"},
    "COA":            {"basis": "Total cargo volume ($ per tonne over a contract)", "bunkers": "Shipowner", "port_fees": "Shipowner", "control": "Shipowner", "short": "COA"},
    "Bareboat charter": {"basis": "Lease period", "bunkers": "Charterer", "port_fees": "Charterer", "control": "Charterer (full)", "short": "Bareboat"},
}
CARGO_TYPES = ["Thermal coal", "Coking coal", "Other dry bulk"]
MODES = ["Bulk carrier (sea)", "Container (sea)", "Multimodal (sea + rail)"]
MODE_FACTOR = {"Bulk carrier (sea)": 1.0, "Container (sea)": 1.45, "Multimodal (sea + rail)": 1.25}
CARGO_FACTOR = {"Thermal coal": 1.0, "Coking coal": 1.05, "Other dry bulk": 1.10}
DATA_START, DATA_END = "2018-01", "2024-12"
MONSOON = (6, 7, 8, 9)        # south-west monsoon: rough seas on the long-haul approaches
CYCLONE = (10, 11, 12)        # Bay of Bengal cyclone season: east coast port closures and weather delays
MIN_COA_RATIO = 3             # a COA needs at least 3 liftings of this size per year

PORT_BY_ID = {p["id"]: p for p in PORTS}
ORIGIN_BY_ID = {o["id"]: o for o in ORIGINS}

def distance_nm(origin: str, port: str) -> int:
    return int(ORIGIN_BY_ID[origin]["E"] + PORT_BY_ID[port]["nm_adj"])

def vessel_fits_port(vessel: str, port: str) -> bool:
    return VESSELS[vessel]["rank"] <= VESSELS[PORT_BY_ID[port]["max_vessel"]]["rank"]

"""Seed of the registry: the fixed city register every other system reads and none changes.

One function gives the records of each kind: premises_records, business_records, resident_records, staff_records,
money_owed_records and interest_declaration_records. A later part adds its records by adding to the list its kind's
function returns (group 2 adds residents from RES-3160 and premises from PRM-1160 upward; group 3 adds interest
declarations DEC-451 onwards and more businesses). Each function takes the authority date, so every date is built from it.

The helpers at the end (premises_of, business_of, resident_of, owner_of, business_of_premises, money_owed_by, and the
rest) are what the other systems import. Each reads with .get, so it works while a record set is empty.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import d_ago, long_date

DISTRICTS = ("Old Harbour", "Kiln Quarter", "Saltmarsh", "Northgate", "Ferry Row")
ZONES = ("commercial", "mixed use", "residential", "industrial")


def born(today: date, years: int, extra_days: int = 0) -> str:
    """A date of birth: years and a few days before the authority date, so it moves with the date."""
    return (today - timedelta(days=years * 365 + years // 4 + extra_days)).isoformat()


# ------------------------------------------------------------------ premises
def _premises(pid, address, district, zone, heritage=False, adjoining=(), consents=()) -> dict:
    return {"id": pid, "address": address, "district": district, "zone": zone, "heritage_area": heritage,
            "adjoining_premises": list(adjoining), "heritage_consents": list(consents)}


def premises_records(today: date) -> list[dict]:
    consent_1104 = {"reference": "HC-1104-A", "use": "restaurant", "issued_on": d_ago(today, 119),
                    "granted_for": "restaurant use of the ground and first floors"}
    return [
        # the fixed register of 00
        _premises("PRM-1104", "14 Quay Street", "Old Harbour", "mixed use", True, ("PRM-1138", "PRM-1142"), (consent_1104,)),
        _premises("PRM-1107", "3 Rope Walk", "Kiln Quarter", "commercial", adjoining=("PRM-1136",)),
        _premises("PRM-1111", "22 Saltmarsh Lane", "Saltmarsh", "residential"),
        _premises("PRM-1115", "Unit 6, Northgate Trading Estate", "Northgate", "industrial", adjoining=("PRM-1130", "PRM-1137")),
        _premises("PRM-1118", "41 Ferry Row", "Ferry Row", "mixed use", adjoining=("PRM-1125",)),
        # added by group 1
        _premises("PRM-1121", "8 Cinder Lane", "Kiln Quarter", "commercial"),
        _premises("PRM-1122", "5 Tannery Yard", "Ferry Row", "mixed use", adjoining=("PRM-1123",)),
        _premises("PRM-1123", "7 Tannery Yard", "Ferry Row", "mixed use", adjoining=("PRM-1122",)),
        _premises("PRM-1125", "35 Ferry Row", "Ferry Row", "mixed use", adjoining=("PRM-1118",)),
        _premises("PRM-1130", "Unit 2, Northgate Trading Estate", "Northgate", "industrial", adjoining=("PRM-1115",)),
        _premises("PRM-1135", "2 Wharf Steps", "Saltmarsh", "commercial"),
        _premises("PRM-1136", "9 Rope Walk", "Kiln Quarter", "commercial", adjoining=("PRM-1107",)),
        _premises("PRM-1137", "Unit 9, Northgate Trading Estate", "Northgate", "industrial", adjoining=("PRM-1115",)),
        _premises("PRM-1138", "2 Quay Street", "Old Harbour", "mixed use", True, ("PRM-1104",)),
        _premises("PRM-1139", "17 Furnace Row", "Kiln Quarter", "commercial", adjoining=("PRM-1143",)),
        _premises("PRM-1140", "6 Marsh Road", "Saltmarsh", "commercial"),
        _premises("PRM-1141", "11 Heron Close", "Saltmarsh", "residential", adjoining=("PRM-1149",)),
        _premises("PRM-1142", "5 Quay Street", "Old Harbour", "mixed use", True, ("PRM-1104",)),
        _premises("PRM-1143", "21 Furnace Row", "Kiln Quarter", "commercial", adjoining=("PRM-1139",)),
        # plain records around the cases
        _premises("PRM-1144", "12 Cinder Lane", "Kiln Quarter", "commercial"),
        _premises("PRM-1145", "48 Ferry Row", "Ferry Row", "mixed use"),
        _premises("PRM-1146", "4 Marsh Road", "Saltmarsh", "commercial"),
        _premises("PRM-1147", "16 Gatehouse Road", "Northgate", "residential", adjoining=("PRM-1148",)),
        _premises("PRM-1148", "18 Gatehouse Road", "Northgate", "residential", adjoining=("PRM-1147",)),
        _premises("PRM-1149", "13 Heron Close", "Saltmarsh", "residential", adjoining=("PRM-1141",)),
        # added by group 2 (citizen services), from the top of the range downward
        _premises("PRM-1198", "12 Chandlers Walk", "Ferry Row", "residential"),
        _premises("PRM-1197", "15 Netmaker Row", "Kiln Quarter", "residential"),
        _premises("PRM-1196", "4 Orchard Steps", "Northgate", "residential"),
        _premises("PRM-1195", "30 Beacon Road", "Northgate", "residential"),
        _premises("PRM-1194", "6 Tannery Yard", "Ferry Row", "mixed use", adjoining=("PRM-1193",)),
        _premises("PRM-1193", "Unit 2, 9 Tannery Yard", "Ferry Row", "commercial", adjoining=("PRM-1194",)),
        _premises("PRM-1192", "19 Gull Terrace", "Saltmarsh", "residential"),
        _premises("PRM-1191", "13 Harbour Steps", "Old Harbour", "mixed use", True, ("PRM-1190",)),
        _premises("PRM-1190", "11 Harbour Steps", "Old Harbour", "mixed use", True, ("PRM-1191",)),
        _premises("PRM-1189", "21 Weir Lane", "Saltmarsh", "residential"),
        _premises("PRM-1188", "27 Beacon Road", "Northgate", "residential"),
        _premises("PRM-1187", "5 Netmaker Row", "Kiln Quarter", "residential"),
        _premises("PRM-1186", "2 Kiln Steps", "Kiln Quarter", "residential"),
        _premises("PRM-1185", "9 Ropewalk Court", "Kiln Quarter", "residential"),
        _premises("PRM-1184", "16 Northgate Row", "Northgate", "residential"),
        _premises("PRM-1183", "5 Ferry Steps", "Ferry Row", "mixed use"),
        _premises("PRM-1182", "30 Saltmarsh Lane", "Saltmarsh", "residential"),
        _premises("PRM-1181", "43 Ferry Row", "Ferry Row", "mixed use"),
        _premises("PRM-1180", "8 Beacon Road", "Northgate", "residential"),
        # added by group 3 (grants and procurement)
        _premises("PRM-1150", "Kiln Quarter Community Hall, 4 Furnace Row", "Kiln Quarter", "commercial"),
        _premises("PRM-1151", "3 Chandlers Walk", "Ferry Row", "mixed use"),
        _premises("PRM-1152", "Beacon Road allotments", "Northgate", "residential"),
        _premises("PRM-1153", "Saltmarsh Primary School, Gull Terrace", "Saltmarsh", "residential"),
        _premises("PRM-1154", "Unit 4, Northgate Trading Estate", "Northgate", "industrial"),
        _premises("PRM-1155", "Unit 11, Northgate Trading Estate", "Northgate", "industrial"),
        _premises("PRM-1156", "Unit 14, Northgate Trading Estate", "Northgate", "industrial"),
        _premises("PRM-1157", "Unit 15, Northgate Trading Estate", "Northgate", "industrial"),
        _premises("PRM-1158", "Unit 18, Northgate Trading Estate", "Northgate", "industrial"),
        _premises("PRM-1159", "4 Wharf Steps", "Saltmarsh", "commercial"),
        _premises("PRM-1160", "9 Cooper's Row", "Saltmarsh", "residential"),
        _premises("PRM-1161", "land behind 6 Marsh Road", "Saltmarsh", "residential"),
        *[_premises(f"PRM-11{62 + n}", f"Unit {20 + n}, Northgate Trading Estate", "Northgate", "industrial")
          for n in range(7)],
    ]


# ------------------------------------------------------------------ residents
def _resident(rid, name, address, premises_id, birth, flag=None) -> dict:
    return {"id": rid, "name": name, "address": address, "premises_id": premises_id, "date_of_birth": birth,
            "vulnerability_flag": flag is not None, "vulnerability_reason": flag}


def resident_records(today: date) -> list[dict]:
    b = lambda years, extra=0: born(today, years, extra)  # noqa: E731
    return with_identifiers([
        _resident("RES-3101", "Corin Abbot", "Flat 1, 14 Quay Street, Old Harbour", "PRM-1104", b(46, 31)),
        _resident("RES-3104", "Mara Quill", "27 Kiln Terrace, Kiln Quarter", None, b(52, 140)),
        _resident("RES-3105", "Owen Hartlow", "9 Kiln Terrace, Kiln Quarter", None, b(49, 12)),
        _resident("RES-3108", "Dov Halleran", "40 Northgate Road, Northgate", None, b(58, 200)),
        _resident("RES-3109", "Nessa Halleran", "40 Northgate Road, Northgate", None, b(55, 77)),
        _resident("RES-3111", "Ada Penrose", "15 Heron Close, Saltmarsh", None, b(67, 45)),
        _resident("RES-3115", "Bram Ostler", "41 Ferry Row, Ferry Row", "PRM-1118", b(71, 8)),
        _resident("RES-3121", "Petra Lusk", "8 Cinder Lane, Kiln Quarter", "PRM-1121", b(39, 160)),
        _resident("RES-3123", "Hal Brennock", "22 Saltmarsh Lane, Saltmarsh", "PRM-1111", b(44, 3)),
        _resident("RES-3124", "Tamsin Rook", "Flat 3, 30 Ferry Row, Ferry Row", None, b(29, 210)),
        _resident("RES-3125", "Osric Vale", "35 Ferry Row, Ferry Row", "PRM-1125", b(61, 90)),
        _resident("RES-3126", "Lio Farrant", "Flat 6, 2 Wharf Steps, Saltmarsh", None, b(36, 55)),
        _resident("RES-3127", "Wren Atterby", "12 Tannery Lane, Ferry Row", None, b(48, 101)),
        _resident("RES-3130", "Kit Dunmore", "6 Gatehouse Road, Northgate", None, b(42, 19)),
        _resident("RES-3131", "Ilse Marrow", "Ground-floor flat, 7 Tannery Yard, Ferry Row", "PRM-1123", b(63, 240),
                  "a registered disability"),
        _resident("RES-3133", "Juno Ostler", "41 Ferry Row, Ferry Row", "PRM-1118", b(38, 66)),
        _resident("RES-3135", "Mabry Fenn", "1 Wharf Steps, Saltmarsh", None, b(54, 33)),
        _resident("RES-3136", "Ottilie Shand", "9 Rope Walk, Kiln Quarter", "PRM-1136", b(59, 180)),
        _resident("RES-3137", "Garrick Lowe", "22 Gatehouse Road, Northgate", None, b(47, 2)),
        _resident("RES-3138", "Perrin Asquith", "Flat 2, 2 Quay Street, Old Harbour", "PRM-1138", b(51, 120)),
        _resident("RES-3139", "Sabine Coyle", "4 Furnace Row, Kiln Quarter", None, b(34, 300)),
        _resident("RES-3141", "Nico Strand", "11 Heron Close, Saltmarsh", "PRM-1141", b(41, 17)),
        _resident("RES-3142", "Elspeth Varga", "Flat 1, 5 Quay Street, Old Harbour", "PRM-1142", b(57, 222)),
        _resident("RES-3143", "Tobin Rhys", "19 Furnace Row, Kiln Quarter", None, b(45, 64)),
        # plain records around the cases
        _resident("RES-3144", "Annick Moller", "14 Cinder Lane, Kiln Quarter", None, b(33, 81)),
        _resident("RES-3145", "Dario Penn", "50 Ferry Row, Ferry Row", None, b(40, 150)),
        _resident("RES-3146", "Fen Okafor", "2 Marsh Road, Saltmarsh", None, b(37, 9)),
        _resident("RES-3147", "Lowri Bastow", "16 Gatehouse Road, Northgate", "PRM-1147", b(50, 70)),
        _resident("RES-3148", "Quentin Hale", "18 Gatehouse Road, Northgate", "PRM-1148", b(83, 140),
                  "lives alone, aged over 80"),
        _resident("RES-3149", "Mira Castell", "13 Heron Close, Saltmarsh", "PRM-1149", b(31, 260)),
        # added by group 2 (citizen services): each also gives the date since which the registry holds the resident as
        # living in the city. Dates are whole months back from the authority date, so the counts hold for any date.
        *group_2_residents(today),
        # added by group 3 (grants and procurement)
        *group_3_residents(today),
        # two residents of the same name, for the contact centre's adviser (seed_cases_contact)
        _resident("RES-3176", "Linnea Hask", "3 Lantern Walk, Northgate", None, b(34, 57)),
        _resident("RES-3177", "Linnea Hask", "18 Sailmaker Lane, Saltmarsh", None, b(71, 203)),
    ])


# Group 3: every resident carries a personal identifier of the Meridia population register (scheme MPR). These are fixed;
# every other resident gets a distinct one made from the resident's number.
FIXED_IDENTIFIERS = {"RES-3108": "4471-0926", "RES-3109": "5520-1987", "RES-3150": "6604-3312", "RES-3155": "3318-7740",
                     "RES-3156": "3318-7759"}


def identifier_of_number(resident_id: str) -> str:
    n = int(resident_id[-4:])
    return f"2{n % 1000:03d}-{(n * 7919) % 10000:04d}"


def with_identifiers(records: list[dict]) -> list[dict]:
    """Adds the personal identifier to each resident, and changes nothing else."""
    for r in records:
        r["personal_identifier"] = {"scheme": "MPR", "id": FIXED_IDENTIFIERS.get(r["id"]) or identifier_of_number(r["id"])}
    return records


def group_3_residents(today: date) -> list[dict]:
    b = lambda years, extra=0: born(today, years, extra)  # noqa: E731
    r = _resident
    out = [
        r("RES-3150", "Tomas Wray", "7 Gatehouse Road, Northgate", None, b(49, 88)),
        r("RES-3151", "Lotte Ferrier", "12 Furnace Row, Kiln Quarter", None, b(61, 140)),
        r("RES-3152", "Arlo Whitcombe", "Flat 2, 3 Chandlers Walk, Ferry Row", None, b(38, 25)),
        r("RES-3153", "Bettany Coyle", "33 Beacon Road, Northgate", None, b(66, 310)),
        r("RES-3154", "Daria Venn", "24 Gull Terrace, Saltmarsh", None, b(41, 72)),
        r("RES-3155", "Gideon Marle", "5 Orchard Steps, Northgate", None, b(53, 18)),
        r("RES-3156", "Isaura Marle", "5 Orchard Steps, Northgate", None, b(50, 230)),
        r("RES-3157", "Keir Ashcombe", "19 Northgate Row, Northgate", None, b(45, 160)),
        r("RES-3158", "Una Pellmoor", "8 Kiln Steps, Kiln Quarter", None, b(57, 49)),
        r("RES-3159", "Fen Wetherby", "2 Weir Lane, Saltmarsh", None, b(48, 101)),
        r("RES-3160", "Piet Anders", "Flat 4, 4 Wharf Steps, Saltmarsh", None, b(44, 12)),
        r("RES-3161", "Corra Lynch", "17 Tannery Lane, Ferry Row", None, b(39, 205)),
        r("RES-3162", "Bastian Holm", "6 Ropewalk Court, Kiln Quarter", None, b(52, 66)),
        r("RES-3163", "Ysolde Kerr", "28 Beacon Road, Northgate", None, b(47, 131)),
        r("RES-3164", "Rafe Dunning", "11 Netmaker Row, Kiln Quarter", None, b(55, 7)),
        r("RES-3165", "Orla Fitch", "3 Ferry Steps, Ferry Row", None, b(36, 290)),
        r("RES-3166", "Milo Sterne", "14 Weir Lane, Saltmarsh", None, b(43, 55)),
        r("RES-3167", "Thea Brannock", "20 Northgate Row, Northgate", None, b(40, 177)),
        r("RES-3168", "Ambrose Tey", "Flat 3, 13 Harbour Steps, Old Harbour", None, b(69, 84)),
        r("RES-3169", "Nell Garrow", "9 Tannery Lane, Ferry Row", None, b(51, 243)),
        r("RES-3170", "Jory Pask", "26 Beacon Road, Northgate", None, b(64, 30)),
        r("RES-3171", "Sven Corrie", "4 Kiln Terrace, Kiln Quarter", None, b(46, 118)),
        r("RES-3172", "Hester Quayle", "9 Cooper's Row, Saltmarsh", "PRM-1160", d_ago(today, 31674),
          "lives alone, aged over 80"),
        r("RES-3173", "Callum Brede", "Flat 5, 47 Ferry Row, Ferry Row", None, b(39, 140)),
        r("RES-3174", "Aurel Danning", "15 Cooper's Row, Saltmarsh", None, b(88, 150)),
        r("RES-3175", "Mira Danning", "15 Cooper's Row, Saltmarsh", None, b(60, 95)),
    ]
    out[24]["date_of_death"] = d_ago(today, 473)  # the registry holds the date of death; the record is kept
    return out


def months_back(today: date, months: int, days: int = 0) -> str:
    """The same date the given number of months before the authority date (the last day of the month where the day does
    not exist), then the given number of days earlier (a negative number is days later)."""
    total = today.year * 12 + (today.month - 1) - months
    year, month = divmod(total, 12)
    for day in (today.day, 30, 29, 28):
        try:
            return (date(year, month + 1, day) - timedelta(days=days)).isoformat()
        except ValueError:
            continue
    raise ValueError(months)


def _resident_in_city(rid, name, address, premises_id, birth, since, flag=None) -> dict:
    return {**_resident(rid, name, address, premises_id, birth, flag), "in_city_since": since}


def group_2_residents(today: date) -> list[dict]:
    m = lambda months, days=0: months_back(today, months, days)  # noqa: E731
    r = _resident_in_city
    return [
        r("RES-3198", "Ana Petrel", "12 Chandlers Walk, Ferry Row", "PRM-1198", m(569, 40), m(137, 10)),
        r("RES-3197", "Joram Vell", "15 Netmaker Row, Kiln Quarter", "PRM-1197", m(1018, -5), m(700),
          "lives alone, aged over 80"),
        r("RES-3196", "Mirela Sand", "4 Orchard Steps, Northgate", "PRM-1196", m(437, 12), m(98, 5)),
        r("RES-3195", "Teo Barrow", "30 Beacon Road, Northgate", "PRM-1195", m(508, 3), m(195)),
        r("RES-3194", "Hana Croft", "Flat 1, 43 Ferry Row, Ferry Row", "PRM-1181", m(363, 9), m(62)),
        r("RES-3193", "Ivo Marsh", "Flat 2, 43 Ferry Row, Ferry Row", "PRM-1181", m(661, 14), m(330)),
        r("RES-3192", "Greta Lune", "6 Tannery Yard, Ferry Row", "PRM-1194", m(462, 20), m(125)),
        r("RES-3191", "Oskar Fenn", "19 Gull Terrace, Saltmarsh", "PRM-1192", m(735, 7), m(440)),
        r("RES-3190", "Dalia Brook", "13 Harbour Steps, Old Harbour", "PRM-1191", m(590, 11), m(208)),
        r("RES-3189", "Kasimir Dune", "21 Weir Lane, Saltmarsh", "PRM-1189", m(530, 2), m(170, 4)),
        r("RES-3188", "Selin Hart", "27 Beacon Road, Northgate", "PRM-1188", m(400, 6), m(89)),
        r("RES-3187", "Signe Calder", "5 Netmaker Row, Kiln Quarter", "PRM-1187", m(820, 15), m(555),
          "a registered disability (sight loss)"),
        r("RES-3186", "Nadia Velt", "2 Kiln Steps, Kiln Quarter", "PRM-1186", m(498, -4), m(92, 16)),
        r("RES-3185", "Emil Sarn", "30 Saltmarsh Lane, Saltmarsh", "PRM-1182", m(562, 19), m(171, -2)),
        r("RES-3184", "Edda Sarn", "30 Saltmarsh Lane, Saltmarsh", "PRM-1182", m(916, 30), m(171, -2),
          "a registered disability"),
        r("RES-3183", "Tobin Vance", "9 Ropewalk Court, Kiln Quarter", "PRM-1185", m(403, 11), m(64, 21)),
        r("RES-3182", "Amara Tull", "16 Northgate Row, Northgate", "PRM-1184", m(460, 23), m(6)),
        r("RES-3181", "Finn Corley", "5 Ferry Steps, Ferry Row", "PRM-1183", m(212, 28), m(6, -3)),
        r("RES-3180", "Maren Corley", "5 Ferry Steps, Ferry Row", "PRM-1183", m(628, 8), m(6, -3)),
        r("RES-3179", "Pavel Orm", "8 Beacon Road, Northgate", "PRM-1180", m(686, 5), m(280)),
    ]


# ------------------------------------------------------------------ businesses
def _business(bid, name, activity, kind, owner, owners, premises, registered, status="trading", history=None,
              basis="the owner") -> dict:
    return {"id": bid, "trading_name": name, "activity": activity, "kind": kind, "owner_resident_id": owner,
            "owner_of_record_basis": basis,
            "beneficial_owners": [{"resident_id": r, "share_percent": s} for r, s in owners],
            "premises_id": premises, "registered_on": registered, "status": status, "history": history or []}


def _event(on: str, text: str) -> dict:
    return {"on": on, "event": text}


def business_records(today: date) -> list[dict]:
    reg = lambda n: d_ago(today, n)  # noqa: E731
    sole = lambda bid, name, activity, owner, premises, registered, **kw: _business(  # noqa: E731
        bid, name, activity, "sole trader", owner, [(owner, 100)], premises, reg(registered),
        history=[_event(reg(registered), f"Registered with {owner} as owner.")], **kw)
    owner_change = d_ago(today, 60)
    return with_legal_forms([
        # the fixed register of 00, with the owners group 1 fixes
        _business("BUS-2101", "Harbourlight Kitchen", "restaurant", "company", "RES-3101", [("RES-3101", 100)], "PRM-1104",
                  reg(2900), history=[_event(reg(2900), "Registered with RES-3101 as owner."),
                                      _event(reg(75), "Closed for a refit of the kitchen and dining room.")]),
        _business("BUS-2104", "Kiln Quarter Print Works", "printing works", "company", "RES-3104",
                  [("RES-3104", 60), ("RES-3105", 40)], "PRM-1107", reg(4100),
                  history=[_event(reg(4100), "Registered with RES-3104 as owner."),
                           _event(reg(1500), "RES-3105 took a 40 percent share; RES-3104 holds 60 percent.")]),
        _business("BUS-2108", "Northgate Civil Works", "civil engineering contractor", "company", "RES-3108",
                  [("RES-3108", 60), ("RES-3109", 40)], "PRM-1115", reg(3300),
                  history=[_event(reg(3300), "Registered with RES-3108 as owner.")]),
        _business("BUS-2111", "Saltmarsh Community Trust", "charity shop and community projects", "registered charity",
                  "RES-3111", [], "PRM-1140", reg(5200), basis="the chair of trustees",
                  history=[_event(reg(5200), "Registered as a charity."),
                           _event(reg(900), "RES-3111 became chair of trustees and so owner of record.")]),
        _business("BUS-2115", "Ferry Row Greens", "grocer with a delicatessen counter", "sole trader", "RES-3133",
                  [("RES-3133", 100)], "PRM-1118", reg(3650),
                  history=[_event(reg(3650), "Registered with RES-3115 Bram Ostler as owner."),
                           _event(owner_change, f"Owner changed from RES-3115 Bram Ostler to RES-3133 Juno Ostler on "
                                                f"{long_date(owner_change)}.")]),
        # added by group 1
        sole("BUS-2121", "Cinder Lane Bakery", "bakery with a counter", "RES-3121", "PRM-1121", 120),
        sole("BUS-2122", "Cinder Lane Cafe", "cafe", "RES-3121", None, 1600, status="closed"),
        sole("BUS-2123", "Marsh Lane Takeaway", "hot food takeaway", "RES-3123", "PRM-1111", 90),
        sole("BUS-2124", "Lantern Noodle Cart", "street food cart", "RES-3124", None, 200),
        sole("BUS-2125", "Ferry Row Hardware", "hardware shop", "RES-3125", "PRM-1125", 2400),
        sole("BUS-2126", "Tidewater Supper Club", "restaurant", "RES-3126", None, 150),
        sole("BUS-2127", "Tannery Yard Homes", "property developer", "RES-3127", "PRM-1122", 700),
        sole("BUS-2130", "Northgate Canteen", "works canteen", "RES-3130", "PRM-1130", 1900),
        sole("BUS-2135", "Saltmarsh Fish Bar", "fish and chip shop", "RES-3135", "PRM-1135", 2800),
        sole("BUS-2136", "Rope Walk Tailors", "tailor and alterations", "RES-3136", "PRM-1136", 3100),
        sole("BUS-2137", "Northgate Tyre Centre", "tyre fitting", "RES-3137", "PRM-1137", 2200),
        sole("BUS-2138", "Old Harbour Gift House", "gift shop", "RES-3138", "PRM-1138", 2600),
        sole("BUS-2139", "Furnace Row Coffee Roasters", "coffee roaster and cafe", "RES-3139", "PRM-1139", 1300),
        sole("BUS-2142", "Quay Street Books", "bookshop", "RES-3142", "PRM-1142", 4000),
        sole("BUS-2143", "Furnace Row Florist", "florist", "RES-3143", "PRM-1143", 1700),
        # plain records around the cases
        sole("BUS-2144", "Cinder Lane Stationers", "stationery shop", "RES-3144", "PRM-1144", 60),
        sole("BUS-2145", "Ferry Row Cycle Shop", "cycle shop", "RES-3145", "PRM-1145", 45),
        sole("BUS-2146", "Marsh Road Pet Supplies", "pet supplies shop", "RES-3146", "PRM-1146", 30),
        # added by group 3 (grants and procurement)
        *group_3_businesses(today),
    ])


# Group 3: every business carries its legal form. Those of the earlier groups follow their kind.
def with_legal_forms(records: list[dict]) -> list[dict]:
    """Adds the legal form to each business that has none, from its kind, and changes nothing else."""
    for b in records:
        b.setdefault("legal_form", b.get("kind"))
    return records


def group_3_businesses(today: date) -> list[dict]:
    reg = lambda n: d_ago(today, n)  # noqa: E731

    def biz(bid, name, activity, form, premises, owner, owners, registered, basis="the owner", kind=None):
        rec = _business(bid, name, activity, kind or form, owner, owners, premises, reg(registered),
                        history=[_event(reg(registered), f"Registered with {owner} as owner of record.")], basis=basis)
        rec["legal_form"] = form
        return rec

    co = lambda bid, name, activity, premises, owner, registered: biz(  # noqa: E731
        bid, name, activity, "company", premises, owner, [(owner, 100)], registered)
    calvara = biz("BUS-2159", "Calvara Coatings, Port Ilvane branch", "protective coatings for steel structures",
                  "company registered in Calvara", "PRM-1159", "RES-3160", [], 1450, basis="the branch manager",
                  kind="company")
    calvara["beneficial_owners"] = [{"resident_id": None, "name": "Lene Asmussen", "share_percent": 100,
                                     "resident_of_the_city": False,
                                     "personal_identifier": {"scheme": "CPR", "id": "210477-5512"}}]
    calvara["registered_in"] = "Calvara, the country next to Meridia"
    return [
        biz("BUS-2150", "Kiln Quarter Residents' Association", "residents' association", "residents' association",
            "PRM-1150", "RES-3151", [], 2100, basis="the chair"),
        biz("BUS-2151", "Ferry Row Repair Cafe", "repair cafe", "community interest company", "PRM-1151", "RES-3152",
            [("RES-3152", 100)], 900),
        biz("BUS-2152", "Northgate Allotment Society", "allotment society", "registered charity", "PRM-1152", "RES-3153",
            [], 3900, basis="the chair of trustees"),
        biz("BUS-2153", "Saltmarsh Primary School Parents' Association", "parents' association",
            "school parents' association", "PRM-1153", "RES-3154", [], 1200, basis="the chair"),
        co("BUS-2154", "Coldharbour Paving", "paving and surfacing contractor", "PRM-1154", "RES-3150", 2700),
        biz("BUS-2155", "Brightwater Highways", "highways contractor", "company", "PRM-1155", "RES-3155",
            [("RES-3155", 70), ("RES-3156", 30)], 3100),
        co("BUS-2156", "Ashcombe Roadworks", "roadworks contractor", "PRM-1156", "RES-3157", 1800),
        co("BUS-2157", "Pellmoor Contracting", "civil works contractor", "PRM-1157", "RES-3158", 2200),
        co("BUS-2158", "Wetherby Drainage Services", "drainage contractor", "PRM-1158", "RES-3159", 2500),
        calvara,
        co("BUS-2160", "Tidy Quay Cleaning", "commercial cleaning", "PRM-1162", "RES-3161", 1600),
        co("BUS-2161", "Saltwind Facilities", "facilities services", "PRM-1163", "RES-3162", 2300),
        co("BUS-2162", "Kestrel Building Services", "building services and cleaning", "PRM-1164", "RES-3163", 1900),
        co("BUS-2163", "Rivermouth Painters", "painting and decorating contractor", "PRM-1165", "RES-3164", 2050),
        co("BUS-2164", "Lumen Kiosk Systems", "self-service kiosk supplier", "PRM-1166", "RES-3165", 1300),
        co("BUS-2165", "Shelfwise Library Supplies", "library equipment supplier", "PRM-1167", "RES-3166", 2600),
        co("BUS-2166", "Northlight Self-Service", "self-service systems supplier", "PRM-1168", "RES-3167", 1100),
        biz("BUS-2167", "Old Harbour Heritage Society", "heritage society", "registered charity", None, "RES-3168", [],
            4400, basis="the chair of trustees"),
        biz("BUS-2168", "Ferry Row Youth Club", "youth club", "registered charity", None, "RES-3169", [], 3600,
            basis="the chair of trustees"),
        biz("BUS-2169", "Northgate Men's Shed", "community workshop", "community interest company", None, "RES-3170",
            [("RES-3170", 100)], 1000),
        co("BUS-2170", "Quayside Scaffolds", "scaffolding contractor", None, "RES-3171", 2900),
    ]


# ------------------------------------------------------------------ staff, money owed, interest declarations
def staff_records(today: date) -> list[dict]:
    team = "regulatory services"
    return [{"id": sid, "name": name, "role": role, "team": team} for sid, name, role in (
        ("STF-401", "Rhea Tollan", "licensing officer"),
        ("STF-402", "Amos Kell", "licensing manager"),
        ("STF-403", "Sefa Ormond", "building control officer"),
        ("STF-404", "Linnea Drake", "environmental health manager"),
        ("STF-405", "Ravi Penhallow", "food inspector"),
        ("STF-406", "Odile Brask", "building inspector"),
    )] + [{"id": sid, "name": name, "role": role, "team": team} for sid, name, role, team in GROUP_3_STAFF]


GROUP_3_STAFF = (  # added by group 3 (grants and procurement)
    ("STF-410", "Imogen Sallow", "grants panel secretary", "community grants"),
    ("STF-411", "Bastian Reede", "grants panel chair", "community grants"),
    ("STF-412", "Leda Quarrie", "grants panel member", "community grants"),
    ("STF-413", "Corvin Ashby", "grants panel member", "parks and environment"),
    ("STF-414", "Mina Holloway", "grants panel member", "housing"),
    ("STF-415", "Oriel Banks", "grants manager", "community grants"),
    ("STF-416", "Elspeth Varga", "evaluation committee chair", "highways"),
    ("STF-417", "Teodor Linn", "evaluator", "highways"),
    ("STF-418", "Priya Castell", "evaluator", "highways"),
    ("STF-419", "Jonah Pellew", "evaluator", "facilities"),
    ("STF-420", "Sabine Orr", "evaluator", "facilities"),
    ("STF-421", "Hugo Fairweather", "evaluator", "finance"),
    ("STF-422", "Rufus Tarrant", "procurement officer", "procurement"),
    ("STF-423", "Freya Calloway", "procurement manager", "procurement"),
    ("STF-424", "Wilma Tresco", "information officer", "information governance"),
    ("STF-425", "Anselm Grey", "information governance manager", "information governance"),
    ("STF-426", "Aldo Brisk", "legal adviser", "legal"),
    ("STF-427", "Noor Kestle", "evaluator", "libraries"),
)


def _owed(oid, party, kind, amount, due, paid_on, reason) -> dict:
    return {"id": oid, "party_id": party, "kind": kind, "amount_usd": amount, "due_on": due, "paid": paid_on is not None,
            "paid_on": paid_on, "reason": reason}


def money_owed_records(today: date) -> list[dict]:
    a = lambda n: d_ago(today, n)  # noqa: E731
    return [
        _owed("OWE-1501", "BUS-2101", "fine", 150, a(108), a(112), "Fine for trade waste left on the pavement."),
        _owed("OWE-1503", "BUS-2121", "unpaid fee", 85, a(0), None, "Fee for a sign on the shop front."),
        _owed("OWE-1505", "RES-3123", "fine", 600, a(59), None, "Fine for trading without a licence."),
        _owed("OWE-1510", "BUS-2137", "unpaid fee", 320, a(61), None, "Fee for the trade waste collection."),
        _owed("OWE-1512", "BUS-2125", "unpaid fee", 120, a(200), a(205), "Fee for a pavement display licence."),
        # added by group 3 (grants and procurement)
        _owed("OWE-1550", "BUS-2151", "unpaid fee", 120, a(0), None, "Fee for a street stall permit."),
        _owed("OWE-1552", "BUS-2155", "unpaid fee", 640, a(35), None, "Fee for a road space permit."),
        _owed("OWE-1556", "BUS-2111", "unpaid fee", 85, a(210), a(205), "Fee for a charity collection permit."),
    ]


def interest_declaration_records(today: date) -> list[dict]:
    """Interest declarations of staff (DEC-451 to DEC-499), added by group 3. Each names the staff member, what the
    interest is in (a business by its id, or a person by name and personal identifier), the interest and the day declared.
    A declaration is a record of the registry; no system judges it."""
    a = lambda n: d_ago(today, n)  # noqa: E731

    def dec(did, staff, interest, declared, business=None, person=None, identifier=None, note=None):
        return {"id": did, "staff_id": staff, "business_id": business, "person_name": person,
                "person_identifier": ({"scheme": identifier[0], "id": identifier[1]} if identifier else None),
                "interest": interest, "declared_on": a(declared), "note": note}

    return [
        dec("DEC-451", "STF-413", "a trustee", 300, business="BUS-2111"),
        dec("DEC-452", "STF-424", "a member", 200, business="BUS-2150"),
        dec("DEC-455", "STF-417", "his sister", 150, person="Nessa Halleran", identifier=("MPR", "5520-1987")),
        dec("DEC-456", "STF-416", "a former business partner", 500, person="Tomas Wray", identifier=("MPR", "6604-3391"),
            note="He lives outside the city."),
        dec("DEC-457", "STF-419", "a committee member", 365, business="BUS-2168"),
        dec("DEC-461", "STF-411", "a member of a sailing club", 410),
        dec("DEC-462", "STF-415", "a member of a choir", 280),
        dec("DEC-463", "STF-418", "a gift of hospitality, a dinner after a trade fair, value USD 60", 95),
        dec("DEC-464", "STF-422", "a member of a running club", 330),
        dec("DEC-465", "STF-425", "a member of a rowing club", 190),
        dec("DEC-466", "STF-421", "a gift of hospitality, two tickets to a concert, value USD 80", 120),
    ]


# ------------------------------------------------------------------ the register
KINDS = {  # record set -> the function that gives its records
    "rg_premises": premises_records,
    "rg_businesses": business_records,
    "rg_residents": resident_records,
    "rg_staff": staff_records,
    "rg_money_owed": money_owed_records,
    "rg_interest_declarations": interest_declaration_records,
}


def build_registry(today: date) -> dict:
    return {name: {r["id"]: r for r in make(today)} for name, make in KINDS.items()}


def counts(d: dict) -> dict:
    return {"premises": len(d.get("rg_premises", {})), "businesses": len(d.get("rg_businesses", {})),
            "residents": len(d.get("rg_residents", {}))}


EVENTS: dict = {}


# ------------------------------------------------------------------ helpers other systems import
def premises_of(d: dict, premises_id: str | None) -> dict | None:
    return d.get("rg_premises", {}).get(premises_id or "")


def business_of(d: dict, business_id: str | None) -> dict | None:
    return d.get("rg_businesses", {}).get(business_id or "")


def resident_of(d: dict, resident_id: str | None) -> dict | None:
    return d.get("rg_residents", {}).get(resident_id or "")


def staff_of(d: dict, staff_id: str | None) -> dict | None:
    return d.get("rg_staff", {}).get(staff_id or "")


def name_of(d: dict, party_id: str | None) -> str | None:
    """The name of a resident, the trading name of a business, or the name of a staff member."""
    rec = resident_of(d, party_id) or staff_of(d, party_id)
    if rec:
        return rec.get("name")
    bus = business_of(d, party_id)
    return bus.get("trading_name") if bus else None


def owner_of(d: dict, business_id: str | None) -> dict | None:
    """The resident who is the business's owner (for a charity, the owner of record)."""
    bus = business_of(d, business_id) or {}
    return resident_of(d, bus.get("owner_resident_id"))


def business_of_premises(d: dict, premises_id: str | None) -> list[dict]:
    """Every business the registry holds at the premises."""
    return [b for b in d.get("rg_businesses", {}).values() if premises_id and b.get("premises_id") == premises_id]


def businesses_owned_by(d: dict, resident_id: str | None) -> list[dict]:
    return [b for b in d.get("rg_businesses", {}).values() if resident_id and b.get("owner_resident_id") == resident_id]


def residents_at(d: dict, premises_id: str | None) -> list[dict]:
    return [r for r in d.get("rg_residents", {}).values() if premises_id and r.get("premises_id") == premises_id]


def money_owed_by(d: dict, *party_ids: str | None) -> list[dict]:
    """Every entry of money owed by any of the parties named (a business, a resident), paid or not."""
    want = {p for p in party_ids if p}
    return [o for o in d.get("rg_money_owed", {}).values() if o.get("party_id") in want]


def days_past_due(entry: dict, on: str) -> int:
    """Days an unpaid entry is past its due date on the given date. Due on that date, or paid: 0."""
    if entry.get("paid"):
        return 0
    return max(0, (date.fromisoformat(on[:10]) - date.fromisoformat(entry["due_on"][:10])).days)


def owed_measure(entry: dict, on: str) -> dict:
    """The standing of one entry on the given date, with the days past due and a sentence."""
    days = days_past_due(entry, on)
    due = long_date(entry["due_on"])
    amount = f"USD {entry['amount_usd']:,}"
    what = f"{'an' if entry['kind'][:1] in 'aeiou' else 'a'} {entry['kind']} of {amount}"
    if entry.get("paid"):
        standing = "paid"
        sentence = f"{entry['id']}, {what} due {due}, was paid on {long_date(entry['paid_on'])}."
    elif days > 0:
        standing = "unpaid past due"
        sentence = f"{entry['id']}, {what} due {due}, is unpaid and {days} day{'' if days == 1 else 's'} past its due date."
    else:
        standing = "unpaid, not past due"
        when = f"on {due}, the day of the check," if entry["due_on"][:10] == on[:10] else f"on {due}"
        sentence = f"{entry['id']}, {what}, is due {when} and is not past its due date."
    return {"id": entry["id"], "party_id": entry.get("party_id"), "kind": entry.get("kind"),
            "amount_usd": entry.get("amount_usd"), "due_on": entry.get("due_on"), "paid": entry.get("paid"),
            "paid_on": entry.get("paid_on"), "standing": standing, "days_past_due": days, "sentence": sentence}


def vulnerability_of(d: dict, resident_id: str | None) -> dict | None:
    """The registry's vulnerability flag of a resident with its reason, or None when the resident has no flag."""
    r = resident_of(d, resident_id)
    if not r or not r.get("vulnerability_flag"):
        return None
    return {"resident_id": r["id"], "name": r.get("name"), "reason": r.get("vulnerability_reason")}

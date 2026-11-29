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
    ]


# ------------------------------------------------------------------ residents
def _resident(rid, name, address, premises_id, birth, flag=None) -> dict:
    return {"id": rid, "name": name, "address": address, "premises_id": premises_id, "date_of_birth": birth,
            "vulnerability_flag": flag is not None, "vulnerability_reason": flag}


def resident_records(today: date) -> list[dict]:
    b = lambda years, extra=0: born(today, years, extra)  # noqa: E731
    return [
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
    return [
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
    )]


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
    ]


def interest_declaration_records(today: date) -> list[dict]:
    """Interest declarations of staff (DEC-451 to DEC-499). Group 3 adds them here."""
    return []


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

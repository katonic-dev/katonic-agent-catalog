"""Seed of the ERP: the company's master data every other system reads, and the production records each agent adds.

The master data is fixed: the two plants, their lines and work centres, the people with their role and skills, the
items, the suppliers and the customers. Every other system reads it and none changes it. The helpers at the end
(plant_of, line_of, person_of, item_of, supplier_of, name_of, who) are what the other systems import. Each reads with
.get, so it works while a record set is empty.

Every date is built from the company date: nothing here is a fixed date.
"""

from __future__ import annotations

from datetime import date

from .seed_erp_alternates import alternate_proposed, build_alternates
from .seed_erp_bom import build_bom, engineering_change_raised, extra_orders
from .seed_erp_decisions import EVENTS as DECISION_EVENTS, build_decisions
from .seed_erp_exceptions import build_exceptions
from .seed_erp_late import build_late
from .seed_erp_variance import build_variance, order_completed
from .seed_erp_planning import build_planning
from .seed_erp_readiness import build_readiness, order_planned

PLANTS = [
    # id, name, town
    ("PLT-1", "Ostler Lane Works", "Tallowby"),
    ("PLT-2", "Fenmarch Works", "Marlow Reach"),
]
LINES = [
    # id, name, plant
    ("LN-11", "Housing machining line", "PLT-1"),
    ("LN-12", "Pump assembly line", "PLT-1"),
    ("LN-13", "Test and paint line", "PLT-1"),
    ("LN-21", "Seal compound and moulding line", "PLT-2"),
    ("LN-22", "Valve assembly line", "PLT-2"),
]
WORK_CENTRES = [
    # id, name, line
    ("WC-111", "CNC lathe cell", "LN-11"),
    ("WC-112", "Horizontal machining centre", "LN-11"),
    ("WC-121", "Pump assembly bench", "LN-12"),
    ("WC-122", "Pump test rig", "LN-13"),
    ("WC-131", "Paint booth", "LN-13"),
    ("WC-211", "Compound mixer", "LN-21"),
    ("WC-212", "Moulding press", "LN-21"),
    ("WC-221", "Valve assembly bench", "LN-22"),
]
# Skills a person holds, by the operation they qualify for: turning, milling, pump assembly, pump testing, painting,
# compound mixing, moulding, valve assembly.
PEOPLE = [
    # id, name, role, plant, skills
    ("EMP-401", "Odette Varnell", "production planner", "PLT-1", ()),
    ("EMP-402", "Casper Huld", "production planner", "PLT-2", ()),
    ("EMP-403", "Ilse Brandow", "shift supervisor", "PLT-1", ()),
    ("EMP-404", "Tomasz Rell", "shift supervisor", "PLT-1", ()),
    ("EMP-405", "Wynne Okoro", "shift supervisor", "PLT-2", ()),
    ("EMP-406", "Halvard Penn", "quality engineer", "PLT-1", ()),
    ("EMP-407", "Saskia Drey", "quality engineer", "PLT-2", ()),
    ("EMP-408", "Lucan Merriweather", "supplier quality engineer", "PLT-1", ()),
    ("EMP-409", "Brigid Folau", "maintenance planner", "PLT-1", ()),
    ("EMP-410", "Anders Kell", "maintenance technician", "PLT-1", ("maintenance",)),
    ("EMP-411", "Petra Galloway", "safety manager", "PLT-1", ()),
    ("EMP-412", "Remy Castellane", "warranty administrator", "PLT-1", ()),
    ("EMP-413", "Ines Achterberg", "quality assurance reviewer", "PLT-2", ()),
    ("EMP-414", "Gideon Strand", "production manager", "PLT-1", ()),
    ("EMP-415", "Maren Ostby", "quality manager", "PLT-1", ()),
    ("EMP-416", "Felix Tarrant", "change board chair", "PLT-1", ()),
    ("EMP-420", "Jonah Pike", "operator", "PLT-1", ("turning",)),
    ("EMP-421", "Della Morrow", "operator", "PLT-1", ("turning", "milling")),
    ("EMP-422", "Rafe Sotherby", "operator", "PLT-1", ("milling",)),
    ("EMP-423", "Kit Amundsen", "operator", "PLT-1", ("pump assembly",)),
    ("EMP-424", "Noor Hadley", "operator", "PLT-1", ("pump assembly", "pump testing")),
    ("EMP-425", "Elio Brand", "operator", "PLT-1", ("pump testing", "painting")),
    ("EMP-426", "Sunniva Lake", "operator", "PLT-1", ("painting",)),
    ("EMP-427", "Bram Tulley", "operator", "PLT-2", ("compound mixing",)),
    ("EMP-428", "Oona Petch", "operator", "PLT-2", ("compound mixing", "moulding")),
    ("EMP-429", "Idris Vale", "operator", "PLT-2", ("moulding",)),
    ("EMP-430", "Tamsin Royle", "operator", "PLT-2", ("valve assembly",)),
    ("EMP-431", "Wilhelm Arno", "operator", "PLT-2", ("valve assembly",)),
]
ITEMS = [
    # id, name, kind (finished, made, bought, batch), unit
    ("ITM-1001", "CP-40 centrifugal pump", "finished", "each"),
    ("ITM-1002", "CP-65 centrifugal pump", "finished", "each"),
    ("ITM-1003", "GV-50 gate valve", "finished", "each"),
    ("ITM-2201", "CP-40 pump housing", "made", "each"),
    ("ITM-2202", "CP-40 impeller", "bought", "each"),
    ("ITM-2203", "CP-40 drive shaft", "made", "each"),
    ("ITM-2204", "Mechanical seal, 32 mm", "bought", "each"),
    ("ITM-2205", "Deep groove bearing, 6206", "bought", "each"),
    ("ITM-2206", "Housing bolt set, M12", "bought", "set"),
    ("ITM-2207", "Casing gasket, CP-40", "bought", "each"),
    ("ITM-2208", "Casing gasket, CP-40, graphite", "bought", "each"),
    ("ITM-2209", "Shaft sleeve, CP-40", "bought", "each"),
    ("ITM-2211", "CP-65 pump housing", "made", "each"),
    ("ITM-2212", "CP-65 impeller", "bought", "each"),
    ("ITM-2213", "CP-65 drive shaft", "made", "each"),
    ("ITM-2214", "Mechanical seal, 45 mm", "bought", "each"),
    ("ITM-2215", "Mechanical seal, 45 mm, silicon carbide", "bought", "each"),
    ("ITM-2221", "GV-50 valve body", "bought", "each"),
    ("ITM-2222", "GV-50 gate and stem", "bought", "each"),
    ("ITM-2223", "GV-50 stem seal ring", "made", "each"),
    ("ITM-2224", "Handwheel, 200 mm", "bought", "each"),
    ("ITM-2301", "Seal compound SC-7", "batch", "kg"),
    ("ITM-2311", "Bar stock, 316 stainless, 60 mm", "bought", "m"),
    ("ITM-2312", "Housing casting, CP-40, grey iron", "bought", "each"),
    ("ITM-2313", "Housing casting, CP-65, grey iron", "bought", "each"),
]
SUPPLIERS = [
    # id, name, what they supply
    ("SUP-3101", "Corrowdale Castings", "housing castings"),
    ("SUP-3102", "Pellbrook Bearings", "bearings"),
    ("SUP-3103", "Harrowgate Seal Works", "mechanical seals"),
    ("SUP-3104", "Ilvane Fasteners", "bolt sets and fasteners"),
    ("SUP-3105", "Quarrendon Impellers", "impellers"),
    ("SUP-3106", "Tallowby Bar and Tube", "bar stock"),
]
CUSTOMERS = [
    # id, name
    ("CUS-5101", "Marlow Reach Water"),
    ("CUS-5102", "Port Ilvane Process Plants"),
    ("CUS-5103", "Brackwater Irrigation Co-operative"),
    ("CUS-5104", "Northgate Building Services"),
]


def _keyed(records: list[dict]) -> dict:
    return {r["id"]: r for r in records}


def master_records(today: date) -> dict:
    return {
        "erp_plants": _keyed([{"id": i, "name": n, "town": t} for i, n, t in PLANTS]),
        "erp_lines": _keyed([{"id": i, "name": n, "plant_id": p} for i, n, p in LINES]),
        "erp_work_centres": _keyed([{"id": i, "name": n, "line_id": ln} for i, n, ln in WORK_CENTRES]),
        "erp_people": _keyed([{"id": i, "name": n, "role": r, "plant_id": p, "skills": list(s)} for i, n, r, p, s in PEOPLE]),
        "erp_items": _keyed([{"id": i, "name": n, "kind": k, "unit": u} for i, n, k, u in ITEMS]),
        "erp_suppliers": _keyed([{"id": i, "name": n, "supplies": s} for i, n, s in SUPPLIERS]),
        "erp_customers": _keyed([{"id": i, "name": n} for i, n in CUSTOMERS]),
    }


# Each agent's seed adds its own record sets to the ERP here: a function of the company date that gives a dict of sets.
PARTS: list = [build_readiness, build_bom, build_planning, build_late, build_exceptions, build_variance, build_alternates,
               build_decisions]


def build_erp(today: date) -> dict:
    data = master_records(today)
    for part in PARTS:
        for name, records in part(today).items():  # a later part may add records to a set an earlier part made
            data.setdefault(name, {}).update(records)
    for o in extra_orders(today):
        data["erp_production_orders"][o["id"]] = o
    return data


def counts(d: dict) -> dict:
    return {"items in the item master": len(d.get("erp_items", {})),
            "people in the register": len(d.get("erp_people", {})),
            "production orders planned": sum(1 for o in d.get("erp_production_orders", {}).values() if o["status"] == "planned")}


EVENTS: dict = {"order-planned": order_planned, "engineering-change-raised": engineering_change_raised,
                "production-order-completed": order_completed, "alternate-component-proposed": alternate_proposed,
                **DECISION_EVENTS}


# ------------------------------------------------------------------ helpers other systems import
MASTER_SETS = ("erp_plants", "erp_lines", "erp_work_centres", "erp_people", "erp_items", "erp_suppliers", "erp_customers")


def _of(d: dict, name: str, any_id: str | None) -> dict | None:
    return d.get(name, {}).get((any_id or "").strip().upper())


def plant_of(d, x):
    return _of(d, "erp_plants", x)


def line_of(d, x):
    return _of(d, "erp_lines", x)


def work_centre_of(d, x):
    return _of(d, "erp_work_centres", x)


def person_of(d, x):
    return _of(d, "erp_people", x)


def item_of(d, x):
    return _of(d, "erp_items", x)


def supplier_of(d, x):
    return _of(d, "erp_suppliers", x)


def customer_of(d, x):
    return _of(d, "erp_customers", x)


def name_of(d: dict, any_id: str | None) -> str | None:
    """The name of any master record, or None when the ERP holds no such id."""
    for name in MASTER_SETS:
        rec = _of(d, name, any_id)
        if rec:
            return rec.get("name")
    return None


def who(d: dict, any_id: str | None) -> str:
    """An id with its name: EMP-403 Ilse Brandow. "not recorded" when there is no id."""
    if not any_id:
        return "not recorded"
    name = name_of(d, any_id)
    return f"{any_id} {name}" if name else any_id

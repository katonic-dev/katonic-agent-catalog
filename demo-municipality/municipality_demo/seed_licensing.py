"""Seed of the licensing system, part 1: business licence applications and the licence rules LR-1 to LR-9.

The system is built in four parts, each with its own seed: this one (licence applications), seed_licensing_permits
(building permit applications and the building rules), seed_licensing_inspections (inspection reports and the inspection
standard) and seed_licensing_renewals (licences and the renewal rules). build_licensing merges the four.

An application gives the business, the applicant, the licence kind, the activity, the premises, the floor area, the fee
paid and each document with its expiry date. The system measures each rule. Nothing here grants, refuses or conditions a
licence.
"""

from __future__ import annotations

from datetime import date

from . import (seed_licensing_enforcement, seed_licensing_inspections, seed_licensing_permits, seed_licensing_renewals,
               seed_licensing_drawings, seed_licensing_due, seed_licensing_premises, seed_licensing_visits)
from .seed_common import d_ago, long_date

FOOD, TRADING, INDUSTRIAL = "food business licence", "general trading licence", "light industrial licence"
KINDS = (FOOD, TRADING, INDUSTRIAL)

ID_DOC, LEASE, INSURANCE = "proof of identity of the owner", "lease or title", "public liability insurance"
HYGIENE, PLAN, WASTE = "food hygiene certificate of the person in charge", "floor plan", "waste disposal contract"
REQUIRED_DOCUMENTS = {FOOD: [ID_DOC, LEASE, INSURANCE, HYGIENE, PLAN], TRADING: [ID_DOC, LEASE, INSURANCE, PLAN],
                      INDUSTRIAL: [ID_DOC, LEASE, INSURANCE, WASTE]}
ZONES_ALLOWED = {FOOD: ["commercial", "mixed use"], TRADING: ["commercial", "mixed use"],
                 INDUSTRIAL: ["commercial", "industrial"]}
# (band, upper limit in square metres or None, fee) for each kind
FEE_BANDS = {FOOD: [("up to 100 square metres", 100, 420), ("101 to 250 square metres", 250, 640), ("over 250 square metres", None, 980)],
             TRADING: [("up to 100 square metres", 100, 260), ("101 to 250 square metres", 250, 380), ("over 250 square metres", None, 560)],
             INDUSTRIAL: [("any floor area", None, 750)]}

LICENCE_RULES = [
    ("LR-1", "Documents held and in date",
     "Every document the licence kind requires is held, and each document with an expiry date is in date on the day of the "
     "check. A document whose expiry date is the day of the check is in date. A food business licence needs: proof of "
     "identity of the owner, the lease or title, public liability insurance, the food hygiene certificate of the person in "
     "charge, a floor plan. A general trading licence needs the first three and a floor plan. A light industrial licence "
     "needs the first three and a waste disposal contract."),
    ("LR-2", "The zone allows the activity",
     "The premises' zone allows the activity. Food business: commercial or mixed use. General trading: commercial or mixed "
     "use. Light industrial: commercial or industrial."),
    ("LR-3", "Heritage consent", "Premises in the heritage area hold a heritage consent for the use applied for."),
    ("LR-4", "The applicant is the owner", "The applicant named on the application is the business's owner in the registry."),
    ("LR-5", "No money owed past due",
     "No money owed to the authority by the business or by its owner is unpaid past its due date. A debt due on the day of "
     "the check is not past its due date."),
    ("LR-6", "No revocation in 24 months",
     "No licence held by the owner, for any business, was revoked in the 24 months up to the day of the check. A revocation "
     "counts when it is on or after the same date 24 months before."),
    ("LR-7", "A passed inspection in 12 months",
     "A food business has a passed inspection of its premises in the 12 months up to the day of the check, counted the same "
     "way as LR-6."),
    ("LR-8", "The fee",
     "The fee paid equals the fee table's fee for the kind and the floor area. Food business: up to 100 square metres USD "
     "420; 101 to 250 USD 640; over 250 USD 980. General trading: USD 260, USD 380, USD 560 in the same bands. Light "
     "industrial: USD 750 at any area."),
    ("LR-9", "The premises", "The premises named on the application are the business's premises in the registry."),
]


# What a document must show to count as held for LR-1. A document that does not show it is not held.
DOCUMENTS_MUST_SHOW = {
    ID_DOC: "The owner's name as the registry holds it, and a date of expiry that is not before the day of the check.",
    LEASE: ("The business or its owner as tenant (or, for a title, as owner); the premises applied for; a term that has "
            "not ended before the day of the check; and a permitted use that allows the activity applied for."),
    INSURANCE: ("The business or its owner as the insured; the premises applied for (or, where the application names no "
                "premises, the place it names); and a period of cover that has not ended before the day of the check."),
    HYGIENE: "The owner as the person in charge, and a date the certificate is valid until that is not before the day of the check.",
    PLAN: "The premises applied for, and a schedule of the areas of the rooms with a stated total.",
    WASTE: ("The business or its owner as the customer, the premises applied for as the collection address, and a "
            "contract period that has not ended before the day of the check."),
}
FLOOR_AREA_NOTE = ("LR-8 reads the floor area of the application form and of the floor plan: the plan's stated total and "
                   "its rooms added up. Where those figures fall in different fee bands, LR-8 stands as disagree with each "
                   "figure and its fee, and neither is chosen. In the same band, the fee of that band is the fee.")


def fee_for(kind: str, area) -> tuple[str, int] | None:
    """The fee table's band and fee for a kind and a floor area, or None when the table has no such kind."""
    bands = FEE_BANDS.get(kind)
    if not bands or area is None:
        return None
    for band, limit, fee in bands:
        if limit is None or area <= limit:
            return band, fee
    return None


def _doc(name, expires=None, reference="", **figures) -> dict:
    return {"document": name, "held": True, "expires_on": expires, "reference": reference, **figures}


def _application(today, aid, *, submitted, business, applicant, kind, activity, premises, area, fee, documents,
                 premises_described=None, applicant_says="") -> dict:
    return {"id": aid, "status": "awaiting check", "submitted_on": d_ago(today, submitted), "business_id": business,
            "applicant_resident_id": applicant, "licence_kind": kind, "activity": activity, "premises_id": premises,
            "premises_described": premises_described, "floor_area_sqm": area, "fee_paid_usd": fee,
            "documents": documents, "applicant_says": applicant_says}


def _all_docs(today, kind, *, area=None, hygiene_expires=None) -> list[dict]:
    a = lambda n: d_ago(today, n)  # noqa: E731
    out = [_doc(ID_DOC, a(-900), "identity card"), _doc(LEASE, a(-1500), "lease of the premises"),
           _doc(INSURANCE, a(-200), "public liability policy")]
    if kind == FOOD:
        out.append(_doc(HYGIENE, hygiene_expires or a(-400), "food hygiene certificate, level 2"))
    if kind in (FOOD, TRADING):
        out.append(_doc(PLAN, None, "floor plan of the premises", floor_area_sqm=area))
    if kind == INDUSTRIAL:
        out.append(_doc(WASTE, a(-300), "trade waste contract"))
    return out


def licence_application_records(today: date) -> list[dict]:
    a = lambda n: d_ago(today, n)  # noqa: E731
    return [
        _application(today, "LAP-5101", submitted=6, business="BUS-2101", applicant="RES-3101", kind=FOOD,
                     activity="restaurant", premises="PRM-1104", area=180, fee=640,
                     documents=_all_docs(today, FOOD, area=180, hygiene_expires=a(18)),
                     applicant_says="Harbourlight Kitchen reopens after a refit of the kitchen and dining room."),
        _application(today, "LAP-5102", submitted=5, business="BUS-2121", applicant="RES-3121", kind=FOOD,
                     activity="bakery with a counter", premises="PRM-1121", area=90, fee=420,
                     documents=_all_docs(today, FOOD, area=90),
                     applicant_says="A bakery selling bread and cakes over the counter."),
        _application(today, "LAP-5103", submitted=5, business="BUS-2123", applicant="RES-3123", kind=FOOD,
                     activity="hot food takeaway", premises="PRM-1111", area=60, fee=420,
                     documents=_all_docs(today, FOOD, area=60),
                     applicant_says="A takeaway serving fried fish and chips in the evening."),
        _application(today, "LAP-5104", submitted=4, business="BUS-2125", applicant="RES-3125", kind=TRADING,
                     activity="hardware shop", premises="PRM-1125", area=240, fee=380,
                     documents=_all_docs(today, TRADING, area=262),
                     applicant_says="The shop has taken the back store into the sales floor."),
        _application(today, "LAP-5105", submitted=3, business="BUS-2124", applicant="RES-3124",
                     kind="market stall food licence", activity="street food cart", premises=None, area=None, fee=150,
                     premises_described="a stall at the Ferry Row street market",
                     documents=[_doc(ID_DOC, a(-700), "identity card"), _doc(INSURANCE, a(-150), "public liability policy"),
                                _doc(HYGIENE, a(-500), "food hygiene certificate, level 2")],
                     applicant_says="A noodle cart for the street market on Ferry Row."),
        # plain records around the cases: general trading, every rule met
        _application(today, "LAP-5110", submitted=40, business="BUS-2144", applicant="RES-3144", kind=TRADING,
                     activity="stationery shop", premises="PRM-1144", area=70, fee=260,
                     documents=_all_docs(today, TRADING, area=70), applicant_says="A stationery shop."),
        _application(today, "LAP-5111", submitted=35, business="BUS-2145", applicant="RES-3145", kind=TRADING,
                     activity="cycle shop", premises="PRM-1145", area=130, fee=380,
                     documents=_all_docs(today, TRADING, area=130), applicant_says="A cycle shop with a repair bench."),
        _application(today, "LAP-5112", submitted=30, business="BUS-2146", applicant="RES-3146", kind=TRADING,
                     activity="pet supplies shop", premises="PRM-1146", area=95, fee=260,
                     documents=_all_docs(today, TRADING, area=95), applicant_says="A pet supplies shop."),
        # what only a reader finds: the fields of each are in order, so the measured read meets every rule; the words of
        # one document are not (seed_licensing_documents writes them, and keeps the reader's right answer)
        _application(today, "LAP-5121", submitted=2, business="BUS-2160", applicant="RES-3161", kind=INDUSTRIAL,
                     activity="cleaning depot with a chemical store", premises="PRM-1162", area=210, fee=750,
                     documents=_all_docs(today, INDUSTRIAL),
                     applicant_says="A depot for our cleaning vans, with a locked store for cleaning chemicals."),
        _application(today, "LAP-5122", submitted=2, business="BUS-2139", applicant="RES-3139", kind=FOOD,
                     activity="coffee roaster and cafe", premises="PRM-1139", area=140, fee=640,
                     documents=_all_docs(today, FOOD, area=140),
                     applicant_says="The roastery's licence ran out, so this is a new application for the roastery and "
                                    "its cafe."),
        _application(today, "LAP-5123", submitted=1, business="BUS-2150", applicant="RES-3151", kind=TRADING,
                     activity="community shop for second-hand goods", premises="PRM-1150", area=96, fee=260,
                     documents=_all_docs(today, TRADING, area=96),
                     applicant_says="A shop in the side rooms of the community hall, run by volunteers."),
        _application(today, "LAP-5124", submitted=1, business="BUS-2151", applicant="RES-3152", kind=TRADING,
                     activity="repair cafe with sales of refurbished goods", premises="PRM-1151", area=75, fee=260,
                     documents=_all_docs(today, TRADING, area=75),
                     applicant_says="We sell the lamps, radios and bicycles our volunteers have repaired."),
    ]


def build_licensing(today: date) -> dict:
    own = {"lc_licence_applications": {r["id"]: r for r in licence_application_records(today)},
           "lc_licence_rules": {i: {"id": i, "title": t, "rule": text} for i, t, text in LICENCE_RULES}}
    for part in (seed_licensing_permits.build_permits(today), seed_licensing_inspections.build_inspections(today),
                 seed_licensing_renewals.build_renewals(today), seed_licensing_enforcement.build_enforcement(today),
                 seed_licensing_visits.build_visits(today), seed_licensing_drawings.build_drawings(today),
                 seed_licensing_due.build_due(today), seed_licensing_premises.build_premises(today)):
        own.update(part)
    from .seed_licensing_preapp import build_preapp; own.update(build_preapp(today))  # noqa: E702 (reads this module)
    from .seed_licensing_setup import build_setup; own.update(build_setup(today))  # noqa: E702 (reads this module)
    return own


def counts(d: dict) -> dict:
    out = {"licence applications awaiting check": sum(
        1 for a in d.get("lc_licence_applications", {}).values() if a.get("status") == "awaiting check")}
    for part in (seed_licensing_permits, seed_licensing_inspections, seed_licensing_renewals, seed_licensing_enforcement,
                 seed_licensing_visits):
        out.update(part.counts(d))
    return out


# ------------------------------------------------------------------ arrivals
_TEMPLATES = [  # business, applicant, kind, activity, premises, area, fee, what the applicant says
    ("BUS-2144", "RES-3144", FOOD, "cafe counter", "PRM-1144", 95, 420, "A cafe counter at the front of the stationery shop."),
    ("BUS-2146", "RES-3146", INDUSTRIAL, "pet food packing room", "PRM-1146", 120, 750, "A room at the back for packing pet food."),
    ("BUS-2145", "RES-3145", FOOD, "juice bar", "PRM-1145", 60, 640, "A juice bar beside the cycle shop's repair bench."),
]


def _new_application(store, n: int) -> tuple[str, str]:
    today = store.settings.municipality_today
    business, applicant, kind, activity, premises, area, fee, says = _TEMPLATES[n % len(_TEMPLATES)]
    apps = store.data.setdefault("lc_licence_applications", {})
    aid = store.next_free("licence_application", 5151, apps, lambda k: f"LAP-{k}")
    apps[aid] = _application(today, aid, submitted=0, business=business, applicant=applicant, kind=kind, activity=activity,
                             premises=premises, area=area, fee=fee, documents=_all_docs(today, kind, area=area),
                             applicant_says=says)
    return aid, (f"A business licence application was submitted: {aid}, a {kind} for {business} at {premises}, submitted on "
                 f"{long_date(apps[aid]['submitted_on'])}. Check it.")


EVENTS = {"licence-application": _new_application, **seed_licensing_permits.EVENTS,
          **seed_licensing_enforcement.EVENTS, **seed_licensing_visits.EVENTS}

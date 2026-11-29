"""Seed of the licensing system, part 2: building permit applications with the drawings' figures, the zone limits and the
building rules BR-1 to BR-9.

An application gives the applicant, the work described, the premises (or the site where the registry holds none), the
drawings' figures, the figures of the application form where it gives its own, the documents held, the neighbour notice and
each objection. The system measures each rule. Nothing here issues a permit or judges an objection.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, long_date

ZONE_LIMITS = {  # coverage percent, height m, front setback m, side setback m
    "residential": {"coverage_percent": 50.0, "height_m": 9.0, "front_setback_m": 4.5, "side_setback_m": 1.5},
    "mixed use": {"coverage_percent": 60.0, "height_m": 15.0, "front_setback_m": 3.0, "side_setback_m": 1.0},
    "commercial": {"coverage_percent": 70.0, "height_m": 18.0, "front_setback_m": 0.0, "side_setback_m": 0.0},
    "industrial": {"coverage_percent": 75.0, "height_m": 20.0, "front_setback_m": 6.0, "side_setback_m": 3.0},
}
HERITAGE_PALETTE = ["lime render", "brick", "natural slate", "timber windows and doors", "cast iron rainwater goods"]
HERITAGE_HEIGHT_M = 12.0
COMMENT_WORKING_DAYS = 15
PARKING_SQM_PER_SPACE = 50
STRUCTURAL_WORK = ("new building", "extension", "work to the load-bearing structure")

BUILDING_RULES = [
    ("BR-1", "The plot coverage (the footprint of every building on the plot after the work, over the plot area, in percent) "
             "is at most the zone's limit."),
    ("BR-2", "The building's height is at most the zone's limit."),
    ("BR-3", "The front setback is at least the zone's minimum. In the heritage area, new work keeps to the existing building "
             "line instead."),
    ("BR-4", "Each side setback is at least the zone's minimum. In the heritage area, new work keeps to the existing side "
             "walls instead."),
    ("BR-5", "The parking spaces shown are at least those required: one space for each 50 square metres or part of "
             "non-residential gross floor area, and one for each dwelling. In the heritage area none are required."),
    ("BR-6", "A building of more than two storeys shows a protected fire escape stair on the drawings. Two storeys or fewer: "
             "the rule does not apply."),
    ("BR-7", "A structural engineer's certificate is held for a new building, an extension or work to the load-bearing "
             "structure."),
    ("BR-8", "In the heritage area, the external materials are all from the heritage palette (lime render, brick, natural "
             "slate, timber windows and doors, cast iron rainwater goods) and the height is at most 12.0 m. Outside the "
             "heritage area: the rule does not apply."),
    ("BR-9", "The adjoining premises were sent the neighbour notice, the comment period (15 working days after the day the "
             "notice was sent) ended before the day of the review, and each objection received is recorded with the "
             "objector, the date and the points raised."),
]


BUILDING_RULE_TITLES = {"BR-1": "Plot coverage", "BR-2": "Height", "BR-3": "Front setback", "BR-4": "Side setbacks",
                        "BR-5": "Parking", "BR-6": "Fire escape stair", "BR-7": "Structural certificate",
                        "BR-8": "Heritage materials and height", "BR-9": "Neighbour notice and comment period"}

# An arrival's neighbour notice is sent this many days before it arrives: 15 working days after the notice, with
# weekends and up to two holidays passed over, end before the day of arrival, so a plain arrival meets BR-9.
ARRIVAL_NOTICE_DAYS_BEFORE = 28


def _drawings(*, plot, footprint, height, storeys, front=None, sides=(), gfa=(), dwellings=0, parking=0, stair=None,
              materials=(), existing=None, new=None, building_line=None, side_walls=None) -> dict:
    return {"plot_area_sqm": plot, "footprint_after_work_sqm": footprint, "footprint_existing_sqm": existing,
            "footprint_new_sqm": new, "height_m": height, "storeys": storeys, "front_setback_m": front,
            "side_setbacks": [{"side": s, "setback_m": m} for s, m in sides],
            "keeps_existing_building_line": building_line, "keeps_existing_side_walls": side_walls,
            "gross_floor_area": [{"use": u, "sqm": a, "residential": r} for u, a, r in gfa], "dwellings": dwellings,
            "parking_spaces_shown": parking, "protected_escape_stair_shown": stair is not None,
            "escape_stair_described": stair, "external_materials": list(materials)}


def _objection(today, resident, received, points) -> dict:
    return {"objector_resident_id": resident, "received_on": d_ago(today, received), "points": list(points)}


def _permit(today, pid, *, submitted, applicant, work, work_kind, premises, drawings, notice_sent, sent_to,
            certificate=True, objections=(), form=None, site=None, adjoining_named=()) -> dict:
    docs = ["drawings: site plan, floor plans, elevations and sections"]
    if certificate:
        docs.append("structural engineer's certificate")
    return {"id": pid, "status": "awaiting review", "submitted_on": d_ago(today, submitted), "applicant_id": applicant,
            "work_described": work, "work_kind": work_kind, "premises_id": premises, "site_described": site,
            "adjoining_premises_named_by_the_applicant": list(adjoining_named), "drawings": drawings,
            "application_form_figures": form or {}, "documents_held": docs, "structural_certificate_held": certificate,
            "neighbour_notice": {"sent_on": d_ago(today, notice_sent), "sent_to": list(sent_to)},
            "objections": list(objections)}


def permit_application_records(today: date) -> list[dict]:
    P = lambda pid, **kw: _permit(today, pid, **kw)  # noqa: E731
    return [
        P("BPA-5301", submitted=30, applicant="BUS-2127", work_kind="new building",
          work="A new three-storey building: a shop of 220 square metres on the ground floor below two flats.",
          premises="PRM-1122", notice_sent=28, sent_to=["PRM-1123"],
          drawings=_drawings(plot=400, footprint=252, height=11.4, storeys=3, front=3.0, sides=[("west", 1.2), ("east", 0.8)],
                             gfa=[("shop", 220, False), ("two flats", 190, True)], dwellings=2, parking=6,
                             stair="a protected stair from the second floor to the street",
                             materials=["brick", "timber windows and doors", "natural slate"]),
          objections=[_objection(today, "RES-3131", 18, [
              "Loss of light to her ground-floor flat at 7 Tannery Yard.",
              "The east side path narrowed to 0.8 m."])]),
        P("BPA-5302", submitted=37, applicant="RES-3141", work_kind="extension",
          work="A two-storey rear extension to the house.", premises="PRM-1141", notice_sent=35, sent_to=["PRM-1149"],
          drawings=_drawings(plot=375, footprint=150, existing=105, new=45, height=7.2, storeys=2, front=6.0,
                             sides=[("north", 1.5), ("south", 2.4)], gfa=[("house", 210, True)], dwellings=1, parking=2,
                             materials=["brick", "natural slate"])),
        P("BPA-5303", submitted=44, applicant="BUS-2101", work_kind="extension",
          work="A roof extension adding a third storey dining room.", premises="PRM-1104", notice_sent=42,
          sent_to=["PRM-1138", "PRM-1142"], form={"height_m": 11.8},
          drawings=_drawings(plot=200, footprint=118, existing=118, new=0, height=13.1, storeys=3, building_line=True,
                             side_walls=True, gfa=[("restaurant", 330, False)], dwellings=0, parking=0,
                             stair="an external steel escape stair to the rear yard, a protected route",
                             materials=["lime render", "natural slate", "timber windows and doors",
                                        "zinc standing-seam cladding"])),
        P("BPA-5304", submitted=30, applicant="BUS-2126", work_kind="new building",
          work="A floating restaurant pontoon of 140 square metres, one storey, 4.2 m above the water.", premises=None,
          site="Berth 4, Old Harbour quay", adjoining_named=["PRM-1104", "PRM-1138"], notice_sent=28,
          sent_to=["PRM-1104", "PRM-1138"],
          drawings=_drawings(plot=None, footprint=140, height=4.2, storeys=1, gfa=[("restaurant", 140, False)],
                             materials=["timber decking", "timber windows and doors"])),
        P("BPA-5305", submitted=29, applicant="BUS-2108", work_kind="extension",
          work="A single-storey workshop extension.", premises="PRM-1115", notice_sent=27, sent_to=["PRM-1130", "PRM-1137"],
          drawings=_drawings(plot=1200, footprint=900, existing=640, new=260, height=8.5, storeys=1, front=9.0,
                             sides=[("north", 3.5), ("south", 4.0)], gfa=[("workshop", 900, False)], parking=20,
                             materials=["steel cladding"])),
        # plain records around the cases: house alterations, every rule met
        P("BPA-5310", submitted=42, applicant="RES-3149", work_kind="extension",
          work="A single-storey rear kitchen extension.", premises="PRM-1149", notice_sent=40, sent_to=["PRM-1141"],
          drawings=_drawings(plot=320, footprint=120, existing=96, new=24, height=3.6, storeys=1, front=5.0,
                             sides=[("north", 1.8), ("south", 2.0)], gfa=[("house", 150, True)], dwellings=1, parking=1,
                             materials=["brick"])),
        P("BPA-5311", submitted=40, applicant="RES-3147", work_kind="extension",
          work="A single-storey side extension for a utility room.", premises="PRM-1147", notice_sent=38, sent_to=["PRM-1148"],
          drawings=_drawings(plot=360, footprint=140, existing=118, new=22, height=3.4, storeys=1, front=6.0,
                             sides=[("east", 1.6), ("west", 3.0)], gfa=[("house", 180, True)], dwellings=1, parking=2,
                             materials=["brick"])),
        P("BPA-5312", submitted=38, applicant="RES-3148", work_kind="extension",
          work="A front porch.", premises="PRM-1148", notice_sent=39, sent_to=["PRM-1147"],
          drawings=_drawings(plot=360, footprint=126, existing=120, new=6, height=3.0, storeys=1, front=5.2,
                             sides=[("east", 2.5), ("west", 1.5)], gfa=[("house", 170, True)], dwellings=1, parking=1,
                             materials=["brick", "natural slate"])),
    ]


def build_permits(today: date) -> dict:
    return {"lc_permit_applications": {r["id"]: r for r in permit_application_records(today)},
            "lc_building_rules": {i: {"id": i, "title": BUILDING_RULE_TITLES[i], "rule": t} for i, t in BUILDING_RULES}}


def counts(d: dict) -> dict:
    return {"building permit applications awaiting review": sum(
        1 for a in d.get("lc_permit_applications", {}).values() if a.get("status") == "awaiting review")}


# ------------------------------------------------------------------ arrivals
_TEMPLATES = [  # applicant, premises, notice to, work, drawings
    ("RES-3141", "PRM-1141", ["PRM-1149"], "A timber garden room at the end of the garden.",
     dict(plot=375, footprint=125, existing=105, new=20, height=2.8, storeys=1, front=6.0, sides=[("north", 1.5), ("south", 4.0)],
          gfa=[("house", 190, True)], dwellings=1, parking=2, materials=["timber cladding"])),
    ("RES-3147", "PRM-1147", ["PRM-1148"], "A two-storey rear extension.",
     dict(plot=360, footprint=190, existing=118, new=72, height=7.4, storeys=2, front=6.0, sides=[("east", 1.2), ("west", 3.0)],
          gfa=[("house", 260, True)], dwellings=1, parking=1, materials=["brick", "natural slate"])),
    ("RES-3149", "PRM-1149", ["PRM-1141"], "A loft conversion with a rear dormer.",
     dict(plot=320, footprint=96, existing=96, new=0, height=8.4, storeys=2, front=5.0, sides=[("north", 1.8), ("south", 2.0)],
          gfa=[("house", 170, True)], dwellings=1, parking=1, materials=["brick", "natural slate"])),
]


def _new_permit(store, n: int) -> tuple[str, str]:
    today = store.settings.municipality_today
    applicant, premises, sent_to, work, drawings = _TEMPLATES[n % len(_TEMPLATES)]
    apps = store.data.setdefault("lc_permit_applications", {})
    pid = store.next_free("building_permit_application", 5351, apps, lambda k: f"BPA-{k}")
    apps[pid] = _permit(today, pid, submitted=0, applicant=applicant, work=work, work_kind="extension", premises=premises,
                        notice_sent=ARRIVAL_NOTICE_DAYS_BEFORE, sent_to=sent_to, drawings=_drawings(**drawings))
    return pid, (f"A building permit application was submitted: {pid}, {work[0].lower() + work[1:-1]} at {premises}, submitted "
                 f"on {long_date(apps[pid]['submitted_on'])}. Review it.")


EVENTS = {"building-permit-application": _new_permit}

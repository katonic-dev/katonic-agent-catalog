"""Seed of the grants system: the Port Ilvane Community and Environment Fund (grant programme PICEF), its rounds GRD-81 to
GRD-85, the fund criteria GC-1 to GC-9, the grant applications (GAP-) with their budgets, and the grant reports owed by
earlier recipients (GRP-).

The words are those of 360Giving: grant programme, funding organisation, recipient organisation, amount applied for,
amount awarded, planned dates. The authority claims no conformance. An application keeps what the applicant sent; the
amount awarded stays empty until the grants panel decides. Nothing here awards a grant.

The documents each application was sent with are written as text by seed_grants_documents, from these same facts.
GAP-8121 to GAP-8125 have fields in order and one document whose words are not: only a reader finds it.
"""

from __future__ import annotations

from datetime import date

from . import seed_grants_claims, seed_grants_monitoring
from .seed_common import at, d_ago

FUND_ID = "PICEF"
DISTRICTS = ("Old Harbour", "Kiln Quarter", "Saltmarsh", "Northgate", "Ferry Row")

CRITERIA = [
    ("GC-1", "Legal form", "The applicant's legal form is one the round admits. A form the round excludes does not meet the "
                           "criterion. The round's lists say nothing of a form on neither list."),
    ("GC-2", "Project sites", "Every project site is a premises of the registry in one of the city's five districts, and "
                              "every place where the project's work is done is in the city. What the project does is "
                              "something the fund pays for: the fund pays for no purchase of land or buildings, no "
                              "religious worship, no party political activity and no cost spent before the panel decides."),
    ("GC-3", "Amount and cap", "The amount applied for is at most the round's cap. An amount equal to the cap meets it."),
    ("GC-4", "Match funding", "The match funding is at least the round's minimum percentage of the project cost. The system "
                              "compares the exact figures and gives the percentage to one decimal and any shortfall in USD. "
                              "A percentage exactly on the minimum meets it. Match funding counts only where the letter "
                              "sent with the application gives the money without a condition: money offered on a "
                              "condition not yet met does not count."),
    ("GC-5", "Budget", "The budget lines add up to the project cost. The system gives the sum and the difference; a "
                       "difference of USD 0.00 meets it. The lines of the budget sent with the application add up to "
                       "its stated total, and that total is the project cost of the application form."),
    ("GC-6", "Planned dates", "The planned start and end dates both fall inside the round's project window. A date on the "
                              "window's first or last day is inside. The planned dates are those of the application form "
                              "and of every document sent with it that gives dates; where two records give dates on either "
                              "side of the window, the records disagree."),
    ("GC-7", "Grant reports", "No grant report owed by the applicant on an earlier grant is overdue on the day of the "
                              "screening. A report is overdue when its due date has passed and it has not been received. A "
                              "report received late is not overdue. A report due on the day of the screening is not overdue."),
    ("GC-8", "Money owed", "No money owed to the authority by the applicant or its owner is unpaid past its due date. A debt "
                           "due on the day of the screening is not past its due date."),
    ("GC-9", "Declared interests", "A staff member who has declared an interest in the applicant (by the applicant's id, or "
                                   "in its owner of record or a beneficial owner by identifier) takes no part in the panel's "
                                   "decision on the application. The system names each such staff member and whether they "
                                   "sit on the round's panel. This criterion never counts against the applicant: it changes "
                                   "who decides, not what is decided."),
]

ADMITTED = ["registered charity", "community interest company", "residents' association"]
EXCLUDED = ["an individual", "a company", "a public body"]


def _round(today, rid, title, opens, closes, status, cap, match, window, panel=None, decided=None, published=None):
    return {"id": rid, "grant_programme": FUND_ID, "title": title, "opens_at": at(today, opens, "09:00"),
            "closes_at": at(today, closes, "17:00"), "status": status, "cap_usd": cap,
            "match_funding_minimum_percent": match, "project_window_start": d_ago(today, window[0]),
            "project_window_end": d_ago(today, window[1]), "admitted_applicant_types": list(ADMITTED),
            "excluded_applicant_types": list(EXCLUDED),
            "panel": panel or {"chair": "STF-411", "members": ["STF-412", "STF-413", "STF-414"], "secretary": "STF-410"},
            "decided_on": d_ago(today, decided) if decided is not None else None,
            "publication_date": published}


def round_records(today: date) -> list[dict]:
    r = lambda *a, **k: _round(today, *a, **k)  # noqa: E731
    return [
        r("GRD-81", "Community spaces and nature, first round 2025", 720, 600, "decided", 25000.0, 20, (540, 900),
          decided=560),
        r("GRD-82", "Community spaces and nature, second round 2025", 540, 420, "decided", 25000.0, 20, (330, 700),
          decided=380),
        r("GRD-83", "Community spaces and nature, first round 2026", 150, 66, "decided", 25000.0, 20, (0, -366),
          decided=40, published={"publication_at": at(today, -85, "09:00"), "set_on": d_ago(today, 60)}),
        r("GRD-84", "Community spaces and nature, second round 2026", 45, 3, "closed", 25000.0, 20, (-63, -427)),
        r("GRD-85", "Climate action small grants", 30, -18, "open", 10000.0, 10, (-60, -330)),
    ]


def _line(name, amount):
    return {"line": name, "amount_usd": amount}


def _application(today, gid, rnd, applicant, title, description, sites, start, end, cost, applied, match, lines, *,
                 status="submitted", submitted=10, awarded=None, documents=None, withdrawn=None, decided=None):
    return {"id": gid, "round_id": rnd, "grant_programme": FUND_ID, "funding_organisation": "Port Ilvane Municipality",
            "recipient_organisation_id": applicant, "status": status, "title": title, "description": description,
            "project_sites": list(sites), "planned_dates": {"start": d_ago(today, start), "end": d_ago(today, end)},
            "project_cost_usd": cost, "amount_applied_for_usd": applied,
            "match_funding": [{"source": s, "amount_usd": a} for s, a in match],
            "budget_lines": [_line(n, a) for n, a in lines], "amount_awarded_usd": awarded,
            "submitted_at": at(today, submitted, "11:30"),
            "withdrawn_on": d_ago(today, withdrawn) if withdrawn is not None else None,
            "decided_on": d_ago(today, decided) if decided is not None else None,
            "documents": documents or [{"title": "application form", "kind": "application form"},
                                       {"title": "project budget", "kind": "budget"}]}


def application_records(today: date) -> list[dict]:
    a = lambda *x, **k: _application(today, *x, **k)  # noqa: E731
    plan_8104 = {"title": "project plan", "kind": "project plan",
                 "planned_dates": {"start": d_ago(today, -63), "end": d_ago(today, -487)},
                 "says": "Work on the plots runs in three phases; the paths are laid in the last phase."}
    return [
        # Agent 1, Grant Application Screening: round GRD-84, closed on day 3 at 17:00
        a("GAP-8101", "GRD-84", "BUS-2111", "Marsh Road community garden",
          "A community garden with raised beds and a water supply on the land behind 6 Marsh Road, run by volunteers.",
          ["PRM-1161"], -91, -364, 30000.0, 24000.0, [("the trust's own funds", 6000.0)],
          [("landscaping", 14500.0), ("raised beds and tools", 6200.0), ("water supply", 4300.0),
           ("volunteer coordinator", 5000.0)], submitted=6),
        a("GAP-8102", "GRD-84", "BUS-2150", "Furnace Row play street",
          "A monthly play street on Furnace Row with the road closed to traffic, play equipment and stewards.",
          ["PRM-1150"], -122, -335, 18400.0, 14800.0, [("members' fundraising", 3600.0)],
          [("road closure signs and barriers", 7900.0), ("play equipment", 4600.0), ("street furniture", 3450.0),
           ("volunteer stewards", 2450.0)], submitted=8),
        a("GAP-8103", "GRD-84", "BUS-2151", "Ferry Row repair workshop",
          "A fitted workshop where residents bring household items to be repaired by volunteers.",
          ["PRM-1151"], -122, -396, 22000.0, 17000.0, [("the cafe's own funds", 5000.0)],
          [("premises fit-out", 9800.0), ("tools", 6450.0), ("coordinator", 4200.0), ("publicity", 1050.0)], submitted=5),
        a("GAP-8104", "GRD-84", "BUS-2152", "Beacon Road allotments water and paths",
          "Water supply to every plot and level paths for wheelchair users at the Beacon Road allotments.",
          ["PRM-1152"], -63, -396, 40000.0, 25000.0, [("the society's reserves", 15000.0)],
          [("water supply to the plots", 18000.0), ("path surfacing", 12500.0), ("tool store", 6000.0),
           ("signs and fencing", 3500.0)], submitted=4,
          documents=[{"title": "application form", "kind": "application form"},
                     {"title": "project budget", "kind": "budget"}, plan_8104]),
        a("GAP-8105", "GRD-84", "BUS-2153", "School nature garden",
          "A nature garden with a pond and an outdoor classroom in the grounds of Saltmarsh Primary School.",
          ["PRM-1153"], -91, -274, 9000.0, 6750.0, [("the association's fundraising", 2250.0)],
          [("planting and soil", 4100.0), ("pond and boardwalk", 2900.0), ("outdoor classroom benches", 2000.0)],
          submitted=3),
        # Grant Application Screening, what only a reader finds: the fields are in order, one document is not
        a("GAP-8121", "GRD-84", "BUS-2167", "Harbour Steps heritage garden",
          "A small garden with benches and boards on the history of the harbour, on the corner plot at 11 Harbour Steps.",
          ["PRM-1190"], -91, -304, 12000.0, 9000.0, [("the society's reserves", 3000.0)],
          [("garden design", 2400.0), ("planting and soil", 5600.0), ("benches and paths", 3200.0),
           ("interpretation boards", 800.0)], submitted=4),
        a("GAP-8122", "GRD-84", "BUS-2168", "Youth club summer nature camp",
          "A five-night nature camp for the club's members, with walks, a river study and outdoor cooking.",
          ["PRM-1183"], -152, -274, 8000.0, 6000.0, [("the club's fundraising", 2000.0)],
          [("transport", 1800.0), ("campsite and equipment hire", 3600.0), ("food", 1600.0), ("leaders' training", 1000.0)],
          submitted=5),
        a("GAP-8123", "GRD-84", "BUS-2169", "Men's shed workshop fit-out",
          "Benches, dust extraction and safe wiring for a shared woodwork shop in the old garage at 4 Orchard Steps.",
          ["PRM-1196"], -91, -335, 14000.0, 10500.0, [("members' subscriptions", 3500.0)],
          [("benches and vices", 4200.0), ("dust extraction", 3800.0), ("electrical work", 4500.0),
           ("first aid and safety", 1500.0)], submitted=6),
        a("GAP-8124", "GRD-84", "BUS-2151", "Repair cafe tool library",
          "A library of tools that residents borrow for a week at a time, run by the cafe's volunteers.",
          ["PRM-1151"], -122, -364, 15000.0, 9000.0, [("Harbourside Community Foundation", 6000.0)],
          [("tools", 7800.0), ("shelving and lockers", 3200.0), ("lending software", 1400.0), ("volunteer training", 2600.0)],
          submitted=4),
        a("GAP-8125", "GRD-84", "BUS-2152", "Securing the Beacon Road allotments",
          "Work to secure the Beacon Road allotments for the society's members, with a new boundary fence.",
          ["PRM-1152"], -91, -396, 24000.0, 19000.0, [("the society's reserves", 5000.0)],
          [("site costs", 18000.0), ("legal fees", 2400.0), ("boundary fencing", 3600.0)], submitted=3),
        # plain records around the cases
        a("GAP-8106", "GRD-84", "BUS-2169", "Men's shed tool library", "A tool library for residents.", [], -91, -300,
          8000.0, 6000.0, [("members' subscriptions", 2000.0)], [("tools", 6500.0), ("shelving", 1500.0)],
          status="withdrawn", submitted=20, withdrawn=8),
        a("GAP-8110", "GRD-83", "BUS-2167", "Harbour heritage trail signs", "Signs for a heritage walk in Old Harbour.",
          ["PRM-1104"], -10, -200, 12000.0, 9000.0, [("the society's reserves", 3000.0)],
          [("signs", 9500.0), ("design", 2500.0)], status="awarded", submitted=80, awarded=9000.0, decided=40),
        a("GAP-8111", "GRD-83", "BUS-2168", "Ferry Row youth garden", "A garden tended by the youth club's members.",
          ["PRM-1118"], -15, -250, 10000.0, 8000.0, [("the club's fundraising", 2000.0)],
          [("planting", 6000.0), ("tools", 4000.0)], status="awarded", submitted=75, awarded=7500.0, decided=40),
        a("GAP-8112", "GRD-83", "BUS-2111", "Saltmarsh shop window planters", "Planters along the charity shop front.",
          ["PRM-1140"], -5, -120, 5000.0, 4000.0, [("the trust's own funds", 1000.0)],
          [("planters", 3500.0), ("plants", 1500.0)], status="awarded", submitted=70, awarded=4000.0, decided=40),
        a("GAP-8113", "GRD-85", "BUS-2152", "Allotment rainwater butts", "Rainwater butts for every plot.", ["PRM-1152"],
          -70, -250, 6000.0, 5000.0, [("the society's reserves", 1000.0)], [("rainwater butts", 6000.0)], submitted=2),
        # the earlier grants of 2025, awarded, whose reports are owed
        a("GAP-8061", "GRD-81", "BUS-2111", "Saltmarsh tidal meadow planting", "Planting along the tidal meadow.",
          ["PRM-1140"], 530, 300, 15000.0, 12000.0, [("the trust's own funds", 3000.0)], [("planting", 15000.0)],
          status="awarded", submitted=640, awarded=12000.0, decided=560),
        a("GAP-8062", "GRD-81", "BUS-2167", "Quay Street history boards", "Boards on the history of the quay.",
          ["PRM-1138"], 530, 330, 6000.0, 4800.0, [("the society's reserves", 1200.0)], [("boards", 6000.0)],
          status="awarded", submitted=630, awarded=4800.0, decided=560),
        a("GAP-8063", "GRD-81", "BUS-2168", "Youth club bike workshop", "A bike repair workshop for members.",
          ["PRM-1125"], 520, 320, 7000.0, 5600.0, [("the club's fundraising", 1400.0)], [("tools and stands", 7000.0)],
          status="awarded", submitted=625, awarded=5600.0, decided=560),
        a("GAP-8064", "GRD-81", "BUS-2150", "Kiln Quarter street trees", "Street trees on Furnace Row.", ["PRM-1150"],
          520, 160, 9000.0, 7200.0, [("members' fundraising", 1800.0)], [("trees and guards", 9000.0)],
          status="awarded", submitted=620, awarded=7200.0, decided=560),
        a("GAP-8070", "GRD-82", "BUS-2152", "Allotment composting bays", "Composting bays for the allotments.",
          ["PRM-1152"], 320, 60, 8000.0, 6400.0, [("the society's reserves", 1600.0)], [("composting bays", 8000.0)],
          status="awarded", submitted=450, awarded=6400.0, decided=380),
    ]


def report_records(today: date) -> list[dict]:
    def rep(rid, grant, recipient, due, received):
        return {"id": rid, "grant_application_id": grant, "recipient_organisation_id": recipient, "kind": "end of grant report",
                "due_on": d_ago(today, due), "received_on": d_ago(today, received) if received is not None else None}

    return [
        rep("GRP-8211", "GAP-8061", "BUS-2111", 122, 117),
        rep("GRP-8212", "GAP-8062", "BUS-2167", 150, 158),
        rep("GRP-8213", "GAP-8063", "BUS-2168", 140, 141),
        rep("GRP-8214", "GAP-8064", "BUS-2150", 40, None),
        rep("GRP-8215", "GAP-8070", "BUS-2152", -30, None),
    ]


def build_grants(today: date) -> dict:
    return {
        "gr_fund": {FUND_ID: {"id": FUND_ID, "name": "Port Ilvane Community and Environment Fund", "grant_programme": FUND_ID,
                              "funding_organisation": "Port Ilvane Municipality",
                              "purpose": "Grants for community spaces, nature and climate action in the city's five "
                                         "districts.", "districts": list(DISTRICTS)}},
        "gr_rounds": {r["id"]: r for r in round_records(today)},
        "gr_criteria": {cid: {"id": cid, "title": title, "criterion": text} for cid, title, text in CRITERIA},
        "gr_applications": {r["id"]: r for r in application_records(today)},
        "gr_reports": {r["id"]: r for r in report_records(today)},
        **seed_grants_monitoring.build_monitoring(today),  # progress reports on running grants
        **seed_grants_claims.build_claims(today),  # claims for the next payment of running grants
    }


def counts(d: dict) -> dict:
    rounds = d.get("gr_rounds", {})
    return {"grant applications submitted in closed rounds": sum(
        1 for a in d.get("gr_applications", {}).values()
        if a.get("status") == "submitted" and rounds.get(a.get("round_id"), {}).get("status") == "closed")}


# Grant Application Screening starts on the clock. A claim for the next payment of a running grant arrives.
EVENTS: dict = {**seed_grants_claims.EVENTS}

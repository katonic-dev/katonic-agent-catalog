"""Sales, part 1 (group 1, sales/spec/01-leads-and-accounts.md): leads and accounts.

Inbound leads LD-1401 to LD-1406, leads to route LD-1411 to LD-1415, plain open leads LD-1001 to LD-1109 held by the
account executives (24, 25, 25, 25 and 10), accounts ACC-1201 to ACC-1206 with their candidates ACC-1211 to ACC-1215 and
the accounts partners registered ACC-1221 to ACC-1224, their contacts, the open opportunities OPP-1531 and OPP-1532 with
their activities, partners PRT-2101 to PRT-2104, deal registrations DR-2201 to DR-2205 and DR-2211, and the rules QL-, RT-,
DU- and PD-. Every date is a day counted back from the company date. Arrivals: inbound-lead (LD-1470 upward), lead-qualified
(LD-1480 upward), account-created (ACC-1270 upward), deal-registration (DR-2270 upward).
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago, d_ahead

COUNTRIES_SERVED = ("Meridia", "Ostrenia", "Calvaro")
INDUSTRIES_SERVED = ("construction", "building services", "facilities management", "housing", "utilities", "marine", "rail",
                     "industrial maintenance")
FREE_MAIL = ("mailbox.example", "postbox.example")
COMPETITORS = ("brackley-valves.example", "ostrell-fittings.example")
NORTH = ("Northgate", "Tallowby")
SOUTH = ("Ferry Row", "Port Ilvane", "Marlow Reach")
TRADE_OWNERS = {"north": ["EMP-3351", "EMP-3041"], "south": ["EMP-3353", "EMP-3041"], "outside Meridia": ["EMP-3041"]}
KEY_OWNERS = ["EMP-3040", "EMP-3352"]
KEY_SIZE = 500
MOST_OPEN_LEADS = 25
MIN_SIZE = 20
POINTS = 20
READY_SCORE = 80
TIMING_DAYS = 180
TIERS = {"silver": 50000.00, "gold": 250000.00}
REGISTRATION_DAYS = 90

RULES = [
    ("QL-1", "The rules cover a company that would buy for its own use. A reseller, a distributor or a request to resell: "
             "the rules hold nothing on it, and the partner manager is the one who would look at it."),
    ("QL-2", "The company is in a country served: Meridia, Ostrenia or Calvaro."),
    ("QL-3", "The company has at least 20 employees. Exactly 20 is met."),
    ("QL-4", "The company's industry is on the served list: construction, building services, facilities management, "
             "housing, utilities, marine, rail, industrial maintenance."),
    ("QL-5", "The contact's consent to be contacted is recorded, with its date and where it was given. A lead with no "
             "consent recorded is not contacted."),
    ("QL-6", "The contact's email is at the company's web domain, and not at a free mail domain."),
    ("QL-7", "A lead whose web domain is on the competitor list is a control point, named in a row of its own. It is not "
             "contacted until the sales development lead has looked at it."),
    ("QL-8", "An account or an open lead already held with the same web domain is named, with its owner; the lead then "
             "goes to that owner."),
    ("QL-9", "The fit score: 20 points each for the country met, the size met, the industry met, a budget stated, and a "
             "timing date no more than 180 days after the lead arrived. 80 points or more is sales-ready; exactly 80 is "
             "sales-ready. Below 80 is to nurture. Where the lead's form and a company register extract give a different "
             "figure, both stand, and the system gives the score and the band each way."),
    ("RT-1", "Segment: 500 employees or more is key accounts; exactly 500 is key accounts. Fewer is trade."),
    ("RT-2", "Territory: the trade owners are named by the town of the company (north: Northgate and Tallowby; south: "
             "Ferry Row, Port Ilvane and Marlow Reach; outside Meridia); the key accounts owners by segment alone."),
    ("RT-3", "Where an account with the lead's web domain is held, its owner takes the lead whatever the territory."),
    ("RT-4", "An owner holds at most 25 open leads. An owner holding 25 has no room; one holding 24 has room, and the lead "
             "makes 25, exactly the limit."),
    ("RT-5", "Of the owners with room, the one holding the fewest open leads is proposed; a tie goes to the earlier start "
             "date."),
    ("RT-6", "Where the owner proposed is the person who qualified the lead, it is a control point, named in a row of its "
             "own."),
    ("RT-7", "Where two records give the company's town or size, both stand, and the system routes each way."),
    ("RT-8", "Only a lead marked sales-ready is routed."),
    ("RT-9", "The routing table covers leads for goods. A lead for services only (a maintenance contract): the rules hold "
             "nothing on it."),
    ("DU-1", "A candidate is another account with the same web domain, the same registration number, or the same name once "
             "written plainly (lower case, punctuation and the words limited, ltd, plc, group and the left out)."),
    ("DU-2", "The same web domain or the same registration number, with no figure that differs: duplicate."),
    ("DU-3", "The same name only: possible duplicate."),
    ("DU-4", "The older record (the earlier created date) survives a merge."),
    ("DU-5", "A merge moves the contacts, opportunities and activities of the other record; the system counts them."),
    ("DU-6", "Where both records hold an open opportunity with different owners, it is a control point, named in a row of "
             "its own."),
    ("DU-7", "Where two records share a web domain and give different registration numbers, both stand."),
    ("DU-8", "A record already merged is not a candidate."),
    ("DU-9", "A candidate linked as a parent or a subsidiary: the rules hold nothing on group companies."),
    ("PD-1", "The partner holds an agreement in force on the date submitted."),
    ("PD-2", "The value is within the tier's limit: silver up to and including USD 50,000.00, gold up to and including USD "
             "250,000.00."),
    ("PD-3", "The account is not a customer in the register: a customer stays with direct sales."),
    ("PD-4", "The account holds no open opportunity, and no other partner's registration in force on the date submitted. "
             "First come."),
    ("PD-5", "Every product is on the partner price list (goods only)."),
    ("PD-6", "A registration entered by the partner manager who decides it is a control point."),
    ("PD-7", "Where the registration form and the partner portal give a different value, both stand, and the system gives "
             "the tier check each way."),
    ("PD-8", "An approved registration runs 90 days from its approval; on the 90th day it is still in force."),
    ("PD-9", "A product the partner price list does not hold (a service): the rules hold nothing on it."),
]


def lead(today, lid, days, clock, channel, ref, company, domain, country, town, employees, industry, enquiry, contact,
         consent=None, budget=None, timing=None, extract=None, kind="end customer", state="new", qualified_by=None,
         owner=None):
    name, role, mail = contact
    return {"id": lid, "received_at": at(today, days, clock), "channel": channel, "source_reference": ref,
            "company": company, "web_domain": domain, "country": country, "town": town, "employees": employees,
            "industry": industry, "enquiry": enquiry, "kind": kind,
            "contact": {"name": name, "role": role, "email": mail},
            "consent": ({"given": True, "on": d_ago(today, consent[0]), "where": consent[1]} if consent else None),
            "budget_stated": budget, "timing_date": timing, "register_extract": extract, "state": state,
            "qualified_by": qualified_by, "qualified_at": at(today, days, "16:00") if qualified_by else None,
            "owner_id": owner}


def case_leads(today: date) -> dict:
    out = {}
    for rec in [
        lead(today, "LD-1401", 1, "10:20", "web form", "WF-26-3318", "Wraysbury Facilities", "wraysbury-facilities.example",
             "Meridia", "Northgate", 20, "facilities management", "Fittings and brackets for planned works at our client sites.",
             ("Odile Penhale", "facilities manager", "odile.penhale@wraysbury-facilities.example"),
             consent=(1, "the web form"), budget="about USD 40,000 a year"),
        lead(today, "LD-1402", 2, "11:05", "trade show list", "TS-26-114", "Corvey Building Services", "corvey-bs.example",
             "Ostrenia", "Halden Cross", 140, "building services", "Spoke at the stand about press-fit fittings.",
             ("Ansel Brightmore", "buyer", "ansel.brightmore@corvey-bs.example"), timing=d_ahead(today, 121)),
        lead(today, "LD-1403", 2, "15:40", "web form", "WF-26-3322", "Brackley Valve Works", "brackley-valves.example",
             "Meridia", "Tallowby", 300, "valves and fittings", "Please send your full price list and lead times.",
             ("Hester Quill", "commercial manager", "hester.quill@brackley-valves.example"), consent=(2, "the web form"),
             budget="not given in figures; asks for a price list", timing=d_ahead(today, 31)),
        lead(today, "LD-1404", 3, "09:15", "web form", "WF-26-3301", "Ormsby Housing Partnership", "ormsby-housing.example",
             "Meridia", "Ferry Row", 45, "housing", "Valves for a refit of 300 homes.",
             ("Cerys Mabley", "asset manager", "cerys.mabley@ormsby-housing.example"), consent=(3, "the web form"),
             timing=d_ahead(today, 77), extract={"id": "CRX-5521", "employees": 12, "town": "Ferry Row"}),
        lead(today, "LD-1405", 1, "13:30", "call", "CALL-26-0912", "Selworthy Trade Supplies", "selworthy-trade.example",
             "Calvaro", "Vessa", 60, "builders' merchant", "We would like to resell your fittings to installers in Calvaro.",
             ("Matteo Brune", "director", "matteo.brune@selworthy-trade.example"), consent=(1, "the call, recorded by EMP-3358"),
             kind="request to resell"),
        lead(today, "LD-1406", 4, "10:00", "web form", "WF-26-3297", "Tarrant Rail Services", "tarrant-rail.example",
             "Meridia", "Northgate", 35, "rail", "Brackets and supports for depot works.",
             ("Ivor Pellew", "works manager", "ivor.pellew@tarrant-rail.example"), consent=(4, "the web form")),
        # leads to route, each marked sales-ready by the person named
        lead(today, "LD-1411", 2, "09:00", "web form", "WF-26-3310", "Fernleigh Joinery", "fernleigh-joinery.example",
             "Meridia", "Northgate", 120, "building services", "Fittings for a new site.",
             ("Rosalind Ebb", "contracts manager", "rosalind.ebb@fernleigh-joinery.example"), consent=(2, "the web form"),
             budget="USD 25,000", timing=d_ahead(today, 60), state="sales-ready", qualified_by="EMP-3354"),
        lead(today, "LD-1412", 3, "10:10", "web form", "WF-26-3305", "Gannet Port Authority Services", "gannet-port.example",
             "Meridia", "Port Ilvane", 500, "marine", "Valves and fittings for the quay buildings.",
             ("Thane Molloy", "engineering manager", "thane.molloy@gannet-port.example"), consent=(3, "the web form"),
             budget="USD 120,000", timing=d_ahead(today, 90), state="sales-ready", qualified_by="EMP-3354"),
        lead(today, "LD-1413", 2, "14:20", "call", "CALL-26-0907", "Hartfield Plumbing", "hartfield-plumbing.example",
             "Meridia", "Ferry Row", 60, "building services", "Called for a price on press-fit elbows.",
             ("Gwen Arkle", "owner", "gwen.arkle@hartfield-plumbing.example"), consent=(2, "the call, recorded by EMP-3353"),
             budget="USD 8,000", timing=d_ahead(today, 32), state="sales-ready", qualified_by="EMP-3353"),
        lead(today, "LD-1414", 3, "11:45", "web form", "WF-26-3303", "Kelderby Homes", "kelderby-homes.example",
             "Meridia", "Tallowby", 80, "housing", "Fittings for 40 new homes.",
             ("Noor Halloran", "site manager", "noor.halloran@kelderby-homes.example"), consent=(3, "the web form"),
             budget="USD 30,000", timing=d_ahead(today, 45), state="sales-ready", qualified_by="EMP-3354",
             extract={"id": "CRX-5540", "employees": 80, "town": "Marlow Reach"}),
        lead(today, "LD-1415", 1, "09:50", "web form", "WF-26-3320", "Ruthven Care Group", "ruthven-care.example",
             "Meridia", "Northgate", 220, "facilities management", "A maintenance contract for the heating at 14 sites.",
             ("Beatrice Lusk", "estates manager", "beatrice.lusk@ruthven-care.example"), consent=(1, "the web form"),
             budget="USD 30,000 a year", timing=d_ahead(today, 60), kind="services only", state="sales-ready",
             qualified_by="EMP-3354"),
    ]:
        out[rec["id"]] = rec
    return out


FIRST = ("Ash", "Birch", "Cobble", "Dale", "Elm", "Fen", "Glen", "Holm", "Ing", "Keld", "Lark", "Moss", "Nab")
SECOND = ("brook Builders", "field Facilities", "ford Housing", "gate Services", "ley Construction", "mere Estates",
          "stead Maintenance", "wick Utilities", "worth Contractors")
PLAIN_OWNERS = [("EMP-3351", 24), ("EMP-3041", 25), ("EMP-3040", 25), ("EMP-3352", 25), ("EMP-3353", 10)]


def plain_leads(today: date) -> dict:
    out, n = {}, 1001
    for owner, count in PLAIN_OWNERS:
        for k in range(count):
            i = n - 1001
            company = FIRST[i % len(FIRST)] + SECOND[(i // len(FIRST)) % len(SECOND)]
            domain = company.lower().replace(" ", "-") + f"-{n}.example"
            rec = lead(today, f"LD-{n}", 20 + i % 60, "10:00", "web form", f"WF-26-{2000 + i}", company, domain, "Meridia",
                       "Northgate", 40, "building services", "A request for prices.",
                       ("A buyer of the company", "buyer", f"buyer@{domain}"), consent=(20 + i % 60, "the web form"),
                       state="with owner", qualified_by="EMP-3354", owner=owner)
            out[rec["id"]] = rec
            n += 1
    return out


def account(today, aid, name, domain, reg_no, town, owner, created, customer=None, parent=None, country="Meridia",
            state="active"):
    return {"id": aid, "name": name, "web_domain": domain, "registration_number": reg_no, "town": town, "country": country,
            "owner_id": owner, "created_on": d_ago(today, created), "customer_id": customer, "parent_id": parent,
            "state": state}


def accounts(today: date) -> dict:
    rows = [
        account(today, "ACC-1201", "Pellworth Estates", "pellworth-estates.example", "MR-310455", "Northgate", "EMP-3351", 3),
        account(today, "ACC-1211", "Pellworth Estates Ltd", "pellworth-estates.example", "MR-310455", "Northgate", "EMP-3351", 400),
        account(today, "ACC-1202", "Gallowhill Joinery", "gallowhill-joinery.example", "MR-512090", "Tallowby", "EMP-3353", 2),
        account(today, "ACC-1203", "The Ruddock Group", "ruddock-group.example", "MR-620117", "Ferry Row", "EMP-3353", 4),
        account(today, "ACC-1212", "Ruddock", "ruddock.example", None, "Ferry Row", "EMP-3041", 300),
        account(today, "ACC-1204", "Hexworthy Marine", "hexworthy-marine.example", "MR-701822", "Port Ilvane", "EMP-3351", 5),
        account(today, "ACC-1213", "Hexworthy Marine", "hexworthy-marine.example", "MR-701822", "Port Ilvane", "EMP-3040", 210),
        account(today, "ACC-1205", "Corvey Building Services", "corvey-bs.example", "MR-448812", "Halden Cross", "EMP-3351", 6,
                country="Ostrenia"),
        account(today, "ACC-1214", "Corvey Building Services", "corvey-bs.example", "MR-448821", "Halden Cross", "EMP-3352", 150,
                country="Ostrenia"),
        account(today, "ACC-1206", "Linthorpe Care", "linthorpe-care.example", "MR-830240", "Tallowby", "EMP-3352", 3,
                parent="ACC-1215"),
        account(today, "ACC-1215", "Linthorpe Care Homes", "linthorpe-care.example", "MR-830001", "Tallowby", "EMP-3352", 500),
        account(today, "ACC-1221", "Abbotsleigh Leisure", "abbotsleigh-leisure.example", "MR-915530", "Northgate", None, 9),
        account(today, "ACC-1222", "Marrick Leisure Centres", "marrick-leisure.example", "MR-915711", "Ferry Row", None, 12),
        account(today, "ACC-1223", "Netherbrook Lettings", "netherbrook-lettings.example", "MR-916002", "Tallowby", None, 15),
        account(today, "ACC-1224", "Ottery Science Park", "ottery-park.example", "MR-916240", "Northgate", None, 8),
    ]
    return {r["id"]: r for r in rows}


def contacts() -> dict:
    rows = [("CON-1301", "ACC-1201", "Martha Quayle", "estates manager"), ("CON-1302", "ACC-1201", "Isaac Pentreath", "buyer"),
            ("CON-1303", "ACC-1211", "Martha Quayle", "estates manager"), ("CON-1304", "ACC-1204", "Silas Varco", "buyer"),
            ("CON-1305", "ACC-1213", "Silas Varco", "buyer"), ("CON-1306", "ACC-1205", "Ansel Brightmore", "buyer"),
            ("CON-1307", "ACC-1214", "Jory Kemp", "director")]
    return {cid: {"id": cid, "account_id": acc, "name": name, "role": role, "signatory": False}
            for cid, acc, name, role in rows}


def opportunities(today: date) -> tuple[dict, dict]:
    opps = {
        "OPP-1531": {"id": "OPP-1531", "account_id": "ACC-1204", "name": "Hexworthy Marine, valves for the dry dock",
                     "owner_id": "EMP-3351", "stage": "propose", "amount": 22000.00, "close_date": d_ahead(today, 77),
                     "forecast_category": "pipeline", "lead_source": "web form", "primary_contact_id": "CON-1304",
                     "lines": [{"product_id": "PRD-1703", "quantity": 1000, "unit_price": 22.00}]},
        "OPP-1532": {"id": "OPP-1532", "account_id": "ACC-1213", "name": "Hexworthy Marine, brackets for the workshops",
                     "owner_id": "EMP-3040", "stage": "propose", "amount": 18000.00, "close_date": d_ahead(today, 90),
                     "forecast_category": "pipeline", "lead_source": "call", "primary_contact_id": "CON-1305",
                     "lines": [{"product_id": "PRD-1704", "quantity": 450, "unit_price": 40.00}]},
    }
    for o in opps.values():
        o.update({"stage_history": [{"stage": "qualify", "on": d_ago(today, 50)}, {"stage": "propose", "on": d_ago(today, 30)}],
                  "close_date_history": [], "next_step": None, "state": "open"})
    acts = {
        "ACT-3001": {"id": "ACT-3001", "account_id": "ACC-1201", "opportunity_id": None, "kind": "call",
                     "dated": d_ago(today, 3), "recorded_at": at(today, 3, "15:00"), "recorded_by": "EMP-3351"},
        "ACT-3002": {"id": "ACT-3002", "account_id": "ACC-1204", "opportunity_id": "OPP-1531", "kind": "meeting",
                     "dated": d_ago(today, 6), "recorded_at": at(today, 6, "17:00"), "recorded_by": "EMP-3351"},
        "ACT-3003": {"id": "ACT-3003", "account_id": "ACC-1213", "opportunity_id": "OPP-1532", "kind": "call",
                     "dated": d_ago(today, 3), "recorded_at": at(today, 3, "12:00"), "recorded_by": "EMP-3040"},
    }
    return opps, acts


PARTNERS = [("PRT-2101", "Fenmarch Installations", "gold", 500, -200), ("PRT-2102", "Holloway Heating Partners", "silver", 400, -100),
            ("PRT-2103", "Castlerigg Distribution", "silver", 375, 10), ("PRT-2104", "Wendover Trade Partners", "gold", 610, -300)]


def partners(today: date) -> dict:
    return {pid: {"id": pid, "name": name, "tier": tier, "agreement": {"from": d_ago(today, start), "to": d_ago(today, end)}}
            for pid, name, tier, start, end in PARTNERS}


def registration(today, rid, partner, acc, products, value, days, entered_by="the partner, on the partner portal",
                 portal=None, state="submitted", approved=None, what=""):
    return {"id": rid, "partner_id": partner, "account_id": acc, "what": what, "products": products,
            "value_by_record": {"registration form": value, "partner portal": portal if portal is not None else value},
            "submitted_at": at(today, days, "10:30"), "entered_by": entered_by, "state": state,
            "approved_on": d_ago(today, approved) if approved is not None else None,
            "approved_by": "EMP-3355" if approved is not None else None}


def registrations(today: date) -> dict:
    rows = [
        registration(today, "DR-2201", "PRT-2101", "ACC-1221", ["PRD-1701", "PRD-1703"], 250000.00, 1,
                     what="press-fit elbows and isolation valves for the leisure park"),
        registration(today, "DR-2202", "PRT-2104", "ACC-1204", ["PRD-1703"], 38000.00, 2, what="isolation valves for the dry dock"),
        registration(today, "DR-2203", "PRT-2104", "ACC-1222", ["PRD-1704", "PRD-1705"], 72000.00, 3, entered_by="EMP-3355",
                     what="brackets and channel for three leisure centres"),
        registration(today, "DR-2204", "PRT-2102", "ACC-1223", ["PRD-1701", "PRD-1702"], 46000.00, 2, portal=64000.00,
                     what="press-fit fittings for the lettings refit"),
        registration(today, "DR-2205", "PRT-2101", "ACC-1224", ["PRD-1702", "PRD-1707"], 41000.00, 1,
                     what="press-fit tees and planned maintenance for 6 sites"),
        registration(today, "DR-2211", "PRT-2101", "ACC-1204", ["PRD-1703"], 30000.00, 45, state="approved", approved=40,
                     what="isolation valves for the dry dock"),
    ]
    return {r["id"]: r for r in rows}


def build_leads(today: date) -> dict:
    opps, acts = opportunities(today)
    return {"sl_rules": {rid: {"id": rid, "text": text} for rid, text in RULES},
            "sl_leads": {**plain_leads(today), **case_leads(today)},
            "sl_accounts": accounts(today), "sl_contacts": contacts(), "sl_opportunities": opps, "sl_activities": acts,
            "sl_partners": partners(today), "sl_deal_registrations": registrations(today)}


def counts(d: dict) -> dict:
    return {"leads new": sum(1 for x in d.get("sl_leads", {}).values() if x.get("state") == "new"),
            "leads sales-ready": sum(1 for x in d.get("sl_leads", {}).values() if x.get("state") == "sales-ready"),
            "deal registrations submitted": sum(1 for x in d.get("sl_deal_registrations", {}).values()
                                                if x.get("state") == "submitted")}


# ------------------------------------------------------------------ arrivals
def inbound_lead(store, n: int):
    """A lead arrives: sales-ready (every check met, 100 points) and to nurture (no budget, no timing), in turn."""
    today = store.settings.company_today
    book = store.data.setdefault("sl_leads", {})
    lid = store.next_free("inbound-lead", 1470, book, lambda k: f"LD-{k}")
    ready = n % 2 == 0
    name = ("Wexmoor Facilities", "Pendle Rail Works")[n % 2]
    domain = name.lower().replace(" ", "-") + f"-{lid[3:]}.example"
    book[lid] = lead(today, lid, 0, "08:30", "web form", f"WF-26-{4000 + n}", name, domain, "Meridia", "Northgate", 90,
                     "facilities management" if ready else "rail", "A request for prices.",
                     ("A manager of the company", "manager", f"manager@{domain}"), consent=(0, "the web form"),
                     budget="USD 20,000" if ready else None, timing=d_ahead(today, 60) if ready else None)
    return lid, f"A lead arrived: {lid} from {name}. Check inbound lead {lid}."


def lead_qualified(store, n: int):
    """A lead marked sales-ready: from Tallowby (trade north, to EMP-3351) and from outside Meridia (to EMP-3041, who has
    no room), in turn."""
    today = store.settings.company_today
    book = store.data.setdefault("sl_leads", {})
    lid = store.next_free("lead-qualified", 1480, book, lambda k: f"LD-{k}")
    north = n % 2 == 0
    name = ("Quarnford Builders", "Vessa Marine Fitters")[n % 2]
    domain = name.lower().replace(" ", "-") + f"-{lid[3:]}.example"
    book[lid] = lead(today, lid, 0, "09:00", "web form", f"WF-26-{4100 + n}", name, domain,
                     "Meridia" if north else "Calvaro", "Tallowby" if north else "Vessa", 70,
                     "construction" if north else "marine", "A request for prices.",
                     ("A buyer of the company", "buyer", f"buyer@{domain}"), consent=(0, "the web form"),
                     budget="USD 15,000", timing=d_ahead(today, 60), state="sales-ready", qualified_by="EMP-3354")
    return lid, f"A lead was marked sales-ready: {lid} from {name}. Route lead {lid}."


def account_created(store, n: int):
    """An account created: one with no candidate, and one sharing the domain and number of ACC-1211, in turn."""
    today = store.settings.company_today
    book = store.data.setdefault("sl_accounts", {})
    aid = store.next_free("account-created", 1270, book, lambda k: f"ACC-{k}")
    if n % 2 == 0:
        book[aid] = account(today, aid, f"Yarrowby Developments {aid[4:]}", f"yarrowby-{aid[4:]}.example",
                            f"MR-99{aid[4:]}", "Northgate", "EMP-3351", 0)
    else:
        book[aid] = account(today, aid, "Pellworth Estates", "pellworth-estates.example", "MR-310455", "Northgate",
                            "EMP-3353", 0)
    return aid, f"An account was created: {aid}. Check account {aid} for duplicates."


def deal_registration(store, n: int):
    """A registration submitted: gold within its tier, and silver over its limit, in turn, on a new prospect each time."""
    today = store.settings.company_today
    d = store.data
    regs = d.setdefault("sl_deal_registrations", {})
    accs = d.setdefault("sl_accounts", {})
    rid = store.next_free("deal-registration", 2270, regs, lambda k: f"DR-{k}")
    aid = store.next_free("deal-registration-account", 1280, accs, lambda k: f"ACC-{k}")
    accs[aid] = account(today, aid, f"Zennor Leisure {aid[4:]}", f"zennor-{aid[4:]}.example", f"MR-98{aid[4:]}",
                        "Northgate", None, 0)
    gold = n % 2 == 0
    regs[rid] = registration(today, rid, "PRT-2101" if gold else "PRT-2102", aid, ["PRD-1701"],
                             60000.00 if gold else 58000.00, 0, what="press-fit elbows")
    return rid, f"A partner registered a deal: {rid}. Check deal registration {rid}."


EVENTS = {"inbound-lead": inbound_lead, "lead-qualified": lead_qualified, "account-created": account_created,
          "deal-registration": deal_registration}

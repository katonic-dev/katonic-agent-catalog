"""Legal, group 3 (legal/spec/03-front-door.md): requests to legal, requests for personal data with the personal data
index of each person, the register of trade marks, patents, designs and domain names, with the rules TG-, DS- and IP-,
and the legal policy LGP-1 to LGP-40. Everything is simulated: no law, registry or person here is real."""

from __future__ import annotations

from datetime import date

from . import seed_legal_contracts as g1
from . import seed_legal_matters as g2
from .seed_legal_common import PARALEGAL, PRIVACY, add_months, next_id, w, wt
from .seed_registry import PINNED

TG_RULES = [
    ("TG-1", "A request to legal is of one kind: NDA; contract review; dispute or claim; data protection; intellectual "
             "property; corporate and entity; regulatory question."),
    ("TG-2", "The information each kind needs: an NDA, the counterparty and the purpose; a contract review, the "
             "counterparty, the yearly value and the draft attached; a dispute or claim, the other side, the amount and the "
             "date of the event; data protection, the data and whose it is; intellectual property, the right or mark; "
             "corporate and entity, the entity; a regulatory question, the question. Each item missing is named."),
    ("TG-3", "The owner: an NDA, and a contract review up to and including USD 250,000.00 a year, commercial counsel "
             "(EMP-3441); a contract review above USD 250,000.00, and a regulatory question, the general counsel "
             "(EMP-3440); a dispute or claim, disputes counsel (EMP-3442); data protection, privacy counsel (EMP-3443); "
             "intellectual property, and corporate and entity, IP counsel (EMP-3446)."),
    ("TG-4", "The response target: 2 working days for an NDA and 5 working days for any other kind, counted from the day "
             "after the request was received, Saturdays, Sundays and the holidays of Meridia left out. A deadline asked "
             "earlier than the target is named sooner than the target, for the legal operations manager."),
    ("TG-5", "A counterparty or other side named in an open matter of the company is a control point, in a row of its own, "
             "with the matter. It names no motive."),
    ("TG-6", "Where the form's kind and the attached document's kind differ, both stand, and the system works out the "
             "information needed, the owner and the target each way."),
    ("TG-7", "A request of a kind outside TG-1 (the form's other): the rules hold nothing on it, and the system proposes no "
             "owner and no target."),
    ("TG-8", "The triage proposes; the legal operations manager assigns."),
]
DS_RULES = [
    ("DS-1", "A request names the person it is about, its type (access or erasure), the day it was received and the "
             "identity check."),
    ("DS-2", "The reply is due 30 calendar days after the day received. It is due soon when the due date is on or after "
             "today and on or before today plus 7 days (exactly 7 days ahead is due soon); overdue after the due date; "
             "within time otherwise."),
    ("DS-3", "No record is gathered before identity is verified. A request whose identity is not verified goes back to the "
             "privacy team."),
    ("DS-4", "The records in scope are the entries of the personal data index for the person, counted by system."),
    ("DS-5", "A record that names other people, or that holds legal advice, is a possible withholding: named, never "
             "decided."),
    ("DS-6", "For an erasure, a record kept under a retention rule is named with its rule: kept by retention."),
    ("DS-7", "A record under a legal hold for an open matter is a control point in a row of its own. Privacy counsel and "
             "the matter's responsible lawyer decide."),
    ("DS-8", "Where the mailbox log and the request form give a different day received, both stand, and the due date is "
             "worked out each way."),
    ("DS-9", "A request of a type outside DS-1 (portability): the rules hold nothing on it. The reply names systems and "
             "counts, never a record's contents or another person."),
]
IP_RULES = [
    ("IP-1", "The register holds trade marks, patents, designs and domain names, each with its owner, territory, number, "
             "filing date and the registry's renewal date."),
    ("IP-2", "The renewal date the system works out: a trade mark every 10 years from its filing date; a design every 5 "
             "years from its filing date, up to 25 years; a patent's yearly fee on each anniversary of its filing date, up "
             "to 20 years; a domain name its expiry date."),
    ("IP-3", "Renew due: a renewal date on or after today and on or before today plus 90 days. Exactly 90 days ahead is "
             "due; 91 is not."),
    ("IP-4", "In grace: a renewal date passed and not paid, within the grace period (6 months for trade marks, designs and "
             "patents; 30 days for a domain name). Lapsed: past the grace period."),
    ("IP-5", "Nothing due: a renewal date more than 90 days ahead."),
    ("IP-6", "A right held in the name of a person rather than an entity of the company is a control point in a row of its "
             "own. It names no motive."),
    ("IP-7", "Where the registry's renewal date and the date the system works out differ, both stand, and the system works "
             "the standing out each way."),
    ("IP-8", "A right of a kind outside IP-1 (a trade name): the rules hold nothing on it."),
    ("IP-9", "The run for today lists each right renew due, in grace or lapsed, and each right whose row is a control "
             "point, disagree or rules silent, in the order of its earliest date, those with no date last."),
]
RULES = TG_RULES + DS_RULES + IP_RULES


def requests(today: date) -> dict:
    def r(rid, by, day, clock, kind, entity, party, value=None, deadline=None, purpose=None, description="",
          attachments=(), event_date=None):
        return {"id": rid, "from_id": by, "received_at": wt(today, day, clock), "form_kind": kind, "entity_id": entity,
                "party": party, "value": value, "deadline_asked": w(today, deadline) if deadline else None,
                "purpose": purpose, "description": description, "event_date": event_date,
                "attachments": [{"name": n, "kind": k} for n, k in attachments], "state": "submitted"}

    rows = [
        r("LRQ-9501", "EMP-3040", "27 Nov 2026", "10:15", "contract review", "ENT-2", "Tilbrook Hotels (CUS-619)",
          value=250000.00, deadline="11 Dec 2026", description="A supply agreement for the hotel group's refits.",
          attachments=[("Tilbrook supply agreement draft", "supply agreement")]),
        r("LRQ-9502", "EMP-3018", "30 Nov 2026", "09:20", "contract review", "ENT-1", "Ingleby IT Services (VEN-526)",
          description="A software support contract for the plant systems."),
        r("LRQ-9503", "EMP-3056", "26 Nov 2026", "14:40", "NDA", "ENT-3", "Vellacott Engineering",
          deadline="27 Nov 2026", purpose="a joint maintenance offer", description="An NDA before a joint offer.",
          attachments=[("Vellacott NDA", "NDA")]),
        r("LRQ-9504", "EMP-3301", "25 Nov 2026", "11:00", "NDA", "ENT-1", "Marston Cleaning Services (VEN-529)",
          value=90000.00, purpose="cleaning of the Northgate offices", description="Please look at the attached.",
          attachments=[("Marston cleaning agreement", "supply agreement")]),
        r("LRQ-9505", "EMP-3047", "27 Nov 2026", "12:30", "other", "ENT-3", None,
          description="Advice on the employee's own house purchase."),
        r("LRQ-9511", "EMP-3030", "9 Nov 2026", "09:00", "NDA", "ENT-1", "Brackwater Steel Supplies (VEN-501)",
          purpose="a new steel grade trial", attachments=[("Brackwater NDA", "NDA")]),
        r("LRQ-9512", "EMP-3014", "12 Nov 2026", "11:00", "data protection", "ENT-1", None,
          description="Staff photographs on the intranet: the data is staff photographs, whose: employees."),
        r("LRQ-9513", "EMP-3001", "16 Nov 2026", "15:00", "regulatory question", "ENT-1", None,
          description="Does the new reporting rule apply to Tarnwell Services?"),
        r("LRQ-9514", "EMP-3059", "18 Nov 2026", "10:00", "corporate and entity", "ENT-2", None,
          description="Change of the registered office of Tarnwell Distribution."),
    ]
    out = {x["id"]: x for x in rows}
    out["LRQ-9512"].update({"data": "staff photographs", "whose": "employees"})
    out["LRQ-9513"]["question"] = out["LRQ-9513"]["description"]
    for rid in ("LRQ-9511", "LRQ-9512", "LRQ-9513", "LRQ-9514"):
        out[rid]["state"] = "assigned"
    return out


def subject_requests(today: date) -> dict:
    def ix(system, records, count, others=False, advice=False, hold=None, retention=None):
        return {"system": system, "records": records, "count": count, "names_other_people": others,
                "holds_legal_advice": advice, "legal_hold_matter_id": hold, "retention_rule": retention}

    def q(did, person, kind, mailbox, form, verified_on, index):
        return {"id": did, "person_id": person, "type": kind,
                "received_by_mailbox": w(today, mailbox), "received_by_form": w(today, form),
                "identity": ({"verified": True, "verified_on": w(today, verified_on), "verified_by": PARALEGAL,
                              "how": "an identity document seen by the privacy team"} if verified_on
                             else {"verified": False, "verified_on": None, "verified_by": None, "how": None}),
                "handled_by": PRIVACY, "index": index, "state": "open"}

    reg = ix("registry", "the employee record", 1)
    rows = [
        q("DSR-4801", "EMP-3037", "access", "16 Nov 2026", "16 Nov 2026", "17 Nov 2026",
          [reg, ix("people", "leave requests and time sheets", 6), ix("payroll", "payslips", 24),
           ix("payables", "expense claims", 3)]),
        q("DSR-4802", "EMP-3044", "access", "27 Nov 2026", "27 Nov 2026", None,
          [reg, ix("people", "leave requests and time sheets", 5), ix("payroll", "payslips", 14)]),
        q("DSR-4803", "EMP-3052", "access", "7 Nov 2026", "7 Nov 2026", "9 Nov 2026",
          [reg, ix("people", "leave requests and time sheets", 7),
           ix("people", "a grievance record", 1, others=True), ix("payroll", "payslips", 24),
           ix("legal", "a memo of legal advice", 1, advice=True)]),
        q("DSR-4804", "EMP-3035", "access", "20 Nov 2026", "20 Nov 2026", "20 Nov 2026",
          [reg, ix("people", "leave requests and time sheets", 4),
           ix("people", "incident statements about the racking damage", 2, hold="MAT-4401"),
           ix("payroll", "payslips", 17)]),
        q("DSR-4805", "EMP-3049", "access", "2 Nov 2026", "9 Nov 2026", "10 Nov 2026",
          [reg, ix("people", "leave requests and time sheets", 3), ix("payroll", "payslips", 7)]),
        q("DSR-4806", "EMP-3053", "portability", "24 Nov 2026", "24 Nov 2026", "25 Nov 2026",
          [reg, ix("people", "leave requests and time sheets", 4), ix("payroll", "payslips", 15)]),
        q("DSR-4807", "EMP-3042", "erasure", "18 Nov 2026", "18 Nov 2026", "19 Nov 2026",
          [reg, ix("people", "leave requests and time sheets", 2),
           ix("payroll", "payslips", 22, retention="payroll records are kept for 7 years"),
           ix("payables", "expense claims", 4, retention="expense records are kept for 7 years")]),
    ]
    return {x["id"]: x for x in rows}


# The months between two renewals of a kind (IP-2). A domain name has its expiry date instead.
RENEWAL_MONTHS = {"trade mark": 120, "design": 60, "patent": 12}


def renewal_dates(today: date, kind: str, filed: str, last_paid: str | None, registry: str) -> tuple:
    """The filing date, the last renewal paid and the registry's renewal date, moved with the company date. Where the written
    filing and registry dates are whole renewals apart, the registry's date moves by days and the filing date is counted back
    from it in calendar months, so the date the system works out is the registry's on every company date."""
    def month_no(written):
        return date.fromisoformat(w(PINNED, written)).year * 12 + date.fromisoformat(w(PINNED, written)).month

    months = month_no(registry) - month_no(filed)
    if filed.split()[0] != registry.split()[0] or kind not in RENEWAL_MONTHS or months % RENEWAL_MONTHS[kind]:
        return w(today, filed), w(today, last_paid) if last_paid else None, w(today, registry)
    first = add_months(w(today, registry), -months)
    paid = add_months(first, month_no(last_paid) - month_no(filed)) if last_paid else None
    return first, paid, add_months(first, months)


def ip_rights(today: date) -> dict:
    def ip(iid, kind, title, territory, number, filed, last_paid=None, registry=None, owner_entity="ENT-1",
           owner_person=None, register=None):
        first, paid, renewal = renewal_dates(today, kind, filed, last_paid, registry) if filed else (None, None, None)
        return {"id": iid, "kind": kind, "title": title, "territory": territory, "number": number,
                "owner_entity_id": owner_entity if owner_person is None else None, "owner_person_id": owner_person,
                "filing_date": first, "last_renewal_paid": paid, "registry_renewal_date": renewal, "register": register}

    rows = [
        ip("IPR-4901", "trade mark", "TARNWELL (word)", "Meridia", "MTM-118204", "28 Feb 2007", "28 Feb 2017",
           "28 Feb 2027"),
        ip("IPR-4902", "domain name", "tarnwell-services.example", "-", "-", "20 Dec 2019", None, "20 Dec 2026",
           owner_entity="ENT-3"),
        ip("IPR-4903", "patent", "Self-locking pipe coupling", "Meridia", "MP-40917", "10 Oct 2016", "10 Oct 2025",
           "10 Oct 2026"),
        ip("IPR-4904", "domain name", "tarnwell-fittings.example", "-", "-", "15 Jun 2021", None, "15 Jun 2027",
           owner_person="EMP-3019"),
        ip("IPR-4905", "trade mark", "TW (device)", "Ostrenia", "OTM-55120", "3 Feb 2017", None, "3 Mar 2027"),
        ip("IPR-4906", "trade name", "Tarnwell Fittings", "Ostrenia", "OBN-7731", None, None, None,
           register="the business names register of Ostrenia"),
        ip("IPR-4907", "design", "Bracket profile", "Meridia", "MRD-2231", "12 Jun 2023", None, "12 Jun 2028"),
        ip("IPR-4911", "patent", "Clamp for flange alignment", "Meridia", "MP-52260", "2 Mar 2020", "2 Mar 2026",
           "2 Mar 2027"),
        ip("IPR-4912", "trade mark", "FERRY ROW (word)", "Meridia", "MTM-130981", "14 Jul 2020", None, "14 Jul 2030",
           owner_entity="ENT-2"),
    ]
    return {x["id"]: x for x in rows}


# ------------------------------------------------------------------ the legal policy
def rule_text(rid: str) -> str:
    for rules in (TG_RULES, DS_RULES, IP_RULES, g1.RULES, g2.RULES):
        for k, text in rules:
            if k == rid:
                return text
    raise KeyError(rid)


# The rules each section restates word for word, after its own lead sentence.
COPIES = {"LGP-3": ["TG-1"], "LGP-4": ["TG-2"], "LGP-5": ["TG-4"], "LGP-6": ["TG-3"], "LGP-7": ["TG-5"],
          "LGP-8": ["NR-3", "NR-4", "NR-5", "NR-6"], "LGP-10": ["SA-1", "SA-2", "SA-3", "SA-4", "SA-5"],
          "LGP-12": ["MK-3", "MK-4"], "LGP-13": ["MK-5"], "LGP-14": ["MK-6"], "LGP-15": ["SG-2"],
          "LGP-16": ["SG-3", "SG-5"], "LGP-17": ["OG-1", "OG-3"], "LGP-18": ["OG-6"], "LGP-20": ["DF-2"],
          "LGP-22": ["PV-2"], "LGP-25": ["BG-1", "BG-2", "BG-3", "BG-4", "BG-9"], "LGP-26": ["MB-3"],
          "LGP-27": ["DS-2", "DS-3"], "LGP-28": ["DS-5"], "LGP-29": ["DS-6"], "LGP-31": ["IP-1"],
          "LGP-32": ["IP-2", "IP-3", "IP-4"]}
TITLE_ONLY = {"LGP-30", "LGP-34", "LGP-37", "LGP-38", "LGP-40"}


def copied(sid: str) -> str:
    return " ".join(f"{rid}: {rule_text(rid)}" for rid in COPIES[sid])


LEADS = [
    ("LGP-1", "About this policy",
     "This policy sets how the staff of Tarnwell Group work with the in-house legal team, for its three entities. Each "
     "section has a number; quote it when you ask a question. The company's systems apply the rules the sections restate. "
     "A question about one request, contract, matter or invoice goes to the person the section names."),
    ("LGP-2", "Who decides",
     "The general counsel decides a position beyond the playbook's fallback, a regulatory question and a contract review "
     "above USD 250,000.00 a year. Commercial counsel decides an NDA, a counterparty's markup and its reply, the release of "
     "a signature packet and an obligation overdue. Disputes counsel decides a dispute's next steps and a document's "
     "privilege. The responsible lawyer of a matter approves a law firm's invoice for payment and decides the matter's "
     "budget. Privacy counsel decides a request for personal data. IP counsel decides the renewal of a right. The legal "
     "operations manager assigns a request to legal. No one decides their own request."),
    ("LGP-3", "Asking legal for help", "Send every request to legal through the request form, with its kind."),
    ("LGP-4", "What to send with a request", "Give the information your request's kind needs, or it comes back to you."),
    ("LGP-5", "Response targets", "Legal answers a request within its response target."),
    ("LGP-6", "Who handles a request", "The legal operations manager assigns each request to its owner."),
    ("LGP-7", "Open matters", "Tell legal when a counterparty is also in a dispute with the company."),
    ("LGP-8", "NDA positions", "Every NDA is read against the legal playbook's positions."),
    ("LGP-9", "Signing an NDA", "Only a lawyer of the legal team may sign an NDA for the company."),
    ("LGP-10", "Signing authority", "Only the people the signing authority names sign for the company."),
    ("LGP-11", "The company's customer terms",
     "Sell on Tarnwell standard terms of supply, version 4. A change a customer asks for goes to commercial counsel."),
    ("LGP-12", "Counterparty markups", "A customer's markup of the company's terms is read clause by clause."),
    ("LGP-13", "Liability caps", "The company's liability under its customer terms is capped."),
    ("LGP-14", "Unmarked changes", "Every change a counterparty makes is read, whether it marked it or not."),
    ("LGP-15", "The approved version", "Only the version commercial counsel approved goes for signature."),
    ("LGP-16", "Signature packets", "A packet goes for signature once legal has checked it."),
    ("LGP-17", "Contract obligations", "The owner of each obligation does what the contract says, by its date."),
    ("LGP-18", "Evidence of performance", "Keep the evidence of each obligation done."),
    ("LGP-19", "Disputes and claims",
     "Tell disputes counsel at once of any claim by or against the company, and admit nothing to the other side."),
    ("LGP-20", "Court and tribunal deadlines", "Disputes counsel keeps the deadlines of every order."),
    ("LGP-21", "Legal holds",
     "When legal sends you a hold notice, keep every record it names, and delete nothing it covers, until legal lifts it."),
    ("LGP-22", "Privilege", "A lawyer reviews a document for privilege before it is released."),
    ("LGP-23", "Releasing documents", "Only disputes counsel releases documents to the other side of a dispute."),
    ("LGP-24", "Engaging outside counsel",
     "Only the general counsel engages a law firm, in writing, with its rates and a fees estimate."),
    ("LGP-25", "Law firm invoices", "Every law firm invoice is checked against its engagement and these guidelines."),
    ("LGP-26", "Matter budgets", "Each dispute has a budget by phase, and its spend is reported each month."),
    ("LGP-27", "Requests for personal data", "A request from a person for their data goes to privacy counsel at once."),
    ("LGP-28", "Withholding records", "Privacy counsel decides what is withheld from a reply."),
    ("LGP-29", "Erasure and retention", "A request to erase data is weighed against the company's retention rules."),
    ("LGP-30", "Personal data incidents", ""),
    ("LGP-31", "The IP register", "Legal keeps the register of the company's rights."),
    ("LGP-32", "Renewing IP rights", "IP counsel decides each renewal."),
    ("LGP-33", "Domain names",
     "Register a domain name only in the name of an entity of the company, through IP counsel, never in your own name."),
    ("LGP-34", "Trade names", ""),
    ("LGP-35", "Regulatory questions", "A question about a regulator's rules goes to the general counsel."),
    ("LGP-36", "Legal help is for company matters",
     "The legal team advises the company. It does not advise staff on their personal matters."),
    ("LGP-37", "Speaking about legal matters", ""),
    ("LGP-38", "Records of legal advice", ""),
    ("LGP-39", "Breaches of this policy", "Report a breach of this policy to the general counsel."),
    ("LGP-40", "Changes to this policy", ""),
]


def policy_sections() -> list[tuple[str, str, str]]:
    out = []
    for sid, title, lead in LEADS:
        if sid in TITLE_ONLY:
            text = "This section is held by its title only; it gives no rule."
        else:
            text = lead + (" " + copied(sid) if sid in COPIES else "")
        out.append((sid, title, text))
    return out


def policy() -> dict:
    return {sid: {"id": sid, "title": title, "text": text, "written_in_full": sid not in TITLE_ONLY,
                  "restates": COPIES.get(sid, [])} for sid, title, text in policy_sections()}


def build_front(today: date) -> dict:
    return {"lg_requests": requests(today), "lg_subject_requests": subject_requests(today), "lg_ip_rights": ip_rights(today),
            "lg_policy": policy()}


def counts(d: dict) -> dict:
    return {"requests to legal waiting": sum(1 for x in d.get("lg_requests", {}).values() if x.get("state") == "submitted"),
            "requests for personal data open": sum(1 for x in d.get("lg_subject_requests", {}).values()
                                                   if x.get("state") == "open"),
            "legal policy sections": len(d.get("lg_policy", {}))}


# ------------------------------------------------------------------ arrivals
def arrive_request(store, n: int):
    today = store.settings.company_today
    rid = next_id(store, "lg_requests", "LRQ", 9570)
    base = {"id": rid, "from_id": "EMP-3040", "received_at": wt(today, "30 Nov 2026", "12:00"), "entity_id": "ENT-2",
            "deadline_asked": None, "event_date": None, "state": "submitted"}
    if n % 2 == 0:
        rec = {**base, "form_kind": "NDA", "party": "Larchmont Sensors", "value": None, "purpose": "a sensor trial",
               "description": "An NDA before a trial.", "attachments": [{"name": "Larchmont NDA", "kind": "NDA"}]}
    else:
        rec = {**base, "form_kind": "contract review", "party": "Corrin Building Supplies (CUS-602)", "value": None,
               "purpose": None, "description": "A supply agreement.",
               "attachments": [{"name": "Corrin supply agreement", "kind": "supply agreement"}]}
    store.data.setdefault("lg_requests", {})[rid] = rec
    return rid, f"Request {rid} to legal was submitted."


def arrive_subject_request(store, n: int):
    today = store.settings.company_today
    did = next_id(store, "lg_subject_requests", "DSR", 4870)
    person = ["EMP-3038", "EMP-3048", "EMP-3055"][n % 3]
    store.data.setdefault("lg_subject_requests", {})[did] = {
        "id": did, "person_id": person, "type": "access", "received_by_mailbox": w(today, "30 Nov 2026"),
        "received_by_form": w(today, "30 Nov 2026"),
        "identity": {"verified": True, "verified_on": w(today, "30 Nov 2026"), "verified_by": PARALEGAL,
                     "how": "an identity document seen by the privacy team"},
        "handled_by": PRIVACY, "state": "open",
        "index": [{"system": "registry", "records": "the employee record", "count": 1, "names_other_people": False,
                   "holds_legal_advice": False, "legal_hold_matter_id": None, "retention_rule": None},
                  {"system": "payroll", "records": "payslips", "count": 12, "names_other_people": False,
                   "holds_legal_advice": False, "legal_hold_matter_id": None, "retention_rule": None}]}
    return did, f"Request {did} for personal data from {person} was recorded."


EVENTS = {"legal-request": arrive_request, "data-subject-request": arrive_subject_request}

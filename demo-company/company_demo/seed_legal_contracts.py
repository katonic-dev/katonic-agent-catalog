"""Legal, group 1 (legal/spec/01-contracts.md): the legal playbook LPB-1 to LPB-12, NDAs received, the company's customer
agreements and the counterparties' markups, signature packets with the signing authority, and the obligations register,
with the rules NR-, MK-, SG- and OG-. Everything is simulated."""

from __future__ import annotations

import copy
from datetime import date

from .seed_legal_common import COMMERCIAL, PARALEGAL, day_month, rules_table, w, wt

NR_RULES = [
    ("NR-1", "An NDA under review names its counterparty, who asked for it, its purpose, whether it is mutual, and each "
             "clause with its topic and the figure it gives."),
    ("NR-2", "Each term LPB-1 requires is present when a clause of the NDA gives its topic, and missing when none does. "
             "Each missing term is named."),
    ("NR-3", "The confidentiality period (LPB-2): up to and including 3 years is standard; above 3 up to and including 5 "
             "years is fallback; above 5 years, or no end, is beyond the fallback. Exactly 3 years is standard and exactly "
             "5 years is fallback."),
    ("NR-4", "The governing law (LPB-3): the law of Meridia is standard, the law of Ostrenia is fallback, any other law is "
             "beyond the fallback."),
    ("NR-5", "Non-solicitation of staff (LPB-4): none is standard; mutual and up to and including 12 months is fallback; "
             "longer, or binding the company only, is beyond the fallback."),
    ("NR-6", "Return or destruction (LPB-5): at least 30 days after a request is standard; 15 up to and including 29 days "
             "is fallback; under 15 days is beyond the fallback."),
    ("NR-7", "A residuals clause, liquidated damages or a penalty (LPB-6) is beyond the fallback, whatever its figure; none "
             "is standard."),
    ("NR-8", "Where a clause and the NDA's cover schedule give a different figure for one term, both stand, and the system "
             "works the term out each way. A clause whose topic the playbook does not hold: the playbook is silent and the "
             "rules hold nothing on it."),
    ("NR-9", "A counterparty that is the other side of an open matter of the company is a control point, named in a row of "
             "its own with the matter; it names no motive. For each term that is not standard the system gives the "
             "playbook's standard wording as a reply point; nothing is sent."),
]
MK_RULES = [
    ("MK-1", "A markup names the agreement it marks up, the template version, who sent it and when, and the clauses the "
             "counterparty lists as changed."),
    ("MK-2", "The system compares each clause of the markup with the template's clause of the same number: unchanged, "
             "changed or deleted. A clause the template does not hold is added."),
    ("MK-3", "A changed clause of a wording topic (clauses 1, 2, 3, 5, 10 and 11) is wording changed: commercial counsel "
             "reads it; no position applies."),
    ("MK-4", "A changed or deleted clause that holds a playbook position (clauses 4, 6, 7, 8, 9 and 12, positions LPB-7 to "
             "LPB-12) is standard, fallback or beyond the fallback by the figure the markup gives. A deleted clause gives "
             "no figure, and the position falls as the playbook says (liability with no cap is beyond the fallback)."),
    ("MK-5", "The liability cap is given in percent of the agreement's yearly value. A cap equal to the yearly value is "
             "standard; exactly 150.0% is fallback."),
    ("MK-6", "A clause the system finds changed, deleted or added that the counterparty's list does not name is an "
             "unmarked change: a control point in a row of its own after the clause's row. It names no motive."),
    ("MK-7", "Where the agreement's record and its pricing schedule give a different yearly value, both stand, and the "
             "system works the liability cap out each way."),
    ("MK-8", "An added clause whose topic the playbook does not hold: the playbook is silent and the rules hold nothing on "
             "it."),
    ("MK-9", "For each row fallback or beyond the fallback, the system gives the playbook's standard wording as a reply "
             "point. Nothing is sent."),
]
SA_RULES = [
    ("SA-1", "An NDA: the general counsel, commercial counsel, or the managing director of the entity it binds."),
    ("SA-2", "A customer agreement up to and including USD 250,000.00 a year: the sales director, or the managing director "
             "of the contracting entity."),
    ("SA-3", "A customer agreement above USD 250,000.00 up to and including USD 1,000,000.00 a year: the managing director "
             "of the contracting entity, or the chief financial officer."),
    ("SA-4", "A customer agreement above USD 1,000,000.00 a year: the chief executive."),
    ("SA-5", "Each limit is in USD a year, and a value equal to a limit is within it."),
]
SG_RULES = [
    ("SG-1", "A packet names the agreement or NDA, the version commercial counsel approved with who approved it and when, "
             "the final version for signature, the company's signatory, the counterparty's signatory and the entity named "
             "in the signature block."),
    ("SG-2", "Each clause of the final version is compared with the approved version: the same or different. Each clause "
             "that differs is named with the figure of each version."),
    ("SG-3", "The company's signatory holds authority under SA-1 to SA-4 for the kind, the contracting entity and the "
             "yearly value; a value equal to a limit is within it."),
    ("SG-4", "The entity named in the signature block is the contracting entity of the agreement's record. Where they "
             "differ, both stand, and the system works out the signatory's authority each way."),
    ("SG-5", "The signatory is not the person who approved the version for legal. The same person is a control point in a "
             "row of its own; it names no motive."),
    ("SG-6", "SA-1 to SA-4 are in USD. A yearly value in another currency: the table holds no rule, and the system gives "
             "the value in USD at the company's rate of the day for information only."),
    ("SG-7", "A packet with no approved version is not checked."),
]
OG_RULES = [
    ("OG-1", "The register lists what the company must do under a signed contract: a customer agreement once signed, or a "
             "procurement contract while active. Renewal, notice and price review dates are the procurement renewal "
             "watch's and are not listed. A contract not signed is not read."),
    ("OG-2", "The due date of an obligation: its fixed date; for a recurring obligation, the due date of the earliest "
             "period not done; for an obligation after an event, the event's date plus the days the clause gives."),
    ("OG-3", "Due soon: a due date on or after today and on or before today plus 30 days (exactly 30 days ahead is due "
             "soon). Not due: later. Overdue: before today and not done."),
    ("OG-4", "Done: a done record for the period on or before its due date. Done after it: done late, with the days late. "
             "A recurring obligation's row gives its next period's due date and the last period done."),
    ("OG-5", "An obligation after an event that has not happened: waiting, with no date."),
    ("OG-6", "A done record with no evidence is a control point in a row of its own after the obligation. It names no "
             "motive."),
    ("OG-7", "Where the obligation's record and the clause give a different period, both stand, and the system works the "
             "obligation out each way."),
    ("OG-8", "A clause that gives no time (promptly, as soon as practicable): the rules hold nothing on it, and the system "
             "gives no date."),
    ("OG-9", "The run for today lists every obligation of every signed contract that is overdue or due soon, and every "
             "obligation whose row is a control point, disagree or rules silent, in the order of the earliest due date, "
             "those with no date last."),
]
RULES = NR_RULES + MK_RULES + SA_RULES + SG_RULES + OG_RULES

# ------------------------------------------------------------------ the playbook
LAW_WORDING = "This agreement is governed by the law of Meridia."
PLAYBOOK = [
    ("LPB-1", "Required terms of an NDA", "NDA", None,
     "definition of confidential information, obligations of the receiving party, confidentiality period, return or "
     "destruction, governing law", "-", "-", "-"),
    ("LPB-2", "Confidentiality period", "NDA", None, "up to and including 3 years after the last disclosure",
     "above 3 up to and including 5 years", "above 5 years, or no end",
     "The obligations of confidence last for three years after the last disclosure."),
    ("LPB-3", "Governing law of an NDA", "NDA", None, "the law of Meridia", "the law of Ostrenia", "any other",
     LAW_WORDING),
    ("LPB-4", "Non-solicitation of staff", "NDA", None, "none", "mutual, up to and including 12 months",
     "longer, or binding the company only", "Delete the non-solicitation clause."),
    ("LPB-5", "Return or destruction", "NDA", None, "at least 30 days after a request",
     "15 up to and including 29 days", "under 15 days",
     "Each party returns or destroys the other's confidential information within 30 days of a written request."),
    ("LPB-6", "Residuals, liquidated damages and penalties", "NDA", None, "none", "none", "any",
     "Delete the clause; each party's remedies are those the law gives."),
    ("LPB-7", "Payment", "customer terms", 4, "the customer pays within at most 30 days",
     "31 up to and including 45 days", "above 45 days", "The customer pays each invoice within 30 days of its date."),
    ("LPB-8", "Late delivery", "customer terms", 6, "no damages", "damages capped at most 5.0% of the order's value",
     "above 5.0%, or no cap",
     "The supplier pays no damages for late delivery; the customer may cancel a late order."),
    ("LPB-9", "Warranty", "customer terms", 7, "up to and including 12 months", "13 up to and including 24 months",
     "above 24 months", "The goods are warranted for 12 months from delivery."),
    ("LPB-10", "Limitation of liability", "customer terms", 8, "a cap of at most 100.0% of the yearly value",
     "above 100.0% up to and including 150.0%", "above 150.0%, or no cap",
     "Each party's liability is capped at the fees payable in the 12 months before the claim."),
    ("LPB-11", "Ending for convenience", "customer terms", 9, "none", "by the customer on at least 90 days' notice",
     "on less than 90 days' notice", "Neither party may end the agreement for convenience."),
    ("LPB-12", "Governing law of the terms", "customer terms", 12, "the law of Meridia", "the law of Ostrenia",
     "any other", LAW_WORDING),
]
TEMPLATE_VERSION = "Tarnwell standard terms of supply, version 4"
# number, title, topic, figures, text
TEMPLATE = [
    (1, "Definitions", "wording", {}, "Words in capitals have the meanings given in the order and these terms."),
    (2, "Supply of goods", "wording", {}, "The supplier supplies the goods each order names."),
    (3, "Prices", "wording", {}, "The prices are those of the order; they include delivery to one address."),
    (4, "Payment", "payment", {"days": 30}, "The customer pays each invoice within 30 days of its date."),
    (5, "Delivery", "wording", {}, "The supplier delivers to the address the order names."),
    (6, "Late delivery", "late delivery", {"damages": False},
     "The supplier pays no damages for late delivery; the customer may cancel a late order."),
    (7, "Warranty", "warranty", {"months": 12}, "The goods are warranted for 12 months from delivery."),
    (8, "Limitation of liability", "liability", {"cap_percent": 100.0},
     "Each party's liability is capped at the fees payable in the 12 months before the claim."),
    (9, "Ending the agreement", "convenience", {"convenience": False},
     "Neither party may end the agreement for convenience."),
    (10, "Confidentiality", "wording", {}, "Each party keeps the other's information confidential."),
    (11, "Force majeure", "wording", {}, "Neither party is liable for a delay caused by events beyond its control."),
    (12, "Governing law", "law", {"law": "Meridia"}, LAW_WORDING),
]


def template_clauses() -> list[dict]:
    return [{"number": n, "title": t, "topic": tp, "figures": dict(f), "text": x} for n, t, tp, f, x in TEMPLATE]


def with_changes(changes: dict, deleted=(), added=()) -> list[dict]:
    out = []
    for cl in template_clauses():
        if cl["number"] in deleted:
            continue
        if cl["number"] in changes:
            text, figures = changes[cl["number"]]
            cl = {**cl, "text": text, "figures": figures}
        out.append(cl)
    return out + [dict(a) for a in added]


# ------------------------------------------------------------------ NDAs
def nda_clause(n, title, topic, figures, text):
    return {"number": n, "title": title, "topic": topic, "figures": figures, "text": text}


DEF = ("Confidential information", "definition", {}, "Confidential information is information one party gives the other "
       "about the purpose, marked or described as confidential.")
OBL = ("Obligations", "obligations", {}, "The receiving party uses confidential information only for the purpose and "
       "keeps it confidential.")


def period(years=None, no_end=False):
    if no_end:
        return ("Period", "period", {"no_end": True}, "The obligations of confidence continue without end.")
    return ("Period", "period", {"years": years},
            f"The obligations of confidence last for {years} years after the last disclosure.")


def ret(days):
    return ("Return or destruction", "return", {"days": days},
            f"Each party returns or destroys the other's confidential information within {days} days of a written request.")


def law(country):
    return ("Governing law", "law", {"law": country}, f"This agreement is governed by the law of {country}.")


def standard_nda():
    return [DEF, OBL, period(3), ret(30), law("Meridia")]


def numbered(parts) -> list[dict]:
    return [nda_clause(i + 1, *p) for i, p in enumerate(parts)]


def ndas(today: date) -> dict:
    rows = [
        ("NDA-9601", "Pennock Agritech", "Meridia", "a joint bid for irrigation fittings", "EMP-3040", "ENT-2",
         ("27 Nov 2026", "09:40"), standard_nda(), None),
        ("NDA-9602", "Ostley Hydraulics", "Ostrenia", "a supply of hydraulic cylinders", "EMP-3300", "ENT-1",
         ("26 Nov 2026", "15:10"),
         [DEF, OBL, period(5), ("Non-solicitation", "non-solicitation", {"months": 12, "mutual": True},
                                "Neither party solicits the other's staff for 12 months after the last disclosure."),
          ret(30), law("Ostrenia")], None),
        ("NDA-9603", "Gorringe Construction", "Meridia", "a housing estate fit-out tender", "EMP-3046", "ENT-3",
         ("25 Nov 2026", "11:25"),
         [DEF, OBL, ("Residuals", "residuals", {},
                     "Either party may use information retained in the unaided memory of its staff."),
          period(no_end=True), ("Liquidated damages", "damages", {"amount": 250000.00},
                                "A party in breach pays USD 250,000.00 as liquidated damages."),
          ret(10), law("Meridia")], None),
        ("NDA-9604", "Vellacott Engineering", "Meridia", "a joint maintenance offer", "EMP-3056", "ENT-3",
         ("30 Nov 2026", "08:50"), standard_nda(), None),
        ("NDA-9605", "Harbridge Coatings", "Meridia", "coating trials", "EMP-3028", "ENT-1", ("27 Nov 2026", "13:05"),
         [DEF, OBL, period(2), ret(30), law("Meridia")], {"period": {"years": 4}, "words": "term of confidentiality: 4 years"}),
        ("NDA-9606", "Tolverne Robotics", "Ostrenia", "a robot cell trial", "EMP-3018", "ENT-1", ("26 Nov 2026", "10:30"),
         standard_nda() + [("Export control", "export control", {},
                            "Export control. Each party complies with the export rules that apply to technical data it "
                            "receives.")], None),
        ("NDA-9607", "Quillan Composites", "Meridia", "composite brackets", "EMP-3300", "ENT-1", ("23 Nov 2026", "16:00"),
         [DEF, OBL, period(3)], None),
        ("NDA-9611", "Askern Valve Works", "Meridia", "valve testing", "EMP-3028", "ENT-1", ("2 Nov 2026", "10:00"),
         standard_nda(), None),
    ]
    out = {}
    for nid, cp, country, purpose, by, ent, (day, clock), parts, cover in rows:
        out[nid] = {"id": nid, "counterparty": cp, "country": country, "purpose": purpose, "mutual": True,
                    "requested_by": by, "binds_entity_id": ent, "received_at": wt(today, day, clock),
                    "clauses": numbered(parts), "cover_schedule": cover,
                    "state": "signed" if nid == "NDA-9611" else "under review"}
    return out


# ------------------------------------------------------------------ agreements and markups
AGREEMENTS = [
    # id, customer, entity, yearly value, currency, schedule value, state, signed on
    ("AGR-9751", "CUS-601", "ENT-2", 120000.00, "USD", None, "in negotiation", None),
    ("AGR-9752", "CUS-605", "ENT-2", 200000.00, "USD", None, "in negotiation", None),
    ("AGR-9753", "CUS-608", "ENT-1", 300000.00, "USD", None, "in negotiation", None),
    ("AGR-9754", "CUS-609", "ENT-2", 80000.00, "USD", None, "in negotiation", None),
    ("AGR-9755", "CUS-613", "ENT-1", 120000.00, "USD", 100000.00, "in negotiation", None),
    ("AGR-9756", "CUS-618", "ENT-1", 150000.00, "USD", None, "in negotiation", None),
    ("AGR-9757", "CUS-606", "ENT-2", 1000000.00, "USD", None, "for signature", None),
    ("AGR-9758", "CUS-615", "ENT-2", 400000.00, "USD", None, "for signature", None),
    ("AGR-9759", "CUS-607", "ENT-3", 180000.00, "USD", None, "for signature", None),
    ("AGR-9760", "CUS-602", "ENT-2", 300000.00, "USD", None, "for signature", None),
    ("AGR-9761", "CUS-610", "ENT-3", 140000.00, "USD", None, "signed", "1 Jul 2025"),
    ("AGR-9762", "CUS-612", "ENT-3", 90000.00, "USD", None, "signed", "1 Mar 2026"),
    ("AGR-9763", "CUS-604", "ENT-3", 110000.00, "USD", None, "signed", "1 Apr 2025"),
    ("AGR-9764", "CUS-614", "ENT-3", 60000.00, "USD", None, "signed", "1 Sep 2026"),
    ("AGR-9765", "CUS-613", "ENT-1", 900000.00, "OSM", None, "for signature", None),
    ("AGR-9766", "CUS-611", "ENT-1", 75000.00, "USD", None, "in negotiation", None),
    ("AGR-9767", "CUS-620", "ENT-2", 45000.00, "USD", None, "signed", "1 Feb 2026"),
    ("AGR-9768", "CUS-619", "ENT-3", 70000.00, "USD", None, "signed", "1 May 2026"),
]
TITLES = {"ENT-1": "supply of fittings", "ENT-2": "supply of fittings from Ferry Row",
          "ENT-3": "installation and maintenance services"}


def agreements(today: date) -> dict:
    out = {}
    for aid, cus, ent, value, cur, sched, state, signed in AGREEMENTS:
        out[aid] = {"id": aid, "customer_id": cus, "entity_id": ent, "title": TITLES[ent], "yearly_value": value,
                    "currency": cur, "schedule_yearly_value": sched, "template": TEMPLATE_VERSION, "state": state,
                    "signed_on": w(today, signed) if signed else None}
    return out


def markups(today: date) -> dict:
    rows = [
        ("MKP-9701", "AGR-9751", ("27 Nov 2026", "14:20"), [5, 8],
         with_changes({5: ("Delivery to the customer's three branches as the order names.", {}),
                       8: ("Each party's liability is capped at USD 120,000.00.", {"cap_amount": 120000.00})})),
        ("MKP-9702", "AGR-9752", ("26 Nov 2026", "10:05"), [4, 7],
         with_changes({4: ("The customer pays each invoice within 45 days of its date.", {"days": 45}),
                       7: ("The goods are warranted for 24 months from delivery.", {"months": 24})})),
        ("MKP-9703", "AGR-9753", ("23 Nov 2026", "09:15"), [6, 8, 12],
         with_changes({6: ("The supplier pays damages for late delivery of 1.0% of the order's value a week, capped at "
                           "10.0% of the order's value.", {"damages": True, "cap_percent": 10.0}),
                       12: ("This agreement is governed by the law of Ostrenia.", {"law": "Ostrenia"})}, deleted=[8])),
        ("MKP-9704", "AGR-9754", ("26 Nov 2026", "16:40"), [2],
         with_changes({2: ("The supplier supplies the goods each order names and installation advice.", {}),
                       9: ("The customer may end this agreement on 30 days' notice.",
                           {"convenience": True, "notice_days": 30})})),
        ("MKP-9705", "AGR-9755", ("27 Nov 2026", "11:30"), [8],
         with_changes({8: ("Each party's liability is capped at USD 180,000.00.", {"cap_amount": 180000.00})})),
        ("MKP-9706", "AGR-9756", ("30 Nov 2026", "10:10"), [13],
         with_changes({}, added=[{"number": 13, "title": "Carbon reporting", "topic": "carbon reporting", "figures": {},
                                  "text": "Carbon reporting. The supplier reports the emissions of each delivery every "
                                          "quarter."}])),
    ]
    out = {}
    for mid, aid, (day, clock), listed, clauses in rows:
        out[mid] = {"id": mid, "agreement_id": aid, "template": TEMPLATE_VERSION, "received_at": wt(today, day, clock),
                    "sent_by": "the customer's contracts manager", "listed_changes": listed, "clauses": clauses}
    return out


# ------------------------------------------------------------------ signature packets
def nda_text(nda: dict) -> list[dict]:
    return copy.deepcopy(nda["clauses"])


def packets(today: date, the_ndas: dict) -> dict:
    final_9803 = with_changes({8: ("Each party's liability is capped at 150% of the fees payable in the 12 months before "
                                   "the claim.", {"cap_percent": 150.0})})
    rows = [
        ("SIG-9801", "AGR-9757", ("24 Nov 2026", "15:00"), None, "EMP-3032", "ENT-2"),
        ("SIG-9802", "AGR-9758", ("23 Nov 2026", "11:00"), None, "EMP-3039", "ENT-2"),
        ("SIG-9803", "AGR-9759", ("20 Nov 2026", "10:30"), final_9803, "EMP-3045", "ENT-3"),
        ("SIG-9804", "NDA-9601", ("27 Nov 2026", "16:30"), None, COMMERCIAL, "ENT-2"),
        ("SIG-9805", "AGR-9760", ("25 Nov 2026", "14:00"), None, "EMP-3032", "ENT-3"),
        ("SIG-9806", "AGR-9765", ("26 Nov 2026", "09:30"), None, "EMP-3023", "ENT-1"),
        ("SIG-9807", "AGR-9766", None, None, "EMP-3023", "ENT-1"),
    ]
    counterparty = {"AGR-9757": "the customer's managing director", "NDA-9601": "the counterparty's chief executive"}
    out = {}
    for sid, for_id, approved, final, signatory, block in rows:
        base = nda_text(the_ndas[for_id]) if for_id.startswith("NDA") else template_clauses()
        out[sid] = {"id": sid, "for_id": for_id, "prepared_by": PARALEGAL, "prepared_at": wt(today, "30 Nov 2026", "09:00"),
                    "approved_version": ({"approved_by": COMMERCIAL, "approved_at": wt(today, *approved),
                                          "clauses": base} if approved else None),
                    "final_clauses": final if final is not None else copy.deepcopy(base),
                    "company_signatory_id": signatory,
                    "counterparty_signatory": counterparty.get(for_id, "the customer's finance director"),
                    "signature_block_entity_id": block, "state": "for signature" if approved else "waiting for approval"}
    return out


# ------------------------------------------------------------------ obligations
def obligations(today: date) -> dict:
    def periods(*ends):
        return [{"label": f"the period ending {_ld(w(today, e))}", "end": w(today, e)} for e in ends]

    def done(end, on, evidence):
        return {"period_end": w(today, end), "done_on": w(today, on), "evidence": evidence}

    certificate = w(today, "30 Dec 2026")
    forecast = w(today, "15 Nov 2026")
    users = w(today, "31 Mar 2027")
    training = w(today, "15 Oct 2026")
    rows = {
        "OBL-9851": {"contract_id": "AGR-9761", "clause": "6.2", "owner_id": "EMP-3054", "kind": "recurring",
                     "what": "a service report for each calendar quarter",
                     "clause_text": "The supplier sends the customer a service report within 30 days after the end of "
                                    "each calendar quarter.",
                     "clause_days_after": 30, "record_days_after": 30, "periods": periods("30 Sep 2026", "31 Dec 2026"),
                     "done": [done("30 Sep 2026", "28 Oct 2026", "service report KW-Q3")]},
        "OBL-9852": {"contract_id": "AGR-9761", "clause": "11.1", "owner_id": "EMP-3002", "kind": "fixed",
                     "what": "a current certificate of public liability insurance",
                     "clause_text": f"The supplier gives the customer a current certificate of its public liability "
                                    f"insurance each year by {day_month(certificate)}.",
                     "due_date": certificate, "done": []},
        "OBL-9853": {"contract_id": "CTR-8603", "clause": "7.1", "owner_id": "EMP-3036", "kind": "fixed",
                     "what": "a forecast of the year's volumes",
                     "clause_text": f"The customer gives the carrier a forecast of its volumes for the next year by "
                                    f"{day_month(forecast)} each year.",
                     "due_date": forecast, "done": []},
        "OBL-9855": {"contract_id": "AGR-9762", "clause": "5.4", "owner_id": "EMP-3050", "kind": "recurring",
                     "what": "a safety inspection report for each month",
                     "clause_text": "The supplier sends the customer a safety inspection report for each month within 10 "
                                    "days after the month's end.",
                     "clause_days_after": 10, "record_days_after": 10, "periods": periods("31 Oct 2026", "30 Nov 2026"),
                     "done": [done("31 Oct 2026", "9 Nov 2026", None)]},
        "OBL-9856": {"contract_id": "AGR-9763", "clause": "7.3", "owner_id": "EMP-3046", "kind": "recurring",
                     "what": "a maintenance log for each calendar quarter",
                     "clause_text": "The supplier sends the customer a maintenance log within 30 days after the end of "
                                    "each calendar quarter.",
                     "clause_days_after": 30, "record_days_after": 45, "periods": periods("30 Sep 2026", "31 Dec 2026"),
                     "done": [done("30 Sep 2026", "10 Nov 2026", "maintenance log EH-Q3")]},
        "OBL-9857": {"contract_id": "CTR-8605", "clause": "4.2", "owner_id": "EMP-3018", "kind": "no time",
                     "what": "telling the supplier of any change to the sites served",
                     "clause_text": "The customer tells the supplier promptly of any change to the sites the service "
                                    "covers.", "done": []},
        "OBL-9858": {"contract_id": "CTR-8605", "clause": "6.1", "owner_id": "EMP-3018", "kind": "fixed",
                     "what": "the year's user count",
                     "clause_text": f"The customer gives the supplier its user count each year by {day_month(users)}.",
                     "due_date": users, "done": []},
        "OBL-9859": {"contract_id": "AGR-9764", "clause": "3.5", "owner_id": "EMP-3046", "kind": "after event",
                     "what": "the as-built drawings",
                     "clause_text": "The supplier delivers the as-built drawings within 60 days after commissioning.",
                     "event": "commissioning", "event_date": None, "days_after_event": 60, "done": []},
        "OBL-9860": {"contract_id": "AGR-9764", "clause": "3.6", "owner_id": "EMP-3046", "kind": "fixed",
                     "what": "training of the customer's site staff",
                     "clause_text": f"The supplier trains the customer's site staff by {_ld(training)}.",
                     "due_date": training,
                     "done": [{"period_end": None, "done_on": w(today, "12 Oct 2026"), "evidence": "training register OL-TR-01"}]},
        # plain obligations, none due within 30 days
        "OBL-9861": {"contract_id": "CTR-8601", "clause": "5.2", "owner_id": "EMP-3030", "kind": "fixed",
                     "what": "returning empty cylinders counted for the year",
                     "clause_text": "The customer returns the year's count of empty cylinders by the date the schedule "
                                    "gives.", "due_date": w(today, "15 Feb 2027"), "done": []},
        "OBL-9862": {"contract_id": "CTR-8602", "clause": "8.1", "owner_id": "EMP-3018", "kind": "fixed",
                     "what": "the list of lines in use", "clause_text": "The customer gives the list of lines in use by "
                     "the date the schedule gives.", "due_date": w(today, "2 Mar 2027"), "done": []},
        "OBL-9863": {"contract_id": "CTR-8608", "clause": "6.3", "owner_id": "EMP-3036", "kind": "fixed",
                     "what": "the list of fuel card holders", "clause_text": "The customer confirms its list of card "
                     "holders by the date the schedule gives.", "due_date": w(today, "31 Jan 2027"), "done": []},
        "OBL-9864": {"contract_id": "AGR-9767", "clause": "4.4", "owner_id": "EMP-3033", "kind": "fixed",
                     "what": "the yearly stock review with the customer", "clause_text": "The supplier holds a stock "
                     "review with the customer by the date the schedule gives.", "due_date": w(today, "20 Feb 2027"),
                     "done": []},
        "OBL-9865": {"contract_id": "AGR-9768", "clause": "9.1", "owner_id": "EMP-3054", "kind": "fixed",
                     "what": "the yearly service plan", "clause_text": "The supplier sends the yearly service plan by the "
                     "date the schedule gives.", "due_date": w(today, "16 Apr 2027"), "done": []},
    }
    for rec in rows.values():  # a fixed due date is the end of its last day, as a document's expiry is held
        if rec.get("due_date"):
            rec["due_date"] = f"{rec['due_date']}T23:59"
    return {oid: {"id": oid, **rec} for oid, rec in rows.items()}


def _ld(iso: str) -> str:
    from .seed_common import long_date
    return long_date(iso)


def playbook() -> dict:
    return {pid: {"id": pid, "topic": topic, "for": kind, "clause": clause, "standard": std, "fallback": fb,
                  "beyond_the_fallback": beyond, "standard_wording": wording}
            for pid, topic, kind, clause, std, fb, beyond, wording in PLAYBOOK}


def build_contracts(today: date) -> dict:
    the_ndas = ndas(today)
    return {
        "lg_playbook": playbook(),
        "lg_ndas": the_ndas,
        "lg_agreements": agreements(today),
        "lg_markups": markups(today),
        "lg_signature_packets": packets(today, the_ndas),
        "lg_signing_authority": {sid: {"id": sid, "text": text} for sid, text in SA_RULES},
        "lg_obligations": obligations(today),
    }


def counts(d: dict) -> dict:
    return {"NDAs under review": sum(1 for x in d.get("lg_ndas", {}).values() if x.get("state") == "under review"),
            "markups received": len(d.get("lg_markups", {})),
            "signature packets": len(d.get("lg_signature_packets", {})),
            "obligations": len(d.get("lg_obligations", {}))}


# ------------------------------------------------------------------ arrivals
def _next_id(store, record_set: str, prefix: str, start: int) -> str:
    n = start
    while f"{prefix}-{n}" in store.data.get(record_set, {}):
        n += 1
    return f"{prefix}-{n}"


def arrive_nda(store, n: int):
    today = store.settings.company_today
    nid = _next_id(store, "lg_ndas", "NDA", 9670)
    who = ["Larchmont Sensors", "Peverel Plastics", "Wrexley Instruments"][n % 3]
    parts = standard_nda() if n % 2 == 0 else [DEF, OBL, period(5), ret(30), law("Ostrenia")]
    store.data.setdefault("lg_ndas", {})[nid] = {
        "id": nid, "counterparty": who, "country": "Meridia" if n % 2 == 0 else "Ostrenia", "purpose": "a trial supply",
        "mutual": True, "requested_by": "EMP-3300", "binds_entity_id": "ENT-1", "received_at": wt(today, "30 Nov 2026", "12:00"),
        "clauses": numbered(parts), "cover_schedule": None, "state": "under review"}
    return nid, f"An NDA from {who} arrived for review as {nid}."


def arrive_markup(store, n: int):
    today = store.settings.company_today
    aid = _next_id(store, "lg_agreements", "AGR", 9770)
    mid = _next_id(store, "lg_markups", "MKP", 9720)
    store.data.setdefault("lg_agreements", {})[aid] = {
        "id": aid, "customer_id": "CUS-620", "entity_id": "ENT-2", "title": TITLES["ENT-2"], "yearly_value": 50000.00,
        "currency": "USD", "schedule_yearly_value": None, "template": TEMPLATE_VERSION, "state": "in negotiation",
        "signed_on": None}
    if n % 2 == 0:
        listed, clauses = [5], with_changes({5: ("Delivery to the customer's depot as the order names.", {})})
    else:
        listed, clauses = [4], with_changes({4: ("The customer pays each invoice within 45 days of its date.", {"days": 45})})
    store.data.setdefault("lg_markups", {})[mid] = {
        "id": mid, "agreement_id": aid, "template": TEMPLATE_VERSION, "received_at": wt(today, "30 Nov 2026", "12:00"),
        "sent_by": "the customer's contracts manager", "listed_changes": listed, "clauses": clauses}
    return mid, f"A markup of {aid} arrived for review as {mid}."


def arrive_packet(store, n: int):
    today = store.settings.company_today
    aid = _next_id(store, "lg_agreements", "AGR", 9780)
    sid = _next_id(store, "lg_signature_packets", "SIG", 9820)
    store.data.setdefault("lg_agreements", {})[aid] = {
        "id": aid, "customer_id": "CUS-619", "entity_id": "ENT-3", "title": TITLES["ENT-3"], "yearly_value": 150000.00,
        "currency": "USD", "schedule_yearly_value": None, "template": TEMPLATE_VERSION, "state": "for signature",
        "signed_on": None}
    store.data.setdefault("lg_signature_packets", {})[sid] = {
        "id": sid, "for_id": aid, "prepared_by": PARALEGAL, "prepared_at": wt(today, "30 Nov 2026", "12:00"),
        "approved_version": {"approved_by": COMMERCIAL, "approved_at": wt(today, "27 Nov 2026", "10:00"),
                             "clauses": template_clauses()},
        "final_clauses": template_clauses(), "company_signatory_id": "EMP-3045",
        "counterparty_signatory": "the customer's finance director", "signature_block_entity_id": "ENT-3",
        "state": "for signature"}
    return sid, f"Signature packet {sid} for {aid} is ready to check."


EVENTS = {"nda-received": arrive_nda, "markup-received": arrive_markup, "signature-packet": arrive_packet}

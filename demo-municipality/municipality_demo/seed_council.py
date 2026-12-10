"""Seed of the council system: the committees and what each may decide, the rules a council paper is checked against
(CP-1 to CP-7), and the agenda items (AGI-) whose papers are being prepared.

An agenda item is the file the report author keeps: the title, the committee and the meeting date, the purpose, the
background, the decisions the committee is asked to take (each with its kind of decision), the cost and the budget line,
the finance and legal sign-offs, the equality assessment, the date the item went on the forward plan, any exempt part,
the consultation done and the background papers. The system measures each rule. Nothing here publishes a paper.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, d_ahead
from .seed_council_consultations import build_council_consultations
from .seed_council_interests import build_interests
from .seed_council_minutes import build_minutes
from .seed_council_papers import build_papers, new_items

SPEND, POLICY, RESPOND, NOTE = ("approve spending within the approved budget", "approve a policy for consultation",
                                "agree a response to a consultation", "note a report")
FEE, BUDGET, FRAMEWORK = "set a fee or charge", "adopt the budget", "adopt a plan of the policy framework"
RESERVED = (FEE, BUDGET, FRAMEWORK)
KEY_DECISION_USD = 500000.0
FORWARD_PLAN_DAYS = 28
CLEAR_WORKING_DAYS = 5

COMMITTEES = {
    "Planning and Environment Committee": (SPEND, POLICY, RESPOND, NOTE),
    "Transport Committee": (SPEND, RESPOND, NOTE),
    "Community Services Committee": (SPEND, POLICY, NOTE),
    "Finance and Resources Committee": (SPEND, RESPOND, NOTE),
    "Full Council": (SPEND, POLICY, RESPOND, NOTE, FEE, BUDGET, FRAMEWORK),
}

PAPER_RULES = [
    ("CP-1", "Decisions within the committee's powers",
     "Each decision the paper asks for is of a kind the committee may take. Setting a fee or charge, adopting the budget "
     "and adopting a plan of the policy framework are reserved to Full Council."),
    ("CP-2", "Financial implications",
     "Where the item spends money, the paper gives the cost, the budget line and the name of the finance officer who "
     "signed the implications off. Where it spends nothing, the rule does not apply."),
    ("CP-3", "Legal implications", "The paper gives the name of the legal officer who signed the implications off."),
    ("CP-4", "Equality implications",
     "An equality impact assessment is held, or a screening is held that finds no assessment is needed."),
    ("CP-5", "Key decision on the forward plan",
     "A key decision, one that spends USD 500,000.00 or more, is on the forward plan at least 28 days before the meeting. "
     "Exactly 28 days is met. Spending under USD 500,000.00: the rule does not apply."),
    ("CP-6", "Exempt information",
     "Where part of the item is exempt from publication, the paper names the paragraph (1 to 7) of the access to "
     "information rules that makes it exempt. Where nothing is exempt, the rule does not apply."),
    ("CP-7", "Publication",
     "The paper is published at least 5 clear working days before the meeting: the working days between the day it is "
     "published and the day of the meeting, neither counted. A meeting with no date cannot be counted from."),
]


def _item(today, iid, *, title, committee, meeting_in, author, lead_member, purpose, background, decisions, cost=None,
          budget_line=None, finance_by=None, legal_by=None, equality=None, forward_plan_ago=None, exempt=None,
          consultation="", papers=()) -> dict:
    return {"id": iid, "status": "in preparation", "title": title, "committee": committee,
            "meeting_date": d_ahead(today, meeting_in) if meeting_in is not None else None,
            "report_author": author, "lead_member": lead_member, "purpose": purpose, "background": background,
            "decisions_asked_for": [{"words": w, "kind": k} for w, k in decisions], "cost_usd": cost,
            "budget_line": budget_line, "finance_signed_off_by": finance_by, "legal_signed_off_by": legal_by,
            "equality": equality or {"held": None, "document": None},
            "forward_plan_entered_on": d_ago(today, forward_plan_ago) if forward_plan_ago is not None else None,
            "exempt": exempt or {"is_exempt": False, "part": None, "paragraph": None},
            "consultation": consultation, "background_papers": list(papers)}


def item_records(today: date) -> list[dict]:
    return [
        _item(today, "AGI-4101", title="Harbour Walk street lighting renewal", committee="Planning and Environment Committee",
              meeting_in=17, author="Rhea Toller, Street Lighting Engineer", lead_member="Councillor Bram Hollis",
              purpose="To ask the committee to approve the renewal of the street lighting on Harbour Walk.",
              background="The 64 lamp columns on Harbour Walk are 38 years old and 11 failed their last structural test.",
              decisions=[("Approve the renewal of the 64 lamp columns on Harbour Walk at a cost of USD 240,000.00.", SPEND),
                         ("Note the programme of works set out in the background.", NOTE)],
              cost=240000.0, budget_line="capital programme line 14, street lighting",
              finance_by="Ines Corrado, Finance Business Partner", legal_by="Tobias Wren, Senior Lawyer",
              equality={"held": "screening", "document": "an equality screening that finds no assessment is needed"},
              consultation="The Harbour Walk traders' group was told of the works and raised no objection.",
              papers=["Structural test results for Harbour Walk lamp columns", "Capital programme, street lighting"]),
        _item(today, "AGI-4102", title="Parking charges for the coming year", committee="Transport Committee",
              meeting_in=15, author="Soren Bale, Parking Services Manager", lead_member="Councillor Ada Merrow",
              purpose="To ask the committee to adopt the parking charges for the coming year.",
              background="The charges were last changed two years ago. The new table raises the hourly charge in the "
                         "Old Harbour zone by USD 0.20.",
              decisions=[("Adopt the parking charges for the coming year set out in the table of charges.", FEE)],
              finance_by="Ines Corrado, Finance Business Partner", legal_by="Tobias Wren, Senior Lawyer",
              equality={"held": "assessment", "document": "an equality impact assessment of the charges"},
              consultation="A public notice of the proposed charges drew 14 comments, set out in the background papers.",
              papers=["Table of charges", "Comments on the public notice"]),
        _item(today, "AGI-4103", title="Saltmarsh youth club grant", committee="Community Services Committee",
              meeting_in=22, author="Lena Okoro, Community Development Officer", lead_member="Councillor Pia Strand",
              purpose="To ask the committee to approve a grant to keep the Saltmarsh youth club open in the evenings.",
              background="The club lost its evening funding and closes at 17:00. The grant pays two youth workers.",
              decisions=[("Approve a grant of USD 80,000.00 to the Saltmarsh youth club for evening opening.", SPEND)],
              cost=80000.0, budget_line="community grants budget, youth services", legal_by="Tobias Wren, Senior Lawyer",
              consultation="Young people at the club were asked what evening opening they need.",
              papers=["The club's request for funding"]),
        _item(today, "AGI-4104", title="Northgate depot fleet replacement", committee="Finance and Resources Committee",
              meeting_in=10, author="Marek Dunne, Fleet Manager", lead_member="Councillor Oren Vass",
              purpose="To ask the committee to approve the replacement of 18 refuse vehicles at the Northgate depot.",
              background="The vehicles are 12 years old. The prices tendered by the bidders are in the exempt appendix.",
              decisions=[("Approve the replacement of 18 refuse vehicles at a cost of USD 1,200,000.00.", SPEND)],
              cost=1200000.0, budget_line="capital programme line 3, fleet",
              finance_by="Ines Corrado, Finance Business Partner", legal_by="Tobias Wren, Senior Lawyer",
              equality={"held": "screening", "document": "an equality screening that finds no assessment is needed"},
              forward_plan_ago=11,
              exempt={"is_exempt": True, "part": "the appendix of the prices tendered", "paragraph": 3},
              consultation="The depot's drivers tried two of the vehicles offered.",
              papers=["Fleet condition survey"]),
        _item(today, "AGI-4105", title="Kiln Quarter conservation area appraisal", committee="Planning and Environment Committee",
              meeting_in=None, author="Yara Penhale, Conservation Officer", lead_member="Councillor Bram Hollis",
              purpose="To ask the committee to approve the draft appraisal of the Kiln Quarter conservation area for "
                      "consultation.",
              background="The appraisal describes what gives the area its character and the buildings that harm it.",
              decisions=[("Approve the draft Kiln Quarter conservation area appraisal for public consultation.", POLICY)],
              legal_by="Tobias Wren, Senior Lawyer",
              equality={"held": "screening", "document": "an equality screening that finds no assessment is needed"},
              consultation="None yet: the approval asked for is to consult.",
              papers=["Draft Kiln Quarter conservation area appraisal"]),
    ]


def build_council(today: date) -> dict:
    return {"cn_items": {r["id"]: r for r in item_records(today) + new_items(today)},
            "cn_committees": {name: {"name": name, "may_decide": list(kinds)} for name, kinds in COMMITTEES.items()},
            "cn_paper_rules": {i: {"id": i, "title": t, "rule": text} for i, t, text in PAPER_RULES},
            **build_council_consultations(today), **build_minutes(today),
            **build_interests(today), **build_papers(today)}


def counts(d: dict) -> dict:
    return {"agenda items in preparation": sum(1 for r in d.get("cn_items", {}).values() if r.get("status") == "in preparation"),
            "consultations": len(d.get("cn_consultations", {}))}

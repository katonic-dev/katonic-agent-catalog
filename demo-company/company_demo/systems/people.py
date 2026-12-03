"""People: requisitions, candidates, offers and onboarding (HR group 1), grievances, probation reviews and leavers (HR group
3), and the employee handbook HB-1 to HB-40 with the people rules and the grade table.

Each part registers its operations on this one app: people_hiring (Job Requisition Check, Candidate Screening Summary,
Offer Letter Check with the send of the offer letter), people_onboarding (Onboarding Readiness), people_relations
(Grievance Case Triage, Probation Review Preparation, Exit and Offboarding Checklist), people_handbook (Handbook Q&A
and the rules) and people_time (HR group 2: Leave Request Check and Timesheet and Overtime Exceptions); people_training (Training
Compliance Check); people_permits (Visa and Work Permit Expiry Watch); people_benchmark (Salary Benchmark Check); people_references (Reference Check Summary); people_promotion (Promotion Case Preparation); people_absence (Absence Pattern Review).
"""

from __future__ import annotations

from ..common import Ctx, make_subapp
from . import people_handbook, people_hiring, people_onboarding, people_relations, people_permits, people_time, people_training, people_absence, people_promotion, people_references, people_benchmark

KEY = "people"
TITLE = "People"
LINE = ("Requisitions, candidates, offers, onboarding, leave requests, time sheets, grievances, probation reviews, leavers, the "
        "employee handbook and the "
        "people rules.")

PARTS = [people_hiring, people_onboarding, people_relations, people_handbook, people_time, people_training, people_permits, people_absence, people_promotion, people_references, people_benchmark]


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        LINE + " Every figure is worked out by the system: a read gives one whole case with its rules measured, a save "
               "keeps a draft, and the one change, the send of an offer letter, is for the HR business partner. A "
               "candidate's protected fields and any note marked as holding personal details never leave the system."))
    for part in PARTS:
        part.register(app, ctx)
    return app

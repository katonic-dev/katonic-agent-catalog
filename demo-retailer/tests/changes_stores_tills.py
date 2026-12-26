"""The changes of the stores and tills systems that rest on a rule, and a valid call of each. change_tables.py says what each
table holds and joins them for the tests of the whole service."""
from conftest import H

OPERATIONS = {"stores": {"sign_visit_report": "change"}, "tills": {"record_till_review": "change"}}

VISIT = "/stores/visits/SV-2610-06"
# the report of that visit, with its two findings and its vague sentence
REPORT = {
    "findings": [
        {"standard": "BS-6.1", "source": "checklist", "checklist_item": 10,
         "what_was_found": "The fault on the bottle return machine is not in the maintenance log."},
        {"standard": "BS-6.2", "source": "notes",
         "what_was_found": "The bottle return machine has been out of use for 26 days with no date for its repair."}],
    "to_clarify": ["The atmosphere was a bit flat."], "drafted_by": "a test"}
ACTIONS = [
    {"standard": "BS-6.1", "what": "Write the fault in the maintenance log.", "owner_role": "store manager",
     "due_date": "2026-11-25"},
    {"standard": "BS-6.2", "what": "Agree a date for the repair with the engineer.", "owner_role": "store manager",
     "due_date": "2026-12-01"}]

# Other calls of the service save audits of 2026-10, the one month with till rows, and a review rests on the latest audit.
# So the call here is on a row of the month before, which first() puts in the records.
MONTH_BEFORE = "2026-09"
ROW = "TR-2609-0001"

CALLS = {
    "sign_visit_report": ("post", f"{VISIT}/report/sign", {
        "draft_version": 1, "actions": ACTIONS, "signed_by": "Odalys Fenwright-Mourne"}),
    "record_till_review": ("post", f"/tills/entries/{ROW}/review", {
        "outcome": "explained", "draft_version": 1, "reviewed_by": "P. Auditor",
        "what_was_found": "The paper slip of the day holds the approval, and the till was offline when it was given."}),
}
PEOPLE = {"signed_by", "reviewed_by"}
WORDS = {"what_was_found"}
DECIMALS = []
WHOLE = [("sign_visit_report", "draft_version"), ("record_till_review", "draft_version")]


def first(client):
    """Save or change what the calls of this file rest on."""
    rows = client.app.state.ctx.store.data["till_rows"]
    rows[ROW] = {**rows["TR-2610-0016"], "row_id": ROW, "date": f"{MONTH_BEFORE}-03"}
    for path, body in ((f"{VISIT}/report", REPORT),
                       (f"/tills/audits/{MONTH_BEFORE}", {"rows": [{"row_id": ROW, "rules": ["TC-1"]}], "drafted_by": "a test"})):
        r = client.post(path, json=body, headers=H)
        assert r.status_code == 200, r.text[:300]

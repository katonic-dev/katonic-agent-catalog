"""The changes on change requests and tickets: decide_change_request, close_ticket and reopen_ticket. What every change of
every system must refuse is in test_decisions.py."""
import copy
import json
import re
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from company_it.seed import build_all
from company_it.seed_common import working_minutes_back
from company_it.systems.decisions import authority_rules
from conftest import H, TODAY, create_app, make_env

BLANKS = ["", " ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f"]
HALF = "Fine so far \ud800"
WHY = "The work clashes with another change."
SENT = {**H, "Content-Type": "application/json"}
DAYS = ["2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-03", "2027-06-22", "2027-10-31",
        "2027-11-16", "2028-01-01", "2028-02-29", "2028-04-02", "2028-08-31", "2028-12-31"]
UNDECIDED, UNCLOSED, UNOPENED = "Nothing was decided.", "Nothing was closed.", "Nothing was reopened."
# the note of each part of a right resolution note, and its words; a part no note says is left out
PICKS = {"SDT-4616": {"cause": ("N1", "set to end the session when the address changes"), "fix": ("N2", "keeps the session when the address changes"),
                      "confirmed": ("N3", "confirmed the session stayed up")},
         "SDT-4617": {"cause": ("N2", "The toner was nearly empty"), "fix": ("N2", "Fitted a new one")},
         "SDT-4614": {"cause": ("N2", "The fan had failed"), "fix": ("N2", "Fitted the new fan"), "confirmed": ("N3", "confirmed the laptop runs cool")},
         "SDT-4615": {"fix": ("N2", "Restarted the report service"), "confirmed": ("N3", "confirmed the month-end report runs")}}


def post(client, path, body) -> tuple:
    r = client.post(f"/servicedesk{path}", headers=SENT, content=json.dumps(body))
    assert r.json()["applied"] is (r.status_code == 200), r.text
    return r.status_code, r.json()


def get(client, path, **params) -> dict:
    r = client.get(f"/servicedesk{path}", headers=H, params=params)
    assert r.status_code == 200, r.text
    return r.json()


def over_mcp(client, name, **arguments) -> dict:
    call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}}
    return client.post("/servicedesk/mcp", headers=SENT, content=json.dumps(call)).json()["result"]


def refused(client, store, path, body, *words, closing, status=409) -> str:
    """A refusal: its status, words of its reason, its closing sentence, and no data changed."""
    before = copy.deepcopy(store.data)
    got, answer = post(client, path, body)
    assert got == status, answer
    assert answer["detail"].endswith(closing) and store.data == before
    for w in words:
        assert w in answer["detail"], answer["detail"]
    return answer["detail"]


def put_back(client, store, day=TODAY):
    assert client.post("/admin/reset/servicedesk", headers=H).status_code == 200
    assert store.data == build_all(date.fromisoformat(day))


def saved(client, path, measures, proposal, **marks) -> int:
    """Save a draft whose rows are the measures, with the marks given changed; the version it takes."""
    rows = [{"item": f"{m['item']} {m['title']}", "what_the_records_show": m["sentence"], "source": m["source"],
             "mark": marks.get(m["item"].replace("-", "_"), m["standing"])} for m in measures]
    status, answer = post(client, path, {"rows": rows, "proposal": proposal})
    assert status == 200, answer
    return answer["draft"]["version"]


def check(client, cid, **marks) -> int:
    measures = get(client, f"/changes/{cid}/risk-review")["added_by_the_company"]["measures"]
    return saved(client, f"/changes/{cid}/risk-checks", measures, "for the change manager, an approval is missing", **marks)


def measured_note(client, tid, picks) -> list:
    answer = {"picks": [{"item": i, "choice": picks.get(i, ("none", ""))[0], "quote": picks.get(i, ("none", ""))[1]}
                        for i in ("cause", "fix", "confirmed")]}
    return get(client, f"/resolved-tickets/{tid}/resolution-review", answer=json.dumps(answer))["added_by_the_company"]["measures"]


def note(client, tid, picks=None, **marks) -> int:
    return saved(client, f"/resolved-tickets/{tid}/resolution-notes", measured_note(client, tid, PICKS.get(tid, {}) if picks is None else picks),
                 "for the technician who holds the ticket, check the resolution note and close the ticket", **marks)


def standing(client, cid, rule="IT-CK-5") -> tuple:
    a = get(client, f"/changes/{cid}/risk-review")["added_by_the_company"]
    return next((m["standing"], m["sentence"]) for m in a["measures"] if m["item"] == rule)


def decision(who, version=1, what="approve", **more) -> dict:
    return {"decided_by": who, "draft_version": version, "decision": what, **more}


# ------------------------------------------------------------------ a change request

@pytest.mark.parametrize("cid, who, role, held_as, rule, words", [
    ("CHG-7011", "EMP-3607", "change manager", "change manager", "IT-AU-11", "the change manager, Bryher Lugg (EMP-3607), approved on 30 Nov 2026"),
    ("CHG-7012", "EMP-3607", "change board", "change board", "IT-AU-11", "the change board, chaired by Bryher Lugg (EMP-3607), approved on 30 Nov 2026"),
    ("CHG-7006", "EMP-3607", "change board", "change board", "IT-AU-11", "the change board, chaired by Bryher Lugg (EMP-3607), approved on 30 Nov 2026"),
    ("CHG-7013", "EMP-3018", "change manager", "IT manager", "IT-AU-12", "and Kit Sandercock (EMP-3018), in place of the change manager, approved on 30 Nov 2026")])
def test_a_change_is_approved_by_who_decides_it(client, store, cid, who, role, held_as, rule, words):
    earlier = copy.deepcopy(store.data["sd_changes"][cid]["approvals"])
    assert standing(client, cid)[0] == "missing"
    check(client, cid)
    status, answer = post(client, f"/changes/{cid}/decision", decision(who, note="Seen with the board."))
    assert status == 200 and answer["kind"] == "change" and answer["change_id"] == cid
    assert answer["decision"] == {"decision": "approve", "decided_by": who, "decided_on": TODAY, "as": held_as, "rule_ids": [rule],
                                  "draft_version": 1, "reason": None, "note": "Seen with the board."}
    held = store.data["sd_changes"][cid]
    assert held["status"] == "approved" and held["approvals"][:-1] == earlier and held["approvals"][-1]["as"] == role
    assert answer["change_request"]["approvals"] == held["approvals"] and "risk_check_drafts" not in answer["change_request"]
    met, sentence = standing(client, cid)
    assert met == "met" and words in sentence
    review = get(client, f"/changes/{cid}/quality-review")
    assert review["decision"] == answer["decision"] and review["added_by_the_company"]["standing_by_item"]["IT-CQ-6"] == "met"
    said = refused(client, store, f"/changes/{cid}/decision", decision(who), f"A decision is already recorded on {cid}", closing=UNDECIDED)
    assert "on 30 Nov 2026: approve." in said
    refused(client, store, f"/changes/{cid}/decision", decision(who, what="send back", reason=WHY), "already recorded", closing=UNDECIDED)
    put_back(client, store)


def test_an_approval_in_place_of_the_change_manager_says_so_in_both_reads(client, store):
    check(client, "CHG-7013")
    assert post(client, "/changes/CHG-7013/decision", decision("EMP-3018"))[0] == 200
    quality = get(client, "/changes/CHG-7013/quality-review")["added_by_the_company"]["measures"][5]
    assert quality["standing"] == "met" and "Kit Sandercock (EMP-3018), on 30 Nov 2026 at 18:00, in place of the change manager" in quality["sentence"]
    store.data["sd_changes"]["CHG-7012"]["approvals"] = [{"as": "change board", "by": "EMP-3018", "at": f"{TODAY}T18:00", "in_place_of": "change manager"}]
    assert "the change board, chaired by Kit Sandercock (EMP-3018), in place of the change manager, approved" in standing(client, "CHG-7012")[1]


def test_who_does_not_decide_a_change(client, store):
    for cid in ("CHG-7011", "CHG-7012", "CHG-7013"):
        check(client, cid)
    for cid, who, *words in (
            ("CHG-7013", "EMP-3607", "By IT-AU-12 it is held by the IT manager, Kit Sandercock (EMP-3018)."),
            ("CHG-7011", "EMP-3018", "By IT-AU-11 it is held by the change manager, Bryher Lugg (EMP-3607)."),
            ("CHG-7012", "EMP-3605", "By IT-AU-11 it is held by the change board, Bryher Lugg (EMP-3607).")):
        for what in (decision(who), decision(who, what="send back", reason=WHY)):
            refused(client, store, f"/changes/{cid}/decision", what, "does not hold this decision", *words, closing=UNDECIDED)
    change = store.data["sd_changes"]["CHG-7013"]
    for field, words in (("implementer_id", "carries out CHG-7013"), ("requested_by", "asked for CHG-7013")):
        was = change[field]
        change["requested_by" if field == "implementer_id" else "implementer_id"] = "EMP-3607"
        change[field] = "EMP-3018"
        refused(client, store, "/changes/CHG-7013/decision", decision("EMP-3018"), words, "nobody decides on their own request (IT-AU-1)", closing=UNDECIDED)
        change[field] = was
        change.update(requested_by="EMP-3607", implementer_id="EMP-3615")


def test_a_change_that_clashes_is_not_approved_and_can_be_sent_back(client, store):
    check(client, "CHG-7010")
    clash = standing(client, "CHG-7010", "IT-CK-4")[1]
    assert "CI-2011" in clash
    refused(client, store, "/changes/CHG-7010/decision", decision("EMP-3607"), "A rule is not met (IT-CK-4): " + clash, closing=UNDECIDED)
    approvals = copy.deepcopy(store.data["sd_changes"]["CHG-7010"]["approvals"])
    status, answer = post(client, "/changes/CHG-7010/decision", decision("EMP-3607", what="send back", reason=WHY))
    assert status == 200 and answer["decision"]["decision"] == "send back" and answer["decision"]["reason"] == WHY
    assert "is sent back to Morgelyn Yeo (EMP-3604)" in answer["message"]
    review = get(client, "/changes/CHG-7010/risk-review")
    assert review["status"] == "sent back to the person who asked for it" and review["approvals"] == approvals
    assert standing(client, "CHG-7005", "IT-CK-4")[0] == "not met"
    refused(client, store, "/changes/CHG-7010/decision", decision("EMP-3607"), "already recorded on CHG-7010", "send back", closing=UNDECIDED)
    put_back(client, store)


def test_a_change_is_approved_only_when_every_rule_of_both_reviews_is_met(client, store):
    for cid, *words in (("CHG-7001", "The approval CHG-7001 needs is on it already (IT-CK-5)"), ("CHG-7002", "A rule is not met (IT-CK-1)"),
                        ("CHG-7003", "A rule is not met (IT-CK-3)"), ("CHG-7004", "A rule is not met (IT-CK-2)"),
                        ("CHG-7007", "The rules are silent (IT-CK-2)", "no maintenance window on file"),
                        ("CHG-7106", "A rule is not met (IT-CQ-6)", "Nobody approves a change they asked for or carry out.")):
        version = check(client, cid)
        refused(client, store, f"/changes/{cid}/decision", decision("EMP-3607", version), *words, closing=UNDECIDED)
    held = store.data["sd_changes"]["CHG-7011"]
    check(client, "CHG-7011")
    held["tested"] = None
    refused(client, store, "/changes/CHG-7011/decision", decision("EMP-3607"), "(IT-CQ-3)", "no test is on file", closing=UNDECIDED)


def test_a_change_whose_work_is_made_is_not_decided(client, store):
    made = next(iter(store.data["sd_changes_made"]))
    for cid in ("CHG-7105", made):
        refused(client, store, f"/changes/{cid}/decision", decision("EMP-3607", what="send back", reason=WHY),
                f"The work of {cid} began on", "a change is decided before its work", closing=UNDECIDED)
    store.data["sd_changes"]["CHG-7011"]["status"] = "withdrawn"
    refused(client, store, "/changes/CHG-7011/decision", decision("EMP-3607"), "CHG-7011 is withdrawn", closing=UNDECIDED)


def test_the_check_a_change_is_decided_on_is_saved_and_agrees(client, store):
    path = "/changes/CHG-7011/decision"
    refused(client, store, path, decision("EMP-3607"), "CHG-7011 has no saved change risk check with version 1. None is saved.", closing=UNDECIDED)
    check(client, "CHG-7011", IT_CK_5="met")
    said = refused(client, store, path, decision("EMP-3607"), "Version 1 marks IT-CK-5 met, and the records now show missing", closing=UNDECIDED)
    assert standing(client, "CHG-7011")[1] in said
    assert check(client, "CHG-7011") == 2
    refused(client, store, path, decision("EMP-3607", 3), "The saved versions are 1 and 2.", closing=UNDECIDED)
    refused(client, store, path, decision("EMP-3607", 10 ** 40), "has no saved change risk check", closing=UNDECIDED)
    store.data["sd_changes"]["CHG-7011"]["risk_as_given"] = "medium"  # still at least what the matrix gives
    assert post(client, path, decision("EMP-3607", 2))[0] == 200


def test_the_form_of_a_change_decision(client, store):
    check(client, "CHG-7011")
    path = "/changes/CHG-7011/decision"
    for reason in [*BLANKS, "too short"]:
        refused(client, store, path, decision("EMP-3607", what="send back", reason=reason), "reason", "Nothing was changed.", closing="Nothing was changed.", status=422)
    refused(client, store, path, decision("EMP-3607", what="send back"), "to send back needs a reason", closing="Nothing was changed.", status=422)
    for field in ("reason", "note", "decision", "decided_by"):
        refused(client, store, path, {**decision("EMP-3607", what="send back", reason=WHY), field: HALF}, f"body.{field}", closing="", status=422)
    refused(client, store, "/changes/CHG-9999/decision", decision("EMP-3607"), "No change request with id CHG-9999.", closing=UNDECIDED, status=404)
    refused(client, store, path, decision("EMP-9999"), "No employee with id EMP-9999.", closing=UNDECIDED, status=404)
    status, answer = post(client, "/changes/chg-7011/decision", decision("emp-3607", 1.0, "Approve", reason="\u3164", note="\u200b"))
    assert status == 200 and answer["decision"]["reason"] is None and answer["decision"]["note"] is None


# ------------------------------------------------------------------ closing a ticket

def closing(who, version=1, **more) -> dict:
    return {"decided_by": who, "draft_version": version, **more}


@pytest.mark.parametrize("who, held_as", [("EMP-3605", "technician who holds the ticket"), ("EMP-3600", "service desk lead")])
def test_a_ticket_is_closed_with_its_note(client, store, who, held_as):
    note(client, "SDT-4616")
    status, answer = post(client, "/tickets/SDT-4616/close", closing(who))
    assert status == 200 and answer["kind"] == "change" and answer["ticket_id"] == "SDT-4616"
    assert answer["decision"] == {"decision": "close", "decided_by": who, "decided_on": TODAY, "as": held_as, "rule_ids": ["IT-AU-13"],
                                  "draft_version": 1, "reason": None, "note": None}
    held = get(client, "/resolved-tickets/SDT-4616/resolution-question")
    assert held["status"] == "closed" and held["closed_on"] == TODAY and held["decisions"] == [answer["decision"]]
    assert held["resolution_note"] == {p: {"note": n, "words": w} for p, (n, w) in PICKS["SDT-4616"].items()}
    refused(client, store, "/tickets/SDT-4616/close", closing("EMP-3600"), "SDT-4616 was closed by", "on 30 Nov 2026 already.", closing=UNCLOSED)
    put_back(client, store)


def test_who_does_not_close_a_ticket(client, store):
    note(client, "SDT-4616")
    refused(client, store, "/tickets/SDT-4616/close", closing("EMP-3602"), "Lowenna Bassett (EMP-3602)", "Treve Polsue (EMP-3605)", "(EMP-3600)", closing=UNCLOSED)
    ticket = store.data["sd_tickets_resolution"]["SDT-4616"]
    ticket["opened_by"] = "EMP-3605"
    refused(client, store, "/tickets/SDT-4616/close", closing("EMP-3605"), "raised SDT-4616, and nobody decides on their own request (IT-AU-1)",
            "Isolde Penwarden (EMP-3600) closes it.", closing=UNCLOSED)
    assert post(client, "/tickets/SDT-4616/close", closing("EMP-3600"))[0] == 200


def test_a_ticket_the_person_has_not_confirmed_stays_open(client, store):
    note(client, "SDT-4617")
    refused(client, store, "/tickets/SDT-4617/close", closing("EMP-3019"), "(IT-RS-3)", "none of the 3 work notes says the confirmation.",
            "(EMP-3047), who raised it, first.", closing=UNCLOSED)
    # a note that picks the technician's own test as the confirmation holds words of the note, and is no confirmation
    version = note(client, "SDT-4617", {**PICKS["SDT-4617"], "confirmed": ("N3", "Printed ten test labels")})
    refused(client, store, "/tickets/SDT-4617/close", closing("EMP-3019", version), 'N3 reads "Printed ten test labels, all dark."',
            "does not say that the person confirmed it works (IT-RS-3)", closing=UNCLOSED)


def test_the_words_a_note_rests_on_stand_in_the_work_note(client, store):
    path, drafts = "/tickets/SDT-4616/close", "/resolved-tickets/SDT-4616/resolution-notes"
    refused(client, store, path, closing("EMP-3605"), "SDT-4616 has no saved resolution note with version 1. None is saved.", closing=UNCLOSED)
    rows = [{"item": f"{m['item']} {m['title']}", "what_the_records_show": m["sentence"], "source": m["source"], "mark": m["standing"]}
            for m in measured_note(client, "SDT-4616", PICKS["SDT-4616"])]
    proposal = "for the technician who holds the ticket, check the resolution note and close the ticket"

    def sent(changes: dict, extra=(), drop=()) -> int:
        new = [{**r, **changes.get(n, {})} for n, r in enumerate(rows) if n not in drop] + list(extra)
        return post(client, drafts, {"rows": new, "proposal": proposal})[1]["draft"]["version"]

    for changes, words in (
            ({2: {"what_the_records_show": 'N3: "The person confirmed every file opens"'}}, "N3 does not hold those words"),
            ({2: {"source": "SDT-4616 N9"}}, "is not one of the 3 notes"),
            ({0: {"what_the_records_show": "The address changed."}}, "quotes no words of N1"),
            ({0: {"mark": "check the words"}}, "marks IT-RS-1 check the words"), ({1: {"mark": "not a choice"}}, "marks IT-RS-2 not a choice"),
            ({0: {"mark": "met"}}, "Version 6 marks IT-RS-1 met"), ({3: {"mark": "missed"}}, "marks IT-RS-4 missed, and the records now show met")):
        refused(client, store, path, closing("EMP-3605", sent(changes)), words, closing=UNCLOSED)
    refused(client, store, path, closing("EMP-3605", sent({}, extra=[{**rows[0], "item": "IT-RS-1 again"}])), "has 2 rows on IT-RS-1", closing=UNCLOSED)
    refused(client, store, path, closing("EMP-3605", sent({}, drop=(3,))), "has no row on IT-RS-4", closing=UNCLOSED)
    refused(client, store, path, closing("EMP-3605", sent({}, extra=[{**rows[3], "item": "IT-RS-9"}])), "does not measure here", closing=UNCLOSED)
    assert post(client, path, closing("EMP-3605", sent({})))[0] == 200


def test_a_ticket_resolved_past_its_target_needs_a_reason(client, store):
    note(client, "SDT-4614")
    refused(client, store, "/tickets/SDT-4614/close", closing("EMP-3019"), "needs a reason (IT-RS-4)", "10 working hours past", closing=UNCLOSED)
    why = "The fan came from the supplier after three days."
    status, answer = post(client, "/tickets/SDT-4614/close", closing("EMP-3019", reason=why))
    assert status == 200 and answer["decision"]["reason"] == why
    # exactly on the target needs none, and a minute more does
    for minutes, allowed in ((1800, True), (1801, False)):
        put_back(client, store)
        ticket = store.data["sd_tickets_resolution"]["SDT-4616"]
        ticket["opened_at"] = working_minutes_back(ticket["resolved_at"], minutes)
        note(client, "SDT-4616")
        assert (post(client, "/tickets/SDT-4616/close", closing("EMP-3605"))[0] == 200) is allowed


def test_a_cause_no_work_note_says_is_written_by_the_technician(client, store):
    note(client, "SDT-4615")
    refused(client, store, "/tickets/SDT-4615/close", closing("EMP-3614"), "No work note says the cause (IT-RS-1)", closing=UNCLOSED)
    status, answer = post(client, "/tickets/SDT-4615/close", closing("EMP-3614", cause="The cause is not known."))
    assert status == 200 and answer["ticket"]["resolution_note"]["cause"] == {"note": None, "words": "The cause is not known."}
    note(client, "SDT-4616")
    refused(client, store, "/tickets/SDT-4616/close", closing("EMP-3605", cause="A setting."), "N1 says the cause", closing=UNCLOSED)
    picks = {k: v for k, v in PICKS["SDT-4616"].items() if k != "fix"}
    refused(client, store, "/tickets/SDT-4616/close", closing("EMP-3605", note(client, "SDT-4616", picks)), "No work note says what fixed it (IT-RS-2)", closing=UNCLOSED)


def test_a_ticket_that_is_not_resolved_is_not_closed(client, store):
    refused(client, store, "/tickets/SDT-4618/close", closing("EMP-3601"), "SDT-4618 was closed on 16 Nov 2026 already.", closing=UNCLOSED)
    refused(client, store, "/tickets/SDT-5101/close", closing("EMP-3600"), "SDT-5101 is closed already.", closing=UNCLOSED)
    refused(client, store, "/tickets/SDT-4241/close", closing("EMP-3600"), "SDT-4241 is not resolved: its status is", closing=UNCLOSED)
    other = next(iter(t for t in store.data["sd_tickets_postchange"].values() if t["status"] == "resolved"))
    refused(client, store, f"/tickets/{other['id']}/close", closing("EMP-3600"), "no saved resolution note", closing=UNCLOSED)


# ------------------------------------------------------------------ reopening a ticket

AGAIN = {"decided_by": "EMP-3047", "reason": "The sign-in page asks every hour again."}


@pytest.mark.parametrize("who, held_as", [("EMP-3047", "person who raised the ticket"), ("EMP-3600", "service desk lead")])
def test_a_ticket_closed_14_days_ago_is_reopened(client, store, who, held_as):
    before = copy.deepcopy(store.data["sd_tickets_resolution"]["SDT-4618"])
    status, answer = post(client, "/tickets/SDT-4618/reopen", {**AGAIN, "decided_by": who})
    assert status == 200 and answer["kind"] == "change" and answer["decision"]["as"] == held_as and answer["decision"]["reason"] == AGAIN["reason"]
    held = get(client, "/resolved-tickets/SDT-4618/resolution-question")
    assert held["status"] == "open" and held["resolution_note"] is None and held["closed_on"] is None
    assert held["earlier_notes"] == [{"closed_on": "2026-11-16", "resolution_note": before["resolution_note"]}]
    assert held["work_notes"] == before["work_notes"] and held["resolved_at"] == before["resolved_at"]
    refused(client, store, "/tickets/SDT-4618/reopen", {**AGAIN, "decided_by": who}, "SDT-4618 is not closed: its status is open, since", closing=UNOPENED)
    put_back(client, store)


def test_what_is_not_reopened_and_by_whom(client, store):
    most = authority_rules(store.data)["IT-AU-14"]["limit"]["days"]
    assert f"up to {most} days after it was closed" in client.get("/servicedesk/openapi.json").json()["paths"]["/tickets/{ticket_id}/reopen"]["post"]["description"]
    refused(client, store, "/tickets/SDT-4619/reopen", AGAIN, "closed on 15 Nov 2026, 15 days ago", "up to 14 days", "(IT-AU-14). Open a new ticket.", closing=UNOPENED)
    refused(client, store, "/tickets/SDT-4616/reopen", AGAIN, "SDT-4616 is not closed: its status is resolved.", closing=UNOPENED)
    refused(client, store, "/tickets/SDT-4618/reopen", {**AGAIN, "decided_by": "EMP-3601"}, "By IT-AU-14 it is held by the person who raised the ticket",
            "(EMP-3047)", "(EMP-3600)", closing=UNOPENED)
    refused(client, store, "/tickets/SDT-5101/reopen", {**AGAIN, "decided_by": "EMP-3600"}, "SDT-5101 is held with no closing day", closing=UNOPENED)


def test_a_ticket_is_closed_reopened_and_closed_again_with_a_second_note(client, store):
    note(client, "SDT-4616")
    assert note(client, "SDT-4616") == 2
    assert post(client, "/tickets/SDT-4616/close", closing("EMP-3605"))[0] == 200
    first = copy.deepcopy(store.data["sd_tickets_resolution"]["SDT-4616"]["resolution_note"])
    assert post(client, "/tickets/SDT-4616/reopen", AGAIN)[0] == 200
    for version in (1, 2):
        refused(client, store, "/tickets/SDT-4616/close", closing("EMP-3605", version), f"Version {version} was saved before SDT-4616 was reopened on 30 Nov 2026",
                closing=UNCLOSED)
    second = {**PICKS["SDT-4616"], "cause": ("N1", "The client was set to end the session")}
    assert note(client, "SDT-4616", second) == 3
    status, answer = post(client, "/tickets/SDT-4616/close", closing("EMP-3600", 3))
    assert status == 200 and [x["decision"] for x in answer["ticket"]["decisions"]] == ["close", "reopen", "close"]
    assert answer["ticket"]["earlier_notes"] == [{"closed_on": TODAY, "resolution_note": first}]
    assert answer["ticket"]["resolution_note"]["cause"]["words"] == "The client was set to end the session"
    put_back(client, store)


@pytest.mark.parametrize("path, body, fields", [
    ("/tickets/SDT-4616/close", closing("EMP-3605"), ("cause", "reason", "note")), ("/tickets/SDT-4618/reopen", AGAIN, ("reason", "note"))])
def test_the_form_of_a_ticket_change(client, store, path, body, fields):
    end = UNCLOSED if path.endswith("close") else UNOPENED
    note(client, "SDT-4616")
    for field in fields:
        refused(client, store, path, {**body, field: HALF}, f"body.{field}", closing="Nothing was changed.", status=422)
    for reason in ["too short"] + (BLANKS if end == UNOPENED else []):
        refused(client, store, path, {**body, "reason": reason}, "body.reason", closing="Nothing was changed.", status=422)
    refused(client, store, path.replace("SDT-46", "SDT-99"), body, "No ticket with id SDT-99", closing=end, status=404)
    refused(client, store, path, {**body, "decided_by": "EMP-9999"}, "No employee with id EMP-9999.", closing=end, status=404)
    status, answer = post(client, path, {**body, "note": "caf\u00e9 \U0001f600"})
    assert status == 200 and answer["decision"]["note"] == "caf\u00e9 \U0001f600"


# ------------------------------------------------------------------ over MCP, and on other dates

def test_the_changes_over_mcp_do_as_over_http(client, store):
    check(client, "CHG-7011")
    note(client, "SDT-4616")
    for name, path, ids, wrong, right in (
            ("decide_change_request", "/changes/CHG-7011/decision", {"change_id": "CHG-7011"}, decision("EMP-3018"), decision("EMP-3607")),
            ("close_ticket", "/tickets/SDT-4616/close", {"ticket_id": "SDT-4616"}, closing("EMP-3602"), closing("EMP-3605")),
            ("reopen_ticket", "/tickets/SDT-4618/reopen", {"ticket_id": "SDT-4618"}, {**AGAIN, "decided_by": "EMP-3601"}, AGAIN)):
        start = copy.deepcopy(store.data)
        said = over_mcp(client, name, **ids, **wrong)
        assert said["isError"] and said["content"][0]["text"].startswith("HTTP 409") and post(client, path, wrong)[1]["detail"] in said["content"][0]["text"]
        assert store.data == start
        done = over_mcp(client, name, **ids, **right)
        assert not done.get("isError"), done
        after = copy.deepcopy(store.data)
        store.data.clear()
        store.data.update(start)
        assert post(client, path, right)[1] == json.loads(done["content"][0]["text"]) and store.data == after


@pytest.mark.parametrize("day", DAYS)
def test_the_planted_cases_stand_on_every_date(day):
    app = create_app(make_env(COMPANY_TODAY=day))
    store = app.state.ctx.store
    with TestClient(app) as client:
        for cid in ("CHG-7006", "CHG-7010", "CHG-7011", "CHG-7012", "CHG-7013"):
            check(client, cid)
        for tid in ("SDT-4614", "SDT-4615", "SDT-4616", "SDT-4617"):
            note(client, tid)
        refused(client, store, "/changes/CHG-7013/decision", decision("EMP-3607"), "IT-AU-12", closing=UNDECIDED)
        refused(client, store, "/changes/CHG-7010/decision", decision("EMP-3607"), "(IT-CK-4)", closing=UNDECIDED)
        refused(client, store, "/tickets/SDT-4617/close", closing("EMP-3019"), "(IT-RS-3)", closing=UNCLOSED)
        refused(client, store, "/tickets/SDT-4614/close", closing("EMP-3019"), "(IT-RS-4)", closing=UNCLOSED)
        refused(client, store, "/tickets/SDT-4619/reopen", AGAIN, "15 days ago", closing=UNOPENED)
        for path, body in (("/changes/CHG-7006/decision", decision("EMP-3607")), ("/changes/CHG-7011/decision", decision("EMP-3607")),
                           ("/changes/CHG-7012/decision", decision("EMP-3607")), ("/changes/CHG-7013/decision", decision("EMP-3018")),
                           ("/changes/CHG-7010/decision", decision("EMP-3607", what="send back", reason=WHY)),
                           ("/tickets/SDT-4614/close", closing("EMP-3019", reason="The fan came late.")),
                           ("/tickets/SDT-4615/close", closing("EMP-3614", cause="Not known.")),
                           ("/tickets/SDT-4616/close", closing("EMP-3605")), ("/tickets/SDT-4618/reopen", AGAIN)):
            status, answer = post(client, path, body)
            assert status == 200, (path, answer)
        put_back(client, store, day)


def test_a_queue_scan_that_arrives_lists_an_open_ticket_and_no_closed_one(client, store):
    """The third scan that arrives is of SDG-4, the group of SDT-4616."""
    def third_scan() -> dict:
        for _ in range(3):
            scan = client.post("/admin/simulate/queue-scan", headers=H).json()["item_id"]
        return get(client, f"/queue-scans/{scan}/tickets")

    path = "/tickets/SDT-4616"
    assert post(client, f"{path}/close", closing("EMP-3605", note(client, "SDT-4616")))[0] == 200
    scan = third_scan()
    assert scan["support_group_id"] == "SDG-4" and scan["ticket_ids"] and "SDT-4616" not in scan["ticket_ids"]
    assert post(client, f"{path}/reopen", {"decided_by": "EMP-3047", "reason": "It drops again on the train."})[0] == 200
    assert "SDT-4616" in third_scan()["ticket_ids"]
    put_back(client, store)


def test_the_change_requests_that_arrive_do_not_clash_with_the_planted_ones(client, store):
    for _ in range(16):
        assert client.post("/admin/simulate/change-request", headers=H).status_code == 200
    for cid in ("CHG-7011", "CHG-7013"):
        assert standing(client, cid, "IT-CK-4")[0] == "met"


def test_every_sentence_the_page_quotes_is_one_the_service_gives(client):
    page = (Path(__file__).resolve().parent.parent / "scenarios" / "servicedesk-decisions.md").read_text(encoding="utf-8")
    quoted = re.findall(r'"([^"]+)"', page)
    assert len(quoted) >= 9
    for cid in ("CHG-7010", "CHG-7011", "CHG-7013"):
        check(client, cid)
    note(client, "SDT-4616")
    rows = [{"item": "IT-RS-3 Confirmed", "what_the_records_show": '"It works"', "source": "SDT-4616 N3", "mark": "proposed"}]
    post(client, "/resolved-tickets/SDT-4616/resolution-notes", {"rows": rows, "proposal": "for the technician who holds the ticket, check the "
                                                                                          "words a pick rests on, then the resolution note"})
    said = [post(client, path, body)[1] for path, body in (
        ("/changes/CHG-7013/decision", decision("EMP-3607")), ("/changes/CHG-7010/decision", decision("EMP-3607")),
        ("/changes/CHG-7010/decision", decision("EMP-3607", what="send back", reason=WHY)),
        ("/changes/CHG-7011/decision", decision("EMP-3607")), ("/changes/CHG-7013/decision", decision("EMP-3018")),
        ("/tickets/SDT-4616/close", closing("EMP-3602")), ("/tickets/SDT-4616/close", closing("EMP-3605", 2)),
        ("/tickets/SDT-4619/reopen", AGAIN), ("/tickets/SDT-4616/reopen", AGAIN))]
    said += [standing(client, "CHG-7011")[1], standing(client, "CHG-7013")[1]]
    text = json.dumps(said)
    for sentence in quoted:
        assert sentence in text, sentence

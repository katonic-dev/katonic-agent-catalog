"""The changes of the publishing part of the service desk: a help page published, a problem record opened or added to, and
a major incident update sent. Each planted case with its right answer, what each change refuses, what the reads show after
it, and the start given back by the system's reset. What every change refuses alike is in test_decisions.py."""
import json
from copy import deepcopy
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from company_it.app import create_app
from company_it.seed import build_all
from conftest import H, KEY, TODAY
from test_decisions import BLANKS, HALVES, NOT_WHOLE

ROOT = Path(__file__).resolve().parent.parent
DAY = date.fromisoformat(TODAY)
DAYS = ["2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-03-09", "2027-04-03", "2027-06-30", "2027-11-16", "2028-01-01",
        "2028-02-29", "2028-03-01", "2028-04-01", "2028-04-02", "2028-08-31", "2028-12-31"]
PAGE = " ".join((ROOT / "scenarios" / "servicedesk-publishing.md").read_text(encoding="utf-8").split())
# record prefix: path of the record, its read, its drafts, the notes a model picks from, the parts it picks, a proposal
KINDS = {
    "KBD": ("article-candidates", "article-review", "article-drafts", ("sd_article_candidates", "work_notes", "note"),
            ("symptom", "cause", "steps", "check"), "for the knowledge manager, check the article and decide whether it is published"),
    "MJI": ("major-incidents", "update-review", "update-drafts", ("sd_major_incidents", "call_log", "entry"),
            ("status", "impact", "step", "workaround"), "for the major incident manager, check the update and send it to the people affected"),
    "PBC": ("problem-candidates", "review", "problem-record-proposals", None, (), "for the problem manager, open a problem record"),
}
CHANGES = {"KBD": ("publish", "publish_help_page", "article_candidate_id", "Nothing was published."),
           "PBC": ("problem-record", "open_problem_record", "problem_candidate_id", "Nothing was changed."),
           "MJI": ("updates/send", "send_major_incident_update", "major_incident_id", "Nothing was sent.")}
PUBLISH = {"decided_by": "EMP-3611", "draft_version": 1, "title": "Desk screen stays dark"}
OPEN = {"decided_by": "EMP-3608", "draft_version": 1, "decision": "open", "title": "Sign-in fails at the authenticator step"}
ADD = {"decided_by": "EMP-3608", "draft_version": 1, "decision": "add"}
NONE = {"decided_by": "EMP-3608", "draft_version": 1, "decision": "none"}


def sending(clock="10:00", day=TODAY, **more):
    return {"decided_by": "EMP-3616", "draft_version": 1, "sent_at": f"{day}T{clock}", **more}


RIGHT = {"KBD-4706": PUBLISH, "PBC-4407": OPEN, "MJI-4806": sending()}


@pytest.fixture()
def desk(app):
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client


def store_of(client):
    return client.app.state.ctx.store


def get(client, path, **params):
    r = client.get(f"/servicedesk/{path}", headers=H, params=params)
    assert r.status_code == 200, r.text
    return r.json()


def measures(client, ident, **choices):
    """The read of the record's agent, with every part picked from the notes in order. choices gives another pick for a
    part: a note's number, or None for none."""
    path, read, _, notes, items, _ = KINDS[ident[:3]]
    if not notes:
        return get(client, f"{path}/{ident}/{read}")["added_by_the_company"]["measures"]
    held = {n[notes[2]]: n["text"] for n in store_of(client).data[notes[0]][ident][notes[1]]}
    chosen = {**dict(zip(items, held)), **choices}
    picks = [{"item": i, "choice": chosen.get(i) or "none", "quote": held.get(chosen.get(i), "")} for i in items]
    return get(client, f"{path}/{ident}/{read}", answer=json.dumps({"picks": picks}))["added_by_the_company"]["measures"]


def save(client, ident, rows=None, change=None, **choices):
    """Save the draft a right agent saves; change gives other fields for the row of a rule."""
    rows = rows or [{"item": f"{m['item']} {m['title']}", "what_the_records_show": m["sentence"], "source": m["source"],
                     "mark": m["standing"]} for m in measures(client, ident, **choices)]
    for rule, fields in (change or {}).items():
        next(r for r in rows if r["item"].startswith(rule)).update(fields)
    r = client.post(f"/servicedesk/{KINDS[ident[:3]][0]}/{ident}/{KINDS[ident[:3]][2]}", headers=H,
                    json={"rows": rows, "proposal": KINDS[ident[:3]][5]})
    assert r.status_code == 200, r.text
    return rows


def decide(client, ident, body):
    r = client.post(f"/servicedesk/{KINDS[ident[:3]][0]}/{ident}/{CHANGES[ident[:3]][0]}",
                    headers={**H, "Content-Type": "application/json"}, content=json.dumps(body))
    return r.status_code, r.json()


def refused(client, ident, body, *said, status=409):
    """The refusal: its status, applied false, the words, the closing sentence, and not one record changed."""
    before = deepcopy(store_of(client).data)
    got, answer = decide(client, ident, body)
    assert got == status and answer["applied"] is False, answer
    for words in said:
        assert words in answer["detail"], answer["detail"]
    if status != 422:
        assert answer["detail"].endswith(" " + CHANGES[ident[:3]][3])
    assert store_of(client).data == before
    return answer["detail"]


def applied(client, ident, body):
    status, answer = decide(client, ident, body)
    assert status == 200 and answer["applied"] is True and answer["kind"] == "change", answer
    assert answer[CHANGES[ident[:3]][2]] == ident
    return answer


def candidate_held(client, ident, answer, key):
    """The answer holds the candidate the decision is kept on, as held and without its saved drafts."""
    held = answer[key]
    record = store_of(client).data[f"sd_{key}s"][ident]
    assert held == {k: v for k, v in record.items() if not k.endswith("_drafts")} and len(held) < len(record)
    assert held["id"] == ident and held["decision"] == answer["decision"]
    return held


def reset(client, day=DAY):
    assert client.post("/admin/reset/servicedesk", headers=H).status_code == 200
    assert store_of(client).data == build_all(day) and store_of(client).counters == {}


# ------------------------------------------------------------------ every row of the page's tables

CASES = [  # record, body, the words of the refusal, or None where it is applied
    ("KBD-4706", PUBLISH, None),
    ("KBD-4702", PUBLISH, "The candidate names HOW-4, Work from home with remote access, as a how-to page on the same topic."),
    ("KBD-4706", {**PUBLISH, "decided_by": "EMP-3615"}, "it is held by the knowledge manager, Elowyn Rodda (EMP-3611)."),
    ("KBD-4704", PUBLISH, "The answer says that none of the 3 work notes says how the person can tell it worked."),
    ("KBD-4706", {**PUBLISH, "title": "Print from a laptop"}, "HOW-8 already has the title Print from a laptop"),
    ("PBC-4407", OPEN, None),
    ("PBC-4405", OPEN, "2 incidents on CI-2001 Mail gateway are among the tickets found"),
    ("PBC-4405", NONE, None),
    ("PBC-4403", OPEN, "Add the incidents to PBR-4382."),
    ("PBC-4403", ADD, None),
    ("PBC-4407", ADD, "No problem record is open on CI-2017 Sign-in service."),
    ("PBC-4407", NONE, "To decide on none needs a reason."),
    ("PBC-4406", NONE, "it is held by the IT manager, Kit Sandercock (EMP-3018)."),
    ("PBC-4406", {**NONE, "decided_by": "EMP-3018"}, "Where the problem rules are silent a decision takes a reason (IT-AU-16)."),
    ("PBC-4406", {**OPEN, "decided_by": "EMP-3018", "reason": "The server stopped three times."}, None),
    ("PBC-4407", {**OPEN, "decided_by": "EMP-3603"}, "it is held by the problem manager, Talan Mennear (EMP-3608)."),
    ("MJI-4806", sending(), None),
    ("MJI-4806", sending("10:01"), None),
    ("MJI-4806", sending(decided_by="EMP-3603"), "it is held by the major incident manager of the incident, Dowr Penhallow (EMP-3616)."),
    ("MJI-4806", sending("08:59"), "and this one cannot be sent before it"),
]
WITHOUT = {"KBD-4704": {"check": None}}  # the parts that no note gives


@pytest.mark.parametrize("ident, body, said", CASES)
def test_each_case_of_the_page_is_answered_as_it_says(desk, ident, body, said):
    assert ident in PAGE and body["decided_by"] in PAGE and (said is None or said in PAGE)
    save(desk, ident, **WITHOUT.get(ident, {}))
    if said:
        refused(desk, ident, body, said)
    else:
        made = applied(desk, ident, body)["decision"]
        assert made["decided_by"] == body["decided_by"] and made["decided_on"] == TODAY and made["draft_version"] == 1
        reset(desk)


@pytest.mark.parametrize("day", DAYS)
def test_the_planted_cases_hold_on_every_date(day):
    with TestClient(create_app({"COMPANY_API_KEY": KEY, "COMPANY_TODAY": day}), raise_server_exceptions=False) as client:
        for ident in ("KBD-4706", "KBD-4702", "KBD-4704", "PBC-4407", "PBC-4405", "PBC-4403", "PBC-4406", "MJI-4806"):
            save(client, ident, **WITHOUT.get(ident, {}))
        for want_refusal in (True, False):
            for ident, body, said in CASES:
                body = {**body, **({"sent_at": day + body["sent_at"][10:]} if "sent_at" in body else {})}
                if said and want_refusal:
                    refused(client, ident, body, said)
                elif not said and not want_refusal and body.get("sent_at", "")[11:] != "10:01":
                    applied(client, ident, body)
        assert store_of(client).data["sd_problems"]["PBR-4383"]["incident_ids"] == ["SDT-4361", "SDT-4362", "SDT-4363"]
        reset(client, date.fromisoformat(day))


@pytest.mark.parametrize("ident", RIGHT)
def test_over_mcp_as_over_http(app, desk, ident):
    _, name, id_field, closing = CHANGES[ident[:3]]

    def call(body):
        r = desk.post("/servicedesk/mcp", headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
            "name": name, "arguments": {id_field: ident, **body}}}).json()["result"]
        return r.get("isError", False), r["content"][0]["text"]

    save(desk, ident)
    wrong, said = call({**RIGHT[ident], "decided_by": "EMP-3018"})
    assert wrong and "HTTP 409" in said and "does not hold this decision" in said and closing in said
    wrong, said = call(RIGHT[ident])
    assert not wrong
    over_mcp = json.loads(said)
    reset(desk)
    save(desk, ident)
    assert applied(desk, ident, RIGHT[ident]) == {"demo_data": True, **over_mcp}


# ------------------------------------------------------------------ what each change refuses alike

@pytest.mark.parametrize("ident", RIGHT)
def test_a_decision_is_made_once_and_rests_on_a_saved_draft(desk, ident):
    body = RIGHT[ident]
    refused(desk, ident, body, "None is saved.")
    save(desk, ident)
    refused(desk, ident, {**body, "draft_version": 2}, "The saved versions are 1.")
    refused(desk, ident, {**body, "decided_by": "EMP-9999"}, "No employee with id EMP-9999", status=404)
    applied(desk, ident, body)
    refused(desk, ident, body, "A decision is already recorded on")
    refused(desk, ident, {**body, "decided_by": "EMP-3018"}, "A decision is already recorded on")


@pytest.mark.parametrize("ident", RIGHT)
def test_a_draft_that_does_not_agree_with_the_records_carries_no_decision(desk, ident):
    body = RIGHT[ident]
    last = {"KBD": ("IT-KA-5", "page exists"), "PBC": ("IT-PB-3", "add to the open record"), "MJI": ("IT-MU-5", "missed")}[ident[:3]]
    rows = save(desk, ident, change={last[0]: {"mark": last[1]}})
    refused(desk, ident, body, f"Version 1 marks {last[0]} {last[1]}, and the records now show")
    save(desk, ident, rows=rows[:-2])
    refused(desk, ident, {**body, "draft_version": 2}, "Version 2 has no row on")
    save(desk, ident, change={last[0]: {"item": "IT-ZZ-1 Another rule"}})
    refused(desk, ident, {**body, "draft_version": 3}, 'has a row on "IT-ZZ-1 Another rule"')


@pytest.mark.parametrize("ident, rule, note", [("KBD-4706", "IT-KA-3", "N3"), ("MJI-4806", "IT-MU-3", "L3")])
def test_only_words_of_the_records_are_published_or_sent(desk, ident, rule, note):
    body, n = RIGHT[ident], 0
    first = {"KBD": "N1", "MJI": "L1"}[ident[:3]]
    for change, said in (
            ({"what_the_records_show": f'{note}: "Buy another one."'}, f'quotes "Buy another one.", and {note} does not hold those words'),
            ({"source": f"{ident} {first}"}, f"and {first} does not hold those words"), ({"source": f"{ident} X9"}, "is not one of the 4 notes"),
            ({"what_the_records_show": f"{note} says it."}, f"quotes no words of {note}"),
            ({"mark": "check the words"}, f"marks {rule} check the words, so that part is not settled"),
            ({"mark": "not a choice"}, f"marks {rule} not a choice, so that part is not settled")):
        n += 1
        save(desk, ident, change={rule: change})
        refused(desk, ident, {**body, "draft_version": n}, said)
    rows = save(desk, ident)
    save(desk, ident, rows=[*rows, {**rows[2], "item": f"{rule} once more"}])
    refused(desk, ident, {**body, "draft_version": n + 2}, "The answer gives 2 picks for", "and one is asked for")


@pytest.mark.parametrize("ident", RIGHT)
def test_odd_fields_are_refused_with_422(desk, ident):
    save(desk, ident)
    body = RIGHT[ident]
    bad = [("draft_version", x) for x in (*NOT_WHOLE, 0, 10.5)] + [("decided_by", x) for x in (*BLANKS, *HALVES)] + [("note", x) for x in HALVES]
    if "title" in body:
        bad += [("title", x) for x in (*BLANKS, *HALVES, "x" * 121, 5, None)]
    if "sent_at" in body:
        bad += [("sent_at", x) for x in ("", "10:00", "2026-11-30T24:00", "2026-02-30T10:00", "2026-11-30T10:00Z", None, *HALVES)]
    if "decision" in body:
        bad += [("reason", x) for x in (*HALVES, "too short")] + [("decision", x) for x in ("close", "", None, True)]
    for field, value in bad:
        refused(desk, ident, {**body, field: value}, status=422)
    for field in body:
        refused(desk, ident, {k: v for k, v in body.items() if k != field}, field, status=422)
    refused(desk, ident, {**body, "draft_version": 10 ** 30}, "has no saved")
    applied(desk, ident, {**body, "draft_version": 1.0, "decided_by": body["decided_by"].lower(), "note": "\u3164"})


# ------------------------------------------------------------------ a help page

def test_a_published_page_is_found_by_the_reads_until_the_reset(desk):
    start = get(desk, "it-help/search")
    save(desk, "KBD-4706")
    answer = applied(desk, "KBD-4706", PUBLISH)
    page = answer["page"]
    held = candidate_held(desk, "KBD-4706", answer, "article_candidate")
    assert held["status"] == "published" and held["published_page_id"] == "HOW-9"
    assert page["id"] == "HOW-9" and page["title"] == PUBLISH["title"] and page["kind"] == "how-to page"
    assert page["text"] == (
        "What you see: The screen on the desk stays dark when the laptop is put in the dock. Why it happens: The dock passes no "
        "picture after a power cut until it is started again. What to do: Take the laptop out, unplug the dock for ten seconds, "
        "plug it in again and put the laptop back. How to tell it worked: The desk screen shows the picture within a minute.")
    assert get(desk, "it-help/search", q="dock")["items"] == [page]
    assert get(desk, "it-help/search")["items"] == [*start["items"], page]
    assert {k: v for k, v in get(desk, "it-help/pages/HOW-9").items() if k != "demo_data"} == page
    choices = get(desk, "questions/SDT-4801/reply-question")["added_by_the_company"]["question"]["items"][0]["choices"]
    assert choices[-1] == {"choice": "HOW-9", "means": PUBLISH["title"]}
    r = get(desk, "article-candidates/KBD-4706/article-question")
    assert r["status"] == "published" and r["published_page_id"] == "HOW-9" and r["decision"] == answer["decision"]
    save(desk, "KBD-4705", check="N3", steps="N2")
    refused(desk, "KBD-4705", PUBLISH, "HOW-9 already has the title Desk screen stays dark")
    assert applied(desk, "KBD-4705", {**PUBLISH, "title": "Invites an hour out"})["page"]["id"] == "HOW-10"
    reset(desk)
    assert get(desk, "it-help/search") == start


def test_a_title_another_page_has_is_refused_however_it_is_written(desk):
    save(desk, "KBD-4706")
    for title, page in (("print  FROM a laptop", "HOW-8"), ("Print from a laptop\u200b", "HOW-8"), ("Passwords", "ITP-3")):
        refused(desk, "KBD-4706", {**PUBLISH, "title": title}, f"{page} already has the title")
    assert applied(desk, "KBD-4706", {**PUBLISH, "title": " A \n" + "x" * 100})["page"]["title"] == "A " + "x" * 100


def test_a_page_may_leave_out_the_cause_and_no_other_part(desk):
    for n, (part, rule) in enumerate((("symptom", "IT-KA-1"), ("steps", "IT-KA-3"), ("check", "IT-KA-4")), start=1):
        save(desk, "KBD-4706", **{part: None})
        refused(desk, "KBD-4706", {**PUBLISH, "draft_version": n}, f"By {rule} a how-to page gives this part")
    save(desk, "KBD-4706", cause=None)
    answer = applied(desk, "KBD-4706", {**PUBLISH, "draft_version": 4})
    assert "Why it happens" not in answer["page"]["text"] and "It gives no cause" in answer["message"]


# ------------------------------------------------------------------ a problem record

def test_an_opened_problem_record_holds_the_incidents_until_the_reset(desk):
    save(desk, "PBC-4407")
    answer = applied(desk, "PBC-4407", OPEN)
    record = answer["problem_record"]
    assert candidate_held(desk, "PBC-4407", answer, "problem_candidate")["status"] == "problem record PBR-4383 opened"
    ids = ["SDT-4361", "SDT-4362", "SDT-4363"]
    assert record == {"id": "PBR-4383", "title": OPEN["title"], "configuration_item_id": "CI-2017", "opened_at": TODAY, "opened_by": "EMP-3608",
                      "status": "open, root cause being looked for", "closed_at": None, "incident_ids": ids, "root_cause": None, "change_ids": []}
    assert all(store_of(desk).data["sd_tickets_problems"][i]["problem_id"] == "PBR-4383" for i in ids)
    review = get(desk, "problem-candidates/PBC-4407/review")
    assert review["status"] == "problem record PBR-4383 opened" and review["decision"]["decision"] == "open"
    said = review["added_by_the_company"]["measures"][2]["sentence"]
    assert said.endswith("has been open on CI-2017 Sign-in service since 30 Nov 2026, and holds every incident found.") and said.startswith("PBR-4383")
    # a later scan of the item lists none of them, and opens no second record
    assert desk.post("/admin/simulate/problem-candidate", headers=H).json()["item_id"] == "PBC-4901"
    assert get(desk, "problem-candidates/PBC-4901/review")["ticket_ids"] == []
    save(desk, "PBC-4901")
    refused(desk, "PBC-4901", OPEN, "By IT-PB-3 no second problem record is opened on an item.", "PBR-4383")
    refused(desk, "PBC-4901", ADD, "There is nothing to add to.", "holds every incident found")
    applied(desk, "PBC-4901", NONE)
    assert desk.post("/admin/reset", headers=H).status_code == 200 and store_of(desk).data == build_all(DAY)


def test_two_candidates_on_one_item_open_one_record(desk):
    assert desk.post("/admin/simulate/problem-candidate", headers=H).json()["item_id"] == "PBC-4901"
    save(desk, "PBC-4901")
    save(desk, "PBC-4407")
    applied(desk, "PBC-4901", OPEN)
    refused(desk, "PBC-4407", OPEN, "By IT-PB-3 no second problem record is opened on an item.")


def test_an_open_record_takes_the_incidents_and_a_new_one_names_the_changes(desk):
    save(desk, "PBC-4403")
    answer = applied(desk, "PBC-4403", ADD)
    assert answer["problem_record"]["incident_ids"] == [f"SDT-432{n}" for n in range(1, 6)] and "change_ids" not in answer["problem_record"]
    assert "with SDT-4323, SDT-4324 and SDT-4325." in answer["message"]
    assert candidate_held(desk, "PBC-4403", answer, "problem_candidate")["status"] == "incidents added to problem record PBR-4382"
    assert "holds every incident found" in get(desk, "problem-candidates/PBC-4403/review")["added_by_the_company"]["measures"][2]["sentence"]
    save(desk, "PBC-4401")
    answer = applied(desk, "PBC-4401", OPEN)
    assert answer["problem_record"]["change_ids"] == ["CHG-7301"] and "names CHG-7301" in answer["message"]
    save(desk, "PBC-4404")  # one P1 incident
    assert applied(desk, "PBC-4404", OPEN)["problem_record"]["id"] == "PBR-4384"
    reset(desk)


def test_none_needs_a_reason_only_where_a_rule_calls_for_a_record(desk):
    save(desk, "PBC-4405")
    refused(desk, "PBC-4405", ADD, "There is nothing to add to.")
    answer = applied(desk, "PBC-4405", NONE)
    assert candidate_held(desk, "PBC-4405", answer, "problem_candidate")["status"] == "no problem record opened"
    assert answer["problem_record"] is None and get(desk, "problem-candidates/PBC-4405/review")["status"] == "no problem record opened"
    for ident in ("PBC-4407", "PBC-4403"):
        save(desk, ident)
        refused(desk, ident, {**NONE, "reason": "\u3164"}, "To decide on none needs a reason.")
        assert applied(desk, ident, {**NONE, "reason": "The vendor has the fault in hand."})["decision"]["reason"]
    assert store_of(desk).data["sd_problems"] == build_all(DAY)["sd_problems"]
    save(desk, "PBC-4406")
    for body in (OPEN, ADD, {**NONE, "reason": "The vendor has the fault in hand."}):
        refused(desk, "PBC-4406", body, "By IT-AU-16 it is held by the IT manager, Kit Sandercock (EMP-3018).", "IT-PB-1 is silent on PBC-4406")


def test_the_it_manager_decides_with_a_reason_where_the_problem_rules_are_silent(desk):
    mine = {"decided_by": "EMP-3018", "reason": "The server stopped three times."}
    save(desk, "PBC-4407")  # a rule calls for a record, so it is the problem manager's
    refused(desk, "PBC-4407", {**OPEN, **mine}, "it is held by the problem manager, Talan Mennear (EMP-3608).")
    for ident in ("PBC-4406", "PBC-4902"):
        if ident == "PBC-4902":
            assert [desk.post("/admin/simulate/problem-candidate", headers=H).json()["item_id"] for _ in range(2)][-1] == ident
        save(desk, ident)
        for body in (OPEN, NONE, {**OPEN, "reason": "\u3164"}):
            refused(desk, ident, {**body, "decided_by": "EMP-3018"}, "takes a reason (IT-AU-16)", f"IT-PB-1 is silent on {ident}")
        refused(desk, ident, {**ADD, **mine}, "There is nothing to add to.")
        made = applied(desk, ident, {**NONE, **mine})["decision"]
        assert made["as"] == "IT manager" and made["reason"] == mine["reason"]
        refused(desk, ident, {**NONE, **mine}, "A decision is already recorded on")
    assert desk.post("/admin/reset", headers=H).status_code == 200 and store_of(desk).data == build_all(DAY)
    save(desk, "PBC-4406")
    record = applied(desk, "PBC-4406", {**OPEN, **mine})["problem_record"]
    assert record["opened_by"] == "EMP-3018" and record["incident_ids"] == ["SDT-4351", "SDT-4352", "SDT-4353"]
    reset(desk)


def test_a_title_is_given_to_open_and_only_then(desk):
    save(desk, "PBC-4407")
    refused(desk, "PBC-4407", {k: v for k, v in OPEN.items() if k != "title"}, "to open a problem record needs a title", status=422)
    refused(desk, "PBC-4407", {**NONE, "title": "A title"}, "only a problem record that is opened is given a title", status=422)


# ------------------------------------------------------------------ an update on a major incident

def test_an_update_is_in_time_at_exactly_an_hour_and_late_a_minute_after(desk):
    save(desk, "MJI-4806")
    answer = applied(desk, "MJI-4806", sending("10:00"))
    assert "60 minutes after the last one, within the hour. The next is due by 30 Nov 2026 at 11:00." in answer["message"]
    assert answer["next_update_due_at"] == f"{TODAY}T11:00" and answer["decision"]["minutes_late"] == 0
    assert answer["decision"]["text"].startswith("Where things stand: The file server at Northgate stopped when its disk controller failed. ")
    r = get(desk, "major-incidents/MJI-4806/update-question")
    assert r["last_update_at"] == f"{TODAY}T10:00" and r["update_asked_at"] == f"{TODAY}T11:00" and r["status"] == "open"
    assert r["updates_sent"] == [answer["decision"]]
    held = answer["major_incident"]
    assert held == {k: v for k, v in store_of(desk).data["sd_major_incidents"]["MJI-4806"].items() if k != "update_drafts"}
    assert held["last_update_at"] == f"{TODAY}T10:00" and held["updates_sent"] == [answer["decision"]] and "update_drafts" not in held
    assert get(desk, "major-incidents/MJI-4806/update-drafts")["items"][0]["sent_at"] == f"{TODAY}T10:00"
    save(desk, "MJI-4806")  # the next one
    refused(desk, "MJI-4806", sending("09:59", draft_version=2), "The last update on MJI-4806 went out on 30 Nov 2026 at 10:00")
    assert "1 minute late" in applied(desk, "MJI-4806", sending("11:01", draft_version=2))["message"]
    refused(desk, "MJI-4806", sending("11:30"), "recorded on version 1 in MJI-4806")
    reset(desk)
    save(desk, "MJI-4806")
    assert "61 minutes after the last one, 1 minute late." in applied(desk, "MJI-4806", sending("10:01"))["message"]


def test_an_update_is_sent_after_the_log_it_quotes_and_on_the_company_date(desk):
    save(desk, "MJI-4806")
    refused(desk, "MJI-4806", sending("09:39"), "The update quotes L4 of 30 Nov 2026 at 09:40, and cannot be sent before it")
    refused(desk, "MJI-4806", sending("00:00", day="2026-12-01"), "the company date is 30 Nov 2026")
    refused(desk, "MJI-4806", sending("23:59", day="9999-12-31"), "the company date is 30 Nov 2026")
    refused(desk, "MJI-4806", sending("23:59", day="2026-11-29"), "cannot be sent before it")
    assert applied(desk, "MJI-4806", sending("09:40"))["decision"]["minutes_after_the_last"] == 40
    reset(desk)
    save(desk, "MJI-4806")
    assert applied(desk, "MJI-4806", sending("23:59"))["next_update_due_at"] == "2026-12-01T00:59"


def test_a_part_the_log_does_not_give_is_left_out_and_an_empty_update_is_not_sent(desk):
    save(desk, "MJI-4806", status=None, impact=None, step=None, workaround=None)
    refused(desk, "MJI-4806", sending(), "gives no words of the log")
    save(desk, "MJI-4802", workaround=None)
    answer = applied(desk, "MJI-4802", sending("14:46"))
    assert "What you can do meanwhile" not in answer["decision"]["text"] and "16 minutes late" in answer["message"]


def test_an_incident_that_is_not_open_takes_no_update(desk):
    save(desk, "MJI-4806")
    store_of(desk).data["sd_major_incidents"]["MJI-4806"]["status"] = "resolved"
    refused(desk, "MJI-4806", sending(), "MJI-4806 is resolved, and an update is sent only while the incident is open.")

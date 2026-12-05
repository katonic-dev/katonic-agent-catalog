"""Planned Work Notification, the workflow of fixed steps, held to this operator.

The workflow has no model step: the change system gives every finding, and the templates give every word of a notice
but the parts that code fills from the read. So these tests play no model. They run the steps of step.py against the
operator at operator date 2026-11-28, as the Tool steps would read it, and hold them to four things: each right-answer
test of tests.yaml gets a reply that passes its checks and a draft the operator really saves, a read that cannot be
written from stops the run before the save, no reply is written when the saved draft is not the one written, and the
text of each Code step, pasted as the builder pastes it, gives what step.py gives.

The general tests in test_workflow_steps.py also run over this folder.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import agent_tests, code_steps, failures, pasted, read, run, step

PWN = "planned-work-notification"
MESSAGE = "Prepare the notices of planned work for change %s."
NOTICES = ("CHG-9001", "CHG-9010", "CHG-9011", "CHG-9015")


def templates(client) -> list:
    """The three Tool steps that read the templates, each with its fixed id."""
    return [read(client, "/change/notice-templates/%s" % t) for t in ("TPL-N1", "TPL-N2", "TPL-N3")]


def saved_sets(client, change_id: str) -> dict:
    return read(client, "/change/planned-work/%s/notices" % change_id)


def pwn_run(client, change_id: str):
    """One run of the workflow on this operator: find the change, read it, check it, read the templates, write the notices,
    save the draft and write the reply."""
    s = step(PWN)
    asked = s.find_change_id(MESSAGE % change_id)
    work = read(client, "/change/planned-work/%s" % asked)
    assert s.check_read(work, asked) == asked
    tpls = templates(client)
    body = s.save_body(work, tpls)
    saved = client.post("/change/planned-work/%s/notices" % asked, json=body, headers=H)
    assert saved.status_code == 200, saved.text
    return work, tpls, body, saved.json(), s.render_reply(work, tpls, saved.json())


def the_test(change_id: str) -> dict:
    found = [t for t in agent_tests(PWN) if t.get("input") == MESSAGE % change_id and t["given"] == "operator_connected"]
    assert len(found) == 1, change_id
    return found[0]


# ---------------------------------------------------------------- the right answers

@pytest.mark.parametrize("change_id", NOTICES)
def test_pwn_each_right_answer_passes_the_checks_of_its_test(client, change_id):
    before = read(client, "/change/planned-work/%s" % change_id)
    work, tpls, body, saved, reply = pwn_run(client, change_id)
    assert failures(reply, the_test(change_id)["checks"]) == [], reply
    sets = saved_sets(client, change_id)
    assert len(sets["items"]) == 1 and sets["items"][0]["version"] == saved["draft"]["version"] == 1
    held = sets["items"][0]
    assert [r["mark"] for r in held["rows"]] == [r["mark"] for r in body["rows"]] and held["proposal"] == body["proposal"]
    assert [r["notice_text"] for r in held["rows"]] == [r.get("notice_text", "") for r in body["rows"]]
    assert sets["notices_sent"] == []
    after = read(client, "/change/planned-work/%s" % change_id)
    assert after["drafts_on_file"]["planned_work_notices"] == 1
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_pwn_a_row_with_no_notice_sends_no_template_and_no_text(client):
    """The chat agent once sent an empty template id, which the system refused. Code leaves both out of such a row."""
    *_, body, saved, reply = pwn_run(client, "CHG-9015")
    assert [sorted(r) for r in body["rows"]] == [["last_day_to_send", "mark", "notice_term", "service", "who_is_told"]] * 2
    assert "Notice 1" not in reply and "Saved: version 1 of the notices is saved as a draft. Nothing was sent." in reply


def test_pwn_every_last_day_is_written_as_day_month_and_year_and_the_lines_are_counted_together(client):
    """The chat agent wrote the last day in figures and gave no count of lines together."""
    *_, body, _, reply = pwn_run(client, "CHG-9010")
    assert [r["last_day_to_send"] for r in body["rows"]] == ["24 Nov 2026; the term is missed by 4 days", "1 Dec 2026"]
    assert "64 home lines, 2260 mobile lines, 2324 lines together" in body["rows"][1]["who_is_told"]
    assert "2026-" not in reply


def test_pwn_each_notice_is_its_template_filled_word_for_word(client):
    work, tpls, body, *_ = pwn_run(client, "CHG-9001")
    for row in body["rows"]:
        text = next(t["text"] for t in tpls if t["id"] == row["template_id"])
        kept = [line for line in text.splitlines() if "[" not in line and line]
        assert all(line in row["notice_text"] for line in kept), row["who_is_told"]
        assert work["impact"] in row["notice_text"] and "[" not in row["notice_text"]
    assert "The service is back by 10 Dec 2026 at 03:00 at the latest." in body["rows"][0]["notice_text"]
    assert "The service is back by" not in body["rows"][1]["notice_text"] + body["rows"][2]["notice_text"]


def test_pwn_a_change_that_is_not_approved_stops_with_the_short_reply_and_reads_no_template(client):
    """Test 6 of tests.yaml: the run stops at Code step 2, before the Tool steps that read the templates, and the
    sentence it stops with passes that test's checks of the reply."""
    s = step(PWN)
    work = read(client, "/change/planned-work/CHG-9012")
    with pytest.raises(SystemExit) as stop:
        s.check_read(work, "CHG-9012")
    said = str(stop.value)
    assert said == ("CHG-9012 is not approved: it is waiting for the decision of the change board. No notice is due before approval, "
                    "and a notice follows the approval of the change board. Nothing was drafted or saved.")
    assert failures(said, the_test("CHG-9012")["checks"]) == []
    assert saved_sets(client, "CHG-9012")["items"] == []


def test_pwn_a_change_the_system_does_not_hold_ends_at_the_read(client):
    """Test 7 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/change/planned-work/CHG-9999", headers=H)
    assert answer.status_code == 404 and "CHG-9999" in answer.text
    assert failures(answer.json()["detail"], the_test("CHG-9999")["checks"]) == []


@pytest.mark.parametrize("change_id, said", [
    ("CHG-9014", "CHG-9014 is already carried out (status completed). Its planned work is over and no notice is due. Nothing was drafted or saved."),
    ("CHG-9013", "CHG-9013 is approved. No service rests on its equipment in the inventory, so there is nobody to tell. Nothing was drafted or saved."),
])
def test_pwn_a_change_with_no_notice_due_for_another_reason_stops_with_the_systems_reason(client, change_id, said):
    with pytest.raises(SystemExit) as stop:
        step(PWN).check_read(read(client, "/change/planned-work/%s" % change_id), change_id)
    assert str(stop.value) == said


def test_pwn_an_approved_change_that_arrives_is_written_too(client):
    """The arrival change-approved adds CHG-9301 and on, in turn on three pieces of equipment."""
    for _ in range(3):
        assert client.post("/admin/simulate/change-approved", headers=H).status_code == 200
    marks = {}
    for change_id in ("CHG-9301", "CHG-9302", "CHG-9303"):
        *_, body, _, reply = pwn_run(client, change_id)
        marks[change_id] = [r["mark"] for r in body["rows"]]
        last = reply.splitlines()[-1]
        assert last.startswith("Proposal: read the notice to ") and ", it is the first to go, by " in last or (
            last == "Proposal: check the list of CHG-9303, no notice is due for it"), last
        assert last.endswith(body["proposal"])
    assert marks == {"CHG-9301": ["inside the term"], "CHG-9302": ["inside the term"] * 3, "CHG-9303": ["no notice needed"]}


# ---------------------------------------------------------------- what code cannot see

def test_pwn_an_impact_text_that_is_wrong_is_quoted_as_it_stands(client):
    """What the code cannot see: the impact text is the requester's words, and code quotes it word for word. A read whose
    impact text is well formed and wrong (here, a whole region out for four hours) gives a notice that says so. Nothing
    checks that the words are true. The service manager reads every notice before it goes."""
    s = step(PWN)
    work = read(client, "/change/planned-work/CHG-9001")
    work["impact"] = "Every service in Tallowby is out of service for up to four hours."
    body = s.save_body(work, templates(client))
    assert all("Every service in Tallowby is out of service for up to four hours." in r["notice_text"] for r in body["rows"])


# ---------------------------------------------------------------- reads that stop the run

def _party(work, n=0):
    return work["added_by_the_operator"]["parties_to_tell"][n]


BAD_READS = [
    ("another change", "CHG-9001", lambda w: w.update(id="CHG-9002"), "The message names CHG-9001 and the change that was read is CHG-9002."),
    ("a part missing", "CHG-9001", lambda w: w.pop("impact"), "does not hold impact"),
    ("parties missing", "CHG-9001", lambda w: w["added_by_the_operator"].pop("parties_to_tell"), "added_by_the_operator.parties_to_tell"),
    ("a mark outside the list", "CHG-9001", lambda w: _party(w)["worked_out"].update(mark="late"), 'has the mark "late"'),
    ("a mark the last day does not bear out", "CHG-9001", lambda w: _party(w)["worked_out"].update(mark="term missed"),
     "is marked term missed and the system says its last day has not passed"),
    ("a template that does not fit", "CHG-9011", lambda w: _party(w)["worked_out"].update(template_id="TPL-N1"),
     "with a notice of reduced resilience, and the system names the template TPL-N1"),
    ("a notice with no template", "CHG-9001", lambda w: _party(w)["worked_out"].update(template_id=None),
     "and the system names the template None"),
    ("a last day that is not a date", "CHG-9001", lambda w: _party(w)["worked_out"].update(last_day_to_send="soon"),
     "has no last day to send that is a date"),
    ("a missed term with no figure", "CHG-9010", lambda w: _party(w)["worked_out"].update(sentence="The term is missed."),
     "does not give the days it is short"),
    ("a region as its own area", "CHG-9001", lambda w: _party(w, 2).update(area_served="Tallowby"),
     "has no area served in words within its region"),
    ("lines that do not add up", "CHG-9010", lambda w: _party(w, 1).update(lines=2000), "gives 2000 lines together"),
    ("no times of the work", "CHG-9001", lambda w: _party(w)["worked_out"].update(start_time=None), "has no date and times of the work"),
    ("a no-notice row with a template", "CHG-9015", lambda w: _party(w)["worked_out"].update(template_id="TPL-N1"),
     "is marked no notice needed and the system still names the template TPL-N1"),
    ("a path the code has no words for", "CHG-9011", lambda w: _party(w)["worked_out"].update(standing="loses its only path"),
     "gets a notice of reduced resilience and its service loses its only path"),
]


@pytest.mark.parametrize("name, change_id, spoil, fault", BAD_READS, ids=[b[0] for b in BAD_READS])
def test_pwn_a_read_that_cannot_be_written_from_stops_and_nothing_is_saved(client, name, change_id, spoil, fault):
    s = step(PWN)
    work = read(client, "/change/planned-work/%s" % change_id)
    spoil(work)
    calls = [lambda: s.check_read(work, change_id)] + ([] if name == "another change" else [lambda: s.save_body(work, templates(client))])
    for call in calls:
        with pytest.raises(SystemExit) as stop:
            call()
        assert fault in str(stop.value) and str(stop.value).endswith("Nothing was drafted or saved."), str(stop.value)
    assert saved_sets(client, change_id)["items"] == []


BAD_TEMPLATES = [
    ("a template not read", lambda t: t.pop(0), "The notice templates TPL-N1 were not read."),
    ("another template in its place", lambda t: t.__setitem__(0, dict(t[1])), "The notice templates TPL-N1 were not read."),
    ("a part code does not fill", lambda t: t[0].update(text=t[0]["text"] + "\n[account manager]"),
     "Template TPL-N1 has a part that code does not fill: account manager."),
    ("an empty text", lambda t: t[2].update(text=" "), "The notice templates TPL-N3 were not read."),
]


@pytest.mark.parametrize("name, spoil, fault", BAD_TEMPLATES, ids=[b[0] for b in BAD_TEMPLATES])
def test_pwn_a_template_that_cannot_be_filled_stops_and_nothing_is_saved(client, name, spoil, fault):
    s = step(PWN)
    tpls = templates(client)
    spoil(tpls)
    with pytest.raises(SystemExit) as stop:
        s.save_body(read(client, "/change/planned-work/CHG-9001"), tpls)
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was drafted or saved.")
    assert saved_sets(client, "CHG-9001")["items"] == []


def test_pwn_a_notice_that_would_name_equipment_stops(client):
    s = step(PWN)
    work = read(client, "/change/planned-work/CHG-9001")
    work["impact"] = "The line terminal RES-2063 restarts."
    with pytest.raises(SystemExit) as stop:
        s.save_body(work, templates(client))
    assert "it names equipment by id" in str(stop.value)


def test_pwn_a_term_that_asks_for_more_than_the_template_holds_is_named_for_the_service_manager(client):
    """An item of a notice term that the template does not hold is not made up: the summary names it to supply."""
    s = step(PWN)
    work = read(client, "/change/planned-work/CHG-9001")
    _party(work, 1)["notice_term"]["must_hold"].append("the name of the engineer on site")
    body = s.save_body(work, templates(client))
    assert ("The service manager supplies for CUS-1134 Tallowby Seed Merchants what the read does not give: the name of the engineer "
            "on site.") in body["summary"]


# ---------------------------------------------------------------- the message, and the save

@pytest.mark.parametrize("message, fault", [("Prepare the notices of planned work for the change.", "It names none."),
                                            ("Compare CHG-9001 with CHG-9010.", "It names CHG-9001, CHG-9010.")])
def test_pwn_a_message_without_one_change_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(PWN).find_change_id(message)
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was drafted or saved.")


def test_pwn_no_reply_is_written_when_the_saved_draft_is_not_the_one_written(client):
    """The chat agent once said a draft was saved when no save was called. Here the reply is written only from the save's
    answer, and only when the draft it holds is the one written."""
    s = step(PWN)
    work, tpls, body, saved, _ = pwn_run(client, "CHG-9010")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the service manager to check and send"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(work, tpls, changed)
    assert "are not the notices that were written" in str(stop.value)
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][0]["notice_text"] += " Extra."
    with pytest.raises(SystemExit) as stop:
        s.render_reply(work, tpls, changed)
    assert "are not the notices that were written" in str(stop.value)
    for answer in ({"applied": False, "detail": "refused"}, {}, None):
        with pytest.raises(SystemExit) as stop:
            s.render_reply(work, tpls, answer)
        assert "did not say that the notices of CHG-9010 were saved" in str(stop.value)


def test_pwn_the_operator_refuses_a_save_on_a_change_that_is_not_approved(client):
    """The workflow never reaches the save for CHG-9012. Were a body sent anyway, the system would refuse it."""
    body = step(PWN).save_body(read(client, "/change/planned-work/CHG-9001"), templates(client))
    answer = client.post("/change/planned-work/CHG-9012/notices", json=body, headers=H)
    assert answer.status_code == 409 and saved_sets(client, "CHG-9012")["items"] == []


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("change_id", ["CHG-9010", "CHG-9015"])
def test_pwn_the_code_steps_as_pasted_give_what_step_py_gives(client, change_id, as_json):
    s = step(PWN)
    message = MESSAGE % change_id
    files = {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(PWN)}
    assert sorted(files) == ["1", "2", "3", "4"]
    found = run(pasted(files["1"], message, {}, as_json))
    assert found == change_id
    work = read(client, "/change/planned-work/%s" % found)
    checked = run(pasted(files["2"], message, {"get_planned_work": work, "find_the_change": found}, as_json))
    assert checked == s.check_read(work, found)
    one, two, three = tpls = templates(client)
    reads = {"get_planned_work": work, "get_template_one": one, "get_template_two": two, "get_template_three": three}
    body = json.loads(run(pasted(files["3"], message, reads, as_json)))
    assert body == s.save_body(work, tpls)
    saved = client.post("/change/planned-work/%s/notices" % found, json=body, headers=H).json()
    reply = run(pasted(files["4"], message, {**reads, "save_planned_work_notices": saved}, as_json))
    assert reply == s.render_reply(work, tpls, saved)
    assert failures(reply, the_test(change_id)["checks"]) == []


def test_pwn_code_step_2_as_pasted_stops_on_a_change_that_is_not_approved(client):
    files = {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(PWN)}
    work = read(client, "/change/planned-work/CHG-9012")
    with pytest.raises(SystemExit) as stop:
        run(pasted(files["2"], MESSAGE % "CHG-9012", {"get_planned_work": work, "find_the_change": "CHG-9012"}, True))
    assert "CHG-9012 is not approved" in str(stop.value)

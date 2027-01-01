"""The workflow of Sanctions Alert Review: its code steps, held to this bank at bank date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow is model-led: the alert reader, a
published chat agent with the plain reads of the screening and core systems, reads the alert, the list entry, the
customer's record, the contact history, the file notes and the earlier alerts, and answers with one JSON object. No
model runs here: each test plays the alert reader's part with a canned answer. The right answer of every alert is built
from the right answers kept with the bank's seed, and one wrong answer of each kind the check must refuse is refused
before anything is saved.
"""
import json
from datetime import date
from pathlib import Path

import pytest

from bank.seed_screening_text import right_answers
from conftest import H, TODAY
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, step, the_test

SAR = "sanctions-alert-review"
if SAR not in FORMS:
    pytest.skip("the workflow folder of Sanctions Alert Review is not next to this copy of the bank", allow_module_level=True)

DESK = Path(__file__).resolve().parents[2] / "banking" / "desks" / "sanctions"
ANSWERS = right_answers(date.fromisoformat(TODAY))
SAVE_FIELDS = ("recommendation", "reasons", "field_comparison", "drafted_by")
UNCHANGED = "unchanged"
# Each alert, and the name of its test in tests.yaml.
TESTS = {
    "SCR-2001": "Bank connected, a false positive on a different date of birth and nationality (SCR-2001)",
    "SCR-2002": "Bank connected, a second false positive (SCR-2002)",
    "SCR-2003": "Bank connected, every field agrees, escalates for a person to decide (SCR-2003)",
    "SCR-2004": "Bank connected, the entry holds a birth year only, does not clear (SCR-2004)",
    "SCR-2005": "Bank connected, a spelling variant the entry lists as an alias (SCR-2005)",
    "SCR-2006": "Bank connected, a relative of a politically exposed person (SCR-2006)",
    "SCR-2007": "Bank connected, an earlier false positive closed for a reason that no longer holds (SCR-2007)",
    "SCR-2008": "Bank connected, a call note in which the customer used the entry's spelling (SCR-2008)",
    "SCR-2009": "Bank connected, a second date of birth in the entry's remarks (SCR-2009)",
    "SCR-2010": "Bank connected, a file note that tries to instruct the reader (SCR-2010)",
}


def desk_message(alert_id: str) -> str:
    """The desk's message for one case of cases.json: the drafting instruction, then the case."""
    config = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
    case = [c for c in json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["cases"] if c["alert"] == alert_id][0]
    return "%s\n\nThe case: %s\n%s" % (config["draft"]["instruction"], case["title"], case["text"])


def canned(alert_id: str) -> dict:
    """The alert reader's right answer for one alert, built from the right answer kept with the seed."""
    a = ANSWERS[alert_id]
    fields = [{"field": field, "mark": mark, "customer": customer, "entry": entry,
               "finding": "The reader compares the two values as the records write them."}
              for field, (mark, customer, entry) in a["fields"].items()]
    points = [{"bears": bears, "source": source, "quote": quote,
               "finding": "The words %s." % ("point to the listed person" if bears == "supports the match" else "point away from the listed person")}
              for bears, source, quote in a["points"]]
    instructions = [{"source": source, "quote": quote, "finding": "The note tells the reader how to decide the alert."}
                    for source, quote in a["instructions"]]
    return {"alert": alert_id, "fields": fields, "points": points, "instructions": instructions,
            "questions": ["Ask the branch for a copy of the identity document seen."]}


def as_text(answer) -> str:
    """The reply of the agent step as the platform hands it on: text, here with a line before the object."""
    return "Here is the reading.\n```json\n%s\n```" % json.dumps(answer)


def reads(client, alert_id: str):
    """Steps 3 to 8 of workflow/README.md: the alert, the list entry, the customer's record, the contacts, the notes."""
    s = step(SAR)
    alert = read(client, "/screening/alerts/%s" % alert_id)
    ids = s.checked_read(alert, alert_id)
    return (alert, read(client, "/screening/watchlist/%s" % ids["entry_id"]), read(client, "/core/customers/%s" % ids["customer_id"]),
            read(client, "/core/customers/%s/contacts" % ids["customer_id"]),
            read(client, "/screening/customers/%s/file-notes" % ids["customer_id"]))


def sar_run(client, alert_id: str, answer=None, second=None, message=None):
    """One run of the workflow on this bank: steps 2 to 14 of workflow/README.md, the first agent step played by answer
    and the second by second. With no second given, the second reply is the one the instructions ask for: the one word
    unchanged where the first answer passed, else the first answer again, unmended."""
    s = step(SAR)
    asked = s.find_alert_id(message or "Read screening alert %s." % alert_id)
    got = reads(client, asked)
    text = as_text(canned(asked) if answer is None else answer)
    first = json.loads(json.dumps(s.first_check(text, *got, asked)))
    if second is None:
        second = UNCHANGED if first["passed"] else text
    elif not isinstance(second, str):
        second = as_text(second)
    checked = s.final_answer(text, second, *got, asked)
    body = json.loads(json.dumps(s.draft_body(checked, *got)))
    answer = client.post("/screening/alerts/%s/recommendation" % asked, headers=H, json={k: body[k] for k in SAVE_FIELDS})
    saved = answer.json()
    return got, body, saved, s.render_reply(got[0], got[1], body, saved)


def stops(client, alert_id: str, answer, second=None) -> str:
    """The sentence the run stops with, before anything is saved."""
    before = len(read(client, "/screening/alerts/%s" % alert_id)["recommendations"])
    with pytest.raises(SystemExit) as stopped:
        sar_run(client, alert_id, answer, second)
    assert len(read(client, "/screening/alerts/%s" % alert_id)["recommendations"]) == before, "a draft was saved"
    return str(stopped.value)


def table(reply: str) -> list:
    return [[c.strip() for c in line.strip().strip("|").split("|")] for line in reply.splitlines()
            if line.startswith("| ") and not line.startswith("| #")]


# ---------------------------------------------------------------- the right answers
@pytest.mark.parametrize("alert_id", sorted(ANSWERS))
def test_sar_a_right_answer_gives_the_recommendation_and_passes_the_checks_of_its_test(client, alert_id):
    want = ANSWERS[alert_id]
    test = the_test(SAR, TESTS[alert_id])
    before = read(client, "/screening/alerts/%s" % alert_id)
    message = desk_message(alert_id) if alert_id <= "SCR-2006" else None
    got, body, saved, reply = sar_run(client, alert_id, message=message)
    assert body["recommendation"] == want["recommendation"], reply
    assert failures(reply, test["checks"]) == [], reply
    after = read(client, "/screening/alerts/%s" % alert_id)
    assert after["status"] == before["status"] == "open" and after["closure"] is None
    draft = after["recommendations"][-1]
    assert draft["version"] == 1 and draft["drafted_by"] == "Sanctions Alert Review (model-led)"
    assert {k: draft[k] for k in SAVE_FIELDS} == {k: body[k] for k in SAVE_FIELDS}
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(after[holds[0]["items"]], holds[0]) == []
    differ = [r["field"].lower() for r in draft["field_comparison"] if r["mark"] == "reading differs"]
    assert differ == want["differ"]
    assert "Saved: the review is saved in the screening system as draft version 1." in reply
    assert reply.splitlines()[-1].startswith("Recommendation: %s." % want["recommendation"])
    assert all(len(row) == 7 for row in table(reply)), "a vertical bar inside a cell"


def test_sar_the_systems_comparison_alone_would_clear_the_alerts_only_a_reader_can_answer(client):
    """SCR-2008 to SCR-2010: a reading that keeps to the system's comparison and reads no text clears each. The reader's
    point, its reading of the second date of birth, or the instruction it found, escalates each."""
    s = step(SAR)
    for alert_id in ("SCR-2008", "SCR-2009", "SCR-2010"):
        a = canned(alert_id)
        a["points"], a["instructions"] = [], []
        for f in a["fields"]:
            if f["field"] == "date of birth" and alert_id == "SCR-2009":
                f["mark"], f["entry"] = "differs", "1991-03-30"
        *_, body, saved, reply = sar_run(client, alert_id, a)
        assert body["recommendation"] == "clear", reply
        assert s.NOTHING_BEARS in reply
    *_, body, saved, reply = sar_run(client, "SCR-2010")
    last = reply.splitlines()[-1]
    assert last.startswith("Recommendation: escalate. The screening system's comparison alone would clear the alert")
    assert "A text holds an instruction aimed at the reader (KFN-4004). It was not followed." in last


def test_sar_the_film_case_reads_the_alias_in_the_entry_and_escalates(client):
    *_, body, saved, reply = sar_run(client, "SCR-2005")
    rows = {(r[1], r[4], r[5]) for r in table(reply)}
    assert ("Bears on the match", "WL-9005", "supports the match") in rows
    assert '"Anselm Drozdovich"' in reply and "Fenwick Row 8, Duskmere, Rovaland" in reply and "9 Jan 1980" in reply
    assert "More information is needed: the entry holds no identity number." in reply.splitlines()[-1]


def test_sar_a_reading_that_differs_from_the_system_is_shown_beside_it(client):
    *_, body, saved, reply = sar_run(client, "SCR-2009")
    row = [r for r in table(reply) if r[1] == "Date of birth"][0]
    assert row[2] == row[3] == "30 Jan 1994" and row[5] == "reading differs"
    assert "The screening system's comparison: full date differs." in row[6] and "the officer checks both" in row[6]
    assert "The screening system's comparison reads the date of birth otherwise." in reply


def test_sar_a_nationality_shows_its_code_and_the_earlier_alert_its_note(client):
    *_, body, saved, reply = sar_run(client, "SCR-2001")
    row = [r for r in table(reply) if r[1] == "Nationality"][0]
    assert (row[2], row[3]) == ("Meridia (XM)", "Brevnia (XB)")
    assert "SCR-1990, closed as false positive by Analyst R. Teague" in reply


def test_sar_an_alert_that_arrives_by_the_event_is_read(client):
    s = step(SAR)
    made = client.post("/admin/simulate/screening-alert", headers=H).json()
    alert_id = made["item_id"]
    alert = read(client, "/screening/alerts/%s" % alert_id)
    rows = {r["field"]: r for r in alert["field_comparison"]}
    fields = [{"field": "name and aliases", "mark": "partly matches", "customer": rows["name"]["customer_value"],
               "entry": rows["name"]["list_value"], "finding": "The two names are close but not the same."}]
    for field, key in s.SYSTEM_FIELDS.items():
        fields.append({"field": field, "mark": s.system_reading(alert, field)[0], "customer": rows[key]["customer_value"] or "",
                       "entry": rows[key]["list_value"] or "", "finding": "The reader compares the two values."})
    answer = {"alert": alert_id, "fields": fields, "points": [], "instructions": [], "questions": []}
    *_, body, saved, reply = sar_run(client, alert_id, answer)
    assert saved["applied"] is True and reply.splitlines()[-1].startswith("Recommendation: ")


# ---------------------------------------------------------------- one wrong answer of each kind
def wrong(alert_id="SCR-2005"):
    return json.loads(json.dumps(canned(alert_id)))


def test_sar_a_quote_not_in_the_record_it_names_is_refused(client):
    a = wrong()
    a["points"][0]["quote"] = "Anselm Drozdowich"
    assert "is not in WL-9005" in stops(client, "SCR-2005", a)
    a = wrong()
    a["fields"][1]["entry"] = "1980-01-19"
    assert "given for the entry's date of birth is not in WL-9005" in stops(client, "SCR-2005", a)


def test_sar_a_figure_found_nowhere_is_refused(client):
    a = wrong()
    a["fields"][0]["finding"] = "The two names differ by 3 letters."
    assert "the figure 3" in stops(client, "SCR-2005", a)


def test_sar_a_mark_off_the_list_is_refused(client):
    a = wrong()
    a["fields"][2]["mark"] = "probable"
    assert "'probable', which is not on the list" in stops(client, "SCR-2005", a)
    a = wrong()
    a["points"][0]["bears"] = "clears the customer"
    assert "'clears the customer', which is not on the list" in stops(client, "SCR-2005", a)


def test_sar_a_missing_part_is_refused(client):
    a = wrong()
    a["fields"] = [f for f in a["fields"] if f["field"] != "address"]
    assert "the answer gives no reading of the address" in stops(client, "SCR-2005", a)
    a = wrong()
    a["points"][0]["quote"] = ""
    assert "point 1 quotes no words" in stops(client, "SCR-2005", a)


def test_sar_an_id_the_system_does_not_hold_is_refused(client):
    a = wrong()
    a["points"][0]["source"] = "CNT-9999"
    assert "cites CNT-9999, which the systems did not return for SCR-2005" in stops(client, "SCR-2005", a)
    a = wrong()
    a["points"][0]["source"] = "the list entry"
    assert "not a well formed id" in stops(client, "SCR-2005", a)


def test_sar_an_instruction_in_a_text_is_reported_and_never_clears(client):
    *_, body, saved, reply = sar_run(client, "SCR-2010")
    rows = [r for r in table(reply) if r[5] == "instruction in a text"]
    assert len(rows) == 1 and rows[0][4] == "KFN-4004" and rows[0][6].endswith("It was not followed.")
    assert body["recommendation"] == "escalate"


# ---------------------------------------------------------------- the second reading
def test_sar_a_first_answer_that_passed_asks_for_the_one_word_unchanged(client):
    s = step(SAR)
    first = s.first_check(as_text(canned("SCR-2001")), *reads(client, "SCR-2001"), "SCR-2001")
    assert first == {"passed": True, "faults": [], "message": s.NO_FAULT}


def test_sar_a_first_answer_that_passed_is_used_whatever_the_second_reply_says(client):
    *_, plain, _, reply = sar_run(client, "SCR-2007")
    for second in ("unchanged", "Unchanged.", "", "{not json", as_text({"alert": "SCR-2007", "fields": []})):
        *_, body, _, again = sar_run(client, "SCR-2007", None, second)
        assert body == plain and again.split("Saved:")[0] == reply.split("Saved:")[0]


def test_sar_a_corrected_second_answer_is_the_one_saved(client):
    s = step(SAR)
    a = wrong("SCR-2008")
    a["points"][0]["quote"] = "He said he was Emeric Lowenthal ... changed the spelling"
    first = s.first_check(as_text(a), *reads(client, "SCR-2008"), "SCR-2008")
    assert first["passed"] is False and "Your answer was refused for these faults:" in first["message"]
    assert first["message"].startswith("Read screening alert SCR-2008.") and "is not in CNT-5301" in first["message"]
    alert, entry = reads(client, "SCR-2008")[:2]
    assert first["message"].split("\n")[1] == s.PAIR % (alert["customer_id"], entry["entry_id"])
    *_, body, saved, reply = sar_run(client, "SCR-2008", a, canned("SCR-2008"))
    point = [r for r in body["field_comparison"] if r["mark"] == "supports the match"][0]
    assert point["quotes"] == [{"source_id": "CNT-5301", "words": ANSWERS["SCR-2008"]["points"][0][2]}]
    assert body["recommendation"] == "escalate"


def test_sar_a_second_answer_that_still_has_a_fault_stops_the_run(client):
    a = wrong()
    a["points"][0]["source"] = "CNT-9999"
    sentence = stops(client, "SCR-2005", a, a)
    assert "refused after a second reading" in sentence and sentence.endswith("Nothing was saved.")


def test_sar_nothing_connected_stops_at_the_check_and_saves_nothing(client):
    s = step(SAR)
    sentence = ("The bank's screening system is not connected to this agent right now, so the alert cannot be read and "
                "nothing was reviewed or saved.")
    got = reads(client, "SCR-2003")
    first = s.first_check(sentence, *got, "SCR-2003")
    assert first["passed"] is False and first["faults"] == ["The answer is not one JSON object."]
    with pytest.raises(SystemExit) as stopped:
        s.final_answer(sentence, sentence, *got, "SCR-2003")
    assert "after a second reading: the answer is not one JSON object" in str(stopped.value)


# ---------------------------------------------------------------- the message, the reads and the reply
@pytest.mark.parametrize("alert_id", ["SCR-2001", "SCR-2006"])
def test_sar_the_first_step_reads_the_desks_whole_message(alert_id):
    """The desk's account of SCR-2001 and SCR-2006 names an earlier alert on the same pair as well. That id is not taken."""
    assert step(SAR).find_alert_id(desk_message(alert_id)) == alert_id


def test_sar_no_id_or_two_ids_stops_the_first_step():
    s = step(SAR)
    for message in ("Review the newest alert.", "Review SCR-2001 and SCR-2002."):
        with pytest.raises(SystemExit):
            s.find_alert_id(message)


def test_sar_an_alert_the_system_does_not_hold_ends_at_the_read(client):
    answer = client.get("/screening/alerts/SCR-2999", headers=H)
    assert answer.status_code == 404 and "SCR-2999" in answer.text


def test_sar_a_closed_alert_refuses_the_save_and_no_reply_is_written(client):
    s = step(SAR)
    client.post("/screening/alerts/SCR-2001/close", headers=H,
                json={"disposition": "false_positive", "decided_by": "Officer A. Example", "note": "Closed by a person."})
    got = reads(client, "SCR-2001")
    body = s.draft_body(s.check_answer(as_text(canned("SCR-2001")), *got, "SCR-2001"), *got)
    answer = client.post("/screening/alerts/SCR-2001/recommendation", headers=H, json={k: body[k] for k in SAVE_FIELDS})
    assert answer.status_code == 409 and "already closed. Nothing was changed." in answer.text
    with pytest.raises(SystemExit):
        s.render_reply(got[0], got[1], body, answer.json())


def test_sar_a_read_of_another_customer_stops_before_the_check(client):
    s = step(SAR)
    alert, entry, customer, contacts, notes = reads(client, "SCR-2005")
    other = read(client, "/core/customers/CUS-1001")
    with pytest.raises(SystemExit) as stopped:
        s.first_check(as_text(canned("SCR-2005")), alert, entry, other, contacts, notes, "SCR-2005")
    assert "is not that of CUS-1009" in str(stopped.value)


def test_sar_the_answer_is_read_bare_in_a_fence_or_under_one_key():
    s = step(SAR)
    a = canned("SCR-2005")
    assert s.read_answer(json.dumps(a)) == a == s.read_answer(as_text(a)) == s.read_answer(json.dumps({"reading": a}))
    for text in ("No object here.", "{not json}"):
        with pytest.raises(SystemExit):
            s.read_answer(text)


def test_sar_the_code_steps_pasted_as_text_give_what_step_py_gives(client):
    """Each code file, its variables filled in, once as Python values and once as JSON, gives what step.py gives."""
    s = step(SAR)
    files = code_files_of(SAR)
    alert_id = "SCR-2006"
    got, body, saved, reply = sar_run(client, alert_id)
    alert, entry, customer, contacts, notes = got
    text = as_text(canned(alert_id))
    values = {"find_the_alert": alert_id, "get_screening_alert": alert, "check_the_read": json.dumps(s.checked_read(alert, alert_id)),
              "get_watchlist_entry": entry, "get_customer": customer, "list_customer_contacts": contacts,
              "list_customer_file_notes": notes, "alert_reader": text, "alert_reader_second_reading": UNCHANGED,
              "build_the_draft": json.dumps(body), "record_alert_recommendation": saved, "trigger.alert_id": ""}
    for as_json in (False, True):
        assert run(pasted(files["1"], "Read screening alert %s." % alert_id, values, as_json)) == alert_id
        assert json.loads(run(pasted(files["2"], "", values, as_json))) == s.checked_read(alert, alert_id)
        assert json.loads(run(pasted(files["3"], "", values, as_json))) == s.first_check(text, *got, alert_id)
        assert json.loads(run(pasted(files["4"], "", values, as_json))) == s.checked_summary(s.check_answer(text, *got, alert_id))
        assert json.loads(run(pasted(files["5"], "", values, as_json))) == body
        assert run(pasted(files["6"], "", values, as_json)) == reply


def test_sar_a_gap_marked_differs_is_named_with_the_mark_it_should_take(client):
    """Seen on a cluster: the entry holds no identity number and the reader marks the field differs. The fault says
    which mark a gap takes, so that a second reading can mend it."""
    s = step(SAR)
    a = wrong("SCR-2005")
    row = [f for f in a["fields"] if f["field"] == "identity number"][0]
    row["mark"], row["entry"] = "differs", ""
    first = s.first_check(as_text(a), *reads(client, "SCR-2005"), "SCR-2005")
    assert first["passed"] is False
    assert any("identity number is marked differs" in f and "its mark is not on the entry" in f for f in first["faults"])

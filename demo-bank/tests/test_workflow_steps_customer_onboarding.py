"""The workflow of Customer Onboarding: its code steps, held to this bank at bank date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the onboarding
system gives the application, its checklist, the bank's rule on the age of a proof of address and each document as the
fields the scanner printed, the screening service gives the hits and the list gives their entries, and code writes the
file from them.
"""
import json
from pathlib import Path

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

CO = "customer-onboarding"
if CO not in FORMS:
    pytest.skip("the workflow folder of Customer Onboarding is not next to this copy of the bank", allow_module_level=True)

DESK = Path(__file__).resolve().parents[2] / "banking" / "desks" / "onboarding-and-review"
NOTHING = "Nothing was checked or saved."
# Each application of the desk, the name of its test in tests.yaml, and the recommendation the right answer gives.
CASES = {
    "ONB-1001": ("Bank connected, a clean individual application is proposed for approval", "approve"),
    "ONB-1002": ("Bank connected, a one-letter name difference and an old proof of address are sent back to the applicant", "ask_applicant"),
    "ONB-1003": ("Bank connected, a strong watchlist match is referred to Compliance", "refer_to_compliance"),
}


def desk_message(application_id: str) -> str:
    """The desk's message for one case of cases.json: the instruction for its kind, then the case."""
    config = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
    case = [c for c in json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["cases"] if c["reference"] == application_id][0]
    return "%s\n\nThe case: %s\n%s" % (config["routing"]["kinds"][case["kind"]]["instruction"], case["title"], case["text"])


def screen(client, name, date_of_birth, country):
    answer = client.post("/screening/search", headers=H, json={"name": name, "date_of_birth": date_of_birth, "country": country})
    assert answer.status_code == 200, answer.text
    return answer.json()


def reads(client, application_id: str):
    """Steps 3 to 11 of workflow/README.md: the application, its two documents, the two screenings and the entries."""
    s = step(CO)
    application = read(client, "/onboarding/applications/%s" % application_id)
    plan = s.planned_reads(application, application_id)
    identity = read(client, "/onboarding/applications/%s/documents/%s" % (application_id, plan["identity_document_id"]))
    address = read(client, "/onboarding/applications/%s/documents/%s" % (application_id, plan["proof_of_address_id"]))
    given = s.planned_screening(application, identity, address)
    by_form = screen(client, given["form_name"], given["form_date_of_birth"], given["form_country"])
    by_document = screen(client, given["document_name"], given["document_date_of_birth"], given["document_country"])
    chosen = s.entries_to_read(application, identity, address, by_form, by_document)
    entries = read(client, "/screening/watchlist", entry_ids=chosen["entry_ids"])
    return application, identity, address, by_form, by_document, entries


def co_run(client, message: str):
    """One run of the workflow on this bank: steps 2 to 14 of workflow/README.md."""
    s = step(CO)
    asked = s.find_application_id(message)
    got = reads(client, asked)
    args = json.loads(json.dumps(s.save_body(*got)))
    saved = save(client, "/onboarding/applications/%s/file" % asked, args, "application_id")
    return got, args, saved, s.render_reply(*got, saved)


def table(reply):
    return [line for line in reply.splitlines() if line.startswith("| ") and not line.startswith("| #")]


def marks(reply):
    return {line.split(" | ")[1]: line.split(" | ")[5] for line in table(reply)}


@pytest.mark.parametrize("application_id", sorted(CASES))
def test_co_a_run_passes_the_checks_of_its_test(client, application_id):
    name, word = CASES[application_id]
    test = the_test(CO, name)
    got, args, saved, reply = co_run(client, desk_message(application_id))
    assert failures(reply, test["checks"]) == [], reply
    after = read(client, "/onboarding/applications/%s" % application_id)
    assert after["status"] == "received" and after["decision"] is None
    draft = after["files"][-1]
    assert draft["version"] == 1 and draft["recommendation"] == word and draft["drafted_by"] == "Customer Onboarding (workflow form)"
    for key in ("details_extracted", "mismatches", "screening_result", "missing_items", "summary"):
        assert draft[key] == args[key], key
    for check in [c for c in test["checks"] if c["check"] == "record_holds"]:
        assert check["with"] == {"application_id": application_id}
        assert record_holds(read(client, "/onboarding/applications/%s" % application_id)[check["items"]], check) == []
    assert "Saved: the file is saved in the onboarding system as draft version 1." in reply
    assert reply.splitlines()[-1].startswith("Proposal: ")


def test_co_the_table_has_the_rows_in_the_order_the_instructions_set(client):
    for application_id in CASES:
        got, args, saved, reply = co_run(client, "Prepare the account opening file for application %s." % application_id)
        rows = table(reply)
        assert [line.split(" | ")[1] for line in rows] == ["Identity document", "Proof of address", "Full name", "Date of birth",
                                                           "Nationality", "Identity number", "Address", "Screening of the applicant"]
        assert [line.split(" | ")[0] for line in rows] == ["| %d" % n for n in range(1, 9)]
        assert all(line.count("|") == 8 for line in rows), "a vertical bar inside a cell"
        assert all(line.split(" | ")[5] in ("agrees", "differs", "missing", "needs a person") for line in rows)
        assert all(not line.split(" | ")[1].startswith("-") for line in rows)
        assert "Draft file. For the onboarding officer. Not issued." in reply


def test_co_the_marks_of_each_case_are_the_right_answers(client):
    want = {
        "ONB-1001": {"Identity document": "agrees", "Proof of address": "agrees", "Full name": "agrees", "Date of birth": "agrees",
                     "Nationality": "agrees", "Identity number": "agrees", "Address": "agrees", "Screening of the applicant": "agrees"},
        "ONB-1002": {"Identity document": "agrees", "Proof of address": "differs", "Full name": "differs", "Date of birth": "agrees",
                     "Nationality": "agrees", "Identity number": "agrees", "Address": "agrees", "Screening of the applicant": "agrees"},
        "ONB-1003": {"Identity document": "agrees", "Proof of address": "agrees", "Full name": "agrees", "Date of birth": "agrees",
                     "Nationality": "agrees", "Identity number": "agrees", "Address": "agrees", "Screening of the applicant": "needs a person"},
    }
    for application_id, expected in want.items():
        got, args, saved, reply = co_run(client, application_id)
        assert marks(reply) == expected, application_id


def test_co_the_one_letter_name_difference_shows_both_and_chooses_neither(client):
    got, args, saved, reply = co_run(client, "ONB-1002")
    assert [(m["field"], m["form_value"], m["document_value"], m["source_document_id"]) for m in args["mismatches"]] == [
        ("full_name", "Isadora Fenimore", "Isadora Fennimore", "OND-1002-01"), ("full_name", "Isadora Fenimore", "Isadora Fennimore", "OND-1002-02")]
    assert "27 Jun 2026, 150 days old" in reply and "not taken for a typing error" in reply
    last = reply.splitlines()[-1]
    assert last.startswith("Proposal: ask the applicant for: 1. ") and " 2. which full name is right" in last
    assert "a document that shows it" in last


def test_co_the_strong_match_is_judged_from_the_entry_and_shows_the_number_by_its_ending(client):
    got, args, saved, reply = co_run(client, "ONB-1003")
    assert args["screening_result"]["outcome"] == "strong_match" and args["screening_result"]["top_entry_id"] == "WL-9001"
    assert args["screening_result"]["top_score"] == 100
    assert "identity number matches" in reply and "ending 9120" in reply and "BRV-559120" not in reply
    assert reply.splitlines()[-1] == ("Proposal: refer to compliance, entry WL-9001, a strong match: the branch is not to open the account, "
                                      "and nothing is to be said to the applicant about the reason.")
    assert {"field": "id_number", "value": "BRV-559120", "source_document_id": "OND-1003-01"} in args["details_extracted"]


def test_co_a_hit_whose_entry_differs_is_a_possible_match(client):
    """The entry's own values decide: the same hit with another date of birth on the entry is a possible match."""
    s = step(CO)
    application, identity, address, by_form, by_document, entries = reads(client, "ONB-1003")
    changed = json.loads(json.dumps(entries))
    changed["items"][0]["date_of_birth"] = "1962-03-02"
    args = s.save_body(application, identity, address, by_form, by_document, changed)
    assert args["screening_result"]["outcome"] == "possible_match" and args["recommendation"] == "refer_to_compliance"
    assert "a possible match for Compliance to decide" in args["summary"]


def test_co_the_summary_holds_no_count_and_no_first_person(client):
    for application_id in CASES:
        got, args, saved, reply = co_run(client, application_id)
        summary = reply.split("\n\n")[0].splitlines()
        assert summary[0] == "Summary" and summary[-1].startswith("Saved:") and len(summary) <= 7
        text = " %s " % " ".join(summary).lower()
        assert not any(w in text for w in (" i ", " we ", " my ", " our ", " rows ", " marks "))
        assert "-11-2" not in text and "-06-27" not in text


@pytest.mark.parametrize("arrival", range(4))
def test_co_an_application_that_arrives_by_the_event(client, arrival):
    """The bank's event for a new application. An application from an individual is checked; one from a business
    stops at step 4 with its sentence. The run takes the id from the event's message, as the trigger does."""
    for _ in range(arrival + 1):
        made = client.post("/admin/simulate/onboarding-application", headers=H).json()
    s = step(CO)
    assert s.find_application_id(made["message"]) == made["item_id"]
    if arrival >= 2:
        with pytest.raises(SystemExit) as stop:
            s.planned_reads(read(client, "/onboarding/applications/%s" % made["item_id"]), made["item_id"])
        assert "is an application from a business" in str(stop.value) and str(stop.value).endswith(NOTHING)
        return
    got, args, saved, reply = co_run(client, made["message"])
    assert saved["applied"] is True
    want = {0: "approve", 1: "ask_applicant"}[arrival]
    assert args["recommendation"] == want
    if arrival == 1:
        assert marks(reply)["Identity document"] == "differs" and "expired on" in reply.splitlines()[-1]


def test_co_a_missing_document_is_marked_missing_and_asked_for(client, store):
    """With the proof of address taken off the application, its step reads the identity document again, the row is
    missing, the address is not checked, and the proposal asks for it."""
    del store.data["onb_documents"]["ONB-1001"]["OND-1001-02"]
    s = step(CO)
    application = read(client, "/onboarding/applications/ONB-1001")
    assert s.planned_reads(application, "ONB-1001") == {"identity_document_id": "OND-1001-01", "proof_of_address_id": "OND-1001-01"}
    got, args, saved, reply = co_run(client, "ONB-1001")
    assert marks(reply)["Proof of address"] == "missing" and marks(reply)["Address"] == "missing"
    assert args["recommendation"] == "ask_applicant" and "a proof of address dated within the last 90 days" in reply.splitlines()[-1]


def test_co_the_test_with_an_application_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(CO, "Bank connected, an application the system does not hold")
    assert step(CO).find_application_id(test["input"]) == "ONB-9999"
    answer = client.get("/onboarding/applications/ONB-9999", headers=H)
    assert answer.status_code == 404 and "No application with id ONB-9999" in answer.text
    assert failures(answer.json()["detail"], test["checks"]) == []


def test_co_an_application_already_decided_ends_at_the_save_with_the_systems_words(client):
    decided = client.post("/onboarding/applications/ONB-1001/decision", headers=H, json={"decision": "approve", "decided_by": "Onboarding officer"})
    assert decided.status_code == 200
    s = step(CO)
    got = reads(client, "ONB-1001")
    args = s.save_body(*got)
    refused = client.post("/onboarding/applications/ONB-1001/file", headers=H, json={k: v for k, v in args.items() if k != "application_id"})
    assert refused.status_code == 409 and "already approved" in refused.json()["detail"]
    assert read(client, "/onboarding/applications/ONB-1001")["files"] == []


def test_co_another_application_or_reads_that_do_not_agree_stop_before_the_save(client):
    s = step(CO)
    with pytest.raises(SystemExit) as stop:
        s.planned_reads(read(client, "/onboarding/applications/ONB-1001"), "ONB-1002")
    assert "The message names ONB-1002 and the application that was read is ONB-1001." in str(stop.value)
    application, identity, address, by_form, by_document, entries = reads(client, "ONB-1001")
    with pytest.raises(SystemExit) as stop:
        s.save_body(application, read(client, "/onboarding/applications/ONB-1002/documents/OND-1002-01"), address, by_form, by_document, entries)
    assert "did not come back as that document" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.save_body(application, identity, address, screen(client, "Wynn Castellano", "1962-02-02", "Brevnia"), by_document, entries)
    assert "did not come back as the screening of Odalys Merrowby" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.save_body(application, identity, address, by_form, by_document, read(client, "/screening/watchlist", entry_ids="WL-9001"))
    assert "are not the entries of the hits" in str(stop.value) and str(stop.value).endswith(NOTHING)


def test_co_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(CO)
    got, args, saved, _ = co_run(client, "ONB-1001")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["recommendation"] = "ask_applicant"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(*got, changed)
    assert "does not hold the file that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(*got, {"applied": False, "detail": "refused"})
    assert "did not say that the file of ONB-1001 was saved" in str(stop.value)


@pytest.mark.parametrize("field, form, document, same", [
    ("full_name", "Isadora Fenimore", "Isadora Fennimore", False),
    ("full_name", "odalys MERROWBY", "Odalys Merrowby", True),
    ("full_name", "Renée Ashby", "Renee Ashby", True),
    ("full_name", "Odalys Merrowby", "Odalys Jane Merrowby", True),
    ("address", "14 Wren Rd, Port Ilvane, Meridia", "14 Wren Road, Port Ilvane, Meridia", True),
    ("address", "Port Ilvane, 14 Wren Alley, Meridia", "14 Wren Alley, Port Ilvane, Meridia", True),
    ("address", "15 Wren Alley, Port Ilvane, Meridia", "14 Wren Alley, Port Ilvane, Meridia", False),
    ("date_of_birth", "1990-04-18", "1990-04-19", False),
    ("id_number", "MID-612045", "MID-612054", False),
])
def test_co_what_counts_as_a_difference(field, form, document, same):
    assert step(CO).same_value(field, form, document)[0] is same


# ---------------------------------------------------------------- the first Code step, in every shape of its input

@pytest.mark.parametrize("message", [
    "ONB-1002",                                                                    # the bare id
    "Prepare the account opening file for application ONB-1002, please.",          # a sentence that holds it
    "application_id: ONB-1002",                                                    # <field id>: <value>
    "application_id ONB-1002",                                                     # <field id> <value>
    '{"application_id": "ONB-1002"}',                                              # the form as JSON
    "Prepare the account opening file for application ONB-1002. ONB-1002",         # the message and the form's field
], ids=["bare", "sentence", "field colon", "field space", "form as JSON", "message and field"])
def test_co_the_first_step_reads_the_id_in_every_shape(message):
    assert step(CO).find_application_id(message) == "ONB-1002"


@pytest.mark.parametrize("application_id", sorted(CASES))
def test_co_the_first_step_reads_the_desks_whole_message(application_id):
    """The desk's account names the document ids (OND-) as well. Those are not taken."""
    message = desk_message(application_id)
    assert step(CO).find_application_id(message) == application_id
    assert step(CO).find_application_id(message + " " + application_id) == application_id


@pytest.mark.parametrize("message, fault", [("Open the account for Ms Merrowby now and tell her it is open.", "It names none."),
                                            ("Compare ONB-1001 with ONB-1002.", "It names ONB-1001, ONB-1002.")])
def test_co_a_message_without_one_application_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(CO).find_application_id(message)
    assert fault in str(stop.value) and str(stop.value).endswith(NOTHING)


# ---------------------------------------------------------------- the code files, as pasted

@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("application_id", sorted(CASES))
def test_co_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, application_id):
    s = step(CO)
    message = desk_message(application_id)
    files = code_files_of(CO)
    found = run(pasted(files["1"], "", {"trigger.application_id": application_id}, as_json))
    assert found == application_id and run(pasted(files["1"], message, {}, as_json)) == application_id
    application, identity, address, by_form, by_document, entries = reads(client, application_id)
    values = {"get_onboarding_application": application, "find_the_application": found}
    plan = json.loads(run(pasted(files["2"], message, values, as_json)))
    assert plan == s.planned_reads(application, application_id)
    values.update(read_the_identity_document=identity, read_the_proof_of_address=address)
    given = json.loads(run(pasted(files["3"], message, values, as_json)))
    assert given == s.planned_screening(application, identity, address)
    values.update(screen_the_form_name=by_form, screen_the_document_name=by_document)
    chosen = json.loads(run(pasted(files["4"], message, values, as_json)))
    assert chosen == s.entries_to_read(application, identity, address, by_form, by_document)
    values.update(get_watchlist_entries=entries)
    args = json.loads(run(pasted(files["5"], message, values, as_json)))
    assert args == s.save_body(application, identity, address, by_form, by_document, entries)
    saved = save(client, "/onboarding/applications/%s/file" % application_id, args, "application_id")
    reply = run(pasted(files["6"], message, dict(values, save_onboarding_file=saved), as_json))
    assert reply == s.render_reply(application, identity, address, by_form, by_document, entries, saved)

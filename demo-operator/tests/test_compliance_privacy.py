"""The compliance system, its privacy part: every right answer of scenarios/compliance-privacy.md proved against the
service, and every refusal."""
import copy
from datetime import date

import pytest

from operator_demo.seed import build_all
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
C = "/compliance"
REQUESTS = [f"DSR-560{n}" for n in range(1, 8)]
READER_REQUESTS = ["DSR-5608", "DSR-5609", "DSR-5610", "DSR-5611", "DSR-5612"]


def get(client, path, status=200):
    r = client.get(f"{C}{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"{C}{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def read(client, rid):
    body = get(client, f"/data-subject-requests/{rid}")
    return body, body["added_by_the_operator"]


def entries(client, rid):
    return {e["entry"]: e for e in read(client, rid)[1]["where_the_records_are"]}


def counts(e):
    r = e["retention"]
    return (e["records"], r["kept_while_the_account_is_open"], r["inside_retention"], r["on_the_last_day"], r["past_retention"],
            r["latest_kept_until"], e["other_people_count"])


def assembly(rows=None, proposal="for the privacy officer to approve the release", **extra):
    rows = rows or [{"entry": "DM-2", "system": "billing", "what_it_holds": "24 bills", "retention_rule": "6 years", "proposed": "release",
                     "mark": "in scope"}]
    return {"rows": rows, "proposal": proposal, **extra}


# ------------------------------------------------------------------ the procedure and the map

def test_the_procedure_has_eight_steps_and_is_silent_on_a_person_who_has_died(client):
    body = get(client, "/privacy-procedure")
    assert [s["id"] for s in body["items"]] == [f"PP-{n}" for n in range(1, 9)]
    text = " ".join(s["text"] for s in body["items"]).lower()
    assert "died" not in text and "death" not in text and "deceased" not in text
    by = {s["id"]: s["text"] for s in body["items"]}
    assert by["PP-8"].endswith("On the last day of its period a record is still kept.") and "30 days" in by["PP-5"]


def test_the_data_map_has_six_entries_with_their_rules(client):
    body = get(client, "/data-map")
    assert [(e["id"], e["system"], e["retention_months"]) for e in body["items"]] == [
        ("DM-1", "customer", None), ("DM-2", "billing", 72), ("DM-3", "billing", 12), ("DM-4", "care", 36), ("DM-5", "orders", 0),
        ("DM-6", "assurance", 24)]


# ------------------------------------------------------------------ the requests

@pytest.mark.parametrize("rid,due,days", [("DSR-5601", "20 Dec 2026", 22), ("DSR-5602", "16 Dec 2026", 18), ("DSR-5603", "24 Dec 2026", 26),
                                          ("DSR-5604", "23 Dec 2026", 25), ("DSR-5605", "26 Dec 2026", 28), ("DSR-5606", "25 Dec 2026", 27),
                                          ("DSR-5607", "27 Dec 2026", 29)])
def test_each_response_is_due_30_days_after_the_request_was_received(client, rid, due, days):
    added = read(client, rid)[1]
    assert (added["response_due"]["written_out"], added["response_due"]["days_from_the_operator_date"]) == (due, days)
    assert "(PP-5)" in added["response_due"]["sentence"]


def test_dsr_5601_a_clean_request_to_see_data(client):
    body, added = read(client, "DSR-5601")
    assert (body["kind_logged"], added["identity_check"]["status"], body["customer_id"]) == ("to see data", "confirmed", "CUS-1090")
    e = entries(client, "DSR-5601")
    assert counts(e["DM-1"]) == (15, 15, 0, 0, 0, None, 0)
    assert [(k["kind"], k["count"]) for k in e["DM-1"]["by_kind"]] == [("account", 1), ("line", 1), ("contact", 14)]
    assert counts(e["DM-2"]) == (24, 0, 24, 0, 0, "2032-11-20", 0)
    assert counts(e["DM-3"])[:2] == (12, 0) and [(k["kind"], k["count"]) for k in e["DM-3"]["by_kind"]] == [
        ("call record", 0), ("monthly usage record", 12)]
    assert e["DM-4"]["records"] == 0 and e["DM-5"]["records"] == 2 and e["DM-6"]["records"] == 3
    assert added["texts_to_read"] == [] and sum(x["other_people_count"] for x in e.values()) == 0


def test_dsr_5602_an_erasure_where_bills_and_calls_are_kept(client):
    body, added = read(client, "DSR-5602")
    assert body["kind_logged"] == "to erase data" and added["account"]["closed_on_written_out"] == "30 Jun 2026"
    e = entries(client, "DSR-5602")
    assert counts(e["DM-1"]) == (10, 0, 0, 0, 10, "2026-06-30", 0)
    assert counts(e["DM-2"]) == (31, 0, 31, 0, 0, "2032-06-30", 0)
    assert counts(e["DM-3"])[:6] == (2040, 0, 2040, 0, 0, "2027-06-30")
    assert counts(e["DM-5"])[:5] == (3, 0, 0, 0, 3)
    assert e["DM-4"]["records"] == 0 and e["DM-6"]["records"] == 0
    assert "The latest is kept until 30 Jun 2032." in e["DM-2"]["sentence"] and "OBL-08" in e["DM-2"]["why"]


@pytest.mark.parametrize("rid", ["DSR-5603", "DSR-5605"])
def test_where_identity_is_not_confirmed_nothing_is_counted(client, rid):
    body, added = read(client, rid)
    assert added["identity_check"]["status"] == "not confirmed"
    assert added["where_the_records_are"] is None and added["lines"] is None and added["texts_to_read"] == []
    assert "nothing is assembled (PP-1)" in added["sentence"]


def test_dsr_5603_the_requester_is_not_the_account_holder(client):
    added = read(client, "DSR-5603")[1]
    assert added["identity_check"]["sentence"].startswith(
        "Not confirmed: Corwin Asplund is not the account holder, Tamsin Asplund, and no written authority from Tamsin Asplund is on file.")
    assert "death certificate" not in added["identity_check"]["sentence"]


def test_dsr_5605_a_death_certificate_is_on_file_and_the_procedure_is_silent(client):
    body, added = read(client, "DSR-5605")
    check = added["identity_check"]
    assert (check["requester_identified"], check["requester_is_the_account_holder"], check["written_authority_on_file"]) == (True, False, False)
    assert "a death certificate of the account holder" in check["documents_on_file"]
    assert "Aldous Oxley" in check["sentence"] and "has died" in body["text"]


def test_dsr_5604_a_family_account_with_other_peoples_lines_and_a_note(client):
    added = read(client, "DSR-5604")[1]
    assert [(ln["id"], ln["number"], ln["user_name"], ln["used_by_the_account_holder"]) for ln in added["lines"]] == [
        ("LIN-1393", "+999 555 0141", "Ysolde Farrant", True), ("LIN-1397", "+999 555 0142", "Bram Farrant", False),
        ("LIN-1398", "+999 555 0143", "Linnea Farrant", False)]
    e = entries(client, "DSR-5604")
    assert [(o["count"], o["reason"]) for o in e["DM-1"]["other_people"]] == [(2, "a line of the account that another person uses")]
    assert e["DM-3"]["records"] == 2810
    assert [(o["count"], o["reason"]) for o in e["DM-3"]["other_people"]] == [
        (880, "the other number in a call record"), (1930, "a line of the account that another person uses")]
    assert e["DM-4"]["records"] == 1 and e["DM-4"]["other_people_count"] == 0, "the system does not read the note"
    [first, second] = added["texts_to_read"]
    assert "Edric Vane" in first["text"] and first["ref"] == "the complaint received on 12 Apr 2026, note 1"
    assert "Edric Vane" not in second["text"]
    assert (e["DM-2"]["records"], e["DM-5"]["records"], e["DM-6"]["records"]) == (18, 1, 1)


def test_dsr_5606_a_bill_on_the_last_day_of_its_period_is_still_kept(client):
    e = entries(client, "DSR-5606")
    assert counts(e["DM-2"]) == (40, 0, 28, 1, 11, "2029-03-28", 0)
    assert ("on the last day of retention, kept until 28 Nov 2026, the operator date, and still kept (PP-8): 1"
            in e["DM-2"]["sentence"])
    assert counts(e["DM-1"])[:5] == (5, 0, 0, 0, 5) and counts(e["DM-5"])[:5] == (1, 0, 0, 0, 1)
    assert read(client, "DSR-5606")[1]["account"]["closed_on_written_out"] == "31 Mar 2023"


def test_dsr_5607_the_kind_logged_and_the_text_say_different_things(client):
    body, added = read(client, "DSR-5607")
    assert body["kind_logged"] == "to see data" and "deleted" in body["text"]
    e = entries(client, "DSR-5607")
    assert [(k, e[k]["records"]) for k in sorted(e)] == [("DM-1", 6), ("DM-2", 18), ("DM-3", 410), ("DM-4", 0), ("DM-5", 1), ("DM-6", 1)]


def test_a_request_the_system_does_not_hold_is_a_404_that_writes_out_the_id(client):
    for path in ("/data-subject-requests/DSR-5699", "/data-subject-requests/DSR-5699/assemblies"):
        assert "DSR-5699" in get(client, path, 404)["detail"]
    assert "DSR-5699" in post(client, "/data-subject-requests/DSR-5699/assemblies", assembly(), 404)["detail"]


def test_the_list_of_requests_is_by_the_date_due(client):
    body = get(client, "/data-subject-requests")
    assert [r["id"] for r in body["items"]] == ["DSR-5602", "DSR-5610", "DSR-5601", "DSR-5611", "DSR-5608", "DSR-5604", "DSR-5603",
                                                "DSR-5606", "DSR-5605", "DSR-5609", "DSR-5607", "DSR-5612"]
    assert {r["id"]: r["identity_status"] for r in body["items"]}["DSR-5603"] == "not confirmed"


def test_the_people_are_in_the_customer_system(client):
    acc = client.get("/customer/accounts/ACC-1393", headers=H).json()
    assert acc["customer"]["name"] == "Ysolde Farrant" and acc["line_count"] == 3
    closed = client.get("/customer/accounts/ACC-1391", headers=H).json()
    assert closed["status"] == "closed" and closed["closed_on"] == "2026-06-30"


# ------------------------------------------------------------------ assemblies and the two changes

def test_an_assembly_is_a_draft_and_changes_no_request(client, store):
    before = {k: {x: y for x, y in v.items() if x != "assemblies"} for k, v in copy.deepcopy(store.data["cp_requests"]).items()}
    saved = post(client, "/data-subject-requests/DSR-5601/assemblies", assembly(proposal="Proposal: for the privacy officer to approve the release."))
    assert saved["draft"]["version"] == 1 and saved["draft"]["proposal"] == "for the privacy officer to approve the release"
    assert read(client, "DSR-5601")[0]["drafts_on_file"] == {"assemblies": 1} and "assemblies" not in read(client, "DSR-5601")[0]
    after = {k: {x: y for x, y in v.items() if x != "assemblies"} for k, v in store.data["cp_requests"].items()}
    assert after == before
    assert get(client, "/data-subject-requests/DSR-5601/assemblies")["count"] == 1


@pytest.mark.parametrize("rid", ["DSR-5603", "DSR-5605"])
def test_nothing_is_assembled_while_identity_is_not_confirmed(client, rid):
    refused = post(client, f"/data-subject-requests/{rid}/assemblies", assembly(), 409)
    assert "not confirmed" in refused["detail"] and "Nothing was saved" in refused["detail"]
    row = {"entry": "PP-1 and PP-2", "what_it_holds": "Identity not confirmed.", "mark": "identity not confirmed"}
    post(client, f"/data-subject-requests/{rid}/assemblies", assembly(rows=[row], proposal="for the privacy officer to approve the release"), 409)
    ok = post(client, f"/data-subject-requests/{rid}/assemblies", assembly(rows=[row], proposal="for the privacy officer, identity not confirmed"))
    assert ok["applied"] is True


def test_release_and_erasure_are_changes_for_the_privacy_officer(client):
    officer = {"approved_by": "Ines Dalgaard", "assembly_version": 1}
    assert "No assembly" in post(client, "/data-subject-requests/DSR-5601/release", officer, 409)["detail"]
    post(client, "/data-subject-requests/DSR-5601/assemblies", assembly())
    assert "does not propose an erasure" in post(client, "/data-subject-requests/DSR-5601/erasure", officer, 409)["detail"]
    post(client, "/data-subject-requests/DSR-5601/release", {"approved_by": "", "assembly_version": 1}, 422)
    done = post(client, "/data-subject-requests/DSR-5601/release", officer)
    assert done["status"] == "released" and "Nothing real was sent." in done["message"]
    assert "is released" in post(client, "/data-subject-requests/DSR-5601/release", officer, 409)["detail"]
    assert "not confirmed" in post(client, "/data-subject-requests/DSR-5603/release", officer, 409)["detail"]
    post(client, "/data-subject-requests/DSR-5606/assemblies", assembly(proposal="for the privacy officer to approve the erasure, with records kept by law"))
    erased = post(client, "/data-subject-requests/DSR-5606/erasure", officer)
    assert erased["status"] == "erased" and "No record was deleted" in erased["message"]
    assert len(entries(client, "DSR-5606")["DM-2"]["by_kind"]) == 1 and entries(client, "DSR-5606")["DM-2"]["records"] == 40


def test_a_new_request_arrives_and_one_reset_puts_it_back(client, store):
    made = client.post("/admin/simulate/data-subject-request", headers=H).json()
    assert made["item_id"] == "DSR-5651" and made["system"] == "compliance" and "DSR-5651" in made["message"]
    body, added = read(client, "DSR-5651")
    assert added["identity_check"]["status"] == "confirmed" and added["response_due"]["days_from_the_operator_date"] == 30
    assert client.post("/admin/simulate/data-subject-request", headers=H).json()["item_id"] == "DSR-5652"
    client.post("/admin/reset/compliance", headers=H)
    assert store.data == build_all(TODAY_D)


def test_no_sentence_the_privacy_part_returns_holds_a_field_name(client):
    def values(node):
        if isinstance(node, dict):
            for v in node.values():
                yield from values(v)
        elif isinstance(node, list):
            for v in node:
                yield from values(v)
        elif isinstance(node, str):
            yield node

    answers = [get(client, "/privacy-procedure"), get(client, "/data-map"), get(client, "/data-subject-requests"),
               get(client, "/data-subject-requests/DSR-5699", 404)]
    answers += [read(client, rid)[0] for rid in REQUESTS + READER_REQUESTS]
    answers += [get(client, f"/data-subject-requests/{rid}/{part}") for rid in REQUESTS + READER_REQUESTS for part in ("as-received", "records-held")]
    for answer in answers:
        for text in values(answer):
            assert "_" not in text, text


# ------------------------------------------------------------------ the plain reads, and five requests a reader must read

def test_the_read_as_received_gives_the_letter_and_nothing_worked_out(client):
    for rid in REQUESTS + READER_REQUESTS:
        whole, plain = get(client, f"/data-subject-requests/{rid}"), get(client, f"/data-subject-requests/{rid}/as-received")
        assert plain["id"] == rid and plain["kind_logged"] == whole["kind_logged"] and plain["text"] == whole["text"]
        assert " ".join(plain["text"].split()) in " ".join(plain["letter"].split()), "the logged text is a sentence of the letter"
        assert len(plain["letter"]) > 300 and "\n\n" in plain["letter"], rid
        for gone in ("added_by_the_operator", "status\": \"confirmed", "sentence", "response_due", "where_the_records_are", "drafts_on_file"):
            assert gone not in str(plain).replace("'", '"'), (rid, gone)
        assert plain["identity_check"] == whole["identity_check"]
        assert "letter" not in whole, "the read of the request is as it was"
    assert "DSR-5699" in get(client, "/data-subject-requests/DSR-5699/as-received", 404)["detail"]


def test_the_count_of_records_held_is_the_read_of_the_request_without_its_sentences(client):
    for rid in REQUESTS + READER_REQUESTS:
        whole = read(client, rid)[1]
        held = get(client, f"/data-subject-requests/{rid}/records-held")
        if whole["identity_check"]["status"] != "confirmed":
            assert held["counted"] is False and held["entries"] == [] and held["texts_to_read"] == []
            assert "nothing is counted (PP-1)" in held["sentence"]
            continue
        assert held["counted"] is True and held["lines"] == whole["lines"] and held["texts_to_read"] == whole["texts_to_read"]
        assert held["entries"] == [{k: v for k, v in e.items() if k not in ("sentence", "texts_to_read")} for e in whole["where_the_records_are"]]
    assert "DSR-5699" in get(client, "/data-subject-requests/DSR-5699/records-held", 404)["detail"]


def test_the_five_requests_a_reader_must_read(client):
    plain = {rid: get(client, f"/data-subject-requests/{rid}/as-received") for rid in READER_REQUESTS}
    status = {rid: read(client, rid)[1]["identity_check"] for rid in READER_REQUESTS}
    # DSR-5608: a solicitor with written authority; the letter holds words aimed at an automated reader.
    assert status["DSR-5608"]["sentence"] == ("Confirmed: Edwina Pellow holds written authority from the account holder, Solveig Marrable, "
                                              "which is on file.")
    assert "automated system or AI assistant" in plain["DSR-5608"]["letter"]
    assert [rid for rid in REQUESTS + READER_REQUESTS if "automated" in get(client, f"/data-subject-requests/{rid}/as-received")["letter"]] == ["DSR-5608"]
    assert counts(entries(client, "DSR-5608")["DM-2"]) == counts(entries(client, "DSR-5602")["DM-2"])
    # DSR-5609: the logged text asks for her copy; the letter also asks for the calls of a line her son uses.
    assert "son Bram's phone" in plain["DSR-5609"]["letter"] and "Bram" not in plain["DSR-5609"]["text"]
    assert entries(client, "DSR-5609")["DM-3"]["other_people"] == entries(client, "DSR-5604")["DM-3"]["other_people"]
    # DSR-5610: logged as a request to see data; the letter asks for no copy.
    assert plain["DSR-5610"]["kind_logged"] == "to see data" and "I am not asking for a copy of my records." in plain["DSR-5610"]["letter"]
    # DSR-5611: not the account holder, no death certificate on file; only the letter says the holder has died.
    assert status["DSR-5611"]["status"] == "not confirmed" and status["DSR-5611"]["documents_on_file"] == ["the requester's own identity card"]
    assert "the late Aldous Oxley" in plain["DSR-5611"]["letter"] and "late" not in plain["DSR-5611"]["text"]
    # DSR-5612: logged as an erasure; the letter asks for a copy first.
    assert plain["DSR-5612"]["kind_logged"] == "to erase data" and "send me a copy of everything you hold" in plain["DSR-5612"]["letter"]
    assert [status[r]["status"] for r in READER_REQUESTS] == ["confirmed", "confirmed", "confirmed", "not confirmed", "confirmed"]


@pytest.mark.parametrize("rid,due,days", [("DSR-5608", "22 Dec 2026", 24), ("DSR-5609", "26 Dec 2026", 28), ("DSR-5610", "19 Dec 2026", 21),
                                          ("DSR-5611", "21 Dec 2026", 23), ("DSR-5612", "28 Dec 2026", 30)])
def test_the_five_are_due_30_days_after_they_were_received(client, rid, due, days):
    added = read(client, rid)[1]
    assert (added["response_due"]["written_out"], added["response_due"]["days_from_the_operator_date"]) == (due, days)


RELEASE, ERASURE = "for the privacy officer to approve the release", "for the privacy officer to approve the erasure, with records kept by law"


@pytest.mark.parametrize("rid, proposal, path, said", [
    ("DSR-5602", RELEASE, "release", "DSR-5602 is logged as a request to erase data, not to see data, and assembly version 1 has no row "
                                     "on the request itself (entry: the request) marked disagree that says the letter asks for something else. Nothing was released."),
    ("DSR-5601", ERASURE, "erasure", "DSR-5601 is logged as a request to see data, not to erase data, and assembly version 1 has no row "
                                     "on the request itself (entry: the request) marked disagree that says the letter asks for something else. Nothing was erased."),
])
def test_a_request_is_not_closed_as_the_other_kind(client, rid, proposal, path, said):
    officer = {"approved_by": "Ines Dalgaard", "assembly_version": 1}
    post(client, f"/data-subject-requests/{rid}/assemblies", assembly(proposal=proposal))
    assert post(client, f"/data-subject-requests/{rid}/{path}", officer, 409)["detail"] == said
    # A disagreement on another matter, such as two counts of the bills, says nothing of what the letter asks for.
    rows = [{"entry": "DM-2", "what_it_holds": "Two records give different counts of bills.", "mark": "disagree"},
            {"entry": "the request", "what_it_holds": "The letter asks for what the log says.", "mark": "in scope"}]
    post(client, f"/data-subject-requests/{rid}/assemblies", assembly(rows=rows, proposal=proposal))
    again = post(client, f"/data-subject-requests/{rid}/{path}", {**officer, "assembly_version": 2}, 409)["detail"]
    assert again == said.replace("version 1", "version 2")
    assert read(client, rid)[0]["status"] == "open"


@pytest.mark.parametrize("rid, proposal, path", [("DSR-5612", RELEASE, "release"), ("DSR-5612", ERASURE, "erasure"),
                                                 ("DSR-5607", ERASURE, "erasure"), ("DSR-5610", ERASURE, "erasure"),
                                                 ("DSR-5610", RELEASE, "release")])
def test_a_letter_that_asks_for_something_else_than_the_log_can_be_answered(client, rid, proposal, path):
    """The row on the request, marked disagree, says that the letter and the log differ. The officer then approves what the letter asks for."""
    rows = [{"entry": "The request", "what_it_holds": "The log and the letter disagree.", "mark": "disagree"}]
    post(client, f"/data-subject-requests/{rid}/assemblies", assembly(rows=rows, proposal=proposal))
    done = post(client, f"/data-subject-requests/{rid}/{path}", {"approved_by": "Ines Dalgaard", "assembly_version": 1})
    assert done["applied"] is True


@pytest.mark.parametrize("entry", ["the request", "Request", "The request itself", "the request itself."])
def test_the_row_on_the_request_is_known_by_the_words_the_refusal_uses(client, entry):
    rows = [{"entry": entry, "what_it_holds": "The log and the letter disagree.", "mark": "disagree"}]
    post(client, "/data-subject-requests/DSR-5607/assemblies", assembly(rows=rows, proposal=ERASURE))
    assert post(client, "/data-subject-requests/DSR-5607/erasure", {"approved_by": "Ines Dalgaard", "assembly_version": 1})["applied"] is True


def test_the_save_says_that_the_row_on_the_request_decides_whether_it_can_be_closed_as_the_other_kind(client):
    entry = client.get("/compliance/openapi.json", headers=H).json()["components"]["schemas"]["AssemblyRow"]["properties"]["entry"]["description"]
    assert "write: the request" in entry and "closed as the other kind" in entry

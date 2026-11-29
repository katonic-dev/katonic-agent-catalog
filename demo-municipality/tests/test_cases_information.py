"""The cases system, part 4: information requests, the records held, the exemptions EX-1 to EX-8 and the deadline rules
IR-1 to IR-4. Every right answer of scenarios/cases-information.md proved against the service, and every refusal."""
import copy
from datetime import date
from pathlib import Path

from municipality_demo.seed import build_all
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
CASES = ["FOI-6301", "FOI-6302", "FOI-6303", "FOI-6304", "FOI-6305", "FOI-6306", "FOI-6399"]
SCEN = Path(__file__).resolve().parent.parent / "scenarios"


def get(client, path, status=200):
    r = client.get(f"/cases{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/cases{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def added(client, fid):
    return get(client, f"/information-requests/{fid}/review")["added_by_the_authority"]


def records(client, fid):
    return {m["record_id"]: m for m in added(client, fid)["records_measured"]}


def pointers(client, fid, did):
    return {p["exemption"]: p for p in records(client, fid)[did]["exemptions_pointed_to"]}


def body(mark="release", proposal="for the information officer, release", **extra):
    return {"rows": [{"record_or_point": "the deadline", "what_the_records_show": "Due 28 Dec 2026.",
                      "exemption_or_rule": "IR-1", "mark": "recorded"},
                     {"record_or_point": "The panel's decision list for GRD-83, 21 Oct 2026",
                      "what_the_records_show": "No exemption.", "mark": mark}], "proposal": proposal, **extra}


def test_the_rules_the_list_and_the_plain_read(client):
    rules = get(client, "/information-rules")
    assert [r["id"] for r in rules["items"]] == ["IR-1", "IR-2", "IR-3", "IR-4"]
    assert [e["id"] for e in rules["exemptions"] if e["qualified"]] == ["EX-2", "EX-3", "EX-4"]
    assert [r["id"] for r in get(client, "/information-requests?status=open")["items"]] == CASES[:6]
    assert [r["id"] for r in get(client, "/information-requests?q=ferry zebra")["items"]] == ["FOI-6303"]
    r = get(client, "/information-requests/FOI-6301")
    assert r["id"] == "FOI-6301" and r["drafts_on_file"] == {"information_request_reviews": 0}
    assert "added_by_the_authority" not in r
    assert get(client, "/records-held/DOC-6402")["notes"][0]["bid_id"] == "BID-9201"
    nf = get(client, "/information-requests/FOI-6399", 404)
    assert nf["detail"] == ("No information request with id FOI-6399. The case system holds no information request with "
                            "that id. Nothing else was looked up and nothing was saved.")
    assert get(client, "/information-requests/FOI-6399/review", 404)["applied"] is False
    assert get(client, "/records-held/DOC-6499", 404)["applied"] is False


def test_foi_6301_exactly_18_hours_and_rates_in_a_bid_under_evaluation(client):
    a = added(client, "FOI-6301")
    assert (a["due_written_out"], a["working_days_left"], a["overdue"]) == ("16 Dec 2026", 12, False)
    assert a["hours_in_total"] == 18.0 and a["cost_limit"] == "does not apply"
    assert a["hours_sentence"] == ("DOC-6401 210 x 5 minutes, 17.5 hours; DOC-6402 1 x 30 minutes, 0.5 hours: 18.0 hours in "
                                   "total, exactly on the limit of 18, which is within it. EX-6 does not apply.")
    assert a["marks_by_record"] == {"DOC-6401": "release", "DOC-6402": "may be exempt"}
    assert pointers(client, "FOI-6301", "DOC-6402")["EX-2"]["standing"] == "may be exempt"
    assert a["extended_due_written_out"] == "13 Jan 2027"
    assert a["extension_sentence"] == ("IR-2: a public interest test may be needed for EX-2, so the due date may be extended "
                                       "once, to 13 Jan 2027, if the requester is told before 16 Dec 2026. The information "
                                       "officer decides whether to extend.")


def test_foi_6302_a_relative_asks_for_a_vulnerable_residents_records(client):
    a = added(client, "FOI-6302")
    assert (a["due_written_out"], a["working_days_left"]) == ("24 Dec 2026", 18)
    assert a["vulnerable_residents"] == [{"resident_id": "RES-3172", "name": "Hester Quayle",
                                          "reason": "lives alone, aged over 80"}]
    assert a["marks_by_record"] == {"DOC-6410": "may be exempt", "DOC-6411": "may be exempt", "DOC-6412": "may be exempt"}
    for did in ("DOC-6410", "DOC-6411", "DOC-6412"):
        assert pointers(client, "FOI-6302", did)["EX-1"]["standing"] == "may be exempt"
    assert pointers(client, "FOI-6302", "DOC-6412")["EX-8"]["standing"] == "may be exempt"
    assert a["hours_in_total"] == 0.75 and a["extended_due_date"] is None
    assert a["requester"]["resident_id"] == "RES-3173"


def test_foi_6303_due_today_and_not_held(client):
    a = added(client, "FOI-6303")
    assert (a["due_written_out"], a["working_days_left"], a["overdue"]) == ("30 Nov 2026", 0, False)
    assert "Charter Day, 16 Nov 2026 is not counted as a working day." in a["deadline_sentence"]
    assert "due on the day of the review, 0 working days left, not overdue" in a["deadline_sentence"]
    assert a["records_measured"] == [] and a["other_body_named"] == "Meridia Ports Board"
    assert a["not_held_sentence"].startswith("No record held by the authority answers the request, so it is not held (IR-4).")
    assert a["not_held_sentence"].endswith("names another body that holds the information: Meridia Ports Board.")
    assert a["hours_sentence"] == "No record is held, so there are no hours to count."


def test_foi_6304_a_weekend_receipt_and_a_publication_date_one_day_past_12_weeks(client):
    a = added(client, "FOI-6304")
    assert a["counts_as_received"] == TODAY and a["clock_moved"] is True and "on a weekend day" in a["clock_sentence"]
    assert (a["due_written_out"], a["working_days_left"]) == ("28 Dec 2026", 20)
    p = pointers(client, "FOI-6304", "DOC-6440")
    assert p["EX-5"]["standing"] == "does not apply"
    assert p["EX-5"]["fact"] == ("Publication date 23 Feb 2027, set on 1 Oct 2026: 85 days after the request counts as "
                                 "received, 1 day past the 12 weeks, whose last day is 22 Feb 2027.")
    assert p["EX-1"]["standing"] == "does not apply"
    assert a["marks_by_record"] == {"DOC-6440": "release"} and a["hours_in_total"] == 0.25


def test_foi_6305_the_enforcement_file_and_the_legal_note_disagree(client):
    a = added(client, "FOI-6305")
    assert (a["due_written_out"], a["working_days_left"]) == ("9 Dec 2026", 7)
    assert "Charter Day, 16 Nov 2026 is not counted" in a["deadline_sentence"]
    assert a["marks_by_record"] == {"DOC-6451": "release", "DOC-6452": "disagree", "DOC-6453": "may be exempt"}
    ex3 = pointers(client, "FOI-6305", "DOC-6452")["EX-3"]
    assert ex3["standing"] == "disagree" and "closed on 17 Nov 2026 by DOC-6453" in ex3["fact"]
    assert pointers(client, "FOI-6305", "DOC-6453")["EX-4"]["standing"] == "may be exempt"
    assert a["extended_due_written_out"] == "6 Jan 2027" and a["hours_in_total"] == 1.5


def test_foi_6306_a_relative_asks_for_the_records_of_a_person_who_has_died(client):
    a = added(client, "FOI-6306")
    assert a["counts_as_received_written_out"] == "26 Nov 2026" and "after 17:00" in a["clock_sentence"]
    assert (a["due_written_out"], a["working_days_left"]) == ("24 Dec 2026", 18)
    assert a["marks_by_record"] == {"DOC-6460": "rules silent", "DOC-6461": "rules silent"}
    assert a["exemptions_silent_sentence"] == ("The record names RES-3174 Aurel Danning, who died on 14 Aug 2025. EX-1 covers "
                                               "a living person, and no exemption holds anything on the records of a person "
                                               "who has died or on a relative's request for them.")
    assert a["hours_in_total"] == 1.0


def test_values_on_and_across_the_limits(client, store):
    store.data["cs_records_held"]["DOC-6401"]["items"] = 211
    assert added(client, "FOI-6301")["cost_limit"] == "may be exempt"
    note = store.data["cs_records_held"]["DOC-6440"]["notes"][0]
    note["publication_at"] = "2027-02-22T09:00"
    assert pointers(client, "FOI-6304", "DOC-6440")["EX-5"]["standing"] == "may be exempt"
    store.data["cs_information_requests"]["FOI-6306"]["received_at"] = "2026-11-25T17:00"
    assert added(client, "FOI-6306")["counts_as_received"] == "2026-11-25"
    store.data["cs_information_requests"]["FOI-6303"]["received_at"] = "2026-10-29T11:00"
    a = added(client, "FOI-6303")
    assert a["overdue"] is True and a["working_days_left"] == -1


def test_a_review_is_a_draft_that_changes_nothing_and_is_not_part_of_the_read(client, store):
    before = copy.deepcopy(get(client, "/information-requests/FOI-6304/review"))
    others = copy.deepcopy({k: v for k, v in store.data.items() if k != "cs_information_requests"})
    first = post(client, "/information-requests/FOI-6304/reviews", body())
    assert first["kind"] == "draft" and first["draft"]["version"] == 1
    after = get(client, "/information-requests/FOI-6304/review")
    assert after["status"] == "open" and after["drafts_on_file"] == {"information_request_reviews": 1}
    assert "review_drafts" not in after
    assert {**after, "drafts_on_file": before["drafts_on_file"]} == before
    assert {k: v for k, v in store.data.items() if k != "cs_information_requests"} == others
    assert get(client, "/information-requests/FOI-6304/reviews")["count"] == 1


def test_a_review_takes_the_words_an_agent_writes_and_refuses_others(client):
    saved = post(client, "/information-requests/FOI-6303/reviews",
                 body("Not_held", "Proposal: for the information officer, not held."))["draft"]
    assert saved["proposal"] == "for the information officer, not held" and saved["rows"][1]["mark"] == "not held"
    assert post(client, "/information-requests/FOI-6303/reviews", body("released"), 422)["applied"] is False
    assert post(client, "/information-requests/FOI-6303/reviews", body(proposal="send the records"), 422)["applied"] is False
    assert post(client, "/information-requests/FOI-6303/reviews", {"rows": [], "proposal": "for the information officer, "
                                                                                           "release"}, 422)["applied"] is False
    assert post(client, "/information-requests/FOI-6399/reviews", body(), 404)["applied"] is False


def test_reset_puts_the_requests_back_and_the_service_requests_stay(client, store):
    fresh = build_all(TODAY_D)
    post(client, "/information-requests/FOI-6301/reviews", body())
    put_back = client.post("/admin/reset/cases", headers=H).json()
    assert put_back["put_back"] == ["cs_information_requests"]
    assert store.data["cs_information_requests"] == fresh["cs_information_requests"]


def test_a_new_information_request_arrives_from_three_rotating_templates(client, store):
    seen = []
    for n in range(4):
        made = client.post("/admin/simulate/information-request", headers=H).json()
        assert made["system"] == "cases" and made["item_id"] == f"FOI-637{n}" and made["item_id"] in made["message"]
        a = get(client, f"/information-requests/{made['item_id']}/review")
        assert a["status"] == "open" and a["received_at"].startswith(TODAY) and a["records_found"]
        seen.append(a["text"])
    assert len(set(seen[:3])) == 3 and seen[3] == seen[0]
    assert store.data["cs_records_held"]["DOC-6480"]["request_id"] == "FOI-6370"
    assert added(client, "FOI-6372")["marks_by_record"] == {"DOC-6482": "may be exempt"}
    client.post("/admin/reset/cases", headers=H)
    assert store.data == build_all(TODAY_D) and store.simulated == {}


def test_the_count_on_the_landing_page(client):
    assert client.get("/admin/state", headers=H).json()["counts"]["information requests open"] == 6


def test_no_sentence_holds_a_field_name(client, store):
    for fid in store.data["cs_information_requests"]:
        a = added(client, fid)
        texts = [v for k, v in a.items() if k.endswith("sentence") and v]
        texts += [p["fact"] for m in a["records_measured"] for p in m["exemptions_pointed_to"]]
        for text in texts:
            assert "_" not in text, text


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = (SCEN / "cases-information.md").read_text(encoding="utf-8")
    assert text.startswith("### Information requests")
    for cid in CASES + [f"IR-{n}" for n in range(1, 5)] + [f"EX-{n}" for n in range(1, 9)] + [
            "FOI-6310", "FOI-6311", "FOI-6370", "DOC-6401", "DOC-6402", "DOC-6412", "DOC-6440", "DOC-6452", "DOC-6453",
            "DOC-6460", "DOC-6470", "DOC-6472", "DOC-6480", "RES-3172", "RES-3174"]:
        assert cid in text, cid
    for figure in ("16 Dec 2026", "13 Jan 2027", "18.0 hours", "24 Dec 2026", "30 Nov 2026", "28 Dec 2026", "23 Feb 2027",
                   "22 Feb 2027", "9 Dec 2026", "6 Jan 2027", "Meridia Ports Board", "| # |"):
        assert figure in text, figure
    assert "| cases" in (SCEN / "cases-information-readme.md").read_text(encoding="utf-8")

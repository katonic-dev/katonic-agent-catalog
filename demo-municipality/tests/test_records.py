"""The records system: the retention schedule and the file series. Every right answer of scenarios/records.md proved
against the service, and every refusal."""
from municipality_demo.systems.records import due_on
from conftest import H

SERIES = ["FSR-4601", "FSR-4602", "FSR-4603", "FSR-4604", "FSR-4605", "FSR-4606", "FSR-4607", "FSR-4608"]


def get(client, path, status=200):
    r = client.get(f"/records{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/records{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, sid):
    return {m["file"]: m["standing"] for m in get(client, f"/series/{sid}/retention-check")["added_by_the_authority"]["file_measures"]}


def body(mark="not yet due", proposal="for the records manager, nothing in the series is due"):
    return {"rows": [{"file": "RCF-4611", "what_the_schedule_says": "Not yet due.", "source": "RS-2", "mark": mark}],
            "proposal": proposal}


def test_the_schedule_the_list_and_not_held(client):
    assert [c["id"] for c in get(client, "/retention-schedule")["items"]] == [f"RS-{n}" for n in range(1, 8)]
    assert [s["id"] for s in get(client, "/series")["items"]] == SERIES
    s = get(client, "/series/fsr-4604")
    assert s["schedule_class"] is None and s["drafts_on_file"] == {"retention_checks": 0, "records_classifications": 0}
    for path in ("/series/FSR-4699", "/series/FSR-4699/retention-check", "/series/FSR-4699/retention-checks"):
        b = get(client, path, 404)
        assert "FSR-4699" in b["detail"] and b["applied"] is False
    assert post(client, "/series/FSR-4699/retention-checks", body(), 404)["applied"] is False


def test_a_file_falls_due_on_the_same_date_years_later():
    assert due_on("2020-11-30", 6) == "2026-11-30" and due_on("2020-02-29", 6) == "2026-02-28"


def test_each_series_gives_each_file_its_standing(client):
    assert set(standings(client, "FSR-4601").values()) == {"not yet due"}
    assert standings(client, "FSR-4602") == {"RCF-4621": "due for disposal", "RCF-4622": "due for disposal",
                                             "RCF-4623": "due for disposal", "RCF-4624": "not yet due"}
    assert standings(client, "FSR-4603") == {"RCF-4631": "due for review", "RCF-4632": "on hold", "RCF-4633": "not yet due"}
    assert set(standings(client, "FSR-4604").values()) == {"cannot tell"}


def test_a_file_named_in_an_open_request_or_enquiry_is_on_hold_and_a_closed_one_holds_nothing(client, store):
    measures = {m["file"]: m for m in get(client, "/series/FSR-4605/retention-check")["added_by_the_authority"]["file_measures"]}
    assert {k: m["standing"] for k, m in measures.items()} == {"RCF-4651": "on hold", "RCF-4652": "on hold",
                                                              "RCF-4653": "due for disposal"}
    assert measures["RCF-4651"]["sentence"] == ("Closed 30 Mar 2020; under RS-2 it fell due for disposal on 30 Mar 2026, and it "
                                                "is named in information request FOI-6306, which is open: no disposal while "
                                                "the request is open.")
    assert measures["RCF-4652"]["sentence"] == ("Closed 30 Jul 2020; under RS-2 it fell due for disposal on 30 Jul 2026, and it "
                                                "is named in ombudsman enquiry OEQ-8102, which is open: no disposal while the "
                                                "enquiry is open.")
    assert measures["RCF-4653"]["sentence"] == ("Closed 30 Sep 2020; under RS-2 it fell due for disposal on 30 Sep 2026. The "
                                                "information request FOI-6310, which names it, is answered and holds nothing "
                                                "back.")
    assert measures["RCF-4651"]["source"] == "RS-2, FOI-6306" and measures["RCF-4653"]["source"] == "RS-2"
    store.data["cs_information_requests"]["FOI-6306"]["status"] = "answered"
    store.data["cs_ombudsman_enquiries"]["OEQ-8102"]["responded_on"] = "2026-11-27"
    assert set(standings(client, "FSR-4605").values()) == {"due for disposal"}
    store.data["rc_series"]["FSR-4605"]["files"][0]["named_in"] = ["FOI-6399"]
    assert standings(client, "FSR-4605")["RCF-4651"] == "on hold"


def test_a_file_due_on_the_day_of_the_check_is_due(client):
    m = get(client, "/series/FSR-4602/retention-check")["added_by_the_authority"]["file_measures"][2]
    assert m["due_on"] == "2026-11-30" and "the day of the check, which is due" in m["sentence"]


def test_a_save_is_a_draft_with_versions_and_refuses_a_wrong_word(client):
    first = post(client, "/series/FSR-4601/retention-checks", body())
    second = post(client, "/series/FSR-4601/retention-checks",
                  body(proposal="Proposal: for the records manager, files are due for review."))
    assert first["draft"]["version"] == 1 and second["draft"]["version"] == 2
    assert second["draft"]["proposal"] == "for the records manager, files are due for review"
    assert post(client, "/series/FSR-4601/retention-checks", body(mark="destroyed"), 422)["applied"] is False
    assert post(client, "/series/FSR-4601/retention-checks", body(proposal="destroy them"), 422)["applied"] is False

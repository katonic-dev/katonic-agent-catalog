"""The case system, the member enquiries: the raw reads of an enquiry as the councillor wrote it, the earlier enquiries
and the protocol, the figures of a reading, and the briefing drafts. What scenarios/cases-member-enquiries.md says the
system gives, proved against the service, and every refusal."""
from datetime import date

from conftest import H, TODAY
from municipality_demo.seed import build_all
from municipality_demo.seed_cases_member_enquiries import right_answers

ANSWERS = right_answers(date.fromisoformat(TODAY))
ENQUIRIES = [f"MEQ-86{n:02d}" for n in range(1, 12)]
READY = "for the officer, briefing and reply ready to check and send"


def get(client, path, status=200, params=None):
    r = client.get(f"/cases{path}", headers=H, params=params)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/cases{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def figures(client, mid, questions):
    return post(client, f"/member-enquiries/{mid}/figures", {"questions": questions})


def test_an_enquiry_is_read_as_the_member_wrote_it_and_nothing_is_worked_out(client):
    for mid in ENQUIRIES:
        e = get(client, f"/member-enquiries/{mid}")
        assert e["status"] == "open" and e["paragraphs"] and e["member"]["ward"] and e["officer"]
        assert "earlier" not in e and "protocol" not in e and e["drafts_on_file"] == {"briefings": 0}
        assert not {"constituent", "request_id", "ward_of_matter", "proposal"} & set(e)
    e = get(client, "/member-enquiries/MEQ-8602")
    assert [c["id"] for c in e["consents_on_file"]] == ["MCN-8651", "MCN-8652"]
    assert e["received_written_out"] == "27 Nov 2026 at 11:05"
    assert get(client, "/member-enquiries/MEQ-8604")["consents_on_file"] == []
    interests = get(client, "/member-enquiries/MEQ-8607")["member"]["declared_interests"]
    assert interests[0]["id"] == "DIN-8685" and interests[0]["premises_id"] == "PRM-1193"


def test_the_whole_read_gives_the_earlier_enquiries_and_the_protocol(client):
    e = get(client, "/member-enquiries/MEQ-8608", params={"with_earlier": "true", "with_protocol": "true"})
    assert [x["id"] for x in e["earlier"]] == ["MEQ-8592", "MEQ-8591"]
    first = e["earlier"][1]
    assert first["status"] == "answered" and first["filed_under"]["premises_id"] == "PRM-1191"
    assert "booked an officer's visit for 12 Nov 2026 between 18:00 and 20:00" in first["reply"]["paragraphs"][1]
    assert [s["id"] for s in e["protocol"]] == [f"MEP-{n}" for n in range(1, 9)]
    assert get(client, "/member-enquiries/MEQ-8608/earlier")["items"] == e["earlier"]
    assert [x["id"] for x in get(client, "/member-enquiries/MEQ-8611/earlier")["items"]] == ["MEQ-8593", "MEQ-8602",
                                                                                          "MEQ-8606"]
    none = get(client, "/member-enquiries/MEQ-8601/earlier")
    assert none["count"] == 0 and none["sentence"].startswith("No earlier enquiry by Councillor Petra Vane")
    assert get(client, "/member-enquiry-protocol")["count"] == 8


def test_an_enquiry_not_held_answers_404(client):
    r = client.get("/cases/member-enquiries/MEQ-8699", headers=H)
    assert r.status_code == 404 and "MEQ-8699" in r.text and "nothing was saved" in r.text
    r = client.post("/cases/member-enquiries/MEQ-8699/figures", headers=H, json={"questions": []})
    assert r.status_code == 404


def test_the_figures_give_the_reply_due_date_and_a_request_past_its_own_date(client):
    f = figures(client, "MEQ-8608", [{"number": 1, "records": ["REQ-6131", "MEQ-8591"], "constituent": "RES-3190"}])
    assert (f["reply_due_written_out"], f["working_days_left"], f["overdue"]) == ("4 Dec 2026", 4, False)
    r = f["questions"][0]["records"][0]
    assert (r["rule"], r["due_written_out"], r["past_due"], r["working_days_past_due"]) == ("RR-6", "17 Nov 2026", True, 9)
    assert r["visit_booked"] == {"from_written_out": "3 Dec 2026 at 18:00", "to_written_out": "3 Dec 2026 at 20:00"}
    assert r["in_ward"] is True and f["earlier"] == {"count": 1, "ids": ["MEQ-8591"],
                                                     "sentence": "The matter has had 1 earlier enquiry: MEQ-8591."}
    c = f["questions"][0]["consent"]
    assert c["on_file"] is True and c["record"] == "MCN-8653" and c["given_written_out"] == "8 Nov 2026"
    late = figures(client, "MEQ-8609", [{"number": 1, "records": ["REQ-6123"]}])["questions"][0]["records"][0]
    assert late["due_written_out"] == "27 Nov 2026" and late["working_days_past_due"] == 1


def test_a_consent_for_another_member_does_not_cover_this_one(client):
    c = figures(client, "MEQ-8604", [{"number": 1, "records": ["REQ-6121"], "constituent": "RES-3191"}])
    c = c["questions"][0]["consent"]
    assert c["on_file"] is False and c["record"] is None
    assert c["for_other_members"] == [{"record": "MCN-8654", "member": "Councillor Petra Vane",
                                       "given_written_out": "23 Jul 2026"}]
    assert "does not cover this member" in c["sentence"]


def test_the_figures_give_another_ward_and_a_declared_interest(client):
    f = figures(client, "MEQ-8605", [{"number": 1, "records": ["REQ-6111", "SG-20"]}])
    r = f["questions"][0]["records"][0]
    assert r["ward_of_record"] == "Northgate" and r["in_ward"] is False and f["wards_outside"] == ["Northgate"]
    assert f["questions"][0]["records"][1] == {"id": "SG-20", "kind": "service guide section", "held": True,
                                               "sentence": "SG-20, a service guide section, is held."}
    f = figures(client, "MEQ-8607", [{"number": 1, "records": ["REQ-6106"]}])
    assert [(i["record"], i["id"]) for i in f["interests"]] == [("REQ-6106", "DIN-8685")]
    assert figures(client, "MEQ-8601", [{"number": 1, "records": ["REQ-6112"]}])["interests"] == []


def test_the_figures_name_every_id_not_held(client):
    f = figures(client, "MEQ-8601", [{"number": 1, "records": ["REQ-6999", "SG-41", "MEP-9"], "constituent": "RES-9999"}])
    assert f["ids_not_held"] == ["REQ-6999", "SG-41", "MEP-9", "RES-9999"]
    assert f["sentence"].endswith("Not held: REQ-6999, SG-41, MEP-9 and RES-9999.")


def _body(**extra):
    out = {"rows": [{"part": "The enquiry", "what_the_records_show": "x", "source": "MEQ-8602", "standing": "on file",
                     "quotes": ["Street light, 27 Beacon Road"]}],
           "reply_paragraphs": [{"text": "The report is with street lighting.", "sources": "REQ-6124"}],
           "constituents": ["RES-3188"], "proposal": "Proposal: " + READY + ".", "summary": "s", "drafted_by": "test"}
    out.update(extra)
    return out


def test_a_save_is_a_draft_with_versions_and_the_enquiry_is_unchanged(client):
    before = get(client, "/member-enquiries/MEQ-8602")
    first = post(client, "/member-enquiries/MEQ-8602/briefings", _body())
    second = post(client, "/member-enquiries/MEQ-8602/briefings", _body())
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    assert second["draft"]["version"] == 2 and first["draft"]["proposal"] == READY
    after = get(client, "/member-enquiries/MEQ-8602")
    assert after["drafts_on_file"] == {"briefings": 2}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items()
                                                                         if k != "drafts_on_file"}
    assert get(client, "/member-enquiries/MEQ-8602/briefings")["count"] == 2


def test_a_save_refuses_a_word_not_held_an_id_not_held_and_a_reply_the_consent_rule_bars(client):
    path = "/member-enquiries/MEQ-8602/briefings"
    bad_row = [{"part": "x", "what_the_records_show": "x", "source": "REQ-6124", "standing": "recorded",
                "quotes": ["the lamp was replaced"]}]
    said = post(client, path, _body(rows=bad_row), 422)
    assert "the words of row 1 are not in a record it names" in str(said)
    said = post(client, path, _body(reply_paragraphs=[{"text": "x", "sources": "REQ-6999"}]), 422)
    assert "names REQ-6999, which the case system does not hold" in str(said)
    said = post(client, path, _body(reply_paragraphs=[{"text": "x", "sources": "none"}]), 422)
    assert "names no record" in str(said)
    post(client, path, _body(proposal="close the case"), 422)
    post(client, path, _body(rows=[dict(_body()["rows"][0], standing="sent")]), 422)
    barred = _body(reply_paragraphs=[{"text": "The bin was emptied.", "sources": "REQ-6121"}], constituents=["RES-3191"])
    said = post(client, "/member-enquiries/MEQ-8604/briefings", barred, 422)
    assert "no consent of RES-3191 for Councillor Hana Marsh is on file (MEP-3)" in str(said)
    post(client, "/member-enquiries/MEQ-8699/briefings", _body(), 404)
    assert get(client, path)["count"] == 0 and get(client, "/member-enquiries/MEQ-8604/briefings")["count"] == 0


def test_the_right_answers_are_kept_with_the_seed_and_served_by_no_operation(client):
    assert sorted(ANSWERS) == ENQUIRIES
    assert {a["proposal"] for a in ANSWERS.values()} >= {READY}
    doc = client.get("/cases/openapi.json", headers=H).json()
    assert "right_answers" not in str(doc) and "never" not in {p for item in doc["paths"] for p in item.split("/")}


def test_a_new_member_enquiry_arrives_from_three_rotating_templates(client, store):
    seen = []
    for n in range(4):
        made = client.post("/admin/simulate/member-enquiry", headers=H).json()
        assert made["system"] == "cases" and made["item_id"] == f"MEQ-867{n}" and made["item_id"] in made["message"]
        e = get(client, f"/member-enquiries/{made['item_id']}")
        assert e["status"] == "open" and e["received_at"].startswith(TODAY)
        seen.append(e["member"]["name"])
    assert len(set(seen[:3])) == 3 and seen[3] == seen[0]
    client.post("/admin/reset/cases", headers=H)
    assert store.data == build_all(date.fromisoformat(TODAY))

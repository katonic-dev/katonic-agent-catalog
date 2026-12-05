"""The licensing system, part 5: code enforcement case files and the enforcement policy. Every right answer of
scenarios/licensing-enforcement.md proved against the service, and every refusal."""
from datetime import date

from municipality_demo.seed import build_all
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)


def get(client, path, status=200):
    r = client.get(f"/licensing{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/licensing{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def parts(client, vid):
    return {p["part"]: p for p in get(client, f"/violation-reports/{vid}")["added_by_the_authority"]["parts"]}


def test_a_first_breach_whose_earlier_violation_is_one_day_before_the_window(client):
    p = parts(client, "ENF-5601")
    assert p["Earlier violations here"]["standing"] == "nothing held"
    assert "ENF-5582 reported on 23 Nov 2024, before the window" in p["Earlier violations here"]["sentence"]
    assert "starts on 24 Nov 2024" in p["Earlier violations here"]["sentence"]
    assert p["Options under the enforcement policy"]["source"] == "EP-1"
    assert "Options: advice to the business; a warning letter." in p["Options under the enforcement policy"]["sentence"]


def test_a_repeat_breach_with_a_warning_letter_and_money_owed(client):
    p = parts(client, "ENF-5602")
    assert p["Earlier violations here"]["standing"] == "on file" and "ENF-5581" in p["Earlier violations here"]["sentence"]
    assert p["Money owed"]["source"] == "OWE-1505" and "59 days past its due date" in p["Money owed"]["sentence"]
    assert p["Options under the enforcement policy"]["source"] == "EP-2"


def test_a_notice_not_complied_with(client):
    p = parts(client, "ENF-5603")
    assert p["Options under the enforcement policy"]["source"] == "EP-3"
    assert "to comply by 18 Nov 2026" in p["Enforcement steps taken"]["sentence"]


def test_records_that_disagree_give_no_option(client):
    p = parts(client, "ENF-5604")
    assert p["The premises and the business"]["standing"] == "records disagree"
    assert p["Money owed"]["standing"] == p["Options under the enforcement policy"]["standing"] == "cannot tell"


def test_a_kind_the_policy_does_not_cover(client):
    p = parts(client, "ENF-5605")
    assert p["Options under the enforcement policy"]["standing"] == "policy silent"
    assert p["Options under the enforcement policy"]["source"] == "EP-6"


def test_an_id_the_system_does_not_hold(client):
    r = client.get("/licensing/violation-reports/ENF-5699", headers=H)
    assert r.status_code == 404 and "ENF-5699" in r.text and "nothing was saved" in r.text


def test_a_save_is_a_draft_with_versions_and_the_report_is_unchanged(client):
    before = get(client, "/violation-reports/ENF-5601")
    body = {"rows": [{"part": "The violation reported", "what_the_records_show": "x", "source": "ENF-5601", "standing": "on file"}],
            "proposal": "Proposal: for the licensing manager, the options of the enforcement policy are set out.",
            "summary": "s", "drafted_by": "test"}
    first = post(client, "/violation-reports/ENF-5601/drafts", body)
    second = post(client, "/violation-reports/ENF-5601/drafts", body)
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    assert second["draft"]["version"] == 2 and first["draft"]["proposal"] == body["proposal"][10:-1]
    assert get(client, "/violation-reports/ENF-5601/drafts")["count"] == 2
    after = get(client, "/violation-reports/ENF-5601")
    assert after["drafts_on_file"] == {"enforcement case files": 2}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_save_with_a_standing_or_proposal_off_the_list_is_refused(client):
    row = {"part": "p", "what_the_records_show": "x", "source": "-", "standing": "breach proved"}
    post(client, "/violation-reports/ENF-5601/drafts", {"rows": [row], "proposal": "for the licensing manager, the options of "
                                                        "the enforcement policy are set out"}, 422)
    row["standing"] = "on file"
    post(client, "/violation-reports/ENF-5601/drafts", {"rows": [row], "proposal": "serve the notice"}, 422)
    post(client, "/violation-reports/ENF-5601/drafts", {"rows": [], "proposal": "for the licensing manager, the options of "
                                                        "the enforcement policy are set out"}, 422)
    post(client, "/violation-reports/ENF-5699/drafts", {"rows": [row], "proposal": "for the licensing manager, the options "
                                                        "of the enforcement policy are set out"}, 404)
    assert get(client, "/violation-reports/ENF-5601/drafts")["count"] == 0


def test_a_new_violation_report_arrives_from_three_rotating_templates(client, store):
    seen = []
    for n in range(4):
        made = client.post("/admin/simulate/violation-report", headers=H).json()
        assert made["system"] == "licensing" and made["item_id"] == f"ENF-565{n + 1}" and made["item_id"] in made["message"]
        report = get(client, f"/violation-reports/{made['item_id']}")
        assert report["id"] == made["item_id"] and report["reported_on"] == TODAY and report["status"] == "open"
        seen.append(report["premises_id"])
    assert len(set(seen[:3])) == 3 and seen[3] == seen[0]
    client.post("/admin/reset/licensing", headers=H)
    assert store.data == build_all(TODAY_D) and store.simulated == {}

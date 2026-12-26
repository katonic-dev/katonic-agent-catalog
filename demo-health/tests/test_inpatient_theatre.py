"""The inpatient system's theatre lists: the rules TR-1 to TR-4, the readiness read of each list, the saved checks and
the refusals. Every right answer of the Theatre List Readiness Check section of scenarios/inpatient-theatre.md proved
against the service."""
from datetime import date
from pathlib import Path

from health_demo.seed import build_all
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
ROOT = Path(__file__).resolve().parent.parent
LISTS = ["THL-4101", "THL-4102", "THL-4103", "THL-4104", "THL-4105"]


def get(client, path, status=200):
    r = client.get(f"/inpatient{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/inpatient{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def worked(client, list_id):
    return get(client, f"/theatre-lists/{list_id}/readiness")["added_by_the_organisation"]


def rules_of(row):
    return {m["rule"]: m["standing"] for m in row["facts"]["rule_measures"]}


def test_the_rules_and_the_lists_of_the_next_day(client):
    assert [r["id"] for r in get(client, "/theatre-rules")["items"]] == ["TR-1", "TR-2", "TR-3", "TR-4"]
    lists = get(client, "/theatre-lists")
    assert [x["id"] for x in lists["items"]] == LISTS and all(x["list_date"] == "2026-12-01" for x in lists["items"])
    assert lists["items"][0]["drafts_on_file"] == {"theatre_readiness_checks": 0}
    assert "added_by_the_organisation" not in lists["items"][0]
    none = get(client, "/theatre-lists?list_date=2026-12-02")
    assert none["count"] == 0 and none["sentence"].endswith("The inpatient system holds no theatre list that matches.")


def test_the_day_of_the_list_may_be_written_another_way_and_is_refused_when_it_is_not_a_date(client):
    for day in ("2026-12-01", "20261201", "1 Dec 2026", " 1 December 2026 "):
        found = get(client, f"/theatre-lists?list_date={day}")
        assert found["count"] == 5 and found["sentence"] == "Looked for: the lists of 1 Dec 2026. Found 5.", day
    for day in ("yesterday", "2026-99-99", "  "):
        b = get(client, f"/theatre-lists?list_date={day}", 422)
        assert b["detail"] == f"{day} is not a date. Write it as 1 Dec 2026 or 2026-12-01. Nothing was looked up."
    assert get(client, "/theatre-lists?list_date=")["count"] == 5


def test_each_list_measured_as_the_scenarios_say(client):
    want = {"THL-4101": ["ready", "ready", "ready"], "THL-4102": ["ready", "not ready"], "THL-4103": ["ready", "not ready"],
            "THL-4104": ["not ready", "ready"], "THL-4105": ["cannot tell", "ready"]}
    for list_id, standings in want.items():
        w = worked(client, list_id)
        assert [r["standing"] for r in w["rows"]] == standings, list_id
        assert w["standing_by_item"] == {r["item"]: r["standing"] for r in w["rows"]}
        assert w["day_of_the_check"] == "30 Nov 2026" and w["list_date_written_out"] == "1 Dec 2026" and w["days_to_the_list"] == 1
    assert worked(client, "THL-4101")["heading"] == (
        "THL-4101: Theatre 1, morning list of 1 Dec 2026; lead surgeon PRC-201 Dr Ansel Varro; 3 cases.")


def test_each_rule_on_its_limit(client):
    first = worked(client, "THL-4101")["rows"][0]
    pre = first["facts"]["rule_measures"][1]
    assert pre["standing"] == "met" and pre["facts"]["days_before"] == 84
    assert "A pre-assessment exactly 84 days before the day of the list meets the rule." in pre["sentence"]
    late = worked(client, "THL-4103")["rows"][1]["facts"]["rule_measures"][1]
    assert late["standing"] == "not met" and late["facts"]["days_before"] == 85
    assert late["sentence"] == ("The pre-assessment of 7 Sep 2026 by PRC-249 Esme Torvald gives fit for the procedure, 85 days "
                                "before the day of the list, more than the 84 days the rule allows.")
    unsigned = worked(client, "THL-4102")["rows"][1]
    assert rules_of(unsigned) == {"TR-1": "not met", "TR-2": "met", "TR-3": "met"}
    assert "is printed, not signed. A form that is not signed does not meet the rule." in unsigned["sentence"]
    implant = worked(client, "THL-4104")["rows"][0]
    assert rules_of(implant)["TR-3"] == "not met" and implant["facts"]["rule_measures"][2]["facts"]["missing"] == ["hip implant set, size 3"]
    assert 'The store\'s note of 29 Nov 2026 at 16:00 says: "Hip implant set, size 3, is on order; delivery is expected on 2 Dec 2026."' \
        in implant["sentence"]
    silent = worked(client, "THL-4105")["rows"][0]
    assert rules_of(silent) == {"TR-1": "met", "TR-2": "met", "TR-3": "cannot tell"}
    assert "The case does not say what equipment it needs, so the rule cannot be checked." in silent["sentence"]
    assert "The case needs no equipment." in worked(client, "THL-4101")["rows"][1]["sentence"]


def test_a_list_not_held_is_a_404_that_writes_out_the_id(client):
    for path in ("/theatre-lists/THL-4199/readiness", "/theatre-lists/THL-4199/readiness-checks"):
        b = get(client, path, 404)
        assert b["detail"] == ("No theatre list with id THL-4199. The inpatient system holds no theatre list with that id. "
                               "Nothing else was looked up and nothing was saved.")
    body = {"rows": [{"item": "Case 1", "what_the_records_show": "x", "mark": "ready"}],
            "proposal": "for the theatre manager, every case ready"}
    assert post(client, "/theatre-lists/THL-4199/readiness-checks", body, 404)["applied"] is False


def test_a_save_is_a_draft_with_versions_and_refuses_a_word_it_does_not_hold(client, store):
    body = {"rows": [{"item": "Case 1", "what_the_records_show": "Ready.", "source": "the consent form", "mark": "Ready."}],
            "proposal": "Proposal: for the theatre manager, every case ready.", "summary": "One line."}
    first = post(client, "/theatre-lists/thl-4101/readiness-checks", body)
    assert first["applied"] is True and first["kind"] == "draft" and first["list_id"] == "THL-4101"
    assert first["draft"]["version"] == 1 and first["draft"]["rows"][0]["mark"] == "ready"
    assert first["draft"]["proposal"] == "for the theatre manager, every case ready"
    assert post(client, "/theatre-lists/THL-4101/readiness-checks", body)["draft"]["version"] == 2
    assert get(client, "/theatre-lists/THL-4101/readiness-checks")["count"] == 2
    assert get(client, "/theatre-lists/THL-4101/readiness")["drafts_on_file"] == {"theatre_readiness_checks": 2}
    post(client, "/theatre-lists/THL-4101/readiness-checks", {**body, "proposal": "cancel the case"}, 422)
    post(client, "/theatre-lists/THL-4101/readiness-checks", {**body, "rows": [{**body["rows"][0], "mark": "green"}]}, 422)
    post(client, "/theatre-lists/THL-4101/readiness-checks", {**body, "rows": []}, 422)
    assert get(client, "/theatre-lists/THL-4101/readiness-checks")["count"] == 2
    assert client.post("/admin/reset/inpatient", headers=H).json()["put_back"] == ["ip_theatre_lists"]
    assert store.data == build_all(TODAY_D)


def test_the_scenarios_section_holds_every_case():
    text = (ROOT / "scenarios" / "inpatient-theatre.md").read_text(encoding="utf-8")
    for case in LISTS + ["THL-4199", "TR-1", "TR-2", "TR-3", "TR-4", "84 days", "85 days", "hip implant set, size 3"]:
        assert case in text, case

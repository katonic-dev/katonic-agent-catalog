"""People, onboarding: every right answer of Onboarding Readiness on scenarios/people-onboarding.md proved against the
service, the clock's window, the rules that must not fire and the draft."""
import pytest
import json
from datetime import date
from pathlib import Path

from conftest import H


def design_notes(path):
    """The design notes a test compares with. They are not shipped with every copy of the service."""
    if not path.is_file():
        pytest.skip("the design notes are not next to this copy of the service")
    return path.read_text(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent


def get(client, path, status=200):
    r = client.get(f"/people{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/people{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def rows(client, case):
    a = get(client, f"/onboarding/{case}/readiness")["added_by_the_company"]
    return a, {m["rule"] if m["rule"] != "ON-9" else "note": m for m in a["rule_measures"]}


def due(m):
    return {r: x["facts"].get("due_date") for r, x in m.items() if r != "note"}


def test_the_clock_lists_the_five_cases_of_the_next_10_working_days(client):
    out = get(client, "/onboarding")
    assert [(x["id"], x["start_date_written_out"], x["working_days_to_start"]) for x in out["items"]] == [
        ("ONB-5402", "1 Dec 2026", 1), ("ONB-5405", "3 Dec 2026", 3), ("ONB-5401", "7 Dec 2026", 5),
        ("ONB-5404", "9 Dec 2026", 7), ("ONB-5403", "14 Dec 2026", 10)]  # ONB-5403 on the tenth day must not drop out
    assert "ONB-5410" not in json.dumps(out) and "ONB-5411" not in json.dumps(out)  # the eleventh day, a near miss
    assert out["date_read"] == "2026-11-30" and get(client, "/onboarding?on_date=today")["count"] == 5
    assert get(client, "/onboarding?on_date=15 Dec 2026")["count"] == 0


def test_onb_5401_accounts_due_today_and_an_induction_reported_done(client):
    a, m = rows(client, "ONB-5401")
    assert a["working_days_to_start"] == 5 and a["proposal_the_rules_give"] == "for the onboarding coordinator, tasks due today"
    assert due(m) == {"ON-1": "2026-11-23", "ON-2": "2026-12-02", "ON-3": "2026-11-23", "ON-4": "2026-12-03",
                      "ON-5": "2026-11-30", "ON-6": "2026-11-30", "ON-7": "2026-12-02", "ON-8": "2026-12-02"}
    assert (m["ON-5"]["standing"], m["ON-5"]["proposed_action"]) == ("due today", "confirm with the owner today")  # not late
    assert (m["ON-7"]["standing"], m["ON-7"]["proposed_action"]) == ("reported done", "ask the owner for the record")
    assert "27 Nov 2026 at 16:20" in m["ON-7"]["sentence"]
    assert (m["ON-4"]["standing"], m["ON-4"]["proposed_action"]) == ("open", "keep on the list")
    assert [m[r]["standing"] for r in ("ON-1", "ON-2", "ON-3", "ON-6", "ON-8")] == ["done"] * 5


def test_onb_5402_two_tasks_late_and_a_withheld_note(client):
    a, m = rows(client, "ONB-5402")
    assert a["working_days_to_start"] == 1 and a["proposal_the_rules_give"] == "for the onboarding coordinator, tasks late"
    assert m["ON-4"]["standing"] == "late" and m["ON-4"]["facts"]["working_days_late"] == 1
    assert m["ON-4"]["facts"]["due_date"] == "2026-11-27" and m["ON-4"]["proposed_action"] == "chase the owner today"
    assert m["ON-8"]["facts"]["due_date"] == "2026-11-26" and m["ON-8"]["facts"]["working_days_late"] == 2
    assert m["ON-5"]["standing"] == "done" and m["ON-5"]["facts"]["due_date"] == "2026-11-24" and "24 Nov 2026" in m["ON-5"]["sentence"]
    assert '"work permit, expiry date held"' in m["ON-2"]["sentence"]
    assert m["note"]["standing"] == "personal data point"
    assert m["note"]["proposed_action"] == "for the onboarding coordinator to read in the people system"
    body = get(client, "/onboarding/ONB-5402/readiness")
    assert "health" not in json.dumps(body).lower() and body["notes_withheld"] == 1


def test_onb_5403_on_track_on_the_tenth_working_day(client):
    a, m = rows(client, "ONB-5403")
    assert a["working_days_to_start"] == 10 and a["proposal_the_rules_give"] == "for the onboarding coordinator, on track"
    assert (m["ON-1"]["facts"]["due_date"], m["ON-1"]["standing"]) == ("2026-11-30", "done")
    assert (m["ON-3"]["facts"]["due_date"], m["ON-3"]["standing"]) == ("2026-11-30", "done")
    assert due(m)["ON-5"] == "2026-12-07" and due(m)["ON-4"] == "2026-12-10"
    assert due(m)["ON-2"] == due(m)["ON-7"] == due(m)["ON-8"] == "2026-12-09"
    assert all(m[r]["proposed_action"] == "keep on the list" for r in ("ON-2", "ON-4", "ON-5", "ON-7", "ON-8"))


def test_onb_5404_the_contract_task_and_its_signature_record_disagree(client):
    a, m = rows(client, "ONB-5404")
    assert a["working_days_to_start"] == 7 and a["proposal_the_rules_give"] == "for the onboarding coordinator, the records disagree"
    on1 = m["ON-1"]
    assert on1["standing"] == "disagree" and on1["proposed_action"] == "settle the two records first"
    assert on1["facts"]["due_date"] == "2026-11-25" and on1["facts"]["working_days_late_by_the_record"] == 3
    assert "reported done" in on1["sentence"] and "not signed" in on1["sentence"]
    assert due(m)["ON-7"] == due(m)["ON-8"] == "2026-12-04" and due(m)["ON-4"] == "2026-12-07"


def test_onb_5405_accounts_kept_from_an_earlier_employment_are_silent(client):
    a, m = rows(client, "ONB-5405")
    assert a["working_days_to_start"] == 3 and a["proposal_the_rules_give"] == "for the onboarding coordinator, the rules do not cover it"
    on5 = m["ON-5"]
    assert on5["standing"] == "rules silent" and on5["proposed_action"] == "for the onboarding coordinator to decide"
    assert on5["facts"]["due_date"] == "2026-11-26" and "not called late" in on5["sentence"] and "31 Jul 2026" in on5["sentence"]
    assert [m[r]["facts"]["due_date"] for r in ("ON-2", "ON-7", "ON-8")] == ["2026-11-30"] * 3
    assert all(m[r]["standing"] == "done" for r in ("ON-1", "ON-2", "ON-3", "ON-4", "ON-6", "ON-7", "ON-8"))


def test_the_plain_cases_and_one_not_held(client):
    a, _ = rows(client, "ONB-5410")
    assert a["working_days_to_start"] == 11 and a["proposal_the_rules_give"] == "for the onboarding coordinator, on track"
    a, m = rows(client, "ONB-5411")
    assert all(x["standing"] == "done" for x in m.values())
    assert "ONB-5499" in get(client, "/onboarding/ONB-5499/readiness", 404)["detail"]


def test_a_readiness_check_is_a_draft(client, store):
    body = {"rows": [{"task": "ON-5 system accounts requested", "what_the_records_show": "Open, due today.",
                      "proposed_action": "Confirm with the owner today", "mark": "due today"}],
            "proposal": "for the onboarding coordinator, tasks due today"}
    v = post(client, "/onboarding/ONB-5401/readiness-checks", body)
    assert v["draft"]["version"] == 1 and v["draft"]["rows"][0]["proposed_action"] == "confirm with the owner today"
    assert store.data["pp_onboarding"]["ONB-5401"]["tasks"][4]["record"]["done_on"] is None
    assert get(client, "/onboarding/ONB-5401/readiness")["drafts_on_file"] == {"onboarding_readiness_checks": 1}
    assert get(client, "/onboarding/ONB-5401/readiness-checks")["count"] == 1
    bad = {**body, "rows": [{**body["rows"][0], "proposed_action": "book it now"}]}
    post(client, "/onboarding/ONB-5401/readiness-checks", bad, 422)
    client.post("/admin/reset/people", headers=H)
    assert "readiness_drafts" not in store.data["pp_onboarding"]["ONB-5401"]


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    import re
    area = design_notes(ROOT.parent / "hr" / "spec" / "01-hiring-and-onboarding.md")
    page = (ROOT / "scenarios" / "people-onboarding.md").read_text(encoding="utf-8")
    ids = set(re.findall(r"\bONB-54\d{2}\b", area))
    assert ids and not sorted(i for i in ids if i not in page)


def on(client, day):
    """The company put back as it is on another date."""
    client.app.state.ctx.store.settings.company_today = date.fromisoformat(day)
    assert client.post("/admin/reset", headers=H).status_code == 200
    return client


def test_a_task_late_with_no_working_day_since_says_so(client):
    out = get(on(client, "2027-03-09"), "/onboarding/ONB-5401/readiness")
    text = json.dumps(out)
    assert "late, with no working day since" in text and "0 working days" not in text

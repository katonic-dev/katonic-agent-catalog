"""The operations system's plain reads for a reader of a shift log: the shift log as held, a search of the installation's
records by words, and a read of named records as held. The handover read of a shift log has its tests in test_checks.py."""
from conftest import H

SHIFT_LOGS = [f"SHL-{n}" for n in range(1301, 1310)]


def test_a_shift_log_is_read_as_held_with_nothing_worked_out(client):
    r = client.get("/operations/shift-logs/SHL-1306", headers=H).json()
    assert r["id"] == "SHL-1306" and r["permits_live"] == ["PTW-4123"] and r["overrides_in_force"] == ["SOV-1242"]
    assert r["supervisor_note"] == "PTW-4123 was handed back at 17:40 with the new gasket fitted and the flange boxed up."
    assert "added_by_the_company" not in r and not [k for k in r if k.endswith("_drafts") or k == "drafts_on_file"]
    case = client.get("/operations/shift-logs/SHL-1306/handover", headers=H).json()
    assert {k: v for k, v in case.items() if k not in ("added_by_the_company", "drafts_on_file")} == r
    missing = client.get("/operations/shift-logs/SHL-1399", headers=H)
    assert missing.status_code == 404 and "SHL-1399" in missing.json()["detail"] and "nothing was saved" in missing.json()["detail"]


def test_every_shift_log_names_records_the_system_holds(client):
    for sid in SHIFT_LOGS:
        log = client.get(f"/operations/shift-logs/{sid}", headers=H).json()
        named = log["permits_live"] + log["overrides_in_force"] + [e["incident_report"] for e in log["events"] if e["incident_report"]]
        read = client.get("/operations/installation-records/read", params={"ids": ", ".join(named + [sid])}, headers=H).json()
        assert read["not_held"] == [] and [i["id"] for i in read["items"]] == named + [sid]


def test_the_new_shift_logs_keep_to_the_rules_as_the_scenarios_give_them(client):
    want = {
        "SHL-1305": "for the incoming supervisor, everything carried over in order",
        "SHL-1306": "for the incoming supervisor, everything carried over in order",
        "SHL-1307": "for the incoming supervisor, items to act on at the start of the shift",
        "SHL-1308": "for the incoming supervisor, everything carried over in order",
        "SHL-1309": "for the incoming supervisor, everything carried over in order",
    }
    for sid, proposal in want.items():
        w = client.get(f"/operations/shift-logs/{sid}/handover", headers=H).json()["added_by_the_company"]
        assert w["proposal_the_rules_give"] == proposal, sid
    w = client.get("/operations/shift-logs/SHL-1307/handover", headers=H).json()["added_by_the_company"]
    assert [m["standing"] for m in w["rule_measures"]] == ["on target", "no report", "no report"]


def test_a_search_finds_records_by_every_word_and_by_the_number_of_a_tag(client):
    def found(q):
        return [i["id"] for i in client.get("/operations/installation-records/search", params={"q": q}, headers=H).json()["items"]]

    assert found("closed drain drum") == ["SOV-1232", "MOC-3103", "IR-9104"]
    assert found("the closed drain drum") == found("closed drain drum")
    assert found("2207") == ["SOV-1232"] and found("LSHH-2207") == ["SOV-1232"]
    assert "IR-9103" in found("P-201") and "PTW-4102" in found("P-201")
    none = client.get("/operations/installation-records/search", params={"q": "helideck lighting"}, headers=H).json()
    assert none["count"] == 0 and none["sentence"] == "No override, change, permit or incident report holds helideck lighting."
    assert client.get("/operations/installation-records/search", params={"q": "the of"}, headers=H).status_code == 422


def test_named_records_are_read_as_held_and_an_id_not_held_is_listed(client):
    r = client.get("/operations/installation-records/read", params={"ids": "SOV-1232 MOC-3103,IR-9103, PER-3006, MOC-3199"},
                   headers=H).json()
    held = {i["id"]: i for i in r["items"]}
    assert list(held) == ["SOV-1232", "MOC-3103", "IR-9103", "PER-3006"] and r["not_held"] == ["MOC-3199"]
    assert held["SOV-1232"]["record"] == "override" and held["SOV-1232"]["held"]["register_id"] == "SOR-1203"
    assert held["SOV-1232"]["held"]["risk_assessment"] is None
    incident = held["IR-9103"]["held"]
    assert incident["title"] == "Gas detected at the export pump seal" and incident["occurred_at"] == "2026-11-22T14:05"
    assert "statements" not in incident and "actions" not in incident
    assert held["MOC-3103"]["held"]["title"] == "Temporary bypass of the low-level trip on the closed drain drum"
    assert r["sentence"] == "Read 4 records. Not held: MOC-3199."
    too_many = ", ".join(f"PTW-{4000 + n}" for n in range(41))
    assert client.get("/operations/installation-records/read", params={"ids": too_many}, headers=H).status_code == 422


def test_a_handover_keeps_a_readers_findings_and_a_save_without_them_as_before(client):
    path = "/operations/shift-logs/SHL-1305/handover"
    w = client.get(path, headers=H).json()["added_by_the_company"]
    rows = [{"check": m["item"], "what_the_records_show": m["sentence"], "rule": m["rule"], "source": m["source"],
             "mark": m["standing"]} for m in w["rule_measures"]]
    old = client.post(path + "/drafts", headers=H, json={"rows": rows, "proposal": w["proposal_the_rules_give"]}).json()
    assert old["applied"] is True and "findings" not in old["draft"]
    finding = {"record": "IR-9101", "quote": "Spanner dropped from the pipe rack walkway", "mark": "To look at",
               "finding": "The report the event names is about a dropped spanner, not the oil at P-201."}
    new = client.post(path + "/drafts", headers=H, json={"rows": rows, "proposal": "for the incoming supervisor, findings in "
                                                         "the words to look at", "findings": [finding]}).json()
    assert new["draft"]["version"] == 2 and new["draft"]["findings"] == [dict(finding, mark="to look at")]
    assert client.post(path + "/drafts", headers=H, json={"rows": rows, "proposal": w["proposal_the_rules_give"],
                                                         "findings": [dict(finding, mark="safe")]}).status_code == 422
    assert client.get(path + "/drafts", headers=H).json()["count"] == 2

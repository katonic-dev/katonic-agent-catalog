"""The inpatient system's nursing shifts: the rules NH-1 to NH-5, the handover read of each shift, the plain reads of a
shift and of named records, the search, the saved handovers and the refusals. Every right answer of
scenarios/inpatient-handover.md proved against the service."""
from datetime import date
from pathlib import Path

from health_demo.seed import build_all
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
ROOT = Path(__file__).resolve().parent.parent
CASES = ["NSH-7401", "NSH-7402", "NSH-7403", "NSH-7404", "NSH-7405", "NSH-7406", "NSH-7407", "NSH-7408"]
SILENT = "for the incoming nurse, the handover rules are silent"
OPEN = "for the incoming nurse, items open at the start of the shift"
ORDER = "for the incoming nurse, everything recorded in order"


def get(client, path, status=200, **params):
    r = client.get(f"/inpatient{path}", headers=H, params=params)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/inpatient{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def worked(client, sid):
    return get(client, f"/nursing-shifts/{sid}/handover")["added_by_the_organisation"]


def marks(client, sid):
    return [(m["rule"], m["standing"]) for m in worked(client, sid)["rule_measures"]]


def test_the_rules(client):
    assert [r["id"] for r in get(client, "/nursing-handover-rules")["items"]] == ["NH-1", "NH-2", "NH-3", "NH-4", "NH-5"]


def test_each_shift_measured_and_proposed_as_the_scenarios_say(client):
    assert marks(client, "NSH-7401") == [("NH-1", "recorded")] * 3 + [("NH-2", "below trigger")] + [("NH-3", "given")] * 3 + \
        [("NH-4", "acknowledged"), ("NH-5", "checked")]
    assert marks(client, "NSH-7402") == [("NH-1", "recorded"), ("NH-1", "recorded"), ("NH-1", "set missed"),
                                         ("NH-2", "at trigger"), ("NH-3", "given"), ("NH-3", "reason recorded"),
                                         ("NH-3", "given"), ("NH-3", "no record"), ("NH-4", "acknowledged"),
                                         ("NH-4", "unacknowledged"), ("NH-5", "checked")]
    assert marks(client, "NSH-7408")[0] == ("NH-1", "rules silent")
    want = {"NSH-7401": ORDER, "NSH-7402": OPEN, "NSH-7403": ORDER, "NSH-7404": ORDER, "NSH-7405": ORDER, "NSH-7406": ORDER,
            "NSH-7407": ORDER, "NSH-7408": SILENT}
    assert {sid: worked(client, sid)["proposal_the_rules_give"] for sid in CASES} == want


def test_the_limits_fall_one_way(client):
    rows = worked(client, "NSH-7401")["rule_measures"]
    assert rows[1]["sentence"] == ("The observation set due on 30 Nov 2026 at 00:00, every 4 hours by the chart, was recorded "
                                   "at 01:00 by PRC-246 Tamsin Rook, early warning score 1. A set recorded exactly 60 minutes "
                                   "from its due time counts.")
    score = worked(client, "NSH-7402")["rule_measures"][3]
    assert score["sentence"] == ("The highest early warning score of the shift is 5, recorded at 12:05, at or above the "
                                 "trigger of 5. A score of exactly 5 is at the trigger.")


def test_the_sentences_of_the_open_items(client):
    rows = {(m["rule"], m["item"]): m["sentence"] for m in worked(client, "NSH-7402")["rule_measures"]}
    assert rows[("NH-1", "observations due at 16:00")] == ("The observation set due on 29 Nov 2026 at 16:00, every 4 hours by "
                                                           "the chart, is not recorded within 60 minutes of that time.")
    assert rows[("NH-3", "Clorvane 1 g due at 18:00")] == ("Clorvane 1 g into a vein, due at 18:00, has no administration and "
                                                           "no reason recorded.")
    assert rows[("NH-4", "order of 14:10")] == ('"Oxygen to keep the saturation from 94 to 98 percent.", written by PRC-252 '
                                                "Dr Tobin Ashgrove at 14:10, is not acknowledged by a nurse.")
    assert rows[("NH-3", "Duravent inhaler two puffs due at 08:00")].endswith('with the reason recorded: "Refused by the '
                                                                              'patient."')


def test_a_removed_device_has_no_row_and_a_device_still_on_the_chart_has_one(client):
    items = [m["item"] for m in worked(client, "NSH-7406")["rule_measures"] if m["rule"] == "NH-5"]
    assert items == ["peripheral cannula, right forearm"]
    items = [m["item"] for m in worked(client, "NSH-7403")["rule_measures"] if m["rule"] == "NH-5"]
    assert items == ["urinary catheter, urethral", "peripheral cannula, left arm"]


def test_the_records_that_may_disagree_are_the_catheter_of_nsh_7403_alone(client):
    """A device on the chart at the end of the shift whose last check comes before an order of the shift, written after
    it, whose words name the device. The wound drain of NSH-7406 was removed and is off the chart, so it gives none."""
    got = {sid: worked(client, sid)["records_that_may_disagree"] for sid in CASES}
    assert {sid: len(x) for sid, x in got.items()} == {sid: int(sid == "NSH-7403") for sid in CASES}
    assert got["NSH-7403"] == [{
        "device": "urinary catheter", "site": "urethral", "named_by": "catheter", "last_check_at": "2026-11-29T08:00",
        "order_written_at": "2026-11-29T10:10", "order_by": "PRC-210",
        "order": "Remove the urinary catheter and start a trial without catheter.",
        "sentence": "The urinary catheter (urethral) is in place on the chart at the end of the shift, last checked at "
                    "08:00, and the order of 10:10 by PRC-210 Dr Eda Vantreck, written after that check, names the "
                    "catheter: \"Remove the urinary catheter and start a trial without catheter.\""}]


def test_the_lines_from_the_records(client):
    w = worked(client, "NSH-7405")
    assert w["headline"] == ("NSH-7405: PAT-1122 Winifred Galloway, Heron Ward (WRD-32), bed BED-3203, the night shift, 29 Nov "
                             "2026 at 19:00 to 30 Nov 2026 at 07:00.")
    assert w["identification"][0] == "PAT-1122 Winifred Galloway, aged 84, Heron Ward (WRD-32), bed BED-3203."
    assert w["background"][0] == "Admitted on 18 Nov 2026 for a fall at home." and "safeguarding flag" in w["background"][1]
    assert worked(client, "NSH-7402")["transfer"][0] == ("Off the ward from 14:45 to 15:20, to the imaging department for a "
                                                         "chest X-ray.")


def test_the_plain_read_is_the_shift_as_held_and_the_handover_read_adds_only_the_measures(client):
    for sid in CASES:
        held = get(client, f"/nursing-shifts/{sid}")
        case = get(client, f"/nursing-shifts/{sid}/handover")
        assert "added_by_the_organisation" not in held and "drafts_on_file" not in held
        assert {k: v for k, v in case.items() if k not in ("added_by_the_organisation", "drafts_on_file")} == held
        assert get(client, "/ward-records/read", ids=sid)["items"][0]["held"] == {k: v for k, v in held.items()
                                                                                 if k != "demo_data"}


def test_a_shift_not_held_is_a_404(client):
    for path in ("/nursing-shifts/NSH-7499", "/nursing-shifts/NSH-7499/handover", "/nursing-shifts/NSH-7499/handovers"):
        b = get(client, path, 404)
        assert b["detail"] == ("No nursing shift with id NSH-7499. The inpatient system holds no nursing shift with that id. "
                               "Nothing else was looked up and nothing was saved.")


def test_the_read_of_named_records_gives_each_kind_and_lists_what_is_not_held(client):
    b = get(client, "/ward-records/read", ids="nsh-7405, PAT-1122 ENC-7102,PRC-214, INC-9113, INC-9199, NSH-7405")
    assert [(i["id"], i["record"]) for i in b["items"]] == [("NSH-7405", "nursing shift"), ("PAT-1122", "patient"),
                                                            ("ENC-7102", "encounter"), ("PRC-214", "practitioner"),
                                                            ("INC-9113", "incident report")]
    assert b["not_held"] == ["INC-9199"] and b["sentence"] == "Read 5 records. Not held: INC-9199."
    patient = b["items"][1]["held"]
    assert set(patient) == {"id", "name", "date_of_birth", "flag_kind", "flag_reason"} and patient["flag_kind"] == "safeguarding"
    incident = b["items"][4]["held"]
    assert incident["patient_id"] == "PAT-1182" and incident["category"] == "fall" and "harm_by_reporter" not in incident
    assert not [k for k in b["items"][2]["held"] if k.endswith("_drafts")]
    r = client.get("/inpatient/ward-records/read", headers=H, params={"ids": ", ".join(f"NSH-{n}" for n in range(1, 42))})
    assert r.status_code == 422 and "Nothing was read." in r.json()["detail"]


def test_the_search_finds_by_id_by_number_and_by_words(client):
    b = get(client, "/ward-records/search", q="PAT-1122")
    assert [i["id"] for i in b["items"]] == ["NSH-7405"] and b["sentence"] == "Found 1 record holding pat-1122."
    assert [i["id"] for i in get(client, "/ward-records/search", q="1122")["items"]] == ["NSH-7405"]
    assert [i["id"] for i in get(client, "/ward-records/search", q="PAT-1122 fall")["items"]] == []
    falls = get(client, "/ward-records/search", q="fall WRD-32")["items"]
    assert {i["id"] for i in falls} == {"INC-9103", "INC-9113", "INC-9114"} and {i["record"] for i in falls} == {"incident report"}
    r = client.get("/inpatient/ward-records/search", headers=H, params={"q": "the of"})
    assert r.status_code == 422


def test_a_save_is_a_draft_with_versions_and_refuses_a_word_it_does_not_hold(client, store):
    row = {"check": "observations", "what_the_records_show": "No observation frequency is on the chart.", "rule": "NH-1",
           "mark": "rules silent"}
    plain = {"rows": [row], "proposal": "Proposal: For the incoming nurse, the handover rules are silent.", "drafted_by": "t"}
    first = post(client, "/nursing-shifts/NSH-7408/handovers", plain)
    assert first["applied"] is True and first["draft"]["version"] == 1 and first["draft"]["proposal"] == SILENT
    assert "findings" not in first["draft"] and "sections" not in first["draft"]
    assert first["message"] == ("Version 1 of the nursing shift handover is saved on NSH-7408 as a draft. Nothing was changed: "
                                "no order, chart or administration record.")
    full = dict(plain, findings=[{"record": "NSH-7408", "quote": "walked him", "mark": "nothing to raise",
                                  "finding": "Raises nothing.", "section": "situation"}],
                sections={"identification": ["a line"], "recommendation": ["another"]})
    second = post(client, "/nursing-shifts/NSH-7408/handovers", full)
    assert second["draft"]["version"] == 2 and second["draft"]["findings"][0]["section"] == "situation"
    assert second["draft"]["sections"]["identification"] == ["a line"] and second["draft"]["sections"]["transfer"] == []
    listed = get(client, "/nursing-shifts/NSH-7408/handovers")
    assert listed["count"] == 2 and listed["sentence"] == "2 saved handovers on NSH-7408."
    assert get(client, "/nursing-shifts/NSH-7408/handover")["drafts_on_file"] == {"nursing_handovers": 2}
    post(client, "/nursing-shifts/NSH-7408/handovers", dict(plain, proposal="approved"), 422)
    post(client, "/nursing-shifts/NSH-7408/handovers", {"rows": [dict(row, mark="fine")], "proposal": SILENT}, 422)
    post(client, "/nursing-shifts/NSH-7408/handovers", {"rows": [], "proposal": SILENT}, 422)
    bad = dict(plain, findings=[{"record": "NSH-7408", "quote": "x", "mark": "approved", "finding": "y"}])
    post(client, "/nursing-shifts/NSH-7408/handovers", bad, 422)
    post(client, "/nursing-shifts/NSH-7499/handovers", plain, 404)
    assert get(client, "/nursing-shifts/NSH-7408/handovers")["count"] == 2
    client.post("/admin/reset/inpatient", headers=H)
    assert store.data == build_all(TODAY_D)


def test_the_saves_change_nothing_but_the_drafts(client):
    before = get(client, "/nursing-shifts/NSH-7402")
    post(client, "/nursing-shifts/NSH-7402/handovers", {"rows": [{"check": "c", "what_the_records_show": "w", "rule": "NH-1",
                                                                   "mark": "set missed"}], "proposal": OPEN})
    assert get(client, "/nursing-shifts/NSH-7402") == before


def test_every_case_is_in_the_scenarios_file():
    text = (ROOT / "scenarios" / "inpatient-handover.md").read_text(encoding="utf-8")
    for cid in CASES + ["NSH-7499", "NH-1", "NH-2", "NH-3", "NH-4", "NH-5"]:
        assert cid in text, cid
    for words in (SILENT, OPEN, ORDER, "for the incoming nurse, findings in the words to look at"):
        assert words in text, words

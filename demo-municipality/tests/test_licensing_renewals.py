"""The licensing system, part 4: licences and the renewal rules. Every right answer of scenarios/licensing-renewals.md
proved against the service, and every refusal."""
import copy
from pathlib import Path

from municipality_demo.systems.licensing_renewals import read_month
from conftest import H, TODAY

SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "licensing-renewals.md"
LAPSED = "the licence has lapsed, for the licensing officer"


def get(client, path, status=200):
    r = client.get(f"/licensing{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/licensing{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def month(client, m):
    b = get(client, f"/licence-renewals?month={m}")
    return b, {r["id"]: r["added_by_the_authority"] for r in b["items"]}


def test_the_rules_and_the_actions(client):
    b = get(client, "/renewal-rules")
    assert [r["id"] for r in b["items"]] == [f"RN-{n}" for n in range(1, 8)]
    assert b["grace_period_working_days"] == 10 and b["late_fee_usd"] == 50
    assert b["actions"][0] == {"action": LAPSED, "rule": "RN-3"} and b["actions"][-1]["action"] == "renewal in hand"


def test_december_2026_has_eight_licences_each_with_its_action(client):
    b, rows = month(client, "December 2026")
    assert list(rows) == [f"LIC-520{n}" for n in range(1, 9)]
    assert b["month"] == "December 2026" and b["records_to_settle_first"] == ["LIC-5202"]
    assert {k: v["action_worked_out"] for k, v in rows.items()} == {
        "LIC-5201": "ask for the outstanding conditions", "LIC-5202": "records disagree", "LIC-5203": "book an inspection",
        "LIC-5204": "send a renewal reminder", "LIC-5205": "ask for the money owed", "LIC-5206": LAPSED,
        "LIC-5207": "send a late reminder, in the grace period", "LIC-5208": "renewal in hand"}
    assert {k: v["grace_period_last_day_written_out"] for k, v in rows.items()} == {
        "LIC-5201": "18 Dec 2026", "LIC-5202": "29 Dec 2026", "LIC-5203": "23 Dec 2026", "LIC-5204": "4 Jan 2027",
        "LIC-5205": "1 Jan 2027", "LIC-5206": "13 Nov 2026", "LIC-5207": "30 Nov 2026", "LIC-5208": "14 Jan 2027"}
    assert "LIC-5209" not in rows and "LIC-5240" not in rows


def test_the_figures_of_each_december_licence(client):
    _, rows = month(client, "2026-12")
    assert rows["LIC-5201"]["last_day_to_renew_written_out"] == "4 Dec 2026"
    cond = rows["LIC-5201"]["conditions_measured"][0]
    assert (cond["standing"], cond["record_id"], cond["outstanding_since_written_out"]) == ("outstanding", "FND-5511", "27 Nov 2026")
    assert rows["LIC-5202"]["holder_and_owner_match"] is False and rows["LIC-5202"]["registry_owner"]["id"] == "RES-3133"
    assert ("The licence names the holder RES-3115 Bram Ostler; the registry names the owner RES-3133 Juno Ostler of BUS-2115."
            in rows["LIC-5202"]["what_the_records_show"])
    assert rows["LIC-5203"]["inspection_needed_before_expiry"] is True
    assert rows["LIC-5203"]["inspection_window_starts"] == "2025-12-09"
    assert rows["LIC-5203"]["last_food_inspection"]["inspected_written_out"] == "2 Dec 2025"
    assert rows["LIC-5205"]["money_owed"][0]["days_past_due"] == 61
    assert (rows["LIC-5206"]["lapsed"], rows["LIC-5206"]["lapsed_from_written_out"]) == (True, "14 Nov 2026")
    assert (rows["LIC-5207"]["lapsed"], rows["LIC-5207"]["in_the_grace_period"]) == (False, True)
    assert "(Charter Day, 16 Nov 2026, not counted)" in rows["LIC-5207"]["what_the_records_show"]
    assert rows["LIC-5208"]["expires_written_out"] == "31 Dec 2026" and rows["LIC-5208"]["holder_name"] == "Ada Penrose"


def test_january_2027(client):
    b, rows = month(client, "January 2027")
    assert list(rows) == ["LIC-5206", "LIC-5207", "LIC-5209", "LIC-5210"] and b["records_to_settle_first"] == []
    assert rows["LIC-5209"]["action_worked_out"] == "renewal in hand"
    assert rows["LIC-5209"]["grace_period_last_day_written_out"] == "15 Jan 2027"
    assert rows["LIC-5210"]["action_worked_out"] == "send a renewal reminder"
    assert rows["LIC-5210"]["grace_period_last_day_written_out"] == "12 Feb 2027"


def test_the_march_licences_are_on_neither_list_and_a_month_without_licences_is_empty(client, store):
    for m in ("December 2026", "January 2027"):
        assert not {"LIC-5211", "LIC-5212", "LIC-5213", "LIC-5214"} & set(month(client, m)[1])
    for lid in ("LIC-5206", "LIC-5207"):
        store.data["lc_licences"][lid]["lapse_recorded_on"] = TODAY
    empty = get(client, "/licence-renewals?month=2027-06")
    assert empty["count"] == 0 and empty["sentence"] == "No licence expires in June 2027, and none is expired and not renewed."


def test_one_licence_by_hand(client):
    one = get(client, "/licence-renewals/lic-5203")
    assert one["id"] == "LIC-5203" and one["added_by_the_authority"]["action_worked_out"] == "book an inspection"
    assert get(client, "/licences/LIC-5240")["status"] == "revoked"


def test_a_licence_not_held_is_a_404_that_writes_out_the_id(client):
    for path in ("/licence-renewals/LIC-5299", "/licences/LIC-5299"):
        assert get(client, path, 404)["detail"] == ("No licence with id LIC-5299. The licensing system holds no licence with "
                                                    "that id. Nothing else was looked up and nothing was saved.")
    row = [{"licence": "LIC-5299", "proposed_action": "renewal in hand"}]
    assert post(client, "/renewal-lists", {"licence_id": "LIC-5299", "rows": row,
                                           "proposal": "for the licensing officer, every licence has an action"}, 404)


def test_a_month_the_service_cannot_read_is_refused(client):
    assert get(client, "/licence-renewals?month=someday", 422)["applied"] is False
    assert read_month("Dec 2026") == (2026, 12) and read_month("12/2026") == (2026, 12) and read_month("2026-13") is None


def test_a_grace_period_one_day_past_has_lapsed(client, store):
    store.data["lc_licences"]["LIC-5207"]["expires_on"] = "2026-11-12"
    row = get(client, "/licence-renewals/LIC-5207")["added_by_the_authority"]
    assert row["lapsed"] is True and row["action_worked_out"] == LAPSED


def test_a_renewal_list_is_a_draft_for_a_month_or_one_licence(client, store):
    licences = copy.deepcopy(store.data["lc_licences"])
    rows = [{"licence": "LIC-5202", "holder_and_kind": "RES-3115, food business licence", "expires": "15 Dec 2026",
             "last_day_of_grace": "29 Dec 2026", "what_the_records_show": "The licence and the registry disagree.",
             "proposed_action": "Records Disagree"}]
    saved = post(client, "/renewal-lists", {"month": "December 2026", "rows": rows,
                                            "proposal": "Proposal: for the licensing officer, a record to settle first."})
    assert saved["kind"] == "draft" and saved["month"] == "2026-12" and saved["draft"]["rows"][0]["proposed_action"] == "records disagree"
    assert store.data["lc_licences"] == licences
    assert get(client, "/licence-renewals?month=2026-12")["drafts_on_file"] == {"renewal_lists": 1}
    assert get(client, "/renewal-lists?month=Dec 2026")["count"] == 1
    one = post(client, "/renewal-lists", {"licence_id": "LIC-5203", "rows": [{"licence": "LIC-5203",
                                                                             "proposed_action": "book an inspection"}],
                                          "proposal": "for the licensing officer, every licence has an action"})
    assert one["licence_id"] == "LIC-5203" and get(client, "/renewal-lists?licence_id=LIC-5203")["count"] == 1
    assert get(client, "/licence-renewals/LIC-5203")["drafts_on_file"] == {"renewal_rows": 1}
    for bad in ({"rows": rows, "proposal": "for the licensing officer, a record to settle first"},
                {"month": "December 2026", "rows": [{**rows[0], "proposed_action": "renew it"}],
                 "proposal": "for the licensing officer, a record to settle first"},
                {"month": "December 2026", "rows": rows, "proposal": "record the lapse"}):
        assert post(client, "/renewal-lists", bad, 422)["applied"] is False
    assert get(client, "/renewal-lists?month=2026-12")["count"] == 1


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.startswith("### Licences and renewals")
    for cid in [f"LIC-520{n}" for n in range(1, 10)] + ["LIC-5210", "LIC-5211", "LIC-5214", "LIC-5240", "LIC-5299",
                                                        "December 2026", "January 2027", "LIC-5203 alone"]:
        assert cid in text, cid
    for figure in ("18 Dec 2026", "29 Dec 2026", "23 Dec 2026", "4 Jan 2027", "1 Jan 2027", "13 Nov 2026", "14 Nov 2026",
                   "14 Jan 2027", "15 Jan 2027", "12 Feb 2027", "61 days", "9 Dec 2025", "| # |"):
        assert figure in text, figure


def test_with_no_month_the_list_is_of_the_month_of_the_authority_date(client):
    """The run on the first working day of each month cannot carry its month: it reads the list with none."""
    for path in ("/licence-renewals", "/licence-renewals?month="):
        b = get(client, path)
        assert b["month"] == "November 2026" and b["first_day"] == "2026-11-01" and b["last_day"] == "2026-11-30"
        assert [r["id"] for r in b["items"]] == ["LIC-5206", "LIC-5207"] and b["records_to_settle_first"] == []
        assert b["sentence"].startswith("2 licences for November 2026")
    assert get(client, "/licence-renewals?month=someday", 422)["applied"] is False


def test_a_renewal_list_is_for_a_month_or_a_licence_and_of_licences_held(client):
    every = "for the licensing officer, every licence has an action"
    row = {"licence": "LIC-5201", "proposed_action": "book an inspection"}
    both = post(client, "/renewal-lists", {"month": "2026-12", "licence_id": "LIC-5201", "rows": [row], "proposal": every}, 422)
    assert "send a month or a licence id, not both. Nothing was saved." in both["detail"]
    for where in ({"month": "2026-12"}, {"licence_id": "LIC-5201"}):
        body = {**where, "rows": [{**row, "licence": "LIC-9999"}], "proposal": every}
        said = post(client, "/renewal-lists", body, 422)["detail"]
        assert said == "The renewal list was not saved: LIC-9999 is not a licence the system holds. Nothing was saved."
    assert get(client, "/renewal-lists?month=2026-12")["count"] == get(client, "/renewal-lists?licence_id=LIC-5201")["count"] == 0

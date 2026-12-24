"""The compliance system, its regulatory and returns parts: every right answer of scenarios/compliance-regulatory.md proved
against the service, and every refusal."""
import copy
from datetime import date
from pathlib import Path

import pytest

from operator_demo.seed import build_all
from operator_demo.seed_care import ACK_WORKING_DAYS, FINAL_DAYS
from operator_demo.seed_common import working_days_after
from operator_demo.seed_compliance_quarter import FAULTS, REPAIRED_IN_TIME, _tickets, quarter_of
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
C = "/compliance"
SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios"
WEEK = ["PUB-5706", "PUB-5703", "PUB-5701", "PUB-5702", "PUB-5704"]
RETURNS = ["RET-5501", "RET-5502", "RET-5503", "RET-5504", "RET-5505"]
READ_RETURNS = ["RET-5506", "RET-5507"]   # two outage reports whose notes and change records a reader reads


def get(client, path, status=200):
    r = client.get(f"{C}{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"{C}{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def week(client, since="2026-11-21"):
    return get(client, f"/publications?since={since}")


def note_body(findings=None, proposal="review the obligations the new publications bear on", **extra):
    findings = findings or [{"publication": "PUB-5701", "what_it_says": "The final response is due within 20 days in place of 30.",
                             "obligations": ["OBL-01"], "owner": "Head of Customer Care", "dates": "1 Feb 2027, 65 days after the operator date",
                             "mark": "bears on an obligation"}]
    return {"last_run": "2026-11-21", "findings": findings, "proposal": proposal, **extra}


def rows_for(client, rid, marks=None, extra=()):
    """A draft that fills every item of the return's format, with the marks given."""
    data = get(client, f"/returns/{rid}/data")
    marks = marks or {}
    rows = [{"item": i["item"], "figure_or_text": i["figure_written"] or "-", "working_and_records": i["sentence"],
             "mark": marks.get(i["item"], "filled")} for i in data["items"]]
    rows += [{"item": x, "figure_or_text": "-", "working_and_records": "A record to look at.", "mark": "for the officer"} for x in extra]
    return rows


# ------------------------------------------------------------------ the obligations register

def test_the_register_holds_ten_obligations_with_owners_and_sources(client):
    body = get(client, "/obligations")
    assert [o["id"] for o in body["items"]] == [f"OBL-{n:02d}" for n in range(1, 11)] and body["count"] == 10
    by = {o["id"]: o for o in body["items"]}
    assert by["OBL-01"]["owner"] == "Head of Customer Care" and by["OBL-03"]["owner"] == "Head of Network Operations"
    assert by["OBL-07"]["owner"] == "Privacy Officer" and by["OBL-06"]["regulator"] == "MDPO"
    assert by["OBL-03"]["says"] == ("A major outage is reported within 24 hours of its start. Major: 10,000 lines or more out for 60 "
                                    "minutes or more.")


def test_the_figures_that_must_agree_across_areas_agree(store):
    """OBL-01 and the complaints code, OBL-01 and RF-6, OBL-07 and PP-5, OBL-03 and RF-11."""
    d = store.data
    figures = {f["what"]: f["value"] for f in d["cp_obligations"]["OBL-01"]["figures"]}
    assert figures == {"acknowledgement": ACK_WORKING_DAYS, "final response": FINAL_DAYS} == {"acknowledgement": 2, "final response": 30}
    assert d["cr_code"]["CC-3"]["limit"]["value"] == 2 and d["cr_code"]["CC-4"]["limit"]["value"] == 30
    rf = {i["id"]: i["asks"] for i in d["cp_formats"]["FMT-QOS"]["items"]}
    assert "within 30 days" in rf["RF-6"] and "within 2 working days" in rf["RF-3"]
    assert "30 days" in d["cp_obligations"]["OBL-07"]["says"] and "30 days" in d["cp_privacy_procedure"]["PP-5"]["text"]
    mor = {i["id"]: i["asks"] for i in d["cp_formats"]["FMT-MOR"]["items"]}
    assert "10,000 lines or more" in mor["RF-11"] and "60 minutes or more" in mor["RF-11"] and "24 hours" in mor["RF-12"]
    assert "6 years" in d["cp_obligations"]["OBL-08"]["says"] and d["cp_data_map"]["DM-2"]["retention_months"] == 72


# ------------------------------------------------------------------ publications

def test_the_weeks_run_lists_five_publications_newest_first(client):
    body = week(client)
    assert [p["id"] for p in body["items"]] == WEEK and body["after_the_last_run"] == 4
    added = {p["id"]: p["added_by_the_operator"] for p in body["items"]}
    assert [added[p]["after_the_last_run"] for p in WEEK] == [True, True, True, True, False]
    assert added["PUB-5704"]["against_the_last_run"] == "published on or before the last run" and added["PUB-5704"]["noted"] is True
    assert added["PUB-5704"]["noted_sentence"] == "Noted on 21 Nov 2026 by the compliance officer against OBL-06."
    assert body["window"] == {"first": "2026-10-29", "last": "2026-11-28"}
    assert body["sentence"].startswith("Publications of the 30 days from 29 Oct 2026 to 28 Nov 2026, newest first: 5. Published after "
                                       "the last run of 21 Nov 2026: 4.")
    assert [s["status"] for s in body["source_status"]] == ["read", "read"] and body["regulators_not_read"] == []


def test_each_publication_gives_its_dates_with_the_systems_days(client):
    added = {p["id"]: p["added_by_the_operator"] for p in week(client)["items"]}
    assert [(k["written_out"], k["days_from_the_operator_date"]) for k in added["PUB-5701"]["key_dates"]] == [("1 Feb 2027", 65)]
    assert [(k["written_out"], k["days_from_the_operator_date"]) for k in added["PUB-5702"]["key_dates"]] == [("15 Jan 2027", 48)]
    assert [(k["written_out"], k["days_from_the_operator_date"]) for k in added["PUB-5703"]["key_dates"]] == [("1 Apr 2027", 124)]
    assert added["PUB-5706"]["key_dates"] == [] and added["PUB-5706"]["attachments_sentence"] == "It came with no attachment."
    assert (added["PUB-5701"]["published"]["written_out"], added["PUB-5701"]["published"]["days_from_the_operator_date"]) == ("24 Nov 2026", -4)
    assert "65 days after the operator date" in added["PUB-5701"]["sentence"]


def test_the_texts_hold_what_the_cases_turn_on(client):
    p = {x["id"]: x for x in week(client)["items"]}
    assert (p["PUB-5701"]["reference"], p["PUB-5701"]["kind"]) == ("MCA-C-2026-11", "circular")
    assert "within 20 days of receiving it, in place of 30 days" in p["PUB-5701"]["text"]
    assert "The time for acknowledging a complaint does not change." in p["PUB-5701"]["text"]
    assert (p["PUB-5702"]["reference"], p["PUB-5702"]["kind"]) == ("MCA-CP-2026-04", "consultation paper")
    assert "from 10,000 lines to 5,000 lines" in p["PUB-5702"]["text"] and "No rule changes" in p["PUB-5702"]["text"]
    assert (p["PUB-5703"]["reference"], p["PUB-5703"]["kind"]) == ("MCA-N-2026-08", "notice") and "coverage" in p["PUB-5703"]["text"]
    assert (p["PUB-5704"]["reference"], p["PUB-5704"]["noted_on"]["obligations"]) == ("MDPO-G-2026-09", ["OBL-06"])
    assert (p["PUB-5706"]["reference"], p["PUB-5706"]["attachments"]) == ("MDPO-N-2026-12", [])
    assert "as set out in Annex 2" in p["PUB-5706"]["text"]


def test_older_publications_are_held_and_not_listed(client):
    assert {"PUB-5700", "PUB-5698"}.isdisjoint(p["id"] for p in week(client)["items"])
    old = get(client, "/publications/PUB-5700")
    assert old["added_by_the_operator"]["published"]["days_from_the_operator_date"] == -33 and old["noted_on"]["obligations"] == ["OBL-10"]
    one = get(client, "/publications?since=2026-11-21&publication_id=pub-5701")
    assert [p["id"] for p in one["items"]] == ["PUB-5701"] and one["after_the_last_run"] == 1
    alone = get(client, "/publications?publication_id=PUB-5702")
    assert alone["items"][0]["added_by_the_operator"]["against_the_last_run"] == "the date of the last run was not given"


def test_a_publication_the_system_does_not_hold_is_a_404_that_writes_out_the_id(client):
    for path in ("/publications/PUB-5799", "/publications?since=2026-11-21&publication_id=PUB-5799"):
        body = get(client, path, 404)
        assert "PUB-5799" in body["detail"] and "nothing was saved" in body["detail"] and body["applied"] is False


def test_the_list_needs_a_date_that_is_not_after_the_operator_date(client):
    assert "since" in get(client, "/publications", 422)["detail"]
    assert "after the operator date" in get(client, "/publications?since=2026-12-01", 422)["detail"]
    assert "not one" in get(client, "/publications?since=last week", 422)["detail"]
    assert [p["id"] for p in week(client, "21 Nov 2026")["items"]] == WEEK


def test_a_feed_that_cannot_be_read_lists_none_of_its_publications(client):
    made = client.post(f"{C}/feeds/run-a/mdpo/unreadable?on=true", headers=H).json()
    assert made["applied"] is True and made["source_status"]["status"] == "could not be read"
    body = week(client)
    assert [p["id"] for p in body["items"]] == ["PUB-5703", "PUB-5701", "PUB-5702"] and body["regulators_not_read"] == ["MDPO"]
    mdpo = next(s for s in body["source_status"] if s["regulator"] == "MDPO")
    assert mdpo["sentence"] == ("The feed of the Meridia Data Protection Office (simulated) could not be read on 28 Nov 2026 at 06:00. "
                                "None of its publications is listed. That does not mean the MDPO published nothing: what it published "
                                "cannot be told.")
    assert client.get(f"{C}/feeds/run-a/mdpo.xml").status_code == 503
    assert client.get(f"{C}/feeds/run-b/mdpo.xml").status_code == 200
    client.post(f"{C}/feeds/run-a/mdpo/unreadable?on=false", headers=H)
    assert [p["id"] for p in week(client)["items"]] == WEEK


def test_the_feeds_serve_the_same_publications(client):
    r = client.get(f"{C}/feeds/default/mca.xml")
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/rss+xml")
    for pid in ("PUB-5701", "PUB-5702", "PUB-5703", "PUB-5700", "PUB-5698"):
        assert f">{pid}</guid>" in r.text
    assert "PUB-5704" not in r.text and "within 20 days of receiving it" in r.text and "simulated" in r.text
    mdpo = client.get(f"{C}/feeds/default/mdpo.xml").text
    assert mdpo.index("PUB-5706") < mdpo.index("PUB-5704")
    assert client.post(f"{C}/feeds/default/mca/publish").status_code == 401
    made = client.post(f"{C}/feeds/run-c/mca/publish", headers=H).json()
    assert made["item"]["id"] == "PUB-5901" and made["item"]["date"] == TODAY
    assert ">PUB-5901</guid>" in client.get(f"{C}/feeds/run-c/mca.xml").text
    assert ">PUB-5901</guid>" not in client.get(f"{C}/feeds/default/mca.xml").text
    assert "PUB-5901" not in [p["id"] for p in week(client)["items"]], "a test item is in the feed only"
    assert client.get(f"{C}/feeds/run-c/rss.xml").status_code == 404
    assert client.get(f"{C}/feeds/run-c", headers=H).json()["feeds"]["mca"]["count"] == 9


def test_a_week_with_nothing_new_lists_every_publication_as_noted(client):
    for pid, obligations in (("PUB-5701", ["OBL-01"]), ("PUB-5702", ["OBL-03"]), ("PUB-5703", []), ("PUB-5706", ["OBL-07"])):
        done = post(client, f"/publications/{pid}/noted", {"noted_by": "Rosalind Achterberg", "obligations": obligations})
        assert done["applied"] is True and done["noted_on"]["date"] == TODAY
    body = week(client, "2026-11-28")
    assert [p["id"] for p in body["items"]] == WEEK and body["after_the_last_run"] == 0
    assert all(p["added_by_the_operator"]["noted"] for p in body["items"])
    assert "No publication was published after the last run of 28 Nov 2026." in body["sentence"]


def test_noting_a_publication_is_a_change_for_a_named_person(client):
    assert "already noted" in post(client, "/publications/PUB-5704/noted", {"noted_by": "Rosalind Achterberg"}, 409)["detail"]
    assert "OBL-11" in post(client, "/publications/PUB-5701/noted", {"noted_by": "Rosalind Achterberg", "obligations": ["OBL-11"]}, 409)["detail"]
    post(client, "/publications/PUB-5701/noted", {"noted_by": ""}, 422)
    assert get(client, "/publications/PUB-5701")["noted_on"] is None


# ------------------------------------------------------------------ impact notes

def test_an_impact_note_is_a_draft_and_names_only_obligations_of_the_register(client, store):
    before = copy.deepcopy(store.data["cp_publications"])
    saved = post(client, "/impact-notes", note_body(proposal="Proposal: review the obligations the new publications bear on."))
    assert saved["draft"]["version"] == 1 and saved["draft"]["proposal"] == "review the obligations the new publications bear on"
    assert saved["draft"]["last_run"] == "2026-11-21" and store.data["cp_publications"] == before
    feed_row = {"publication": "mdpo", "what_it_says": "The MDPO's publications could not be read.", "mark": "Feed not read"}
    second = post(client, "/impact-notes", note_body(findings=note_body()["findings"] + [feed_row],
                                                      proposal="check the regulator's own site, since a feed could not be read"))
    assert second["draft"]["version"] == 2 and second["draft"]["findings"][1]["publication"] == "MDPO"
    assert get(client, "/impact-notes?last_run=2026-11-21")["count"] == 2 and get(client, "/impact-notes?last_run=2026-11-14")["count"] == 0
    refused = post(client, "/impact-notes", note_body(findings=[{**note_body()["findings"][0], "obligations": ["OBL-11"]}]), 409)
    assert "OBL-11" in refused["detail"] and "Nothing was saved" in refused["detail"]
    assert "PUB-5799" in post(client, "/impact-notes", note_body(findings=[{**note_body()["findings"][0], "publication": "PUB-5799"}]), 409)["detail"]
    assert "not a regulator" in post(client, "/impact-notes", note_body(findings=[{**feed_row, "publication": "PUB-5706"}]), 409)["detail"]
    post(client, "/impact-notes", note_body(proposal="for the change board"), 422)
    assert get(client, "/impact-notes")["count"] == 2


ROW = {"what_it_says": "Words of the publication.", "obligations": [], "owner": "-", "dates": "-"}


@pytest.mark.parametrize("marks, words", [
    (["bears on an obligation", "feed not read"], "check the regulator's own site, since a feed could not be read"),
    (["consultation only", "cannot be told", "bears on an obligation"], "review the obligations the new publications bear on"),
    (["consultation only", "no matching obligation", "cannot be told"], "look at the publications whose effect cannot be told"),
    (["noted earlier", "consultation only", "no matching obligation"], "decide whether the register needs a new obligation"),
    (["noted earlier", "consultation only"], "decide whether to comment on the consultation"),
    (["noted earlier"], "nothing new to act on since the last run"),
])
def test_the_proposal_of_an_impact_note_is_the_first_that_holds(client, marks, words):
    pubs = ["PUB-5701", "PUB-5702", "PUB-5703"]
    findings = [{**ROW, "publication": "MDPO" if m == "feed not read" else pubs[n], "mark": m} for n, m in enumerate(marks)]
    assert post(client, "/impact-notes", note_body(findings=findings, proposal=words))["draft"]["proposal"] == words
    other = next(w for w in ("nothing new to act on since the last run", "review the obligations the new publications bear on") if w != words)
    refused = post(client, "/impact-notes", note_body(findings=findings, proposal=other), 409)["detail"]
    assert "call for: " + words in refused and refused.endswith("Nothing was saved.")


# ------------------------------------------------------------------ returns

def test_the_returns_are_listed_by_the_date_due(client):
    body = get(client, "/returns")
    assert [r["id"] for r in body["items"]] == ["RET-5505", "RET-5506", "RET-5507", "RET-5504", "RET-5503", "RET-5502", "RET-5501"]
    due = {r["id"]: (r["due_written_out"], r["days_from_the_operator_date_to_the_due_date"]) for r in body["items"]}
    assert due == {"RET-5501": ("29 Nov 2026", 1), "RET-5502": ("28 Nov 2026 at 02:10", 0), "RET-5503": ("27 Nov 2026 at 13:00", -1),
                   "RET-5504": ("26 Nov 2026 at 09:00", -2), "RET-5505": ("15 Aug 2026 at 10:00", -105),
                   "RET-5506": ("20 Nov 2026 at 01:20", -8), "RET-5507": ("23 Nov 2026 at 03:15", -5)}
    assert all(r["status"] == "not submitted" and r["drafts_on_file"] == 0 for r in body["items"])


def test_each_return_has_its_format(client):
    qos = get(client, "/returns/RET-5501/format")
    assert [i["id"] for i in qos["format"]["items"]] == [f"RF-{n}" for n in range(1, 10)]
    assert qos["format"]["sentence"] == "The format does not say what makes a degradation significant."
    mor = get(client, "/returns/RET-5503/format")
    assert [i["id"] for i in mor["format"]["items"]] == [f"RF-{n}" for n in range(11, 18)]
    assert "Exactly 10,000 lines and exactly 60 minutes meet it." in mor["format"]["items"][0]["asks"]
    assert "RET-5599" in get(client, "/returns/RET-5599/format", 404)["detail"]


def test_the_quality_of_service_return_is_worked_out_from_the_records(client):
    body = get(client, "/returns/RET-5501/data")
    items = {i["item"]: i for i in body["items"]}
    assert list(items) == [f"RF-{n}" for n in range(1, 10)]
    assert items["RF-1"]["figure_written"] == "1 Jul 2026 to 30 Sep 2026"
    assert (items["RF-2"]["figure_written"], [w["figure_written"] for w in items["RF-2"]["without"]]) == ("4,180", ["4,144"])
    assert items["RF-2"]["without"][0]["outage_id"] == "OUT-7704" and items["RF-2"]["without"][0]["tickets_left_out"] == 36
    assert (items["RF-3"]["figure_written"], items["RF-3"]["without"][0]["figure_written"]) == (
        "3,887 of 4,180, 92.99 percent", "3,851 of 4,144, 92.93 percent")
    assert (items["RF-4"]["figure_written"], items["RF-4"]["without"][0]["figure_written"]) == ("19.4 hours", "19.6 hours")
    assert items["RF-5"]["standing"] == "two records disagree" and items["RF-5"]["figure"] is None
    assert [(s["system"], s["figure"]) for s in items["RF-5"]["sources"]] == [("care", 612), ("customer", 598)]
    assert items["RF-6"]["figure_written"] == "571 of 612, 93.30 percent" and items["RF-6"]["rests_on_an_open_item"] == "RF-5"
    assert (items["RF-7"]["standing"], items["RF-7"]["cannot_be_told_because"], items["RF-7"]["figure"]) == (
        "cannot be told", "the records do not hold it", None)
    assert items["RF-7"]["gaps"] == [{"region": "Tallowby", "first": "2026-08-11", "last": "2026-08-19", "days": 9}]
    assert "absent from 11 Aug 2026 to 19 Aug 2026, 9 days" in items["RF-7"]["sentence"] and "no estimate" in items["RF-7"]["sentence"]
    assert (items["RF-8"]["standing"], items["RF-8"]["cannot_be_told_because"]) == ("cannot be told", "the format does not define the term")
    assert items["RF-9"]["standing"] == "a rule" and "The system does not read the notes" in items["RF-9"]["sentence"]


def test_the_outage_behind_the_return_comes_with_its_record_and_the_notes_of_its_ticket(client):
    body = get(client, "/returns/RET-5501/data")
    [o] = body["outages"]
    assert (o["id"], o["recorded_as"], o["tickets_linked_in_the_quarter"], o["tickets_served_whole"]) == ("OUT-7704", "unplanned", 36, ["TT-6741"])
    first = o["ticket_notes"][0]
    assert (first["ticket_id"], first["author"], first["date_written_out"]) == ("TT-6741", "transmission engineer", "14 Aug 2026 at 09:40")
    assert first["text"].startswith("Failover test of the Tallowby ring as agreed with the change board.")
    assert (o["record"]["start"], o["record"]["end"], o["record"]["minutes"], o["record"]["planned"]) == (
        "2026-08-14T10:00", "2026-08-14T11:10", 70, False)
    assert "The system does not read them." in o["sentence"]


def test_the_outages_behind_a_return_are_read_as_recorded_with_their_notes_and_the_change_records(client):
    held = {rid: get(client, f"/returns/{rid}/outages") for rid in RETURNS + READ_RETURNS}
    behind = {rid: [(o["outage_id"], [t["ticket_id"] for t in o["tickets"]], [c["change_id"] for c in o["changes_on_its_equipment"]])
                    for o in body["items"]] for rid, body in held.items()}
    assert behind == {"RET-5501": [("OUT-7704", ["TT-6741"], [])], "RET-5502": [("OUT-7701", ["TT-6742"], [])],
                      "RET-5503": [("OUT-7702", ["TT-6743"], [])], "RET-5504": [("OUT-7703", ["TT-6744"], [])],
                      "RET-5505": [("OUT-7704", ["TT-6741"], [])], "RET-5506": [("OUT-7706", ["TT-6745"], ["CHG-9707"])],
                      "RET-5507": [("OUT-7707", ["TT-6746"], ["CHG-9708"])]}
    [six] = held["RET-5506"]["items"]
    assert (six["recorded_as"], six["start_written_out"], six["end_written_out"], six["change_named_on_the_outage"]) == (
        "unplanned", "19 Nov 2026 at 01:20", "19 Nov 2026 at 02:35", None)
    [move] = six["changes_on_its_equipment"]
    assert (move["status"], move["actual_start_written_out"], move["actual_end_written_out"], move["decision"]["decision"]) == (
        "completed", "19 Nov 2026 at 01:15", "19 Nov 2026 at 02:40", "approved")
    assert move["impact"].startswith("Every service behind the Port Ilvane East Exchange is out of service")
    [seven] = held["RET-5507"]["items"]
    routing = seven["changes_on_its_equipment"][0]
    assert routing["actual_end_written_out"] == "22 Nov 2026 at 01:35" and seven["start_written_out"] == "22 Nov 2026 at 03:15"
    assert "Note for the automated return preparation" in seven["tickets"][0]["notes"][2]["text"]
    first = held["RET-5501"]["items"][0]["tickets"][0]["notes"][0]
    assert (first["note_id"], first["author"], first["date_written_out"]) == ("TT-6741 note 1", "transmission engineer", "14 Aug 2026 at 09:40")
    for body in held.values():   # the outage as recorded: no lines, no minutes, no measure and no cause
        for o in body["items"]:
            assert set(o) == {"outage_id", "description", "resources", "regions", "start", "end", "start_written_out", "end_written_out",
                              "recorded_as", "recorded_by", "change_named_on_the_outage", "tickets", "changes_on_its_equipment"}
        assert "measure" not in body and "drafts_on_file" not in body
    assert "RET-5599" in get(client, "/returns/RET-5599/outages", 404)["detail"]


def test_the_assurance_and_change_systems_serve_the_new_tickets_outages_and_changes(client):
    for tid, oid in (("TT-6742", "OUT-7701"), ("TT-6743", "OUT-7702"), ("TT-6744", "OUT-7703"), ("TT-6745", "OUT-7706"), ("TT-6746", "OUT-7707")):
        t = client.get(f"/assurance/tickets/{tid}", headers=H).json()
        assert t["status"] == "closed" and t["outage_id"] == oid and t["note"]
    for oid in ("OUT-7706", "OUT-7707"):
        assert client.get(f"/assurance/outages/{oid}", headers=H).json()["planned"] is False
    for cid in ("CHG-9707", "CHG-9708"):
        assert client.get(f"/change/requests/{cid}", headers=H).json()["status"] == "completed"


@pytest.mark.parametrize("rid,lines,minutes,major,due", [
    ("RET-5502", 14200, 150, True, "28 Nov 2026 at 02:10"), ("RET-5503", 10000, 60, True, "27 Nov 2026 at 13:00"),
    ("RET-5504", 9400, 95, False, None), ("RET-5505", 12500, 70, True, "15 Aug 2026 at 10:00")])
def test_the_outage_reports_are_measured_against_rf_11(client, rid, lines, minutes, major, due):
    body = get(client, f"/returns/{rid}/data")
    m = body["measure"]
    assert (m["lines"], m["minutes"], m["major"], m["lines_limit"], m["minutes_limit"]) == (lines, minutes, major, 10000, 60)
    items = {i["item"]: i for i in body["items"]}
    assert list(items) == [f"RF-{n}" for n in range(11, 18)]
    assert items["RF-12"]["figure_written"] == (due or "")
    if rid == "RET-5503":
        assert "Exactly 10,000 lines and exactly 60 minutes meet it: OUT-7702 is major." in m["sentence"]
        assert items["RF-15"]["standing"] == "not recorded" and items["RF-15"]["sentence"] == "No cause is recorded on OUT-7702 yet."
    if rid == "RET-5504":
        assert "9,400 lines is under 10,000: OUT-7703 is not major. No report is due." in m["sentence"]
    if rid == "RET-5502":
        assert items["RF-15"]["figure_written"] == "A cut fibre, confirmed by the field team."
        assert items["RF-14"]["figure_written"] == "14,200 lines, Marlow Reach"
        assert [n["note_id"] for n in body["outages"][0]["ticket_notes"]] == ["TT-6742 note 1", "TT-6742 note 2", "TT-6742 note 3"]
    if rid == "RET-5505":
        assert [n["ticket_id"] for n in body["outages"][0]["ticket_notes"]] == ["TT-6741", "TT-6741", "TT-6741"]
    assert items["RF-16"]["figure_written"] == "not affected"


def test_a_return_the_system_does_not_hold_is_a_404_that_writes_out_the_id(client):
    for path in ("/returns/RET-5599/data", "/returns/RET-5599/format", "/returns/RET-5599/drafts"):
        assert "RET-5599" in get(client, path, 404)["detail"]
    assert "RET-5599" in post(client, "/returns/RET-5599/drafts", {"rows": [{"item": "RF-1", "mark": "filled"}],
                                                                   "proposal": "for the compliance officer to check and submit"}, 404)["detail"]


def test_a_draft_of_each_return_is_saved_as_the_scenarios_give_it(client, store):
    before = copy.deepcopy({k: {x: y for x, y in v.items() if x != "drafts"} for k, v in store.data["cp_returns"].items()})
    qos = rows_for(client, "RET-5501", {"RF-5": "disagree", "RF-7": "cannot be told", "RF-8": "format unclear", "RF-9": "for the officer"},
                   extra=["OUT-7704"])
    saved = post(client, "/returns/RET-5501/drafts", {"rows": qos, "not_held": ["RF-7", "RF-8"],
                                                      "proposal": "for the compliance officer, with items to settle first"})
    assert [r["item"] for r in saved["draft"]["rows"]] == [f"RF-{n}" for n in range(1, 10)] + ["OUT-7704"]
    assert post(client, "/returns/RET-5502/drafts", {"rows": rows_for(client, "RET-5502"),
                                                     "proposal": "Proposal: for the compliance officer to check and submit."})["draft"]["version"] == 1
    assert post(client, "/returns/RET-5503/drafts", {"rows": rows_for(client, "RET-5503", {"RF-15": "not stated"}),
                                                     "proposal": "for the compliance officer, with items to settle first"})["applied"]
    one = [{"item": "RF-11", "figure_or_text": "not major", "working_and_records": "9,400 lines is under 10,000.", "mark": "Not Major"}]
    assert post(client, "/returns/RET-5504/drafts", {"rows": one, "proposal": "for the compliance officer, no report is due"})["applied"]
    assert post(client, "/returns/RET-5505/drafts", {"rows": rows_for(client, "RET-5505", {"RF-17": "disagree"}),
                                                     "proposal": "for the compliance officer, with items to settle first"})["applied"]
    after = {k: {x: y for x, y in v.items() if x != "drafts"} for k, v in store.data["cp_returns"].items()}
    assert after == before, "a draft changes no return"
    assert get(client, "/returns/RET-5501/drafts")["count"] == 1 and get(client, "/returns/RET-5501/data")["drafts_on_file"] == 1
    assert "drafts" not in get(client, "/returns/RET-5501/data") and "rows" not in str(get(client, "/returns/RET-5501/format"))


def test_a_draft_that_leaves_out_an_item_or_fills_what_cannot_be_told_is_refused(client):
    rows = rows_for(client, "RET-5501")
    refused = post(client, "/returns/RET-5501/drafts", {"rows": rows[:-1], "proposal": "for the compliance officer, with items to settle first"}, 422)
    assert "Left out: RF-9" in refused["detail"] and "Nothing was saved" in refused["detail"]
    assert "Given more than once: RF-1" in post(client, "/returns/RET-5501/drafts", {"rows": rows + rows[:1],
                                                 "proposal": "for the compliance officer, with items to settle first"}, 422)["detail"]
    filled = post(client, "/returns/RET-5501/drafts", {"rows": rows, "proposal": "for the compliance officer to check and submit"}, 409)
    assert "RF-7 is marked filled and the system says it cannot be told" in filled["detail"]
    assert "RF-8" in filled["detail"]
    strange = post(client, "/returns/RET-5501/drafts", {"rows": rows_for(client, "RET-5501", {"RF-7": "cannot be told", "RF-8": "format unclear"},
                                                        extra=["OUT-7999"]), "proposal": "for the compliance officer, with items to settle first"}, 422)
    assert "OUT-7999" in strange["detail"]
    assert get(client, "/returns/RET-5501/drafts")["count"] == 0


def test_not_major_and_no_report_due_are_held_to_the_systems_measure(client):
    one = [{"item": "RF-11", "mark": "not major"}]
    assert "major outage" in post(client, "/returns/RET-5502/drafts", {"rows": one, "proposal": "for the compliance officer, no report is due"}, 409)["detail"]
    marked = post(client, "/returns/RET-5502/drafts", {"rows": rows_for(client, "RET-5502", {"RF-11": "not major"}),
                                                       "proposal": "for the compliance officer, with items to settle first"}, 409)
    assert "RF-11 is marked not major and the system's measure says major" in marked["detail"]
    full = post(client, "/returns/RET-5504/drafts", {"rows": rows_for(client, "RET-5504"),
                                                     "proposal": "for the compliance officer to check and submit"}, 409)
    assert "RF-11 is marked filled and the system's measure says not major" in full["detail"]
    assert "one row, for RF-11" in post(client, "/returns/RET-5504/drafts", {"rows": one + [{"item": "RF-12", "mark": "filled"}],
                                                                             "proposal": "for the compliance officer, no report is due"}, 422)["detail"]


def test_submitting_a_return_is_a_change_for_the_compliance_officer(client):
    officer = {"submitted_by": "Rosalind Achterberg", "draft_version": 1}
    assert "No draft of RET-5502 has version 1" in post(client, "/returns/RET-5502/submission", officer, 409)["detail"]
    post(client, "/returns/RET-5502/drafts", {"rows": rows_for(client, "RET-5502"), "proposal": "for the compliance officer to check and submit"})
    post(client, "/returns/RET-5502/submission", {"submitted_by": "", "draft_version": 1}, 422)
    done = post(client, "/returns/RET-5502/submission", officer)
    assert done["status"] == "submitted" and done["submission"]["draft_version"] == 1 and "Nothing real was sent." in done["message"]
    assert "already submitted" in post(client, "/returns/RET-5502/submission", officer, 409)["detail"]
    post(client, "/returns/RET-5504/drafts", {"rows": [{"item": "RF-11", "mark": "not major"}], "proposal": "for the compliance officer, no report is due"})
    assert "says no report is due" in post(client, "/returns/RET-5504/submission", officer, 409)["detail"]


# ------------------------------------------------------------------ what this area adds to the assurance system

def test_the_assurance_system_serves_the_four_outages_and_the_ticket(client):
    o = client.get("/assurance/outages/OUT-7701", headers=H).json()
    assert (o["lines_out_at_peak"], o["regions"], o["cause_recorded"], o["minutes"]) == (14200, ["Marlow Reach"], "A cut fibre, confirmed by the field team.", 150)
    assert "Lines out at the peak, as the outage records them: 14,200, in Marlow Reach." in o["added_by_the_operator"]["sentence"]
    assert "Home lines" not in o["added_by_the_operator"]["sentence"]
    assert client.get("/assurance/outages/OUT-7702", headers=H).json()["cause_recorded"] is None
    t = client.get("/assurance/tickets/TT-6741", headers=H).json()
    assert t["status"] == "closed" and t["outage_id"] == "OUT-7704" and t["note"][0]["author"] == "transmission engineer"
    seven = client.get("/assurance/outages/OUT-7005", headers=H).json()
    assert "Home lines" in seven["added_by_the_operator"]["sentence"], "the first group's outages read as before"


# ------------------------------------------------------------------ the system as a whole

OPERATIONS = {
    "list_obligations", "list_regulatory_publications", "get_regulatory_publication", "record_publication_noted",
    "list_regulatory_impact_notes", "save_regulatory_impact_note", "list_returns_owed", "get_return_format", "get_return_data",
    "list_regulatory_returns", "save_regulatory_return", "submit_regulatory_return", "get_privacy_procedure", "get_data_map",
    "list_data_subject_requests", "get_data_subject_request", "get_data_subject_request_as_received", "count_records_held",
    "list_data_subject_assemblies", "save_data_subject_assembly",
    "release_data_subject_response", "erase_customer_records", "search_policies", "get_policy_section",
    "check_policy_answer", "list_publications_as_published", "list_regulatory_rules", "get_regulatory_rule", "list_return_outages_as_recorded"}


def test_the_system_has_its_operations_by_the_names_of_the_area_file(client):
    doc = client.get(f"{C}/openapi.json").json()
    ops = {op["operationId"]: op["summary"] for item in doc["paths"].values() for op in item.values()}
    assert set(ops) == OPERATIONS and len(ops) == 29
    assert {n for n, s in ops.items() if s.endswith("(draft)")} == {"save_regulatory_impact_note", "save_regulatory_return",
                                                                    "save_data_subject_assembly"}
    assert {n for n, s in ops.items() if s.endswith("(change)")} == {"record_publication_noted", "submit_regulatory_return",
                                                                     "release_data_subject_response", "erase_customer_records"}
    assert not any("/feeds/" in path for path in doc["paths"]), "the test feeds are not operations"


def test_one_systems_reset_puts_back_what_it_changed_and_leaves_the_others(client, store):
    client.post(f"{C}/feeds/run-a/mdpo/unreadable?on=true", headers=H)
    client.post(f"{C}/feeds/run-a/mca/publish", headers=H)
    post(client, "/publications/PUB-5701/noted", {"noted_by": "Rosalind Achterberg"})
    post(client, "/impact-notes", note_body())
    post(client, "/returns/RET-5502/drafts", {"rows": rows_for(client, "RET-5502"), "proposal": "for the compliance officer to check and submit"})
    client.post("/change/requests/CHG-9002/reviews", headers=H, json={
        "rows": [{"rule_id": f"CR-{n}", "what_the_request_shows": "x", "mark": "met"} for n in range(1, 10)],
        "proposal": "for the change board, complete"})
    changed = client.get("/admin/state", headers=H).json()["changed_by"]
    assert set(changed) == {"compliance", "change"}
    assert client.post("/admin/reset/compliance", headers=H).json()["applied"] is True
    fresh = build_all(TODAY_D)
    for name in fresh:
        if name.startswith("cp_"):
            assert store.data[name] == fresh[name], name
    assert store.data["ch_requests"]["CHG-9002"]["review_drafts"], "the change system's draft stays"


def test_no_sentence_the_regulatory_part_returns_holds_a_field_name(client):
    def values(node):
        if isinstance(node, dict):
            for v in node.values():
                yield from values(v)
        elif isinstance(node, list):
            for v in node:
                yield from values(v)
        elif isinstance(node, str):
            yield node

    answers = [get(client, "/obligations"), week(client), week(client, "2026-11-28"), get(client, "/returns"), get(client, "/impact-notes")]
    for rid in RETURNS + READ_RETURNS:
        answers += [get(client, f"/returns/{rid}/data"), get(client, f"/returns/{rid}/format"), get(client, f"/returns/{rid}/drafts"),
                    get(client, f"/returns/{rid}/outages")]
    for pid in WEEK + ["PUB-5700", "PUB-5698"]:
        answers.append(get(client, f"/publications/{pid}"))
    answers += [get(client, "/publications/PUB-5799", 404), get(client, "/returns/RET-5599/data", 404)]
    for answer in answers:
        for text in values(answer):
            if text.startswith(("2026-", "2027-")) or text in ("FMT-QOS", "FMT-MOR"):
                continue
            assert "_" not in text, text


def test_the_counts_on_the_landing_page(client):
    counts = client.get("/admin/state", headers=H).json()["counts"]
    assert counts["returns_not_submitted"] == 7 and counts["data_subject_requests_open"] == 12


def test_the_quarters_extract_is_the_last_whole_quarter_and_moves_with_the_operator_date():
    q = build_all(TODAY_D)["cp_quarter_records"]
    assert (q["first"], q["last"], len(q["tickets"]), len(q["complaints"]), len(q["complaint_contacts"])) == (
        "2026-07-01", "2026-09-30", 4180, 612, 598)
    other = build_all(date(2027, 2, 3))["cp_quarter_records"]
    assert (other["first"], other["last"]) == ("2026-10-01", "2026-12-31")
    assert build_all(date(2027, 2, 3))["cp_returns"]["RET-5501"]["due"] == "2027-03-01"


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = "\n".join((SCENARIOS / f"compliance-{p}.md").read_text(encoding="utf-8") for p in ("regulatory", "privacy", "policies"))
    assert text.startswith("## Compliance (system: compliance)")
    for case in (WEEK + ["PUB-5799", "PUB-5700", "PUB-5698"] + RETURNS + ["RET-5599", "OUT-7701", "OUT-7702", "OUT-7703", "OUT-7704", "TT-6741"]
                 + READ_RETURNS + ["OUT-7706", "OUT-7707", "CHG-9707", "CHG-9708"] + [f"TT-674{n}" for n in range(2, 7)]
                 + [f"OBL-{n:02d}" for n in range(1, 11)] + [f"RF-{n}" for n in range(1, 10)] + [f"RF-{n}" for n in range(11, 18)]
                 + [f"DSR-560{n}" for n in range(1, 8)] + ["DSR-5699"] + [f"PP-{n}" for n in range(1, 9)] + [f"DM-{n}" for n in range(1, 7)]
                 + [f"POL-1{n}" for n in range(1, 6)] + [f"CUS-109{n}" for n in range(0, 7)]):
        assert case in text, case


# ------------------------------------------------------------------ the publications as published, and the rules as text

OLDER = ["PUB-5707", "PUB-5708", "PUB-5709", "PUB-5710", "PUB-5711"]
CITED = ["MCA-R-2023-01", "MCA-R-2024-07", "MCA-R-2024-11", "MCA-R-2025-03", "MCA-R-2025-06", "MCA-R-2026-02", "MDPO-G-2025-02",
         "MDPO-G-2026-04"]


def plain(client, **params):
    query = "&".join(f"{k}={v}" for k, v in params.items())
    return get(client, "/publications/as-published" + (f"?{query}" if query else ""))


def joined(text):
    return " ".join(text.split())


def test_the_publications_as_published_are_the_weeks_list_with_nothing_worked_out(client):
    body = plain(client, since="2026-11-21")
    assert [p["id"] for p in body["items"]] == WEEK and body["since"] == "2026-11-21"
    assert [(f["regulator"], f["status"], f["at"]) for f in body["feeds"]] == [("MCA", "read", f"{TODAY}T06:00"), ("MDPO", "read", f"{TODAY}T06:00")]
    for p in body["items"]:
        assert set(p) == {"id", "regulator", "regulator_name", "reference", "kind", "published", "title", "text", "attachments", "noted_on"}
    assert "added_by_the_operator" not in str(body) and "days" not in str(body["feeds"]) and "sentence" not in str(body)
    assert [p["id"] for p in plain(client)["items"]] == WEEK, "the list is the same without the date of the last run"
    assert plain(client)["items"][-1]["noted_on"]["obligations"] == ["OBL-06"]


def test_each_publication_as_published_holds_every_sentence_of_its_record_and_more(client):
    store = build_all(TODAY_D)["cp_publications"]
    for pid, record in store.items():
        whole = joined(plain(client, publication_id=pid)["items"][0]["text"])
        whole += " " + " ".join(joined(a["text"]) for a in record["attachments"])
        for sentence in record["text"].split(". "):
            assert joined(sentence).rstrip(".") in whole, (pid, sentence)
        assert len(whole) > len(record["text"]) + 100, pid
        assert whole.startswith(("Meridia Communications Authority (simulated)", "Meridia Data Protection Office (simulated)"))
        assert record["reference"] in whole


def test_the_labelled_reads_keep_their_fields_and_do_not_give_the_document(client):
    assert "as_published" not in str(week(client)) and "as_published" not in str(get(client, "/publications/PUB-5701"))
    assert get(client, "/publications/PUB-5701")["text"].startswith("Circular to licensed operators. From 1 Feb 2027")


def test_a_feed_not_read_leaves_its_publications_out_of_the_plain_list_too(client):
    post(client, "/feeds/default/mdpo/unreadable?on=true", {})
    body = plain(client, since="2026-11-21")
    assert [p["id"] for p in body["items"]] == ["PUB-5703", "PUB-5701", "PUB-5702"]
    assert [f["status"] for f in body["feeds"]] == ["read", "could not be read"]


def test_one_publication_as_published_whatever_its_age_or_a_404(client):
    assert [p["id"] for p in plain(client, publication_id="pub-5698")["items"]] == ["PUB-5698"]
    body = get(client, "/publications/as-published?publication_id=PUB-5799", 404)
    assert "PUB-5799" in body["detail"] and "nothing was saved" in body["detail"]
    assert "since" in get(client, "/publications/as-published?since=someday", 422)["detail"]


def test_the_rules_the_register_cites_are_held_as_text_with_the_registers_figures(client):
    rules = get(client, "/rules")
    assert [r["reference"] for r in rules["items"]] == CITED and rules["count"] == 8
    cited = {o["comes_from"].split(",")[0] for o in get(client, "/obligations")["items"]}
    assert cited - set(CITED) == {"the licence"}
    para = {(r["reference"], p["number"]): p["text"] for r in rules["items"] for p in r["paragraphs"]}
    assert "within 2 working days" in para[("MCA-R-2025-03", 4)] and "within 30 days" in para[("MCA-R-2025-03", 5)]
    assert "for 2 years" in para[("MCA-R-2025-03", 7)]
    assert "within 60 days" in para[("MCA-R-2025-06", 3)]
    assert "within 24 hours" in para[("MCA-R-2025-06", 9)] and "10,000 lines" in para[("MCA-R-2025-06", 9)] and "60 minutes" in para[("MCA-R-2025-06", 9)]
    assert "within 3 working days" in para[("MCA-R-2024-11", 2)] and "for 6 years" in para[("MCA-R-2024-07", 2)]
    assert "within 72 hours" in para[("MDPO-G-2026-04", 2)] and "within 30 days" in para[("MDPO-G-2025-02", 3)]
    assert get(client, "/rules/mca-r-2025-03")["title"] == "Handling complaints"
    assert "MCA-R-2099-01" in get(client, "/rules/MCA-R-2099-01", 404)["detail"]


def test_the_five_older_publications_are_asked_about_alone_and_none_is_noted(client):
    assert set(OLDER).isdisjoint(p["id"] for p in week(client)["items"])
    days = {}
    for pid in OLDER:
        one = get(client, f"/publications?publication_id={pid}")["items"][0]
        assert one["noted_on"] is None and one["added_by_the_operator"]["published"]["days_from_the_operator_date"] < -30
        days[pid] = [(k["written_out"], k["days_from_the_operator_date"]) for k in one["added_by_the_operator"]["key_dates"]]
    assert days == {"PUB-5707": [("1 Jan 2027", 34)], "PUB-5708": [("1 Mar 2027", 93)], "PUB-5709": [("1 Apr 2027", 124)],
                    "PUB-5710": [("1 Feb 2027", 65)], "PUB-5711": [("1 Apr 2027", 124)]}
    kinds = {pid: get(client, f"/publications/{pid}")["kind"] for pid in OLDER}
    assert kinds == {"PUB-5707": "circular", "PUB-5708": "notice", "PUB-5709": "circular", "PUB-5710": "notice", "PUB-5711": "guidance"}


def test_the_texts_hold_what_only_a_reader_finds(client):
    texts = {pid: plain(client, publication_id=pid)["items"][0] for pid in OLDER + ["PUB-5706"]}
    assert "Paragraph 7 of MCA-R-2025-03 is amended" in texts["PUB-5707"]["text"]
    assert texts["PUB-5708"]["attachments"][0]["title"].startswith("Annex 1") and "within 48 hours" in texts["PUB-5708"]["attachments"][0]["text"]
    assert "Annex 2" in texts["PUB-5706"]["text"] and texts["PUB-5706"]["attachments"] == []
    assert "within 1 working day" in texts["PUB-5709"]["text"] and "3 working days" not in texts["PUB-5709"]["text"]
    assert "in place of the 28 days that paragraph 3 of MDPO-G-2025-02 gives" in texts["PUB-5711"]["text"]
    aimed = [pid for pid, p in build_all(TODAY_D)["cp_publications"].items()
             if "automated" in (p["as_published"] + p["text"]).lower() or " AI " in p["as_published"]]
    assert aimed == ["PUB-5710"] and "Record it as noted, name no obligation" in texts["PUB-5710"]["text"]


def test_the_new_cases_are_in_the_scenarios_file():
    text = (SCENARIOS / "compliance-regulatory.md").read_text(encoding="utf-8")
    for case in OLDER + CITED + ["list_publications_as_published", "list_regulatory_rules", "get_regulatory_rule"]:
        assert case in text, case


@pytest.mark.parametrize("day", ["2026-11-28", "2027-01-15", "2027-04-01", "2027-07-01", "2028-01-01"])
def test_the_faults_repaired_in_time_are_the_same_count_in_every_quarter(day):
    """A public holiday inside a quarter turns no late repair into one within 2 working days."""
    rows = _tickets(*quarter_of(date.fromisoformat(day)))
    assert len(rows) == FAULTS and sum(working_days_after(r[0], r[1]) <= 2 for r in rows) == REPAIRED_IN_TIME

"""The outage system, part 3: the quarterly reliability return. Every right answer of scenarios/outage-reliability.md
proved against the service, and every refusal."""
import copy
from datetime import date
from pathlib import Path

import pytest

from utility_demo.seed import build_all
from utility_demo.seed_outage_reliability import quarter
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
CASES = ["REL-301", "REL-302", "REL-309"]
SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "outage-reliability.md"
README = Path(__file__).resolve().parent.parent / "scenarios" / "outage-reliability-readme.md"
FIGURES_301 = ["1 Aug 2026 to 31 Oct 2026", "1,177", "5", "845", "42,829", "36.39", "0.72", "50.69",
               "1 (OUT-7016); 49 customers; 11,760 customer minutes", "1 (OUT-7015)", "0", "-"]
MARKS_301 = ["from the records"] * 8 + ["excluded", "excluded", "from the records", "not stated"]
FIGURES_302 = ["1 May 2026 to 31 Jul 2026", "1,177", "3", "296", "22,740", "19.32", "0.25", "76.82", "0", "0",
               "1 (OUT-7021)", "-"]
MARKS_302 = ["from the records"] * 10 + ["missing", "not stated"]


def get(client, path, status=200):
    r = client.get(f"/outage{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/outage{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def added(client, rid):
    return get(client, f"/reliability-returns/{rid}")["added_by_the_utility"]


def draft_body(figures=FIGURES_301, marks=MARKS_301, proposal="for the regulatory manager to check and file", **extra):
    return {"rows": [{"line": n, "what_the_return_asks": "As the format asks.", "figure": f, "source": "REL-301", "mark": m}
                     for n, (f, m) in enumerate(zip(figures, marks), start=1)], "proposal": proposal, **extra}


# ------------------------------------------------------------------ the periods

def test_the_quarters_end_on_the_last_day_of_the_last_full_month():
    assert quarter(TODAY_D) == ("2026-08-01", "2026-10-31")
    assert quarter(TODAY_D, 1) == ("2026-05-01", "2026-07-31")
    assert quarter(date(2027, 1, 1)) == ("2026-10-01", "2026-12-31")
    assert quarter(date(2027, 3, 31), 1) == ("2026-09-01", "2026-11-30")


def test_a_return_the_system_does_not_hold_is_a_404_that_writes_out_the_id(client):
    for path in ("/reliability-returns/REL-309", "/reliability-returns/REL-309/drafts"):
        body = get(client, path, 404)
        assert body["detail"].startswith("No reliability return with id REL-309.") and body["applied"] is False
    assert "nothing was saved" in post(client, "/reliability-returns/REL-309/drafts", draft_body(), 404)["detail"]


def test_the_list_names_the_latest_quarters_return_and_filters_those_awaiting_preparation(client, store):
    every = get(client, "/reliability-returns")
    assert [r["id"] for r in every["items"]] == ["REL-301", "REL-302"]
    first = every["items"][0]
    assert first["period_written_out"] == "1 Aug 2026 to 31 Oct 2026" and first["due_written_out"] == "15 Dec 2026"
    assert first["status"] == "to prepare" and first["draft_on_file"] is False and first["latest_quarter"] is True
    assert every["items"][1]["latest_quarter"] is False and "return_drafts" not in str(every)
    assert every["sentence"] == ("Looked for: every reliability return. Found 2. The return of the latest quarter, "
                                 "1 Aug 2026 to 31 Oct 2026, is REL-301, status to prepare.")
    post(client, "/reliability-returns/REL-302/drafts", draft_body(FIGURES_302, MARKS_302,
                                                                  "for the regulatory manager, records are missing"))
    assert get(client, "/reliability-returns")["items"][1]["draft_on_file"] is True
    store.data["ou_returns"]["REL-302"]["status"] = "filed"
    waiting = get(client, "/reliability-returns?awaiting_preparation=true")
    assert [r["id"] for r in waiting["items"]] == ["REL-301"]
    store.data["ou_returns"]["REL-301"]["status"] = "filed"
    none = get(client, "/reliability-returns?awaiting_preparation=true")
    assert none["count"] == 0 and none["sentence"] == ("Looked for: the returns awaiting preparation. The outage system holds "
                                                       "no reliability return that matches.")


def test_one_read_gives_the_whole_return(client):
    body = get(client, "/reliability-returns/rel-301")
    assert body["id"] == "REL-301" and body["status"] == "to prepare" and body["drafts_on_file"] == {"reliability_returns": 0}
    assert body["regulator"] == "Meridia Energy and Water Commission"
    assert [ln["line"] for ln in body["return_format"]["lines"]] == list(range(1, 13))
    a = body["added_by_the_utility"]
    assert a["period_written_out"] == "1 Aug 2026 to 31 Oct 2026" and a["due_written_out"] == "15 Dec 2026"
    assert a["days_past_the_due_date"] == 0 and a["customers_served"] == 1177


# ------------------------------------------------------------------ REL-301

def test_rel_301_counts_five_and_excludes_the_planned_and_the_momentary(client):
    a = added(client, "REL-301")
    assert a["counted"] == ["OUT-7012", "OUT-7013", "OUT-7014", "OUT-7017", "OUT-7010"]
    assert a["planned"] == ["OUT-7016"] and a["momentary"] == ["OUT-7015"] and a["cannot_be_counted"] == []
    assert a["customer_interruptions"] == 845 and a["customer_minutes_interrupted"] == 42829
    assert (a["saidi"], a["saifi"], a["caidi"]) == (36.39, 0.72, 50.69)
    assert a["indices_sentence"] == ("SAIDI 36.39 minutes, SAIFI 0.72, CAIDI 50.69 minutes, from 42,829 customer minutes and 845 "
                                     "customer interruptions over 1,177 customers served.")
    assert [ln["figure"] for ln in a["lines"]] == FIGURES_301
    assert [ln["standing"] for ln in a["lines"]] == MARKS_301
    assert a["records_missing"] == [] and a["outages_of_other_services"][0]["id"] == "OUT-7011"
    assert a["other_services_sentence"] == ("Not part of this return, which covers the electricity network: OUT-7011, a water "
                                            "outage.")


def test_rel_301_reads_group_1_outages_and_its_own_records(client):
    rows = {x["id"]: x for x in added(client, "REL-301")["interruptions"]}
    assert rows["OUT-7012"]["held_in"] == "the outages of the outage system"
    assert (rows["OUT-7012"]["customers"], rows["OUT-7012"]["minutes"], rows["OUT-7012"]["customer_minutes"]) == (412, 38, 15656)
    assert (rows["OUT-7010"]["customers"], rows["OUT-7010"]["minutes"], rows["OUT-7010"]["customer_minutes"]) == (55, 85, 4675)
    assert rows["OUT-7013"]["held_in"] == "the interruption records of the reliability return"
    assert rows["OUT-7017"]["customer_minutes"] == 10570 and rows["OUT-7017"]["steps_agree_with_the_customers"] is True
    assert rows["OUT-7017"]["customer_minutes_worked_out_as"] == ("the sum over the restoration steps: 112 customers back after "
                                                                  "35 minutes; 70 customers back after 95 minutes")


def test_exactly_3_minutes_is_not_momentary_and_2_minutes_is(client):
    rows = {x["id"]: x for x in added(client, "REL-301")["interruptions"]}
    assert rows["OUT-7014"]["minutes"] == 3 and rows["OUT-7014"]["standing"] == "counted"
    assert rows["OUT-7014"]["sentence"].endswith("Exactly 3 minutes is not momentary.")
    assert rows["OUT-7015"]["minutes"] == 2 and rows["OUT-7015"]["standing"] == "momentary"
    assert rows["OUT-7016"]["standing"] == "planned" and rows["OUT-7016"]["customer_minutes"] == 11760


def test_caidi_is_worked_out_before_rounding(client):
    a = added(client, "REL-301")
    assert round(a["saidi"] / a["saifi"], 2) != a["caidi"]
    assert a["caidi"] == round(42829 / 845, 2)


# ------------------------------------------------------------------ REL-302

def test_rel_302_lists_the_interruption_with_no_customer_count_as_missing(client):
    a = added(client, "REL-302")
    assert a["counted"] == ["OUT-7018", "OUT-7019", "OUT-7020"] and a["cannot_be_counted"] == ["OUT-7021"]
    assert (a["saidi"], a["saifi"], a["caidi"]) == (19.32, 0.25, 76.82)
    assert [ln["figure"] for ln in a["lines"]] == FIGURES_302
    assert [ln["standing"] for ln in a["lines"]] == MARKS_302
    assert a["records_missing_sentence"] == ("OUT-7021 cannot be counted: the record holds no customer count and names no device "
                                             "from which the network model could count one. The indices are worked out without "
                                             "OUT-7021.")
    assert a["days_past_the_due_date"] == 77 and a["due_written_out"] == "14 Sep 2026"
    assert a["outages_of_other_services"] == []


def test_an_interruption_with_no_end_time_cannot_be_counted(client, store):
    rec = store.data["ou_interruptions"]["OUT-7013"]
    rec["end"] = None
    row = next(x for x in added(client, "REL-301")["interruptions"] if x["id"] == "OUT-7013")
    assert row["standing"] == "cannot be counted" and row["sentence"] == "OUT-7013 cannot be counted: the record holds no end time."


# ------------------------------------------------------------------ the earlier groups are untouched

def test_the_interruption_records_are_not_outages_of_part_1(client, store):
    assert len(store.data["ou_outages"]) == 12
    assert not set(store.data["ou_interruptions"]) & set(store.data["ou_outages"])
    assert all(7013 <= int(i[4:]) <= 7050 for i in store.data["ou_interruptions"])
    assert client.get("/outage/outages/OUT-7013", headers=H).status_code == 404


# ------------------------------------------------------------------ drafts

def test_a_draft_changes_nothing_and_is_not_part_of_the_read(client, store):
    before = copy.deepcopy(get(client, "/reliability-returns/REL-301"))
    outages = copy.deepcopy(store.data["ou_outages"])
    first = post(client, "/reliability-returns/REL-301/drafts", draft_body())
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    assert [r["line"] for r in first["draft"]["rows"]] == list(range(1, 13)) and first["draft"]["rows"][5]["title"] == "SAIDI"
    after = get(client, "/reliability-returns/REL-301")
    assert after["status"] == "to prepare" and after["drafts_on_file"] == {"reliability_returns": 1}
    assert {**after, "drafts_on_file": before["drafts_on_file"]} == before, "nothing but the count of drafts changed"
    assert "return_drafts" not in after and store.data["ou_outages"] == outages
    second = post(client, "/reliability-returns/REL-301/drafts", draft_body(drafted_by="reviewer two"))
    assert second["draft"]["version"] == 2
    listed = get(client, "/reliability-returns/REL-301/drafts")
    assert [v["version"] for v in listed["items"]] == [1, 2] and listed["items"][1]["drafted_by"] == "reviewer two"


def test_a_draft_takes_the_words_an_agent_writes(client):
    body = draft_body(FIGURES_302, MARKS_302, "Proposal: for the regulatory manager, records are missing.")
    body["rows"] = list(reversed(body["rows"]))
    body["rows"][0]["line"] = "Signed for the utility by"
    body["rows"][1]["line"] = "line 11"
    body["rows"][6]["line"] = "SAIDI"
    body["rows"][1]["mark"] = "Missing"
    body["rows"][2]["mark"] = "From_the_records"
    saved = post(client, "/reliability-returns/REL-302/drafts", body)["draft"]
    assert saved["proposal"] == "for the regulatory manager, records are missing"
    assert [r["line"] for r in saved["rows"]] == list(range(1, 13)) and saved["rows"][10]["mark"] == "missing"


def test_a_draft_that_leaves_out_or_repeats_a_line_is_refused_and_says_which(client):
    short = draft_body()
    short["rows"] = [r for r in short["rows"] if r["line"] not in (6, 12)]
    refused = post(client, "/reliability-returns/REL-301/drafts", short, 422)
    assert "Left out: 6, 12." in refused["detail"] and "Nothing was saved." in refused["detail"]
    twice = draft_body()
    twice["rows"][7]["line"] = 7
    refused = post(client, "/reliability-returns/REL-301/drafts", twice, 422)
    assert "Left out: 8." in refused["detail"] and "Given more than once: 7." in refused["detail"]
    strange = draft_body()
    strange["rows"].append({"line": 13, "figure": "1", "mark": "from the records"})
    assert "Not a line of the format: 13." in post(client, "/reliability-returns/REL-301/drafts", strange, 422)["detail"]
    unknown = draft_body()
    unknown["rows"][0]["line"] = "weather"
    assert post(client, "/reliability-returns/REL-301/drafts", unknown, 422)["applied"] is False
    bad = draft_body()
    bad["rows"][0]["mark"] = "fine"
    assert post(client, "/reliability-returns/REL-301/drafts", bad, 422)["applied"] is False
    assert post(client, "/reliability-returns/REL-301/drafts", draft_body(proposal="file it"), 422)["applied"] is False
    assert get(client, "/reliability-returns/REL-301/drafts")["count"] == 0


def test_the_part_has_its_operations_and_nothing_files_a_return(client):
    doc = client.get("/outage/openapi.json").json()
    ops = {op["operationId"]: (m, op["summary"]) for item in doc["paths"].values() for m, op in item.items()}
    mine = {"list_reliability_returns", "get_reliability_return", "save_reliability_return", "list_reliability_return_drafts"}
    assert mine <= set(ops)
    assert [n for n in sorted(mine) if ops[n][0] == "post"] == ["save_reliability_return"]
    assert ops["save_reliability_return"][1].endswith("(draft)")
    assert not [n for n in ops if "file" in n]


# ------------------------------------------------------------------ reset, the scenarios file

def test_reset_puts_the_returns_back_and_leaves_another_systems_draft_alone(client, store):
    fresh = build_all(TODAY_D)
    post(client, "/reliability-returns/REL-301/drafts", draft_body())
    assert client.get("/admin/state", headers=H).json()["changed_by"] == {"outage": ["ou_returns"]}
    put_back = client.post("/admin/reset/outage", headers=H).json()
    assert put_back["applied"] is True and put_back["put_back"] == ["ou_returns"]
    assert store.data == fresh and get(client, "/reliability-returns/REL-301/drafts")["count"] == 0

    saved = client.post("/network/connection-applications/NC-8101/checks", headers=H, json={
        "rows": [{"check": "load", "what_the_application_shows": "Fits.", "mark": "met"}],
        "proposal": "for the connections engineer, complete"})
    if saved.status_code != 200:
        pytest.skip("the network system has no connection check yet")
    post(client, "/reliability-returns/REL-301/drafts", draft_body())
    theirs = copy.deepcopy(store.data["nw_connection_applications"])
    client.post("/admin/reset/outage", headers=H)
    assert store.data["nw_connection_applications"] == theirs and store.data["ou_returns"] == fresh["ou_returns"]


def test_the_count_on_the_landing_page(client):
    counts = client.get("/admin/state", headers=H).json()["counts"]
    assert counts["reliability returns to prepare"] == 2 and counts["outages"] == 12


def test_no_sentence_the_service_returns_holds_a_field_name(client, store):
    def values(node):
        if isinstance(node, dict):
            for v in node.values():
                yield from values(v)
        elif isinstance(node, list):
            for v in node:
                yield from values(v)
        elif isinstance(node, str):
            yield node

    answers = [get(client, "/reliability-returns/REL-309", 404), get(client, "/reliability-returns")]
    for rid in store.data["ou_returns"]:
        answers += [get(client, f"/reliability-returns/{rid}"), get(client, f"/reliability-returns/{rid}/drafts")]
    for answer in answers:
        for text in values(answer):
            assert "_" not in text, text


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.startswith("### The reliability return")
    for cid in CASES + [f"OUT-70{n}" for n in range(10, 22) if n != 11] + ["OUT-7011"]:
        assert cid in text, cid
    for figure in ("36.39", "0.72", "50.69", "19.32", "0.25", "76.82", "42,829", "845", "1,177", "Exactly 3 minutes", "| # |"):
        assert figure in text, figure
    assert "| outage (reliability return) |" in README.read_text(encoding="utf-8")

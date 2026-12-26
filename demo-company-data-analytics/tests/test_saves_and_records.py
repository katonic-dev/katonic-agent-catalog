"""The saves of every agent and the records of the systems, held to what the pages say of them. This file is written by
hand; the generator does not write it."""
import json
import re
from datetime import date, timedelta
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from company_data_analytics.app import create_app
from company_data_analytics.seed import build_all
from company_data_analytics.seed_common import month_name, period_of
from company_data_analytics.seed_reporting_questions import rows_of
from conftest import H, SYSTEMS, TODAY, make_env

SPECS = {s["id"]: s for s in (yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(
    (Path(__file__).resolve().parents[1] / "tools" / "specs").glob("*.yaml"))) if s.get("drafts_path")}
BLANKS = (" ", "\u00a0", "\u200b", "\u3164")
TODAY_D = date.fromisoformat(TODAY)
DAYS = [TODAY_D, date(2026, 12, 25), date(2027, 1, 1), date(2027, 3, 1), date(2027, 3, 31), date(2028, 3, 1),
        date(2028, 12, 31)]


def drafts_path(spec, ident=None):
    return "/%s%s" % (spec["system"], spec["drafts_path"] % (ident or spec["cases"][0]["id"]))


def review(client, spec, ident=None):
    case = next(c for c in spec["cases"] if c["id"] == (ident or spec["cases"][0]["id"]))
    params = {"answer": json.dumps({"picks": case["picks"]})} if "picks" in case else {}
    got = client.get("/%s%s" % (spec["system"], spec["read_path"] % case["id"]), params=params, headers=H)
    assert got.status_code == 200, got.text
    return got.json()


def table(client, spec, ident=None):
    return {m["item"]: m for m in review(client, spec, ident)["added_by_the_company"]["measures"]}


def body_of(client, spec, ident=None):
    """The draft a workflow saves: one row for each measure of the review, its item with its title."""
    rows = [{"item": "%s %s" % (m["item"], m["title"]), "what_the_records_show": m["sentence"], "source": "-",
             "mark": spec["marks"][0]} for m in table(client, spec, ident).values()]
    return {"rows": rows, "proposal": spec["otherwise"], "drafted_by": "a tester"}


# ------------------------------------------------------------ the saves

@pytest.mark.parametrize("agent", SPECS)
def test_every_case_can_be_saved_with_its_own_rows(client, agent):
    spec = SPECS[agent]
    for case in spec["cases"]:
        body = body_of(client, spec, case["id"])
        got = client.post(drafts_path(spec, case["id"]), json=body, headers=H)
        assert got.status_code == 200, (case["id"], got.text)


@pytest.mark.parametrize("agent", SPECS)
def test_a_save_refuses_a_blank_author_item_text_or_source(client, agent):
    spec = SPECS[agent]
    path = drafts_path(spec)
    for blank in BLANKS:
        for field in ("drafted_by", "item", "what_the_records_show", "source"):
            body = body_of(client, spec)
            (body if field == "drafted_by" else body["rows"][-1])[field] = blank
            got = client.post(path, json=body, headers=H)
            assert got.status_code == 422, (field, blank, got.text)
            assert field + ": " in got.json()["detail"] and "is blank" in got.json()["detail"]
            assert got.json()["detail"].endswith("Nothing was saved.")
    assert client.get(path, headers=H).json()["count"] == 0


def test_a_save_with_no_author_is_stored_as_agent(client):
    spec = SPECS["lineage-gap-check"]
    left_out = {k: v for k, v in body_of(client, spec).items() if k != "drafted_by"}
    for body in (left_out, {**left_out, "drafted_by": ""}):
        assert client.post(drafts_path(spec), json=body, headers=H).json()["draft"]["drafted_by"] == "agent"


@pytest.mark.parametrize("agent", SPECS)
def test_a_save_refuses_two_rows_on_one_item_and_a_row_on_none(client, agent):
    spec = SPECS[agent]
    path = drafts_path(spec)
    first = next(iter(table(client, spec)))
    for item in (first + ": said another way", first.upper(), first):
        body = body_of(client, spec)
        body["rows"].append({**body["rows"][0], "item": item})
        got = client.post(path, json=body, headers=H)
        assert got.status_code == 422, (item, got.text)
        assert 'more than one row for "%s"' % item in got.json()["detail"]
        assert got.json()["detail"].endswith("Nothing was saved.")
    for item in ("ZZ-1 one", first + "99"):
        body = body_of(client, spec)
        body["rows"][-1]["item"] = item
        got = client.post(path, json=body, headers=H)
        assert got.status_code == 422, (item, got.text)
        assert 'a row for "%s", which is not an item of the review' % item in got.json()["detail"]
        assert got.json()["detail"].endswith("Nothing was saved.")
    assert client.get(path, headers=H).json()["count"] == 0


def test_an_item_that_starts_with_another_is_its_own_item(client):
    spec = SPECS["semantic-model-draft"]
    starts = [i for i in table(client, spec) if i.startswith("DTT-11")]
    assert len(starts) > 1
    body = body_of(client, spec)
    assert client.post(drafts_path(spec), json=body, headers=H).status_code == 200
    spec = SPECS["dashboard-retirement-review"]
    items = table(client, spec)
    assert "DTB-1" in items and "DTB-10" in items
    assert client.post(drafts_path(spec), json=body_of(client, spec), headers=H).status_code == 200


def test_no_list_shows_the_drafts_saved_on_its_records(client):
    for spec in SPECS.values():
        assert client.post(drafts_path(spec), json=body_of(client, spec), headers=H).status_code == 200
    runs = client.get("/pipelines/runs", headers=H).json()["items"]
    assert "DTR-201" in [r["id"] for r in runs]
    read = []
    for system in sorted({s["system"] for s in SPECS.values()}):
        for path, ops in client.get("/%s/openapi.json" % system, headers=H).json()["paths"].items():
            if "get" not in ops or "{" in path:
                continue
            got = client.get("/%s%s" % (system, path), headers=H)
            if got.status_code == 200 and "items" in got.json():
                read.append("/%s%s" % (system, path))
                held = [k for r in got.json()["items"] if isinstance(r, dict) for k in r if k.endswith("_drafts")]
                assert held == [], path
    assert "/pipelines/runs" in read and len(read) > 20


SENT = {**H, "Content-Type": "application/json"}  # for a body the test writes out itself
HALVES = ("x\ud800", "\udfff", "\ude00\ud83d", "a \udbff b")


def saves_of(client, system):
    """The OpenAPI document of a system, and every operation of it that is not a read, by name."""
    doc = client.get("/%s/openapi.json" % system, headers=H).json()
    return doc, {op["operationId"]: op for item in doc["paths"].values() for method, op in item.items()
                 if method != "get" and isinstance(op, dict) and "operationId" in op}


def test_the_saves_are_the_only_operations_that_take_a_body(client):
    named = [name for system in SYSTEMS for name in saves_of(client, system)[1]]
    assert sorted(named) == sorted(s["save_op"] for s in SPECS.values()) and len(named) == 33


def text_fields(client, spec):
    """Every field of the body of a save that takes a text, as (the field, whether it is a field of a row)."""
    doc, saves = saves_of(client, spec["system"])
    forms = doc["components"]["schemas"]
    body = forms[saves[spec["save_op"]]["requestBody"]["content"]["application/json"]["schema"]["$ref"].split("/")[-1]]
    row = forms[body["properties"]["rows"]["items"]["$ref"].split("/")[-1]]
    found = [(name, form, held is row) for held in (body, row) for name, form in held["properties"].items()
             if name != "rows"]
    assert all(form["type"] == "string" for _, form, _ in found)
    assert sorted(name for name, _, _ in found) == ["drafted_by", "item", "mark", "proposal", "source", "summary",
                                                    "what_the_records_show"]
    return [(name, in_row) for name, _, in_row in found]


def with_text(body, name, in_row, text):
    """The body with the text in one field, of its last row where it is a field of a row."""
    body = {**body, "rows": [dict(row) for row in body["rows"]]}
    (body["rows"][-1] if in_row else body)[name] = text
    return body


@pytest.mark.parametrize("agent", SPECS)
def test_a_save_refuses_half_of_a_character_pair_in_every_text(client, agent):
    spec = SPECS[agent]
    path, body = drafts_path(spec), body_of(client, spec)
    assert client.post(path, json=body, headers=H).status_code == 200
    before, record = client.get(path, headers=H).json(), review(client, spec)
    quiet = TestClient(client.app, raise_server_exceptions=False)
    for name, in_row in text_fields(client, spec):
        for half in HALVES:
            got = quiet.post(path, content=json.dumps(with_text(body, name, in_row, half)), headers=SENT)
            assert got.status_code == 422, (name, ascii(half), got.text)
            said = got.json()["detail"]
            place = "body.rows.%d.%s: " % (len(body["rows"]) - 1, name) if in_row else "body.%s: " % name
            assert place in said and "half of a character pair" in said and said.endswith("Nothing was saved."), said
            after = quiet.get(path, headers=H)
            assert after.status_code == 200 and after.json() == before, (name, ascii(half))
    assert review(client, spec) == record


@pytest.mark.parametrize("agent", SPECS)
def test_a_save_over_mcp_refuses_half_of_a_character_pair_in_every_text(client, agent):
    spec = SPECS[agent]
    body = body_of(client, spec)
    quiet = TestClient(client.app, raise_server_exceptions=False)
    for name, in_row in text_fields(client, spec):
        call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": spec["save_op"], "arguments": {
            spec["id_field"]: spec["cases"][0]["id"], **with_text(body, name, in_row, HALVES[0])}}}
        got = quiet.post("/%s/mcp" % spec["system"], content=json.dumps(call), headers=SENT)
        assert got.status_code == 200, (name, got.text)
        said = got.json()["result"]
        assert said["isError"] and said["content"][0]["text"].startswith("HTTP 422"), (name, said)
        assert "half of a character pair" in said["content"][0]["text"]
        assert said["content"][0]["text"].endswith("Nothing was saved.")
    assert client.get(drafts_path(spec), headers=H).json()["count"] == 0


@pytest.mark.parametrize("agent", SPECS)
def test_a_save_keeps_every_text_that_can_be_written(client, agent):
    spec = SPECS[agent]
    path, sound = drafts_path(spec), body_of(client, spec)
    for text in ("\U0001f600", "a \U0001d11e b \U0010ffff", "\ufffd \ud7ff\ue000\uffff",
                 "caf\u00e9 \u6f22\u5b57 " * 5000):
        body = {**sound, "summary": text, "drafted_by": text}
        for name in ("what_the_records_show", "source"):
            body = with_text(body, name, True, text)
        body = with_text(body, "item", True, sound["rows"][-1]["item"] + " " + text)  # a row is about an item of the review
        for escaped in (True, False):  # the character as a full pair of escapes, and as itself
            got = client.post(path, content=json.dumps(body, ensure_ascii=escaped).encode("utf-8"), headers=SENT)
            assert got.status_code == 200, (ascii(text[:20]), got.text[:300])
            draft = client.get(path, headers=H).json()["items"][-1]
            assert {k: draft[k] for k in body} == body


def test_a_state_file_that_holds_half_of_a_character_pair_is_read(tmp_path):
    env = make_env(DATA_DIR=str(tmp_path))
    first = TestClient(create_app(env))
    for spec in SPECS.values():
        body = {**with_text(body_of(first, spec), "source", True, "x HALF"), "summary": "HALF y", "drafted_by": "z HALF"}
        assert first.post(drafts_path(spec), json=body, headers=H).status_code == 200
    held, = tmp_path.glob("*.json")
    held.write_text(held.read_text(encoding="utf-8").replace("HALF", "\\ud800"), encoding="utf-8")
    client = TestClient(create_app(env), raise_server_exceptions=False)
    for agent, spec in SPECS.items():
        got = client.get(drafts_path(spec), headers=H)
        assert got.status_code == 200, (agent, got.text)
        draft, = got.json()["items"]
        assert (draft["rows"][-1]["source"], draft["summary"], draft["drafted_by"]) == ("x \ufffd", "\ufffd y", "z \ufffd")
        body = body_of(client, spec)  # reads the record, which answers too
        assert client.post(drafts_path(spec), json=body, headers=H).json()["draft"]["version"] == 2
        assert [d["version"] for d in client.get(drafts_path(spec), headers=H).json()["items"]] == [1, 2]


# ------------------------------------------------------------ one figure for one month

def month_rows(day, back):
    return [r for r in rows_of("DTT-14", day) if r["Day"][:7] == period_of(day, back)]


@pytest.mark.parametrize("day", DAYS)
def test_the_last_month_of_the_series_is_the_total_of_the_daily_table(day):
    held = [s for s in build_all(day)["rp_series"].values() if s["month"] == period_of(day, 1)]
    for metric, column in (("DTL-1", "Revenue"), ("DTL-2", "Orders")):
        cells = {(s["region"], s["channel"]): s["value"] for s in held if s["metric_id"] == metric}
        for (region, channel), value in cells.items():
            rows = [r[column] for r in month_rows(day, 1) if (r["Region"], r["Channel"]) == (region, channel)]
            assert value == round(sum(rows), 2), (metric, region, channel)


@pytest.mark.parametrize("day", DAYS)
def test_a_movement_keeps_its_reading_on_every_date(day):
    client = TestClient(create_app(make_env(COMPANY_TODAY=day.isoformat())))
    spec = SPECS["kpi-movement-breakdown"]
    said = {c["id"]: [m["standing"] for m in table(client, spec, c["id"]).values()] for c in spec["cases"]}
    assert said["DTKM-201"] == ["rose", "concentrated", "spread", "offsets"]
    assert said["DTKM-202"] == ["fell", "concentrated", "concentrated", "offsets"]
    assert said["DTKM-203"][0] == "flat"
    assert "exactly 0.5%" in table(client, spec, "DTKM-204")["DT-KM-1"]["sentence"]


@pytest.mark.parametrize("day", DAYS)
def test_a_reconciliation_shows_the_figures_of_the_series(day):
    data = build_all(day)
    total = {m: round(sum(s["value"] for s in data["rp_series"].values()
                          if s["metric_id"] == "DTL-1" and s["month"] == m), 2)
             for m in (period_of(day, 1), period_of(day, 2))}
    shown = {}
    for r in data["rp_reconciliations"].values():
        for report in (r["report_a"], r["report_b"]):
            shown.setdefault((report["dashboard_id"], r["month"]), set()).add(report["figure"])
    assert all(len(figures) == 1 for figures in shown.values()), shown
    for month, figure in total.items():
        assert shown[("DTB-1", month)] == {figure}


@pytest.mark.parametrize("day", DAYS)
def test_an_edition_shows_the_figures_of_the_table_it_reads(day):
    editions = build_all(day)["rp_editions"]
    weeks = [{(day - timedelta(days=n)).isoformat() for n in range(first, first + 7)} for first in (1, 8)]
    stock = [[r for r in rows_of("DTT-18", day) if r["Day"] in week] for week in weeks]
    for cell in editions["DTPB-701"]["cells"]:
        site = cell["label"].split(", ")[1]
        cover = [[r["DaysOfCover"] for r in rows if r["Site"] == site] for rows in stock]
        assert [round(sum(c) / len(c), 1) for c in cover] == [cell["this"], cell["before"]], site
    sales = [[r for r in rows_of("DTT-14", day) if r["Day"] in week] for week in weeks]
    orders, revenue = editions["DTPB-703"]["cells"]
    assert [sum(r["Orders"] for r in rows) for rows in sales] == [orders["this"], orders["before"]]
    assert [round(sum(r["Revenue"] for r in rows)) for rows in sales] == [revenue["this"], revenue["before"]]


@pytest.mark.parametrize("day", DAYS)
def test_a_week_has_one_first_time_fix_rate_for_each_region(day):
    client = TestClient(create_app(make_env(COMPANY_TODAY=day.isoformat())))
    edition = review(client, SPECS["dashboard-summary-draft"], "DTPB-702")
    monday = day - timedelta(days=day.weekday() + 7)
    assert (edition["period_from"], edition["period_to"]) == (monday.isoformat(), (monday + timedelta(days=6)).isoformat())
    picks = [("metric", "DTL-3", "first-time fix rate"), ("breakdown", "region", "across the regions"),
             ("period", "last full week", "over the last four weeks")]
    answer = json.dumps({"picks": [dict(zip(("item", "choice", "quote"), p)) for p in picks]})
    got = client.get("/reporting/questions/DTJ-302/answer-review", params={"answer": answer}, headers=H).json()
    figures = {m["item"]: m for m in got["added_by_the_company"]["measures"]}["DT-QA-5"]["facts"]["figures"]
    rows = {(r["Region"], r["WeekStarts"]): r for r in rows_of("DTT-20", day)}
    weeks = [(monday - timedelta(days=n)).isoformat() for n in (0, 7)]
    north, south, visits = edition["cells"]
    for region, cell in (("North", north), ("South", south)):
        assert cell["label"] == "First-time fix rate, " + region
        assert cell["this"] == round(figures[region] * 100, 1), region
        assert [cell["this"], cell["before"]] == [round(rows[region, w]["FirstTimeFixRate"] * 100, 1) for w in weeks]
    assert visits["label"] == "Visits, North"
    assert [visits["this"], visits["before"]] == [rows["North", w]["Visits"] for w in weeks]
    # the case keeps its reading: North's rate fell the most, and the note's figure is a cell's
    assert north["this"] < north["before"] and north["before"] - north["this"] > abs(south["this"] - south["before"])
    assert table(client, SPECS["dashboard-summary-draft"], "DTPB-702")["DT-DS-3"]["standing"] == "all in the report"
    assert table(client, SPECS["analysis-query-check"], "DTAN-103")["DT-AQ-5"]["standing"] == "matches"


# ------------------------------------------------------------ the council's register

@pytest.mark.parametrize("day", DAYS)
def test_a_council_pack_is_of_the_company_dates_own_months(day):
    data = build_all(day)
    assert [p["month"] for p in data["ca_council_packs"].values()] == [period_of(day, n) for n in (0, 1, 2)]
    for item, back in (("DTGI-2", 1), ("DTGI-7", 2)):
        assert data["ca_council_items"][item]["title"].endswith(" in " + month_name(period_of(day, back)).split()[0])


def test_a_council_item_says_what_its_record_says(client, store):
    items = store.data["ca_council_items"]
    assert items["DTGI-2"]["record_id"] == "DTSC-801"
    said = table(client, SPECS["data-quality-scorecard"], "DTSC-801")["Validity"]["sentence"]
    figures = re.findall(r"\d+\.\d", items["DTGI-2"]["words"])
    assert len(figures) == 3 and all(f + "%" in said for f in figures), (figures, said)
    # an item on a review or a scorecard that is still open does not say that it closed or how it ended
    assert items["DTGI-7"]["record_id"] is None and items["DTGI-8"]["record_id"] is None
    people = [t["owner_id"] for t in store.data["ca_tables"].values() if t["name"].startswith("people.")]
    assert items["DTGI-8"]["owner_id"] in people


# ------------------------------------------------------------ one description of a dashboard

def test_a_dashboard_reads_the_same_tables_wherever_it_is_described(store):
    data = store.data
    for ident, board in data["rp_dashboards"].items():
        columns = {r["table_id"] for r in data["ca_column_reads"].values() if r["asset_id"] == ident}
        assert columns == set(board["reads"]), ident
        assert {e["from_id"] for e in data["ca_lineage_edges"].values() if e["to_id"] == ident} <= columns, ident
        assert {u["table_id"] for u in data["rp_metric_uses"].values() if u["source_id"] == ident} <= columns, ident
        for r in data["rp_reconciliations"].values():
            for report in (r["report_a"], r["report_b"]):
                assert report["dashboard_id"] != ident or report["table"] in columns, (r["id"], ident)


def test_a_column_read_or_a_filter_names_a_column_its_table_holds(store):
    data = store.data
    held = {t: {c["name"] for c in table_["columns"]} for t, table_ in data["ca_tables"].items()}
    for r in data["ca_column_reads"].values():
        assert set(r["columns"]) <= held[r["table_id"]], r["id"]
    filters = [(report["table"], f) for r in data["rp_reconciliations"].values()
               for report in (r["report_a"], r["report_b"]) for f in report["filters"]]
    filters += [(u["table_id"], u["filter"]) for u in data["rp_metric_uses"].values() if u["filter"]]
    statuses = next(c for c in data["pi_profiles"]["DTQ-501"]["columns"] if c["name"] == "Status")["values"]
    assert filters
    for table_id, words in filters:
        assert words.split()[0] in held[table_id], (table_id, words)
        assert set(re.findall(r"'([^']+)'", words)) <= set(statuses)


def test_a_dashboard_is_worked_out_one_way(store):
    data = store.data
    used = {u["source_id"]: (u["expression"], u["table_id"], u["filter"]) for u in data["rp_metric_uses"].values()
            if u["name"].lower() in ("net revenue", "sales")}
    for r in data["rp_reconciliations"].values():
        for report in (r["report_a"], r["report_b"]):
            if report["dashboard_id"] in used:
                said = (report["expression"], report["table"], "".join(report["filters"]))
                assert said == used[report["dashboard_id"]], (r["id"], report["dashboard_id"])


@pytest.mark.parametrize("day", DAYS)
def test_a_dashboard_has_one_refresh(day):
    data = build_all(day)
    states = {s["asset_id"]: s for s in data["ca_asset_states"].values()}
    assert states["DTB-5"]["refresh"] == "every month"
    assert states["DTB-5"]["last_refreshed_at"] == day.replace(day=1).isoformat() + "T06:00"
    for r in data["rp_reconciliations"].values():
        for report in (r["report_a"], r["report_b"]):
            state = states.get(report["dashboard_id"])
            if state:
                monthly = report["as_of"] == "refreshed at 06:00 on the first of the month"
                assert state["refresh"] == ("every month" if monthly else "every hour"), report["dashboard_id"]
    assert states["DTB-6"]["refresh"] == "every 15 minutes"
    client = TestClient(create_app(make_env(COMPANY_TODAY=day.isoformat())))
    assert table(client, SPECS["trusted-data-asset-finder"], "DTA-701")["DTB-5"]["standing"] == "trusted"


# ------------------------------------------------------------ models, codes and runs

def test_no_model_is_trained_on_data_later_than_itself(store):
    data = store.data
    for ident, entry in data["mo_registry"].items():
        until = data["mo_training_sets"][entry["training_set_id"]]["period_to"]
        dates = [v["on"] for v in data["mo_validations"].values() if v["entry_id"] == ident]
        dates += [p["since"] for p in data["mo_deployments"].values() if p["entry_id"] == ident]
        dates += [entry["record_signed_on"]] if entry["record_signed_on"] else []
        assert all(until < d for d in dates), (ident, until, dates)


def test_a_visit_has_the_same_outcomes_wherever_it_is_held(store):
    data = store.data
    codes = {c["code"] for c in data["ma_internal_codes"].values() if c["list_id"] == "DTCL-1"}
    profile = next(c for c in data["pi_profiles"]["DTQ-504"]["columns"] if c["name"] == "Outcome")
    assert set(profile["values"]) == codes
    assert {u["code"] for u in data["ma_code_uses"].values() if u["list_id"] == "DTCL-1"} == codes
    assert {row["Outcome"] for row in data["ca_doc_requests"]["DTDR-404"]["sample"]} <= codes
    assert all(code in data["ca_column_dictionary"]["Outcome"]["holds"] for code in codes)


def test_the_run_log_says_why_the_stock_cover_table_is_old(store):
    data = store.data
    state = next(s for s in data["ca_asset_states"].values() if s["asset_id"] == "DTT-18")
    runs = [r for r in data["pi_runs"].values() if r["pipeline_id"] == "DTP-3"]
    later = [r for r in runs if r["started_at"] > state["last_refreshed_at"]]
    assert later
    for run in runs:
        built = {s["name"]: s["status"] for s in run["steps"]}["build stock cover"]
        assert built == ("skipped" if run in later else "succeeded"), run["id"]
        assert ("skipped: the lock of the 05:00 run is still on ops.StockCover" in " ".join(run["log"])) == (run in later)

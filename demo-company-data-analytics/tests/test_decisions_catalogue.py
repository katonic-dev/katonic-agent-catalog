"""The changes a member of staff makes in the data catalogue: the description of a queued table published, and a table
certified. Every row of the tables in scenarios/catalogue-decisions.md is here."""
import json
from datetime import date

import pytest
from fastapi.testclient import TestClient

from company_data_analytics import events
from company_data_analytics.app import create_app
from company_data_analytics.seed import build_all
from company_data_analytics.systems.catalogue_decisions import FEWEST_WORDS, is_a_sentence, matches_a_pattern, still_to_classify
from conftest import H, TODAY, make_env
from test_decisions_warehouse import DAYS, done, over_mcp, post, read, refused

PUBLISHED, CERTIFIED = "Nothing was published.", "Nothing was certified."
STEWARD, LEAD = "EMP-3737", "EMP-3723"
TERM = {"item": "business term", "choice": "DTG-8", "quote": "the customer to call"}
GRAIN = {"item": "grain", "choice": "one row per CallbackId", "quote": "One row per callback"}
PICKS = [TERM, GRAIN]
REGION = [TERM, {"item": "grain", "choice": "one row per Region", "quote": "GROUP BY Region"}]
WORDS = "One row for each callback a customer asked for on the support line."
COLUMNS = [{"column": "CallbackId", "holds": "The callback's number in the support system."},
           {"column": "ContactName", "holds": "The person to call back."},
           {"column": "ContactPhone", "holds": "The number to call."},
           {"column": "RequestedDate", "holds": "The day the callback is asked for."}]


def measures(client, picks, ident="DTDR-405") -> list:
    r = client.get(f"/catalogue/doc-requests/{ident}/doc-review", headers=H, params={"answer": json.dumps({"picks": picks})})
    assert r.status_code == 200, r.text
    return r.json()["added_by_the_company"]["measures"]


def save(client, picks=PICKS, ident="DTDR-405", **marks) -> int:
    rows = [{"item": f"{m['item']} {m['title']}", "what_the_records_show": m["sentence"], "source": m["source"],
             "mark": marks.get(m["item"].replace("-", "_"), m["standing"])} for m in measures(client, picks, ident)]
    r = client.post(f"/catalogue/doc-requests/{ident}/descriptions", headers=H, json={
        "rows": rows, "proposal": "for the steward, approve or change the description before it is published"})
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def publish(client, who=STEWARD, ident="DTDR-405", **more):
    return post(client, f"/catalogue/doc-requests/{ident}/publish", {
        "decided_by": who, "draft_version": 1, "picks": PICKS, "description": WORDS, "columns": COLUMNS, **more})


def certify(client, ident, who=LEAD, **more):
    return post(client, f"/catalogue/tables/{ident}/certification", {"decided_by": who, **more})


def reset(client, system="catalogue", day=TODAY):
    assert client.post(f"/admin/reset/{system}", headers=H).status_code == 200
    data = client.app.state.ctx.store.data
    assert data == build_all(date.fromisoformat(day))


# ------------------------------------------------------------------ the planted cases, on every date

@pytest.mark.parametrize("day", DAYS)
def test_the_planted_cases_hold_on_every_date(day):
    with TestClient(create_app(make_env(COMPANY_TODAY=day))) as client:
        assert [(m["item"], m["standing"]) for m in measures(client, PICKS)] == [
            ("DT-TD-1", "proposed"), ("DT-TD-2", "proposed"), ("DT-TD-3", "gaps"), ("DT-TD-4", "no description")]
        save(client)
        refused(client, publish, LEAD, closing=PUBLISHED, says="By DT-AU-61 it is held by the data steward, Cubert Trewartha (EMP-3737)")
        refused(client, publish, columns=COLUMNS[:3], closing=PUBLISHED, says=("RequestedDate has no entry in the column dictionary", "DT-TD-3"))
        assert save(client, REGION) == 2
        refused(client, publish, picks=REGION, draft_version=2, closing=PUBLISHED, says=(
            "the sample of 3 rows holds 2 rows with Region North, so the grain does not hold", "The grain is not settled (DT-TD-2)"))

        refused(client, certify, "DTT-24", STEWARD, closing=CERTIFIED, says="By DT-AU-62 it is held by the data governance lead, Sidony Polwhele (EMP-3723)")
        refused(client, certify, "DTT-25", closing=CERTIFIED, says=(
            "DTT-25 support.CallbackRequests cannot be certified (DTPL-5)", "holds no description of it", "no quality check covers it",
            "in DTPF-404 the privacy steward has yet to classify ContactName, ContactPhone and ServicePhone"))
        said = refused(client, certify, "DTT-21", closing=CERTIFIED, says=("no description of it", "no quality check covers it"))
        assert "classify" not in said
        refused(client, certify, "DTT-14", closing=CERTIFIED, says="DTT-14 sales.DailyRevenue is certified already.")

        made = done(publish(client))
        assert (made["table"]["description"], made["table"]["described_on"], made["table"]["certified"]) == (WORDS, day, False)
        refused(client, publish, closing=PUBLISHED, says="A decision is already recorded on DTDR-405, by Cubert Trewartha (EMP-3737)")
        assert "description" not in refused(client, certify, "DTT-25", closing=CERTIFIED)
        made = done(certify(client, "DTT-24"))
        assert made["decision"]["checks"][0] == "DTN-5" and made["table"]["certified"] is True
        refused(client, certify, "DTT-24", closing=CERTIFIED, says="A decision is already recorded on DTT-24, by Sidony Polwhele")
        reset(client, day=day)


# ------------------------------------------------------------------ publish_table_description

def test_the_description_is_on_the_request_and_the_table_and_the_reset_gives_the_start_back(client):
    save(client)
    done(publish(client, note="Agreed with the support team."))
    table = read(client, "/catalogue/tables/DTT-25")
    assert table["column_descriptions"] == COLUMNS + [{"column": "Region", "holds": "The sales or service region: North, South, East or West."}]
    held = client.get("/catalogue/doc-requests/DTDR-405/doc-review", headers=H, params={"answer": json.dumps({"picks": PICKS})}).json()
    assert held["status"] == "published" and held["description"] == WORDS and held["described_on"] == TODAY
    assert held["added_by_the_company"]["standing_by_item"]["DT-TD-4"] == "description held"
    assert held["decision"] == {
        "decision": "publish", "decided_by": STEWARD, "decided_on": TODAY, "as": "data steward", "rule_ids": ["DT-AU-61"],
        "draft_version": 1, "reason": None, "note": "Agreed with the support team.", "business_term": "DTG-8",
        "grain": "one row per CallbackId", "description": WORDS, "columns": COLUMNS}
    assert "ContactPhone" not in client.app.state.ctx.store.data["ca_column_dictionary"]
    reset(client)


def test_a_part_that_is_not_settled_is_not_published(client):
    for picks, says in (([GRAIN], "The answer gives no pick for the business term. The business term is not settled (DT-TD-1)"),
                        ([{**TERM, "choice": "none"}, GRAIN], "none of the 8 choices"),
                        ([TERM, {**GRAIN, "choice": "one row per Day"}], "The grain is not settled (DT-TD-2)"),
                        ([TERM, {**GRAIN, "quote": "one row per order"}], "hold those words"),
                        ([], "gives no pick")):
        version = save(client, picks)
        refused(client, publish, picks=picks, draft_version=version, closing=PUBLISHED, says=says)


def test_the_draft_is_the_one_the_picks_were_measured_for(client):
    refused(client, publish, closing=PUBLISHED, says="DTDR-405 has no saved table description with version 1")
    save(client)
    refused(client, publish, picks=REGION, closing=PUBLISHED, says="Version 1 marks DT-TD-2 proposed, and the records now show not unique")
    other = {"item": "business term", "choice": "DTG-1", "quote": "the customer to call"}
    refused(client, publish, picks=[other, GRAIN], closing=PUBLISHED, says="Version 1 does not name DTG-1 on DT-TD-1")
    save(client, DT_TD_4="description held")
    refused(client, publish, draft_version=2, closing=PUBLISHED, says="marks DT-TD-4 description held, and the records now show no description")


def test_a_description_is_a_sentence_and_every_column_is_one_of_the_table(client):
    save(client)
    for text in ("Callbacks.", "One row for each callback", "Visits", "a. b.", "\u3164 \u115f \u3164.", "One row \u3164."):
        assert not is_a_sentence(text)
        refused(client, publish, description=text, closing=PUBLISHED, says="one sentence at least (DTSD-4)")
    refused(client, publish, description="\u3164 \u115f \u3164.", closing=PUBLISHED, says=f"{FEWEST_WORDS} words or more, with a full stop")
    assert is_a_sentence('It is one row per "callback."') and is_a_sentence("Uma linha por chamada. ") and is_a_sentence("One row per call (or visit).")
    for text in ("", " ", "\u200b", "\u3164", None, "x\ud800"):
        refused(client, publish, description=text, status=422, says="body.description")
        refused(client, publish, columns=[{"column": "ContactName", "holds": text}], status=422, says="holds")
    refused(client, publish, columns=[*COLUMNS, {"column": "Segment", "holds": "The segment."}], closing=PUBLISHED, says="holds no column Segment (DT-TD-3)")
    refused(client, publish, columns=[*COLUMNS, {"column": "contactphone ", "holds": "Again."}], status=422, says="is given twice")
    refused(client, publish, columns=[], closing=PUBLISHED, says="CallbackId, ContactName, ContactPhone and RequestedDate have no entry")
    refused(client, publish, columns=[*COLUMNS[:3], {"column": "RequestedDate", "holds": "The day after CreatedAt."}],
            closing=PUBLISHED, says="RequestedDate names CreatedAt, which neither the table nor")
    refused(client, publish, picks=[*PICKS, GRAIN], status=422, says="is given twice")
    # the steward's own words may stand in place of the dictionary's, for this table
    own = [*COLUMNS, {"column": " region", "holds": "The region of the customer who asked."}]
    assert done(publish(client, columns=own))["table"]["column_descriptions"][-1] == {"column": "Region", "holds": own[-1]["holds"]}


def test_every_request_on_a_table_gives_the_description_the_catalogue_holds(client, store):
    ident = events.simulate(store, "table-to-document")["item_id"]
    case = [{"item": "business term", "choice": "DTG-2", "quote": "net revenue"},
            {"item": "grain", "choice": "one row per Day, Region and Channel", "quote": "GROUP BY OrderDate, Region, Channel"}]
    for each in ("DTDR-401", ident):
        save(client, case, each)
    text = "One row for each day, region and channel, with the net revenue."
    refused(client, publish, STEWARD, "DTDR-401", picks=case, columns=[], description=text, closing=PUBLISHED, says="Hollis Bodinnar (EMP-3724)")
    done(publish(client, "EMP-3724", "DTDR-401", picks=case, columns=[], description=text))
    assert store.data["ca_doc_requests"][ident]["description"] == text and store.data["ca_doc_requests"][ident]["status"] != "published"
    refused(client, publish, "EMP-3724", ident, picks=case, columns=[], closing=PUBLISHED, says="the records now show description held")


# ------------------------------------------------------------------ certify_table

def test_a_certified_table_says_who_signed(client):
    done(certify(client, "dtt-24", note="Signed at the council."))
    table = read(client, "/catalogue/tables/DTT-24")
    assert table["certified"] is True and table["certification"]["decided_by"] == LEAD and table["certification"]["as"] == "data governance lead"
    assert table["certification"]["decided_on"] == TODAY and table["certification"]["note"] == "Signed at the council."
    assert next(t for t in read(client, "/catalogue/tables")["items"] if t["id"] == "DTT-24")["certified"] is True
    reset(client)


def test_the_patterns_are_those_of_the_field_scan_review(client, store):
    for s in store.data["wh_field_scans"].values():
        review = read(client, f"/warehouse/field-scans/{s['id']}/review")["added_by_the_company"]["standing_by_item"]
        assert {c["name"]: matches_a_pattern(store.data, c) for c in s["columns"]} == {i: x != "no pattern" for i, x in review.items()}
        table = store.data["ca_tables"][s["table_id"]]
        assert still_to_classify(store.data, table).get(s["id"], []) == [i for i, x in review.items() if x == "not classified"]


# ------------------------------------------------------------------ odd input and MCP

def test_odd_input_is_refused_and_changes_nothing(client):
    save(client)
    for version in (0, True, "1", 1.5, None):
        refused(client, publish, draft_version=version, status=422, says="body.draft_version")
    for field, value in (("note", "x\ud800"), ("picks", None), ("picks", [{**TERM, "quote": "\udfff"}]), ("columns", {"Region": "x"}),
                         ("columns", [{**COLUMNS[0], "type": "text"}]), ("unknown", 1)):
        refused(client, publish, status=422, says=field, **{field: value})
    refused(client, publish, "EMP-9999", closing=PUBLISHED, status=404, says="No employee with id EMP-9999")
    refused(client, publish, STEWARD, "DTDR-999", closing=PUBLISHED, status=404, says="DTDR-999")
    refused(client, certify, "DTT-99", closing=CERTIFIED, status=404, says="No table with id DTT-99")
    refused(client, certify, "DTT-24", "EMP-9999", closing=CERTIFIED, status=404, says="No employee")
    refused(client, certify, "DTT-24", note="\ud800", status=422, says="body.note")
    refused(client, certify, "DTT-24", decision="certify", status=422, says="decision")
    done(publish(client, draft_version=1.0, columns=COLUMNS))


def test_the_changes_over_mcp_are_as_over_http(client, store):
    save(client)
    was = json.dumps(store.data)
    sent = {"decided_by": STEWARD, "draft_version": 1, "picks": PICKS, "description": WORDS, "columns": COLUMNS}
    for name, ids, body, http in (("publish_table_description", {"doc_request_id": "DTDR-405"}, sent, lambda: publish(client)),
                                  ("certify_table", {"table_id": "DTT-24"}, {"decided_by": LEAD}, lambda: certify(client, "DTT-24"))):
        failed, text = over_mcp(client, "catalogue", name, **ids, **{**body, "decided_by": "EMP-3018"})
        assert failed and text.startswith("HTTP 409") and json.dumps(store.data) == was
        failed, text = over_mcp(client, "catalogue", name, **ids, **body)
        assert not failed, text
        store.data = json.loads(was)
        assert done(http()) == json.loads(text)
        store.data = json.loads(was)

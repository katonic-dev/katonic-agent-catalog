"""The changes of three systems on one table, in turn: DTT-25 support.CallbackRequests goes from an internal table that nobody
has classified, checked or described to a certified one. The table is in scenarios/catalogue-decisions.md."""
import re
from datetime import date

import pytest
from fastapi.testclient import TestClient

from company_data_analytics.app import create_app
from company_data_analytics.seed import build_all
from conftest import H, make_env
from test_decisions_catalogue import CERTIFIED, COLUMNS, LEAD, PUBLISHED, certify, publish
from test_decisions_catalogue import save as save_description
from test_decisions_pipelines import draft as save_pipeline_draft
from test_decisions_pipelines import review as pipeline_review
from test_decisions_warehouse import GRANTED, access, column, done, measures, post, read, refused, save

OWNER, PRIVACY = "EMP-3043", "EMP-3731"
SUPPORT_LINE = "It is the company's own support line."
SIX = [*COLUMNS, {"column": "ServicePhone", "holds": "The company's own support line."}]


def approve_check(client, name, who=OWNER):
    return post(client, f"/pipelines/column-profiles/DTQ-505/checks/{name}/decision",
                {"decided_by": who, "draft_version": 1, "decision": "approve"})


def missing(client) -> str:
    """What keeps the table from being certified, as the refusal lists it."""
    said = refused(client, certify, "DTT-25", closing=CERTIFIED)
    return re.fullmatch(r"DTT-25 support\.CallbackRequests cannot be certified \(DTPL-5\): (.*)\. " + CERTIFIED, said)[1]


@pytest.mark.parametrize("day", ["2026-11-30", "2026-12-25", "2028-02-29", "2028-12-31"])
def test_an_internal_table_nobody_described_becomes_a_certified_one(day):
    with TestClient(create_app(make_env(COMPANY_TODAY=day))) as client:
        assert missing(client).count("; ") == 2
        assert save(client, "access", "DTY-809") == 1  # checked while the table is internal

        # 1. the privacy steward classifies the columns
        assert save(client, "scan", "DTPF-404") == 1
        for name in ("ContactName", "ContactPhone"):
            done(column(client, name, PRIVACY, "personal"))
        assert missing(client).endswith("has yet to classify ServicePhone")
        done(column(client, "ServicePhone", PRIVACY, "not personal", reason=SUPPORT_LINE))
        assert "classify" not in missing(client)

        # 2. the data owner approves a check
        assert save_pipeline_draft(client, "DTQ-505") == 1
        monitor = done(approve_check(client, "ContactPhone"))["monitor"]
        assert (monitor["id"], monitor["table_id"], monitor["readings"]) == ("DTN-91", "DTT-25", [])
        assert "already checked" in str(pipeline_review(client, "DTQ-505")["added_by_the_company"]["standing_by_item"])
        assert re.fullmatch(r"the catalogue holds no description of it, which .*, publishes", missing(client))

        # 3. the data steward publishes the description, of the column the scan added as well
        assert save_description(client) == 1
        refused(client, publish, closing=PUBLISHED, says="ServicePhone has no entry in the column dictionary")
        done(publish(client, columns=SIX))

        # 4. the data governance lead certifies the table
        made = done(certify(client, "DTT-25"))
        assert made["decision"]["checks"] == ["DTN-91"] and made["decision"]["decided_by"] == LEAD
        table = read(client, "/catalogue/tables/DTT-25")
        assert (table["certified"], table["classification"], len(table["column_descriptions"])) == (True, "personal", 6)
        assert table["certification"] == made["decision"]

        # the request checked while the table was internal carries no approval until it is checked again
        refused(client, access, "DTY-809", OWNER, closing=GRANTED, says="Version 1 marks DT-AR-1 allowed")
        assert save(client, "access", "DTY-809") == 2
        assert {i: m["standing"] for i, m in measures(client, "access", "DTY-809").items() if i != "DT-AR-4"} == {
            "DT-AR-1": "not allowed", "DT-AR-2": "narrower", "DT-AR-3": "too long"}
        for who in (OWNER, PRIVACY, LEAD):
            held = done(access(client, "DTY-809", who, version=2, days=90, reason="The field team calls these customers back."))
        assert held["grant"]["id"] == "DTGR-91" and "ContactName" not in held["grant"]["columns"]
        assert client.post("/admin/reset", headers=H).status_code == 200
        assert client.app.state.ctx.store.data == build_all(date.fromisoformat(day))


def test_the_steps_are_made_in_another_order_and_the_table_is_still_certified(client):
    save_description(client)
    done(publish(client))
    save_pipeline_draft(client, "DTQ-505")
    done(approve_check(client, "CallbackId"))
    save(client, "scan", "DTPF-404")
    for name in ("ContactName", "ContactPhone"):
        done(column(client, name, PRIVACY, "personal"))
    done(column(client, "ServicePhone", PRIVACY, "not personal", reason=SUPPORT_LINE))
    assert done(certify(client, "DTT-25"))["table"]["certified"] is True

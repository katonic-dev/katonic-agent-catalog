"""The names of people and the figures every system takes: a name holds a character that can be read, a figure is finite, a date is a date."""

import importlib
import json
import pkgutil
import re
from typing import get_type_hints

import pytest
from pydantic import BaseModel, ValidationError, create_model

import bank.systems
from conftest import H

BLANKS = ["   ", "\t", "\u00a0", "\u200b", "\u2800", "\u3164", "\u115f\u1160", "\uffa0", "\U0001d159", "\u200b \ufe0f"]
NOT_FINITE = [float("nan"), float("inf"), float("-inf")]


def fields():
    """Every field of every body the systems take: the name of its place, and a model that holds it alone."""
    for module in pkgutil.iter_modules(bank.systems.__path__):
        m = importlib.import_module(f"bank.systems.{module.name}")
        for name, model in vars(m).items():
            if isinstance(model, type) and issubclass(model, BaseModel) and model.__module__ == m.__name__:
                hints = get_type_hints(model, include_extras=True)
                for field, info in model.model_fields.items():
                    yield f"{module.name}.{name}.{field}", info, create_model("One", x=(hints[field], getattr(m, "Field")(
                        ... if info.is_required() else info.default)))


def refused(model, value):
    try:
        model(x=value)
    except ValidationError:
        return True
    return False


def test_every_name_of_a_person_holds_a_character_that_can_be_read():
    needed = optional = 0
    for where, info, one in fields():
        if not where.endswith("_by") or where.endswith("rating_change_approved_by"):  # held to the same rule in its operation
            continue
        assert one(x="Zoë Ó Briain").x == "Zoë Ó Briain", where
        if info.is_required():
            needed += 1
            assert all(refused(one, blank) for blank in ["", *BLANKS]), where
        else:
            optional += 1
            assert {one(x=blank).x for blank in ["", *BLANKS]} == {"agent"}, where
    assert needed >= 14 and optional >= 30


def test_no_figure_is_without_an_end():
    seen = 0
    for where, info, one in fields():
        if info.annotation is float:
            seen += 1
            assert all(refused(one, value) for value in NOT_FINITE), where
    assert seen >= 16


@pytest.mark.parametrize("blank", BLANKS)
def test_a_change_with_a_blank_name_is_refused_and_changes_nothing(client, blank):
    for path, body in (("/deposits/holds/HLD-7002/release", {"released_by": blank, "reason": "Expired."}),
                       ("/screening/alerts/SCR-2001/close", {"disposition": "false_positive", "decided_by": blank}),
                       ("/fraud/cases/FRD-3002/decision", {"decision": "release", "decided_by": blank})):
        r = client.post(path, json=body, headers=H)
        assert r.status_code == 422 and "name of a person" in r.json()["detail"] and r.json()["applied"] is False, path
    assert client.get("/admin/changes", headers=H).json()["record_sets"] == {}


def test_a_blank_name_beside_a_default_is_stored_as_agent(client):
    r = client.post("/cards/cards/CRD-2001/block", json={"reason": "lost", "requested_by": "\u200b"}, headers=H)
    assert r.json()["card"]["blocked_by"] == "agent"


@pytest.mark.parametrize("value", NOT_FINITE)
def test_a_figure_that_is_not_finite_is_refused_and_the_record_still_reads(client, value):
    draft = {"response_text": "x", "outcome": "upheld", "log_entry": "x", "redress_amount": value, "redress_account_id": "ACC-1009-01"}
    entries = {"resolution": "refer_to_person", "evidence": ["x"], "adjusting_amount": value}
    code = {"code": "def run_record(record):\n    return {}", "tests": [{"test": "T1", "inputs": {"A": [value]}, "expected": {"B": 1}}]}
    for path, body, read in (("/complaints/complaints/CMP-1001/response-draft", draft, "/complaints/complaints/CMP-1001"),
                             ("/recon/breaks/BRK-4001/proposal", entries, "/recon/breaks/BRK-4001"),
                             ("/legacy/programs/LATEFEE/conversion-tests", code, "/legacy/programs/LATEFEE")):
        r = client.post(path, content=json.dumps(body), headers={**H, "Content-Type": "application/json"})
        assert r.status_code == 422 and "finite number" in r.json()["detail"], (path, r.text)
        assert client.get(read, headers=H).status_code == 200


@pytest.mark.parametrize("path, name", [("/recon/ledger", "amount_from"), ("/recon/ledger", "amount_to"), ("/recon/statements", "amount_from"),
                                        ("/recon/statements", "amount_to"), ("/core/accounts/ACC-1001-01/transactions", "min_amount")])
def test_a_search_by_an_amount_that_is_not_finite_is_refused(client, path, name):
    for value in ("NaN", "inf", "1e400"):
        assert client.get(path, headers=H, params={name: value}).status_code == 422, value


SYSTEM_PATHS = [m.name for m in pkgutil.iter_modules(bank.systems.__path__)]


def reads_by_date(client):
    """Every read that takes a date in its query: its path with an example id in it, its other needed values and its date names."""
    for system in SYSTEM_PATHS:
        doc = client.get(f"/{system}/openapi.json", headers=H)
        if doc.status_code != 200:
            continue
        for path, methods in doc.json()["paths"].items():
            params = methods.get("get", {}).get("parameters", [])
            days = [p["name"] for p in params if p["in"] == "query" and "YYYY-MM-DD" in p["description"]]
            if days:
                example = {p["name"]: m.group(1) for p in params if (m := re.search(r"for example ([\w-]+)", p["description"]))}
                needed = {p["name"]: example[p["name"]] for p in params if p["in"] == "query" and p.get("required") and p["name"] not in days}
                example["incident_id"] = "INC-7008"  # a closed one, which the durations need
                yield f"/{system}" + re.sub(r"{(\w+)}", lambda m: example[m.group(1)], path), needed, days


def test_a_read_by_a_date_refuses_a_text_that_is_no_date(client):
    seen = 0
    for path, needed, days in reads_by_date(client):
        for value in ("garbage", "2026-02-30", "1 Nov 2026"):
            for name in days:
                seen += 1
                r = client.get(path, headers=H, params={**needed, **{d: "2026-11-02" for d in days}, name: value})
                assert r.status_code == 422, (path, name, value, r.text[:200])
    assert seen >= 3 * 26


@pytest.mark.parametrize("path, name, day", [
    ("/recon/ledger", "date_from", "2026-11-01"), ("/recon/ledger", "date_to", "2026-11-01"), ("/recon/statements", "date_from", "2026-11-01"),
    ("/recon/statements", "date_to", "2026-11-01"), ("/core/accounts/ACC-1001-01/transactions", "date_from", "2026-11-01"),
    ("/core/accounts/ACC-1001-01/transactions", "date_to", "2026-11-01"), ("/audit/tickets", "date_from", "2026-09-01"),
    ("/audit/tickets", "date_to", "2026-09-01"), ("/audit/changes", "date_from", "2026-09-01"), ("/audit/changes", "date_to", "2026-09-01"),
    ("/news/articles", "date_from", "2026-09-01"), ("/news/articles", "date_to", "2026-09-01"), ("/payments/payments", "date_from", "2026-11-01"),
    ("/research/companies/RSC-6003/prices", "date_from", "2026-10-01"), ("/research/companies/RSC-6003/prices", "date_to", "2026-10-01"),
    ("/collections/calls", "date", "2026-11-23"), ("/crm/meetings", "date", "2026-11-25"), ("/funds/members", "date_of_birth", "1993-06-07")])
def test_a_date_written_without_hyphens_finds_the_same_rows(client, path, name, day):
    usual = client.get(path, headers=H, params={name: day}).json()
    assert usual["count"] > 0 and client.get(path, headers=H, params={name: day.replace("-", "")}).json() == usual


def test_a_time_no_clock_holds_is_refused(client):
    bad = "2026-11-24T25:61"
    for path, params in (("/itops/metrics", {"service": "payment-service", "date_from": bad}), ("/itops/changes/search", {"date_to": bad, "hours": 24}),
                         ("/itops/incidents/INC-7001/figures", {"from_time": bad, "to_time": "2026-11-24T08:30"})):
        r = client.get(path, headers=H, params=params)
        assert r.status_code == 422 and r.json()["detail"].split(". ")[-1].startswith("Nothing was "), (path, r.text)
    early = client.get("/itops/changes/search", headers=H, params={"date_to": "0001-01-01", "hours": 24})
    assert early.status_code == 200 and early.json()["count"] == 0


@pytest.mark.parametrize("blank", ["", *BLANKS])
def test_the_subject_of_a_screening_and_an_owner_in_a_file_have_a_name_that_can_be_read(client, blank):
    file = {"screening_result": {"screened_name": "Larkfield Marine Services Ltd", "outcome": "no_match"}, "recommendation": "ask_applicant",
            "ownership_chain": [{"owner": "Corwin Ashdown", "owner_type": "person", "percent": 40}]}
    subject = "/news/screenings"
    screening = {"subject_name": "Valdis Orrenmoor", "findings": [], "conclusion": "Nothing was found."}
    for path, body, bad in (("/onboarding/applications/ONB-1005/file", file, {**file, "ownership_chain": [{**file["ownership_chain"][0], "owner": blank}]}),
                            (subject, screening, {**screening, "subject_name": blank})):
        r = client.post(path, json=bad, headers=H)
        assert r.status_code == 422 and r.json()["applied"] is False, path
        assert not blank or "name of a person or a company" in r.json()["detail"], r.text
        assert client.get("/admin/changes", headers=H).json()["record_sets"] == {}
    for path, body in (("/onboarding/applications/ONB-1005/file", file), (subject, screening)):
        assert client.post(path, json=body, headers=H).status_code == 200, path

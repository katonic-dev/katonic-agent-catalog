"""The changes made by named staff as one set: the pages list every one and count the operations as they are served, no odd
body ends in an error, and the four chains of the page, where a decision on one record changes the answer for another."""
import re
from pathlib import Path

import pytest

from conftest import ALL_SYSTEMS, H, TODAY
from decision_tools import DATES, changed_sets, company, refused, save_as_the_rules_give
from energy_demo import events

ROOT = Path(__file__).resolve().parent.parent
CLUSTER = ROOT.parent / "energy" / "BUILD-ON-A-CLUSTER.md"
NUMBERS = {14: "Fourteen"}


@pytest.fixture(scope="module")
def served():
    """Every operation as served: its name, with its system and its effect."""
    with company(TODAY) as c:
        documents = {s: c.get(f"/{s}/openapi.json").json() for s in ALL_SYSTEMS}
    return {op["operationId"]: {"system": s, "effect": op["x-effect"], "path": f"/{s}{path}", "body": op.get("requestBody")}
            for s, doc in documents.items() for path, item in doc["paths"].items() for op in item.values()}


def changes(served) -> list:
    return [name for name, op in served.items() if op["effect"] == "change"]


# ------------------------------------------------------------ the pages

def test_the_pages_count_the_operations_that_are_served(served):
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for system in ALL_SYSTEMS:
        count = sum(op["system"] == system for op in served.values())
        row = next(x for x in readme.splitlines() if x.startswith(f"| {system} | `/{system}` |"))
        assert row.endswith(f"| {count} |"), system
        if CLUSTER.is_file():
            assert f"energy: {system}` | {count} |" in CLUSTER.read_text(encoding="utf-8"), system
    held = changes(served)
    assert f"{NUMBERS[len(held)]} operations are changes" in readme and all(f"`{name}`" in readme for name in held)
    drafts = [name for name, op in served.items() if op["effect"] == "draft"]
    if CLUSTER.is_file():
        text = CLUSTER.read_text(encoding="utf-8")
        assert f"{len(drafts)} tools save a draft." in text and f"{len(held)} other tools change a record" in text
        assert all(f"`{name}`" in text for name in drafts)


def test_the_readme_names_the_decision_rules_each_system_serves():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    with company(TODAY) as c:
        for system in ALL_SYSTEMS:
            ids = [r["id"] for r in c.get(f"/{system}/authority-rules", headers=H).json()["items"]]
            row = next(x for x in readme.splitlines() if x.startswith(f"| {system} | `/{system}` |"))
            named = set()
            for first, last in re.findall(r"AR-([0-9]+)(?: to AR-([0-9]+))?", row):
                named |= {f"AR-{n}" for n in range(int(first), int(last or first) + 1)}
            assert named == set(ids) and "with who holds each authority" in row, system


def test_the_page_lists_every_change_with_its_system_and_no_other(served):
    page = (ROOT / "scenarios" / "decisions.md").read_text(encoding="utf-8")
    listed = dict(re.findall(r"^\| `([a-z_]+)` \| ([a-z]+) \| change \|", page, re.MULTILINE))
    assert listed == {name: served[name]["system"] for name in changes(served)}
    assert f"{NUMBERS[len(listed)]} operations are changes" in page
    for name in (f"get_{s}_authority_rules" for s in ALL_SYSTEMS):
        assert name in served and f"`{name}`" in page


def test_the_readme_names_every_arrival():
    line = next(x for x in (ROOT / "README.md").read_text(encoding="utf-8").splitlines() if x.startswith("- Arrivals:"))
    assert set(re.findall(r"`([a-z]+(?:-[a-z]+)+)`", line)) == set(events.KINDS)


# ------------------------------------------------------------ odd bodies

IDS = {"permit_id": "PTW-4102", "point": "IP-3", "override_id": "SOV-1212", "change_id": "MOC-3101", "request_id": "SDR-1801",
       "nomination_id": "NOM-5501", "billing_id": "JIB-5101", "test_id": "WTR-1206", "period": "2026-10",
       "incident_id": "IR-9104", "position_id": "TSP-8503", "delivery_id": "BKD-8621"}


def test_no_odd_body_ends_in_an_error_or_changes_a_record(served):
    odd = [None, [], "x", 5, True, {}, {"unknown_field": 1}]
    values = [None, "", " ", chr(0x200B), chr(0x3164), 0, -1, 10 ** 30, 1.5, True, [], {}, "2027-02-29", "2026-11-30T10:00Z", "PER-3999", "x" * 5000]
    with company(TODAY) as c:
        for name in changes(served) + ["save_regulator_notice"]:
            path = served[name]["path"].format(**IDS)
            schema = served[name]["body"]["content"]["application/json"]["schema"]
            schema = c.get(f"/{served[name]['system']}/openapi.json").json()["components"]["schemas"][schema["$ref"].split("/")[-1]]
            full = {}
            for field, s in schema["properties"].items():
                full[field] = s["enum"][0] if "enum" in s else 1 if s.get("type") == "integer" else \
                    "14:30" if field == "time" else "PER-3002" if field.endswith("_by") else TODAY if field.endswith("_on") else "x"
            sent = odd + [{**full, field: v} for field in full for v in values] + \
                [{k: v for k, v in full.items() if k != field} for field in full]
            for body in sent:
                r = c.post(path, headers=H, json=body)
                assert r.status_code in (200, 404, 409, 422), (name, body, r.text)
                if r.status_code == 200:
                    c.post("/admin/reset", headers=H)
                else:
                    assert changed_sets(c) == set(), (name, body)
            for raw in (b"", b"{", b"\xff\xfe", b'{"a": NaN}'):
                r = c.post(path, headers={**H, "content-type": "application/json"}, content=raw)
                assert r.status_code in (400, 422), (name, raw)


# ------------------------------------------------------------ work that crosses the records

def sent(c, path, **body) -> dict:
    r = c.post(path, headers=H, json=body)
    assert r.status_code == 200, r.text
    return r.json()


def worked(c, path) -> dict:
    return c.get(path, headers=H).json()["added_by_the_company"]


@pytest.mark.parametrize("day", DATES)
def test_the_four_chains(day):
    with company(day) as c:
        # a permit that stands in the way
        permit = "/operations/permits/PTW-4104"
        assert save_as_the_rules_give(c, permit + "/review") == 1
        body = {"authorised_by": "PER-3002", "draft_version": 1}
        refused(c, permit + "/authorisation", body, "PTW-4110", "CW-4")
        sent(c, "/operations/permits/PTW-4110/closure", outcome="withdrawn", closed_by="PER-3002", reason="the brackets are late")
        assert worked(c, permit + "/review")["proposal_the_rules_give"] == "for the area authority, ready for review"
        refused(c, permit + "/authorisation", body, "Rule AR-3.")
        assert save_as_the_rules_give(c, permit + "/review") == 2
        assert sent(c, permit + "/authorisation", **{**body, "draft_version": 2})["permit"]["status"] == "live"
        assert changed_sets(c) == {"op_permits"}

        # a change a shutdown waits for
        change, scope = "/operations/changes/MOC-3102", "/integrity/shutdowns/TAR-7103/scope-review"
        sent(c, change + "/steps", step="HAZOP", signed_by="PER-3008", reference="HAZ-88")
        sent(c, change + "/steps", step="technical authority", signed_by="PER-3010")
        assert worked(c, scope)["proposal_the_rules_give"] == "for the shutdown manager, items to challenge"
        version = save_as_the_rules_give(c, change + "/review")
        sent(c, change + "/decision", decision="approve", decided_by="PER-3010", draft_version=version)
        assert worked(c, scope)["proposal_the_rules_give"] == "for the shutdown manager, scope in line with the rules"

        # two nominations for one cargo
        first = "/hydrocarbons/nominations/NOM-5501"
        version = save_as_the_rules_give(c, first + "/check")
        sent(c, first + "/decision", decision="accept", decided_by="PER-3103", draft_version=version)
        made = c.post("/admin/simulate/nomination-received", headers=H).json()["item_id"]
        assert made == "NOM-5570"
        second = f"/hydrocarbons/nominations/{made}"
        rows = {m["rule"]: m for m in worked(c, second + "/check")["rule_measures"]}
        assert "0 bbl available" in rows["LN-1"]["sentence"] and rows["LN-1"]["standing"] == "not met"
        assert rows["LN-2"]["sentence"].count("CGO-5901") == 2 and rows["LN-2"]["standing"] == "not met"
        version = save_as_the_rules_give(c, second + "/check")
        refused(c, second + "/decision", {"decision": "accept", "decided_by": "PER-3103", "draft_version": version},
                "Rules LN-1, LN-2 and AR-12.")

        # a budget used up
        first = "/hydrocarbons/billings/JIB-5101"
        version = save_as_the_rules_give(c, first + "/check")
        sent(c, first + "/decision", decision="approve", decided_by="PER-3102", draft_version=version)
        made = c.post("/admin/simulate/billing-received", headers=H).json()["item_id"]
        assert made == "JIB-5170"
        second = f"/hydrocarbons/billings/{made}"
        version = save_as_the_rules_give(c, second + "/check")
        body = {"decided_by": "PER-3101", "draft_version": version}
        refused(c, second + "/decision", {**body, "decision": "approve"}, "USD 400,000.00 over what is left", "Rules JV-2 and AR-13.")
        assert len(sent(c, second + "/decision", **body, decision="query")["billing"]["decision"]["rows"]) == 1

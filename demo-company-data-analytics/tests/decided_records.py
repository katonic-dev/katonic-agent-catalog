"""What the tests of the changes of master data, reporting and the model registry share: a draft saved as the read
measures the case, a change sent over HTTP and over MCP, and the cases of the agents read with and without the records
the changes are tried on."""
import copy
import json
from datetime import date
from pathlib import Path

import yaml
from fastapi.testclient import TestClient

from company_data_analytics.app import create_app
from company_data_analytics.seed import build_all
from conftest import H, TODAY, make_env

SPECS = [yaml.safe_load(p.read_text(encoding="utf-8"))
         for p in sorted((Path(__file__).resolve().parents[1] / "tools" / "specs").glob("*.yaml"))]
DAYS = ["2026-12-25", "2026-12-31", "2027-01-01", "2027-01-31", "2027-02-28", "2027-04-01", "2027-04-02", "2027-08-14",
        "2028-01-01", "2028-02-29", "2028-04-01", "2028-07-09", "2028-12-31"]
SENT = {**H, "Content-Type": "application/json"}
BLANKS = ["", " ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f"]
HALF = "words \ud800"


def of_day(day: str) -> TestClient:
    return TestClient(create_app(make_env(COMPANY_TODAY=day)), raise_server_exceptions=False)


def data_of(client) -> dict:
    return client.app.state.ctx.store.data


def get(client, path: str) -> dict:
    r = client.get(path, headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def standings(client, path: str) -> dict:
    return get(client, path)["added_by_the_company"]["standing_by_item"]


def save(client, read: str, drafts: str, proposal: str, **marks) -> int:
    """Save a draft with one row for each measure of the read, each with its standing unless `marks` says another."""
    rows = [{"item": f"{m['item']} {m['title']}", "what_the_records_show": m["sentence"], "source": m["source"],
             "mark": marks.get(m["item"].replace("-", "_"), m["standing"])} for m in get(client, read)["added_by_the_company"]["measures"]]
    r = client.post(drafts, headers=H, json={"rows": rows, "proposal": proposal})
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def send(client, path: str, body) -> tuple:
    """The status and the reason of a refusal, or the whole answer. A refusal leaves every record as it was."""
    before = copy.deepcopy(data_of(client))
    r = client.post(path, headers=SENT, content=body if isinstance(body, str) else json.dumps(body))
    said = r.json()
    assert said["applied"] is (r.status_code == 200), said
    if r.status_code == 200:
        assert said["kind"] == "change" and "simulated company" in said["message"]
        return 200, said
    assert data_of(client) == before, said
    if r.status_code in (404, 409):
        assert said["detail"].endswith((" Nothing was changed.", " Nothing was signed.")), said
    return r.status_code, said["detail"]


def refused(client, path: str, body, status: int, *words: str) -> None:
    got, said = send(client, path, body)
    assert got == status, said
    for w in words:
        assert w in said, said


def mcp(client, system: str, name: str, arguments: dict) -> tuple:
    call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}}
    r = client.post(f"/{system}/mcp", headers=SENT, content=json.dumps(call)).json()["result"]
    return bool(r.get("isError")), r["content"][0]["text"]


def odd_input_is_refused(client, path: str, right: dict, texts: tuple) -> None:
    """A body out of form answers 422 and changes nothing."""
    for body in ("[]", "null", "1", '"x"', "", "{", {}, {**right, "role": "owner"}):
        assert send(client, path, body)[0] == 422, body
    for value in (0, -1, 1.5, True, "1", None, [1], float("nan"), float("inf")):
        assert send(client, path, {**right, "draft_version": value})[0] == 422, value
    status, said = send(client, path, {**right, "draft_version": 10 ** 30})
    assert status == 409 and "no saved" in said
    for field in texts:
        for value in (HALF, 5, None, ["x"]):
            assert send(client, path, {**right, field: value})[0] == 422, (field, value)
    for value in (*BLANKS, HALF, "Cubert Trewartha", "EMP-37", 3737, None):
        assert send(client, path, {**right, "decided_by": value})[0] == 422, value
    for field in ("decided_by", "draft_version"):
        assert send(client, path, {k: v for k, v in right.items() if k != field})[0] == 422, field


def cases_of(client) -> dict:
    """Every case of every agent, as its read answers it."""
    out = {}
    for spec in SPECS:
        for case in spec["cases"]:
            params = {"answer": json.dumps({"picks": case["picks"]})} if "picks" in case else None
            r = client.get(f"/{spec['system']}{spec['read_path'] % case['id']}", headers=H, params=params)
            assert r.status_code == 200, r.text
            out[spec["id"], case["id"]] = r.json()
    return out


def the_cases_do_not_read(client, planted: dict) -> None:
    """Every case of every agent reads the same with the planted records taken away."""
    with_them = cases_of(client)
    for name, ids in planted.items():
        for i in ids:
            del data_of(client)[name][i]
    assert cases_of(client) == with_them


def as_at_the_start(client, system: str) -> None:
    """The reset of the system gives the start back."""
    r = client.post(f"/admin/reset/{system}", headers=H)
    assert r.status_code == 200, r.text
    assert data_of(client) == build_all(date.fromisoformat(TODAY))

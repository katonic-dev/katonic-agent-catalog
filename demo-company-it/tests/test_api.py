"""The service as a whole: sign-in, the simulated-data marks, the OpenAPI documents, reset and arrivals."""
import json
import re
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openapi_spec_validator import validate

from company_it import events
from company_it.app import create_app
from company_it.seed import build_all
from conftest import ALL_SYSTEMS, H, TODAY, make_env

TODAY_D = date.fromisoformat(TODAY)

# One spec for each agent the generator writes, and each of those agents has one save of a draft. A pack that is just
# started has no agent and no save.
SPECS = Path(__file__).resolve().parent.parent / "tools" / "specs"

# Words that count time or name a weekday. An agent quotes what it reads, and such a word is untrue the next day.
TIME_WORDS = ("yesterday", "last week", "last night", "days ago", "hours ago", "minutes ago", "this morning", "this evening",
              "tonight", "tomorrow", "next week", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
              "over the weekend", "earlier today")

# Names of real standards the pack may use. Nothing else real may be named: no vendor, product, operator or regulator.
REAL_NAMES = ("microsoft", "azure", "aws", "amazon", "google", "okta", "intune", "jamf", "crowdstrike", "veeam", "datadog",
              "jira", "zendesk", "servicenow", "salesforce", "oracle", "vmware", "dell", "lenovo", "apple", "macbook", "iphone",
              "adobe", "autocad", "slack", "zoom", "active directory", "entra", "office 365", "m365", "sharepoint", "outlook",
              "github", "atlassian", "freshservice", "moveworks", "flexera", "cloudhealth", "kubecost", "pagerduty", "splunk",
              "cisco", "juniper", "fortinet", "palo alto", "sap", "workday")


def all_text(value) -> str:
    return json.dumps(value).lower()


def test_health_needs_no_key_and_gives_the_company_date(client):
    r = client.get("/health")
    body = r.json()
    assert r.status_code == 200 and body["company_date"] == TODAY and body["company"] == "Tarnwell Group"
    assert r.headers["x-demo-data"] == "simulated" and client.get("/healthz").status_code == 200


def test_a_data_operation_needs_the_key_in_either_header(client):
    path = "/identity/accounts/USR-3018"
    assert client.get(path).status_code == 401
    assert client.get(path, headers={"X-API-Key": "wrong"}).status_code == 401
    assert client.get(path, headers=H).status_code == 200
    assert client.get(path, headers={"Authorization": f"Bearer {H['X-API-Key']}"}).status_code == 200
    assert client.post("/admin/reset").status_code == 401


def test_with_sign_in_off_no_key_is_needed():
    c = TestClient(create_app(make_env(COMPANY_AUTH="off")))
    assert c.get("/servicedesk/services").status_code == 200
    assert "sign-in is OFF" in c.get("/").text


def test_every_json_answer_says_the_data_is_simulated(client):
    for path in ("/servicedesk/services", "/identity/accounts/USR-3018", "/identity/accounts/NOPE", "/admin/state"):
        r = client.get(path, headers=H)
        assert r.json()["demo_data"] is True and r.headers["x-demo-data"] == "simulated", path


@pytest.mark.parametrize("system", ALL_SYSTEMS)
def test_each_system_has_a_valid_openapi_303_document_made_for_a_model(client, system):
    doc = client.get(f"/{system}/openapi.json").json()
    assert doc["openapi"] == "3.0.3"
    validate(doc)
    assert doc["paths"], f"{system} has no operation"
    for item in doc["paths"].values():
        for method, op in item.items():
            assert re.fullmatch(r"[a-z]+(_[a-z]+)+", op["operationId"])
            assert op["summary"] and len(op["description"]) > 60
            marks = [m for m in ("(draft)", "(change)", "(reads only)") if op["summary"].endswith(m)]
            if method == "get":
                assert not marks, op["operationId"]
            else:
                assert len(marks) == 1, f"{op['operationId']}: a POST ends in (draft), (change) or (reads only)"


def test_operation_ids_are_unique_across_the_service(client):
    seen = []
    for system in ALL_SYSTEMS:
        doc = client.get(f"/{system}/openapi.json").json()
        seen += [op["operationId"] for item in doc["paths"].values() for op in item.values()]
    assert len(seen) == len(set(seen))


def test_no_operation_or_field_of_the_documents_names_a_real_product(client):
    for system in ALL_SYSTEMS:
        text = client.get(f"/{system}/openapi.json").text.lower()
        for name in REAL_NAMES:
            assert not re.search(rf"\b{re.escape(name)}\b", text), f"{system}: {name}"


def test_the_same_date_gives_the_same_data():
    assert build_all(TODAY_D) == build_all(TODAY_D)


def dates_in(value) -> set:
    """Every date the data holds, as YYYY-MM-DD or written out as 27 Nov 2026."""
    text = json.dumps(value)
    return set(re.findall(r"\b\d{4}-\d{2}-\d{2}\b", text)) | set(re.findall(r"\b\d{1,2} [A-Z][a-z]{2} \d{4}\b", text))


def test_another_date_moves_every_date_with_it():
    """Nothing in the data is typed as a fixed date. A typed date is in the data whatever the company date; a date built
    from the company date moves with it. So no date of a record for the company date is also in the same record for two
    other dates in different years. Record by record: with hundreds of people, two records may share a day by chance,
    and one record landing on the same day under three company dates is not chance."""
    one, two, three = build_all(TODAY_D), build_all(date(2027, 8, 17)), build_all(date(2028, 11, 20))
    typed = set()
    for name, records in one.items():
        if isinstance(records, dict):
            for key, record in records.items():
                typed |= dates_in(record) & dates_in((two.get(name) or {}).get(key)) & dates_in((three.get(name) or {}).get(key))
        else:
            typed |= dates_in(records) & dates_in(two.get(name)) & dates_in(three.get(name))
    assert not typed, f"dates that do not move with the company date: {sorted(typed)[:5]}"


def test_no_text_in_the_data_counts_time_or_names_a_weekday():
    blob = all_text(build_all(TODAY_D))
    for word in TIME_WORDS:
        assert not re.search(rf"\b{word}\b", blob), word


def test_nothing_real_is_named_in_the_data():
    blob = all_text(build_all(TODAY_D))
    for name in REAL_NAMES:
        assert not re.search(rf"\b{re.escape(name)}\b", blob), name


def test_ids_never_collide_across_record_sets():
    data = build_all(TODAY_D)
    seen: dict = {}
    for name, records in data.items():
        if not isinstance(records, dict):
            continue
        for key in records:
            if re.fullmatch(r"[A-Z]{2,4}-[0-9A-Z-]+", str(key)):
                assert key not in seen, f"{key} is in {seen.get(key)} and in {name}"
                seen[key] = name


def test_the_landing_page_lists_every_system_and_shows_no_key(client):
    page = client.get("/").text
    assert "Tarnwell Group IT systems (simulated)" in page
    assert all(f"{system}/openapi.json" in page for system in ALL_SYSTEMS) and H["X-API-Key"] not in page


def test_every_system_has_a_docs_page_that_loads_nothing_from_the_internet(client):
    for system in ALL_SYSTEMS:
        page = client.get(f"/{system}/docs").text
        assert "https://cdn" not in page and "unpkg" not in page, system


def test_an_unknown_system_cannot_be_put_back(client):
    assert client.post("/admin/reset/everything", headers=H).status_code == 404
    assert client.post("/admin/reset", headers=H).json()["applied"] is True


def test_every_kind_of_arrival_has_a_system_and_makes_one_new_record(client, store):
    for kind in events.KINDS:
        assert events.SYSTEM_OF[kind] in ALL_SYSTEMS
        before = all_text(store.data)
        first = client.post(f"/admin/simulate/{kind}", headers=H).json()
        assert first["item_id"] and first["system"] == events.SYSTEM_OF[kind] and first["item_id"] in first["message"]
        assert all_text(store.data) != before
        assert client.get("/admin/state", headers=H).json()["changed_by"].keys() == {events.SYSTEM_OF[kind]}
        client.post(f"/admin/reset/{events.SYSTEM_OF[kind]}", headers=H)
        assert store.data == build_all(TODAY_D) and store.simulated == {}
    assert client.post("/admin/simulate/no-such-kind", headers=H).status_code == 404


def draft_saves(client) -> list:
    """Every save of a draft: its operation, its path with the example id of its description, and a right body."""
    found = []
    for system in ALL_SYSTEMS:
        doc = client.get(f"/{system}/openapi.json").json()
        for path, item in doc["paths"].items():
            op = item.get("post")
            if not op or not op["summary"].endswith("(draft)"):
                continue
            fields = resolved(doc, op["requestBody"]["content"]["application/json"]["schema"])["properties"]
            if not {"rows", "proposal", "drafted_by"} <= fields.keys():
                continue
            example = re.search(r"for example ([A-Z0-9-]+)", op["parameters"][0]["description"]).group(1)
            row = resolved(doc, fields["rows"]["items"])["properties"]
            body = {"rows": [{"item": "One item", "what_the_records_show": "One fact.", "source": "-",
                              "mark": row["mark"]["enum"][0]}],
                    "proposal": fields["proposal"]["enum"][0], "summary": "", "drafted_by": "a tester"}
            where = f"/{system}" + path.removeprefix(f"/{system}")
            found.append((op["operationId"], re.sub(r"\{\w+\}", example, where), body))
    return found


def resolved(doc: dict, schema: dict) -> dict:
    return doc["components"]["schemas"][schema["$ref"].split("/")[-1]] if "$ref" in schema else schema


@pytest.mark.parametrize("blank", ["", " ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f", "\u1160", "\u2800", "\ufeff", "\u00ad"])
def test_no_draft_is_saved_with_a_blank_item_text_source_or_author(client, store, blank):
    for name, path, body in draft_saves(client):
        for field in ("item", "what_the_records_show", "source"):
            sent = {**body, "rows": [{**body["rows"][0], field: blank}]}
            r = client.post(path, headers=H, json=sent)
            assert r.status_code == 422 and "blank. Nothing was saved." in r.json()["detail"], (name, field, r.text)
        r = client.post(path, headers=H, json={**body, "drafted_by": blank})
        assert r.status_code == 422 and "blank. Nothing was saved." in r.json()["detail"], (name, r.text)
    assert store.data == build_all(TODAY_D)


def test_no_draft_is_saved_with_two_rows_for_one_item(client, store):
    saves = draft_saves(client)
    for name, path, body in saves:
        row = body["rows"][0]
        for again in ("One item", " one  ITEM "):
            r = client.post(path, headers=H, json={**body, "rows": [row, {**row, "item": again}]})
            assert r.status_code == 422 and "and one row is asked for. Nothing was saved." in r.json()["detail"], (name, r.text)
    assert store.data == build_all(TODAY_D)
    for name, path, body in saves:
        r = client.post(path, headers=H, json={**body, "rows": [body["rows"][0], {**body["rows"][0], "item": "Another item"}]})
        assert r.status_code == 200 and len(r.json()["draft"]["rows"]) == 2, (name, r.text)


SENT = {**H, "Content-Type": "application/json"}  # for a body the test writes out itself
HALVES = ("x\ud800", "\udfff", "\ude00\ud83d", "a \udbff b")


def every_save(client) -> list:
    """Every operation that saves a draft. A change has its own tests."""
    return [op["operationId"] for system in ALL_SYSTEMS for item in client.get(f"/{system}/openapi.json").json()["paths"].values()
            for op in item.values() if op["x-effect"] == "draft"]


def with_text(body: dict, field: str, text: str) -> dict:
    """The body with a second row, and the text in one field: of that row, or of the body."""
    second = {**body["rows"][0], "item": "Another item"}
    if field in second:
        return {**body, "rows": [body["rows"][0], {**second, field: text}]}
    return {**body, "rows": [body["rows"][0], second], field: text}


def text_fields(client, system: str, name: str) -> list:
    """Every field of a save's body and of its rows, as its document gives them. Each takes one text."""
    doc = client.get(f"/{system}/openapi.json").json()
    op, = [op for item in doc["paths"].values() for op in item.values() if op["operationId"] == name]
    body = dict(resolved(doc, op["requestBody"]["content"]["application/json"]["schema"])["properties"])
    fields = {**resolved(doc, body.pop("rows")["items"])["properties"], **body}
    assert all(form["type"] == "string" for form in fields.values()), name
    assert sorted(fields) == ["drafted_by", "item", "mark", "proposal", "source", "summary", "what_the_records_show"], name
    return list(fields)


def test_no_save_takes_a_text_with_half_of_a_character_pair(store, app):
    with TestClient(app, raise_server_exceptions=False) as client:
        saves = draft_saves(client)
        assert sorted(name for name, _, _ in saves) == sorted(every_save(client))
        assert len(saves) == len(list(SPECS.glob("*.yaml")))
        for name, path, body in saves:
            assert client.post(path, headers=H, json=body).status_code == 200, name
            before, held = client.get(path, headers=H).json(), json.dumps(store.data)
            system = path.split("/")[1]
            for field in text_fields(client, system, name):
                for half in HALVES:
                    r = client.post(path, headers=SENT, content=json.dumps(with_text(body, field, half)))
                    assert r.status_code == 422, (name, field, ascii(half), r.text)
                    said = r.json()["detail"]
                    assert f"{'body.rows.1' if field in body['rows'][0] else 'body'}.{field}: " in said, (name, said)
                    assert "half of a character pair" in said and said.endswith("Nothing was saved."), (name, said)
                    after = client.get(path, headers=H)
                    assert after.status_code == 200 and after.json() == before, (name, field, ascii(half))
                call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": {
                    path_argument(client, system, name): path.split("/")[-2], **with_text(body, field, HALVES[0])}}}
                r = client.post(f"/{system}/mcp", headers=SENT, content=json.dumps(call))
                said = r.json()["result"]["content"][0]["text"]
                assert r.json()["result"]["isError"] and said.startswith("HTTP 422"), (name, field, said)
                assert "half of a character pair" in said and said.endswith("Nothing was saved."), (name, field, said)
            assert json.dumps(store.data) == held, name


def path_argument(client, system: str, name: str) -> str:
    doc = client.get(f"/{system}/openapi.json").json()
    op, = [op for item in doc["paths"].values() for op in item.values() if op["operationId"] == name]
    return op["parameters"][0]["name"]


def test_every_save_keeps_a_text_that_can_be_written(client):
    for name, path, body in draft_saves(client):
        for text in ("\U0001f600", "a \U0001d11e b \U0010ffff", "\ufffd \ud7ff\ue000\uffff", "caf\u00e9 \u6f22\u5b57 " * 5000):
            row = {**body["rows"][0], "item": text, "what_the_records_show": text, "source": text}
            sent = {**body, "rows": [row], "summary": text, "drafted_by": text}
            for escaped in (True, False):  # the character as a full pair of escapes, and as itself
                r = client.post(path, headers=SENT, content=json.dumps(sent, ensure_ascii=escaped).encode("utf-8"))
                assert r.status_code == 200, (name, ascii(text[:20]), r.text[:300])
                draft = client.get(path, headers=H).json()["items"][-1]
                assert {k: draft[k] for k in sent} == sent, (name, ascii(text[:20]))


def test_a_state_file_with_half_of_a_character_pair_is_read(tmp_path):
    env = make_env(DATA_DIR=str(tmp_path))
    with TestClient(create_app(env)) as client:
        saves = draft_saves(client)
        for name, path, body in saves:
            sent = {**with_text(body, "source", "x HALF"), "summary": "HALF y", "drafted_by": "z HALF"}
            assert client.post(path, headers=H, json=sent).status_code == 200, name
    if not saves:  # with no save there is no draft, and so no state file to read
        return
    held, = tmp_path.glob("*.json")
    held.write_text(held.read_text(encoding="utf-8").replace("HALF", "\\ud800"), encoding="utf-8")
    with TestClient(create_app(env), raise_server_exceptions=False) as client:
        for name, path, body in saves:
            r = client.get(path, headers=H)
            assert r.status_code == 200, (name, r.text)
            draft, = r.json()["items"]
            assert (draft["rows"][1]["source"], draft["summary"], draft["drafted_by"]) == ("x \ufffd", "\ufffd y", "z \ufffd"), name
            assert client.post(path, headers=H, json=body).json()["draft"]["version"] == 2, name
            assert client.get(path, headers=H).json()["count"] == 2, name


def test_no_id_is_given_to_two_records_however_many_arrive(client, store):
    given = [client.post(f"/admin/simulate/{kind}", headers=H).json()["item_id"] for _ in range(40) for kind in events.KINDS]
    assert len(given) == len(set(given))
    held = [key for records in store.data.values() if isinstance(records, dict) for key in records
            if re.fullmatch(r"[A-Z]{2,4}-[0-9A-Z-]+", str(key))]
    assert len(held) == len(set(held))

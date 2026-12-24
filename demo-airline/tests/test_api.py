"""The service as a whole: sign-in, the simulated-data marks, the OpenAPI documents, reset and arrivals."""
import json
import re
from datetime import date

import pytest
from fastapi.testclient import TestClient
from openapi_spec_validator import validate

from airline_demo import events
from airline_demo.app import create_app
from airline_demo.seed import build_all
from conftest import ALL_SYSTEMS, H, TODAY, make_env

TODAY_D = date.fromisoformat(TODAY)

# Words that count time or name a weekday. An agent quotes what it reads, and such a word is untrue the next day.
TIME_WORDS = ("yesterday", "last week", "last night", "days ago", "hours ago", "minutes ago", "this morning", "this evening",
              "tonight", "tomorrow", "next week", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
              "over the weekend", "earlier today")

# Nothing real may be named: no manufacturer, aircraft type, airline, airport, handler, caterer, system or regulator.
REAL_NAMES = ("airbus", "boeing", "embraer", "bombardier", "atr", "de havilland", "rolls-royce", "pratt", "lufthansa",
              "emirates", "ryanair", "easyjet", "heathrow", "gatwick", "iata", "icao", "easa", "faa", "eu261", "amadeus",
              "sabre", "worldtracer", "swissport", "menzies", "dnata", "gate gourmet", "lsg")


def all_text(value) -> str:
    return json.dumps(value).lower()


def test_health_needs_no_key_and_gives_the_airline_date(client):
    r = client.get("/health")
    body = r.json()
    assert r.status_code == 200 and body["airline_date"] == TODAY and body["company"] == "Wrenmoor Airways"
    assert r.headers["x-demo-data"] == "simulated" and client.get("/healthz").status_code == 200


def test_a_data_operation_needs_the_key_in_either_header(client):
    path = "/operations/flights/LEG-4001"
    assert client.get(path).status_code == 401
    assert client.get(path, headers={"X-API-Key": "wrong"}).status_code == 401
    assert client.get(path, headers=H).status_code == 200
    assert client.get(path, headers={"Authorization": f"Bearer {H['X-API-Key']}"}).status_code == 200
    assert client.post("/admin/reset").status_code == 401


def test_with_sign_in_off_no_key_is_needed():
    c = TestClient(create_app(make_env(AIRLINE_AUTH="off")))
    assert c.get("/operations/flights").status_code == 200
    assert "sign-in is OFF" in c.get("/").text


def test_every_json_answer_says_the_data_is_simulated(client):
    for path in ("/operations/flights", "/operations/flights/LEG-4001", "/operations/flights/NOPE", "/admin/state"):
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
    from the company date moves with it. So no date of the data for the company date is also in the data for two other
    dates in different years (one date may land on another by chance; landing on both is not chance. A date set by the calendar of the company year, such as a rate change on 1 Oct, moves with the year)."""
    first = dates_in(build_all(TODAY_D))
    typed = first & dates_in(build_all(date(2027, 8, 17))) & dates_in(build_all(date(2028, 11, 20)))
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
    assert "Wrenmoor Airways (simulated)" in page
    assert all(f"{system}/openapi.json" in page for system in ALL_SYSTEMS) and H["X-API-Key"] not in page


def test_every_system_has_a_docs_page_that_loads_nothing_from_the_internet(client):
    for system in ALL_SYSTEMS:
        page = client.get(f"/{system}/docs").text
        assert "https://cdn" not in page and "unpkg" not in page, system


def test_an_unknown_system_cannot_be_put_back(client):
    assert client.post("/admin/reset/everything", headers=H).status_code == 404
    assert client.post("/admin/reset", headers=H).json()["applied"] is True


def test_every_kind_of_arrival_has_a_system_and_makes_one_new_record(client, store):
    if not events.KINDS:
        pytest.skip("no system of the company names an arrival")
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


def draft_calls(client):
    """Every address of a draft with an id its own description gives, and a body that the save takes."""
    out = []
    for system in ALL_SYSTEMS:
        doc = client.get(f"/{system}/openapi.json").json()
        for path, item in doc["paths"].items():
            if "post" not in item or not item["post"]["summary"].endswith("(draft)"):
                continue
            ident = re.search(r"for example ([\w-]+)", item["post"]["parameters"][0]["description"]).group(1)
            schema = item["post"]["requestBody"]["content"]["application/json"]["schema"]
            draft = doc["components"]["schemas"][schema["$ref"].rsplit("/", 1)[1]]["properties"]
            row = doc["components"]["schemas"][draft["rows"]["items"]["$ref"].rsplit("/", 1)[1]]["properties"]
            out.append((f"/{system}{path}", ident, {
                "rows": [{"item": "SAVED-BY-THE-TEST", "what_the_records_show": "x", "mark": row["mark"]["enum"][0]}],
                "proposal": draft["proposal"]["enum"][0], "summary": "SAVED-BY-THE-TEST"}))
    return out


def test_no_read_but_the_list_of_the_drafts_shows_a_saved_draft(client):
    calls = draft_calls(client)
    assert len(calls) > 25
    idents: dict = {}
    for path, ident, _ in calls:
        idents.setdefault(re.search(r"{\w+}", path).group(0), set()).add(ident)
    saved = 0
    for path, _, body in calls:
        param = re.search(r"{\w+}", path).group(0)
        for ident in idents[param]:  # a record may carry the drafts of more than one agent
            saved += client.post(path.replace(param, ident), json=body, headers=H).status_code == 200
    assert saved >= len(calls)
    lists = {path for path, _, _ in calls}
    for system in ALL_SYSTEMS:
        for path, item in client.get(f"/{system}/openapi.json").json()["paths"].items():
            full = f"/{system}{path}"
            if "get" not in item or full in lists:
                continue
            param = re.search(r"{\w+}", full)
            for ident in idents.get(param.group(0), ()) if param else ("",):
                r = client.get(full.replace(param.group(0), ident) if param else full, headers=H)
                assert "SAVED-BY-THE-TEST" not in r.text, f"{full} {ident}"


def test_a_draft_with_a_blank_author_is_the_agents_and_one_with_a_blank_row_is_refused(client):
    for path, ident, body in draft_calls(client):
        address = re.sub(r"{\w+}", ident, path)
        for blank in ({"item": "  "}, {"what_the_records_show": " "}):
            r = client.post(address, json={**body, "rows": [{**body["rows"][0], **blank}]}, headers=H)
            assert r.status_code == 422, address
        assert client.get(address, headers=H).json()["count"] == 0, address
        r = client.post(address, json={**body, "drafted_by": "   "}, headers=H)
        assert r.status_code == 200 and r.json()["draft"]["drafted_by"] == "agent", r.text

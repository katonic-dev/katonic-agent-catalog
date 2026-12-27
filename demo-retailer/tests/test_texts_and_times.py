"""The texts and the times of every body: a text that is needed holds a letter or digit a reader can see, no text holds half
of a character, and a time of day is written HH:MM in the digits 0 to 9."""
import copy

import pytest

from change_checks import HALF, send, state
from conftest import ALL_SYSTEMS, H
from test_operations import BLANKS, CALLS, DRAFT_CHECK, FS, PERIOD


def bodies(client):
    """Every operation that takes a body: its name, path, a valid body, the schema of the body, and all schemas."""
    for system in ALL_SYSTEMS:
        doc = client.get(f"/{system}/openapi.json").json()
        for item in doc["paths"].values():
            for op in item.values():
                if "requestBody" in op:
                    name, held = op["operationId"], doc["components"]["schemas"]
                    ref = op["requestBody"]["content"]["application/json"]["schema"]["$ref"]
                    yield name, CALLS[name][1], CALLS[name][2], held[ref.rsplit("/", 1)[1]], held


def texts(schema, held, body, place=()):
    """The place of every free text of a body, also one the body leaves out, and whether the text is needed. A list of
    texts is one place, filled with one text."""
    for name, field in schema["properties"].items():
        inner = field.get("items", field)
        ref = inner.get("$ref") or (inner.get("allOf") or [{}])[0].get("$ref")
        if ref:
            value = body.get(name)
            if value:
                deeper = (*place, name, 0) if isinstance(value, list) else (*place, name)
                yield from texts(held[ref.rsplit("/", 1)[1]], held, value[0] if isinstance(value, list) else value, deeper)
        elif inner.get("type") == "string" and "enum" not in inner:
            yield (*place, name), "items" in field, field.get("minLength", 0) > 0


def with_text(body, place, is_list, text):
    body = copy.deepcopy(body)
    holder = body
    for step in place[:-1]:
        holder = holder[step]
    holder[place[-1]] = [text] if is_list else text
    return body


def test_a_text_that_is_needed_is_not_a_blank_in_any_draft_or_change(client, store):
    before, tried = state(store), set()
    for name, path, body, schema, held in bodies(client):
        for place, is_list, needed in texts(schema, held, body):
            if needed:
                for blank in BLANKS:
                    r = send(client, path, with_text(body, place, is_list, blank))
                    assert r.status_code == 422 and place[-1] in r.json()["detail"], (name, place, blank, r.text[:200])
                    assert blank == "" or r.json()["detail"].endswith("Nothing was saved or changed"), (name, place, r.text[:300])
                tried.add((name, place[-1]))
    assert state(store) == before
    assert {("save_ticket_reply", "reply"), ("save_complaint_response", "response"), ("save_supplier_reply", "reply"),
            ("save_complaint_classification", "what_happened"), ("save_product_description", "description"),
            ("save_recall_pack", "customer_notice"), ("save_incident_report", "what_happened"), ("save_campaign_brief", "objective"),
            ("save_fraud_review", "explanation"), ("save_site_assessment", "assessment_text")} <= tried


@pytest.mark.parametrize("name, field", [("save_promotion_review", "findings"), ("save_campaign_brief", "measures_of_success"),
                                         ("save_campaign_brief", "rules_and_risks")])
def test_a_list_that_needs_an_entry_needs_one_with_words(client, store, name, field):
    path, body = CALLS[name][1:]
    before = state(store)
    for blank in BLANKS:
        r = send(client, path, {**body, field: [*body[field], blank]})
        assert r.status_code == 422 and field in r.json()["detail"], (blank, r.text[:200])
    assert state(store) == before


def test_no_text_of_a_body_takes_half_of_a_character(client, store):
    before, tried = state(store), 0
    for name, path, body, schema, held in bodies(client):
        for place, is_list, _ in texts(schema, held, body):
            r = send(client, path, with_text(body, place, is_list, HALF))
            assert r.status_code == 422 and place[-1] in r.json()["detail"], (name, place, r.status_code, r.text[:200])
            tried += 1
    path, body = CALLS["save_feedback_analysis"][1:]
    r = send(client, path, with_text(body, ("themes", 0, "counts_by_site"), False, {HALF: 1}))
    assert r.status_code == 422 and tried > 150, (tried, r.status_code)
    assert state(store) == before


CHECK = f"{FS}/reviews/R-031/{PERIOD}/checks"
ODD_TIMES = ["24:00", "9:00", "16:60", "16.00", "1600", "16:00:00", "16:00 ", "4 pm", "16:00Z", "\u0661\u0666:\u0660\u0660",
             "\uff11\uff16:\uff10\uff10"]


def check_at(time):
    row = DRAFT_CHECK["rows"][0]
    return {**DRAFT_CHECK, "rows": [{**row, "readings": [{**row["readings"][0], "time": time}]}]}


def test_the_time_of_a_reading_is_a_24_hour_time_or_the_part_of_the_day_the_log_names(client, store):
    before = state(store)
    for odd in ODD_TIMES:
        r = send(client, CHECK, check_at(odd))
        assert r.status_code == 422 and f"{odd} is not a 24-hour time. Write it as HH:MM" in r.json()["detail"], (odd, r.text[:200])
        assert r.json()["detail"].endswith("Nothing was saved")
    assert state(store) == before
    for time in ("00:00", "16:00", "23:59", "", "opening", "afternoon", "first batch, morning"):
        r = send(client, CHECK, check_at(time))
        assert r.status_code == 200, (time, r.text[:200])
        assert r.json()["draft"]["rows"][0]["readings"][0]["time"] == time


def test_the_time_of_an_incident_is_a_24_hour_time_in_the_digits_0_to_9(client, store):
    path, body = CALLS["save_incident_report"][1:]
    before = state(store)
    for odd in [*ODD_TIMES, "morning"]:
        r = send(client, path, {**body, "incident_time": odd})
        assert r.status_code == 422 and "incident_time" in r.json()["detail"], (odd, r.text[:200])
    assert state(store) == before
    for time in ("", "00:00", "23:59"):
        r = client.post(path, json={**body, "incident_time": time}, headers=H)
        assert r.status_code == 200 and r.json()["draft"]["incident_time"] == time, r.text[:200]

"""The ids of the HubSpot door, both ways, on the real seed, and the small pieces of its shared.py: values as text, the
texts of a refusal, the correlation id, who the door acts as."""

import json
import re
import uuid
from datetime import date, datetime, timezone
from types import SimpleNamespace

import pytest

from company_demo.named import DoorError
from company_demo.named.hubspot import ids, shared
from conftest import create_app, make_env

# record set of the company -> (the two digits, how many records the starting data has)
SETS = {"sl_accounts": ("20", 77), "sl_contacts": ("21", 38), "sl_leads": ("22", 120), "sl_opportunities": ("23", 56),
        "sl_support_cases": ("25", 9), "sl_products": ("26", 9), "sl_quotes": ("28", 29), "sl_meeting_notes": ("30", 7),
        "sl_activities": ("31", 33), "sl_calendar_meetings": ("32", 1), "sl_booked_orders": ("33", 13),
        "sl_territories": ("40", 5), "sl_partners": ("41", 4), "sl_deal_registrations": ("42", 6),
        "sl_subscriptions": ("43", 5), "sl_order_forms": ("44", 5), "sl_deal_approvals": ("45", 4),
        "sl_references": ("46", 5), "sl_reference_requests": ("47", 5), "sl_request_documents": ("48", 4)}


@pytest.fixture(scope="module")
def store():
    return create_app(make_env()).state.ctx.store


def a_call(store, **options):
    return SimpleNamespace(store=store, option=lambda name, default="": options.get(name, default))


# ------------------------------------------------------------------ records
def test_every_record_of_the_starting_data_has_one_id_that_leads_back(store):
    data, keys = store.data, {}
    for record_set, (digits, count) in SETS.items():
        assert len(data[record_set]) == count, record_set
        for key in data[record_set]:
            keys[key] = digits + key.partition("-")[2]
    for key in data["sl_price_book"]:
        _, first, second = key.split("-")
        keys[key] = f"49{first}{int(second):03d}"
    for record_set, digits in (("sl_opportunities", "24"), ("sl_quotes", "29")):
        for key, record in data[record_set].items():
            for number in range(1, len(record["lines"]) + 1):
                keys[f"{key}-{number}"] = f"{digits}{key.partition('-')[2]}{number:03d}"
    made = {key: ids.to_id(key) for key in keys}
    assert made == keys
    assert len(set(made.values())) == len(made) == 435 + 10 + 95
    for key, record_id in made.items():
        assert re.fullmatch(r"[1-9][0-9]{1,14}", record_id), key
        assert ids.to_key(record_id) == ids.to_key(int(record_id)) == key


def test_no_id_of_a_person_a_team_a_pipeline_or_a_stage_is_the_id_of_a_record(store):
    owners = {key: ids.owner_id(key) for key in store.data["rg_employees"]}
    users = {key: ids.user_id(key) for key in store.data["rg_employees"]}
    teams = {ids.team_id(key) for key in store.data["rg_departments"]}
    assert len(owners) == 156 and len(set(owners.values()) | {str(u) for u in users.values()} | teams) == 2 * 156 + 15
    for key in owners:
        assert ids.owner_key(owners[key]) == ids.owner_key(int(owners[key])) == key
        assert type(users[key]) is int and type(owners[key]) is str and int(owners[key]) != users[key]
        assert ids.owner_key(users[key]) is None
    pipelines = {ids.pipeline_id(1), ids.pipeline_id(2), *(ids.stage_id(1, n) for n in range(1, 7)), ids.stage_id(2, 1),
                 ids.stage_id(2, 2)}
    assert len(pipelines) == 10 and ids.pipeline_id(1) == "900100" and ids.stage_id(1, 6) == "900106"
    for other in (*owners.values(), *users.values(), *teams, *pipelines):
        assert ids.to_key(other) is None, other
    assert ids.owner_id("EMP-3351") == "113351" and ids.user_id("EMP-3351") == 123351


def test_every_kind_of_key_both_ways_and_a_new_key_in_the_same_way():
    for digits, (letters, numbers) in ids.RECORDS.items():
        for key, body in ((f"{letters}-1", "1"), (f"{letters}-99991234", "99991234")):
            if numbers == 2:
                for second in (1, 27, 999):
                    assert ids.to_id(f"{key}-{second}") == f"{digits}{body}{second:03d}"
                    assert ids.to_key(f"{digits}{body}{second:03d}") == f"{key}-{second}"
            else:
                assert ids.to_id(key) == digits + body and ids.to_key(digits + body) == key
    assert len(set(ids.RECORDS.values())) == len(ids.RECORDS) == 23


@pytest.mark.parametrize("key", ["", "ACC", "ACC-", "ACC-0", "ACC-01201", "acc-1201", "ACC-1201-1", "ACC-1201 ", "ACC-1201\n",
                                 "OPP-1531-0", "OPP-1531-01", "OPP-1531-1000", "PBL-1701", "EMP-3351", "DEP-11", "XYZ-1",
                                 "PB-1", "ACC-" + "1" * 14, "OPP-" + "1" * 11 + "-1", "ACC-\u0661", None, 201201])
def test_a_key_of_no_known_kind_has_no_id(key):
    with pytest.raises(ValueError):
        ids.to_id(key)


@pytest.mark.parametrize("given", ["", "2", "20", "200", "20 1201", " 201201", "201201 ", "201201\n", "0201201", "+201201",
                                   "201201.0", "ACC-1201", "271201", "991201", "240001", "24001", "241531000", "200001",
                                   "2" * 16, "2" * 5000, 10 ** 15, 0, -201201, 201201.0, True, None, [], "\u0662\u0660\u0661"])
def test_what_is_no_id_of_this_door_names_no_record(given):
    assert ids.to_key(given) is None and ids.owner_key(given) is None


def test_the_longest_ids_have_fifteen_digits():
    assert ids.to_key(10 ** 5000) is None  # a number Python itself will not write out is simply no id
    assert ids.to_id("ACC-" + "9" * 13) == "20" + "9" * 13 and ids.to_key("20" + "9" * 13) == "ACC-" + "9" * 13
    assert ids.to_key("24" + "9" * 13) == "OPP-" + "9" * 10 + "-999"


@pytest.mark.parametrize("make, key", [(ids.owner_id, "ACC-1201"), (ids.owner_id, "EMP-1-1"), (ids.user_id, "DEP-11"),
                                       (ids.team_id, "EMP-3351"), (ids.owner_id, None), (ids.custom_type_id, "ACC"),
                                       (ids.custom_type_id, "XYZ")])
def test_an_id_is_made_only_from_a_key_of_its_kind(make, key):
    with pytest.raises(ValueError):
        make(key)


def test_the_type_ids_are_the_product_s_and_a_custom_object_has_one_of_ours():
    assert list(ids.LINK_TYPES.items()) == [
        ("appointments", "0-421"), ("calls", "0-48"), ("communications", "0-18"), ("companies", "0-2"),
        ("contacts", "0-1"), ("courses", "0-410"), ("deals", "0-3"), ("emails", "0-49"), ("leads", "0-136"),
        ("line_items", "0-8"), ("listings", "0-420"), ("marketing_events", "0-54"), ("meetings", "0-47"),
        ("notes", "0-46"), ("orders", "0-123"), ("postal_mail", "0-116"), ("products", "0-7"), ("quotes", "0-14"),
        ("services", "0-162"), ("subscriptions", "0-69"), ("tasks", "0-27"), ("tickets", "0-5"), ("users", "0-115")]
    assert ids.OTHER_TYPES == {"carts": "0-142", "discounts": "0-84", "feedback_submissions": "0-19", "fees": "0-85",
                               "goals": "0-74", "invoices": "0-53", "payments": "0-101", "projects": "0-970",
                               "taxes": "0-86"}
    assert len(set(ids.TYPE_IDS.values())) == 32
    made = [ids.custom_type_id(x) for x in ("TER", "PRT", "DR", "SUB", "ORF", "DAP", "CRF", "RRQ", "RQD", "PBL")]
    assert made == [f"2-4{n}000000" for n in range(10)]


# ------------------------------------------------------------------ values as text
@pytest.mark.parametrize("value, text", [
    (1500, "1500"), (1500.0, "1500"), (1500.5, "1500.5"), (0.1, "0.1"), (0, "0"), (0.0, "0"), (-0.0, "0"), (-12.50, "-12.5"),
    (1e16, "10000000000000000"), (1e-7, "0.0000001"), (1.5e22, "15000000000000000000000"), (10 ** 20, "1" + "0" * 20),
    (100, "100"), (20.64, "20.64"), ("1500.00", "1500")])
def test_a_number_is_its_shortest_plain_decimal(value, text):
    assert shared.as_number(value) == text


@pytest.mark.parametrize("value", [float("inf"), float("nan")])
def test_what_is_no_number_cannot_be_written_as_one(value):
    with pytest.raises(ValueError):
        shared.as_number(value)


@pytest.mark.parametrize("value, text, millis", [
    ("2026-11-30", "2026-11-30T00:00:00.000Z", 1795996800000),
    (date(2026, 11, 30), "2026-11-30T00:00:00.000Z", 1795996800000),
    ("2026-11-30T08:30", "2026-11-30T08:30:00.000Z", 1796027400000),
    ("2026-11-30T08:30:05.250", "2026-11-30T08:30:05.250Z", 1796027405250),
    ("2026-11-30T08:30:00.000+0000", "2026-11-30T08:30:00.000Z", 1796027400000),
    ("2026-11-30T08:30:00+02:00", "2026-11-30T06:30:00.000Z", 1796020200000),
    ("2026-11-30T08:30:00Z", "2026-11-30T08:30:00.000Z", 1796027400000),
    (datetime(2026, 11, 30, 8, 30, tzinfo=timezone.utc), "2026-11-30T08:30:00.000Z", 1796027400000),
    ("1970-01-01", shared.NEVER, 0), ("1969-12-31", "1969-12-31T00:00:00.000Z", -86400000)])
def test_a_time_has_milliseconds_and_z_and_a_day_is_its_first_second(value, text, millis):
    assert shared.as_time(value) == text and shared.as_millis(value) == millis
    assert shared.as_time(text) == text and shared.as_day(value) == text[:10]


def test_an_answer_is_json_with_two_spaces_and_every_letter_as_it_is():
    assert shared.answer({"a": "Caf\u00e9 \u4e2d", "b": [1, None]}) == (
        '{\n  "a": "Caf\u00e9 \u4e2d",\n  "b": [\n    1,\n    null\n  ]\n}')


# ------------------------------------------------------------------ refusals
def error_of(refusal, prefix, status):
    """The error body of the text of a refusal, after its prefix and its status."""
    start = f"{prefix}HubSpot API Error: {status} - "
    assert isinstance(refusal, DoorError) and refusal.payload.startswith(start)
    assert "\n" not in refusal.payload
    return json.loads(refusal.payload[len(start):])


def test_a_call_without_a_scope_has_the_body_of_the_vendor_s_sample(store):
    refused = shared.missing_scope(["crm.objects.products.write", "e-commerce"])
    assert (refused.status, refused.words) == (403, "Forbidden") and "correlationId" not in refused.body
    refusal = shared.refuse(a_call(store), "Error listing HubSpot products: ", refused)
    number = uuid.uuid5(uuid.NAMESPACE_URL, f"demo-company/hubspot/{store.calls_made + 1}")
    assert refusal.payload == (
        'Error listing HubSpot products: HubSpot API Error: 403 Forbidden - {"status":"error","message":"This app '
        "hasn't been granted all required scopes to make this call. Read more about required scopes here: "
        f'https://developers.hubspot.com/scopes.","correlationId":"{number}","errors":[{{"message":"One or more of the '
        'following scopes are required.","context":{"requiredGranularScopes":["crm.objects.products.write",'
        '"e-commerce"]}}],"links":{"scopes":"https://developers.hubspot.com/scopes"},"category":"MISSING_SCOPES"}')
    assert refusal.reason == "The app has no scope for this call: it needs crm.objects.products.write or e-commerce."
    without = error_of(shared.refuse(a_call(store), "P: ", shared.missing_scope([])), "P: ", "403 Forbidden")
    assert list(without) == ["status", "message", "correlationId", "links", "category"]


def test_a_call_the_api_would_not_take_and_something_that_is_not_there(store):
    refused = shared.validation("after must be digits.")
    body = error_of(shared.refuse(a_call(store), "Error x: ", refused), "Error x: ", "400 Bad Request")
    assert list(body) == ["status", "message", "correlationId", "category"]
    assert body["status"] == "error" and body["category"] == "VALIDATION_ERROR"
    assert body["message"] == refused.reason == "after must be digits."
    errors = [{"message": "m", "code": "INVALID_INTEGER"}]
    listed = shared.validation("Values: [caf\u00e9]", errors, "A value is no number.")
    refusal = shared.refuse(a_call(store), "", listed)
    assert refusal.reason == "A value is no number." and "caf\u00e9" in refusal.payload
    body = error_of(refusal, "", "400 Bad Request")
    assert list(body) == ["status", "message", "correlationId", "errors", "category"] and body["errors"] == errors
    body = error_of(shared.refuse(a_call(store), "E: ", shared.not_found("No such record.")), "E: ", "404 Not Found")
    assert body["category"] == "OBJECT_NOT_FOUND" and body["message"] == "No such record."


def test_a_refusal_the_tool_words_itself_has_no_api_line(store):
    refusal = shared.plain(a_call(store), "Error updating HubSpot property x for deals: ", "Nothing is given.")
    assert refusal.payload == "Error updating HubSpot property x for deals: Nothing is given."
    assert refusal.reason == "Nothing is given."


def test_the_correlation_id_follows_the_count_of_calls_and_nothing_else():
    def made(count):
        return shared.correlation_id(a_call(SimpleNamespace(calls_made=count)))

    assert made(4) == made(4) and len({made(n) for n in range(50)}) == 50
    assert str(uuid.UUID(made(4))) == made(4) and uuid.UUID(made(4)).version == 5


def test_names_close_in_spelling():
    assert shared.close_to("deal", ["deals", "tickets"]) == " Close in spelling: deals."
    assert shared.close_to("zzz", ["deals"]) == "" and shared.close_to("", ["deals"]) == ""


def test_the_door_acts_as_the_employee_the_address_names(store):
    assert shared.acting(a_call(store)) == "EMP-3351" and shared.acting(a_call(store, user="")) == "EMP-3351"
    for key in store.data["rg_employees"]:
        assert shared.acting(a_call(store, user=key)) == key
    for user in ("EMP-1", "emp-3351", "113351", "ACC-1201", "x" * 500):
        with pytest.raises(DoorError) as refused:
            shared.acting(a_call(store, user=user))
        text = refused.value.payload
        assert text == refused.value.reason and "?user=EMP-" in text and user[:80] in text and len(text) < 300

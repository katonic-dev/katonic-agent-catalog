"""Customer: customers, accounts and lines, proved against the service."""
from datetime import date
from pathlib import Path

import pytest

from operator_demo.seed import build_all
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "customer.md"


def get(client, path, **params):
    r = client.get(f"/customer{path}", headers=H, params=params)
    assert r.status_code == 200, r.text
    return r.json()


def test_every_account_has_a_customer_and_every_line_an_account():
    d = build_all(TODAY_D)
    assert d["cu_customers"] and d["cu_accounts"] and d["cu_lines"]
    for acc in d["cu_accounts"].values():
        assert acc["customer_id"] in d["cu_customers"], acc["id"]
    for ln in d["cu_lines"].values():
        assert ln["account_id"] in d["cu_accounts"], ln["id"]


def test_every_phone_number_is_of_the_simulated_country_and_held_once():
    lines = build_all(TODAY_D)["cu_lines"].values()
    numbers = [ln["number"] for ln in lines]
    assert all(n.startswith("+999 555 ") for n in numbers) and len(numbers) == len(set(numbers))
    assert all(ln["sim"]["id"].startswith("LKS-SIM-") for ln in lines)


def test_the_people_of_each_area_are_in_the_one_customer_system(client):
    """The fraud area gives its people to the customer system, and both read the same record."""
    for account_id, name in (("ACC-1102", "Barnaby Quillfeather"), ("ACC-1131", "Leofric Banning"), ("ACC-1104", "Tallowby Cab Company")):
        acc = get(client, f"/accounts/{account_id}")
        assert acc["customer"]["name"] == name and acc["lines"] and acc["line_count"] == len(acc["lines"])
    assert get(client, "/lines/LIN-1310")["number"] == "+999 555 3318"


def test_an_account_comes_whole_with_its_customer_its_lines_its_notes_and_its_changes(client):
    acc = get(client, "/accounts/ACC-1104")
    assert acc["customer"]["kind"] == "business" and acc["number_block"]["first"] == "+999 555 4200"
    assert acc["notes"] and {"author_role", "date", "text"} <= set(acc["notes"][0])
    changed = get(client, "/accounts/ACC-1136")
    assert len(changed["changes"]) >= 2 and {"what", "channel", "date"} <= set(changed["changes"][0])


def test_a_line_gives_how_it_was_opened_and_when_its_sim_last_changed(client):
    ln = get(client, "/lines/LIN-1234")
    assert ln["account"]["id"] == "ACC-1134" and ln["customer"]["name"] == "Rosalind Pettifer"
    assert ln["sim"]["last_changed"] == "2026-11-26T20:10" and "opened_with" in ln
    assert get(client, "/lines/LIN-1313")["opened_with"]["service_address"].startswith("14 Quay Row")


def test_a_customer_comes_with_every_account_and_line(client):
    c = get(client, "/customers/CUS-1103")
    assert c["name"] == "Idris Fenmoor" and c["account_count"] == 1 and c["line_count"] == 5


def test_a_search_matches_any_word_of_a_name_or_a_whole_number(client):
    assert [c["id"] for c in get(client, "/customers", text="Quillfeather nobodyatall")["items"]] == ["CUS-1102"]
    assert [c["id"] for c in get(client, "/customers", text="+999 555 1190")["items"]] == ["CUS-1190"]
    assert [c["id"] for c in get(client, "/customers", text="+9995551190")["items"]] == ["CUS-1190"]
    everything = get(client, "/customers")
    assert everything["count"] == len(build_all(TODAY_D)["cu_customers"])


def test_a_search_that_finds_nothing_is_an_answer(client):
    for text in ("zeppelin", "+999 555 0000"):
        out = get(client, "/customers", text=text)
        assert out["count"] == 0 and out["items"] == [] and "no customer" in out["sentence"]


MARKED = ("CUS-1024", "CUS-1050", "CUS-1106", "CUS-1118")


def test_the_customers_recorded_as_vulnerable_are_the_four_of_the_cases():
    held = build_all(TODAY_D)["cu_customers"]
    assert sorted(c["id"] for c in held.values() if c["vulnerable"]["recorded_as_vulnerable"]) == list(MARKED)


def test_the_marker_comes_with_the_customer_in_every_read_and_carries_no_reason(client):
    c = get(client, "/customers/CUS-1118")
    assert c["vulnerable"] == {"recorded_as_vulnerable": True, "recorded_on": "2026-07-31", "recorded_by_role": "care team leader",
                               "sentence": "The customer record of CUS-1118 says the customer is recorded as vulnerable, recorded "
                                           "on 31 Jul 2026 by the care team leader."}
    assert get(client, "/accounts/ACC-1318")["customer"]["vulnerable"] == c["vulnerable"]
    assert get(client, "/lines/LIN-1328")["customer"]["vulnerable"] == c["vulnerable"]
    assert [x["vulnerable"] for x in get(client, "/customers", text="Dunstable")["items"]] == [c["vulnerable"]]
    plain = get(client, "/customers/CUS-1111")["vulnerable"]
    assert plain == {"recorded_as_vulnerable": False, "recorded_on": None, "recorded_by_role": None,
                     "sentence": "The customer record of CUS-1111 does not record the customer as vulnerable."}
    for cid in MARKED:
        marker = get(client, f"/customers/{cid}")["vulnerable"]
        assert set(marker) == {"recorded_as_vulnerable", "recorded_on", "recorded_by_role", "sentence"}
        assert marker["recorded_as_vulnerable"] is True and "recorded as vulnerable" in marker["sentence"]


@pytest.mark.parametrize("path, ident", [("/customers/CUS-1999", "CUS-1999"), ("/accounts/ACC-1139", "ACC-1139"), ("/lines/LIN-1999", "LIN-1999")])
def test_a_record_the_system_does_not_hold_answers_404_with_the_id(client, path, ident):
    r = client.get(f"/customer{path}", headers=H)
    assert r.status_code == 404 and ident in r.json()["detail"] and r.json()["applied"] is False


def test_the_first_part_has_four_operations_and_every_one_reads(client, store):
    doc = client.get("/customer/openapi.json").json()
    ops = {op["operationId"]: method for item in doc["paths"].values() for method, op in item.items()}
    first_part = ["get_account", "get_customer", "get_line", "search_customers"]
    assert all(ops[name] == "get" for name in first_part)
    # the two other parts: the contact history with transcripts and cases, and the measures behind a subscriber leaving
    assert {"list_contact_history", "get_transcript", "get_case", "save_contact_summary", "list_contact_summaries",
            "save_case_note_to_case", "get_transcript_as_recorded", "get_case_as_recorded",
            "list_contact_history_as_recorded"} <= set(ops)
    assert {"get_leaving_measures", "list_subscribers_with_leaving_signs", "get_subscriber_leaving_measures", "save_retention_list",
            "list_retention_lists", "get_line_notes_as_recorded", "get_line_leaving_measures_as_measured"} <= set(ops)
    assert len(ops) == 20
    get(client, "/accounts/ACC-1190")
    assert store.data == build_all(TODAY_D)


def test_the_scenarios_page_says_what_the_system_holds():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.startswith("## Customer (system: customer)")
    for needle in ("ACC-1139", "get_account", "CUS-1190", "recorded as vulnerable", "the operator's procedure for vulnerable customers"):
        assert needle in text, needle

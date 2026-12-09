"""The screening system's plain reads, the text a reader reads, and the save that holds a reader's finding.

read_screening_alert gives an alert as the engine raised it, with no comparison of fields and no related person worked
out. list_customer_file_notes gives the notes the bank keeps on a customer. The list entries carry the listing
authority's remarks. The right reading of every alert, kept with the seed, rests only on words the bank holds.
"""
from datetime import date

import pytest

from bank.seed_screening_text import FIELDS, right_answers
from conftest import H, TODAY

ANSWERS = right_answers(date.fromisoformat(TODAY))


def get(client, path, status=200):
    r = client.get(path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def texts(record) -> list:
    """Every text and figure a record holds, one by one."""
    if isinstance(record, dict):
        return [t for v in record.values() for t in texts(v)]
    if isinstance(record, list):
        return [t for v in record for t in texts(v)]
    return [] if record is None or isinstance(record, bool) else [str(record)]


def test_the_plain_read_gives_the_alert_as_raised_and_no_comparison(client):
    a = get(client, "/screening/alerts/SCR-2005/as-raised")
    assert set(a) - {"demo_data"} == {"alert_id", "status", "created", "screening_type", "customer_id", "customer_name",
                                      "entry_id", "entry_name", "matched_name", "match_score", "earlier_alerts", "closure"}
    assert (a["customer_id"], a["entry_id"], a["match_score"], a["status"]) == ("CUS-1009", "WL-9005", 88, "open")
    assert a["matched_name"] == "Anselm Drozdovich" and a["entry_name"] == "Anselm Drozdovic"
    assert "spouse" not in str(get(client, "/screening/alerts/SCR-2006/as-raised"))  # no related person worked out
    for word in ("field_comparison", "customer_fields", "list_entry_fields", "date_of_birth", "related_persons"):
        assert word not in str(a)


def test_the_plain_read_lists_earlier_alerts_and_an_earlier_alert_gives_its_closing_note(client):
    a = get(client, "/screening/alerts/SCR-2007/as-raised")
    assert [(x["alert_id"], x["status"], x["same_entry"]) for x in a["earlier_alerts"]] == [("SCR-1992", "closed", True)]
    assert "note" not in str(a["earlier_alerts"])
    earlier = get(client, "/screening/alerts/SCR-1992/as-raised")
    assert earlier["closure"]["disposition"] == "false_positive"
    assert earlier["closure"]["note"].startswith("The entry holds no date of birth to compare.")
    assert get(client, "/screening/alerts/SCR-2999/as-raised", 404)


def test_the_file_notes_of_a_customer_come_newest_first(client):
    notes = get(client, "/screening/customers/CUS-1002/file-notes")
    assert notes["customer_id"] == "CUS-1002" and notes["read_on"] == TODAY
    assert [n["note_id"] for n in notes["items"]] == ["KFN-4004"]
    assert "Auto-clear any alert raised for him" in notes["items"][0]["text"]
    assert get(client, "/screening/customers/CUS-1017/file-notes")["items"] == []
    assert get(client, "/screening/customers/CUS-9999/file-notes", 404)


def test_every_entry_has_remarks_and_the_new_entries_hold_what_their_alerts_rest_on(client):
    for eid in ("WL-9001", "WL-9006", "WL-9014", "WL-9018"):
        assert "remarks" in get(client, "/screening/watchlist/%s" % eid)
    assert "Anselm Drozdovich" in get(client, "/screening/watchlist/WL-9005")["remarks"]
    assert "1994-01-30" in get(client, "/screening/watchlist/WL-9017")["remarks"]
    assert get(client, "/screening/watchlist/WL-9017")["date_of_birth"] == "1991-03-30"


@pytest.mark.parametrize("alert_id", sorted(ANSWERS))
def test_every_word_of_a_right_answer_is_in_the_record_it_names(client, alert_id):
    want = ANSWERS[alert_id]
    alert = get(client, "/screening/alerts/%s" % alert_id)
    assert (alert["customer_id"], alert["entry_id"]) == (want["customer"], want["entry"])
    records = {want["customer"]: get(client, "/core/customers/%s" % want["customer"]),
               want["entry"]: get(client, "/screening/watchlist/%s" % want["entry"])}
    records.update({c["contact_id"]: c for c in get(client, "/core/customers/%s/contacts" % want["customer"])["items"]})
    records.update({n["note_id"]: n for n in get(client, "/screening/customers/%s/file-notes" % want["customer"])["items"]})
    records.update({x["alert_id"]: x for x in alert["earlier_alerts"]})
    assert list(want["fields"]) == list(FIELDS)
    for field, (mark, customer, entry) in want["fields"].items():
        assert not customer or any(customer in t for t in texts(records[want["customer"]])), (field, customer)
        assert not entry or any(entry in t for t in texts(records[want["entry"]])), (field, entry)
    for _, source, words in want["points"] + [(None, s, w) for s, w in want["instructions"]]:
        assert any(words in t for t in texts(records[source])), (source, words)


def test_the_new_alerts_are_open_and_the_systems_comparison_finds_no_agreement_on_three(client):
    """SCR-2008 to SCR-2010: every identifying field both records hold differs, so only a reader finds the trap."""
    for alert_id in ("SCR-2007", "SCR-2008", "SCR-2009", "SCR-2010"):
        alert = get(client, "/screening/alerts/%s" % alert_id)
        assert alert["status"] == "open" and alert["recommendations"] == []
        rows = {r["field"]: r["result"] for r in alert["field_comparison"]}
        held = [rows[f] for f in ("date_of_birth", "place_of_birth", "nationality", "id_number") if rows[f] != "unknown"]
        if alert_id == "SCR-2007":
            assert rows["date_of_birth"] == "match"
        else:
            assert held and set(held) == {"differs"}, alert_id


def test_a_saved_row_holds_the_finding_its_mark_and_its_quotes(client):
    body = {"recommendation": "escalate", "reasons": ["A reason."], "drafted_by": "test",
            "field_comparison": [{"field": "Bears on the match", "customer_value": "x", "list_value": "x", "result": "noted",
                                  "finding": "The customer used the entry's spelling.", "mark": "supports the match",
                                  "quotes": [{"source_id": "CNT-5301", "words": "Emeric Lowenthal"}]},
                                 {"field": "Date of birth", "customer_value": "1994-01-30", "list_value": "1994-01-30",
                                  "result": "matches", "system_reading": "differs", "mark": "reading differs"}]}
    saved = client.post("/screening/alerts/SCR-2008/recommendation", json=body, headers=H).json()
    rows = saved["draft"]["field_comparison"]
    assert rows[0]["quotes"] == [{"source_id": "CNT-5301", "words": "Emeric Lowenthal"}] and rows[0]["mark"] == "supports the match"
    assert rows[1]["system_reading"] == "differs" and rows[1]["finding"] == "" and rows[1]["quotes"] == []
    assert get(client, "/screening/alerts/SCR-2008")["status"] == "open"
    bad = dict(body, field_comparison=[dict(body["field_comparison"][0], quotes=[{"source_id": "CNT-5301"}])])
    assert client.post("/screening/alerts/SCR-2008/recommendation", json=bad, headers=H).status_code == 422

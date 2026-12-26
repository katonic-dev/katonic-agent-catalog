"""The changes of the four systems taken together: each names its person, each is on both pages, none is held by an agent, and
each refuses an odd call without a fault and without a trace."""
import copy
import json
import re
from pathlib import Path

import pytest

from conftest import ALL_SYSTEMS, H

ROOT = Path(__file__).resolve().parent.parent
CHANGES = {
    "access": {"book_first_appointment", "decide_referral", "restart_waiting_list_clock"},
    "inpatient": {"approve_discharge", "sign_off_safeguarding_plan", "cover_unfilled_shift"},
    "revenue": {"send_patient_letter", "send_authorisation_request", "decide_claim_denial", "correct_patient_bill"},
    "quality": {"decide_privileges_request", "set_incident_harm_level", "record_candour_conversation", "send_board_report",
                "send_complaint_acknowledgement"},
}
ODD_BODIES = [None, [], [1], "text", 7, True, {}, {"note": "alone"}, {"decided_by": 10 ** 30}, {"sent_by": {"id": "STF-9901"}}]


# Each change with a body its record allows, once the draft it needs is saved.
ALLOWED = {
    "book_first_appointment": ("REF-6113", {"booked_by": "PRC-220", "at": "2026-12-01T10:30", "location": "CLN-41"}),
    "decide_referral": ("REF-6101", {"decided_by": "PRC-201", "decision": "return to the referrer", "reason": "Held twice."}),
    "restart_waiting_list_clock": ("WLE-6305", {"decided_by": "PRC-201", "appointment_id": "APT-6206", "reason": "Missed."}),
    "approve_discharge": ("ENC-7101", {"decided_by": "PRC-201", "later_record_settled": ""}),
    "sign_off_safeguarding_plan": ("ENC-7102", {"signed_off_by": "PRC-228", "statement": "Read and agreed."}),
    "cover_unfilled_shift": ("2026-12-14", {"covered_by": "STF-9908", "ward_id": "WRD-31", "date": "2026-12-15", "shift": "early",
                                            "grade": "registered nurse", "number": 1, "source": "bank"}),
    "send_patient_letter": ("BIL-8501", {"sent_by": "Ilka Warren", "approval_note": ""}),
    "send_authorisation_request": ("PA-8101", {"sent_by": "STF-9901"}),
    "decide_claim_denial": ("CLM-8201", {"decided_by": "STF-9902", "decision": "appeal", "grounds": "PA-8111 covers the date."}),
    "correct_patient_bill": ("BIL-8504", {"corrected_by": "STF-9904", "reason": "It differs."}),
    "decide_privileges_request": ("CRD-9301", {"decided_by": "STF-9906", "decision": "decline", "reason": "Withdrawn."}),
    "set_incident_harm_level": ("INC-9103", {"set_by": "STF-9905", "level": "low", "grounds": "The record."}),
    "record_candour_conversation": ("INC-9101", {"recorded_by": "PRC-213", "held_on": "2026-11-30", "held_with": "the patient",
                                                 "reason_late": ""}),
    "send_board_report": ("INC-9104", {"sent_by": "STF-9905", "reason_late": ""}),
    "send_complaint_acknowledgement": ("CMP-9401", {"sent_by": "STF-9907"}),
}
DRAFTS = {
    "send_patient_letter": ("/revenue/bills/BIL-8501/letters", {
        "rows": [{"what_the_letter_must_hold": "the balance", "what_the_record_shows": "USD 400.00", "mark": "recorded"}],
        "letter_text": "Dear Ms Morrow.", "proposal": "for the billing team leader to approve and send"}),
}


def served(client) -> dict:
    """Each operation of each system, by its id: the system, the method, the path and the operation."""
    return {op["operationId"]: (system, method, path, op) for system in ALL_SYSTEMS
            for path, item in client.get(f"/{system}/openapi.json").json()["paths"].items() for method, op in item.items()}


def test_the_changes_are_these_and_each_is_on_both_pages(client):
    ops = served(client)
    found: dict = {}
    for name, (system, _, _, op) in ops.items():
        if op["x-effect"] == "change":
            found.setdefault(system, set()).add(name)
    assert found == CHANGES
    for page in ("README.md", "SCENARIOS.md"):
        text = (ROOT / page).read_text(encoding="utf-8")
        for name in set().union(*CHANGES.values()):
            assert f"`{name}`" in text, (page, name)


def test_the_readme_gives_the_number_of_operations_served(client):
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    systems = [system for system, _, _, _ in served(client).values()]
    for system in ALL_SYSTEMS:
        row = re.search(rf"^\| {system} \| .* \| (\d+) \|$", text, re.M)
        assert row and int(row[1]) == systems.count(system), system


@pytest.mark.parametrize("name", sorted(set().union(*CHANGES.values())))
def test_a_text_that_cannot_be_written_is_refused_and_nothing_is_kept(client, store, name):
    system, method, path, op = served(client)[name]
    record, body = ALLOWED[name]
    address = f"/{system}" + re.sub(r"\{\w+\}", record, path)
    if name in ("send_board_report", "send_complaint_acknowledgement"):
        from test_quality_changes import save_letter, save_review
        save_review(client, record) if name == "send_board_report" else save_letter(client, record)
    elif name in DRAFTS:
        assert client.post(DRAFTS[name][0], headers=H, json=DRAFTS[name][1]).status_code == 200
    if name != "send_patient_letter":
        body = {**body, "note": ""}
    held = copy.deepcopy(store.data)
    texts = [field for field, value in body.items() if isinstance(value, str)]
    ending = "Nothing was sent." if name.startswith("send_") else "Nothing was changed."
    for field in texts:
        for odd in ("ab\ud800", "\udc00", "\ude00\ud83d"):  # half of a pair at either end, and two halves in the wrong order
            r = client.request(method, address, headers={**H, "Content-Type": "application/json"},
                               content=json.dumps({**body, field: odd}))
            assert r.status_code == 422 and "holds a character that cannot be written" in r.json()["detail"], (field, r.text)
            assert r.json()["detail"].endswith(ending), (field, r.text)
            assert store.data == held, field
    whole = "Agreed \U0001f600"  # a whole pair, sent as its two escapes, is one character
    r = client.request(method, address, headers={**H, "Content-Type": "application/json"},
                       content=json.dumps({**body, texts[-1]: whole}))
    assert r.status_code == 200 and whole in json.dumps(r.json(), ensure_ascii=False), r.text


@pytest.mark.parametrize("name", sorted(set().union(*CHANGES.values()) - {"send_patient_letter"}))
def test_an_odd_call_is_refused_in_words_and_leaves_no_trace(client, name):
    system, method, path, op = served(client)[name]
    client.post("/admin/reset", headers=H)
    address = f"/{system}" + re.sub(r"\{\w+\}", "ZZ-0000", path)
    for body in ODD_BODIES:
        r = client.request(method, address, headers=H, json=body)
        assert r.status_code == 422 and r.json()["applied"] is False, (body, r.status_code, r.text[:300])
    fields = op["requestBody"]["content"]["application/json"]["schema"]
    fields = client.get(f"/{system}/openapi.json").json()["components"]["schemas"][fields["$ref"].split("/")[-1]]
    person = next(f for f in fields["properties"] if f.endswith("_by"))
    assert person in fields["required"], name
    good = {"book_first_appointment": {"at": "2026-12-01T10:30", "location": "CLN-41"},
            "decide_referral": {"decision": "accept", "urgency": "routine"},
            "restart_waiting_list_clock": {"appointment_id": "APT-6206", "reason": "Missed."},
            "sign_off_safeguarding_plan": {"statement": "Read and agreed."},
            "cover_unfilled_shift": {"ward_id": "WRD-31", "date": "2026-12-15", "shift": "early", "grade": "registered nurse",
                                     "number": 1, "source": "bank"},
            "decide_claim_denial": {"decision": "accept the adjustment"}, "correct_patient_bill": {"reason": "It differs."},
            "decide_privileges_request": {"decision": "decline", "reason": "Too few cases."},
            "set_incident_harm_level": {"level": "low", "grounds": "The record."},
            "record_candour_conversation": {"held_on": "2026-11-30", "held_with": "the patient"}}.get(name, {})
    ending = "Nothing was sent." if name.startswith("send_") else "Nothing was changed."
    r = client.request(method, address, headers=H, json={person: "PRC-201", **good})
    assert r.status_code == 404 and r.json()["detail"].endswith(ending), r.text
    for blank in ("", "  ", "\t", "\u00a0", "\u200b", "\u3164"):
        r = client.request(method, address, headers=H, json={person: blank, **good})
        assert r.status_code == 422 and ending in r.json()["detail"], (ascii(blank), r.text)
    left = client.get("/admin/changes", headers=H).json()
    assert not left["record_sets"], left

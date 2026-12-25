"""The changes of the four systems taken together: each names its person, each is on both pages, none is held by an agent, and
each refuses an odd call without a fault and without a trace."""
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

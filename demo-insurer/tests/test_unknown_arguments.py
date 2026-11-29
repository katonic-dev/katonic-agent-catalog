"""A field sent under a name the operation does not have is refused, through MCP and through the API.

Found on a cluster on 29 November 2026. The platform showed First Notice of Loss Intake no parameters, so
the agent guessed them from its instructions and sent "date_of_loss" and "place" for loss_date and
loss_place. Both are optional. The MCP door dropped the two names, the save answered that it was applied,
and the draft held no date and no place. The agent wrote that the claim file was saved with the date,
and the registration it asked for could never be carried out: a draft with no date of the loss is not
registered. Nothing in the answer told the agent, or a test, that anything was lost.
"""

import asyncio
import json

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from conftest import H, KEY
from insurer.mcp_doors import nearest_argument, refusal_for_unknown, unknown_arguments

SAVE = {"path_params": ["loss_report_id"], "query_params": [], "body_props": [
    "policy_id", "claim_type", "loss_date", "loss_place", "what_happened", "people_injured", "another_party_involved",
    "cover_in_force_on_loss_date", "missing_items", "notes", "proposal", "drafted_by"]}
KNOWN = SAVE["path_params"] + SAVE["body_props"]

# The claim file of LR-3001 under the names the operation has, without the date and the place.
FILE = {"policy_id": "POL-2011", "claim_type": "motor_own_damage", "what_happened": "Reversed into a bollard.",
        "people_injured": "no", "another_party_involved": "no", "cover_in_force_on_loss_date": "yes",
        "missing_items": [], "proposal": "register", "drafted_by": "First Notice of Loss Intake"}


def test_a_guessed_name_is_matched_by_its_words():
    assert nearest_argument("date_of_loss", KNOWN) == "loss_date"
    assert nearest_argument("place", KNOWN) == "loss_place"
    assert nearest_argument("person_injured", KNOWN) == "people_injured"
    assert nearest_argument("cover_on_date_of_loss", KNOWN) == "cover_in_force_on_loss_date"
    assert nearest_argument("missing", KNOWN) == "missing_items"
    assert nearest_argument("id", ["loss_report_id"]) == "loss_report_id"
    assert nearest_argument("colour", KNOWN) is None


def test_an_empty_wrapper_names_nothing_and_a_full_one_is_named():
    assert unknown_arguments(SAVE, {"arguments": {}, "loss_report_id": "LR-3001", **FILE}) == []
    assert unknown_arguments(SAVE, {"arguments": None, "loss_report_id": "LR-3001", **FILE}) == []
    assert unknown_arguments(SAVE, {"arguments": {"id": "LR-3001"}}) == ["arguments"]
    assert unknown_arguments(SAVE, {"loss_report_id": "LR-3001", "date_of_loss": "2026-11-25", **FILE}) == ["date_of_loss"]


def test_the_refusal_names_each_guess_the_argument_it_meant_and_what_is_missing():
    args = {"arguments": {"id": "LR-3001"}}
    text = refusal_for_unknown("save_claim_file_draft", SAVE, args, unknown_arguments(SAVE, args))
    assert text.startswith("Not sent: save_claim_file_draft has no argument named arguments (it holds id:")
    assert "Missing argument loss_report_id." in text
    assert "Its arguments are: loss_report_id, policy_id," in text and text.endswith("Nothing was read, saved or changed.")
    args = {"loss_report_id": "LR-3001", "date_of_loss": "2026-11-25", "place": "Marlow Reach retail park"}
    text = refusal_for_unknown("save_claim_file_draft", SAVE, args, unknown_arguments(SAVE, args))
    assert "date_of_loss (the argument is loss_date); place (the argument is loss_place)." in text
    assert "Missing argument" not in text


async def _call(base, system, calls):
    async with httpx.AsyncClient(headers={"X-API-Key": KEY}) as http:
        async with streamable_http_client(f"{base}/{system}/mcp", http_client=http) as streams:
            async with ClientSession(streams[0], streams[1]) as session:
                await session.initialize()
                return [await session.call_tool(tool, args) for tool, args in calls]


def test_through_mcp_a_save_with_guessed_names_saves_nothing_and_the_right_names_save_everything(live_server):
    report = "LR-3002"  # no other MCP test writes to it
    wrong = dict(FILE, loss_report_id=report, date_of_loss="2026-11-25", place="Marlow Reach retail park")
    right = dict(FILE, loss_report_id=report, loss_date="2026-11-25", loss_place="Marlow Reach retail park", arguments={})
    refused, before, saved, after = asyncio.run(_call(live_server, "claims", [
        ("save_claim_file_draft", wrong),
        ("list_claim_file_drafts", {"loss_report_id": report}),
        ("save_claim_file_draft", right),
        ("list_claim_file_drafts", {"loss_report_id": report}),
    ]))
    assert refused.is_error and "date_of_loss (the argument is loss_date)" in refused.content[0].text
    assert json.loads(before.content[0].text)["count"] == 0, "a refused save saved something"
    assert not saved.is_error, saved.content[0].text
    draft = json.loads(after.content[0].text)["items"][-1]
    assert (draft["loss_date"], draft["loss_place"], draft["drafted_by"]) == (
        "2026-11-25", "Marlow Reach retail park", "First Notice of Loss Intake")


def test_the_calculation_takes_the_body_of_the_save_and_nothing_more(client):
    """The settlement workflow form sends one body to calculate_settlement and to save_settlement_calculation."""
    url = "/claims/claims/CLM-4009/settlement/calculate"
    body = {"excluded_lines": [], "notes": "For the adjuster.", "drafted_by": "Settlement Calculation"}
    r = client.post(url, json=body, headers=H)
    assert r.status_code == 200 and r.json()["saved"] is False, r.text
    r = client.post(url, json=dict(body, amount_payable=100), headers=H)
    assert r.status_code == 422 and "amount_payable" in r.json()["detail"]


def test_through_the_api_an_unknown_field_is_refused_and_an_empty_wrapper_is_not(client):
    url = "/claims/loss-reports/LR-3001/claim-file"
    r = client.post(url, json=dict(FILE, date_of_loss="2026-11-25"), headers=H)
    assert r.status_code == 422 and "date_of_loss" in r.json()["detail"] and r.json()["applied"] is False
    assert client.get(url, headers=H).json()["count"] == 0
    r = client.post(url, json=dict(FILE, loss_date="2026-11-25", loss_place="Marlow Reach retail park", arguments={}), headers=H)
    assert r.status_code == 200 and r.json()["draft"]["loss_date"] == "2026-11-25", r.text

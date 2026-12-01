"""Deal Approval Pack, the workflow form, held to this company's sales system.

../sales/agents/deal-approval-pack/workflow/ holds step.py, the logic of the Code steps. These tests load it, read each
opportunity from this service at company date 2026-11-30 through the operations the Tool steps call, and hold the steps
to the right answers of SCENARIOS.md and to the agent's own tests.yaml. The form has no model step, so nothing plays a
model's part: a wrong answer is a wrong read of the system, made from a copy of a real read, and a read that is wrong but
hangs together passes, which is the limit of the form.

This form is the sales pack's one hold: only a saved pack reaches the Approve step, and the step after it calls
record_deal_approval with the body the gate builds. The tests call that change as the workflow's record step would,
after a person's approval, and hold the company's refusals. What every form of the deal desk is held to is in
deal_desk_workflow.py.

The module is skipped when the agent folder is not next to this copy of the company.
"""
import copy
import re

import pytest

import deal_desk_workflow as w
from company_demo import events
from conftest import H

AGENT = "deal-approval-pack"
w.skip_unless_written(AGENT)
K = w.KINDS[AGENT]


def run_to_the_gate(client, case: str):
    """Steps 2 to 7: find, read, check, save, write the reply, and the gate's answer or its stop text."""
    s = w.step(AGENT)
    got = w.read(client, K["get"] % s.find_opportunity_id(K["ask"] % case))
    saved = w.post(client, K["save"] % case, s.save_body(got, case))
    return s, got, saved


def record(client, case: str, body: dict):
    return client.post(w.P + "/opportunities/%s/approval/record" % case, headers=H, json=body)


def test_the_step_file_uses_the_standard_library_only():
    w.check_the_standard_library_only(AGENT)


def test_every_code_step_holds_the_functions_of_the_step_file_unchanged():
    w.check_every_code_step_holds_the_step_file(AGENT)


def test_a_code_step_takes_a_tool_steps_output_whole():
    w.check_a_code_step_takes_a_tool_steps_output_whole(AGENT)


def test_the_readme_names_every_code_step_and_keeps_no_record_of_our_own_runs():
    w.check_the_readme(AGENT)


def test_the_proposals_here_are_the_ones_scenarios_gives():
    w.check_the_proposals_are_the_ones_scenarios_gives(AGENT)


@pytest.mark.parametrize("case", list(K["cases"]))
def test_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, case):
    reply = w.check_a_right_read(client, AGENT, case)
    assert ("\nThe approval pack\n" in reply) is (case == "OPP-1511"), "a pack only where the proposal is the pack"


def test_seven_rows_with_the_terms_added_between_the_payment_terms_and_the_approver(client):
    s = w.step(AGENT)
    rows = s.save_body(w.read(client, "/opportunities/OPP-1515/approval"), "OPP-1515")["rows"]
    assert [r["check"] for r in rows] == ["Quote", "Discount", "Margin", "Payment terms", "Terms added", "Approver", "Independence"]


def test_a_discount_of_exactly_twenty_percent_falls_to_the_sales_director(client):
    """The rule that must not fire: DA-2 at exactly the sales director's limit does not reach the managing director."""
    reply = w.check_a_right_read(client, AGENT, "OPP-1511")
    assert "20.0%, exactly the limit, the sales director, Saskia Brandreth (EMP-3039) approves. | DA-2 | approval needed |" in reply
    assert "managing director" not in reply


def test_the_pack_holds_the_figures_of_scenarios_and_no_rule(client):
    s = w.step(AGENT)
    got = w.read(client, "/opportunities/OPP-1511/approval")
    pack = s.approval_pack(got)
    for words in ("Deal approval pack for OPP-1511, Stannard Hospitals Estate, brackets for the new wing.",
                  "Account: Stannard Hospitals Estate (ACC-1241).", "Owner: Dorian Halsey (EMP-3351).",
                  "Quote: QUO-1811 of 27 Nov 2026, payment terms net 30.", "List total USD 33,600.00; total USD 26,880.00;",
                  "discount USD 6,720.00, 20.0%; margin 31.3%.", "To approve: Saskia Brandreth (EMP-3039).",
                  "Nothing is approved until the approver approves"):
        assert words in pack, words
    assert not re.search(r"\bDA-\d", pack) and "_" not in pack
    for case in ("OPP-1512", "OPP-1513", "OPP-1514", "OPP-1515"):
        assert s.approval_pack(w.read(client, "/opportunities/%s/approval" % case)) == ""


def test_only_a_saved_pack_reaches_the_approval_and_record_deal_approval_takes_the_body(client, store):
    s, got, saved = run_to_the_gate(client, "OPP-1511")
    body = s.approval_body(got, saved)
    assert body == {"approved_by": "Saskia Brandreth", "draft_version": 1}
    # before a person approves, the company holds no approval of QUO-1811
    assert "DAP-1811" not in store.data.get("sl_deal_approvals", {})
    # a name that is not the approver the matrix names is refused, and nothing is recorded
    wrong = record(client, "OPP-1511", dict(body, approved_by="Cressida Holm"))
    assert wrong.status_code == 409 and wrong.json()["detail"] == "The sales director approves OPP-1511. Nothing was recorded."
    # the step after the approver's approval
    done = record(client, "OPP-1511", body)
    assert done.status_code == 200, done.text
    approval = done.json()["approval"]
    assert done.json()["applied"] is True and approval["id"] == "DAP-1811" and approval["quote_id"] == "QUO-1811"
    assert approval["approved_by"] == "EMP-3039" and approval["approved_on"] == "2026-11-30" and approval["from_draft_version"] == 1
    again = record(client, "OPP-1511", body)
    assert again.status_code == 409 and again.json()["detail"] == "QUO-1811 was approved on 30 Nov 2026. Nothing was recorded."


def test_every_other_deal_stops_at_the_gate_with_its_reply_and_the_company_records_nothing(client):
    refused = record(client, "OPP-1512", {"approved_by": "Saskia Brandreth"})
    assert refused.status_code == 409 and refused.json()["detail"] == "No deal approval pack is saved for OPP-1512. Nothing was recorded."
    for case in ("OPP-1512", "OPP-1513", "OPP-1514", "OPP-1515"):
        s, got, saved = run_to_the_gate(client, case)
        said = w.stops(s.approval_body, got, saved)
        assert said == s.render_reply(got, saved) and "The approval pack" not in said and "Saved: version 1" in said
        no = record(client, case, {"approved_by": "Saskia Brandreth"})
        assert no.status_code == 409 and no.json()["detail"].endswith("Nothing was recorded."), case
    # a latest draft that holds no pack: OPP-1511 saved again without its pack is refused too
    s, got, saved = run_to_the_gate(client, "OPP-1511")
    w.post(client, K["save"] % "OPP-1511", dict(s.save_body(got, "OPP-1511"), pack="", proposal=K["cases"]["OPP-1512"]))
    latest = record(client, "OPP-1511", {"approved_by": "Saskia Brandreth"})
    assert latest.status_code == 409 and "holds no approval pack" in latest.json()["detail"]
    # a save held for an administrator's approval does not reach the Approve step
    assert "Saved: not yet." in w.stops(s.approval_body, got, {"message": "A request is pending for an administrator's approval."})


def test_a_pack_that_names_no_approver_stops_at_the_gate(client):
    s = w.step(AGENT)
    got = w.read(client, "/opportunities/OPP-1511/approval")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["pack"]["approvers"], bad["added_by_the_company"]["pack"]["approver_id"] = [], None
    saved = w.post(client, K["save"] % "OPP-1511", s.save_body(bad, "OPP-1511"))
    assert w.stops(s.approval_body, bad, saved).startswith("Summary\n")


def test_an_opportunity_the_system_does_not_hold_fails_the_read_and_a_bad_message_stops_first(client):
    w.check_not_held_and_a_bad_message(client, AGENT)


def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client):
    w.check_a_read_that_does_not_hang_together(client, AGENT)
    s = w.step(AGENT)
    got = w.read(client, "/opportunities/OPP-1511/approval")
    no_pack = copy.deepcopy(got)
    no_pack["added_by_the_company"]["pack"] = None
    assert "the pack's figures are not given" in w.stops(s.save_body, no_pack, "OPP-1511")
    other_quote = copy.deepcopy(got)
    other_quote["added_by_the_company"]["pack"]["quote_id"] = "QUO-1812"
    assert "the pack's figures are not given" in w.stops(s.save_body, other_quote, "OPP-1511")
    stray = copy.deepcopy(w.read(client, "/opportunities/OPP-1513/approval"))
    stray["added_by_the_company"]["pack"] = got["added_by_the_company"]["pack"]
    assert "no pack is proposed and the pack's figures are given" in w.stops(s.save_body, stray, "OPP-1513")
    assert w.read(client, K["save"] % "OPP-1511")["items"] == []


def test_code_cannot_tell_a_wrong_read_from_a_right_one_and_the_company_refuses_the_wrong_name(client):
    """The limit of the form, held here on purpose. A read of OPP-1511 whose approver is the deal desk manager in the
    discount, the approver row and the pack, all agreeing, is well formed and hangs together, so it passes the check and
    the gate, which builds a body in her name. SCENARIOS.md says the sales director approves. The company checks the name
    again at the record step and refuses it, so nothing wrong is recorded."""
    s = w.step(AGENT)
    got = w.read(client, "/opportunities/OPP-1511/approval")
    wrong = copy.deepcopy(got)
    for row in wrong["added_by_the_company"]["rule_measures"]:
        row["sentence"] = row["sentence"].replace("the sales director, Saskia Brandreth (EMP-3039)", "the deal desk manager, Cressida Holm (EMP-3356)")
        row["sentence"] = row["sentence"].replace("Saskia Brandreth (EMP-3039)", "Cressida Holm (EMP-3356)")
    wrong["added_by_the_company"]["pack"].update(approvers=["Cressida Holm (EMP-3356)"], approver_id="EMP-3356")
    saved = w.post(client, K["save"] % "OPP-1511", s.save_body(wrong, "OPP-1511"))
    body = s.approval_body(wrong, saved)
    assert body == {"approved_by": "Cressida Holm", "draft_version": 1}
    assert "the sales director, Saskia Brandreth (EMP-3039) approves" in w.scenario_row("OPP-1511")
    refused = record(client, "OPP-1511", body)
    assert refused.status_code == 409 and refused.json()["detail"] == "The sales director approves OPP-1511. Nothing was recorded."


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client):
    w.check_no_reply_when_the_saved_draft_is_not_the_one_checked(client, AGENT)
    s = w.step(AGENT)
    got = w.read(client, "/opportunities/OPP-1511/approval")
    body = s.save_body(got, "OPP-1511")
    other_pack = w.post(client, K["save"] % "OPP-1511", dict(body, pack=body["pack"] + " Changed."))
    assert "No reply was written." in w.stops(s.render_reply, got, other_pack)
    assert "No reply was written." in w.stops(s.approval_body, got, other_pack)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    s = w.step(AGENT)
    values = w.check_the_code_step_texts_end_to_end(client, AGENT, as_json)
    gate = (w.workflow(AGENT) / K["steps"][3]).read_text(encoding="utf-8")
    body = __import__("json").loads(w.run(w.pasted(gate, "", values, as_json)))
    assert body == s.approval_body(values["get_deal_approval"], values["save_deal_approval_pack"])
    assert record(client, "OPP-1511", body).status_code == 200


def test_the_opportunities_the_arrival_adds_draft_a_pack_for_the_approver_the_matrix_names(client):
    s = w.step(AGENT)
    names = []
    for _ in range(2):
        came = client.post("/admin/simulate/approval-requested", headers=H).json()
        case = s.find_opportunity_id(came["message"])
        assert case == came["item_id"]
        got = w.read(client, K["get"] % case)
        saved = w.post(client, K["save"] % case, s.save_body(got, case))
        body = s.approval_body(got, saved)
        names.append(body["approved_by"])
        assert record(client, case, body).status_code == 200
    assert names == ["Cressida Holm", "Saskia Brandreth"], "8.0% for the deal desk manager, then 15.0% for the sales director"


def test_the_workflow_file_is_in_the_newer_form_and_puts_the_record_behind_an_approval():
    flow = w.check_the_workflow_file(AGENT, events.KINDS)
    assert [s["kind"] for s in flow["steps"]] == ["approval", "tool"]
    approval, send = flow["steps"]
    assert "matrix names" in approval["who_may_approve"] and approval["shows"] and approval["if_declined"] and approval["runs_only_when"]
    assert send["tool"] == "record_deal_approval" and set(send["inputs"]) == {"opportunity_id", "draft_version", "approved_by"}
    agent = w.yaml.safe_load((w.AGENTS / AGENT / "agent.yaml").read_text(encoding="utf-8"))
    # the agent never holds the change: it is the workflow's step after the approval, as in every pack
    assert all(c["tool"] != "record_deal_approval" for c in agent["changes"])
    assert all("record_deal_approval" not in need.get("operations", []) for need in agent["needs"])


def test_the_readme_puts_the_record_behind_an_approve_step():
    readme = (w.workflow(AGENT) / "README.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\|\s*(\d+)\s*\|([^|]*)\|\s*(\w+)\s*\|", readme, re.M)
    kinds = [kind for _, _, kind in rows]
    assert kinds.count("Approve") == 1 and kinds.index("Approve") < len(kinds) - 1
    after = [row for row in rows if int(row[0]) > int(rows[kinds.index("Approve")][0])]
    assert after[0][2] == "Tool" and "`record_deal_approval`" in readme.split("| %s |" % after[0][0])[1].splitlines()[0]

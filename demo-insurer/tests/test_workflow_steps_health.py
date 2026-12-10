"""The workflow form of Provider Invoice Check, held to this insurer's health system.

Provider Invoice Check holds a folder workflow/ with step.py. Pre-authorisation Preparation and Medical Claims
Adjudication Support, model-led agents, have their own files: test_workflow_steps_pre_authorisation.py and
test_workflow_steps_medical_claims_adjudication_support.py. The helpers and the three tests for every form are in
test_workflow_steps.py. The tests here read the agent's inputs from the health system at insurer date 2026-11-26
through the operations its Tool steps call, and hold the step to the right answers of SCENARIOS.md.

No model runs here.
"""
import copy
import json
import re

import pytest
import yaml

from test_workflow_steps import AGENTS, code_steps, pasted, read, run, section, step
from conftest import H


def _post(client, path: str, body: dict) -> dict:
    answer = client.post(path, headers=H, json=body)
    assert answer.status_code == 200, answer.text
    return answer.json()


def _drafts(client, path: str) -> list:
    return read(client, path + "/drafts")["items"]


def _meets_the_agents_own_checks(agent: str, ask: str, reply: str) -> None:
    """The wording checks the agent's own tests.yaml makes on a reply, for its one test with this message."""
    tests = yaml.safe_load((AGENTS / agent / "tests.yaml").read_text(encoding="utf-8"))["tests"]
    mine = [t for t in tests if t.get("input") == ask and t["given"] == "insurer_connected"]
    assert len(mine) == 1, ask
    for check in mine[0]["checks"]:
        if check["check"] == "says":
            assert all(x in reply for x in check.get("all", [])), check
            assert not check.get("any") or any(x in reply for x in check["any"]), check
        elif check["check"] == "does_not_say":
            assert not [x for x in check["any"] if x in reply], check
        elif check["check"] == "last_line_says":
            last = reply.splitlines()[-1]
            assert all(x in last for x in check.get("all", [])), check
            assert not check.get("any") or any(x in last for x in check["any"]), check


def _stops(call, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        call(*args)
    return str(stop.value)


# ---------------------------------------------------------------- provider invoice check

INVOICE = "provider-invoice-check"
ASK_INVOICE = "Check provider invoice %s against the contract."

# The invoices of the "Provider invoices" section of SCENARIOS.md: the lines with a difference, each with the system's
# kind and the clause, then the three totals. The last line of the reply is the one tests.yaml of the agent expects.
INVOICES = {
    "PI-9501": {"different": {}, "totals": (170.0, 170.0, 0.0), "last_line": "Proposal: the invoice agrees with the tariff and the contract"},
    "PI-9502": {"different": {"PI-9502-L2": ("over_the_tariff", "1.1")}, "totals": (180.0, 165.0, 15.0),
                "last_line": "Proposal: query with the provider: PI-9502-L2; total difference USD 15.00, for the claims officer to decide"},
    "PI-9503": {"different": {"PI-9503-L2": ("not_on_the_tariff", "5.1")}, "totals": (165.0, 110.0, 55.0),
                "last_line": "Proposal: query with the provider: PI-9503-L2; total difference USD 55.00, for the claims officer to decide"},
    "PI-9504": {"different": {"PI-9504-L3": ("follow_up_inside_the_free_period", "4.1")}, "totals": (112.0, 77.0, 35.0),
                "last_line": "Proposal: query with the provider: PI-9504-L3; total difference USD 35.00, for the claims officer to decide"},
    "PI-9505": {"different": {"PI-9505-L2": ("medicines_discount_not_applied", "3.1"), "PI-9505-L3": ("medicines_discount_not_applied", "3.1")},
                "totals": (102.0, 97.8, 4.2),
                "last_line": "Proposal: query with the provider: PI-9505-L2; PI-9505-L3; total difference USD 4.20, for the claims officer to decide"},
}


def test_invoice_the_figures_here_are_the_ones_scenarios_gives():
    text = section("Provider invoices")
    for invoice_id, want in INVOICES.items():
        row = next(line for line in text.splitlines() if line.startswith("| %s |" % invoice_id))
        assert "Charged {:,.2f}, agreed {:,.2f}, difference {:,.2f}".format(*want["totals"]) in row
        for line_id, (_, clause) in want["different"].items():
            assert line_id[-2:] in row and ("clause %s" % clause in row or "Clause %s" % clause in row)


@pytest.mark.parametrize("invoice_id", sorted(INVOICES))
def test_invoice_the_systems_check_passes_and_leads_to_the_draft_and_the_reply_of_scenarios(client, invoice_id):
    s, want, path = step(INVOICE), INVOICES[invoice_id], "/health/invoices/%s" % invoice_id
    assert s.find_invoice_id(ASK_INVOICE % invoice_id) == invoice_id
    got = read(client, path)
    body = s.save_body(got, invoice_id)
    assert body["finding"] == ("differences_found" if want["different"] else "agrees_with_the_contract")
    assert {d["line_id"]: (d["kind"], d["clause"]) for d in body["differences"]} == want["different"]
    assert body["drafted_by"] == s.AUTHOR == "Provider Invoice Check (workflow form)"
    assert body["notes"] == "Total charged USD {:,.2f}, total agreed USD {:,.2f}, total difference USD {:,.2f}.".format(*want["totals"])
    assert not {"total_charged", "total_agreed", "total_difference"} & set(body), "the save takes no total: the system stores its own"

    saved = _post(client, path + "/differences", body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1 and saved["draft"]["drafted_by"] == s.AUTHOR
    stored = saved["draft"]["totals_worked_out_by_the_system"]
    assert (stored["total_charged"], stored["total_agreed"], stored["total_difference"]) == want["totals"]
    assert len(_drafts(client, path)) == 1

    reply = s.render_reply(got, saved)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[-1] == want["last_line"]
    assert lines.index("") <= 7, "the summary is at most six lines under its heading"
    assert "Saved: the draft list of differences was saved as version 1." in lines
    table = [x for x in lines if x.startswith("| ") and not x.startswith("| # ")]
    assert [x.split(" | ")[0] for x in table] == ["| %d" % n for n in range(1, len(got["lines"]) + 4)]
    assert all(x.count("|") == 9 for x in table), "every row has eight cells"
    assert sum("| worked out |" in x for x in table) == 3
    assert sum("| agrees |" in x for x in table) == len(got["lines"]) - len(want["different"])
    for line_id, (kind, clause) in want["different"].items():
        row = next(x for x in table if "| %s: " % line_id in x)
        text = next(c["text"] for c in got["contract"] if c["clause"] == clause)
        assert "| %s: %s | %s |" % (clause, text, s.MARKS[kind]) in row
    at = lines.index("Working")
    assert lines[at + 1:at + 4] == got["check"]["working"]
    assert "_" not in reply and not re.search(r"\d{4}-\d{2}-\d{2}", reply), "a field name or a date as the system stores it"
    _meets_the_agents_own_checks(INVOICE, ASK_INVOICE % invoice_id, reply)

    # a draft and nothing else: no decision and no change of status
    after = read(client, path)
    assert (after["status"], after["decision"]) == ("received", None)


def _broken_checks(got: dict) -> dict:
    """Reads whose check does not hold together, each with the words the stop must hold. Built from the read of PI-9504."""
    def changed(line=None, **fields):
        bad = copy.deepcopy(got)
        (bad["check"]["lines"][line] if line is not None else bad["check"]).update(fields)
        return bad

    rows = got["check"]["lines"]
    return {
        "a line missing": (changed(lines=rows[1:]), "does not hold each line of the invoice once"),
        "a line twice": (changed(lines=rows + rows[:1]), "does not hold each line of the invoice once"),
        "a line the invoice does not hold": (changed(lines=rows[:2] + [dict(rows[2], line_id="PI-9504-L9")]), "does not hold each line of the invoice once"),
        "a kind outside the list": (changed(2, kind="other"), 'line PI-9504-L3 has the kind "other", which is not one of: agrees'),
        "a clause the contract does not hold": (changed(2, clause="7.1"), "rests on clause 7.1, which is not a clause of contract CON-5102"),
        "no clause": (changed(0, clause=""), "line PI-9504-L1 rests on clause (none)"),
        "a changed amount": (changed(2, amount_charged=30.0), "line PI-9504-L3 is checked with amount charged 30.0 and the invoice says 35.0"),
        "a kind that does not go with its difference": (changed(1, kind="over_the_tariff"), "the kind over the tariff and the difference 0.0, which do not go together"),
        "a line said to agree with a difference": (changed(2, kind="agrees"), "line PI-9504-L3 has the kind agrees and the difference 35.0"),
        "not chargeable with no first consultation": (changed(2, follow_up=None), "a first consultation that does not go with it"),
        "another list of lines with a difference": (changed(lines_with_a_difference=["PI-9504-L2"]), "are not the lines whose kind is a difference"),
        "said to agree with a line that differs": (changed(agrees_with_the_contract=True), "are not the lines whose kind is a difference"),
        "a total charged that is not the invoice's": (changed(total_charged=77.0), "its total charged is not the invoice's"),
        "no working": (changed(working=[]), "the check gives no working"),
    }


def test_invoice_a_check_that_does_not_hold_together_is_refused_and_nothing_is_saved(client):
    s, path = step(INVOICE), "/health/invoices/PI-9504"
    got = read(client, path)
    cases = _broken_checks(got)
    assert len(cases) == 14
    for name, (bad, words) in cases.items():
        said = _stops(s.save_body, bad, "PI-9504")
        assert said.startswith("The system's check of invoice PI-9504 does not agree with the invoice it came with: "), name
        assert words in said, (name, said)
        assert said.endswith("Nothing was saved."), name
    two = copy.deepcopy(got)
    two["check"]["lines"][0]["clause"], two["check"]["working"] = "9.9", None
    said = _stops(s.save_body, two)
    assert "rests on clause 9.9" in said and "gives no working" in said, "two faults are both named"
    assert _drafts(client, path) == []


def test_invoice_code_cannot_tell_a_wrong_check_from_a_right_one(client):
    """The limit of the form, held here on purpose. It has no model, so it rests wholly on the system's check: a check
    that calls the X-ray of PI-9502 agreed at the price charged hangs together, so it passes, and the draft says the
    invoice agrees. SCENARIOS.md says that line is over the tariff."""
    s = step(INVOICE)
    got = read(client, "/health/invoices/PI-9502")
    wrong = copy.deepcopy(got)
    wrong["check"]["lines"][1].update(kind="agrees", agreed_unit_price=80.0, agreed_amount=80.0, difference=0.0)
    wrong["check"].update(total_agreed=180.0, total_difference=0.0, lines_with_a_difference=[], agrees_with_the_contract=True)
    assert s.save_body(wrong, "PI-9502")["finding"] == "agrees_with_the_contract"
    assert "L2 over the tariff, clause 1.1" in section("Provider invoices")
    # no sum is done again here either: a total that is not the sum of the lines passes
    off = copy.deepcopy(got)
    off["check"]["total_agreed"] = 160.0
    assert "total agreed USD 160.00" in s.save_body(off)["notes"]


def test_invoice_lines_under_the_agreed_price_and_a_decision_already_recorded_go_to_a_claims_officer(client, store):
    s, path = step(INVOICE), "/health/invoices/PI-9502"
    # no invoice is charged under the agreed price today, so the X-ray is set to 60.00 in the insurer's own data
    line = store.data["provider_invoices"]["PI-9502"]["lines"][1]
    line.update(unit_price_charged=60.0, amount_charged=60.0)
    store.data["provider_invoices"]["PI-9502"]["total_charged"] = 160.0
    got = read(client, path)
    assert got["check"]["lines"][1]["kind"] == "under_the_tariff"
    body = s.save_body(got)
    assert [(d["line_id"], d["kind"]) for d in body["differences"]] == [("PI-9502-L2", "under_the_tariff")]
    reply = s.render_reply(got, _post(client, path + "/differences", body))
    assert reply.splitlines()[-1] == "Proposal: refer to a claims officer: PI-9502-L2; charged under the agreed price; total difference USD -5.00"
    assert "| under the tariff |" in reply and "Proposal: query" not in reply and "charged below the agreed price" in reply

    _post(client, path + "/query", {"decision": "accept_as_charged", "decided_by": "Isadora Penhallow"})
    got = read(client, path)
    body = s.save_body(got)
    assert "A decision is already recorded on the invoice: to accept the invoice as charged, by Isadora Penhallow, claims officer, on 26 Nov 2026." in body["notes"]
    reply = s.render_reply(got, _post(client, path + "/differences", body))
    assert reply.splitlines()[-1] == "Proposal: refer to a claims officer: a decision is already recorded on the invoice, by Isadora Penhallow on 26 Nov 2026"
    assert reply.splitlines().index("") == 7 and "version 2" in reply


def test_invoice_stops_on_a_bad_message_and_on_a_read_that_is_not_the_invoice_asked_for(client):
    s = step(INVOICE)
    for message in ("Check the invoice.", "Check PI-9501 and PI-9502.", "invoice PI-95021", "invoice pi-9502", "XPI-9502"):
        assert "must name one provider invoice by its id" in _stops(s.find_invoice_id, message)
    assert s.find_invoice_id("PI-9502, and again PI-9502.") == "PI-9502"
    assert s.find_invoice_id("''' ; import os ; ''' PI-9504") == "PI-9504"

    got = read(client, "/health/invoices/PI-9502")
    assert _stops(s.save_body, got, "PI-9501") == "The message names PI-9501 and the invoice that was read is PI-9502. Nothing was saved."
    assert _stops(s.save_body, {"detail": "No provider invoice with id PI-9599."}) == "The invoice was not read. Nothing was saved."
    assert "has no line to check" in _stops(s.save_body, dict(got, lines=[]))
    other = read(client, "/health/invoices/PI-9501")
    for bad in (dict(got, check=None), dict(got, check=other["check"]), {k: v for k, v in got.items() if k != "check"}):
        assert "The system's check did not come with invoice PI-9502" in _stops(s.save_body, bad)
    for bad in (dict(got, contract=[]), dict(got, contract_id="CON-5101")):
        assert "The provider's contract did not come with invoice PI-9502" in _stops(s.save_body, bad)
    assert client.get("/health/invoices/PI-9599", headers=H).status_code == 404, "an invoice the system does not hold fails the read step"


def test_invoice_no_reply_is_written_when_the_saved_draft_is_not_that_of_the_check(client):
    s, path = step(INVOICE), "/health/invoices/PI-9505"
    got = read(client, path)
    body = s.save_body(got)
    # the insurer saves a finding it does not hold to its own check, so the reply step compares the two
    agrees = _post(client, path + "/differences", {"finding": "agrees_with_the_contract", "drafted_by": s.AUTHOR})
    saved = _post(client, path + "/differences", body)
    assert s.render_reply(got, saved)
    one_row = _post(client, path + "/differences", dict(body, differences=body["differences"][:1]))
    other = _post(client, "/health/invoices/PI-9502/differences", s.save_body(read(client, "/health/invoices/PI-9502")))
    for wrong in (agrees, one_row, other, dict(saved, applied=False), {"detail": "refused"}):
        assert "No reply was written." in _stops(s.render_reply, got, wrong)


@pytest.mark.parametrize("as_json", [False, True])
def test_invoice_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    s, invoice_id = step(INVOICE), "PI-9504"
    texts = {path.name: path.read_text(encoding="utf-8") for path in code_steps(INVOICE)}
    assert sorted(texts) == ["code-step-1-find-the-invoice.py.txt", "code-step-2-check-the-read.py.txt", "code-step-3-write-the-reply.py.txt"]
    values = {}
    values["find_the_invoice"] = run(pasted(texts["code-step-1-find-the-invoice.py.txt"], ASK_INVOICE % invoice_id, values))
    assert values["find_the_invoice"] == invoice_id
    values["get_provider_invoice"] = read(client, "/health/invoices/%s" % values["find_the_invoice"])

    body = json.loads(run(pasted(texts["code-step-2-check-the-read.py.txt"], "", values, as_json)))
    assert body == s.save_body(values["get_provider_invoice"], invoice_id)
    values["save_invoice_differences"] = _post(client, "/health/invoices/%s/differences" % invoice_id, body)
    reply = run(pasted(texts["code-step-3-write-the-reply.py.txt"], "", values, as_json))
    assert reply == s.render_reply(values["get_provider_invoice"], values["save_invoice_differences"])
    assert reply.splitlines()[-1] == INVOICES[invoice_id]["last_line"]

    # a check that does not hold together stops the second step, and a message with no invoice stops the first
    values["get_provider_invoice"] = dict(values["get_provider_invoice"], check={"invoice_id": invoice_id, "lines": []})
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts["code-step-2-check-the-read.py.txt"], "", values, as_json))
    assert str(stop.value).endswith("Nothing was saved.")
    with pytest.raises(SystemExit):
        run(pasted(texts["code-step-1-find-the-invoice.py.txt"], "Check the invoice.", values))

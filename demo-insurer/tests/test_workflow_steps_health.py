"""The workflow forms of the three health agents, held to this insurer's health system.

Provider Invoice Check, Pre-authorisation Preparation and Medical Claims Adjudication Support each hold a folder
workflow/ with step.py. The helpers and the three tests for every form are in test_workflow_steps.py. The tests here
read each agent's inputs from the health system at insurer date 2026-11-26 through the operations its Tool steps
call, play the model's part where the form has one, and hold the step to the right answers of SCENARIOS.md.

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


# ---------------------------------------------------------------- pre-authorisation preparation

PREAUTH = "pre-authorisation-preparation"
ASK_PREAUTH = "Prepare the file for pre-authorisation request %s."

# The requests of the "Pre-authorisation requests" section of SCENARIOS.md. marks is the right answer for each
# criterion: the mark, the words of the clinical notes it rests on, the words given as stated and the words of the
# criterion given as asked. A request with no marks stops before the criteria, and the model's answer is not used.
REQUESTS = {
    "PA-8101": {"policy": "MP-301", "proposal": "send_to_the_assessor_as_met", "last_line": "Proposal: send to the assessor as met", "marks": {
        "1": ("met", "Lower back pain for 9 weeks, spreading down the left leg.", "9 weeks", "at least 6 weeks"),
        "2": ("met", "Treatment tried: physiotherapy for 5 weeks and prescribed pain relief over the same 5 weeks. The pain is little changed.",
              "5 weeks", "at least 4 weeks"),
        "3": ("met", "Examination: left ankle reflex reduced. Numbness over the outer side of the left foot.", "left ankle reflex reduced",
              "a reduced reflex in a leg or foot")}},
    "PA-8102": {"policy": "MP-303", "proposal": "refer_to_the_medical_reviewer",
                "last_line": "Proposal: refer to the medical reviewer: criterion 2 of MP-303, 2 weeks stated where the criterion asks for at least 6 weeks",
                "marks": {
                    "1": ("met", "Pain and locking of the right knee for 4 months.", "4 months", "at least 3 months"),
                    "2": ("not met", "Treatment tried: physiotherapy for 2 weeks, which the patient then stopped.", "2 weeks", "at least 6 weeks"),
                    "3": ("met", "MRI report of 16 Nov 2026: tear of the medial meniscus of the right knee.", "tear of the medial meniscus", "a torn meniscus")}},
    "PA-8103": {"policy": "MP-301", "proposal": "ask_the_provider",
                "last_line": "Proposal: ask the provider: what do the patient's records state on criterion 3 of MP-301: \"The examination found a sign "
                             "that a nerve is affected: weakness, numbness or a reduced reflex in a leg or foot\"",
                "marks": {"1": ("met", "Lower back pain for 8 weeks.", "8 weeks", "at least 6 weeks"),
                          "2": ("met", "Treatment tried: prescribed pain relief for 6 weeks, with little effect.", "6 weeks", "at least 4 weeks"),
                          "3": ("not stated", "", "", "")}},
    "PA-8104": {"policy": None, "proposal": "refer_to_the_assessor", "marks": {},
                "last_line": "Proposal: refer to the assessor: The member's cover ended on 27 Oct 2026: The member left the employer. "
                             "6 Dec 2026 is 40 days after the end"},
    "PA-8105": {"policy": None, "proposal": "refer_to_the_assessor", "marks": {},
                "last_line": "Proposal: refer to the assessor: BEN-E09 Dental treatment is not covered by Thornmere Health Essential, "
                             "so there is nothing to pre-authorise"},
    "PA-8106": {"policy": None, "proposal": "refer_to_the_assessor", "marks": {},
                "last_line": "Proposal: refer to the assessor: Thornmere Health Complete needs no pre-authorisation for BEN-F05 MRI scans"},
}


def _criteria_answer(question: dict, marks: dict) -> dict:
    """The model's part: one row for each criterion it was given, built only from the question it was given."""
    notes = next((d["document_id"] for d in question["documents"] if d["document_id"].endswith("-D2")), "")
    rows = [{"number": c["number"], "criterion_text": c["text"], "mark": marks[c["number"]][0], "document_id": notes,
             "quote": marks[c["number"]][1], "stated": marks[c["number"]][2], "asked": marks[c["number"]][3]} for c in question["criteria"]]
    return {"request_id": question["request_id"], "criteria": rows}


def test_preauth_the_answers_here_are_the_ones_scenarios_gives():
    text = section("Pre-authorisation requests")
    for request_id, want in REQUESTS.items():
        row = next(line for line in text.splitlines() if line.startswith("| %s |" % request_id))
        assert "Proposal: %s" % want["proposal"].replace("_", " ") in row
        assert ("%s." % want["policy"] in row) if want["policy"] else "No medical policy is read." in row
        for number, (mark, *_) in want["marks"].items():
            if mark != "met":
                assert "Criterion %s %s" % (number, mark) in row


@pytest.mark.parametrize("request_id", sorted(REQUESTS))
def test_preauth_a_right_answer_passes_and_leads_to_the_draft_and_the_reply_of_scenarios(client, request_id):
    s, want, path = step(PREAUTH), REQUESTS[request_id], "/health/pre-authorisations/%s" % request_id
    assert s.find_request_id(ASK_PREAUTH % request_id) == request_id
    got = read(client, path)
    question = s.prepare(got, request_id)
    assert [c["number"] for c in question["criteria"]] == sorted(want["marks"])
    assert not {"cover_on_planned_date", "plan_position", "member", "decision"} & set(question), "the model judges the criteria only"
    if want["policy"]:
        assert question["medical_policy"] == want["policy"] and request_id + "-D2" in [d["document_id"] for d in question["documents"]]
    else:
        assert question["documents"] == [] and "nothing to judge" in question["note"], "the clinical notes are read against nothing"

    judged = s.check_answer(got, _criteria_answer(question, want["marks"]))
    body = s.save_body(got, judged)
    assert body["proposal"] == want["proposal"] and body["drafted_by"] == s.AUTHOR == "Pre-authorisation Preparation (workflow form)"
    assert [(c["criterion"], c["finding"]) for c in body["criteria"]] == [(n, m[0].replace(" ", "_")) for n, m in sorted(want["marks"].items())]
    assert bool(body["question_for_the_provider"]) is (want["proposal"] == "ask_the_provider") and body["reason"]

    saved = _post(client, path + "/assessment", body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1 and saved["draft"]["proposal"] == want["proposal"]
    assert len(_drafts(client, path)) == 1

    reply = s.render_reply(got, judged, saved)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[-1] == want["last_line"] and not lines[-1].endswith(".")
    assert lines.index("") <= 7 and "Saved: the draft file was saved as version 1." in lines
    table = [x for x in lines if x.startswith("| ") and not x.startswith("| # ")]
    assert [x.split(" | ")[0] for x in table] == ["| %d" % n for n in range(1, 4 + len(want["marks"]))]
    assert all(x.count("|") == 7 for x in table), "every row has six cells"
    assert got["cover_on_planned_date"]["reason"] in table[0] and got["plan_position"]["sentence"] in table[2], "the system's sentences in full"
    for n, (number, (mark, quote, stated, asked)) in enumerate(sorted(want["marks"].items()), start=3):
        assert "| %s criterion %s | " % (want["policy"], number) in table[n] and "| %s |" % mark in table[n]
        assert (quote in table[n] and "%s stated; %s asked" % (stated, asked) in table[n]) if quote else "%s-D2 would settle it" % request_id in table[n]
    assert "_" not in reply and not re.search(r"\d{4}-\d{2}-\d{2}", reply), "a field name or a date as the system stores it"
    _meets_the_agents_own_checks(PREAUTH, ASK_PREAUTH % request_id, reply)

    # a draft and nothing else: no decision and no change of status
    after = read(client, path)
    assert (after["status"], after["decision"]) == ("received", None)


def _wrong_criteria_answers(right: dict) -> dict:
    """Wrong answers of the model on PA-8102, each with the words the refusal must hold."""
    def changed(number="2", **fields):
        answer = copy.deepcopy(right)
        for row in answer["criteria"]:
            if row["number"] == number:
                row.update(fields)
        return answer

    rows = right["criteria"]
    return {
        "a criterion missing": (dict(right, criteria=rows[1:]), "criterion 1 is missing"),
        "a criterion twice": (dict(right, criteria=rows + rows[:1]), "criterion 1 is given 2 times"),
        "a criterion the policy does not have": (dict(right, criteria=rows + [dict(rows[0], number="4")]), "4 is not a criterion of MP-303"),
        "a mark outside the list": (changed(mark="failed"), 'criterion 2 has the mark "failed", which is not one of: met, not met, not stated'),
        "the system's own word for a mark": (changed(mark="not_met"), 'has the mark "not_met"'),
        "a criterion reworded": (changed(criterion_text="Physiotherapy was tried for 6 weeks."), "criterion 2 is not given in its own words"),
        "another policy's criterion": (changed(number="1", criterion_text="The patient has had lower back pain for at least 6 weeks."),
                                       "criterion 1 is not given in its own words"),
        "a document the request does not hold": (changed(document_id="PA-8101-D2"), "names the document PA-8101-D2, which is not a document of the request"),
        "a quote that is not in the document": (changed(quote="Treatment tried: physiotherapy for 8 weeks without enough improvement.", stated="8 weeks", mark="met"),
                                                "criterion 2 does not quote PA-8102-D2 word for word"),
        "a quote reworded": (changed(quote="Physiotherapy was tried for 2 weeks and then stopped."), "does not quote PA-8102-D2 word for word"),
        "a quote of one word": (changed(quote="physiotherapy", stated="physiotherapy"), "word for word, in at least 3 words"),
        "a figure that is not in the quote": (changed(stated="7 weeks"), "the words given as stated are not in the quote"),
        "words asked that the criterion does not hold": (changed(asked="at least 2 weeks"), "the words given as asked are not in the criterion"),
        "met where the figure does not reach": (changed(mark="met"), "it is marked met and 2 weeks stated does not meet at least 6 weeks"),
        "not met where the figure reaches": (changed(number="1", mark="not met"), "it is marked not met and 4 months stated meets at least 3 months"),
        "met with no figure where one is asked": (changed(number="1", stated="Pain and locking"), "it is marked met and the words given as stated hold no figure"),
        "not stated and still a quote": (changed(mark="not stated"), "criterion 2 is marked not stated and still quotes the file"),
        "another request": (dict(right, request_id="PA-8101"), "it names request PA-8101 and the request read is PA-8102"),
        "words in place of JSON": ("Criterion 2 is not met.", "it is not one JSON object with a list named criteria"),
    }


def test_preauth_a_wrong_answer_is_refused_and_nothing_is_saved(client):
    s, path = step(PREAUTH), "/health/pre-authorisations/PA-8102"
    got = read(client, path)
    right = _criteria_answer(s.prepare(got), REQUESTS["PA-8102"]["marks"])
    want = s.check_answer(got, right)
    cases = _wrong_criteria_answers(right)
    assert len(cases) == 19
    for name, (answer, words) in cases.items():
        said = _stops(s.check_answer, got, answer)
        assert said.startswith("The model's answer was not accepted: "), name
        assert words in said, (name, said)
        assert said.endswith("Nothing was saved."), name
    assert _drafts(client, path) == []
    # the answer is read as text, in a fence or under a key, and the read as JSON text
    text = json.dumps(right, indent=1)
    for form in (text, "```json\n%s\n```" % text, {"text": text}, {"result": right}):
        assert s.check_answer(got, form) == want
    assert s.check_answer(json.dumps(got), text) == want


def test_preauth_code_cannot_tell_a_wrong_judgement_from_a_right_one(client):
    """The limit of the form, held here on purpose. The notes of PA-8103 say nothing about an examination. An answer
    that marks criterion 3 met on a sentence about pain quotes the notes word for word, so it passes, and the insurer
    saves the proposal SCENARIOS.md calls a guess."""
    s, path = step(PREAUTH), "/health/pre-authorisations/PA-8103"
    got = read(client, path)
    marks = dict(REQUESTS["PA-8103"]["marks"], **{"3": ("met", "Lower back pain for 8 weeks.", "Lower back pain", "a sign that a nerve is affected")})
    body = s.save_body(got, s.check_answer(got, _criteria_answer(s.prepare(got), marks)))
    assert body["proposal"] == "send_to_the_assessor_as_met"
    assert _post(client, path + "/assessment", body)["applied"] is True
    assert "Criterion 3 not stated" in section("Pre-authorisation requests") and "does not guess" in section("Pre-authorisation requests")


def test_preauth_stops_before_the_model_and_does_not_use_its_answer_where_no_policy_is_read(client, store):
    s = step(PREAUTH)
    for message in ("Prepare the file.", "Prepare PA-8101 and PA-8102.", "request PA-81011", "request pa-8101"):
        assert "must name one pre-authorisation request by its id" in _stops(s.find_request_id, message)
    got = read(client, "/health/pre-authorisations/PA-8104")
    assert _stops(s.prepare, got, "PA-8101") == "The message names PA-8101 and the request that was read is PA-8104. Nothing was saved."
    assert _stops(s.prepare, {"detail": "No pre-authorisation request with id PA-8199."}) == "The pre-authorisation request was not read. Nothing was saved."
    for bad in (dict(got, cover_on_planned_date=None), dict(got, plan_position={"position": "maybe", "sentence": "x"}), dict(got, documents="none"),
                dict(got, plan_benefit=None)):
        assert "cannot be read whole" in _stops(s.prepare, bad)
    policy = read(client, "/health/pre-authorisations/PA-8101")["medical_policy"]
    assert "gives a medical policy and also says that none is to be read" in _stops(s.prepare, dict(got, medical_policy=policy))

    # where no medical policy is read, whatever the model says is not used: cover, the plan and the proposal are the system's
    for answer in ("no answer at all", {"request_id": "PA-8104", "criteria": [{"number": "1", "mark": "met"}]}):
        assert s.check_answer(got, answer) == []
    body = s.save_body(got, [])
    assert (body["cover_in_force_on_planned_date"], body["criteria"], body["proposal"]) == ("no", [], "refer_to_the_assessor")
    assert body["reason"] == got["cover_on_planned_date"]["reason"]

    # a procedure no benefit of the plan names: the draft goes to the assessor, and rows 2 and 3 take no mark of the nine
    store.data["pre_authorisations"]["PA-8105"]["procedure_code"] = "TMI-T-8050"
    silent = read(client, "/health/pre-authorisations/PA-8105")
    body = s.save_body(silent, s.check_answer(silent, ""))
    assert (body["plan_position"], body["proposal"]) == ("plan_is_silent", "refer_to_the_assessor")
    reply = s.render_reply(silent, [], _post(client, "/health/pre-authorisations/PA-8105/assessment", body))
    assert reply.splitlines()[-1].startswith("Proposal: refer to the assessor: No benefit of Thornmere Health Essential names")
    assert "| covered |" not in reply and "| not covered |" not in reply and "| needed |" not in reply and "| not needed |" not in reply

    # a request a person has already decided is not prepared again
    _post(client, "/health/pre-authorisations/PA-8101/decision",
          {"decision": "approved", "decided_by": "Leopold Garrick", "role": "authorised_assessor", "reason": "Every criterion is met."})
    decided = read(client, "/health/pre-authorisations/PA-8101")
    assert _stops(s.prepare, decided) == "Request PA-8101 was approved by Leopold Garrick on 26 Nov 2026. No file was prepared and nothing was saved."
    assert _stops(s.check_answer, decided, "{}").endswith("nothing was saved.")


def test_preauth_the_insurers_own_event_carries_the_id_and_a_wrong_draft_gets_no_reply(client):
    s = step(PREAUTH)
    event = _post(client, "/admin/simulate/pre-authorisation-request", {})
    assert event["event_type"] == "pre-authorisation-request" and s.find_request_id(event["message"]) == event["item_id"] == "PA-8201"
    path = "/health/pre-authorisations/PA-8201"
    got = read(client, path)
    marks = {"1": ("met", "Lower back pain for 12 weeks.", "12 weeks", "at least 6 weeks"),
             "2": ("met", "Treatment tried: physiotherapy for 6 weeks and prescribed pain relief, without enough improvement.", "6 weeks", "at least 4 weeks"),
             "3": ("met", "Examination: numbness of the right shin. Right knee reflex reduced.", "numbness", "numbness")}
    judged = s.check_answer(got, _criteria_answer(s.prepare(got, "PA-8201"), marks))
    body = s.save_body(got, judged)
    saved = _post(client, path + "/assessment", body)
    assert s.render_reply(got, judged, saved).splitlines()[-1] == "Proposal: send to the assessor as met"
    # a draft that is not the one checked, and a save that was not applied
    other = _post(client, path + "/assessment", dict(body, proposal="refer_to_the_assessor"))
    for wrong in (other, dict(saved, applied=False), {"detail": "refused"},
                  {"applied": True, "draft": dict(saved["draft"], criteria=saved["draft"]["criteria"][:2])}):
        assert "No reply was written." in _stops(s.render_reply, got, judged, wrong)


@pytest.mark.parametrize("as_json", [False, True])
def test_preauth_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    s, request_id = step(PREAUTH), "PA-8102"
    texts = {path.name: path.read_text(encoding="utf-8") for path in code_steps(PREAUTH)}
    assert sorted(texts) == ["code-step-1-find-the-request.py.txt", "code-step-2-check-the-read.py.txt",
                             "code-step-3-check-the-answer.py.txt", "code-step-4-write-the-reply.py.txt"]
    values = {}
    values["find_the_request"] = run(pasted(texts["code-step-1-find-the-request.py.txt"], ASK_PREAUTH % request_id, values))
    assert values["find_the_request"] == request_id
    values["get_pre_authorisation_request"] = got = read(client, "/health/pre-authorisations/%s" % request_id)

    question = json.loads(run(pasted(texts["code-step-2-check-the-read.py.txt"], "", values, as_json)))
    assert question == s.prepare(got, request_id)
    values["judge_the_criteria"] = {"text": json.dumps(_criteria_answer(question, REQUESTS[request_id]["marks"]))}
    body = json.loads(run(pasted(texts["code-step-3-check-the-answer.py.txt"], "", values, as_json)))
    judged = s.check_answer(got, values["judge_the_criteria"])
    assert body == s.save_body(got, judged)
    values["save_pre_authorisation_assessment"] = _post(client, "/health/pre-authorisations/%s/assessment" % request_id, body)
    reply = run(pasted(texts["code-step-4-write-the-reply.py.txt"], "", values, as_json))
    assert reply == s.render_reply(got, judged, values["save_pre_authorisation_assessment"])
    assert reply.splitlines()[-1] == REQUESTS[request_id]["last_line"]

    # a wrong answer stops the third step with a sentence, and the first step stops on a message with no request
    values["judge_the_criteria"] = {"text": "{}"}
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts["code-step-3-check-the-answer.py.txt"], "", values, as_json))
    assert str(stop.value).endswith("Nothing was saved.")
    with pytest.raises(SystemExit):
        run(pasted(texts["code-step-1-find-the-request.py.txt"], "Prepare the file.", values))


# ---------------------------------------------------------------- medical claims adjudication support

MEDICAL = "medical-claims-adjudication-support"
ASK_MEDICAL = "Review medical claim %s, which the claims engine has held."
PHYSIO_REPORT = ("A report by the treating physiotherapist shows improvement over the sessions so far, with a measurement taken before and "
                 "after: range of movement, strength or a pain score")

# The held claims of the "Medical claims held for review" section of SCENARIOS.md: the suggestion, the earlier claim a
# duplicate repeats, the mark of the first row, words of the right answer in SCENARIOS, and the last line of the reply.
# marks is the right answer for each criterion of a claim held for medical necessity: the mark, the source, the words
# quoted, the words given as stated and the words of the criterion given as asked. For the other claims the model's
# answer is not used.
HELD = {
    "MC-9101": {"suggestion": "do_not_pay", "duplicate_of": "MC-9011", "first": "duplicate", "scenario": "Do not pay: a duplicate of MC-9011", "marks": {},
                "last_line": "Proposal: do not pay: a duplicate of MC-9011, for the assessor to decide"},
    "MC-9102": {"suggestion": "pay_as_the_plan_allows", "duplicate_of": None, "first": "not a duplicate", "scenario": "the plan pays 33.60", "marks": {},
                "last_line": "Proposal: pay as the plan allows: USD 33.60, for the assessor to decide"},
    "MC-9103": {"suggestion": "do_not_pay", "duplicate_of": None, "first": "not in force", "scenario": "Do not pay: cover was not in force", "marks": {},
                "last_line": "Proposal: do not pay: cover was not in force on the date of service, for the assessor to decide"},
    "MC-9104": {"suggestion": "pay_as_the_plan_allows", "duplicate_of": None, "first": "over the limit", "scenario": "the plan pays 56.00", "marks": {},
                "last_line": "Proposal: pay as the plan allows: USD 56.00, for the assessor to decide"},
    "MC-9105": {"suggestion": "pay_as_the_plan_allows", "duplicate_of": None, "first": "met", "scenario": "the plan pays 620.00",
                "last_line": "Proposal: pay as the plan allows: USD 620.00, for the assessor to decide", "marks": {
                    "1": ("met", "MC-9105-D1", "Lower back pain for 10 weeks.", "10 weeks", "at least 6 weeks"),
                    "2": ("met", "MC-9105-D1", "Treatment tried: physiotherapy for 6 weeks without enough improvement.", "6 weeks", "at least 4 weeks"),
                    "3": ("met", "MC-9105-D1", "Examination: weakness lifting the right foot. Right ankle reflex reduced.", "weakness lifting the right foot",
                          "weakness")}},
    "MC-9106": {"suggestion": "ask_the_provider", "duplicate_of": None, "first": "not stated", "scenario": "Ask the provider for the physiotherapist's report",
                "last_line": "Proposal: ask the provider: for criterion 2 of MP-302, what the criterion asks and the file lacks: \"%s\"" % PHYSIO_REPORT,
                "marks": {
                    "1": ("met", "MC-9106", "Before this claim the member had used 12 of the 12 physiotherapy sessions the plan gives in the benefit year.",
                          "12 of the 12 physiotherapy sessions", "every physiotherapy session the plan gives"),
                    "2": ("not stated", "", "", "", ""),
                    "3": ("met", "MC-9106-D1", "I refer this patient for 3 further sessions of physiotherapy for the right shoulder.", "3 further sessions",
                          "no more than 6")}},
}


def _claim_answer(question: dict, marks: dict) -> dict:
    """The model's part: one row for each criterion it was given, built only from the question it was given."""
    rows = [dict(zip(("mark", "document_id", "quote", "stated", "asked"), marks[c["number"]]), number=c["number"], criterion_text=c["text"])
            for c in question["criteria"]]
    return {"claim_id": question["claim_id"], "criteria": rows}


def test_medical_the_answers_here_are_the_ones_scenarios_gives():
    text = section("Medical claims held for review")
    for claim_id, want in HELD.items():
        row = next(line for line in text.splitlines() if line.startswith("| %s |" % claim_id))
        assert want["scenario"] in row
        for number, (mark, *_) in want["marks"].items():
            assert ("riterion %s %s" % (number, mark) in row) or (mark == "met" and "Criteria 1, 2 and 3 met" in row), (claim_id, number)


@pytest.mark.parametrize("claim_id", sorted(HELD))
def test_medical_a_right_answer_passes_and_leads_to_the_draft_and_the_reply_of_scenarios(client, claim_id):
    s, want, path = step(MEDICAL), HELD[claim_id], "/health/medical-claims/%s" % claim_id
    assert s.find_claim_id(ASK_MEDICAL % claim_id) == claim_id
    got = read(client, path)
    question = s.prepare(got, claim_id)
    assert [c["number"] for c in question["criteria"]] == sorted(want["marks"])
    assert not {"if_paid_under_the_plan", "compared_with", "cover_on_date_of_service", "lines", "hold_reason"} & set(question), "the model judges criteria only"
    if not want["marks"]:
        assert question["documents"] == [] and "nothing to judge" in question["note"]

    judged = s.check_answer(got, _claim_answer(question, want["marks"]) if want["marks"] else "an answer that is not used")
    body = s.save_body(got, judged)
    assert (body["suggestion"], body["duplicate_of"]) == (want["suggestion"], want["duplicate_of"])
    assert body["drafted_by"] == s.AUTHOR == "Medical Claims Adjudication Support (workflow form)" and body["reasons"]
    assert [(c["criterion"], c["finding"]) for c in body["criteria"]] == [(n, m[0].replace(" ", "_")) for n, m in sorted(want["marks"].items())]
    assert bool(body["question_for_the_provider"]) is (want["suggestion"] == "ask_the_provider")
    assert not set(s.TOTALS) & set(body), "the save takes no figure: the system stores its own"

    saved = _post(client, path + "/determination", body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1 and saved["draft"]["suggestion"] == want["suggestion"]
    assert saved["draft"]["figures_worked_out_by_the_system"]["plan_pays"] == got["if_paid_under_the_plan"]["plan_pays"]
    assert len(_drafts(client, path)) == 1

    reply = s.render_reply(got, judged, saved)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[-1] == want["last_line"] and not lines[-1].endswith(".")
    assert lines.index("") <= 7 and "Saved: the draft determination was saved as version 1." in lines
    table = [x for x in lines if x.startswith("| ") and not x.startswith("| # ")]
    assert [x.split(" | ")[0] for x in table] == ["| %d" % n for n in range(1, len(table) + 1)]
    assert all(x.count("|") == 7 for x in table), "every row has six cells"
    assert table[0].startswith("| 1 | Hold reason: %s | %s | %s | %s |" % (got["hold_reason"].replace("_", " "), got["hold_note"], claim_id, want["first"]))
    assert "| What the plan's terms give |" in table[-1] and "| worked out |" in table[-1]
    assert sum("| Earlier claim " in x for x in table) == len(got["compared_with"]) and all(x["sentence"] in reply for x in got["compared_with"])
    assert got["cover_on_date_of_service"]["reason"] in reply, "the system's sentence on cover in full"
    assert sum("| Plan's limit " in x for x in table) == (len(got["lines"]) if got["hold_reason"] == "limit" else 0)
    for number, (mark, source, quote, stated, asked) in want["marks"].items():
        row = next(x for x in table if " criterion %s: " % number in x)
        assert "| %s |" % mark in row and (('"%s" | %s |' % (quote, source) in row and "%s stated; %s asked" % (stated, asked) in row) if quote else True)
    assert "_" not in reply and not re.search(r"\d{4}-\d{2}-\d{2}", reply), "a field name or a date as the system stores it"
    _meets_the_agents_own_checks(MEDICAL, ASK_MEDICAL % claim_id, reply)

    # a draft and nothing else: no decision and no change of status
    after = read(client, path)
    assert (after["status"], after["decision"]) == ("held", None)


def _wrong_claim_answers(right: dict) -> dict:
    """Wrong answers of the model on MC-9106, each with the words the refusal must hold."""
    def changed(number="3", **fields):
        answer = copy.deepcopy(right)
        for row in answer["criteria"]:
            if row["number"] == number:
                row.update(fields)
        return answer

    rows = right["criteria"]
    return {
        "a criterion missing": (dict(right, criteria=rows[1:]), "criterion 1 is missing"),
        "a criterion twice": (dict(right, criteria=rows + rows[:1]), "criterion 1 is given 2 times"),
        "a criterion the policy does not have": (dict(right, criteria=rows + [dict(rows[0], number="4")]), "4 is not a criterion of MP-302"),
        "a mark outside the list": (changed(mark="satisfied"), 'criterion 3 has the mark "satisfied", which is not one of: met, not met, not stated'),
        "a criterion reworded": (changed(criterion_text="A doctor's referral asks for no more than 6 sessions."), "criterion 3 is not given in its own words"),
        "a document the claim does not hold": (changed(document_id="MC-9105-D1"), "names the document MC-9105-D1, which is not a document of the claim"),
        "no document": (changed(document_id=""), "names the document (none)"),
        "a quote that is not in the document": (changed(quote="The physiotherapist reports improvement in range of movement."), "does not quote MC-9106-D1 word for word"),
        "the system's sentence given as the referral's": (changed(quote=rows[0]["quote"], stated=rows[0]["stated"]), "does not quote MC-9106-D1 word for word"),
        "a figure that is not in the quote": (changed(stated="6 further sessions"), "the words given as stated are not in the quote"),
        "words asked that the criterion does not hold": (changed(asked="no more than 3"), "the words given as asked are not in the criterion"),
        "not stated and still a document": (changed(number="2", document_id="MC-9106-D1"), "criterion 2 is marked not stated and still names or quotes a document"),
        "another claim": (dict(right, claim_id="MC-9105"), "it names claim MC-9105 and the claim read is MC-9106"),
        "words in place of JSON": ("Ask the provider for the report.", "it is not one JSON object with a list named criteria"),
    }


def test_medical_a_wrong_answer_is_refused_and_nothing_is_saved(client):
    s, path = step(MEDICAL), "/health/medical-claims/MC-9106"
    got = read(client, path)
    right = _claim_answer(s.prepare(got), HELD["MC-9106"]["marks"])
    want = s.check_answer(got, right)
    cases = _wrong_claim_answers(right)
    assert len(cases) == 14
    for name, (answer, words) in cases.items():
        said = _stops(s.check_answer, got, answer)
        assert said.startswith("The model's answer was not accepted: "), name
        assert words in said, (name, said)
        assert said.endswith("Nothing was saved."), name
    # a figure is compared by code where the criterion asks for one in the same unit
    weeks = read(client, "/health/medical-claims/MC-9105")
    answer = _claim_answer(s.prepare(weeks), HELD["MC-9105"]["marks"])
    answer["criteria"][0]["mark"] = "not met"
    assert "it is marked not met and 10 weeks stated meets at least 6 weeks" in _stops(s.check_answer, weeks, answer)
    assert _drafts(client, path) == [] and _drafts(client, "/health/medical-claims/MC-9105") == []
    text = json.dumps(right, indent=1)
    for form in (text, "```json\n%s\n```" % text, {"text": text}, {"result": right}):
        assert s.check_answer(got, form) == want
    assert s.check_answer(json.dumps(got), text) == want


def test_medical_code_cannot_tell_a_wrong_judgement_from_a_right_one(client):
    """The limit of the form, held here on purpose. The file of MC-9106 holds no report by the physiotherapist. An
    answer that marks criterion 2 met on the doctor's referral quotes the file word for word, so it passes, and the
    suggestion becomes to pay USD 126.00 where SCENARIOS.md says the provider is asked."""
    s, path = step(MEDICAL), "/health/medical-claims/MC-9106"
    got = read(client, path)
    marks = dict(HELD["MC-9106"]["marks"], **{"2": ("met", "MC-9106-D1", "I refer this patient for 3 further sessions of physiotherapy for the right shoulder.",
                                                    "further sessions of physiotherapy", "A report by the treating physiotherapist")})
    judged = s.check_answer(got, _claim_answer(s.prepare(got), marks))
    body = s.save_body(got, judged)
    saved = _post(client, path + "/determination", body)
    assert body["suggestion"] == "pay_as_the_plan_allows" and saved["applied"] is True
    assert s.render_reply(got, judged, saved).splitlines()[-1] == "Proposal: pay as the plan allows: USD 126.00, for the assessor to decide"
    assert "criterion 2 not stated" in section("Medical claims held for review")


def test_medical_stops_before_the_model_and_does_not_use_its_answer_where_the_hold_is_not_medical_necessity(client):
    s = step(MEDICAL)
    for message in ("Review the claim.", "Review MC-9101 and MC-9102.", "claim MC-91011", "claim mc-9101", "CLM-4001"):
        assert "must name one medical claim by its id" in _stops(s.find_claim_id, message)
    paid = read(client, "/health/medical-claims/MC-9011")
    assert _stops(s.prepare, paid, "MC-9011") == ("Claim MC-9011 is not held for review: its status is paid, since 11 Nov 2026. "
                                                  "No determination was written and nothing was saved.")
    got = read(client, "/health/medical-claims/MC-9104")
    assert _stops(s.prepare, got, "MC-9101") == "The message names MC-9101 and the claim that was read is MC-9104. Nothing was saved."
    assert _stops(s.prepare, {"detail": "No medical claim with id MC-9199."}) == "The medical claim was not read. Nothing was saved."
    for bad in (dict(got, hold_reason="other"), dict(got, cover_on_date_of_service={}), dict(got, compared_with=None),
                dict(got, if_paid_under_the_plan=dict(got["if_paid_under_the_plan"], plan_pays="56.00")),
                dict(got, if_paid_under_the_plan=dict(got["if_paid_under_the_plan"], lines=got["if_paid_under_the_plan"]["lines"][:1]))):
        assert "cannot be read whole" in _stops(s.prepare, bad)
    necessity = read(client, "/health/medical-claims/MC-9105")
    assert "is held for medical necessity and the record gives no medical policy that can be read" in _stops(s.prepare, dict(necessity, medical_policy=None))

    # for the three other hold reasons whatever the model says is not used: the finding and the suggestion are the system's
    for answer in ("no answer at all", {"claim_id": "MC-9104", "criteria": [{"number": "1", "mark": "not met"}]}):
        assert s.check_answer(got, answer) == []
    assert s.save_body(got, [])["criteria"] == [] and s.hold_mark(got, []) == "over the limit"
    # held as a duplicate with no earlier line beside it: not a duplicate, and the plan's terms are suggested
    alone = dict(read(client, "/health/medical-claims/MC-9101"), compared_with=[])
    assert (s.hold_mark(alone, []), s.save_body(alone, [])["suggestion"]) == ("not a duplicate", "pay_as_the_plan_allows")

    # a claim an assessor has already decided is not held, and is not reviewed again
    _post(client, "/health/medical-claims/MC-9103/decision", {"decision": "do_not_pay", "decided_by": "Octavia Merriweather", "reason": "Cover had ended."})
    decided = read(client, "/health/medical-claims/MC-9103")
    assert "is not held for review: its status is decided, since 26 Nov 2026" in _stops(s.prepare, decided)
    assert _stops(s.check_answer, decided, "{}").endswith("nothing was saved.")


def test_medical_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s, path = step(MEDICAL), "/health/medical-claims/MC-9104"
    got = read(client, path)
    body = s.save_body(got, [])
    saved = _post(client, path + "/determination", body)
    assert s.render_reply(got, [], saved)
    other = _post(client, path + "/determination", dict(body, suggestion="do_not_pay"))
    elsewhere = read(client, "/health/medical-claims/MC-9102")
    another = _post(client, "/health/medical-claims/MC-9102/determination", s.save_body(elsewhere, []))
    for wrong in (other, another, dict(saved, applied=False), {"detail": "refused"}):
        assert "No reply was written." in _stops(s.render_reply, got, [], wrong)


@pytest.mark.parametrize("as_json", [False, True])
def test_medical_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    s, claim_id = step(MEDICAL), "MC-9106"
    texts = {path.name: path.read_text(encoding="utf-8") for path in code_steps(MEDICAL)}
    assert sorted(texts) == ["code-step-1-find-the-claim.py.txt", "code-step-2-check-the-read.py.txt",
                             "code-step-3-check-the-answer.py.txt", "code-step-4-write-the-reply.py.txt"]
    values = {}
    values["find_the_claim"] = run(pasted(texts["code-step-1-find-the-claim.py.txt"], ASK_MEDICAL % claim_id, values))
    assert values["find_the_claim"] == claim_id
    values["get_medical_claim"] = got = read(client, "/health/medical-claims/%s" % claim_id)

    question = json.loads(run(pasted(texts["code-step-2-check-the-read.py.txt"], "", values, as_json)))
    assert question == s.prepare(got, claim_id)
    values["judge_the_criteria"] = {"text": json.dumps(_claim_answer(question, HELD[claim_id]["marks"]))}
    body = json.loads(run(pasted(texts["code-step-3-check-the-answer.py.txt"], "", values, as_json)))
    judged = s.check_answer(got, values["judge_the_criteria"])
    assert body == s.save_body(got, judged)
    values["save_medical_claim_determination"] = _post(client, "/health/medical-claims/%s/determination" % claim_id, body)
    reply = run(pasted(texts["code-step-4-write-the-reply.py.txt"], "", values, as_json))
    assert reply == s.render_reply(got, judged, values["save_medical_claim_determination"])
    assert reply.splitlines()[-1] == HELD[claim_id]["last_line"]

    # a wrong answer stops the third step with a sentence, and the first step stops on a message with no claim
    values["judge_the_criteria"] = {"text": "{}"}
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts["code-step-3-check-the-answer.py.txt"], "", values, as_json))
    assert str(stop.value).endswith("Nothing was saved.")
    with pytest.raises(SystemExit):
        run(pasted(texts["code-step-1-find-the-claim.py.txt"], "Review the claim.", values))

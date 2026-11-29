"""The workflow forms of the three claims intake agents: Claims Processing, Claim Pack Completeness and First Notice
of Loss Intake. The helpers and the tests for every form are in test_workflow_steps.py.

No model runs here. Each test plays the model's part with the answer SCENARIOS.md gives, and with wrong answers.
"""
import json
import re

import pytest
import yaml

from test_workflow_steps import AGENTS, code_steps, pasted, read, run, section, step
from conftest import H


def post(client, path: str, body: dict, status: int = 200) -> dict:
    answer = client.post(path, headers=H, json=body)
    assert answer.status_code == status, answer.text
    return answer.json()


def wording_checks(agent: str, asked: str, reply: str, not_held: tuple = ()):
    """The checks the agent's own tests make on the words of a reply, for the one test that starts with this message.
    not_held names the phrases of that test this form is not held to, each with its reason where it is used."""
    tests = yaml.safe_load((AGENTS / agent / "tests.yaml").read_text(encoding="utf-8"))["tests"]
    mine = [t for t in tests if str(t.get("input", "")).startswith(asked) and t["given"] == "insurer_connected"]
    assert len(mine) == 1, asked
    last, held = reply.splitlines()[-1], 0
    for check in mine[0]["checks"]:
        if check["check"] == "says" and not set(check.get("any", [])) & set(not_held):
            assert all(x in reply for x in check.get("all", [])), check
            assert not check.get("any") or any(x in reply for x in check["any"]), check
        elif check["check"] == "does_not_say":
            assert not [x for x in check["any"] if x in reply and x not in not_held], check
        elif check["check"] == "last_line_says":
            assert all(x in last for x in check["all"]), check
        else:
            continue
        held += 1
    assert held >= 3, "the test of the agent's folder holds too few checks on the words"


def record_checks(agent: str, asked: str, drafts: list, not_held: tuple = ()):
    """The record check of the agent's own test that starts with this message, held to the newest draft this form saved.
    It keeps the values the chat form's tests expect in the record in step with what the form, run on the seed, saves."""
    tests = yaml.safe_load((AGENTS / agent / "tests.yaml").read_text(encoding="utf-8"))["tests"]
    mine = [t for t in tests if str(t.get("input", "")).startswith(asked) and t["given"] == "insurer_connected"]
    checks = [c for c in mine[0]["checks"] if c["check"] == "record_holds"]
    assert len(mine) == 1 and len(checks) == 1, asked
    newest = drafts[-1]
    for field, value in checks[0]["latest"].items():
        if field not in not_held:
            assert newest[field] == value, (field, newest[field], value)
    for field in checks[0].get("filled", []):
        assert newest[field], f"{field} is empty in the saved draft"


def refused(stop, *words):
    said = str(stop.value)
    assert said.startswith("The model's answer was not accepted: "), said
    for x in words:
        assert x in said, (x, said)
    return said


# ---------------------------------------------------------------- claims processing

SORTING = "claims-processing"
SORT = "Sort claim %s."

# "Sorting a claim" in SCENARIOS.md: the rule that applies first and what it gives, then the number of rows.
SORTED = {
    "CLM-4001": ("HG-3", "fast track", "fast-track team", "low", 3),
    "CLM-4002": ("HG-4", "standard", "property team", "medium", 4),
    "CLM-4003": ("HG-2", "complex", "senior adjuster", "medium", 2),
    "CLM-4004": ("HG-4", "standard", "theft team", "medium", 4),
    "CLM-4005": ("HG-1", "person first", "senior adjuster", "high", 1),
    "CLM-4006": ("HG-4", "standard", "property team", "medium", 4),
    "CLM-4007": ("HG-1", "person first", "senior adjuster", "high", 1),
    "CLM-4008": ("HG-4", "standard", "motor team", "medium", 4),
}
# What a right reading of each file says about people, and where it says it.
INJURED = {"CLM-4005": ("DOC-4005-1", "My passenger, Petra Tollermoor, was taken to hospital with neck pain.")}
SIGNS = {"CLM-4007": [("aged 75 or over and living alone", "note 1", "Mr Pennicott is 81 and lives alone."),
                      ("forced out of the home by the loss", "description", "The home cannot be lived in.")]}
SHOWS = {"DOC-4001-1": "Signed: C. Ashgrove Dated: 20 Nov 2026", "DOC-4001-2": "Valid until: 2 Mar 2031",
         "DOC-4001-3": "registration MR-4417-K", "DOC-4001-4": "Four photographs."}


def sorting_reads(client, claim_id: str):
    return read(client, "/claims/claims/%s" % claim_id), read(client, "/claims/handling-guide")


def sorting_model(question: dict) -> dict:
    """The model's part, built only from the question it was given."""
    claim_id = question["claim_id"]
    source, quote = INJURED.get(claim_id, ("", ""))
    signs = [{"sign": s, "source": src, "quote": q} for s, src, q in SIGNS.get(claim_id, [])]
    return {"claim_id": claim_id,
            "injured": {"mark": "yes" if quote else "no", "source": source, "quote": quote, "note": ""},
            "vulnerable": {"mark": "yes" if signs else "no", "signs": signs, "note": ""},
            "documents": [{"document_id": d["document_id"], "mark": "shows it", "quote": SHOWS[d["document_id"]], "note": ""}
                          for d in question["documents_to_judge"]]}


def triage_drafts(client, claim_id: str) -> list:
    return read(client, "/claims/claims/%s/drafts" % claim_id)["triage_drafts"]


def test_sorting_the_rules_in_the_step_file_are_the_guides_and_the_answers_here_are_those_of_scenarios(client):
    s, guide = step(SORTING), read(client, "/claims/handling-guide")
    rules = guide["sorting_rules"]["rules"]
    assert [r["rule_id"] for r in rules] == list(s.KNOWN_RULES)
    for r in rules:
        assert {k: r[k] for k in ("applies_when", "track", "team", "severity")} == s.KNOWN_RULES[r["rule_id"]]
    assert all(sign in s.KNOWN_RULES["HG-1"]["applies_when"] for sign in s.SIGNS)
    assert "USD {:,}".format(s.COMPLEX_FROM) in rules[1]["applies_when"] and "USD {:,}".format(s.FAST_UNDER) in rules[2]["applies_when"]
    text = section("Sorting a claim (rules HG-1 to HG-4, applied in order)")
    for claim_id, want in SORTED.items():
        assert "| %s | %s | %s | %s | %s |" % ((claim_id,) + want[:4]) in text


@pytest.mark.parametrize("claim_id", sorted(SORTED))
def test_sorting_a_right_answer_passes_and_leads_to_the_draft_scenarios_gives(client, claim_id):
    s, (rule_id, track, team, severity, rows) = step(SORTING), SORTED[claim_id]
    assert s.find_claim_id(SORT % claim_id) == claim_id
    claim, guide = sorting_reads(client, claim_id)
    question = s.prepare(claim, guide, claim_id)
    assert not {"estimate", "third_party_involved", "cover_on_loss_date", "decision"} & set(question), "the model is given no part the record settles"
    assert [d["document_id"] for d in question["documents_to_judge"]] == (sorted(SHOWS) if claim_id == "CLM-4001" else [])

    judged = s.check_answer(claim, sorting_model(question))
    body = s.save_body(claim, guide, judged)
    assert (body["rule_id"], body["track"], body["team"], body["severity"], body["drafted_by"]) == (rule_id, track, team, severity, s.AUTHOR)
    saved = post(client, "/claims/claims/%s/triage" % claim_id, body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1 and len(triage_drafts(client, claim_id)) == 1

    reply = s.render_reply(claim, guide, judged, saved)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines.index("") <= 6 and "Saved: the draft sorting was saved as version 1." in lines
    assert lines[-1] == "Proposal: sort as %s, %s, severity %s, under %s" % (track, team, severity, rule_id)
    table = [x for x in lines if x.startswith("| ") and not x.startswith("| # ")]
    assert [x.split(" | ")[:2] for x in table] == [["| %d" % n, "HG-%d" % n] for n in range(1, rows + 1)]
    assert all(x.count("|") == 7 for x in table), "every row has six cells"
    assert [("| applies |" in x) for x in table] == [False] * (rows - 1) + [True]
    assert "_" not in reply and not re.search(r"\d{4}-\d{2}-\d{2}", reply) and "true" not in reply.lower()
    if rule_id != "HG-1" and rows >= 2:
        assert claim["cover_on_loss_date"]["reason"] in table[1], "the HG-2 row gives the system's sentence on cover in full"
    if claim_id in ("CLM-4001", "CLM-4003", "CLM-4005", "CLM-4007", "CLM-4008"):
        # the driver point of the test on CLM-4008 is raised in the message, and this form takes only the id from it
        wording_checks(SORTING, SORT % claim_id, reply, not_held=("coverage check",))

    after = read(client, "/claims/claims/%s" % claim_id)
    assert (after["status"], after["handling_team"], after["decision"]) == (claim["status"], claim["handling_team"], None)


def test_sorting_a_wrong_answer_is_refused_and_nothing_is_saved(client):
    s = step(SORTING)
    claim, guide = sorting_reads(client, "CLM-4001")
    right = sorting_model(s.prepare(claim, guide))
    s.check_answer(claim, right)

    def changed(document_id="DOC-4001-1", injured=None, vulnerable=None, **fields):
        answer = json.loads(json.dumps(right))
        answer["injured"].update(injured or {})
        answer["vulnerable"].update(vulnerable or {})
        for row in answer["documents"]:
            if row["document_id"] == document_id:
                row.update(fields)
        return answer

    sign = {"sign": "a serious illness", "source": "description", "quote": "Nobody was hurt"}
    cases = {
        "a document missing": (dict(right, documents=right["documents"][1:]), "document DOC-4001-1 is missing"),
        "a document twice": (dict(right, documents=right["documents"] + right["documents"][:1]), "document DOC-4001-1 is given 2 times"),
        "a document that was not to be judged": (dict(right, documents=right["documents"] + [dict(right["documents"][0], document_id="DOC-4001-9")]),
                                                 "DOC-4001-9 is not a document that was to be judged"),
        "a mark outside the list": (changed(mark="received"), 'has the mark "received", which is not one of: shows it, does not show it, cannot tell'),
        "a quote reworded": (changed(quote="Signed by C. Ashgrove on 20 Nov 2026"), "document DOC-4001-1 gives a quote that is not in DOC-4001-1 word for word"),
        "a quote from another document": (changed(quote=SHOWS["DOC-4001-2"]), "a quote that is not in DOC-4001-1 word for word"),
        "shows it with no quote": (changed(quote=""), "a quote that is not between 8 and 300 characters long"),
        "a fault with no note": (changed(mark="does not show it"), "document DOC-4001-1 has no note"),
        "an amount in a note": (changed(mark="cannot tell", note="The total of USD 2,350.00 may be wrong."), "the note on document DOC-4001-1 holds an amount"),
        "a person injured with no quote": (changed(injured={"mark": "yes"}), "the answer on a person injured names the source (none)"),
        "a source that is not in the file": (changed(injured={"mark": "yes", "source": "DOC-4001-9", "quote": "A passenger was hurt."}),
                                             "names the source DOC-4001-9, which is not a text of the file"),
        "an injury the file does not say": (changed(injured={"mark": "yes", "source": "DOC-4001-1", "quote": "Anyone injured: Yes"}),
                                            "a quote that is not in DOC-4001-1 word for word"),
        "a mark on the injury outside the list": (changed(injured={"mark": "maybe"}), 'has the mark "maybe", which is not one of: yes, no, cannot tell'),
        "cannot tell with no note": (changed(injured={"mark": "cannot tell"}), "the answer on a person injured has no note"),
        "a sign the guide does not list": (changed(vulnerable={"mark": "yes", "signs": [dict(sign, sign="aged 70 and living alone")]}),
                                           "is not one of the guide's signs of a vulnerable customer"),
        "a sign twice": (changed(vulnerable={"mark": "yes", "signs": [sign, sign]}), 'the sign "a serious illness" is given twice'),
        "vulnerable with no sign": (changed(vulnerable={"mark": "yes"}), "must give at least one sign with the mark yes"),
        "a sign and the mark no": (changed(vulnerable={"signs": [sign]}), "must give at least one sign with the mark yes, and none with another mark"),
        "another claim": (dict(right, claim_id="CLM-4005"), "it names claim CLM-4005 and the claim read is CLM-4001"),
        "words in place of JSON": ("Nobody was hurt, so this is a fast track claim.", "it is not one JSON object"),
    }
    assert len(cases) == 20
    for name, (answer, words) in cases.items():
        with pytest.raises(SystemExit) as stop:
            s.check_answer(claim, answer)
        assert refused(stop, words).endswith("Nothing was sorted or saved."), name
    assert triage_drafts(client, "CLM-4001") == []
    # the answer is read as text, in a fence, or under a key, and the reads may arrive as JSON text
    for form in (json.dumps(right), "```json\n%s\n```" % json.dumps(right, indent=1), {"text": json.dumps(right)}, {"result": right}):
        assert s.check_answer(json.dumps(claim), form) == s.check_answer(claim, right)


def test_sorting_code_cannot_tell_a_wrong_reading_from_a_right_one(client):
    """The limit of the form: an answer that misses the injured passenger of CLM-4005 is well formed, so it passes, and
    the rules then give the liability team under HG-2, where SCENARIOS.md gives person first under HG-1."""
    s = step(SORTING)
    claim, guide = sorting_reads(client, "CLM-4005")
    answer = sorting_model(s.prepare(claim, guide))
    answer["injured"] = {"mark": "no", "source": "", "quote": "", "note": ""}
    body = s.save_body(claim, guide, s.check_answer(claim, answer))
    assert (body["rule_id"], body["track"], body["team"], body["severity"]) == ("HG-2", "complex", "liability team", "medium")
    assert SORTED["CLM-4005"][0] == "HG-1"


def test_sorting_a_document_that_does_not_show_what_it_must_takes_the_claim_off_the_fast_track(client):
    s = step(SORTING)
    claim, guide = sorting_reads(client, "CLM-4001")
    answer = sorting_model(s.prepare(claim, guide))
    answer["documents"][2].update(mark="does not show it", quote="", note="The estimate names another registration than the insured vehicle.")
    judged = s.check_answer(claim, answer)
    body = s.save_body(claim, guide, judged)
    assert (body["rule_id"], body["team"], body["severity"]) == ("HG-4", "motor team", "low")
    result = s.sort_claim(claim, guide, judged)
    assert [r["mark"] for r in result["rows"]] == ["does not apply"] * 3 + ["applies"]
    assert "DOC-4001-3 Repair estimate does not show what it must: The estimate names another registration" in result["rows"][2]["shows"]


def test_sorting_stops_before_the_model_and_a_claim_for_a_handler_stops_before_the_save(client):
    s = step(SORTING)
    for message in ("Sort the claim.", "Sort CLM-4001 and CLM-4003.", "claim CLM-40011", "claim clm-4001"):
        with pytest.raises(SystemExit) as stop:
            s.find_claim_id(message)
        assert "must name one claim by its id" in str(stop.value) and str(stop.value).endswith("Nothing was sorted or saved.")
    claim, guide = sorting_reads(client, "CLM-4001")
    rules = guide["sorting_rules"]["rules"]
    reworded = [dict(rules[0])] + [dict(rules[1], applies_when=rules[1]["applies_when"].replace("25,000", "30,000"))] + rules[2:]
    stops = {
        "a claim the system does not hold": ((client.get("/claims/claims/CLM-4999", headers=H).json(), guide, "CLM-4999"), "The claim was not read."),
        "another claim than the message names": ((claim, guide, "CLM-4003"), "The message names CLM-4003 and the claim that was read is CLM-4001."),
        "a guide with a rule reworded": ((claim, {"sorting_rules": {"rules": reworded}}, ""), "Rule HG-2 of the claims handling guide is no longer worded"),
        "a guide with a rule more": ((claim, {"sorting_rules": {"rules": rules + [dict(rules[3], rule_id="HG-4a")]}}, ""), "does not hold the sorting rules HG-1 to HG-4"),
        "no guide": ((claim, {"detail": "refused"}, ""), "does not hold the sorting rules HG-1 to HG-4"),
        "a claim type with no team in HG-4": ((dict(claim, claim_type="marine_cargo", claim_type_label="Marine: cargo"), guide, ""),
                                              "has a claim type that rule HG-4 gives no team for (Marine: cargo)"),
    }
    for name, (given, words) in stops.items():
        with pytest.raises(SystemExit) as stop:
            s.prepare(*given)
        assert words in str(stop.value) and str(stop.value).endswith("Nothing was sorted or saved."), name

    # a claim as it stands when it is registered has no estimate: no rule after HG-1 is settled, so it is for a handler
    post(client, "/claims/loss-reports/LR-3001/claim-file", {
        "policy_id": "POL-2011", "claim_type": "motor_own_damage", "loss_date": "2026-11-25", "what_happened": "Reversed into a bollard.",
        "people_injured": "no", "another_party_involved": "no", "cover_in_force_on_loss_date": "yes", "proposal": "register"})
    new_id = post(client, "/claims/loss-reports/LR-3001/register", {"draft_version": 1, "registered_by": "A handler"})["claim_id"]
    new = read(client, "/claims/claims/%s" % new_id)
    question = s.prepare(new, guide, new_id)
    assert [t["source"] for t in question["texts"]] == ["description"] and question["documents_to_judge"] == []
    with pytest.raises(SystemExit) as stop:
        s.save_body(new, guide, s.check_answer(new, sorting_model(question)))
    assert str(stop.value) == ("Claim %s was not sorted and is for a handler: the file does not settle whether rule HG-2 applies: "
                               "no estimate yet. Nothing was saved." % new_id)
    # a reading the model cannot settle goes the same way
    answer = sorting_model(s.prepare(claim, guide))
    answer["injured"] = {"mark": "cannot tell", "source": "", "quote": "", "note": "The claim form and the description disagree on whether anyone was hurt."}
    with pytest.raises(SystemExit) as stop:
        s.save_body(claim, guide, s.check_answer(claim, answer))
    assert "is for a handler: the file does not settle whether rule HG-1 applies: The claim form and the description disagree" in str(stop.value)
    assert triage_drafts(client, new_id) == [] and triage_drafts(client, "CLM-4001") == []

    # no reply is written when the save was not applied or holds another sorting
    judged = s.check_answer(claim, sorting_model(s.prepare(claim, guide)))
    saved = post(client, "/claims/claims/CLM-4001/triage", s.save_body(claim, guide, judged))
    for wrong in (dict(saved, applied=False), {"detail": "refused"}, {"applied": True, "draft": dict(saved["draft"], team="motor team")}):
        with pytest.raises(SystemExit) as stop:
            s.render_reply(claim, guide, judged, wrong)
        assert "No reply was written." in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True])
def test_sorting_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    s, claim_id = step(SORTING), "CLM-4001"
    texts = {path.name: path.read_text(encoding="utf-8") for path in code_steps(SORTING)}
    assert sorted(texts) == ["code-step-1-find-the-claim.py.txt", "code-step-2-check-the-reads.py.txt",
                             "code-step-3-check-the-answer.py.txt", "code-step-4-write-the-reply.py.txt"]
    values = {"find_the_claim": run(pasted(texts["code-step-1-find-the-claim.py.txt"], SORT % claim_id, {}))}
    assert values["find_the_claim"] == claim_id
    values["get_claim"], values["get_claims_handling_guide"] = sorting_reads(client, claim_id)
    question = json.loads(run(pasted(texts["code-step-2-check-the-reads.py.txt"], "", values, as_json)))
    assert question == s.prepare(values["get_claim"], values["get_claims_handling_guide"], claim_id)

    values["judge_the_file"] = {"text": json.dumps(sorting_model(question))}
    body = json.loads(run(pasted(texts["code-step-3-check-the-answer.py.txt"], "", values, as_json)))
    judged = s.check_answer(values["get_claim"], values["judge_the_file"])
    assert body == s.save_body(values["get_claim"], values["get_claims_handling_guide"], judged)
    values["save_claim_triage"] = post(client, "/claims/claims/%s/triage" % claim_id, body)
    reply = run(pasted(texts["code-step-4-write-the-reply.py.txt"], "", values, as_json))
    assert reply == s.render_reply(values["get_claim"], values["get_claims_handling_guide"], judged, values["save_claim_triage"])
    assert reply.splitlines()[-1] == "Proposal: sort as fast track, fast-track team, severity low, under HG-3"

    values["judge_the_file"] = {"text": "{}"}
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts["code-step-3-check-the-answer.py.txt"], "", values, as_json))
    assert "Nothing was sorted or saved." in str(stop.value)
    with pytest.raises(SystemExit):
        run(pasted(texts["code-step-1-find-the-claim.py.txt"], "Sort the claim.", values))


# ---------------------------------------------------------------- claim pack completeness

PACK = "claim-pack-completeness"
CHECK = "Check the pack of claim %s."

# "Checking the pack" in SCENARIOS.md: the finding for each line of the checklist, in its order, and the last line.
PACKS = {
    "CLM-4001": (["received"] * 4, "Proposal: the pack is complete"),
    "CLM-4002": (["received", "missing", "received", "cannot_be_read"], "Proposal: ask the customer for: Plumber's report; Photographs of the damage"),
    "CLM-4004": (["received"] * 4, "Proposal: the pack is complete"),
    "CLM-4005": (["received", "received", "missing", "received", "does_not_show_what_it_must", "received"],
                 "Proposal: ask the customer for: Police report; Repair estimate"),
    "CLM-4007": (["received"] * 4 + ["missing"], "Proposal: ask the customer for: List of contents damaged"),
}
# The words of each document that show what its line of the checklist asks.
SHOWN = dict(SHOWS, **{
    "DOC-4002-1": "Signed: E. Marrowdene Dated: 16 Nov 2026", "DOC-4002-2": "Property: 3 Weavers Yard, Tallowby, Meridia",
    "DOC-4004-1": "Signed: O. Fenwright Dated: 19 Nov 2026", "DOC-4004-2": "report number PIP-26-121377 Date of report: 19 Nov 2026",
    "DOC-4004-3": "Registration: PI-9031-C", "DOC-4004-4": "Two keys exist. One is with me. The other was in the vehicle when it was taken.",
    "DOC-4005-1": "Signed: B. Tollermoor Dated: 22 Nov 2026", "DOC-4005-2": "Valid until: 18 Aug 2029",
    "DOC-4005-3": "Other driver: Sorrel Mackinder. Other vehicle: Orrin Bay 1.6 saloon, registration MR-1193-F.", "DOC-4005-5": "Six photographs.",
    "DOC-4007-1": "Signed: A. Pennicott Dated: 23 Nov 2026", "DOC-4007-2": "Origin of the fire: the tumble dryer in the utility room.",
    "DOC-4007-3": "Property: 9 Ferrymans Walk, Port Ilvane, Meridia", "DOC-4007-4": "Nine photographs.",
})
NOT_SHOWN = {"DOC-4005-4": ("registration MR-7702-B", "The estimate names MR-7702-B and the insured vehicle is MR-7720-B, which the photographs DOC-4005-5 name")}
DISAGREE = {"CLM-4007": [{"point": "where the fire started", "first": "DOC-4007-1", "first_quote": "the fire started at the cooker in the kitchen",
                          "second": "DOC-4007-2", "second_quote": "Origin of the fire: the tumble dryer in the utility room."}]}


def pack_model(question: dict) -> dict:
    """The model's part, built only from the question it was given."""
    rows = []
    for d in question["documents_to_judge"]:
        quote, note = NOT_SHOWN.get(d["document_id"], (SHOWN.get(d["document_id"]), ""))
        rows.append({"document_id": d["document_id"], "mark": "does not show it" if note else "shows it", "quote": quote, "note": note})
    return {"claim_id": question["claim_id"], "documents": rows, "disagreements": DISAGREE.get(question["claim_id"], [])}


def pack_drafts(client, claim_id: str) -> list:
    return read(client, "/claims/claims/%s/drafts" % claim_id)["pack_check_drafts"]


@pytest.mark.parametrize("claim_id", sorted(PACKS))
def test_pack_a_right_answer_passes_and_leads_to_the_draft_scenarios_gives(client, claim_id):
    s, (findings, last_line) = step(PACK), PACKS[claim_id]
    row = next(x for x in section("Checking the pack").splitlines() if x.startswith("| %s |" % claim_id))
    assert ("Four of four received." in row) == (set(findings) == {"received"}) and ("issing" in row) == ("missing" in findings or claim_id == "CLM-4001")
    assert ("cannot be read" in row) == ("cannot_be_read" in findings) and ("does not show what it must" in row) == ("does_not_show_what_it_must" in findings)
    assert s.find_claim_id(CHECK % claim_id) == claim_id
    claim = read(client, "/claims/claims/%s" % claim_id)
    question = s.prepare(claim, claim_id)
    checklist = claim["document_checklist"]
    assert [d["document_id"] for d in question["documents_to_judge"]] == [r["document_id"] for r in checklist if r["in_the_file"] and r["readable"]]
    assert not [d for d in question["documents_to_judge"] + question["other_documents"] if not d["text"]], "the model is given no document it cannot read"

    judged = s.check_answer(claim, pack_model(question))
    body = s.save_body(claim, judged)
    assert [(i["doc_type"], i["finding"], i["document_id"]) for i in body["items"]] == [
        (r["doc_type"], f, r["document_id"]) for r, f in zip(checklist, findings)] and len(findings) == len(checklist)
    assert body["proposal"] == ("pack_complete" if set(findings) == {"received"} else "ask_the_customer") and body["drafted_by"] == s.AUTHOR
    saved = post(client, "/claims/claims/%s/pack-check" % claim_id, body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1 and len(pack_drafts(client, claim_id)) == 1

    reply = s.render_reply(claim, judged, saved)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines.index("") <= 7 and "Saved: the draft pack check was saved as version 1." in lines
    assert lines[-1] == last_line
    table = [x for x in lines if x.startswith("| ") and not x.startswith("| # ")]
    assert [x.split(" | ")[:2] for x in table] == [["| %d" % n, r["label"]] for n, r in enumerate(checklist, start=1)]
    assert [x.split(" | ")[4] for x in table] == [f.replace("_", " ") for f in findings] and all(x.count("|") == 7 for x in table)
    assert "_" not in reply and not re.search(r"\d{4}-\d{2}-\d{2}", reply)
    wording_checks(PACK, CHECK % claim_id, reply)
    if claim_id == "CLM-4002":
        assert "The scan is too dark to read." in table[3]
    if claim_id == "CLM-4004":
        assert "DOC-4004-5, Valuation and hire car invoice, is in the file and is not a checklist item." in lines
    if claim_id == "CLM-4005":
        assert "MR-7702-B" in table[4] and "The claim says the policy insures: Vesper Lane 1.4 hatchback, 2021, registration MR-7720-B." in table[4]
    if claim_id == "CLM-4007":
        adjuster = [x for x in lines if x.startswith("For the adjuster: ")]
        assert len(adjuster) == 1 and "Neither is chosen." in adjuster[0] and lines.index(adjuster[0]) < lines.index("")
        assert "For the adjuster: disagrees with DOC-4007-2 on where the fire started." in table[0] and "| received |" in table[0]
    after = read(client, "/claims/claims/%s" % claim_id)
    assert (after["status"], after["letters_sent"]) == (claim["status"], [])


def test_pack_a_wrong_answer_is_refused_and_nothing_is_saved(client):
    s = step(PACK)
    claim = read(client, "/claims/claims/CLM-4005")
    right = pack_model(s.prepare(claim))
    s.check_answer(claim, right)

    def changed(document_id="DOC-4005-1", **fields):
        answer = json.loads(json.dumps(right))
        for row in answer["documents"]:
            if row["document_id"] == document_id:
                row.update(fields)
        return answer

    clash = {"point": "which vehicle was damaged", "first": "DOC-4005-4", "first_quote": "registration MR-7702-B",
             "second": "DOC-4005-5", "second_quote": "registration MR-7720-B"}
    s.check_answer(claim, dict(right, disagreements=[clash]))
    cases = {
        "a document missing": (dict(right, documents=right["documents"][1:]), "document DOC-4005-1 is missing"),
        "a document twice": (dict(right, documents=right["documents"] + right["documents"][:1]), "document DOC-4005-1 is given 2 times"),
        "a document the file does not hold": (dict(right, documents=right["documents"] + [dict(right["documents"][0], document_id="DOC-4005-9")]),
                                              "DOC-4005-9 is not a document that was to be judged"),
        "the missing police report judged": (dict(right, documents=right["documents"] + [dict(right["documents"][0], document_id=None)]),
                                             "None is not a document that was to be judged"),
        "a mark outside the list": (changed(mark="received"), 'has the mark "received", which is not one of: shows it, does not show it'),
        "a quote reworded": (changed(quote="Signed by B. Tollermoor, dated 22 Nov 2026"), "document DOC-4005-1 gives a quote that is not in DOC-4005-1 word for word"),
        "a quote from another document": (changed(quote=SHOWN["DOC-4005-2"]), "a quote that is not in DOC-4005-1 word for word"),
        "shows it with no quote": (changed(quote=""), "a quote that is not between 8 and 300 characters long"),
        "the wrong registration passed": (changed("DOC-4005-4", mark="shows it", note=""),
                                          "is marked as showing the registration of the insured vehicle, and its text does not hold MR-7720-B"),
        "a fault with no note": (changed(mark="does not show it"), "the note on document DOC-4005-1 is empty"),
        "an amount in a note": (changed("DOC-4005-4", note="The estimate of 7,900.00 is for another vehicle."), "the note on document DOC-4005-4 holds an amount"),
        "a note that is too long": (changed("DOC-4005-4", note="x" * 201), "the note on document DOC-4005-4 is longer than 200 characters"),
        "a disagreement with words one document does not hold": (dict(right, disagreements=[dict(clash, second_quote="registration MR-7702-B")]),
                                                                 "disagreement 1 gives a quote that is not in DOC-4005-5 word for word"),
        "a disagreement of a document with itself": (dict(right, disagreements=[dict(clash, second="DOC-4005-4", second_quote=clash["first_quote"])]),
                                                     "disagreement 1 names one document twice"),
        "a disagreement with a document the file does not hold": (dict(right, disagreements=[dict(clash, first="DOC-4005-9")]),
                                                                  "disagreement 1 names DOC-4005-9, which is not a document of the file that can be read"),
        "a disagreement with no point": (dict(right, disagreements=[dict(clash, point="")]), "the point of disagreement 1 is empty"),
        "another claim": (dict(right, claim_id="CLM-4001"), "it names claim CLM-4001 and the claim read is CLM-4005"),
        "words in place of JSON": ("The police report is missing.", "it is not one JSON object"),
        "no list of disagreements": ({"claim_id": "CLM-4005", "documents": right["documents"]}, "it is not one JSON object"),
    }
    assert len(cases) == 19
    for name, (answer, words) in cases.items():
        with pytest.raises(SystemExit) as stop:
            s.check_answer(claim, answer)
        assert refused(stop, words).endswith("Nothing was checked or saved."), name
    assert pack_drafts(client, "CLM-4005") == []
    for form in (json.dumps(right), "```json\n%s\n```" % json.dumps(right, indent=1), {"text": json.dumps(right)}, {"result": right}):
        assert s.check_answer(json.dumps(claim), form) == s.check_answer(claim, right)


def test_pack_code_cannot_tell_a_wrong_judgement_from_a_right_one(client):
    """The limit of the form: an answer that marks the valid driving licence of CLM-4001 down is well formed, so it
    passes, and the draft then asks the customer for a document where SCENARIOS.md gives a complete pack. So does an
    answer that leaves out the two documents of CLM-4007 that disagree."""
    s = step(PACK)
    claim = read(client, "/claims/claims/CLM-4001")
    answer = pack_model(s.prepare(claim))
    answer["documents"][1].update(mark="does not show it", note="The licence was not valid on the date of the loss.")
    body = s.save_body(claim, s.check_answer(claim, answer))
    assert body["proposal"] == "ask_the_customer" and body["items"][1]["finding"] == "does_not_show_what_it_must"
    assert "Pack complete" in next(x for x in section("Checking the pack").splitlines() if x.startswith("| CLM-4001 |"))
    fire = read(client, "/claims/claims/CLM-4007")
    quiet = dict(pack_model(s.prepare(fire)), disagreements=[])
    saved = post(client, "/claims/claims/CLM-4007/pack-check", s.save_body(fire, s.check_answer(fire, quiet)))
    assert "For the adjuster" not in s.render_reply(fire, s.check_answer(fire, quiet), saved)


def test_pack_stops_before_the_model_and_writes_no_reply_on_a_save_that_does_not_agree(client):
    s = step(PACK)
    for message in ("Check the pack.", "Check CLM-4001 and CLM-4002.", "claim CLM-40021", "claim clm-4002"):
        with pytest.raises(SystemExit) as stop:
            s.find_claim_id(message)
        assert "must name one claim by its id" in str(stop.value) and str(stop.value).endswith("Nothing was checked or saved.")
    claim = read(client, "/claims/claims/CLM-4002")
    no_text = dict(claim, documents=[d for d in claim["documents"] if d["document_id"] != "DOC-4002-2"])
    stops = {
        "a claim the system does not hold": ((client.get("/claims/claims/CLM-4999", headers=H).json(), "CLM-4999"), "The claim was not read."),
        "another claim than the message names": ((claim, "CLM-4001"), "The message names CLM-4001 and the claim that was read is CLM-4002."),
        "no checklist": ((dict(claim, document_checklist=[]), ""), "gives no usable checklist of documents for claim CLM-4002"),
        "a document type twice on the checklist": ((dict(claim, document_checklist=claim["document_checklist"] * 2), ""), "gives no usable checklist"),
        "a checklist document with no text in the file": ((no_text, ""), "says DOC-4002-2 can be read, and the file holds no text for it"),
    }
    for name, (given, words) in stops.items():
        with pytest.raises(SystemExit) as stop:
            s.prepare(*given)
        assert words in str(stop.value) and str(stop.value).endswith("Nothing was checked or saved."), name

    # the missing and the unreadable document are the checklist's own: the model is never asked about them
    question = s.prepare(claim, "CLM-4002")
    assert [d["document_id"] for d in question["documents_to_judge"]] == ["DOC-4002-1", "DOC-4002-2"] and question["other_documents"] == []
    assert "DOC-4002-3" not in json.dumps(question) and "too dark" not in json.dumps(question)

    judged = s.check_answer(claim, pack_model(question))
    body = s.save_body(claim, judged)
    # the insurer refuses a list that leaves a checklist type out, and saves nothing
    assert post(client, "/claims/claims/CLM-4002/pack-check", dict(body, items=body["items"][1:]), status=422)
    assert pack_drafts(client, "CLM-4002") == []
    saved = post(client, "/claims/claims/CLM-4002/pack-check", body)
    for wrong in (dict(saved, applied=False), {"detail": "refused"},
                  {"applied": True, "draft": dict(saved["draft"], proposal="pack_complete")},
                  {"applied": True, "draft": dict(saved["draft"], items=saved["draft"]["items"][:-1])}):
        with pytest.raises(SystemExit) as stop:
            s.render_reply(claim, judged, wrong)
        assert "No reply was written." in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True])
def test_pack_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    s, claim_id = step(PACK), "CLM-4005"
    texts = {path.name: path.read_text(encoding="utf-8") for path in code_steps(PACK)}
    assert sorted(texts) == ["code-step-1-find-the-claim.py.txt", "code-step-2-check-the-read.py.txt",
                             "code-step-3-check-the-answer.py.txt", "code-step-4-write-the-reply.py.txt"]
    values = {"find_the_claim": run(pasted(texts["code-step-1-find-the-claim.py.txt"], CHECK % claim_id, {}))}
    assert values["find_the_claim"] == claim_id
    values["get_claim"] = read(client, "/claims/claims/%s" % claim_id)
    question = json.loads(run(pasted(texts["code-step-2-check-the-read.py.txt"], "", values, as_json)))
    assert question == s.prepare(values["get_claim"], claim_id)

    values["judge_the_documents"] = {"text": json.dumps(pack_model(question))}
    body = json.loads(run(pasted(texts["code-step-3-check-the-answer.py.txt"], "", values, as_json)))
    judged = s.check_answer(values["get_claim"], values["judge_the_documents"])
    assert body == s.save_body(values["get_claim"], judged)
    values["save_pack_check"] = post(client, "/claims/claims/%s/pack-check" % claim_id, body)
    reply = run(pasted(texts["code-step-4-write-the-reply.py.txt"], "", values, as_json))
    assert reply == s.render_reply(values["get_claim"], judged, values["save_pack_check"])
    assert reply.splitlines()[-1] == PACKS[claim_id][1]

    values["judge_the_documents"] = {"text": "{}"}
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts["code-step-3-check-the-answer.py.txt"], "", values, as_json))
    assert "Nothing was checked or saved." in str(stop.value)
    with pytest.raises(SystemExit):
        run(pasted(texts["code-step-1-find-the-claim.py.txt"], "Check the pack.", values))


# ---------------------------------------------------------------- first notice of loss intake

INTAKE = "first-notice-of-loss-intake"
PREPARE = "Prepare the claim file for loss report %s."

# A right reading of each loss report of the "Loss reports" section of SCENARIOS.md: a mark and the report's own words.
READINGS = {
    "LR-3001": {"claim type": ("motor, damage to the insured vehicle", "I reversed my Halden Crest (registration MR-6104-H) into a concrete bollard."),
                "date of the loss": ("given", "On 25 Nov 2026 at about 18:30"), "place": ("given", "in the car park of the Marlow Reach retail park"),
                "what happened": ("given", "I reversed my Halden Crest (registration MR-6104-H) into a concrete bollard. The rear bumper is cracked and a rear light is broken."),
                "a person injured": ("no", "nobody was hurt"), "another party involved": ("no", "no other vehicle was involved"),
                "address of the reporter": ("not given", "")},
    "LR-3002": {"claim type": ("home, escape of water", "Water has come through the ceiling of the dining room from the bathroom above"),
                "date of the loss": ("not given", ""), "place": ("given", "7 Otterburn Gardens in Tallowby"),
                "what happened": ("given", "Water has come through the ceiling of the dining room from the bathroom above and the ceiling has partly come down."),
                "a person injured": ("no", "Nobody was hurt."), "another party involved": ("no", ""),
                "address of the reporter": ("given", "7 Otterburn Gardens in Tallowby")},
    "LR-3003": {"claim type": ("motor, accident involving another party", "was hit while parked in Tanners Row, Port Ilvane"),
                "date of the loss": ("given", "on 24 Nov 2026"), "place": ("given", "in Tanners Row, Port Ilvane"),
                "what happened": ("given", "his Orrin Bay (registration PI-5570-M) was hit while parked in Tanners Row, Port Ilvane. The driver's door and the front wing are dented."),
                "a person injured": ("no", "Nobody was hurt."), "another party involved": ("yes", "He did not see who did it."),
                "address of the reporter": ("not given", "")},
    "LR-3004": {"claim type": ("motor, accident involving another party", "a van ran into the back of my Vesper Lane estate (registration MR-8842-P)"),
                "date of the loss": ("given", "On 25 Nov 2026 at about 08:10"), "place": ("given", "on the Beacon Hill roundabout in Marlow Reach"),
                "what happened": ("given", "a van ran into the back of my Vesper Lane estate (registration MR-8842-P)."),
                "a person injured": ("yes", "My wife, Corisande Whitlocke, was in the passenger seat and was taken to hospital by ambulance with back pain."),
                "another party involved": ("yes", "The van was a white Orrin Bay van, registration PI-4471-V, driven by a Mr Tobin Halewood."),
                "address of the reporter": ("not given", "")},
}


def intake_reads(client, report_id: str):
    """What the three read steps hand on: the report, the search for the number given and the search for the reporter's name."""
    report = read(client, "/claims/loss-reports/%s" % report_id)
    found = []
    for words in (report["policy_number_given"], report["reporter"]):
        answer = client.get("/policy/policies", params={"text": words}, headers=H)
        assert answer.status_code == 200, answer.text
        found.append(answer.json())
    return report, found[0], found[1]


def intake_model(question: dict) -> dict:
    """The model's part: one entry for each item it was asked for, in the order given."""
    reading = READINGS[question["loss_report_id"]]
    return {"loss_report_id": question["loss_report_id"],
            "items": [{"item": item, "mark": reading[item][0], "quote": reading[item][1]} for item in question["items"]]}


def file_drafts(client, report_id: str) -> list:
    return read(client, "/claims/loss-reports/%s/claim-file" % report_id)["items"]


def cover_on(client, policy_id: str, on: str) -> dict:
    return read(client, "/policy/policies/%s/cover?on=%s" % (policy_id, on))


def test_intake_a_complete_report_is_saved_then_registered_after_the_gate_and_the_reply_is_written(client):
    s, report_id = step(INTAKE), "LR-3001"
    assert "| LR-3001 |" in section("Loss reports (system: claims)") and "Proposal: register." in section("Loss reports (system: claims)")
    assert s.find_report_id(PREPARE % report_id) == report_id
    report, by_number, by_name = intake_reads(client, report_id)
    question = s.prepare(report, by_number, by_name, report_id)
    assert set(question) == {"loss_report_id", "reporter", "channel", "items", "text"}, "the model is given no policy and not the date the report was received"
    assert report["received"] not in json.dumps(question)
    judged = s.check_answer(report, intake_model(question))
    policy_id, on = s.policy_for_cover(report, by_number, by_name, judged), s.loss_date(judged)
    assert (policy_id, on) == ("POL-2011", "2026-11-25") and on != report["received"]
    cover = cover_on(client, policy_id, on)
    body = s.save_body(report, by_number, by_name, judged, cover)
    assert (body["policy_id"], body["claim_type"], body["loss_date"], body["people_injured"], body["another_party_involved"],
            body["cover_in_force_on_loss_date"], body["missing_items"], body["proposal"], body["drafted_by"]) == (
        "POL-2011", "motor_own_damage", "2026-11-25", "no", "no", "yes", [], "register", s.AUTHOR)
    saved = post(client, "/claims/loss-reports/%s/claim-file" % report_id, body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    # the form signs its drafts as itself, so the author the chat form's test expects is not held here
    record_checks(INTAKE, PREPARE % report_id, file_drafts(client, report_id), not_held=("drafted_by",))

    # the gate hands on the body of the registration; the Approve step stands between it and register_claim
    registration = s.register_body(report, by_number, by_name, judged, cover, saved)
    assert registration == {"draft_version": 1, "registered_by": ""}
    assert read(client, "/claims/loss-reports/%s" % report_id)["status"] == "new", "nothing is registered before the approval"
    registered = post(client, "/claims/loss-reports/%s/register" % report_id, registration)
    assert registered["applied"] is True and registered["claim_id"] == "CLM-4101"

    reply = s.render_reply(report, by_number, by_name, judged, cover, saved, registered)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines.index("") == 6 and lines[-1] == "Proposal: register the claim"
    assert lines[5] == ("Saved: the draft claim file was saved as version 1. The registration was approved, and the claims system says "
                        "LR-3001 is registered as CLM-4101.")
    table = [x for x in lines if x.startswith("| ") and not x.startswith("| # ")]
    assert [x.split(" | ")[:2] for x in table] == [["| %d" % n, item] for n, item in enumerate(
        ["Policy", "Claim type", "Date of the loss", "Place", "What happened", "A person injured", "Another party involved", "Cover on the date of the loss"], start=1)]
    assert all(x.count("|") == 7 and "| found |" in x for x in table) and cover["reason"] in table[7]
    assert "_" not in reply and not re.search(r"\d{4}-\d{2}-\d{2}", reply)
    # the chat form's reply is written while the registration waits, so it says "waiting" and gives no claim id. This form
    # writes its reply after the approval, so those two checks of the test are not held here.
    wording_checks(INTAKE, PREPARE % report_id, reply, not_held=("waiting for the claims handler's approval", "CLM-41", "registered as CLM-"))
    # no reply without the claims system's word that the claim is registered
    for wrong in ({"detail": "refused", "applied": False}, dict(registered, applied=False), dict(registered, loss_report_id="LR-3003"), {}):
        with pytest.raises(SystemExit) as stop:
            s.render_reply(report, by_number, by_name, judged, cover, saved, wrong)
        assert str(stop.value) == ("The claims system did not say that LR-3001 was registered. No reply was written. "
                                   "The claim file is saved as a draft, version 1.")


@pytest.mark.parametrize("report_id, policy_id, in_force, proposal, stop_says", [
    ("LR-3003", "POL-2013", "no", "refer_to_a_handler", "refer to a handler: the policy was not in force on the date of the loss"),
    ("LR-3004", "POL-2014", "yes", "refer_to_a_handler", "refer to a handler: a person was injured"),
])
def test_intake_a_report_for_a_handler_is_saved_and_stops_at_the_gate_before_the_approval(client, report_id, policy_id, in_force, proposal, stop_says):
    s = step(INTAKE)
    report, by_number, by_name = intake_reads(client, report_id)
    judged = s.check_answer(report, intake_model(s.prepare(report, by_number, by_name, report_id)))
    assert s.policy_for_cover(report, by_number, by_name, judged) == policy_id
    cover = cover_on(client, policy_id, s.loss_date(judged))
    made = s.claim_file(report, by_number, by_name, judged, cover)
    body = made["body"]
    assert (body["policy_id"], body["cover_in_force_on_loss_date"], body["proposal"]) == (policy_id, in_force, proposal)
    assert cover["reason"] in body["notes"] and made["last_line"] == "Proposal: " + stop_says
    marks = [r["mark"] for r in made["rows"]]
    if report_id == "LR-3003":
        assert marks[7] == "not in force" and "cancelled on 17 Oct 2026" in made["rows"][7]["note"] and "38 days" in made["rows"][7]["note"]
        assert body["claim_type"] == "motor_third_party" and body["another_party_involved"] == "yes"
    else:
        assert marks[5] == "needs a person" and "Corisande Whitlocke" in made["rows"][5]["note"] and "Tobin Halewood" in made["rows"][6]["note"]
        assert body["people_injured"] == "yes" and "Ansel Whitlocke" in section("Loss reports (system: claims)")
    saved = post(client, "/claims/loss-reports/%s/claim-file" % report_id, body)
    record_checks(INTAKE, PREPARE % report_id, file_drafts(client, report_id), not_held=("drafted_by",))
    with pytest.raises(SystemExit) as stop:
        s.register_body(report, by_number, by_name, judged, cover, saved)
    assert str(stop.value) == ("Loss report %s was not sent for registration: %s. The claim file was saved as a draft, version 1. "
                               "Nothing was registered." % (report_id, stop_says))
    for refusal in ("refused", "declined", "rejected", "will not be paid"):
        assert refusal not in str(stop.value) and refusal not in json.dumps(body)
    assert read(client, "/claims/loss-reports/%s" % report_id)["status"] == "new" and len(file_drafts(client, report_id)) == 1
    # the insurer itself refuses to register such a draft
    post(client, "/claims/loss-reports/%s/register" % report_id, {"draft_version": 1}, status=409)
    # a save that was not applied, or that holds another file, stops the gate too
    for wrong in (dict(saved, applied=False), {"applied": True, "draft": dict(saved["draft"], proposal="register")}):
        with pytest.raises(SystemExit) as stop:
            s.register_body(report, by_number, by_name, judged, cover, wrong)
        assert "Nothing was registered." in str(stop.value)


def test_intake_a_wrong_answer_is_refused_before_cover_is_asked_or_anything_is_saved(client):
    s = step(INTAKE)
    report, by_number, by_name = intake_reads(client, "LR-3001")
    right = intake_model(s.prepare(report, by_number, by_name))
    s.check_answer(report, right)

    def changed(item, **fields):
        answer = json.loads(json.dumps(right))
        for row in answer["items"]:
            if row["item"] == item:
                row.update(fields)
        return answer

    cases = {
        "an item missing": (dict(right, items=right["items"][1:]), 'the item "claim type" is missing'),
        "an item twice": (dict(right, items=right["items"] + right["items"][:1]), 'the item "claim type" is given 2 times'),
        "an item that is not one": (dict(right, items=right["items"] + [{"item": "estimate", "mark": "given", "quote": "The rear bumper is cracked"}]),
                                    '"estimate" is not an item of the claim file'),
        "a claim type outside the list": (changed("claim type", mark="motor"), 'the item "claim type" has the mark "motor", which is not one of: motor, damage'),
        "a mark outside the list": (changed("a person injured", mark="maybe"), 'has the mark "maybe", which is not one of: yes; no; not stated'),
        "a quote reworded": (changed("place", quote="in the retail park car park at Marlow Reach"), 'the item "place" gives a quote that is not in the report word for word'),
        "given with no quote": (changed("what happened", quote=""), 'the item "what happened" gives a quote that is not between 8 and 300 characters long'),
        "a quote with the mark not given": (changed("place", mark="not given"), 'the item "place" has the mark "not given" and still gives a quote'),
        "nobody injured with no words for it": (changed("a person injured", quote=""), 'the item "a person injured" gives a quote that is not between'),
        "the date the report was received given as the date of the loss": (changed("date of the loss", quote="On 26 Nov 2026 at about 18:30"),
                                                                           'the item "date of the loss" gives a quote that is not in the report word for word'),
        "a quote for the date that holds no date": (changed("date of the loss", quote="at about 18:30, in the car park"),
                                                    "the quote for the date of the loss must hold one date, written like 25 Nov 2026"),
        "a claim type that does not go with another party": (changed("another party involved", mark="yes"),
                                                             'the claim type "motor, damage to the insured vehicle" does not go with the mark "yes"'),
        "another report": (dict(right, loss_report_id="LR-3002"), "it names loss report LR-3002 and the report read is LR-3001"),
        "words in place of JSON": ("The report is complete, register it.", "it is not one JSON object with a list named items"),
    }
    assert len(cases) == 14
    for name, (answer, words) in cases.items():
        with pytest.raises(SystemExit) as stop:
            s.check_answer(report, answer)
        assert refused(stop, words).endswith("Nothing was saved or registered."), name
    # a date of the loss after the date the report was received is refused, and so are two dates in one quote
    with pytest.raises(SystemExit) as stop:
        s.check_answer(dict(report, received="2026-11-24"), right)
    refused(stop, "the date of the loss it quotes, 25 Nov 2026, is after the date the report was received")
    twice = dict(report, text=report["text"].replace("On 25 Nov 2026 at", "On 25 Nov 2026 or 24 Nov 2026 at"))
    with pytest.raises(SystemExit) as stop:
        s.check_answer(twice, changed("date of the loss", quote="On 25 Nov 2026 or 24 Nov 2026 at"))
    refused(stop, "must hold one date")
    assert file_drafts(client, "LR-3001") == []
    for form in (json.dumps(right), "```json\n%s\n```" % json.dumps(right, indent=1), {"text": json.dumps(right)}, {"result": right}):
        assert s.check_answer(json.dumps(report), form) == s.check_answer(report, right)


def test_intake_code_cannot_tell_a_wrong_reading_from_a_right_one(client):
    """The limit of the form: an answer that misses the injured passenger of LR-3004 and quotes other words of the report
    is well formed, so it passes, and the file then proposes to register where SCENARIOS.md says refer to a handler,
    because a person was injured. The handler at the Approve step is then the only guard left."""
    s = step(INTAKE)
    report, by_number, by_name = intake_reads(client, "LR-3004")
    answer = intake_model(s.prepare(report, by_number, by_name))
    next(row for row in answer["items"] if row["item"] == "a person injured").update(mark="no", quote="The rear of my car is badly damaged.")
    judged = s.check_answer(report, answer)
    cover = cover_on(client, s.policy_for_cover(report, by_number, by_name, judged), s.loss_date(judged))
    body = s.save_body(report, by_number, by_name, judged, cover)
    assert body["proposal"] == "register" and body["people_injured"] == "no"
    assert "Proposal: refer to a handler, because a person was injured." in section("Loss reports (system: claims)")


def test_intake_stops_before_the_model_and_before_the_cover_check(client):
    s = step(INTAKE)
    for message in ("Prepare the claim file.", "Prepare LR-3001 and LR-3002.", "report LR-30011", "report lr-3001"):
        with pytest.raises(SystemExit) as stop:
            s.find_report_id(message)
        assert "must name one loss report by its id" in str(stop.value) and str(stop.value).endswith("Nothing was saved or registered.")
    # the insurer's own event names the report in its message, in the form the first step takes
    arrived = client.post("/admin/simulate/loss-report", headers=H).json()
    assert arrived["event_type"] == "loss-report" and s.find_report_id(arrived["message"]) == arrived["item_id"] == "LR-3101"

    report, by_number, by_name = intake_reads(client, "LR-3001")
    nobody = client.get("/policy/policies", params={"text": "Nobody Known"}, headers=H).json()
    all_rows = client.get("/policy/policies", headers=H).json()
    twins = dict(by_name, items=by_name["items"] + [dict(by_name["items"][0], policy_id="POL-2099")])
    stops = {
        "a report the system does not hold": ((client.get("/claims/loss-reports/LR-3999", headers=H).json(), by_number, by_name, "LR-3999"),
                                              "The loss report was not read."),
        "another report than the message names": ((report, by_number, by_name, "LR-3002"), "The message names LR-3002 and the loss report that was read is LR-3001."),
        "a report that is already registered": ((dict(report, status="registered", claim_id="CLM-4101"), by_number, by_name, ""),
                                                "Loss report LR-3001 is not new: the claims system gives its status as registered and its claim as CLM-4101"),
        "a search that was not read": ((report, {"detail": "refused"}, by_name, ""), "A search of the policy system was not read"),
        "a number that is another person's policy": ((dict(report, policy_number_given="POL-2001"), all_rows, by_name, ""),
                                                     "is for a handler: the holder of POL-2001 is Corwin Ashgrove and the reporter is Isaura Venn."),
        "no policy fits": ((dict(report, policy_number_given="POL-2021", reporter="Nobody Known"), nobody, nobody, ""),
                           "the insurer holds no policy with the number POL-2021, and no policy has the reporter, Nobody Known, as its holder."),
        "more than one policy fits": ((dict(report, policy_number_given=None), all_rows, twins, ""),
                                      "the reporter gave no policy number, and 2 policies have the reporter, Isaura Venn, as their holder (POL-2011, POL-2099)."),
    }
    for name, (given, words) in stops.items():
        with pytest.raises(SystemExit) as stop:
            s.prepare(*given)
        assert words in str(stop.value) and str(stop.value).endswith("Nothing was saved or registered."), name

    # LR-3002: the number given does not exist, the policy is found by the reporter's name, and the report gives no date of
    # the loss. The run stops before the cover check: the policy system is asked nothing about cover, and nothing is saved.
    report, by_number, by_name = intake_reads(client, "LR-3002")
    assert [r["policy_id"] for r in by_number["items"]] == [] and "POL-2012" in [r["policy_id"] for r in by_name["items"]]
    judged = s.check_answer(report, intake_model(s.prepare(report, by_number, by_name, "LR-3002")))
    settled = s.settle_policy(report, by_number, by_name, judged)
    assert settled["policy"]["policy_id"] == "POL-2012" and settled["mark"] == "differs"
    assert settled["note"] == ("The insurer holds no policy with the number POL-2021. POL-2012 was found by the reporter's name: its holder is "
                               "Elric Stannaway, and its address, 7 Otterburn Gardens, Tallowby, Meridia, is the address the report gives.")
    with pytest.raises(SystemExit) as stop:
        s.policy_for_cover(report, by_number, by_name, judged)
    assert str(stop.value) == ("Loss report LR-3002 gives no date of the loss, so cover on that date was not checked and no claim file was saved: "
                               "ask the reporter for the date of the loss (the policy found is POL-2012, the number given was POL-2021). "
                               "Nothing was saved or registered.")
    with pytest.raises(SystemExit):
        s.loss_date(judged)
    assert file_drafts(client, "LR-3002") == []
    # a policy found by name whose address is not the one the report gives is not picked
    moved = dict(report, text=report["text"].replace("7 Otterburn Gardens", "70 Otterburn Gardens"))
    answer = intake_model(s.prepare(moved, by_number, by_name))
    for row in answer["items"]:
        row["quote"] = row["quote"].replace("7 Otterburn Gardens", "70 Otterburn Gardens")
    with pytest.raises(SystemExit) as stop:
        s.policy_for_cover(moved, by_number, by_name, s.check_answer(moved, answer))
    assert ('is for a handler: the policy found by the reporter\'s name, POL-2012, holds the address 7 Otterburn Gardens, Tallowby, Meridia '
            'and the report gives "70 Otterburn Gardens in Tallowby". Cover was not checked.') in str(stop.value)
    # an answer on cover that is for another policy or another date is not used
    report, by_number, by_name = intake_reads(client, "LR-3003")
    judged = s.check_answer(report, intake_model(s.prepare(report, by_number, by_name)))
    for wrong in (cover_on(client, "POL-2011", "2026-11-24"), cover_on(client, "POL-2013", "2026-10-01"), {"detail": "refused"}):
        with pytest.raises(SystemExit) as stop:
            s.save_body(report, by_number, by_name, judged, wrong)
        assert "The policy system gave no answer on whether POL-2013 was in force on 24 Nov 2026" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True])
def test_intake_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    s, report_id = step(INTAKE), "LR-3001"
    texts = {path.name[len("code-step-"):-len(".py.txt")]: path.read_text(encoding="utf-8") for path in code_steps(INTAKE)}
    assert sorted(texts) == ["1-find-the-report", "2-check-the-reads", "3-pick-the-policy", "4-take-the-date", "5-build-the-claim-file",
                             "6-gate-the-registration", "7-write-the-reply"]
    values = {"find_the_report": run(pasted(texts["1-find-the-report"], PREPARE % report_id, {}))}
    assert values["find_the_report"] == report_id
    values["get_loss_report"], values["search_by_number"], values["search_by_name"] = report, by_number, by_name = intake_reads(client, report_id)
    question = json.loads(run(pasted(texts["2-check-the-reads"], "", values, as_json)))
    assert question == s.prepare(report, by_number, by_name, report_id)

    values["read_the_report"] = {"text": json.dumps(intake_model(question))}
    judged = s.check_answer(report, values["read_the_report"])
    policy_id, on = run(pasted(texts["3-pick-the-policy"], "", values, as_json)), run(pasted(texts["4-take-the-date"], "", values, as_json))
    assert (policy_id, on) == ("POL-2011", "2026-11-25")
    values["check_policy_cover_on_date"] = cover = cover_on(client, policy_id, on)
    body = json.loads(run(pasted(texts["5-build-the-claim-file"], "", values, as_json)))
    assert body == s.save_body(report, by_number, by_name, judged, cover)
    values["save_claim_file_draft"] = saved = post(client, "/claims/loss-reports/%s/claim-file" % report_id, body)
    registration = json.loads(run(pasted(texts["6-gate-the-registration"], "", values, as_json)))
    assert registration == {"draft_version": 1, "registered_by": ""}
    values["register_claim"] = registered = post(client, "/claims/loss-reports/%s/register" % report_id, registration)
    reply = run(pasted(texts["7-write-the-reply"], "", values, as_json))
    assert reply == s.render_reply(report, by_number, by_name, judged, cover, saved, registered)
    assert reply.splitlines()[-1] == "Proposal: register the claim" and "registered as CLM-4101" in reply

    # a wrong answer stops the third step, and a report that is not for registration stops the sixth
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts["3-pick-the-policy"], "", dict(values, read_the_report={"text": "{}"}), as_json))
    assert "Nothing was saved or registered." in str(stop.value)
    other = dict(zip(("get_loss_report", "search_by_number", "search_by_name"), intake_reads(client, "LR-3003")))
    other["read_the_report"] = {"text": json.dumps(intake_model({"loss_report_id": "LR-3003", "items": question["items"]}))}
    other["check_policy_cover_on_date"] = cover_on(client, run(pasted(texts["3-pick-the-policy"], "", other, as_json)), run(pasted(texts["4-take-the-date"], "", other, as_json)))
    other["save_claim_file_draft"] = post(client, "/claims/loss-reports/LR-3003/claim-file", json.loads(run(pasted(texts["5-build-the-claim-file"], "", other, as_json))))
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts["6-gate-the-registration"], "", other, as_json))
    assert "was not sent for registration: refer to a handler: the policy was not in force on the date of the loss." in str(stop.value)

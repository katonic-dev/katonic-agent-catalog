"""The workflow forms of two claims intake agents: Claims Processing and Claim Pack Completeness. First Notice of Loss
Intake has its own file. The helpers and the tests for every form are in test_workflow_steps.py.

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

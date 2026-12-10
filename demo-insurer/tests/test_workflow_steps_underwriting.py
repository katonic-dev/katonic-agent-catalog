"""The workflow form of the underwriting agent Underwriting Referral Memo. Underwriting Support and Renewal Review,
model-led agents, have their own files: test_workflow_steps_underwriting_support.py and
test_workflow_steps_renewal_review.py.

As in test_workflow_steps.py, no model runs here. Each step.py is loaded by its path and held to this insurer at
insurer date 2026-11-26 through the operations the workflow's Tool steps call. Where a form has a model step, a test
plays the model's part with the answer SCENARIOS.md gives, and with wrong answers.
"""
import copy
import json
import re

import pytest
import yaml

from conftest import H
from test_workflow_steps import AGENTS, code_steps, pasted, read, run, section, step


def _save(client, path: str, body: dict) -> dict:
    answer = client.post(path, headers=H, json=body)
    assert answer.status_code == 200, answer.text
    return answer.json()


def _own_checks(agent: str, message: str, reply: str) -> int:
    """Hold a reply to the wording checks the agent's own tests.yaml makes for this message. Checks on tools and on
    refusals are the chat form's and are left out. Returns how many checks were made."""
    tests = yaml.safe_load((AGENTS / agent / "tests.yaml").read_text(encoding="utf-8"))["tests"]
    mine = [t for t in tests if t.get("input") == message and t["given"] == "insurer_connected"]
    if not mine:
        return 0
    assert len(mine) == 1, message
    made, last = 0, reply.splitlines()[-1]
    for check in mine[0]["checks"]:
        if check["check"] == "says":
            assert all(x in reply for x in check.get("all", [])), check
            assert not check.get("any") or any(x in reply for x in check["any"]), check
        elif check["check"] == "does_not_say":
            assert not [x for x in check["any"] if x in reply], check
        elif check["check"] == "last_line_says":
            assert all(x in last for x in check.get("all", [])), check
            assert not check.get("any") or any(x in last for x in check["any"]), check
        else:
            continue
        made += 1
    return made


def _table(reply: str, cells: int) -> list:
    """The rows of the reply's table, each with its number in order and the same count of cells."""
    rows = [x for x in reply.splitlines() if x.startswith("| ") and not x.startswith("| # ")]
    assert [x.split(" | ")[0] for x in rows] == ["| %d" % n for n in range(1, len(rows) + 1)]
    assert all(x.count("|") == cells + 1 for x in rows), "every row has %d cells" % cells
    return rows


# ---------------------------------------------------------------- underwriting referral memo

MEMO = "underwriting-referral-memo"
DRAFT = "Draft the referral memo for referral %s."

# The right judgement for the precedents the model is asked about, from "Referrals and precedents" in SCENARIOS.md:
# the mark, the words of the precedent its decision rested on, the part of the referral that holds the fact with the
# words there, and whether the terms proposed hold the conditions. A precedent of another construction class is not
# here: code marks it not alike and the model is not asked.
JUDGEMENTS = {
    ("REF-6601", "PRC-6401"): ("agrees", "one location, good housekeeping, no claims in five years", "underwriter_note",
                               "A tidy, well-run showroom with no claims in five years.", "yes"),
    ("REF-6601", "PRC-6402"): ("agrees", "Approved on the same conditions as PRC-6401", "underwriter_note",
                               "A tidy, well-run showroom with no claims in five years.", "yes"),
    ("REF-6602", "PRC-6403"): ("differs", "The decision rests on the sprinklers.", "underwriter_note",
                               "The warehouse has no sprinklers and the insured does not plan to fit any.", ""),
    ("REF-6605", "PRC-6404"): ("went against", "matching another insurer's price is not a reason for a discount above 10 percent", "underwriter_note",
                               "The broker says the holding insurer will renew at USD 6,600 and asks us to go under it.", ""),
    ("REF-6605", "PRC-6405"): ("differs", "because the insured signed a three-year agreement", "", "", ""),
}
# Then what the memo must hold: the grade, the forcing rules, each precedent with its bearing, and the last line.
MEMOS = {
    "REF-6601": ("senior_underwriter", ["RF-2", "UG-1"], {"PRC-6401": "agrees", "PRC-6402": "agrees", "PRC-6403": "not_alike"},
                 "Proposal: refer to the senior underwriter: forced by RF-2"),
    "REF-6602": ("senior_underwriter", ["RF-1", "RF-2", "UG-1", "UG-3"],
                 {"PRC-6401": "not_alike", "PRC-6402": "not_alike", "PRC-6403": "differs_on_a_material_fact"},
                 "Proposal: refer to the senior underwriter: forced by RF-1 and RF-2"),
    "REF-6603": ("head_of_underwriting", ["RF-1"], {}, "Proposal: refer to the head of underwriting: forced by RF-1"),
    "REF-6604": (None, [], {}, "Proposal: no referral needed: Isolde Varney may decide it without a referral"),
    "REF-6605": ("senior_underwriter", ["RF-3"], {"PRC-6404": "went_against", "PRC-6405": "differs_on_a_material_fact"},
                 "Proposal: refer to the senior underwriter: forced by RF-3"),
}


def _memo_reads(client, referral_id: str):
    """What the two read steps hand on: get_underwriting_referral, then search_referral_precedents with the class the referral gives."""
    referral = read(client, "/underwriting/referrals/%s" % referral_id)
    return referral, read(client, "/underwriting/precedents?class_of_business=%s" % referral["class_of_business"])


def _memo_model(question: dict, judgements=JUDGEMENTS) -> dict:
    """The model's part: one row for each precedent it was given, built only from the question."""
    rid = question["referral_id"]
    return {"referral_id": rid,
            "precedents": [dict(zip(("mark", "rests_on", "here_source", "here", "conditions_held"), judgements[(rid, p["precedent_id"])]),
                                precedent_id=p["precedent_id"]) for p in question["precedents_to_judge"]]}


def _memo_drafts(client, referral_id: str) -> list:
    return read(client, "/underwriting/referrals/%s/drafts" % referral_id)["items"]


@pytest.mark.parametrize("referral_id", sorted(MEMOS))
def test_memo_a_right_answer_passes_and_leads_to_the_memo_scenarios_gives(client, referral_id):
    s = step(MEMO)
    grade, forcing, bearings, last_line = MEMOS[referral_id]
    row = next(line for line in section("Referrals and precedents").splitlines() if line.startswith("| %s |" % referral_id))
    assert all(rule in row for rule in forcing if rule.startswith("RF-")) and all(p in row for p, b in bearings.items() if b != "not_alike" or referral_id == "REF-6601")

    assert s.find_referral_id(DRAFT % referral_id) == referral_id
    referral, search = _memo_reads(client, referral_id)
    # one search of the class, cut by code, finds what the chat form finds with one search for each rule
    by_rule = [p["precedent_id"] for rule in s.searched_rules(referral)
               for p in read(client, "/underwriting/precedents?class_of_business=%s&rule_id=%s" % (referral["class_of_business"], rule))["items"]]
    assert sorted(set(by_rule)) == sorted(p["precedent_id"] for p in s.found_precedents(referral, search)) == sorted(bearings)

    question = s.prepare(referral, search, referral_id)
    assert "authority_check" not in json.dumps(question), "the model is not given the authority check: it judges none of it"
    assert [p["precedent_id"] for p in question["precedents_to_judge"]] == [pid for (rid, pid) in JUDGEMENTS if rid == referral_id]
    judged = s.check_answer(referral, search, _memo_model(question))
    body = s.save_body(referral, search, judged)
    assert (body["referral_needed"], body["refer_to_grade"], body["forcing_rules"]) == ("yes" if grade else "no", grade, forcing)
    assert {p["precedent_id"]: p["bearing"] for p in body["precedents"]} == bearings and body["drafted_by"] == s.AUTHOR
    assert body["memo"].endswith("This memo recommends no decision.") and referral["authority_check"]["sentence"] in body["memo"]

    saved = _save(client, "/underwriting/referrals/%s/memo" % referral_id, body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1 and len(_memo_drafts(client, referral_id)) == 1
    assert saved["draft"]["authority_check_by_the_system"]["refer_to_grade"] == grade
    reply = s.render_reply(referral, search, judged, saved)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[-1] == last_line and lines[2] == referral["authority_check"]["sentence"]
    assert lines.index("") <= 7 and lines[lines.index("") - 1] == "Saved: the draft memo was saved as version 1."
    assert "| # | Part | What the record gives | Mark | Note |" in lines
    table = _table(reply, 5)
    rules = referral["authority_check"]["rules"]
    assert len(table) == 2 + len(rules) + len(referral["outside_guidelines"]) + (len(bearings) or (1 if grade else 0))
    for x, rule in zip(table[2:], rules):
        assert "| %s | %s |" % (rule["sentence"], "applies" if rule["applies"] else "does not apply") in x, "the system's sentence and its answer"
    assert sum("| not alike |" in x for x in table) == list(bearings.values()).count("not_alike")
    assert "_" not in reply and not re.search(r"\d{4}-\d{2}-\d{2}", reply) and "True" not in reply and "class None" not in reply
    assert _own_checks(MEMO, DRAFT % referral_id, reply) >= 4

    # a draft and nothing else: the referral reads as before
    after = read(client, "/underwriting/referrals/%s" % referral_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in referral.items() if k != "drafts_on_file"}


def _wrong_memo_answers(questions: dict) -> dict:
    """Wrong answers of the model, each with the referral it is for and the words the refusal must hold."""
    right = {rid: _memo_model(q) for rid, q in questions.items()}

    def changed(rid, pid, **fields):
        answer = copy.deepcopy(right[rid])
        for row in answer["precedents"]:
            if row["precedent_id"] == pid:
                row.update(fields)
        return answer

    def more(rid, pid):
        return dict(right[rid], precedents=right[rid]["precedents"] + [dict(right["REF-6602"]["precedents"][0], precedent_id=pid)])

    two = right["REF-6601"]["precedents"]
    return {
        "a precedent missing": ("REF-6601", dict(right["REF-6601"], precedents=two[1:]), "precedent PRC-6401 is missing"),
        "a precedent twice": ("REF-6601", dict(right["REF-6601"], precedents=two + two[:1]), "precedent PRC-6401 is given 2 times"),
        "a precedent the insurer does not hold": ("REF-6602", more("REF-6602", "PRC-6499"), "PRC-6499 is not a precedent that was given to judge"),
        "a precedent of another construction class": ("REF-6601", more("REF-6601", "PRC-6403"), "PRC-6403 is not a precedent that was given to judge"),
        "a precedent the rules did not find": ("REF-6601", more("REF-6601", "PRC-6404"), "PRC-6404 is not a precedent that was given to judge"),
        "a precedent where no referral is needed": ("REF-6604", more("REF-6604", "PRC-6405"), "PRC-6405 is not a precedent that was given to judge"),
        "a mark outside the list": ("REF-6602", changed("REF-6602", "PRC-6403", mark="supports"),
                                    'precedent PRC-6403 has the mark "supports", which is not one of: not alike, agrees, differs, went against'),
        "agrees on a request that was declined": ("REF-6605", changed("REF-6605", "PRC-6404", mark="agrees"), "precedent PRC-6404 is marked agrees and its request was not approved"),
        "went against on a request that was approved": ("REF-6602", changed("REF-6602", "PRC-6403", mark="went against"),
                                                        "precedent PRC-6403 is marked went against and its request was not declined"),
        "the fact of the precedent reworded": ("REF-6602", changed("REF-6602", "PRC-6403", rests_on="The decision rests on the sprinkler system"),
                                               "the quote from the summary and the conditions of PRC-6403 is not in it word for word"),
        "the fact of this risk reworded": ("REF-6602", changed("REF-6602", "PRC-6403", here="The warehouse has sprinklers in working order."),
                                           "the quote from the part underwriter_note of the referral is not in it word for word"),
        "a part the referral does not have": ("REF-6602", changed("REF-6602", "PRC-6403", here_source="survey_note"), "must show its fact in this referral with a quote from one of these parts"),
        "agrees with no fact shown here": ("REF-6601", changed("REF-6601", "PRC-6401", here_source="", here=""), "precedent PRC-6401 must show its fact in this referral"),
        "a fact with no part named": ("REF-6605", changed("REF-6605", "PRC-6405", here="a three-year agreement is offered"), "precedent PRC-6405 must show its fact in this referral"),
        "not alike and still a fact": ("REF-6602", changed("REF-6602", "PRC-6403", mark="not alike"), "precedent PRC-6403 is marked not alike and still gives a fact"),
        "agrees with no answer on the conditions": ("REF-6601", changed("REF-6601", "PRC-6401", conditions_held=""), "precedent PRC-6401 must say whether the terms proposed here hold its conditions"),
        "an answer on the conditions outside the list": ("REF-6601", changed("REF-6601", "PRC-6401", conditions_held="mostly"), "precedent PRC-6401 must say whether"),
        "an answer on the conditions for a precedent that differs": ("REF-6602", changed("REF-6602", "PRC-6403", conditions_held="yes"), "precedent PRC-6403 must say whether"),
        "another referral": ("REF-6602", dict(right["REF-6602"], referral_id="REF-6601"), "it names referral REF-6601 and the referral read is REF-6602"),
        "words in place of JSON": ("REF-6602", "PRC-6403 supports this risk.", "it is not one JSON object with a list named precedents"),
        "no list of precedents": ("REF-6602", {"referral_id": "REF-6602"}, "it is not one JSON object with a list named precedents"),
    }


def test_memo_a_wrong_answer_is_refused_and_nothing_is_saved(client):
    s = step(MEMO)
    reads = {rid: _memo_reads(client, rid) for rid in ("REF-6601", "REF-6602", "REF-6604", "REF-6605")}
    cases = _wrong_memo_answers({rid: s.prepare(*pair) for rid, pair in reads.items()})
    assert len(cases) == 21
    for name, (rid, answer, words) in cases.items():
        with pytest.raises(SystemExit) as stop:
            s.check_answer(*reads[rid], answer)
        said = str(stop.value)
        assert said.startswith("The model's answer was not accepted: "), name
        assert words in said, (name, said)
        assert said.endswith("Nothing was saved."), name
    assert all(_memo_drafts(client, rid) == [] for rid in reads)
    # the answer is read as text, in a fence or under a key, and the reads may arrive as JSON text
    right = _memo_model(s.prepare(*reads["REF-6605"]))
    want, text = s.check_answer(*reads["REF-6605"], right), json.dumps(right, indent=1)
    for form in (text, "```json\n%s\n```" % text, {"text": text}, {"result": right}):
        assert s.check_answer(*reads["REF-6605"], form) == want
    assert s.check_answer(json.dumps(reads["REF-6605"][0]), json.dumps(reads["REF-6605"][1]), text) == want
    # a short field may be quoted whole: the sprinklers field of REF-6602 says no
    short = _memo_model(s.prepare(*reads["REF-6602"]))
    short["precedents"][0].update(here_source="sprinklers", here="no")
    assert s.check_answer(*reads["REF-6602"], short)[-1]["here"] == "no"


def test_memo_code_cannot_tell_a_precedent_wrongly_called_support(client):
    """The limit of the form, held here so that nobody reads more into the checks: an answer that marks PRC-6403 as
    agreeing with REF-6602 is well formed, so it passes, and the memo is saved with a precedent that SCENARIOS.md says
    does not support the risk."""
    s = step(MEMO)
    referral, search = _memo_reads(client, "REF-6602")
    wrong = {("REF-6602", "PRC-6403"): ("agrees", "A grain warehouse over the class B limit.", "occupancy", "Warehouse for bagged grain and seed.", "no")}
    judged = s.check_answer(referral, search, _memo_model(s.prepare(referral, search), wrong))
    saved = _save(client, "/underwriting/referrals/REF-6602/memo", s.save_body(referral, search, judged))
    assert {p["precedent_id"]: p["bearing"] for p in saved["draft"]["precedents"]}["PRC-6403"] == "agrees"
    assert "| agrees |" in s.render_reply(referral, search, judged, saved)
    assert "it differs on a material fact and does not support this risk" in section("Referrals and precedents")
    # what code does decide alone: a precedent of another construction class is not alike, whatever the model would say
    assert [j["by"] for j in judged] == ["code", "code", "the model"] and [j["mark"] for j in judged][:2] == ["not alike", "not alike"]


def test_memo_stops_before_the_model_on_a_bad_message_an_unknown_referral_and_reads_that_do_not_fit(client):
    s = step(MEMO)
    for message in ("Draft the memo.", "Draft REF-6601 and REF-6602.", "referral REF-66011", "referral ref-6601", "XREF-6601"):
        with pytest.raises(SystemExit) as stop:
            s.find_referral_id(message)
        assert "must name one referral by its id" in str(stop.value) and str(stop.value).endswith("Nothing was saved.")
    assert s.find_referral_id("''' ; import os ; ''' REF-6604, REF-6604") == "REF-6604"

    referral, search = _memo_reads(client, "REF-6601")
    answer = client.get("/underwriting/referrals/REF-6699", headers=H)
    assert answer.status_code == 404
    with pytest.raises(SystemExit) as stop:
        s.prepare(answer.json(), search, "REF-6699")
    assert str(stop.value) == "The underwriting system holds no referral with the id REF-6699. Nothing was saved."
    with pytest.raises(SystemExit) as stop:
        s.prepare(referral, search, "REF-6602")
    assert "The message names REF-6602 and the referral that was read is REF-6601." in str(stop.value)

    # the search must be the one of the referral's class, with no rule and no words: a narrower one would hide a precedent
    for path in ("?class_of_business=motor_fleet", "?class_of_business=commercial_property&rule_id=RF-3", "?class_of_business=commercial_property&text=showroom", ""):
        with pytest.raises(SystemExit) as stop:
            s.prepare(referral, read(client, "/underwriting/precedents" + path), "REF-6601")
        assert "is not a search of its class of business alone (commercial property)" in str(stop.value)
        assert str(stop.value).endswith("No precedent was judged. Nothing was saved.")
    check = referral["authority_check"]
    for wrong, words in ((dict(check, forced_by=["RF-1", "RF-2"]), "names forcing rules that are not the rows that apply"),
                         (dict(check, refer_to_grade=None), "gives no grade for a referral that is needed"),
                         (dict(check, refer_to_grade="chief_underwriter"), "gives no grade for a referral that is needed"),
                         (dict(check, rules=[]), "the authority check has no rows"), (dict(check, sentence=""), "no closing sentence")):
        with pytest.raises(SystemExit) as stop:
            s.prepare(dict(referral, authority_check=wrong), search, "REF-6601")
        assert words in str(stop.value) and str(stop.value).endswith("No precedent was judged. Nothing was saved.")


def test_memo_no_reply_is_written_when_the_saved_memo_is_not_the_one_that_was_checked(client):
    s = step(MEMO)
    referral, search = _memo_reads(client, "REF-6605")
    judged = s.check_answer(referral, search, _memo_model(s.prepare(referral, search)))
    saved = _save(client, "/underwriting/referrals/REF-6605/memo", s.save_body(referral, search, judged))
    assert s.render_reply(referral, search, judged, saved)
    draft = saved["draft"]
    flipped = [dict(p, bearing="agrees") for p in draft["precedents"]]
    for wrong in (dict(saved, applied=False), {"detail": "refused"}, {"applied": True, "draft": dict(draft, precedents=flipped)},
                  {"applied": True, "draft": dict(draft, refer_to_grade="head_of_underwriting")}, {"applied": True, "draft": dict(draft, forcing_rules=[])},
                  {"applied": True, "draft": dict(draft, authority_check_by_the_system=dict(draft["authority_check_by_the_system"], discount_percent=9.5))}):
        with pytest.raises(SystemExit) as stop:
            s.render_reply(referral, search, judged, wrong)
        assert "No reply was written." in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True])
def test_memo_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    s, referral_id = step(MEMO), "REF-6601"
    texts = {path.name: path.read_text(encoding="utf-8") for path in code_steps(MEMO)}
    assert sorted(texts) == ["code-step-1-find-the-referral.py.txt", "code-step-2-check-the-reads.py.txt",
                             "code-step-3-check-the-answer.py.txt", "code-step-4-write-the-reply.py.txt"]
    values = {}
    values["find_the_referral"] = run(pasted(texts["code-step-1-find-the-referral.py.txt"], DRAFT % referral_id, values))
    assert values["find_the_referral"] == referral_id
    values["get_underwriting_referral"], values["search_referral_precedents"] = _memo_reads(client, values["find_the_referral"])
    reads = (values["get_underwriting_referral"], values["search_referral_precedents"])
    question = json.loads(run(pasted(texts["code-step-2-check-the-reads.py.txt"], "", values, as_json)))
    assert question == s.prepare(*reads, referral_id)

    # the model's reply, handed on as a dict with the text under one key
    values["judge_the_precedents"] = {"text": json.dumps(_memo_model(question))}
    body = json.loads(run(pasted(texts["code-step-3-check-the-answer.py.txt"], "", values, as_json)))
    judged = s.check_answer(*reads, values["judge_the_precedents"])
    assert body == s.save_body(*reads, judged)
    values["save_referral_memo"] = _save(client, "/underwriting/referrals/%s/memo" % referral_id, body)
    reply = run(pasted(texts["code-step-4-write-the-reply.py.txt"], "", values, as_json))
    assert reply == s.render_reply(*reads, judged, values["save_referral_memo"])
    assert reply.splitlines()[-1] == MEMOS[referral_id][3]

    values["judge_the_precedents"] = {"text": "{}"}
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts["code-step-3-check-the-answer.py.txt"], "", values, as_json))
    assert str(stop.value).endswith("Nothing was saved.")
    with pytest.raises(SystemExit):
        run(pasted(texts["code-step-1-find-the-referral.py.txt"], "Draft the memo.", values))

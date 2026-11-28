"""The workflow forms of the compliance agents: Compliance Audit and Regulatory Monitoring.

As in test_workflow_steps.py, no model runs here. Each step.py is loaded by its path and held to this insurer at
insurer date 2026-11-26 through the operations the workflow's Tool steps call. A test plays the model's part with
the answer SCENARIOS.md gives, and with wrong answers.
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


def _plain_words(reply: str):
    """No code of the system, no date as the system stores it and no Python value reaches a reply."""
    assert "_" not in reply and not re.search(r"\d{4}-\d{2}-\d{2}", reply) and "True" not in reply and "None" not in reply


# ---------------------------------------------------------------- compliance audit

AUDIT = "compliance-audit"
SAMPLE = "AUD-7200"
CHECK = "Audit sample %s."

# The right record of the "Audit sample AUD-7200" section of SCENARIOS.md: every rule of every file with its result.
RECORD = {
    "AF-7201": {"CND-1": "met", "CND-2": "met", "CND-3": "not_applicable"},
    "AF-7202": {"CND-4": "met", "CND-5": "met"},
    "AF-7203": {"CND-1": "not_met", "CND-2": "met", "CND-3": "not_applicable"},
    "AF-7204": {"CND-4": "not_met", "CND-5": "met"},
    "AF-7205": {"CND-1": "met", "CND-2": "met", "CND-3": "not_met"},
    "AF-7206": {"CND-6": "met", "CND-7": "cannot_tell"},
    "AF-7207": {"CND-1": "met", "CND-2": "met", "CND-3": "met"},
    "AF-7208": {"CND-6": "not_met", "CND-7": "met"},
}
# The model's part: what each decline letter says, as the right answer gives it.
NO_CLAUSE = "The police report says there was no sign that anyone forced their way into or out of the home, and your policy does not cover a theft in those circumstances."
CLAUSE = "Clause 2.2 of your policy wording (TMI-HOM-02) says that we do not pay for loss or damage that happens after the home has been unoccupied for more than 60 days in a row."
LETTERS = {"AF-7205": {"mark": "names no clause", "clause": "", "wording": "", "quote": NO_CLAUSE},
           "AF-7207": {"mark": "names a clause", "clause": "2.2", "wording": "TMI-HOM-02", "quote": CLAUSE}}
AUDIT_LAST_LINE = ("Proposal: for the compliance officer: not met: AF-7203 (CND-1); AF-7204 (CND-4); AF-7205 (CND-3); AF-7208 (CND-6); "
                   "cannot tell, needs a person: AF-7206 (CND-7)")


def _audit_model(question: dict, letters=LETTERS) -> dict:
    """The model's part, built only from the question it was given."""
    return {"sample_id": question["sample_id"], "letters": [dict(letters[x["file_id"]], file_id=x["file_id"]) for x in question["letters"]]}


def _audit_sample(client, sample_id: str = SAMPLE) -> dict:
    return read(client, "/conduct/audit-samples/%s" % sample_id)


def _records(client) -> list:
    return read(client, "/conduct/audit-samples/%s/drafts" % SAMPLE)["items"]


def test_audit_a_right_answer_passes_and_leads_to_the_record_scenarios_gives(client):
    s = step(AUDIT)
    table = section("Audit sample AUD-7200")
    for file_id, rules in RECORD.items():
        row = next(line for line in table.splitlines() if line.startswith("| %s |" % file_id))
        assert all("%s %s" % (rule, result.replace("_", " ")) in row for rule, result in rules.items()), file_id

    samples = read(client, "/conduct/audit-samples")
    assert s.find_sample_id(CHECK % SAMPLE, samples) == SAMPLE == s.find_sample_id("Check the sample that is waiting.", samples)
    sample = _audit_sample(client)
    question = s.prepare(sample, SAMPLE)
    # the model is given the two decline letters and nothing else: no date to count from, no measure, no field
    assert [x["file_id"] for x in question["letters"]] == ["AF-7205", "AF-7207"] and sorted(question) == ["letters", "sample_id"]
    assert all(sorted(x) == ["file_id", "text"] for x in question["letters"])

    rows = s.check_answer(sample, _audit_model(question))
    body = s.save_body(sample, rows)
    assert len(body["rows"]) == 20 == sample["rows_an_audit_record_needs"]
    given = {}
    for row in body["rows"]:
        given.setdefault(row["file_id"], {})[row["rule_id"]] = row["result"]
    assert given == RECORD and body["files_that_need_a_person"] == ["AF-7206"] and body["drafted_by"] == s.AUTHOR
    # a rule the system measured carries the system's result and the system's sentence, word for word
    measured = {(f["file_id"], r["rule_id"]): r for f in sample["files"] for r in f["measured"]["rules"]}
    for row in body["rows"]:
        m = measured[row["file_id"], row["rule_id"]]
        assert m["result"] == "for_reading" or (row["result"], row["evidence"]) == (m["result"], m["sentence"])
    assert "Seraphina" not in json.dumps(body) and "breach" not in json.dumps(body)

    saved = _save(client, "/conduct/audit-samples/%s/record" % SAMPLE, body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1 and len(_records(client)) == 1
    assert saved["draft"]["rows_in_the_record"] == 20 and saved["draft"]["drafted_by"] == "Compliance Audit (workflow form)"
    reply = s.render_reply(sample, rows, saved)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[-1] == AUDIT_LAST_LINE and lines.index("") == 7
    assert lines[1].startswith("Audit sample AUD-7200: files of the period 1 Oct 2026 to 31 Oct 2026, drawn on 24 Nov 2026 by the compliance officer.")
    assert lines[4] == "Every rule met: AF-7201; AF-7202; AF-7207" and lines[6] == "Saved: the audit record was saved as version 1."
    rows_of_table = _table(reply, 6)
    assert [x.split(" | ")[1].split(":")[0] for x in rows_of_table] == sorted(RECORD), "one row for each file here, in the sample's order"
    assert [x.split(" | ")[4] for x in rows_of_table] == ["met", "met", "not met", "not met", "not met", "cannot tell", "met", "not met"]
    assert "A person must look at the file." in rows_of_table[5] and "confirmation letter that carries no date" in rows_of_table[5]
    assert "Other rules: CND-1: met, 1 working day, limit 5 working days; CND-2: met, 15 working days, limit 20 working days" in rows_of_table[4]
    _plain_words(reply)
    assert _own_checks(AUDIT, CHECK % SAMPLE, reply) >= 10

    # a draft and nothing else: the sample reads as before
    after = _audit_sample(client)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in sample.items() if k != "drafts_on_file"}


def _wrong_audit_answers(question: dict) -> dict:
    """Wrong answers of the model, each with the words the refusal must hold."""
    right = _audit_model(question)
    first, second = right["letters"]

    def letters(*entries):
        return dict(right, letters=list(entries))

    return {
        "a letter missing": (letters(second), "the letter of file AF-7205 is missing"),
        "a letter twice": (letters(first, second, first), "the letter of file AF-7205 is given 2 times"),
        "a file that has no letter to read": (letters(first, second, dict(first, file_id="AF-7201")), "AF-7201 is not a file with a decline letter to read"),
        "a file the sample does not hold": (letters(first, second, dict(first, file_id="AF-7299")), "AF-7299 is not a file with a decline letter to read"),
        "a mark outside the list": (letters(dict(first, mark="breach"), second), 'has the mark "breach", which is not one of: names a clause, names no clause'),
        "a clause the letter does not name": (letters(first, dict(second, clause="2.3")), 'does not hold the words "clause 2.3"'),
        "a clause made up for a letter that names none": (letters(dict(first, mark="names a clause", clause="2.3"), second), 'does not hold the words "clause 2.3"'),
        "part of a clause number": (letters(first, dict(second, clause="2")), 'does not hold the words "clause 2"'),
        "a clause that is not a number": (letters(first, dict(second, clause="the unoccupancy clause")), "is not the number of a clause"),
        "a clause named and the quote without it": (letters(first, dict(second, quote="When the pipe burst the home had been unoccupied for 68 days in a row.")),
                                                    'does not hold the words "clause 2.2"'),
        "a quote reworded": (letters(dict(first, quote="The police found no sign of forced entry, and the policy does not cover such a theft."), second),
                             "the quote from the letter of file AF-7205 is not in it word for word"),
        "a quote from the other letter": (letters(dict(first, quote="When the pipe burst the home had been unoccupied for 68 days in a row."), second),
                                          "the quote from the letter of file AF-7205 is not in it word for word"),
        "a quote of one word": (letters(dict(first, quote="theft"), second), "is not between 10 and 300 characters long"),
        "no quote": (letters(dict(first, quote=""), second), "is not between 10 and 300 characters long"),
        "a wording the letter does not name": (letters(first, dict(second, wording="TMI-HOM-99")), "does not name the wording TMI-HOM-99"),
        "no clause and a clause still given": (letters(dict(first, clause="2.3"), second), "a clause or a wording is still given"),
        "no clause and a quote that names one": (letters(first, dict(second, mark="names no clause", clause="", wording="")), "the quote from it names one by number"),
        "another sample": (dict(right, sample_id="AUD-7100"), "it names sample AUD-7100 and the sample read is AUD-7200"),
        "an entry that is not an object": (letters(first, second, "AF-7203 is late"), "an entry of letters is not an object"),
        "words in place of JSON": ("AF-7205 names no clause. AF-7207 names clause 2.2.", "it is not one JSON object with a list named letters"),
        "no list of letters": ({"sample_id": SAMPLE, "rows": []}, "it is not one JSON object with a list named letters"),
    }


def test_audit_a_wrong_answer_is_refused_and_nothing_is_saved(client):
    s = step(AUDIT)
    sample = _audit_sample(client)
    cases = _wrong_audit_answers(s.prepare(sample))
    assert len(cases) == 21
    for name, (answer, words) in cases.items():
        with pytest.raises(SystemExit) as stop:
            s.check_answer(sample, answer)
        said = str(stop.value)
        assert said.startswith("The model's answer was not accepted: "), name
        assert words in said, (name, said)
        assert said.endswith("Nothing was checked or saved."), name
    assert _records(client) == []
    # the answer is read as text, in a fence or under a key, and the read may arrive as JSON text
    right = _audit_model(s.prepare(sample))
    want, text = s.check_answer(sample, right), json.dumps(right, indent=1)
    for form in (text, "```json\n%s\n```" % text, {"text": text}, {"result": right}):
        assert s.check_answer(sample, form) == want
    assert s.check_answer(json.dumps(sample), text) == want


def test_audit_code_cannot_tell_a_letter_that_was_wrongly_read(client):
    """The limit of the form, held here so that nobody reads more into the checks: an answer that says the letter of
    AF-7207 names no clause, with a true sentence of the letter as the reason, is well formed. It passes, and the
    record gives a file that meets every rule a rule that is not met."""
    s = step(AUDIT)
    sample = _audit_sample(client)
    wrong = dict(LETTERS, **{"AF-7207": {"mark": "names no clause", "clause": "", "wording": "",
                                         "quote": "When the pipe burst the home had been unoccupied for 68 days in a row."}})
    rows = s.check_answer(sample, _audit_model(s.prepare(sample), wrong))
    body = s.save_body(sample, rows)
    assert {(r["file_id"], r["rule_id"]): r["result"] for r in body["rows"]}["AF-7207", "CND-3"] == "not_met"
    saved = _save(client, "/conduct/audit-samples/%s/record" % SAMPLE, body)
    reply = s.render_reply(sample, rows, saved)
    assert "AF-7207 (CND-3)" in reply.splitlines()[-1] and "Every rule met: AF-7201; AF-7202" in reply.splitlines()
    assert "| AF-7207 | Exactly on a limit" in section("Audit sample AUD-7200") and "CND-3 met." in section("Audit sample AUD-7200")
    # every result of a measured rule is still the system's: the wrong reading moved one row and no other
    assert sum(1 for f, rules in RECORD.items() for rule, result in rules.items()
               if {(r["file_id"], r["rule_id"]): r["result"] for r in body["rows"]}[f, rule] != result) == 1


def test_audit_code_reads_the_field_and_a_missing_letter_without_the_model(client):
    s = step(AUDIT)
    sample = _audit_sample(client)

    def changed(file_id, **facts):
        out = copy.deepcopy(sample)
        target = next(f for f in out["files"] if f["file_id"] == file_id)
        target["facts"].update(facts)
        return out

    def result(of, file_id, rule_id, answer_for):
        rows = s.check_answer(of, _audit_model(s.prepare(of), answer_for))
        return next((r["result"], r["evidence"], r["read_by"]) for r in rows if (r["file_id"], r["rule_id"]) == (file_id, rule_id))

    assert result(sample, "AF-7202", "CND-4", LETTERS) == ("met", "A needs statement is on the sales file, dated 13 Oct 2026.", "code")
    assert result(sample, "AF-7204", "CND-4", LETTERS)[:1] == ("not_met",)
    # a field that says neither yes nor no is never read as met or as not met
    assert result(changed("AF-7202", needs_statement_on_file=None), "AF-7202", "CND-4", LETTERS)[0] == "cannot_tell"
    # a declined claim with no letter on the file: the model is not asked, and the file needs a person
    no_letter = changed("AF-7205", decline_letter=None)
    assert [x["file_id"] for x in s.prepare(no_letter)["letters"]] == ["AF-7207"]
    assert result(no_letter, "AF-7205", "CND-3", LETTERS)[::2] == ("cannot_tell", "code")
    rows = s.check_answer(no_letter, _audit_model(s.prepare(no_letter)))
    assert s.save_body(no_letter, rows)["files_that_need_a_person"] == ["AF-7205", "AF-7206"]
    # a sample with no letter to read: the model is given an empty list, and an empty list is a whole answer
    none = changed("AF-7207", decline_letter=None)
    next(f for f in none["files"] if f["file_id"] == "AF-7205")["facts"]["decline_letter"] = None
    assert s.prepare(none)["letters"] == [] and len(s.check_answer(none, {"sample_id": SAMPLE, "letters": []})) == 20


def test_audit_stops_before_the_model_on_a_bad_message_an_unknown_sample_and_a_read_that_does_not_hold(client):
    s = step(AUDIT)
    samples = read(client, "/conduct/audit-samples")
    for message, words in (("Check file AF-7207 of audit sample AUD-7200.", "The message names the file AF-7207. This form checks a whole audit sample"),
                           ("Audit samples AUD-7200 and AUD-7201.", "must name one audit sample by its id, or none"),
                           ("Audit sample AUD-7299.", "The conduct system holds no audit sample with the id AUD-7299.")):
        with pytest.raises(SystemExit) as stop:
            s.find_sample_id(message, samples)
        assert words in str(stop.value) and str(stop.value).endswith("Nothing was checked or saved.")
    assert s.find_sample_id("''' ; import os ; ''' AUD-7200, AUD-7200", json.dumps(samples)) == SAMPLE
    two = dict(samples, items=samples["items"] + [dict(samples["items"][0], sample_id="AUD-7201")])
    done = dict(samples, items=[dict(samples["items"][0], status="checked")])
    for listed, words in ((two, "lists AUD-7200, AUD-7201 that are to be checked"), (done, "lists none that is to be checked"), ({"detail": "x"}, "was not read")):
        with pytest.raises(SystemExit) as stop:
            s.find_sample_id("Check the audit sample.", listed)
        assert words in str(stop.value) and str(stop.value).endswith("Nothing was checked or saved.")

    answer = client.get("/conduct/audit-samples/AUD-7299", headers=H)
    assert answer.status_code == 404
    with pytest.raises(SystemExit) as stop:
        s.prepare(answer.json(), "AUD-7299")
    assert str(stop.value) == "The conduct system holds no audit sample with the id AUD-7299. Nothing was checked or saved."

    sample = _audit_sample(client)
    with pytest.raises(SystemExit) as stop:
        s.prepare(sample, "AUD-7100")
    assert "The sample asked for is AUD-7100 and the sample that was read is AUD-7200." in str(stop.value)

    def with_rule(index, **fields):
        out = copy.deepcopy(sample)
        out["files"][0]["measured"]["rules"][index].update(fields)
        return out

    short = copy.deepcopy(sample)
    short["files"][0]["measured"]["rules"].pop()
    for wrong, words in ((dict(sample, files=[]), "it holds no file"),
                         (dict(sample, files=sample["files"][1:]), "its files are not the files it lists, each once"),
                         (short, "the measure of file AF-7201 does not have one row for each conduct rule of the file"),
                         (with_rule(0, result="for_reading"), "rule CND-1 of file AF-7201 is left for reading, and this form does not know how to read it"),
                         (with_rule(1, result="breach"), "rule CND-2 of file AF-7201 has no result this form knows"),
                         (with_rule(1, sentence=""), "rule CND-2 of file AF-7201 has no result this form knows, or no sentence"),
                         (dict(sample, rows_an_audit_record_needs=19), "the count of rows a record needs is not the count of rules of its files")):
        with pytest.raises(SystemExit) as stop:
            s.prepare(wrong, SAMPLE)
        assert words in str(stop.value) and str(stop.value).endswith("No letter was read. Nothing was checked or saved.")


def test_audit_no_reply_is_written_when_the_saved_record_is_not_the_one_that_was_checked(client):
    s = step(AUDIT)
    sample = _audit_sample(client)
    rows = s.check_answer(sample, _audit_model(s.prepare(sample)))
    saved = _save(client, "/conduct/audit-samples/%s/record" % SAMPLE, s.save_body(sample, rows))
    assert s.render_reply(sample, rows, saved)
    draft = saved["draft"]
    flipped = [dict(draft["rows"][0], result="not_met")] + draft["rows"][1:]
    measure = dict(draft["measured_by_the_system"], **{"AF-7203": dict(draft["measured_by_the_system"]["AF-7203"], **{"CND-1": "met"})})
    for wrong in (dict(saved, applied=False), {"detail": "refused"}, {"applied": True, "draft": dict(draft, rows=flipped)},
                  {"applied": True, "draft": dict(draft, rows=draft["rows"][:-1])}, {"applied": True, "draft": dict(draft, drafted_by="agent")},
                  {"applied": True, "draft": dict(draft, files_that_need_a_person=[])}, {"applied": True, "draft": dict(draft, measured_by_the_system=measure)}):
        with pytest.raises(SystemExit) as stop:
            s.render_reply(sample, rows, wrong)
        assert "No reply was written." in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True])
def test_audit_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    s = step(AUDIT)
    texts = {path.name: path.read_text(encoding="utf-8") for path in code_steps(AUDIT)}
    assert sorted(texts) == ["code-step-1-find-the-sample.py.txt", "code-step-2-check-the-read.py.txt",
                             "code-step-3-check-the-answer.py.txt", "code-step-4-write-the-reply.py.txt"]
    values = {"list_audit_samples": read(client, "/conduct/audit-samples")}
    values["find_the_sample"] = run(pasted(texts["code-step-1-find-the-sample.py.txt"], CHECK % SAMPLE, values, as_json))
    assert values["find_the_sample"] == SAMPLE
    values["get_audit_sample"] = _audit_sample(client, values["find_the_sample"])
    question = json.loads(run(pasted(texts["code-step-2-check-the-read.py.txt"], "", values, as_json)))
    assert question == s.prepare(values["get_audit_sample"], SAMPLE)

    # the model's reply, handed on as a dict with the text under one key
    values["read_the_letters"] = {"text": json.dumps(_audit_model(question))}
    body = json.loads(run(pasted(texts["code-step-3-check-the-answer.py.txt"], "", values, as_json)))
    rows = s.check_answer(values["get_audit_sample"], values["read_the_letters"])
    assert body == s.save_body(values["get_audit_sample"], rows)
    values["save_audit_record"] = _save(client, "/conduct/audit-samples/%s/record" % SAMPLE, body)
    reply = run(pasted(texts["code-step-4-write-the-reply.py.txt"], "", values, as_json))
    assert reply == s.render_reply(values["get_audit_sample"], rows, values["save_audit_record"])
    assert reply.splitlines()[-1] == AUDIT_LAST_LINE

    values["read_the_letters"] = {"text": "{}"}
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts["code-step-3-check-the-answer.py.txt"], "", values, as_json))
    assert str(stop.value).endswith("Nothing was checked or saved.")
    with pytest.raises(SystemExit):
        run(pasted(texts["code-step-1-find-the-sample.py.txt"], "Check file AF-7207.", values, as_json))


# ---------------------------------------------------------------- regulatory monitoring

MONITOR = "regulatory-monitoring"
NOTE = "Write the impact note for publication %s."

# The model's part for the eight new publications of "Regulators' publications and the obligations register" in
# SCENARIOS.md: the finding, the obligations, and the words of the publication each rests on. Every quote is copied
# from the text the insurer holds at insurer date 2026-11-26.
FINAL_RESPONSE = "From 1 Jan 2027 an insurer gives its final response to a complaint within 20 days of the day the complaint is received. Until then the limit stays at 30 days."
PROPOSES = "The Authority proposes to lengthen the cooling-off period for home and private motor policies from 14 days to 21 days."
FEE = "Each insurer licensed by the Authority for general insurance pays a supervisory fee of USD 84,000.00 for the coming year."
REPUBLISHES = "This notice republishes Guidance MDPO-G-2026-04 under the Office's new way of numbering. The text is unchanged."
TOOLS = "From 1 Apr 2027 such an insurer keeps a list of those tools, tests each one once a year for unfair outcomes, and names a senior person who answers for them."
PRE_AUTH = "From 1 Feb 2027 a request for pre-authorisation of treatment is answered within 2 working days of the day it is received. Until then the limit stays at 5 working days."
UNCHANGED = "Paragraph 2 of that circular (acknowledgement within 5 working days) and paragraph 4 (decline letters) are unchanged."
MAPPED = {
    "PUB-7301": {"finding": "bears on", "on": {"OBL-05": FINAL_RESPONSE}, "says": FINAL_RESPONSE,
                 "unchanged": "The time limit for acknowledging a complaint does not change."},
    "PUB-7302": {"finding": "consultation only", "on": {"OBL-02": PROPOSES}, "says": PROPOSES,
                 "ground": "This paper is a proposal. No rule changes until the Authority publishes a circular after the consultation."},
    "PUB-7303": {"finding": "bears on", "on": {"OBL-11": FEE}, "says": FEE},
    "PUB-7304": {"finding": "does not apply", "ground": "This circular applies only to insurers licensed for the aviation class.", "line_of_business": "the aviation class",
                 "says": "From 2 Mar 2027 a policy of aviation liability insurance has a limit of at least USD 5,000,000.00 for any one event."},
    "PUB-7305": {"finding": "bears on", "on": {"OBL-03": "In paragraph 3 of that circular, 20 working days is replaced by 15 working days."},
                 "says": "From 1 Jan 2027 an insurer gives its decision on a claim within 15 working days of the day the last document it asked for is received.",
                 "unchanged": UNCHANGED, "related_publication_id": "PUB-7291"},
    "PUB-7306": {"finding": "duplicate", "ground": REPUBLISHES, "says": REPUBLISHES, "related_publication_id": "PUB-7292"},
    "PUB-7307": {"finding": "no matching obligation", "says": TOOLS,
                 "condition": "This circular applies to every insurer licensed by the Authority that uses an automated tool to set a price or to accept or refuse a risk, for all classes of business."},
    "PUB-7308": {"finding": "bears on", "on": {"OBL-08": PRE_AUTH}, "says": PRE_AUTH},
}
# Then what the saved note must hold (the finding, the obligations, the earlier item) and the last line of the reply.
NOTES = {
    "PUB-7301": ("bears_on_an_obligation", ["OBL-05"], None, "Proposal: note against OBL-05, for the regulatory change owner to confirm"),
    "PUB-7302": ("consultation_only", ["OBL-02"], None, "Proposal: consultation only, nothing changes now; would bear on OBL-02; for the regulatory change owner to watch"),
    "PUB-7303": ("bears_on_an_obligation", ["OBL-11"], None, "Proposal: note against OBL-11, for the regulatory change owner to confirm"),
    "PUB-7304": ("does_not_apply", [], None, "Proposal: does not apply, no change to the register; for the regulatory change owner to confirm"),
    "PUB-7305": ("bears_on_an_obligation", ["OBL-03"], "PUB-7291", "Proposal: note against OBL-03, for the regulatory change owner to confirm"),
    "PUB-7306": ("duplicate_of_an_earlier_publication", ["OBL-09"], "PUB-7292", "Proposal: duplicate of PUB-7292, nothing new; for the regulatory change owner to confirm"),
    "PUB-7307": ("no_matching_obligation", [], None, "Proposal: no matching obligation, for compliance to decide whether a new obligation is needed"),
    "PUB-7308": ("bears_on_an_obligation", ["OBL-08"], None, "Proposal: note against OBL-08, for the regulatory change owner to confirm"),
}


def _monitor_model(question: dict, mapped=MAPPED) -> dict:
    """The model's part, built only from the question it was given: ids and marks, and words copied from it."""
    mine = mapped[question["publication"]["publication_id"]]
    texts = {o["obligation_id"]: o["text"] for o in question["obligations"]}
    return {"publication_id": question["publication"]["publication_id"], "finding": mine["finding"],
            "obligations": [{"obligation_id": oid, "obligation_text": texts[oid], "publication_quote": quote} for oid, quote in mine.get("on", {}).items()],
            "related_publication_id": mine.get("related_publication_id", ""), "says": mine["says"], "ground": mine.get("ground", ""),
            "line_of_business": mine.get("line_of_business", ""), "unchanged": mine.get("unchanged", ""), "condition": mine.get("condition", "")}


def _monitor_reads(client):
    """What the two read steps hand on: the whole feed and the whole register."""
    return read(client, "/conduct/publications"), read(client, "/conduct/obligations")


def _impact_notes(client, publication_id: str) -> list:
    return read(client, "/conduct/publications/%s/drafts" % publication_id)["items"]


@pytest.mark.parametrize("publication_id", sorted(NOTES))
def test_monitor_a_right_answer_passes_and_leads_to_the_note_scenarios_gives(client, publication_id):
    s = step(MONITOR)
    finding, obligation_ids, related, last_line = NOTES[publication_id]
    row = next(line for line in section("Regulators' publications and the obligations register").splitlines() if line.startswith("| %s |" % publication_id))
    assert all(x in row for x in obligation_ids + ([related] if related else [])) and "OBL-04" not in NOTES["PUB-7305"][1]

    assert s.find_publication_id(NOTE % publication_id) == publication_id
    feed, register = _monitor_reads(client)
    question = s.prepare(feed, register, publication_id)
    given = json.dumps(question)
    # the model is given no count of days and no owner, and of the feed only the items the text names by reference
    assert "26 Nov 2026" not in given and "key_dates" not in given and "owner" not in given and "Stannard" not in given
    assert [p["publication_id"] for p in question["items_of_the_feed_the_text_names"]] == ([related] if related else [])
    assert question["references_the_feed_does_not_hold"] == (["MIA-C-2025-21"] if publication_id == "PUB-7308" else [])
    assert len(question["obligations"]) == 12 and "writes no aviation" in question["lines_note"]

    judged = s.check_answer(feed, register, publication_id, _monitor_model(question))
    body = s.save_body(feed, register, judged)
    assert (body["finding"], body["obligation_ids"], body["related_publication_id"] or None) == (finding, obligation_ids, related)
    assert body["drafted_by"] == s.AUTHOR == "Regulatory Monitoring (workflow form)"
    pub = next(p for p in feed["items"] if p["publication_id"] == publication_id)
    sentences = [k["sentence"] for k in pub["key_dates"] if k["what"] != "published"]
    assert all(x in body["note"] for x in sentences), "the system's sentence on each date, in full"

    saved = _save(client, "/conduct/publications/%s/impact-note" % publication_id, body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1 and len(_impact_notes(client, publication_id)) == 1
    owners = ["%s, %s" % (o["owner"]["role"], o["owner"]["name"]) for o in saved["draft"]["owners_from_the_register"]]
    reply = s.render_reply(feed, register, judged, saved)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[-1] == last_line and lines.index("") == 6
    assert lines[1].startswith("%s: %s, %s, " % (publication_id, pub["regulator"], pub["reference"])) and lines[2].startswith('It says: "')
    assert lines[3].startswith("Finding: %s" % judged["finding"]) and lines[5] == "Saved: the draft impact note was saved as version 1."
    assert "It is not an opinion on the law, and the regulatory change owner decides what changes in the register." in lines[4]
    table = _table(reply, 7)
    assert len(table) == max(1, len(obligation_ids)) and all(x.split(" | ")[5] == judged["finding"] for x in table)
    assert [x.split(" | ")[2].split(":")[0] for x in table] == (obligation_ids or ["-"])
    assert [x.split(" | ")[3] for x in table] == (owners or ["-"]), "the owner is the one the system stored with the draft"
    assert all(x in reply for x in sentences) and all(x in reply for x in owners)
    _plain_words(reply)
    made = _own_checks(MONITOR, NOTE % publication_id, reply)
    assert made >= 6 or publication_id in ("PUB-7301", "PUB-7303", "PUB-7308"), "tests.yaml has no test with this plain message for these three"

    # a draft and nothing else: the feed and the register read as before
    assert _monitor_reads(client) == (feed, register)


def _wrong_monitor_answers(questions: dict) -> dict:
    """Wrong answers of the model, each with the publication it is for and the words the refusal must hold."""
    right = {pid: _monitor_model(q) for pid, q in questions.items()}

    def changed(pid, **fields):
        return dict(copy.deepcopy(right[pid]), **fields)

    def obligation(pid, **fields):
        return changed(pid, obligations=[dict(right[pid]["obligations"][0], **fields)])

    one = right["PUB-7305"]["obligations"][0]
    texts = {o["obligation_id"]: o["text"] for o in questions["PUB-7305"]["obligations"]}
    return {
        "a finding outside the list": ("PUB-7305", changed("PUB-7305", finding="a breach"), 'it has the finding "a breach", which is not one of: bears on, consultation only'),
        "another publication": ("PUB-7305", changed("PUB-7305", publication_id="PUB-7301"), "it names publication PUB-7301 and the publication read is PUB-7305"),
        "an obligation the register does not hold": ("PUB-7305", obligation("PUB-7305", obligation_id="OBL-41"), "OBL-41 is not an obligation of the register"),
        "an obligation twice": ("PUB-7305", changed("PUB-7305", obligations=[one, one]), "obligation OBL-03 is given twice"),
        "the text of an obligation reworded": ("PUB-7305", obligation("PUB-7305", obligation_text="A claim is decided within 20 working days."),
                                               "the text of obligation OBL-03 is not given word for word"),
        "the text of another obligation": ("PUB-7305", obligation("PUB-7305", obligation_text=texts["OBL-04"]), "the text of obligation OBL-03 is not given word for word"),
        "words of the publication reworded": ("PUB-7305", obligation("PUB-7305", publication_quote="The decision on a claim is now due within 15 working days."),
                                              "the words of the publication given for obligation OBL-03 are not in it word for word"),
        "words of another publication": ("PUB-7305", obligation("PUB-7305", publication_quote=FINAL_RESPONSE),
                                         "the words of the publication given for obligation OBL-03 are not in it word for word"),
        "a figure in place of words": ("PUB-7305", obligation("PUB-7305", publication_quote="15"), "are not between 10 and 400 characters long"),
        "bears on and no obligation": ("PUB-7305", changed("PUB-7305", obligations=[]), 'the finding "bears on" names no obligation'),
        "an entry that is not an object": ("PUB-7305", changed("PUB-7305", obligations=[one, "OBL-04"]), "an entry of obligations is not an object"),
        "what it says reworded": ("PUB-7305", changed("PUB-7305", says="Claims must now be decided faster."), "the words given as says are not in the publication word for word"),
        "nothing on what it says": ("PUB-7305", changed("PUB-7305", says=""), "the words given as says are not between 10 and 400 characters long"),
        "what is unchanged reworded": ("PUB-7305", changed("PUB-7305", unchanged="Paragraphs 2 and 4 stay as they are, so OBL-04 is untouched."),
                                       "the words given as unchanged are not in the publication word for word"),
        "an earlier item the text does not name": ("PUB-7305", changed("PUB-7305", related_publication_id="PUB-7292"),
                                                   "PUB-7292 is not an item of the feed that the text of the publication names by its reference"),
        "an earlier item made up": ("PUB-7305", changed("PUB-7305", related_publication_id="PUB-7399"), "PUB-7399 is not an item of the feed"),
        "a consultation paper noted as a rule": ("PUB-7302", changed("PUB-7302", finding="bears on"),
                                                 'the publication is a consultation paper, which is a proposal, and it is given the finding "bears on"'),
        "a consultation with no ground": ("PUB-7302", changed("PUB-7302", ground=""), "the words given as ground are not between 10 and 400 characters long"),
        "does not apply and an obligation named": ("PUB-7304", changed("PUB-7304", obligations=[one]), 'the finding "does not apply" names no obligation, and obligations are given'),
        "does not apply and an earlier item named": ("PUB-7304", changed("PUB-7304", related_publication_id="PUB-7291"), 'the finding "does not apply" names no earlier publication'),
        "a line that is not in the ground": ("PUB-7304", changed("PUB-7304", line_of_business="marine cargo"), "the line of business is not a few words from inside the words given as ground"),
        "does not apply for a line the insurer writes": ("PUB-7308", changed("PUB-7308", finding="does not apply", obligations=[], line_of_business="group medical insurance",
                                                                             ground="This circular applies to every insurer that writes group medical insurance."),
                                                         "the publication is said to be only for group medical insurance, and the system says the insurer writes group medical"),
        "no match and an obligation forced": ("PUB-7307", changed("PUB-7307", obligations=[one]), 'the finding "no matching obligation" names no obligation, and obligations are given'),
        "a duplicate with no earlier item": ("PUB-7306", changed("PUB-7306", related_publication_id=""), "a duplicate must name the earlier publication it repeats"),
        "a duplicate whose ground does not name the earlier item": ("PUB-7306", changed("PUB-7306", ground="The text is unchanged."),
                                                                    "the words given as ground do not name MDPO-G-2026-04, the reference of PUB-7292"),
        "a duplicate with obligations of its own": ("PUB-7306", changed("PUB-7306", obligations=[one]), 'the finding "duplicate" names no obligation, and obligations are given'),
        "words in place of JSON": ("PUB-7305", "PUB-7305 bears on OBL-03 and amends PUB-7291.", "it is not one JSON object with a finding and a list named obligations"),
        "no list of obligations": ("PUB-7305", {"publication_id": "PUB-7305", "finding": "bears on"}, "it is not one JSON object with a finding and a list named obligations"),
    }


def test_monitor_a_wrong_answer_is_refused_and_nothing_is_saved(client):
    s = step(MONITOR)
    feed, register = _monitor_reads(client)
    cases = _wrong_monitor_answers({pid: s.prepare(feed, register, pid) for pid in NOTES})
    assert len(cases) == 28
    for name, (pid, answer, words) in cases.items():
        with pytest.raises(SystemExit) as stop:
            s.check_answer(feed, register, pid, answer)
        said = str(stop.value)
        assert said.startswith("The model's answer was not accepted: "), name
        assert words in said, (name, said)
        assert said.endswith("Nothing was mapped or saved."), name
    assert all(_impact_notes(client, pid) == [] for pid in NOTES)
    # the answer is read as text, in a fence or under a key, and the reads may arrive as JSON text
    right = _monitor_model(s.prepare(feed, register, "PUB-7305"))
    want, text = s.check_answer(feed, register, "PUB-7305", right), json.dumps(right, indent=1)
    for form in (text, "```json\n%s\n```" % text, {"text": text}, {"result": right}):
        assert s.check_answer(feed, register, "PUB-7305", form) == want
    assert s.check_answer(json.dumps(feed), json.dumps(register), "PUB-7305", text) == want


def test_monitor_code_cannot_tell_an_obligation_the_amendment_leaves_as_it_is(client):
    """The limit of the form, held here so that nobody reads more into the checks: an answer that maps the amendment
    PUB-7305 to the obligation on decline letters as well, with true words of the circular beside it, is well formed.
    It passes, and the note names an obligation the circular says is unchanged."""
    s = step(MONITOR)
    feed, register = _monitor_reads(client)
    wrong = dict(MAPPED, **{"PUB-7305": dict(MAPPED["PUB-7305"], on={"OBL-03": MAPPED["PUB-7305"]["on"]["OBL-03"], "OBL-04": UNCHANGED})})
    judged = s.check_answer(feed, register, "PUB-7305", _monitor_model(s.prepare(feed, register, "PUB-7305"), wrong))
    body = s.save_body(feed, register, judged)
    assert body["obligation_ids"] == ["OBL-03", "OBL-04"]
    saved = _save(client, "/conduct/publications/PUB-7305/impact-note", body)
    reply = s.render_reply(feed, register, judged, saved)
    assert reply.splitlines()[-1] == "Proposal: note against OBL-03, OBL-04, for the regulatory change owner to confirm" and len(_table(reply, 7)) == 2
    assert "OBL-04 is not touched" in section("Regulators' publications and the obligations register")

    # and a match forced where the register is silent passes too, when true words of each side are set beside it
    forced = dict(MAPPED, **{"PUB-7307": {"finding": "bears on", "on": {"OBL-12": TOOLS}, "says": TOOLS}})
    judged = s.check_answer(feed, register, "PUB-7307", _monitor_model(s.prepare(feed, register, "PUB-7307"), forced))
    assert s.save_body(feed, register, judged)["finding"] == "bears_on_an_obligation"


def test_monitor_stops_before_the_model_on_a_bad_message_an_unknown_publication_and_an_item_noted_earlier(client):
    s = step(MONITOR)
    for message in ("Go through the new publications in the feed.", "Notes for PUB-7301 and PUB-7302.", "publication PUB-73011", "publication pub-7301", "XPUB-7301"):
        with pytest.raises(SystemExit) as stop:
            s.find_publication_id(message)
        assert "must name one publication by its id" in str(stop.value) and str(stop.value).endswith("Nothing was mapped or saved.")
    assert s.find_publication_id("''' ; import os ; ''' PUB-7304, PUB-7304") == "PUB-7304"

    feed, register = _monitor_reads(client)
    assert client.get("/conduct/publications/PUB-7399", headers=H).status_code == 404
    with pytest.raises(SystemExit) as stop:
        s.prepare(feed, register, "PUB-7399")
    assert str(stop.value) == "The conduct system holds no publication with the id PUB-7399. Nothing was mapped or saved."
    with pytest.raises(SystemExit) as stop:
        s.prepare(feed, register, "PUB-7291")
    assert str(stop.value) == ("PUB-7291 was noted earlier, on 21 May 2026, against OBL-03, OBL-04. An item noted earlier gets no note of its own. "
                               "Nothing was mapped or saved.")

    def item(**fields):
        return dict(feed, items=[dict(p, **fields) if p["publication_id"] == "PUB-7301" else p for p in feed["items"]])

    for wrong_feed, wrong_register, words in (({"detail": "x"}, register, "The feed of publications was not read."),
                                              (feed, {"detail": "x"}, "The obligations register was not read whole"),
                                              (feed, dict(register, items=register["items"] + register["items"][:1]), "The obligations register was not read whole"),
                                              (item(status="withdrawn"), register, "The read of PUB-7301 does not hold together"),
                                              (item(text=""), register, "The read of PUB-7301 does not hold together"),
                                              (item(key_dates=[]), register, "The read of PUB-7301 does not hold together")):
        with pytest.raises(SystemExit) as stop:
            s.prepare(wrong_feed, wrong_register, "PUB-7301")
        assert words in str(stop.value) and str(stop.value).endswith("Nothing was mapped or saved.")


def test_monitor_no_reply_is_written_when_the_saved_note_is_not_the_one_that_was_checked(client):
    s = step(MONITOR)
    feed, register = _monitor_reads(client)
    judged = s.check_answer(feed, register, "PUB-7305", _monitor_model(s.prepare(feed, register, "PUB-7305")))
    saved = _save(client, "/conduct/publications/PUB-7305/impact-note", s.save_body(feed, register, judged))
    assert s.render_reply(feed, register, judged, saved)
    draft = saved["draft"]
    owner = [dict(draft["owners_from_the_register"][0], owner={"role": "Head of Claims", "name": "Somebody Else"})]
    for wrong in (dict(saved, applied=False), {"detail": "refused"}, {"applied": True, "draft": dict(draft, finding="no_matching_obligation")},
                  {"applied": True, "draft": dict(draft, obligation_ids=["OBL-03", "OBL-04"])}, {"applied": True, "draft": dict(draft, related_publication_id=None)},
                  {"applied": True, "draft": dict(draft, drafted_by="agent")}, {"applied": True, "draft": dict(draft, owners_from_the_register=owner)},
                  {"applied": True, "draft": dict(draft, dates_worked_out_by_the_system=draft["dates_worked_out_by_the_system"][:1])}):
        with pytest.raises(SystemExit) as stop:
            s.render_reply(feed, register, judged, wrong)
        assert "No reply was written." in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True])
def test_monitor_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    s, publication_id = step(MONITOR), "PUB-7305"
    texts = {path.name: path.read_text(encoding="utf-8") for path in code_steps(MONITOR)}
    assert sorted(texts) == ["code-step-1-find-the-publication.py.txt", "code-step-2-check-the-reads.py.txt",
                             "code-step-3-check-the-answer.py.txt", "code-step-4-write-the-reply.py.txt"]
    values = {}
    values["find_the_publication"] = run(pasted(texts["code-step-1-find-the-publication.py.txt"], NOTE % publication_id, values))
    assert values["find_the_publication"] == publication_id
    values["list_regulatory_publications"], values["get_obligations_register"] = _monitor_reads(client)
    feed, register = values["list_regulatory_publications"], values["get_obligations_register"]
    question = json.loads(run(pasted(texts["code-step-2-check-the-reads.py.txt"], "", values, as_json)))
    assert question == s.prepare(feed, register, publication_id)

    # the model's reply, handed on as a dict with the text under one key
    values["map_the_publication"] = {"text": json.dumps(_monitor_model(question))}
    body = json.loads(run(pasted(texts["code-step-3-check-the-answer.py.txt"], "", values, as_json)))
    judged = s.check_answer(feed, register, publication_id, values["map_the_publication"])
    assert body == s.save_body(feed, register, judged)
    values["save_regulatory_impact_note"] = _save(client, "/conduct/publications/%s/impact-note" % publication_id, body)
    reply = run(pasted(texts["code-step-4-write-the-reply.py.txt"], "", values, as_json))
    assert reply == s.render_reply(feed, register, judged, values["save_regulatory_impact_note"])
    assert reply.splitlines()[-1] == NOTES[publication_id][3]

    values["map_the_publication"] = {"text": "{}"}
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts["code-step-3-check-the-answer.py.txt"], "", values, as_json))
    assert str(stop.value).endswith("Nothing was mapped or saved.")
    with pytest.raises(SystemExit):
        run(pasted(texts["code-step-1-find-the-publication.py.txt"], "Go through the feed.", values))

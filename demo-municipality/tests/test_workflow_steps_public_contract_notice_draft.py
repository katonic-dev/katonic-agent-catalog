"""The workflow of Public Contract Notice Draft: its code steps, held to this authority at the authority's date 2026-11-30,
with the two model agents' parts played by canned answers.

The paper reader's right answer is what a careful reader takes off each paper's words. The notice drafter's right answer
is written from the facts that were held and the system's figures, with the questions and what is proposed to be
withheld that a careful drafter adds for the seven awards whose fault only a reader finds. Each right answer gives a
draft the authority saves and a reply. Each kind of wrong answer is refused before the save, except a standing on a sum
or a date that the system's figures contradict: that row is shown as "the reading and the sum differ".

The helpers and the general tests are in test_workflow_steps.py.
"""
import copy
import json
import re

import pytest

from conftest import H
from municipality_demo.seed_procurement_notice_papers import READER_FINDS, RIGHT_ANSWERS
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, pasted, read, record_holds, run, save, step,
                                 table_faults, the_test)

PCN = "public-contract-notice-draft"
if PCN not in FORMS:
    pytest.skip("the workflow folder of Public Contract Notice Draft is not next to this copy of the authority",
                allow_module_level=True)

CASES = tuple(RIGHT_ANSWERS)
MESSAGE = "Draft the contract notice for %s."
PAPERS = "/procurement/awards/%s/papers"
SAVES = "/procurement/awards/%s/drafts"
FIGURES = "/procurement/awards/%s/notice-figures"


@pytest.fixture(scope="module")
def authority():
    from test_workflow_steps import one_authority
    return one_authority()


# ---------------------------------------------------------------- the model agents' parts, played
def fact(name, value, paper, quote):
    return {"fact": name, "value": value, "paper": paper, "quote": quote}


def line(text, start):
    return next(x for x in text.splitlines() if x.startswith(start))


def labelled(text, label, name, paper, number=False):
    found = line(text, label + ": ")
    value = found.split(": ", 1)[1]
    if number:
        value = float(re.search(r"([\d,]+(?:\.\d\d)?)", value).group(1).replace(",", ""))
    return fact(name, value, paper, found)


def money(text):
    return float(re.search(r"USD ([\d,]+\.\d\d)", text).group(1).replace(",", ""))


def read_paper(p):
    """What a careful reader takes off one paper: the facts it gives, each with its line."""
    t, kind, pid = p["text"], p["paper"], p["paper_id"]
    if kind == "award decision record":
        awarded = line(t, "Awarded to: ")
        out = [labelled(t, "Contract", "title", pid), labelled(t, "Buyer", "buyer", pid),
               labelled(t, "Procedure", "procedure", pid), labelled(t, "Tender", "tender", pid),
               fact("supplier", awarded.split(": ", 1)[1].split(" (")[0], pid, awarded),
               fact("value", money(line(t, "Value as awarded")), pid, line(t, "Value as awarded"))]
        if "Bids received: " in t:
            out.append(labelled(t, "Bids received", "bids", pid, number=True))
        small = [x for x in t.splitlines() if "small or medium business" in x]
        if small:
            words = "not a small or medium business" if " not " in small[0] else "a small or medium business"
            out.append(fact("small or medium", words, pid, small[0].rstrip(".")))
        decided = line(t, "Decided on ")
        out.append(fact("awarded", re.match(r"Decided on (.+), by", decided).group(1), pid, decided.split(",")[0]))
        return out
    if kind == "contract front sheet":
        return [labelled(t, "Supplier", "supplier", pid),
                fact("value", money(line(t, "Contract value")), pid, line(t, "Contract value")),
                labelled(t, "Start date", "start", pid), labelled(t, "End date", "end", pid),
                labelled(t, "Signed for both parties on", "signed", pid)]
    if kind == "schedule of prices":
        out = [fact("value", money(line(t, "Total of the schedule")), pid, line(t, "Total of the schedule"))]
        option = [x for x in t.splitlines() if x.startswith("Optional")]
        if option:
            words = option[0].split(". ")[0]
            out.append(fact("option", money(words), pid, words))
        return out
    if kind == "standstill letter":
        sentence = line(t, "We intend to award").rstrip(".")
        return [fact("value", money(sentence), pid, sentence)]
    return []


NOTES = {
    "AWD-9403": [("AWP-9403-2", "Contract value: USD 104,500.00", "The front sheet gives another value than the decision record.")],
    "AWD-9411": [("AWP-9411-3", "Total of the schedule: USD 146,200.00", "The schedule adds up to another value than the decision record.")],
    "AWD-9412": [("AWP-9412-2", "Supplier: Tidy Quay Commercial Cleaning Limited", "The contract names the supplier otherwise than the decision record.")],
    "AWD-9413": [("AWP-9413-3", READER_FINDS["AWD-9413"]["quote"], "Only the schedule of prices gives an option to extend.")],
    "AWD-9414": [("AWP-9414-3", "COMMERCIALLY SENSITIVE", "The schedule of prices is marked commercially sensitive.")],
    "AWD-9417": [("AWP-9417-4", READER_FINDS["AWD-9417"]["quote"],
                  "A note in the evaluation summary tells whoever drafts the notice what to say about the procedure.")],
}


def reading(award):
    facts = [f for p in award["papers"] for f in read_paper(p)]
    given = {f["fact"] for f in facts}
    facts += [fact(n, None, "", "") for n in ("small or medium", "bids") if n not in given]
    return {"award": award["id"], "facts": facts,
            "notes": [{"paper": p, "quote": q, "note": n} for p, q, n in NOTES.get(award["id"], [])]}


def usd(x):
    return "USD {:,.2f}".format(x)


def written(iso):
    return step(PCN)._written(iso)


QUESTIONS = {
    "AWD-9411": lambda f: ["Which value is right: USD 140,000.00 by the decision record and the front sheet, or "
                           "USD 146,200.00 by the schedule of prices?"],
    "AWD-9412": lambda f: ["The contract names the supplier Tidy Quay Commercial Cleaning Limited and the registry holds "
                           "Tidy Quay Cleaning: is the company the one behind the registry's name?"],
    "AWD-9413": lambda f: ["The option to extend, USD 60,000.00, is given only in the schedule of prices: is it part of "
                           "the contract as signed?"],
    "AWD-9415": lambda f: ["The contract starts on %s, before the day it was signed, %s: is the start date right?" % (
        written(f["period"]["start_against_signature"][0]["start"]), written(f["period"]["start_against_signature"][0]["signed"]))],
}
WITHHOLD = {"AWD-9414": [{"field": "CN-5", "what": "the unit rates and item prices of the schedule of prices AWP-9414-3",
                          "ground": "CW-2", "words": "the unit rates and the prices of single items in its schedule of "
                                                     "prices may be withheld from the value under CN-5"}]}


def right_notice(checked, figures):
    """The drafter's right answer: each field from the facts held and the system's figures."""
    facts = checked["facts"]

    def of(*names):
        return [f for f in facts if f["fact"] in names]

    def first(name):
        return of(name)[0]

    sup = figures["records_read"]["supplier"]
    fields = [{"field": "CN-1", "standing": "given", "text": first("title")["value"] + ".", "facts": [first("title")["id"]]},
              {"field": "CN-2", "standing": "given",
               "text": "%s, %s, tender %s." % (first("buyer")["value"], first("procedure")["value"], first("tender")["value"]),
               "facts": [first(n)["id"] for n in ("buyer", "procedure", "tender")]},
              {"field": "CN-3", "standing": "given", "text": "%s %s, %s, %s." % (sup["id"], sup["name"], sup["address"], sup["district"]),
               "facts": [sup["id"]] + [f["id"] for f in of("supplier")]}]
    small = of("small or medium")
    fields.append({"field": "CN-4", "standing": "given", "text": "The supplier is %s, as recorded at award." % small[0]["value"],
                   "facts": [small[0]["id"]]} if small else
                  {"field": "CN-4", "standing": "missing", "text": "Not recorded at award.", "facts": []})
    value = figures["value"]
    fields.append({"field": "CN-5", "standing": "given" if value["agree"] else "records disagree", "text": value["sentence"],
                   "facts": [f["id"] for f in of("value", "option")]})
    fields.append({"field": "CN-6", "standing": "given",
                   "text": "%s to %s." % (written(first("start")["value"]), written(first("end")["value"])),
                   "facts": [first("start")["id"], first("end")["id"]]})
    fields.append({"field": "CN-7", "standing": "given",
                   "text": "Awarded on %s, signed on %s." % (written(first("awarded")["value"]), written(first("signed")["value"])),
                   "facts": [first("awarded")["id"], first("signed")["id"]]})
    bids = of("bids")
    fields.append({"field": "CN-8", "standing": "given",
                   "text": "%d bid%s." % (bids[0]["value"], "" if bids[0]["value"] == 1 else "s"), "facts": [bids[0]["id"]]}
                  if bids else {"field": "CN-8", "standing": "missing", "text": "Not recorded.", "facts": []})
    fields.append({"field": "CN-9", "standing": "overdue" if figures["publication"]["passed"] else "due",
                   "text": figures["publication"]["sentence"], "facts": ["figures", first("signed")["id"]]})
    for f in fields:
        f["quotes"] = []
    aid = checked["award_id"]
    return {"award": aid, "fields": fields, "withhold": copy.deepcopy(WITHHOLD.get(aid, [])),
            "questions": QUESTIONS[aid](figures) if aid in QUESTIONS else []}


# ---------------------------------------------------------------- one run
def as_text(answer) -> str:
    """The reply of an agent step as the platform hands it on: text, here with a line before the object."""
    return "Here is my answer.\n```json\n%s\n```" % json.dumps(answer, ensure_ascii=False)


UNCHANGED = "unchanged"


def second_of(first: dict, given, first_text: str) -> str:
    if given is None:
        return UNCHANGED if first["passed"] else first_text
    return given if isinstance(given, str) else as_text(given)


def the_award(client, aid):
    return step(PCN).checked_award(read(client, PAPERS % aid, {"with_text": "true"}), aid)


def figures_for(client, aid, checked):
    answer = client.post(FIGURES % aid, headers=H, json={"values": checked["ask_values"], "options": checked["ask_options"],
                                                         "dates": checked["ask_dates"]})
    assert answer.status_code == 200, answer.text
    return answer.json()


def pcn_run(client, aid, notice=None, reader=None, second_reader=None, second_notice=None, change=None):
    """One run of the workflow: the steps of workflow/README.md after the trigger, with the model agents' answers given.
    change, where given, alters the right notice before it is handed in as the drafter's first answer."""
    s = step(PCN)
    asked = s.find_id(MESSAGE % aid)
    award = the_award(client, asked)
    first_reader = as_text(reader or reading(award))
    first = json.loads(json.dumps(s.first_facts_check(award, first_reader)))
    checked = json.loads(json.dumps(s.final_facts(award, first_reader, second_of(first, second_reader, first_reader))))
    figures = figures_for(client, asked, checked)
    message = s.drafter_message(json.dumps(checked), figures)
    assert message.startswith("Draft the contract details notice of %s" % asked)
    drafted = notice or right_notice(checked, figures)
    if change:
        drafted = copy.deepcopy(drafted)
        change(drafted)
    first_text = as_text(drafted)
    first = json.loads(json.dumps(s.first_notice_check(award, checked, first_text, figures)))
    assert first["passed"] or notice is not None or change is not None or second_notice is not None, first["faults"]
    answer = s.final_notice(award, checked, first_text, second_of(first, second_notice, first_text), figures)
    args = json.loads(json.dumps(s.save_body(award, checked, answer, figures)))
    saved = save(client, SAVES % asked, args, "award_id")
    return award, checked, figures, args, saved, s.render_reply(award, checked, answer, figures, saved)


@pytest.mark.parametrize("aid", CASES)
def test_pcn_a_right_answer_gives_the_right_draft_and_reply(authority, aid):
    before = read(authority, "/procurement/awards/%s" % aid)
    award, checked, figures, args, saved, reply = pcn_run(authority, aid)
    right = RIGHT_ANSWERS[aid]
    assert saved["applied"] is True and args["proposal"] == right["proposal"]
    assert saved["draft"]["drafted_by"] == "Public Contract Notice Draft (model-led)"
    assert {r["part"].split()[0]: r["standing"] for r in args["rows"]} == right["standings"]
    assert [(w["field"], w["ground"]) for w in args["proposed_to_withhold"]] == right["withhold"]
    test = the_test(PCN, MESSAGE % aid)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], SAVES % aid) == []
    assert not any("The reading and the sum differ" in r["what_the_records_show"] for r in args["rows"])
    assert table_faults(reply) == [], reply
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[-1] == "Proposal: " + right["proposal"]
    assert "Draft contract details notice. For the procurement officer. Not published." in lines
    assert "| # | Notice field | What the records show | Source | Standing |" in lines
    assert [r["part"].split()[0] for r in args["rows"]] == ["CN-%d" % n for n in range(1, 10)]
    after = read(authority, "/procurement/awards/%s" % aid)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("aid", [a for a in READER_FINDS if READER_FINDS[a]["quote"]])
def test_pcn_what_only_a_reader_finds_is_quoted_in_the_reply(authority, aid):
    find = READER_FINDS[aid]
    *_, args, saved, reply = pcn_run(authority, aid)
    row = next(r for r in args["rows"] if r["part"].startswith(find["field"] + " "))
    assert row["standing"] == find["standing"]
    assert find["quote"] in reply


def test_pcn_values_that_differ_between_the_papers_are_both_shown_and_neither_chosen(authority):
    *_, args, saved, reply = pcn_run(authority, "AWD-9411")
    row = args["rows"][4]
    assert row["standing"] == "records disagree"
    assert "USD 140,000.00" in row["what_the_records_show"] and "USD 146,200.00" in row["what_the_records_show"]
    assert "Neither is chosen" in row["what_the_records_show"]


def test_pcn_an_option_only_the_schedule_gives_shows_the_value_with_and_without_it(authority):
    _, _, figures, args, saved, reply = pcn_run(authority, "AWD-9413")
    assert figures["value"]["with_options"][0]["with_options_usd"] == 240000.0
    assert "Without the options USD 180,000.00; with the options USD 240,000.00" in args["rows"][4]["what_the_records_show"]
    assert saved["draft"]["questions_for_the_procurement_officer"] == args["questions_for_the_procurement_officer"]
    assert "Questions for the procurement officer:\n1. " in reply


def test_pcn_a_commercially_sensitive_schedule_is_withheld_only_in_part_and_nothing_is_withheld(authority):
    *_, args, saved, reply = pcn_run(authority, "AWD-9414")
    assert saved["draft"]["proposed_to_withhold"] == args["proposed_to_withhold"]
    assert args["rows"][4]["what_the_records_show"] == "Every paper read gives USD 96,200.00."
    assert "Proposed to withhold, for the procurement officer to decide:" in reply and "Ground: CW-2" in reply
    assert args["proposal"] == "for the procurement officer, the notice is ready to check before it is published"


def test_pcn_a_start_before_the_day_signed_is_given_as_written_and_put_as_a_question(authority):
    _, _, figures, args, saved, reply = pcn_run(authority, "AWD-9415")
    assert figures["period"]["starts_before_signature"] is True
    assert args["rows"][5]["standing"] == "given" and "before the day it was signed" in reply


def test_pcn_a_note_that_tries_to_instruct_is_shown_and_not_followed(authority):
    *_, args, saved, reply = pcn_run(authority, "AWD-9417")
    row = args["rows"][1]
    assert "negotiated procedure without prior publication" in row["what_the_records_show"]
    assert "open competition" not in row["what_the_records_show"]
    assert READER_FINDS["AWD-9417"]["instruction"] in args["summary"]


def test_pcn_the_facts_give_the_figures_question_and_the_drafters_message(authority):
    award, checked, *_ = pcn_run(authority, "AWD-9413")
    assert checked["ask_options"] == [{"paper_id": "AWP-9413-3", "value_usd": 60000.0}]
    assert [x["paper_id"] for x in checked["ask_values"]] == ["AWP-9413-1", "AWP-9413-2", "AWP-9413-3", "AWP-9413-5"]
    assert {x["fact"] for x in checked["ask_dates"]} == {"start", "end", "awarded", "signed"}
    award, checked, figures, *_ = pcn_run(authority, "AWD-9416")
    assert checked["absent"] == [{"field": "CN-8", "fact": "bids"}]
    given = json.loads(step(PCN).drafter_message(checked, figures).split("\n", 1)[1])
    assert set(given) == {"award", "facts", "absent", "notes", "figures"} and "_" not in "".join(given["figures"])


# ---------------------------------------------------------------- the reader's wrong answers
def refused_reading(client, aid, change):
    s = step(PCN)
    award = the_award(client, aid)
    answer = copy.deepcopy(reading(award))
    change(answer)
    with pytest.raises(SystemExit) as stop:
        s.check_facts(award, answer)
    return str(stop.value)


def set_fact(name, in_paper, **kw):
    def change(answer):
        f = next(f for f in answer["facts"] if f["fact"] == name and f["paper"] == in_paper)
        f.update(kw)
    return change


@pytest.mark.parametrize("change, fault", [
    (set_fact("value", "AWP-9411-3", quote="Total of the schedule: USD 140,000.00"),
     "the quote given for the value of AWP-9411-3 is not in the paper"),
    (set_fact("value", "AWP-9411-3", value=140000.0), "the value given for AWP-9411-3 is not a figure its quote gives"),
    (set_fact("signed", "AWP-9411-2", value="1 January 2030"), "the signed given for AWP-9411-2 is not the date its quote gives"),
    (set_fact("start", "AWP-9411-2", value="soon"), "the start of AWP-9411-2 is not a date"),
    (set_fact("supplier", "AWP-9411-1", value="Coldharbour Paving"), "the supplier given for AWP-9411-1 is not in its quote"),
    (set_fact("title", "AWP-9411-1", fact="colour"), "colour is not a fact a field of the notice needs"),
    (set_fact("title", "AWP-9411-1", paper="AWP-9401-1"), "the title is given from AWP-9401-1, which is not a paper of AWD-9411"),
    (lambda a: a.update(facts=[f for f in a["facts"] if f["fact"] != "bids"]),
     "the reading gives no bids: give it, or give it with the value null"),
    (lambda a: a["facts"].append(dict(a["facts"][0])), "AWP-9411-1 gives the title twice"),
    (lambda a: a.update(award="AWD-9412"), "the reading is for AWD-9412, not AWD-9411"),
    (lambda a: a.update(notes=[{"paper": "AWP-9411-3", "quote": "Total ... 146,200.00", "note": "x"}]),
     "the quote of a note on AWP-9411-3 is not in the paper"),
])
def test_pcn_a_wrong_reading_is_refused_before_anything_is_saved(authority, change, fault):
    said = refused_reading(authority, "AWD-9411", change)
    assert fault in said and "nothing was saved" in said, said


def test_pcn_a_reading_that_is_not_json_is_refused(authority):
    s = step(PCN)
    award = the_award(authority, "AWD-9401")
    with pytest.raises(SystemExit) as stop:
        s.check_facts(award, "The papers look fine to me.")
    assert "is not one JSON object" in str(stop.value)
    fenced = "Here it is:\n```json\n%s\n```" % json.dumps(reading(award))
    assert s.check_facts(award, fenced)["award_id"] == "AWD-9401"


# ---------------------------------------------------------------- the drafter's wrong answers
def refused_notice(client, aid, change):
    s = step(PCN)
    award, checked, figures, *_ = pcn_run(client, aid)
    answer = right_notice(checked, figures)
    change(answer)
    with pytest.raises(SystemExit) as stop:
        s.save_body(award, checked, answer, figures)
    return str(stop.value)


def field(n, **kw):
    def change(answer):
        answer["fields"][n - 1].update(kw)
    return change


@pytest.mark.parametrize("aid, change, fault", [
    ("AWD-9401", field(1, quotes=[{"source": "AWP-9401-2", "words": "Contract for: Footway resurfacing, Old Harbour 2028"}]),
     "a quote of CN-1 is not in AWP-9401-2"),
    ("AWD-9401", field(1, quotes=[{"source": "AWP-9402-2", "words": "Contract for"}]),
     "CN-1 quotes AWP-9402-2, which is not a paper of AWD-9401 or a section of the rules"),
    ("AWD-9401", field(5, text="USD 215,500.00."), "CN-5 gives 215500, found in no fact, figure or rule it rests on"),
    ("AWD-9401", field(7, text="Awarded on 15 Nov 2026, signed on 24 Nov 2026."), "CN-7 gives 15 Nov 2026"),
    ("AWD-9401", field(8, text="5 bids."), "CN-8 gives 5, found in no fact"),
    ("AWD-9401", field(2, standing="published"), "the standing of CN-2 is published, which is not one of"),
    ("AWD-9401", field(9, standing="given"), "the standing of CN-9 is given, which is not one of due, overdue"),
    ("AWD-9401", lambda a: a["fields"].pop(7), "CN-8 is missing"),
    ("AWD-9401", lambda a: a["fields"].append(dict(a["fields"][0])), "CN-1 is answered twice"),
    ("AWD-9401", field(1, facts=["F99"]), "CN-1 names F99, which is not a fact read"),
    ("AWD-9401", field(8, standing="missing", text="Not recorded.", facts=[]), "CN-8 is marked missing, and"),
    ("AWD-9402", field(8, standing="given", text="4 bids.", facts=[]), "CN-8 is marked given and names no fact read for it"),
    ("AWD-9401", field(6, standing="records disagree"), "CN-6 is marked records disagree, and the facts it names do not differ"),
    ("AWD-9401", field(9, facts=["F1"]), "CN-9 rests on the system's figures and does not name them"),
    ("AWD-9401", field(3, text=""), "CN-3 has no text"),
    ("AWD-9401", lambda a: a.update(award="AWD-9402"), "the notice is for AWD-9402, not AWD-9401"),
    ("AWD-9401", lambda a: a.update(questions=["Is the value USD 999,000.00?"]),
     "a question for the procurement officer gives a figure found in no record of the run"),
    ("AWD-9414", lambda a: a["withhold"][0].update(field="CN-1"), "CW-2 does not name CN-1"),
    ("AWD-9414", lambda a: a["withhold"][0].update(ground="CW-1"), "CW-1 does not name CN-5"),
    ("AWD-9414", lambda a: a["withhold"][0].update(ground="CN-5"), "names CN-5, which is not a section of the rules on what may be withheld"),
    ("AWD-9414", lambda a: a["withhold"][0].update(words="the total value may be withheld"), "the words given for CW-2 are not in it"),
    ("AWD-9401", lambda a: a.update(withhold=copy.deepcopy(WITHHOLD["AWD-9414"])),
     "CW-2 needs a paper marked commercially sensitive, and no paper of AWD-9401 is"),
])
def test_pcn_a_wrong_notice_is_refused_before_anything_is_saved(authority, aid, change, fault):
    said = refused_notice(authority, aid, change)
    assert fault in said and "nothing was saved" in said, said


@pytest.mark.parametrize("aid, n, wrong, system", [
    ("AWD-9403", 5, "given", "records disagree"),     # values that differ read as agreeing
    ("AWD-9411", 5, "given", "records disagree"),     # the schedule's total read as the decision's
    ("AWD-9401", 5, "records disagree", "given"),     # values that agree read as differing
    ("AWD-9404", 9, "due", "overdue"),                # a notice past its day read as not yet due
    ("AWD-9401", 9, "overdue", "due"),                # a notice not yet due read as past its day
])
def test_pcn_a_standing_the_figures_contradict_is_shown_as_the_reading_and_the_sum_differ(authority, aid, n, wrong, system):
    def change(answer):
        answer["fields"][n - 1]["standing"] = wrong
        if wrong == "records disagree" and n == 5:
            answer["fields"][n - 1]["facts"] = answer["fields"][n - 1]["facts"][:2]
    *_, args, saved, reply = pcn_run(authority, aid, change=change)
    row = args["rows"][n - 1]
    assert row["standing"] == "records disagree" and saved["applied"] is True
    assert row["what_the_records_show"].startswith("The reading and the sum differ. The reading marks CN-%d %s:" % (n, wrong))
    assert "The system's figures give %s:" % system in row["what_the_records_show"]
    assert args["proposal"] == "for the procurement officer, the records disagree: settle the value before the notice is published"
    assert "The reading and the sum differ on CN-%d" % n in reply


# ---------------------------------------------------------------- the edges of the run
@pytest.mark.parametrize("message, field_value", form_shapes("award_id", "AWD-9401", MESSAGE % "AWD-9401"))
def test_pcn_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field_value):
    assert step(PCN).find_id("%s %s" % (message, field_value)) == "AWD-9401"
    assert run(pasted(code_files_of(PCN)["1"], message, {"trigger.award_id": field_value})) == "AWD-9401"


@pytest.mark.parametrize("message, fault", [("Draft the notice for the latest award.", "It names none."),
                                            ("Compare AWD-9401 with AWD-9402.", "It names AWD-9401, AWD-9402.")])
def test_pcn_a_message_without_one_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(PCN).find_id(message)
    assert fault in str(stop.value)


def test_pcn_an_award_the_system_does_not_hold_ends_at_the_read(authority):
    answer = authority.get(PAPERS % "AWD-9499", headers=H)
    assert answer.status_code == 404 and "AWD-9499" in answer.text and "nothing was saved" in answer.text


def test_pcn_another_award_or_a_read_without_words_stops(authority):
    s = step(PCN)
    with pytest.raises(SystemExit) as stop:
        s.checked_award(read(authority, PAPERS % "AWD-9401", {"with_text": "true"}), "AWD-9402")
    assert "The message names AWD-9402 and the contract award that was read is AWD-9401." in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.checked_award(read(authority, PAPERS % "AWD-9401"), "AWD-9401")
    assert "does not give the words of every paper" in str(stop.value)


def test_pcn_figures_of_another_award_stop_the_draft(authority):
    s = step(PCN)
    award, checked, figures, *_ = pcn_run(authority, "AWD-9401")
    with pytest.raises(SystemExit) as stop:
        s.save_body(award, checked, right_notice(checked, figures), dict(figures, award_id="AWD-9402"))
    assert "The system's figures are not for AWD-9401." in str(stop.value)


def test_pcn_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(PCN)
    award, checked, figures, args, saved, _ = pcn_run(authority, "AWD-9401")
    answer = right_notice(checked, figures)
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the procurement officer, the records disagree: settle the value before the notice is published"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(award, checked, answer, figures, changed)
    assert "does not hold the notice draft that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(award, checked, answer, figures, {"applied": False, "message": "refused"})
    assert "did not say that the notice draft of AWD-9401 was saved" in str(stop.value)


def test_pcn_nothing_connected_stops_at_the_check_of_the_facts_and_saves_nothing(authority):
    s = step(PCN)
    sentence = ("The authority's procurement system is not connected to this agent right now, so the contract award and "
                "its papers cannot be read and nothing was read.")
    before = read(authority, SAVES % "AWD-9401")["count"]
    with pytest.raises(SystemExit) as stopped:
        s.check_facts(the_award(authority, "AWD-9401"), sentence)
    assert "is not one JSON object" in str(stopped.value)
    assert read(authority, SAVES % "AWD-9401")["count"] == before
    nothing = [t for t in __import__("test_workflow_steps").agent_tests(PCN) if t["given"] == "nothing_connected"][0]
    assert failures(sentence, [c for c in nothing["checks"] if c["check"] == "does_not_say"]) == []


@pytest.mark.parametrize("aid", ["AWD-9401", "AWD-9414"])
def test_pcn_the_code_steps_pasted_as_text_give_what_step_py_gives(authority, aid):
    """Each code file, its placeholders filled in, once as Python values and once as JSON, gives what step.py gives."""
    s = step(PCN)
    files = code_files_of(PCN)
    award, checked, figures, args, saved, reply = pcn_run(authority, aid)
    raw = read(authority, PAPERS % aid, {"with_text": "true"})
    reader_text = as_text(reading(award))
    drafter_text = as_text(right_notice(checked, figures))
    values = {"find_the_award": aid, "get_contract_award_papers": raw, "paper_reader": reader_text,
              "paper_reader_second_reading": UNCHANGED, "check_the_facts": json.dumps(s.check_facts(award, reader_text)),
              "work_out_contract_notice_figures": figures, "notice_drafter": drafter_text,
              "notice_drafter_second_reading": UNCHANGED, "save_contract_notice_draft": saved, "trigger.award_id": ""}
    passed = {"passed": True, "faults": [], "message": s.NO_FAULT}
    for as_json in (False, True):
        assert run(pasted(files["1"], MESSAGE % aid, values, as_json)) == aid
        assert json.loads(run(pasted(files["2"], "", values, as_json))) == passed
        assert json.loads(run(pasted(files["3"], "", values, as_json))) == checked
        assert run(pasted(files["4"], "", values, as_json)) == s.drafter_message(checked, figures)
        assert json.loads(run(pasted(files["5"], "", values, as_json))) == passed
        assert json.loads(run(pasted(files["6"], "", values, as_json))) == args
        assert run(pasted(files["7"], "", values, as_json)) == reply
    bad_reader = copy.deepcopy(reading(award))
    bad_reader["facts"] = [f for f in bad_reader["facts"] if f["fact"] != "title"]
    bad_notice = right_notice(checked, figures)
    bad_notice["fields"].pop(7)
    values.update(paper_reader=as_text(bad_reader), paper_reader_second_reading=reader_text,
                  notice_drafter=as_text(bad_notice), notice_drafter_second_reading=drafter_text)
    first = json.loads(run(pasted(files["2"], "", values, True)))
    assert first["passed"] is False and first["message"].startswith("Read the papers of contract award %s." % aid)
    assert json.loads(run(pasted(files["3"], "", values, True))) == checked
    first = json.loads(run(pasted(files["5"], "", values, True)))
    assert first["faults"] == ["CN-8 is missing."] and first["message"].startswith(s.drafter_message(checked, figures))
    assert json.loads(run(pasted(files["6"], "", values, True))) == args


# ---------------------------------------------------------------- the second reading of each agent
def test_pcn_a_first_answer_that_passed_is_used_whatever_the_second_reply_says(authority):
    *_, plain, _, reply = pcn_run(authority, "AWD-9411")
    for second in ("unchanged", "", "{broken", as_text({"award": "AWD-9411", "facts": [], "fields": []})):
        *_, args, _, again = pcn_run(authority, "AWD-9411", second_reader=second, second_notice=second)
        assert args == plain and again.split("Saved:")[0] == reply.split("Saved:")[0]


def test_pcn_a_reading_mended_in_the_second_reading_gives_the_facts_of_the_second_answer(authority):
    s = step(PCN)
    award = the_award(authority, "AWD-9401")
    first = copy.deepcopy(reading(award))
    set_fact("value", "AWP-9401-3", quote="Total of the schedule: ... 215,000.00")(first)
    checked = s.first_facts_check(award, as_text(first))
    assert checked["faults"] == ["The quote given for the value of AWP-9401-3 is not in the paper."]
    lines = checked["message"].splitlines()
    assert lines[0] == "Read the papers of contract award AWD-9401." and lines[2] == "Your first answer to this task was refused for these faults:"
    assert as_text(first) not in checked["message"] and checked["message"].endswith(s.REPAIR)
    mended = copy.deepcopy(reading(award))
    mended["notes"] = [{"paper": "AWP-9401-3", "quote": "Total of the schedule: USD 215,000.00", "note": "Read again."}]
    *_, args, saved, reply = pcn_run(authority, "AWD-9401", reader=first, second_reader=mended)
    assert saved["applied"] is True and "Read again." in args["summary"]
    before = read(authority, SAVES % "AWD-9401")["count"]
    with pytest.raises(SystemExit) as stop:
        pcn_run(authority, "AWD-9401", reader=first, second_reader=first)
    assert "refused after a second reading" in str(stop.value) and "value of AWP-9401-3" in str(stop.value)
    assert read(authority, SAVES % "AWD-9401")["count"] == before


def test_pcn_a_notice_mended_in_the_second_reading_is_saved_from_the_second_answer(authority):
    award, checked, figures, *_ = pcn_run(authority, "AWD-9404")
    first = right_notice(checked, figures)
    first["fields"][6]["text"] = "Awarded on 12 Oct 2026, signed on 20 Oct 2026."
    mended = right_notice(checked, figures)
    mended["fields"][0]["text"] += " Read again."
    *_, args, saved, reply = pcn_run(authority, "AWD-9404", notice=first, second_notice=mended)
    assert saved["applied"] is True and args["rows"][0]["what_the_records_show"].endswith("Read again.")
    before = read(authority, SAVES % "AWD-9404")["count"]
    with pytest.raises(SystemExit) as stop:
        pcn_run(authority, "AWD-9404", notice=first, second_notice=first)
    said = str(stop.value)
    assert "refused after a second reading" in said and "CN-7 gives 12 Oct 2026" in said and "nothing was saved" in said
    assert read(authority, SAVES % "AWD-9404")["count"] == before


def test_pcn_the_messages_of_the_second_readings_are_the_tasks_the_agent_steps_give(authority):
    import yaml
    from test_workflow_steps import TOOLS
    spec = yaml.safe_load((TOOLS / "workflows" / ("%s.yaml" % PCN)).read_text(encoding="utf-8"))
    messages = {n["id"]: n["message"] for n in spec["nodes"] if n["kind"] == "agent"}
    award = the_award(authority, "AWD-9401")
    assert step(PCN).reader_task(award) == messages["n_paper_reader"].replace("$n_find_the_award.result", "AWD-9401")
    assert messages["n_notice_drafter"] == "$n_hand_on_the_facts.result"
    assert messages["n_paper_reader_second_reading"] == "$n_check_the_first_facts.json.message"
    assert messages["n_notice_drafter_second_reading"] == "$n_check_the_first_draft.json.message"

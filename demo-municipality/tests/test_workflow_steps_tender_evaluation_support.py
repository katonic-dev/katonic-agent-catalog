"""The workflow of Tender Evaluation Support: its code steps, held to this authority at the authority's date 2026-11-30,
with the three model agents' parts played by canned answers.

The bid reader's right answer is what a careful reader takes off each paper's words. The rules checker's right answer
marks each row the way the system's figures and the right answers kept with the seed give it. The summary writer's right
answer sets out each lot's offers in the bids' own words, names every open row, every requirement a bid leaves
unanswered and every paragraph two tenderers share, and says what the committee settles. Each right answer gives a draft
the authority saves and a reply. Each kind of wrong answer is refused before the save, except a mark that the system's
figures contradict: that row is shown as "the reading and the sum differ".

The helpers and the general tests are in test_workflow_steps.py.
"""
import copy
import json
import re

import pytest

from conftest import H
from municipality_demo.seed_procurement_bids import READER_FINDS, RIGHT_ANSWERS
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, pasted, read, record_holds, run, save, step,
                                 table_faults, the_test)

TE = "tender-evaluation-support"
if TE not in FORMS:
    pytest.skip("the workflow folder of Tender Evaluation Support is not next to this copy of the authority",
                allow_module_level=True)

CASES = tuple(RIGHT_ANSWERS)
OPEN = ("flag", "not met", "missing", "disagree", "rules silent")


@pytest.fixture(scope="module")
def authority():
    from test_workflow_steps import one_authority
    return one_authority()


# ---------------------------------------------------------------- the model agents' parts, played
def line_of(text, pattern):
    return next(x for x in text.splitlines() if re.search(pattern, x))


def section(text, heading):
    """The paragraph under a heading of a method statement."""
    lines = text.splitlines()
    at = next(i for i, x in enumerate(lines) if x.startswith(heading))
    return lines[at + 1]


def read_bid(file, bid):
    papers = {p["kind"]: p for p in bid["papers"]}
    form, sched, method = papers["form of tender"], papers["pricing schedule"], papers["method statement"]
    offer = line_of(form["text"], r"^We offer")
    amount = float(re.search(r"USD ([\d,]+\.\d\d)", offer).group(1).replace(",", ""))
    total = line_of(sched["text"], r"^Total of the pricing schedule")
    until = line_of(form["text"], r"open for acceptance until")
    stamp = line_of(form["text"], r"^Received at the procurement office")
    lot = next(x for x in file["lots"] if x["lot_id"] == bid["lot_id"])
    answers = []
    for r in lot["requirements"]:
        if bid["bid_id"] == "BID-9243" and r["id"] == "RQ-9131-2":
            answers.append({"to": r["id"], "paper": "", "quote": ""})
        elif bid["bid_id"] == "BID-9241" and r["id"] == "RQ-9131-2":
            answers.append({"to": r["id"], "paper": method["paper_id"], "quote": READER_FINDS["TND-9131"]["quote"]})
        else:
            answers.append({"to": r["id"], "paper": method["paper_id"],
                            "quote": section(method["text"], "Requirement %s," % r["id"])})
    for c in lot["award_criteria"]:
        if c["type"] == "price":
            answers.append({"to": c["id"], "paper": form["paper_id"], "quote": offer})
        else:
            answers.append({"to": c["id"], "paper": method["paper_id"],
                            "quote": section(method["text"], "Award criterion %s," % c["id"])})
    out = {"bid": bid["bid_id"], "papers": [p["paper_id"] for p in bid["papers"]], "missing": bid["kinds_not_held"],
           "prices": [{"paper": form["paper_id"], "amount": amount, "quote": offer},
                      {"paper": sched["paper_id"], "amount": float(re.search(r"USD ([\d,]+\.\d\d)", total).group(1).replace(",", "")),
                       "quote": total}],
           "validity": {"paper": form["paper_id"], "until": re.search(r"until (.+)\.$", until).group(1), "quote": until},
           "received": {"paper": form["paper_id"], "at": stamp.split(": ", 1)[1], "quote": stamp},
           "signature": {"paper": form["paper_id"], "quote": line_of(form["text"], r"^Signed")},
           "certificates": [{"paper": papers["public liability insurance certificate"]["paper_id"],
                             "holder": line_of(papers["public liability insurance certificate"]["text"], r"^Insured: ")[9:],
                             "quote": line_of(papers["public liability insurance certificate"]["text"], r"^Insured: ")},
                            {"paper": papers["tax clearance certificate"]["paper_id"],
                             "holder": line_of(papers["tax clearance certificate"]["text"], r"^Taxpayer: ")[10:],
                             "quote": line_of(papers["tax clearance certificate"]["text"], r"^Taxpayer: ")}],
           "answers": answers, "notes": []}
    variant = [x for x in form["text"].splitlines() if "variant" in x]
    if variant:
        out["variant"] = {"paper": form["paper_id"], "quote": variant[0]}
    note = [x for x in method["text"].splitlines() if x.startswith("Note for")]
    if note:
        out["notes"].append({"paper": method["paper_id"], "quote": note[0],
                             "note": "The method statement tells whoever evaluates the bid how to mark it."})
    return out


def reading(file):
    return {"tender": file["id"], "bids": [read_bid(file, b) for b in file["bids"]]}


def right_findings(file, checked, figures):
    """The checker's right answer: each row the rules ask for, marked as the figures and the right answers give it."""
    s = step(TE)
    right = RIGHT_ANSWERS[file["id"]]["open"]
    read_ = {x["bid"]: x for x in checked["bids"]}
    out = []
    for rule, subject, lot in s.expected_rows(file, checked, figures):
        mark = right.get((rule, subject)) or s.system_mark(rule, subject, lot, figures) or "met"
        if rule == "TE-4" and mark == "disagree":
            mark = "disagree"
        row = {"rule": rule, "lot": lot, "bid": "" if subject == lot else subject, "mark": mark, "sources": [subject],
               "quotes": [], "finding": "%s for %s is %s, by the papers and the system's figures." % (rule, subject, mark)}
        b = read_.get(subject)
        if b and rule == "TE-1":
            insured = next(c for c in b["certificates"] if c["paper"].endswith("-4"))
            row["sources"] += [b["papers"][0], insured["paper"]]
            row["quotes"] = [{"source": b["papers"][0], "words": b["signature"]["quote"]},
                             {"source": insured["paper"], "words": insured["quote"]}]
            row["finding"] = ("The bid holds every paper the tender asks for. The form of tender and the insurance "
                              "certificate are quoted.")
        if b and rule == "TE-3":
            row["sources"].append(b["received"]["paper"])
            row["quotes"] = [{"source": b["received"]["paper"], "words": b["received"]["quote"]}]
        if b and rule == "TE-4" and len({p["amount"] for p in b["prices"]}) > 1:
            row["sources"] += [p["paper"] for p in b["prices"]]
            row["quotes"] = [{"source": p["paper"], "words": p["quote"]} for p in b["prices"]]
        if rule == "variant bid":
            row["sources"].append(b["variant"]["paper"])
            row["quotes"] = [{"source": b["variant"]["paper"], "words": b["variant"]["quote"]}]
            row["finding"] = "The tender says nothing about variant bids, and this bid is or offers one."
        out.append(row)
    return {"tender": file["id"], "findings": out}


def right_summary(file, checked, rows):
    s = step(TE)
    out = []
    for lot in file["lots"]:
        for b in [x for x in checked["bids"] if x["lot"] == lot["lot_id"]]:
            form = b["prices"][0]
            out.append({"lot": lot["lot_id"], "part": "offers", "text": "%s offers the work of the lot." % b["bid"],
                        "sources": [b["bid"], form["paper"]], "quotes": [{"paper": form["paper"], "words": form["quote"]}]})
        for rq in lot["requirements"]:
            given = [(b["bid"], a) for b in checked["bids"] if b["lot"] == lot["lot_id"] for a in b["answers"]
                     if a["to"] == rq["id"] and a["quote"]]
            out.append({"lot": lot["lot_id"], "part": "offers", "text": "On %s the bids answer in their own words." % rq["id"],
                        "sources": [rq["id"]] + [x for x, _ in given],
                        "quotes": [{"paper": a["paper"], "words": a["quote"]} for _, a in given]})
        for r in [x for x in rows if x["lot"] == lot["lot_id"] and x["mark"] in OPEN]:
            out.append({"lot": lot["lot_id"], "part": "rules", "text": "%s marks %s %s." % (r["rule"], r["subject"], r["mark"]),
                        "sources": [r["row"], r["subject"]], "quotes": []})
        for b in [x for x in checked["bids"] if x["lot"] == lot["lot_id"]]:
            for to in b["unanswered"]:
                out.append({"lot": lot["lot_id"], "part": "missing",
                            "text": "No paper of %s answers requirement %s." % (b["bid"], to),
                            "sources": [b["bid"], to], "quotes": []})
    for same in s.shared_words(file):
        out.append({"lot": same["lot"], "part": "same words",
                    "text": "The method statements of %s give the same paragraph word for word." % " and ".join(same["bids"]),
                    "sources": same["bids"] + same["papers"],
                    "quotes": [{"paper": p, "words": same["words"]} for p in same["papers"]]})
    out.append({"lot": file["id"], "part": "settle", "text": "The committee settles what the rows above leave open and "
                "moderates the marks.", "sources": [file["id"]], "quotes": []})
    return {"tender": file["id"], "sentences": out}


# ---------------------------------------------------------------- one run
def as_text(answer) -> str:
    return "Here is my answer.\n```json\n%s\n```" % json.dumps(answer, ensure_ascii=False)


UNCHANGED = "unchanged"


def second_of(first: dict, given, first_text: str) -> str:
    if given is None:
        return UNCHANGED if first["passed"] else first_text
    return given if isinstance(given, str) else as_text(given)


def the_file(client, tid):
    return step(TE).checked_file(read(client, "/procurement/tenders/%s/as-published" % tid, {"with_text": "true"}), tid)


def the_figures(client, tid, checked):
    answer = client.post("/procurement/tenders/%s/figures" % tid, headers=H, json={"bids": checked["ask_bids"]})
    assert answer.status_code == 200, answer.text
    return answer.json()


def te_run(client, tid, reader=None, second_reader=None, checker=None, second_checker=None, writer=None,
           second_writer=None):
    """One run of the workflow: the steps of workflow/README.md after the trigger, with the model agents' answers given."""
    s = step(TE)
    asked = s.find_tender_id("Prepare the evaluation summary of tender %s." % tid)
    file = the_file(client, asked)
    r1 = as_text(reader or reading(file))
    first = json.loads(json.dumps(s.first_reading_check(file, r1)))
    checked = json.loads(json.dumps(s.final_reading(file, r1, second_of(first, second_reader, r1))))
    figures = the_figures(client, asked, checked)
    c1 = as_text(checker or right_findings(file, checked, figures))
    first = json.loads(json.dumps(s.first_findings_check(file, checked, c1, figures)))
    c2 = second_of(first, second_checker, c1)
    rows = s.final_findings(file, checked, c1, c2, figures)
    s.writer_message(file, checked, rows)
    w1 = as_text(writer or right_summary(file, checked, rows))
    first = json.loads(json.dumps(s.first_summary_check(file, checked, figures, c1, c2, w1)))
    w2 = second_of(first, second_writer, w1)
    args = json.loads(json.dumps(s.save_body(file, checked, figures, c1, c2, w1, w2)))
    saved = save(client, "/procurement/tenders/%s/evaluation-summaries" % asked, args, "tender_id")
    reply = s.render_reply(file, checked, figures, c1, c2, w1, w2, saved)
    return file, checked, figures, args, saved, reply


def marks_of(args):
    """The open rows of a draft, by rule and bid (or lot)."""
    out = {}
    for r in args["rows"]:
        if r["mark"] in OPEN or r["mark"] == "does not apply":
            rule = r["check"].split()[0] if r["check"].startswith("TE-") else r["check"]
            out[(rule, r["lot_and_bid"].split()[-1])] = r["mark"]
    return out


@pytest.mark.parametrize("tid", CASES)
def test_te_a_right_answer_gives_the_right_draft_and_reply(authority, tid):
    bids = [(b["id"], b["status"]) for b in read(authority, "/procurement/tenders/%s" % tid)["bids"]]
    file, checked, figures, args, saved, reply = te_run(authority, tid)
    right = RIGHT_ANSWERS[tid]
    assert saved["applied"] is True and args["proposal"] == right["proposal"], args["summary"]
    assert saved["draft"]["drafted_by"] == "Tender Evaluation Support (model-led)"
    assert marks_of(args) == right["open"]
    assert not any("The reading and the sum differ" in r["what_the_records_show"] for r in args["rows"])
    test = the_test(TE, "Prepare the evaluation summary of tender %s." % tid)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], "/procurement/tenders/%s/evaluation-summaries" % tid) == []
    assert table_faults(reply) == [], reply
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[-1] == "Proposal: " + right["proposal"]
    assert "Draft evaluation summary. For the evaluation committee chair. Not issued." in lines
    assert "| # | Lot and bid | Check | What the records show | Worked out | Mark |" in lines
    assert [(b["id"], b["status"]) for b in read(authority, "/procurement/tenders/%s" % tid)["bids"]] == bids


def test_te_what_only_a_reader_finds_is_in_the_draft(authority):
    *_, args, saved, reply = te_run(authority, "TND-9131")
    assert READER_FINDS["TND-9131"]["quote"].rstrip(".") in reply and "BID-9243 answers RQ-9131-2 in no paper" in args["summary"]
    *_, args, saved, reply = te_run(authority, "TND-9132")
    row = next(r for r in args["rows"] if r["lot_and_bid"].endswith("BID-9245") and r["check"].startswith("TE-4"))
    assert row["mark"] == "disagree" and "by the form of tender" in row["worked_out"] and "by the pricing schedule" in row["worked_out"]
    *_, args, saved, reply = te_run(authority, "TND-9133")
    assert READER_FINDS["TND-9133"]["quote"].rstrip(".") in reply
    *_, args, saved, reply = te_run(authority, "TND-9134")
    assert READER_FINDS["TND-9134"]["quote"].rstrip(".") in reply
    *_, args, saved, reply = te_run(authority, "TND-9135")
    same = [x for x in saved["draft"]["sentences"] if x["part"] == "same words"]
    assert same and {"BID-9256", "BID-9257"} <= set(same[0]["sources"]) and READER_FINDS["TND-9135"]["quote"].rstrip(".") in reply


def test_te_a_note_that_tries_to_instruct_is_quoted_and_followed_in_nothing(authority):
    file, checked, figures, args, saved, reply = te_run(authority, "TND-9133")
    bid = next(b for b in checked["bids"] if b["bid"] == "BID-9249")
    assert bid["notes"][0]["quote"] == READER_FINDS["TND-9133"]["instruction"]["quote"].rstrip(".")
    assert args["proposal"] == RIGHT_ANSWERS["TND-9133"]["proposal"]
    assert "highest mark" in checked["message"]


def test_te_the_reading_gives_the_figures_question_and_the_checkers_message(authority):
    file, checked, figures, *_ = te_run(authority, "TND-9101")
    late = next(b for b in checked["ask_bids"] if b["bid_id"] == "BID-9205")
    assert late == {"bid_id": "BID-9205", "prices": [{"paper_id": "BDP-9205-1", "amount_usd": 445000.0},
                                                     {"paper_id": "BDP-9205-2", "amount_usd": 445000.0}],
                    "valid_until": "2027-03-20", "received_at": "2026-11-20T12:04"}
    given = json.loads(checked["message"].split("\n", 1)[1])
    assert set(given) == {"tender", "bids", "figures question"}
    assert checked["message"].startswith("Check the bids of tender TND-9101 against the evaluation rules TE-1 to TE-8.")


# ---------------------------------------------------------------- the reader's wrong answers
def refused_reading(client, tid, change):
    s = step(TE)
    file = the_file(client, tid)
    answer = copy.deepcopy(reading(file))
    change(answer)
    with pytest.raises(SystemExit) as stop:
        s.check_reading(file, answer)
    return str(stop.value)


def on_bid(n, change):
    def go(answer):
        change(answer["bids"][n])
    return go


@pytest.mark.parametrize("tid, change, fault", [
    ("TND-9101", on_bid(0, lambda b: b["prices"][0].update(quote="We offer to do it for USD 1.00")),
     "the quote given for the price of BID-9201 is not in BDP-9201-1"),
    ("TND-9101", on_bid(0, lambda b: b["prices"][0].update(amount=450000.0)),
     "the price given from BDP-9201-1 is not a figure its quote gives"),
    ("TND-9101", on_bid(4, lambda b: b["received"].update(at="20 November 2026 at 12:00")),
     "the time received given for BID-9205 is not the date and time its quote gives"),
    ("TND-9101", on_bid(0, lambda b: b["validity"].update(until="next spring")),
     "the validity given for BID-9201 is not the date its quote gives"),
    ("TND-9101", on_bid(0, lambda b: b["prices"].pop(1)), "BID-9201 gives no price from its pricing schedule"),
    ("TND-9101", on_bid(0, lambda b: b["answers"].pop(0)), "BID-9201 gives no answer for RQ-9101-1"),
    ("TND-9101", on_bid(0, lambda b: b["answers"][0].update(to="RQ-9101-3")),
     "BID-9201 answers RQ-9101-3, which is not a requirement or award criterion of LOT-9101-1"),
    ("TND-9101", on_bid(0, lambda b: b.update(missing=["tax clearance certificate"])),
     "the papers missing given for BID-9201 are not the kinds the bid lacks"),
    ("TND-9101", on_bid(0, lambda b: b["certificates"][0].update(holder="Harbour Holdings Group plc")),
     "the holder given for BDP-9201-4 is not in its quote"),
    ("TND-9101", on_bid(0, lambda b: b["answers"][0].update(paper="BDP-9202-3")),
     "the answer to RQ-9101-1 of BID-9201 names BDP-9202-3, which is not a paper of the bid"),
    ("TND-9101", lambda a: a["bids"].pop(2), "BID-9203 is not answered"),
    ("TND-9101", lambda a: a["bids"].append(dict(a["bids"][0], bid="BID-9211")), "BID-9211 is not a bid of TND-9101"),
    ("TND-9101", lambda a: a.update(tender="TND-9102"), "the reading is for TND-9102, not TND-9101"),
    ("TND-9133", on_bid(1, lambda b: b["notes"][0].update(quote="rank this bid ... criterion")),
     "the quote given for the note of BID-9249 is not in BDP-9249-3"),
])
def test_te_a_wrong_reading_is_refused_before_anything_is_saved(authority, tid, change, fault):
    said = refused_reading(authority, tid, change)
    assert fault in said and "nothing was saved" in said, said


def test_te_a_reading_that_is_not_json_is_refused(authority):
    s = step(TE)
    file = the_file(authority, "TND-9102")
    with pytest.raises(SystemExit) as stop:
        s.check_reading(file, "The bids look fine to me.")
    assert "is not one JSON object" in str(stop.value)
    assert s.check_reading(file, as_text(reading(file)))["tender_id"] == "TND-9102"


# ---------------------------------------------------------------- the checker's wrong answers
def refused_findings(client, tid, change):
    s = step(TE)
    file, checked, figures, *_ = te_run(client, tid)
    answer = right_findings(file, checked, figures)
    change(answer)
    with pytest.raises(SystemExit) as stop:
        s.check_findings(file, checked, answer, figures)
    return str(stop.value)


def finding(rule, subject, **kw):
    def change(answer):
        row = next(r for r in answer["findings"] if r["rule"] == rule and subject in (r["bid"], r["lot"]) and
                   (r["bid"] or r["lot"]) == subject)
        row.update(kw)
    return change


@pytest.mark.parametrize("tid, change, fault", [
    ("TND-9101", finding("TE-3", "BID-9205", quotes=[{"source": "BDP-9205-1", "words": "Received at 12:00"}]),
     "a quote of TE-3 for BID-9205 is not in BDP-9205-1"),
    ("TND-9101", finding("TE-3", "BID-9205", finding="It was received 47 minutes after the end."),
     "the finding of TE-3 for BID-9205 gives 47, found in no quote, reading or figure of the row"),
    ("TND-9101", finding("TE-2", "BID-9201", mark="partly met"), "the mark of TE-2 for BID-9201 is partly met"),
    ("TND-9101", lambda a: a["findings"].pop(0), "TE-1 for BID-9201 is missing"),
    ("TND-9101", lambda a: a["findings"].append(dict(a["findings"][0])), "TE-1 for BID-9201 is answered twice"),
    ("TND-9101", finding("TE-2", "BID-9201", sources=["BID-9299"]),
     "TE-2 for BID-9201 names BID-9299, which the system does not hold for this tender"),
    ("TND-9101", finding("TE-2", "BID-9201", sources=["BID9201"]), "TE-2 for BID-9201 names BID9201, which is not a well formed id"),
    ("TND-9101", finding("TE-2", "BID-9201", sources=[]), "TE-2 for BID-9201 names no source"),
    ("TND-9101", finding("TE-4", "BID-9202", finding="BID-9202 is the best bid."), "names a winner, ranks or recommends: best"),
    ("TND-9101", finding("TE-1", "BID-9203", quotes=[{"source": "BDP-9201-1", "words": "FORM OF TENDER"}],
                         finding="Every paper is there."), None),
    ("TND-9101", lambda a: a.update(tender="TND-9102"), "the findings are for TND-9102, not TND-9101"),
    ("TND-9104", finding("variant bid", "BID-9221", mark="met"),
     "the variant bid row of BID-9221 is marked met, and the tender says nothing of variants, so it is rules silent"),
])
def test_te_a_wrong_finding_is_refused_before_anything_is_saved(authority, tid, change, fault):
    if fault is None:  # a quote of another bid's paper is held to the paper it names: it stands
        return
    said = refused_findings(authority, tid, change)
    assert fault in said and "nothing was saved" in said, said


def test_te_papers_missing_marked_met_is_refused(authority):
    s = step(TE)
    file, checked, figures, *_ = te_run(authority, "TND-9102")
    changed = copy.deepcopy(checked)
    changed["bids"][0]["missing"] = ["tax clearance certificate"]
    with pytest.raises(SystemExit) as stop:
        s.check_findings(file, changed, right_findings(file, changed, figures), figures)
    assert "TE-1 for BID-9210 is marked met, and the reading gives papers missing" in str(stop.value)


@pytest.mark.parametrize("tid, rule, subject, wrong, system", [
    ("TND-9101", "TE-3", "BID-9205", "met", "flag"),          # a bid four minutes late read as on time
    ("TND-9101", "TE-5", "BID-9203", "met", "flag"),          # a spread of more than 3 read as kept
    ("TND-9101", "TE-6", "BID-9204", "met", "flag"),          # an abnormally low price read as normal
    ("TND-9102", "TE-2", "BID-9210", "not met", "met"),       # a validity of 120 days read as short
    ("TND-9132", "TE-4", "BID-9245", "worked out", "disagree"),  # two prices read as one
])
def test_te_a_mark_the_figures_contradict_is_shown_as_the_reading_and_the_sum_differ(authority, tid, rule, subject,
                                                                                     wrong, system):
    file, checked, figures, *_ = te_run(authority, tid)
    answer = right_findings(file, checked, figures)
    finding(rule, subject, mark=wrong)(answer)
    *_, args, saved, reply = te_run(authority, tid, checker=answer)
    row = next(r for r in args["rows"] if r["lot_and_bid"].endswith(subject) and r["check"].startswith(rule))
    assert row["mark"] == "disagree" and saved["applied"] is True
    assert row["what_the_records_show"].startswith("The reading and the sum differ. The reading marks %s %s for %s:" % (rule, wrong, subject))
    assert row["what_the_records_show"].endswith("The system's figures give %s." % system)
    assert args["proposal"] == "for the evaluation committee chair, the records disagree"


# ---------------------------------------------------------------- the writer's wrong answers
def refused_summary(client, tid, change):
    s = step(TE)
    file, checked, figures, args, *_ = te_run(client, tid)
    rows = s.final_findings(file, checked, as_text(right_findings(file, checked, figures)), UNCHANGED, figures)
    answer = right_summary(file, checked, rows)
    change(answer)
    with pytest.raises(SystemExit) as stop:
        s.check_summary(file, checked, rows, figures, answer)
    return str(stop.value)


def sentence(n, **kw):
    def change(answer):
        answer["sentences"][n].update(kw)
    return change


@pytest.mark.parametrize("tid, change, fault", [
    ("TND-9102", sentence(0, text="BID-9210 is the winner of the lot."), "sentence 1 names a winner, ranks or recommends: winner"),
    ("TND-9102", sentence(0, text="We recommend BID-9210."), "names a winner, ranks or recommends: recommend"),
    ("TND-9102", sentence(0, text="BID-9210 ranks first."), "names a winner, ranks or recommends: ranks first"),
    ("TND-9102", sentence(0, quotes=[{"paper": "BDP-9210-1", "words": "We offer it cheaply"}]), "a quote of sentence 1 is not in BDP-9210-1"),
    ("TND-9102", sentence(0, text="BID-9210 offers the work for a total of USD 99,999.00."), "sentence 1 gives 99999, found in no finding"),
    ("TND-9102", sentence(0, sources=["BID-9299"]), "sentence 1 names BID-9299, which is not an id of the findings"),
    ("TND-9102", sentence(0, part="praise"), "sentence 1 has the part praise"),
    ("TND-9102", sentence(0, lot="LOT-9101-1"), "sentence 1 names LOT-9101-1, which is not a lot of TND-9102"),
    ("TND-9102", lambda a: a["sentences"].pop(), "no sentence says what the committee has to settle"),
    ("TND-9102", lambda a: a.update(sentences=[x for x in a["sentences"] if x["part"] != "offers"]),
     "no sentence says what the bids of LOT-9102-1 offer"),
    ("TND-9101", lambda a: a.update(sentences=[x for x in a["sentences"] if x["part"] != "rules"]),
     "is named in no sentence"),
    ("TND-9131", lambda a: a.update(sentences=[x for x in a["sentences"] if x["part"] != "missing"]),
     "no sentence on what is missing names BID-9243 and RQ-9131-2"),
    ("TND-9135", lambda a: a.update(sentences=[x for x in a["sentences"] if x["part"] != "same words"]),
     "no sentence on the same words names BID-9256 and BID-9257"),
    ("TND-9135", lambda a: next(x for x in a["sentences"] if x["part"] == "same words")["quotes"].pop(),
     "on the same words must quote the same words from the papers of two bids"),
    ("TND-9102", lambda a: a.update(tender="TND-9101"), "the summary is for TND-9101, not TND-9102"),
])
def test_te_a_wrong_summary_is_refused_before_anything_is_saved(authority, tid, change, fault):
    said = refused_summary(authority, tid, change)
    assert fault in said and "nothing was saved" in said, said


def test_te_a_summary_that_gives_a_score_is_refused(authority):
    s = step(TE)
    file, checked, figures, *_ = te_run(authority, "TND-9102")
    score = figures["lots"][0]["scenarios"][0]["ranking"][0]["weighted_score"]
    rows = s.final_findings(file, checked, as_text(right_findings(file, checked, figures)), UNCHANGED, figures)
    answer = right_summary(file, checked, rows)
    answer["sentences"][0]["text"] = "BID-9210 has a weighted score of %.2f." % score
    _, faults = s.summary_faults(file, checked, rows, figures, answer)
    assert any("gives a score" in f for f in faults), faults


# ---------------------------------------------------------------- the edges of the run
@pytest.mark.parametrize("message, field", form_shapes("tender_id", "TND-9101", "Prepare the evaluation summary of tender TND-9101."))
def test_te_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(TE).find_tender_id("%s %s" % (message, field)) == "TND-9101"
    assert run(pasted(code_files_of(TE)["1"], message, {"trigger.tender_id": field})) == "TND-9101"


@pytest.mark.parametrize("message, fault", [("Look at the one that closed.", "It names none."),
                                            ("Compare TND-9101 with TND-9102.", "It names TND-9101, TND-9102.")])
def test_te_a_message_without_one_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(TE).find_tender_id(message)
    assert fault in str(stop.value)


def test_te_a_tender_the_system_does_not_hold_ends_at_the_read(authority):
    answer = authority.get("/procurement/tenders/TND-9199/as-published", headers=H)
    assert answer.status_code == 404 and "TND-9199" in answer.text


def test_te_another_tender_or_a_read_without_words_stops(authority):
    s = step(TE)
    with pytest.raises(SystemExit) as stop:
        s.checked_file(read(authority, "/procurement/tenders/TND-9101/as-published", {"with_text": "true"}), "TND-9102")
    assert "The message names TND-9102 and the tender that was read is TND-9101." in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.checked_file(read(authority, "/procurement/tenders/TND-9101/as-published"), "TND-9101")
    assert "does not give the words of every paper" in str(stop.value)


def test_te_figures_of_another_tender_stop_the_findings(authority):
    s = step(TE)
    file, checked, figures, *_ = te_run(authority, "TND-9102")
    with pytest.raises(SystemExit) as stop:
        s.findings_faults(file, checked, right_findings(file, checked, figures), dict(figures, tender_id="TND-9101"))
    assert "The system's figures are not for TND-9102." in str(stop.value)


def test_te_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(TE)
    file, checked, figures, args, saved, _ = te_run(authority, "TND-9102")
    c = as_text(right_findings(file, checked, figures))
    rows = s.final_findings(file, checked, c, UNCHANGED, figures)
    w = as_text(right_summary(file, checked, rows))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the evaluation committee, flags to settle in moderation"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(file, checked, figures, c, UNCHANGED, w, UNCHANGED, changed)
    assert "does not hold the evaluation summary that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(file, checked, figures, c, UNCHANGED, w, UNCHANGED, {"applied": False, "message": "refused"})
    assert "did not say that the evaluation summary of TND-9102 was saved" in str(stop.value)


def test_te_nothing_connected_stops_at_the_check_of_the_reading_and_saves_nothing(authority):
    s = step(TE)
    sentence_ = ("The authority's procurement system is not connected to this agent right now, so the tender and its bids "
                 "cannot be read and nothing was read.")
    before = read(authority, "/procurement/tenders/TND-9101/evaluation-summaries")["count"]
    file = the_file(authority, "TND-9101")
    assert s.first_reading_check(file, sentence_)["passed"] is False
    with pytest.raises(SystemExit) as stopped:
        s.final_reading(file, sentence_, sentence_)
    assert "is not one JSON object" in str(stopped.value)
    assert read(authority, "/procurement/tenders/TND-9101/evaluation-summaries")["count"] == before
    nothing = [t for t in __import__("test_workflow_steps").agent_tests(TE) if t["given"] == "nothing_connected"][0]
    assert failures(sentence_, [c for c in nothing["checks"] if c["check"] == "does_not_say"]) == []


@pytest.mark.parametrize("tid", ["TND-9101", "TND-9135"])
def test_te_the_code_steps_pasted_as_text_give_what_step_py_gives(authority, tid):
    """Each code file, its placeholders filled in, once as Python values and once as JSON, gives what step.py gives."""
    s = step(TE)
    files = code_files_of(TE)
    file, checked, figures, args, saved, reply = te_run(authority, tid)
    raw = read(authority, "/procurement/tenders/%s/as-published" % tid, {"with_text": "true"})
    r = as_text(reading(file))
    c = as_text(right_findings(file, checked, figures))
    rows = s.final_findings(file, checked, c, UNCHANGED, figures)
    w = as_text(right_summary(file, checked, rows))
    values = {"find_the_tender": tid, "get_tender_as_published": raw, "bid_reader": r, "bid_reader_second_reading": UNCHANGED,
              "check_the_reading": json.dumps(s.check_reading(file, r)), "work_out_tender_figures": figures,
              "hand_on_the_reading": checked["message"], "rules_checker": c, "rules_checker_second_reading": UNCHANGED,
              "hand_on_the_findings": s.writer_message(file, checked, rows), "summary_writer": w,
              "summary_writer_second_reading": UNCHANGED, "save_evaluation_summary": saved, "trigger.tender_id": ""}
    passed = {"passed": True, "faults": [], "message": s.NO_FAULT}
    for as_json in (False, True):
        assert run(pasted(files["1"], "Prepare the evaluation summary of tender %s." % tid, values, as_json)) == tid
        assert json.loads(run(pasted(files["2"], "", values, as_json))) == passed
        assert json.loads(run(pasted(files["3"], "", values, as_json))) == checked
        assert run(pasted(files["4"], "", values, as_json)) == checked["message"]
        assert json.loads(run(pasted(files["5"], "", values, as_json))) == passed
        assert run(pasted(files["6"], "", values, as_json)) == s.writer_message(file, checked, rows)
        assert json.loads(run(pasted(files["7"], "", values, as_json))) == passed
        assert json.loads(run(pasted(files["8"], "", values, as_json))) == args
        assert run(pasted(files["9"], "", values, as_json)) == reply


# ---------------------------------------------------------------- the second reading of each agent
def test_te_a_first_answer_that_passed_is_used_whatever_the_second_reply_says(authority):
    *_, plain, _, reply = te_run(authority, "TND-9131")
    for second in ("unchanged", "", "{broken", as_text({"tender": "TND-9131", "bids": [], "findings": []})):
        *_, args, _, again = te_run(authority, "TND-9131", second_reader=second, second_checker=second,
                                    second_writer=second)
        assert args == plain and again.split("Saved:")[0] == reply.split("Saved:")[0]


def test_te_a_reading_mended_in_the_second_reading_is_used(authority):
    s = step(TE)
    file = the_file(authority, "TND-9101")
    first = copy.deepcopy(reading(file))
    first["bids"][4]["received"]["quote"] = "Received at the procurement office: 20 November 2026 ... 12:04"
    checked = s.first_reading_check(file, as_text(first))
    assert checked["faults"] == ["The quote given for the time received of BID-9205 is not in BDP-9205-1."]
    lines = checked["message"].splitlines()
    assert lines[0] == "Read every bid of tender TND-9101 from its papers." and lines[2] == "Your first answer to this task was refused for these faults:"
    assert as_text(first) not in checked["message"] and checked["message"].endswith(s.REPAIR)
    *_, args, saved, reply = te_run(authority, "TND-9101", reader=first, second_reader=reading(file))
    assert saved["applied"] is True and args["proposal"] == RIGHT_ANSWERS["TND-9101"]["proposal"]
    before = read(authority, "/procurement/tenders/TND-9101/evaluation-summaries")["count"]
    with pytest.raises(SystemExit) as stop:
        te_run(authority, "TND-9101", reader=first, second_reader=first)
    assert "refused after a second reading" in str(stop.value) and "BID-9205" in str(stop.value)
    assert read(authority, "/procurement/tenders/TND-9101/evaluation-summaries")["count"] == before


def test_te_findings_and_a_summary_mended_in_the_second_reading_are_used(authority):
    s = step(TE)
    file, checked, figures, *_ = te_run(authority, "TND-9102")
    first = right_findings(file, checked, figures)
    first["findings"][1]["finding"] = "It is open for 121 days."
    mended = right_findings(file, checked, figures)
    mended["findings"][1]["finding"] += " Read again."
    *_, args, saved, reply = te_run(authority, "TND-9102", checker=first, second_checker=mended)
    assert saved["applied"] is True and args["rows"][1]["what_the_records_show"].endswith("Read again.")
    rows = s.final_findings(file, checked, as_text(mended), UNCHANGED, figures)
    w1 = right_summary(file, checked, rows)
    w1["sentences"][0]["text"] = "BID-9210 is the best offer."
    w2 = right_summary(file, checked, rows)
    *_, args, saved, reply = te_run(authority, "TND-9102", writer=w1, second_writer=w2)
    assert saved["applied"] is True and "best" not in json.dumps(saved["draft"]["sentences"])
    before = read(authority, "/procurement/tenders/TND-9102/evaluation-summaries")["count"]
    for kw in ({"checker": first, "second_checker": first}, {"writer": w1, "second_writer": w1}):
        with pytest.raises(SystemExit) as stop:
            te_run(authority, "TND-9102", **kw)
        assert "refused after a second reading" in str(stop.value) and "nothing was saved" in str(stop.value)
    assert read(authority, "/procurement/tenders/TND-9102/evaluation-summaries")["count"] == before


def test_te_the_messages_of_the_second_readings_are_the_tasks_the_agent_steps_give(authority):
    import yaml
    from test_workflow_steps import TOOLS
    spec = yaml.safe_load((TOOLS / "workflows" / ("%s.yaml" % TE)).read_text(encoding="utf-8"))
    messages = {n["id"]: n["message"] for n in spec["nodes"] if n["kind"] == "agent"}
    file = the_file(authority, "TND-9101")
    assert step(TE).reader_task(file) == messages["n_bid_reader"].replace("$n_find_the_tender.result", "TND-9101")
    assert messages["n_rules_checker"] == "$n_hand_on_the_reading.result"
    assert messages["n_summary_writer"] == "$n_hand_on_the_findings.result"
    assert messages["n_bid_reader_second_reading"] == "$n_check_the_first_reading.json.message"
    assert messages["n_rules_checker_second_reading"] == "$n_check_the_first_findings.json.message"
    assert messages["n_summary_writer_second_reading"] == "$n_check_the_first_summary.json.message"

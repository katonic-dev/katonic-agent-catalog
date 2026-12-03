"""Tender Clarification Log, the code steps of the workflow. Plain Python, standard library only.

One read of a tender gives its documents, each section split into its sentences, every question the bidders sent in
their own words, and under added_by_the_company one measure for each question: in time and to answer, late, from a
supplier not invited (a control point) or with no time of receipt (cannot tell). Which sentence of the documents answers
a question is the one thing the system does not work out: the questions are free text written by people. So one model
step reads the questions to answer and names, for each, the section and the words of the sentence that answers it, or
none. Code holds that answer to the documents: the words must stand in one sentence of the section named, and the log
gives that whole sentence, never the model's words.

find_tender_id(message)             the one tender id in the message, in any shape the platform sends it
checked_read(case, asked_for)       holds the read to the tender asked for and to the parts the log is written from
question_for_the_model(case)        the model's input as JSON text: the sections sentence by sentence, the questions to answer
checked_answer(case, answer)        holds the model's answer to the documents; returns, for each question, the sentence or None
log_rows(case, picks)               the rows of the log, grouped by section (TC-6)
save_body(case, answer)             the fields of save_tender_clarification_log: rows, proposal, summary, author
render_reply(case, answer, saved)   the reply, in the shape the agent's instructions set

case is what get_tender_clarifications returns, answer the model step's output and saved what
save_tender_clarification_log returns. A function that cannot go on stops with one plain sentence (SystemExit), and the
step after it does not run.
"""
import json
import re
import sys

TENDER_ID = r"\bTND-\d{4}\b"
AUTHOR = "Tender Clarification Log (workflow form)"
NOTHING = "Nothing was logged or saved."
STANDINGS = ("to answer", "late", "control point", "cannot tell")
PROPOSALS = (("cannot tell", "for the category manager, the record cannot tell"),
             ("control point", "for the category manager, a control point first"),
             ("not in the documents", "for the category manager, questions the documents do not answer"),
             ("late", "for the category manager, a late question to decide on"),
             (None, "for the category manager, every answer drawn from the tender documents"))
ROW_ORDER = ("answered", "not in the documents", "late", "control point", "cannot tell")
NOT_IN = "The tender documents do not answer it; the category manager answers it (TC-3)."
READ_KEYS = ("id", "title", "category_manager_name", "deadline_written_out", "bidders_invited", "documents", "questions",
             "added_by_the_company")
TEXT_KEYS = ("text", "result", "output", "content", "response")
END_MARKS = " .;:,!?\"'"
HEADING = "Draft tender clarification log. For the category manager. Not sent to any bidder."
COLUMNS = "| # | Question | Group | Drafted answer | Mark |"


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text. An MCP tool's output can come as
    {"content": [{"type": "text", "text": "<the JSON answer>"}]}: the text is the value."""
    if isinstance(value, str):
        value = json.loads(value)
    content = value.get("content") if isinstance(value, dict) and set(value) <= {"content", "isError", "structuredContent"} else None
    if isinstance(content, list) and content and all(isinstance(c, dict) and c.get("type") == "text" for c in content):
        text = "".join(c.get("text", "") for c in content)
        try:
            return json.loads(text)
        except ValueError:
            return {"error": text}
    return value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _cell(value):
    """A table cell: one plain line, "-" where it is empty, and never starting with a dash otherwise."""
    text = _plain(value)
    return text if text and not text.startswith("-") else (text.lstrip("- ") or "-")


def _bare(text):
    """Words compared as written, with the end marks a model may copy or drop taken off both ends."""
    return _plain(text).strip(END_MARKS)


def find_tender_id(message):
    """The one tender id the message names. The id is taken by one pattern from anywhere in the message, so the bare id,
    a sentence that holds it, "tender_id: TND-9101", "tender_id TND-9101" and the form as JSON text all give it. No id,
    or two different ids, stops the run."""
    found = sorted(set(re.findall(TENDER_ID, str(message or ""))))
    if len(found) != 1:
        raise SystemExit("The message must name one tender by its id, for example TND-9101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the tender, held to the tender asked for, to its documents and to one measure for each question."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the tender did not come back as one tender. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the tender that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + \
        [k for k in ("rule_measures", "questions_to_answer") if k not in (case.get("added_by_the_company") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the log is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    sections = case["documents"]
    if not sections or any(not s.get("id") or not s.get("title") or not s.get("sentences") for s in sections):
        raise SystemExit("The read of %s gives a section of the documents with no id, title or sentences. %s" % (case["id"], NOTHING))
    measures = case["added_by_the_company"]["rule_measures"]
    if [m.get("item") for m in measures] != [q.get("id") for q in case["questions"]]:
        raise SystemExit("The read of %s does not give one measure for each question, in the order of their ids. %s"
                         % (case["id"], NOTHING))
    for m in measures:
        if m.get("standing") not in STANDINGS or not _plain(m.get("sentence")):
            raise SystemExit("The read of %s gives the question %s without a standing in the system's words and a sentence. %s"
                             % (case["id"], m.get("item"), NOTHING))
    to_answer = [m["item"] for m in measures if m["standing"] == "to answer"]
    if case["added_by_the_company"]["questions_to_answer"] != to_answer:
        raise SystemExit("The read of %s lists the questions to answer as %s, and its measures give %s. %s"
                         % (case["id"], case["added_by_the_company"]["questions_to_answer"], to_answer, NOTHING))
    return case


def question_for_the_model(case):
    """The model's input, as JSON text: the tender's id, its sections sentence by sentence, and the questions to answer in
    the bidders' words. Nothing else of the read is given."""
    case = checked_read(case)
    wanted = set(case["added_by_the_company"]["questions_to_answer"])
    return json.dumps({"tender_id": case["id"],
                       "sections": [{"section_id": s["id"], "title": s["title"], "sentences": s["sentences"]}
                                    for s in case["documents"]],
                       "questions": [{"question_id": q["id"], "text": q["text"]} for q in case["questions"] if q["id"] in wanted]},
                      ensure_ascii=False)


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "answers" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("answers"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a list named answers. %s" % NOTHING)
    return answer


def checked_answer(case, answer):
    """Hold the model's answer to the documents. For each question to answer it gives a section and words of one of its
    sentences, or "none". Returns {question id: (section, the whole sentence that holds the words) or None}. Any fault
    stops the run, and nothing is saved."""
    case = checked_read(case)
    answer = parse_answer(answer)
    wanted = case["added_by_the_company"]["questions_to_answer"]
    sections = {s["id"]: s for s in case["documents"]}
    faults, picks = [], {}
    if _bare(answer.get("tender_id")) != case["id"]:
        faults.append("it is for %s, not %s" % (answer.get("tender_id"), case["id"]))
    given = [a.get("question_id") if isinstance(a, dict) else None for a in answer["answers"]]
    if [_bare(g) for g in given] != wanted:
        faults.append("it answers %s, and the questions to answer are %s" % (", ".join(map(str, given)) or "none", ", ".join(wanted) or "none"))
    else:
        for qid, a in zip(wanted, answer["answers"]):
            sid, quote = _bare(a.get("section_id")), _bare(a.get("quote"))
            if sid.lower() == "none":
                picks[qid] = None
                continue
            if sid not in sections:
                faults.append("%s names the section %s, which the documents do not hold" % (qid, sid or "(none)"))
                continue
            if len(quote) < 12:
                faults.append("%s gives no words of %s to hold the answer to" % (qid, sid))
                continue
            holding = [s for s in sections[sid]["sentences"] if quote.lower() in _plain(s).lower()]
            if len(holding) != 1:
                faults.append("%s quotes words that stand in %s of the sentences of %s" % (qid, len(holding), sid))
                continue
            picks[qid] = (sections[sid], holding[0])
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return picks


def log_rows(case, picks):
    """One row for each question: those answered grouped by section in the order of the sections (TC-6), then those the
    documents do not answer, then the late, the control points and those that cannot be told, each in question order.
    An answer is the whole sentence of the documents, never words of the model's (TC-3)."""
    order = {s["id"]: n for n, s in enumerate(case["documents"])}
    questions = {q["id"]: q for q in case["questions"]}
    rows = []
    for n, m in enumerate(case["added_by_the_company"]["rule_measures"]):
        q = questions[m["item"]]
        asked = "%s: %s" % (q["id"], q["text"])
        if m["standing"] == "to answer":
            pick = picks.get(q["id"])
            if pick is None:
                rows.append(((ROW_ORDER.index("not in the documents"), 0, n),
                             {"question": _cell(asked), "group": "-", "drafted_answer": NOT_IN, "mark": "not in the documents"}))
            else:
                section, sentence = pick
                rows.append(((0, order[section["id"]], n),
                             {"question": _cell(asked), "group": _cell("%s %s" % (section["id"], section["title"])),
                              "drafted_answer": _cell("%s (%s, TC-3)" % (sentence, section["id"])), "mark": "answered"}))
        else:
            rows.append(((ROW_ORDER.index(m["standing"]), 0, n),
                         {"question": _cell(asked), "group": "-", "drafted_answer": _cell(m["sentence"]), "mark": m["standing"]}))
    return [row for _, row in sorted(rows, key=lambda r: r[0])]


def proposal(rows):
    """The first proposal whose mark a row holds, in the order the instructions set."""
    marks = [r["mark"] for r in rows]
    return next(words for mark, words in PROPOSALS if mark is None or mark in marks)


def summary_lines(case, rows):
    """At most four lines; the Saved line is the fifth and is written once the system has said the draft was saved."""
    by = {}
    for r in rows:
        by.setdefault(r["mark"], []).append(r["question"].split(":")[0])
    lines = ["%s, %s: %d questions from the bidders, the clarification deadline %s." % (
        case["id"], case["title"], len(rows), case["deadline_written_out"]),
        "The questions by mark: " + "; ".join("%s: %s" % (k[0].upper() + k[1:], ", ".join(v)) for k, v in by.items()) + "."]
    settle = [r["question"].split(":")[0] + ", " + r["mark"] for r in rows if r["mark"] != "answered"]
    lines.append(("To settle first: " + "; ".join(settle) + ".") if settle else
                 "Every question is answered by a whole sentence of the tender documents.")
    lines.append("The category manager, %s, decides what is sent, and to every bidder invited without the name of the "
                 "bidder who asked (TC-4)." % case["category_manager_name"])
    return [_plain(line) for line in lines]


def save_body(case, answer):
    """The fields of save_tender_clarification_log, each given to the Tool step as its own argument."""
    case = checked_read(_loaded(case))
    rows = log_rows(case, checked_answer(case, answer))
    return {"tender_id": case["id"], "rows": rows, "proposal": proposal(rows), "summary": "\n".join(summary_lines(case, rows)),
            "drafted_by": AUTHOR}


def render_reply(case, answer, saved):
    """The reply in the shape the instructions set, written only when the system says the log that was built was saved."""
    case, saved = checked_read(_loaded(case)), _loaded(saved)
    body = save_body(case, answer)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The procurement system did not say that the log of %s was saved. No reply was written. %s"
                         % (case["id"], _plain((saved or {}).get("message", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("tender_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved log of %s, version %s, does not hold the log that was built. No reply was written. "
                         "Read the logs saved on the tender before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case, body["rows"]) + [
        "Saved: version %s of the clarification log is saved as a draft. No bidder was answered and nothing was sent."
        % draft["version"], "", HEADING, "", COLUMNS, "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["question"], r["group"], r["drafted_answer"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the model's input
    # python step.py case.json answer.json              prints the body of the save
    # python step.py "a message that names TND-9101"    prints the tender id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(question_for_the_model(json.load(open(sys.argv[1], encoding="utf-8"))))
    elif len(sys.argv) == 3 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8")),
                                   json.load(open(sys.argv[2], encoding="utf-8"))), indent=1))
    else:
        print(find_tender_id(" ".join(sys.argv[1:])))

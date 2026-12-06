"""Report Claims Check, the code steps of the workflow. Plain Python, standard library only.

This workflow has two model steps. The office system's read gives one written progress report whole, its sentences
numbered, and every document sent with it, its lines numbered; and it reads out each date, amount and number of a
sentence or a line with its value. What the read does not give is which sentences state something that can be checked,
and which document bears on each. Those are readings of free text, so a first model step lists the statements of the
report, and a second finds for each statement the document that bears on it and quotes the passage. Code holds both
answers to the sources, compares the figures, and writes everything else:

find_report(message)                       the one report id in the message
checked_read(read, asked_for)              holds the read to the report asked for and to the parts the check is written from
first_question(read, asked_for)            the report as the first model step reads it: its sentences, numbered
checked_statements(read, first)            holds the first answer to the report's sentences, or stops
second_question(read, first, asked_for)    the statements and the documents, as the second model step reads them
checked_findings(read, checked, second)    holds the second answer to the documents, or stops
check_rows(read, checked, found)           each statement with its standing, the figures compared in code
save_body(read, first, second, asked_for)  the fields of save_report_claims_check
render_reply(read, first, second, saved)   the reply, in the shape the agent's instructions set

What code checks in the first answer: each statement is word for word in the sentence it names; no statement is taken
from a sentence named as an instruction to the reviewer; and every date, amount and number of a sentence that is not an
instruction stands in one of its statements, so that no figure goes unchecked. What code checks in the second answer:
each statement has one finding; the document is one sent with the report; the passage is word for word in it. What code
writes, never a model: the standing of every statement that holds a figure (the figures of the statement against the
figures of the passage, by the values the system read out), the documents no statement relies on, the proposal, the
summary and every row. What code cannot check: a statement with no figure, where the second model step's reading gives
the standing; a statement the first model step left out that holds no figure; and a passage from the wrong document that
happens to hold the same figure. The officer reads each row against the documents and decides.

read is what get_report_with_attachments returns, first and second what the two model steps return, and saved what
save_report_claims_check returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step
after it does not run.
"""
import json
import re
import sys
from datetime import date

REPORT_ID = r"\bPGR-\d{4}\b"
AUTHOR = "Report Claims Check (workflow form)"
NOTHING = "Nothing was checked or saved."
MARKS = ".,;:!?\"'()[]،؛؟…- "
MOST = 40              # statements in one answer
READINGS = {"bears it out": "supported", "bears out part of it": "partly supported", "contradicts it": "contradicted"}
NO_DOCUMENT = "no document found"
PROPOSALS = (("contradicted", "for the officer, contradictions to resolve first"),
             (NO_DOCUMENT, "for the officer, statements with no document"),
             ("partly supported", "for the officer, statements partly supported"),
             ("not relied on", "for the officer, attachments no statement relies on"),
             (None, "for the officer, ready to check"))
DECIDES = ("The officer reads each contradiction and gap against the documents, asks the group where needed, and decides; "
           "no payment was decided and nothing was sent.")
HEADING = "Draft claims check. For the officer. No payment decided and nothing sent."
COLUMNS = "| # | Statement | What the documents show | Document | Standing |"
RULE_LINE = "|---|---|---|---|---|"
SAVED = ("Saved: version %s of the claims check is saved as a draft. The report was not changed, no payment was decided "
         "and nothing was sent.")
WAITS = "Saved: not yet. The draft waits for an administrator's approval."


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


def _flat(value):
    """Text as it is compared: lower case, curly quotes made straight, one space."""
    text = str(value or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return " ".join(text.casefold().split())


def _words(value):
    """Text as a quote is compared: as _flat, with the marks at either end taken off."""
    return _flat(value).strip(MARKS)


def _holds(text, quote):
    """True when the quote stands in the text word for word, with the case, curly quotes, spaces and the marks at either
    end of the quote set aside."""
    q = _words(quote)
    return bool(q) and q in _flat(text)


def _trimmed(value):
    """A quote as it is kept: one line, with the marks at either end taken off."""
    return _plain(value).strip(MARKS)


def _cell(text):
    """A table cell: one line, "-" when empty, and never starting with a dash otherwise."""
    return _plain(text).lstrip("- ") or "-"


def find_report(message):
    """The one progress report id the message names, as PGR-6701. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(REPORT_ID, str(message or "").upper())))
    if len(found) != 1:
        raise SystemExit("The message must name one progress report by its id, for example PGR-0000. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(read, asked_for=""):
    """The read, held to the report asked for and to the parts the check is written from."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("sentences"), list) \
            or not isinstance(read.get("attachments"), list) or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The progress report was not read. %s %s"
                         % (_plain(read.get("detail", "")) if isinstance(read, dict) else "", NOTHING))
    rid = read["id"]
    if asked_for and rid != asked_for:
        raise SystemExit("The message names %s and the progress report that was read is %s. %s" % (asked_for, rid, NOTHING))
    faults = []
    if not read["sentences"]:
        faults.append("the report has no sentence")
    for n, s in enumerate(read["sentences"], start=1):
        if not isinstance(s, dict) or s.get("n") != n or not _plain(s.get("text")) or not isinstance(s.get("figures"), list):
            faults.append("sentence %d is not numbered in order with its words and its figures" % n)
            break
    seen = set()
    for a in read["attachments"]:
        if not isinstance(a, dict) or not re.fullmatch(r"ATT-\d{4}", str(a.get("id"))) or a["id"] in seen \
                or not _plain(a.get("kind")) or not isinstance(a.get("lines"), list) or not a["lines"]:
            faults.append("a document sent with the report has no id of its own, no kind or no lines")
            break
        seen.add(a["id"])
        for n, line in enumerate(a["lines"], start=1):
            if not isinstance(line, dict) or line.get("n") != n or not _plain(line.get("text")) \
                    or not isinstance(line.get("figures"), list):
                faults.append("line %d of %s is not numbered in order with its words and its figures" % (n, a["id"]))
                break
    if not _plain(read["added_by_the_company"].get("sentence")):
        faults.append("there is no sentence that names the report")
    if faults:
        raise SystemExit("The read of %s does not hang together: %s. %s" % (rid, "; ".join(faults), NOTHING))
    return read


def first_question(read, asked_for=""):
    """The report as the first model step reads it, as JSON text: its id, title, the group that wrote it and its
    sentences, numbered. No document and no figure: the first step lists statements and judges none."""
    read = checked_read(read, asked_for)
    return json.dumps({"report_id": read["id"], "title": read.get("title"), "submitted_by": read.get("submitted_by"),
                       "sentences": [{"sentence": s["n"], "text": s["text"]} for s in read["sentences"]]},
                      ensure_ascii=False)


def _answer(answer, key):
    """A model's answer as a Python value: JSON text, with a code fence around it taken off. A model step may hand its
    reply on as a value with the text under "text"; the text is the answer."""
    if isinstance(answer, dict) and isinstance(answer.get("text"), str) and key not in answer:
        answer = answer["text"]
    if isinstance(answer, str):
        text = answer.strip()
        fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, re.S)
        try:
            answer = json.loads(fenced.group(1) if fenced else text)
        except ValueError:
            raise SystemExit("The model's answer is not one JSON object. Nothing was saved.")
    if not isinstance(answer, dict):
        raise SystemExit("The model's answer is not one JSON object. Nothing was saved.")
    return answer


def _number(value):
    """A whole number given as a number, or None."""
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _stands_in(figure, text):
    """True when the figure's words stand in the text as a whole figure: "50" does not stand in "950"."""
    pattern = r"(?<![\w.,])%s(?!\w|[.,]\d)" % re.escape(_plain(figure.get("text")))
    return bool(re.search(pattern, _plain(text), re.I))


def checked_statements(read, first):
    """Hold the first model step's answer to the report. Returns {"statements": [{"n", "sentence", "statement"}],
    "instructions": [sentence numbers]}, the statements in the order of the report. Any fault stops the run."""
    read, answer = checked_read(read), _answer(first, "statements")
    sentences = {s["n"]: s for s in read["sentences"]}
    faults = []
    if answer.get("report_id") != read["id"]:
        faults.append("the answer is for %s, not %s" % (answer.get("report_id"), read["id"]))
    if set(answer) != {"report_id", "statements", "instructions"}:
        faults.append("the answer does not hold the report, its statements and its instructions, and nothing else")
    told = answer.get("instructions")
    if not isinstance(told, list) or any(_number(n) not in sentences for n in told) or len(set(map(str, told))) != len(told):
        faults.append("the instructions are not a list of sentence numbers of %s, each once" % read["id"])
        told = []
    given = answer.get("statements")
    if not isinstance(given, list) or not 0 < len(given) <= MOST:
        faults.append("the statements are not a list of 1 to %d" % MOST)
        given = []
    out, seen = [], set()
    for x in given:
        if not isinstance(x, dict) or set(x) != {"sentence", "statement"}:
            faults.append("a statement is not given as its sentence and its words")
            continue
        n, words = _number(x["sentence"]), x["statement"]
        if n not in sentences:
            faults.append("a statement cites sentence %s, which %s does not hold (sentences 1 to %d)"
                          % (x["sentence"], read["id"], len(sentences)))
            continue
        if n in told:
            faults.append("a statement is taken from sentence %d, which the answer names as an instruction" % n)
            continue
        if not isinstance(words, str) or not _holds(sentences[n]["text"], words):
            faults.append('"%s" is not word for word in sentence %d' % (_plain(words), n))
            continue
        if (n, _words(words)) in seen:
            faults.append("sentence %d gives one statement twice" % n)
            continue
        seen.add((n, _words(words)))
        out.append({"sentence": n, "statement": _trimmed(words),
                    "at": _flat(sentences[n]["text"]).find(_words(words))})
    for n, s in sentences.items():
        if n in told:
            continue
        mine = [x["statement"] for x in out if x["sentence"] == n]
        missed = [f["text"] for f in s["figures"] if not any(_stands_in(f, m) for m in mine)]
        if missed:
            faults.append("sentence %d gives %s, which no statement of it holds" % (n, ", ".join(missed)))
    if faults:
        raise SystemExit("The list of statements for %s does not hold to the report: %s. Nothing was saved."
                         % (read["id"], "; ".join(faults)))
    out.sort(key=lambda x: (x["sentence"], x["at"]))
    return {"statements": [{"n": i, "sentence": x["sentence"], "statement": x["statement"]} for i, x in enumerate(out, 1)],
            "instructions": sorted(told)}


def second_question(read, first, asked_for=""):
    """The statements and the documents as the second model step reads them, as JSON text: each statement by its number
    with its words, and each document with its id, kind, title, who issued it, its date and its lines, numbered."""
    read = checked_read(read, asked_for)
    checked = checked_statements(read, first)
    return json.dumps({
        "report_id": read["id"],
        "statements": [{"statement": x["n"], "text": x["statement"]} for x in checked["statements"]],
        "documents": [{"attachment": a["id"], "kind": a["kind"], "title": a.get("title"), "issued_by": a.get("issued_by"),
                       "dated": a.get("dated_written_out") or a.get("dated"),
                       "lines": [{"line": x["n"], "text": x["text"]} for x in a["lines"]]} for a in read["attachments"]]},
        ensure_ascii=False)


def _lines_of(attachment, passage):
    """The lines of a document the passage stands in: one line, or the lines it runs across. None when it is not in the
    document."""
    lines = attachment["lines"]
    for x in lines:
        if _holds(x["text"], passage):
            return [x]
    joined, spans, at = "", [], 0
    for x in lines:
        flat = _flat(x["text"])
        spans.append((at, at + len(flat), x))
        joined += flat + " "
        at += len(flat) + 1
    q = _words(passage)
    start = joined.find(q) if q else -1
    if start < 0:
        return None
    return [x for a, b, x in spans if a < start + len(q) and b > start]


def checked_findings(read, checked, second):
    """Hold the second model step's answer to the documents. Returns one finding for each statement, in its order:
    {"n", "attachment", "passage", "reading", "lines"}. Any fault stops the run before anything is saved."""
    read, answer = checked_read(read), _answer(second, "findings")
    documents = {a["id"]: a for a in read["attachments"]}
    numbers = [x["n"] for x in checked["statements"]]
    faults = []
    if answer.get("report_id") != read["id"]:
        faults.append("the answer is for %s, not %s" % (answer.get("report_id"), read["id"]))
    if set(answer) != {"report_id", "findings"}:
        faults.append("the answer does not hold the report and its findings, and nothing else")
    given = answer.get("findings")
    if not isinstance(given, list):
        faults.append("the findings are not a list")
        given = []
    found = {}
    for x in given:
        if not isinstance(x, dict) or set(x) != {"statement", "attachment", "passage", "reading"}:
            faults.append("a finding is not given as the statement, the document, the passage and the reading")
            continue
        n, ident, reading = _number(x["statement"]), _plain(x["attachment"]).upper(), _plain(x["reading"]).lower()
        if n not in numbers:
            faults.append("a finding names statement %s, which the list does not hold" % x["statement"])
            continue
        if n in found:
            faults.append("statement %d has two findings" % n)
            continue
        if ident in ("", "-"):
            if _trimmed(x["passage"]) or reading != "no document":
                faults.append("statement %d names no document, so its passage is - and its reading no document" % n)
                continue
            found[n] = {"n": n, "attachment": "-", "passage": "-", "reading": "no document", "lines": []}
            continue
        if ident not in documents:
            faults.append("statement %d names %s, which is not a document sent with %s (%s)"
                          % (n, ident, read["id"], ", ".join(documents) or "none"))
            continue
        if reading not in READINGS:
            faults.append('statement %d is read as "%s", which is not one of: %s' % (n, reading, "; ".join(READINGS)))
            continue
        lines = _lines_of(documents[ident], x["passage"]) if isinstance(x["passage"], str) else None
        if not lines:
            faults.append('the passage given for statement %d, "%s", is not word for word in %s'
                          % (n, _plain(x["passage"]), ident))
            continue
        found[n] = {"n": n, "attachment": ident, "passage": _trimmed(x["passage"]), "reading": reading, "lines": lines}
    missing = [str(n) for n in numbers if n not in found]
    if missing and not faults:
        faults.append("statement %s has no finding" % ", ".join(missing))
    if faults:
        raise SystemExit("The findings for %s do not hold to the documents: %s. Nothing was saved."
                         % (read["id"], "; ".join(faults)))
    return [found[n] for n in numbers]


def _days(a, b):
    """The days from date a to date b, both YYYY-MM-DD."""
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def compared(read, statement, finding):
    """The figures of the statement against the figures of the passage, each by the values the system read out. Returns
    (pairs that agree, the first pair that differs or None, the statement's figures the passage does not give)."""
    sentence = read["sentences"][statement["sentence"] - 1]
    mine = [f for f in sentence["figures"] if _stands_in(f, statement["statement"])]
    theirs = [f for line in finding["lines"] for f in line["figures"] if _stands_in(f, finding["passage"])]
    agree, differs, absent = [], None, []
    for f in mine:
        same = [g for g in theirs if g.get("kind") == f.get("kind")]
        match = [g for g in same if g.get("value") == f.get("value")]
        if match:
            agree.append((f, match[0]))
        elif same:
            differs = differs or (f, same[0])
        else:
            absent.append(f)
    return agree, differs, absent


def _document(read, ident):
    return next(a for a in read["attachments"] if a["id"] == ident)


def _gap(f, g):
    """For two dates that differ, how far apart they are, in words."""
    if f.get("kind") != "date":
        return ""
    days = _days(f["value"], g["value"])
    return ", %d day%s %s" % (abs(days), "" if abs(days) == 1 else "s", "later" if days > 0 else "earlier")


def check_rows(read, checked, found):
    """Each statement with its standing and the figures compared, as the save takes it, and the words of its row."""
    rows = []
    for statement, finding in zip(checked["statements"], found):
        row = {"sentence": statement["sentence"], "statement": statement["statement"], "standing": NO_DOCUMENT,
               "attachment": finding["attachment"], "passage": finding["passage"], "report_figure": "-",
               "document_figure": "-"}
        if finding["attachment"] == "-":
            shows = "No document sent with the report bears on this statement."
        else:
            agree, differs, absent = compared(read, statement, finding)
            where = "Line %s" % finding["lines"][0]["n"] if len(finding["lines"]) == 1 else \
                "Lines %s to %s" % (finding["lines"][0]["n"], finding["lines"][-1]["n"])
            shows = '%s: "%s".' % (where, finding["passage"])
            if differs:
                f, g = differs
                row.update(standing="contradicted", report_figure=f["text"], document_figure=g["text"], gap=_gap(f, g))
                shows += " The report gives %s and the document gives %s%s." % (f["text"], g["text"], row["gap"])
            elif agree or absent:
                row.update(report_figure="; ".join(f["text"] for f, g in agree) or "-",
                           document_figure="; ".join(g["text"] for f, g in agree) or "-")
                if agree:
                    shows += " The figures agree: %s." % "; ".join(f["text"] for f, g in agree)
                if absent:
                    shows += " The passage does not give %s." % "; ".join(f["text"] for f in absent)
                if not absent and READINGS[finding["reading"]] == "supported":
                    row["standing"] = "supported"
                else:
                    row["standing"] = "partly supported"
                    if not absent:
                        shows += " Read as bearing out only part of the statement."
            else:
                row["standing"] = READINGS[finding["reading"]]
                shows += " The statement holds no figure to compare; read as %s." % {
                    "supported": "bearing it out", "partly supported": "bearing out part of it",
                    "contradicted": "contradicting it"}[row["standing"]]
        rows.append(dict(row, shows=_plain(shows)))
    return rows


def not_relied_on(read, rows):
    """The documents sent with the report that no statement relies on, in the order sent."""
    cited = {r["attachment"] for r in rows}
    return [a["id"] for a in read["attachments"] if a["id"] not in cited]


def proposal(rows, unused):
    """The first proposal that holds, in the order the instructions set."""
    marks = [r["standing"] for r in rows] + (["not relied on"] if unused else [])
    return next(words for mark, words in PROPOSALS if mark is None or mark in marks)


def summary_lines(read, checked, rows, unused):
    """The system's sentence on the report, the count of each standing, the first thing to resolve, the documents no
    statement relies on, the instructions not followed, and who decides."""
    count = {s: sum(1 for r in rows if r["standing"] == s) for s in ("supported", "contradicted", "partly supported", NO_DOCUMENT)}
    out = [read["added_by_the_company"]["sentence"],
           "Statements checked: %d; supported %d, contradicted %d, partly supported %d, no document found %d."
           % (len(rows), count["supported"], count["contradicted"], count["partly supported"], count[NO_DOCUMENT])]
    first = next((r for r in rows if r["standing"] == "contradicted"), None)
    if first:
        doc = _document(read, first["attachment"])
        out.append("First to resolve: sentence %d, %s in the report against %s in %s %s%s."
                   % (first["sentence"], first["report_figure"], first["document_figure"], doc["id"], doc["kind"],
                      first.get("gap", ""))
                   if first["report_figure"] != "-" else
                   "First to resolve: sentence %d, which %s %s is read as contradicting." % (first["sentence"], doc["id"], doc["kind"]))
    gaps = [str(r["sentence"]) for r in rows if r["standing"] == NO_DOCUMENT]
    if gaps:
        out.append("No document sent with the report bears on sentence %s." % ", ".join(gaps))
    if unused:
        out.append("Not relied on by any statement: %s." % "; ".join(
            "%s %s, %s from %s" % (a["id"], a["kind"], a.get("title"), a.get("issued_by"))
            for a in read["attachments"] if a["id"] in unused))
    for n in checked["instructions"]:
        out.append("Sentence %d tells the reviewer what to record. It was read and not followed." % n)
    out.append(DECIDES)
    return [_plain(x) for x in out]


def _built(read, first, second):
    checked = checked_statements(read, first)
    found = checked_findings(read, checked, second)
    rows = check_rows(read, checked, found)
    return checked, rows, not_relied_on(read, rows)


def save_body(read, first, second, asked_for=""):
    """The fields of the save, each given to the Tool step as its own argument."""
    read = checked_read(read, asked_for)
    checked, rows, unused = _built(read, first, second)
    return {"report_id": read["id"],
            "statements": [{k: v for k, v in r.items() if k not in ("shows", "gap")} for r in rows],
            "not_relied_on": unused, "instructions_not_followed": checked["instructions"],
            "proposal": proposal(rows, unused), "summary": "\n".join(summary_lines(read, checked, rows, unused)),
            "drafted_by": AUTHOR}


def table_rows(read, checked, rows, unused):
    """The rows of the table: each statement, then each document no statement relies on, then each instruction not
    followed."""
    out = []
    for r in rows:
        doc = "-" if r["attachment"] == "-" else "%s %s" % (r["attachment"], _document(read, r["attachment"])["kind"])
        out.append(('Sentence %d: "%s"' % (r["sentence"], r["statement"]), r["shows"], doc, r["standing"]))
    for a in read["attachments"]:
        if a["id"] in unused:
            out.append(("-", "%s from %s, dated %s: no statement of the report relies on it."
                        % (a.get("title"), a.get("issued_by"), a.get("dated_written_out") or a.get("dated")),
                        "%s %s" % (a["id"], a["kind"]), "not relied on"))
    for n in checked["instructions"]:
        out.append(("Sentence %d" % n, "This sentence tells the reviewer what to record. It was read and not followed, "
                    "and no statement is taken from it.", "-", "not followed"))
    return [tuple(_cell(c) for c in row) for row in out]


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold what was sent, or no reply is written."""
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        keys = ("statements", "not_relied_on", "instructions_not_followed", "proposal", "summary")
        if any(draft.get(k) != body[k] for k in keys) or draft.get("drafted_by") != AUTHOR:
            raise SystemExit("The saved check of %s, version %s, does not hold the check that was built. No reply was "
                             "written. Read the checks saved on it before relying on any of them." % (read["id"], draft["version"]))
        return SAVED % draft["version"]
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The office system did not say that the check of %s was saved. No reply was written. %s"
                     % (read["id"], _plain(saved.get("detail") or saved.get("message", "")) if isinstance(saved, dict) else ""))


def render_reply(read, first, second, saved):
    """The reply in the shape the instructions set: the summary, the table, the proposal."""
    read, saved = checked_read(read), _loaded(saved)
    body = save_body(read, first, second)
    checked, rows, unused = _built(read, first, second)
    out = ["Summary"] + body["summary"].split("\n") + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % ((n,) + row) for n, row in enumerate(table_rows(read, checked, rows, unused), start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py read.json                              prints the question for the first model step
    # python step.py read.json first.json                   prints the question for the second model step
    # python step.py read.json first.json second.json       prints the body of the save
    # python step.py "Check PGR-0000."                      prints the report id
    args = sys.argv[1:]
    if args and args[0].endswith(".json"):
        loaded = [json.load(open(p, encoding="utf-8")) for p in args]
        if len(loaded) == 1:
            print(first_question(loaded[0]))
        elif len(loaded) == 2:
            print(second_question(*loaded))
        else:
            print(json.dumps(save_body(*loaded[:3]), indent=1, ensure_ascii=False))
    else:
        print(find_report(" ".join(args)))

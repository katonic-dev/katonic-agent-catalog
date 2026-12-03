"""Coding Query Review, the code steps of the workflow. Plain Python, standard library only.

The organisation's revenue system already does the whole of this job but the writing. One read of a coding query's case
gives the query as raised (the coder's text, the date, the document and version it was raised on, and each answer with
its origin) and what the system worked out: the patient, the encounter with its treating clinicians, each document with
its state, version and authenticator, each code with its code table entry, the status, the answer of record, whether the
document was amended after the query, the working days since an open query was raised and whether it is overdue, the
system's sentence where the answer of record and a final document differ, one measure for each item with a standing in
the words of the marks, a sentence and a source, and the proposal the rules give. So code writes every row of the review
and every line of its Summary from those fields and sentences, and the workflow has no model step: the coder's question
and the clinician's answers are quoted word for word, never judged.

find_query(message)             the one coding query id the message names, such as CQ-8401
checked_read(case, asked)       holds the read to the query asked for and to the parts the review is written from, or stops
review_rows(case)               the rows of the table: the coder's question, then one for each item the system measures
save_body(case)                 the body of save_coding_query_review: the query id, rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_coding_query_case returns and saved what save_coding_query_review returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

QUERY = r"(?i)\bCQ-\d+\b"
AUTHOR = "Coding Query Review (workflow form)"
NOTHING = "Nothing was saved."
MARKS = ("open", "overdue", "not overdue", "answered", "overtaken", "final", "preliminary", "amended", "recorded", "disagree", "rules silent")
STATUSES = ("open", "answered", "overtaken")
OPEN = "for the coding manager, the query is still open"
ANSWERED = "for the coding manager, answered by the clinician"
OVERTAKEN = "for the coding manager, overtaken by an amended document"
DISAGREE = "for the coding manager, the records disagree"
SILENT = "for the coding manager, the rules are silent"
READ_KEYS = ("id", "patient_id", "encounter_id", "text", "raised_on_document", "raised_on_version", "answers",
             "added_by_the_organisation")
WORKED_KEYS = ("raised_on_written_out", "patient", "encounter", "status", "answer_of_record", "working_days_since_raised",
               "overdue", "answer_and_document_differ_sentence", "item_measures", "proposal_the_rules_give")
MEASURE_KEYS = ("item", "standing", "sentence", "source")
QUESTION_ITEM = "the coder's question"
QUERY_ITEM = "the query"
OVERDUE_ITEM = "overdue"
OVERTAKEN_ITEM = "overtaken"
RECORD_ITEM = "the answer of record"
ENTRY_ITEM = "entry of "
DIFFER_ITEM = "the answer and the documents"
ITEM_CELLS = {"overdue": "the overdue rule", "overtaken": "the overtaken rule"}
NO_ANSWER = "No answer from the clinician is on record."
DECIDES = "The coding manager closes or chases the query, and the coder assigns the code from the clinician's documentation."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_query(message):
    """The one coding query id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (query_id: CQ-8401 or query_id CQ-8401), in the form as JSON ({"query_id": "CQ-8401"}), or with the field again
    after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for query in re.findall(QUERY, str(message or "")):
        query = query.upper()
        if query not in found:
            found.append(query)
    if not found:
        raise SystemExit("The message names no coding query. Give the query's id, for example CQ-8401. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one coding query, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _measures(case):
    return case["added_by_the_organisation"]["item_measures"]


def _of(case, item):
    return [m for m in _measures(case) if m["item"] == item]


def _silent(entry):
    return not entry or not entry.get("documentation_required")


def _wanted_items(case):
    """The items the read's own query, answers, documents and codes call for, in the system's order."""
    worked = case["added_by_the_organisation"]
    want = [QUERY_ITEM, OVERDUE_ITEM, OVERTAKEN_ITEM]
    record = worked["answer_of_record"]
    for answer in case["answers"]:
        want.append(RECORD_ITEM if answer == record else ENTRY_ITEM + "...")
    docs = sorted(worked["encounter"]["documents"], key=lambda x: (x["document"], x["version"]))
    want += ["%s version %s" % (x["document"], x["version"]) for x in docs]
    want += ["code %s" % c["code"] for c in worked["encounter"]["codes"]]
    if worked["answer_and_document_differ_sentence"]:
        want.append(DIFFER_ITEM)
    return want


def checked_read(case, asked=""):
    """The read of the coding query's case, held to the query asked for and to the parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_organisation"), dict):
        raise SystemExit("The read of the coding query did not come back as one coding query case. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the coding query that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = case["added_by_the_organisation"]
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    faults = []
    for m in _measures(case):
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("a measure lacks %s" % ", ".join(lacks))
        elif m["standing"] not in MARKS:
            faults.append('%s has the standing "%s", which is not one of: %s' % (m["item"], m["standing"], ", ".join(MARKS)))
        elif not _plain(m["sentence"]) or not _plain(m["item"]):
            faults.append("%s has no sentence" % (m["item"] or "a measure"))
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    items = [ENTRY_ITEM + "..." if m["item"].startswith(ENTRY_ITEM) else m["item"] for m in _measures(case)]
    if items != _wanted_items(case):
        faults.append("the measures are %s and the query, its answers, documents and codes give %s"
                      % ("; ".join(m["item"] for m in _measures(case)), "; ".join(_wanted_items(case))))
    else:
        faults += _standing_faults(case)
    if not faults and _proposal(case) != worked["proposal_the_rules_give"]:
        faults.append("the marks give the proposal %s and the read gives %s" % (_proposal(case), worked["proposal_the_rules_give"]))
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def _standing_faults(case):
    """Each standing against the fields of the read it rests on."""
    worked = case["added_by_the_organisation"]
    status, faults = worked["status"], []
    if status not in STATUSES:
        return ['the status is "%s", which is not one of: %s' % (status, ", ".join(STATUSES))]
    if _of(case, QUERY_ITEM)[0]["standing"] != status:
        faults.append("the query is %s and its measure is %s" % (status, _of(case, QUERY_ITEM)[0]["standing"]))
    overdue = _of(case, OVERDUE_ITEM)[0]
    if status == "open":
        days = worked["working_days_since_raised"]
        want = "overdue" if worked["overdue"] else "not overdue"
        if overdue["standing"] != want or not isinstance(days, int) or not overdue["sentence"].startswith("%d working day" % days):
            faults.append("the open query's overdue measure does not give %s working days and %s" % (days, want))
    elif overdue["standing"] != "recorded":
        faults.append("the query is %s and the overdue rule is marked %s" % (status, overdue["standing"]))
    overtaken = _of(case, OVERTAKEN_ITEM)[0]["standing"]
    if (overtaken == "overtaken") != (status == "overtaken") or overtaken not in ("overtaken", "recorded"):
        faults.append("the query is %s and the overtaken rule is marked %s" % (status, overtaken))
    record = worked["answer_of_record"]
    if record:
        row = _of(case, RECORD_ITEM)
        if status == "open" or row[0]["standing"] != "answered" or _plain(record.get("text")) not in _plain(row[0]["sentence"]):
            faults.append("the answer of record is not marked answered with its words")
    elif status == "answered":
        faults.append("the query is answered and the read gives no answer of record")
    for m in _measures(case):
        if m["item"].startswith(ENTRY_ITEM) and m["standing"] != "recorded":
            faults.append("%s is marked %s, not recorded" % (m["item"], m["standing"]))
    for x in worked["encounter"]["documents"]:
        row = _of(case, "%s version %s" % (x["document"], x["version"]))[0]
        if row["standing"] != x["state"]:
            faults.append("%s is %s and marked %s" % (row["item"], x["state"], row["standing"]))
    for c in worked["encounter"]["codes"]:
        row = _of(case, "code %s" % c["code"])[0]
        entry = c.get("code_table_entry")
        if _silent(entry) and row["standing"] != "rules silent":
            faults.append("the code table gives %s no requirement and it is marked %s" % (c["code"], row["standing"]))
        elif not _silent(entry) and (row["standing"] != "recorded" or entry["documentation_required"] not in row["sentence"]):
            faults.append("%s is not recorded with the documentation its table entry requires" % c["code"])
    differ = worked["answer_and_document_differ_sentence"]
    if differ and (_of(case, DIFFER_ITEM)[0]["standing"] != "disagree" or _of(case, DIFFER_ITEM)[0]["sentence"] != differ):
        faults.append("the answer and the documents differ and the measure is not marked disagree with the system's sentence")
    if [m for m in _measures(case) if m["standing"] == "disagree" and m["item"] != DIFFER_ITEM]:
        faults.append("an item other than the answer and the documents is marked disagree")
    return faults


def _proposal(case):
    """Rule 8 of the instructions: the first of the five that holds."""
    marks = [m["standing"] for m in _measures(case)]
    if "overtaken" in marks:
        return OVERTAKEN
    if "disagree" in marks:
        return DISAGREE
    if "rules silent" in marks:
        return SILENT
    if _of(case, QUERY_ITEM)[0]["standing"] == "answered":
        return ANSWERED
    return OPEN


def _row(item, shows, source, mark):
    return {"item": _plain(item), "what_the_records_show": _plain(shows), "source": _plain(source) or "-", "mark": mark}


def review_rows(case):
    """The coder's question first, then one row for each measure the system gives, in its order. What the records show
    is the system's sentence whole, and the mark is the system's standing."""
    worked = case["added_by_the_organisation"]
    asked = '"%s" Raised %s on the %s version %s.' % (_plain(case["text"]), worked["raised_on_written_out"],
                                                   case["raised_on_document"], case["raised_on_version"])
    rows = [_row(QUESTION_ITEM, asked, case["id"], "recorded")]
    for m in _measures(case):
        rows.append(_row(ITEM_CELLS.get(m["item"], m["item"]), m["sentence"], m["source"], m["standing"]))
    return rows


def summary_lines(case):
    """At most four lines; the Saved line is the last and is written once the system has said the draft was saved."""
    worked = case["added_by_the_organisation"]
    patient = worked["patient"] or {}
    lines = ["%s: %s %s, %s, raised %s on the %s version %s; %s." % (
        case["id"], patient.get("id") or case["patient_id"], patient.get("name") or "", worked["encounter"]["id"],
        worked["raised_on_written_out"], case["raised_on_document"], case["raised_on_version"], worked["status"])]
    if worked["answer_of_record"]:
        shows = _of(case, RECORD_ITEM)[0]["sentence"]
    else:
        shows = NO_ANSWER
    if worked["status"] == "open":
        shows += " " + _of(case, OVERDUE_ITEM)[0]["sentence"]
    lines.append(shows)
    found = [m["sentence"] for m in _measures(case) if m["standing"] in ("overtaken", "disagree", "rules silent")]
    if found:
        lines.append(" ".join(found))
    settle = ["the answer of record and the %s, where the records disagree" % m["source"] for m in _measures(case) if m["standing"] == "disagree"]
    settle += ["%s, where the rules are silent" % m["item"] for m in _measures(case) if m["standing"] == "rules silent"]
    lines.append(DECIDES + (" To settle first: %s." % "; ".join(settle) if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_coding_query_review, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"query_id": case["id"], "rows": review_rows(case), "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The revenue system did not say that the review of coding query %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of coding query %s, version %s, does not hold the review that was built. No reply "
                         "was written. Read the reviews saved on the query before relying on any of them."
                         % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the review is saved as a draft. The query and the codes are unchanged." % draft["version"],
        "", "Draft coding query review. For the coding manager. Not issued.", "",
        "| # | Item | What the records show | Source | Mark |",
        "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "Review coding query CQ-8401."     prints the query id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_query(" ".join(sys.argv[1:])))

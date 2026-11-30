"""Coding Query Review, the code steps of the workflow. Plain Python, standard library only.

The organisation's revenue system already does the whole of this job's judging. One read of the coding query measures
each item against the coding rules CO-1 to CO-6 and gives it a standing (open, overdue, not overdue, answered,
overtaken, final, preliminary, amended, recorded, disagree, rules silent) with the system's own sentence and its
source: the query and its status, the overdue rule, whether the query is overtaken, each answer with its origin, each
document with its state, version and authenticator, each code with what the code table requires, and where the answer
of record and a final document differ. It also gives the patient, the encounter, the date raised written out and the
proposal its rules give. So code writes every row of the review, every line of the summary and the proposal from
those fields, and there is no model step: nothing is left for a reader to judge.

find_query_id(message)             the one coding query id in the message
checked_read(read, asked_for)      the read as a Python value, or a stop: the query asked for, with every part
save_body(read, asked_for)         the arguments of save_coding_query_review: the rows, the proposal, the summary, the author
render_reply(read, saved)          the reply, in the shape the agent's instructions set

read is what get_coding_query_case returns and saved what save_coding_query_review returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re

QUERY_ID = r"\bCQ-\d{4}\b"
AUTHOR = "Coding Query Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
MARKS = ("open", "overdue", "not overdue", "answered", "overtaken", "final", "preliminary", "amended", "recorded",
         "disagree", "rules silent")
STATUSES = ("open", "answered", "overtaken")
OVERTAKEN = "for the coding manager, overtaken by an amended document"
DISAGREE = "for the coding manager, the records disagree"
SILENT = "for the coding manager, the rules are silent"
ANSWERED = "for the coding manager, answered by the clinician"
OPEN = "for the coding manager, the query is still open"
FIRST = {OVERTAKEN: "the coding manager first notes that the query was overtaken by the amended document",
         DISAGREE: "the coding manager first settles with the clinicians the answer of record and the final document "
                   "that disagree, as neither is chosen here",
         SILENT: "the coding manager first decides how a code the code table gives no documentation requirement for is "
                 "dealt with",
         ANSWERED: "", OPEN: ""}
HEADING = "Draft coding query review. For the coding manager. Not issued."
TABLE_HEAD = "| # | Item | What the records show | Source | Mark |"
READ_KEYS = ("id", "patient_id", "encounter_id", "text", "raised_on_document", "raised_on_version",
             "added_by_the_organisation")
ADDED_KEYS = ("raised_on_written_out", "patient", "encounter", "status", "answer_of_record", "item_measures",
              "proposal_the_rules_give")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_query_id(message):
    """The one coding query id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(QUERY_ID, (message or "").upper())))
    if len(found) != 1:
        raise SystemExit("The message must name one coding query by its id, for example CQ-8401. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(read, asked_for=""):
    """The read of the coding query as a Python value, or a stop: it must be the query asked for, hold every part the
    review is written from, measure the query first with the status the system gives, then the overdue rule and
    whether it is overtaken, give a measure for the answer of record where there is one and for each code on the
    encounter, and give each measure a standing of the closed list, a sentence, a source and a rule."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id"):
        raise SystemExit("The coding query was not read. %s" % NOTHING)
    if asked_for and read["id"] != asked_for:
        raise SystemExit("The message names %s and the coding query that was read is %s. %s"
                         % (asked_for, read["id"], NOTHING))
    added = read.get("added_by_the_organisation") or {}
    missing = [k for k in READ_KEYS if k not in read] + [k for k in ADDED_KEYS if k not in added]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the review cannot be written from it. %s"
                         % (read["id"], ", ".join(missing), NOTHING))
    measures = added["item_measures"] or []
    items = [m.get("item") for m in measures]
    for m in measures:
        if (m.get("standing") not in MARKS or not _plain(m.get("sentence")) or not _plain(m.get("item"))
                or not _plain(m.get("rule"))):
            raise SystemExit("The measure of %s on %s has no sentence, no item or a standing outside the list. %s"
                             % (m.get("item"), read["id"], NOTHING))
    codes = ["code %s" % c.get("code") for c in (added["encounter"] or {}).get("codes") or []]
    if (items[:3] != ["the query", "overdue", "overtaken"] or len(set(items)) != len(items)
            or [i for i in items if i.startswith("code ")] != codes
            or ("the answer of record" in items) != bool(added["answer_of_record"])):
        raise SystemExit("The read of %s does not measure the query, the overdue rule, whether it is overtaken, the "
                         "answer of record and each code on the encounter, each once. %s" % (read["id"], NOTHING))
    if added["status"] not in STATUSES or measures[0]["standing"] != added["status"]:
        raise SystemExit("The status of %s and the standing of the query do not agree. %s" % (read["id"], NOTHING))
    if (measures[2]["standing"] == "overtaken") != (added["status"] == "overtaken"):
        raise SystemExit("The status of %s and the measure of whether it is overtaken do not agree. %s"
                         % (read["id"], NOTHING))
    return read


def proposal_for(standings):
    """The first proposal of the instructions' list that holds, from the standing of the query and of each item. A row
    marked overdue or not overdue changes nothing."""
    marks = set(standings)
    if "overtaken" in marks:
        return OVERTAKEN
    if "disagree" in marks:
        return DISAGREE
    if "rules silent" in marks:
        return SILENT
    if standings and standings[0] == "answered":
        return ANSWERED
    return OPEN


def question_row(read):
    """The first row: the coder's question word for word, in quotation marks, with the date raised and the document."""
    added = read["added_by_the_organisation"]
    return {"item": "the coder's question",
            "what_the_records_show": "\"%s\" Raised on %s on the %s version %s." % (
                _plain(read["text"]), _plain(added["raised_on_written_out"]), _plain(read["raised_on_document"]),
                read["raised_on_version"]),
            "source": read["id"], "mark": "recorded"}


def row_of(m):
    """One row from one measure of the system. The Item cell is the item as the system names it, after the rule the
    system measured it by, so that an item named overdue or overtaken never reads as a mark of that name."""
    return {"item": "%s %s" % (_plain(m["rule"]), _plain(m["item"])), "what_the_records_show": _plain(m["sentence"]),
            "source": _plain(m.get("source")) or "-", "mark": m["standing"]}


def summary_lines(read, proposal):
    """The lines of the summary before the Saved line: the query, what the records show, and what a person decides.
    No count of marks."""
    added = read["added_by_the_organisation"]
    patient = added["patient"] or {}
    measures = added["item_measures"]
    lines = ["%s: %s %s, encounter %s, raised %s on the %s version %s; status %s." % (
        read["id"], read["patient_id"], _plain(patient.get("name")), read["encounter_id"],
        _plain(added["raised_on_written_out"]), _plain(read["raised_on_document"]), read["raised_on_version"],
        added["status"])]
    answer = next((m for m in measures if m["item"] == "the answer of record"), None)
    shown = [_plain(answer["sentence"])] if answer else ["No answer from the clinician is in the record."]
    if added["status"] == "open":
        shown.append(_plain(measures[1]["sentence"]))
    shown += [_plain(m["sentence"]) for m in measures if m["standing"] in ("overtaken", "disagree", "rules silent")]
    lines.append(" ".join(shown))
    decide = "The coding manager closes or chases the query and the coder assigns the code from the clinician's documentation"
    lines.append(decide + ("; %s." % FIRST[proposal] if FIRST[proposal] else "."))
    return lines


def save_body(read, asked_for=""):
    """The arguments of save_coding_query_review: the coder's question, one row for each measure, the proposal, the
    summary and the author. The proposal code works out must be the one the system's rules give, or the run stops."""
    read = checked_read(read, asked_for)
    added = read["added_by_the_organisation"]
    measures = added["item_measures"]
    proposal = proposal_for([m["standing"] for m in measures])
    if proposal != added["proposal_the_rules_give"]:
        raise SystemExit("The proposal the standings of %s give is \"%s\" and the revenue system's rules give \"%s\". %s"
                         % (read["id"], proposal, added["proposal_the_rules_give"], NOTHING))
    rows = [question_row(read)] + [row_of(m) for m in measures]
    return {"query_id": read["id"], "rows": rows, "proposal": proposal,
            "summary": "\n".join(summary_lines(read, proposal)), "drafted_by": AUTHOR}


def render_reply(read, saved):
    """The reply in the shape the instructions set. It is written only when the system said the draft was applied and
    the saved draft holds the rows and the proposal that code built from the same read."""
    body = save_body(read)
    saved = _loaded(saved)
    if not isinstance(saved, dict) or saved.get("applied") is not True:
        said = _plain((saved or {}).get("detail") or (saved or {}).get("message") or "no answer") if isinstance(saved, dict) else "no answer"
        raise SystemExit("The revenue system did not say the review of %s was applied: %s. Read the reviews saved on %s "
                         "before starting again." % (body["query_id"], said, body["query_id"]))
    draft = saved.get("draft") or {}
    if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
        raise SystemExit("The draft the revenue system saved on %s is not the review that was built. Read the reviews "
                         "saved on %s." % (body["query_id"], body["query_id"]))
    lines = ["Summary"] + body["summary"].split("\n")
    lines.append("Saved: version %s of the review is saved as a draft. The query and the codes are unchanged."
                 % draft.get("version"))
    lines += ["", HEADING, "", TABLE_HEAD, "|---|---|---|---|---|"]
    for n, row in enumerate(body["rows"], 1):
        lines.append("| %d | %s | %s | %s | %s |" % (n, row["item"], row["what_the_records_show"], row["source"], row["mark"]))
    lines += ["", "Proposal: " + body["proposal"]]
    return "\n".join(lines)

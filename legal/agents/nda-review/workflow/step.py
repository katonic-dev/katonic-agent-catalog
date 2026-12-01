"""NDA Review, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The legal system's read gives every row of the review: the term or check, the rule, the
standing in the words of the marks and the system's sentence with every clause, figure and record, the playbook's standard
wording for each term that is not standard, and then the proposal its rules give. The chat form's instructions tell the
model to judge no row again, to quote each sentence in full and to give the system's proposal. So nothing is left for a
model to judge. The code here does the rest:

find_nda_id(message)           the one NDA id in the message
checked_rows(read, asked_for)  holds the system's rows to the NDA that was read and to the rules' order, or stops
save_body(read, asked_for)     the body of save_nda_review
render_reply(read, saved)      the reply, in the shape the chat form's instructions set

read is what get_nda_review returns and saved what save_nda_review returns. A function that cannot go on stops with one
plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

NDA_ID = r"\bNDA-\d{4}\b"
AUTHOR = "NDA Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
MARKS = ("present", "missing", "standard", "fallback", "beyond the fallback", "nothing found", "control point", "disagree",
         "rules silent")
FIRST = "Required terms present"
OUTSIDE = "Clauses outside the playbook"
LAST = "Open matters check"
MISSING = "Missing, "
OUTSIDE_ONE = "Outside the playbook, clause "
POSITIONS = ("Confidentiality period", "Governing law", "Non-solicitation", "Return or destruction", "Residuals and damages")
REQUIRED = ("definition of confidential information", "obligations of the receiving party", "confidentiality period",
            "return or destruction", "governing law")
POSITION_MARKS = ("standard", "fallback", "beyond the fallback", "disagree")
ORDER = ((("rules silent",), "for commercial counsel, the playbook does not cover it"),
         (("disagree",), "for commercial counsel, the records disagree"),
         (("control point",), "for commercial counsel, a control point first"),
         (("missing",), "for commercial counsel, required terms missing"),
         (("beyond the fallback",), "for the general counsel, positions beyond the fallback"),
         (("fallback",), "for commercial counsel, fallback positions to decide"))
OTHERWISE = "for commercial counsel, the NDA follows the playbook"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
NOT_STANDARD = ("fallback", "beyond the fallback")   # the rows the system gives a reply point for
CONTROL_WORDS = ("The row names the record and no motive",)
DISAGREE_WORDS = ("neither is chosen",)
HEADING = "Draft NDA review. For commercial counsel. Not issued."
COLUMNS = "| # | Term or check | What the NDA says | Playbook | Mark |"
RULE_LINE = "|---|---|---|---|---|"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text. On a cluster an MCP tool's output
    comes as {"content": [{"type": "text", "text": "<the JSON answer>"}]}: the text is the value."""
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


def find_nda_id(message):
    """The one NDA id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(NDA_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one NDA by its id, for example NDA-0000. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def expected_items(rows):
    """The rows the rules' order asks for, given the missing terms and the clauses outside the playbook the rows name:
    the required terms present; each missing term; each position whose term is not missing; the clauses outside the
    playbook (one row, or a row for each clause); the open matters check."""
    items = [r.get("item") if isinstance(r, dict) else None for r in rows]
    missing = [i for i in items if isinstance(i, str) and i.startswith(MISSING)]
    outside = [i for i in items if isinstance(i, str) and i.startswith(OUTSIDE_ONE)]
    gone = {i[len(MISSING):].lower() for i in missing}
    return [FIRST] + missing + [p for p in POSITIONS if p.lower() not in gone] + (outside or [OUTSIDE]) + [LAST]


def fits(item, mark):
    """Whether a row of this kind can carry this mark."""
    if item == FIRST:
        return mark == "present"
    if item.startswith(MISSING):
        return mark == "missing" and item[len(MISSING):] in REQUIRED
    if item in POSITIONS:
        return mark in POSITION_MARKS
    if item == OUTSIDE:
        return mark == "nothing found"
    if item.startswith(OUTSIDE_ONE):
        return mark == "rules silent"
    if item == LAST:
        return mark in ("nothing found", "control point")
    return False


def reply_point_faults(rows, points):
    """A reply point is the playbook's standard wording for a clause of a row marked fallback or beyond the fallback."""
    faults = []
    open_rows = [r for r in rows if isinstance(r, dict) and r.get("standing") in NOT_STANDARD]
    if not isinstance(points, list):
        return ["the reply points are not a list"]
    if open_rows and not points:
        faults.append("rows are marked fallback or beyond the fallback and the system gives no reply point")
    for p in points:
        if not isinstance(p, dict) or not _plain(p.get("standard_wording")) or not p.get("clause"):
            faults.append("a reply point has no clause or no standard wording")
            continue
        named = r"\bclause %s\b" % re.escape(str(p["clause"]))
        if not any(re.search(named, ("%s %s" % (r.get("item"), r.get("sentence"))).lower()) for r in open_rows):
            faults.append("the reply point for clause %s is for no row marked fallback or beyond the fallback" % p["clause"])
    return faults


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the NDA that was read. Returns the rows in the rules' order. Any fault stops the run
    before anything is saved. No figure is worked out here and no row is judged again: the code only checks that the
    read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not read.get("counterparty") \
            or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The NDA was not read. %s" % NOTHING)
    nid, added = read["id"], read["added_by_the_company"]
    if asked_for and nid != asked_for:
        raise SystemExit("The message names %s and the NDA that was read is %s. %s" % (asked_for, nid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows for %s. %s" % (nid, NOTHING))
    faults = []
    got = [r.get("item") if isinstance(r, dict) else None for r in rows]
    if got != expected_items(rows):
        faults.append("the rows are not one for each term and check in the rules' order")
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        elif isinstance(row.get("item"), str) and not fits(row["item"], row["standing"]):
            faults.append('the row %s has the mark "%s", which that row cannot have' % (name, row["standing"]))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")):
            faults.append("the row %s has no sentence or no rule" % name)
        if row.get("standing") == "control point" and not any(w in str(row.get("sentence")) for w in CONTROL_WORDS):
            faults.append("the control point row %s does not say that it names the record and no motive" % name)
        if row.get("standing") == "disagree" and not any(w in str(row.get("sentence")).lower() for w in DISAGREE_WORDS):
            faults.append("the row %s marked disagree does not say that neither record is chosen" % name)
    faults += reply_point_faults(rows, added.get("reply_points"))
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    if added.get("proposal_the_rules_give") != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(marks)))
    if faults:
        raise SystemExit("The system's review of %s does not hang together: %s. %s" % (nid, "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the case, the rows by mark, the control points, who decides."""
    added = read["added_by_the_company"]
    out = ["NDA review of %s, %s (%s), %s, for %s; asked for by %s; received %s; binds %s."
           % (read["id"], read.get("counterparty"), read.get("country"), "mutual" if read.get("mutual") else "not mutual",
              read.get("purpose"), read.get("requested_by_name"), added.get("received_written_out"), read.get("binds")),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the record that holds it and no motive." % "; ".join(control))
    beyond = any(r["standing"] == "beyond the fallback" for r in rows)
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append("Commercial counsel decides each position%s%s."
               % (", and the general counsel each position beyond the fallback" if beyond else "",
                  (", after settling: " + "; ".join(settle)) if settle else ""))
    return [_plain(x) for x in out]


def reply_lines(read):
    """The draft reply to the counterparty: one line for each reply point the system gives, with its clause, its
    position and the playbook's standard wording. Nothing is sent."""
    points = read["added_by_the_company"].get("reply_points") or []
    if not points:
        return []
    return ["Draft reply to %s. Not sent." % _plain(read.get("counterparty"))] + \
        ['Clause %s (%s): "%s"' % (p["clause"], _plain(p.get("position")), _plain(p["standard_wording"])) for p in points]


def save_body(read, asked_for=""):
    """The body of save_nda_review: one row for each row the system gives, with its term or check, sentence, rule and
    mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"term_or_check": _plain(r["item"]), "what_the_nda_says": _plain(r["sentence"]),
                      "playbook": _plain(r["rule"]), "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"] or saved.get("nda_id") != read["id"]:
            raise SystemExit("The saved draft for %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the reviews saved on the NDA before relying on any of them."
                             % (read["id"], draft["version"]))
        return ("Saved: version %s of the NDA review is saved as a draft. No term was accepted and no reply was sent."
                % draft["version"])
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The legal system did not say that the review of %s was saved. No reply was written." % read["id"])


def render_reply(read, saved):
    """The reply in the chat form's shape. Every figure and sentence is the system's, from the read of the NDA."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["rule"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    points = reply_lines(read)
    if points:
        out += [""] + points
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                prints the body of the save
    # python step.py "Review NDA NDA-0000."   prints the NDA id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_nda_id(" ".join(sys.argv[1:])))

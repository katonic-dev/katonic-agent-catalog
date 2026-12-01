"""Signature Packet Check, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The legal system's read gives every row of the check: the check, the rule, the standing in
the words of the marks and the system's sentence with every clause, figure, person and record, and then the proposal its
rules give. The chat form's instructions tell the model to judge no row again, to quote each sentence in full and to give
the system's proposal. So nothing is left for a model to judge. The code here does the rest:

find_packet_id(message)        the one signature packet id in the message
checked_rows(read, asked_for)  holds the system's rows to the packet that was read and to the rules' order, or stops
save_body(read, asked_for)     the body of save_signature_packet_check
render_reply(read, saved)      the reply, in the shape the chat form's instructions set

read is what get_signature_packet_check returns and saved what save_signature_packet_check returns. A function that cannot
go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

PACKET_ID = r"\bSIG-\d{4}\b"
AUTHOR = "Signature Packet Check (workflow form)"
NOTHING = "Nothing was checked or saved."
MARKS = ("same", "differs", "within authority", "no authority", "met", "control point", "disagree", "rules silent")
FIRST = "Final against approved"
DIFFERS = "Differs, clause "
AFTER = ("Signatory's authority", "Entity in the signature block", "Signatory and approver")
ROW_MARKS = {"Final against approved": ("same",),
             "Signatory's authority": ("within authority", "no authority", "disagree", "rules silent"),
             "Entity in the signature block": ("met", "disagree"),
             "Signatory and approver": ("met", "control point")}
ORDER = ((("rules silent",), "for commercial counsel, the rules do not cover it"),
         (("disagree",), "for commercial counsel, the records disagree"),
         (("control point",), "for commercial counsel, a control point first"),
         (("differs",), "back to commercial counsel, the final differs from the approved version"),
         (("no authority",), "back to the requester, a signatory with authority"))
OTHERWISE = "for commercial counsel, ready for signature"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
CONTROL_WORDS = ("The row names the record and no motive",)
DISAGREE_WORDS = ("neither is chosen",)
HEADING = "Draft signature packet check. For commercial counsel. Not issued."
COLUMNS = "| # | Check | What the packet shows | Rule | Mark |"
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


def find_packet_id(message):
    """The one signature packet id the message names. No id, or two different ids, stops the run. The id of the
    agreement or NDA the packet is for is not a packet id and is left alone."""
    found = sorted(set(re.findall(PACKET_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one signature packet by its id, for example SIG-0000. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def expected_items(rows, differ):
    """The rows the rules' order asks for: Final against approved; a row for each clause that differs, in the order the
    system lists them; then the signatory's authority, the entity in the signature block, the signatory and approver."""
    items = [r.get("item") if isinstance(r, dict) else None for r in rows]
    differs = [i for i in items if isinstance(i, str) and i.startswith(DIFFERS)]
    numbers = [re.match(r"(\d+)", i[len(DIFFERS):]) for i in differs]
    if [int(n.group(1)) if n else None for n in numbers] != [int(n) for n in differ or []]:
        return [FIRST] + ["%s%s" % (DIFFERS, n) for n in differ or []] + list(AFTER)
    return [FIRST] + differs + list(AFTER)


def fits(item, mark):
    """Whether a row of this kind can carry this mark."""
    if item.startswith(DIFFERS):
        return mark == "differs"
    return mark in ROW_MARKS.get(item, ())


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the packet that was read. Returns the rows in the rules' order. Any fault stops the run
    before anything is saved. No figure is worked out here and no row is judged again: the code only checks that the
    read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not read.get("for_id") \
            or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The signature packet was not read. %s" % NOTHING)
    sid, added = read["id"], read["added_by_the_company"]
    if asked_for and sid != asked_for:
        raise SystemExit("The message names %s and the packet that was read is %s. %s" % (asked_for, sid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows for %s. %s" % (sid, NOTHING))
    faults = []
    got = [r.get("item") if isinstance(r, dict) else None for r in rows]
    if got != expected_items(rows, added.get("clauses_that_differ")):
        faults.append("the rows are not one for each check, and one for each clause that differs, in the rules' order")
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
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    if added.get("proposal_the_rules_give") != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(marks)))
    if faults:
        raise SystemExit("The system's check of %s does not hang together: %s. %s" % (sid, "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the case, the rows by mark, the control points, who decides."""
    added, record = read["added_by_the_company"], read.get("for_record") or {}
    party = record.get("counterparty") or record.get("customer_id")
    approver = ((read.get("approved_version") or {}).get("approved_by")) or "none named"
    out = ["Signature packet check of %s, for %s (%s) with %s; prepared by %s; version approved by %s on %s; signatory %s; "
           "the counterparty's signatory %s."
           % (read["id"], read["for_id"], read.get("kind"), party, read.get("prepared_by"), approver,
              added.get("approved_written_out"), read.get("company_signatory"), read.get("counterparty_signatory")),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the record that holds it and no motive." % "; ".join(control))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append("Commercial counsel decides whether the packet is released for signature, and only the named signatory "
               "signs it%s." % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return [_plain(x) for x in out]


def save_body(read, asked_for=""):
    """The body of save_signature_packet_check: one row for each row the system gives, with its check, sentence, rule and
    mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"check": _plain(r["item"]), "what_the_packet_shows": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"] or saved.get("packet_id") != read["id"]:
            raise SystemExit("The saved draft for %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the checks saved on the packet before relying on any of them."
                             % (read["id"], draft["version"]))
        return ("Saved: version %s of the signature packet check is saved as a draft. Nothing was released, signed or sent."
                % draft["version"])
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The legal system did not say that the check of %s was saved. No reply was written." % read["id"])


def render_reply(read, saved):
    """The reply in the chat form's shape. Every figure and sentence is the system's, from the read of the packet."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["rule"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                           prints the body of the save
    # python step.py "Check signature packet SIG-0000."  prints the packet id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_packet_id(" ".join(sys.argv[1:])))

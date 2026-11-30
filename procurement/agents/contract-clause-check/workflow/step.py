"""Contract Clause Check, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The procurement system's read gives every row of the check: the clause or check, the
rule, the standing in the words of the marks and the system's sentence with the clause and its figures, then the
proposal its rules give. The chat form's instructions tell the model to judge no row again, to quote each sentence in
full and to give the system's proposal. So nothing is left for a model to judge. The code here does the rest:

find_contract_id(message)     the one contract id in the message
checked_rows(read, asked_for) holds the system's rows to the draft that was read and to the rules' order, or stops
save_body(read, asked_for)    the body of save_clause_check
render_reply(read, saved)     the reply, in the shape the chat form's instructions set

read is what get_clause_check returns and saved what save_clause_check returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

CONTRACT_ID = r"\bCTR-\d{4}\b"
AUTHOR = "Contract Clause Check (workflow form)"
NOTHING = "Nothing was checked or saved."
MARKS = ("present", "missing", "within", "met", "deviation", "does not apply", "nothing found", "control point",
         "disagree", "rules silent")
CHECKS = ("Liability cap", "Payment terms", "Renewal", "Price adjustment")   # the rows after the missing clauses, in order
ORDER = ((("rules silent",), "for the procurement lead, the rules do not cover it"),
         (("disagree",), "for the procurement lead, the records disagree"),
         (("control point",), "for the procurement lead, a control point first"),
         (("missing",), "back to the category manager, required clauses missing"),
         (("deviation",), "for the procurement lead, deviations to decide"))
OTHERWISE = "for the procurement lead, the clauses follow the library"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
HEADING = "Draft clause check. For the procurement lead. Not issued."
COLUMNS = "| # | Clause or check | What the draft shows | Rule | Mark |"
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


def usd(amount):
    return "USD {:,.2f}".format(amount)


def find_contract_id(message):
    """The one contract id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CONTRACT_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one draft contract by its id, for example CTR-8650. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def rows_wanted(added):
    """The names of the rows in the order of the table, from what the system says is missing and outside the library. A
    missing clause's row also gives the clause's title after its id."""
    missing = ["Missing, %s" % m for m in added.get("missing") or []]
    outside = ["Outside the library, %s" % c for c in added.get("clauses_outside_the_library") or []] or ["Clauses outside the library"]
    return ["Required clauses present"] + missing + list(CHECKS) + outside + ["Signatory"]


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the draft contract that was read. Returns the rows in the order of the table: the
    required clauses present, each missing clause, the liability cap, the payment terms, the renewal, the price
    adjustment, the clauses outside the library and the signatory. Any fault stops the run before anything is saved. No
    figure is worked out here and no row is judged again: the code only checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The draft contract was not read. %s" % NOTHING)
    cid, added = read["id"], read["added_by_the_company"]
    if asked_for and cid != asked_for:
        raise SystemExit("The message names %s and the contract that was read is %s. %s" % (asked_for, cid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows for draft contract %s. %s" % (cid, NOTHING))
    faults = []
    want = rows_wanted(added)
    got = [r.get("item") if isinstance(r, dict) else None for r in rows]
    if len(got) != len(want) or not all(isinstance(g, str) and (g == w or (w.startswith("Missing, ") and g.startswith(w + " ")))
                                        for g, w in zip(got, want)):
        faults.append("the rows are not in the order of the table: the clauses present, each missing clause, %s, the "
                      "clauses outside the library and the signatory" % ", ".join(CHECKS))
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")):
            faults.append("the row %s has no sentence or no rule" % name)
        if name.startswith("-"):
            faults.append("a row has no name")
        if row.get("standing") == "control point" and "names the record" not in str(row.get("sentence")):
            faults.append("the control point row %s does not say that it names the records only" % name)
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    if added.get("proposal_the_rules_give") != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(marks)))
    if faults:
        raise SystemExit("The system's check of draft contract %s does not hang together: %s. %s" % (cid, "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the draft, the rows by mark, the control points, who decides."""
    added = read["added_by_the_company"]
    out = ["Draft contract %s, %s (%s), %s: %s, for %s; yearly value %s; submitted %s by %s; company signatory named %s."
           % (read["id"], read.get("vendor_name"), read.get("vendor_id"), read.get("kind"), read.get("what"),
              ", ".join(read.get("entities") or []), usd(read["yearly_value"]), added["submitted_written_out"],
              read.get("submitted_by_name"), read.get("company_signatory_name")),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    missing = [r["item"] for r in rows if r["standing"] == "missing"]
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    if missing:
        out.append("Each missing clause goes back to the category manager, %s; the procurement lead decides each deviation."
                   % read.get("category_manager_name"))
    else:
        out.append("The procurement lead decides each deviation%s." % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_clause_check: one row for each row the system gives, with its item, sentence, rule and mark as
    given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"clause_or_check": _plain(r["item"]), "what_the_draft_shows": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    cid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft for contract %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the clause checks saved on the contract before relying on any of them."
                             % (cid, draft["version"]))
        return "Saved: version %s of the clause check is saved as a draft. No clause was changed and nothing was signed." % draft["version"]
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The procurement system did not say that the clause check of contract %s was saved. No reply was written." % cid)


def render_reply(read, saved):
    """The reply in the chat form's shape. Every figure and sentence is the system's, from the read of the draft."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["rule"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                         prints the body of the save
    # python step.py "a message that names CTR-8650"   prints the contract id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_contract_id(" ".join(sys.argv[1:])))

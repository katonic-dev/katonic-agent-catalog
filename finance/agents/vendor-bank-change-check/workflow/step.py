"""Vendor Bank Change Check, the code steps of the workflow. Plain Python, standard library only.

This workflow has no model step. The payables system's read of a bank change request gives every row of the check: the
change asked, then one row for each vendor rule VB-1 to VB-9, each with its rule, its standing in the words of the marks
and the system's sentence, and then the proposal its rules give. The agent's instructions tell the model to judge no row
again, to quote each sentence in full and to give the system's proposal. So nothing is left for a model to judge, and
code does the whole job:

find_request_id(message)       the one bank change request id in the message or the form's field
checked_rows(read, asked_for)  holds the system's rows to the request and to the rules' order, or stops
save_body(read, asked_for)     the body of save_bank_change_check
render_reply(read, saved)      the reply, in the shape the agent's instructions set

read is what get_bank_change_check returns and saved what save_bank_change_check returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

REQUEST_ID = r"\bBCR-\d{4}\b"
AUTHOR = "Vendor Bank Change Check (workflow)"
NOTHING = "Nothing was checked or saved."
MARKS = ("control point", "signal", "not seen", "met", "not met", "does not apply", "disagree", "rules silent")
ITEMS = (("The change asked", "-"), ("How the request came", "VB-1"), ("Callback", "VB-2"), ("Bank country", "VB-3"),
         ("Payment due soon", "VB-4"), ("Earlier change", "VB-5"), ("Email domain", "VB-6"), ("Account holder", "VB-7"),
         ("Two records", "VB-8"), ("What the request asks", "VB-9"))
SILENT = "for the vendor master team lead, the rules do not cover it"
DISAGREE = "for the vendor master team lead, the records disagree"
CALLBACK = "back to the vendor master team for a callback to the number on file"
SIGNALS = "for the vendor master team lead, signals to weigh"
NO_SIGNAL = "for the vendor master team lead, no signal found"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
WEIGH = "The signals are records to weigh and say nothing about who sent the request or why."
HEADING = "Draft bank change check. For the vendor master team lead. Not issued."
COLUMNS = "| # | Signal | What the records show | Rule | Mark |"
RULE_LINE = "|---|---|---|---|---|"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_request_id(message):
    """The one bank change request id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(REQUEST_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one bank change request by its id, for example BCR-7401. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(rows):
    """The proposal the rules give for these rows, by the order of the instructions: rules silent, then disagree, then the
    callback rule (VB-2) not met, then any signal, otherwise no signal found. The change asked row changes nothing here."""
    marks = [r["standing"] for r in rows]
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    if any(r["rule"] == "VB-2" and r["standing"] == "not met" for r in rows):
        return CALLBACK
    if "signal" in marks:
        return SIGNALS
    return NO_SIGNAL


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the request that was read. Returns the rows: the change asked, then VB-1 to VB-9. Any
    fault stops the run before anything is saved. No figure is worked out here and no row is judged again: the code only
    checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The bank change request was not read. %s" % NOTHING)
    rid, added = read["id"], read["added_by_the_company"]
    if asked_for and rid != asked_for:
        raise SystemExit("The message names %s and the request that was read is %s. %s" % (asked_for, rid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows or not isinstance(added.get("vendor"), dict):
        raise SystemExit("The system gave no rows for bank change request %s. %s" % (rid, NOTHING))
    faults = []
    got = [(r.get("item"), r.get("rule")) if isinstance(r, dict) else None for r in rows]
    if got != list(ITEMS):
        faults.append("the rows are not %s, in that order" % "; ".join("%s (%s)" % (i, r) if r != "-" else i for i, r in ITEMS))
    for row in rows:
        if not isinstance(row, dict):
            faults.append("a row is not a record")
            continue
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")):
            faults.append("the row %s has no sentence or no rule" % name)
        if name.startswith("-"):
            faults.append("a row has no name")
    if not faults and rows[0]["standing"] != "control point":
        faults.append('the change asked is marked "%s", not control point' % rows[0]["standing"])
    if not faults and added.get("proposal_the_rules_give") != proposal_of(rows):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(rows)))
    if faults:
        raise SystemExit("The system's check of bank change request %s does not hang together: %s. %s" % (rid, "; ".join(faults), NOTHING))
    return rows


def _account(a):
    """An account as the system gives it: its last four digits, its bank and its bank country."""
    return "the account ending %s at %s, %s" % (a.get("account_ending"), a.get("bank"), a.get("bank_country"))


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the request, the change asked, the rows by mark, the sentence on the
    signals, and who decides."""
    added, vendor = read["added_by_the_company"], read["added_by_the_company"]["vendor"]
    channel = "by email" if read.get("channel") == "email" else "through the %s" % read.get("channel")
    asked = (rows[0].get("facts") or {}).get("accounts_asked") or []
    on_file = added.get("account_on_file")
    out = ["Bank change request %s from %s %s, %s, received %s, asks to %s."
           % (read["id"], vendor.get("id"), vendor.get("name"), channel, added.get("received_at_written_out"), read.get("asks")),
           "The change asked: on file %s; asked for %s."
           % (_account(on_file) if isinstance(on_file, dict) else "no account",
              " and ".join(_account(a) for a in asked) if asked else "no account"),
           "The rows by mark: %s" % _plain(added.get("standings_sentence")),
           WEIGH]
    first = []
    if any(r["rule"] == "VB-2" and r["standing"] == "not met" for r in rows):
        first.append("a callback to the number on file")
    first += ["settling %s (%s)" % (r["item"], r["rule"]) for r in rows if r["standing"] in SETTLE]
    out.append("The vendor master team lead decides on the change%s." % ((", after " + "; ".join(first)) if first else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_bank_change_check: one row for each row the system gives, with its item, sentence, rule and mark
    as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"signal": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": "\n".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    rid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft for bank change request %s, version %s, does not hold the rows and the proposal that "
                             "were checked. No reply was written. Read the checks saved on the request before relying on any of them."
                             % (rid, draft["version"]))
        return ("Saved: version %s of the bank change check is saved as a draft. No bank detail was changed and no payment held."
                % draft["version"])
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The payables system did not say that the check of bank change request %s was saved. No reply was written." % rid)


def render_reply(read, saved):
    """The reply in the shape the agent's instructions set. Every figure and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["rule"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                          prints the body of the save
    # python step.py "a message that names BCR-7401"    prints the request id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_request_id(" ".join(sys.argv[1:])))

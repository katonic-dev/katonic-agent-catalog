"""Vendor Bank Change Check, the code steps of the workflow. Plain Python, standard library only.

The company's payables system already does the whole of this job but the writing. One read of a bank change request
gives the request as held with its documents and callbacks, and under added_by_the_company the vendor from the
register, the account and the phone number on file, the time received written out, the open invoices, the changes
applied in the last 90 days, and one measure for the change asked and one for each rule, VB-1 to VB-9, each with its
standing and a sentence, then the proposal the rules give. The sender's email is text a person wrote, and the system
already compares its domain with the one on file. So code writes every row of the check and every line of the summary
out of those fields and sentences, and the workflow has no model step.

find_request_id(message)       the one request id in the message, in any shape the platform sends it
checked_read(case, asked_for)  holds the read to the request asked for and to the parts the check is written from
check_rows(case)               the ten rows of the table, in the system's order
save_body(case)                the fields of save_bank_change_check: rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_bank_change_check returns and saved what save_bank_change_check returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

REQUEST_ID = r"\bBCR-\d{4}\b"
AUTHOR = "Vendor Bank Change Check (workflow form)"
NOTHING = "Nothing was checked or saved."
ITEMS = ("The change asked", "How the request came", "Callback", "Bank country", "Payment due soon", "Earlier change",
         "Email domain", "Account holder", "Two records", "What the request asks")
RULES = ("-", "VB-1", "VB-2", "VB-3", "VB-4", "VB-5", "VB-6", "VB-7", "VB-8", "VB-9")
MARKS = ("control point", "signal", "not seen", "met", "not met", "does not apply", "disagree", "rules silent")
CALLBACK_RULE = "VB-2"
PROPOSALS = (("rules silent", "for the vendor master team lead, the rules do not cover it"),
             ("disagree", "for the vendor master team lead, the records disagree"),
             ("callback not met", "back to the vendor master team for a callback to the number on file"),
             ("signal", "for the vendor master team lead, signals to weigh"),
             (None, "for the vendor master team lead, no signal found"))
SHOWN = ("signal", "not met", "disagree", "rules silent")
READ_KEYS = ("id", "vendor_id", "added_by_the_company")
WORKED_KEYS = ("vendor", "rule_measures", "proposal_the_rules_give")
WEIGH = "The signals are records to weigh and say nothing about who sent the request or why."
DECIDES = "The vendor master team lead decides on the change."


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


def find_request_id(message):
    """The one bank change request id the message names. The id is taken by one pattern from anywhere in the message,
    so the bare id, a sentence that holds it, "request_id: BCR-7401", "request_id BCR-7401" and the form as JSON text
    all give it. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(REQUEST_ID, str(message or ""))))
    if len(found) != 1:
        raise SystemExit("The message must name one bank change request by its id, for example BCR-7401. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal(case):
    """The first proposal whose standing a row holds, in the order the instructions set. The change asked, always a
    control point, changes nothing here, and of the rows marked not met only the callback rule's counts."""
    standings = []
    for m in case["added_by_the_company"]["rule_measures"]:
        callback = m["standing"] == "not met" and m.get("rule") == CALLBACK_RULE
        standings.append("callback not met" if callback else m["standing"])
    return next(words for standing, words in PROPOSALS if standing is None or standing in standings)


def checked_read(case, asked_for=""):
    """The read of the bank change request, held to the request asked for and to the parts the check is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the bank change request did not come back as one request. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the request that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_company") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = case["added_by_the_company"]["rule_measures"]
    if [(m.get("item"), m.get("rule")) for m in measures] != list(zip(ITEMS, RULES)):
        raise SystemExit("The read of %s gives the rows %s, not the change asked and VB-1 to VB-9 in the system's order. %s"
                         % (case["id"], ", ".join(str(m.get("item")) for m in measures) or "none", NOTHING))
    for m in measures:
        if m.get("standing") not in MARKS or not _plain(m.get("sentence")):
            raise SystemExit("The read of %s gives the row %s without a standing in the system's words and a sentence. %s"
                             % (case["id"], m["item"], NOTHING))
    if measures[0]["standing"] != "control point":
        raise SystemExit("The read of %s does not mark the change asked as a control point. %s" % (case["id"], NOTHING))
    if case["added_by_the_company"]["proposal_the_rules_give"] != proposal(case):
        raise SystemExit("The read of %s gives the proposal %r, and its rows give %r. %s"
                         % (case["id"], case["added_by_the_company"]["proposal_the_rules_give"], proposal(case), NOTHING))
    return case


def check_rows(case):
    """One row for the change asked and one for each rule, in the system's order: the signal, the system's sentence
    whole, the rule and the standing."""
    return [{"signal": _cell(m["item"]), "what_the_records_show": _cell(m["sentence"]), "rule": _cell(m.get("rule")),
             "mark": m["standing"]} for m in case["added_by_the_company"]["rule_measures"]]


def summary_lines(case):
    """Five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_company"]
    measures = worked["rule_measures"]
    came, asks = measures[1], measures[9]
    lines = ["%s from %s (%s). %s %s" % (case["id"], worked["vendor"].get("name", ""), case["vendor_id"], came["sentence"], asks["sentence"]),
             "The change asked: " + measures[0]["sentence"]]
    shown = [m for m in measures[1:] if m["standing"] in SHOWN]
    if shown:
        lines.append(" ".join("%s %s, %s: %s" % (m["rule"], m["item"], m["standing"], m["sentence"]) for m in shown))
    else:
        lines.append("No signal is seen.")
    lines.append(WEIGH)
    first = []
    for m in measures[1:]:
        if m["standing"] == "disagree":
            first.append("%s %s, where the records disagree and neither is chosen" % (m["rule"], m["item"]))
        elif m["standing"] == "rules silent":
            first.append("%s %s, which the rules do not cover" % (m["rule"], m["item"]))
        elif m["standing"] == "not met" and m["rule"] == CALLBACK_RULE:
            first.append("%s %s, a callback to the number on file" % (m["rule"], m["item"]))
    lines.append(DECIDES + (" To do or settle first: " + "; ".join(first) + "." if first else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_bank_change_check, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"request_id": case["id"], "rows": check_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the check that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The payables system did not say that the check of %s was saved. No reply was written. %s"
                         % (case["id"], _plain((saved or {}).get("message", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("request_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was built. No reply was written. "
                         "Read the checks saved on the request before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the bank change check is saved as a draft. No bank detail was changed and no payment held." % draft["version"],
        "", "Draft bank change check. For the vendor master team lead. Not issued.", "",
        "| # | Signal | What the records show | Rule | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["signal"], r["what_the_records_show"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names BCR-7401"    prints the request id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_request_id(" ".join(sys.argv[1:])))

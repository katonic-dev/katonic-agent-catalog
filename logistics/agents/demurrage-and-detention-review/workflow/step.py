"""Demurrage and Detention Review, the code steps of the workflow. Plain Python, standard library only.

The operator's terminal system already does the whole of this job but the writing. One read of a dispute's review
gives the case as held (the customer, the charge, the containers, the invoice and the customer's claim in its own
words), the contract with its words on free time and public holidays, each container's events and holds, the terminal's
closures, one reading of the charge for each way the records can be read, and one measure for each container and
charge, each day or period not counted, the invoice and the claim, each with a rule, a standing in the words of the
marks and a sentence. The system has already answered the claim by its amount. So code writes every row of the review,
every line of the summary and every line of the reply to the customer from those fields and sentences, and the workflow
has no model step. The reply is recorded as sent only after the commercial manager approves it.

find_case_id(message)           the one case id in the message, in any shape the platform sends it
checked_read(case, asked_for)   holds the read to the case asked for and to the parts the review is written from
review_rows(case)               the rows of the table, one for each measure, in the system's order
reply_text(case)                the reply to the customer, from the readings, the holds, the closures and the contract
save_body(case)                 the fields of save_dispute_review: rows, reply text, proposal, summary, author
render_reply(case, saved)       the reply of the workflow, in the shape the agent's instructions set
version_to_send(case, saved)    the version the save gave, for the send after the commercial manager approves

case is what get_dispute_review returns and saved what save_dispute_review returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

CASE_ID = r"\bDND-\d{4}\b"
AUTHOR = "Demurrage and Detention Review (workflow form)"
NOTHING = "No review or reply was drafted and nothing was saved."
HEADING = "Draft dispute review. For the commercial manager. Not issued."
MARKS = ("as invoiced", "differs from the invoice", "not counted", "claim matches", "claim does not match", "disagree",
         "rules silent")
STANDS = "for the commercial manager to approve, the charge stands as invoiced"
LOWER = "for the commercial manager to approve, the charge is lower than invoiced"
DISAGREE = "for the commercial manager, the records disagree"
SILENT = "for the commercial manager, the rules do not cover it"
READ_KEYS = ("id", "customer_id", "charge", "containers", "invoice", "claim", "added_by_the_operator")
WORKED_KEYS = ("customer", "contract", "containers", "terminal_closures", "readings", "rule_measures",
               "proposal_the_rules_give")
MEASURE_KEYS = ("item", "rule", "standing", "sentence")
TO_SETTLE = ("disagree", "rules silent")
INVOICE = "the invoice"
CLAIM = "the customer's claim"
DECIDES = "The commercial manager approves the reply and sends it after approving."
BOTH_STAND = "Both stand and neither is chosen."
CALENDAR = ("Free time starts on the day after discharge, whatever the hour of discharge, and the days run on calendar days, "
            "so the days at the end of the week count. A day the terminal was closed, or the container was under a hold, at "
            "any time is not counted, and a day with two reasons is taken out once.")
BEING_CHECKED = ("The two gate records are being checked, and no figure is final until they are. Both figures stand until "
                 "then, and neither is chosen.")
HOLIDAYS = ("The contract says nothing about public holidays, so the figure is given both ways. No figure is final until "
            "this is settled, and neither is chosen.")
CLOSING = "These are the figures the records give for this case. Please quote the case and the invoice in any reply."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
PRIVATE_ID = r"\s*\((?:PTY|VC|CTR|TCL|VSL)-\d+\)|\s+(?:PTY|VC|CTR|TCL|VSL)-\d+\b"
TEXT_KEYS = ("text", "result", "output", "content", "response")


def _loaded(value, key):
    """A step's output as a Python value. Some steps hand it on as JSON text, and some wrap it in an envelope whose text
    holds the JSON: that is unwrapped until a dict that has key is found."""
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return value
    if isinstance(value, dict) and key not in value:
        for name in TEXT_KEYS:
            if isinstance(value.get(name), str):
                inner = _loaded(value[name], key)
                if isinstance(inner, dict) and key in inner:
                    return inner
    return value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _cell(value):
    """A table cell: one line, never empty and never starting with a dash unless it is the dash of an empty cell."""
    text = _plain(value).lstrip("-").strip()
    return text or "-"


def _public(text):
    """A line of the reply to the customer: no party, call, contract or closure id, which are the operator's own."""
    return _plain(re.sub(PRIVATE_ID, "", str(text or "")))


def when(iso):
    """2026-11-12T09:00 as 12 Nov 2026 at 09:00, the way the terminal system's sentences write a time."""
    iso = str(iso or "")
    day = "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1], iso[:4])
    return day + (" at " + iso[11:16] if len(iso) >= 16 else "")


def money(amount):
    """1870.0 as USD 1,870.00."""
    return "USD {:,.2f}".format(float(amount))


def find_case_id(message):
    """The one demurrage and detention case id the message names. The id is taken by one pattern from anywhere in the
    message, so a bare id, a sentence, "case_id: DND-5301", "case_id DND-5301" and the form as JSON all give it. The same
    id given twice is one id. No id, or two different ids, stops the run."""
    found = sorted(set(x.upper() for x in re.findall(CASE_ID, str(message or ""), re.I)))
    if len(found) != 1:
        raise SystemExit("The message must name one demurrage and detention case by its id, for example DND-5301. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _measures(case):
    return case["added_by_the_operator"]["rule_measures"]


def _row(case, item):
    found = [m for m in _measures(case) if m["item"] == item]
    return found[0] if found else None


def proposal_of(case):
    """The first that holds: rules silent; disagree; the invoice marked differs from the invoice; otherwise the charge
    stands as invoiced."""
    marks = [m["standing"] for m in _measures(case)]
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    if (_row(case, INVOICE) or {}).get("standing") == "differs from the invoice":
        return LOWER
    return STANDS


def checked_read(case, asked_for=""):
    """The read of the case, held to the case asked for and to the parts the review and the reply are written from."""
    case = _loaded(case, "id")
    if isinstance(case, dict) and not case.get("id") and case.get("detail"):
        raise SystemExit(_plain(case["detail"]))
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the demurrage and detention case did not come back as one case. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the case that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_operator") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = worked["rule_measures"]
    for m in measures:
        if [k for k in MEASURE_KEYS if not m.get(k)] or m["standing"] not in MARKS:
            raise SystemExit("The read of %s gives a measure the review cannot be written from: %s. %s"
                             % (case["id"], _plain(json.dumps(m)), NOTHING))
    readings = worked["readings"]
    if not _row(case, INVOICE) or not _row(case, CLAIM) or not readings or [r for r in readings if not r.get("lines")]:
        raise SystemExit("The read of %s gives no reading of the charge, or no row for the invoice and the claim. %s"
                         % (case["id"], NOTHING))
    if len(readings) > 1 and "disagree" not in [m["standing"] for m in measures] and "rules silent" not in [
            m["standing"] for m in measures]:
        raise SystemExit("The read of %s gives two readings of the charge and marks no row disagree or rules silent. %s"
                         % (case["id"], NOTHING))
    given = worked["proposal_the_rules_give"]
    if proposal_of(case) != given:
        raise SystemExit("The read of %s gives the proposal %s, and its marks give %s. %s"
                         % (case["id"], given, proposal_of(case), NOTHING))
    return case


def review_rows(case):
    """One row for each measure the system gives, in its order: the item, the system's sentence, the rule, the mark."""
    return [{"item": _cell(m["item"]), "what_the_records_show": _cell(m["sentence"]), "rule": _cell(m["rule"]),
             "mark": m["standing"]} for m in _measures(case)]


def _customer_name(case):
    return _public(case["added_by_the_operator"]["customer"])


def _by(reading):
    """How a reading is named: by a gate record, with the public holidays counted or not, or as the records stand."""
    return reading.get("reading") or "as the records stand"


def _difference(ours, theirs, whose):
    """The system's figure against an amount another names, in words."""
    if round(float(ours), 2) == round(float(theirs), 2):
        return "the same as %s" % whose
    if float(theirs) > float(ours):
        return "%s less than %s" % (money(float(theirs) - float(ours)), whose)
    return "%s more than %s" % (money(float(ours) - float(theirs)), whose)


def reply_text(case):
    """The reply to the customer, as short paragraphs. Every figure, date and time is the system's; the joining words are
    fixed. It promises no waiver, credit, refund or new invoice, names no fault and holds no internal id."""
    worked = case["added_by_the_operator"]
    invoice, claim = case["invoice"], case["claim"]
    readings = worked["readings"]
    paragraphs = ["Dear %s, thank you for your message about case %s and invoice %s. The invoice asks %s and you ask %s. "
                  "This reply sets out the days and the charge as our records give them." % (
                      _customer_name(case), case["id"], invoice["number"], money(invoice["total"]), money(claim["amount"]))]
    for reading in readings:
        lead = "" if len(readings) == 1 else "%s%s: " % (_by(reading)[:1].upper(), _by(reading)[1:])
        paragraphs.append(lead + " ".join("For %s, %s: %s" % (line["container"], line["charge"], line["sentence"])
                                           for line in reading["lines"]))
    held = []
    for container in worked["containers"]:
        for hold in container.get("holds") or []:
            held.append("The %s (%s) on %s was placed on %s and lifted on %s; the days it covers are not counted." % (
                hold.get("kind"), hold.get("for"), container["id"], when(hold.get("placed_at")), when(hold.get("lifted_at"))))
    named = " ".join(r for reading in readings for line in reading["lines"] for d in line["days_not_counted"] for r in d["reasons"])
    for closure in worked["terminal_closures"]:
        if closure.get("id") and closure["id"] in named:
            held.append("The terminal was closed on %s (%s); that day is not counted." % (closure.get("written_out"),
                                                                                          closure.get("reason")))
    once = sorted(set(day for reading in readings for line in reading["lines"]
                      for day in line.get("days_taken_out_once_for_two_reasons") or []))
    if once:
        held.append("%s fall%s under two reasons and %s taken out once." % (", ".join(once), "s" if len(once) == 1 else "",
                                                                             "is" if len(once) == 1 else "are"))
    if held:
        paragraphs.append(" ".join(held))
    paragraphs.append("%s Your contract reads: \"%s\"" % (CALENDAR, worked["contract"]["words"]))
    if worked.get("gate_records_differ"):
        times = []
        for container in worked["containers"]:
            for event in container.get("events") or []:
                if event.get("event") == "gate out":
                    times.append("by the %s, %s left the terminal on %s" % (event.get("record"), container["id"], when(event["at"])))
        figures = " and ".join("%s %s" % (money(r["total"]), _by(r)) for r in readings)
        paragraphs.append("The two gate records give different times: %s. The figure is %s. %s" % (
            "; ".join(times), figures, BEING_CHECKED))
    elif len(readings) > 1:
        figures = " and ".join("%s %s" % (money(r["total"]), _by(r)) for r in readings)
        paragraphs.append("The figure is %s. %s" % (figures, HOLIDAYS))
    else:
        total = readings[0]["total"]
        paragraphs.append("Our figure is %s: %s, and %s." % (money(total), _difference(total, invoice["total"], "the invoice"),
                                                              _difference(total, claim["amount"], "the amount you ask")))
    paragraphs.append(CLOSING)
    return "\n\n".join(_public(p) for p in paragraphs)


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_operator"]
    invoice, claim = case["invoice"], case["claim"]
    lines = ["%s: customer %s; %s; the contract: \"%s\"" % (case["id"], worked["customer"], case["charge"],
                                                          worked["contract"]["words"]),
             "Invoice %s, %s; the customer claims %s." % (invoice["number"], money(invoice["total"]), money(claim["amount"]))]
    readings = worked["readings"]
    invoice_row, claim_row = _row(case, INVOICE), _row(case, CLAIM)
    if len(readings) == 1:
        lines.append("The system's figure is %s. %s %s" % (money(readings[0]["total"]), invoice_row["sentence"],
                                                           claim_row["sentence"]))
    else:
        lines.append("%s %s" % (invoice_row["sentence"], BOTH_STAND))
    settle = [m for m in _measures(case) if m["standing"] in TO_SETTLE]
    lines.append(DECIDES + (" To settle first: %s." % "; ".join("%s, %s" % (m["item"], m["standing"]) for m in settle)
                            if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_dispute_review, each given to the Tool step as its own argument."""
    case = _loaded(case, "id")
    return {"case_id": case["id"], "rows": review_rows(case), "reply_text": reply_text(case), "proposal": proposal_of(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def _saved_draft(case, saved):
    """The saved draft, once the system said it was applied and it holds what was built; otherwise a stop."""
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = (saved.get("detail") or saved.get("message")) if isinstance(saved, dict) else saved
        raise SystemExit("The terminal system did not say that the review of %s was saved: %s. No reply was written and "
                         "nothing can be sent." % (case["id"], _plain(said)))
    kept = {k: v for k, v in body.items() if k not in ("case_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built, with its reply. No reply "
                         "was written and nothing can be sent. Read the reviews saved on the case before relying on any of "
                         "them." % (case["id"], draft["version"]))
    return draft


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case, "id"), _loaded(saved, "applied")
    body = save_body(case)
    draft = _saved_draft(case, saved)
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the review and the reply is saved as a draft. Nothing was sent." % draft["version"],
        "", HEADING, "", "| # | Item | What the records show | Rule | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    out += ["", "The reply", "", body["reply_text"]]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


def version_to_send(case, saved):
    """The case and the version the save gave, for the step that records the reply as sent after the commercial manager
    approves. It makes the same checks of the save as the reply does."""
    case, saved = _loaded(case, "id"), _loaded(saved, "applied")
    draft = _saved_draft(case, saved)
    return {"case_id": case["id"], "draft_version": draft["version"]}


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names DND-5301"    prints the case id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_case_id(" ".join(sys.argv[1:])))

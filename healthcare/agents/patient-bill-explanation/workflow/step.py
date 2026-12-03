"""Patient Bill Explanation, the code steps of the workflow. Plain Python, standard library only.

The organisation's revenue system already does the whole of this job but the writing. One read of a bill's explanation
case gives the bill as held with its lines, payments and the patient's question (with the topics the billing desk
logged), and what the system worked out: the patient with the contact preference and any flag, the claim and its latest
claim response, whether the response is complete, each line worked out with the amounts and a sentence, the totals with
the balance or that it cannot be told, the payment plan and the due date, who the letter goes to with its format line,
one measure for each billing rule and the question, each with a standing in the words of the marks and a sentence, and
the proposal the rules give. Whether the billing rules cover the patient's question is the system's measure, from the
topics the billing desk logged, so no model judges the question. Code writes every row, every line of the Summary and the
whole letter from those fields and sentences, and the workflow has no model step.

find_bill(message)              the one bill id the message names, such as BIL-8501
checked_read(case, asked)       holds the read to the bill asked for and to the parts the letter is written from, or stops
letter_rows(case)               the rows of the table: one for each bill line, each measure, and a flagged patient
letter_text(case)               the letter to the patient, in plain words, from the system's fields and sentences
save_body(case)                 the body of save_patient_letter: the bill id, rows, letter text, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set
version_to_send(case, saved)    what the send after the billing team leader's approval needs: the bill and the version

case is what get_bill_explanation_case returns and saved what save_patient_letter returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

BILL = r"(?i)\bBIL-\d+\b"
CODE = r"\b[A-Z]{2,4}-[A-Z0-9]+\b"
ABOVE_FEE = r"(USD [\d,]+\.\d{2}) above the agreed fee"
AUTHOR = "Patient Bill Explanation (workflow form)"
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
MARKS = ("recorded", "in the letter", "not yet", "disagree", "followed", "does not apply", "rules silent")
RULES = ("BL-1", "BL-2", "BL-3", "BL-4", "BL-5", "BL-6", "BL-7", "question")
FLAG_RULE = "register flag"
FLAG_CELL = "Vulnerable patient"
QUESTION_CELL = "the patient's question"
LINE_STATES = ("processed", "pended", "no response yet", "self-pay")
OPEN_STATES = ("pended", "no response yet")
LARGE_PRINT = "Format: large print"
PATIENT = "the patient"
ORGANISATION = "the organisation under the contract"
APPROVE = "for the billing team leader to approve and send"
HOLDING = "for the billing team leader, a holding letter; the full letter waits"
DISAGREE = "for the billing team leader, the amounts disagree"
SILENT = "for the billing team leader, the policy is silent"
READ_KEYS = ("id", "patient_id", "claim_id", "dated", "lines", "payments", "question", "added_by_the_organisation")
WORKED_KEYS = ("dated_written_out", "patient", "latest_claim_response", "claim_response_complete", "payments_written_out",
               "lines_worked_out", "totals", "letter_goes_to", "rule_measures", "proposal_the_rules_give")
MEASURE_KEYS = ("item", "rule", "standing", "sentence", "source")
DECIDES = "The billing team leader approves the letter and sends it after approving."
UNCHANGED = "This letter changes no amount on your bill."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _usd(amount):
    """An amount the system holds as a number, written the way the system's own sentences write it: USD 1,850.00."""
    return "USD {:,.2f}".format(float(amount))


def _long_date(iso):
    """A date the system holds as 2026-11-28, written the way its own sentences write it: 28 Nov 2026."""
    year, month, day = str(iso).split("-")
    return "%d %s %s" % (int(day), MONTHS[int(month) - 1], year)


def find_bill(message):
    """The one bill id the message names, wherever it stands: alone, in a sentence, after the form's field id
    (bill_id: BIL-8501 or bill_id BIL-8501), in the form as JSON ({"bill_id": "BIL-8501"}), or with the field again
    after it. An id given twice counts once. No id, or two different ones, stop the run before any read."""
    found = []
    for bill in re.findall(BILL, str(message or "")):
        bill = bill.upper()
        if bill not in found:
            found.append(bill)
    if not found:
        raise SystemExit("The message names no patient bill. Give the bill's id, for example BIL-8501. %s" % NOTHING)
    if len(found) > 1:
        raise SystemExit("The message must name one patient bill, and it names %s. %s" % (_and(found), NOTHING))
    return found[0]


def _worked(case):
    return case["added_by_the_organisation"]


def _measures(case):
    return _worked(case)["rule_measures"]


def _standing(case, rule):
    found = [m for m in _measures(case) if m["rule"] == rule]
    return found[0]["standing"] if found else None


def _measure(case, rule):
    return [m for m in _measures(case) if m["rule"] == rule][0]


def _not_covered_by_the_rules(case):
    return list((_measure(case, "question").get("facts") or {}).get("not_covered_by_the_rules") or [])


def _line_mark(line):
    if line["state"] in OPEN_STATES:
        return "not yet"
    return "disagree" if line.get("differ") else "in the letter"


def checked_read(case, asked=""):
    """The read of the bill's explanation case, held to the bill asked for and to the parts the letter is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id") or not isinstance(case.get("added_by_the_organisation"), dict):
        raise SystemExit("The read of the bill did not come back as one bill explanation case. %s" % NOTHING)
    if asked and case["id"] != asked:
        raise SystemExit("The message names %s and the bill that was read is %s. %s" % (asked, case["id"], NOTHING))
    worked = _worked(case)
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the letter is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    faults = []
    for m in worked["rule_measures"]:
        lacks = [k for k in MEASURE_KEYS if k not in m] if isinstance(m, dict) else list(MEASURE_KEYS)
        if lacks:
            faults.append("a measure lacks %s" % ", ".join(lacks))
        elif m["standing"] not in MARKS:
            faults.append('%s has the standing "%s", which is not one of: %s' % (m["rule"], m["standing"], ", ".join(MARKS)))
        elif not _plain(m["sentence"]):
            faults.append("%s has no sentence" % m["rule"])
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    patient = worked["patient"] or {}
    want = list(RULES) + ([FLAG_RULE] if patient.get("flag_kind") else [])
    rules = [m["rule"] for m in worked["rule_measures"]]
    if rules != want:
        faults.append("the measures are %s and the billing rules, the question and the register give %s"
                      % ("; ".join(rules), "; ".join(want)))
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    lines = worked["lines_worked_out"]
    if [ln.get("line") for ln in lines] != [ln["line"] for ln in case["lines"]]:
        faults.append("the lines worked out are not the lines of the bill")
    for ln in lines:
        if ln.get("state") not in LINE_STATES:
            faults.append('line %s has the state "%s"' % (ln.get("line"), ln.get("state")))
        elif ln["state"] == "self-pay" and _usd(ln["on_the_bill"]) not in ln["sentence"]:
            faults.append("line %s is self-pay and its sentence does not give %s" % (ln["line"], _usd(ln["on_the_bill"])))
        elif ln["state"] in OPEN_STATES and "no payment is asked for it" not in ln["sentence"]:
            faults.append("line %s is open and its sentence does not say that no payment is asked for it" % ln["line"])
        elif ln["state"] == "processed":
            if _usd(ln["owed_by_the_response"]) not in ln["sentence"]:
                faults.append("line %s owes %s by the claim response and its sentence does not give it"
                              % (ln["line"], _usd(ln["owed_by_the_response"])))
            if ln.get("differ") and (_usd(ln["on_the_bill"]) not in ln["sentence"] or _usd(ln["difference"]) not in ln["sentence"]):
                faults.append("line %s differs and its sentence does not give both amounts and the difference" % ln["line"])
            for nc in ln.get("not_covered") or []:
                if nc.get("carried_by") not in (PATIENT, ORGANISATION):
                    faults.append("who carries the %s line %s holds not covered cannot be told" % (_usd(nc["amount"]), ln["line"]))
    totals = worked["totals"]
    standing = {m["rule"]: m["standing"] for m in worked["rule_measures"]}
    self_pay = not case["claim_id"]
    if (standing["BL-2"] == "not yet") != (not self_pay and worked["claim_response_complete"] is not True):
        faults.append("BL-2 is %s and the claim response complete is %s" % (standing["BL-2"], worked["claim_response_complete"]))
    if (standing["BL-5"] == "disagree") != any(ln.get("differ") for ln in lines):
        faults.append("BL-5 is %s and the lines that differ are %s"
                      % (standing["BL-5"], [ln["line"] for ln in lines if ln.get("differ")] or "none"))
    if standing["BL-1"] == "in the letter" and totals.get("balance_written_out") not in _measure(case, "BL-1")["sentence"]:
        faults.append("BL-1 is in the letter and its sentence does not give the balance %s" % totals.get("balance_written_out"))
    if standing["BL-1"] == "in the letter" and totals.get("balance") is None:
        faults.append("BL-1 is in the letter and the totals give no balance")
    if totals.get("plan") and (standing["BL-3"] != "in the letter" or totals["plan"]["sentence"] not in _measure(case, "BL-3")["sentence"]):
        faults.append("the totals give a payment plan and BL-3 does not set it out")
    if standing["BL-6"] == "in the letter" and (not totals.get("due_date_written_out")
                                                or totals["due_date_written_out"] not in _measure(case, "BL-6")["sentence"]):
        faults.append("BL-6 is in the letter and its sentence does not give the due date")
    if standing["BL-6"] != "in the letter" and totals.get("due_date"):
        faults.append("BL-6 is %s and the totals give a due date" % standing["BL-6"])
    if worked["letter_goes_to"].get("format_line") not in (None, LARGE_PRINT):
        faults.append('the format line is "%s"' % worked["letter_goes_to"].get("format_line"))
    if standing["question"] == "rules silent" and not _not_covered_by_the_rules(case):
        faults.append("the question is rules silent and the system names no topic the rules hold nothing on")
    if not faults and _proposal(case) != worked["proposal_the_rules_give"]:
        faults.append("the marks give the proposal %s and the read gives %s" % (_proposal(case), worked["proposal_the_rules_give"]))
    if faults:
        raise SystemExit("The read of %s does not agree with itself: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return case


def _proposal(case):
    """Rule 4 of How to work: the first of these that holds. The row for a flagged patient changes nothing here."""
    if _standing(case, "BL-2") == "not yet":
        return HOLDING
    if _standing(case, "BL-5") == "disagree":
        return DISAGREE
    if _standing(case, "question") == "rules silent":
        return SILENT
    return APPROVE


def _row(item, shows, source, mark):
    return {"what_the_letter_must_hold": _plain(item), "what_the_record_shows": _plain(shows),
            "source": _plain(source) or "-", "mark": mark}


def letter_rows(case):
    """One row for each bill line, in the system's order, then one for each measure, in the system's order. What the
    record shows is the system's sentence whole, and the mark of a measure is the system's standing."""
    worked = _worked(case)
    response = worked["latest_claim_response"] or {}
    rows = []
    for ln in worked["lines_worked_out"]:
        source = response.get("id") if case["claim_id"] and response.get("id") else case["id"]
        rows.append(_row("Line %s, %s" % (ln["line"], ln["procedure"]), ln["sentence"], source, _line_mark(ln)))
    for m in worked["rule_measures"]:
        if m["rule"] == FLAG_RULE:
            rows.append(_row(FLAG_CELL, m["sentence"], worked["patient"]["id"], m["standing"]))
        elif m["rule"] == "question":
            rows.append(_row(QUESTION_CELL, m["sentence"], m["source"], m["standing"]))
        else:
            rows.append(_row("%s %s" % (m["rule"], m["item"]), m["sentence"], m["source"], m["standing"]))
    return rows


def _what(line):
    """What a line was for, in plain words: the system's procedure without its code, first letter capital."""
    words = re.sub(r"^" + CODE + r"\s*", "", line["procedure"]).strip() or "This charge"
    return words[0].upper() + words[1:]


def _payer_words(case, line):
    """The payer's words for a line it has not finished with, from the latest claim response, or None."""
    held = [b for b in case["lines"] if b["line"] == line["line"]]
    claim_line = held[0].get("claim_line") if held else None
    response = _worked(case)["latest_claim_response"] or {}
    found = [r for r in response.get("lines") or [] if r.get("line") == claim_line]
    return found[0].get("payer_words") if found else None


def _line_paragraph(case, ln):
    what = _what(ln)
    if ln["state"] == "self-pay":
        return "%s: %s. You pay for this yourself, so you owe it in full." % (what, _usd(ln["on_the_bill"]))
    if ln["state"] in OPEN_STATES:
        words = _payer_words(case, ln)
        said = ' In their words: "%s".' % words if words else ""
        return "%s: your insurer has not finished with this charge.%s The amount is not known yet, and we ask for no payment for it now." % (what, said)
    if ln.get("differ"):
        return ("%s: our bill gives %s and your insurer's response gives %s. This amount is being checked, and we ask for no "
                "payment for it until the check is done." % (what, _usd(ln["on_the_bill"]), _usd(ln["owed_by_the_response"])))
    out = ["%s: we charged %s and your insurer paid %s." % (what, _usd(ln["billed"]), _usd(ln["paid_by_the_payer"]))]
    if ln.get("patient_share"):
        out.append("You owe %s, your %s." % (_usd(ln["patient_share"]), ln.get("patient_share_kind") or "share"))
    for nc in ln.get("not_covered") or []:
        if nc["carried_by"] == PATIENT:
            out.append('Your insurer did not cover %s, in their words "%s". You owe that amount.' % (_usd(nc["amount"]), nc["payer_words"]))
        else:
            out.append('Your insurer did not cover %s, in their words "%s". We carry it under our contract with your insurer, '
                       "and you do not owe it." % (_usd(nc["amount"]), nc["payer_words"]))
    above = re.search(ABOVE_FEE, ln["sentence"])
    if above:
        out.append("The %s above the fee agreed with your insurer is carried by us under our contract with them. You do not "
                   "owe it." % above.group(1))
    if not ln.get("owed_by_the_response"):
        out.append("You owe nothing for it.")
    return " ".join(out)


def letter_text(case):
    """The whole letter as it would go: the format line first where the system gives one, then the opening with the
    patient's question, a paragraph for each line, the payments, and the balance, plan and due date the system gives, or
    the holding or checking paragraph where it gives none. It speaks for the organisation and names no internal code."""
    worked = _worked(case)
    patient, to, totals = worked["patient"], worked["letter_goes_to"], worked["totals"]
    parts = [to["format_line"]] if to.get("format_line") else []
    parts.append("Dear %s%s," % (patient["name"], " and carer" if "the carer" in (to.get("to") or []) else ""))
    opening = "This letter explains your bill %s of %s." % (case["id"], worked["dated_written_out"])
    question = case.get("question") or {}
    if question.get("text"):
        opening += ' On %s you asked us: "%s"' % (_long_date(question["asked_on"]), _plain(question["text"]))
        outside = _not_covered_by_the_rules(case)
        if _standing(case, "question") == "rules silent":
            opening += (" The billing rules we follow hold nothing on %s, so this letter promises nothing on it. The billing "
                        "team will reply to that question." % _and(outside))
        else:
            opening += " This letter answers it."
    parts.append(opening)
    parts += [_line_paragraph(case, ln) for ln in worked["lines_worked_out"]]
    if worked["payments_written_out"]:
        parts.append("You paid %s." % _and("%s on %s" % (p["amount"], p["on"]) for p in worked["payments_written_out"]))
    if _standing(case, "BL-2") == "not yet":
        parts.append("Your insurer has not finished with your claim, so this letter gives no balance, no payment plan and no "
                     "due date. We will write to you again when your insurer has finished.")
    elif _standing(case, "BL-5") == "disagree":
        parts.append("Until the amount being checked is settled, this letter gives no balance and no payment plan. The other "
                     "charges above are due by %s." % totals["due_date_written_out"])
    else:
        money = ["Your balance is %s." % totals["balance_written_out"]]
        if totals.get("plan"):
            money.append("You can pay it in %s monthly instalments: %s" % (totals["plan"]["instalments"], totals["plan"]["sentence"]))
        if totals["balance"] > 0:
            money.append("It is due by %s." % totals["due_date_written_out"])
        else:
            money.append("You owe nothing more on this bill.")
        parts.append(" ".join(money))
    parts.append("%s If you have a question about it, please reply and quote %s." % (UNCHANGED, case["id"]))
    return "\n\n".join(parts)


def _letter_faults(case, text):
    """What the letter must not hold: an internal code other than the bill's id, or the register's flag."""
    question = _plain((case.get("question") or {}).get("text"))
    body = text.replace(question, "") if question else text
    codes = sorted({c for c in re.findall(CODE, body) if c != case["id"]})
    faults = ["the letter holds the code %s" % c for c in codes]
    reason = (_worked(case)["patient"] or {}).get("flag_reason")
    if reason and reason in text:
        faults.append("the letter mentions the register's flag")
    return faults


def summary_lines(case):
    """At most four lines; the Saved line is the last and is written once the system has said the draft was saved."""
    worked = _worked(case)
    patient, response, to = worked["patient"], worked["latest_claim_response"], worked["letter_goes_to"]
    question = case.get("question") or {}
    if not case["claim_id"]:
        paid_by = "the patient pays for themselves"
    elif response:
        paid_by = "payer %s; claim response %s of %s, %s" % (worked["claim"]["payer_id"], response["id"],
                                                              response["received_on_written_out"], response["outcome"])
    else:
        paid_by = "payer %s; no claim response yet" % worked["claim"]["payer_id"]
    first = "%s: %s %s; %s; bill dated %s" % (case["id"], patient["id"], patient["name"], paid_by, worked["dated_written_out"])
    if question.get("text"):
        first += "; the patient's question of %s" % _long_date(question["asked_on"])
    lines = [first + "."]
    shows = [_measure(case, "BL-1")["sentence"], _measure(case, "BL-3")["sentence"], _measure(case, "BL-6")["sentence"]]
    if _standing(case, "question") == "rules silent":
        shows.append("The billing rules hold nothing on %s." % _and(_not_covered_by_the_rules(case)))
    lines.append(" ".join(shows))
    if patient.get("flag_kind"):
        lines.append("Flagged patient: %s %s, %s: %s. Recorded format: %s. The flag changes no proposal." % (
            patient["id"], patient["name"], patient["flag_kind"], patient.get("flag_reason"), to.get("format")))
    open_lines = ["line %s" % ln["line"] for ln in worked["lines_worked_out"] if ln["state"] in OPEN_STATES]
    differ = ["line %s" % ln["line"] for ln in worked["lines_worked_out"] if ln.get("differ")]
    settle = []
    if _standing(case, "BL-2") == "not yet" and open_lines:
        settle.append("the payer has not finished with %s" % _and(open_lines))
    if differ:
        settle.append("the amount of %s, which the bill and the claim response give differently" % _and(differ))
    if _standing(case, "question") == "rules silent":
        settle.append("the answer on %s" % _and(_not_covered_by_the_rules(case)))
    lines.append(DECIDES + (" To settle first: %s." % "; ".join(settle) if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_patient_letter, each given to the Tool step as its own argument."""
    case = _loaded(case)
    text = letter_text(case)
    faults = _letter_faults(case, text)
    if faults:
        raise SystemExit("The letter for %s cannot be written as it must be: %s. %s" % (case["id"], "; ".join(faults), NOTHING))
    return {"bill_id": case["id"], "rows": letter_rows(case), "letter_text": text, "proposal": _proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def checked_save(case, saved):
    """The draft the system saved, once it says it was applied and it holds what was built. Otherwise the run stops."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The revenue system did not say that the letter for %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "bill_id")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR or draft.get("bill_id") != case["id"]:
        raise SystemExit("The saved letter for %s, version %s, does not hold the letter that was built. No reply was written. "
                         "Read the draft letters saved on the bill before relying on any of them." % (case["id"], draft["version"]))
    return draft


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case = _loaded(case)
    draft = checked_save(case, saved)
    body = save_body(case)
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the letter is saved as a draft. Nothing was sent." % draft["version"],
        "", "Draft bill explanation. For the billing team leader. Not issued.", "",
        "| # | What the letter must hold | What the record shows | Source | Mark |",
        "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["what_the_letter_must_hold"], r["what_the_record_shows"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    out += ["", "The letter", "", body["letter_text"], "", "Proposal: " + body["proposal"]]
    return "\n".join(out)


def version_to_send(case, saved):
    """What the send after the billing team leader's approval needs from this run: the bill and the version this run
    saved. It makes the same checks of the save as the reply."""
    case = _loaded(case)
    draft = checked_save(case, saved)
    return {"bill_id": case["id"], "draft_version": draft["version"]}


if __name__ == "__main__":
    # python step.py case.json                     prints the body of the save
    # python step.py "Explain bill BIL-8501."       prints the bill id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_bill(" ".join(sys.argv[1:])))

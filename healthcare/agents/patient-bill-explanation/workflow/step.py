"""Patient Bill Explanation, the code steps of the workflow. Plain Python, standard library only.

The organisation's revenue system already does the whole of this job's judging and every sum. One read of the bill gives
each bill line worked out with its amounts and the system's sentence, the latest claim response and whether it is
complete, the payments written out, the totals (the balance or "cannot be told", the payment plan, the due date), who the
letter goes to with its format line, and one measure for each billing rule BL-1 to BL-7 and for the patient's question,
and a measure of its own for a flagged patient, each with a standing, a sentence and a source. So code writes every row,
every line of the summary, the proposal and the letter from those fields, in fixed words the agent's instructions set,
and there is no model step: nothing is left for a reader to judge, and no amount, balance or date is worked out here.

find_bill_id(message)          the one bill id in the message
checked_read(read, asked_for)  the read as a Python value, or a stop: the bill asked for, with every part
save_body(read, asked_for)     the arguments of save_patient_letter: the rows, the letter, the proposal, the summary, the author
render_reply(read, saved)      the reply, in the shape the agent's instructions set

read is what get_bill_explanation_case returns and saved what save_patient_letter returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run. Recording the letter as sent is not a
step of this file: it is the Tool step after the Approve step, which takes the version from the save's own answer.
"""
import json
import re

BILL_ID = r"\bBIL-\d{4}\b"
AUTHOR = "Patient Bill Explanation (workflow form)"
NOTHING = "No letter was drafted and nothing was saved."
RULES = ("BL-1", "BL-2", "BL-3", "BL-4", "BL-5", "BL-6", "BL-7", "question")
FLAG_RULE = "register flag"
MARKS = ("recorded", "in the letter", "not yet", "disagree", "followed", "does not apply", "rules silent")
STATES = ("processed", "pended", "no response yet", "self-pay")
HOLDING = "for the billing team leader, a holding letter; the full letter waits"
DISAGREE = "for the billing team leader, the amounts disagree"
SILENT = "for the billing team leader, the policy is silent"
APPROVE = "for the billing team leader to approve and send"
FIRST = {HOLDING: "the full letter waits for the payer to finish with the claim",
         DISAGREE: "the billing team leader first has the amount of %s checked",
         SILENT: "the billing team leader first decides the answer to the question the billing rules do not cover",
         APPROVE: ""}
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
HEADING = "Draft bill explanation. For the billing team leader. Not issued."
TABLE_HEAD = "| # | What the letter must hold | What the record shows | Source | Mark |"
READ_KEYS = ("id", "patient_id", "claim_id", "dated", "lines", "payments", "question", "added_by_the_organisation")
ADDED_KEYS = ("dated_written_out", "patient", "claim", "latest_claim_response", "claim_response_complete",
              "payments_written_out", "lines_worked_out", "totals", "letter_goes_to", "rule_measures",
              "proposal_the_rules_give")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _money(amount):
    """An amount of the system as the system's sentences write it: USD 1,850.00. Nothing is added up."""
    return "USD {:,.2f}".format(float(amount))


def _written(iso_date):
    """A date of the system, 2026-11-28, as the system's sentences write it: 28 Nov 2026."""
    year, month, day = (int(x) for x in str(iso_date)[:10].split("-"))
    return "%d %s %d" % (day, MONTHS[month - 1], year)


def _join(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_bill_id(message):
    """The one bill id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(BILL_ID, (message or "").upper())))
    if len(found) != 1:
        raise SystemExit("The message must name one patient bill by its id, for example BIL-8501. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(read, asked_for=""):
    """The read of the bill as a Python value, or a stop: it must be the bill asked for, hold every part the letter is
    written from, work out each bill line in order, and measure BL-1 to BL-7 and the question in order, each once, each
    with a standing of the closed list, with a flag row exactly when the register holds a flag. The proposal the
    standings give must be the one the system gives."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id"):
        raise SystemExit("The patient bill was not read. %s" % NOTHING)
    if asked_for and read["id"] != asked_for:
        raise SystemExit("The message names %s and the bill that was read is %s. %s" % (asked_for, read["id"], NOTHING))
    added = read.get("added_by_the_organisation") or {}
    missing = [k for k in READ_KEYS if k not in read] + [k for k in ADDED_KEYS if k not in added]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the letter cannot be written from it. %s"
                         % (read["id"], ", ".join(missing), NOTHING))
    lines = added["lines_worked_out"] or []
    if not lines or [x.get("line") for x in lines] != [x.get("line") for x in read["lines"] or []]:
        raise SystemExit("The read of %s does not work out each bill line in order, each once. %s" % (read["id"], NOTHING))
    for x in lines:
        if x.get("state") not in STATES or not _plain(x.get("sentence")) or not _plain(x.get("procedure")):
            raise SystemExit("Line %s of %s has no sentence, no procedure or a state outside the list. %s"
                             % (x.get("line"), read["id"], NOTHING))
    patient = added["patient"] or {}
    measures = added["rule_measures"] or []
    rules = list(RULES) + ([FLAG_RULE] if patient.get("flag_kind") else [])
    if [m.get("rule") for m in measures] != rules:
        raise SystemExit("The read of %s does not measure BL-1 to BL-7 and the question in order, each once, with the "
                         "flag row where the register holds a flag. %s" % (read["id"], NOTHING))
    for m in measures:
        if m.get("standing") not in MARKS or not _plain(m.get("sentence")):
            raise SystemExit("The measure of %s on %s has no sentence or a standing outside the list. %s"
                             % (m.get("rule"), read["id"], NOTHING))
    standing = {m["rule"]: m["standing"] for m in measures}
    if standing.get(FLAG_RULE, "recorded") != "recorded":
        raise SystemExit("The flag row of %s is not marked recorded. %s" % (read["id"], NOTHING))
    if (standing["BL-5"] == "disagree") != any(x.get("differ") for x in lines):
        raise SystemExit("The lines of %s and the measure of BL-5 do not agree on whether an amount differs. %s"
                         % (read["id"], NOTHING))
    totals = added["totals"] or {}
    if standing["BL-2"] != "not yet" and standing["BL-5"] != "disagree" and (
            totals.get("balance") is None or not totals.get("due_date_written_out")):
        raise SystemExit("The read of %s gives no balance or no due date for a full letter. %s" % (read["id"], NOTHING))
    if proposal_for(standing) != added["proposal_the_rules_give"]:
        raise SystemExit("The standings of %s give the proposal \"%s\" and the system gives \"%s\". %s"
                         % (read["id"], proposal_for(standing), _plain(added["proposal_the_rules_give"]), NOTHING))
    return read


def proposal_for(standings):
    """The first proposal of the instructions' list that holds, from the standing of each rule and of the question."""
    if standings.get("BL-2") == "not yet":
        return HOLDING
    if standings.get("BL-5") == "disagree":
        return DISAGREE
    if standings.get("question") == "rules silent":
        return SILENT
    return APPROVE


def letter_rows(read):
    """One row for each bill line, then one for each measure in the system's order, the flag row named as the
    instructions name it."""
    added = read["added_by_the_organisation"]
    response = added["latest_claim_response"] or {}
    rows = []
    for x in added["lines_worked_out"]:
        mark = ("not yet" if x["state"] in ("pended", "no response yet") else
                "disagree" if x.get("differ") else "in the letter")
        rows.append({"what_the_letter_must_hold": "Line %s, %s" % (x["line"], _plain(x["procedure"])),
                     "what_the_record_shows": _plain(x["sentence"]),
                     "source": response.get("id") or read["id"], "mark": mark})
    for m in added["rule_measures"]:
        what = ("Vulnerable patient" if m["rule"] == FLAG_RULE else
                "the patient's question" if m["rule"] == "question" else "%s %s" % (m["rule"], _plain(m.get("item"))))
        rows.append({"what_the_letter_must_hold": what, "what_the_record_shows": _plain(m["sentence"]),
                     "source": _plain(m.get("source")) or "-", "mark": m["standing"]})
    return rows


def _payer_words(read, bill_line):
    """The payer's words for a pended line, from the claim response's line the bill line rests on."""
    added = read["added_by_the_organisation"]
    claim_line = [x.get("claim_line") for x in read["lines"] if x.get("line") == bill_line]
    for x in (added["latest_claim_response"] or {}).get("lines") or []:
        if claim_line and x.get("line") == claim_line[0]:
            return _plain(x.get("payer_words"))
    return ""


def line_paragraph(read, x):
    """What one line was for, what the payer paid and what the patient owes and why, in the letter's plain words."""
    what = _plain(x["procedure"])
    code = _plain(x.get("procedure_code"))
    if code and what.startswith(code):
        what = what[len(code):].strip()
    head = "Line %s, %s: " % (x["line"], what)
    if x["state"] == "self-pay":
        return head + "%s. You pay for this care yourself, and you owe the whole amount." % _money(x["on_the_bill"])
    if x["state"] in ("pended", "no response yet"):
        words = _payer_words(read, x["line"])
        said = (" It has not refused it. In the payer's words: \"%s\"." % words) if words else ""
        started = "your payer has not finished with this line." if x["state"] == "pended" else \
            "your payer has not answered on this line yet."
        return head + started + said + " The amount is not known yet, and we ask for no payment for this line."
    if x.get("differ"):
        return head + ("our bill and your payer's answer give different amounts for this line, so the amount is being "
                       "checked. We ask for no payment for this line while it is checked.")
    text = head + "the charge was %s and your payer paid %s." % (_money(x["billed"]), _money(x["paid_by_the_payer"]))
    if x.get("patient_share"):
        text += " Your share under your plan is %s, your %s." % (_money(x["patient_share"]),
                                                                _plain(x.get("patient_share_kind")) or "share")
    by_contract = False
    for item in x.get("not_covered") or []:
        text += " Your payer does not cover %s. In the payer's words: \"%s\"." % (_money(item["amount"]),
                                                                                 _plain(item.get("payer_words")))
        if item.get("carried_by") == "the organisation under the contract":
            by_contract = True
            text += " We carry that amount under our contract with your payer."
        elif item.get("carried_by") != "the patient":
            raise SystemExit("Who carries the amount not covered on line %s of %s cannot be told. %s"
                             % (x["line"], read["id"], NOTHING))
    if x.get("carried_by_the_organisation"):
        if by_contract:
            text += (" In all, %s on this line is carried by us under our contract with your payer, and you do not owe "
                     "it." % _money(x["carried_by_the_organisation"]))
        else:
            text += (" %s is above the fee agreed with your payer, %s. We carry it under our contract with your payer, "
                     "and you do not owe it." % (_money(x["carried_by_the_organisation"]), _money(x["eligible"])))
    return text + " For this line you owe %s." % _money(x["owed"])


def letter_text(read, proposal):
    """The whole letter as it would go, in the fixed words of the instructions and the system's amounts and dates."""
    added = read["added_by_the_organisation"]
    patient, goes_to, totals = added["patient"] or {}, added["letter_goes_to"] or {}, added["totals"] or {}
    standing = {m["rule"]: m for m in added["rule_measures"]}
    lines = added["lines_worked_out"]
    out = []
    if goes_to.get("format_line"):
        out.append(_plain(goes_to["format_line"]))
    carer = " and carer" if "the carer" in (goes_to.get("to") or []) else ""
    out.append("Dear %s%s,\n\nYour bill %s of %s" % (_plain(patient.get("name")), carer, read["id"],
                                                    _plain(added["dated_written_out"])))
    question = read.get("question") or {}
    silent = standing["question"]["standing"] == "rules silent"
    if question:
        out.append("You asked us on %s: \"%s\" %s" % (
            _written(question["asked_on"]), _plain(question.get("text")),
            "This letter explains your bill from our records." if silent else "This letter answers it from our records."))
    else:
        out.append("This letter explains your bill from our records.")
    out += [line_paragraph(read, x) for x in lines]
    paid = added["payments_written_out"] or []
    if paid:
        out.append("We have received %s %s. Thank you." % ("your payment of" if len(paid) == 1 else "your payments of",
                                                           _join("%s on %s" % (_plain(p["amount"]), _plain(p["on"]))
                                                                 for p in paid)))
    if proposal == HOLDING:
        out.append("Your payer has not finished with your claim. Until it has, we give no balance, no payment plan and "
                   "no due date, and we ask for no payment for a line your payer has not finished.")
    elif standing["BL-5"]["standing"] == "disagree":
        checked = _join("line %s" % x["line"] for x in lines if x.get("differ"))
        rest = [x for x in lines if not x.get("differ")]
        text = "While %s is checked, we give no balance and no payment plan." % checked
        if rest:
            text += " The due date for %s is %s." % (_join("line %s" % x["line"] for x in rest),
                                                     _plain(totals["due_date_written_out"]))
        else:
            text += " We ask for no payment until the amounts are checked."
        out.append(text)
    else:
        text = ("In all you owe %s. After your payments, the balance to pay is %s." % (
            _money(totals["total_owed"]), _plain(totals["balance_written_out"])) if paid else
            "The balance to pay is %s." % _plain(totals["balance_written_out"]))
        if totals.get("plan"):
            text += " You can pay it in %s monthly instalments: %s" % (totals["plan"]["instalments"],
                                                                       _plain(totals["plan"]["sentence"]))
        elif float(totals["balance"]) > 0:
            text += " Please pay it in full by the due date."
        if float(totals["balance"]) > 0:
            text += " The due date is %s." % _plain(totals["due_date_written_out"])
        else:
            text += " Nothing is left to pay."
        out.append(text)
    if silent:
        topics = (standing["question"].get("facts") or {}).get("not_covered_by_the_rules") or ["that"]
        out.append("You also asked about %s. We make no promise on that in this letter: the billing team will reply to "
                   "that question." % _join(_plain(t) for t in topics))
    out.append("If you have a question about this letter, please contact us and give the reference %s." % read["id"])
    return "\n\n".join(out)


def summary_lines(read, proposal):
    """The lines of the summary before the Saved line: the bill, what the records show, the flag where there is one,
    and what the billing team leader decides. No count of marks."""
    added = read["added_by_the_organisation"]
    patient, claim = added["patient"] or {}, added["claim"]
    response = added["latest_claim_response"]
    standing = {m["rule"]: m for m in added["rule_measures"]}
    question = read.get("question") or {}
    first = "%s: %s %s, %s, dated %s" % (read["id"], read["patient_id"], _plain(patient.get("name")),
                                         "payer %s" % claim.get("payer_id") if claim else "who pays for themselves",
                                         _plain(added["dated_written_out"]))
    if claim:
        first += ", %s %s" % (response["id"], _plain(response.get("outcome"))) if response else ", no claim response yet"
    if question:
        first += ", the patient's question of %s" % _written(question["asked_on"])
    shown = " ".join(_plain(standing[r]["sentence"]) for r in ("BL-1", "BL-3", "BL-6"))
    if standing["question"]["standing"] == "rules silent":
        topics = (standing["question"].get("facts") or {}).get("not_covered_by_the_rules") or ["the patient's question"]
        shown += " The billing rules hold nothing on %s." % _join(_plain(t) for t in topics)
    lines = [first + ".", shown]
    if patient.get("flag_kind"):
        lines.append("%s %s carries the register's %s flag: \"%s\". The letter follows the recorded format, %s." % (
            read["patient_id"], _plain(patient.get("name")), _plain(patient["flag_kind"]),
            _plain(patient.get("flag_reason")), _plain((added["letter_goes_to"] or {}).get("format"))))
    first_do = FIRST[proposal]
    if proposal == DISAGREE:
        first_do = first_do % _join("line %s" % x["line"] for x in added["lines_worked_out"] if x.get("differ"))
    decide = "The billing team leader approves the letter and sends it after approving"
    lines.append(decide + ("; %s." % first_do if first_do else "."))
    return lines


def save_body(read, asked_for=""):
    """The arguments of save_patient_letter: one row for each bill line and each measure, the letter, the proposal,
    the summary and the author."""
    read = checked_read(read, asked_for)
    proposal = read["added_by_the_organisation"]["proposal_the_rules_give"]
    return {"bill_id": read["id"], "rows": letter_rows(read), "letter_text": letter_text(read, proposal),
            "proposal": proposal, "summary": "\n".join(summary_lines(read, proposal)), "drafted_by": AUTHOR}


def render_reply(read, saved):
    """The reply in the shape the instructions set. It is written only when the system said the draft was applied and
    the saved draft holds the rows, the letter and the proposal that code built from the same read."""
    body = save_body(read)
    saved = _loaded(saved)
    if not isinstance(saved, dict) or saved.get("applied") is not True:
        said = _plain((saved or {}).get("detail") or (saved or {}).get("message") or "no answer") if isinstance(saved, dict) else "no answer"
        raise SystemExit("The revenue system did not say the letter for %s was applied: %s. Read the draft letters saved "
                         "on %s before starting again." % (body["bill_id"], said, body["bill_id"]))
    draft = saved.get("draft") or {}
    if (draft.get("rows") != body["rows"] or draft.get("letter_text") != body["letter_text"]
            or draft.get("proposal") != body["proposal"]):
        raise SystemExit("The draft the revenue system saved on %s is not the letter that was built. Read the draft letters "
                         "saved on %s." % (body["bill_id"], body["bill_id"]))
    lines = ["Summary"] + body["summary"].split("\n")
    lines.append("Saved: version %s of the letter is saved as a draft. Nothing was sent." % draft.get("version"))
    lines += ["", HEADING, "", TABLE_HEAD, "|---|---|---|---|---|"]
    for n, row in enumerate(body["rows"], 1):
        lines.append("| %d | %s | %s | %s | %s |" % (n, row["what_the_letter_must_hold"], row["what_the_record_shows"],
                                                    row["source"], row["mark"]))
    lines += ["", "The letter", body["letter_text"], "", "Proposal: " + body["proposal"]]
    return "\n".join(lines)

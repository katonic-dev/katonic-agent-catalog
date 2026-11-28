"""Claims Leakage Review, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The investigations system tests a closed claim against every handling standard, does
every sum and writes a sentence for every result, and the chat form's instructions leave nothing to judge: every
result, every figure and every sentence in a finding is the system's. So one run reviews one closed claim with
tools and code alone:

find_claim_id(message)                                  the one closed claim id in the message
save_body(claim, calculation, standards, asked_for)     checks the three reads against each other and builds the
                                                        body of save_leakage_finding
render_reply(claim, calculation, standards, saved)      the reply, in the chat form's shape for one claim

claim is what get_closed_claim_payment_file returns, calculation what calculate_what_should_have_been_paid returns,
standards what get_claims_handling_standards returns and saved what save_leakage_finding returns. The code adds
nothing up and compares no amount with a limit. A function that cannot go on stops with one plain sentence
(SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date

CLAIM_ID = r"\bCLM-\d{4}\b"
DEDUCTIBLE, LIMITS, PAID_ONCE = "LS-1", "LS-2", "LS-5"   # the standards that the rows of lines, of payments and of the deductible name
RESULTS = ("met", "not_met", "cannot_tell")
WITHIN, OUTSIDE, CANNOT_TELL = "paid_within_the_standards", "paid_outside_the_standards", "cannot_tell_needs_a_person"
FIGURES = ("should_have_been_paid", "amount_paid", "difference", "standards_not_met", "standards_that_cannot_be_told", "outcome")
NOT_WORKED_OUT = "not worked out"
AUTHOR = "Claims Leakage Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def usd(amount):
    return "USD {:,.2f}".format(amount)


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def find_claim_id(message):
    """The one closed claim the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CLAIM_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one closed claim by its id, for example CLM-6104. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def roles_only(text, claim):
    """A finding names no member of the insurer's staff. Where a sentence holds the name of a person who approved
    the claim, the role is written in its place."""
    record = ((claim.get("payment_file") or {}).get("settlement_record") or {})
    for person in (record.get("approved_by"), record.get("second_approval")):
        if isinstance(person, dict) and person.get("name") and person.get("role"):
            text = text.replace(person["name"], "a %s" % person["role"])
    return text


def checked_reads(claim, calculation, standards, asked_for=""):
    """The three reads as Python values, or a stop. The calculation must be the one for this claim and for the
    payment file that was read, and it must agree with itself: this is what a wrongly wired step would break."""
    claim, calculation, standards = _loaded(claim), _loaded(calculation), _loaded(standards)
    if not isinstance(claim, dict) or not claim.get("claim_id") or not isinstance(claim.get("payment_file"), dict):
        raise SystemExit("The closed claim was not read with its payment file. %s" % NOTHING)
    claim_id, file = claim["claim_id"], claim["payment_file"]
    if asked_for and claim_id != asked_for:
        raise SystemExit("The message names %s and the closed claim that was read is %s. %s" % (asked_for, claim_id, NOTHING))
    known = {s.get("standard_id"): s.get("title") for s in standards.get("items", []) if isinstance(s, dict)} if isinstance(standards, dict) else {}
    if not known or not {DEDUCTIBLE, LIMITS, PAID_ONCE} <= set(known):
        raise SystemExit("The handling standards were not read with %s, %s and %s among them. %s" % (DEDUCTIBLE, LIMITS, PAID_ONCE, NOTHING))
    faults = []
    c = calculation if isinstance(calculation, dict) else {}
    if c.get("claim_id") != claim_id:
        raise SystemExit("The calculation that was read is for %s and the closed claim is %s. %s" % (c.get("claim_id"), claim_id, NOTHING))
    allowed = {row["line_id"]: row["amount_allowed"] for row in (file.get("settlement_record") or {}).get("lines_allowed", [])}
    on_file = [(line["line_id"], inv["invoice_number"], line["amount"], allowed.get(line["line_id"], line["amount"]))
               for inv in file.get("invoices", []) for line in inv.get("lines", [])]
    lines = c.get("lines") if isinstance(c.get("lines"), list) else []
    if [(x.get("line_id"), x.get("invoice_number"), x.get("amount_invoiced"), x.get("amount_allowed_on_the_file")) for x in lines] != on_file:
        faults.append("its invoice lines are not the lines of the payment file, with the amounts invoiced and allowed")
    if not all(_number(x.get("amount_under_the_standards")) and _number(x.get("allowed_over_the_limit")) and x.get("limit_sentence") for x in lines):
        faults.append("a line has no amount under the standards, no amount over the limit or no sentence on the limit")
    deductible = c.get("deductible") if isinstance(c.get("deductible"), dict) else {}
    if not _number(c.get("amount_paid")) or c.get("amount_paid") != file.get("total_paid"):
        faults.append("the amount paid is not the total paid of the payment file")
    if not _number(deductible.get("due")) or deductible.get("taken") != (file.get("settlement_record") or {}).get("deductible_taken"):
        faults.append("the deductible taken is not the one of the settlement record")
    payments = {p["payment_id"] for p in file.get("payments", [])}
    if any(not {x.get("payment_id"), x.get("repeats_payment_id")} <= payments for x in c.get("payments_that_repeat_an_invoice") or []):
        faults.append("it names a payment that is not on the payment file")
    rows = c.get("standards") if isinstance(c.get("standards"), list) else []
    ids = [row.get("standard_id") for row in rows]
    if not rows or len(ids) != len(set(ids)) or any(known.get(row.get("standard_id")) != row.get("title") or row.get("result") not in RESULTS
                                                    or not row.get("measured") for row in rows):
        faults.append("its rows of standards are not the handling standards that were read, each once, with a result and a sentence")
    if not {DEDUCTIBLE, LIMITS, PAID_ONCE} <= set(ids):
        faults.append("it gives no result for %s, %s or %s" % (DEDUCTIBLE, LIMITS, PAID_ONCE))
    not_met = [row.get("standard_id") for row in rows if row.get("result") == "not_met"]
    cannot = [row.get("standard_id") for row in rows if row.get("result") == "cannot_tell"]
    outcome = CANNOT_TELL if cannot else OUTSIDE if not_met else WITHIN
    if c.get("standards_not_met") != not_met or c.get("standards_that_cannot_be_told") != cannot or c.get("outcome") != outcome or not c.get("outcome_sentence"):
        faults.append("its outcome and its lists of standards do not follow from its own results")
    worked_out = _number(c.get("should_have_been_paid")) and _number(c.get("difference"))
    if outcome == CANNOT_TELL and (worked_out or not c.get("what_is_missing")):
        faults.append("it cannot tell and still gives an amount that should have been paid, or does not say what is missing")
    if outcome != CANNOT_TELL and not worked_out:
        faults.append("it gives no amount that should have been paid and no difference")
    if faults:
        raise SystemExit("The calculation for %s was not accepted: %s. %s" % (claim_id, "; ".join(faults), NOTHING))
    return claim, calculation, standards


def missing_sentence(calculation):
    """What is missing, in the system's own sentences."""
    return " ".join(str(x) for x in calculation.get("what_is_missing") or [])


def save_body(claim, calculation, standards, asked_for=""):
    """The body of save_leakage_finding. The outcome, the rows and every sentence are the system's: a row for each
    standard not met when the claim was paid outside the standards, a row for each standard that cannot be told
    when the record is incomplete, and no row when the claim was paid within the standards."""
    claim, calculation, standards = checked_reads(claim, calculation, standards, asked_for)
    outcome = calculation["outcome"]
    wanted = {WITHIN: None, OUTSIDE: "not_met", CANNOT_TELL: "cannot_tell"}[outcome]
    return {"outcome": outcome,
            "standards": [{"standard_id": row["standard_id"], "finding": row["result"], "note": roles_only(row["measured"], claim)}
                          for row in calculation["standards"] if row["result"] == wanted],
            "what_is_missing": missing_sentence(calculation) if outcome == CANNOT_TELL else "",
            "notes": roles_only(calculation["outcome_sentence"], claim), "drafted_by": AUTHOR}


def proposal_line(calculation):
    """The last line: one of the three the chat form allows, the one that goes with the system's outcome."""
    claim_id, outcome = calculation["claim_id"], calculation["outcome"]
    if outcome == WITHIN:
        return "Proposal: no action: %s was paid within the handling standards" % claim_id
    if outcome == OUTSIDE:
        return "Proposal: for the claims quality team: %s was paid outside the handling standards; %s not met; difference %s" % (
            claim_id, ", ".join(calculation["standards_not_met"]), usd(calculation["difference"]))
    return "Proposal: cannot tell, needs a person: %s; %s" % (claim_id, missing_sentence(calculation).rstrip("."))


def table_rows(claim, calculation):
    """The rows of the table for one claim, in four groups: the invoice lines, the payments, the standards, and the
    last row. Each row: item, on the file, under the standards, difference, standard, mark, note."""
    file, missing = claim["payment_file"], missing_sentence(calculation)
    rows = []
    for x in calculation["lines"]:
        rows.append(("%s: %s (%s)" % (x["line_id"], x.get("description", ""), x["invoice_number"]), usd(x["amount_allowed_on_the_file"]),
                     usd(x["amount_under_the_standards"]), usd(x["allowed_over_the_limit"]), LIMITS,
                     "not met" if x["allowed_over_the_limit"] else "met", "Invoiced %s. %s" % (usd(x["amount_invoiced"]), x["limit_sentence"])))
    repeats = {x["payment_id"]: x for x in calculation.get("payments_that_repeat_an_invoice") or []}
    for p in file.get("payments", []):
        item = "%s: %s, invoice %s, paid %s" % (p["payment_id"], p["payee"], p["invoice_number"], long_date(p["paid_on"]))
        if re.search(r"\b%s\b" % re.escape(p["payment_id"]), missing):
            rows.append((item, usd(p["amount"]), "-", "-", "-", "cannot tell", "Invoice %s is not on the file." % p["invoice_number"]))
        elif p["payment_id"] in repeats:
            first = repeats[p["payment_id"]]
            rows.append((item, usd(p["amount"]), "-", "-", PAID_ONCE, "not met",
                         "Repeats %s, paid %s." % (first["repeats_payment_id"], long_date(first["first_paid_on"]))))
        else:
            rows.append((item, usd(p["amount"]), "-", "-", PAID_ONCE, "met", "paid once"))
    deductible = calculation["deductible"]
    for row in calculation["standards"]:
        mine = row["standard_id"] == DEDUCTIBLE
        rows.append((row["title"], usd(deductible["taken"]) if mine else "-", usd(deductible["due"]) if mine else "-",
                     usd(row["amount"]) if _number(row.get("amount")) else "-", row["standard_id"], row["result"].replace("_", " "),
                     roles_only(row["measured"], claim)))
    if calculation["outcome"] == CANNOT_TELL:
        rows.append(("Paid and should have been paid", usd(calculation["amount_paid"]), NOT_WORKED_OUT, NOT_WORKED_OUT, "-", "cannot tell", missing))
    else:
        rows.append(("Paid and should have been paid", usd(calculation["amount_paid"]), usd(calculation["should_have_been_paid"]),
                     usd(calculation["difference"]), "-", "worked out", "; ".join(str(x) for x in calculation.get("working") or []) or "-"))
    return rows


def render_reply(claim, calculation, standards, saved):
    """The reply in the chat form's shape for one claim. Every figure, result and sentence is the system's."""
    claim, calculation, standards = checked_reads(claim, calculation, standards)
    saved = _loaded(saved)
    body = save_body(claim, calculation, standards)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    claim_id, outcome = claim["claim_id"], calculation["outcome"]
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The investigations system did not say that the finding for %s was saved. No reply was written." % claim_id)
    figures = draft.get("figures_worked_out_by_the_system")
    if [draft.get(k) for k in body] != list(body.values()) or not isinstance(figures, dict) or [figures.get(k) for k in FIGURES] != [calculation[k] for k in FIGURES]:
        raise SystemExit("The saved finding for %s, version %s, does not hold the outcome and the figures of the calculation. No reply was written. "
                         "Read the findings on the closed claim before relying on any of them." % (claim_id, draft["version"]))
    by_id = {row["standard_id"]: row for row in calculation["standards"]}
    if outcome == WITHIN:
        at_limit = [x["line_id"] for x in calculation["lines"]
                    if x["amount_under_the_standards"] != x["amount_invoiced"] and not x["allowed_over_the_limit"]]
        reason = "Every standard is met." + "".join(" %s was invoiced over its limit and paid at the limit." % line_id for line_id in at_limit)
        decide = "There is nothing for the claims quality team to decide."
    elif outcome == OUTSIDE:
        reason = " ".join("%s not met: %s" % (sid, roles_only(by_id[sid]["measured"], claim)) for sid in calculation["standards_not_met"])
        decide = "The claims quality team decides what follows."
    else:
        reason = "Cannot be told: %s. The table gives the system's sentence for each." % ", ".join(calculation["standards_that_cannot_be_told"])
        decide = "A person must look at the file. %s" % missing_sentence(calculation)
    out = ["Summary",
           "Claim %s: %s, %s, loss on %s, closed on %s." % (claim_id, claim.get("claimant", ""), claim.get("claim_type_label", ""),
                                                           long_date(claim["loss_date"]), long_date(claim["closed_on"])),
           roles_only(calculation["outcome_sentence"], claim), reason, decide,
           "Saved: the finding was saved as version %s." % draft["version"],
           "", "Draft leakage finding. For the claims quality team. Not issued.", "",
           "| # | Item | On the file | Under the standards | Difference | Standard | Mark | Note |", "|---|---|---|---|---|---|---|---|"]
    out += ["| %d | %s |" % (n, " | ".join(_plain(cell) for cell in row)) for n, row in enumerate(table_rows(claim, calculation), start=1)]
    return "\n".join(out + ["", proposal_line(calculation)])


if __name__ == "__main__":
    # python step.py claim.json calculation.json standards.json   prints the body of the save
    # python step.py "a message that names CLM-6104"              prints the claim id
    if len(sys.argv) == 4:
        print(json.dumps(save_body(*[json.load(open(path, encoding="utf-8")) for path in sys.argv[1:4]]), indent=1))
    else:
        print(find_claim_id(" ".join(sys.argv[1:])))

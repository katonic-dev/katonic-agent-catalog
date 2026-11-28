"""Provider Invoice Check, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The health system's check gives every line its agreed amount, its difference, the kind
of difference and the clause that governs it, and the chat form's instructions tell the model never to change any of
them. So nothing is left for a model to judge. The code here does the rest:

find_invoice_id(message)        the one invoice id in the message
checked_lines(read, asked_for)  holds the system's check to the invoice and the contract it came with, or stops
save_body(read, asked_for)      the body of save_invoice_differences
render_reply(read, saved)       the reply, in the shape the chat form's instructions set

read is what get_provider_invoice returns and saved what save_invoice_differences returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date
from fractions import Fraction

INVOICE_ID = r"\bPI-\d{4}\b"
MARKS = {"agrees": "agrees", "over_the_tariff": "over the tariff", "under_the_tariff": "under the tariff",
         "not_on_the_tariff": "not on the tariff", "follow_up_inside_the_free_period": "not chargeable",
         "medicines_discount_not_applied": "discount not applied"}   # the system's kind of each line, and the mark for it
WHY = {"over_the_tariff": "is charged over the agreed price", "under_the_tariff": "is charged under the agreed price",
       "not_on_the_tariff": "is for a service that is not on the tariff",
       "follow_up_inside_the_free_period": "is a follow-up consultation inside the free period",
       "medicines_discount_not_applied": "is a medicine charged without the contract's discount"}
DECISIONS = {"query_the_lines": "to query lines with the provider", "accept_as_charged": "to accept the invoice as charged"}
TOTALS = ("total_charged", "total_agreed", "total_difference")
AUTHOR = "Provider Invoice Check (workflow form)"
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _same_amount(given, true):
    return _number(given) and _number(true) and Fraction(str(given)) == Fraction(str(true))


def usd(amount):
    return "USD {:,.2f}".format(amount)


def days(n):
    return "%d day%s" % (n, "" if n == 1 else "s")


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def find_invoice_id(message):
    """The one invoice id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(INVOICE_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one provider invoice by its id, for example PI-9502. It names %s. Nothing was checked or saved."
                         % (", ".join(found) if found else "none"))
    return found[0]


def contract_clauses(read):
    """The clauses of the contract that came with the invoice: number to text."""
    return {str(c.get("clause")): c.get("text", "") for c in read.get("contract") or [] if isinstance(c, dict) and c.get("clause") and c.get("text")}


def checked_lines(read, asked_for=""):
    """Hold the system's check to the invoice and the contract it came with. Returns the check's rows, one for each line
    of the invoice in the invoice's order. Any fault stops the run before anything is saved. No figure is worked out
    here: amounts are compared, never added."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("invoice_id"):
        raise SystemExit("The invoice was not read. %s" % NOTHING)
    invoice_id = read["invoice_id"]
    if asked_for and invoice_id != asked_for:
        raise SystemExit("The message names %s and the invoice that was read is %s. %s" % (asked_for, invoice_id, NOTHING))
    lines, check, clauses = read.get("lines") or [], read.get("check"), contract_clauses(read)
    if not lines:
        raise SystemExit("Invoice %s has no line to check. %s" % (invoice_id, NOTHING))
    if not isinstance(check, dict) or check.get("invoice_id") != invoice_id or not isinstance(check.get("lines"), list):
        raise SystemExit("The system's check did not come with invoice %s, so no line was set out. %s" % (invoice_id, NOTHING))
    if not clauses or not read.get("contract_id") or check.get("contract_id") != read["contract_id"]:
        raise SystemExit("The provider's contract did not come with invoice %s, so no clause can be given. %s" % (invoice_id, NOTHING))
    ids = [line.get("line_id") for line in lines]
    rows = [row for row in check["lines"] if isinstance(row, dict)]
    faults = []
    if [row.get("line_id") for row in rows] != ids or len(rows) != len(check["lines"]) or len(ids) != len(set(ids)):
        faults.append("the check does not hold each line of the invoice once and in the invoice's order")
        rows = []
    for line, row in zip(lines, rows):
        line_id, kind, follow_up = line["line_id"], row.get("kind"), row.get("follow_up")
        if kind not in MARKS:
            faults.append('line %s has the kind "%s", which is not one of: %s' % (line_id, kind, ", ".join(MARKS)))
            continue
        for field in ("quantity", "unit_price_charged", "amount_charged"):
            if not _same_amount(row.get(field), line.get(field)):
                faults.append("line %s is checked with %s %s and the invoice says %s"
                              % (line_id, field.replace("_", " "), row.get(field), line.get(field)))
        if row.get("clause") not in clauses:
            faults.append("line %s rests on clause %s, which is not a clause of contract %s" % (line_id, row.get("clause") or "(none)", read["contract_id"]))
        if not _number(row.get("agreed_amount")) or not _number(row.get("difference")):
            faults.append("line %s has no agreed amount or no difference" % line_id)
        elif (kind == "agrees") != (row["difference"] == 0) or (kind == "under_the_tariff") != (row["difference"] < 0):
            faults.append("line %s has the kind %s and the difference %s, which do not go together" % (line_id, MARKS[kind], row["difference"]))
        if follow_up is not None and not (isinstance(follow_up, dict) and follow_up.get("first_consultation_line_id")
                                          and isinstance(follow_up.get("inside_the_free_period"), bool)
                                          and _number(follow_up.get("days_after_the_first_consultation"))
                                          and _number(follow_up.get("free_within_days")) and follow_up.get("first_consultation_date")):
            faults.append("line %s has a first consultation that cannot be read" % line_id)
        elif (kind == "follow_up_inside_the_free_period") != bool(follow_up and follow_up["inside_the_free_period"]):
            faults.append("line %s has the kind %s and a first consultation that does not go with it" % (line_id, MARKS[kind]))
        if kind == "not_on_the_tariff" and row.get("on_the_tariff") is not False:
            faults.append("line %s is said to be not on the tariff and on it" % line_id)
        if kind in ("over_the_tariff", "under_the_tariff", "medicines_discount_not_applied") and not _number(row.get("agreed_unit_price")):
            faults.append("line %s has no agreed unit price" % line_id)
        if kind == "medicines_discount_not_applied" and not (_number(row.get("tariff_price")) and _number(read.get("medicines_discount_percent"))):
            faults.append("line %s has no tariff price or no discount to give" % line_id)
    different = [row["line_id"] for row in rows if row.get("kind") != "agrees"]
    if rows and (check.get("lines_with_a_difference") != different or check.get("agrees_with_the_contract") is not (not different)):
        faults.append("the lines the check lists as having a difference are not the lines whose kind is a difference")
    if not all(_number(check.get(k)) for k in TOTALS) or not _same_amount(check.get("total_charged"), read.get("total_charged")):
        faults.append("the totals of the check are missing or its total charged is not the invoice's")
    working = check.get("working")
    if not isinstance(working, list) or not working or not all(isinstance(w, str) and w.strip() for w in working):
        faults.append("the check gives no working")
    if faults:
        raise SystemExit("The system's check of invoice %s does not agree with the invoice it came with: %s. %s" % (invoice_id, "; ".join(faults), NOTHING))
    return rows


def totals_sentence(check):
    return "Total charged %s, total agreed %s, total difference %s." % tuple(usd(check[k]) for k in TOTALS)


def decision_sentence(read):
    """One sentence on a claims officer's decision already recorded on the invoice, or nothing."""
    d = read.get("decision")
    if not d:
        return ""
    who = "%s, %s," % (d["decided_by"], d["role"]) if d.get("role") else d["decided_by"]
    what = DECISIONS.get(d.get("decision"), "recorded")
    if d.get("decision") == "query_the_lines" and d.get("line_ids"):
        what = "to query with the provider the lines %s" % "; ".join(d["line_ids"])
    return "A decision is already recorded on the invoice: %s, by %s on %s." % (what, who, long_date(d["decided_on"]))


def save_body(read, asked_for=""):
    """The body of save_invoice_differences: one row for each line the system lists as having a difference, each with
    the system's kind, clause and figures. The save takes no total. The system stores its own."""
    read = _loaded(read)
    rows = [row for row in checked_lines(read, asked_for) if row["kind"] != "agrees"]
    notes = [totals_sentence(read["check"]), decision_sentence(read)]
    return {"finding": "differences_found" if rows else "agrees_with_the_contract",
            "differences": [{"line_id": row["line_id"], "kind": row["kind"], "clause": row["clause"],
                             "note": "Charged %s, agreed %s, difference %s." % (usd(row["amount_charged"]), usd(row["agreed_amount"]), usd(row["difference"]))}
                            for row in rows],
            "notes": " ".join(n for n in notes if n), "drafted_by": AUTHOR}


def line_note(read, row):
    """Why a line has its mark, from the fields of the system's check."""
    kind, follow_up = row["kind"], row.get("follow_up")
    first = follow_up and "The same patient's first consultation was on %s (%s). The follow-up is %s later, and clause %s gives %s: " % (
        long_date(follow_up["first_consultation_date"]), follow_up["first_consultation_line_id"],
        days(follow_up["days_after_the_first_consultation"]), row["clause"], days(follow_up["free_within_days"]))
    if kind == "agrees":
        if first:
            return first + "outside the free period, so the follow-up is rightly charged."
        if row.get("agreement_in_writing") or not str(row.get("note", "")).startswith("Charged at the agreed price"):
            return "Charged at the agreed price. The system's note: %s" % row.get("note", "")
        return "Charged at the agreed price."
    if kind == "follow_up_inside_the_free_period":
        return first + "inside the free period, so the contract does not allow a charge for it."
    if kind == "not_on_the_tariff":
        return "%s is not on the tariff of this provider, and no agreement in writing is on file for it." % row["code"]
    prices = "charged %s a unit; agreed %s a unit" % (usd(row["unit_price_charged"]), usd(row["agreed_unit_price"]))
    if kind == "medicines_discount_not_applied":
        return "Tariff price %s a unit; discount %s percent; %s; quantity %s." % (
            usd(row["tariff_price"]), read["medicines_discount_percent"], prices, row["quantity"])
    return prices[0].upper() + prices[1:] + ("; the line is charged below the agreed price." if kind == "under_the_tariff" else ".")


def render_reply(read, saved):
    """The reply in the chat form's shape. Every figure is the system's, from the check that came with the invoice."""
    read, saved = _loaded(read), _loaded(saved)
    rows = checked_lines(read)
    check, clauses, invoice_id = read["check"], contract_clauses(read), read["invoice_id"]
    different = [row for row in rows if row["kind"] != "agrees"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The health system did not say that the draft for invoice %s was saved. No reply was written." % invoice_id)
    kept = draft.get("differences") if isinstance(draft.get("differences"), list) else None
    stored = draft.get("totals_worked_out_by_the_system") or {}
    if draft.get("finding") != ("differences_found" if different else "agrees_with_the_contract") or kept is None or \
            [(d.get("line_id"), d.get("kind"), d.get("clause")) for d in kept] != [(r["line_id"], r["kind"], r["clause"]) for r in different] or \
            [stored.get(k) for k in TOTALS] != [check[k] for k in TOTALS] or stored.get("lines_with_a_difference") != check["lines_with_a_difference"]:
        raise SystemExit("The saved draft for invoice %s, version %s, does not hold the lines and the totals of the check that was read. "
                         "No reply was written. Read the drafts on the invoice before relying on any of them." % (invoice_id, draft["version"]))

    decided, under_only = decision_sentence(read), bool(different) and all(r["kind"] == "under_the_tariff" for r in different)
    shows = ["%s %s: difference %s." % (r["line_id"], WHY[r["kind"]], usd(r["difference"])) for r in different] \
        or ["Every line agrees with the tariff and the contract."]
    shows += ["%s looks wrong and is right: a follow-up consultation %s after the first, where clause %s gives %s." % (
        r["line_id"], days(r["follow_up"]["days_after_the_first_consultation"]), r["clause"], days(r["follow_up"]["free_within_days"]))
        for r in rows if r["kind"] == "agrees" and r.get("follow_up")]
    ids, total = "; ".join(r["line_id"] for r in different), usd(check["total_difference"])
    if decided:
        d = read["decision"]
        decide = "To decide: a claims officer reads this check beside the decision already recorded."
        proposal = "Proposal: refer to a claims officer: a decision is already recorded on the invoice, by %s on %s" % (d["decided_by"], long_date(d["decided_on"]))
    elif not different:
        decide = "To decide: there is nothing to query with the provider."
        proposal = "Proposal: the invoice agrees with the tariff and the contract"
    elif under_only:
        decide = "To decide: there is nothing to query with the provider. A claims officer reads the lines charged under the agreed price."
        proposal = "Proposal: refer to a claims officer: %s; charged under the agreed price; total difference %s" % (ids, total)
    else:
        decide = "To decide: the claims officer decides which of the lines named are queried with the provider."
        proposal = "Proposal: query with the provider: %s; total difference %s, for the claims officer to decide" % (ids, total)

    table = [(n, "%s: %s" % (r["line_id"], r["description"]), usd(r["amount_charged"]), usd(r["agreed_amount"]), usd(r["difference"]),
              "%s: %s" % (r["clause"], clauses[r["clause"]]), MARKS[r["kind"]], line_note(read, r)) for n, r in enumerate(rows, start=1)]
    n = len(table)
    table.append((n + 1, "Total charged", usd(check["total_charged"]), "-", "-", "-", "worked out", "-"))
    table.append((n + 2, "Total agreed", "-", usd(check["total_agreed"]), "-", "-", "worked out", "-"))
    table.append((n + 3, "Total difference", "-", "-", total, "-", "worked out", "-"))

    out = ["Summary",
           "Invoice %s: %s (%s), contract %s, received %s." % (invoice_id, read["provider_name"], read["provider_id"], read["contract_id"], long_date(read["received"])),
           " ".join(shows), totals_sentence(check)] + ([decided] if decided else []) + [
           decide, "Saved: the draft list of differences was saved as version %s." % draft["version"],
           "", "Draft invoice check. For the claims officer. Not issued.", "",
           "| # | Line | Charged | Agreed | Difference | Clause | Mark | Note |", "|---|---|---|---|---|---|---|---|"]
    out += ["| " + " | ".join(_plain(cell) for cell in row) + " |" for row in table]
    out += ["", "Working"] + [str(line) for line in check["working"]] + ["", proposal]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                       prints the body of the save
    # python step.py "a message that names PI-9502"  prints the invoice id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_invoice_id(" ".join(sys.argv[1:])))

"""Treaty Recovery, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The reinsurance system works out what every paid claim recovers under each treaty,
gives a status, an amount and its working as sentences with the numbers of the terms, and the chat form's
instructions leave nothing to judge: every status, every amount and every sentence in a recovery list is the
system's. So one run lists the paid claims of one period with tools and code alone:

find_period(message)                   the first and the last day of the period, or none: the system then uses its own
save_body(listed, period)              checks the list against itself and builds the body of save_recovery_list
render_reply(listed, saved, period)    the reply, in the chat form's shape for a period

listed is what list_paid_claims_for_recovery returns, period what find_period gave and saved what save_recovery_list
returns. The code adds nothing up, takes no share and compares no amount with an attachment point or a limit. A
function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date

DAY = r"\b\d{4}-\d{2}-\d{2}\b"
CLAIM_ID = r"\bRCL-\d{4}\b"
TERM = r"\bterm (\d+)\b"
TO_RAISE, TOO_LITTLE, NEEDS_A_PERSON, NOTHING_DUE = "to raise", "raised for too little", "needs a person", "nothing due"
MARKS = {"recovery_to_raise": TO_RAISE, "recovery_raised_for_too_little": TOO_LITTLE,
         "outside_the_treaty_period": NEEDS_A_PERSON, "recovery_raised_for_too_much": NEEDS_A_PERSON, "does_not_apply": NEEDS_A_PERSON,
         "nothing_due": NOTHING_DUE, "recovery_raised_in_full": NOTHING_DUE, "collected_in_the_quarterly_account": NOTHING_DUE}
FINDINGS = {TO_RAISE: "recovery_to_raise", TOO_LITTLE: "recovery_raised_for_too_little", NEEDS_A_PERSON: "needs_a_person"}
ROW_FIELDS = ("claim_id", "treaty_id", "finding", "amount_to_raise", "term", "note")
AUTHOR = "Treaty Recovery (workflow form)"
NOTHING = "Nothing was checked or saved."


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


def find_period(message):
    """The period the message gives: two days written as YYYY-MM-DD, the first and the last, or no day at all. With
    no day both are empty and the system uses its own period. One day, three days, a day that is not a date, a
    first day after the last, or a paid claim named by its id stops the run."""
    claims = sorted(set(re.findall(CLAIM_ID, message or "")))
    if claims:
        raise SystemExit("This form lists the paid claims of a period, and the message names %s. A check of one paid claim "
                         "is the chat form's work. %s" % (", ".join(claims), NOTHING))
    days = re.findall(DAY, message or "")
    if not days:
        return {"paid_from": "", "paid_to": ""}
    if len(days) != 2:
        raise SystemExit("The message must give the first and the last day of the period as YYYY-MM-DD, or no day at all. "
                         "It gives %s. %s" % (", ".join(days), NOTHING))
    for day in days:
        try:
            date.fromisoformat(day)
        except ValueError:
            raise SystemExit("%s is not a date. %s" % (day, NOTHING))
    if days[0] > days[1]:
        raise SystemExit("The first day of the period, %s, is after the last, %s. %s" % (days[0], days[1], NOTHING))
    return {"paid_from": days[0], "paid_to": days[1]}


def treaty_of(recovery):
    """The treaty of a claim's row: the one the system says answers, or else the one its sentence for the claim names."""
    return recovery.get("treaty_that_answers") or (recovery.get("treaty_year") or {}).get("treaty_id")


def line_of(recovery):
    """The system's working for the claim under the treaty of its row."""
    return next((x for x in recovery.get("under_each_treaty") or [] if isinstance(x, dict) and x.get("treaty_id") == treaty_of(recovery)), {})


def terms_of(line):
    """The number of each term the working names, each once, in the working's order."""
    found = []
    for number in re.findall(TERM, " ".join(str(x) for x in line.get("working") or [])):
        if number not in found:
            found.append(number)
    return "; ".join(found) if found else "-"


def checked_list(listed, period=None):
    """The list of the period as a Python value, or a stop. The list must be the one for the period asked for, and it
    must agree with itself: this is what a wrongly wired step, or a list cut short, would break."""
    listed, period = _loaded(listed), _loaded(period) if period else {}
    summary = listed.get("summary") if isinstance(listed, dict) else None
    if not isinstance(summary, dict) or not isinstance(listed.get("items"), list) or not isinstance(listed.get("period"), dict) or not summary.get("sentence"):
        raise SystemExit("The paid claims of the period were not read. %s" % NOTHING)
    used = listed["period"]
    if (period.get("paid_from") or period.get("paid_to")) and (used.get("paid_from"), used.get("paid_to")) != (period.get("paid_from"), period.get("paid_to")):
        raise SystemExit("The message gives the period %s to %s and the list that was read is for %s to %s. %s"
                         % (period.get("paid_from"), period.get("paid_to"), used.get("paid_from"), used.get("paid_to"), NOTHING))
    items = listed["items"]
    if not items:
        raise SystemExit("The list holds no paid claim. The system says: %s %s" % (summary["sentence"], NOTHING))
    faults, ids = [], [c.get("claim_id") if isinstance(c, dict) else None for c in items]
    if len(set(ids)) != len(ids) or not all(isinstance(i, str) and re.fullmatch(CLAIM_ID, i) for i in ids):
        raise SystemExit("The list of paid claims was not accepted: a claim has no id of its own, or is in the list twice. %s" % NOTHING)
    for claim in items:
        cid, r = claim["claim_id"], claim.get("recovery") if isinstance(claim.get("recovery"), dict) else {}
        line, mark = line_of(r), MARKS.get(r.get("status"))
        amount = r.get("to_raise_on_this_claim")
        if r.get("claim_id") != cid or not claim.get("insured") or not _number(claim.get("paid_total")) or claim.get("paid_total") != r.get("paid_total"):
            faults.append("%s does not carry its own working, its insured and what was paid in all" % cid)
        elif mark is None or not r.get("sentence") or not _number(amount) or r.get("needs_a_person") is not (mark == NEEDS_A_PERSON):
            faults.append("%s has no status of the system's eight, no sentence, no amount to raise, or a status that does not go with whether a person is needed" % cid)
        elif not treaty_of(r) or not line:
            faults.append("%s names no treaty with a working for the claim" % cid)
        elif line.get("status") != r["status"] or line.get("to_raise_on_this_claim") != amount or not line.get("working") or not _number(line.get("raised_so_far")):
            faults.append("the working of %s under %s does not give the status and the amount of the claim" % (cid, treaty_of(r)))
        elif (mark in (TO_RAISE, TOO_LITTLE)) is not (amount > 0):
            faults.append("%s has the status %s and %s to raise: the two do not go together" % (cid, r["status"].replace("_", " "), usd(amount)))
        elif (claim.get("event_id") or None) != ((line.get("event") or claim.get("event") or {}).get("event_id")):
            faults.append("the event of %s is not the event of its working" % cid)
    if not faults:
        by_status = [(i, s.get("status")) for s in summary.get("by_status") or [] if isinstance(s, dict) for i in s.get("claims") or []]
        if summary.get("claims") != len(items) or sorted(by_status) != sorted((c["claim_id"], c["recovery"]["status"]) for c in items):
            faults.append("its summary does not count the claims of the list, each once with its status")
        if summary.get("claims_with_something_to_raise") != [c["claim_id"] for c in items if c["recovery"]["to_raise_on_this_claim"] > 0]:
            faults.append("its summary does not name the claims with something to raise")
        if summary.get("claims_that_need_a_person") != [c["claim_id"] for c in items if c["recovery"]["needs_a_person"]]:
            faults.append("its summary does not name the claims that need a person")
        if not _number(summary.get("to_raise_in_all")):
            faults.append("its summary gives no amount to raise in all")
    if faults:
        raise SystemExit("The list of paid claims was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return listed


def marked(listed):
    """One entry for each claim of the list, in the list's order: the claim, its working, the working under the
    treaty of its row, and its mark. The mark goes with the system's status and with nothing else."""
    return [(c, c["recovery"], line_of(c["recovery"]), MARKS[c["recovery"]["status"]]) for c in listed["items"]]


def save_body(listed, period=None):
    """The body of save_recovery_list. One row for each claim marked to raise, raised for too little or needs a
    person, with the system's amount for the claim and the system's sentence; the other claims as the claims with
    nothing due. A list with nothing to raise is saved as well, with no rows."""
    listed = checked_list(listed, period)
    rows, nothing_due, to_check = [], [], []
    for claim, r, line, mark in marked(listed):
        if mark == NOTHING_DUE:
            nothing_due.append(claim["claim_id"])
            continue
        if mark == NEEDS_A_PERSON:
            to_check.append(claim["claim_id"])
        rows.append({"claim_id": claim["claim_id"], "treaty_id": treaty_of(r), "finding": FINDINGS[mark],
                     "amount_to_raise": 0 if mark == NEEDS_A_PERSON else r["to_raise_on_this_claim"], "term": terms_of(line),
                     "event_id": claim.get("event_id") or "", "note": r["sentence"]})
    summary = listed["summary"]
    return {"rows": rows, "claims_with_nothing_due": nothing_due,
            "summary": "%s %s The reinsurance accountant decides which recoveries are raised."
                       % (summary["sentence"], "A person must check: %s." % ", ".join(to_check) if to_check else "No claim needs a person."),
            "drafted_by": AUTHOR}


def proposal_line(listed):
    """The last line: one of the two the chat form allows."""
    entries = marked(listed)
    raising = ["%s (%s)" % (c["claim_id"], usd(r["to_raise_on_this_claim"])) for c, r, _, mark in entries if mark in (TO_RAISE, TOO_LITTLE)]
    to_check = [c["claim_id"] for c, _, _, mark in entries if mark == NEEDS_A_PERSON]
    if not raising and not to_check:
        return "Proposal: no action: nothing is to be raised on the paid claims of the period"
    return "Proposal: for the reinsurance accountant: to raise: %s; needs a person: %s; to raise in all %s" % (
        "; ".join(raising) or "none", "; ".join(to_check) or "none", usd(listed["summary"]["to_raise_in_all"]))


def summary_lines(listed, version):
    """The lines under the heading Summary. Every figure and every sentence in them is the system's."""
    raising, to_check, nothing_due = [], [], []
    for claim, r, line, mark in marked(listed):
        cid = claim["claim_id"]
        if mark == NOTHING_DUE:
            nothing_due.append(cid)
        elif mark == NEEDS_A_PERSON:
            to_check.append("%s: %s" % (cid, r["sentence"]))
        else:
            text = "%s %s under %s" % (cid, usd(r["to_raise_on_this_claim"]), line["treaty_id"])
            if claim.get("event_id"):
                text += " (%s)" % claim["event_id"]
            if mark == TOO_LITTLE:
                text += ", with %s raised so far by %s" % (usd(line["raised_so_far"]), ", ".join(line.get("recoveries_raised") or []))
            raising.append(text)
    return [listed["summary"]["sentence"],
            "To raise: %s" % ("; ".join(raising) or "none"),
            "Needs a person: %s" % (" ".join(to_check) or "none"),
            "Nothing due: %s" % ("; ".join(nothing_due) or "none"),
            "The reinsurance accountant decides which recoveries are raised." if raising or to_check
            else "There is nothing for the reinsurance accountant to raise.",
            "Saved: the recovery list was saved as version %s." % version]


def render_reply(listed, saved, period=None):
    """The reply in the chat form's shape for a period. It is written only when the system said the list was saved,
    and the saved draft holds the rows of the list with the system's own figure agreeing beside each one."""
    listed, saved = checked_list(listed, period), _loaded(saved)
    body = save_body(listed, period)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The reinsurance system did not say that the recovery list was saved. No reply was written.")
    kept, added = draft.get("rows") if isinstance(draft.get("rows"), list) else [], draft.get("added_by_the_system") or {}
    statuses = [r["status"] for _, r, _, mark in marked(listed) if mark != NOTHING_DUE]
    same = (len(kept) == len(body["rows"])
            and all([k.get(f) for f in ROW_FIELDS] == [b[f] for f in ROW_FIELDS] and (k.get("event_id") or "") == b["event_id"]
                    and (k.get("worked_out_by_the_system") or {}).get("status") == status for k, b, status in zip(kept, body["rows"], statuses))
            and [draft.get(f) for f in ("claims_with_nothing_due", "summary", "drafted_by")] == [body[f] for f in ("claims_with_nothing_due", "summary", "drafted_by")])
    if not same or added.get("rows_that_do_not_agree") != [] or added.get("amount_to_raise_as_the_system_works_it_out") != listed["summary"]["to_raise_in_all"]:
        raise SystemExit("The saved recovery list, version %s, does not hold the rows of the list that was read, or the system's own figures "
                         "beside its rows do not agree with them. No reply was written. Read the recovery lists saved before relying on any of them."
                         % draft["version"])
    out = ["Summary"] + summary_lines(listed, draft["version"])
    out += ["", "Draft recovery list. For the reinsurance accountant. Not issued.", "",
            "| # | Claim | Treaty | Paid | To raise | Term | Mark | Working |", "|---|---|---|---|---|---|---|---|"]
    rows = []
    for claim, r, line, mark in marked(listed):
        name = "%s: %s" % (claim["claim_id"], claim["insured"]) + (" (%s)" % claim["event_id"] if claim.get("event_id") else "")
        rows.append((name, line["treaty_id"], usd(claim["paid_total"]), usd(0 if mark == NEEDS_A_PERSON else r["to_raise_on_this_claim"]),
                     terms_of(line), mark, " ".join(str(x) for x in line["working"])))
    rows.append(("To raise in all", "-", "-", usd(listed["summary"]["to_raise_in_all"]), "-", "worked out", listed["summary"]["sentence"]))
    out += ["| %d | %s |" % (n, " | ".join(_plain(cell) for cell in row)) for n, row in enumerate(rows, start=1)]
    return "\n".join(out + ["", proposal_line(listed)])


if __name__ == "__main__":
    # python step.py listed.json                                   prints the body of the save
    # python step.py "a message with 2026-10-01 and 2026-10-31"    prints the period
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(json.dumps(find_period(" ".join(sys.argv[1:]))))

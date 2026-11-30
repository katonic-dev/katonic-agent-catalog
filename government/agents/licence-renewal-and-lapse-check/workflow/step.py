"""Licence Renewal and Lapse Check, the code steps of the workflow. Plain Python, standard library only.

The authority's licensing system already does the whole of this job but the writing. One read of a month's renewal list
gives the month it read, its first and last day, the day of the check, the licences whose records are to be settled
first and a sentence, and for each licence on the list the licence as issued and what the system worked out: the
business, the holder and the registry's owner and whether they match, the expiry date, the last day of the grace
period, whether it has lapsed and from which day, the late fee, the conditions, the money owed, the last food
inspection, the action (the first that applies) with its rule, and what the records show as sentences. So code writes
every row of the renewal list and every line of the summary from those fields and sentences, and the workflow has no
model step.

choose_month(message, field)   the month the run asks for, or an empty text for the month of the day of the check
checked_read(listing)          holds the read of the month's list to the parts the renewal list is written from, or stops
renewal_rows(listing)          the rows of the table, one for each licence in the system's order
proposal(listing)              the one proposal for the licensing officer
save_body(listing)             the fields of save_renewal_list: month, rows, proposal, summary, author
render_reply(listing, saved)   the reply, in the shape the agent's instructions set

listing is what list_licences_for_renewal returns and saved what save_renewal_list returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

LICENCE_ID = r"\bLIC-\d{4}\b"
ASKED_IN = r"renewal in\s*(.*?)\s*\.?\s*$"
THIS_MONTH = ("", "this month", "the month of the day of the check")
AUTHOR = "Licence Renewal and Lapse Check (workflow form)"
NOTHING = "Nothing was prepared or saved."
SETTLE = "records disagree"
LAPSED = "the licence has lapsed, for the licensing officer"
LIST_KEYS = ("month", "day_of_the_check", "records_to_settle_first", "sentence", "items")
READ_KEYS = ("id", "business_id", "holder_resident_id", "holder_name", "kind", "added_by_the_authority")
WORKED_KEYS = ("business_name", "registry_owner", "holder_and_owner_match", "expires_written_out",
               "grace_period_last_day_written_out", "lapsed", "lapsed_from_written_out", "late_fee_usd",
               "action_worked_out", "what_the_records_show")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def choose_month(message, field=""):
    """The month the run asks for, as the person or the clock gave it. The form's field comes first; with the field
    empty, the words after "renewal in" in the message. "this month", or nothing at all, gives an empty text: the
    licensing system then reads the month of the day of the check and names it. Any other text is handed to the system
    as it stands, and a text the system cannot read as a month ends the run at the read with the system's words. A
    licence id stops the run: one licence is checked in a chat, not by this workflow."""
    field, message = _plain(field), _plain(message)
    if re.search(LICENCE_ID, field + " " + message):
        raise SystemExit("This workflow lists the licences of a month. It names a licence: one licence is checked in a "
                         "chat with \"Check the renewal of licence\" and its id. %s" % NOTHING)
    asked = field
    if not asked:
        found = re.search(ASKED_IN, message)
        asked = found.group(1) if found else ""
    asked = asked.strip().rstrip(".").strip()
    return "" if asked.lower() in THIS_MONTH else asked


def checked_read(listing):
    """The read of the month's renewal list, held to the parts the list is written from. A month with no licence on
    its list stops with the system's sentence: there is nothing to save."""
    listing = _loaded(listing)
    if not isinstance(listing, dict) or not listing.get("month"):
        raise SystemExit("The read of the renewal list did not come back as one month's list. %s" % NOTHING)
    missing = [k for k in LIST_KEYS if k not in listing]
    for x in listing.get("items") or []:
        missing += ["%s of %s" % (k, x.get("id")) for k in READ_KEYS if k not in x]
        missing += ["%s of %s" % (k, x.get("id")) for k in WORKED_KEYS if k not in (x.get("added_by_the_authority") or {})]
    if missing:
        raise SystemExit("The read of the list of %s lacks %s, which the renewal list is written from. %s"
                         % (listing["month"], ", ".join(missing), NOTHING))
    if not listing["items"]:
        raise SystemExit("%s Nothing was saved." % _plain(listing["sentence"]))
    ids = [x["id"] for x in listing["items"]]
    if len(ids) != len(set(ids)):
        raise SystemExit("The list of %s gives a licence twice. %s" % (listing["month"], NOTHING))
    return listing


def _records_show(worked):
    """The system's sentences for the licence, whole; and where the system gives a late fee, a last sentence on it."""
    text = _plain(worked["what_the_records_show"])
    fee = worked.get("late_fee_usd") or 0
    if fee > 0:
        text += " A renewal now bears the late fee of USD {:,}.".format(fee)
    return text


def renewal_rows(listing):
    """One row for each licence the system gives, in its order, each written from the system's fields and sentences."""
    rows = []
    for x in listing["items"]:
        w = x["added_by_the_authority"]
        rows.append({"licence": x["id"],
                     "holder_and_kind": _plain("%s %s; %s %s; %s" % (x["holder_resident_id"], x["holder_name"],
                                                                    x["business_id"], w["business_name"], x["kind"])),
                     "expires": _plain(w["expires_written_out"]),
                     "last_day_of_grace": _plain(w["grace_period_last_day_written_out"]),
                     "what_the_records_show": _records_show(w),
                     "proposed_action": _plain(w["action_worked_out"])})
    return rows


def proposal(listing):
    """A record to settle first when any licence's action is records disagree; otherwise every licence has an action."""
    if any(x["added_by_the_authority"]["action_worked_out"] == SETTLE for x in listing["items"]):
        return "for the licensing officer, a record to settle first"
    return "for the licensing officer, every licence has an action"


def summary_lines(listing):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    lines = ["%s, checked on %s." % (listing["month"], listing["day_of_the_check"]), listing["sentence"]]
    found, settle = [], []
    for x in listing["items"]:
        w = x["added_by_the_authority"]
        if w["action_worked_out"] == SETTLE:
            owner = w["registry_owner"] or {}
            found.append("%s to settle first: the licence names the holder %s %s; the registry names the owner %s %s"
                         % (x["id"], x["holder_resident_id"], x["holder_name"], owner.get("id"), owner.get("name")))
            settle.append(x["id"])
        elif w["action_worked_out"] == LAPSED:
            found.append("%s has lapsed from %s" % (x["id"], w["lapsed_from_written_out"]))
    lines.append("; ".join(found) + "." if found else "Every licence has an action.")
    lines.append("The licensing officer decides each action, sends the reminders and records any lapse"
                 + ("; %s to be settled first." % " and ".join(settle) if settle else "."))
    return [_plain(line) for line in lines]


def save_body(listing):
    """The fields of save_renewal_list, each given to the Tool step as its own argument. The month is the one the
    system read and named."""
    listing = _loaded(listing)
    return {"month": listing["month"], "rows": renewal_rows(listing), "proposal": proposal(listing),
            "summary": "\n".join(summary_lines(listing)), "drafted_by": AUTHOR}


def render_reply(listing, saved):
    """The reply in the shape the instructions set, written only when the system says the list that was built was saved."""
    listing, saved = _loaded(listing), _loaded(saved)
    body = save_body(listing)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The licensing system did not say that the renewal list of %s was saved. No reply was written. %s"
                         % (listing["month"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved renewal list of %s, version %s, does not hold the list that was built. No reply was "
                         "written. Read the renewal lists saved for the month before relying on any of them."
                         % (listing["month"], draft["version"]))
    out = ["Summary"] + summary_lines(listing) + [
        "Saved: version %s of the renewal list is saved as a draft. No licence was renewed and no lapse recorded."
        % draft["version"], "", "Draft renewal list. For the licensing officer. Not issued.", "",
        "| # | Licence | Holder and kind | Expires | Last day of grace | What the records show | Mark |",
        "|---|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s | %s |" % (n, r["licence"], r["holder_and_kind"], r["expires"],
                                                   r["last_day_of_grace"], r["what_the_records_show"], r["proposed_action"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py listing.json                                         prints the body of the save
    # python step.py "Check the licences due for renewal in March 2027."   prints the month asked for
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(choose_month(" ".join(sys.argv[1:])))

"""Licence Renewal and Lapse Check, the code steps of the workflow. Plain Python, standard library only.

The authority's licensing system already does the whole of this job but the writing. One read of a month's renewal list
gives every licence on it with the holder and the registry's owner and whether they match, the expiry date, the last day
of the grace period, whether it has lapsed and from which day, the late fee, each condition, the money owed, the last
food inspection, the one action worked out with its rule and what the records show as sentences, and a sentence for the
list. So code writes every row and every line of the summary from those fields and sentences, and the workflow has no
model step. The workflow prepares the list of a month; the renewal of one licence by its id is a read of its own, for
the chat form of the agent.

find_month(message)                 the month the message names as "December 2026", or "" for the month of the day of
                                    the check
checked_read(listing, asked_for)    holds the read to the month asked for, or stops
renewal_rows(listing)               the rows of the table, one for each licence in the system's order
proposal(listing)                   the one proposal
save_body(listing)                  the arguments of save_renewal_list
render_reply(listing, saved)        the reply, in the shape the agent's instructions set

listing is what list_licences_for_renewal returns and saved what save_renewal_list returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December")
MONTH_WORDS = r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{4})\b"
MONTH_NUMBERS = r"\b(\d{4})-(0[1-9]|1[0-2])\b"
LICENCE_ID = r"\bLIC-\d{4}\b"
FRAME = r"\b(?:check\s+the\s+licences\s+due\s+for\s+renewal\s+in|month)\b"
AUTHOR = "Licence Renewal and Lapse Check (workflow form)"
NOTHING = "Nothing was saved."
HEADING = "Draft renewal list. For the licensing officer. Not issued."
EVERY = "for the licensing officer, every licence has an action"
SETTLE = "for the licensing officer, a record to settle first"
ACTIONS = ("the licence has lapsed, for the licensing officer", "records disagree", "ask for the money owed",
           "ask for the outstanding conditions", "book an inspection", "send a late reminder, in the grace period",
           "send a renewal reminder", "renewal in hand")
READ_KEYS = ("month", "day_of_the_check", "items", "records_to_settle_first", "sentence")
WORKED_KEYS = ("business_name", "holder_name", "registry_owner", "holder_and_owner_match", "expires_written_out",
               "grace_period_last_day_written_out", "lapsed", "lapsed_from_written_out", "late_fee_usd", "action_worked_out",
               "what_the_records_show")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _cell(text):
    """A table cell: one line, "-" when empty, and never starting with a dash otherwise."""
    return _plain(text).lstrip("- ") or "-"


def find_month(message):
    """The month the message names, in every shape the platform sends it: a typed sentence, the bare month, the
    builder's test line of the form ("month: December 2026", the value given twice or once), "month December 2026", or
    the published form as JSON ({"month": "December 2026"}). A month is a month and year in words or 2026-12. No month and
    no other word, as in the clock's message "Check the licences due for renewal in .", is the month of the day of the
    check, given as "". Words that are not a month, two different months, or a licence id stop the run."""
    text = str(message or "")
    if re.search(LICENCE_ID, text, re.I):
        raise SystemExit("The message names a licence by its id. This workflow prepares the renewal list of a month, written "
                         "as a month and year, for example March 2027; the renewal of one licence is read by itself. Nothing "
                         "was read or saved.")
    found = []
    for name, year in re.findall(MONTH_WORDS, text, re.I):
        found.append("%s %s" % (name.capitalize(), year))
    for year, number in re.findall(MONTH_NUMBERS, text):
        found.append("%s %s" % (MONTH_NAMES[int(number) - 1], year))
    found = sorted(set(found))
    if len(found) > 1:
        raise SystemExit("The message must name one month, and it names %s. Nothing was read or saved." % ", ".join(found))
    rest = re.sub(MONTH_WORDS, " ", re.sub(MONTH_NUMBERS, " ", text), flags=re.I)
    rest = re.sub(FRAME, " ", rest, flags=re.I)
    if not found and re.search(r"[A-Za-z0-9]", rest):
        raise SystemExit("The system reads a month written as a month and year, for example March 2027, and the message "
                         "gives %s. Nothing was read or saved." % _plain(re.sub(r"[{}\[\]\":]", " ", rest)).strip(" ."))
    return found[0] if found else ""


def checked_read(listing, asked_for=""):
    """The read of the month's renewal list, held to the month asked for and to the parts the list is written from. A
    month with no licence on its list stops with the system's sentence."""
    listing = _loaded(listing)
    if not isinstance(listing, dict) or not listing.get("month"):
        raise SystemExit("The read of the renewal list did not come back as the list of one month. %s" % NOTHING)
    if asked_for and listing["month"] != asked_for:
        raise SystemExit("The message names %s and the list that was read is of %s. %s" % (asked_for, listing["month"], NOTHING))
    missing = [k for k in READ_KEYS if k not in listing]
    missing += sorted({k for item in listing.get("items") or [] for k in WORKED_KEYS if k not in (item.get("added_by_the_authority") or {})})
    if missing:
        raise SystemExit("The read of %s lacks %s, which the list is written from. %s" % (listing["month"], ", ".join(missing), NOTHING))
    if not listing["items"]:
        raise SystemExit("%s %s" % (_sentence(listing["sentence"]), NOTHING))
    odd = [i["id"] for i in listing["items"] if i["added_by_the_authority"]["action_worked_out"] not in ACTIONS]
    if odd:
        raise SystemExit("The read of %s gives an action the list does not know for %s. %s" % (listing["month"], ", ".join(odd), NOTHING))
    return listing


def renewal_rows(listing):
    """One row for each licence, in the system's order, from the licence as issued and what the system worked out."""
    rows = []
    for item in listing["items"]:
        w = item["added_by_the_authority"]
        shows = _sentence(w["what_the_records_show"])
        if w["late_fee_usd"]:
            shows += " A renewal now bears the late fee of USD %s." % w["late_fee_usd"]
        rows.append({"licence": item["id"],
                     "holder_and_kind": _cell("%s %s; %s %s; %s" % (item["holder_resident_id"], w["holder_name"], item["business_id"],
                                                                    w["business_name"], item["kind"])),
                     "expires": _cell(w["expires_written_out"]), "last_day_of_grace": _cell(w["grace_period_last_day_written_out"]),
                     "what_the_records_show": _cell(shows), "proposed_action": w["action_worked_out"]})
    return rows


def proposal(listing):
    """A record to settle first where any licence's action is records disagree; otherwise every licence has an action."""
    return SETTLE if any(i["added_by_the_authority"]["action_worked_out"] == "records disagree" for i in listing["items"]) else EVERY


def summary_lines(listing):
    """At most four lines; the Saved line is the last and is written once the system has said the draft was saved."""
    lines = ["%s, checked on %s. %s" % (listing["month"], listing["day_of_the_check"], _sentence(listing["sentence"]))]
    shows = []
    for item in listing["items"]:
        w = item["added_by_the_authority"]
        if w["action_worked_out"] == "records disagree":
            shows.append("%s to settle first: the licence names %s %s and the registry names the owner %s %s; neither is chosen." % (
                item["id"], item["holder_resident_id"], w["holder_name"], w["registry_owner"].get("id", ""), w["registry_owner"].get("name", "")))
        elif w["lapsed"]:
            shows.append("%s has lapsed from %s." % (item["id"], w["lapsed_from_written_out"]))
    lines.append(" ".join(shows) or "Every licence has an action.")
    settle = [i["id"] for i in listing["items"] if i["added_by_the_authority"]["action_worked_out"] == "records disagree"]
    lines.append("The licensing officer decides each action, sends the reminders and records any lapse%s." % (
        ", and settles the record of %s first" % " and ".join(settle) if settle else ""))
    return [_plain(line) for line in lines]


def save_body(listing):
    """The arguments of save_renewal_list, each field of the body by itself: the month the system read, the rows, the
    proposal, the summary and the author."""
    listing = _loaded(listing)
    return {"month": listing["month"], "rows": renewal_rows(listing), "proposal": proposal(listing),
            "summary": "\n".join(summary_lines(listing)), "drafted_by": AUTHOR}


def render_reply(listing, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    listing, saved = _loaded(listing), _loaded(saved)
    body = save_body(listing)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The licensing system did not say that the renewal list of %s was saved. No reply was written. %s"
                         % (listing["month"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved renewal list of %s, version %s, does not hold the renewal list that was built. No reply was "
                         "written. Read the renewal lists of the month before relying on any of them." % (listing["month"], draft["version"]))
    out = ["Summary"] + summary_lines(listing) + [
        "Saved: version %s of the renewal list is saved as a draft. No licence was renewed and no lapse recorded." % draft["version"],
        "", HEADING, "", "| # | Licence | Holder and kind | Expires | Last day of grace | What the records show | Mark |",
        "|---|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s | %s |" % (n, r["licence"], r["holder_and_kind"], r["expires"], r["last_day_of_grace"],
                                                     r["what_the_records_show"], r["proposed_action"]) for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py listing.json                                   prints the arguments of the save
    # py step.py "Check the licences due for renewal in December 2026."   prints the month
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_month(" ".join(sys.argv[1:])))

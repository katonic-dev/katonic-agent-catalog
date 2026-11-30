"""Meter Read Exception Review, the code steps of the workflow. Plain Python, standard library only.

The utility's meter system already does the whole of this job but the writing. The list of batches gives each batch's
status and when the validation run made it, so the batch that waits for review is found from fields. One read of a
batch gives each exception with the read, the meter, the usage point with whether it is registered for life support,
the reads before it, the daily average and the measures, whether the reads before it explain a high read, how far it
is lower than the last actual read, how many reads in a row show no use, whether no read for the date can be used, the
work orders, the accounts on the usage point with their status, whether the records disagree, and the sentences that
say all this. So code writes every row and every line of the summary from those fields and sentences, and takes each
proposed action by the order the instructions set. The workflow has no model step.

choose_batch(message, batches)   the batch the message names, or the newest batch awaiting review
checked_read(batch, asked_for)   holds the read to the batch asked for, or stops
proposed_action(exception)       the first action of the instructions' list that the exception's fields hold
review_rows(batch)               the rows of the table, in the batch's order
save_body(batch)                 the body of save_read_exception_review: rows, proposal, summary, author
render_reply(batch, saved)       the reply, in the shape the agent's instructions set

batches is what list_read_exception_batches returns, batch what get_read_exception_batch returns and saved what
save_read_exception_review returns. A function that cannot go on stops with one plain sentence (SystemExit), and the
step after it does not run.
"""
import json
import re
import sys

BATCH_ID = r"\bRXB-\d+\b"
RECORD_ID = r"\b(?:RD|MTR|WO|ACC)-\d+\b"
AUTHOR = "Meter Read Exception Review (workflow form)"
NOTHING = "Nothing was prepared or saved."
NONE_WAITING = "No read exception batch is awaiting review, and nothing was reviewed or saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
ACCEPT = "accept the read"
ESTIMATE = "estimate"
READER = "send a reader"
CHECK = "meter check"
DISAGREE = "records disagree"
EVERY_ACTION = "for the meter data team, every exception has an action"
SETTLE_FIRST = "for the meter data team, a record to settle first"
READ_KEYS = ("id", "created_at", "reads_of", "reads_checked", "status", "exception_ids", "exceptions", "added_by_the_utility")
BATCH_WORKED_KEYS = ("created_written_out", "reads_of_written_out", "exceptions_where_records_disagree", "sentence")
WORKED_KEYS = ("read", "usage_point", "accounts_on_the_usage_point", "reads_before_explain_it", "lower_than_the_last_actual_read_by",
               "reads_in_a_row_with_no_use", "no_read_can_be_used", "records_disagree", "what_the_records_show")
DECIDES = "The meter data team decides each action: it accepts, estimates or edits a read, and sends a reader or orders a meter check."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def when(iso):
    """2026-11-26 as 26 Nov 2026, and 2026-11-30T05:30 as 30 Nov 2026 at 05:30."""
    day = "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1], iso[:4])
    return day + (" at " + iso[11:16] if len(iso) >= 16 else "")


def choose_batch(message, batches):
    """The one batch the message names. A message that names none asks for the newest batch awaiting review, by when the
    validation run made it. Two different ids, or no id and no batch awaiting review, stops the run."""
    found = sorted(set(re.findall(BATCH_ID, message or "")))
    if len(found) > 1:
        raise SystemExit("The message must name one read exception batch by its id, for example RXB-611, or none. It names %s. %s"
                         % (", ".join(found), NOTHING))
    if found:
        return found[0]
    listed = _loaded(batches)
    items = listed.get("items") if isinstance(listed, dict) else None
    if not isinstance(items, list):
        raise SystemExit("The list of read exception batches did not come back as a list. %s" % NOTHING)
    waiting = [b for b in items if isinstance(b, dict) and b.get("status") == "awaiting review" and b.get("id") and b.get("created_at")]
    if not waiting:
        raise SystemExit(NONE_WAITING)
    return max(waiting, key=lambda b: (b["created_at"], b["id"]))["id"]


def checked_read(batch, asked_for=""):
    """The read of the batch, held to the batch asked for and to the parts the review is written from."""
    batch = _loaded(batch)
    if not isinstance(batch, dict) or not batch.get("id"):
        raise SystemExit("The read of the batch did not come back as one read exception batch. %s" % NOTHING)
    if asked_for and batch["id"] != asked_for:
        raise SystemExit("The message names %s and the batch that was read is %s. %s" % (asked_for, batch["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in batch] + [k for k in BATCH_WORKED_KEYS if k not in (batch.get("added_by_the_utility") or {})]
    for exception in batch.get("exceptions") or []:
        missing += ["%s of %s" % (k, exception.get("id")) for k in WORKED_KEYS if k not in (exception.get("added_by_the_utility") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (batch["id"], ", ".join(missing), NOTHING))
    if not batch["exceptions"]:
        raise SystemExit("%s holds no exception, so there is nothing to review. %s" % (batch["id"], NOTHING))
    if [e.get("id") for e in batch["exceptions"]] != list(batch["exception_ids"]):
        raise SystemExit("The exceptions the read of %s gives are not the exceptions of the batch. %s" % (batch["id"], NOTHING))
    for exception in batch["exceptions"]:
        proposed_action(exception)
    return batch


def proposed_action(exception):
    """The first action of the instructions' list that the exception's fields hold. None holds: the run stops."""
    worked = exception["added_by_the_utility"]
    rule = exception.get("rule")
    if worked["records_disagree"]:
        return DISAGREE
    if exception.get("status") == "settled" and (worked["read"] or {}).get("status") == "accepted after review":
        return ACCEPT
    if worked["no_read_can_be_used"]:
        return ESTIMATE
    if rule == "high read" and worked["reads_before_explain_it"] is True:
        return ACCEPT
    if rule == "high read" and worked["reads_before_explain_it"] is False:
        return READER
    if rule == "lower than the last actual read" and worked["lower_than_the_last_actual_read_by"]:
        return READER
    if rule == "no use on three reads in a row" and (worked["reads_in_a_row_with_no_use"] or 0) >= 3:
        if any(a.get("status") == "open" for a in worked["accounts_on_the_usage_point"]):
            return CHECK
        return ACCEPT
    raise SystemExit("The records of %s, held back under the rule %s, give no action of the instructions' list. %s"
                     % (exception.get("id"), rule, NOTHING))


def _sources(exception):
    """The read's id, then each meter, work order, read and account the sentences name, then each account on the usage point."""
    worked = exception["added_by_the_utility"]
    ids = [exception["read_id"]]
    for found in re.findall(RECORD_ID, " ".join(worked["what_the_records_show"])) + [a["id"] for a in worked["accounts_on_the_usage_point"]]:
        if found not in ids:
            ids.append(found)
    return "; ".join(ids)


def _row(exception, shows, source, action):
    return {"exception_id": exception["id"], "meter_id": exception.get("meter_id") or "-", "what_the_records_show": _plain(shows) or "-",
            "source": _plain(source) or "-", "proposed_action": action}


def review_rows(batch):
    """One row for each exception, in the batch's order, and a row of its own after it for a usage point registered for
    life support."""
    rows = []
    for exception in batch["exceptions"]:
        worked = exception["added_by_the_utility"]
        action = proposed_action(exception)
        shows = "%s; %s" % (exception["read_id"], " ".join(_plain(s) for s in worked["what_the_records_show"]))
        outcome = exception.get("outcome")
        if exception.get("status") == "settled" and outcome:
            shows += " Settled on %s by %s: %s" % (when(outcome["decided_on"]), outcome["decided_by"], outcome["text"])
        rows.append(_row(exception, shows, _sources(exception), action))
        point = worked["usage_point"] or {}
        if point.get("life_support_registered"):
            rows.append(_row(exception, "Registered for life support: %s, %s" % (point["id"], point.get("premises", "")), point["id"], action))
    return rows


def proposal(rows):
    return SETTLE_FIRST if any(r["proposed_action"] == DISAGREE for r in rows) else EVERY_ACTION


def summary_lines(batch):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = batch["added_by_the_utility"]
    lines = ["%s, %s: made by %s on %s from the reads of %s, %s reads checked." % (
        batch["id"], batch["status"], batch.get("raised_by", "the validation run"), worked["created_written_out"],
        worked["reads_of_written_out"], "{:,}".format(batch["reads_checked"])), worked["sentence"]]
    disagree = [e for e in batch["exceptions"] if e["id"] in worked["exceptions_where_records_disagree"]]
    if disagree:
        lines.append(" ".join("%s: %s" % (e["id"], " ".join(s for s in e["added_by_the_utility"]["what_the_records_show"] if "disagree" in s)
                                          or " ".join(e["added_by_the_utility"]["what_the_records_show"][1:])) for e in disagree))
    elif "No exception has records that disagree." not in worked["sentence"]:
        lines.append("No exception has records that disagree.")
    points = [e["added_by_the_utility"]["usage_point"] for e in batch["exceptions"]
              if (e["added_by_the_utility"]["usage_point"] or {}).get("life_support_registered")]
    if points:
        lines.append("Registered for life support: %s." % "; ".join("%s, %s" % (p["id"], p.get("premises", "")) for p in points))
    decide = DECIDES
    if disagree:
        decide += " To settle first: %s." % ", ".join(e["id"] for e in disagree)
    if batch["status"] == "settled":
        decide += " The batch is already settled, and this review changes nothing about it."
    lines.append(decide)
    return [_plain(line) for line in lines]


def save_body(batch):
    """The fields of save_read_exception_review, each given to the Tool step as its own argument."""
    batch = _loaded(batch)
    rows = review_rows(batch)
    return {"batch_id": batch["id"], "rows": rows, "proposal": proposal(rows), "summary": "\n".join(summary_lines(batch)), "drafted_by": AUTHOR}


def render_reply(batch, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    batch, saved = _loaded(batch), _loaded(saved)
    body = save_body(batch)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The meter system did not say that the review of %s was saved. No reply was written. %s"
                         % (batch["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews on the batch before relying on any of them." % (batch["id"], draft["version"]))
    out = ["Summary"] + summary_lines(batch) + [
        "Saved: version %s of the review is saved as a draft. No read and no exception was changed." % draft["version"],
        "", "Draft read exception review. For the meter data team. Not issued.", "",
        "| # | Exception | Meter | What the records show | Source | Proposed action |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["exception_id"], r["meter_id"], r["what_the_records_show"], r["source"], r["proposed_action"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py batch.json                                   prints the body of the save
    # python step.py batches.json "a message that names RXB-611"   prints the batch to review
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(choose_batch(" ".join(sys.argv[2:]), json.load(open(sys.argv[1], encoding="utf-8"))))

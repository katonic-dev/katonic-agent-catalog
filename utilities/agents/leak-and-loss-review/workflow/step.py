"""Leak and Loss Review, the code steps of the workflow. Plain Python, standard library only.

The utility's network system already does the whole of this job but the writing. One read of a month's water balance
gives each district metered area as the balance was closed and what the system worked out: a sentence on the district,
on its inflow, on its use, on its loss and on the rule, the allowance for meter under-registration, the unexplained loss
and its share of the inflow, the one loss rule that applies with its standing, and the source. Then the standing of every
district, a sentence that lists them by standing, a sentence on the districts to follow up and a sentence on the
districts whose inflow cannot be told. So code writes every row of the review and every line of the summary from those
fields and sentences, and the workflow has no model step.

find_period(message)          the one month the message names, as 2026-10
checked_read(case, asked_for) holds the read to the month asked for, or stops
review_rows(case)             the rows of the review: one for each district, in the order of the balance
proposal(case)                the proposal, from the standings of the districts
save_body(case)               the body of save_loss_review: rows, proposal, summary, author
render_reply(case, saved)     the reply, in the shape the agent's instructions set

case is what get_water_balance returns and saved what save_loss_review returns. A function that cannot go on stops with
one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

MONTH_NAMES = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december")
ISO_MONTH = r"\b(20\d\d)-(0[1-9]|1[0-2])\b"
WORD_MONTH = r"\b([A-Za-z]{3,9})\.?,? (20\d\d)\b"
AUTHOR = "Leak and Loss Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
NONE_TO_FOLLOW = "for the network loss manager, no district to follow up"
FOLLOW = "for the network loss manager, districts to follow up"
SETTLE = "for the network loss manager, a record to settle first"
MARKS = ("within allowance", "unexplained loss", "meter to check", "cannot be told")
READ_KEYS = ("id", "period", "period_written_out", "status", "districts", "added_by_the_utility")
WORKED_KEYS = ("district_measures", "standing_by_district", "standings_sentence", "districts_to_follow_up", "follow_up_sentence",
               "districts_not_told", "records_to_settle_sentence")
MEASURE_KEYS = ("district_id", "district_sentence", "inflow_sentence", "use_sentence", "loss_sentence", "rule", "standing",
                "rule_sentence", "source")
DECIDES = "The network loss manager decides which district is followed up, and raises any leak job."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _join(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_period(message):
    """The one month the message names, as 2026-10: written 2026-10, Oct 2026 or October 2026, bare, in a sentence,
    after the field's name or in the form as JSON. No month, or two different months, stops the run."""
    text = message or ""
    found = {"%s-%s" % (y, m) for y, m in re.findall(ISO_MONTH, text)}
    for word, year in re.findall(WORD_MONTH, text):
        for n, name in enumerate(MONTH_NAMES, start=1):
            if word.lower() in (name, name[:3]):
                found.add("%s-%02d" % (year, n))
    found = sorted(found)
    if len(found) != 1:
        raise SystemExit("The message must name one month, for example Oct 2026 or 2026-10. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the balance, held to the month asked for and to the parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("period"):
        raise SystemExit("The read of the water balance did not come back as one month's balance. %s" % NOTHING)
    if asked_for and case["period"] != asked_for:
        raise SystemExit("The message names %s and the balance that was read is of %s. %s" % (asked_for, case["period"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_utility") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["period"], ", ".join(missing), NOTHING))
    worked = case["added_by_the_utility"]
    order = [x["district_id"] for x in case["districts"]]
    if not order or [m.get("district_id") for m in worked["district_measures"]] != order:
        raise SystemExit("The read of %s does not give one measure for each district of the balance, in its order. %s" % (case["period"], NOTHING))
    for m in worked["district_measures"]:
        lacks = [k for k in MEASURE_KEYS if not m.get(k)]
        if lacks or m["standing"] not in MARKS or not re.fullmatch(r"LL-\d", m["rule"]) or worked["standing_by_district"].get(m["district_id"]) != m["standing"]:
            raise SystemExit("The read gives %s no measure the review can use. %s" % (m["district_id"], NOTHING))
    return case


def review_rows(case):
    """One row for each district, in the order of the balance, with the system's sentences."""
    rows = []
    for m in case["added_by_the_utility"]["district_measures"]:
        shows = " ".join([m["district_sentence"], m["inflow_sentence"], m["use_sentence"], m["loss_sentence"], m["rule_sentence"]])
        rows.append({"district_id": m["district_id"], "what_the_records_show": _plain(shows), "rule": m["rule"],
                     "source": _plain(m["source"]), "mark": m["standing"]})
    return rows


def proposal(case):
    worked = case["added_by_the_utility"]
    standings = [m["standing"] for m in worked["district_measures"]]
    if "cannot be told" in standings:
        return SETTLE
    if "unexplained loss" in standings or "meter to check" in standings:
        return FOLLOW
    return NONE_TO_FOLLOW


def summary_lines(case):
    """Five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_utility"]
    measures = worked["district_measures"]
    follow = [m for m in measures if m["standing"] in ("unexplained loss", "meter to check")]
    unknown = [m for m in measures if m["standing"] == "cannot be told"]
    lines = ["%s, the water balance of %s, %d districts. Status: %s." % (case["id"], case["period_written_out"], len(measures),
                                                                         str(case["status"]).replace("_", " "))]
    lines.append(worked["standings_sentence"])
    lines.append(" ".join([worked["follow_up_sentence"]] + ["%s: %s" % (m["district_id"], m["loss_sentence"]) for m in follow]))
    lines.append(" ".join([worked["records_to_settle_sentence"]] + [m["inflow_sentence"] for m in unknown]))
    settle = {SETTLE: " The record to settle first: the inflow of %s." % _join([m["district_id"] for m in unknown]) if unknown else "",
              FOLLOW: " The districts to follow up: %s." % _join([m["district_id"] for m in follow]) if follow else "",
              NONE_TO_FOLLOW: ""}[proposal(case)]
    lines.append(DECIDES + settle)
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_loss_review, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"period": case["period"], "rows": review_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the review that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The network system did not say that the loss review of %s was saved. No reply was written. %s"
                         % (case["period_written_out"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved loss review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the loss reviews of the month before relying on any of them." % (case["period_written_out"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the loss review is saved as a draft. No leak job was raised." % draft["version"],
        "", "Draft loss review. For the network loss manager. Not issued.", "",
        "| # | District | What the records show | Rule | Source | Mark |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["district_id"], r["what_the_records_show"], r["rule"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names Oct 2026"    prints the month
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_period(" ".join(sys.argv[1:])))

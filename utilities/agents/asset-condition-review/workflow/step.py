"""Asset Condition Review, the code steps of the workflow. Plain Python, standard library only.

The utility's assets system already does the whole of this job but the writing. One read of the inspection round gives
each asset as the inspector found it and, for each, what the system worked out: its class and place, its age, the
findings the index uses, its tests and whether they are rising, its failures counted over 36 months, its open work
orders, its inspection with the days overdue, the health index or that it cannot be told, the one condition rule that
applies with its standing, the rules set aside and the life-support or priority customers it serves, each part with a
sentence. Then the standing of every asset, a sentence that lists them by standing and a sentence on the records to
settle. So code writes every row of the review and every line of the summary from those fields and sentences, and the
workflow has no model step.

find_round_id(message)        the one inspection round id in the message
checked_read(case, asked_for) holds the read to the round asked for, or stops
review_rows(case)             the rows of the table: one for each asset, each followed by its customers' rows
save_rows(case)               the rows of the save: one for each asset, its customers carried in its row
proposal(case)                the proposal, from the assets whose index cannot be told
save_body(case)               the body of save_condition_review: rows, proposal, summary, author
render_reply(case, saved)     the reply, in the shape the agent's instructions set

case is what get_inspection_round returns and saved what save_condition_review returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

ROUND_ID = r"\bINS-\d{3}\b"
AUTHOR = "Asset Condition Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
REVIEWED = "for the asset manager, the round is reviewed"
SETTLE = "for the asset manager, a record to settle first"
ASSET_MARKS = ("replace", "refurbish", "monitor", "inspection overdue", "cannot be told")
CUSTOMER_MARKS = ("life support", "priority customer")
READ_KEYS = ("id", "title", "regions", "status", "closed_at", "assets", "added_by_the_utility")
WORKED_KEYS = ("asset_measures", "standing_by_asset", "standings_sentence", "assets_whose_index_cannot_be_told",
               "records_to_settle_sentence")
MEASURE_KEYS = ("asset_id", "asset", "age_sentence", "tests", "failures", "work_orders", "inspection", "health_index",
                "health_index_sentence", "rule", "standing", "rules_set_aside", "rule_sentence",
                "life_support_or_priority_customers", "life_support_or_priority_sentence")
DECIDES = "The asset manager decides each action and raises the work."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _join(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_round_id(message):
    """The one inspection round the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(ROUND_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one inspection round by its id, for example INS-311. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the round, held to the round asked for and to the parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the inspection round did not come back as one round. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the round that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_utility") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    worked = case["added_by_the_utility"]
    order = [a["asset_id"] for a in case["assets"]]
    measured = [m.get("asset_id") for m in worked["asset_measures"]]
    if not order or measured != order:
        raise SystemExit("The read of %s does not give one measure for each asset of the round, in its order. %s" % (case["id"], NOTHING))
    for m in worked["asset_measures"]:
        lacks = [k for k in MEASURE_KEYS if k not in m]
        if lacks:
            raise SystemExit("The measure of %s lacks %s, which its row is written from. %s" % (m["asset_id"], ", ".join(lacks), NOTHING))
        if m["standing"] not in ASSET_MARKS or not re.fullmatch(r"AC-\d", m["rule"] or "") or worked["standing_by_asset"].get(m["asset_id"]) != m["standing"]:
            raise SystemExit("The read gives %s no standing and rule the review can use. %s" % (m["asset_id"], NOTHING))
        if [p for p in m["life_support_or_priority_customers"] if p.get("registered_as") not in CUSTOMER_MARKS]:
            raise SystemExit("The read gives a customer of %s a registration the review has no mark for. %s" % (m["asset_id"], NOTHING))
    return case


def _what_the_records_show(m):
    """The system's sentences for one asset, in the order the instructions set."""
    parts = [m["asset"]["sentence"], m["age_sentence"], m["health_index_sentence"]]
    if m["tests"].get("test_needed"):
        parts.append(m["tests"]["sentence"])
    if m["failures"].get("failures"):
        parts.append(m["failures"]["sentence"])
    if m["work_orders"].get("open_work_orders"):
        parts.append(m["work_orders"]["sentence"])
    if not m["inspection"].get("inspected_in_the_round"):
        parts.append(m["inspection"]["sentence"])
    parts.append(m["rule_sentence"])
    unnamed = [r for r in m["rules_set_aside"] if r["rule"] not in m["rule_sentence"]]
    if unnamed:
        parts.append("Set aside: " + "; ".join("%s, which would give %s" % (r["rule"], r["would_give"]) for r in unnamed) + ".")
    return " ".join(p.strip() for p in parts if p)


def _source(case, m):
    """The round, then each test's sample reference, each outage of a failure, the condition record, each work order."""
    found = [case["id"]] + [t["sample_ref"] for t in m["tests"].get("series") or [] if t.get("sample_ref")]
    failures = m["failures"].get("failures") or []
    found += [f["outage_id"] for f in failures if f.get("outage_id")]
    if any(not f.get("outage_id") for f in failures) and m.get("condition_record_id"):
        found.append(m["condition_record_id"])
    found += [w["id"] for w in m["work_orders"].get("open_work_orders") or []]
    return "; ".join(dict.fromkeys(found))


def _row(asset, shows, rule, source, mark):
    return {"asset_id": asset, "what_the_records_show": _plain(shows) or "-", "rule": rule, "source": _plain(source) or "-", "mark": mark}


def review_rows(case):
    """Every row of the table: each asset in the order of the round, each followed by a row for each customer it serves."""
    rows = []
    for m in case["added_by_the_utility"]["asset_measures"]:
        rows.append(_row(m["asset_id"], _what_the_records_show(m), m["rule"], _source(case, m), m["standing"]))
        for p in m["life_support_or_priority_customers"]:
            rows.append(_row(m["asset_id"], m["life_support_or_priority_sentence"], "-", p["usage_point_id"], p["registered_as"]))
    return rows


def save_rows(case):
    """One row for each asset, as the save takes them: each customer's sentence and id carried in its asset's row."""
    rows = []
    for m in case["added_by_the_utility"]["asset_measures"]:
        shows, source = _what_the_records_show(m), _source(case, m)
        people = m["life_support_or_priority_customers"]
        if people:
            shows += " " + m["life_support_or_priority_sentence"]
            source += "; " + "; ".join(p["usage_point_id"] for p in people)
        rows.append(_row(m["asset_id"], shows, m["rule"], source, m["standing"]))
    return rows


def proposal(case):
    worked = case["added_by_the_utility"]
    unsettled = worked["assets_whose_index_cannot_be_told"] or [m["asset_id"] for m in worked["asset_measures"] if m["standing"] == "cannot be told"]
    return SETTLE if unsettled else REVIEWED


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_utility"]
    closed = worked.get("closed_written_out")
    lines = ["%s, %s, in %s. Status: %s.%s" % (case["id"], case["title"], _join(case["regions"]), str(case["status"]).replace("_", " "),
                                                " Closed on %s." % closed if closed else "")]
    lines.append(worked["standings_sentence"])
    people = ["%s (%s), %s, served by %s" % (p["usage_point_id"], p["premises"],
                                             "registered for life support" if p["registered_as"] == "life support" else "a priority customer", m["asset_id"])
              for m in worked["asset_measures"] for p in m["life_support_or_priority_customers"]]
    lines.append("Life-support and priority customers: " + "; ".join(people) + "." if people else
                 "The round's assets serve no usage point registered for life support and no priority customer.")
    unsettled = [m for m in worked["asset_measures"] if m["standing"] == "cannot be told"]
    lines.append(" ".join([worked["records_to_settle_sentence"]] + [m["health_index_sentence"] for m in unsettled]))
    lines.append(DECIDES + (" The record to settle first: %s." % _join([m["asset_id"] for m in unsettled]) if unsettled else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_condition_review, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"round_id": case["id"], "rows": save_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the review that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The assets system did not say that the review of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews on the round before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the review is saved as a draft. No work order was raised and no asset record changed." % draft["version"],
        "", "Draft condition review. For the asset manager. Not issued.", "",
        "| # | Asset | What the records show | Rule | Source | Mark |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["asset_id"], r["what_the_records_show"], r["rule"], r["source"], r["mark"])
            for n, r in enumerate(review_rows(case), start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names INS-311"     prints the round id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_round_id(" ".join(sys.argv[1:])))

"""Vegetation Work Prioritisation, the code steps of the workflow. Plain Python, standard library only.

The utility's assets system already does the whole of this job but the writing. One read of the vegetation patrol gives
the patrol as closed and, for each span, what the system worked out: a sentence on the span, its clearance, its tree
faults counted over the 24 months to the utility date, the one vegetation rule that applies with its standing and a
sentence, and its rank in the cutting order. Then the standing of every span, a sentence that lists them by standing, a
sentence that gives the cutting order and a sentence on the spans not measured. So code writes every row of the cutting
list and every line of the summary from those fields and sentences, and the workflow has no model step.

find_patrol_id(message)       the one vegetation patrol id in the message
checked_read(case, asked_for) holds the read to the patrol asked for, or stops
list_rows(case)               the rows of the cutting list: the ranked spans in order, then the spans not ranked
proposal(case)                the proposal, from the spans not measured
save_body(case)               the body of save_cutting_list: rows, proposal, summary, author
render_reply(case, saved)     the reply, in the shape the agent's instructions set

case is what get_vegetation_patrol returns and saved what save_cutting_list returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

PATROL_ID = r"\bVGP-\d{4}\b"
AUTHOR = "Vegetation Work Prioritisation (workflow form)"
NOTHING = "Nothing was ranked or saved."
READY = "for the vegetation manager, the cutting list is ready"
MEASURE = "for the vegetation manager, a span to measure first"
MARKS = ("priority 1", "priority 2", "priority 3", "no cut needed", "cannot be told")
READ_KEYS = ("id", "feeder_id", "feeder_name", "region", "status", "patrolled_by", "spans", "added_by_the_utility")
WORKED_KEYS = ("patrolled_written_out", "span_measures", "standing_by_span", "standings_sentence", "cutting_order_sentence",
               "spans_not_measured", "records_to_settle_sentence")
MEASURE_KEYS = ("span_id", "span_sentence", "clearance_sentence", "faults", "rule", "standing", "rule_sentence", "rank")
DECIDES = "The vegetation manager decides what is cut and when, and raises the work."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _join(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def find_patrol_id(message):
    """The one vegetation patrol the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(PATROL_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one vegetation patrol by its id, for example VGP-2101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the patrol, held to the patrol asked for and to the parts the cutting list is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the vegetation patrol did not come back as one patrol. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the patrol that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_utility") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the cutting list is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    worked = case["added_by_the_utility"]
    if sorted(m.get("span_id") for m in worked["span_measures"]) != sorted(s["span_id"] for s in case["spans"]) or not case["spans"]:
        raise SystemExit("The read of %s does not give one measure for each span of the patrol. %s" % (case["id"], NOTHING))
    ranks = []
    for m in worked["span_measures"]:
        lacks = [k for k in MEASURE_KEYS if k not in m]
        if lacks:
            raise SystemExit("The measure of %s lacks %s, which its row is written from. %s" % (m["span_id"], ", ".join(lacks), NOTHING))
        if m["standing"] not in MARKS or not re.fullmatch(r"VG-\d", m["rule"] or "") or worked["standing_by_span"].get(m["span_id"]) != m["standing"]:
            raise SystemExit("The read gives %s no standing and rule the cutting list can use. %s" % (m["span_id"], NOTHING))
        if (m["rank"] is None) != (m["standing"] in ("no cut needed", "cannot be told")):
            raise SystemExit("The read gives %s a rank that does not agree with its standing. %s" % (m["span_id"], NOTHING))
        if m["rank"] is not None:
            ranks.append(m["rank"])
    if ranks != list(range(1, len(ranks) + 1)):
        raise SystemExit("The read of %s does not give the ranked spans first, in the order 1, 2, 3. %s" % (case["id"], NOTHING))
    return case


def _what_the_records_show(m):
    """The system's sentences for one span: the span, its clearance, its tree faults where any is recorded, the rule."""
    parts = [m["span_sentence"], m["clearance_sentence"]]
    if m["faults"].get("counted") or m["faults"].get("not_counted"):
        parts.append(m["faults"]["sentence"])
    parts.append(m["rule_sentence"])
    return " ".join(p.strip() for p in parts if p)


def _source(case, m):
    """The patrol, then each tree fault the row names."""
    return "; ".join([case["id"]] + list(m["faults"].get("counted") or []) + list(m["faults"].get("not_counted") or []))


def list_rows(case):
    """Every row, in the order the system gives the spans: the ranked spans in the cutting order, then the spans not ranked."""
    return [{"rank": str(m["rank"]) if m["rank"] is not None else "-", "span_id": m["span_id"],
             "what_the_records_show": _plain(_what_the_records_show(m)) or "-", "rule": m["rule"],
             "source": _plain(_source(case, m)), "mark": m["standing"]}
            for m in case["added_by_the_utility"]["span_measures"]]


def proposal(case):
    return MEASURE if case["added_by_the_utility"]["spans_not_measured"] else READY


def summary_lines(case):
    """Five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_utility"]
    unmeasured = [m for m in worked["span_measures"] if m["standing"] == "cannot be told"]
    lines = ["%s, the vegetation patrol of %s, %s, in %s, by %s on %s. Status: %s." % (
        case["id"], case["feeder_id"], case["feeder_name"], case["region"], case["patrolled_by"], worked["patrolled_written_out"],
        str(case["status"]).replace("_", " "))]
    lines.append(worked["standings_sentence"])
    lines.append(worked["cutting_order_sentence"])
    lines.append(" ".join([worked["records_to_settle_sentence"]] + [m["clearance_sentence"] for m in unmeasured]))
    lines.append(DECIDES + (" The span to measure first: %s." % _join([m["span_id"] for m in unmeasured]) if unmeasured else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_cutting_list, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"patrol_id": case["id"], "rows": list_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the list that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The assets system did not say that the cutting list of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved cutting list of %s, version %s, does not hold the list that was built. No reply was written. "
                         "Read the cutting lists on the patrol before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the cutting list is saved as a draft. No work order was raised." % draft["version"],
        "", "Draft cutting list. For the vegetation manager. Not issued.", "",
        "| Rank | Span | What the records show | Rule | Source | Mark |", "|---|---|---|---|---|---|"]
    out += ["| %s | %s | %s | %s | %s | %s |" % (r["rank"], r["span_id"], r["what_the_records_show"], r["rule"], r["source"], r["mark"])
            for r in body["rows"]]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names VGP-2101"    prints the patrol id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_patrol_id(" ".join(sys.argv[1:])))

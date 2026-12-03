"""Shipment Exception Triage, the code steps of the workflow. Plain Python, standard library only.

The operator's freight system already does the whole of this job but the writing. One read of a shipment's exception
triage gives the shipment as held, the exception with its evidence, the customer's contract, the promised time, the
hours late by each record, who holds the shipment, the dangerous goods with the terminal's declaration, the earlier
exceptions on the lane, the route, and one measure for each point with a rule, a standing in the words of the marks and
a sentence. So code writes every row of the triage and every line of the summary from those fields and sentences, and
the workflow has no model step.

find_shipment_id(message)       the one shipment id in the message, in any shape the platform sends it
checked_read(case, asked_for)   holds the read to the shipment asked for and to the parts the triage is written from
triage_rows(case)               the rows of the table, one for each measure, in the system's order
save_body(case)                 the fields of save_exception_triage: rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_shipment_exception_triage returns and saved what save_exception_triage returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

SHIPMENT_ID = r"\bSHP-\d{4}\b"
AUTHOR = "Shipment Exception Triage (workflow form)"
NOTHING = "Nothing was triaged or saved."
HEADING = "Draft shipment exception triage. For the operations controller. Not issued."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
MARKS = ("recorded", "not late", "on time", "late", "still open", "meets the claim threshold", "safety point", "counted",
         "repeat on the lane", "disagree", "rules silent")
SILENT = "for the operations controller, the rules do not cover it"
DISAGREE = "for the operations controller, the records disagree"
ROUTES = ("for the operations controller, a shipment to move", "for the claims team, a claim to open",
          "for the customer service team, the customer to be told")
READ_KEYS = ("id", "customer_id", "carrier_id", "lane", "goods", "exception", "added_by_the_operator")
WORKED_KEYS = ("customer", "carrier", "route_sentence", "rule_measures", "proposal_the_rules_give")
MEASURE_KEYS = ("item", "rule", "standing", "sentence")
TOLD = ("late", "still open", "disagree", "rules silent")
TO_SETTLE = ("disagree", "rules silent")
DECIDES = "The operations controller decides a reroute and the claims team opens a claim."
TEXT_KEYS = ("text", "result", "output", "content", "response")


def _loaded(value, key):
    """A step's output as a Python value. Some steps hand it on as JSON text, and some wrap it in an envelope whose text
    holds the JSON: that is unwrapped until a dict that has key is found."""
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return value
    if isinstance(value, dict) and key not in value:
        for name in TEXT_KEYS:
            if isinstance(value.get(name), str):
                inner = _loaded(value[name], key)
                if isinstance(inner, dict) and key in inner:
                    return inner
    return value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _cell(value):
    """A table cell: one line, never empty and never starting with a dash unless it is the dash of an empty cell."""
    text = _plain(value).lstrip("-").strip()
    return text or "-"


def when(iso):
    """2026-11-30T08:10 as 30 Nov 2026 08:10, the way the freight system's sentences write a time."""
    iso = str(iso or "")
    day = "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1], iso[:4])
    return day + (" " + iso[11:16] if len(iso) >= 16 else "")


def find_shipment_id(message):
    """The one shipment id the message names. The id is taken by one pattern from anywhere in the message, so a bare id,
    a sentence, "shipment_id: SHP-7101", "shipment_id SHP-7101" and the form as JSON all give it. The same id given twice
    is one id. No id, or two different ids, stops the run."""
    found = sorted(set(x.upper() for x in re.findall(SHIPMENT_ID, str(message or ""), re.I)))
    if len(found) != 1:
        raise SystemExit("The message must name one shipment by its id, for example SHP-7101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _measures(case):
    return case["added_by_the_operator"]["rule_measures"]


def proposal_of(case):
    """The first that holds: a row marked rules silent; a row marked disagree; otherwise the route the rules give."""
    marks = [m["standing"] for m in _measures(case)]
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    return case["added_by_the_operator"]["proposal_the_rules_give"]


def checked_read(case, asked_for=""):
    """The read of the shipment, held to the shipment asked for and to the parts the triage is written from."""
    case = _loaded(case, "id")
    if isinstance(case, dict) and not case.get("id") and case.get("detail"):
        raise SystemExit(_plain(case["detail"]))
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the shipment did not come back as one shipment. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the shipment that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_operator") or {}
    if case.get("exception") is None and worked.get("exception_sentence"):
        raise SystemExit("%s %s" % (_plain(worked["exception_sentence"]), NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the triage is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = worked["rule_measures"]
    if not measures or not isinstance(case["exception"], dict):
        raise SystemExit("The read of %s gives no exception measured against the rules. %s" % (case["id"], NOTHING))
    for m in measures:
        if [k for k in MEASURE_KEYS if not m.get(k)] or m["standing"] not in MARKS:
            raise SystemExit("The read of %s gives a measure the triage cannot be written from: %s. %s"
                             % (case["id"], _plain(json.dumps(m)), NOTHING))
    given = worked["proposal_the_rules_give"]
    if given not in ROUTES + (SILENT, DISAGREE) or proposal_of(case) != given:
        raise SystemExit("The read of %s gives the proposal %s, and its marks give %s. %s"
                         % (case["id"], given, proposal_of(case), NOTHING))
    return case


def triage_rows(case):
    """One row for each measure the system gives, in its order: the point, the system's sentence, the rule, the mark."""
    return [{"point": _cell(m["item"]), "what_the_records_show": _cell(m["sentence"]), "rule": _cell(m["rule"]),
             "mark": m["standing"]} for m in _measures(case)]


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_operator"]
    exc, goods, customer = case["exception"], case["goods"], worked["customer"]
    lines = ["%s: customer %s %s; carrier %s; lane %s; %s %s of %s; %s %s exception raised by %s on %s." % (
        case["id"], customer["id"], customer["name"], worked["carrier"], case["lane"], goods["count"], goods["unit"],
        goods["description"], "an" if exc["kind"][:1] in "aeiou" else "a", exc["kind"], exc["raised_by"], when(exc["raised_at"]))]
    shown = [m for m in _measures(case) if m["standing"] in TOLD]
    lines.append(" ".join([worked["route_sentence"]] + ["%s, %s (%s): %s" % (m["item"].capitalize(), m["standing"], m["rule"],
                                                                                  m["sentence"]) for m in shown]))
    safety = [m for m in _measures(case) if m["standing"] == "safety point"]
    goods_dg = worked.get("dangerous_goods_worked_out") or {}
    if safety:
        if goods_dg.get("container") and goods_dg.get("class"):
            lines.append("Dangerous goods on board: %s, class %s, %s, the terminal's declaration %s." % (
                goods_dg["container"], goods_dg["class"], goods_dg.get("covers") or "as the class table gives it",
                goods_dg.get("declaration_id") or "not held"))
        else:
            lines.append("Dangerous goods on board: " + " ".join(m["sentence"] for m in safety))
    settle = [m for m in _measures(case) if m["standing"] in TO_SETTLE]
    lines.append(DECIDES + (" To settle first: %s." % "; ".join("%s, %s" % (m["item"], m["standing"]) for m in settle)
                            if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_exception_triage, each given to the Tool step as its own argument."""
    case = _loaded(case, "id")
    return {"shipment_id": case["id"], "rows": triage_rows(case), "proposal": proposal_of(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case, "id"), _loaded(saved, "applied")
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = (saved.get("detail") or saved.get("message")) if isinstance(saved, dict) else saved
        raise SystemExit("The freight system did not say that the triage of %s was saved: %s. No reply was written."
                         % (case["id"], _plain(said)))
    kept = {k: v for k, v in body.items() if k not in ("shipment_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved triage of %s, version %s, does not hold the triage that was built. No reply was written. "
                         "Read the triages saved on the shipment before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the triage is saved as a draft. Nothing was rerouted and no claim was opened." % draft["version"],
        "", HEADING, "", "| # | Point | What the records show | Rule | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["point"], r["what_the_records_show"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names SHP-7101"    prints the shipment id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_shipment_id(" ".join(sys.argv[1:])))

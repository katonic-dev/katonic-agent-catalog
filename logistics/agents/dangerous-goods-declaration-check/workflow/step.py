"""Dangerous Goods Declaration Check, the code steps of the workflow. Plain Python, standard library only.

The operator's terminal system already does the whole of this job but the writing. One read of a dangerous goods
declaration's check gives the declaration as received, the booking, the class table's row for each class, the yard slot
and the stowage plan, and one measure for the dangerous goods and for each rule SG-1 to SG-9, each with a standing in
the words of the marks and a sentence, with the figures under each class where the declaration and the booking give
two. So code writes every row of the check and every line of the summary from those fields and sentences, and the
workflow has no model step.

find_declaration_id(message)    the one declaration id in the message, in any shape the platform sends it
checked_read(case, asked_for)   holds the read to the declaration asked for and to the parts the check is written from
check_rows(case)                the rows of the table: the dangerous goods first, then SG-1 to SG-9, in the system's order
save_body(case)                 the fields of save_dangerous_goods_check: rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_dangerous_goods_check returns and saved what save_dangerous_goods_check returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

DECLARATION_ID = r"\bDGD-\d{4}\b"
AUTHOR = "Dangerous Goods Declaration Check (workflow form)"
NOTHING = "Nothing was checked or saved."
HEADING = "Draft dangerous goods declaration check. For the dangerous goods officer. Not issued."
MARKS = ("safety point", "met", "not met", "does not apply", "disagree", "rules silent")
ALL_MET = "for the dangerous goods officer, every rule met"
CORRECTED = "back to the shipper for a corrected declaration"
NOT_MET = "for the dangerous goods officer, a quantity or segregation rule not met"
DISAGREE = "for the dangerous goods officer, the records disagree"
SILENT = "for the dangerous goods officer, the rules do not cover it"
RULES = ("SG-1", "SG-2", "SG-3", "SG-4", "SG-5", "SG-6", "SG-7", "SG-8", "SG-9")
READ_KEYS = ("id", "shipper_id", "container", "container_size", "proper_shipping_name", "class", "packing_group",
             "net_quantity", "booking", "call_id", "added_by_the_operator")
WORKED_KEYS = ("shipper", "yard_slot", "rule_measures", "proposal_the_rules_give")
MEASURE_KEYS = ("rule", "standing", "sentence", "source")
TOLD = ("not met", "disagree", "rules silent")
TO_SETTLE = ("disagree", "rules silent")
ALL_WELL = "Every rule is met or does not apply."
DECIDES = "The dangerous goods officer accepts or rejects the dangerous goods."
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


def find_declaration_id(message):
    """The one dangerous goods declaration id the message names. The id is taken by one pattern from anywhere in the
    message, so a bare id, a sentence, "declaration_id: DGD-5201", "declaration_id DGD-5201" and the form as JSON all
    give it. The same id given twice is one id. No id, or two different ids, stops the run."""
    found = sorted(set(x.upper() for x in re.findall(DECLARATION_ID, str(message or ""), re.I)))
    if len(found) != 1:
        raise SystemExit("The message must name one dangerous goods declaration by its id, for example DGD-5201. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _measures(case):
    return case["added_by_the_operator"]["rule_measures"]


def proposal_of(case):
    """The first that holds: rules silent; disagree; SG-3, SG-4 or SG-5 not met; SG-1, SG-2 or SG-6 not met; otherwise
    every rule met. The row of the dangerous goods changes nothing here."""
    standing = {m["rule"]: m["standing"] for m in _measures(case)[1:]}
    if "rules silent" in standing.values():
        return SILENT
    if "disagree" in standing.values():
        return DISAGREE
    if [r for r in ("SG-3", "SG-4", "SG-5") if standing.get(r) == "not met"]:
        return NOT_MET
    if [r for r in ("SG-1", "SG-2", "SG-6") if standing.get(r) == "not met"]:
        return CORRECTED
    return ALL_MET


def checked_read(case, asked_for=""):
    """The read of the declaration, held to the declaration asked for and to the parts the check is written from."""
    case = _loaded(case, "id")
    if isinstance(case, dict) and not case.get("id") and case.get("detail"):
        raise SystemExit(_plain(case["detail"]))
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the dangerous goods declaration did not come back as one declaration. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the declaration that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_operator") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = worked["rule_measures"]
    for m in measures:
        if [k for k in MEASURE_KEYS if not m.get(k)] or m["standing"] not in MARKS:
            raise SystemExit("The read of %s gives a measure the check cannot be written from: %s. %s"
                             % (case["id"], _plain(json.dumps(m)), NOTHING))
    if [m["rule"] for m in measures] != ["the dangerous goods"] + list(RULES) or measures[0]["standing"] != "safety point":
        raise SystemExit("The read of %s does not give the dangerous goods and the rules SG-1 to SG-9 in order. %s"
                         % (case["id"], NOTHING))
    given = worked["proposal_the_rules_give"]
    if proposal_of(case) != given:
        raise SystemExit("The read of %s gives the proposal %s, and its marks give %s. %s"
                         % (case["id"], given, proposal_of(case), NOTHING))
    return case


def check_rows(case):
    """One row for each measure the system gives, in its order: the rule, the system's sentence, the source, the mark."""
    return [{"rule": _cell(m["rule"]), "what_the_declaration_shows": _cell(m["sentence"]), "source": _cell(m["source"]),
             "mark": m["standing"]} for m in _measures(case)]


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_operator"]
    booked = (case["booking"] or {}).get("class")
    klass = ("class %s by the declaration, class %s by the booking" % (case["class"], booked)
             if booked and booked != case["class"] else "class %s" % case["class"])
    quantity = case["net_quantity"] or {}
    lines = ["%s: shipper %s; %s (%s); %s, packing group %s; %s; %s %s net; vessel call %s." % (
        case["id"], worked["shipper"], case["container"], case["container_size"], klass, case["packing_group"],
        case["proper_shipping_name"], format(quantity.get("value") or 0, ","), quantity.get("unit") or "", case["call_id"])]
    shown = [m for m in _measures(case) if m["standing"] in TOLD]
    lines.append(" ".join("%s, %s: %s" % (m["rule"], m["standing"], m["sentence"]) for m in shown) if shown else ALL_WELL)
    block = (worked["yard_slot"] or {}).get("block_id")
    lines.append("The dangerous goods: class %s, %s, %s." % (case["class"], case["container"],
                                                              ("yard block " + block) if block else "no yard block planned"))
    settle = [m for m in _measures(case) if m["standing"] in TO_SETTLE]
    lines.append(DECIDES + (" To settle first: %s." % "; ".join("%s, %s" % (m["rule"], m["standing"]) for m in settle)
                            if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_dangerous_goods_check, each given to the Tool step as its own argument."""
    case = _loaded(case, "id")
    return {"declaration_id": case["id"], "rows": check_rows(case), "proposal": proposal_of(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case, "id"), _loaded(saved, "applied")
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = (saved.get("detail") or saved.get("message")) if isinstance(saved, dict) else saved
        raise SystemExit("The terminal system did not say that the check of %s was saved: %s. No reply was written."
                         % (case["id"], _plain(said)))
    kept = {k: v for k, v in body.items() if k not in ("declaration_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was built. No reply was written. "
                         "Read the checks saved on the declaration before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the dangerous goods check is saved as a draft. The declaration and the container are unchanged."
        % draft["version"], "", HEADING, "", "| # | Rule | What the declaration shows | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["rule"], r["what_the_declaration_shows"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names DGD-5201"    prints the declaration id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_declaration_id(" ".join(sys.argv[1:])))

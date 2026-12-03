"""Import Declaration Check, the code steps of the workflow. Plain Python, standard library only.

The operator's customs system already does the whole of this job but the writing. One read of an import declaration's
check gives the declaration as drafted, its document set, the certificate and the permit, and every customs rule
worked out: the data elements, the customs value, the tariff heading, the packing list, the issued transport document,
the origin and the preference, the import permit, and the duty and import tax, each with a rule, a standing in the
words of the marks and a sentence, and the dangerous goods in a row of their own where the declaration names them. So
code writes every row of the check and every line of the summary from those fields and sentences, and the workflow
has no model step.

find_declaration_id(message)    the one import declaration id in the message, in any shape the platform sends it
checked_read(case, asked_for)   holds the read to the declaration asked for and to the parts the check is written from
check_rows(case)                the rows of the table, one for each check, in the system's order
save_body(case)                 the fields of save_declaration_check: rows, proposal, summary, author
render_reply(case, saved)       the reply, in the shape the agent's instructions set

case is what get_declaration_check returns and saved what save_declaration_check returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

DECLARATION_ID = r"\bDEC-\d{4}\b"
AUTHOR = "Import Declaration Check (workflow form)"
NOTHING = "Nothing was checked or saved."
HEADING = "Draft import declaration check. For the customs broker supervisor. Not issued."
MARKS = ("safety point", "met", "error", "warning", "disagree", "rules silent", "does not apply", "worked out")
SILENT = "for the customs broker supervisor, the rules are silent"
ERRORS = "back to the broker team, errors to correct"
DISAGREE = "for the customs broker supervisor, the records disagree"
WARNINGS = "for the customs broker supervisor, warnings to weigh"
READY = "for the customs broker supervisor, ready to file"
READ_KEYS = ("id", "importer_id", "consignor_id", "description", "tariff_heading", "dangerous_goods", "drafted_on",
             "added_by_the_operator")
WORKED_KEYS = ("importer", "consignor", "rule_measures", "proposal_the_rules_give")
MEASURE_KEYS = ("item", "rule", "standing", "sentence")
TOLD = ("error", "disagree", "warning", "rules silent")
DUTY = "duty and import tax"
DECIDES = "The customs broker supervisor files the declaration or sends it back."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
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
    """2026-11-30 as 30 Nov 2026, the way the customs system's sentences write a date."""
    iso = str(iso or "")
    return "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1], iso[:4])


def find_declaration_id(message):
    """The one import declaration id the message names. The id is taken by one pattern from anywhere in the message, so
    a bare id, a sentence, "declaration_id: DEC-6101", "declaration_id DEC-6101" and the form as JSON all give it. The
    same id given twice is one id. No id, or two different ids, stops the run."""
    found = sorted(set(x.upper() for x in re.findall(DECLARATION_ID, str(message or ""), re.I)))
    if len(found) != 1:
        raise SystemExit("The message must name one import declaration by its id, for example DEC-6101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _measures(case):
    return case["added_by_the_operator"]["rule_measures"]


def proposal_of(case):
    """The first that holds: rules silent; an error; disagree; a warning; otherwise ready to file. The row of the
    dangerous goods and the rows marked does not apply or worked out change nothing here."""
    marks = [m["standing"] for m in _measures(case)]
    for mark, proposal in (("rules silent", SILENT), ("error", ERRORS), ("disagree", DISAGREE), ("warning", WARNINGS)):
        if mark in marks:
            return proposal
    return READY


def checked_read(case, asked_for=""):
    """The read of the declaration, held to the declaration asked for and to the parts the check is written from."""
    case = _loaded(case, "id")
    if isinstance(case, dict) and not case.get("id") and case.get("detail"):
        raise SystemExit(_plain(case["detail"]))
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the import declaration did not come back as one declaration. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the declaration that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_operator") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = worked["rule_measures"]
    if not measures:
        raise SystemExit("The read of %s gives no customs rule worked out. %s" % (case["id"], NOTHING))
    for m in measures:
        if [k for k in MEASURE_KEYS if not m.get(k)] or m["standing"] not in MARKS:
            raise SystemExit("The read of %s gives a measure the check cannot be written from: %s. %s"
                             % (case["id"], _plain(json.dumps(m)), NOTHING))
    safety = [m for m in measures if m["standing"] == "safety point"]
    if bool(safety) != bool(case["dangerous_goods"]) or (safety and measures[0] is not safety[0]):
        raise SystemExit("The read of %s does not give the dangerous goods the declaration names in a first row of their own. %s"
                         % (case["id"], NOTHING))
    given = worked["proposal_the_rules_give"]
    if proposal_of(case) != given:
        raise SystemExit("The read of %s gives the proposal %s, and its marks give %s. %s"
                         % (case["id"], given, proposal_of(case), NOTHING))
    return case


def check_rows(case):
    """One row for each check the system gives, in its order: the check, the system's sentence, the rule, the mark."""
    return [{"check": _cell(m["item"]), "what_the_records_show": _cell(m["sentence"]), "rule": _cell(m["rule"]),
             "mark": m["standing"]} for m in _measures(case)]


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_operator"]
    importer, consignor = worked["importer"], worked["consignor"]
    heading = ("under %s" % case["tariff_heading"]) if _plain(case["tariff_heading"]) else "with the heading blank"
    lines = ["%s: importer %s %s; consignor %s %s; %s %s; drafted %s." % (
        case["id"], importer["id"], importer["name"], consignor["id"], consignor["name"], case["description"], heading,
        worked.get("drafted_on_written_out") or when(case["drafted_on"]))]
    shown = [m for m in _measures(case) if m["standing"] in TOLD]
    if shown:
        lines.append(" ".join("%s, %s: %s" % (m["rule"], m["standing"], m["sentence"]) for m in shown))
    else:
        duty = [m["sentence"] for m in _measures(case) if m["item"] == DUTY]
        lines.append(" ".join(["Every rule is met or does not apply."] + duty))
    goods = case["dangerous_goods"]
    if goods:
        lines.append("Dangerous goods: %s, class %s, %s." % (goods.get("goods"), goods.get("class"), goods.get("container")))
    settle = [m for m in _measures(case) if m["standing"] in ("disagree", "rules silent", "warning")]
    lines.append(DECIDES + (" To settle or weigh first: %s." % "; ".join("%s %s, %s" % (m["rule"], m["item"], m["standing"])
                                                                          for m in settle) if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_declaration_check, each given to the Tool step as its own argument."""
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
        raise SystemExit("The customs system did not say that the check of %s was saved: %s. No reply was written."
                         % (case["id"], _plain(said)))
    kept = {k: v for k, v in body.items() if k not in ("declaration_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was built. No reply was written. "
                         "Read the checks saved on the declaration before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the declaration check is saved as a draft. The declaration is unchanged and nothing was filed."
        % draft["version"], "", HEADING, "", "| # | Check | What the records show | Rule | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["check"], r["what_the_records_show"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names DEC-6101"    prints the declaration id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_declaration_id(" ".join(sys.argv[1:])))

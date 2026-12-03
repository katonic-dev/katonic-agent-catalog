"""Macro and Template Audit, the code steps of the workflow. Plain Python, standard library only.

The company's support system already does the whole of this job but the writing. One read of a template set gives,
under added_by_the_company, a head sentence and one measure for each template: each policy value it quotes against the
value in force, and its last review against the 180 days allowed; each with its rule, its standing (current, out of
date, review due, cannot tell) and a sentence, then the proposal the rules give. So code writes every row of the audit
and every line of the summary from those fields and sentences, and the workflow has no model step.

find_set(message)              the one template set id in the message, in any shape the platform sends it
checked_read(case, asked_for)  holds the read to the set asked for and to the parts the audit is written from
table_rows(case)               the rows of the table, in the system's order
save_body(case)                the fields of save_macro_and_template_audit: set, rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_macro_and_template_audit returns and saved what save_macro_and_template_audit returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

AUTHOR = "Macro and Template Audit (workflow form)"
NOTHING = "Nothing was audited or saved."
SET_ID = r"\bTPS-\d{4}\b"
MARKS = ("current", "out of date", "review due", "cannot tell")
PROPOSALS = (("cannot tell", "for the service quality lead, the templates that cannot be told first"),
             ("out of date", "for the service quality lead, the out of date templates first"),
             ("review due", "for the service quality lead, the reviews due"),
             (None, "for the service quality lead, every template current"))
SHOWN = ("out of date", "review due", "cannot tell")
ALL_CLEAR = "Every template quotes the policy values in force and was reviewed within the 180 days allowed."
ASKED_KEY = "id"
SAVE_KEY = "set_id"
READ_KEYS = ("id", "name", "templates", "added_by_the_company")
WORKED_KEYS = ("head_sentence", "rule_measures", "proposal_the_rules_give")
ROW_KEY = "template"
DECIDES = "The service quality lead decides each change to a template; no template was changed."
HEADING = "Draft template audit. For the service quality lead. No template changed."
COLUMNS = "| # | Template | What the records show | Rule | Mark |"
SAVED = "Saved: version %s of the template audit is saved as a draft. No template was changed."


def find_set(message):
    """The one template set id the message names, as TPS-4951, taken from anywhere in the message, so the bare id, a
    sentence that holds it, "set: TPS-4951" and the form as JSON text all give it. No id, or two different ids, stops the
    run."""
    found = set(re.findall(SET_ID, str(message or "").upper()))
    if len(found) != 1:
        raise SystemExit("The message must name one template set, for example TPS-4951. It names %s. %s"
                         % (", ".join(sorted(found)) if found else "none", NOTHING))
    return found.pop()


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text. An MCP tool's output can come as
    {"content": [{"type": "text", "text": "<the JSON answer>"}]}: the text is the value."""
    if isinstance(value, str):
        value = json.loads(value)
    content = value.get("content") if isinstance(value, dict) and set(value) <= {"content", "isError", "structuredContent"} else None
    if isinstance(content, list) and content and all(isinstance(c, dict) and c.get("type") == "text" for c in content):
        text = "".join(c.get("text", "") for c in content)
        try:
            return json.loads(text)
        except ValueError:
            return {"error": text}
    return value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _cell(value):
    """A table cell: one plain line, "-" where it is empty, and never starting with a dash otherwise."""
    text = _plain(value)
    return text if text and not text.startswith("-") else (text.lstrip("- ") or "-")


def proposal(case):
    """The first proposal whose standing a row holds, in the order the instructions set."""
    standings = [m["standing"] for m in case["added_by_the_company"]["rule_measures"]]
    return next(words for standing, words in PROPOSALS if standing is None or standing in standings)


def checked_read(case, asked_for=""):
    """The read, held to the one asked for and to the parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get(ASKED_KEY):
        raise SystemExit("The read did not come back as one record. %s %s" % (_plain((case or {}).get("detail", "")) if isinstance(case, dict) else "", NOTHING))
    if asked_for and case.get(ASKED_KEY) != asked_for:
        raise SystemExit("The message names %s and the record that was read is %s. %s" % (asked_for, case.get(ASKED_KEY), NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_company") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the audit is written from. %s" % (case[ASKED_KEY], ", ".join(missing), NOTHING))
    measures = case["added_by_the_company"]["rule_measures"]
    if not measures:
        raise SystemExit("The read of %s gives no row. %s" % (case[ASKED_KEY], NOTHING))
    for m in measures:
        if m.get("standing") not in MARKS or not _plain(m.get("sentence")) or not _plain(m.get("item")):
            raise SystemExit("The read of %s gives the row %s without a standing in the system's words and a sentence. %s"
                             % (case[ASKED_KEY], m.get("item"), NOTHING))
    if case["added_by_the_company"]["proposal_the_rules_give"] != proposal(case):
        raise SystemExit("The read of %s gives the proposal %r, and its rows give %r. %s"
                         % (case[ASKED_KEY], case["added_by_the_company"]["proposal_the_rules_give"], proposal(case), NOTHING))
    return case


def table_rows(case):
    """One row for each measure, in the system's order: the item, the system's sentence whole, the rule and the standing."""
    return [{ROW_KEY: _cell(m["item"]), "what_the_records_show": _cell(m["sentence"]), "rule": _cell(m.get("rule")),
             "mark": m["standing"]} for m in case["added_by_the_company"]["rule_measures"]]


def summary_lines(case):
    """The head sentence, the rows to look at (or the sentence that there is none) and who decides. The Saved line follows
    once the system has said the draft was saved."""
    worked = case["added_by_the_company"]
    shown = [m for m in worked["rule_measures"] if m["standing"] in SHOWN]
    lines = [worked["head_sentence"]]
    if shown:
        lines.append(" ".join("%s, %s: %s" % (m["item"], m["standing"], m["sentence"]) for m in shown))
    else:
        lines.append(ALL_CLEAR)
    lines.append(DECIDES)
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of the save, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {SAVE_KEY: case[ASKED_KEY], "rows": table_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The support system did not say that the audit of %s was saved. No reply was written. %s"
                         % (case[ASKED_KEY], _plain((saved or {}).get("message", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k in ("rows", "proposal", "summary")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved audit of %s, version %s, does not hold the audit that was built. No reply was "
                         "written. Read the drafts saved on it before relying on any of them." % (case[ASKED_KEY], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [SAVED % draft["version"], "", HEADING, "", COLUMNS, "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r[ROW_KEY], r["what_the_records_show"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                   prints the body of the save
    # python step.py "a message that names a set"   prints what the first step finds
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_set(" ".join(sys.argv[1:])))

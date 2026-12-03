"""Council Meeting Paper Preparation, the code steps of the workflow. Plain Python, standard library only.

The authority's council system already does the whole of this job but the writing. One read of an agenda item gives the
report author's file (the title, the committee, the meeting date, the purpose, the background, the decisions asked for, the
consultation and the background papers) and every council paper rule CP-1 to CP-7 measured, each with its standing, its
source and the system's sentence, and the list of what the report author must add. So code writes every section of the
paper, every item for the report author and every line of the summary from those fields and sentences, and the workflow
has no model step.

find_item_id(message)               the one agenda item id in the message
checked_read(case, asked_for)       holds the read to the item asked for, or stops
paper_sections(case)                the sections of the paper, in the council's order
for_the_author(case)                the numbered items the report author must add
proposal(case)                      the one proposal, by the first rule of the instructions that holds
save_body(case)                     the arguments of save_council_paper
render_reply(case, saved)           the reply, in the shape the agent's instructions set

case is what get_council_paper_check returns and saved what save_council_paper returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

ITEM_ID = r"\bAGI-\d{4}\b"
AUTHOR = "Council Meeting Paper Preparation (workflow form)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft council paper. For the committee clerk. Not published."
READY = "for the committee clerk, the paper is ready to publish"
MISSING = "back to the report author for what is missing"
NOT_MET = "for the committee clerk, a rule is not met"
CANNOT = "for the committee clerk, the file cannot settle a rule"
STANDINGS = ("met", "not met", "missing", "cannot tell", "does not apply")
RULES = ("CP-1", "CP-2", "CP-3", "CP-4", "CP-5", "CP-6", "CP-7")
READ_KEYS = ("id", "status", "title", "committee", "purpose", "background", "consultation", "added_by_the_authority")
WORKED_KEYS = ("meeting_written_out", "decisions_sentence", "cost_written_out", "background_papers_sentence",
               "rule_measures", "for_the_report_author")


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


def find_item_id(message):
    """The one agenda item id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(ITEM_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one agenda item by its id, for example AGI-4101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the item for its paper, held to the item asked for and to the parts the paper is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the agenda item did not come back as one item. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the item that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_authority") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the paper is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    rules = [r.get("rule") for r in worked["rule_measures"]]
    odd = [r.get("rule") for r in worked["rule_measures"] if r.get("standing") not in STANDINGS]
    if tuple(rules) != RULES or odd:
        raise SystemExit("The read of %s does not give the rules CP-1 to CP-7 in order, each with a standing the paper "
                         "knows: %s. %s" % (case["id"], ", ".join(map(str, odd or rules)), NOTHING))
    return case


def _measure(case, rule):
    return next(m for m in case["added_by_the_authority"]["rule_measures"] if m["rule"] == rule)


def _row(section, says, source, mark):
    return {"section": _plain(section), "what_the_paper_says": _cell(says), "source": _cell(source), "mark": mark}


def _ruled(case, section, rule, before=""):
    m = _measure(case, rule)
    says = (_sentence(before) + " " if before else "") + _sentence(m["sentence"])
    return _row("%s (%s)" % (section, rule), says, m.get("source"), m["standing"])


def paper_sections(case):
    """Every section of the paper, in the council's order: each is the report author's text, or the system's sentence for
    the rule it answers with the rule's standing as its mark."""
    worked = case["added_by_the_authority"]
    return [
        _row("Title and meeting", "%s. For the %s, meeting %s." % (_plain(case["title"]).rstrip("."), case["committee"],
                                                                  worked["meeting_written_out"]), case["id"], "recorded"),
        _row("Purpose", _sentence(case["purpose"]), case["id"], "recorded"),
        _ruled(case, "Decisions asked for", "CP-1", worked["decisions_sentence"]),
        _row("Background", _sentence(case["background"]), case["id"], "recorded"),
        _ruled(case, "Financial implications", "CP-2"),
        _ruled(case, "Legal implications", "CP-3"),
        _ruled(case, "Equality implications", "CP-4"),
        _row("Consultation", _sentence(case["consultation"]), case["id"], "recorded"),
        _ruled(case, "Key decision and forward plan", "CP-5"),
        _ruled(case, "Exempt information", "CP-6"),
        _ruled(case, "Publication", "CP-7"),
        _row("Background papers", _sentence(worked["background_papers_sentence"]), case["id"], "recorded"),
    ]


def for_the_author(case):
    """One numbered item for each thing the system lists as to be added, in the system's words."""
    asks = ["Please add %s." % _plain(item).rstrip(".") for item in case["added_by_the_authority"]["for_the_report_author"]]
    return ["%d. %s" % (n, ask) for n, ask in enumerate(asks, start=1)]


def proposal(case):
    """The first of the instructions' four proposals that holds. A rule that does not apply changes none."""
    marks = {m["standing"] for m in case["added_by_the_authority"]["rule_measures"]}
    for mark, said in (("cannot tell", CANNOT), ("not met", NOT_MET), ("missing", MISSING)):
        if mark in marks:
            return said
    return READY


def summary_lines(case):
    """At most four lines; the Saved line is the last and is written once the system has said the draft was saved."""
    worked = case["added_by_the_authority"]
    lines = ["%s: %s, for the %s, meeting %s; %s." % (case["id"], _plain(case["title"]).rstrip("."), case["committee"],
                                                       worked["meeting_written_out"], case["status"]),
             "%s Cost: %s." % (_sentence(worked["decisions_sentence"]), worked["cost_written_out"])]
    open_rules = [m for m in worked["rule_measures"] if m["standing"] not in ("met", "does not apply")]
    lines.append(" ".join("%s %s: %s" % (m["rule"], m["standing"], _sentence(m["sentence"])) for m in open_rules)
                 or "Every rule is met by the system's measure, or does not apply.")
    decides = {READY: "The committee clerk decides whether the paper is published.",
               MISSING: "The report author adds what is missing; the committee clerk decides once it is in.",
               NOT_MET: "The committee clerk decides how the item goes forward with the rule that is not met.",
               CANNOT: "The committee clerk settles what the file cannot tell."}
    lines.append(decides[proposal(case)])
    return [_plain(line) for line in lines]


def save_body(case):
    """The arguments of save_council_paper: the item's id, which the tool puts in the path, then each field of the body
    by itself."""
    case = _loaded(case)
    return {"item_id": case["id"], "sections": paper_sections(case), "for_the_report_author": for_the_author(case),
            "proposal": proposal(case), "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The council system did not say that the paper of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("item_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved paper of %s, version %s, does not hold the paper that was built. No reply was written. "
                         "Read the papers on the item before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the paper is saved as a draft. The item is unchanged and nothing was published." % draft["version"],
        "", HEADING, "", "| # | Section | What the paper says | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["section"], r["what_the_paper_says"], r["source"], r["mark"])
            for n, r in enumerate(body["sections"], start=1)]
    if body["for_the_report_author"]:
        out += ["", "For the report author"] + body["for_the_report_author"]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json                              prints the arguments of the save
    # py step.py "a message that names AGI-4101"        prints the item id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_item_id(" ".join(sys.argv[1:])))

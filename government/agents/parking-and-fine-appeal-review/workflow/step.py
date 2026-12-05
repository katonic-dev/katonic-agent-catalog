"""Parking and Fine Appeal Review, the code steps of the workflow. Plain Python, standard library only.

The authority's parking system measures every ground of appeal GR-1 to GR-6 against its records, and the time rule AP-1,
in one read of the appeal. What it cannot do is read the appellant's statement, which a person wrote in their own words:
which of the allowed grounds the statement raises, and what in it is a reason that is no ground (mitigation). That is the
one model step. Code holds the model's answer to the statement (every quote must be in it, every ground one of GR-1 to
GR-6), prints the whole sentence of the statement that holds each quote, and writes every row, the proposal and every line
of the summary from the system's fields and sentences.

find_appeal_id(message)                  the one appeal id in the message
checked_read(case, asked_for)            holds the read to the appeal asked for, or stops
question(case)                           the question for the model: the statement and the grounds allowed, as JSON text
parse_answer(answer)                     the model's answer as a dict
check_answer(case, answer)               holds the answer to the statement, or stops; gives the grounds and the mitigation
recommendation_rows(case, checked)       the rows of the table, in the order the instructions set
proposal(case, checked)                  the one proposal, by the first rule of the instructions that holds
save_body(case, checked)                 the arguments of save_appeal_recommendation
render_reply(case, checked, saved)       the reply, in the shape the agent's instructions set

case is what get_appeal_review returns, answer what the model step gives and saved what save_appeal_recommendation
returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

APPEAL_ID = r"\bPAP-\d{4}\b"
AUTHOR = "Parking and Fine Appeal Review (workflow form)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft appeal recommendation. For the appeals officer. Not decided."
OUT_OF_TIME = "for the appeals officer, the appeal is out of time"
CANCEL = "for the appeals officer, cancel the notice: a ground is supported"
CANNOT = "for the appeals officer, the records cannot settle a ground"
NONE_RAISED = "for the appeals officer, no allowed ground is raised"
UPHOLD = "for the appeals officer, uphold the notice: no ground raised is supported"
GROUND_STANDINGS = ("supported", "not supported", "cannot tell")
GROUNDS = ("GR-1", "GR-2", "GR-3", "GR-4", "GR-5", "GR-6")
END_MARKS = " .,;:!?\"'“”‘’"
READ_KEYS = ("id", "notice_id", "appellant", "channel", "statement", "status", "added_by_the_authority")
WORKED_KEYS = ("received_written_out", "notice_sentence", "time_rule", "ground_measures", "grounds_allowed")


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


def find_appeal_id(message):
    """The one appeal id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(APPEAL_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one parking appeal by its id, for example PAP-4201. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the appeal for review, held to the appeal asked for and to the parts the recommendation is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the parking appeal did not come back as one appeal. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the appeal that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_authority") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the recommendation is written from. %s"
                         % (case["id"], ", ".join(missing), NOTHING))
    grounds = [g.get("rule") for g in worked["ground_measures"]]
    odd = [g.get("rule") for g in worked["ground_measures"] if g.get("standing") not in GROUND_STANDINGS]
    if tuple(grounds) != GROUNDS or odd or worked["time_rule"].get("standing") not in ("met", "not met"):
        raise SystemExit("The read of %s does not give the grounds GR-1 to GR-6 and the time rule, each with a standing the "
                         "recommendation knows. %s" % (case["id"], NOTHING))
    if not _plain(case["statement"]):
        raise SystemExit("The appeal %s holds no statement to read. %s" % (case["id"], NOTHING))
    return case


def question(case):
    """What the model is given: the appeal's id, the statement as written and the grounds allowed. Not the records: the
    model says what the statement raises, and the system has already measured each ground."""
    case = _loaded(case)
    return {"appeal_id": case["id"], "statement": _plain(case["statement"]),
            "grounds": [{"id": g["id"], "title": g["title"], "ground": g["ground"]}
                        for g in case["added_by_the_authority"]["grounds_allowed"]]}


def parse_answer(answer):
    """The model's answer as a dict: given as a dict, as JSON text (with or without a code fence), or as a dict that
    holds that text under one key."""
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(next(iter(answer.values())), str):
        answer = next(iter(answer.values()))
    if isinstance(answer, str):
        text = answer.strip()
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
        try:
            answer = json.loads(text)
        except ValueError:
            raise SystemExit("The reading of the statement is not one JSON object, so nothing was saved.")
    if not isinstance(answer, dict):
        raise SystemExit("The reading of the statement is not one JSON object, so nothing was saved.")
    return answer


def _bare(text):
    return _plain(text).strip(END_MARKS)


def _sentences(statement):
    """The statement as its sentences, each with where it starts and ends in the statement as one line."""
    text, out, start = _plain(statement), [], 0
    for found in re.finditer(r"[.!?](?=\s|$)", text):
        out.append((start, found.end(), text[start:found.end()].strip()))
        start = found.end() + 1
    if start < len(text):
        out.append((start, len(text), text[start:].strip()))
    return out


def whole_sentence(statement, quote):
    """The whole sentence of the statement that holds the quote, or the sentences it runs across; None when the quote is
    not in the statement. A quote is compared with the end marks at either end stripped."""
    text, bare = _plain(statement), _bare(quote)
    at = text.find(bare) if bare else -1
    if at < 0:
        return None
    held = [s for start, end, s in _sentences(text) if start < at + len(bare) and end > at]
    return " ".join(held)


def check_answer(case, answer):
    """The model's answer held to the statement: the appeal is the one read, every ground is one of GR-1 to GR-6 and named
    once, and every quote is in the statement. Gives each ground with the whole sentence that holds its quote, in the
    order of the grounds, and each piece of mitigation by its whole sentence, in the order of the statement, leaving out a
    sentence already given for a ground. Any fault stops the run before the save."""
    case, answer = _loaded(case), parse_answer(answer)
    faults = []
    if _bare(answer.get("appeal_id")) != case["id"]:
        faults.append("the answer is for %s, not %s" % (_plain(answer.get("appeal_id")) or "no appeal", case["id"]))
    grounds, mitigation = answer.get("grounds"), answer.get("mitigation")
    if not isinstance(grounds, list) or not isinstance(mitigation, list):
        faults.append("the answer must give grounds and mitigation as two lists")
        grounds, mitigation = [], []
    named, kept = set(), []
    for g in grounds:
        gid = _bare(g.get("ground") if isinstance(g, dict) else "").upper()
        quote = g.get("quote") if isinstance(g, dict) else None
        if gid not in GROUNDS:
            faults.append("%s is not one of the grounds GR-1 to GR-6" % (gid or "a ground with no id"))
            continue
        if gid in named:
            faults.append("%s is named twice" % gid)
            continue
        held = whole_sentence(case["statement"], quote or "")
        if not held:
            faults.append("the quote for %s is not in the statement" % gid)
            continue
        named.add(gid)
        kept.append({"ground": gid, "quote": _bare(quote), "sentence": held})
    shown, extra = {k["sentence"] for k in kept}, []
    for x in mitigation:
        quote = x.get("quote") if isinstance(x, dict) else x
        held = whole_sentence(case["statement"], quote or "")
        if not held:
            faults.append("a quote given as mitigation is not in the statement")
            continue
        if held not in shown:
            shown.add(held)
            extra.append({"quote": _bare(quote), "sentence": held})
    if faults:
        raise SystemExit("The reading of the statement of %s was refused, so nothing was saved: %s."
                         % (case["id"], "; ".join(faults)))
    order = _plain(case["statement"])
    return {"grounds": sorted(kept, key=lambda k: GROUNDS.index(k["ground"])),
            "mitigation": sorted(extra, key=lambda k: order.find(k["sentence"]))}


def _measure(case, gid):
    return next(g for g in case["added_by_the_authority"]["ground_measures"] if g["rule"] == gid)


def _row(item, shows, source, mark):
    return {"item": _plain(item), "what_the_records_show": _cell(shows), "source": _cell(source), "mark": mark}


def recommendation_rows(case, checked):
    """Every row of the table, in the order of the instructions: the notice, the time rule, each ground the statement
    raises with the whole sentence that raises it and the system's sentence, each piece of mitigation, or a row that says
    no allowed ground is raised."""
    worked = case["added_by_the_authority"]
    rule = worked["time_rule"]
    rows = [_row("The notice", _sentence(worked["notice_sentence"]), case["notice_id"], "recorded"),
            _row("%s %s" % (rule["rule"], rule["title"]), _sentence(rule["sentence"]), rule.get("source"), rule["standing"])]
    for g in checked["grounds"]:
        m = _measure(case, g["ground"])
        rows.append(_row("%s %s" % (m["rule"], m["title"]), 'The appeal says: "%s" The records: %s'
                         % (g["sentence"], _sentence(m["sentence"])), m.get("source"), m["standing"]))
    if not checked["grounds"]:
        rows.append(_row("Grounds raised", "The appeal raises none of the allowed grounds GR-1 to GR-6.", case["id"],
                         "none raised"))
    for x in checked["mitigation"]:
        rows.append(_row("Mitigation, not a ground", 'The appeal says: "%s"' % x["sentence"], case["id"], "to weigh"))
    return rows


def proposal(case, checked):
    """The first of the instructions' five proposals that holds."""
    if case["added_by_the_authority"]["time_rule"]["standing"] == "not met":
        return OUT_OF_TIME
    marks = {_measure(case, g["ground"])["standing"] for g in checked["grounds"]}
    if "supported" in marks:
        return CANCEL
    if "cannot tell" in marks:
        return CANNOT
    if not checked["grounds"]:
        return NONE_RAISED
    return UPHOLD


def summary_lines(case, checked):
    """At most five lines; the Saved line is the last and is written once the system has said the draft was saved."""
    worked = case["added_by_the_authority"]
    rule = worked["time_rule"]
    lines = ["%s from %s, received %s by %s, against %s; %s." % (case["id"], _plain(case["appellant"]),
                                                                worked["received_written_out"], case["channel"],
                                                                case["notice_id"], case["status"]),
             _sentence(worked["notice_sentence"]),
             "%s %s: %s" % (rule["rule"], rule["standing"], _sentence(rule["sentence"]))]
    if checked["grounds"]:
        lines.append("Grounds raised: %s." % "; ".join("%s %s" % (g["ground"], _measure(case, g["ground"])["standing"])
                                                     for g in checked["grounds"]))
    else:
        lines.append("No allowed ground is raised.")
    if checked["mitigation"]:
        lines[-1] += " Mitigation to weigh: %d." % len(checked["mitigation"])
    raised = {g["ground"] for g in checked["grounds"]}
    missed = [m["rule"] for m in worked["ground_measures"] if m["standing"] == "supported" and m["rule"] not in raised]
    if missed:
        lines[-1] += (" The records support %s, which the reading of the statement did not raise: read the statement."
                      % " and ".join(missed))
    decides = {OUT_OF_TIME: "The appeals officer decides whether to consider an appeal out of time.",
               CANCEL: "The appeals officer decides whether to cancel the notice.",
               CANNOT: "The appeals officer settles what the records cannot.",
               NONE_RAISED: "The appeals officer weighs the mitigation and decides the appeal.",
               UPHOLD: "The appeals officer decides whether to uphold the notice."}
    lines.append(decides[proposal(case, checked)])
    return [_plain(line) for line in lines]


def save_body(case, checked):
    """The arguments of save_appeal_recommendation: the appeal's id, which the tool puts in the path, then each field of
    the body by itself."""
    case = _loaded(case)
    return {"appeal_id": case["id"], "rows": recommendation_rows(case, checked), "proposal": proposal(case, checked),
            "summary": "\n".join(summary_lines(case, checked)), "drafted_by": AUTHOR}


def render_reply(case, checked, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case, checked)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The parking system did not say that the recommendation on %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("appeal_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved recommendation on %s, version %s, does not hold the recommendation that was built. No "
                         "reply was written. Read the recommendations on the appeal before relying on any of them."
                         % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case, checked) + [
        "Saved: version %s of the recommendation is saved as a draft. The notice is unchanged and nothing was cancelled."
        % draft["version"], "", HEADING, "", "| # | Item | What the appeal and the records show | Source | Mark |",
        "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json answer.json                  prints the arguments of the save
    # py step.py "a message that names PAP-4201"        prints the appeal id
    if len(sys.argv) == 3 and sys.argv[1].endswith(".json"):
        case = checked_read(json.load(open(sys.argv[1], encoding="utf-8")))
        answer = json.load(open(sys.argv[2], encoding="utf-8"))
        print(json.dumps(save_body(case, check_answer(case, answer)), indent=1))
    else:
        print(find_appeal_id(" ".join(sys.argv[1:])))

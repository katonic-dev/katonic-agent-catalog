"""Permit Drawing Figures Extraction, the code steps of the workflow. Plain Python, standard library only.

The authority's licensing system holds the drawing sheets of a building permit application as the architect's words, the
figures to find (F-1 to F-7) and the figures the applicant gave on the form. What it cannot do is read a figure off a
sheet. That is the one model step. Code holds the model's answer to the sheets (every figure answered once, every sheet
one of the application's, every quote in that sheet, every value a number the quote gives), prints the whole sentence
that holds a quote, sets each figure beside the form's, and writes every row, the proposal and every line of the summary.

find_application_id(message)             the one building permit application id in the message
checked_read(case, asked_for)            holds the read to the application asked for, or stops
question(case)                           the question for the model: the figures to find and the sheets, as JSON text
parse_answer(answer)                     the model's answer as a dict
check_answer(case, answer)               holds the answer to the sheets, or stops; gives each figure as read
figure_rows(case, checked)               the rows of the table, one for each figure in the list's order
proposal(case, checked)                  the one proposal, by the first rule of the instructions that holds
save_body(case, checked)                 the arguments of save_drawing_figures
render_reply(case, checked, saved)       the reply, in the shape the agent's instructions set

case is what get_permit_drawings returns, answer what the model step gives and saved what save_drawing_figures returns.
A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

APPLICATION_ID = r"\bBPA-\d{4}\b"
AUTHOR = "Permit Drawing Figures Extraction (workflow form)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft drawing figures. For the building control officer. Not checked and not accepted."
DIFFER = "for the building control officer, figures on the drawings differ from the form: check them before the review"
MISSING = "for the building control officer, figures are not shown on the drawings: ask the applicant"
READY = "for the building control officer, the figures are ready to check"
SAME = "same as the form"
DIFFERS = "differs from the form"
NOT_ON_FORM = "not on the form"
NOT_SHOWN = "not shown on the drawings"
END_MARKS = " .,;:!?\"'“”‘’"
NUMBER_WORDS = {"single": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
                "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20, "thirty": 30}
SINGULAR = {"storeys": "storey", "spaces": "space"}
READ_KEYS = ("id", "sheets", "form_figures", "figures_to_find", "added_by_the_authority")
WORKED_KEYS = ("case_line", "for_whom", "sentence")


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


def find_application_id(message):
    """The one building permit application id the message names, by one pattern from anywhere in it: a typed sentence,
    the bare id, the builder's test line of the form, or the published form as JSON. No id, or two different ids, stops
    the run."""
    found = sorted({x.upper() for x in re.findall(APPLICATION_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one building permit application by its id, for example BPA-5301. It "
                         "names %s. %s" % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the application's drawings, held to the application asked for and to the parts the draft is written
    from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the drawings did not come back as one building permit application. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the application that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_authority") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the draft is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if not case["sheets"] or not case["figures_to_find"]:
        raise SystemExit("The read of %s gives no drawing sheet or no figure to find. %s" % (case["id"], NOTHING))
    return case


def question(case):
    """What the model is given: the application's id, the figures to find and the words on each sheet."""
    case = _loaded(case)
    return {"application_id": case["id"],
            "figures": [{"id": f["id"], "figure": f["figure"], "unit": f["unit"]} for f in case["figures_to_find"]],
            "sheets": [{"sheet": s["sheet"], "title": s["title"], "text": _plain(s["text"])} for s in case["sheets"]]}


def parse_answer(answer):
    """The model's answer as a dict: given as a dict, as JSON text (with or without a code fence), or as a dict that
    holds that text under one key."""
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(next(iter(answer.values())), str):
        answer = next(iter(answer.values()))
    if isinstance(answer, str):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", answer.strip())
        try:
            answer = json.loads(text)
        except ValueError:
            raise SystemExit("The reading of the drawings is not one JSON object, so nothing was saved.")
    if not isinstance(answer, dict):
        raise SystemExit("The reading of the drawings is not one JSON object, so nothing was saved.")
    return answer


def _bare(text):
    return _plain(text).strip(END_MARKS)


def _sentences(text):
    """The text as its sentences, each with where it starts and ends in the text as one line."""
    text, out, start = _plain(text), [], 0
    for found in re.finditer(r"[.!?](?=\s|$)", text):
        out.append((start, found.end(), text[start:found.end()].strip()))
        start = found.end() + 1
    if start < len(text):
        out.append((start, len(text), text[start:].strip()))
    return out


def whole_sentence(text, quote):
    """The whole sentence of the text that holds the quote, or the sentences it runs across; None when the quote is not in
    the text. A quote is compared with the end marks at either end stripped."""
    text, bare = _plain(text), _bare(quote)
    at = text.find(bare) if bare else -1
    if at < 0:
        return None
    return " ".join(s for start, end, s in _sentences(text) if start < at + len(bare) and end > at)


def numbers_in(text):
    """Every number the text gives, in digits (a comma between thousands allowed) or as a word."""
    found = [float(x.replace(",", "")) for x in re.findall(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?", text)]
    return found + [float(NUMBER_WORDS[w]) for w in re.findall(r"[a-z]+", text.lower()) if w in NUMBER_WORDS]


def _number(value):
    try:
        return float(str(value).replace(",", "").strip())
    except ValueError:
        return None


def _shown(value):
    return value is True or str(value).strip().lower() in ("true", "yes")


def check_answer(case, answer):
    """The model's answer held to the sheets: the application is the one read, every figure is answered once and no other,
    and a figure shown gives a sheet of the application, a quote that is in that sheet and a value that is a number the
    quote gives. Gives, for each figure in the list's order, whether it is shown and, if so, its value, its sheet and the
    whole sentence that holds the quote. Any fault stops the run before the save."""
    case, answer = _loaded(case), parse_answer(answer)
    figures = [f["id"] for f in case["figures_to_find"]]
    sheets = {s["sheet"]: s for s in case["sheets"]}
    faults, seen = [], {}
    if _bare(answer.get("application_id")) != case["id"]:
        faults.append("the answer is for %s, not %s" % (_plain(answer.get("application_id")) or "no application", case["id"]))
    given = answer.get("figures")
    if not isinstance(given, list):
        faults.append("the answer must give the figures as a list")
        given = []
    for item in given:
        fid = _bare(item.get("figure") if isinstance(item, dict) else "").upper()
        if fid not in figures:
            faults.append("%s is not a figure of the list" % (fid or "a figure with no id"))
            continue
        if fid in seen:
            faults.append("%s is answered twice" % fid)
            continue
        if not _shown(item.get("shown")):
            seen[fid] = {"figure": fid, "shown": False}
            continue
        sheet = _bare(item.get("sheet")).upper()
        if sheet not in sheets:
            faults.append("%s gives sheet %s, which is not a sheet of %s" % (fid, sheet or "none", case["id"]))
            continue
        held = whole_sentence(sheets[sheet]["text"], item.get("quote") or "")
        if not held:
            faults.append("the quote for %s is not on sheet %s" % (fid, sheet))
            continue
        value = _number(item.get("value"))
        if value is None or value not in numbers_in(_bare(item.get("quote"))):
            faults.append("the value %s for %s is not a number the quote gives" % (_plain(item.get("value")) or "none", fid))
            continue
        seen[fid] = {"figure": fid, "shown": True, "value": value, "sheet": sheet, "sentence": held}
    faults += ["%s is not answered" % fid for fid in figures if fid not in seen and not faults]
    if faults:
        raise SystemExit("The reading of the drawings of %s was refused, so nothing was saved: %s."
                         % (case["id"], "; ".join(faults)))
    return {"figures": [seen[fid] for fid in figures]}


def _amount(value, unit):
    """A value with its unit: 13.1 m, 6.0 m, 1,200 sq m, 3 storeys, 1 storey."""
    if unit == "m":
        text = "%.1f" % value
    else:
        text = "{:,}".format(int(value)) if float(value).is_integer() else "%g" % value
    return "%s %s" % (text, SINGULAR.get(unit, unit) if value == 1 else unit)


def standing(case, figure):
    """The figure as the drawings show it beside the form's: same, differs, not on the form, or not shown."""
    if not figure["shown"]:
        return NOT_SHOWN
    form = case["form_figures"].get(figure["figure"])
    if form is None:
        return NOT_ON_FORM
    return SAME if abs(float(form) - figure["value"]) < 1e-9 else DIFFERS


def figure_rows(case, checked):
    """One row for each figure, in the list's order: what the drawings show, with the whole sentence the value is read
    from, then the form's figure; the sheet as the source; and the standing."""
    units = {f["id"]: f for f in case["figures_to_find"]}
    rows = []
    for fig in checked["figures"]:
        f, form = units[fig["figure"]], case["form_figures"].get(fig["figure"])
        said = "The form gives %s." % _amount(float(form), f["unit"]) if form is not None else "The form leaves it blank."
        if fig["shown"]:
            shows = '%s on %s: "%s" %s' % (_amount(fig["value"], f["unit"]), fig["sheet"], _plain(fig["sentence"]), said)
        else:
            shows = "Not shown on the drawings. %s" % said
        rows.append({"part": _cell("%s %s" % (f["id"], f["figure"])), "what_the_records_show": _cell(shows),
                     "source": fig.get("sheet") or "-", "standing": standing(case, fig)})
    return rows


def proposal(case, checked):
    """The first of the instructions' three proposals that holds."""
    standings = {standing(case, f) for f in checked["figures"]}
    if DIFFERS in standings:
        return DIFFER
    if NOT_SHOWN in standings:
        return MISSING
    return READY


def summary_lines(case, checked):
    """At most four lines; the Saved line is the last and is written once the system has said the draft was saved."""
    worked = case["added_by_the_authority"]
    units = {f["id"]: f["unit"] for f in case["figures_to_find"]}
    differ = ["%s (drawings %s, form %s)" % (f["figure"], _amount(f["value"], units[f["figure"]]),
                                            _amount(float(case["form_figures"][f["figure"]]), units[f["figure"]]))
              for f in checked["figures"] if standing(case, f) == DIFFERS]
    missing = [f["figure"] for f in checked["figures"] if standing(case, f) == NOT_SHOWN]
    found = ("Differ from the form: %s." % "; ".join(differ) if differ else "") + \
            (" Not shown on the drawings: %s." % ", ".join(missing) if missing else "")
    decides = {DIFFER: "The building control officer checks each figure that differs before Building Permit Review uses it.",
               MISSING: "The building control officer asks the applicant for the figures the drawings do not show.",
               READY: "The building control officer checks the figures before Building Permit Review uses them."}
    lines = [_sentence(worked["case_line"]), _sentence(worked["sentence"]),
             found.strip() or "Every figure is shown on the drawings and none differs from the form.",
             decides[proposal(case, checked)]]
    return [_plain(line) for line in lines]


def save_body(case, checked):
    """The arguments of save_drawing_figures: the application's id, which the tool puts in the path, then each field of
    the body by itself."""
    case = _loaded(case)
    return {"application_id": case["id"], "rows": figure_rows(case, checked), "proposal": proposal(case, checked),
            "summary": "\n".join(summary_lines(case, checked)), "drafted_by": AUTHOR}


def render_reply(case, checked, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case, checked)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The licensing system did not say that the figure draft of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("application_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved figure draft of %s, version %s, does not hold the draft that was built. No reply was "
                         "written. Read the figure drafts on the application before relying on any of them."
                         % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case, checked) + [
        "Saved: version %s of the figure draft is saved as a draft. The application and its figures are unchanged."
        % draft["version"], "", HEADING, "", "| # | Figure | What the drawings show | Sheet | Standing |",
        "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["part"], r["what_the_records_show"], r["source"], r["standing"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json answer.json                  prints the arguments of the save
    # py step.py "a message that names BPA-5301"        prints the application's id
    if len(sys.argv) == 3 and sys.argv[1].endswith(".json"):
        case = checked_read(json.load(open(sys.argv[1], encoding="utf-8")))
        answer = json.load(open(sys.argv[2], encoding="utf-8"))
        print(json.dumps(save_body(case, check_answer(case, answer)), indent=1))
    else:
        print(find_application_id(" ".join(sys.argv[1:])))

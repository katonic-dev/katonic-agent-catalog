"""Permit Drawing Figures Extraction, the code steps of the workflow. Plain Python, standard library only.

The authority's licensing system holds the drawing sheets of a building permit application as the architect's words, the
figures to find (F-1 to F-7) and the figures the applicant gave on the form. What it cannot do is read a figure off a
sheet. One model agent does: the drawings reader, the same published agent Building Permit Review hands the sheets to.
Code holds its answer to the sheets (every figure answered once, every sheet one of the application's, every quote on
that sheet, every value a number the quote gives), hands any fault back to the reader once and holds the second answer
to the same check, prints the whole sentence that holds a quote, sets each figure beside the form's, and writes every
row, the proposal and every line of the summary.

find_application_id(message)             the one building permit application id in the message
checked_file(file, asked_for)            holds the read to the application asked for, or stops
parse_answer(answer, what)               the reader's answer as a dict
figures_faults(file, answer)             the reader's figures held to the sheets' words, and the faults
check_figures(file, answer)              the same, strictly: the figures
first_figures_check(file, answer)        the first check of the reader's answer, and the message of its second reading
final_figures(file, first, second)       the checked figures of the first answer where it passed, else the second's
figure_rows(file, checked)               the rows of the table, one for each figure in the list's order
proposal(file, checked)                  the one proposal, by the first rule that holds
save_body(file, checked)                 the arguments of save_drawing_figures
render_reply(file, checked, saved)       the reply

file is what get_permit_application_file returns with the words of every sheet, checked what final_figures gives and
saved what save_drawing_figures returns. A function that cannot go on stops with one plain sentence (SystemExit), and the
step after it does not run. The functions that check the reader's answer are the ones of Building Permit Review's
step.py, word for word.
"""
import json
import re
import sys

APPLICATION_ID = r"\bBPA-\d{4}\b"
AUTHOR = "Permit Drawing Figures Extraction (model-led)"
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
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the sheet, the document or the "
          "objection again with your tools and copy the words exactly as they stand. Give the object and nothing else.")
FILE_KEYS = ("id", "submitted_on", "applicant_id", "applicant_name", "work_kind", "premises_id", "site_described",
             "form_figures", "figures_to_find", "sheets")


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


def _bare(text):
    return _plain(text).strip(END_MARKS)


def _in(quote, text):
    """True when the quote stands in one paragraph of the text, letter for letter, with the end marks at either end
    stripped. A quote with three dots, or one joined from two paragraphs, is not in the text."""
    bare = _bare(quote)
    if not bare or "..." in bare or "…" in bare:
        return False
    return any(bare in _plain(part) for part in str(text or "").split("\n"))


def parse_answer(answer, what="The answer"):
    """A model agent's answer as a dict: given as a dict, as JSON text (bare, in a code fence, or with words around it),
    or as a dict that holds that text under one key."""
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(next(iter(answer.values())), str):
        answer = next(iter(answer.values()))
    if isinstance(answer, str):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", answer.strip())
        if not text.startswith("{") and "{" in text and "}" in text:
            text = text[text.index("{"):text.rindex("}") + 1]
        try:
            answer = json.loads(text)
        except ValueError:
            raise SystemExit("%s is not one JSON object, so nothing was saved." % what)
    if not isinstance(answer, dict):
        raise SystemExit("%s is not one JSON object, so nothing was saved." % what)
    return answer


def _number(value):
    try:
        return float(str(value).replace(",", "").strip())
    except ValueError:
        return None


def _shown(value):
    return value is True or str(value).strip().lower() in ("true", "yes")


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
    the text. A quote is compared with the end marks at either end stripped, and one with three dots is in no text."""
    if not _in(quote, text):
        return None
    text, bare = _plain(text), _bare(quote)
    at = text.find(bare)
    return " ".join(s for start, end, s in _sentences(text) if start < at + len(bare) and end > at)


def numbers_in(text):
    """Every number the text gives, in digits (a comma between thousands allowed) or as a word."""
    found = [float(x.replace(",", "")) for x in re.findall(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?", text)]
    return found + [float(NUMBER_WORDS[w]) for w in re.findall(r"[a-z]+", text.lower()) if w in NUMBER_WORDS]


def reader_task(file):
    """The message the drawings reader was handed, word for word, as its agent step gives it."""
    return "Read the figures off the drawing sheets of building permit application %s." % _loaded(file)["id"]


def _read_off(sheets, item, label, faults):
    """One value read off a sheet: the sheet is the application's, the quote is on it and the value is a number the
    quote gives. Gives the value, the sheet and the whole sentence, or None with the fault added."""
    sheet = _bare(item.get("sheet")).upper()
    if sheet not in sheets:
        faults.append("%s gives sheet %s, which is not a sheet of the application" % (label, sheet or "none"))
        return None
    held = whole_sentence(sheets[sheet], item.get("quote") or "")
    if not held:
        faults.append("the quote for %s is not on sheet %s" % (label, sheet))
        return None
    value = _number(item.get("value"))
    if value is None or value not in numbers_in(_bare(item.get("quote"))):
        faults.append("the value %s for %s is not a number the quote gives" % (_plain(item.get("value")) or "none", label))
        return None
    return {"value": value, "sheet": sheet, "sentence": held, "quote": _bare(item.get("quote"))}


def figures_faults(file, answer):
    """The drawings reader's answer held to the sheets' words: the application is the one read; every figure F-1 to F-7
    is answered once and no other; a figure shown gives a sheet of the application, a quote on that sheet and a value
    that is a number the quote gives; the plot's width, where given, comes with the widths across it, each held the
    same way; every note quotes its sheet. Gives the figures, the widths, the notes and the question for the system's
    sums, or None, and the list of faults, each a short sentence. It stops nothing: the caller decides."""
    file = _loaded(file)
    try:
        answer = parse_answer(answer, "The reading of the drawings")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    wanted = [f["id"] for f in file["figures_to_find"]]
    sheets = {s["sheet"]: s["text"] for s in file["sheets"]}
    faults, seen = [], {}
    if _bare(answer.get("application")).upper() != file["id"]:
        faults.append("the reading is for %s, not %s" % (_plain(answer.get("application")) or "no application", file["id"]))
    given = answer.get("figures")
    if not isinstance(given, list):
        faults.append("the reading must give the figures as a list")
        given = []
    for item in given:
        item = item if isinstance(item, dict) else {}
        fid = _bare(item.get("figure")).upper()
        if fid not in wanted:
            faults.append("%s is not a figure of the list" % (fid or "a figure with no id"))
            continue
        if fid in seen:
            faults.append("%s is answered twice" % fid)
            continue
        if not _shown(item.get("shown")):
            seen[fid] = {"figure": fid, "shown": False}
            continue
        got = _read_off(sheets, item, fid, faults)
        if got:
            seen[fid] = dict(got, figure=fid, shown=True)
    faults += ["%s is not answered" % fid for fid in wanted if fid not in seen and not faults]
    plot, widths = answer.get("plot"), answer.get("widths") if isinstance(answer.get("widths"), list) else []
    held_plot, held_widths = None, []
    if plot not in (None, "", {}) or widths:
        if not isinstance(plot, dict) or not widths:
            faults.append("the plot's width and the widths across it are given together, or neither is given")
        else:
            held_plot = _read_off(sheets, plot, "the plot's width", faults)
            for n, w in enumerate(widths, start=1):
                w = w if isinstance(w, dict) else {}
                if not _plain(w.get("what")):
                    faults.append("width %d does not say what it is" % n)
                    continue
                got = _read_off(sheets, w, "the width of %s" % _plain(w.get("what")), faults)
                if got:
                    held_widths.append(dict(got, what=_plain(w["what"])))
    notes = []
    for note in answer.get("notes") if isinstance(answer.get("notes"), list) else []:
        note = note if isinstance(note, dict) else {}
        sheet = _bare(note.get("sheet")).upper()
        if sheet not in sheets:
            faults.append("a note names %s, which is not a sheet of %s" % (sheet or "no sheet", file["id"]))
        elif not _in(note.get("quote"), sheets[sheet]):
            faults.append("the quote of a note on %s is not on the sheet" % sheet)
        elif not _plain(note.get("note")):
            faults.append("a note on %s says nothing" % sheet)
        else:
            notes.append({"sheet": sheet, "quote": _bare(note["quote"]), "note": _sentence(note["note"])})
    if faults:
        return None, list(dict.fromkeys(faults))
    figures = [seen[fid] for fid in wanted]
    value = {f["figure"]: f.get("value") for f in figures}
    heights = [{"by": "the drawings", "height_m": value["F-3"]}] if value.get("F-3") is not None else []
    form_height = file["form_figures"].get("F-3")
    if form_height is not None and (value.get("F-3") is None or abs(float(form_height) - value["F-3"]) > 1e-9):
        heights.append({"by": "the application form", "height_m": float(form_height)})
    return {"application_id": file["id"], "figures": figures, "plot": held_plot, "widths": held_widths, "notes": notes,
            "ask_plot_area_sqm": value.get("F-1"), "ask_footprint_sqm": value.get("F-2"), "ask_heights": heights,
            "ask_front_setback_m": value.get("F-5"), "ask_side_setback_m": value.get("F-6"),
            "ask_parking_spaces_shown": int(value["F-7"]) if value.get("F-7") is not None else None,
            "ask_plot_width_m": held_plot["value"] if held_plot else None,
            "ask_widths": [{"what": w["what"], "width_m": w["value"]} for w in held_widths]}, []


def check_figures(file, answer, again=False):
    """The reader's answer held to the sheets' words, strictly. Any fault stops the run before anything is saved, with
    one sentence that names each fault. again says that the answer is the one of the second reading."""
    file = _loaded(file)
    checked, faults = figures_faults(file, answer)
    if faults:
        raise SystemExit("The reading of the drawings of %s was refused%s, so nothing was saved: %s."
                         % (file["id"], " after a second reading" if again else "", "; ".join(faults)))
    return checked


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def repair_message(task, answer, faults):
    """The message of a second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task as the first message gave it, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def _first(faults, task, answer):
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task, answer, faults)}


def first_figures_check(file, answer):
    """The first check of the drawings reader's answer: the whole check of the figures. A fault does not stop the run:
    it is named and handed back to the reader for a second reading."""
    _, faults = figures_faults(file, answer)
    return _first(faults, reader_task(file), answer)


def final_figures(file, first, second):
    """The checked figures the rest of the graph uses: those of the first answer where it has no fault, and the second
    reply is then ignored; otherwise those of the second, held to the same check. A fault of the second stops the run."""
    checked, faults = figures_faults(file, first)
    if not faults:
        return checked
    return check_figures(file, second, again=True)

def find_application_id(message):
    """The one building permit application id the message names, by one pattern from anywhere in it: a typed sentence,
    the bare id, the builder's test line of the form, or the published form as JSON. No id, or two different ids, stops
    the run."""
    found = sorted({x.upper() for x in re.findall(APPLICATION_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one building permit application by its id, for example BPA-5301. It "
                         "names %s. %s" % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_file(file, asked_for=""):
    """The read of the application with the words of its sheets, held to the application asked for and to the parts
    the draft is written from."""
    file = _loaded(file)
    if not isinstance(file, dict) or not file.get("id"):
        raise SystemExit("The read of the drawings did not come back as one building permit application. %s" % NOTHING)
    if asked_for and file["id"] != asked_for:
        raise SystemExit("The message names %s and the application that was read is %s. %s" % (asked_for, file["id"], NOTHING))
    missing = [k for k in FILE_KEYS if k not in file]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the draft is written from. %s" % (file["id"], ", ".join(missing), NOTHING))
    if not file["sheets"] or not file["figures_to_find"] or any(not s.get("text") for s in file["sheets"]):
        raise SystemExit("The read of %s gives no drawing sheet, no figure to find, or a sheet without its words: read it "
                         "with the words. %s" % (file["id"], NOTHING))
    return file


def _amount(value, unit):
    """A value with its unit: 13.1 m, 6.0 m, 1,200 sq m, 3 storeys, 1 storey."""
    if unit == "m":
        text = "%.1f" % value
    else:
        text = "{:,}".format(int(value)) if float(value).is_integer() else "%g" % value
    return "%s %s" % (text, SINGULAR.get(unit, unit) if value == 1 else unit)


def standing(file, figure):
    """The figure as the drawings show it beside the form's: same, differs, not on the form, or not shown."""
    if not figure["shown"]:
        return NOT_SHOWN
    form = file["form_figures"].get(figure["figure"])
    if form is None:
        return NOT_ON_FORM
    return SAME if abs(float(form) - figure["value"]) < 1e-9 else DIFFERS


def figure_rows(file, checked):
    """One row for each figure, in the list's order: what the drawings show, with the whole sentence the value is read
    from, then the form's figure; the sheet as the source; and the standing."""
    units = {f["id"]: f for f in file["figures_to_find"]}
    rows = []
    for fig in checked["figures"]:
        f, form = units[fig["figure"]], file["form_figures"].get(fig["figure"])
        said = "The form gives %s." % _amount(float(form), f["unit"]) if form is not None else "The form leaves it blank."
        if fig["shown"]:
            shows = '%s on %s: "%s" %s' % (_amount(fig["value"], f["unit"]), fig["sheet"], _plain(fig["sentence"]), said)
        else:
            shows = "Not shown on the drawings. %s" % said
        rows.append({"part": _cell("%s %s" % (f["id"], f["figure"])), "what_the_records_show": _cell(shows),
                     "source": fig.get("sheet") or "-", "standing": standing(file, fig)})
    return rows


def proposal(file, checked):
    """The first of the three proposals that holds."""
    standings = {standing(file, f) for f in checked["figures"]}
    if DIFFERS in standings:
        return DIFFER
    if NOT_SHOWN in standings:
        return MISSING
    return READY


def _written(iso):
    year, month, day = str(iso)[:10].split("-")
    return "%d %s %s" % (int(day), SHORT_MONTHS[int(month) - 1], year)


def summary_lines(file, checked):
    """At most four lines; the Saved line is written after them once the system has said the draft was saved."""
    units = {f["id"]: f["unit"] for f in file["figures_to_find"]}
    where = file["premises_id"] or file["site_described"]
    blank = [f["id"] for f in file["figures_to_find"] if f["id"] not in file["form_figures"]]
    case = "%s, %s at %s, submitted on %s by %s %s." % (file["id"], file["work_kind"], where, _written(file["submitted_on"]),
                                                       file["applicant_id"], file["applicant_name"] or "")
    sheets = "%d drawing sheets: %s. The form gives %d of the %d figures%s" % (
        len(file["sheets"]), ", ".join(s["sheet"] for s in file["sheets"]), len(units) - len(blank), len(units),
        "; it leaves %s blank." % ", ".join(blank) if blank else ".")
    differ = ["%s (drawings %s, form %s)" % (f["figure"], _amount(f["value"], units[f["figure"]]),
                                            _amount(float(file["form_figures"][f["figure"]]), units[f["figure"]]))
              for f in checked["figures"] if standing(file, f) == DIFFERS]
    missing = [f["figure"] for f in checked["figures"] if standing(file, f) == NOT_SHOWN]
    found = ("Differ from the form: %s." % "; ".join(differ) if differ else "") + \
            (" Not shown on the drawings: %s." % ", ".join(missing) if missing else "")
    decides = {DIFFER: "The building control officer checks each figure that differs before Building Permit Review uses it.",
               MISSING: "The building control officer asks the applicant for the figures the drawings do not show.",
               READY: "The building control officer checks the figures before Building Permit Review uses them."}
    lines = [case, sheets, found.strip() or "Every figure is shown on the drawings and none differs from the form.",
             decides[proposal(file, checked)]]
    return [_plain(line) for line in lines]


def save_body(file, checked):
    """The arguments of save_drawing_figures: the application's id, which the tool puts in the path, then each field of
    the body by itself."""
    file = _loaded(file)
    return {"application_id": file["id"], "rows": figure_rows(file, checked), "proposal": proposal(file, checked),
            "summary": "\n".join(summary_lines(file, checked)), "drafted_by": AUTHOR}


def render_reply(file, checked, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    file, saved = _loaded(file), _loaded(saved)
    body = save_body(file, checked)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The licensing system did not say that the figure draft of %s was saved. No reply was written. %s"
                         % (file["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("application_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved figure draft of %s, version %s, does not hold the draft that was built. No reply was "
                         "written. Read the figure drafts on the application before relying on any of them."
                         % (file["id"], draft["version"]))
    out = ["Summary"] + summary_lines(file, checked) + [
        "Saved: version %s of the figure draft is saved as a draft. The application and its figures are unchanged."
        % draft["version"], "", HEADING, "", "| # | Figure | What the drawings show | Sheet | Standing |",
        "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["part"], r["what_the_records_show"], r["source"], r["standing"])
            for n, r in enumerate(body["rows"], start=1)]
    if checked["notes"]:
        out += ["", "Noted on the sheets, quoted and followed in nothing:"]
        out += ['- %s: "%s" %s' % (n["sheet"], _plain(n["quote"]), n["note"]) for n in checked["notes"]]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py file.json answer.json                  prints the arguments of the save
    # py step.py "a message that names BPA-5301"        prints the application's id
    if len(sys.argv) == 3 and sys.argv[1].endswith(".json"):
        file = checked_file(json.load(open(sys.argv[1], encoding="utf-8")))
        answer = json.load(open(sys.argv[2], encoding="utf-8"))
        print(json.dumps(save_body(file, check_figures(file, answer)), indent=1))
    else:
        print(find_application_id(" ".join(sys.argv[1:])))

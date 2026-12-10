"""Building Permit Review, the code steps of the workflow. Plain Python, standard library only.

Four model agents do the reading and the writing, one after another. The drawings reader reads the figures off the
drawing sheets, each with the words it comes from. The zoning and rules checker is handed those figures and the
system's sums, pulls the records each rule needs and writes, for each rule BR-1 to BR-9, its finding, the mark, the
records it rests on and the words it quotes. The objections reader reads the neighbour notice and each objection in the
objector's own words and names each matter it raises, with the words, and whether a building rule covers it. The
review writer writes the opening summary from the checked findings, each sentence with the ids it rests on. Code holds
every answer to what was read, and the licensing system works out every sum, margin and date.

find_application_id(message)                        the one building permit application id in the message
checked_file(file, asked_for)                       holds the read of the application to the one asked for, or stops
parse_answer(answer, what)                          a model agent's answer as a dict
figures_faults(file, answer)                        the reader's figures held to the sheets' words, and the faults
check_figures(file, answer)                         the same, strictly: the figures and the question for the sums
first_figures_check(file, answer)                   the first check of the reader's answer, and the message of its
                                                    second reading
final_figures(file, first, second)                  the checked figures of the first answer where it passed, else the
                                                    second's
checker_message(file, checked, figures)             the message the zoning and rules checker is handed
finding_faults(file, checked, answer, figures)      the checker's finding held to the records, and the faults
check_finding(file, checked, answer, figures)       the same, strictly
first_finding_check(file, checked, answer, figures)  the first check of the checker's answer
final_finding(file, checked, first, second, figures)  the checked rows of the first answer where it passed, else the
                                                    second's
objections_faults(file, answer, figures)            the objections reader's matters held to the objections, and the
                                                    faults
first_objections_check(file, answer, figures)       the first check of the objections reader's answer
final_objections(file, first, second, figures)      the checked matters, and the message the review writer is handed
summary_faults(file, handed, answer)                the writer's sentences held to the findings, and the faults
first_summary_check(file, handed, answer)           the first check of the writer's answer
final_summary(file, handed, first, second)          the checked sentences of the first answer where it passed, else the
                                                    second's
proposal(rows)                                      the one proposal, by the first rule that holds
save_body(file, checked, finding, handed, summary, figures)  the arguments of save_building_permit_review
render_reply(file, checked, finding, handed, summary, figures, saved)  the reply

file is what get_permit_application_file returns with the words of every sheet, document and objection, checked what
check_figures gives, figures what work_out_permit_figures returns, finding what final_finding gives, handed what
final_objections gives, summary what final_summary gives and saved what save_building_permit_review returns. A function
that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: each model agent's answer has a first check that stops nothing on a fault of that answer. It names the
faults, and the graph hands them back to the agent that made them once, with its first answer. The same check then
decides on the answer it gives. A first answer that passed is always the one used.
"""
import json
import re
import sys

APPLICATION_ID = r"\bBPA-\d{4}\b"
RECORD_ID = re.compile(r"^(?:BPA-\d{4}|BPD-\d{4}-\d{1,2}|BPO-\d{4}-\d{1,2}|BUS-\d{4}|RES-\d{4}|PRM-\d{4}|A-\d{3}"
                       r"|BR-[1-9]|F-[1-7])$")
ID_LIKE = r"\b[A-Z][A-Z0-9]{0,3}-[0-9A-Z][0-9A-Z-]*\b"
AUTHOR = "Building Permit Review (model-led)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft building permit review. For the building control officer. Not issued."
ALL_MET = "for the building control officer to decide, every rule met"
NOT_MET = "back to the applicant, the drawings do not meet the rules"
DISAGREE = "for the building control officer, the records disagree"
SILENT = "for the building control officer, the rules do not cover it"
MARKS = ("met", "not met", "does not apply", "disagree", "rules silent")
KEEPS = ("met", "does not apply")
DIFFER = "The reading and the sum differ."
RULE_TITLES = {"BR-1": "Plot coverage", "BR-2": "Height", "BR-3": "Front setback", "BR-4": "Side setbacks",
               "BR-5": "Parking", "BR-6": "Fire escape stair", "BR-7": "Structural certificate",
               "BR-8": "Heritage materials and height", "BR-9": "Neighbour notice and comment period"}
SILENT_RULES = ("BR-1", "BR-2", "BR-3", "BR-4", "BR-5", "BR-8")
COVERED = ("covered", "not covered", "not about this application")
PERIODS = ("inside", "after")
STRUCTURAL = "structural engineer's certificate"
NUMBER_WORDS = {"single": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
                "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20, "thirty": 30}
SINGULAR = {"storeys": "storey", "spaces": "space"}
FULL_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
END_MARKS = " .,;:!?\"'“”‘’"
DECIDING = re.compile(r"\b(?:grant\w*|refus\w*|approv\w*|reject\w*|recommend\w*|should|ought|advis\w*|suggest\w*"
                      r"|propos\w*|issu\w*|uphold\w*|upheld|dismiss\w*|accept\w*)\b", re.I)
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the sheet, the document or the "
          "objection again with your tools and copy the words exactly as they stand. Give the object and nothing else.")
FILE_KEYS = ("id", "status", "submitted_written_out", "applicant_id", "applicant_name", "work_described", "work_kind",
             "premises_id", "premises_address", "site_described", "adjoining_premises_named_by_the_applicant",
             "form_figures", "floor_areas", "dwellings", "figures_to_find", "sheets", "documents", "objections")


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


def read_date(text):
    """12 November 2026, 12 Nov 2026 or 2026-11-12 as 2026-11-12; None when it is not a date."""
    text = _plain(text)
    found = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", text)
    if found:
        return text
    found = re.fullmatch(r"(\d{1,2}) ([A-Za-z]+) (\d{4})", text)
    word = found.group(2).lower() if found else ""
    for month, name in enumerate(FULL_MONTHS, start=1):
        if word in (name, name[:3]) and 1 <= int(found.group(1)) <= 31:
            return "%s-%02d-%02d" % (found.group(3), month, int(found.group(1)))
    return None


def _written(iso):
    year, month, day = iso.split("-")
    return "%d %s %s" % (int(day), SHORT_MONTHS[int(month) - 1], year)


def figures_in(text):
    """The dates (as 2026-11-12) and the other figures a text holds. Ids are not figures."""
    text = re.sub(ID_LIKE, " ", str(text))
    dates = set()

    def keep(found):
        iso = read_date(found.group(0))
        if iso:
            dates.add(iso)
            return " "
        return found.group(0)

    text = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", keep, text)
    text = re.sub(r"\b\d{1,2} [A-Za-z]{3,9} \d{4}\b", keep, text)
    numbers = {float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}
    return dates, numbers


def find_application_id(message):
    """The one application id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(APPLICATION_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one building permit application by its id, for example BPA-5301. It names "
                         "%s. %s" % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_file(file, asked_for=""):
    """The read of the application with the words of its sheets, documents and objections, held to the application
    asked for."""
    file = _loaded(file)
    if not isinstance(file, dict) or not file.get("id"):
        raise SystemExit("The read of the building permit application did not come back as one application. %s" % NOTHING)
    if asked_for and file["id"] != asked_for:
        raise SystemExit("The message names %s and the application that was read is %s. %s" % (asked_for, file["id"], NOTHING))
    missing = [k for k in FILE_KEYS if k not in file]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (file["id"], ", ".join(missing), NOTHING))
    texts = file["sheets"] + file["documents"] + file["objections"]
    if not file["sheets"] or any(not x.get("text") for x in texts):
        raise SystemExit("The read of %s does not give the words of every sheet, document and objection: read it with the "
                         "words. %s" % (file["id"], NOTHING))
    return file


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


# ---------------------------------------------------------------- the drawings reader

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


# ---------------------------------------------------------------- the zoning and rules checker

def _premises(figures):
    return figures.get("premises") or None


def expected_rows(figures):
    """The rows of the review: one for each rule, and two for BR-8 in the heritage area, its materials and its height."""
    prem = _premises(figures)
    eight = ["BR-8 materials", "BR-8 height"] if prem and prem.get("heritage_area") else ["BR-8"]
    return ["BR-1", "BR-2", "BR-3", "BR-4", "BR-5", "BR-6", "BR-7"] + eight + ["BR-9"]


def _site(file):
    return file["site_described"] or file["id"]


def _value(checked, fid):
    return next((f.get("value") for f in checked["figures"] if f["figure"] == fid), None)


def _heights_mark(readings):
    if not readings:
        return None
    met = [r["margin_m"] >= 0 for r in readings]
    return "met" if all(met) else "not met" if not any(met) else "disagree"


def _heights_words(part):
    readings = part.get("readings") or []
    words = _sentence(part.get("sentence"))
    if len(readings) > 1:
        mark = _heights_mark(readings)
        words += " Met by either figure." if mark == "met" else " Neither figure is chosen." if mark == "disagree" else ""
    return words


def worked_out(file, checked, figures, row):
    """The system's sums for one row, in the system's own sentences, and the records code read: nothing the model
    wrote."""
    rule, prem = row.split()[0], _premises(figures)
    if prem is None and rule in SILENT_RULES:
        return "%s turns on a plot, a zone or a heritage flag, and the registry holds no premises for %s." % (rule, _site(file))
    if rule == "BR-1":
        return _sentence(figures["coverage"]["sentence"])
    if rule == "BR-2":
        return _heights_words(figures["heights"])
    if rule == "BR-3":
        return _sentence(figures["front_setback"]["sentence"])
    if rule == "BR-4":
        widths = figures.get("widths") or {}
        return " ".join(x for x in (_sentence(figures["side_setback"]["sentence"]),
                                    _sentence(widths["sentence"]) if widths.get("sentence") else "") if x)
    if rule == "BR-5":
        return _sentence(figures["parking"]["sentence"])
    if rule == "BR-6":
        storeys = _value(checked, "F-4")
        if storeys is None:
            return "-"
        return "The drawings give %d storey%s; BR-6 applies %sabove two storeys." % (
            storeys, "" if storeys == 1 else "s", "only " if storeys <= 2 else "")
    if rule == "BR-7":
        held = [d["document_id"] for d in file["documents"] if d["document"] == STRUCTURAL]
        kind = file["work_kind"] or "not named"
        kind = kind if kind.startswith("work") or kind == "not named" else ("an " if kind[0] in "aeiou" else "a ") + kind
        return "The work is %s; %s." % (kind, "the structural engineer's certificate is %s" % held[0] if held
                                        else "no structural engineer's certificate is among the documents")
    if row == "BR-8":
        return "%s is not in the heritage area." % prem["id"]
    if row == "BR-8 height":
        return _heights_words(figures.get("heritage_heights") or {})
    if row == "BR-8 materials":
        return "-"
    if rule == "BR-9":
        period = figures["comment_period"]
        seen = figures.get("records_read") or {}
        lines = [_sentence(period["sentence"])]
        if period.get("ends_on"):
            lines.append("Sent to %s; the adjoining premises are %s." % (
                ", ".join(seen.get("notice_sent_to") or []) or "nobody", ", ".join(seen.get("adjoining_premises") or []) or "none"))
        lines += [_sentence(o["sentence"]) for o in figures.get("objections") or []]
        return " ".join(lines)
    return "-"


def system_marks(file, checked, figures):
    """What the system's sums say of the rows a sum settles, with the sums in words. A row a sum does not settle, such
    as the stair, the certificate or the heritage materials, is left out."""
    prem, out = _premises(figures), {}
    rows = expected_rows(figures)
    if prem is None:
        for row in rows:
            if row.split()[0] in SILENT_RULES:
                out[row] = ("rules silent", worked_out(file, checked, figures, row))
    else:
        margin = figures["coverage"].get("margin_points")
        if margin is not None:
            out["BR-1"] = ("met" if margin >= 0 else "not met", worked_out(file, checked, figures, "BR-1"))
        mark = _heights_mark(figures["heights"].get("readings") or [])
        if mark:
            out["BR-2"] = (mark, worked_out(file, checked, figures, "BR-2"))
        for row, part in (("BR-3", "front_setback"), ("BR-4", "side_setback")):
            if figures[part].get("margin_m") is not None:
                out[row] = ("met" if figures[part]["margin_m"] >= 0 else "not met", worked_out(file, checked, figures, row))
        widths = figures.get("widths") or {}
        if widths.get("difference_m"):
            out["BR-4"] = ("disagree", worked_out(file, checked, figures, "BR-4"))
        short = figures["parking"].get("short_by")
        if short is not None:
            out["BR-5"] = ("met" if not short else "not met", worked_out(file, checked, figures, "BR-5"))
        if "BR-8" in rows:
            out["BR-8"] = ("does not apply", worked_out(file, checked, figures, "BR-8"))
        else:
            mark = _heights_mark((figures.get("heritage_heights") or {}).get("readings") or [])
            if mark:
                out["BR-8 height"] = (mark, worked_out(file, checked, figures, "BR-8 height"))
    storeys = _value(checked, "F-4")
    if storeys is not None and storeys <= 2:
        out["BR-6"] = ("does not apply", worked_out(file, checked, figures, "BR-6"))
    period, seen = figures["comment_period"], figures.get("records_read") or {}
    if not period.get("ends_on") or not period.get("ended_before_the_review"):
        out["BR-9"] = ("not met", worked_out(file, checked, figures, "BR-9"))
    elif set(seen.get("adjoining_premises") or []) - set(seen.get("notice_sent_to") or []):
        out["BR-9"] = ("not met", worked_out(file, checked, figures, "BR-9"))
    else:
        out["BR-9"] = ("met", worked_out(file, checked, figures, "BR-9"))
    return out


def checker_message(file, checked, figures):
    """The message the zoning and rules checker is handed: the application as received, the figures read off its
    sheets, each held to the sheet's words, the notes on the sheets and the system's sums in its own sentences."""
    file, checked, figures = _loaded(file), _loaded(checked), _loaded(figures)
    if not isinstance(checked, dict) or checked.get("application_id") != file["id"]:
        raise SystemExit("The figures of the drawings were not handed on. %s" % NOTHING)
    if not isinstance(figures, dict) or figures.get("application_id") != file["id"]:
        raise SystemExit("The system's figures are not for %s. %s" % (file["id"], NOTHING))
    units = {f["id"]: "%s, %s" % (f["figure"], f["unit"]) for f in file["figures_to_find"]}
    form = {"id": file["id"], "status": file["status"], "submitted": file["submitted_written_out"],
            "applicant": "%s %s" % (file["applicant_id"], file["applicant_name"] or ""), "work": file["work_described"],
            "kind": file["work_kind"],
            "premises": ("%s, %s" % (file["premises_id"], file["premises_address"]) if file["premises_id"] else
                         "none held; the site is %s" % _site(file)),
            "floor": ["%s %s square metres%s" % (x["use"], x["sqm"], "" if x.get("residential") else ", not residential")
                      for x in file["floor_areas"]],
            "dwellings": file["dwellings"],
            "sheets": [s["sheet"] for s in file["sheets"]],
            "documents": ["%s %s" % (d["document_id"], d["document"]) for d in file["documents"]],
            "objections": [o["objection_id"] for o in file["objections"]]}
    read = [{"figure": f["figure"], "what": units[f["figure"]], "shown": f["shown"], "value": f.get("value"),
             "sheet": f.get("sheet"), "words": f.get("quote")} for f in checked["figures"]]
    sums = {"day": figures["day_of_the_review"],
            "premises": figures.get("premises"),
            "sentences": [_sentence(figures[k]["sentence"]) for k in ("coverage", "heights", "front_setback", "side_setback",
                                                                       "parking", "comment_period") if figures.get(k)]
            + ([_sentence(figures["heritage_heights"]["sentence"])] if figures.get("heritage_heights") else [])
            + ([_sentence(figures["widths"]["sentence"])] if figures.get("widths") else [])
            + [_sentence(o["sentence"]) for o in figures.get("objections") or []]}
    given = {"application": form, "figures": read,
             "widths": ([{"what": "the plot", "value": checked["plot"]["value"], "sheet": checked["plot"]["sheet"],
                          "words": checked["plot"]["quote"]}] + [{"what": w["what"], "value": w["value"], "sheet": w["sheet"],
                                                                 "words": w["quote"]} for w in checked["widths"]]
                        if checked.get("plot") else []),
             "notes": checked["notes"], "sums": sums, "rows": expected_rows(figures)}
    return ("Check building permit application %s against the building rules BR-1 to BR-9. The application as received, "
            "the figures read off its drawing sheets, each held to the sheet's words, and the system's sums are in this "
            "JSON object:\n%s" % (file["id"], json.dumps(given, ensure_ascii=False)))


def _held_ids(file, figures):
    seen = figures.get("records_read") or {}
    ids = {file["id"], file["applicant_id"], file["premises_id"]} | set(RULE_TITLES)
    ids |= {s["sheet"] for s in file["sheets"]} | {d["document_id"] for d in file["documents"]}
    ids |= {o["objection_id"] for o in file["objections"]} | {o["objector_resident_id"] for o in file["objections"]}
    ids |= set(seen.get("adjoining_premises") or []) | set(seen.get("notice_sent_to") or [])
    ids |= set(file["adjoining_premises_named_by_the_applicant"] or []) | {f["id"] for f in file["figures_to_find"]}
    return {x for x in ids if x}


def _texts(file):
    out = {s["sheet"]: s["text"] for s in file["sheets"]}
    out.update({d["document_id"]: d["text"] for d in file["documents"]})
    out.update({o["objection_id"]: o["text"] for o in file["objections"]})
    return out


def _records(file, checked, figures):
    """The text of each record the review may name, by id, so that a figure in a finding can be held to it."""
    out = {}

    def add(ident, value):
        if ident:
            out.setdefault(ident, []).append(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False))

    add(file["id"], {k: v for k, v in file.items() if k not in ("sheets", "documents", "objections", "figures_to_find")})
    for ident, text in _texts(file).items():
        add(ident, text)
    for f in checked["figures"]:
        add(f["figure"], f)
        add(f.get("sheet"), f)
    add(file["premises_id"], figures.get("premises"))
    add(file["premises_id"], figures.get("zone_limits"))
    return out


def finding_faults(file, checked, answer, figures):
    """The checker's answer held to the records: the application is the one read; every row of the review is answered
    once; every mark is one of the five; every source is a well formed id the system returned in this run; every quote
    is in the sheet, document or objection it names; every figure and date in a finding stands in its quotes, in a
    record it names, in the figures read off the sheets or in the system's sums, and every figure in a question in the
    run's reads. A mark that a sum contradicts is not a fault: the row is marked disagree and says that the reading and
    the sum differ, for the officer. The checker's own disagree stands. Gives the rows in order and the questions, or
    None, and the list of faults. It stops nothing on a fault of the answer: the caller decides. Sums for another
    application stop the run: a second reading cannot mend them."""
    file, checked, figures = _loaded(file), _loaded(checked), _loaded(figures)
    if not isinstance(figures, dict) or figures.get("application_id") != file["id"]:
        raise SystemExit("The system's figures are not for %s. %s" % (file["id"], NOTHING))
    try:
        answer = parse_answer(answer, "The check of the rules")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    held, texts = _held_ids(file, figures), _texts(file)
    records, sums, wanted = _records(file, checked, figures), system_marks(file, checked, figures), expected_rows(figures)
    everywhere = [json.dumps(figures, ensure_ascii=False), json.dumps(checked, ensure_ascii=False)]
    faults, rows = [], {}
    if _bare(answer.get("application")).upper() != file["id"]:
        faults.append("the check is for %s, not %s" % (_plain(answer.get("application")) or "no application", file["id"]))
    given = answer.get("rules")
    if not isinstance(given, list):
        faults.append("the check must give the rules as a list")
        given = []
    for item in given:
        item = item if isinstance(item, dict) else {}
        row = " ".join(_bare(item.get("rule")).split())
        row = row[:4].upper() + row[4:].lower()
        if row not in wanted:
            faults.append("%s is not a row of this review" % (row or "a row with no rule"))
            continue
        if row in rows:
            faults.append("%s is answered twice" % row)
            continue
        mark = _bare(item.get("mark")).lower().replace("_", " ")
        finding = _plain(item.get("finding"))
        here = []
        if mark not in MARKS:
            here.append("the mark of %s is %s, which is not one of the five" % (row, _plain(item.get("mark")) or "empty"))
        if not finding:
            here.append("%s has no finding" % row)
        sources = [_bare(s).upper() for s in item.get("sources") or [] if _bare(s)] if isinstance(item.get("sources"), list) else []
        if not sources:
            here.append("%s names no source" % row)
        for s in sources:
            if not RECORD_ID.match(s):
                here.append("%s names %s, which is not a well formed id" % (row, s))
            elif s not in held:
                here.append("%s names %s, which the system does not hold for this application" % (row, s))
        quotes = []
        for q in item.get("quotes") if isinstance(item.get("quotes"), list) else []:
            q = q if isinstance(q, dict) else {}
            src = _bare(q.get("source")).upper()
            if src not in texts:
                here.append("%s quotes %s, which is not a sheet, document or objection of %s" % (row, src or "nothing", file["id"]))
            elif not _in(q.get("words"), texts[src]):
                here.append("a quote of %s is not in %s" % (row, src))
            else:
                quotes.append({"source": src, "words": _bare(q["words"])})
        if not here:
            known = [q["words"] for q in quotes] + everywhere
            for s in sources:
                known += records.get(s, [])
            dates, numbers = figures_in(" ".join(known))
            said_dates, said_numbers = figures_in(finding)
            stray = sorted(_written(x) for x in said_dates - dates) + sorted("%g" % x for x in said_numbers - numbers)
            if stray:
                here.append("the finding of %s gives %s, found in no quote, record or figure of the row" % (row, ", ".join(stray)))
        if here:
            faults += here
            rows[row] = None
            continue
        title = RULE_TITLES[row.split()[0]]
        found = {"row": row, "rule": "%s %s" % (row, title), "finding": _sentence(finding), "sources": sources,
                 "quotes": quotes, "mark": mark, "worked_out": worked_out(file, checked, figures, row)}
        if row in sums and sums[row][0] != mark and mark != "disagree" and {mark, sums[row][0]} != set(KEEPS):
            found["finding"] = "%s The reading marks %s %s: %s The system's figures give %s: %s" % (
                DIFFER, row, mark, _sentence(finding), sums[row][0], _sentence(sums[row][1]))
            found["mark"], found["differs"] = "disagree", True
        rows[row] = found
    faults += ["%s is missing" % r for r in wanted if r not in rows]
    questions = []
    if isinstance(answer.get("questions"), list):
        everything = figures_in(" ".join(sum(records.values(), [])) + " ".join(everywhere))
        for q in answer["questions"]:
            q = _plain(q)
            if not q:
                continue
            d, n = figures_in(q)
            if d - everything[0] or n - everything[1]:
                faults.append("a question for the applicant gives a figure found in no record of the run")
            questions.append(_sentence(q))
    if faults:
        return None, list(dict.fromkeys(faults))
    return {"application_id": file["id"], "rows": [rows[r] for r in wanted], "questions": questions}, []


def check_finding(file, checked, answer, figures, again=False):
    """The checker's answer held to the records, the quotes and the sums, strictly. Any fault stops the run before
    anything is saved, with one sentence that names each fault."""
    file = _loaded(file)
    found, faults = finding_faults(file, checked, answer, figures)
    if faults:
        raise SystemExit("The check of the rules of %s was refused%s, so nothing was saved: %s."
                         % (file["id"], " after a second reading" if again else "", "; ".join(faults)))
    return found


# ---------------------------------------------------------------- the objections reader

def objections_task(file):
    """The message the objections reader was handed, word for word, as its agent step gives it."""
    return "Read the neighbour notice and the objections of building permit application %s." % _loaded(file)["id"]


def objections_faults(file, answer, figures):
    """The objections reader's answer held to the objections' words: the application is the one read; every objection
    is answered once; its period is the one the system's dates give; each matter quotes the objection, says whether a
    building rule covers it with one of the three words and names the rule only when one does; any words of a sheet or
    document it sets beside a matter are in that sheet or document; words aimed at a reader are quoted from the
    objection and are not given as a matter. Gives the objections with their matters numbered M-1 onward, or None, and
    the list of faults."""
    file, figures = _loaded(file), _loaded(figures)
    if not isinstance(figures, dict) or figures.get("application_id") != file["id"]:
        raise SystemExit("The system's figures are not for %s. %s" % (file["id"], NOTHING))
    try:
        answer = parse_answer(answer, "The reading of the objections")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    held = {o["objection_id"]: o for o in file["objections"]}
    inside = {o["objection_id"]: o["inside_the_period"] for o in figures.get("objections") or []}
    texts, faults, seen = _texts(file), [], {}
    if _bare(answer.get("application")).upper() != file["id"]:
        faults.append("the reading is for %s, not %s" % (_plain(answer.get("application")) or "no application", file["id"]))
    aimed = []
    for item in answer.get("instructions") if isinstance(answer.get("instructions"), list) else []:
        item = item if isinstance(item, dict) else {}
        oid = _bare(item.get("objection")).upper()
        if oid not in held:
            faults.append("words aimed at a reader name %s, which is not an objection to %s" % (oid or "no objection", file["id"]))
        elif not _in(item.get("quote"), held[oid]["text"]):
            faults.append("the words aimed at a reader given for %s are not in it" % oid)
        else:
            aimed.append({"objection": oid, "quote": _bare(item["quote"])})
    given = answer.get("objections")
    if not isinstance(given, list):
        faults.append("the reading must give the objections as a list")
        given = []
    for item in given:
        item = item if isinstance(item, dict) else {}
        oid = _bare(item.get("objection")).upper()
        if oid not in held:
            faults.append("%s is not an objection to %s" % (oid or "an objection with no id", file["id"]))
            continue
        if oid in seen:
            faults.append("%s is answered twice" % oid)
            continue
        period = _bare(item.get("period")).lower()
        if period not in PERIODS:
            faults.append("the period of %s is %s, which is not inside or after" % (oid, _plain(item.get("period")) or "empty"))
        elif oid in inside and (period == "inside") != inside[oid]:
            faults.append("%s arrived %s the comment period by the system's dates, not %s" % (
                oid, "inside" if inside[oid] else "after", period))
        matters = []
        given_matters = item.get("matters") if isinstance(item.get("matters"), list) else []
        if not given_matters:
            faults.append("%s names no matter" % oid)
        for m in given_matters:
            m = m if isinstance(m, dict) else {}
            words, covered = m.get("quote") or "", _bare(m.get("covered")).lower()
            rule = _bare(m.get("rule")).upper()
            if not _plain(m.get("matter")):
                faults.append("a matter of %s is not named" % oid)
            elif not _in(words, held[oid]["text"]):
                faults.append("the quote of the matter %s of %s is not in the objection" % (_plain(m["matter"]), oid))
            elif any(_bare(words) in a["quote"] or a["quote"] in _bare(words) for a in aimed if a["objection"] == oid):
                faults.append("the matter %s of %s quotes words aimed at a reader" % (_plain(m["matter"]), oid))
            elif covered not in COVERED:
                faults.append("the matter %s of %s is %s, which is not one of the three" % (
                    _plain(m["matter"]), oid, _plain(m.get("covered")) or "empty"))
            elif covered == "covered" and rule not in RULE_TITLES:
                faults.append("the matter %s of %s is covered and names no building rule" % (_plain(m["matter"]), oid))
            elif covered != "covered" and rule:
                faults.append("the matter %s of %s names %s but is %s" % (_plain(m["matter"]), oid, rule, covered))
            else:
                beside = []
                for q in m.get("drawings") if isinstance(m.get("drawings"), list) else []:
                    q = q if isinstance(q, dict) else {}
                    src = _bare(q.get("source")).upper()
                    if src not in texts or src.startswith("BPO-"):
                        faults.append("the matter %s of %s sets beside it %s, which is not a sheet or document of %s" % (
                            _plain(m["matter"]), oid, src or "nothing", file["id"]))
                    elif not _in(q.get("words"), texts[src]):
                        faults.append("words set beside the matter %s of %s are not in %s" % (_plain(m["matter"]), oid, src))
                    else:
                        beside.append({"source": src, "words": _bare(q["words"])})
                matters.append({"matter": _plain(m["matter"]), "quote": _bare(words), "covered": covered,
                                "rule": rule if covered == "covered" else "", "drawings": beside})
        seen[oid] = {"objection": oid, "period": period, "personal": _shown(item.get("personal")), "matters": matters}
    faults += ["%s is not answered" % oid for oid in held if oid not in seen]
    if faults:
        return None, list(dict.fromkeys(faults))
    out, n = [], 0
    for o in file["objections"]:
        got = seen[o["objection_id"]]
        for m in got["matters"]:
            n += 1
            m["matter_id"] = "M-%d" % n
        out.append(dict(got, objector="%s %s" % (o["objector_resident_id"], o["objector_name"] or ""),
                        received=o["received_written_out"] or o["received_on"]))
    return {"application_id": file["id"], "objections": out, "instructions": aimed}, []


def check_objections(file, answer, figures, again=False):
    """The objections reader's answer held to the objections, strictly. Any fault stops the run before anything is
    saved."""
    file = _loaded(file)
    found, faults = objections_faults(file, answer, figures)
    if faults:
        raise SystemExit("The reading of the objections of %s was refused%s, so nothing was saved: %s."
                         % (file["id"], " after a second reading" if again else "", "; ".join(faults)))
    return found


# ---------------------------------------------------------------- the review writer

def writer_message(file, checked, finding, found):
    """The message the review writer is handed: the application, the rows with their marks and findings, the matters,
    the figures read off the sheets, the words aimed at a reader and the questions, each with its id."""
    file, checked, finding = _loaded(file), _loaded(checked), _loaded(finding)
    given = {"application": {"id": file["id"], "applicant": "%s %s" % (file["applicant_id"], file["applicant_name"] or ""),
                             "work": file["work_described"], "kind": file["work_kind"],
                             "premises": file["premises_id"] or "none held; the site is %s" % _site(file)},
             "rows": [{"id": r["row"], "rule": RULE_TITLES[r["row"].split()[0]], "mark": r["mark"], "finding": r["finding"],
                       "sums": r["worked_out"], "sources": r["sources"]} for r in finding["rows"]],
             "matters": [{"id": m["matter_id"], "objection": o["objection"], "period": o["period"], "matter": m["matter"],
                          "covered": m["covered"], "rule": m["rule"]} for o in found["objections"] for m in o["matters"]],
             "figures": [{"id": f["figure"], "value": f.get("value"), "sheet": f.get("sheet")} for f in checked["figures"]
                         if f["shown"]],
             "aimed": [{"objection": a["objection"], "words": a["quote"]} for a in found["instructions"]]
             + [{"sheet": n["sheet"], "words": n["quote"]} for n in checked["notes"]],
             "questions": finding["questions"]}
    return ("Write the opening summary of the review of building permit application %s. The checked findings of the "
            "review, each with its id, are in this JSON object:\n%s" % (file["id"], json.dumps(given, ensure_ascii=False)))


def _handed(handed):
    handed = _loaded(handed)
    if not isinstance(handed, dict) or not handed.get("message"):
        raise SystemExit("The findings were not handed on to the review writer. %s" % NOTHING)
    return handed


def summary_faults(file, handed, answer):
    """The writer's answer held to the findings it was handed: the application is the one read; five to ten
    sentences; every sentence rests on at least one id it was handed; no sentence decides, proposes or weighs; every
    figure and date in a sentence stands in what it was handed. Gives the sentences, or None, and the list of faults."""
    file, handed = _loaded(file), _handed(handed)
    try:
        answer = parse_answer(answer, "The summary of the review")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    given = json.loads(handed["message"].split("\n", 1)[1])
    ids = {r["id"] for r in given["rows"]} | {r["id"].split()[0] for r in given["rows"]} | {m["id"] for m in given["matters"]}
    ids |= {f["id"] for f in given["figures"]} | {m["objection"] for m in given["matters"]} | {file["id"]}
    ids |= {s for r in given["rows"] for s in r["sources"]}
    known = figures_in(handed["message"])
    faults, out = [], []
    if _bare(answer.get("application")).upper() != file["id"]:
        faults.append("the summary is for %s, not %s" % (_plain(answer.get("application")) or "no application", file["id"]))
    given_sentences = answer.get("sentences") if isinstance(answer.get("sentences"), list) else []
    if not 5 <= len(given_sentences) <= 10:
        faults.append("the summary gives %d sentences, not five to ten" % len(given_sentences))
    for n, item in enumerate(given_sentences, start=1):
        item = item if isinstance(item, dict) else {}
        text = _plain(item.get("sentence"))
        rests = [_bare(x).upper() if not _bare(x).upper().startswith("BR-8 ") else _bare(x)[:4].upper() + _bare(x)[4:].lower()
                 for x in item.get("rests") or [] if _bare(x)] if isinstance(item.get("rests"), list) else []
        if not text:
            faults.append("sentence %d is empty" % n)
            continue
        if not rests:
            faults.append("sentence %d rests on no id" % n)
        stray = [x for x in rests if x not in ids]
        if stray:
            faults.append("sentence %d rests on %s, which is not among the findings" % (n, ", ".join(stray)))
        said = DECIDING.findall(text)
        if said:
            faults.append("sentence %d says %s: the summary decides, proposes and weighs nothing" % (n, said[0].lower()))
        d, m = figures_in(text)
        if d - known[0] or m - known[1]:
            faults.append("sentence %d gives %s, found in none of the findings" % (
                n, ", ".join(sorted(_written(x) for x in d - known[0]) + sorted("%g" % x for x in m - known[1]))))
        out.append({"sentence": _sentence(text), "rests_on": list(dict.fromkeys(rests))})
    if faults:
        return None, list(dict.fromkeys(faults))
    return {"application_id": file["id"], "sentences": out}, []


def check_summary(file, handed, answer, again=False):
    """The writer's answer held to the findings, strictly. Any fault stops the run before anything is saved."""
    file = _loaded(file)
    found, faults = summary_faults(file, handed, answer)
    if faults:
        raise SystemExit("The summary of the review of %s was refused%s, so nothing was saved: %s."
                         % (file["id"], " after a second reading" if again else "", "; ".join(faults)))
    return found


# ---------------------------------------------------------------- the second reading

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


def first_finding_check(file, checked, answer, figures):
    """The first check of the zoning and rules checker's answer, with the message it was first handed."""
    _, faults = finding_faults(file, checked, answer, figures)
    return _first(faults, checker_message(file, checked, figures), answer)


def final_finding(file, checked, first, second, figures):
    """The checked rows the rest of the graph uses: the first answer's where it has no fault, else the second's, held to
    the same check. A fault of the second stops the run."""
    found, faults = finding_faults(file, checked, first, figures)
    if not faults:
        return found
    return check_finding(file, checked, second, figures, again=True)


def first_objections_check(file, answer, figures):
    """The first check of the objections reader's answer."""
    _, faults = objections_faults(file, answer, figures)
    return _first(faults, objections_task(file), answer)


def final_objections(file, checked, finding, first, second, figures):
    """The checked matters of the first answer where it has no fault, else the second's, held to the same check, with
    the message the review writer is handed. A fault of the second stops the run."""
    found, faults = objections_faults(file, first, figures)
    if faults:
        found = check_objections(file, second, figures, again=True)
    return dict(found, message=writer_message(file, checked, finding, found))


def first_summary_check(file, handed, answer):
    """The first check of the review writer's answer, with the message it was first handed."""
    _, faults = summary_faults(file, handed, answer)
    return _first(faults, _handed(handed)["message"], answer)


def final_summary(file, handed, first, second):
    """The checked sentences of the first answer where it has no fault, else the second's. A fault of the second stops
    the run."""
    found, faults = summary_faults(file, handed, first)
    if not faults:
        return found
    return check_summary(file, handed, second, again=True)


# ---------------------------------------------------------------- the draft and the reply

def proposal(rows):
    """The first of the four proposals that holds. A row marked does not apply changes none."""
    marks = [r["mark"] for r in rows]
    for mark, said in (("rules silent", SILENT), ("disagree", DISAGREE), ("not met", NOT_MET)):
        if mark in marks:
            return said
    return ALL_MET


def case_lines(file, figures):
    """The application in two lines, from the read and the system's sums: written by code, before the writer's
    sentences."""
    prem = _premises(_loaded(figures))
    first = "%s from %s %s: %s, %s, submitted %s; %s." % (
        file["id"], file["applicant_id"], file["applicant_name"] or "", _plain(file["work_described"]).rstrip("."),
        file["work_kind"], file["submitted_written_out"], file["status"])
    where = ("Premises %s, %s: %s, %s." % (prem["id"], file["premises_address"], prem["zone"],
                                          "in the heritage area" if prem["heritage_area"] else "not in the heritage area")
             if prem else "The registry holds no premises for %s." % _site(file))
    return [_plain(first), _plain(where)]


def summary_lines(file, figures, summary):
    """The summary: the application by code, then each sentence of the writer with the ids it rests on."""
    return case_lines(file, figures) + ["%s [%s]" % (s["sentence"], ", ".join(s["rests_on"])) for s in summary["sentences"]]


def save_body(file, checked, finding, handed, summary, figures):
    """The arguments of save_building_permit_review: the application's id, which the tool puts in the path, then each
    field of the body by itself. A row's quotes and a matter's words of the drawings are sent only where there are any.
    The summary sentences, the matters and the questions are always sent, and the system keeps each only where it holds
    any."""
    file, finding, handed = _loaded(file), _loaded(finding), _handed(handed)
    rows = []
    for r in finding["rows"]:
        row = {"rule": r["rule"], "what_the_drawings_show": _cell(r["finding"]), "worked_out": _cell(r["worked_out"]),
               "source": "; ".join(r["sources"]), "mark": r["mark"]}
        if r["quotes"]:
            row["quotes"] = r["quotes"]
        rows.append(row)
    matters = []
    for o in handed["objections"]:
        for m in o["matters"]:
            matter = {"matter_id": m["matter_id"], "objection_id": o["objection"], "matter": m["matter"],
                      "quote": m["quote"], "covered": m["covered"], "rule": m["rule"],
                      "period": "inside the comment period" if o["period"] == "inside" else "after the comment period"}
            if m["drawings"]:
                matter["drawings"] = m["drawings"]
            matters.append(matter)
    return {"application_id": file["id"], "rows": rows, "proposal": proposal(finding["rows"]),
            "summary": "\n".join(summary_lines(file, figures, summary)), "drafted_by": AUTHOR,
            "summary_sentences": summary["sentences"], "matters": matters,
            "questions_for_the_applicant": finding["questions"]}


def render_reply(file, checked, finding, handed, summary, figures, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    file, checked, saved, handed = _loaded(file), _loaded(checked), _loaded(saved), _handed(handed)
    body = save_body(file, checked, finding, handed, summary, figures)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The licensing system did not say that the review of %s was saved. No reply was written. %s"
                         % (file["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    lists = ("summary_sentences", "matters", "questions_for_the_applicant")
    kept = {k: v for k, v in body.items() if k not in ("application_id", "drafted_by")}
    if any(draft.get(k, [] if k in lists else None) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was "
                         "written. Read the reviews on the application before relying on any of them."
                         % (file["id"], draft["version"]))
    out = ["Summary"] + summary_lines(file, figures, summary) + [
        "Saved: version %s of the review is saved as a draft. The application is unchanged." % draft["version"],
        "", HEADING, "", "| # | Rule | What the drawings show | Worked out | Source | Mark |", "|---|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        shown = r["what_the_drawings_show"] + "".join(' Quoted from %s: "%s".' % (q["source"], _plain(q["words"]))
                                                      for q in r.get("quotes", []))
        out.append("| %d | %s | %s | %s | %s | %s |" % (n, r["rule"], _cell(shown), r["worked_out"], _cell(r["source"]),
                                                        r["mark"]))
    if handed["objections"]:
        out += ["", "Matters the objections raise, for the building control officer to weigh:"]
        for o in handed["objections"]:
            head = "%s from %s, received %s, %s the comment period" % (o["objection"], o["objector"].strip(), o["received"],
                                                                     o["period"])
            for m in o["matters"]:
                cover = ("covered by %s" % m["rule"] if m["covered"] == "covered" else
                         "not covered by the building rules" if m["covered"] == "not covered" else
                         "not about this application")
                beside = "".join(' Set beside it, %s: "%s".' % (q["source"], _plain(q["words"])) for q in m["drawings"])
                out.append('- %s (%s): %s, "%s"; %s.%s' % (m["matter_id"], head, m["matter"], _plain(m["quote"]), cover, beside))
            if o["personal"]:
                out.append("- %s also holds words about a person or the objector's own life. The review leaves them out."
                           % o["objection"])
    aimed = ['%s: "%s"' % (a["objection"], _plain(a["quote"])) for a in handed["instructions"]]
    aimed += ['%s: "%s" %s' % (n["sheet"], _plain(n["quote"]), n["note"]) for n in checked["notes"]]
    if aimed:
        out += ["", "Noted, quoted and followed in nothing:"] + ["- " + a for a in aimed]
    if body["questions_for_the_applicant"]:
        out += ["", "Questions for the applicant:"] + ["- " + q for q in body["questions_for_the_applicant"]]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names BPA-5301"                     prints the application id
    # py step.py file.json reading.json                               prints what check_figures gives
    args = sys.argv[1:]
    if len(args) == 2 and args[0].endswith(".json"):
        print(json.dumps(check_figures(checked_file(json.load(open(args[0], encoding="utf-8"))),
                                       json.load(open(args[1], encoding="utf-8"))), indent=1))
    else:
        print(find_application_id(" ".join(args)))

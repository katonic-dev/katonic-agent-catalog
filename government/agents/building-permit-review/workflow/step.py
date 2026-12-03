"""Building Permit Review, the code steps of the workflow. Plain Python, standard library only.

The authority's licensing system already does the whole of this job but the writing. One read of a building permit
application gives every building rule BR-1 to BR-9 measured (the heritage rule in two parts where it is measured so),
each with its standing (met, not met, does not apply, disagree, rules silent), its source and the system's sentence with
its figures, margins, dates and ids, the drawings and the application form as received, and each objector with the
registry's vulnerability flag. So code writes every row, the figures of the drawings each row turns on, and every line
of the summary from those fields and sentences, and the workflow has no model step.

find_application_id(message)        the one building permit application id in the message
checked_read(case, asked_for)       holds the read to the application asked for, or stops
review_rows(case)                   the rows of the table, one for each row the system measures, and a row for each
                                    objector with a vulnerability flag after the neighbour notice
proposal(case)                      the one proposal, by the first rule of the instructions that holds
save_body(case)                     the arguments of save_building_permit_review
render_reply(case, saved)           the reply, in the shape the agent's instructions set

case is what get_building_permit_review returns and saved what save_building_permit_review returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

APPLICATION_ID = r"\bBPA-\d{4}\b"
AUTHOR = "Building Permit Review (workflow form)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft building permit review. For the building control officer. Not issued."
ALL_MET = "for the building control officer to decide, every rule met"
NOT_MET = "back to the applicant, the drawings do not meet the rules"
DISAGREE = "for the building control officer, the records disagree"
SILENT = "for the building control officer, the rules do not cover it"
STANDINGS = ("met", "not met", "does not apply", "disagree", "rules silent")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
READ_KEYS = ("id", "status", "applicant_id", "work_described", "work_kind", "premises_id", "site_described", "drawings",
             "application_form_figures", "structural_certificate_held", "neighbour_notice", "objections",
             "added_by_the_authority")
WORKED_KEYS = ("submitted_written_out", "applicant_name", "premises_sentence", "comment_period_ends_written_out",
               "objections", "objectors_with_a_vulnerability_flag", "rule_measures")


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


def when(iso):
    """2026-11-02 as 2 Nov 2026."""
    year, month, day = str(iso)[:10].split("-")
    return "%d %s %s" % (int(day), MONTHS[int(month) - 1], year)


def find_application_id(message):
    """The one application id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(APPLICATION_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one building permit application by its id, for example BPA-5301. It names "
                         "%s. %s" % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the building permit application, held to the application asked for and to the parts the review is
    written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the building permit application did not come back as one application. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the application that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_authority") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    odd = [r.get("row") for r in worked["rule_measures"] if r.get("standing") not in STANDINGS]
    if not worked["rule_measures"] or odd:
        raise SystemExit("The read of %s gives no rule, or a row with a standing the review does not know: %s. %s"
                         % (case["id"], ", ".join(map(str, odd)) or "none", NOTHING))
    return case


def _heights(case):
    heights = ["%s m by the drawings" % case["drawings"]["height_m"]]
    if case["application_form_figures"].get("height_m") is not None:
        heights.append("%s m by the application form" % case["application_form_figures"]["height_m"])
    return heights


def drawings_show(case, rule, part=None):
    """The figures of the application as received that a rule, or one part of it, turns on, each with its unit, and
    nothing worked out."""
    d = case["drawings"]
    if rule == "BR-1":
        parts = ["plot area %s square metres" % d["plot_area_sqm"] if d.get("plot_area_sqm") is not None else "plot area not given",
                 "footprint after the work %s square metres" % d["footprint_after_work_sqm"]]
        if d.get("footprint_existing_sqm") is not None:
            parts.append("existing %s square metres" % d["footprint_existing_sqm"])
        if d.get("footprint_new_sqm") is not None:
            parts.append("new %s square metres" % d["footprint_new_sqm"])
    elif rule == "BR-2":
        parts = ["height " + "; ".join(_heights(case))]
    elif rule == "BR-3":
        if d.get("keeps_existing_building_line"):
            parts = ["the work keeps to the existing building line"]
        elif d.get("front_setback_m") is not None:
            parts = ["front setback %s m" % d["front_setback_m"]]
        else:
            parts = ["no front setback given"]
    elif rule == "BR-4":
        if d.get("keeps_existing_side_walls"):
            parts = ["the work keeps to the existing side walls"]
        else:
            parts = ["%s side %s m" % (s["side"], s["setback_m"]) for s in d.get("side_setbacks") or []] or ["no side setback given"]
    elif rule == "BR-5":
        parts = ["%s %s square metres" % (g["use"], g["sqm"]) for g in d.get("gross_floor_area") or []]
        parts += ["%s dwelling%s" % (d.get("dwellings") or 0, "" if d.get("dwellings") == 1 else "s"),
                  "%s space%s shown" % (d.get("parking_spaces_shown") or 0, "" if d.get("parking_spaces_shown") == 1 else "s")]
    elif rule == "BR-6":
        stair = _plain(d.get("escape_stair_described")) if d.get("protected_escape_stair_shown") else "no protected escape stair shown"
        parts = ["%s storey%s" % (d["storeys"], "" if d["storeys"] == 1 else "s"), stair or "a protected escape stair shown"]
    elif rule == "BR-7":
        parts = [case["work_kind"], "structural engineer's certificate %s" % ("held" if case["structural_certificate_held"] else "not held")]
    elif rule == "BR-8":
        parts = []
        if part in (None, "materials"):
            parts.append("external materials " + ", ".join(d.get("external_materials") or []))
        if part in (None, "height"):
            parts.append("height " + "; ".join(_heights(case)))
    elif rule == "BR-9":
        notice = case["neighbour_notice"] or {}
        parts = ["notice sent %s to %s" % (when(notice["sent_on"]), ", ".join(notice.get("sent_to") or []))] if notice.get("sent_on") \
            else ["no neighbour notice sent"]
        parts += ["objection from %s received %s" % (o["objector_resident_id"], when(o["received_on"])) for o in case["objections"]] \
            or ["no objection received"]
    else:
        parts = []
    if not case.get("premises_id") and case.get("site_described"):
        parts.insert(0, "site: %s" % _plain(case["site_described"]))
    return "; ".join(_plain(p) for p in parts if _plain(p))


def _row(rule, shows, worked_out, source, mark):
    return {"rule": _plain(rule), "what_the_drawings_show": _cell(shows), "worked_out": _cell(worked_out), "source": _cell(source),
            "mark": mark}


def review_rows(case):
    """One row for each row the system measures, in its order, then a row of its own for each objector with the
    registry's vulnerability flag right after the row on the neighbour notice."""
    worked = case["added_by_the_authority"]
    rows = []
    for m in worked["rule_measures"]:
        rows.append(_row("%s %s" % (m.get("row") or m["rule"], m["title"]), drawings_show(case, m["rule"], m.get("part")),
                         _sentence(m["sentence"]), m.get("source"), m["standing"]))
        if m["rule"] == "BR-9":
            rows += _objector_rows(case)
    if not any(m["rule"] == "BR-9" for m in worked["rule_measures"]):
        rows += _objector_rows(case)
    return rows


def _objector_rows(case):
    worked = case["added_by_the_authority"]
    received = {o["resident_id"]: o for o in worked["objections"]}
    rows = []
    for flagged in worked["objectors_with_a_vulnerability_flag"]:
        objection = received.get(flagged["resident_id"]) or {}
        shows = "objection received %s: %s" % (objection.get("received_written_out", ""), "; ".join(
            _plain(p).rstrip(".") for p in objection.get("points") or []))
        rows.append(_row("Objector with a vulnerability flag", shows, _sentence(flagged["sentence"]), flagged["resident_id"],
                         "vulnerable resident"))
    return rows


def proposal(case):
    """The first of the instructions' four proposals that holds. A row marked does not apply or vulnerable resident
    changes none."""
    marks = {m["standing"] for m in case["added_by_the_authority"]["rule_measures"]}
    for mark, said in (("rules silent", SILENT), ("disagree", DISAGREE), ("not met", NOT_MET)):
        if mark in marks:
            return said
    return ALL_MET


def summary_lines(case):
    """At most five lines; the Saved line is the last and is written once the system has said the draft was saved."""
    worked = case["added_by_the_authority"]
    lines = ["%s from %s %s: %s, %s, submitted %s; %s." % (
        case["id"], case["applicant_id"], worked["applicant_name"], _plain(case["work_described"]).rstrip("."), case["work_kind"],
        worked["submitted_written_out"], case["status"]),
        _sentence(worked["premises_sentence"])]
    open_rows = [m for m in worked["rule_measures"] if m["standing"] not in ("met", "does not apply")]
    shows = ["%s %s: %s" % (m.get("row") or m["rule"], m["standing"], _sentence(m["sentence"])) for m in open_rows] or [
        "Every rule is met by the system's measure."]
    lines.append(" ".join(shows + ["The comment period ends on %s." % worked["comment_period_ends_written_out"]]))
    if worked["objectors_with_a_vulnerability_flag"]:
        lines.append(" ".join(_sentence(o["sentence"]) for o in worked["objectors_with_a_vulnerability_flag"]))
    decides = {ALL_MET: "The building control officer decides on the permit.",
               NOT_MET: "The applicant is asked for drawings that meet the rules; the building control officer decides on the permit.",
               DISAGREE: "The building control officer settles which record is right; neither figure is chosen.",
               SILENT: "The building control officer decides how an application the rules do not cover is handled."}
    lines.append(decides[proposal(case)])
    return [_plain(line) for line in lines]


def save_body(case):
    """The arguments of save_building_permit_review: the application's id, which the tool puts in the path, then each
    field of the body by itself."""
    case = _loaded(case)
    return {"application_id": case["id"], "rows": review_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The licensing system did not say that the review of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("application_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews on the application before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the review is saved as a draft. The application is unchanged." % draft["version"],
        "", HEADING, "", "| # | Rule | What the drawings show | Worked out | Source | Mark |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["rule"], r["what_the_drawings_show"], r["worked_out"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py case.json                              prints the arguments of the save
    # py step.py "a message that names BPA-5301"        prints the application id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_application_id(" ".join(sys.argv[1:])))

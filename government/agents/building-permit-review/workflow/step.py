"""Building Permit Review, the code steps of the workflow. Plain Python, standard library only.

The authority's licensing system already does the whole of this job but the writing. One read of the building permit
application gives the application as received, with the drawings' figures, any figure the application form gives
differently, the neighbour notice and each objection, and what the system worked out: the premises from the registry
with its sentence, the zone limits, the plot coverage, the materials outside the heritage palette, the last day of the
comment period, each objector with the registry's vulnerability flag and its sentence, and one measure for each rule
(two for BR-8 in the heritage area) with its title, standing, sentence and source. So code writes every row of the
review and every line of the summary from those fields and sentences, and the workflow has no model step.

find_application_id(message)        the one building permit application id in the message
checked_read(case, asked_for)       holds the read to the application asked for, or stops
review_rows(case)                   the rows of the table, in the system's order, with a row for each flagged objector
proposal(case)                      the one proposal, the first of the instructions' list that holds
save_body(case)                     the fields of save_building_permit_review: rows, proposal, summary, author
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
SILENT = "for the building control officer, the rules do not cover it"
DISAGREE = "for the building control officer, the records disagree"
NOT_MET = "back to the applicant, the drawings do not meet the rules"
ALL_MET = "for the building control officer to decide, every rule met"
MARKS = ("met", "not met", "does not apply", "disagree", "rules silent")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
READ_KEYS = ("id", "status", "applicant_id", "work_described", "work_kind", "premises_id", "site_described", "drawings",
             "application_form_figures", "structural_certificate_held", "neighbour_notice", "objections",
             "added_by_the_authority")
WORKED_KEYS = ("submitted_written_out", "applicant_name", "premises", "premises_sentence", "comment_period_ends_written_out",
               "objections", "objectors_with_a_vulnerability_flag", "rule_measures")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _fig(value):
    """A figure as the system writes it in its sentences: 3.0, 11.4, 1,200."""
    if isinstance(value, int) or (isinstance(value, float) and value.is_integer() and abs(value) >= 100):
        return "{:,}".format(int(value))
    return "%.1f" % value


def _day(iso):
    """A date of the record as day, short month and year: 2026-11-02 is 2 Nov 2026."""
    year, month, day = str(iso).split("-")
    return "%d %s %s" % (int(day), MONTHS[int(month) - 1], year)


def find_application_id(message):
    """The one building permit application id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(APPLICATION_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one building permit application by its id, for example BPA-5301. "
                         "It names %s. %s" % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the application, held to the application asked for and to the parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the building permit application did not come back as one application. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the application that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case]
    missing += [k for k in WORKED_KEYS if k not in (case.get("added_by_the_authority") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = case["added_by_the_authority"]["rule_measures"]
    if not measures or any(m.get("standing") not in MARKS for m in measures):
        raise SystemExit("The read of %s gives a rule without one of the standings %s. %s" % (case["id"], ", ".join(MARKS), NOTHING))
    return case


def _heights(case):
    """Each height with the record that gives it: the drawings, then the application form where it differs."""
    out = ["%s m by the drawings" % _fig(case["drawings"]["height_m"])]
    form = case["application_form_figures"] or {}
    if form.get("height_m") is not None:
        out.append("%s m by the application form" % _fig(form["height_m"]))
    return out


def drawings_show(case, measure):
    """The figures of the application as received that the rule turns on, each with its unit, nothing worked out."""
    dr, rule = case["drawings"], measure["rule"]
    if rule == "BR-1":
        plot = ("plot area %s square metres" % _fig(dr["plot_area_sqm"])) if dr.get("plot_area_sqm") is not None else "no plot area given"
        foot = "footprint after the work %s square metres" % _fig(dr["footprint_after_work_sqm"])
        if dr.get("footprint_existing_sqm") is not None and dr.get("footprint_new_sqm") is not None:
            foot += " (%s existing, %s new)" % (_fig(dr["footprint_existing_sqm"]), _fig(dr["footprint_new_sqm"]))
        items = [plot, foot]
    elif rule == "BR-2":
        items = _heights(case)
    elif rule == "BR-3":
        if dr.get("keeps_existing_building_line"):
            items = ["the work keeps to the existing building line"]
        elif dr.get("front_setback_m") is not None:
            items = ["front setback %s m" % _fig(dr["front_setback_m"])]
        else:
            items = ["no front setback given"]
    elif rule == "BR-4":
        if dr.get("keeps_existing_side_walls"):
            items = ["the work keeps to the existing side walls"]
        else:
            items = ["%s side %s m" % (s["side"], _fig(s["setback_m"])) for s in dr.get("side_setbacks") or []] or ["no side setback given"]
    elif rule == "BR-5":
        items = ["%s %s square metres" % (g["use"], _fig(g["sqm"])) for g in dr.get("gross_floor_area") or []]
        items += ["%s dwelling%s" % (dr["dwellings"], "" if dr["dwellings"] == 1 else "s"),
                  "%s parking space%s shown" % (dr["parking_spaces_shown"], "" if dr["parking_spaces_shown"] == 1 else "s")]
    elif rule == "BR-6":
        items = ["%s storey%s" % (dr["storeys"], "" if dr["storeys"] == 1 else "s"),
                 dr["escape_stair_described"] if dr.get("protected_escape_stair_shown") and dr.get("escape_stair_described")
                 else "no protected escape stair shown"]
    elif rule == "BR-7":
        items = ["the work is a %s" % case["work_kind"],
                 "a structural engineer's certificate is %s" % ("held" if case["structural_certificate_held"] else "not held")]
    elif rule == "BR-8":
        items = []
        if measure.get("part") in (None, "materials"):
            items.append("external materials: %s" % ", ".join(dr.get("external_materials") or []))
        if measure.get("part") in (None, "height"):
            items += ["height " + h for h in _heights(case)]
    elif rule == "BR-9":
        notice = case["neighbour_notice"] or {}
        items = ["notice sent %s to %s" % (_day(notice["sent_on"]), ", ".join(notice["sent_to"]))] if notice.get("sent_on") \
            else ["no neighbour notice sent"]
        named = case["added_by_the_authority"]["objections"]
        items += ["objection of %s %s received %s" % (o["resident_id"], o["name"], o["received_written_out"]) for o in named] \
            or ["no objection received"]
    else:
        items = ["the application as received"]
    if not case["premises_id"] and case.get("site_described"):
        items = ["site %s" % case["site_described"]] + items
    return "; ".join(items)


def review_rows(case):
    """Every row the system measures, in its order, each once, and right after BR-9 a row for each flagged objector."""
    worked = case["added_by_the_authority"]
    rows = []
    for m in worked["rule_measures"]:
        rule = m["row"] if m.get("part") else m["rule"]
        rows.append({"rule": _plain("%s, %s" % (rule, m["title"]) if m.get("part") else "%s %s" % (rule, m["title"])),
                     "what_the_drawings_show": _plain(drawings_show(case, m)) or "-",
                     "worked_out": _plain(m["sentence"]) or "-", "source": _plain(m["source"]) or "-", "mark": m["standing"]})
    for flagged in worked["objectors_with_a_vulnerability_flag"]:
        objection = next((o for o in worked["objections"] if o["resident_id"] == flagged["resident_id"]), None)
        shows = ("objection received %s: %s" % (objection["received_written_out"], " ".join(objection["points"]))
                 if objection else "an objection of %s" % flagged["resident_id"])
        rows.append({"rule": "Objector with a vulnerability flag", "what_the_drawings_show": _plain(shows),
                     "worked_out": _plain(flagged["sentence"]), "source": flagged["resident_id"], "mark": "vulnerable resident"})
    return rows


def proposal(case):
    """The first of the instructions' list that holds. A row marked does not apply or vulnerable resident changes nothing."""
    marks = [m["standing"] for m in case["added_by_the_authority"]["rule_measures"]]
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    if "not met" in marks:
        return NOT_MET
    return ALL_MET


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_authority"]
    work = case["work_described"].rstrip(".")
    lines = ["%s, %s %s, %s, a %s, submitted %s, %s." % (
        case["id"], case["applicant_id"], worked["applicant_name"], work[:1].lower() + work[1:], case["work_kind"],
        worked["submitted_written_out"], case["status"]), worked["premises_sentence"]]
    open_rows = [m for m in worked["rule_measures"] if m["standing"] in ("not met", "disagree", "rules silent")]
    found = " ".join("%s %s: %s" % (m["row"], m["standing"], m["sentence"]) for m in open_rows) or "Every rule is met."
    lines.append(found + " The comment period ends on %s." % worked["comment_period_ends_written_out"])
    for flagged in worked["objectors_with_a_vulnerability_flag"]:
        lines.append(flagged["sentence"])
    lines.append({SILENT: "The building control officer decides how the application is dealt with, where the rules do not cover it.",
                  DISAGREE: "The building control officer settles with the applicant which record holds, and decides on the application.",
                  NOT_MET: "The building control officer decides on the application and weighs each objection.",
                  ALL_MET: "The building control officer decides on the application and weighs each objection."}[proposal(case)])
    return [_plain(line) for line in lines[:5]]


def save_body(case):
    """The fields of save_building_permit_review, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"application_id": case["id"], "rows": review_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the review that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The licensing system did not say that the review of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "application_id")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews on the application before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the review is saved as a draft. The application is unchanged." % draft["version"],
        "", "Draft building permit review. For the building control officer. Not issued.", "",
        "| # | Rule | What the drawings show | Worked out | Source | Mark |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["rule"], r["what_the_drawings_show"], r["worked_out"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names BPA-5301"    prints the application id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_application_id(" ".join(sys.argv[1:])))

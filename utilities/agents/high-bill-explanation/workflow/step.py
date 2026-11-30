"""High Bill Explanation, the code steps of the workflow. Plain Python, standard library only.

The utility's customer system already does nearly all of this job. One read of the bill's comparison gives the bill
as issued with its enquiries, the comparison with the bill before and with the bill of the same period a year before,
the use the estimated bills missed, the rates with any change inside the period and the system's split, the meter's
flags from the meter system, and a standing and a sentence for each point, with the bill's overall standing. So code
writes every row of the table, every line of the summary and every paragraph of the letter from those fields and
sentences, and no model writes any of it.

What only a reader can give is one thing: the words of the bill's tariff section on who keeps the pipes on the
customer's side of the meter in repair, which the letter gives where the meter recorded continuous flow. The model
step answers that, by choosing a mark from a closed list and quoting the section's sentence letter for letter. Code
holds the quote to the section's text.

find_bill_id(message)                  the one bill id in the message
checked_read(case, asked_for)          holds the read to the bill asked for, or stops
prepare(case, section)                 checks the read of the tariff section and builds the question the model answers
check_answer(case, section, answer)    holds the model's answer to the section, or stops
save_body(case, judged)                the body of save_bill_explanation: rows, letter, proposal, summary, author
render_reply(case, judged, saved)      the reply, in the shape the agent's instructions set

case is what get_bill_comparison returns, section what get_tariff_section returns and saved what save_bill_explanation
returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

BILL_ID = r"\bBIL-\d{4}\b"
SAYS = "says who keeps the pipes in repair"
SILENT = "says nothing on the pipes"
SECTION_MARKS = (SAYS, SILENT)
QUOTE_LIMIT = 300
AUTHOR = "High Bill Explanation (workflow form)"
NOTHING = "Nothing was prepared or saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")
MARKS = ("explained", "worth a look", "disagree", "cannot be told")
EXPLAINED = "for the care agent, the bill is explained"
CHECK_FIRST = "for the care agent, a point to check first"
RECORDS_DISAGREE = "for billing staff, the records disagree"
POINTS = ("days in the period", "the reads", "the use", "the rates", "the meter", "the same period a year before")
READ_KEYS = ("id", "account_id", "usage_point_id", "meter_id", "service", "tariff_section_id", "total_usd", "enquiries",
             "added_by_the_utility")
WORKED_KEYS = ("this_bill", "against_the_bill_before", "against_the_same_period_a_year_before", "estimated_reads", "rates",
               "meter_flags", "points_worked_out", "overall_standing", "points_sentence")
DECIDES = "The care agent decides what to tell the customer and sends the letter; billing staff decide any change to a bill."
NOT_CHANGED = "This letter does not change your bill."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _joined(parts):
    """Several statements in one cell, separated by semicolons, with one full stop at the end."""
    kept = [_plain(part) for part in parts if _plain(part)]
    return "; ".join(part[:-1] if part.endswith(".") else part for part in kept) + "." if kept else ""


def _capital(text):
    return text[:1].upper() + text[1:]


def when(iso):
    """2026-11-29T10:20 as 29 Nov 2026 at 10:20, and 2026-11-26 as 26 Nov 2026."""
    day = "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1], iso[:4])
    return day + (" at " + iso[11:16] if len(iso) >= 16 else "")


def money(amount):
    """An amount as the system writes it: USD, a comma between thousands and two decimals."""
    return "USD {:,.2f}".format(amount)


def _units(n, unit):
    return "{:,} {}".format(n, unit if unit == "kWh" or n == 1 else unit + "s")


def _a_day(unit):
    return (unit if unit == "kWh" else unit + "s") + " a day"


def find_bill_id(message):
    """The one bill id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(BILL_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one bill by its id, for example BIL-5101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the bill's comparison, held to the bill asked for and to the parts the explanation is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the bill did not come back as one bill. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the bill that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_utility") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the explanation is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    worked = case["added_by_the_utility"]
    wrong = ["%s (%s)" % (p.get("what_changed"), p.get("standing")) for p in worked["points_worked_out"]
             if p.get("what_changed") not in POINTS or p.get("standing") not in MARKS or not p.get("sentence")]
    if wrong or worked["overall_standing"] not in MARKS or not _point(case, "the use"):
        raise SystemExit("The read of %s gives a point the explanation cannot be written from: %s. %s"
                         % (case["id"], ", ".join(wrong) or "the overall standing or the use", NOTHING))
    return case


def checked_section(case, section):
    """The read of the tariff section, held to the section the bill names."""
    section = _loaded(section)
    if not isinstance(section, dict) or section.get("id") != case["tariff_section_id"] or not _plain(section.get("text")):
        raise SystemExit("The tariff section that was read is not %s, the section %s names, or holds no text. %s"
                         % (case["tariff_section_id"], case["id"], NOTHING))
    return section


def prepare(case, section):
    """Check both reads, then build what the model is given: the bill's id and its tariff section with its id, its
    title and its text. It is given nothing else: every row and the whole letter are written by code."""
    case = checked_read(case)
    section = checked_section(case, section)
    return {"bill_id": case["id"], "section": {"section_id": section["id"], "title": section.get("title", ""), "text": section["text"]}}


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "mark" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or "mark" not in answer:
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a mark. %s" % NOTHING)
    return answer


def check_answer(case, section, answer):
    """Hold the model's answer to the section that was read: the bill and the section are the ones given, the mark is
    one of its list, and the words quoted are in the section's text, letter for letter, and speak of the pipes. Any
    fault stops the run."""
    case = checked_read(case)
    section = checked_section(case, section)
    answer = parse_answer(answer)
    text, says, mark = _plain(section["text"]), _plain(answer.get("says")), answer.get("mark")
    faults = []
    if answer.get("bill_id") != case["id"]:
        faults.append("it names bill %s and the bill read is %s" % (answer.get("bill_id"), case["id"]))
    if answer.get("section_id") != section["id"]:
        faults.append("it names section %s and the section read is %s" % (answer.get("section_id"), section["id"]))
    if mark not in SECTION_MARKS:
        faults.append('it has the mark "%s", which is not one of: %s' % (mark, ", ".join(SECTION_MARKS)))
    elif mark == SILENT:
        if says not in ("", "none"):
            faults.append("it says the section is silent on the pipes and still quotes words")
    elif len(says) < 3 or len(says) > QUOTE_LIMIT:
        faults.append("it quotes fewer than 3 or more than %d characters" % QUOTE_LIMIT)
    elif says not in text:
        faults.append("it quotes words that %s does not hold letter for letter" % section["id"])
    elif "pipe" not in says.lower():
        faults.append("it says the section speaks of the pipes, and the words quoted say nothing of a pipe")
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return {"bill_id": case["id"], "section_id": section["id"], "pipes_sentence": says if mark == SAYS else ""}


# ---------------------------------------------------------------- the rows, the letter and the summary, from the system's fields

def _point(case, what):
    return next((p for p in case["added_by_the_utility"]["points_worked_out"] if p.get("what_changed") == what), None)


def _bill_before(case):
    return case["added_by_the_utility"]["against_the_bill_before"].get("bill")


def _year_before(case):
    return case["added_by_the_utility"]["against_the_same_period_a_year_before"].get("bill")


def _row(what, shows, source, mark):
    return {"what_changed": _plain(what), "what_the_records_show": _plain(shows) or "-", "source": _plain(source) or "-", "mark": mark}


def _ids(*groups):
    out = []
    for found in [x for group in groups for x in group if x]:
        if found not in out:
            out.append(found)
    return "; ".join(out)


def explanation_rows(case):
    """The row on the total and the charges, then one row for each point the system gives, in its order."""
    worked = case["added_by_the_utility"]
    before, year = _bill_before(case), _year_before(case)
    against = worked["against_the_bill_before"]
    rows = [_row("The total and the charges", _joined([against["sentence"]] + [x["sentence"] for x in against.get("lines") or []]),
                 _ids([case["id"], (before or {}).get("id")]), _point(case, "the use")["standing"])]
    flags, catch = worked["meter_flags"], worked["estimated_reads"]
    for point in worked["points_worked_out"]:
        what, said = point["what_changed"], point["sentence"]
        shows, source = [said], []
        if what in ("days in the period", "the use"):
            source = [case["id"], (before or {}).get("id")] + re.findall(BILL_ID, said)
        elif what == "the reads":
            this = worked["this_bill"]
            source = [this["opening_read"]["read_id"], this["closing_read"]["read_id"]]
            if catch.get("applies"):
                source += [(catch.get("last_actual_read") or {}).get("read_id")] + list(catch.get("estimated_bills") or [])
        elif what == "the rates":
            source = [worked["rates"]["tariff_section_id"]]
        elif what == "the meter":
            events = flags.get("events_in_the_period") or []
            source = [flags["meter_id"]] + [x["meter_read_id"] for x in flags.get("reads_that_differ") or []]
            if events:
                first, last = events[0]["id"], events[-1]["id"]
                shows.append(first if first == last else "%s to %s" % (first, last))
                source += [first, last]
        elif what == "the same period a year before":
            if year:
                shows.append(worked["against_the_same_period_a_year_before"]["sentence"])
                source = [year["id"]]
        rows.append(_row(_capital(what), _joined(shows), _ids(source), point["standing"]))
    return [dict({"number": n}, **row) for n, row in enumerate(rows, start=1)]


def proposal(case):
    standing = case["added_by_the_utility"]["overall_standing"]
    return RECORDS_DISAGREE if standing == "disagree" else EXPLAINED if standing == "explained" else CHECK_FIRST


def _explained(case, what):
    point = _point(case, what)
    return bool(point) and point["standing"] == "explained"


def _causes(case):
    """The changes the system marks explained that account for the bill: a longer or shorter period, the catch-up of
    estimated reads, a change of rate. Each as (a phrase for the summary, a paragraph for the letter)."""
    worked = case["added_by_the_utility"]
    this, against, catch, rates = worked["this_bill"], worked["against_the_bill_before"], worked["estimated_reads"], worked["rates"]
    out = []
    days = against.get("days_change")
    supply = next((x for x in against.get("lines") or [] if x["charge"] == "supply charge"), None)
    if _explained(case, "days in the period") and days:
        more = "%d %s %s" % (abs(days), "day" if abs(days) == 1 else "days", "more" if days > 0 else "fewer")
        letter = "This bill covers %d days, %s than the bill before." % (this["days"], more)
        if supply:
            letter += " The supply charge is charged by the day, so it is %s against %s." % (money(supply["this_bill_usd"]), money(supply["that_bill_usd"]))
        out.append(("a period of %d days, %s than the bill before" % (this["days"], more), letter))
    if _explained(case, "the reads") and catch.get("applies"):
        unit = this["unit"]
        out.append(("%s (%s) of use the estimated bills missed, which the actual read of %s catches up" % (
            _units(catch["catch_up"], unit), money(catch["catch_up_usd_at_the_rate"]), when(this["closing_read"]["read_on"])),
            "The bills before this one were made from estimated reads. The actual read of %s corrects those estimates: %s of the use "
            "on this bill, %s, is use the estimated bills missed." % (when(this["closing_read"]["read_on"]), _units(catch["catch_up"], unit),
                                                                       money(catch["catch_up_usd_at_the_rate"]))))
    effect = rates.get("effect_of_the_change")
    changes = rates.get("changes_inside_the_period") or []
    if _explained(case, "the rates") and effect and changes:
        change = changes[0]
        split = "; ".join("%s, %s" % (x["description"][:1].lower() + x["description"][1:], money(x["amount_usd"])) for x in rates.get("split_of_the_period") or [])
        out.append(("the change of the %s rate of %s on %s, which adds %s" % (change["charge"], rates["tariff_section_id"], when(change["from"]),
                                                                              money(effect["added_by_the_change_usd"])),
                    "The %s rate of %s changed on %s, from %s to %s a %s. Your use is charged by the days on each side of the change: %s. "
                    "The change adds %s to this bill; the same use all at the old rate would have been %s." % (
                        change["charge"], rates["tariff_section_id"], when(change["from"]), money(effect["old_rate_usd"]),
                        money(effect["new_rate_usd"]), change["unit"], split, money(effect["added_by_the_change_usd"]),
                        money(effect["this_use_at_the_old_rate_usd"]))))
    return out


def _about_the_same(case):
    """The letter's one sentence where the system says the daily use is about the same, with its two daily averages."""
    worked = case["added_by_the_utility"]
    this, catch = worked["this_bill"], worked["estimated_reads"]
    own = catch["daily_average_without_the_catch_up"] if catch.get("applies") else this["daily_average"]
    lead = "Leaving out the use the estimated bills missed, your" if catch.get("applies") else "Your"
    if _explained(case, "the use") and "about the same" in _point(case, "the use")["sentence"] and _bill_before(case):
        return "%s daily use is about the same as on the bill before: %s %s against %s." % (
            lead, own, _a_day(this["unit"]), _bill_before(case)["daily_average"])
    year = _year_before(case)
    point = _point(case, "the same period a year before")
    if point and point["standing"] == "explained" and "about the same" in point["sentence"] and year:
        return "%s daily use is about the same as in the same period a year before: %s %s against %s." % (
            lead, own, _a_day(this["unit"]), year["daily_average"])
    return ""


def letter_text(case, judged):
    """The letter to the customer, in plain words, from the system's figures: no other id than the bill and a tariff
    section, no credit, no cause the records do not show."""
    worked = case["added_by_the_utility"]
    this, before, flags = worked["this_bill"], _bill_before(case), worked["meter_flags"]
    against = worked["against_the_bill_before"]
    first = "Your bill %s, for %s, is %s for %d days." % (case["id"], this["period_written"], money(this["total_usd"]), this["days"])
    if before:
        change = against["total_change_usd"]
        first += " The bill before it was %s for %d days, so this bill is %s %s (%s%s%%)." % (
            money(before["total_usd"]), before["days"], money(abs(change)), "more" if change >= 0 else "less",
            "+" if against["total_change_percent"] > 0 else "", against["total_change_percent"])
    else:
        first += " We hold no earlier bill to set it against."
    paragraphs = [first] + [letter for _, letter in _causes(case)]
    same = _about_the_same(case)
    if same:
        paragraphs.append(same)
    if flags.get("continuous_flow_days"):
        flow = ("Our meter recorded continuous flow over 24 hours on %d days of this period, from %s to %s. That is what the meter "
                "recorded; our records do not say why. Please check the pipes on your side of the meter for a leak." % (
                    flags["continuous_flow_days"], when(flags["continuous_flow_first"]), when(flags["continuous_flow_last"])))
        if judged.get("pipes_sentence"):
            flow += ' Our tariff section %s says: "%s"' % (judged["section_id"], judged["pipes_sentence"])
        paragraphs.append(flow)
    for differ in flags.get("reads_that_differ") or []:
        paragraphs.append("The %s read on your bill is being checked against the read our meter system holds for the same day, %s. "
                          "We will write to you again when that is done." % (differ["read"], when(differ["read_on"])))
    paragraphs.append("If you have a question about this bill, please ask our care agent. " + NOT_CHANGED)
    return "\n\n".join(["Dear customer,"] + paragraphs + ["Customer care"])


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_utility"]
    this = worked["this_bill"]
    lines = ["%s, %s: %s at %s, %s, %s." % (case["id"], case["service"], case["account_id"], case["usage_point_id"],
                                             this["period_written"], money(case["total_usd"]))]
    asked = ["%s, logged %s by %s: %s" % (e["id"], when(e["logged_at"]), e.get("channel", ""), _plain(e.get("customer_said")))
             for e in case["enquiries"]]
    lines.append("; ".join(asked) if asked else "No enquiry is logged on the bill.")
    not_explained = [p for p in worked["points_worked_out"] if p["standing"] != "explained"]
    shows = worked["points_sentence"]
    if worked["overall_standing"] == "explained":
        causes = [phrase for phrase, _ in _causes(case)]
        if causes:
            shows += " The change comes from " + " and ".join(causes) + "."
    else:
        shows += " " + " ".join("%s: %s" % (_capital(p["what_changed"]), p["sentence"]) for p in not_explained)
    lines.append(shows)
    decide = DECIDES
    if worked["overall_standing"] == "disagree":
        decide += (" To settle first: the read on the bill and the read the meter system holds differ; neither read is chosen, and "
                   "billing staff settle which one stands.")
    elif worked["overall_standing"] != "explained":
        decide += " To check first: %s." % ", ".join(p["what_changed"] for p in not_explained if p["standing"] != "cannot be told"
                                                     or p["what_changed"] != "the same period a year before")
    lines.append(decide)
    return [_plain(line) for line in lines]


def save_body(case, judged):
    """The fields of save_bill_explanation, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"bill_id": case["id"], "rows": explanation_rows(case), "letter": letter_text(case, judged), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, judged, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The customer system did not say that the explanation of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved explanation of %s, version %s, does not hold the explanation that was built. No reply was written. "
                         "Read the explanations on the bill before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the explanation is saved as a draft. The bill is unchanged." % draft["version"],
        "", "Draft bill explanation. For the care agent. Not issued.", "",
        "| # | What changed | What the records show | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (r["number"], r["what_changed"], r["what_the_records_show"], r["source"], r["mark"])
            for r in body["rows"]]
    out += ["", "The letter to the customer", body["letter"]]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json section.json answer.json   prints the body of the save
    # python step.py "a message that names BIL-5101"       prints the bill id
    if len(sys.argv) == 4 and sys.argv[1].endswith(".json"):
        case, section = [json.load(open(p, encoding="utf-8")) for p in sys.argv[1:3]]
        answer = open(sys.argv[3], encoding="utf-8").read()
        print(json.dumps(save_body(case, check_answer(case, section, answer)), indent=1))
    else:
        print(find_bill_id(" ".join(sys.argv[1:])))

"""Post-outage Review, the code steps of the workflow. Plain Python, standard library only.

The utility's outage system already does the whole of this job but the writing. One read of the timeline gives every
timed event in order with its time written out, what happened, its source and the system's mark (recorded or gap, with
the gap as a sentence), the restoration steps with the minutes from the start and the customers back, the customer
minutes interrupted with a sentence, the first notice with a sentence, each life-support or priority call with the
minutes from the start, each estimate against restoration with a sentence, the gaps with their rule and figure, the
cause in the system's sentence (as the crew recorded it, or that the records name no cause, with the crew's report),
and the review format with its sections. So code writes every row of the table, every section of the review and every
line of the summary from those fields and sentences, and the workflow has no model step.

find_outage_id(message)       the one outage id in the message
checked_read(case, asked_for) holds the read to the outage asked for, to a restored outage and to the parts the review
                              is written from, or stops
review_rows(case)             the rows of the table, in the system's order
review_text(case)             the eight sections of the review format, in order
summary_lines(case)           the lines of the summary but the Saved line
save_body(case)               the body of save_post_outage_review: rows, review text, proposal, summary, author
render_reply(case, saved)     the reply, in the shape the agent's instructions set

case is what get_outage_timeline returns and saved what save_post_outage_review returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

OUTAGE_ID = r"\bOUT-\d{4}\b"
AUTHOR = "Post-outage Review (workflow form)"
NOTHING = "No review was drafted and nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
READY = "for the network operations manager, ready for the review meeting"
NO_CAUSE = "for the network operations manager, the records name no cause"
MARKS = ("recorded", "gap")
READ_KEYS = ("id", "kind", "service", "status", "title", "region", "start", "end", "device_id", "customers_affected",
             "added_by_the_utility", "review_format")
WORKED_KEYS = ("timeline", "restoration_steps_worked_out", "customers_back_in_all", "customers_back_agrees_with_customers_affected",
               "customer_minutes_interrupted", "customer_minutes_sentence", "first_notice_sentence", "life_support_calls",
               "estimates_against_restoration", "gaps", "cause_recorded_by_the_crew", "crew_report", "cause_sentence", "sentence")
SECTIONS = ("What happened", "Timeline", "Customers and customer minutes", "Notices and life-support calls",
            "Estimates against restoration", "Cause as recorded", "Gaps against the rules", "Points for the review meeting")
DECIDES = "The network operations manager decides what the review meeting takes up."
NO_GAP = "The system found no gap against the rules and the estimates."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def when(iso):
    """2026-11-27T16:20 as 27 Nov 2026 at 16:20, and 2026-11-27 as 27 Nov 2026."""
    day = "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1], iso[:4])
    return day + (" at " + iso[11:16] if len(iso) >= 16 else "")


def _count(n):
    """A figure of the system as its own sentences write it: a comma between thousands."""
    return format(n, ",")


def find_outage_id(message):
    """The one outage id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(OUTAGE_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one outage by its id, for example OUT-7004. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the timeline, held to the outage asked for, to a restored outage and to the parts the review is
    written from. An outage that is not restored stops with the system's sentence: a review is prepared once it is."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the outage did not come back as one outage. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the outage that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_utility") or {}
    if worked.get("restored") is False:
        said = re.match(r"(.*?once it is\.)", worked.get("sentence") or "")
        raise SystemExit("%s %s" % (said.group(1) if said else "%s is not restored. A post-outage review is prepared once it is."
                                    % case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if worked.get("restored") is not True:
        missing.append("restored")
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    if not worked["timeline"]:
        raise SystemExit("The read of %s holds no timed event. %s" % (case["id"], NOTHING))
    odd = [r["source"] for r in worked["timeline"] if r.get("mark_worked_out") not in MARKS]
    if odd:
        raise SystemExit("The read of %s gives a mark that is neither recorded nor gap at %s. %s" % (case["id"], ", ".join(odd), NOTHING))
    titles = [s.get("title") for s in sorted((case["review_format"] or {}).get("sections") or [], key=lambda s: s.get("number", 0))]
    if tuple(titles) != SECTIONS:
        raise SystemExit("The review format the read gives does not have the eight sections the review is written in. %s" % NOTHING)
    for call in worked["life_support_calls"]:
        if call.get("called_at") and not any(r["kind"] == "phone call" and call["usage_point_id"] in r["what_happened"]
                                             for r in worked["timeline"]):
            raise SystemExit("The timeline of %s has no row for the phone call to %s. %s" % (case["id"], call["usage_point_id"], NOTHING))
    return case


def _where(case):
    """The device the outage names, or for water its main and zone."""
    if case.get("device_id"):
        return "the device " + case["device_id"]
    if case.get("main_id"):
        return "the main %s in water supply zone %s" % (case["main_id"], case.get("area_id") or "-")
    return "no device"


def _first_sentence(text):
    """The first sentence of a sentence of the system, its first letter in lower case unless it starts an id."""
    first = re.match(r"(.*?\.)(?:\s|$)", text)
    first = (first.group(1) if first else text).rstrip(".")
    return first[:1].lower() + first[1:] if first[1:2].islower() else first


def _gap_in_short(gap):
    """A gap by its first sentence, with its rule where the system gives one."""
    return _first_sentence(gap["sentence"]) + (" (%s)" % gap["rule_id"] if gap.get("rule_id") else "")


def review_rows(case):
    """One row for each timed event, in the system's order, with the system's mark; a gap the timeline does not hold at a
    time (a call that was never made) as a row with no time; and a row marked disagree where the counts disagree."""
    worked = case["added_by_the_utility"]
    rows = []
    for r in worked["timeline"]:
        shows = r["what_happened"] + (" " + r["gap"] if r["mark_worked_out"] == "gap" and r.get("gap") else "")
        rows.append({"time": r["time_written_out"], "what_happened": _plain(shows), "source": _plain(r["source"]) or "-",
                     "mark": r["mark_worked_out"]})
    held = {r.get("gap") for r in worked["timeline"] if r.get("gap")}
    for g in worked["gaps"]:
        if g["sentence"] not in held:
            rows.append({"time": "-", "what_happened": _plain(g["sentence"]), "source": g.get("rule_id") or "-", "mark": "gap"})
    if worked["customers_back_agrees_with_customers_affected"] is False:
        rows.append({"time": "-", "what_happened": _plain("%s records %s customers affected; the restoration steps bring %s customers "
                                                         "back in all. Neither is chosen." % (case["id"], _count(case["customers_affected"]),
                                                                                              _count(worked["customers_back_in_all"]))),
                     "source": case["id"], "mark": "disagree"})
    return rows


def _sections(case):
    """What goes in each section of the format, by its title, as lines of text."""
    worked = case["added_by_the_utility"]
    timed = case["service"] == "electricity"
    affected = ("%s customers were affected, as the system counts them: %s." % (_count(case["customers_affected"]),
                                                                              case.get("customers_affected_basis") or "-")
                if case["customers_affected"] is not None else "The system gives no count of the customers affected.")
    happened = ["%s, %s, was %s %s %s outage in %s, on %s. It started on %s and supply was fully back on %s. %s" % (
        case["id"], case["title"], "an" if case["kind"][:1] in "aeiou" else "a", case["kind"], case["service"], case["region"],
        _where(case), when(case["start"]), when(case["end"]), affected)]
    timeline = ["The timeline is the table above, in time order with the source of each event, from %s to supply fully back on %s."
                % (worked["timeline"][0]["time_written_out"], when(case["end"]))]
    customers = ["%s customers back on %s, %s minutes after the start (%s)." % (_count(s["customers_restored"]), when(s["at"]),
                                                                              s["minutes_from_the_start"], s["action"])
                 for s in worked["restoration_steps_worked_out"] if s["customers_restored"]]
    customers.append(worked["customer_minutes_sentence"])
    if worked["customers_back_agrees_with_customers_affected"] is False:
        customers.append("The customers back in all, %s, do not agree with the %s customers affected on %s. Neither is chosen."
                         % (_count(worked["customers_back_in_all"]), _count(case["customers_affected"]), case["id"]))
    notices = [worked["first_notice_sentence"]]
    for c in worked["life_support_calls"]:
        who = "%s (%s), registered for %s" % (c["usage_point_id"], c["premises"], "life support" if timed else "priority")
        if c.get("called_at"):
            notices.append("The phone call to %s, was made on %s, %s minutes after the start." % (who, when(c["called_at"]),
                                                                                                  c["minutes_from_the_start"]))
        else:
            notices.append("No phone call to %s, is recorded." % who)
    if not worked["life_support_calls"]:
        notices.append("The system gives no life-support or priority call for this outage.")
    estimates = [e["sentence"] for e in worked["estimates_against_restoration"]] or ["No estimate is recorded on the outage."]
    cause = [worked["cause_sentence"]]
    if worked["cause_recorded_by_the_crew"] and worked.get("crew_report"):
        cause.append("The crew's report: %s" % worked["crew_report"])
    gaps = [("%s: %s" % (g["rule_id"], g["sentence"]) if g.get("rule_id") else "Against the estimate: %s" % g["sentence"])
            for g in worked["gaps"]] or [NO_GAP]
    points = ["What does the meeting want looked at, given that %s?" % _gap_in_short(g) for g in worked["gaps"]]
    if not worked["cause_recorded_by_the_crew"]:
        points.append("The records name no cause: what does the meeting want looked at?")
    if not points:
        points.append(NO_GAP + " The crew recorded the cause. " + DECIDES)
    return dict(zip(SECTIONS, (happened, timeline, customers, notices, estimates, cause, gaps, points)))


def review_text(case):
    """The eight sections of the format in its order, each opening with its number and title on a line of its own."""
    text = _sections(case)
    parts = []
    for s in sorted(case["review_format"]["sections"], key=lambda s: s["number"]):
        parts.append("\n".join(["%d %s" % (s["number"], s["title"])] + [_plain(line) for line in text[s["title"]]]))
    return "\n\n".join(parts)


def proposal(case):
    return READY if case["added_by_the_utility"]["cause_recorded_by_the_crew"] else NO_CAUSE


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_utility"]
    affected = ("%s customers affected as the system counts them" % _count(case["customers_affected"])
                if case["customers_affected"] is not None else "no count of the customers affected")
    lines = ["%s, %s: on %s, started %s, supply fully back on %s, %s." % (case["id"], case["title"], _where(case), when(case["start"]),
                                                                          when(case["end"]), affected),
             "Customer minutes interrupted: %s, the system's sum over the restoration steps." % _count(worked["customer_minutes_interrupted"]),
             ("Gaps against the rules and the estimates: %s." % "; ".join(_gap_in_short(g) for g in worked["gaps"])
              if worked["gaps"] else NO_GAP),
             worked["cause_sentence"],
             DECIDES]
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_post_outage_review, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"outage_id": case["id"], "rows": review_rows(case), "review_text": review_text(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the review that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The outage system did not say that the review of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", (saved or {}).get("detail", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews saved on the outage before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the review is saved as a draft. The outage is unchanged." % draft["version"],
        "", "Draft post-outage review. For the network operations manager. Not issued.", "",
        "| # | Time | What happened | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["time"], r["what_happened"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "The review", "", body["review_text"], "", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                     prints the body of the save
    # python step.py "a message that names OUT-7004"   prints the outage id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_outage_id(" ".join(sys.argv[1:])))

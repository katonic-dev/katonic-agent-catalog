"""Network Optimization, the code steps of the workflow. Plain Python, standard library only.

The operator's performance system already does this whole job. One read of a region's links gives every link as a
whole record, in the order of the list: its standing, with the system's sentence on it; the busy-hour average; the
growth by week; the weeks until the threshold; the peak, with the system's sentence on it and the outage its hour is
inside, if any; the other path the capacity record names, with that path's own figures and the system's sentence on
it; and why a link cannot be told. It also gives one sentence on the region as a whole. What each row recommends
follows from the link's standing by the rules of the agent's instructions, and each rule is a fixed pattern over those
fields. So there is no model step: code writes every row, the summary, the body of the save and the reply.

find_region(message)               the one region name the message gives
find_day(message)                  the day of the list the message gives, or none for the operator's own date
find_the_list(message)             the region and the day, as the arguments of the read
checked_read(listing, asked)       the read of the region's links, or a stop
save_body(listing, asked)          the body of save_capacity_recommendation
render_reply(listing, saved, asked)   the reply, in the shape the agent's instructions set

listing is what list_links_by_headroom returns and saved what save_capacity_recommendation returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date, datetime

REGION_NAMED = r"\bfor\s+the\s+([A-Za-z][A-Za-z' -]{0,58}?)\s+region\b"
ALL_REGIONS = "all regions"
OVER, HEADING, WITHIN, UNTOLD = "over the threshold", "heading for congestion", "within", "cannot be told"
STANDINGS = (HEADING, OVER, WITHIN, UNTOLD)
EXACTLY_ON = "A value exactly on the threshold is not over it"
NO_REGION = "Larkstone has no region named"
AUTHOR = "Network Optimization (workflow form)"
# The proposal names the next step for the capacity planning team: the first of these that holds, by the marks of the rows.
PROPOSALS = ((OVER, "look first at the links over the threshold"), (HEADING, "plan for the links heading for congestion"),
             (UNTOLD, "check why the readings are missing for the links that cannot be told"))
NOTHING_TO_ACT = "nothing to act on: every link is within"
DATE = r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}\s+[A-Za-z]{3,9}\.?,?\s+\d{4}\b"
NO_LIST = "No capacity recommendation was written and nothing was saved."
DECIDES = "For the capacity planning team to decide. An engineer makes every change through the change process."
ENGINEER = "An engineer makes the change through the change process."
NOTHING_READ = "Nothing was read or saved."
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
READ_KEYS = ("region", "count", "items", "sentence", "links_at_risk", "links_that_cannot_be_told", "day", "list_held_for_the_day")
ITEM_KEYS = ("resource_id", "name", "region", "measures_worked_out", "other_path", "other_path_sentence")
MEASURE_KEYS = ("standing_worked_out", "standing_sentence", "busy_hour_average_percent", "growth_points_per_week",
                "weeks_until_threshold", "peak", "cannot_be_told_reason")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _words(name):
    """A name as plain lower-case words, to compare two names."""
    return " ".join(str(name or "").lower().split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def figure(value):
    """A percentage or a growth as the system gives it, with its one decimal: 90.0 stays 90.0."""
    return "%.1f" % value


def when(iso):
    """2026-11-25T20:00 as 25 Nov 2026 at 20:00, and a date alone as 25 Nov 2026."""
    if not iso:
        return ""
    if "T" in str(iso):
        moment = datetime.fromisoformat(str(iso)[:16])
        return "%d %s %d at %s" % (moment.day, MONTHS[moment.month - 1], moment.year, moment.strftime("%H:%M"))
    day = date.fromisoformat(str(iso)[:10])
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def _iso(text):
    """A day written as 2026-11-28 or as 28 Nov 2026, as 2026-11-28. Anything else as it is."""
    text = _plain(text).replace(",", "")
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return text
    parts = text.rstrip(".").split()
    if len(parts) == 3 and parts[0].isdigit() and parts[2].isdigit():
        month = [i + 1 for i, m in enumerate(MONTHS) if parts[1].lower().startswith(m.lower())]
        if month:
            return "%s-%02d-%02d" % (parts[2], month[0], int(parts[0]))
    return text


def form_words(message):
    """The words of the form's field where the run was started from the form and not from a typed message. The step is
    given the message with the form's field after it. The published form gives its fields as JSON text, such as
    {"region": "Tallowby"} Tallowby; the builder's test gives one line a field, such as region: Tallowby Tallowby.
    Words given twice count once. None for a typed message."""
    text = " ".join(str(message or "").split())
    values = None
    if text.startswith("{"):
        try:
            form, end = json.JSONDecoder().raw_decode(text)
        except ValueError:
            form = None
        if isinstance(form, dict):
            # The Work Room's form adds fields of its own beside the form's (a preset, a list of sources):
            # only a field that holds text or a number is a word of the form.
            values = [v for v in form.values() if isinstance(v, (str, int, float)) and not isinstance(v, bool)] + [text[end:]]
    else:
        line = re.fullmatch(r"[a-z][a-z0-9_]*:(.*)", text)
        if line:
            said = line.group(1).split()
            half = len(said) // 2
            values = [" ".join(said[:half] if half and said[:half] == said[half:] else said)]
    if values is None:
        return None
    words = []
    for value in values:
        value = " ".join(str("" if value is None else value).split())
        if value and value not in words:
            words.append(value)
    return " ".join(words)


def find_region(message):
    """The one region the message names, in the words "for the <name> region". No name stops the run with the two
    sentences the instructions set, and two different names stop it too. The system says whether it holds the name. A day
    beside the region, from the form, is not part of its name."""
    words = form_words(message)
    if words is not None:
        words = " ".join(re.sub(DATE, " ", words).split())
        # The form's field holds the region's name alone: it is read as "for the <name> region".
        named = re.sub(r"^(?:for\s+)?the\s+|\s+region$", "", words, flags=re.I)
        message = words if re.search(REGION_NAMED, words, re.I) or not named else "for the %s region" % named
    found = []
    for name in re.findall(REGION_NAMED, message or "", re.I):
        name = " ".join(name.split())
        if _words(name) not in [_words(x) for x in found]:
            found.append(name)
    if not found:
        raise SystemExit("Please name the region the capacity recommendations are for. %s" % NOTHING_READ)
    if len(found) > 1 or _words(found[0]) in (ALL_REGIONS, "all", "every region", "any"):
        raise SystemExit("The message must name one region, and it names %s. %s" % (" and ".join(found), NOTHING_READ))
    return found[0]


def find_day(message):
    """The day of the list, as 2026-11-28, or "" for the operator's own date: the first day written as 28 Nov 2026 or as
    2026-11-28, in the form's fields or after the region in the message. Words after the region and "for" that are not a
    day stop the run before any read."""
    words = form_words(message)
    text = words if words is not None else " ".join(str(message or "").split())
    day = re.search(DATE, text)
    if day:
        return _iso(day.group(0))
    named = re.search(REGION_NAMED, text, re.I)
    # The words after the region and "for", up to the full stop. The canvas may put the form's region after that stop.
    rest = re.match(r"\s*for\s+([^.?!]*)", text[named.end():] if named else "", re.I)
    if words is None and rest and rest.group(1).strip(" .?!"):
        raise SystemExit("The day the message gives, %s, could not be read as a date. %s" % (rest.group(1).strip(" .?!"), NOTHING_READ))
    return ""


def find_the_list(message):
    """The arguments of the read: the region the message names and the day of the list ("" for the operator's own date)."""
    day = find_day(message)
    return {"region": find_region(message), "day": day}


def _asked(asked):
    """What step 2 found, as the region and the day. It arrives as the JSON text step 2 printed, or as a region alone."""
    if isinstance(asked, dict):
        return _plain(asked.get("region")), _plain(asked.get("day"))
    text = _plain(asked)
    if text.startswith("{"):
        found = json.loads(text)
        return _plain(found.get("region")), _plain(found.get("day"))
    return text, ""


def _outage_equipment(peak):
    """The id of the equipment the outage of a peak's hour was on, as the system's sentence on the peak names it."""
    said = re.search(r"\boutage %s on (RES-\d{4})\b" % re.escape(peak["outage_id"]), peak.get("sentence") or "")
    return said.group(1) if said else None


def checked_read(listing, asked=""):
    """The read of the region's links as a Python value, or a stop. A region the system does not hold stops with the
    three sentences the instructions set. Otherwise the read must be the region asked for, hold every part the reply
    is written from, and agree with itself."""
    listing = _loaded(listing)
    asked, day = _asked(asked)
    if not isinstance(listing, dict) or not isinstance(listing.get("items"), list):
        raise SystemExit("The links of the region were not read. %s" % NOTHING)
    sentence = _plain(listing.get("sentence"))
    if not listing["items"] and sentence.startswith(NO_REGION):
        regions = re.search(r"Its regions are (.+?)\. No link was listed\.", sentence)
        if not regions:
            raise SystemExit("The performance system holds no region named %s, and its answer does not list its regions. %s"
                             % (_plain(asked or listing.get("region")), NOTHING))
        raise SystemExit("The performance system holds no region named %s. The operator's regions are %s. %s"
                         % (_plain(asked or listing.get("region")), regions.group(1), NOTHING))
    if listing.get("list_held_for_the_day") is False:
        raise SystemExit("%s %s" % (_sentence(sentence), NO_LIST))
    if day and _plain(listing.get("day")) != day:
        raise SystemExit("The message asks for the list of %s and the links read are of %s. %s" % (day, _plain(listing.get("day")) or "no day", NOTHING))
    region = _plain(listing.get("region"))
    if _words(region) == ALL_REGIONS:
        raise SystemExit("The read lists the links of every region and not of one region. %s" % NOTHING)
    if asked and _words(region) != _words(asked):
        raise SystemExit("The message names the region %s and the links read are of %s. %s" % (_plain(asked), region or "no region", NOTHING))
    missing = [key for key in READ_KEYS if key not in listing]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the recommendations cannot be written from it. %s"
                         % (region, ", ".join(missing), NOTHING))
    items = listing["items"]
    if not items or listing["count"] != len(items):
        raise SystemExit("The read of %s gives %s links and lists %d. %s" % (region, listing["count"], len(items), NOTHING))
    faults = []
    ids = []
    for n, item in enumerate(items, start=1):
        lacks = [key for key in ITEM_KEYS if key not in item] if isinstance(item, dict) else list(ITEM_KEYS)
        lacks += [key for key in MEASURE_KEYS if key not in (item.get("measures_worked_out") or {})] if not lacks else []
        if lacks:
            faults.append("link %d of the list does not hold %s" % (n, ", ".join(lacks)))
            continue
        link, m = item["resource_id"], item["measures_worked_out"]
        ids.append(link)
        if not re.fullmatch(r"RES-\d{4}", str(link)):
            faults.append("%s is not a link id" % link)
        if _words(item["region"]) != _words(region):
            faults.append("%s is a link of %s" % (link, item["region"]))
        standing = m["standing_worked_out"]
        if standing not in STANDINGS:
            faults.append('%s has the standing "%s", which is not one of: %s' % (link, standing, ", ".join(STANDINGS)))
        elif (standing == UNTOLD) != (m["busy_hour_average_percent"] is None):
            faults.append("%s has the standing %s and %s busy-hour average" % (link, standing, "a" if standing == UNTOLD else "no"))
        elif standing == UNTOLD and not m["cannot_be_told_reason"]:
            faults.append("%s cannot be told and the read gives no reason" % link)
        elif standing == HEADING and not (isinstance(m["growth_points_per_week"], (int, float)) and isinstance(m["weeks_until_threshold"], int)):
            faults.append("%s is heading for congestion and the read gives no growth or no number of weeks" % link)
        elif standing != UNTOLD and not _plain(m["standing_sentence"]):
            faults.append("%s has no sentence on its standing" % link)
        peak = m["peak"] or {}
        if standing != UNTOLD and peak.get("outage_id") and not _outage_equipment(peak):
            faults.append("the peak of %s is inside outage %s and the read does not say what equipment it was on" % (link, peak["outage_id"]))
        if item["other_path"] and not _plain(item["other_path_sentence"]):
            faults.append("%s has another path and no sentence on it" % link)
    if len(ids) != len(set(ids)):
        faults.append("a link is listed twice")
    at_risk = {i["resource_id"] for i in items if isinstance(i, dict) and (i.get("measures_worked_out") or {}).get("standing_worked_out") in (OVER, HEADING)}
    untold = {i["resource_id"] for i in items if isinstance(i, dict) and (i.get("measures_worked_out") or {}).get("standing_worked_out") == UNTOLD}
    if set(listing["links_at_risk"]) != at_risk:
        faults.append("the links at risk, %s, are not the links whose standing is over or heading" % (", ".join(listing["links_at_risk"]) or "none"))
    if set(listing["links_that_cannot_be_told"]) != untold:
        faults.append("the links that cannot be told, %s, are not the links whose standing cannot be told"
                      % (", ".join(listing["links_that_cannot_be_told"]) or "none"))
    if not sentence:
        faults.append("the read has no sentence on the region")
    if faults:
        raise SystemExit("The read of %s was not accepted: %s. %s" % (region, "; ".join(faults), NOTHING))
    return listing


def recommendation(item):
    """What the row recommends, from the link's standing, by the rules of the instructions."""
    m, other = item["measures_worked_out"], item["other_path"]
    standing = m["standing_worked_out"]
    if standing == OVER:
        has_room = bool(other) and other.get("standing_worked_out") == WITHIN and (other.get("room_points") or 0) > 0
        first = "Move part of the traffic to %s." % other["resource_id"] if has_room else "A capacity change."
        return " ".join([first, _sentence(m["standing_sentence"]), _sentence(item["other_path_sentence"]), ENGINEER])
    if standing == HEADING:
        parts = ["A capacity change.", _sentence(m["standing_sentence"])]
        if other:
            parts.append(_sentence(item["other_path_sentence"]))
            growth = other.get("growth_points_per_week")
            if isinstance(growth, (int, float)) and growth > 0:
                weeks = other.get("weeks_until_threshold")
                parts.append("The other path is rising too: %s points a week%s." % (
                    figure(growth), ", %d weeks to its own threshold" % weeks if isinstance(weeks, int) else ""))
        return " ".join(parts)
    if standing == WITHIN:
        parts = ["No action needed."]
        if EXACTLY_ON in _plain(m["standing_sentence"]):
            parts.append(_sentence(m["standing_sentence"]))
        peak = m["peak"] or {}
        if peak.get("outage_id"):
            parts.append("One peak of %s percent in the hour from %s is inside outage %s on %s, as recorded, and is left out of the busy-hour average."
                         % (figure(peak["utilisation_percent"]), when(peak["hour"]), peak["outage_id"], _outage_equipment(peak)))
        return " ".join(parts)
    return "No recommendation: readings are absent and nothing is estimated. %s" % _sentence(m["cannot_be_told_reason"])


def _trend(m):
    if m["growth_points_per_week"] is None:
        return "-"
    weeks = m["weeks_until_threshold"]
    return "%s points a week; %s" % (figure(m["growth_points_per_week"]),
                                     "%d weeks to the threshold" % weeks if isinstance(weeks, int) else "no number of weeks given")


def _readings(m):
    """The figures behind a row, as the system gave them. Empty for a link that cannot be told."""
    if m["standing_worked_out"] == UNTOLD:
        return ""
    parts = ["busy-hour average %s percent" % figure(m["busy_hour_average_percent"]),
             "growth %s points a week" % figure(m["growth_points_per_week"])]
    if isinstance(m["weeks_until_threshold"], int):
        parts.append("%d weeks to the threshold" % m["weeks_until_threshold"])
    peak = m["peak"] or {}
    if peak.get("utilisation_percent") is not None:
        parts.append("peak %s percent in the hour from %s" % (figure(peak["utilisation_percent"]), when(peak["hour"])))
    return "; ".join(parts)


def table_rows(listing):
    """One row for each link of the region, in the order of the list."""
    out = []
    for item in listing["items"]:
        m = item["measures_worked_out"]
        average = m["busy_hour_average_percent"]
        out.append({"link": item["resource_id"], "name": _plain(item["name"]),
                    "average": "-" if average is None else "%s percent" % figure(average), "trend": _trend(m),
                    "recommendation": _plain(recommendation(item)), "mark": m["standing_worked_out"], "readings": _readings(m)})
    return out


def _in_a_few_words(item):
    if item["measures_worked_out"]["standing_worked_out"] == UNTOLD:
        return "readings absent, nothing estimated"
    first = recommendation(item).split(". ")[0].rstrip(".")
    return first[:1].lower() + first[1:]


def proposal(rows):
    """The next step the proposal names: the first of PROPOSALS whose mark a row holds, or nothing to act on."""
    marks = [r["mark"] for r in rows]
    return next((words for mark, words in PROPOSALS if mark in marks), NOTHING_TO_ACT)


def summary_lines(listing):
    """The lines under the heading Summary, without the line that says whether the draft was saved."""
    region = _plain(listing["region"])
    named = ["%s, %s" % (item["resource_id"], _in_a_few_words(item)) for item in listing["items"]
             if item["measures_worked_out"]["standing_worked_out"] in (OVER, HEADING, UNTOLD)]
    third = "Recommended: %s." % "; ".join(named) if named else "Nothing is recommended: no link of the region is at risk."
    return ["Capacity recommendations for the %s region." % region, _sentence(listing["sentence"]), third, DECIDES]


def save_body(listing, asked=""):
    """Check the read, then build the body of save_capacity_recommendation: the region, the summary, one row for each
    link and the proposal."""
    listing = checked_read(listing, asked)
    rows = [{"link": r["link"], "mark": r["mark"], "recommendation": r["recommendation"], "readings": r["readings"]}
            for r in table_rows(listing)]
    return {"region": _plain(listing["region"]), "summary": "\n".join(summary_lines(listing)), "rows": rows,
            "proposal": proposal(rows), "drafted_by": AUTHOR}


def render_reply(listing, saved, asked=""):
    """The reply in the shape the instructions set, written only when the system says the draft that was checked was saved."""
    listing, saved = checked_read(listing, asked), _loaded(saved)
    body = save_body(listing, asked)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The performance system did not say that the draft for %s was saved. No reply was written." % body["region"])
    noted = draft.get("added_by_the_operator") or {}
    if any(draft.get(k) != v for k, v in body.items()) or noted.get("marks_that_differ") or noted.get("links_outside_the_region"):
        raise SystemExit("The saved draft for %s, version %s, does not hold the recommendations that were checked. No reply was written. "
                         "Read the saved capacity recommendations for the region before relying on any of them." % (body["region"], draft["version"]))
    out = ["Summary"] + summary_lines(listing) + [
        "Saved: the draft capacity recommendations were saved as version %s." % draft["version"],
        "", "Draft capacity recommendations. For the capacity planning team. Not issued.", "",
        "| # | Link | Busy-hour average | Trend | Recommendation | Mark |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s %s | %s | %s | %s | %s |" % (n, r["link"], r["name"], r["average"], r["trend"], r["recommendation"], r["mark"])
            for n, r in enumerate(table_rows(listing), start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py links.json "the region"     prints the body of the save
    # python step.py "a message that names the Tallowby region"   prints the region
    if len(sys.argv) == 3 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2]), indent=1))
    else:
        print(json.dumps(find_the_list(" ".join(sys.argv[1:]))))

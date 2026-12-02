"""Roster Check, the code steps of the workflow. Plain Python, standard library only.

The people system gives the roster with every shift and the rules with their limits, but it does not say which rule a
shift breaks: that is worked out here, from the shift times and the limits the rules give. A roster holds no free text
written by a person, so the workflow has no model step, and code writes every row of the reply.

find_roster(message, rosters)       the one roster the message names, by its id or by its site, or a stop
check_roster(roster, rules)         every breach of WT-1 to WT-8 and SR-1 to SR-3, with the five fields the save takes
save_body(roster, rules, asked)     the body of save_roster_check: breaches, summary, author
render_reply(roster, rules, saved)  the reply, in the shape the agent's instructions set

rosters is what list_draft_rosters returns, roster what get_draft_roster returns, rules what get_working_time_rules
returns (the limits are read from there) and saved what save_roster_check returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.

Rules as Working Time and Staffing Rules version 1.2 states them. A figure exactly on a limit keeps the rule.
"""
import json
import re
from datetime import date

ROSTER_ID = r"\bRS-\d{6}-[RS]\d{3}\b"
SITE_ID = r"\b[RS]-\d{3}\b"
AUTHOR = "Roster Check (workflow form)"
NOTHING = "No check was written and nothing was saved."
NOT_MINE = r"\b(fix|move|moved|swap|swapped|publish|published|allocate|assign|give|put|cover|shorten|add|change|remove|delete)\b"
CANNOT = ("Cannot change a roster, allocate a shift or judge a colleague. The manager who owns the roster changes it and "
          "publishes it.")
HEADING = "Breaches. For the manager who owns the roster."
NO_BREACH = "No breach. The roster keeps every rule."
LAST_LINE = "This check lists breaches. The manager who owns the roster changes it."

# The limits. Each is read from get_working_time_rules where the rules give it as a figure ("limit").
# Two are given only in the words of a rule, so they stay here: a break is due on a shift longer than 6 hours (WT-4),
# and a young worker's shift starts no earlier than 06:00 (WT-7). The figures below are used when no rules are passed.
DEFAULT_LIMITS = {"WT-1": 10, "WT-2": 11, "WT-3": 48, "WT-4": 30, "WT-5": 8, "WT-6": 40, "WT-7": "22:00", "SR-2": 2}
BREAK_AFTER_HOURS = 6         # WT-4, in the words of the rule only
YOUNG_EARLIEST = 6 * 60       # WT-7, in the words of the rule only
DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
RULE_ORDER = ["WT-1", "WT-2", "WT-3", "WT-4", "WT-5", "WT-6", "WT-7", "WT-8", "SR-1", "SR-2", "SR-3"]


def _mins(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def _hhmm(m):
    return "%02d:%02d" % (m // 60, m % 60)


def _hours(mins):
    h, m = divmod(mins, 60)
    if m == 0:
        return "%d hours" % h
    return "%d hours %d minutes" % (h, m)


def _length(shift):
    """Minutes from the start of a shift to its end. A shift that ends on the next day (end not after start) runs past midnight."""
    length = _mins(shift["end"]) - _mins(shift["start"])
    return length + 1440 if length <= 0 else length


def _uncovered(shifts, opens, closes):
    """The stretches between opens and closes that no shift in the list covers, as (start, end) in minutes."""
    spans = sorted((max(_mins(s["start"]), opens), min(_mins(s["end"]), closes)) for s in shifts)
    gaps, reached = [], opens
    for start, end in spans:
        if end <= start:
            continue
        if start > reached:
            gaps.append((reached, start))
        reached = max(reached, end)
    if reached < closes:
        gaps.append((reached, closes))
    return gaps


def check_roster(roster, rules=None):
    lim = dict(DEFAULT_LIMITS)
    for r in (rules or {}).get("rules", []):
        if r.get("rule") in lim and r.get("limit") is not None:
            lim[r["rule"]] = r["limit"]
    MAX_SHIFT_HOURS, MIN_REST_MINUTES, MAX_WEEK_HOURS = lim["WT-1"], lim["WT-2"] * 60, lim["WT-3"]
    BREAK_MINUTES, YOUNG_MAX_SHIFT_HOURS, YOUNG_MAX_WEEK_HOURS = lim["WT-4"], lim["WT-5"], lim["WT-6"]
    YOUNG_LATEST, MIN_TO_OPEN_AND_CLOSE = _mins(lim["WT-7"]), lim["SR-2"]
    people = {c["colleague_id"]: c for c in roster["colleagues"]}
    opens, closes = _mins(roster["opens"]), _mins(roster["closes"])
    out = []

    def add(rule, colleague="", shift="", day="", what=""):
        out.append({"rule": rule, "colleague_id": colleague, "shift_id": shift, "day": day, "what_the_roster_shows": what})

    for cid in sorted(people):
        person = people[cid]
        young = person.get("age_band") == "young_worker"
        own = sorted((s for s in roster["shifts"] if s["colleague_id"] == cid), key=lambda s: (s["date"], s["start"]))
        week = 0
        for s in own:
            length = _length(s)
            week += length
            span = "%s, %s to %s" % (s["day"].capitalize(), s["start"], s["end"])
            if length > MAX_SHIFT_HOURS * 60:
                add("WT-1", cid, s["shift_id"], s["day"], "A shift of %s (%s). The rule allows %d hours." % (_hours(length), span, MAX_SHIFT_HOURS))
            if length > BREAK_AFTER_HOURS * 60 and s.get("break_minutes", 0) < BREAK_MINUTES:
                add("WT-4", cid, s["shift_id"], s["day"], "A shift of %s (%s) with a break of %d minutes. A shift longer than %d hours has a break of at least %d minutes."
                    % (_hours(length), span, s.get("break_minutes", 0), BREAK_AFTER_HOURS, BREAK_MINUTES))
            if young and length > YOUNG_MAX_SHIFT_HOURS * 60:
                add("WT-5", cid, s["shift_id"], s["day"], "A young worker's shift of %s (%s). The rule allows %d hours." % (_hours(length), span, YOUNG_MAX_SHIFT_HOURS))
            if young and (_mins(s["start"]) < YOUNG_EARLIEST or _mins(s["end"]) > YOUNG_LATEST):
                add("WT-7", cid, s["shift_id"], s["day"], "A young worker's shift runs %s. No shift of a young worker starts before %s or ends after %s."
                    % (span, _hhmm(YOUNG_EARLIEST), _hhmm(YOUNG_LATEST)))
        for before, after in zip(own, own[1:]):
            days = (date.fromisoformat(after["date"]) - date.fromisoformat(before["date"])).days
            rest = days * 1440 + _mins(after["start"]) - (_mins(before["start"]) + _length(before))
            if rest < MIN_REST_MINUTES:
                add("WT-2", cid, after["shift_id"], after["day"], "%s of rest: the shift on %s ends at %s and the shift on %s starts at %s. The rule asks for %d hours."
                    % (_hours(rest), before["day"].capitalize(), before["end"], after["day"].capitalize(), after["start"], MIN_REST_MINUTES // 60))
        if week > MAX_WEEK_HOURS * 60:
            add("WT-3", cid, "", "", "%s rostered in the week. The rule allows %d." % (_hours(week), MAX_WEEK_HOURS))
        if young and week > YOUNG_MAX_WEEK_HOURS * 60:
            add("WT-6", cid, "", "", "A young worker with %s rostered in the week. The rule allows %d." % (_hours(week), YOUNG_MAX_WEEK_HOURS))
        if len({s["day"] for s in own}) >= 7:
            add("WT-8", cid, "", "", "A shift on every day of the week. The rule asks for one day with no shift.")

    for day in DAYS:
        today = [s for s in roster["shifts"] if s["day"] == day]
        for a, b in _uncovered([s for s in today if s["role"] == "shift_manager"], opens, closes):
            add("SR-1", "", "", day, "No shift manager on shift from %s to %s on %s." % (_hhmm(a), _hhmm(b), day.capitalize()))
        for a, b in _uncovered([s for s in today if people[s["colleague_id"]].get("first_aider")], opens, closes):
            add("SR-3", "", "", day, "No first aider on shift from %s to %s on %s." % (_hhmm(a), _hhmm(b), day.capitalize()))
        at_open = [s for s in today if _mins(s["start"]) <= opens < _mins(s["end"])]
        at_close = [s for s in today if _mins(s["start"]) < closes <= _mins(s["end"])]
        for label, at, there in (("opening", opens, at_open), ("closing", closes, at_close)):
            if len(there) < MIN_TO_OPEN_AND_CLOSE:
                lone = there[0] if len(there) == 1 else None
                who = "only %s (shift %s) is" % (lone["colleague_id"], lone["shift_id"]) if lone else "nobody is"
                add("SR-2", lone["colleague_id"] if lone else "", lone["shift_id"] if lone else "", day,
                    "On %s %s on shift at the %s time, %s. The rule asks for %d." % (day.capitalize(), who, label, _hhmm(at), MIN_TO_OPEN_AND_CLOSE))

    out.sort(key=lambda b: (RULE_ORDER.index(b["rule"]), b["colleague_id"], DAYS.index(b["day"]) if b["day"] else -1))
    n = len(out)
    summary = "No breach. The roster keeps every rule." if n == 0 else "%d breach%s of the rules: %s." % (n, "" if n == 1 else "es", ", ".join(b["rule"] for b in out))
    return {"roster_id": roster["roster_id"], "site_id": roster["site_id"], "week_start": roster["week_start"], "week_end": roster["week_end"],
            "rules_document": roster.get("rules_document", ""), "breach_count": n, "breaches": out, "summary": summary}


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_roster(message, rosters):
    """The one roster the message names: by its roster id, or by its site id looked up in the list of rosters. The ids
    are taken by their patterns from anywhere in the text, so the bare id, a sentence, the builder's test form and the
    published form as JSON are all read alike. A message that asks to change, give out or publish a shift stops with
    the set sentences, and so does a message that names no roster, two rosters or a site with no roster."""
    text = " ".join(str(message or "").split())
    rows = (_loaded(rosters) or {}).get("items") or []
    if re.search(NOT_MINE, re.sub(ROSTER_ID + "|" + SITE_ID, " ", text), re.I):
        raise SystemExit("%s %s" % (CANNOT, NOTHING))
    named = set(re.findall(ROSTER_ID, text))
    for site in sorted(set(re.findall(SITE_ID, re.sub(ROSTER_ID, " ", text)))):
        held = [r["roster_id"] for r in rows if r.get("site_id") == site]
        if not held:
            raise SystemExit("The rostering records hold no roster for %s. %s" % (site, NOTHING))
        named |= set(held)
    if len(named) != 1:
        raise SystemExit("The message must name one roster by its number, such as RS-261130-R014, or one site, such as "
                         "R-014. It names %s. %s" % (", ".join(sorted(named)) if named else "none", NOTHING))
    return named.pop()


def checked_read(roster, asked=""):
    """The read of the roster, held to the roster asked for and to the parts the check is written from."""
    roster = _loaded(roster)
    if not isinstance(roster, dict) or not roster.get("roster_id"):
        raise SystemExit("The read of the roster did not come back as one roster. %s" % NOTHING)
    if asked and roster["roster_id"] != asked:
        raise SystemExit("The message names %s and the roster that was read is %s. %s" % (asked, roster["roster_id"], NOTHING))
    missing = [k for k in ("site_id", "site_name", "town", "week_start", "week_end", "opens", "closes", "colleagues", "shifts")
               if k not in roster]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s"
                         % (roster["roster_id"], ", ".join(missing), NOTHING))
    return roster


def save_body(roster, rules, asked=""):
    """The fields of save_roster_check, each given to the Tool step as its own argument."""
    roster, rules = checked_read(roster, asked), _loaded(rules)
    if not isinstance(rules, dict) or not rules.get("rules"):
        raise SystemExit("The rules were not read. %s" % NOTHING)
    found = check_roster(roster, rules)
    return {"roster_id": roster["roster_id"], "breaches": found["breaches"], "summary": found["summary"], "drafted_by": AUTHOR}


def _rule_title(rules, rule):
    """WT-3 Maximum weekly hours: the rule's number with its title, as the rules write them."""
    titles = {r["rule"]: r["title"] for r in rules.get("rules", [])}
    return _plain("%s %s" % (rule, titles.get(rule, "")))


def render_reply(roster, rules, saved):
    """The reply in the shape the instructions set, written only when the system says the check that was built was saved."""
    roster, rules, saved = _loaded(roster), _loaded(rules), _loaded(saved)
    body = save_body(roster, rules)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = _plain(saved.get("detail") or saved.get("message") or "") if isinstance(saved, dict) else ""
        raise SystemExit("The rostering records did not say that the check of %s was saved. No reply was written. %s"
                         % (roster["roster_id"], said))
    if draft.get("breaches") != body["breaches"] or draft.get("summary") != body["summary"] or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was built. No reply was written. "
                         "Read the checks on the roster before relying on any of them." % (roster["roster_id"], draft["version"]))
    out = ["Roster %s" % roster["roster_id"],
           "Site %s, %s, %s" % (roster["site_id"], roster["site_name"], roster["town"]),
           "Week %s to %s" % (roster["week_start"], roster["week_end"]),
           "Rules: %s, version %s" % (rules.get("document", ""), rules.get("version", "")),
           "%d colleagues and %d shifts" % (len(roster["colleagues"]), len(roster["shifts"])),
           "", HEADING, ""]
    if body["breaches"]:
        out += ["| # | Rule | Colleague | Shift | Day | What the roster shows |", "|---|---|---|---|---|---|"]
        out += ["| %d | %s | %s | %s | %s | %s |" % (n, _rule_title(rules, b["rule"]), b["colleague_id"] or "-",
                                                    b["shift_id"] or "-", b["day"].capitalize() or "-",
                                                    _plain(b["what_the_roster_shows"]))
                for n, b in enumerate(body["breaches"], start=1)]
    else:
        out.append(NO_BREACH)
    out += ["", "Changes", "For the manager who owns the roster to make.", "",
            "Draft: version %s of the check is saved on roster %s. No shift was changed." % (draft["version"], roster["roster_id"]),
            LAST_LINE]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py roster.json [rules.json]     prints the breaches
    import sys
    rules = json.load(open(sys.argv[2], encoding="utf-8")) if len(sys.argv) > 2 else None
    print(json.dumps(check_roster(json.load(open(sys.argv[1], encoding="utf-8")), rules), indent=1))

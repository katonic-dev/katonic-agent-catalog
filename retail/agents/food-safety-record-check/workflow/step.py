"""Food Safety Record Check, the code steps of the workflow. Plain Python, standard library only.

The food safety system gives the plan with every limit as figures, each with the columns of the logs it applies to, and
a restaurant's month of records: one row a day with a column for each check, and one row for each delivery. It does
not say which reading is outside a limit: that is worked out here, column by column and day by day. The records hold
no free text that must be judged (a blank sign-off is a missing entry, MISSED a check not made), so the workflow has no
model step, and code writes every row of the reply.

find_case(message, plan, today)        the restaurant and the period the message names, as JSON text, or a stop
check(plan, records, review)           every row of the findings, each with its readings, its mark and its note
save_body(asked, plan, site, records, review)          the body of save_record_check
render_reply(asked, plan, site, records, review, saved)   the reply, in the shape the agent's instructions set

plan is what get_food_safety_plan returns, site what get_site returns, records what get_food_safety_records returns,
review what get_record_review returns and saved what save_record_check returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.

As the Food Safety Plan version 5.0 states it. A reading equal to a limit is inside it. Three or more readings
outside the limit on the same piece of equipment in the month are a repeated deviation (section 6.2); a check not
made and a day with no signed entry are deviations under 6.1 and are not counted there. Every limit and the repeat
count are read from the plan. The sections that make a missing daily entry a deviation (5.3), that refuse a delivery
outside its limit (4.3) and that set the corrective action (6.1) are given only in words, so they stand in the code,
and the code stops if the plan does not hold them.
"""
import json
import re
from datetime import date

SITE_ID = r"\bR-\d{3}\b"
AUTHOR = "Food Safety Record Check (workflow form)"
NOTHING = "No findings were written and nothing was saved."
MONTH_NAMES = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
LAST_MONTH = r"\b(last|previous)\s+(complete\s+|full\s+)?month\b"
NOT_MINE = (r"\b(sign|signed|signing|signature|approve|approved|request|requested|safe|unsafe|throw|thrown|discard|"
            r"discarded|close|closed)\b")
CANNOT = ("Cannot sign a review, request or record a corrective action, or judge whether food was safe. The restaurant "
          "manager and the food safety lead decide.")
# What each column of the logs is: the unit or check, as a key, and the time of day, in words.
UNIT_NAMES = {"walk_in_chiller": "Walk-in chiller", "make_line_chiller": "Make-line chiller", "freezer": "Freezer",
              "hot_holding": "Hot holding cabinet", "chicken_core": "Cooked chicken, core temperature",
              "chilled_item": "Chilled delivery", "frozen_item": "Frozen delivery",
              "daily_cleaning_signed_by": "Daily cleaning schedule"}
EQUIPMENT = ("walk_in_chiller", "make_line_chiller", "freezer", "hot_holding")   # the repeat rule counts these only
DELIVERIES = ("chilled_item", "frozen_item")
MISSING_ENTRY_SECTION = "5.3"   # a day with no signed daily entry is a deviation: in the plan's words only
REFUSE_SECTION = "4.3"          # an item outside its limit is refused: in the plan's words only
ACTION_SECTION = "6.1"          # every deviation is given a corrective action: in the plan's words only
MARK_WORDS = {"repeated_deviation": "repeated deviation", "outside_limit": "outside the limit", "missing_entry": "missing entry",
              "missed_check": "missed check", "within_plan": "within the plan"}
STATUS_WORDS = {"not_reviewed": "not reviewed", "corrective_actions_requested": "corrective actions requested",
                "signed": "signed"}
HEADING = "Draft findings. For review by the food safety lead. Not signed."
COUNTS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _clause(plan, ref):
    for s in plan.get("sections", []):
        for c in s.get("clauses", []):
            if c.get("ref") == ref:
                return c.get("text", "")
    return ""


def find_case(message, plan, today=""):
    """The one restaurant and the one period the message names, as JSON text: {"site_id": "R-014", "period": "2026-10"}.
    A period is read as 2026-10, as October 2026, or as the words last month (the month before today). The restaurant
    and the period are taken by their patterns from anywhere in the text, so the bare value, a sentence, the builder's
    test form, the published form as JSON and the message of the records' arrival are all read alike. A message that
    asks to sign, to request a corrective action or to judge food stops with the set sentences and the plan's section
    7.1, and so do no period, two periods, no restaurant and two restaurants."""
    text = " ".join(str(message or "").split())
    if re.search(NOT_MINE, text, re.I):
        said = _clause(_loaded(plan) or {}, "7.1")
        raise SystemExit("%s%s %s" % (CANNOT, " Section 7.1 of the plan: %s" % said if said else "", NOTHING))
    found = set("%s-%s" % (y, m) for y, m in re.findall(r"\b(20\d\d)-(0[1-9]|1[0-2])\b", text))
    for name, year in re.findall(r"\b(" + "|".join(MONTH_NAMES) + r")\s+(20\d\d)\b", text, re.I):
        found.add("%s-%02d" % (year, MONTH_NAMES.index(name.lower()) + 1))
    if re.search(LAST_MONTH, text, re.I) and today:
        day = date.fromisoformat(str(today)[:10])
        found.add("%d-%02d" % (day.year - 1, 12) if day.month == 1 else "%d-%02d" % (day.year, day.month - 1))
    if len(found) != 1:
        raise SystemExit("Which period should be checked? Name it as year and month, for example 2026-10. The message names "
                         "%s. %s" % (", ".join(sorted(found)) if found else "none", NOTHING))
    sites = sorted(set(re.findall(SITE_ID, text)))
    if len(sites) != 1:
        raise SystemExit("The message must name one restaurant by its number, such as R-014. It names %s. %s"
                         % (", ".join(sites) if sites else "none", NOTHING))
    return json.dumps({"site_id": sites[0], "period": found.pop()})


def _column(name):
    """A column of the logs as (unit key, time of day in words)."""
    for pattern, time in ((r"^(.*)_opening_c$", "opening"), (r"^(.*)_afternoon_c$", "afternoon"),
                          (r"^(.*)_first_batch_am_c$", "first batch, morning"), (r"^(.*)_first_batch_pm_c$", "first batch, afternoon")):
        m = re.match(pattern, name)
        if m:
            return m.group(1), time
    m = re.match(r"^(.*)_(\d\d)h_c$", name)
    if m:
        return m.group(1), "%s:00" % m.group(2)
    m = re.match(r"^(.*)_c$", name)
    if m:
        return m.group(1), ""
    return name, ""


def _value(v):
    return "%.1f" % float(v)


def _count(n):
    return COUNTS[n] if n < len(COUNTS) else str(n)


def _when(r):
    return "%s on %s%s" % (r["value_text"], r["date"], " (%s)" % r["time"] if r["time"] else "")


def check(plan, records, review=None):
    """Every row of the findings, in the order of the plan's limits: for each unit or check with a deviation, a row of
    the readings outside its limit and a row of its missed checks; then the row of all other checks."""
    plan, records, review = _loaded(plan), _loaded(records), _loaded(review) or {}
    for ref in (MISSING_ENTRY_SECTION, REFUSE_SECTION, ACTION_SECTION):
        if not _clause(plan, ref):
            raise SystemExit("The food safety plan has no section %s, which this check cites. %s" % (ref, NOTHING))
    repeat = plan["repeat_rule"]
    least, repeat_ref, deviation_ref = int(repeat["minimum_readings"]), repeat["section"], plan["deviation"]["section"]
    actions = review.get("corrective_actions") or []
    rows, quiet, unheld = [], [], []

    def lead(unit, words):
        done = [a for a in actions if a.get("unit_or_check") == UNIT_NAMES[unit]]
        if done:
            words += " A corrective action is recorded: %s." % ", ".join("%s on %s" % (a["action_id"], a["done_on"]) for a in done)
        return words

    for limit in plan["limits"]:
        columns = limit.get("log_columns") or []
        if not columns:
            unheld.append("%s (%s) is not held in these records" % (limit["unit_or_check"], limit["ref"]))
            continue
        units = []
        for col in columns:
            unit, time = _column(col)
            if unit not in UNIT_NAMES:
                raise SystemExit("The plan names the column %s, which this check does not know. %s" % (col, NOTHING))
            if unit not in [u for u, _ in units]:
                units.append((unit, []))
            [cols for u, cols in units if u == unit][0].append((col, time))
        for unit, cols in units:
            log = records["delivery_log"] if unit in DELIVERIES else records["temperature_log"]
            out, missed = [], []
            for day in log:
                for col, time in cols:
                    v = day.get(col)
                    if unit == "daily_cleaning_signed_by":
                        if not str(v or "").strip():
                            missed.append({"date": day["date"], "time": "", "value": None, "note": "no signed entry"})
                        continue
                    if v is None or str(v).strip().upper() == "MISSED" or str(v).strip() == "":
                        missed.append({"date": day["date"], "time": time, "value": None, "note": "MISSED"})
                        continue
                    low, high = limit.get("minimum"), limit.get("maximum")
                    side = "below" if low is not None and float(v) < float(low) else "above" if high is not None and float(v) > float(high) else ""
                    if side:
                        note = ""
                        if unit in DELIVERIES:
                            note = "recorded as %s" % day.get("outcome", "")
                        out.append({"date": day["date"], "time": time, "value": float(v), "note": note, "side": side,
                                    "value_text": _value(v), "bound": _value(low if side == "below" else high)})
            name = UNIT_NAMES[unit]
            if unit == "daily_cleaning_signed_by":
                if missed:
                    rows.append({"unit": unit, "unit_or_check": name, "refs": [limit["ref"], MISSING_ENTRY_SECTION],
                                 "plan_section": limit["ref"], "limit": limit["limit"], "readings": missed, "mark": "missing_entry",
                                 "shows": "%s day%s with no signed daily cleaning entry." % (_count(len(missed)).capitalize(), "" if len(missed) == 1 else "s"),
                                 "lead": lead(unit, "A corrective action for each day, under section %s." % ACTION_SECTION)})
                else:
                    quiet.append("%s (%s)" % (name, limit["ref"]))
                continue
            if out:
                repeated = unit in EQUIPMENT and len(out) >= least
                accepted = [r for r in out if unit in DELIVERIES and r["note"] == "recorded as accepted"]
                shows = "%s reading%s %s %s °C: %s." % (
                    _count(len(out)).capitalize(), "" if len(out) == 1 else "s", out[0]["side"], out[0]["bound"],
                    "; ".join(_when(r) for r in out))
                if unit in DELIVERIES:
                    shows = "%s delivery item%s outside the limit: %s." % (
                        _count(len(out)).capitalize(), "" if len(out) == 1 else "s",
                        "; ".join("%s °C on %s, %s" % (r["value_text"], r["date"], r["note"]) for r in out))
                if repeated:
                    words = ("%s readings outside the limit on this unit: the food safety lead decides whether the unit stays "
                             "in use, under section %s. A corrective action for each reading, under section %s."
                             % (_count(len(out)).capitalize(), repeat_ref, ACTION_SECTION))
                elif accepted:
                    words = ("The plan requires an item outside its limit to be refused, under section %s, and this was "
                             "recorded as accepted. A corrective action, under section %s." % (REFUSE_SECTION, ACTION_SECTION))
                else:
                    words = "A corrective action for each reading, under section %s." % ACTION_SECTION
                rows.append({"unit": unit, "unit_or_check": name, "refs": [limit["ref"]] + ([repeat_ref] if repeated else [])
                             + ([REFUSE_SECTION] if accepted else []), "plan_section": limit["ref"], "limit": limit["limit"],
                             "readings": [{k: r[k] for k in ("date", "time", "value", "note")} for r in out],
                             "mark": "repeated_deviation" if repeated else "outside_limit", "shows": shows, "lead": lead(unit, words)})
            if missed:
                rows.append({"unit": unit, "unit_or_check": name, "refs": [limit["ref"], deviation_ref], "plan_section": limit["ref"],
                             "limit": limit["limit"], "readings": missed, "mark": "missed_check",
                             "shows": "%s check%s recorded as MISSED: %s." % (
                                 _count(len(missed)).capitalize(), "" if len(missed) == 1 else "s",
                                 "; ".join("%s%s" % (r["date"], " (%s)" % r["time"] if r["time"] else "") for r in missed)),
                             "lead": lead(unit, "A corrective action for each check not made, under section %s. Missed checks "
                                                "are not counted under section %s." % (ACTION_SECTION, repeat_ref))})
            if not out and not missed:
                quiet.append("%s (%s)" % (name, limit["ref"]))
    rows.append({"unit": "", "unit_or_check": "All other checks", "refs": [], "plan_section": "", "limit": "",
                 "readings": [], "mark": "within_plan",
                 "shows": "Within the plan: %s.%s" % (", ".join(quiet) if quiet else "no other check",
                                                       " %s." % "; ".join(unheld) if unheld else ""),
                 "lead": "Nothing."})
    return rows


def _items(rows):
    """Each deviation that still needs a corrective action, as one item: a reading, a missed check or a missing day."""
    out = []
    for r in rows[:-1]:
        if "A corrective action is recorded" in r["lead"]:
            continue
        for x in r["readings"]:
            if r["mark"] == "missing_entry":
                out.append("%s, no signed entry on %s" % (r["unit_or_check"], x["date"]))
            elif r["mark"] == "missed_check":
                out.append("%s, check not made on %s%s" % (r["unit_or_check"], x["date"], " (%s)" % x["time"] if x["time"] else ""))
            else:
                out.append("%s, %s °C on %s%s" % (r["unit_or_check"], _value(x["value"]), x["date"], " (%s)" % x["time"] if x["time"] else ""))
    return out


def next_step(rows, plan):
    """The proposed next step, as the save takes it and as the last line says it."""
    repeat_ref = plan["repeat_rule"]["section"]
    repeated = [r["unit_or_check"] for r in rows if r["mark"] == "repeated_deviation"]
    listed = "; ".join("%d. %s" % (n, x) for n, x in enumerate(_items(rows), start=1))
    if repeated:
        return "refer_to_food_safety_lead", ("Proposed next step: refer to the food safety lead under section %s: %s; corrective "
                                             "actions still to be recorded: %s" % (repeat_ref, " and ".join(repeated), listed or "none"))
    if len(rows) > 1:
        return "ask_for_corrective_actions", "Proposed next step: ask the restaurant manager for corrective actions: %s" % listed
    return "sign_review", "Proposed next step: approve: no deviations, sign the monthly review"


def checked_reads(asked, plan, site, records, review):
    """The reads held to the restaurant and the period asked for."""
    asked, plan, site, records, review = (_loaded(asked), _loaded(plan), _loaded(site), _loaded(records), _loaded(review))
    if not isinstance(plan, dict) or not plan.get("limits") or not plan.get("repeat_rule"):
        raise SystemExit("The food safety plan was not read. %s" % NOTHING)
    if not isinstance(site, dict) or site.get("site_id") != asked["site_id"]:
        raise SystemExit("The restaurant that was read is not %s. %s" % (asked["site_id"], NOTHING))
    for name, read in (("records", records), ("review", review)):
        if not isinstance(read, dict) or read.get("site_id") != asked["site_id"] or read.get("period") != asked["period"]:
            raise SystemExit("The %s that were read are not those of %s for %s. %s" % (name, asked["site_id"], asked["period"], NOTHING))
    if not records.get("temperature_log"):
        raise SystemExit("The records of %s for %s hold no day. %s" % (asked["site_id"], asked["period"], NOTHING))
    return asked, plan, site, records, review


def _summary(site, records, review, plan):
    return ["Restaurant %s, %s, %s" % (site["site_id"], _plain(site.get("name")), _plain(site.get("town"))),
            "Period %s" % records["period"],
            "Review status: %s" % STATUS_WORDS.get(review.get("status"), review.get("status")),
            "%d days of records and %d deliveries" % (len(records["temperature_log"]), len(records.get("delivery_log") or [])),
            "Plan: %s, version %s" % (plan.get("title", ""), plan.get("version", ""))]


def save_body(asked, plan, site, records, review):
    """The fields of save_record_check, each given to the Tool step as its own argument."""
    asked, plan, site, records, review = checked_reads(asked, plan, site, records, review)
    rows = check(plan, records, review)
    step, _ = next_step(rows, plan)
    return {"site_id": asked["site_id"], "period": asked["period"],
            "rows": [{"unit_or_check": r["unit_or_check"], "plan_section": r["plan_section"] or ", ".join(
                         l["ref"] for l in plan["limits"]), "limit": r["limit"] or "As the plan sets each check.",
                      "readings": r["readings"], "mark": r["mark"], "note": _plain(r["shows"] + " " + r["lead"])} for r in rows],
            "proposed_next_step": step, "summary": ". ".join(_summary(site, records, review, plan)) + ".", "drafted_by": AUTHOR}


def render_reply(asked, plan, site, records, review, saved):
    """The reply in the shape the instructions set, written only when the system says the check that was built was saved."""
    asked, plan, site, records, review = checked_reads(asked, plan, site, records, review)
    saved = _loaded(saved)
    body = save_body(asked, plan, site, records, review)
    rows = check(plan, records, review)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = _plain(saved.get("detail") or saved.get("message") or "") if isinstance(saved, dict) else ""
        raise SystemExit("The food safety system did not say that the check of %s for %s was saved. No reply was written. %s"
                         % (asked["site_id"], asked["period"], said))
    if any(draft.get(k) != body[k] for k in ("rows", "proposed_next_step", "summary")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved check of %s for %s, version %s, does not hold the check that was built. No reply was written. "
                         "Read the checks of the review before relying on any of them." % (asked["site_id"], asked["period"], draft["version"]))
    _, last = next_step(rows, plan)
    out = ["Summary"] + _summary(site, records, review, plan) + ["", HEADING, "",
           "| # | Check | Plan reference and limit | What the records show | Dates | Mark | Food safety lead should check |",
           "|---|---|---|---|---|---|---|"]
    for n, r in enumerate(rows, start=1):
        if r["refs"]:
            ref = "%s: %s" % (" and ".join(r["refs"]), r["limit"])
        else:
            ref = "Plan sections %s, each with its limit" % ", ".join(l["ref"] for l in plan["limits"])
        dates = ", ".join(sorted({x["date"] for x in r["readings"]})) or "none"
        out.append("| %d | %s | %s | %s | %s | %s | %s |" % (n, r["unit_or_check"], _plain(ref), _plain(r["shows"]), dates,
                                                           MARK_WORDS[r["mark"]], _plain(r["lead"])))
    out += ["", "Draft: version %s of the record check is saved for %s, %s. Nothing was signed." % (
                draft["version"], asked["site_id"], asked["period"]),
            last]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py plan.json records.json      prints the rows of the findings
    import sys
    print(json.dumps(check(json.load(open(sys.argv[1], encoding="utf-8")), json.load(open(sys.argv[2], encoding="utf-8"))), indent=1))

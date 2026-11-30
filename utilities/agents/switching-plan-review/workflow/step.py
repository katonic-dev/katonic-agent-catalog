"""Switching Plan and Permit Review, the code steps of the workflow. Plain Python, standard library only.

The utility's outage system already does the whole of this job but the writing. One read of a switching plan gives the
plan as submitted, with its steps, its permit and its window, and under added_by_the_utility the window written out with
its length in minutes, the isolation points in the network model, the model's count of customers off, the usage points
registered for life support that are off supply, and one measure for each of the switching rules SR-1 to SR-8, each with
its standing, a sentence and the facts it turns on. So code writes every row of the review, the summary and the
proposal from those fields and sentences, and the workflow has no model step.

find_plan_id(message)          the one switching plan id in the message
checked_read(plan, asked_for)  holds the read to the plan asked for, to the eight rules and to its own facts, or stops
review_rows(plan)              one row for each rule, in the order of the rules
save_body(plan)                the body of save_switching_review: rows, proposal, summary, author
render_reply(plan, saved)      the reply, in the shape the agent's instructions set

plan is what get_switching_plan returns and saved what save_switching_review returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

PLAN_ID = r"\bSWP-\d{4}\b"
AUTHOR = "Switching Plan and Permit Review (workflow form)"
NOTHING = "Nothing was checked or saved."
RULES = ("SR-1", "SR-2", "SR-3", "SR-4", "SR-5", "SR-6", "SR-7", "SR-8")
MARKS = ("met", "not met", "not stated", "disagree", "rules silent")
TO_ANSWER = ("not met", "not stated", "disagree")
COMPLETE = "for the control engineer, complete"
BACK = "back to the planner"
NOT_COVERED = "for the control manager, the rules do not cover it"
READ_KEYS = ("id", "status", "service", "region", "work", "isolation_points", "window_start", "window_end", "outage_id", "steps",
             "permit", "customers_off_supply_in_the_plan", "author", "checked_by", "added_by_the_utility")
WORKED_KEYS = ("window_written_out", "window_minutes", "transformers_off_in_the_model", "customers_off_in_the_model",
               "life_support_usage_points_off_supply", "rule_measures", "rule_measures_sentence")
MODEL = "network model"
DECIDES = "The control engineer decides on the plan and issues the permit to work."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_plan_id(message):
    """The one switching plan id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(PLAN_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one switching plan by its id, for example SWP-8001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _measures(plan):
    return {m["rule_id"]: m for m in plan["added_by_the_utility"]["rule_measures"]}


def checked_read(plan, asked_for=""):
    """The read of the plan, held to the plan asked for, to one measure for each rule in order, and to its own facts."""
    plan = _loaded(plan)
    if not isinstance(plan, dict) or not plan.get("id"):
        raise SystemExit("The read of the switching plan did not come back as one plan. %s" % NOTHING)
    if asked_for and plan["id"] != asked_for:
        raise SystemExit("The message names %s and the plan that was read is %s. %s" % (asked_for, plan["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in plan] + [k for k in WORKED_KEYS if k not in (plan.get("added_by_the_utility") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (plan["id"], ", ".join(missing), NOTHING))
    worked = plan["added_by_the_utility"]
    given = [m.get("rule_id") for m in worked["rule_measures"]]
    if given != list(RULES):
        raise SystemExit("The read of %s measures %s, and the review needs SR-1 to SR-8, each once and in order. %s"
                         % (plan["id"], ", ".join(str(g) for g in given) or "no rule", NOTHING))
    faults = []
    for m in worked["rule_measures"]:
        if m.get("standing") not in MARKS:
            faults.append("%s has the standing %r, which is not one of the five marks" % (m["rule_id"], m.get("standing")))
        if not _plain(m.get("sentence")):
            faults.append("%s has no sentence" % m["rule_id"])
    silent = [m["rule_id"] for m in worked["rule_measures"] if m.get("standing") == "rules silent"]
    if silent and len(silent) != len(RULES):
        faults.append("only %s stand as rules silent, and the rules are silent on a whole plan or on none of it" % ", ".join(silent))
    if (plan["service"] == "electricity") == bool(silent):
        faults.append("the plan is on the %s network and %s rule stands as rules silent" % (plan["service"], "a" if silent else "no"))
    if not silent:
        measures = _measures(plan)
        counts = measures["SR-5"].get("facts") or {}
        same = counts.get("customers_off_in_the_plan") == counts.get("customers_off_in_the_model")
        if (measures["SR-5"]["standing"] == "met") != same or counts.get("customers_off_in_the_model") != worked["customers_off_in_the_model"]:
            faults.append("SR-5 stands as %s on the counts %s and %s" % (measures["SR-5"]["standing"], counts.get("customers_off_in_the_plan"),
                                                                       counts.get("customers_off_in_the_model")))
        for person in worked["life_support_usage_points_off_supply"]:
            if person["id"] not in measures["SR-6"]["sentence"] or person["premises"] not in measures["SR-6"]["sentence"]:
                faults.append("%s is registered for life support and off supply, and the sentence of SR-6 does not name it with its premises"
                              % person["id"])
    if faults:
        raise SystemExit("The review of %s cannot be written from this read: %s. %s" % (plan["id"], "; ".join(faults), NOTHING))
    return plan


def _steps(plan, numbers):
    return ["%s step %s" % (plan["id"], n) for n in numbers]


def _source(plan, m):
    """The plan's id, each step the rule's facts name, then each other record the measure names."""
    facts = m.get("facts") or {}
    worked = plan["added_by_the_utility"]
    rule, out = m["rule_id"], [plan["id"]]
    if m["standing"] == "rules silent":
        return plan["id"]
    if rule == "SR-1":
        out = [plan["id"]] + list(facts.get("isolation_points") or plan["isolation_points"]) + [MODEL]
    elif rule == "SR-2":
        out = _steps(plan, list(facts.get("earth_steps") or []) + ([facts["permit_step"]] if facts.get("permit_step") else [])) or out
    elif rule == "SR-3":
        permit = plan["permit"] or {}
        out += [x for x in (permit.get("id"), permit.get("holder_crew_id")) if x]
    elif rule == "SR-4":
        points = set(plan["isolation_points"])
        out = _steps(plan, [s["step"] for s in plan["steps"] if s.get("action") in ("operate", "restore") and points & set(s.get("devices") or [])]) or out
    elif rule == "SR-5":
        out += [MODEL] + list(worked.get("isolation_points_in_the_model") or []) + list(worked["transformers_off_in_the_model"])
    elif rule == "SR-6":
        out += [p["id"] for p in worked["life_support_usage_points_off_supply"]] + [MODEL]
    elif rule == "SR-7":
        found = [o["id"] for o in facts.get("planned_outages_found") or []]
        out += ([plan["outage_id"]] if plan["outage_id"] else []) + [o for o in found if o != plan["outage_id"]]
    return "; ".join(out)


def review_rows(plan):
    """One row for each rule, in the order of the rules: the system's sentence whole, the source and the system's standing."""
    rows = []
    for n, m in enumerate(plan["added_by_the_utility"]["rule_measures"]):
        shows = _plain(m["sentence"])
        if n == 0 and m["standing"] == "rules silent":
            shows += " The plan's service is %s and its work is %s." % (plan["service"], _plain(plan["work"]))
        rows.append({"rule_id": m["rule_id"], "what_the_plan_shows": shows, "source": _plain(_source(plan, m)) or "-", "mark": m["standing"]})
    return rows


def proposal(plan):
    marks = [m["standing"] for m in plan["added_by_the_utility"]["rule_measures"]]
    if all(x == "rules silent" for x in marks):
        return NOT_COVERED
    if all(x == "met" for x in marks):
        return COMPLETE
    return BACK


def summary_lines(plan):
    """Five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = plan["added_by_the_utility"]
    measures = worked["rule_measures"]
    lines = ["%s: %s; %s, %s; window %s, %s minutes; %s; %s." % (
        plan["id"], plan["work"], plan["service"], plan["region"], worked["window_written_out"], worked["window_minutes"],
        ("planned outage %s" % plan["outage_id"]) if plan["outage_id"] else "names no planned outage",
        str(plan["status"]).replace("_", " "))]
    permit = plan["permit"] or {}
    who = ("Permit %s to %s of %s" % (permit.get("id"), permit.get("holder"), permit.get("holder_crew_id"))
           if permit.get("id") else "The plan names no permit")
    lines.append("%s; written by %s and checked by %s." % (who, plan["author"] or "no one named", plan["checked_by"] or "no one named"))
    if all(m["standing"] == "rules silent" for m in measures):
        lines.append(worked["rule_measures_sentence"])
    elif all(m["standing"] == "met" for m in measures):
        lines.append("Every rule, SR-1 to SR-8, is met by the system's measure.")
    else:
        lines.append(" ".join("%s %s: %s" % (m["rule_id"], m["standing"], _plain(m["sentence"])) for m in measures if m["standing"] in TO_ANSWER))
    people = worked["life_support_usage_points_off_supply"]
    lines.append(("Registered for life support and off supply: %s." % "; ".join("%s (%s)" % (p["id"], p["premises"]) for p in people))
                 if people else "No usage point registered for life support is off supply.")
    mark = proposal(plan)
    if mark == NOT_COVERED:
        lines.append("The control manager takes a plan the rules do not cover. No rule is judged against it.")
    elif mark == COMPLETE:
        lines.append(DECIDES)
    else:
        text = "The planner answers each rule not met, not stated or in disagreement, and then " + DECIDES[:1].lower() + DECIDES[1:]
        if any(m["standing"] == "disagree" for m in measures):
            text += " Where two records disagree, both figures stand and neither is chosen: the planner settles it."
        lines.append(text)
    return [_plain(line) for line in lines]


def save_body(plan):
    """The fields of save_switching_review, each given to the Tool step as its own argument."""
    plan = _loaded(plan)
    return {"plan_id": plan["id"], "rows": review_rows(plan), "proposal": proposal(plan),
            "summary": "\n".join(summary_lines(plan)), "drafted_by": AUTHOR}


def render_reply(plan, saved):
    """The reply in the shape the instructions set, written only when the system says the review that was built was saved."""
    plan, saved = _loaded(plan), _loaded(saved)
    body = save_body(plan)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The outage system did not say that the review of %s was saved. No reply was written. %s"
                         % (plan["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews on the plan before relying on any of them." % (plan["id"], draft["version"]))
    out = ["Summary"] + summary_lines(plan) + [
        "Saved: version %s of the review is saved as a draft. The plan is unchanged." % draft["version"],
        "", "Draft switching plan review. For the control engineer. Not issued.", "",
        "| # | Rule | What the plan shows | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["rule_id"], r["what_the_plan_shows"], r["source"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py plan.json                     prints the body of the save
    # python step.py "a message that names SWP-8001"   prints the plan id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_plan_id(" ".join(sys.argv[1:])))

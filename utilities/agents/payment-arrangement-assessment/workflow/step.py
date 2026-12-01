"""Payment Arrangement Assessment, the code steps of the workflow. Plain Python, standard library only.

The utility's customer system already does the whole of this job but the writing. One read of the request gives the
account and the customer, the balance with each bill owed, the missed payments and the broken arrangements of the last
12 months, the hardship register and any note on hardship, the usage points registered for life support, each policy
rule PA-1 to PA-6 with a standing and a sentence, the instalment options with a sentence, and the rules that take the
request outside the policy. So code writes every row, every line of the options and every line of the summary from
those fields and sentences, and the workflow has no model step.

find_request_id(message)       the one request id in the message
checked_read(case, asked_for)  holds the read to the request asked for, or stops
assessment_rows(case)          the rows of the table, one for each rule, in the system's order
options_lines(case)            the lines under "Options to offer", the system's words one item on each line
save_body(case)                the body of save_arrangement_assessment: rows, options, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_arrangement_request returns and saved what save_arrangement_assessment returns. A function that cannot
go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

REQUEST_ID = r"\bPAR-\d{4}\b"
AUTHOR = "Payment Arrangement Assessment (workflow form)"
NOTHING = "Nothing was prepared or saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
MARKS = ("met", "not met", "not stated", "disagree", "rules silent")
OUTSIDE = ("not met", "disagree", "rules silent")
TO_OFFER = "for the care agent to offer"
TEAM_LEADER = "for the team leader, outside the policy"
NOT_NEEDED = "for the care agent, no arrangement needed"
WAIT = "These options wait on the team leader's decision. The care agent offers none of them before it."
READ_KEYS = ("id", "account_id", "customer_id", "received_at", "channel", "instalments_asked", "frequency_asked",
             "first_payment_asked_on", "status", "added_by_the_utility")
WORKED_KEYS = ("account", "customer", "balance_usd", "owed", "balance_sentence", "missed_payments_in_the_last_12_months",
               "bills_missed", "missed_sentence", "arrangements", "broken_arrangements_in_the_last_12_months",
               "on_the_hardship_register", "hardship_register_entry", "life_support", "policy_rules", "options",
               "options_sentence", "rules_outside_the_policy", "rules_sentence")
DECIDES = "The care agent offers the options and agrees an arrangement; a team leader decides a request outside the policy."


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


def when(iso):
    """2026-11-30T09:40 as 30 Nov 2026 at 09:40, and 2026-12-10 as 10 Dec 2026."""
    day = "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1], iso[:4])
    return day + (" at " + iso[11:16] if len(iso) >= 16 else "")


def money(amount):
    """An amount as the system writes it: USD, a comma between thousands and two decimals."""
    return "USD {:,.2f}".format(amount)


def _counted(n, one, many):
    return "%d %s" % (n, one if n == 1 else many)


def find_request_id(message):
    """The one request id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(REQUEST_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one payment arrangement request by its id, for example PAR-7101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the request, held to the request asked for and to the parts the assessment is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the request did not come back as one payment arrangement request. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the request that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_utility") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the assessment is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    worked = case["added_by_the_utility"]
    rules = worked["policy_rules"]
    if not rules:
        raise SystemExit("The read of %s gives no policy rule to assess the request against. %s" % (case["id"], NOTHING))
    wrong = ["%s (%s)" % (r.get("rule_id"), r.get("standing")) for r in rules if r.get("standing") not in MARKS or not r.get("sentence")]
    if wrong:
        raise SystemExit("The read of %s gives a rule with no standing of the five marks or no sentence: %s. %s"
                         % (case["id"], ", ".join(wrong), NOTHING))
    stray = [x for x in worked["rules_outside_the_policy"] if x not in [r["rule_id"] for r in rules]]
    if stray:
        raise SystemExit("The read of %s names %s outside the policy, which is not one of its rules. %s" % (case["id"], ", ".join(stray), NOTHING))
    return case


def _rule(case, rule_id):
    return next((r for r in case["added_by_the_utility"]["policy_rules"] if r["rule_id"] == rule_id), None)


def _row(rule_id, shows, source, mark):
    return {"rule_id": rule_id, "what_the_account_shows": _plain(shows) or "-", "source": _plain(source) or "-", "mark": mark}


def assessment_rows(case):
    """One row for each rule, in the system's order, from its sentence and the system's other sentences."""
    worked, rows = case["added_by_the_utility"], []
    for rule in worked["policy_rules"]:
        rid, said = rule["rule_id"], rule["sentence"]
        if rid == "PA-1":
            rows.append(_row(rid, _joined([said, worked["balance_sentence"]]),
                             "; ".join([case["id"], case["account_id"]] + [b["bill_id"] for b in worked["owed"]]), rule["standing"]))
        elif rid == "PA-3":
            named = [a["id"] for a in worked["arrangements"] if a["id"] in said]
            rows.append(_row(rid, _joined([said, worked["missed_sentence"]]),
                             "; ".join([case["account_id"]] + named + list(worked["bills_missed"])), rule["standing"]))
        elif rid == "PA-4":
            entry = worked["hardship_register_entry"]
            source = entry["id"] if worked["on_the_hardship_register"] and entry else "%s; %s" % (case["account_id"], case["customer_id"])
            rows.append(_row(rid, said, source, rule["standing"]))
        elif rid == "PA-5":
            # Each usage point registered for life support gets a row of its own under this rule.
            for point in worked["life_support"] or [None]:
                rows.append(_row(rid, said, point["usage_point_id"] if point else case["account_id"], rule["standing"]))
        else:
            rows.append(_row(rid, said, case["id"], rule["standing"]))
    return rows


def proposal(case):
    worked = case["added_by_the_utility"]
    first = _rule(case, "PA-1")
    if first and first["standing"] == "not met":
        return NOT_NEEDED
    if worked["rules_outside_the_policy"]:
        return TEAM_LEADER
    return TO_OFFER


def options_lines(case):
    """The system's words on the options, one item on each line: the balance and the first date, each option, then the
    system's lines on the rounding and on the fee. Where there are no options, the system's sentence that says so."""
    worked = case["added_by_the_utility"]
    said = _plain(worked["options_sentence"])
    if not worked["options"]:
        lines = [said]
    else:
        at = said.find(_plain(worked["options"][0]["sentence"]))
        if at <= 0:
            raise SystemExit("The system's words on the options of %s do not hold its first option as it gives it. %s" % (case["id"], NOTHING))
        lines, rest = [said[:at].strip()], said[at:]
        for option in worked["options"]:
            own = _plain(option["sentence"])
            if not rest.startswith(own):
                raise SystemExit("The system's words on the options of %s do not hold the option of %s instalments as it gives it. %s"
                                 % (case["id"], option["instalments"], NOTHING))
            lines.append(own)
            rest = rest[len(own):].strip()
        lines += [x for x in re.split(r"(?<=\.) (?=[A-Z])", rest) if x]
    if proposal(case) == TEAM_LEADER:
        lines.append(WAIT)
    return lines


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_utility"]
    first = ("the first on %s" % when(case["first_payment_asked_on"])) if case["first_payment_asked_on"] else "with no first payment date stated"
    lines = ["%s: %s and %s %s; received %s by %s; asks for %d %s instalments, %s; %s." % (
        case["id"], case["account_id"], case["customer_id"], worked["customer"].get("name", ""), when(case["received_at"]),
        case["channel"], case["instalments_asked"], case["frequency_asked"], first, case["status"])]
    lines.append("The balance is %s; %s and %s in the last 12 months." % (
        money(worked["balance_usd"]), _counted(worked["missed_payments_in_the_last_12_months"], "missed payment", "missed payments"),
        _counted(worked["broken_arrangements_in_the_last_12_months"], "broken arrangement", "broken arrangements")))
    other = [r for r in worked["policy_rules"] if r["standing"] != "met"]
    shows = ["%s %s: %s" % (r["rule_id"], r["standing"], r["sentence"]) for r in other] or [worked["rules_sentence"]]
    hardship = _rule(case, "PA-4")
    if worked["on_the_hardship_register"] and hardship and hardship not in other:
        shows.append(hardship["sentence"])
    lines.append(" ".join(shows))
    if worked["life_support"]:
        lines.append("Registered for life support: %s. No one is disconnected." % "; ".join(
            "%s (%s)" % (p["usage_point_id"], p["premises"]) for p in worked["life_support"]))
    else:
        lines.append("No usage point of the account is registered for life support. No one is disconnected while the request is being considered.")
    decide = DECIDES
    if proposal(case) == TEAM_LEADER:
        decide += " To settle first, by the team leader: %s." % ", ".join(
            "%s %s" % (r["rule_id"], r["standing"]) for r in worked["policy_rules"] if r["rule_id"] in worked["rules_outside_the_policy"])
    elif proposal(case) == NOT_NEEDED:
        decide += " To agree first, as PA-1 says: %s" % _rule(case, "PA-1").get("text", "")
    elif proposal(case) == TO_OFFER and [r for r in other if r["standing"] == "not stated"]:
        decide += " To agree first: %s." % ", ".join("%s, which the request does not state" % r["rule_id"] for r in other if r["standing"] == "not stated")
    lines.append(decide)
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_arrangement_assessment, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"request_id": case["id"], "rows": assessment_rows(case), "options_to_offer": "\n".join(options_lines(case)),
            "proposal": proposal(case), "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The customer system did not say that the assessment of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("drafted_by", "request_id")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR or draft.get("request_id") != case["id"]:
        raise SystemExit("The saved assessment of %s, version %s, does not hold the assessment that was built. No reply was written. "
                         "Read the assessments on the request before relying on any of them." % (case["id"], draft["version"]))
    titles = {r["rule_id"]: r.get("title", "") for r in case["added_by_the_utility"]["policy_rules"]}
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the assessment is saved as a draft. Nothing was agreed." % draft["version"],
        "", "Draft arrangement assessment. For the care agent. Not issued.", "",
        "| # | Rule | What the account shows | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain("%s %s" % (r["rule_id"], titles.get(r["rule_id"], ""))), r["what_the_account_shows"],
                                         r["source"], r["mark"]) for n, r in enumerate(body["rows"], start=1)]
    out += ["", "Options to offer"] + options_lines(case)
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                                      prints the body of the save
    # python step.py "a message that names PAR-7101"   prints the request id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_request_id(" ".join(sys.argv[1:])))

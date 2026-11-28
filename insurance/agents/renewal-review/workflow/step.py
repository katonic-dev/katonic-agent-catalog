"""Renewal Review, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The underwriting system measures a renewal against every renewal rule and says which
rules apply, and the renewal rules give the order of the next step. Nothing is left to judge, so code does the rest:

find_renewal_id(message)            the one renewal id in the message
check_read(renewal, asked_for)      checks that the read holds together, or stops
next_step(renewal)                  the next step, from the rules the system says apply, in the order the rules give
save_body(renewal, asked_for)       the body of save_renewal_review
render_reply(renewal, saved)        the reply, in the shape the chat form's instructions set

renewal is what get_renewal returns and saved what save_renewal_review returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date

RENEWAL_ID = r"\bRNW-\d{4}\b"
RULES = ("RN-1", "RN-2", "RN-3", "RN-4", "RN-5")
DEPENDS = "depends_on_the_disagreement"
CHANGE_RULES = {"RN-2": "occupancy", "RN-3": "protections"}   # the kind of change each of the two rules is about
ASKS = {"RN-1": "a referral to a senior underwriter before terms are offered",
        "RN-2": "a survey before terms are offered",
        "RN-3": "a referral to a senior underwriter before terms are offered",
        "RN-4": "both loss ratios are shown",
        "RN-5": "the claims team is asked to settle the point before terms are offered"}
WHO = {"ready_for_the_underwriter": "The underwriter decides the terms.",
       "refer_to_the_senior_underwriter": "A senior underwriter sees the renewal before terms are offered, and the underwriter decides the terms.",
       "survey_before_terms": "A person orders the survey, and the underwriter decides the terms.",
       "ask_the_claims_team": "The claims team settles which record is right, and the underwriter decides the terms."}
FIGURES = ("claims", "open_claims", "paid", "outstanding_reserves", "incurred", "loss_ratio_on_payments_percent", "loss_ratio_percent")
AUTHOR = "Renewal Review (workflow form)"
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _words(value):
    """A code of the system in plain words: yes and no for true and false, and no underscore."""
    if isinstance(value, bool):
        return "yes" if value else "no"
    return str(value).replace("_", " ")


def usd(amount):
    return "USD {:,.2f}".format(amount)


def percent(value):
    return "{:,.2f} percent".format(value)


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def find_renewal_id(message):
    """The one renewal id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(RENEWAL_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one renewal by its id, for example RNW-6702. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _rule(renewal, rule_id):
    return next(r for r in renewal["rules"] if r["rule_id"] == rule_id)


def _applying(renewal):
    """The ids of the rules the system says apply, and of those it says depend on the disagreement."""
    return ([r["rule_id"] for r in renewal["rules"] if r["applies"] is True],
            [r["rule_id"] for r in renewal["rules"] if r["applies"] == DEPENDS])


def _changes(renewal, kind=None):
    """The changes reported of one kind. With no kind: those that are neither of occupancy nor of the protections."""
    rows = renewal.get("changes_reported") or []
    if kind is None:
        return [c for c in rows if c.get("kind") not in CHANGE_RULES.values()]
    return [c for c in rows if c.get("kind") == kind]


def _reported(change):
    return "Reported on %s by %s: %s" % (long_date(change["reported_on"]), change["reported_by"], change["text"])


def check_read(renewal, asked_for=""):
    """Stop unless the read is one renewal, the one asked for, and its parts agree with each other: the five rules once
    each, an answer on each that is yes, no or depends, and the facts each answer rests on."""
    renewal = _loaded(renewal)
    if not isinstance(renewal, dict) or not renewal.get("renewal_id"):
        if asked_for:
            raise SystemExit("The underwriting system holds no renewal with the id %s. %s" % (asked_for, NOTHING))
        raise SystemExit("The renewal was not read. %s" % NOTHING)
    renewal_id = renewal["renewal_id"]
    if asked_for and renewal_id != asked_for:
        raise SystemExit("The message names %s and the renewal that was read is %s. %s" % (asked_for, renewal_id, NOTHING))
    terms, totals, rules = renewal.get("expiring_terms"), renewal.get("totals"), renewal.get("rules")
    faults = []
    if not isinstance(terms, dict) or not terms.get("policy_id") or not terms.get("sentence"):
        faults.append("it holds no expiring terms")
    if not isinstance(totals, dict) or [k for k in FIGURES + ("working",) if k not in totals]:
        faults.append("it holds no totals")
    if not isinstance(rules, list) or [r.get("rule_id") for r in rules if isinstance(r, dict)] != list(RULES) or len(rules) != len(RULES):
        faults.append("its rules are not %s, each once" % ", ".join(RULES))
    if faults:
        raise SystemExit("The read of renewal %s does not hold together: %s. No review was written. %s" % (renewal_id, "; ".join(faults), NOTHING))
    for r in rules:
        if not (r.get("applies") is True or r.get("applies") is False or r.get("applies") == DEPENDS) or not r.get("sentence"):
            faults.append("rule %s has no answer that is yes, no or depends on the disagreement, with a sentence" % r["rule_id"])
    if faults:
        raise SystemExit("The read of renewal %s does not hold together: %s. No review was written. %s" % (renewal_id, "; ".join(faults), NOTHING))
    on, depends = _applying(renewal)
    disputes = renewal.get("record_disagreements") or []
    claim_ids = [c.get("claim_id") for c in renewal.get("claims_of_the_period") or []]
    if renewal.get("rules_that_apply") != on or (renewal.get("rules_that_depend_on_the_disagreement") or []) != depends:
        faults.append("its list of the rules that apply is not the one its rule rows give")
    if ("RN-5" in on) != bool(disputes):
        faults.append("rule RN-5 and the list of records that disagree do not agree")
    if [x for x in disputes if x.get("claim_id") not in claim_ids or not x.get("claims_record") or not x.get("policy_record")]:
        faults.append("a disagreement names no claim of the period, or lacks one of its two accounts")
    if disputes and [k for k in FIGURES + ("working",) if k not in (renewal.get("totals_leaving_out_the_disputed_claims") or {})]:
        faults.append("it holds no totals that leave the disputed claims out")
    if depends and (depends != ["RN-1"] or not disputes):
        faults.append("a rule depends on a disagreement and the read does not show how")
    if "RN-1" in on + depends and [k for k in ("measured", "limit") if not isinstance(_rule(renewal, "RN-1").get(k), (int, float))]:
        faults.append("rule RN-1 gives no loss ratio or no limit")
    for rule_id, kind in CHANGE_RULES.items():
        if (rule_id in on) != bool(_changes(renewal, kind)):
            faults.append("rule %s and the changes reported of the kind %s do not agree" % (rule_id, kind))
    if ("RN-4" in on) != bool(totals["open_claims"]):
        faults.append("rule RN-4 and the count of open claims do not agree")
    if faults:
        raise SystemExit("The read of renewal %s does not hold together: %s. No review was written. %s" % (renewal_id, "; ".join(faults), NOTHING))
    return renewal


def next_step(renewal):
    """The next step, in the order the renewal rules give when more than one rule applies. No judgement is in it."""
    on, depends = _applying(renewal)
    if "RN-5" in on:
        return "ask_the_claims_team"
    if "RN-1" in on or "RN-3" in on:
        return "refer_to_the_senior_underwriter"
    if "RN-2" in on:
        return "survey_before_terms"
    if not on and not depends:
        return "ready_for_the_underwriter"
    raise SystemExit("Of the renewal rules only %s applies to renewal %s. The rules name no next step for that case, and the underwriting "
                     "system refuses the step ready for the underwriter while a rule is named. No review was written. %s"
                     % (" and ".join(on + depends), renewal["renewal_id"], NOTHING))


def proposal(renewal):
    """The last line of the reply: one of the four the chat form's instructions give."""
    step, terms = next_step(renewal), renewal["expiring_terms"]
    on, _ = _applying(renewal)
    if step == "ready_for_the_underwriter":
        return "Proposal: ready for the underwriter"
    if step == "ask_the_claims_team":
        claims = {c["claim_id"]: c for c in renewal["claims_of_the_period"]}
        asks = []
        for x in renewal["record_disagreements"]:
            loss = claims[x["claim_id"]]["date_of_loss"]
            edge = "start of the period on %s" % long_date(terms["period_start"]) if loss < terms["period_start"] \
                else "end of the period on %s" % long_date(terms["period_end"])
            asks.append("RN-5, which is right for %s: the date of loss of %s on the claims record, or the %s on the policy record"
                        % (x["claim_id"], long_date(loss), edge))
        return "Proposal: ask the claims team: %s" % "; ".join(asks)
    facts = []
    if "RN-1" in on:
        rule = _rule(renewal, "RN-1")
        facts.append("RN-1, loss ratio %s, above the limit of %s" % (percent(rule["measured"]), percent(rule["limit"])))
    for rule_id, words in (("RN-3", "change in protections"), ("RN-2", "change of occupancy")):
        if rule_id in on and (step == "refer_to_the_senior_underwriter") == (rule_id == "RN-3"):
            facts.append("%s, %s reported on %s" % (rule_id, words, " and ".join(long_date(c["reported_on"]) for c in _changes(renewal, CHANGE_RULES[rule_id]))))
    return "Proposal: %s: %s" % ("refer to the senior underwriter" if step == "refer_to_the_senior_underwriter" else "survey before terms", "; ".join(facts))


def table_rows(renewal):
    """The seven rows of the table, and an eighth where a change of another kind is reported. Each row: finding, what the
    record shows, rule, mark, note. Every sentence on a rule is the system's, word for word, and so is every mark."""
    terms, totals = renewal["expiring_terms"], renewal["totals"]
    disputes = renewal.get("record_disagreements") or []

    def mark(rule_id):
        applies = _rule(renewal, rule_id)["applies"]
        return "depends on the disagreement" if applies == DEPENDS else ("applies" if applies else "does not apply")

    def note(rule_id, first=""):
        if mark(rule_id) == "applies" and rule_id != "RN-4":
            return (first + " " if first else "") + ASKS[rule_id][0].upper() + ASKS[rule_id][1:] + "."
        return "-"

    parts = [terms["policy_id"], terms["insured"], _words(terms.get("class_of_business", "")), str(terms.get("insured_item", "")).rstrip(".")]
    if terms.get("construction_class"):
        parts.append("construction class %s" % terms["construction_class"])
    if terms.get("sprinklers") is not None:
        parts.append("sprinklers on the schedule: %s" % _words(terms["sprinklers"]))
    parts += ["total sum insured %s" % usd(terms["total_sum_insured"]), "deductible %s" % usd(terms["deductible"]), terms["sentence"]]
    rows = [("Expiring terms", "; ".join(p for p in parts if p), "-", "noted", "-")]

    claims = ["%s, loss on %s, %s, %s, paid %s, reserve %s" % (c["claim_id"], long_date(c["date_of_loss"]), str(c["cause"]).rstrip("."), _words(c["status"]),
                                                               usd(c["paid"]), usd(c["outstanding_reserve"]))
              for c in renewal.get("claims_of_the_period") or []]
    rows.append(("Claims of the period", "; ".join(claims) or renewal.get("claims_note") or "-", "-", "noted", "-"))

    shows = "%s %s" % (totals["working"], _rule(renewal, "RN-1")["sentence"])
    ratio_note = note("RN-1")
    if disputes:
        left_out = ", ".join(x["claim_id"] for x in disputes)
        shows = "With every claim: %s Leaving out %s: %s %s" % (totals["working"], left_out, renewal["totals_leaving_out_the_disputed_claims"]["working"],
                                                               _rule(renewal, "RN-1")["sentence"])
        if mark("RN-1") == "depends on the disagreement":
            ratio_note = "The rule applies with every claim and does not apply leaving out %s. Neither is chosen." % left_out
    rows.append(("Loss ratio", shows, "RN-1", mark("RN-1"), ratio_note))

    for finding, rule_id in (("Change of occupancy", "RN-2"), ("Change in protections", "RN-3")):
        reported = "; ".join(_reported(c) for c in _changes(renewal, CHANGE_RULES[rule_id]))
        rows.append((finding, _rule(renewal, rule_id)["sentence"], rule_id, mark(rule_id), note(rule_id, reported)))
    rows.append(("Open claim", _rule(renewal, "RN-4")["sentence"], "RN-4", mark("RN-4"), "-"))

    if disputes:
        accounts = " ".join("%s, claims record: %s %s, policy record: %s %s" % (x["claim_id"], x["claims_record"], terms["policy_id"], x["policy_record"], x["sentence"])
                            for x in disputes)
    else:
        accounts = _rule(renewal, "RN-5")["sentence"]
    rows.append(("Records that disagree", accounts, "RN-5", mark("RN-5"), note("RN-5")))

    if _changes(renewal):
        rows.append(("Other change reported", "; ".join(_reported(c) for c in _changes(renewal)), "-", "noted", "-"))
    return rows


def summary_lines(renewal):
    """The lines of the summary, without the line that says whether the draft was saved. Every figure is the system's."""
    terms, totals = renewal["expiring_terms"], renewal["totals"]
    on, depends = _applying(renewal)
    disputes = renewal.get("record_disagreements") or []
    if disputes:
        without = renewal["totals_leaving_out_the_disputed_claims"]
        cost = "With every claim the claims of the period cost %s, a loss ratio of %s. Leaving out %s they cost %s, a loss ratio of %s. Neither figure is chosen." % (
            usd(totals["incurred"]), percent(totals["loss_ratio_percent"]), ", ".join(x["claim_id"] for x in disputes),
            usd(without["incurred"]), percent(without["loss_ratio_percent"]))
    elif not totals["claims"]:
        cost = "%s The loss ratio is %s." % (renewal.get("claims_note") or "No claim is on the record.", percent(totals["loss_ratio_percent"]))
    elif totals["open_claims"]:
        cost = "Claims of the period: %d, which cost %s, of which %s is reserve. The loss ratio is %s on payments alone and %s with the reserves. The reserve may move." % (
            totals["claims"], usd(totals["incurred"]), usd(totals["outstanding_reserves"]),
            percent(totals["loss_ratio_on_payments_percent"]), percent(totals["loss_ratio_percent"]))
    else:
        cost = "Claims of the period: %d, which cost %s. The loss ratio is %s." % (totals["claims"], usd(totals["incurred"]), percent(totals["loss_ratio_percent"]))
    changes = renewal.get("changes_reported") or []
    if changes:
        changed = "Changes reported: %s." % "; ".join("%s on %s" % (_words(c["kind"]), long_date(c["reported_on"])) for c in changes)
    else:
        changed = renewal.get("changes_note") or "No change in the risk is reported."
    if on:
        rules = "Rules that apply: %s." % "; ".join("%s, %s" % (rule_id, ASKS[rule_id]) for rule_id in on)
    else:
        rules = "No renewal rule applies."
    if depends:
        rules += " Depends on the disagreement: %s." % ", ".join(depends)
    return ["Renewal %s: policy %s, %s. %s" % (renewal["renewal_id"], terms["policy_id"], terms["insured"], terms["sentence"]),
            cost, changed, "%s %s" % (rules, WHO[next_step(renewal)])]


def save_body(renewal, asked_for=""):
    """The body of save_renewal_review. It holds no figure of its own: every figure in it stands in a sentence of the system."""
    renewal = check_read(renewal, asked_for)
    on, depends = _applying(renewal)
    points = []
    for rule_id in on + depends:
        point = "%s: %s" % (rule_id, _rule(renewal, rule_id)["sentence"])
        if rule_id in CHANGE_RULES:
            point += " " + " ".join(_reported(c) for c in _changes(renewal, CHANGE_RULES[rule_id]))
        points.append(_plain(point))
    return {"next_step": next_step(renewal), "rules_that_apply": on, "points_to_raise": points,
            "summary": _plain(" ".join(summary_lines(renewal))), "drafted_by": AUTHOR}


def render_reply(renewal, saved):
    """The reply in the chat form's shape. It is written only when the saved draft holds the step, the rules and the
    figures of the read."""
    renewal, saved = check_read(renewal), _loaded(saved)
    body = save_body(renewal)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The underwriting system did not say that the review of renewal %s was saved. No reply was written." % renewal["renewal_id"])
    on, depends = _applying(renewal)
    figures = draft.get("figures_worked_out_by_the_system") or {}
    if draft.get("next_step") != body["next_step"] or draft.get("rules_that_apply") != on or draft.get("drafted_by") != AUTHOR \
            or figures.get("rules_that_apply") != on or (figures.get("rules_that_depend_on_the_disagreement") or []) != depends \
            or [figures.get(k) for k in FIGURES] != [renewal["totals"][k] for k in FIGURES]:
        raise SystemExit("The saved review of renewal %s, version %s, does not hold the step, the rules and the figures of the renewal as it was read. "
                         "No reply was written. Read the reviews saved on the renewal before relying on any of them." % (renewal["renewal_id"], draft["version"]))
    out = ["Summary"] + summary_lines(renewal) + ["Saved: the draft review was saved as version %s." % draft["version"],
                                                  "", "Draft renewal review. For the underwriter. Not issued.", "",
                                                  "| # | Finding | What the record shows | Rule | Mark | Note |", "|---|---|---|---|---|---|"]
    out += ["| %d | " % n + " | ".join(_plain(cell) for cell in row) + " |" for n, row in enumerate(table_rows(renewal), start=1)]
    return "\n".join(out + ["", proposal(renewal)])


if __name__ == "__main__":
    # python step.py renewal.json                      prints the body of the save
    # python step.py "a message that names RNW-6702"   prints the renewal id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_renewal_id(" ".join(sys.argv[1:])))

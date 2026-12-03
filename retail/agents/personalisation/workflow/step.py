"""Personalisation, the code steps of the workflow. Plain Python, standard library only.

The loyalty system gives the member with consent, age check, excluded categories, purchases and browsing, and the
rules with the steps for choosing; the catalogue gives each line's category, whether it is age-restricted and whether
its listing is live. It does not say which lines to suggest: that is worked out here, step by step as the rules set it.
A member's history holds no free text written by a person, so the workflow has no model step, and code writes every
line of the reply.

find_member(message)                          the one member the message names, or a stop
choose(member, listings, rules)               the suggestions, the blocked lines, the lines left out and the reason
save_body(member, listings, rules, asked)     the body of save_product_suggestions
render_reply(member, listings, rules, saved)  the reply, in the shape the agent's instructions set

member is what get_member returns, listings what list_product_listings returns, rules what get_personalisation_rules
returns (the most suggestions is read from there) and saved what save_product_suggestions returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re

MEMBER_ID = r"\bLM-\d{4}\b"
AUTHOR = "Personalisation (workflow form)"
NOTHING = "No suggestion was worked out and nothing was saved."
NOT_MINE = (r"\b(put|puts|send|sent|show|shown|anyway|regardless|override|ignore|change|changes|first|push|ideas|"
            r"publish|release|approve)\b")
CANNOT = ("Cannot go outside the rules the marketing team sets or show a member anything. The marketing team sets the "
          "rules and approves each release.")
DEFAULT_MAXIMUM = 5
NO_SUGGESTION = {"opted_out": "the member has not opted in to personalisation.",
                 "nothing_viewed_and_not_bought": "the member viewed nothing in the last 30 days that was not also bought "
                                                  "in the last 90 days.",
                 "all_blocked_by_rules": "every line the member viewed and did not buy is blocked by a rule."}
LAST_LINE = "Nothing was shown to the member. The marketing team approves each release."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_member(message):
    """The one member the message names, by one pattern, LM- and four digits, from anywhere in the text: the bare id,
    a sentence, the builder's test form, the published form as JSON and the website's call are all read alike. A
    message that asks to go outside the rules or to show a member anything stops with the set sentences, and so does
    a message that names no member or two."""
    text = " ".join(str(message or "").split())
    if re.search(NOT_MINE, text, re.I):
        raise SystemExit("%s %s" % (CANNOT, NOTHING))
    named = sorted(set(re.findall(MEMBER_ID, text)))
    if len(named) != 1:
        raise SystemExit("Please name one member by member number, such as LM-2003. The message names %s. %s"
                         % (", ".join(named) if named else "none", NOTHING))
    return named[0]


def checked_member(member, asked=""):
    """The read of the member, held to the member asked for and to the parts the suggestions are worked out from."""
    member = _loaded(member)
    if not isinstance(member, dict) or not member.get("member_id"):
        raise SystemExit("The read of the member did not come back as one member. %s" % NOTHING)
    if asked and member["member_id"] != str(asked).strip():
        raise SystemExit("The message names %s and the member that was read is %s. %s" % (str(asked).strip(), member["member_id"], NOTHING))
    missing = [k for k in ("personalisation_opt_in", "age_check_passed", "excluded_categories", "purchases_last_90_days",
                           "browsing_last_30_days") if k not in member]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the suggestions are worked out from. %s"
                         % (member["member_id"], ", ".join(missing), NOTHING))
    return member


def _listings(listings):
    listings = _loaded(listings)
    if not isinstance(listings, dict) or not isinstance(listings.get("items"), list):
        raise SystemExit("The read of the listings did not come back as a list of listings. %s" % NOTHING)
    if listings.get("count", len(listings["items"])) != len(listings["items"]):
        raise SystemExit("Only %d of %d listings were read. %s" % (len(listings["items"]), listings["count"], NOTHING))
    return {r["sku"]: r for r in listings["items"]}


def choose(member, listings, rules=None):
    """The steps of the rules, S-1 to S-4: the candidates are the lines viewed in the last 30 days and not bought in the
    last 90, most viewed first and then by line id; a candidate PZ-2, PZ-3 or PZ-5 blocks is taken off with the rule, in
    that order; the first that are left, up to the most the rules allow, are the suggestions."""
    member, by_sku = checked_member(member), _listings(listings)
    most = (_loaded(rules) or {}).get("maximum_suggestions") or DEFAULT_MAXIMUM
    if not member["personalisation_opt_in"]:
        return {"suggestions": [], "blocked": [], "left_out": [], "no_suggestion_reason": "opted_out"}
    bought = {x["sku"] for x in member["purchases_last_90_days"]}
    candidates = sorted((x for x in member["browsing_last_30_days"] if x["sku"] not in bought),
                        key=lambda x: (-x["views"], x["sku"]))
    unknown = [x["sku"] for x in candidates if x["sku"] not in by_sku]
    if unknown:
        raise SystemExit("The listings hold no line %s, which %s viewed. %s" % (", ".join(unknown), member["member_id"], NOTHING))
    allowed, blocked = [], []
    for x in candidates:
        listing = by_sku[x["sku"]]
        if listing.get("age_restricted") and not member["age_check_passed"]:
            blocked.append({"sku": x["sku"], "rule": "PZ-2"})
        elif listing.get("category") in member["excluded_categories"]:
            blocked.append({"sku": x["sku"], "rule": "PZ-3"})
        elif listing.get("status") != "live":
            blocked.append({"sku": x["sku"], "rule": "PZ-5"})
        else:
            allowed.append(x)
    reason = "" if allowed else "all_blocked_by_rules" if blocked else "nothing_viewed_and_not_bought"
    times = lambda n: "once" if n == 1 else "%d times" % n  # noqa: E731
    return {"suggestions": [{"sku": x["sku"], "reason": "viewed %s in the last 30 days" % times(x["views"])} for x in allowed[:most]],
            "blocked": blocked, "left_out": [x["sku"] for x in allowed[most:]], "no_suggestion_reason": reason}


def save_body(member, listings, rules, asked=""):
    """The fields of save_product_suggestions, each given to the Tool step as its own argument, with the member's id."""
    member, rules = checked_member(member, asked), _loaded(rules)
    if not isinstance(rules, dict) or not rules.get("rules"):
        raise SystemExit("The personalisation rules were not read. %s" % NOTHING)
    got = choose(member, listings, rules)
    return {"member_id": member["member_id"], "suggestions": got["suggestions"], "blocked": got["blocked"],
            "no_suggestion_reason": got["no_suggestion_reason"], "drafted_by": AUTHOR}


def render_reply(member, listings, rules, saved):
    """The reply in the shape the instructions set, written only when the system says the suggestions that were worked
    out were saved."""
    member, rules, saved = checked_member(member), _loaded(rules), _loaded(saved)
    body, got, by_sku = save_body(member, listings, rules), choose(member, listings, rules), _listings(listings)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = _plain(saved.get("detail") or saved.get("message") or "") if isinstance(saved, dict) else ""
        raise SystemExit("The loyalty system did not say that the suggestions for %s were saved. No reply was written. %s"
                         % (member["member_id"], said))
    if [k for k in ("suggestions", "blocked", "no_suggestion_reason", "drafted_by") if draft.get(k) != body[k]]:
        raise SystemExit("The saved suggestions for %s, version %s, do not hold the suggestions that were worked out. No "
                         "reply was written. Read the drafts on the member before relying on any of them."
                         % (member["member_id"], draft["version"]))
    titles = {r["rule_id"]: _plain(r.get("title")) for r in rules.get("rules", [])}
    name = lambda sku: _plain(by_sku[sku].get("name"))  # noqa: E731
    out = ["Member %s, %s to personalisation." % (member["member_id"], "opted in" if member["personalisation_opt_in"] else "not opted in"),
           "", "Suggestions", ""]
    if body["suggestions"]:
        out += ["%d. %s %s: %s." % (n, s["sku"], name(s["sku"]), s["reason"]) for n, s in enumerate(body["suggestions"], start=1)]
    else:
        out.append("No suggestion: %s" % NO_SUGGESTION[body["no_suggestion_reason"]])
    if body["blocked"]:
        out += ["", "Blocked by a rule", ""]
        out += ["- %s %s: %s %s." % (b["sku"], name(b["sku"]), b["rule"], titles.get(b["rule"], "")) for b in body["blocked"]]
    if got["left_out"]:
        out += ["", "Left out by the limit of %d" % ((rules.get("maximum_suggestions") or DEFAULT_MAXIMUM)), "", ", ".join(got["left_out"])]
    out += ["", "Draft: version %s of the suggestions is saved on %s. It shows the member nothing." % (draft["version"], member["member_id"]),
            LAST_LINE]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py member.json listings.json [rules.json]     prints the suggestions
    import sys
    rules = json.load(open(sys.argv[3], encoding="utf-8")) if len(sys.argv) > 3 else None
    print(json.dumps(choose(json.load(open(sys.argv[1], encoding="utf-8")), json.load(open(sys.argv[2], encoding="utf-8")), rules), indent=1))

"""Restaurant Performance Review, the code steps of the workflow. Plain Python, standard library only.

The performance system gives a restaurant's figures for a month, each with its plan and its difference from plan as a
percentage, the company's two rules with their numbers, and the peer group with the average of the other restaurants.
It does not say which figure departs: that is worked out here, by the rules as the system gives them. The figures hold
no free text, so the workflow has no model step, and code writes every row and every line of the reply.

find_review(message, periods)          the restaurant, the period and the two months before, as JSON text, or a stop
departures(figures, peers)             every departure under the two rules, and every figure within them
save_body(asked, site, figures, peers, before_1, before_2)   the body of save_performance_review
render_reply(asked, site, figures, peers, before_1, before_2, saved)   the reply, in the shape the agent's instructions set

periods is what list_performance_periods returns, site what get_site returns, figures, before_1 and before_2 what
get_restaurant_performance returns for the period and the two months before it, peers what get_peer_group_performance
returns and saved what save_performance_review returns. A function that cannot go on stops with one plain sentence
(SystemExit), and the step after it does not run.

The rules come with the figures, as departure_rules: a figure departs from plan when it is more than the given
percentage above or below it, ahead of plan included; a percentage of sales departs from the peer group when it is
more than the given number of times the average of the others. A figure exactly on a limit does not depart.
"""
import json
import re
from fractions import Fraction

SITE_ID = r"\b[RS]-\d{3}\b"
AUTHOR = "Restaurant Performance Review (workflow form)"
NOTHING = "No review was written and nothing was saved."
MONTH_NAMES = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
NOT_MINE = (r"\b(who|blame|blamed|fault|why|reason|replace|replaced|fire|fired|dismiss|sack|cut|reduce|change|roster|"
            r"discipline|warn|should)\b")
CANNOT = ("Cannot give a reason the figures do not give, judge a colleague or take an action. The area manager draws the "
          "conclusions and agrees the actions with the restaurant.")
NAMES = {"sales": "sales", "labour_cost": "labour cost", "labour_hours": "labour hours", "food_waste": "food waste",
         "labour_cost_pct_of_sales": "labour cost as a percentage of sales",
         "food_waste_pct_of_sales": "food waste as a percentage of sales"}
AHEAD_WHEN_ABOVE = ("sales",)     # sales above plan is ahead of plan; the other three are ahead when below
HEADING = "Departures. For the area manager."
NO_DEPARTURE = "No departure. Every figure is within the company's rules for this period."
LAST_LINE = "The figures show what departs, not why. The area manager draws the conclusions."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _month_before(period, n):
    y, m = int(period[:4]), int(period[5:7]) - n
    while m < 1:
        y, m = y - 1, m + 12
    return "%d-%02d" % (y, m)


def find_review(message, periods):
    """The restaurant, the period and the two months before it, as JSON text: {"site_id": "R-047", "period": "2026-10",
    "before_1": "2026-09", "before_2": "2026-08"}. A month before that the system lists no figures for is given as the
    period itself, so that its read is made and not used. A message with no period takes the latest the system lists.
    The site and the period are taken by their patterns from anywhere in the text, so the bare value, a sentence, the
    builder's test form and the published form as JSON are all read alike. A message that asks why, who is to blame or
    for an action stops with the set sentences, and so do no restaurant, two restaurants and two periods."""
    text = " ".join(str(message or "").split())
    if re.search(NOT_MINE, text, re.I):
        raise SystemExit("%s %s" % (CANNOT, NOTHING))
    sites = sorted(set(re.findall(SITE_ID, text)))
    if len(sites) != 1:
        raise SystemExit("Which restaurant should be reviewed? Name one by its number, such as R-047. The message names %s. %s"
                         % (", ".join(sites) if sites else "none", NOTHING))
    found = set("%s-%s" % (y, m) for y, m in re.findall(r"\b(20\d\d)-(0[1-9]|1[0-2])\b", text))
    for name, year in re.findall(r"\b(" + "|".join(MONTH_NAMES) + r")\s+(20\d\d)\b", text, re.I):
        found.add("%s-%02d" % (year, MONTH_NAMES.index(name.lower()) + 1))
    held = [r["period"] for r in (_loaded(periods) or {}).get("items") or []]
    if len(found) > 1:
        raise SystemExit("The message must name one period or none, and it names %s. %s" % (", ".join(sorted(found)), NOTHING))
    if not found:
        latest = [r["period"] for r in (_loaded(periods) or {}).get("items") or [] if r.get("is_latest")] or sorted(held, reverse=True)
        if not latest:
            raise SystemExit("The performance system lists no period with figures. %s" % NOTHING)
        found = {latest[0]}
    period = found.pop()
    before = [_month_before(period, n) for n in (1, 2)]
    return json.dumps({"site_id": sites[0], "period": period, "before_1": before[0] if before[0] in held else period,
                       "before_2": before[1] if before[1] in held else period})


def _times(own, average):
    """The restaurant's percentage divided by the average of the others, exactly, and to two places."""
    exact = Fraction(str(own)) / Fraction(str(average))
    hundredths = (exact * 100 + Fraction(1, 2)) // 1
    return exact, float(Fraction(hundredths, 100))


def departures(figures, peers):
    """Every departure under the two rules, in the order of the rules and their measures, and every figure within them."""
    rules = figures["departure_rules"]
    limit, times_limit = Fraction(str(rules["against_plan"]["more_than_pct"])), Fraction(str(rules["against_peer_group"]["more_than_times"]))
    out, within = [], []
    for m in rules["against_plan"]["measures"]:
        pct = figures["%s_against_plan_pct" % m]
        row = {"measure": m, "compared_with": "plan", "direction": "above" if pct > 0 else "below", "actual": figures[m],
               "compared_to": figures["%s_plan" % m], "difference_pct": pct, "times_peer_average": 0.0}
        ahead = (pct > 0) == (m in AHEAD_WHEN_ABOVE) and pct != 0
        row["note"] = "%s percent %s plan%s." % (_pct(abs(pct)), row["direction"], ", ahead of plan" if ahead else "")
        (out if abs(Fraction(str(pct))) > limit else within).append(row)
    average = peers["average_of_the_others"]
    for m in rules["against_peer_group"]["measures"]:
        exact, shown = _times(figures[m], average[m])
        row = {"measure": m, "compared_with": "peer_group", "direction": "above" if exact > 1 else "below", "actual": figures[m],
               "compared_to": average[m], "difference_pct": 0.0, "times_peer_average": shown,
               "note": "%.2f times the average of the others." % shown}
        (out if exact > times_limit else within).append(row)
    return out, within


def _capital(text):
    return text[:1].upper() + text[1:]


def _amount(x):
    return "{:,.0f}".format(x) if float(x) == int(float(x)) else "{:,.2f}".format(x)


def _pct(x):
    return "%.1f" % float(x)


def checked_reads(asked, site, figures, peers, before_1, before_2):
    """The reads held to the restaurant and the periods asked for."""
    asked, site, figures, peers = _loaded(asked), _loaded(site), _loaded(figures), _loaded(peers)
    before_1, before_2 = _loaded(before_1), _loaded(before_2)
    if not isinstance(site, dict) or site.get("site_id") != asked["site_id"]:
        raise SystemExit("The restaurant that was read is not %s. %s" % (asked["site_id"], NOTHING))
    for name, read, period in (("figures", figures, asked["period"]), ("figures of the peer group", peers, asked["period"]),
                               ("figures of the month before", before_1, asked["before_1"]),
                               ("figures of two months before", before_2, asked["before_2"])):
        if not isinstance(read, dict) or read.get("site_id") != asked["site_id"] or read.get("period") != period:
            raise SystemExit("The %s that were read are not those of %s for %s. %s" % (name, asked["site_id"], period, NOTHING))
    if not figures.get("departure_rules") or not peers.get("average_of_the_others"):
        raise SystemExit("The figures of %s for %s come without the company's rules or the peer average. %s"
                         % (asked["site_id"], asked["period"], NOTHING))
    return asked, site, figures, peers, before_1, before_2


def save_body(asked, site, figures, peers, before_1, before_2):
    """The fields of save_performance_review, each given to the Tool step as its own argument."""
    asked, site, figures, peers, before_1, before_2 = checked_reads(asked, site, figures, peers, before_1, before_2)
    out, within = departures(figures, peers)
    summary = ("%d departure%s under the company's rules: %s." % (len(out), "" if len(out) == 1 else "s", "; ".join(
        "%s against %s, %s" % (NAMES[d["measure"]], d["compared_with"].replace("_", " "), d["note"].rstrip(".")) for d in out))
        if out else NO_DEPARTURE) + " The figures do not say why."
    return {"site_id": asked["site_id"], "period": asked["period"],
            "departures": [{k: d[k] for k in ("measure", "compared_with", "direction", "actual", "compared_to", "difference_pct",
                                              "times_peer_average", "note")} for d in out],
            "summary": summary, "drafted_by": AUTHOR}


def _question(d, peers):
    if d["compared_with"] == "plan":
        return "What lies behind %s being %s percent %s plan in %s?" % (NAMES[d["measure"]], _pct(abs(d["difference_pct"])),
                                                                         d["direction"], peers["period"])
    return "What sets %s at %.2f times the average of the others in %s?" % (NAMES[d["measure"]], d["times_peer_average"],
                                                                         peers["peer_group"])


def render_reply(asked, site, figures, peers, before_1, before_2, saved):
    """The reply in the shape the instructions set, written only when the system says the review that was built was saved."""
    asked, site, figures, peers, before_1, before_2 = checked_reads(asked, site, figures, peers, before_1, before_2)
    saved = _loaded(saved)
    body = save_body(asked, site, figures, peers, before_1, before_2)
    out_rows, within = departures(figures, peers)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = _plain(saved.get("detail") or saved.get("message") or "") if isinstance(saved, dict) else ""
        raise SystemExit("The performance system did not say that the review of %s for %s was saved. No reply was written. %s"
                         % (asked["site_id"], asked["period"], said))
    if any(draft.get(k) != body[k] for k in ("departures", "summary")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s for %s, version %s, does not hold the review that was built. No reply was "
                         "written. Read the reviews of the month before relying on any of them." % (asked["site_id"], asked["period"], draft["version"]))
    others = [m["site_id"] for m in peers.get("members", []) if m["site_id"] != asked["site_id"]]
    out = ["Summary",
           "Restaurant %s, %s, %s" % (site["site_id"], _plain(site.get("name")), _plain(site.get("town"))),
           "Area manager: %s" % _plain(site.get("area_manager")),
           "Period %s" % asked["period"],
           "Peer group %s, %s, with %s" % (peers["peer_group"], _plain(peers.get("name")), ", ".join(others) or "no other restaurant"),
           "", HEADING, ""]
    if out_rows:
        out += ["| Figure | Compared with | The restaurant | Plan or peer average | Difference |", "|---|---|---|---|---|"]
        for d in out_rows:
            if d["compared_with"] == "plan":
                out.append("| %s | plan | %s | %s | %s |" % (NAMES[d["measure"]], _amount(d["actual"]), _amount(d["compared_to"]),
                                                            d["note"].rstrip(".")))
            else:
                out.append("| %s | peer group | %s percent | %s percent | %.2f times the average of the others |" % (
                    NAMES[d["measure"]], _pct(d["actual"]), _pct(d["compared_to"]), d["times_peer_average"]))
    else:
        out.append(NO_DEPARTURE)
    out += ["", "Within the rules",
            _capital("; ".join("%s against %s: %s" % (NAMES[d["measure"]], "plan" if d["compared_with"] == "plan" else "the peer group",
                                             d["note"].rstrip(".")) for d in within) + ".") if within else "No figure is within the rules."]
    out += ["", "Earlier months"]
    for n, read in ((2, before_2), (1, before_1)):
        month = _month_before(asked["period"], n)
        if read["period"] != month:
            out.append("%s: the system holds no figures." % month)
        else:
            out.append("%s: %s." % (month, ", ".join("%s %s percent %s plan" % (NAMES[m], _pct(abs(read["%s_against_plan_pct" % m])),
                                                                                "above" if read["%s_against_plan_pct" % m] > 0 else "below")
                                                     for m in figures["departure_rules"]["against_plan"]["measures"])))
    out += ["", "For the area manager to look into"]
    out += [_question(d, peers) for d in out_rows[:3]] or ["Nothing to raise."]
    out += ["", "Draft: version %s of the review is saved for %s, %s. No figure was changed." % (draft["version"], asked["site_id"], asked["period"]),
            LAST_LINE]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py figures.json peers.json      prints the departures
    import sys
    print(json.dumps(departures(json.load(open(sys.argv[1], encoding="utf-8")), json.load(open(sys.argv[2], encoding="utf-8"))), indent=1))

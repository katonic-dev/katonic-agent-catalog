"""Search Terms Analysis, the code steps of the workflow. Plain Python, standard library only.

The catalogue system gives a month of the shop's search log, each term with its searches and the results it found, and
the listings. Which terms found nothing, every count, every total and every line of the reply come from there, in code.
What shoppers seem to have wanted is a matter of reading the words they typed: one model step puts each term that found
nothing into a group and marks the group's kind. Code holds that answer to the log and the listings before anything is
saved, and writes each group's name and sentence itself, so that no word of the model is saved.

find_period(message, today)                   the one period the message names, or a stop
prepare(period, log, listings)                the question for the model: the terms that found nothing and the listings
check_answer(period, log, listings, answer)   the model's groups, held to the log and the listings
save_body(period, log, listings, answer)      the body of save_search_terms_analysis: groups, summary, author
render_reply(period, log, listings, answer, saved)
                                              the reply, in the shape the agent's instructions set

log is what get_search_log returns for the whole month, listings what list_product_listings returns, answer the model's
reply and saved what save_search_terms_analysis returns. A function that cannot go on stops with one plain sentence
(SystemExit), and the step after it does not run.
"""
import json
import re
from datetime import date

AUTHOR = "Search Terms Analysis (workflow form)"
NOTHING = "No analysis was written and nothing was saved."
MONTH_NAMES = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
LAST_MONTH = r"\b(last|previous)\s+(complete\s+|full\s+)?month\b"
NOT_MINE = (r"\b(add|adds|added|change|changes|changed|point|points|redirect|synonym|synonyms|stock|range|who|which "
            r"customers|customer|customers|shopper's|tell me who)\b")
CANNOT = ("Cannot change the shop or say who searched. The log holds terms and counts and no shopper, and the e-commerce "
          "team decides what to change.")
TEXT_KEYS = ("text", "result", "output", "content", "response")
KINDS = ("not_sold", "spelling", "help")
HOW_TO_READ = ("The groups are a reading of the words typed, made by a model and held to the log by code, for a person to "
               "check. The log does not say who searched or why.")
LAST_LINE = "Nothing in the shop was changed. The e-commerce team decides what to change."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _n(x):
    return "{:,}".format(int(x))


def find_period(message, today=""):
    """The one period the message names, as text such as 2026-10. A period is read as 2026-10, as October 2026, or as
    the words last month (the month before today), from anywhere in the text: the bare value, a sentence, the builder's
    test form and the published form as JSON are all read alike. A message that asks to change the shop or to say who
    searched stops with the set sentences, and so do no period and two periods."""
    text = " ".join(str(message or "").split())
    if re.search(NOT_MINE, text, re.I):
        raise SystemExit("%s %s" % (CANNOT, NOTHING))
    found = set("%s-%s" % (y, m) for y, m in re.findall(r"\b(20\d\d)-(0[1-9]|1[0-2])\b", text))
    for name, year in re.findall(r"\b(" + "|".join(MONTH_NAMES) + r")\s+(20\d\d)\b", text, re.I):
        found.add("%s-%02d" % (year, MONTH_NAMES.index(name.lower()) + 1))
    if re.search(LAST_MONTH, text, re.I) and today:
        day = date.fromisoformat(str(today)[:10])
        found.add("%d-%02d" % (day.year - 1, 12) if day.month == 1 else "%d-%02d" % (day.year, day.month - 1))
    if len(found) != 1:
        raise SystemExit("Please name the period, as year and month, for example 2026-10. The message names %s. %s"
                         % (", ".join(sorted(found)) if found else "none", NOTHING))
    return found.pop()


def checked_log(period, log):
    """The read of the search log, held to the period asked for and to being whole: the whole log, not only the terms
    that found nothing, for the summary gives the terms and searches of the month."""
    period, log = str(period).strip(), _loaded(log)
    if not isinstance(log, dict) or not isinstance(log.get("rows"), list):
        raise SystemExit("The read of the search log did not come back as a log. %s" % NOTHING)
    if log.get("period") != period:
        raise SystemExit("The period asked for is %s and the log that was read is of %s. %s" % (period, log.get("period"), NOTHING))
    if log.get("count", len(log["rows"])) != len(log["rows"]):
        raise SystemExit("Only %d of %d terms of the search log were read. %s" % (len(log["rows"]), log["count"], NOTHING))
    if not [r for r in log["rows"] if r.get("results_found") != 0]:
        raise SystemExit("The read of the search log holds only terms that found nothing: read the whole log. %s" % NOTHING)
    if not [r for r in log["rows"] if r.get("results_found") == 0]:
        raise SystemExit("No term in the search log of %s found nothing. %s" % (period, NOTHING))
    return log


def _listings(listings):
    listings = _loaded(listings)
    if not isinstance(listings, dict) or not isinstance(listings.get("items"), list) or not listings["items"]:
        raise SystemExit("The read of the listings did not come back as a list of listings. %s" % NOTHING)
    return {r["sku"]: _plain(r.get("name")) for r in listings["items"]}


def prepare(period, log, listings):
    """The question for the model, as JSON text: the period, each term that found nothing with its searches, and each
    listing as its line id and name."""
    log = checked_log(period, log)
    return json.dumps({"period": log["period"],
                       "terms_that_found_nothing": ["%s (%d)" % (r["term"], r["searches"]) for r in log["rows"] if r["results_found"] == 0],
                       "listings": ["%s %s" % (sku, name) for sku, name in sorted(_listings(listings).items())]})


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "terms" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("terms"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a list of terms. %s" % NOTHING)
    return answer


def check_answer(period, log, listings, answer):
    """Hold the model's answer to the log and the listings: the period is the one read; every term that found nothing is
    given once, letter for letter, and no other term; each has a group number and a kind from the list, every term of a
    group has the same kind, and a spelling names a line id the listings hold, which no other kind does. Any fault stops
    the run. Gives the groups, each with its kind and its terms, as numbered by the model."""
    log, names, answer = checked_log(period, log), _listings(listings), parse_answer(answer)
    searches = {r["term"]: r["searches"] for r in log["rows"] if r["results_found"] == 0}
    found = {r["term"]: r["results_found"] for r in log["rows"] if r["results_found"] != 0}
    faults, seen, groups = [], [], {}
    if str(answer.get("period", "")).strip().rstrip(".") != log["period"]:
        faults.append("it names the period %s and the log read is of %s" % (answer.get("period"), log["period"]))
    for item in answer["terms"]:
        item = item if isinstance(item, dict) else {}
        term = _plain(item.get("term")).rstrip(".").lower()
        group, kind, sku = item.get("group"), item.get("kind"), _plain(item.get("sku")).rstrip(".")
        if term in found:
            faults.append('"%s" found %d results and is not a term that found nothing' % (term, found[term]))
            continue
        if term not in searches:
            faults.append('"%s" is not a term of the log' % term)
            continue
        if term in seen:
            faults.append('"%s" is given twice' % term)
            continue
        seen.append(term)
        if not isinstance(group, int) or isinstance(group, bool) or group < 1:
            faults.append('"%s" has no group number' % term)
            continue
        if kind not in KINDS:
            faults.append('"%s" has the kind "%s", which is not one of: %s' % (term, kind, ", ".join(KINDS)))
            continue
        if kind == "spelling" and sku not in names:
            faults.append('"%s" is marked as another spelling of %s, which is not a line id of the listings' % (term, sku or "no line"))
            continue
        if kind != "spelling" and sku:
            faults.append('"%s" names the line %s and is not marked as another spelling' % (term, sku))
            continue
        g = groups.setdefault(group, {"kind": kind, "terms": []})
        if g["kind"] != kind:
            faults.append("group %d holds terms of two kinds, %s and %s" % (group, g["kind"], kind))
            continue
        g["terms"].append({"term": term, "searches": searches[term], "sku": sku})
    left = [t for t in searches if t not in seen]
    if left:
        faults.append("it leaves out %s" % ", ".join('"%s"' % t for t in left))
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    out = []
    for g in groups.values():
        g["terms"].sort(key=lambda t: (-t["searches"], t["term"]))
        g["total"] = sum(t["searches"] for t in g["terms"])
        out.append(g)
    out.sort(key=lambda g: (-g["total"], g["terms"][0]["term"]))
    return out


def _wanted(group, names):
    """The group's sentence, written by code from its kind and the listings, with the most searched term as the example."""
    top = group["terms"][0]["term"]
    if group["kind"] == "spelling":
        return ("Searches for products the shop sells, typed with another spelling: %s."
                % "; ".join("%s for %s %s" % (t["term"], t["sku"], names[t["sku"]]) for t in group["terms"]))
    if group["kind"] == "help":
        return "Searches for help or information, not for a product, such as %s." % top
    return "Searches for a kind of product the listings do not hold, such as %s." % top


def save_body(period, log, listings, answer):
    """The fields of save_search_terms_analysis, each given to the Tool step as its own argument, with the period."""
    log, names = checked_log(period, log), _listings(listings)
    groups = check_answer(period, log, listings, answer)
    nothing = [r for r in log["rows"] if r["results_found"] == 0]
    summary = ("Period %s. The log holds %s terms and %s searches. %s terms found nothing, %s searches in all. They are read "
               "here in %d groups." % (log["period"], _n(len(log["rows"])), _n(sum(r["searches"] for r in log["rows"])),
                                       _n(len(nothing)), _n(sum(r["searches"] for r in nothing)), len(groups)))
    return {"period": log["period"],
            "groups": [{"name": "Terms like %s" % g["terms"][0]["term"], "what_shoppers_seemed_to_want": _wanted(g, names),
                        "terms": [t["term"] for t in g["terms"]]} for g in groups],
            "summary": summary, "drafted_by": AUTHOR}


def render_reply(period, log, listings, answer, saved):
    """The reply in the shape the instructions set, written only when the system says the analysis that was built was
    saved, with the searches the log gives."""
    saved = _loaded(saved)
    body = save_body(period, log, listings, answer)
    groups = check_answer(period, log, listings, answer)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = _plain(saved.get("detail") or saved.get("message") or "") if isinstance(saved, dict) else ""
        raise SystemExit("The catalogue system did not say that the analysis of %s was saved. No reply was written. %s"
                         % (body["period"], said))
    held = [{"name": g.get("name"), "what_shoppers_seemed_to_want": g.get("what_shoppers_seemed_to_want"),
             "terms": [t.get("term") for t in g.get("terms", [])]} for g in draft.get("groups", [])]
    totals = [g.get("total_searches") for g in draft.get("groups", [])]
    if (held != body["groups"] or totals != [g["total"] for g in groups] or draft.get("summary") != body["summary"]
            or draft.get("drafted_by") != AUTHOR):
        raise SystemExit("The saved analysis of %s, version %s, does not hold the analysis that was built. No reply was "
                         "written. Read the analyses of the period before relying on any of them." % (body["period"], draft["version"]))
    out = ["Summary"] + [s if s.endswith(".") else s + "." for s in re.split(r"(?<=\.) ", body["summary"])]
    out += ["", "What shoppers searched for and did not find"]
    for n, (g, saved_group) in enumerate(zip(groups, body["groups"]), start=1):
        out += ["", "%d. %s: %s searches." % (n, saved_group["name"], _n(g["total"])), saved_group["what_shoppers_seemed_to_want"], "",
                "| Term | Searches |", "|---|---|"]
        out += ["| %s | %s |" % (t["term"], _n(t["searches"])) for t in g["terms"]]
    out += ["", "How to read this", HOW_TO_READ, "",
            "Draft: version %s of the analysis of %s is saved. It changes nothing in the shop." % (draft["version"], body["period"]),
            LAST_LINE]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py 2026-10 log.json listings.json     prints the question for the model
    import sys
    print(prepare(sys.argv[1], json.load(open(sys.argv[2], encoding="utf-8")), json.load(open(sys.argv[3], encoding="utf-8"))))

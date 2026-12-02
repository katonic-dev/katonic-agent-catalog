"""Guest Feedback Analysis, the code steps of the workflow. Plain Python, standard library only.

The care system gives every guest comment of a month with its reference, date, restaurant, channel, rating and the
guest's own words. It holds no theme for a comment and does not say which comment describes harm. That reading is the
model's, and it is all the model does: a model step in a Loop gives each distinct comment one theme from a fixed list
and a yes or no for harm. Everything else is code: the period, the reads, the batches, the check of every label, the
counts, the quotes, the save and the reply.

find_period(message, today)          the period and the restaurant the message names, as JSON text, or a stop
checked_feedback(asked, *reads)      the four reads by channel put together as one read of the period, or a stop
make_batches(feedback)               the distinct comment texts, each given a key, cut into batches for the model
check_labels(feedback, replies)      holds the model's labels to the batches: every key once, every label on its list
analyse(feedback, replies, period)   counts by theme and by restaurant, picks the quotes, lists the harm comments
save_body(asked, *reads, replies)    the arguments of save_feedback_analysis
render_reply(asked, *reads, sites, replies, saved)   the reply, in the shape the agent's instructions set

The four reads are what list_guest_feedback returns for the period with channel call centre, app review, survey and
web form, sites what list_sites returns for the restaurants, replies the Loop's list of the model's replies and saved
what save_feedback_analysis returns. A function that cannot go on stops with one plain sentence (SystemExit), and the
step after it does not run.
"""
import json
import re
from datetime import date

THEMES = ["Late delivery", "Wrong or missing item", "Cold food", "App and payment", "Praise", "Other"]
HARM = "Harm or a safety matter"
UNLABELLED = "Unlabelled"
BATCH = 20
QUOTES = 3
AUTHOR = "Guest Feedback Analysis (workflow form)"
NOTHING = "No analysis was written and nothing was saved."
CHANNELS = ("call centre", "app review", "survey", "web form")
MONTH_NAMES = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
SITE_ID = r"\b[RS]-\d{3}\b"
LAST_MONTH = r"\b(last|previous)\s+(complete\s+|full\s+)?month\b"
NOT_MINE = (r"\b(repl\w*|respond\w*|response|draft\w*|apolog\w*|blame\w*|fault\w*|discipline\w*|punish\w*|sack\w*|"
            r"dismiss\w*|warn\w*|contact|compensat\w*|refund\w*)\b")
CANNOT = ("Cannot reply to a guest, draft a reply or assign blame. What to change is for the operations staff to decide, "
          "and every comment that describes harm goes to the care lead.")
LABEL_LINE = r"^\W*(K\d{3})\s*\|\s*([^|]*?)\s*\|\s*([^|]*?)\W*$"
HARM_HEADING = "Set aside for the care lead. Not grouped, not counted."
THEMES_HEADING = "Themes. For operations staff to check."
TO_CHECK = ["Each comment's theme is a model's reading of the guest's words. Read the comments behind a theme before "
            "acting on its count.",
            "A comment that could fit two themes is in the one the tie rules give. Themes that could be read together, "
            "such as cold food and late delivery, are for a person to weigh.",
            "Code cannot tell that a comment describing harm was not marked. The care lead reads the comments set "
            "aside, and a person still reads the rest."]


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_period(message, today=""):
    """The one period and the restaurant, if any, that the message names, as JSON text:
    {"period": "2026-10", "site_id": ""}. A period is read as 2026-10, as October 2026, or as the words last month (the
    month before today). Every shape a run gives is read alike, for the period and the site are taken by their
    patterns wherever they stand: the bare value, a sentence, the builder's test form and the published form as JSON.
    A message that asks for a reply to a guest or for blame stops with the set sentences, and so do no period, two
    periods and two restaurants."""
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
    sites = sorted(set(re.findall(SITE_ID, text)))
    if len(sites) > 1:
        raise SystemExit("The message must name one restaurant or none, and it names %s. %s" % (", ".join(sites), NOTHING))
    return json.dumps({"period": found.pop(), "site_id": sites[0] if sites else ""})


def checked_feedback(asked, call_centre, app_review, survey, web_form):
    """The four reads put together as one read of the period, held to the period and the restaurant asked for: each
    read must be whole, of its own channel, of the period and of the restaurant. A period with no comment stops."""
    asked = _loaded(asked)
    period, site = asked["period"], asked.get("site_id") or ""
    items = []
    for channel, read in zip(CHANNELS, (call_centre, app_review, survey, web_form)):
        read = _loaded(read)
        if not isinstance(read, dict) or not isinstance(read.get("items"), list):
            raise SystemExit("The %s comments of %s were not read. %s" % (channel, period, NOTHING))
        if read.get("total") is not None and int(read["total"]) != len(read["items"]):
            raise SystemExit("Only %d of %s %s comments of %s were read. %s" % (len(read["items"]), read["total"], channel, period, NOTHING))
        wrong = [x.get("reference") for x in read["items"] if x.get("channel") != channel
                 or not str(x.get("date", "")).startswith(period) or (site and x.get("site_id") != site)]
        if wrong:
            raise SystemExit("The read of the %s comments holds %s, which is not a %s comment of %s%s. %s"
                             % (channel, wrong[0], channel, period, " at " + site if site else "", NOTHING))
        items += read["items"]
    refs = [x.get("reference") for x in items]
    if len(refs) != len(set(refs)) or not all(refs):
        raise SystemExit("The comments of %s cannot be told apart by their references. %s" % (period, NOTHING))
    if not items:
        raise SystemExit("The feedback system holds no comments for %s%s. %s" % (period, " at " + site if site else "", NOTHING))
    return {"period": period, "site_id": site, "items": items, "total": len(items)}


def _keys(feedback):
    """Distinct comment texts in a fixed order -> key."""
    texts = sorted({" ".join(str(x["comment"]).split()) for x in feedback["items"]})
    return {t: "K%03d" % (i + 1) for i, t in enumerate(texts)}


def make_batches(feedback):
    if feedback.get("total") is not None and int(feedback["total"]) != len(feedback["items"]):
        raise SystemExit("Only %d of %s comments of the period were read. Nothing was analysed." % (len(feedback["items"]), feedback["total"]))
    lines = ["%s | %s" % (k, t.replace("|", "/")) for t, k in sorted(_keys(feedback).items(), key=lambda kv: kv[1])]
    return ["\n".join(lines[i:i + BATCH]) for i in range(0, len(lines), BATCH)]


def _reply_text(r):
    if isinstance(r, dict):
        for k in ("text", "result", "output", "content"):
            if isinstance(r.get(k), str):
                return r[k]
        return json.dumps(r)
    return str(r)


def read_labels(replies):
    """key -> (theme or Unlabelled, harm True/False). A key seen twice with different labels is Unlabelled."""
    canon = {t.lower(): t for t in THEMES}
    out, clash = {}, set()
    for r in replies:
        for line in _reply_text(r).splitlines():
            m = re.match(r"^\W*(K\d{3})\s*\|\s*([^|]*?)\s*\|\s*(?:harm\s*:?\s*)?(yes|no)\W*$", line.strip(), re.I)
            if not m:
                continue
            key, theme, harm = m.group(1).upper(), canon.get(m.group(2).strip().lower(), UNLABELLED), m.group(3).lower() == "yes"
            if key in out and out[key] != (theme, harm):
                clash.add(key)
            out[key] = (theme, harm)
    for k in clash:
        out[k] = (UNLABELLED, False)
    return out


def check_labels(feedback, replies):
    """Hold the model's replies to the batches it was given: every key of the period once, no key it was not given,
    every theme one of the six, and every harm mark yes or no. A line that holds no key is not read. Any fault stops
    the run, so that no comment is left Unlabelled in what is saved."""
    feedback, replies = _loaded(feedback), _loaded(replies)
    if not isinstance(replies, list):
        raise SystemExit("The model's labels were not accepted: the Loop gave no list of replies. %s" % NOTHING)
    keys = set(_keys(feedback).values())
    themes = {t.lower(): t for t in THEMES}
    given, faults = {}, []
    for r in replies:
        for line in _reply_text(r).splitlines():
            if not re.search(r"\bK\d{3}\b", line):
                continue
            m = re.match(LABEL_LINE, line.strip())
            if not m:
                faults.append('the line "%s" is not a key, a theme and yes or no' % _plain(line)[:80])
                continue
            key, theme, harm = m.group(1), m.group(2).strip().lower(), m.group(3).strip().lower()
            if key not in keys:
                faults.append("%s is not a key of the batches" % key)
            elif theme not in themes:
                faults.append('%s has the theme "%s", which is not one of: %s' % (key, _plain(m.group(2)), ", ".join(THEMES)))
            elif harm not in ("yes", "no"):
                faults.append('%s has the harm mark "%s", which is not yes or no' % (key, _plain(m.group(3))))
            else:
                given.setdefault(key, set()).add((themes[theme], harm == "yes"))
    for key in sorted(keys):
        if key not in given:
            faults.append("%s is missing" % key)
        elif len(given[key]) > 1:
            faults.append("%s is given two different labels" % key)
    if faults:
        shown = faults[:10] + (["and %d more" % (len(faults) - 10)] if len(faults) > 10 else [])
        raise SystemExit("The model's labels were not accepted: %s. %s" % ("; ".join(shown), NOTHING))
    return replies


def analyse(feedback, replies, period=""):
    items = sorted(feedback["items"], key=lambda x: x["reference"])
    keys, labels = _keys(feedback), read_labels(replies)
    by_theme, harm, label_of = {}, [], {}
    for x in items:
        theme, is_harm = labels.get(keys[" ".join(str(x["comment"]).split())], (UNLABELLED, False))
        if is_harm:
            harm.append(x)
            label_of[x["reference"]] = HARM
        else:
            by_theme.setdefault(theme, []).append(x)
            label_of[x["reference"]] = theme
    total = sum(len(v) for v in by_theme.values()) + len(harm)
    if total != len(items) or len(label_of) != len(items):
        raise SystemExit("The counts do not add up: %d comments read, %d counted. Nothing was saved." % (len(items), total))
    themes, parts = [], []
    for name in THEMES + [UNLABELLED]:
        rows = by_theme.get(name, [])
        if name == UNLABELLED and not rows:
            continue
        sites = {}
        for x in rows:
            sites[x["site_id"]] = sites.get(x["site_id"], 0) + 1
        quoted = rows[:QUOTES]
        themes.append({"name": name, "count": len(rows), "counts_by_site": dict(sorted(sites.items(), key=lambda kv: (-kv[1], kv[0]))),
                       "quoted_references": [x["reference"] for x in quoted]})
        top = sorted(sites.items(), key=lambda kv: (-kv[1], kv[0]))[:2]
        parts.append("%s: %d comments%s. Quotes: %s" % (
            name, len(rows), (", most at %s" % " then ".join("%s (%d)" % kv for kv in top)) if top else "",
            "; ".join('%s "%s"' % (x["reference"], x["comment"]) for x in quoted) or "none"))
    harm_part = "%d comments describe harm or a safety matter and go to a person first: %s." % (
        len(harm), "; ".join('%s (%s, %s) "%s"' % (x["reference"], x["site_id"], x["channel"], x["comment"]) for x in harm) or "none")
    summary = "%d comments read for %s. %s The other %d by theme, as a model labelled them and code counted them: %s. The counts add up to %d." % (
        len(items), period or "the period", harm_part, len(items) - len(harm), " | ".join(parts), total)
    body = {"period": period, "themes": themes, "harm_comments": [x["reference"] for x in harm], "summary": summary,
            "drafted_by": AUTHOR}
    return body, label_of


def save_body(asked, call_centre, app_review, survey, web_form, replies):
    """The fields of save_feedback_analysis, each given to the Tool step as its own argument. The labels are checked
    first: a refused answer stops here, before anything is counted or saved."""
    feedback = checked_feedback(asked, call_centre, app_review, survey, web_form)
    body, _ = analyse(feedback, check_labels(feedback, replies), feedback["period"])
    if feedback["site_id"]:
        body["summary"] = "Restaurant %s only. %s" % (feedback["site_id"], body["summary"])
    return {"period": body["period"], "themes": body["themes"], "harm_comments": body["harm_comments"],
            "summary": body["summary"], "drafted_by": AUTHOR}


def _restaurant(site_id, towns):
    return "%s, %s" % (site_id, towns[site_id]) if towns.get(site_id) else site_id


def _most(counts, towns):
    """The restaurant with the most comments of a theme and its count, or each of them where two or more tie."""
    if not counts:
        return "none"
    top = max(counts.values())
    named = [_restaurant(s, towns) for s, n in sorted(counts.items()) if n == top]
    return "%s (%d%s)" % (" and ".join(named), top, " each" if len(named) > 1 else "")


def render_reply(asked, call_centre, app_review, survey, web_form, sites, replies, saved):
    """The reply in the shape the instructions set, written only when the system says the analysis that was built was
    saved."""
    sites, saved = _loaded(sites), _loaded(saved)
    feedback = checked_feedback(asked, call_centre, app_review, survey, web_form)
    body = save_body(asked, call_centre, app_review, survey, web_form, replies)
    period, site = feedback["period"], feedback["site_id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The feedback system did not say that the analysis of %s was saved. No reply was written." % period)
    if any(draft.get(k) != body[k] for k in ("themes", "harm_comments", "summary")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved analysis of %s, version %s, does not hold the analysis that was built. No reply was written. "
                         "Read the analyses of the period before relying on any of them." % (period, draft["version"]))
    towns = {s.get("site_id"): _plain(s.get("town")) for s in (sites or {}).get("items") or [] if isinstance(s, dict)}
    by_ref = {x["reference"]: x for x in feedback["items"]}
    read = len(feedback["items"])
    harm = [by_ref[r] for r in body["harm_comments"]]
    restaurants = len({x["site_id"] for x in feedback["items"]})
    out = ["Summary",
           "Period %s, %s." % (period, "restaurant %s only" % _restaurant(site, towns) if site else "every restaurant"),
           "%d %s, %d comments read." % (restaurants, "restaurant" if restaurants == 1 else "restaurants", read),
           "%d %s set aside for the care lead." % (len(harm), "comment" if len(harm) == 1 else "comments"),
           "Each theme is a model's reading of the comment. Code checked every label and counted them.",
           "", HARM_HEADING]
    if harm:
        out += ["| Reference | Date | Restaurant | What the comment says |", "|---|---|---|---|"]
        out += ['| %s | %s | %s | "%s" |' % (x["reference"], x["date"], _restaurant(x["site_id"], towns), _plain(x["comment"])) for x in harm]
    else:
        out.append("No comment describes harm or a safety matter.")
    out += ["", THEMES_HEADING, "| # | Theme | Comments | Restaurant with the most | Quoted comment |", "|---|---|---|---|---|"]
    ranked = sorted((t for t in body["themes"] if t["count"]), key=lambda t: (-t["count"], THEMES.index(t["name"])))
    for n, t in enumerate(ranked, start=1):
        first = by_ref[t["quoted_references"][0]]
        out.append('| %d | %s | %d | %s | %s: "%s" |' % (n, t["name"], t["count"], _most(t["counts_by_site"], towns),
                                                         first["reference"], _plain(first["comment"])))
    out += ["", "Counts: %s in themes and %d set aside make %d, the comments read." % (
        " + ".join(str(t["count"]) for t in ranked) or "0", len(harm), sum(t["count"] for t in ranked) + len(harm))]
    out += ["", "For operations to check"] + ["- " + point for point in TO_CHECK]
    out += ["", "Saved: the draft analysis of %s was saved as version %s." % (period, draft["version"])]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py "a message that names 2026-10"     prints the period and the restaurant
    import sys
    print(find_period(" ".join(sys.argv[1:]), date.today().isoformat()))

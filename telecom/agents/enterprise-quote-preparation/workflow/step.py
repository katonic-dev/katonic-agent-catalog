"""Enterprise Quote Preparation, the code steps of the workflow. Plain Python, standard library only.

The operator's business system already does most of this job. One read of the requirement gives the customer's text
word for word, the site lines the sales team keyed from it, each line's serviceability, the system's price of each line
with its working, and the totals with theirs. A second read gives the price rules. So code writes every row of the
quote from those fields, and no model writes any of it.

What only a reader can give is what the customer's text asks that the keyed lines and the system's prices do not show: a
discount, a service level the price rules do not offer, something else they do not offer, or a keyed line that says
otherwise than the text. The model step answers by choosing kinds from a closed list and copying the customer's words.
Code holds every quote to the text and every line number to the requirement.

find_requirement_id(message)                    the one requirement id in the message
prepare(requirement, rules, asked_for)          checks the reads and builds the question the model answers
check_answer(requirement, rules, answer)        holds the model's answer to what was read, or stops
save_body(requirement, rules, judged)           the body of save_quote_draft
render_reply(requirement, rules, judged, saved) the reply, in the shape the agent's instructions set

requirement is what get_requirement returns, rules what get_price_rules returns and saved what save_quote_draft returns.
A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
from datetime import date, datetime

REQUIREMENT_ID = r"\bREQ-\d{4}\b"
DISCOUNT = "a discount is asked for"
LEVEL = "a service level the price rules do not offer"
OTHER = "something else the price rules do not offer"
DIFFER = "the text and a keyed line differ"
KINDS = (DISCOUNT, LEVEL, OTHER, DIFFER)
FIELDS = ("service", "speed", "service level", "term", "address")
CONFIRMED, SPEED_ABOVE, NOT_FOUND = "confirmed", "speed above what the address takes", "address not found"
MARK_OF_STANDING = {CONFIRMED: "confirmed", SPEED_ABOVE: "speed above what the address takes", NOT_FOUND: "could not be confirmed"}
PASS_DISCOUNT = "pass the discount asked for on %s to the pricing desk to decide, the draft holds the price list's figures"
PASS_TERM = "pass the %s of %s to the pricing desk to decide, the price rules hold no factor for %s"
PASS_SILENT = "pass %s to the pricing desk to decide, a row of it is marked rules silent"
ASK_ADDRESS = "ask the customer about the %s of %s before %s is quoted, the inventory does not find %s"
ASK_SPEED_ONE = "ask the customer about the speed of line %s before %s is quoted, its address takes at most %s"
ASK_SPEEDS = "ask the customer about the speeds of lines %s before %s is quoted, their addresses take less than the speeds asked"
SETTLE_KEYED = "settle with the customer which of the text and keyed %s holds before %s is quoted, %s"
ASK_BEYOND = "ask the customer about what %s asks that the price rules do not offer, the draft prices only what was keyed"
DECIDE_QUOTE = "decide on a quote for %s with the pricing desk, every line of it is confirmed and priced by the system"
QUOTE_LIMIT = 300
NOT_A_LINE = "not a site line"   # the Site cell of a row that is not a site line: a hyphen there reads as a table rule to the desk
AUTHOR = "Enterprise Quote Preparation (workflow form)"
NOTHING = "Nothing was drafted or saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")
DISCOUNT_WORDS = ("percent", "%", "discount", "off", "reduction", "cheaper", "lower price")
LEVEL_WORDS = ("availability", "service level", "restore", "uptime", "percent")
READ_KEYS = ("id", "customer_id", "customer_name", "received", "account_manager", "status", "text", "lines", "added_by_the_operator")
TOTAL_KEYS = ("monthly_total", "monthly_total_sentence", "total_for_the_term_sentence", "connection_charges_sentence", "total",
              "total_sentence", "lines_covered_sentence")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _bare(text):
    """A sentence without its full stop, to stand inside a cell with others."""
    text = _plain(text)
    return text[:-1] if text.endswith(".") else text


def _listed(items):
    items = [str(x) for x in items]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1] if items else ""


def when(iso):
    """2026-11-25T09:40 as 25 Nov 2026 at 09:40, and a date alone as 25 Nov 2026."""
    if not iso:
        return ""
    if "T" in str(iso):
        moment = datetime.fromisoformat(str(iso)[:16])
        return "%d %s %d at %s" % (moment.day, MONTHS[moment.month - 1], moment.year, moment.strftime("%H:%M"))
    day = date.fromisoformat(str(iso)[:10])
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def speed_in(text):
    """The first speed a text gives, in Mbps: '1 Gbps' is 1000. None when it gives none."""
    found = re.search(r"(\d+(?:\.\d+)?)\s*(gbps|mbps)\b", str(text or ""), re.I)
    if not found:
        return None
    figure = float(found.group(1))
    return int(round(figure * 1000)) if found.group(2).lower() == "gbps" else int(round(figure))


def months_in(text):
    """The first term a text gives, in months: 'a term of 60 months' is 60. None when it gives none."""
    found = re.search(r"(\d+)[\s-]*months?\b", str(text or ""), re.I)
    return int(found.group(1)) if found else None


def find_requirement_id(message):
    """The one requirement id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(REQUIREMENT_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one requirement by its id, for example REQ-4601. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _rules_by_id(rules):
    rules = _loaded(rules)
    items = rules.get("items") if isinstance(rules, dict) else rules
    return {r.get("id"): r for r in items or [] if isinstance(r, dict)}


def checked_reads(requirement, rules, asked_for=""):
    """The two reads as Python values, or a stop: the requirement must be the one asked for and hold every part the quote is
    written from, and the price rules must hold the rules on the term and the service level."""
    requirement, by_id = _loaded(requirement), _rules_by_id(rules)
    if not isinstance(requirement, dict) or not requirement.get("id"):
        raise SystemExit("The requirement was not read. %s" % NOTHING)
    if asked_for and requirement["id"] != asked_for:
        raise SystemExit("The message names %s and the requirement that was read is %s. %s" % (asked_for, requirement["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in requirement]
    totals = requirement.get("added_by_the_operator") or {}
    missing += ["added_by_the_operator.%s" % k for k in TOTAL_KEYS if k not in totals]
    if not requirement.get("lines"):
        missing.append("lines")
    for line in requirement.get("lines") or []:
        wo = line.get("worked_out") or {}
        if not all(k in wo for k in ("priced", "standing", "serviceability", "sentence", "asked")):
            missing.append("the worked out price of line %s" % line.get("line"))
    if missing:
        raise SystemExit("The read of %s lacks what the quote is written from: %s. %s" % (requirement["id"], ", ".join(missing), NOTHING))
    unknown = [str(line["line"]) for line in requirement["lines"] if line["worked_out"]["standing"] not in MARK_OF_STANDING]
    if unknown:
        raise SystemExit("The serviceability of line %s of %s is not one the code knows how to write. %s"
                         % (", ".join(unknown), requirement["id"], NOTHING))
    if "PX-2" not in by_id or "PX-4" not in by_id:
        raise SystemExit("The price rules that were read hold no %s. %s" % (" and no ".join(x for x in ("PX-2", "PX-4") if x not in by_id), NOTHING))
    return requirement, by_id


def prepare(requirement, rules, asked_for=""):
    """The question for the model: the customer's text, the keyed lines, and what the price rules offer. The prices, the
    serviceability and the totals are not put to the model: code writes them from the system's fields."""
    requirement, by_id = checked_reads(requirement, rules, asked_for)
    return {"requirement_id": requirement["id"], "text": requirement["text"],
            "keyed_lines": [{"line": ln["line"], "site": ln["site"], "address": ln["address"], "service": ln["service"],
                             "speed": ln["speed"], "service_level": ln["service_level"], "term_months": ln["term_months"]}
                            for ln in requirement["lines"]],
            "price_rules_offer": {"service levels": "%s %s" % (by_id["PX-4"]["text"], by_id["PX-4"].get("note") or ""),
                                  "terms": by_id["PX-2"]["text"], "discounts": by_id.get("PX-6", {}).get("text", "")}}


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "findings" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("findings"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with the list findings. %s" % NOTHING)
    return answer


def _check_finding(n, f, requirement, lines, faults):
    if not isinstance(f, dict):
        faults.append("finding %d is not an object" % n)
        return None
    kind, words = f.get("kind"), _plain(f.get("words"))
    if kind not in KINDS:
        faults.append('finding %d has the kind "%s", which is not one of: %s' % (n, kind, "; ".join(KINDS)))
        return None
    if len(words) < 3 or len(words) > QUOTE_LIMIT:
        faults.append("finding %d quotes fewer than 3 or more than %d characters" % (n, QUOTE_LIMIT))
        return None
    if words not in _plain(requirement["text"]):
        faults.append("finding %d quotes words that the customer's text does not hold word for word" % n)
        return None
    out = {"kind": kind, "words": words, "line": None, "field": None}
    if kind == DISCOUNT and not any(w in words.lower() for w in DISCOUNT_WORDS):
        faults.append("finding %d quotes words that say nothing of a discount" % n)
        return None
    if kind == LEVEL and not any(w in words.lower() for w in LEVEL_WORDS):
        faults.append("finding %d quotes words that say nothing of a service level" % n)
        return None
    if kind == DIFFER:
        line, field = f.get("line"), f.get("field")
        if line not in lines:
            faults.append("finding %d names line %s, which %s does not hold" % (n, line, requirement["id"]))
            return None
        if field not in FIELDS:
            faults.append('finding %d names the field "%s", which is not one of: %s' % (n, field, ", ".join(FIELDS)))
            return None
        keyed = lines[line]
        if field == "speed" and (speed_in(words) is None or speed_in(words) == speed_in(keyed["speed"])):
            faults.append("finding %d says line %s differs on the speed, and its words give %s" % (
                n, line, "no speed" if speed_in(words) is None else "the speed the line is keyed with"))
            return None
        if field == "term" and (months_in(words) is None or months_in(words) == keyed["term_months"]):
            faults.append("finding %d says line %s differs on the term, and its words give %s" % (
                n, line, "no term" if months_in(words) is None else "the term the line is keyed with"))
            return None
        out.update(line=line, field=field)
    return out


def check_answer(requirement, rules, answer):
    """The model's answer, held to the question: each finding of a kind on the list, words copied from the customer's text
    letter for letter, and a keyed line that differs named by a number the requirement holds and a field whose words
    really differ where code can tell. Any fault stops the run before the save."""
    requirement, _ = checked_reads(requirement, rules)
    answer = parse_answer(answer)
    faults = []
    if answer.get("requirement_id") != requirement["id"]:
        faults.append("it names requirement %s and the requirement read is %s" % (answer.get("requirement_id"), requirement["id"]))
    lines = {ln["line"]: ln for ln in requirement["lines"]}
    findings = []
    for n, f in enumerate(answer["findings"], start=1):
        checked = _check_finding(n, f, requirement, lines, faults)
        if checked:
            findings.append(checked)
    keys = [(f["kind"], f["words"], f["line"]) for f in findings]
    twice = sorted({k[1] for k in keys if keys.count(k) > 1})
    if twice:
        faults.append("a finding is given more than once: \"%s\"" % twice[0])
    lines_twice = sorted({f["line"] for f in findings if f["kind"] == DIFFER and
                          sum(1 for g in findings if g["kind"] == DIFFER and g["line"] == f["line"]) > 1})
    if lines_twice:
        faults.append("line %s is said to differ more than once" % _listed(lines_twice))
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return {"requirement_id": requirement["id"], "findings": findings}


def _serviceability_cell(sv):
    if not sv.get("found"):
        return 'address not found: "%s"' % _plain(sv.get("address_as_given"))
    cell = "%s: %s, top speed %s, %s working days, %s, from %s %s" % (
        sv["record_id"], sv["access"], sv["top_speed"], sv["lead_time_working_days"],
        "a second path" if sv.get("second_path") else "no second path", sv["access_site_id"], sv.get("access_site_name") or "")
    return _plain(cell)


def _price_cell(wo):
    if wo["priced"]:
        return _bare(re.sub(r"^Line \d+: ", "", wo["sentence"]))
    return "not priced: %s" % _plain(wo.get("reason"))


def _no_factor_terms(requirement):
    return sorted({ln["term_months"] for ln in requirement["lines"] if ln["worked_out"]["priced"]
                   and ln["worked_out"].get("term_factor") is None})


def quote_rows(requirement, rules, judged):
    """Every row of the quote: one for each keyed line, then one for each thing asked for that is not a site line."""
    requirement, by_id = checked_reads(requirement, rules)
    differ = {f["line"]: f for f in judged["findings"] if f["kind"] == DIFFER}
    rows = []
    for ln in requirement["lines"]:
        wo = ln["worked_out"]
        asked = "%s, %s service level, %s months" % (wo["asked"], ln["service_level"], ln["term_months"])
        mark = MARK_OF_STANDING[wo["standing"]]
        if ln["line"] in differ:
            f = differ[ln["line"]]
            asked = 'keyed line %s: %s; text of %s: "%s"' % (ln["line"], asked, requirement["id"], f["words"])
            mark = "disagree"
        rows.append({"line": ln["line"], "site": _plain("line %s, %s, %s" % (ln["line"], ln["site"], ln["address"])),
                     "asked": _plain(asked), "serviceability": _serviceability_cell(wo["serviceability"]),
                     "monthly_price": _price_cell(wo), "mark": mark})
    levels = _bare(by_id["PX-4"].get("note") or "").replace(". ", "; ")
    for kind in (LEVEL, OTHER, DISCOUNT):
        for f in [f for f in judged["findings"] if f["kind"] == kind]:
            if kind == LEVEL:
                asked, price, mark = ('service level asked for: "%s"; the price rules offer %s, and neither is chosen' % (f["words"], levels),
                                      "-", "not in the catalogue")
            elif kind == OTHER:
                asked, price, mark = 'asked for: "%s"; the price rules do not offer it' % f["words"], "-", "not in the catalogue"
            else:
                asked, price, mark = ('discount asked for: "%s"' % f["words"], "no discounted figure is worked out; the price list holds "
                                      "no discount (PX-6)", "for the pricing desk")
            rows.append({"line": None, "site": NOT_A_LINE, "asked": _plain(asked), "serviceability": "-", "monthly_price": price, "mark": mark})
    for term in _no_factor_terms(requirement):
        rows.append({"line": None, "site": NOT_A_LINE, "asked": "term of %s months" % term, "serviceability": "-",
                     "monthly_price": "no factor for a %s-month term in the price rules (PX-2 prices 12, 24 and 36 months): no total "
                                      "for the term" % term, "mark": "rules silent"})
    return rows


def _lines(numbers):
    return ("line " if len(numbers) == 1 else "lines ") + _listed(numbers)


def proposal(requirement, rows):
    """The next step, the first of seven that fits, from the rows and the read alone. None makes, approves or sends a quote,
    works out a discount or chooses for the customer. Every id, line and figure is the read's."""
    rid = requirement["id"]
    marks = [r["mark"] for r in rows]

    def lines_marked(mark):
        return sorted(r["line"] for r in rows if r["mark"] == mark and r["line"] is not None)
    if "for the pricing desk" in marks:
        return PASS_DISCOUNT % rid
    if "rules silent" in marks:
        terms = _no_factor_terms(requirement)
        if not terms:
            return PASS_SILENT % rid
        words = _listed(["%s-month" % m for m in terms]) + (" term" if len(terms) == 1 else " terms")
        return PASS_TERM % (words, rid, "it" if len(terms) == 1 else "them")
    lost = lines_marked("could not be confirmed")
    if lost:
        one = len(lost) == 1
        return ASK_ADDRESS % ("address" if one else "addresses", _lines(lost), rid, "it" if one else "them")
    above = lines_marked("speed above what the address takes")
    if len(above) == 1:
        line = next(ln for ln in requirement["lines"] if ln["line"] == above[0])
        return ASK_SPEED_ONE % (above[0], rid, line["worked_out"]["serviceability"].get("top_speed"))
    if above:
        return ASK_SPEEDS % (_listed(above), rid)
    differ = lines_marked("disagree")
    if differ:
        return SETTLE_KEYED % (_lines(differ), rid, "the two differ" if len(differ) == 1 else "each line differs from the text")
    if "not in the catalogue" in marks:
        return ASK_BEYOND % rid
    return DECIDE_QUOTE % rid


def points(requirement, judged):
    """What the account manager must ask the customer, and what the pricing desk must decide, one point to an item."""
    manager, desk = [], []
    differ = {f["line"]: f for f in judged["findings"] if f["kind"] == DIFFER}
    for ln in requirement["lines"]:
        sv, n = ln["worked_out"]["serviceability"], ln["line"]
        if ln["worked_out"]["standing"] == SPEED_ABOVE:
            manager.append("Line %s: %s asked at %s, where the top speed is %s by %s. Ask the customer; no other speed is offered in "
                           "its place." % (n, ln["speed"], _plain(ln["address"]), sv["top_speed"], sv["access"]))
        elif ln["worked_out"]["standing"] == NOT_FOUND:
            manager.append('Line %s: the inventory does not find "%s". Ask the customer for the address; no other address is '
                           "offered in its place." % (n, _plain(sv.get("address_as_given"))))
        if n in differ:
            manager.append('Line %s: the line is keyed with %s %s and the text says "%s". Ask the customer which is meant; the line '
                           "is priced as keyed." % (n, differ[n]["field"], ln.get(differ[n]["field"].replace(" ", "_")) or
                                                     ln.get("term_months"), differ[n]["words"]))
    for f in judged["findings"]:
        if f["kind"] == LEVEL:
            manager.append('The text asks for "%s". The price rules offer Standard and Enhanced and nothing higher (PX-4). Ask the '
                           "customer which is wanted." % f["words"])
        if f["kind"] == OTHER:
            manager.append('The text asks for "%s", which the price rules do not offer. Ask the customer.' % f["words"])
        if f["kind"] == DISCOUNT:
            desk.append('The customer asks for a discount: "%s". The price list holds none; the pricing desk decides (PX-6).' % f["words"])
    for term in _no_factor_terms(requirement):
        desk.append("The term of %s months has no factor in the price rules (PX-2). The pricing desk decides how it is priced." % term)
    return manager, desk


def summary_lines(requirement, rules, judged):
    """The summary, before the line that says what was saved: the requirement, the system's totals, what the records show and
    who decides. At most four lines."""
    requirement, _ = checked_reads(requirement, rules)
    t = requirement["added_by_the_operator"]
    rows = quote_rows(requirement, rules, judged)
    lines = ["%s from %s %s, received on %s: %s site line%s keyed by the sales team; account manager %s." % (
        requirement["id"], requirement["customer_id"], requirement["customer_name"], when(requirement["received"]),
        len(requirement["lines"]), "" if len(requirement["lines"]) == 1 else "s", requirement["account_manager"])]
    lines.append("%s %s" % (_plain(t["lines_covered_sentence"]), _plain(t["monthly_total_sentence"])))
    third = "%s %s" % (_plain(t["total_for_the_term_sentence"]), _plain(t["connection_charges_sentence"]))
    if t.get("total") is not None:
        third += " " + _plain(t["total_sentence"])
    lines.append(third)
    open_rows = [r for r in rows if r["mark"] != "confirmed"]
    if not open_rows:
        lines.append("Every line is confirmed and priced, and the text asks for nothing the price rules leave out. The account manager "
                     "and the pricing desk approve the quote; nothing is sent.")
    else:
        said = []
        for r in open_rows:
            label = "line %s" % r["line"] if r["line"] else r["asked"].split(":")[0]
            said.append("%s, %s" % (label, r["mark"]))
        decides = ("the pricing desk decides what is marked for it, and the account manager and the pricing desk approve the quote"
                   if any(r["mark"] in ("for the pricing desk", "rules silent") for r in open_rows)
                   else "the account manager asks the customer, and the account manager and the pricing desk approve the quote")
        lines.append("Marked for a person: %s. Nothing is priced in the customer's place; %s; nothing is sent." % ("; ".join(said), decides))
    return lines


def save_body(requirement, rules, judged):
    """The body of save_quote_draft: the rows, the points, the proposal, the summary and the author."""
    requirement, _ = checked_reads(requirement, rules)
    rows = quote_rows(requirement, rules, judged)
    manager, desk = points(requirement, judged)
    body = {"rows": rows, "points_for_the_account_manager": manager, "points_for_the_pricing_desk": desk,
            "proposal": proposal(requirement, rows), "summary": "\n".join(summary_lines(requirement, rules, judged)), "drafted_by": AUTHOR}
    if any("_" in str(v) for row in rows for v in row.values()) or "_" in body["summary"]:
        raise SystemExit("A row or the summary of %s holds a word with an underscore, which the quote never shows. %s"
                         % (requirement["id"], NOTHING))
    return body


def render_reply(requirement, rules, judged, saved):
    """The reply in the shape the instructions set. Every row is written here, from the system's fields and the checked answer."""
    requirement, _ = checked_reads(requirement, rules)
    saved = _loaded(saved)
    body = save_body(requirement, rules, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The business system did not say that the quote draft of %s was saved. No reply was written." % requirement["id"])
    if (draft.get("requirement_id") != requirement["id"] or draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]
            or draft.get("summary") != body["summary"] or draft.get("drafted_by") != AUTHOR):
        raise SystemExit("The saved quote draft of %s, version %s, does not hold the quote that was checked. No reply was written. "
                         "Read the drafts saved on the requirement before relying on any of them." % (requirement["id"], draft["version"]))
    out = ["Summary"] + summary_lines(requirement, rules, judged) + [
        "Saved: the quote draft was saved as version %s. No quote was made and nothing was sent." % draft["version"],
        "", "Draft quote. For the account manager and the pricing desk. Not issued.", "",
        "| # | Site | Service and speed asked | Serviceability | Monthly price | Mark |", "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["site"], r["asked"], r["serviceability"], r["monthly_price"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])

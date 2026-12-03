"""Third-Party Risk Assessment, the code steps of the workflow. Plain Python, standard library only.

The simulated bank holds no supplier questionnaire and no read of its standards: the questionnaire arrives in the run's
message, and the standard is a document. So the requirements of MTB-STD-041 are written here as constants, each
copied from the standard word for word, and a test holds them to the document. There is no Tool step and nothing is
saved.

Code reads the questionnaire into its requirements, each with the supplier's answer and its evidence, and decides by
itself what fixed rules can decide: which requirements apply to the tier (clause 1.3), a blank answer (not answered),
an answer with no evidence (not met, clause 7.1), and every limit the standard sets, from the figures the evidence
gives (an age, a number of hours or days, a frequency, an amount, a date before the planned start). What only a reader
can give is what the evidence's words show beside the answer: whether they agree with it, cover every person or system
the requirement names, and show each condition it sets. The model step answers that, for each requirement that has an
answer and evidence, from a closed list of findings, with words copied from the evidence. Code holds the answer to the
evidence, sets each mark by fixed rules, writes every row, the Summary and the Recommendation line from the
questionnaire's own words and fixed sentences, and prints the model's words only as the whole sentences that hold them.

read_case(text)              the case: supplier, tier, service, case date, planned start and the questionnaire, or stops
question(case)               the question for the model: the requirements it judges, with their answers and evidence
check_answer(case, answer)   holds the model's answer to the evidence, or stops
assess(case, judged)         every row: the comparisons, the mark and its reasons
render_reply(case, answer)   the reply, in the shape the instructions set

A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date
from decimal import Decimal
from fractions import Fraction

STANDARD = "MTB-STD-041"
STANDARD_VERSION = "Version 1.2"
CLAUSES = {
    "1.2": "A supplier is tier 1 where its service is critical under MTB-POL-033, clause 2.1, or where it holds or can read customer information. Every other supplier is tier 2.",
    "1.3": "Every requirement below applies to a tier 1 supplier. Requirements 2.1, 2.4, 5.1 and 6.1 apply to a tier 2 supplier.",
    "2.1": "The supplier holds an independent security certification or audit report dated within the last 12 months.",
    "2.2": "Customer information is encrypted at rest and in transit.",
    "2.3": "Multi-factor authentication is required for every member of the supplier's staff who can reach the bank's information, not only for administrators and not only for remote access.",
    "2.4": "The supplier tells the bank of a security incident that affects the bank within 24 hours of detecting it.",
    "2.5": "The supplier has a penetration test carried out at least once a year, and closes critical findings within 30 days.",
    "3.1": "Customer information stays in Meridia unless the bank has agreed otherwise in writing. This covers backups.",
    "3.2": "The supplier lists its sub-processors and tells the bank at least 30 days before it adds or changes one.",
    "3.3": "At the end of the contract the supplier returns or deletes the bank's information within 60 days and gives a certificate.",
    "4.1": "The supplier has a business continuity plan that was tested within the last 12 months.",
    "4.2": "The recovery time objective for a tier 1 service is no longer than four hours.",
    "4.3": "Backups are tested at least twice a year.",
    "5.1": "The contract gives the bank the right to audit the supplier.",
    "5.2": "An exit plan is agreed before the service starts.",
    "5.3": "The contract gives the bank the right to be told of sub-contracting.",
    "5.4": "A tier 1 supplier holds liability insurance of at least USD 5 million.",
    "6.1": "Staff who can reach customer information have passed a background check.",
    "6.2": "Staff complete security training at least once a year.",
    "7.1": "The supplier answers the bank's questionnaire and gives evidence for each answer. An answer with no evidence, or with evidence that says something else, does not meet the requirement.",
    "7.3": "The Third-Party Risk Officer makes the recommendation: approve, approve with conditions, or do not approve.",
    "7.4": "A tier 1 supplier is approved by the Risk Committee, as MTB-POL-033, clause 5.1 requires. A tier 2 supplier is approved by the Head of Procurement.",
    "7.5": "A requirement that is not met can be accepted only as a recorded exception approved by the Risk Committee, with an end date.",
}
REQUIREMENTS = ("2.1", "2.2", "2.3", "2.4", "2.5", "3.1", "3.2", "3.3", "4.1", "4.2", "4.3", "5.1", "5.2", "5.3", "5.4", "6.1", "6.2")
TIER_2 = ("2.1", "2.4", "5.1", "6.1")
# Each limit a requirement sets: its kind, its figure and the words of the requirement that set it. A kind runs at most
# (age, hours, days) or at least (notice, frequency, amount); start is a date before the planned start of the service.
LIMITS = {
    "2.1": (("age", 12, "dated within the last 12 months"),),
    "2.4": (("hours", 24, "within 24 hours"),),
    "2.5": (("frequency", 1, "at least once a year"), ("days", 30, "within 30 days")),
    "3.2": (("notice", 30, "at least 30 days before"),),
    "3.3": (("days", 60, "within 60 days"),),
    "4.1": (("age", 12, "tested within the last 12 months"),),
    "4.2": (("hours", 4, "no longer than four hours"),),
    "4.3": (("frequency", 2, "at least twice a year"),),
    "5.2": (("start", 0, "before the service starts"),),
    "5.4": (("amount", 5000000, "at least USD 5 million"),),
    "6.2": (("frequency", 1, "at least once a year"),),
}
# The words of a frequency, and how many times a year each means. A phrase is matched as whole words.
FREQUENCIES = (("twice a year", 2), ("every six months", 2), ("every 6 months", 2), ("half-yearly", 2), ("quarterly", 4),
               ("every quarter", 4), ("monthly", 12), ("every month", 12), ("once a year", 1), ("every year", 1),
               ("each year", 1), ("annually", 1), ("annual", 1), ("yearly", 1), ("every two years", Fraction(1, 2)),
               ("every 2 years", Fraction(1, 2)))
NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
                "ten": 10, "eleven": 11, "twelve": 12}
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
          "December")
DATE = r"\b(\d{1,2}) (January|February|March|April|May|June|July|August|September|October|November|December) (\d{4})\b"
A_DATE = r"\d{1,2} (?:January|February|March|April|May|June|July|August|September|October|November|December) \d{4}"
BLOCK = r"(?m)^[ \t]*(\d\.\d)[ \t]+([^\n]*?)[ \t]*\n[ \t]*Answer:[ \t]*([^\n]*?)[ \t]*\n[ \t]*Evidence:[ \t]*([^\n]*?)[ \t]*$"
BLANK = ("", "left blank", "blank", "no answer", "none")
NO_EVIDENCE = ("", "none attached", "none", "no evidence", "no evidence attached")
FINDINGS = ("shows", "some_only", "says_other", "not_shown")
ASKED = ("no_evidence", "says_other", "no_figure", "not_shown")   # a row not met for one of these asks the supplier
TEXT_KEYS = ("text", "result", "output", "content", "response")
MET = "met"
PARTLY = "partly met"
NOT_MET = "not met"
NOT_ANSWERED = "not answered"
NOTHING = "No requirement was assessed, and nothing was marked or recommended."
NO_QUESTIONNAIRE = ("This workflow cannot assess a supplier without the supplier's questionnaire. The message holds no "
                    "answered questionnaire on the bank's standard MTB-STD-041: no requirement with an Answer line and "
                    "an Evidence line. %s" % NOTHING)
HEADING = "Draft assessment. For review by the third-party risk officer. Not issued."
TABLE_HEAD = ("| # | Requirement | Standard | Supplier's answer | Evidence relied on | Mark | Reason and what the officer "
              "should check |\n|---|---|---|---|---|---|---|")


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    """A, B and C."""
    items = list(items)
    return "" if not items else items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def day(d):
    """16 November 2026."""
    return "%d %s %d" % (d.day, MONTHS[d.month - 1], d.year)


def _date(text):
    found = re.match(DATE, text.strip())
    return date(int(found.group(3)), MONTHS.index(found.group(2)) + 1, int(found.group(1))) if found else None


def _months_before(d, months):
    """The same day the given number of months earlier, or the month's last day where it has no such day."""
    y, m = divmod(d.year * 12 + d.month - 1 - months, 12)
    last = (date(y + (m + 1) // 12, (m + 1) % 12 + 1, 1) - date(y, m + 1, 1)).days
    return date(y, m + 1, min(d.day, last))


def _whole_months(earlier, later):
    return (later.year - earlier.year) * 12 + later.month - earlier.month - (1 if later.day < earlier.day else 0)


def _flatten(text):
    """The message as lines of text. A form sent as JSON gives one line "<field>: <value>" for each field."""
    text = str(text or "")
    out, rest = [], text.strip()
    while rest.startswith("{"):
        try:
            value, end = json.JSONDecoder().raw_decode(rest)
        except ValueError:
            break
        if not isinstance(value, dict):
            break
        out += ["%s: %s" % (k, v) for k, v in value.items() if v not in (None, "")]
        rest = rest[end:].strip()
    return "\n".join(out + [rest])


def _one(values, what):
    found = sorted(set(values))
    if len(found) > 1:
        raise SystemExit("The message gives two different %s: %s. A run assesses one questionnaire. %s"
                         % (what, _and(found), NOTHING))
    return found[0] if found else None


def read_case(text):
    """The case in the message and the form's fields: the supplier, its tier, what it provides, the case date, the
    planned start and each requirement of the questionnaire with its answer and its evidence. The same value given
    twice is one value. No questionnaire, two different values, a clause answered twice in two ways, another standard,
    no case date or no tier stops the run."""
    text = _flatten(text)
    blocks = re.findall(BLOCK, text)
    if not blocks:
        raise SystemExit(NO_QUESTIONNAIRE)
    other = sorted(set(s.upper() for s in re.findall(r"\bMTB-STD-\d{3}\b", text, re.I)) - {STANDARD})
    if other:
        raise SystemExit("The message names %s. This workflow assesses a questionnaire against %s only, the standard "
                         "its code carries. %s" % (_and(other), STANDARD, NOTHING))
    items = {}
    for clause, asked, answer, evidence in blocks:
        item = {"question": asked, "answer": answer, "evidence": evidence}
        if items.get(clause, item) != item:
            raise SystemExit("The questionnaire answers %s twice, in two different ways. A run assesses one answer to each "
                             "requirement. %s" % (clause, NOTHING))
        items[clause] = item
    case_date = _one(re.findall(r"(?i)\bcase date:[ \t]*(%s)" % A_DATE, text), "case dates")
    if not case_date:
        raise SystemExit("The questionnaire gives no case date, so no date in it can be read. Its first line is to be "
                         "\"Case date:\" with the date, for example 16 November 2026. %s" % NOTHING)
    start = _one(re.findall(r"(?i)\bplanned start:[ \t]*(%s)" % A_DATE, text), "planned starts of the service")
    tier = _one(re.findall(r"(?im)^[ \t]*tier[ \t]*:?[ \t]*(?:tier[ \t]*)?([12])[ \t]*\.?[ \t]*$", text), "tiers")
    if not tier:
        raise SystemExit("The case states no tier. MTB-STD-041 clause 1.2 sets the tier, and the third-party risk officer "
                         "states it with the case, as \"Tier: Tier 1\" or \"Tier: Tier 2\". %s" % NOTHING)
    supplier = _one([_plain(s) for s in re.findall(r"(?im)^[ \t]*supplier[ \t]*:[ \t]*(\S[^\n]*)$", text)], "suppliers")
    service = _one([_plain(s) for s in re.findall(r"(?im)^[ \t]*(?:service|what the supplier provides to the bank)[ \t]*:"
                                                  r"[ \t]*(\S[^\n]*)$", text)], "services")
    return {"supplier": supplier, "tier": int(tier), "service": service, "case_date": _date(case_date),
            "planned_start": _date(start) if start else None, "items": items}


def applies(case):
    """The requirements that apply to the case's tier, in the standard's order (clause 1.3)."""
    return [c for c in REQUIREMENTS if case["tier"] == 1 or c in TIER_2]


def _blank(item):
    return item is None or item["answer"].strip().strip("()").strip().rstrip(".").lower() in BLANK


def _no_evidence(item):
    return item["evidence"].strip().strip("()").strip().rstrip(".").lower() in NO_EVIDENCE


def judged_by_the_model(case):
    """The requirements the model reads: those that apply, with an answer and with evidence."""
    items = case["items"]
    return [c for c in applies(case) if not _blank(items.get(c)) and not _no_evidence(items[c])]


def question(case):
    """The question for the model: each requirement it reads, in the standard's words, with the answer and evidence."""
    return {"supplier": case["supplier"] or "not named", "tier": case["tier"], "standard": STANDARD,
            "requirements": [{"clause": c, "requirement": CLAUSES[c], "answer": case["items"][c]["answer"],
                              "evidence": case["items"][c]["evidence"]} for c in judged_by_the_model(case)]}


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
    if not isinstance(answer, dict):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object. %s" % NOTHING)
    return answer


def _bare(words):
    """Copied words, compared without the marks around them: spaces, quotation marks and an end mark."""
    return str(words or "").strip().strip('"').strip().rstrip(".").strip().strip('"').strip()


def check_answer(case, answer):
    """The model's answer held to the evidence: one finding for each requirement it was asked, and no other, each from
    the closed list; for a finding other than shows, words copied letter for letter from that requirement's evidence.
    Any fault stops the run. Returns {clause: (finding, words)}."""
    answer = parse_answer(answer)
    asked = judged_by_the_model(case)
    given = answer.get("findings")
    if not isinstance(given, list):
        raise SystemExit("The model's answer was not accepted: it has no list of findings. %s" % NOTHING)
    faults, out, seen = [], {}, set()
    for f in given:
        clause = str(f.get("clause", "")).strip().rstrip(".") if isinstance(f, dict) else ""
        if clause not in asked:
            faults.append("it gives a finding for %s, which it was not asked" % (clause or "a requirement with no clause"))
            continue
        if clause in seen:
            faults.append("it gives %s twice" % clause)
            continue
        seen.add(clause)
        finding, words = f.get("finding"), f.get("words")
        if finding not in FINDINGS:
            faults.append("the finding of %s is %r, not one of %s" % (clause, finding, _and(FINDINGS)))
            continue
        evidence = case["items"][clause]["evidence"]
        if finding == "shows":
            if _bare(words):
                faults.append("it gives words for %s, which it finds shows what is asked" % clause)
                continue
        elif not _bare(words) or _bare(words) not in evidence:
            faults.append("the words it gives for %s are not words of that requirement's evidence" % clause)
            continue
        out[clause] = (finding, _bare(words) if finding != "shows" else None)
    missing = [c for c in asked if c not in seen]
    if missing:
        faults.append("it gives no finding for %s" % _and(missing))
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return out


def sentences_holding(evidence, words):
    """The whole sentences of the evidence that hold the words, without the quotation marks around them. A sentence
    ends at an end mark followed by a space or the end, or where a quotation opens after a colon."""
    spans, start = [], 0
    for m in re.finditer(r'[.?!]"?(?=\s|$)|:[ \t]*"', evidence):
        end = m.start() + 1
        spans.append((start, end))
        start = m.end()
    if evidence[start:].strip():
        spans.append((start, len(evidence)))
    at = evidence.find(words)
    found = [evidence[a:b].strip().strip('"').strip() for a, b in spans if a < at + len(words) and b > at]
    return " ".join(found)


def _number(text):
    return int(text) if text.isdigit() else NUMBER_WORDS[text.lower()]


def figures(kind, evidence):
    """Every figure of one kind the evidence gives, as (value, words)."""
    words = "|".join(NUMBER_WORDS)
    if kind == "hours":
        return [(_number(n), "%s hours" % n) for n in re.findall(r"(?i)\b(\d+|%s) hours?\b" % words, evidence)]
    if kind in ("days", "notice"):
        return [(_number(n), "%s days" % n) for n in re.findall(r"(?i)\b(\d+|%s) days?\b" % words, evidence)]
    if kind in ("age", "start"):
        return [(_date(" ".join(d)), " ".join(d)) for d in re.findall(DATE, evidence)]
    if kind == "frequency":
        low = evidence.lower()
        return [(times, phrase) for phrase, times in FREQUENCIES if re.search(r"\b%s\b" % re.escape(phrase), low)]
    if kind == "amount":
        out = []
        for n, million in re.findall(r"\bUSD ?(\d[\d,]*(?:\.\d+)?)( million)?\b", evidence):
            value = Decimal(n.replace(",", "")) * (1000000 if million else 1)
            out.append((value, "USD %s%s" % (n, million)))
        return out
    return []


def money(value):
    return "USD {:,.2f}".format(Decimal(value))


def _times(value):
    return "%s a year" % (value if Fraction(value).denominator == 1 else Fraction(value))


def compare(case, kind, limit, words, evidence, blank=False):
    """One limit held to the evidence: (the comparison written out, its result). The result is met, missed or not
    shown. Where the evidence gives several figures of the kind, the one least in the supplier's favour is compared."""
    at_least = kind in ("notice", "frequency", "amount")
    found = figures(kind, evidence) if evidence is not None else []
    head = "Limit: %s" % words
    if kind == "start" and case["planned_start"]:
        head = "Limit: %s, the planned start of %s" % (words, day(case["planned_start"]))
    if evidence is None:
        return "Supplier: %s. %s. No figure can be compared, so the limit is not shown." % (
            "the answer is left blank and no evidence is attached" if blank else "no evidence attached", head), "not shown"
    if not found:
        return "Supplier: the evidence gives no figure for it. %s. No figure can be compared, so the limit is not shown." % head, "not shown"
    if kind == "start":
        value, said = max(found)
    else:
        value, said = min(found) if at_least else max(found)
    several = ""
    if len(set(v for v, _ in found)) > 1:
        several = " The evidence gives several (%s); the one least in the supplier's favour is compared." % _and(w for _, w in found)
    if kind == "age":
        cut = _months_before(case["case_date"], limit)
        ok = value >= cut
        line = ("Supplier: dated %s, %d whole months before the case date of %s.%s Limit: %s, so on or after %s. %s is %s %s, "
                "so the limit is %s." % (day(value), _whole_months(value, case["case_date"]), day(case["case_date"]), several,
                                         words, day(cut), day(value), "on or after" if ok else "before", day(cut),
                                         "met" if ok else "missed"))
    elif kind == "start":
        if not case["planned_start"]:
            return ("Supplier: dated %s.%s Limit: %s. The case gives no planned start of the service, so the date is not "
                    "compared, and a dated document is taken as shown." % (day(value), several, words), "met")
        ok = value < case["planned_start"]
        line = "Supplier: dated %s.%s %s. %s is %s %s, so the limit is %s." % (
            day(value), several, head, day(value), "before" if ok else "not before", day(case["planned_start"]),
            "met" if ok else "missed")
    elif kind == "frequency":
        ok = value >= limit
        line = "Supplier: %s, %s.%s %s, %s. %s is %s %s, so the limit is %s." % (
            said, _times(value), several, head, _times(limit), _times(value).split()[0], "not less than" if ok else "less than",
            _times(limit).split()[0], "met" if ok else "missed")
    elif kind == "amount":
        ok = value >= limit
        line = "Supplier: %s.%s Limit: at least %s. %s is %s %s, so the limit is %s." % (
            money(value), several, money(limit), money(value), "not less than" if ok else "less than", money(limit),
            "met" if ok else "missed")
    else:
        unit = "hours" if kind == "hours" else "days"
        ok = value >= limit if at_least else value <= limit
        line = "Supplier: %d %s.%s Limit: %s %d %s. %d is %s %d, so the limit is %s." % (
            value, unit, several, "at least" if at_least else "at most", limit, unit, value,
            ("not less than" if ok else "less than") if at_least else ("not more than" if ok else "more than"), limit,
            "met" if ok else "missed")
    return line, "met" if ok else "missed"


def assess(case, judged):
    """Every row of the table, in the standard's order: the clause, the answer and evidence cells, the comparison
    lines, the mark, its reasons (each one of: blank, no_evidence, says_other, missed, no_figure, not_shown, some_only)
    and the sentences of the evidence the model's words sit in."""
    rows = []
    for n, clause in enumerate(applies(case), 1):
        item = case["items"].get(clause)
        blank = _blank(item)
        evidence = None if blank or _no_evidence(item) else item["evidence"]
        finding, words = judged.get(clause, (None, None))
        lines, results = [], []
        for kind, limit, said in LIMITS.get(clause, ()):
            line, result = compare(case, kind, limit, said, evidence, blank)
            lines.append(line)
            results.append((result, said))
        reasons = []
        if blank:
            reasons.append("blank")
        elif evidence is None:
            reasons.append("no_evidence")
        else:
            if finding == "says_other":
                reasons.append("says_other")
            if any(r == "missed" for r, _ in results):
                reasons.append("missed")
            if any(r == "not shown" for r, _ in results):
                reasons.append("no_figure")
            if finding == "not_shown":
                reasons.append("not_shown")
            if finding == "some_only":
                reasons.append("some_only")
        mark = NOT_ANSWERED if blank else PARTLY if reasons == ["some_only"] else NOT_MET if reasons else MET
        rows.append({"n": n, "clause": clause, "mark": mark, "reasons": reasons, "lines": lines,
                     "missed": [s for r, s in results if r == "missed"], "no_figure": [s for r, s in results if r == "not shown"],
                     "missing": item is None,
                     "answer": "Not in the questionnaire" if item is None else "Left blank" if blank else _plain(item["answer"]),
                     "evidence": "None attached" if evidence is None else _plain(evidence),
                     "quoted": sentences_holding(evidence, words) if words and evidence else ""})
    return rows


def _reason_cell(row):
    out = list(row["lines"])
    quoted = _plain(row["quoted"])
    for reason in row["reasons"]:
        out.append({
            "blank": ("The questionnaire holds no answer to this requirement: both the answer and its evidence are missing, "
                      "and nothing is filled in." if row["missing"] else
                      "The supplier left the answer blank: both the answer and its evidence are missing, and nothing is "
                      "filled in."),
            "no_evidence": "No evidence is attached. Under clause 7.1 an answer with no evidence does not meet the requirement.",
            "says_other": "The evidence says something other than the answer: \"%s\" Under clause 7.1 that does not meet "
                          "the requirement." % quoted,
            "missed": "A limit the requirement sets is missed (%s), so the requirement is not met." % _and(row["missed"]),
            "no_figure": "The evidence does not show the limit (%s), so the requirement is not met." % _and(row["no_figure"]),
            "not_shown": "The evidence does not show a condition the requirement sets: \"%s\"" % quoted,
            "some_only": "The evidence shows the control covers only some of the people or systems the requirement names: "
                         "\"%s\"%s" % (quoted, " Coverage of some but not all is partly met." if row["mark"] == PARTLY else ""),
        }[reason])
    if not row["reasons"]:
        out.append("The answer and the evidence both show what the requirement asks.")
    out.append({
        MET: "Check: that the evidence document is the one named and is current.",
        PARTLY: "Check: which people or systems the control does not cover.",
        NOT_ANSWERED: "Check: ask the supplier for the answer and its evidence.",
        NOT_MET: "Check: the evidence against the answer, and what the supplier must send or do.",
    }[row["mark"]])
    return _plain(" ".join(out))


def _todo(row):
    """What the supplier must send or do for one row of the Recommendation line."""
    if row["mark"] == NOT_ANSWERED:
        return "answer the requirement and send the evidence for it"
    if row["mark"] == PARTLY:
        return "extend the control to every person and system the requirement names, and send the evidence"
    out = []
    for reason in row["reasons"]:
        out.append({"no_evidence": "send the evidence for its answer",
                    "says_other": "send evidence that matches its answer, or correct the answer",
                    "missed": "meet the limit (%s) and send the evidence" % _and(row["missed"]),
                    "no_figure": "send evidence that shows the limit (%s)" % _and(row["no_figure"]),
                    "not_shown": "send evidence that shows the condition the requirement sets",
                    "some_only": "extend the control to every person and system the requirement names"}[reason])
    return "; ".join(out)


def recommendation(case, rows):
    """The one Recommendation line, chosen by the rules of the instructions in their order."""
    not_met = [r for r in rows if r["mark"] == NOT_MET]
    ask = [r for r in rows if r["mark"] == NOT_ANSWERED or set(r["reasons"]) & set(ASKED)]
    if len(not_met) >= 3:
        words = "do not recommend approval"
    elif ask:
        words = "ask the supplier for"
    elif not_met or [r for r in rows if r["mark"] == PARTLY]:
        words = "recommend approval with conditions"
    else:
        words = "recommend approval"
    listed = [r for r in rows if r["mark"] != MET]
    items = " ".join("%d. %s (%s): %s." % (n, r["clause"], r["mark"], _todo(r)) for n, r in enumerate(listed, 1))
    who = ("A tier 1 supplier is approved by the Risk Committee and not by the desk (clause 7.4)." if case["tier"] == 1 else
           "A tier 2 supplier is approved by the Head of Procurement and not by the desk (clause 7.4).")
    tail = " A requirement that is not met can be accepted only as a recorded exception approved by the Risk Committee, " \
           "with an end date (clause 7.5)." if not_met else ""
    return _plain("Recommendation: %s%s%s The third-party risk officer makes the recommendation (MTB-STD-041 clause 7.3). "
                  "%s%s" % (words, ": " if items else ".", " " + items if items else "", who, tail))


def render_reply(case, answer):
    """The reply in the shape the instructions set: the Summary, the table and the Recommendation line."""
    judged = check_answer(case, answer)
    rows = assess(case, judged)
    tier = case["tier"]
    which = ("every requirement applies to a tier 1 supplier." if tier == 1 else
             "requirements %s apply to a tier 2 supplier." % _and(TIER_2))
    summary = [
        "Supplier: %s. It provides: %s." % (case["supplier"] or "the case names no supplier",
                                            (case["service"] or "the case does not say").rstrip(".")),
        "Tier %d, as the case states. Clause 1.3 of %s decides the requirements that apply: %s" % (tier, STANDARD, which),
        "Case date: %s. %s" % (day(case["case_date"]), "Planned start of the service: %s." % day(case["planned_start"])
                               if case["planned_start"] else "The case gives no planned start of the service."),
        "The assessment uses only the questionnaire handed over and the bank's standard %s, %s." % (STANDARD, STANDARD_VERSION.lower()),
    ]
    table = [TABLE_HEAD] + ["| %d | %s | %s %s | %s | %s | %s | %s |" % (
        r["n"], CLAUSES[r["clause"]], STANDARD, r["clause"], r["answer"], r["evidence"], r["mark"], _reason_cell(r))
        for r in rows]
    return "\n".join(["Summary"] + summary + ["", HEADING, ""] + table + ["", recommendation(case, rows)])


if __name__ == "__main__":
    # python step.py case.txt                 prints the question for the model
    # python step.py case.txt answer.json     prints the reply
    case = read_case(open(sys.argv[1], encoding="utf-8").read())
    if len(sys.argv) == 3:
        print(render_reply(case, open(sys.argv[2], encoding="utf-8").read()))
    else:
        print(json.dumps(question(case), indent=1))

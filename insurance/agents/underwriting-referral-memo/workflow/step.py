"""Underwriting Referral Memo, the code steps of the workflow form. Plain Python, standard library only.

The underwriting system says whether a referral is needed, which rules force it and which grade it goes to. The
model's one judgement is how each earlier referred risk bears on this one: whether it is the same kind of risk, which
fact its decision rested on, and whether that fact is there in this referral. It answers with marks and with words
copied from what was read. The code here does the rest:

find_referral_id(message)                         the one referral id in the message
prepare(referral, search, asked_for)              checks the two reads, cuts the precedents and builds the question
check_answer(referral, search, answer)            holds the model's answer to what was read, or stops
save_body(referral, search, judged)               the body of save_referral_memo
render_reply(referral, search, judged, saved)     the reply, in the shape the chat form's instructions set

referral is what get_underwriting_referral returns, search what search_referral_precedents returns for the class of
the referral, and saved what save_referral_memo returns. A function that cannot go on stops with one plain sentence
(SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date

REFERRAL_ID = r"\bREF-\d{4}\b"
MARKS = ("not alike", "agrees", "differs", "went against")   # the closed list the model chooses from, one for each precedent
BEARINGS = {"not alike": "not_alike", "agrees": "agrees", "differs": "differs_on_a_material_fact", "went against": "went_against"}
APPROVED = ("approved", "approved_with_conditions")
DECLINED = ("declined",)
HELD = ("yes", "no", "cannot tell")                          # whether the terms proposed here hold the conditions of a precedent
GRADES = ("assistant_underwriter", "underwriter", "senior_underwriter", "head_of_underwriting")
GUIDELINE_RULE = "RF-2"                                      # the referral rule on a risk outside a guideline
CHECKED = ("referral_needed", "refer_to_grade", "forced_by", "discount_percent")
QUOTE_LEAST = 10        # a quote is at least this long, unless it is the whole of a short field
QUOTE_MOST = 300        # and at most this long, so that it fits one cell
AUTHOR = "Underwriting Referral Memo (workflow form)"
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")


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


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def find_referral_id(message):
    """The one referral id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(REFERRAL_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one referral by its id, for example REF-6601. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def searched_rules(referral):
    """The rule ids the precedents are found by: each referral rule that forces the referral, and each guideline the
    risk is outside. None where the system says no referral is needed."""
    check = referral["authority_check"]
    if not check["referral_needed"]:
        return []
    return list(check["forced_by"]) + [o["rule_id"] for o in referral.get("outside_guidelines") or []]


def found_precedents(referral, search):
    """The cut of the search: the precedents of the referral's class that were forced by one of the searched rules or were
    outside one of them. This is the test the system's own filter by rule id makes, once for every rule."""
    rules = searched_rules(referral)
    return [p for p in search.get("items") or []
            if [r for r in rules if r in (p.get("forced_by") or []) or r in (p.get("outside_guidelines") or [])]]


def other_class(referral, precedent):
    """True where both records give a construction class and the two differ. Such a precedent is not alike, and the
    model is not asked about it."""
    mine, theirs = (referral.get("risk") or {}).get("construction_class"), precedent.get("construction_class")
    return bool(mine and theirs and mine != theirs)


def sources(referral):
    """The parts of the referral that hold words, by name. A fact of this risk is quoted from one of them."""
    out = {k: str(v) for k, v in (referral.get("risk") or {}).items() if isinstance(v, str) and v}
    terms = referral.get("proposed_terms") or {}
    if terms.get("conditions"):
        out["conditions"] = str(terms["conditions"])
    if referral.get("underwriter_note"):
        out["underwriter_note"] = str(referral["underwriter_note"])
    for o in referral.get("outside_guidelines") or []:
        out["note_on_%s" % o["rule_id"]] = str(o.get("note", ""))
    return out


def prepare(referral, search, asked_for=""):
    """Check the two reads, then build what the model is given: this risk, and each precedent it must judge. It is not
    given the authority check: it judges none of it."""
    referral, search = _loaded(referral), _loaded(search)
    if not isinstance(referral, dict) or not referral.get("referral_id"):
        if asked_for:
            raise SystemExit("The underwriting system holds no referral with the id %s. %s" % (asked_for, NOTHING))
        raise SystemExit("The referral was not read. %s" % NOTHING)
    referral_id = referral["referral_id"]
    if asked_for and referral_id != asked_for:
        raise SystemExit("The message names %s and the referral that was read is %s. %s" % (asked_for, referral_id, NOTHING))
    check = referral.get("authority_check")
    rules = check.get("rules") if isinstance(check, dict) else None
    faults = []
    if not isinstance(rules, list) or not rules or [r for r in rules if not r.get("rule_id") or not isinstance(r.get("applies"), bool) or not r.get("sentence")]:
        faults.append("the authority check has no rows, or a row with no yes or no and no sentence")
    elif check.get("forced_by") != [r["rule_id"] for r in rules if r["applies"]] or check.get("referral_needed") is not bool(check.get("forced_by")):
        faults.append("the authority check names forcing rules that are not the rows that apply")
    elif (check.get("refer_to_grade") in GRADES) is not check["referral_needed"] or (not check["referral_needed"] and check.get("refer_to_grade")):
        faults.append("the authority check gives no grade for a referral that is needed, or a grade for one that is not")
    elif not check.get("sentence") or not isinstance(check.get("discount_percent"), (int, float)):
        faults.append("the authority check has no closing sentence or no discount")
    if faults:
        raise SystemExit("The read of referral %s does not hold together: %s. No precedent was judged. %s" % (referral_id, "; ".join(faults), NOTHING))
    items = search.get("items") if isinstance(search, dict) else None
    ids = [p.get("precedent_id") for p in items] if isinstance(items, list) else None
    if ids is None or search.get("class_of_business") != referral.get("class_of_business") or search.get("rule_id") or search.get("searched_for") \
            or [p for p in items if p.get("class_of_business") != referral.get("class_of_business")] or len(ids) != len(set(ids)) or not all(ids):
        raise SystemExit("The search of earlier referred risks for referral %s is not a search of its class of business alone (%s). "
                         "No precedent was judged. %s" % (referral_id, _words(referral.get("class_of_business")), NOTHING))
    terms = dict(referral.get("proposed_terms") or {}, discount_percent_worked_out_by_the_system=check["discount_percent"])
    return {
        "referral_id": referral_id,
        "this_risk": {"class_of_business": _words(referral.get("class_of_business", "")), "insured": referral.get("insured", ""),
                      "risk": referral.get("risk") or {}, "proposed_terms": terms,
                      "outside_guidelines": referral.get("outside_guidelines") or [], "underwriter_note": referral.get("underwriter_note", "")},
        "parts_to_quote_from": sources(referral),
        "precedents_to_judge": [p for p in found_precedents(referral, search) if not other_class(referral, p)],
    }


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "precedents" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("precedents"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a list named precedents. %s" % NOTHING)
    return answer


def _quoted(quote, text, where, faults):
    """A quote must be words of the text it is said to come from, word for word."""
    text = _plain(text)
    if len(quote) > QUOTE_MOST or (len(quote) < QUOTE_LEAST and quote != text) or not quote:
        faults.append("the quote from %s is not between %d and %d characters long" % (where, QUOTE_LEAST, QUOTE_MOST))
    elif quote not in text:
        faults.append("the quote from %s is not in it word for word" % where)


def check_answer(referral, search, answer):
    """Hold the model's answer to the referral and the precedents that were read. Returns one judged row for each
    precedent found, in the system's order: the ones of another construction class as not alike, the rest with the
    model's mark and its quotes. Any fault stops the run before anything is saved."""
    referral, search, answer = _loaded(referral), _loaded(search), parse_answer(answer)
    found, parts = found_precedents(referral, search), sources(referral)
    asked = {p["precedent_id"]: p for p in found if not other_class(referral, p)}
    faults = []
    if answer.get("referral_id") != referral["referral_id"]:
        faults.append("it names referral %s and the referral read is %s" % (answer.get("referral_id"), referral["referral_id"]))
    rows = [row for row in answer["precedents"] if isinstance(row, dict)]
    if len(rows) != len(answer["precedents"]):
        faults.append("an entry of precedents is not an object")
    given = [row.get("precedent_id") for row in rows]
    for precedent_id in asked:
        if given.count(precedent_id) != 1:
            faults.append("precedent %s is %s" % (precedent_id, "missing" if precedent_id not in given else "given %d times" % given.count(precedent_id)))
    for precedent_id in sorted({str(x) for x in given if x not in asked}):
        faults.append("%s is not a precedent that was given to judge" % precedent_id)
    judged = {}
    for row in rows:
        precedent_id = row.get("precedent_id")
        if precedent_id not in asked:
            continue
        p, mark = asked[precedent_id], row.get("mark")
        rests_on, here, source, held = _plain(row.get("rests_on")), _plain(row.get("here")), row.get("here_source") or "", row.get("conditions_held") or ""
        if mark not in MARKS:
            faults.append('precedent %s has the mark "%s", which is not one of: %s' % (precedent_id, mark, ", ".join(MARKS)))
            continue
        if mark == "not alike":
            if rests_on or here or source or held:
                faults.append("precedent %s is marked not alike and still gives a fact, a quote or an answer on conditions" % precedent_id)
        else:
            _quoted(rests_on, "%s %s" % (p.get("summary", ""), p.get("conditions", "")), "the summary and the conditions of %s" % precedent_id, faults)
            if mark == "agrees" and p.get("decision") not in APPROVED:
                faults.append("precedent %s is marked agrees and its request was not approved" % precedent_id)
            if mark == "went against" and p.get("decision") not in DECLINED:
                faults.append("precedent %s is marked went against and its request was not declined" % precedent_id)
            if source in parts:
                _quoted(here, parts[source], "the part %s of the referral" % source, faults)
            elif source or here or mark != "differs":
                faults.append("precedent %s must show its fact in this referral with a quote from one of these parts: %s%s"
                              % (precedent_id, ", ".join(parts), " (for differs, both may be left empty)" if mark == "differs" else ""))
            wants = mark == "agrees" and p.get("decision") == "approved_with_conditions"
            if (held in HELD) is not wants or (held and not wants):
                faults.append("precedent %s must say whether the terms proposed here hold its conditions (%s) exactly when it is marked agrees "
                              "and was approved with conditions" % (precedent_id, ", ".join(HELD)))
        judged[precedent_id] = {"mark": mark, "rests_on": rests_on, "here": here, "here_source": source, "conditions_held": held, "by": "the model"}
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    out = []
    for p in found:
        row = judged.get(p["precedent_id"]) or {"mark": "not alike", "rests_on": "", "here": "", "here_source": "", "conditions_held": "", "by": "code"}
        out.append(dict(row, precedent_id=p["precedent_id"]))
    return out


def precedent_note(referral, precedent, j):
    """The fact that matches or differs, this risk first and then the precedent with its id."""
    risk, pid = referral.get("risk") or {}, precedent["precedent_id"]
    if j["by"] == "code":
        return "this risk: construction class %s; %s: construction class %s" % (risk.get("construction_class"), pid, precedent.get("construction_class"))
    if j["mark"] == "not alike":
        return "this risk: %s; %s: %s, another kind of premises or use" % (
            str(risk.get("occupancy") or risk.get("use") or "not stated").rstrip("."), pid, str(precedent.get("occupancy", "")).rstrip("."))
    note = 'this risk: %s; %s: "%s", on which its decision rests' % ('"%s"' % j["here"] if j["here"] else "not stated", pid, j["rests_on"])
    if j["conditions_held"]:
        note += "; whether the terms proposed here hold its conditions: %s" % j["conditions_held"]
    return note


def decision_words(precedent):
    """The decision taken on a precedent, who took it and when, in plain words."""
    by = precedent.get("decided_by") or {}
    conditions = ": %s" % str(precedent["conditions"]).rstrip(".") if precedent.get("conditions") else ""
    return "%s%s; decided by %s, %s, on %s" % (_words(precedent.get("decision", "")), conditions, by.get("name", ""), _words(by.get("grade", "")),
                                               long_date(precedent["decided_on"]))


def memo_rows(referral, search, judged):
    """The rows of the table: the risk, the terms, each referral rule, each guideline the risk is outside, and each
    precedent found or the one row that none was found. Each row: part, what the record gives, mark, note."""
    check, risk, terms = referral["authority_check"], referral.get("risk") or {}, referral.get("proposed_terms") or {}
    found = {p["precedent_id"]: p for p in found_precedents(referral, search)}
    asks = referral["asked_by"]
    parts = [referral["insured"], str(risk.get("occupancy") or risk.get("use") or "").rstrip(".")]
    if risk.get("construction_class"):
        parts.append("construction class %s (%s)" % (risk["construction_class"], str(risk.get("construction", "")).rstrip(".")))
    if risk.get("total_sum_insured") is not None:
        parts.append("total sum insured %s" % usd(risk["total_sum_insured"]))
    if risk.get("vehicles") is not None:
        parts.append("%s vehicles (%s)" % (risk["vehicles"], str(risk.get("vehicle_types", "")).rstrip(".")))
    if risk.get("sprinklers") is not None:
        parts.append("sprinklers: %s" % _words(risk["sprinklers"]))
    parts.append(str(risk.get("location") or risk.get("base") or ""))
    note = "%s notes: %s" % (asks["name"], referral.get("underwriter_note") or "nothing")
    if referral.get("submission_id"):
        note += "; submission %s" % referral["submission_id"]
    rows = [("The risk", "; ".join(p for p in parts if p), "stated", note),
            ("The terms proposed", "technical premium %s; proposed premium %s; discount %s; deductible %s; conditions: %s" % (
                usd(terms["technical_premium"]), usd(terms["proposed_premium"]), "{:,.2f} percent".format(check["discount_percent"]),
                usd(terms["deductible"]), terms.get("conditions") or "none"), "stated", "-")]
    for r in check["rules"]:
        rows.append(("%s %s" % (r["rule_id"], r.get("heading", "")), r["sentence"], "applies" if r["applies"] else "does not apply",
                     "To the %s." % _words(r["grade_needed"]) if r["applies"] and r.get("grade_needed") else "-"))
    for o in referral.get("outside_guidelines") or []:
        same = [pid for pid, p in found.items() if o["rule_id"] in (p.get("outside_guidelines") or [])]
        if not check["referral_needed"]:
            said = "No precedent was searched, because no referral is needed."
        else:
            said = "Outside the same guideline: %s." % ", ".join(same) if same else "No precedent is outside %s." % o["rule_id"]
        rows.append((o["rule_id"], o.get("note") or "-", "outside", said))
    for j in judged:
        p = found[j["precedent_id"]]
        gives = [str(p.get("occupancy", "")).rstrip(".")]
        if p.get("construction_class"):
            gives.append("construction class %s" % p["construction_class"])
        if p.get("total_sum_insured") is not None:
            gives.append("total sum insured %s" % usd(p["total_sum_insured"]))
        if p.get("sprinklers") is not None:
            gives.append("sprinklers: %s" % _words(p["sprinklers"]))
        gives += ["terms proposed: %s" % str(p.get("terms_proposed", "")).rstrip("."), "decision: %s" % decision_words(p)]
        rows.append(("%s %s" % (p["precedent_id"], p.get("insured", "")), "; ".join(g for g in gives if g), j["mark"], precedent_note(referral, p, j)))
    if check["referral_needed"] and not judged:
        rows.append(("Precedents", search.get("note") or "No earlier referred risk of this class of business was forced by or outside %s."
                     % ", ".join(searched_rules(referral)), "none found", "-"))
    return rows


def summary_lines(referral, judged):
    """The lines of the summary, without the line that says whether the draft was saved."""
    check, asks = referral["authority_check"], referral["asked_by"]
    if not check["referral_needed"]:
        precedents = "No precedent was searched, because no referral is needed."
        decides = "%s decides. The memo recommends no decision." % asks["name"]
    else:
        precedents = "Precedents: %s." % "; ".join("%s %s" % (j["precedent_id"], j["mark"]) for j in judged) if judged else "No precedent was found."
        decides = "The %s decides. The memo recommends no decision." % _words(check["refer_to_grade"])
    return ["Referral %s: %s, %s, asked by %s, %s, raised %s." % (referral["referral_id"], referral["insured"], _words(referral["class_of_business"]),
                                                                asks["name"], _words(asks["grade"]), long_date(referral["raised_on"])),
            check["sentence"], precedents, decides]


def save_body(referral, search, judged):
    """The body of save_referral_memo. Whether a referral is needed, the grade and the forcing rules are the system's."""
    referral, search = _loaded(referral), _loaded(search)
    check = referral["authority_check"]
    found = {p["precedent_id"]: p for p in found_precedents(referral, search)}
    forcing = list(check["forced_by"])
    if GUIDELINE_RULE in forcing:
        forcing += [o["rule_id"] for o in referral.get("outside_guidelines") or []]
    memo = ["%s. %s. %s" % (part, _plain(gives).rstrip("."), "" if note == "-" else _plain(note).rstrip(".") + ".") for part, gives, mark, note in memo_rows(referral, search, judged)]
    memo = [summary_lines(referral, judged)[0]] + [m.strip() for m in memo] + [check["sentence"], "This memo recommends no decision."]
    return {"referral_needed": "yes" if check["referral_needed"] else "no",
            "refer_to_grade": check["refer_to_grade"] if check["referral_needed"] else None,
            "forcing_rules": forcing,
            "precedents": [{"precedent_id": j["precedent_id"], "bearing": BEARINGS[j["mark"]],
                            "note": _plain("%s. %s" % (decision_words(found[j["precedent_id"]]), precedent_note(referral, found[j["precedent_id"]], j)))}
                           for j in judged],
            "memo": "\n\n".join(memo), "drafted_by": AUTHOR}


def render_reply(referral, search, judged, saved):
    """The reply in the chat form's shape. It is written only when the saved draft holds what was built and the system's
    own authority check stored with it is the check that was read."""
    referral, search, saved = _loaded(referral), _loaded(search), _loaded(saved)
    body, check = save_body(referral, search, judged), referral["authority_check"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The underwriting system did not say that the memo of referral %s was saved. No reply was written." % referral["referral_id"])
    if [(p.get("precedent_id"), p.get("bearing")) for p in draft.get("precedents") or []] != [(p["precedent_id"], p["bearing"]) for p in body["precedents"]] \
            or [draft.get(k) for k in ("referral_needed", "refer_to_grade", "forcing_rules", "drafted_by")] \
            != [body[k] for k in ("referral_needed", "refer_to_grade", "forcing_rules", "drafted_by")] \
            or draft.get("authority_check_by_the_system") != {k: check[k] for k in CHECKED}:
        raise SystemExit("The saved memo of referral %s, version %s, does not hold the precedents and the rules that were checked, or the system's "
                         "authority check has changed since the read. No reply was written. Read the memos saved on the referral before relying "
                         "on any of them." % (referral["referral_id"], draft["version"]))
    if check["referral_needed"]:
        proposal = "Proposal: refer to the %s: forced by %s" % (_words(check["refer_to_grade"]), " and ".join(check["forced_by"]))
    else:
        proposal = "Proposal: no referral needed: %s may decide it without a referral" % referral["asked_by"]["name"]
    out = ["Summary"] + summary_lines(referral, judged) + ["Saved: the draft memo was saved as version %s." % draft["version"],
                                                           "", "Draft referral memo. For the deciding underwriter. Not issued.", "",
                                                           "| # | Part | What the record gives | Mark | Note |", "|---|---|---|---|---|"]
    out += ["| %d | " % n + " | ".join(_plain(cell) for cell in row) + " |" for n, row in enumerate(memo_rows(referral, search, judged), start=1)]
    return "\n".join(out + ["", proposal])


if __name__ == "__main__":
    # python step.py referral.json search.json answer.json   prints the body of the save
    # python step.py "a message that names REF-6601"         prints the referral id
    if len(sys.argv) == 4:
        read = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:4]]
        prepare(read[0], read[1])
        print(json.dumps(save_body(read[0], read[1], check_answer(*read)), indent=1))
    else:
        print(find_referral_id(" ".join(sys.argv[1:])))

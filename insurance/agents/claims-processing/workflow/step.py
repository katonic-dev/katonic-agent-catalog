"""Claims Processing, the code steps of the workflow form. Plain Python, standard library only.

The model's judgement is what the file says about people: whether a person was injured, whether the file shows one
of the guide's signs of a vulnerable customer, and, only when rule HG-3 can turn on it, whether each checklist
document shows what it must. The claim record settles every other part of the four sorting rules, and the code
here applies the rules in order:

find_claim_id(message)                  the one claim id in the message
prepare(claim, guide, asked_for)        checks what was read and builds the question the model answers
check_answer(claim, answer)             holds the model's answer to what was read, or stops
sort_claim(claim, guide, judged)        the rows, from HG-1 down to the first rule that applies, and what it gives
save_body(claim, guide, judged)         the body of save_claim_triage, or a stop when the claim is for a handler
render_reply(claim, guide, judged, saved)   the reply, in the shape the chat form's instructions set

claim is what get_claim returns, guide what get_claims_handling_guide returns and saved what save_claim_triage
returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date

CLAIM_ID = r"\bCLM-\d{4}\b"
AUTHOR = "Claims Processing (workflow form)"
NOTHING = "Nothing was sorted or saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")
YES_NO = ("yes", "no", "cannot tell")                         # the closed list for a person injured and for a vulnerable customer
PACK_MARKS = ("shows it", "does not show it", "cannot tell")  # the closed list for a checklist document
NOTE_LIMIT = 200
QUOTE_LIMIT = 300
QUOTE_LEAST = 8
# The four sorting rules as this form was written against them, version 4 of the guide. The steps are fixed, so a
# guide that words a rule differently stops the run: the rules are never applied from this copy alone.
KNOWN_RULES = {
    "HG-1": {"applies_when": "The report or the file says a person was injured, or shows that the customer may be vulnerable. "
                             "Signs of a vulnerable customer: aged 75 or over and living alone; forced out of the home by the loss; "
                             "a recent bereavement; a serious illness; the customer says they cannot cope.",
             "track": "person first", "team": "senior adjuster", "severity": "high"},
    "HG-2": {"applies_when": "The estimate is USD 25,000 or more, or another party is involved, or the policy was not in force on the date of the loss.",
             "track": "complex", "team": "liability team when another party is involved, otherwise senior adjuster",
             "severity": "high when the estimate is USD 25,000 or more, otherwise medium"},
    "HG-3": {"applies_when": "The estimate is under USD 2,500 and every document on the checklist is received and meets what it must show.",
             "track": "fast track", "team": "fast-track team", "severity": "low"},
    "HG-4": {"applies_when": "No earlier rule applies.",
             "track": "standard", "team": "theft team for a theft of a vehicle, motor team for any other motor claim, property team for a home claim",
             "severity": "medium when the estimate is USD 2,500 or more, otherwise low"},
}
SIGNS = ("aged 75 or over and living alone", "forced out of the home by the loss", "a recent bereavement", "a serious illness",
         "the customer says they cannot cope")
COMPLEX_FROM = 25000   # HG-2: "The estimate is USD 25,000 or more"
FAST_UNDER = 2500      # HG-3: "The estimate is under USD 2,500". HG-4: "medium when the estimate is USD 2,500 or more"
STANDARD_TEAMS = (("motor_theft", "theft team", "a theft of a vehicle"), ("motor_", "motor team", "a motor claim that is not a theft of a vehicle"),
                  ("home_", "property team", "a home claim"))


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _line(value):
    """One line of text: no line break and no run of spaces."""
    return " ".join(str(value if value is not None else "").split())


def _plain(value):
    """One line of text that can stand in a table cell: no vertical bar."""
    return _line(value).replace("|", "/")


def usd(amount):
    return "USD {:,.2f}".format(amount)


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def find_claim_id(message):
    """The one claim id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CLAIM_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one claim by its id, for example CLM-4001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def sorting_rules(guide):
    """The four sorting rules of the guide that was read, by id. A guide that does not hold them as this form knows them stops the run."""
    rules = ((guide.get("sorting_rules") or {}).get("rules") if isinstance(guide, dict) else None) or []
    rules = [r for r in rules if isinstance(r, dict)]
    if [r.get("rule_id") for r in rules] != list(KNOWN_RULES):
        raise SystemExit("The claims handling guide that was read does not hold the sorting rules HG-1 to HG-4 in that order, "
                         "so the claim was not sorted. %s" % NOTHING)
    for rule in rules:
        for part, words in KNOWN_RULES[rule["rule_id"]].items():
            if _line(rule.get(part)) != words:
                raise SystemExit("Rule %s of the claims handling guide is no longer worded as these steps know it (%s), so the claim was "
                                 "not sorted. A person must bring the steps up to the guide. %s" % (rule["rule_id"], part.replace("_", " "), NOTHING))
    return {r["rule_id"]: r for r in rules}


def standard_team(claim):
    """The team rule HG-4 gives for the claim type, with the words for it. A claim type it gives no team for stops the run."""
    for start, team, words in STANDARD_TEAMS:
        if str(claim.get("claim_type") or "").startswith(start):
            return team, words
    raise SystemExit("Claim %s has a claim type that rule HG-4 gives no team for (%s), so the claim was not sorted. %s"
                     % (claim.get("claim_id"), _line(claim.get("claim_type_label")) or "none", NOTHING))


def sources(claim):
    """Every text of the file a quote may come from, by the name the model is given for it, with the words the reply uses for it."""
    out = {"description": {"label": "%s, the description" % claim["claim_id"], "what": "the description on the claim record",
                           "text": claim.get("description") or ""}}
    for n, note in enumerate(claim.get("notes") or [], start=1):
        label = "the note of %s by %s" % (long_date(note["date"]), _line(note.get("by")))
        out["note %d" % n] = {"label": label, "what": "a handler's note: " + label, "text": note.get("text") or ""}
    for doc in claim.get("documents") or []:
        if doc.get("readable", True) and doc.get("text"):
            out[doc["document_id"]] = {"label": doc["document_id"], "what": _line(doc.get("title")), "text": doc["text"]}
    return out


def facts(claim):
    """What the claim record settles of rules HG-2 to HG-4. A value is None where the record holds nothing."""
    estimate, party, cover = claim.get("estimate"), claim.get("third_party_involved"), claim.get("cover_on_loss_date") or {}
    return {"estimate": estimate if isinstance(estimate, (int, float)) and not isinstance(estimate, bool) else None,
            "another_party": party if isinstance(party, bool) else None,
            "in_force": cover.get("in_force") if isinstance(cover.get("in_force"), bool) else None,
            "cover_reason": _line(cover.get("reason"))}


def pack_to_judge(claim):
    """The checklist rows the model must judge: all of them when rule HG-3 can turn on what the documents show, otherwise none.
    HG-3 cannot turn on it when the record shows that HG-2 applies or is not settled, when the estimate is not under the
    amount of HG-3, or when a checklist document is not in the file or cannot be read."""
    f, checklist = facts(claim), claim.get("document_checklist") or []
    if f["estimate"] is None or f["estimate"] >= FAST_UNDER or f["another_party"] is not False or f["in_force"] is not True:
        return []
    if not checklist or not all(row.get("in_the_file") and row.get("readable") and row.get("document_id") for row in checklist):
        return []
    return list(checklist)


def prepare(claim, guide, asked_for=""):
    """Check the two reads, then build what the model is given: the texts of the file, the words of HG-1, and the documents to judge."""
    claim, guide = _loaded(claim), _loaded(guide)
    if not isinstance(claim, dict) or not claim.get("claim_id"):
        raise SystemExit("The claim was not read. %s" % NOTHING)
    if asked_for and claim["claim_id"] != asked_for:
        raise SystemExit("The message names %s and the claim that was read is %s. %s" % (asked_for, claim["claim_id"], NOTHING))
    rules = sorting_rules(guide)
    standard_team(claim)
    return {
        "claim_id": claim["claim_id"],
        "claim_type": claim.get("claim_type_label", ""),
        "date_of_the_loss": long_date(claim["loss_date"]),
        "what_the_policy_insures": claim.get("insured_item", ""),
        "rule_HG_1": rules["HG-1"]["applies_when"],
        "signs_of_a_vulnerable_customer": list(SIGNS),
        "texts": [{"source": key, "what_it_is": s["what"], "text": s["text"]} for key, s in sources(claim).items()],
        "documents_to_judge": [{"document_id": row["document_id"], "document": row.get("label", ""), "must_show": row.get("must_show", "")}
                               for row in pack_to_judge(claim)],
    }


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "injured" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("injured"), dict) or not isinstance(answer.get("vulnerable"), dict) \
            or not isinstance(answer.get("documents"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with injured, vulnerable and a list named documents. %s" % NOTHING)
    return answer


def _quote_fault(what, source, quote, texts, needed):
    """Why a quote cannot stand, or nothing. A quote must name a text of the file and be in it word for word."""
    if not source and not quote and not needed:
        return ""
    if source not in texts:
        return "%s names the source %s, which is not a text of the file" % (what, source or "(none)")
    if not QUOTE_LEAST <= len(quote) <= QUOTE_LIMIT:
        return "%s gives a quote that is not between %d and %d characters long" % (what, QUOTE_LEAST, QUOTE_LIMIT)
    if quote not in _line(texts[source]["text"]):
        return "%s gives a quote that is not in %s word for word" % (what, source)
    return ""


def _note_fault(what, note, needed):
    """Why a note cannot stand, or nothing. A note is one sentence of the model's own and holds no amount."""
    if needed and not note:
        return "%s has no note" % what
    if len(note) > NOTE_LIMIT:
        return "the note on %s is longer than %d characters" % (what, NOTE_LIMIT)
    if re.search(r"\d[\d,]*\.\d\d|USD", note):
        return "the note on %s holds an amount" % what
    return ""


def check_answer(claim, answer):
    """Hold the model's answer to the file that was read. Returns what was judged: injured, vulnerable with its signs,
    and one row for each document that was to be judged, in the checklist's order. Any fault stops the run before the save."""
    claim, answer = _loaded(claim), parse_answer(answer)
    texts, faults = sources(claim), []
    if answer.get("claim_id") != claim["claim_id"]:
        faults.append("it names claim %s and the claim read is %s" % (answer.get("claim_id"), claim["claim_id"]))

    judged = {}
    for name, what in (("injured", "the answer on a person injured"), ("vulnerable", "the answer on a vulnerable customer")):
        given = answer[name]
        mark, note = given.get("mark"), _line(given.get("note"))
        if mark not in YES_NO:
            faults.append('%s has the mark "%s", which is not one of: %s' % (what, mark, ", ".join(YES_NO)))
            continue
        faults.append(_note_fault(what, note, mark == "cannot tell"))
        judged[name] = {"mark": mark, "note": note}
    if "injured" in judged:
        source, quote = _line(answer["injured"].get("source")), _line(answer["injured"].get("quote"))
        faults.append(_quote_fault("the answer on a person injured", source, quote, texts, judged["injured"]["mark"] == "yes"))
        judged["injured"].update(source=source, quote=quote)
    if "vulnerable" in judged:
        signs = answer["vulnerable"].get("signs")
        signs = signs if isinstance(signs, list) else [None]
        if (judged["vulnerable"]["mark"] == "yes") != bool(signs):
            faults.append("the answer on a vulnerable customer must give at least one sign with the mark yes, and none with another mark")
        seen, kept = [], []
        for row in signs:
            sign = _line(row.get("sign")) if isinstance(row, dict) else ""
            if sign not in SIGNS:
                faults.append('"%s" is not one of the guide\'s signs of a vulnerable customer' % sign)
                continue
            if sign in seen:
                faults.append('the sign "%s" is given twice' % sign)
            seen.append(sign)
            source, quote = _line(row.get("source")), _line(row.get("quote"))
            faults.append(_quote_fault('the sign "%s"' % sign, source, quote, texts, True))
            kept.append({"sign": sign, "source": source, "quote": quote})
        judged["vulnerable"]["signs"] = kept

    wanted = {row["document_id"]: row for row in pack_to_judge(claim)}
    rows = [row for row in answer["documents"] if isinstance(row, dict)]
    if len(rows) != len(answer["documents"]):
        faults.append("an entry of documents is not an object")
    given = [row.get("document_id") for row in rows]
    for document_id in wanted:
        if given.count(document_id) == 0:
            faults.append("document %s is missing" % document_id)
        elif given.count(document_id) > 1:
            faults.append("document %s is given %d times" % (document_id, given.count(document_id)))
    for document_id in sorted({str(x) for x in given if x not in wanted}):
        faults.append("%s is not a document that was to be judged" % document_id)
    pack = {}
    for row in rows:
        document_id, mark = row.get("document_id"), row.get("mark")
        if document_id not in wanted:
            continue
        what, quote, note = "document %s" % document_id, _line(row.get("quote")), _line(row.get("note"))
        if mark not in PACK_MARKS:
            faults.append('%s has the mark "%s", which is not one of: %s' % (what, mark, ", ".join(PACK_MARKS)))
            continue
        faults.append(_quote_fault(what, document_id if quote or mark == "shows it" else "", quote, texts, mark == "shows it"))
        faults.append(_note_fault(what, note, mark != "shows it"))
        pack[document_id] = {"document_id": document_id, "label": _line(wanted[document_id].get("label")), "mark": mark, "quote": quote, "note": note}
    faults = [f for f in faults if f]
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    judged["pack"] = [pack[document_id] for document_id in wanted]
    return judged


def _joined(items):
    """Items in one cell, each once, in order."""
    return "; ".join(dict.fromkeys(x for x in items if x))


def sort_claim(claim, guide, judged):
    """Apply the sorting rules in order. Returns the rows from HG-1 down to the first rule that applies, and either what
    that rule gives (outcome "sort") or why the claim is for a handler (outcome "refer"). Every amount is the claim's."""
    claim = _loaded(claim)
    rules, f, texts, claim_id = sorting_rules(_loaded(guide)), facts(claim), sources(claim), claim["claim_id"]
    rows = []

    def row(rule_id, shows, source, applies, note):
        rows.append({"rule_id": rule_id, "shows": _joined(shows), "source": _joined(source), "mark": "applies" if applies else "does not apply", "note": note})

    def sort_as(team, severity):
        rule = rules[rows[-1]["rule_id"]]
        return {"outcome": "sort", "rows": rows, "rule_id": rule["rule_id"], "track": rule["track"], "team": team, "severity": severity,
                "reason": "%s (source: %s)" % (rows[-1]["shows"], rows[-1]["source"])}

    def refer(why):
        return {"outcome": "refer", "rows": rows, "why": why}

    # HG-1: a person injured, or a customer who may be vulnerable. This is the model's reading, held to its quotes.
    injured, vulnerable = judged["injured"], judged["vulnerable"]
    shows, source, why = [], [], []
    if injured["mark"] == "yes":
        shows.append('a person was injured: "%s"' % injured["quote"])
        source.append(texts[injured["source"]]["label"])
        why.append("The file says a person was injured.")
    for sign in vulnerable["signs"]:
        shows.append('a sign of a vulnerable customer, %s: "%s"' % (sign["sign"], sign["quote"]))
        source.append(texts[sign["source"]]["label"])
    if vulnerable["signs"]:
        why.append("The file shows that the customer may be vulnerable.")
    if shows:
        row("HG-1", shows, source, True, " ".join(why))
        return sort_as(rules["HG-1"]["team"], rules["HG-1"]["severity"])
    open_points = [x["note"] for x in (injured, vulnerable) if x["mark"] == "cannot tell"]
    if open_points:
        return refer("the file does not settle whether rule HG-1 applies: %s" % " ".join(open_points))
    row("HG-1", ["nobody was injured", "no sign of a vulnerable customer"],
        [texts[injured["source"]]["label"] if injured["source"] else "", claim_id], False,
        "The file says no person was injured and shows none of the guide's signs of a vulnerable customer.")

    # HG-2: the estimate, another party, cover on the date of the loss. The claim record settles each part.
    estimate, loss = f["estimate"], long_date(claim["loss_date"])
    big = estimate is not None and estimate >= COMPLEX_FROM
    money = "no estimate yet" if estimate is None else "the estimate is %s, %s %s" % (usd(estimate), "not under" if big else "under", usd(COMPLEX_FROM))
    party = {True: "another party is involved", False: "no other party is involved", None: "the record does not say whether another party is involved"}[f["another_party"]]
    cover = {True: "the policy was in force on %s: %s" % (loss, f["cover_reason"]), False: "the policy was not in force on %s: %s" % (loss, f["cover_reason"]),
             None: "the claims system gives no answer on cover on %s" % loss}[f["in_force"]]
    if big or f["another_party"] or f["in_force"] is False:
        if estimate is None:
            return refer("rule HG-2 applies (%s) and the file holds no estimate yet, so the severity it gives is not settled"
                         % (party if f["another_party"] else "the policy was not in force on %s" % loss))
        team = "liability team" if f["another_party"] else "senior adjuster"
        row("HG-2", [money, party, cover], [claim_id], True,
            "The team is the %s because %s. The severity is %s because the estimate is %s %s."
            % (team, party, "high" if big else "medium", "not under" if big else "under", usd(COMPLEX_FROM)))
        return sort_as(team, "high" if big else "medium")
    if None in (estimate, f["another_party"], f["in_force"]):
        return refer("the file does not settle whether rule HG-2 applies: %s" % _joined(
            [money if estimate is None else "", party if f["another_party"] is None else "", cover if f["in_force"] is None else ""]))
    row("HG-2", [money, party, cover], [claim_id], False,
        "The estimate is under %s, no other party is involved and the policy was in force on the date of the loss." % usd(COMPLEX_FROM))

    # HG-3: the estimate, then the pack. The pack is gone through only when the estimate is under the rule's amount.
    checklist = claim.get("document_checklist") or []
    if estimate >= FAST_UNDER:
        row("HG-3", ["the estimate is %s, not under %s" % (usd(estimate), usd(FAST_UNDER))], [claim_id], False,
            "The estimate is not under %s, so the pack was not gone through." % usd(FAST_UNDER))
    elif not checklist:
        return refer("the claims system gives no checklist of documents for the claim, so rule HG-3 is not settled")
    else:
        absent = ["%s: %s" % (_line(r.get("label")), "not in the file" if not r.get("in_the_file") else "%s cannot be read" % r.get("document_id"))
                  for r in checklist if not (r.get("in_the_file") and r.get("readable") and r.get("document_id"))]
        pack = judged["pack"]
        shows = ["the estimate is %s, under %s" % (usd(estimate), usd(FAST_UNDER))] + absent
        if absent:
            row("HG-3", shows, [claim_id], False, "Not every document on the checklist is received.")
        else:
            shows += ['%s %s %s: %s' % (p["document_id"], p["label"], {"shows it": "shows what it must", "does not show it": "does not show what it must",
                                                                   "cannot tell": "is not settled"}[p["mark"]],
                                        '"%s"' % p["quote"] if p["mark"] == "shows it" else p["note"]) for p in pack]
            ids = [claim_id] + [p["document_id"] for p in pack]
            if any(p["mark"] == "does not show it" for p in pack):
                row("HG-3", shows, ids, False, "Not every document on the checklist shows what it must.")
            elif any(p["mark"] == "cannot tell" for p in pack):
                return refer("the file does not settle whether rule HG-3 applies: %s" % " ".join(
                    "%s: %s" % (p["document_id"], p["note"]) for p in pack if p["mark"] == "cannot tell"))
            else:
                row("HG-3", shows, ids, True, "The estimate is under %s and every document on the checklist is in the file and shows what it must." % usd(FAST_UNDER))
                return sort_as(rules["HG-3"]["team"], rules["HG-3"]["severity"])

    # HG-4: no earlier rule applies. The claim type gives the team and the estimate gives the severity.
    team, words = standard_team(claim)
    severity = "medium" if estimate >= FAST_UNDER else "low"
    row("HG-4", ["no earlier rule applies", words, "the estimate is %s, %s" % (usd(estimate), ("%s or more" if severity == "medium" else "under %s") % usd(FAST_UNDER))],
        [claim_id], True, "The team is the %s because the claim is %s. The severity is %s because the estimate is %s %s."
        % (team, words, severity, "not under" if severity == "medium" else "under", usd(FAST_UNDER)))
    return sort_as(team, severity)


def save_body(claim, guide, judged):
    """The body of save_claim_triage. A claim that is for a handler has no rule to save: the run stops here and nothing is saved."""
    claim = _loaded(claim)
    result = sort_claim(claim, guide, judged)
    if result["outcome"] != "sort":
        raise SystemExit("Claim %s was not sorted and is for a handler: %s. Nothing was saved." % (claim["claim_id"], result["why"].rstrip(".")))
    return {"rule_id": result["rule_id"], "track": result["track"], "team": result["team"], "severity": result["severity"],
            "reason": result["reason"], "drafted_by": AUTHOR}


def render_reply(claim, guide, judged, saved):
    """The reply in the chat form's shape. It is written only when the saved draft holds what the rules gave."""
    claim, saved = _loaded(claim), _loaded(saved)
    body = save_body(claim, guide, judged)
    result = sort_claim(claim, guide, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The claims system did not say that the draft sorting for claim %s was saved. No reply was written." % claim["claim_id"])
    if [draft.get(k) for k in body] != list(body.values()):
        raise SystemExit("The saved draft for claim %s, version %s, does not hold the sorting that was checked. No reply was written. "
                         "Read the drafts on the claim before relying on any of them." % (claim["claim_id"], draft["version"]))
    f, loss = facts(claim), long_date(claim["loss_date"])
    file_shows = "%s; %s; %s." % (
        "No estimate yet" if f["estimate"] is None else "Estimate %s" % usd(f["estimate"]),
        {True: "another party is involved", False: "no other party is involved", None: "the record does not say whether another party is involved"}[f["another_party"]],
        {True: "the policy was in force on %s", False: "the policy was not in force on %s", None: "the claims system gives no answer on cover on %s"}[f["in_force"]] % loss)
    out = ["Summary",
           "Claim %s: %s, %s, loss on %s." % (claim["claim_id"], _line(claim.get("claimant")), _line(claim.get("claim_type_label")), loss),
           file_shows,
           "Rule %s applies first: %s, %s, severity %s." % (body["rule_id"], body["track"], body["team"], body["severity"]),
           "To decide: the claims handler reads the sorting and assigns the claim. The claim was assigned to nobody.",
           "Saved: the draft sorting was saved as version %s." % draft["version"],
           "", "Draft sorting. For the claims handler. Not issued.", "",
           "| # | Rule | What the file shows | Source | Mark | Note |", "|---|---|---|---|---|---|"]
    out += ["| " + " | ".join(_plain(cell) for cell in (n, r["rule_id"], r["shows"], r["source"], r["mark"], r["note"])) + " |"
            for n, r in enumerate(result["rows"], start=1)]
    out += ["", "Proposal: sort as %s, %s, severity %s, under %s" % (body["track"], body["team"], body["severity"], body["rule_id"])]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py claim.json guide.json answer.json   prints the body of the save
    # python step.py "a message that names CLM-4001"     prints the claim id
    if len(sys.argv) == 4:
        read = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:4]]
        prepare(read[0], read[1])
        print(json.dumps(save_body(read[0], read[1], check_answer(read[0], read[2])), indent=1))
    else:
        print(find_claim_id(" ".join(sys.argv[1:])))

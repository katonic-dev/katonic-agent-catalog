"""Periodic Review, the code steps of the workflow. Plain Python, standard library only.

The bank's onboarding system gives the review as fields: the profile the bank holds, the date of the last review, the
risk rating held, the bank's higher-risk countries, and each fresh document with its type, its own date and its age in
days at the bank's date. The screening service gives each hit with its entry id, its score and its own word on the date
of birth and the nationality. So code writes every row of the table, every line of the summary, the proposed rating with
its reason and the proposal line from those fields, and no model writes any of it.

What only a reader can give is what the fresh documents say: a document is text, a letter or a declaration as much as
an extract. The model step reads each document and gives, for each field of the profile that the document states, the
value and the line of the document it came from. Code holds that answer to the documents (the line letter for letter,
the value inside its line, the whole of a labelled line's value, an owner's share a number of its line) and compares
each value with the profile by a fixed rule. The model never compares and never writes a word of the reply.

find_review_id(message)                                   the one review id in the message
checked_review(review, asked_for)                         holds the read to the review asked for: the documents to read
prepare(review, documents)                                checks the documents read and builds the model's question
check_answer(review, documents, answer)                   holds the model's answer to the documents, or stops
screen_names(review, documents, judged)                   the four screenings to run, as the screening steps take them
save_body(review, documents, judged, screens)             the fields of save_refreshed_profile
render_reply(review, documents, judged, screens, saved)   the reply, in the shape the instructions set

review is what get_kyc_review returns, documents the list of what get_kyc_review_document returns for each document
read, screens the list of what screen_name returns for each screening, and saved what save_refreshed_profile returns.
A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from decimal import Decimal, InvalidOperation

REVIEW_ID = r"\bKYR-\d{4}\b"
AUTHOR = "Periodic Review (workflow form)"
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
AGREES = "agrees"
CHANGED = "changed"
MISSING = "missing"
PERSON = "needs a person"
RATINGS = ("standard", "medium", "high")
MAX_AGE = 90
SCREENS = 4
ORDINALS = ("one", "two", "three", "four")
THRESHOLD = Decimal(25)
FIELDS = {"individual": ("name", "date_of_birth", "nationality", "id_number", "address", "occupation", "employer", "source_of_funds"),
          "business": ("name", "registration_number", "address", "activity", "director", "owner")}
WORDS = {"name": "name", "date_of_birth": "date of birth", "nationality": "nationality", "id_number": "identity number",
         "address": "address", "occupation": "occupation", "employer": "employer", "source_of_funds": "source of funds",
         "registration_number": "registration number", "activity": "activity", "director": "directors", "owner": "owners"}
HELD = {"director": "directors", "owner": "owners"}
REVIEW_KEYS = ("review_id", "customer_id", "status", "last_review_date", "risk_rating", "held_profile", "customer",
               "fresh_documents", "higher_risk_countries", "read_on")
TEXT_KEYS = ("text", "result", "output", "content", "response")
ACCENTS = str.maketrans("àáâãäåçèéêëìíîïñòóôõöøùúûüýÿ", "aaaaaaceeeeiiiinoooooouuuuyy")
SERVICE_WORDS = {"match": "agrees", "differs": "differs", "unknown": "not known"}
TABLE_HEAD = "| # | Item | Checked against | The file shows | Source | Mark | Note |\n|---|---|---|---|---|---|---|"


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _bare(text):
    """Text as it is compared: no space at the ends and no end mark, which a model may add or drop."""
    return _plain(text).rstrip(".!?;,").strip()


def _once(items):
    out = []
    for i in items:
        if i not in out:
            out.append(i)
    return out


def _and(items):
    """A, B and C."""
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _upper_first(text):
    return text[:1].upper() + text[1:]


def when(stamp):
    """2026-11-22 as 22 Nov 2026."""
    stamp = str(stamp)
    return "%d %s %s" % (int(stamp[8:10]), MONTHS[int(stamp[5:7]) - 1], stamp[:4])


def _iso(text):
    """A date written 1965-09-04, 4 Sep 1965 or 4 September 1965, as 1965-09-04; None for anything else."""
    text = _bare(text)
    found = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", text)
    if found:
        return text
    found = re.fullmatch(r"(\d{1,2}) ([A-Za-z]+) (\d{4})", text)
    if found and found.group(2)[:3].title() in MONTHS:
        return "%s-%02d-%02d" % (found.group(3), MONTHS.index(found.group(2)[:3].title()) + 1, int(found.group(1)))
    return None


def _dated(text):
    """Every date written 2026-06-17 in a text, written 17 Jun 2026."""
    return re.sub(r"\b\d{4}-\d{2}-\d{2}\b", lambda m: when(m.group(0)), text)


def _tokens(text):
    return re.findall(r"[a-z0-9]+", _plain(text).lower().translate(ACCENTS))


def _key(field, value):
    """A value as two values are compared. Capital letters and accents are not differences; nor, in an address, the
    order of the words or Rd for Road; nor, in an identity number, a dash or a space."""
    if field == "date_of_birth" and _iso(value):
        return _iso(value)
    words = _tokens(value)
    if field == "id_number":
        return "".join(words)
    if field == "address":
        return " ".join(sorted("road" if w == "rd" else w for w in words))
    return " ".join(words)


def masked(value):
    """An identity number by its last four characters only."""
    chars = re.sub(r"[^A-Za-z0-9]", "", str(value))
    return "ending " + chars[-4:] if chars else "none"


def shown(field, value):
    """A value as the reply writes it."""
    if value in (None, ""):
        return "nothing held"
    if field == "id_number":
        return masked(value)
    if field == "date_of_birth" and _iso(value):
        return when(_iso(value))
    return _dated(_plain(value))


def _percent(value):
    try:
        found = Decimal(str(value).replace("percent", "").replace("%", "").strip())
    except (InvalidOperation, ValueError):
        return None
    return found if found.is_finite() else None


def _pct(value):
    """40 as 40 percent, 12.5 as 12.5 percent."""
    value = Decimal(str(value))
    return "%s percent" % (value.quantize(Decimal(1)) if value == value.to_integral_value() else value.normalize())


def _rating(text):
    return str(text or "").split()[0].lower() if str(text or "").split() else ""


def find_review_id(message):
    """The one review id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(m.upper() for m in re.findall(REVIEW_ID, message or "", re.I)))
    if len(found) != 1:
        raise SystemExit("The message must name one periodic review by its id, for example KYR-1001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_review(review, asked_for=""):
    """The read of the review, held to the review asked for: the ids of the fresh documents to read, or a stop."""
    review = _loaded(review)
    if not isinstance(review, dict) or not review.get("review_id"):
        raise SystemExit("The periodic review was not read. %s" % NOTHING)
    rid = review["review_id"]
    if asked_for and rid != asked_for:
        raise SystemExit("The message names %s and the review that was read is %s. %s" % (asked_for, rid, NOTHING))
    missing = [key for key in REVIEW_KEYS if key not in review]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the refreshed profile cannot be drafted from it. %s"
                         % (rid, ", ".join(missing), NOTHING))
    if review["status"] != "open":
        raise SystemExit("The onboarding system gives review %s as %s. A refreshed profile is drafted only on an open review. %s"
                         % (rid, _plain(review["status"]), NOTHING))
    kind = (review.get("customer") or {}).get("type")
    if kind not in FIELDS or not isinstance(review["held_profile"], dict):
        raise SystemExit("The read of %s gives no profile of an individual or a business. %s" % (rid, NOTHING))
    if _rating(review["risk_rating"]) not in RATINGS:
        raise SystemExit("The read of %s gives the risk rating %s, which is not standard, medium or high. %s"
                         % (rid, _plain(review["risk_rating"]), NOTHING))
    ids = [d.get("document_id") for d in review["fresh_documents"] if isinstance(d, dict) and d.get("document_id")]
    if not ids:
        raise SystemExit("Review %s lists no fresh document, so there is nothing to compare with the profile. %s" % (rid, NOTHING))
    if len(ids) > 2:
        raise SystemExit("Review %s lists %d fresh documents. This workflow reads one or two, so a person drafts this review. %s"
                         % (rid, len(ids), NOTHING))
    return {"document_one": ids[0], "document_two": ids[-1]}


def _countries(review):
    """The bank's higher-risk countries: each name and code, lower case, to the name as the bank writes it."""
    out = {}
    for entry in review.get("higher_risk_countries") or []:
        found = re.fullmatch(r"\s*(.+?)\s*(?:\((\w+)\))?\s*", str(entry))
        if found:
            out[" ".join(_tokens(found.group(1)))] = found.group(1)
            if found.group(2):
                out[found.group(2).lower()] = found.group(1)
    return out


def _risky(review, place):
    """The higher-risk country a place is in, by the last part of it (Gallowmere, Kharnovia is in Kharnovia), or ''."""
    last = str(place or "").split(",")[-1]
    return _countries(review).get(" ".join(_tokens(last)), "")


def _reads(review, documents):
    """The review and its documents, held to each other: each document of the review read once, in the review's order."""
    checked_review(review)
    review = _loaded(review)
    rid = review["review_id"]
    listed = [d["document_id"] for d in review["fresh_documents"]]
    got = {}
    for doc in [_loaded(d) for d in documents]:
        if not isinstance(doc, dict) or doc.get("review_id") != rid or doc.get("document_id") not in listed:
            raise SystemExit("A document that was read is not a fresh document of %s. %s" % (rid, NOTHING))
        got[doc["document_id"]] = doc
    if set(got) != set(listed):
        raise SystemExit("The documents that were read are not the fresh documents of %s (%s). %s" % (rid, ", ".join(listed), NOTHING))
    docs = []
    for did in listed:
        doc = got[did]
        lines = [_plain(x) for x in str(doc.get("text") or "").splitlines() if _plain(x)]
        if not lines:
            raise SystemExit("Document %s of %s holds no text to read. %s" % (did, rid, NOTHING))
        docs.append({"document_id": did, "doc_type": doc.get("doc_type", ""), "title": _plain(doc.get("title")),
                     "document_date": doc.get("document_date") or "", "age": doc.get("age_days_at_bank_date"), "lines": lines})
    return {"review": review, "kind": review["customer"]["type"], "docs": docs}


def prepare(review, documents):
    """The question for the model: the review's id, the kind of customer, and each document's lines. The profile the bank
    holds is not given: the model reads what the documents say and compares nothing."""
    r = _reads(review, documents)
    return {"review_id": r["review"]["review_id"], "customer_kind": r["kind"],
            "documents": [{"document_id": d["document_id"], "title": d["title"], "lines": d["lines"]} for d in r["docs"]]}


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "documents" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("documents"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a list of documents. %s" % NOTHING)
    return answer


def _label(line):
    """A line written as a label and a value (Supply address: 22 Barley Mill Lane): the two, or None."""
    found = re.match(r"([^:]{1,60}):\s+(.+)$", line)
    if found and len(found.group(1).split()) <= 5:
        return found.group(1).strip(), found.group(2)
    return None


def _span(value, line):
    """The value as the line writes it, letter for letter, or None when the line does not hold it."""
    value = _bare(value)
    at = line.lower().find(value.lower()) if value else -1
    return line[at:at + len(value)] if at >= 0 else None


def _judge_document(doc, kind, values, faults):
    """One document's answer, held to the document's lines."""
    did, lines = doc["document_id"], doc["lines"]
    bare_lines = [_bare(x).lower() for x in lines]
    out = {"document_id": did, "values": {}, "directors": [], "owners": []}
    for item in values:
        if not isinstance(item, dict):
            faults.append("an item of %s is not a field with a value" % did)
            continue
        field = _plain(item.get("field")).lower().replace(" ", "_")
        if field not in FIELDS[kind]:
            faults.append('the field "%s" of %s is not one of the list for a %s customer' % (_plain(item.get("field")), did, kind))
            continue
        said = _bare(item.get("line")).lower()
        if not said or said not in bare_lines:
            faults.append("the line given for %s in %s is not a line of the document, letter for letter" % (WORDS[field], did))
            continue
        number = bare_lines.index(said)
        line = lines[number]
        value = _span(item.get("value"), line)
        if not value:
            faults.append("the value given for %s in %s is not in its line" % (WORDS[field], did))
            continue
        if field == "owner":
            share = _percent(item.get("percent"))
            if share is None or not 0 < share <= 100 or share not in {Decimal(x) for x in re.findall(r"\d+(?:\.\d+)?", line)}:
                faults.append("the share of %s in %s is not a number of its line" % (value, did))
                continue
            country = _bare(item.get("country"))
            place = _span(country, line) if country else ""
            if place is None:
                faults.append("the country of %s in %s is not in its line" % (value, did))
                continue
            if any(_key("name", o["name"]) == _key("name", value) for o in out["owners"]):
                faults.append("%s gives the owner %s twice" % (did, value))
                continue
            out["owners"].append({"name": value, "percent": str(share), "country": place, "line": number + 1})
            continue
        if field == "director":
            if any(_key("name", x["name"]) == _key("name", value) for x in out["directors"]):
                faults.append("%s gives the director %s twice" % (did, value))
                continue
            out["directors"].append({"name": value, "line": number + 1})
            continue
        labelled = _label(line)
        if labelled and _bare(value).lower() != _bare(labelled[1]).lower():
            faults.append("the value of %s in %s is not the whole of what follows the label of its line" % (WORDS[field], did))
            continue
        if field in out["values"]:
            faults.append("%s gives %s twice" % (did, WORDS[field]))
            continue
        out["values"][field] = {"value": value, "line": number + 1, "label": labelled[0] if labelled else ""}
    if not values:
        faults.append("it gives no value from %s" % did)
    total = sum(Decimal(o["percent"]) for o in out["owners"])
    if out["owners"] and total != 100:
        faults.append("the owners of %s add up to %s, not 100 percent" % (did, _pct(total)))
    return out


def check_answer(review, documents, answer):
    """The model's answer held to the documents: every document answered once, every field one of the list, every line
    a line of its document letter for letter, every value inside its line. Returns each document's values, or stops."""
    r = _reads(review, documents)
    rid = r["review"]["review_id"]
    answer = parse_answer(answer)
    by_id = {d["document_id"]: d for d in r["docs"]}
    faults, seen, judged = [], [], {}
    if _bare(answer.get("review_id")) != rid:
        faults.append("it names review %s" % (_plain(answer.get("review_id")) or "none"))
    for item in answer["documents"]:
        did = _bare(item.get("document_id")) if isinstance(item, dict) else ""
        if did not in by_id:
            faults.append("it answers %s, which is not a fresh document of %s" % (did or "a document with no id", rid))
            continue
        if did in seen:
            faults.append("it answers %s twice" % did)
            continue
        seen.append(did)
        if not isinstance(item.get("values"), list):
            faults.append('"values" of %s is not a list' % did)
            continue
        judged[did] = _judge_document(by_id[did], r["kind"], item["values"], faults)
    for did in by_id:
        if did not in seen:
            faults.append("it does not answer %s" % did)
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(_once(faults)), NOTHING))
    return {"review_id": rid, "documents": [judged[d["document_id"]] for d in r["docs"]]}


def _source(did, line, label=""):
    return "%s, line %d%s" % (did, line, " (%s)" % label if label else "")


def _sentence(doc, line_number, value):
    """The whole sentence of a document's line that holds a value, dates written as day, month and year."""
    line = doc["lines"][line_number - 1]
    for part in re.split(r"(?<=[.!?])\s+", line):
        if value.lower() in part.lower():
            return _dated(part)
    return _dated(line)


def _accepted(r):
    """The documents whose values are compared: a proof of address older than the bank's 90 days, or with no date, is
    not accepted, and neither is what it says."""
    out = []
    for d in r["docs"]:
        if d["doc_type"] == "proof_of_address" and (not isinstance(d["age"], int) or d["age"] > MAX_AGE):
            continue
        out.append(d["document_id"])
    return out


def _built(review, documents, judged, screens=None):
    """Every row, every change and the rating, from the reads and the checked answer."""
    r = _reads(review, documents)
    rev, kind = r["review"], r["kind"]
    held = rev["held_profile"]
    docs = {d["document_id"]: d for d in r["docs"]}
    judged = _loaded(judged)
    if not isinstance(judged, dict) or judged.get("review_id") != rev["review_id"]:
        raise SystemExit("The checked answer is not that of %s. %s" % (rev["review_id"], NOTHING))
    ok = _accepted(r)
    answers = [j for j in judged["documents"] if j["document_id"] in ok]
    rows, changes, unchanged, uncovered, risks, asks = [], [], [], [], [], []

    def row(item, against, shows, source, mark, note):
        rows.append({"item": item, "against": against, "shows": shows, "source": source, "mark": mark, "note": note})

    for field in FIELDS[kind]:
        if field == "director":
            given = [j for j in answers if j["directors"]]
            if not given:
                if held.get("directors"):
                    uncovered.append(WORDS[field])
                continue
            have = held.get("directors") or []
            sets = _once([sorted(_key("name", x["name"]) for x in j["directors"]) for j in given])
            names = "; ".join(x["name"] for x in given[0]["directors"])
            source = "; ".join("%s, lines %s" % (j["document_id"], ", ".join(str(x["line"]) for x in j["directors"])) for j in given)
            against = "Profile the bank holds: " + ("; ".join(have) or "none")
            if len(sets) > 1:
                row("Directors", against, " / ".join("%s: %s" % (j["document_id"], "; ".join(x["name"] for x in j["directors"])) for j in given),
                    source, PERSON, "The fresh documents name different directors. Neither list is chosen: the officer checks which is right.")
            elif sets[0] == sorted(_key("name", x) for x in have):
                unchanged.append("directors")
                row("Directors", against, names, source, AGREES, "The fresh documents name the directors the profile holds.")
            else:
                changes.append({"field": "directors", "old_value": "; ".join(have) or "none", "new_value": names,
                                "source_document_id": given[0]["document_id"]})
                row("Directors", against, names, source, CHANGED,
                    "The directors differ from those the profile holds. The officer checks the change before sign-off.")
            continue
        if field == "owner":
            given = [j for j in answers if j["owners"]]
            if not given:
                if held.get("owners"):
                    uncovered.append(WORDS[field])
                continue
            have = [o for o in held.get("owners") or [] if isinstance(o, dict)]
            names = [o["name"] for o in have]
            for j in given:
                for o in j["owners"]:
                    if not any(_key("name", o["name"]) == _key("name", n) for n in names):
                        names.append(o["name"])
            for name in names:
                old = next((o for o in have if _key("name", o["name"]) == _key("name", name)), None)
                found = [(j["document_id"], next((o for o in j["owners"] if _key("name", o["name"]) == _key("name", name)), None)) for j in given]
                listed = [(did, o) for did, o in found if o]
                shares = _once([Decimal(o["percent"]) if o else Decimal(0) for _, o in found])
                places = _once([_key("name", o["country"]) for _, o in listed if o["country"]])
                against = "Profile the bank holds: " + ("%s, %s" % (_pct(old["percent"]), old.get("country") or "no country") if old else "not an owner")
                source = "; ".join(_source(did, o["line"]) for did, o in listed) or "; ".join(j["document_id"] for j in given)
                country = next((o["country"] for _, o in listed if o["country"]), "") or (old or {}).get("country", "")
                if not listed:
                    shows = "not on the fresh documents"
                else:
                    shows = " / ".join("%s: %s" % (did, "%s, %s" % (_pct(o["percent"]), o["country"] or "no country") if o else "not listed")
                                       for did, o in found) if len(shares) > 1 or len(places) > 1 else \
                        "%s, %s" % (_pct(listed[0][1]["percent"]), country or "no country")
                where = _risky(rev, country) if listed else ""
                if where:
                    risks.append("%s, an owner of %s, is in %s" % (name, _pct(max(shares)), where))
                if len(shares) > 1 or len(places) > 1:
                    mark, note = PERSON, "The fresh documents disagree on this owner. Neither is chosen: the officer checks which is right."
                else:
                    same = old is not None and listed and Decimal(str(old["percent"])) == shares[0] and \
                        (not places or _key("name", old.get("country", "")) == places[0])
                    if same:
                        mark, note = AGREES, "The fresh documents give the share and the country the profile holds."
                        unchanged.append("owner " + name)
                    else:
                        mark = CHANGED
                        if old is None:
                            note = "A new owner of %s, not in the profile the bank holds." % _pct(shares[0])
                        elif not listed:
                            note = "An owner in the profile the bank holds whom the fresh documents do not list."
                        else:
                            note = " ".join(
                                (["The share changed from %s to %s." % (_pct(old["percent"]), _pct(shares[0]))]
                                 if Decimal(str(old["percent"])) != shares[0] else []) +
                                (["The country changed from %s to %s." % (old.get("country") or "none", listed[0][1]["country"])]
                                 if places and _key("name", old.get("country", "")) != places[0] else []))
                        changes.append({"field": "owner " + name,
                                        "old_value": "%s, %s" % (_pct(old["percent"]), old.get("country") or "no country") if old else "not an owner",
                                        "new_value": shows, "source_document_id": (listed or [(given[0]["document_id"], None)])[0][0]})
                        note += " The officer checks the change before sign-off."
                if where:
                    mark = PERSON
                    note = note + " %s is on the bank's higher-risk list: the bank's rule asks for enhanced checks, which a person carries out, and the risk rating high." % where
                row("Owner " + name, against, shows, source, mark, note)
            continue
        given = [(j["document_id"], j["values"][field]) for j in answers if field in j["values"]]
        old = held.get(field)
        if not given:
            if old not in (None, ""):
                uncovered.append(WORDS[field])
            continue
        keys = _once([_key(field, v["value"]) for _, v in given])
        against = "Profile the bank holds: " + shown(field, old)
        source = "; ".join(_source(did, v["line"], v["label"]) for did, v in given)
        item = _upper_first(WORDS[field])
        if len(keys) > 1:
            row(item, against, " / ".join("%s: %s" % (did, shown(field, v["value"])) for did, v in given), source, PERSON,
                "The fresh documents disagree. Neither is chosen: the officer checks which is right.")
            continue
        did, v = given[0]
        if old not in (None, "") and keys[0] == _key(field, old):
            unchanged.append(WORDS[field])
            row(item, against, shown(field, v["value"]), source, AGREES,
                "The fresh document%s give%s what the profile holds." % (("s", "") if len(given) > 1 else ("", "s")))
            continue
        note = "The profile holds %s; %s gives %s. The officer checks the change before sign-off." % (shown(field, old), did, shown(field, v["value"]))
        if not v["label"]:
            note += " %s says: %s" % (did, _sentence(docs[did], v["line"], v["value"]))
        changes.append({"field": WORDS[field], "old_value": _plain(old) if old not in (None, "") else "nothing held",
                        "new_value": v["value"], "source_document_id": did})
        row(item, against, shown(field, v["value"]), source, CHANGED, note)

    for d in r["docs"]:
        if d["doc_type"] != "proof_of_address":
            continue
        rule = "The bank's rule: a proof of address dated within the last 90 days"
        if not isinstance(d["age"], int) or not d["document_date"]:
            asks.append("a proof of address that carries its date, dated within the last 90 days")
            row("Proof of address", rule, "no date", d["document_id"], MISSING,
                "The document carries no date, so it is not accepted as a proof of address and what it says is not compared.")
        elif d["age"] > MAX_AGE:
            asks.append("a proof of address dated within the last 90 days")
            row("Proof of address", rule, "dated %s, %d days old" % (when(d["document_date"]), d["age"]), d["document_id"], MISSING,
                "Older than 90 days, so it is not accepted as a proof of address and what it says is not compared.")
        else:
            row("Proof of address", rule, "dated %s, %d days old" % (when(d["document_date"]), d["age"]), d["document_id"], AGREES,
                "Within the 90 days of the bank's rule.")

    if kind == "individual":
        for field in ("nationality", "address"):
            values = [j["values"][field]["value"] for j in answers if field in j["values"]] or [held.get(field)]
            for value in _once(values):
                where = _risky(rev, value)
                if where:
                    risks.append("the customer's %s, %s, is in %s" % (WORDS[field], _plain(value), where) if field == "address"
                                 else "the customer's nationality is %s" % where)
    else:
        values = [j["values"]["address"]["value"] for j in answers if "address" in j["values"]] or [held.get("address")]
        for value in _once(values):
            where = _risky(rev, value)
            if where:
                risks.append("the company's address, %s, is in %s" % (_plain(value), where))
    risks = _once(risks)

    asked = screen_requests(review, documents, judged)
    hits = []
    if screens is not None:
        screens = [_loaded(s) for s in screens]
        if len(screens) != SCREENS:
            raise SystemExit("The workflow runs %d screenings and %d were given. %s" % (SCREENS, len(screens), NOTHING))
        for n, req in enumerate(asked[:SCREENS]):
            got = screens[n]
            query = got.get("query") if isinstance(got, dict) else None
            if not isinstance(got, dict) or not isinstance(got.get("items"), list) or not isinstance(query, dict) or \
                    [query.get(k, "") for k in ("name", "date_of_birth", "country")] != [req[k] for k in ("name", "date_of_birth", "country")]:
                raise SystemExit("Screening %d that was read is not the screening of %s. %s" % (n + 1, req["name"], NOTHING))
            by = "by " + _and(["name"] + (["date of birth"] if req["date_of_birth"] else []) + (["nationality"] if req["country"] else []))
            item = "Screening of %s, %s" % (req["name"], req["role"])
            if not got["items"]:
                row(item, "The bank's watchlist", "no hit", "Screening service", AGREES, "Screened %s. No entry of the list scores as a hit." % by)
                continue
            found = [h for h in got["items"] if isinstance(h, dict)]
            hits.append(req["name"])
            row(item, "The bank's watchlist",
                "%d hit%s: %s" % (len(found), "" if len(found) == 1 else "s",
                                  "; ".join("%s, %s, score %s" % (h.get("entry_id"), _plain(h.get("name")), h.get("score")) for h in found)),
                "Screening service, entr%s %s" % ("y" if len(found) == 1 else "ies", ", ".join(str(h.get("entry_id")) for h in found)),
                PERSON, "Screened %s. The screening service's word on each hit: %s. This workflow does not read the entries: the officer reads "
                        "each and decides whether it is the same person." % (by, "; ".join(
                            "%s, date of birth %s, nationality %s" % (h.get("entry_id"), SERVICE_WORDS.get(h.get("date_of_birth"), "not known"),
                                                                      SERVICE_WORDS.get(h.get("nationality"), "not known")) for h in found)))
        for req in asked[SCREENS:]:
            row("Screening of %s, %s" % (req["name"], req["role"]), "The bank's watchlist", "not screened", "; ".join(req["sources"]), PERSON,
                "This workflow screens %d names in a run. A person screens this owner." % SCREENS)

    old_rating = _rating(rev["risk_rating"])
    rating = "high" if risks else old_rating
    if risks:
        reason = ("Under the bank's rule, an owner, director or customer in a country on the higher-risk list needs enhanced checks "
                  "and the risk rating high: %s." % "; ".join(risks))
    else:
        reason = ("No owner, director or customer is in a country on the bank's higher-risk list, and the bank's rules in the review "
                  "give no other reason to change the rating. The rating stays %s." % old_rating)
    note = reason + (" A change of rating needs the approval of a named person before the review is completed." if rating != old_rating else "")
    row("Risk rating", "Profile the bank holds: %s" % old_rating, "proposed: %s" % rating,
        "The bank's rule on higher-risk countries, in review %s" % rev["review_id"], AGREES if rating == old_rating else PERSON, note)
    return {"r": r, "rows": rows, "changes": changes, "unchanged": unchanged, "uncovered": uncovered, "risks": risks, "asks": _once(asks),
            "rating": rating, "old_rating": old_rating, "reason": reason, "asked": asked, "hits": hits}


def screen_requests(review, documents, judged):
    """The names to screen, in order: the customer, or for a business the company and then every owner of 25 percent or
    more on the fresh documents. A person is screened with the date of birth and the nationality the fresh documents give,
    or else the profile; a country an owner lives in is not a nationality, so an owner is screened by name."""
    r = _reads(review, documents)
    held = r["review"]["held_profile"]
    judged = _loaded(judged)
    answers = [j for j in judged["documents"] if j["document_id"] in _accepted(r)]

    def value(field):
        found = _once([j["values"][field]["value"] for j in answers if field in j["values"]])
        return found[0] if len(found) == 1 else _plain(held.get(field) or "")

    if r["kind"] == "individual":
        return [{"name": value("name"), "date_of_birth": _iso(value("date_of_birth")) or "", "country": value("nationality"),
                 "role": "the customer", "sources": [j["document_id"] for j in answers]}]
    out = [{"name": value("name"), "date_of_birth": "", "country": "", "role": "the company", "sources": [j["document_id"] for j in answers]}]
    seen = []
    for j in answers:
        for o in j["owners"]:
            share = max(Decimal(x["percent"]) for k in answers for x in k["owners"] if _key("name", x["name"]) == _key("name", o["name"]))
            if share >= THRESHOLD and _key("name", o["name"]) not in seen:
                seen.append(_key("name", o["name"]))
                out.append({"name": o["name"], "date_of_birth": "", "country": "", "role": "owner of %s" % _pct(share),
                            "sources": [k["document_id"] for k in answers if any(_key("name", x["name"]) == _key("name", o["name"]) for x in k["owners"])]})
    return out


def screen_names(review, documents, judged):
    """The four screenings as the Tool steps take them: name_one, date_of_birth_one, country_one, and so on to the fourth. A run with
    fewer names screens the first name again in the slots left, and the reply counts it once."""
    asked = screen_requests(review, documents, judged)
    out = {}
    for n in range(SCREENS):
        req = asked[n] if n < len(asked) else asked[0]
        word = ORDINALS[n]
        out.update({"name_" + word: req["name"], "date_of_birth_" + word: req["date_of_birth"], "country_" + word: req["country"]})
    return out


def save_body(review, documents, judged, screens):
    """The fields of save_refreshed_profile: the review's id and the body of the draft."""
    b = _built(review, documents, judged, screens)
    return {"review_id": b["r"]["review"]["review_id"], "changes": b["changes"], "unchanged_fields": b["unchanged"],
            "proposed_risk_rating": b["rating"], "rating_reason": b["reason"], "drafted_by": AUTHOR}


def _proposal(b):
    if b["rating"] != b["old_rating"]:
        return ("Proposal: send the rating change for approval: %s, from %s, because %s. A named person must approve the change "
                "before the review is completed." % (b["rating"], b["old_rating"], "; ".join(b["risks"])))
    if b["asks"]:
        return "Proposal: ask the customer for %s." % "; ".join("%d. %s" % (n, x) for n, x in enumerate(b["asks"], 1))
    changed = _once(c["field"] for c in b["changes"])
    line = "Proposal: approve the refreshed profile for the reviewer's sign-off, %s." % (
        "with the changes to %s" % _and(changed) if changed else "nothing changed")
    if b["hits"]:
        line += " The screening hit%s on %s %s for the officer to decide first." % ("s" if len(b["hits"]) > 1 else "", _and(b["hits"]),
                                                                                    "are" if len(b["hits"]) > 1 else "is")
    return line


def _summary_lines(b):
    rev = b["r"]["review"]
    out = ["Customer: %s (%s). Review %s, last review %s." % (_plain(rev["customer"].get("name")), rev["customer_id"], rev["review_id"],
                                                               when(rev["last_review_date"]))]
    if b["changes"]:
        out.append("Changes: %s." % "; ".join(
            "%s, from %s to %s (%s)" % (c["field"], masked(c["old_value"]) if c["field"] == WORDS["id_number"] else _dated(c["old_value"]),
                                        masked(c["new_value"]) if c["field"] == WORDS["id_number"] else _dated(c["new_value"]),
                                        c["source_document_id"]) for c in b["changes"]))
    else:
        out.append("Changes: none.")
    screened = _once(req["name"] for req in b["asked"][:SCREENS])
    clear = [n for n in screened if n not in b["hits"]]
    parts = (["no hit for %s" % _and(clear)] if clear else []) + (["a hit for %s" % _and(b["hits"])] if b["hits"] else [])
    out.append("Screening: %s%s." % ("; ".join(parts), "; not screened: %s" % _and(req["name"] for req in b["asked"][SCREENS:])
                                      if b["asked"][SCREENS:] else ""))
    if b["rating"] != b["old_rating"]:
        out.append("Risk rating: %s held; %s proposed, because %s. A named person must approve the change before the review is completed."
                   % (b["old_rating"], b["rating"], "; ".join(b["risks"])))
    else:
        out.append("Risk rating: %s held; %s proposed." % (b["old_rating"], b["rating"]))
    out.append("Not covered by a fresh document: %s." % (_and(b["uncovered"]) if b["uncovered"] else "none"))
    return out


def render_reply(review, documents, judged, screens, saved):
    """The reply, written only when the system says the draft that was built is saved."""
    b = _built(review, documents, judged, screens)
    rid = b["r"]["review"]["review_id"]
    saved = _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(saved, dict) or saved.get("applied") is not True or not isinstance(draft, dict):
        raise SystemExit("The onboarding system did not say that the refreshed profile of %s was saved: %s. No reply is written."
                         % (rid, _plain(saved.get("detail") if isinstance(saved, dict) else saved)[:300] or "no answer"))
    body = save_body(review, documents, judged, screens)
    if any(draft.get(k) != body[k] for k in ("changes", "unchanged_fields", "proposed_risk_rating", "rating_reason")):
        raise SystemExit("The draft the onboarding system saved on %s does not hold the refreshed profile that was built. Read the "
                         "profile drafts on the review." % rid)
    lines = _summary_lines(b)
    lines.append("Saved: version %s of the refreshed profile, as a draft in the onboarding system. The review stays open, and the "
                 "customer's record and risk rating are not changed." % draft.get("version"))
    table = [TABLE_HEAD] + ["| %d | %s | %s | %s | %s | %s | %s |" % (n, x["item"], _plain(x["against"]), _plain(x["shows"]), _plain(x["source"]),
                                                                    x["mark"], _plain(x["note"]))
                            for n, x in enumerate(b["rows"], 1)]
    return "\n".join(["Summary"] + lines + ["", "Draft file. For the onboarding officer. Not issued.", ""] + table + ["", _proposal(b)])


if __name__ == "__main__":
    # python step.py "a message that names KYR-1001"   prints the review id
    print(find_review_id(" ".join(sys.argv[1:])))

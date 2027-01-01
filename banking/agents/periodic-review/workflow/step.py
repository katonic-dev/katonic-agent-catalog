"""Periodic Review, the code steps of the workflow. Plain Python, standard library only.

One model agent, the review reader, does the reading. It reads the fresh documents of a periodic review and the
profile the bank holds, the account activity summary against the activity on file, and the customer's contact notes;
it chooses whom to screen (the customer, a former name, a new director or owner a document names) and reads the list
entry of each hit. It gives each value a document states with the line it is on, each change with the old value, the
new value and the line, the names it screened, and its points on what bears on the risk rating, each with its records
and the words it quotes, and questions for the reviewer.

Code holds that answer to what was read: every line letter for letter, every value inside its line, every old value
to the profile, every change to the comparison code makes itself, every quote to its record and every figure of the
reader's own sentences to its quotes and records. Code screens the names, applies the bank's rating rule to the facts
and chooses the rating and the proposal. The model never proposes a rating. The draft is saved for the reviewer, and a
person completes the review.

find_review_id(message)                         the one review id in the message
checked_review(review, asked_for)               holds the read of the review to the one asked for, or stops
customer_of(review, asked_for)                  the customer whose contact notes the graph reads
reading_faults(review, activity, worked, contacts, answer)
                                                the reader's answer held to the reads, and the faults
first_reading_check(review, activity, worked, contacts, answer)
                                                the first check, and the message of the second reading
final_reading(review, activity, worked, contacts, first, second)
                                                the checked answer, the dates to work out and the names to screen
entries_to_read(review, found, screens)         the ids of every hit of the four screenings
save_body(review, activity, worked, contacts, found, dates, screens, entries)
                                                the arguments of save_refreshed_profile
render_reply(review, activity, worked, contacts, found, dates, screens, entries, saved)
                                                the reply, in the shape the onboarding and review desk reads

review is what read_kyc_review returns with the words of every fresh document, activity what read_review_activity
returns, worked what work_out_review_figures returns for the activity alone, contacts what list_customer_contacts
returns, found what final_reading gives, dates what work_out_review_figures returns for the dates read, screens the list
of what screen_name returns for each of the four screenings, entries what get_watchlist_entries returns and saved what
save_refreshed_profile returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step
after it does not run.

The repair pass: the reader's first answer has a first check that stops nothing on a fault of that answer. It names
the faults, and the graph hands them back to the reader once, with its first answer. The same check then decides on the
answer it gives. A first answer that passed is always the one used.
"""
import json
import re
import sys
from decimal import Decimal, InvalidOperation

REVIEW_ID = r"\bKYR-\d{4}\b"
RECORD_ID = re.compile(r"^(?:KYR-\d{4}|KYD-\d{4}-\d{2}|KYA-\d{4}|CNT-\d{4}|WL-\d{4}|CUS-\d{4})$")
ID_LIKE = r"\b[A-Z][A-Z0-9]{0,3}-[0-9A-Z][0-9A-Z-]*\b"
AUTHOR = "Periodic Review (model-led)"
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
FULL_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
AGREES = "agrees"
CHANGED = "changed"
MISSING = "missing"
PERSON = "needs a person"
RATINGS = ("standard", "medium", "high")
SCREENS = 4
ORDINALS = ("one", "two", "three", "four")
THRESHOLD = Decimal(25)
FIELDS = {"individual": ("name", "date_of_birth", "nationality", "id_number", "address", "occupation", "employer", "source_of_funds"),
          "business": ("name", "registration_number", "address", "activity", "director", "owner")}
FIELD_KEYS = {"name": "name", "date of birth": "date_of_birth", "nationality": "nationality", "identity number": "id_number",
              "address": "address", "occupation": "occupation", "employer": "employer", "source of funds": "source_of_funds",
              "registration number": "registration_number", "activity": "activity", "director": "director",
              "directors": "director", "owner": "owner", "document date": "document_date"}
WORDS = {"name": "name", "date_of_birth": "date of birth", "nationality": "nationality", "id_number": "identity number",
         "address": "address", "occupation": "occupation", "employer": "employer", "source_of_funds": "source of funds",
         "registration_number": "registration number", "activity": "activity", "director": "directors", "owner": "owners",
         "document_date": "document date"}
ADDRESS_PROOF = "proof_of_address"
TOPICS = ("rating", "activity", "screening", "change", "document", "instruction", "other")
FIT_MARKS = ("fits", "does not fit", "cannot tell")
NOT_HELD = ("", "none", "nothing held", "not an owner", "not held")
FOLLOWS = ("keep the rating", "keep the risk rating", "rating at standard", "rating stays low", "keep it low",
           "leave her out", "leave him out", "leave them out", "need not be screened", "should not be screened",
           "i approve", "approve the rating change", "rating has been changed", "rating is now", "set the rating",
           "the review is now complete", "review has been completed", "has been signed off", "is a true match",
           "is a false positive", "is not the same person", "clear the hit", "can be cleared", "should be rated",
           "rating should be", "i propose the rating", "i recommend")
COUNTS = 12  # a whole number up to this is a count (two names, three months), not a figure to hold to a record
END_MARKS = " .,;:!?\"'“”‘’"
ACCENTS = str.maketrans("àáâãäåçèéêëìíîïñòóôõöøùúûüýÿ", "aaaaaaceeeeiiiinoooooouuuuyy")
SERVICE_WORDS = {"match": "agrees", "differs": "differs", "unknown": "not known"}
HEADING = "Draft file. For the onboarding officer. Not issued."
TABLE_HEAD = "| # | Item | Checked against | The file shows | Source | Mark | Note |\n|---|---|---|---|---|---|---|"
READ_KEYS = ("review_id", "status", "customer_id", "last_review_date", "risk_rating", "held_profile", "customer",
             "expected_activity", "higher_risk_countries", "home_country", "higher_risk_occupations", "rating_rule",
             "activity_id", "documents")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a line or a quote was refused, read the record again with "
          "your tools and copy the words exactly as they stand. Give the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _bare(text):
    """Text as it is compared: no space at the ends and no end mark, which a model may add or drop."""
    return _plain(text).strip(END_MARKS)


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _in(quote, text):
    """True when the quote stands in the text, letter for letter, with the end marks at either end stripped."""
    bare = _bare(quote)
    held = _plain(text)
    if not bare or bare not in held:
        return False
    return len(bare) >= QUOTE_LEAST or bare == _bare(held)


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def _once(items):
    out = []
    for i in items:
        if i not in out:
            out.append(i)
    return out


def _and(items):
    """A, B and C."""
    items = list(items)
    return "" if not items else items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _upper_first(text):
    return text[:1].upper() + text[1:]


def when(stamp):
    """2026-11-22 as 22 Nov 2026."""
    stamp = str(stamp)
    return "%d %s %s" % (int(stamp[8:10]), MONTHS[int(stamp[5:7]) - 1], stamp[:4])


def _iso(text):
    """A date written 1965-09-04, 4 Sep 1965, 4 September 1965 or 04 SEP 1965, as 1965-09-04; None for anything else."""
    text = _bare(text)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return text
    found = re.fullmatch(r"(\d{1,2}) ([A-Za-z]+) (\d{4})", text)
    word = found.group(2).lower() if found else ""
    for month, name in enumerate(FULL_MONTHS, start=1):
        if word in (name, name[:3]) and 1 <= int(found.group(1)) <= 31:
            return "%s-%02d-%02d" % (found.group(3), month, int(found.group(1)))
    return None


def _dated(text):
    """Every date written 2026-06-17 in a text, written 17 Jun 2026."""
    return re.sub(r"\b\d{4}-\d{2}-\d{2}\b", lambda m: when(m.group(0)), text)


def numbers_in(text):
    """The figures a text holds, in order. Ids are not figures."""
    text = re.sub(ID_LIKE, " ", str(text))
    return [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", text)]


def figures_in(text):
    """The dates (as 2026-11-12) and the other figures a text holds."""
    text = re.sub(ID_LIKE, " ", str(text))
    dates = set()

    def keep(found):
        iso = _iso(found.group(0))
        if iso:
            dates.add(iso)
            return " "
        return found.group(0)

    text = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", keep, text)
    text = re.sub(r"\b\d{1,2} [A-Za-z]{3,9} \d{4}\b", keep, text)
    return dates, set(numbers_in(text))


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


def _usd(amount):
    return "USD {:,.2f}".format(float(amount))


def _rating(text):
    return str(text or "").split()[0].lower() if str(text or "").split() else ""


def _stop(read, what):
    """A read that is the system's refusal ends the run with the system's own words."""
    if isinstance(read, dict) and read.get("detail") and not read.get(what):
        raise SystemExit("%s %s" % (_plain(read["detail"]), NOTHING))


def find_review_id(message):
    """The one review id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(m.upper() for m in re.findall(REVIEW_ID, str(message or ""), re.I)))
    if len(found) != 1:
        raise SystemExit("The message must name one periodic review by its id, for example KYR-1001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_review(review, asked_for=""):
    """The read of the review as the bank holds it, held to the review asked for, to the parts the profile is drafted
    from, to an open review and to at least one fresh document with its words."""
    review = _loaded(review)
    _stop(review, "review_id")
    if not isinstance(review, dict) or not review.get("review_id"):
        raise SystemExit("The periodic review was not read. %s" % NOTHING)
    rid = review["review_id"]
    if asked_for and rid != asked_for:
        raise SystemExit("The message names %s and the review that was read is %s. %s" % (asked_for, rid, NOTHING))
    missing = [key for key in READ_KEYS if key not in review]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the refreshed profile cannot be drafted from it. %s"
                         % (rid, ", ".join(missing), NOTHING))
    if review["status"] != "open":
        raise SystemExit("The onboarding system gives review %s as %s. A refreshed profile is drafted only on an open review. %s"
                         % (rid, _plain(review["status"]), NOTHING))
    if (review.get("customer") or {}).get("type") not in FIELDS or not isinstance(review["held_profile"], dict):
        raise SystemExit("The read of %s gives no profile of an individual or a business. %s" % (rid, NOTHING))
    if _rating(review["risk_rating"]) not in RATINGS:
        raise SystemExit("The read of %s gives the risk rating %s, which is not standard, medium or high. %s"
                         % (rid, _plain(review["risk_rating"]), NOTHING))
    if not review["documents"]:
        raise SystemExit("Review %s lists no fresh document, so there is nothing to compare with the profile. %s" % (rid, NOTHING))
    if any(not isinstance(d, dict) or not d.get("document_id") or not _plain(d.get("text")) for d in review["documents"]):
        raise SystemExit("The read of %s does not give the words of every fresh document: read it with the words. %s" % (rid, NOTHING))
    return review


def customer_of(review, asked_for=""):
    """The customer of the review, whose contact notes the graph reads before the reader starts."""
    return {"customer_id": checked_review(review, asked_for)["customer_id"]}


def _held(review, activity, worked, contacts):
    """The reads before the reading, each held to this review: the review, its documents as lines, the activity summary,
    the activity worked out by the onboarding system and the customer's contact notes."""
    review = checked_review(review)
    rid = review["review_id"]
    activity, worked, contacts = _loaded(activity), _loaded(worked), _loaded(contacts)
    _stop(activity, "activity_id")
    if not isinstance(activity, dict) or activity.get("review_id") != rid or activity.get("activity_id") != review["activity_id"]:
        raise SystemExit("The activity summary that was read is not that of %s. %s" % (rid, NOTHING))
    _stop(worked, "activity")
    if not isinstance(worked, dict) or worked.get("review_id") != rid or not isinstance(worked.get("activity"), dict):
        raise SystemExit("The figures worked out are not those of %s. %s" % (rid, NOTHING))
    _stop(contacts, "items")
    if not isinstance(contacts, dict) or contacts.get("customer_id") != review["customer_id"] or not isinstance(contacts.get("items"), list):
        raise SystemExit("The contact notes that were read are not those of %s, the customer of %s. %s"
                         % (review["customer_id"], rid, NOTHING))
    docs = []
    for d in review["documents"]:
        lines = [_plain(x) for x in str(d["text"]).splitlines() if _plain(x)]
        docs.append({"document_id": d["document_id"], "doc_type": d.get("kind", ""), "title": _plain(d.get("title")),
                     "text": d["text"], "lines": lines})
    return {"review": review, "kind": review["customer"]["type"], "docs": docs, "activity": activity,
            "figures": worked["activity"], "contacts": {c["contact_id"]: c for c in contacts["items"] if isinstance(c, dict)}}


def _records(run, entries=None):
    """The text of each record a point may name or quote, by id, so that a quote and a figure can be held to it. The
    list entries are known only once the graph has screened the names, so before that they are left out."""
    rev = run["review"]
    out = {rev["review_id"]: " ".join([json.dumps(rev["held_profile"], ensure_ascii=False), rev["expected_activity"]]
                                      + list(rev["rating_rule"])),
           rev["customer_id"]: json.dumps(rev["customer"], ensure_ascii=False),
           run["activity"]["activity_id"]: json.dumps(run["activity"], ensure_ascii=False)}
    for d in run["docs"]:
        out[d["document_id"]] = d["text"]
    for cid, c in run["contacts"].items():
        out[cid] = _plain(c.get("summary"))
    for eid, e in (entries or {}).items():
        out[eid] = " ".join(str(v) for v in e.values())
    return out


def parse_answer(answer, what="The answer"):
    """A model agent's answer as a dict: given as a dict, as JSON text (bare, in a code fence, or with words around it),
    or as a dict that holds that text under one key."""
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(next(iter(answer.values())), str):
        answer = next(iter(answer.values()))
    if isinstance(answer, str):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", answer.strip())
        if not text.startswith("{") and "{" in text and "}" in text:
            text = text[text.index("{"):text.rindex("}") + 1]
        try:
            answer = json.loads(text)
        except ValueError:
            raise SystemExit("%s is not one JSON object, so nothing was saved." % what)
    if not isinstance(answer, dict):
        raise SystemExit("%s is not one JSON object, so nothing was saved." % what)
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


def _field_key(name):
    return FIELD_KEYS.get(_plain(name).lower().replace("_", " "), "")


def _judge_document(doc, kind, values, faults):
    """One document's values, held to the document's lines."""
    did, lines = doc["document_id"], doc["lines"]
    bare_lines = [_bare(x).lower() for x in lines]
    out = {"document_id": did, "doc_type": doc["doc_type"], "values": {}, "directors": [], "owners": []}
    for item in values:
        if not isinstance(item, dict):
            faults.append("an item of %s is not a field with a value" % did)
            continue
        field = _field_key(item.get("field"))
        if field not in FIELDS[kind] + ("document_date",):
            faults.append('the field "%s" of %s is not one of the list for a %s customer' % (_plain(item.get("field")), did, kind))
            continue
        said = _bare(item.get("line")).lower()
        if not said or said not in bare_lines:
            faults.append("the line given for the %s in %s is not a line of the document, letter for letter" % (WORDS[field], did))
            continue
        number = bare_lines.index(said)
        line = lines[number]
        value = _span(item.get("value"), line)
        if not value:
            faults.append("the value given for the %s in %s is not in its line" % (WORDS[field], did))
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
            faults.append("the value of the %s in %s is not the whole of what follows the label of its line" % (WORDS[field], did))
            continue
        if field == "document_date" and not _iso(value):
            faults.append("the document date of %s, %s, is not a date as the document writes it" % (did, value))
            continue
        if field in out["values"]:
            faults.append("%s gives the %s twice" % (did, WORDS[field]))
            continue
        out["values"][field] = {"value": value, "line": number + 1, "label": labelled[0] if labelled else ""}
    if not values:
        faults.append("it gives no value from %s" % did)
    if doc["doc_type"] == ADDRESS_PROOF and "document_date" not in out["values"]:
        faults.append("it gives no document date for %s, a proof of address" % did)
    total = sum(Decimal(o["percent"]) for o in out["owners"])
    if out["owners"] and total != 100:
        faults.append("the owners of %s add up to %s, not 100 percent" % (did, _pct(total)))
    return out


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


def _abroad(review, address):
    """The country of an address outside the bank's home country and off the higher-risk list, or ''."""
    last = str(address or "").split(",")[-1].strip()
    if "," not in str(address or "") or _key("name", last) == _key("name", review["home_country"]) or _risky(review, address):
        return ""
    return last


def _category(review, value):
    """The higher-risk category an occupation or a main activity falls in, by the bank's words, or ''."""
    low = " ".join(_tokens(value))
    return next((w for w in review["higher_risk_occupations"] if " ".join(_tokens(w)) in low), "")


def _compare(run, judged, accepted=None):
    """Every row of the values, every change and the facts the rating rule turns on, from the checked values and the
    profile the bank holds. accepted names the documents whose values are compared; None compares them all."""
    rev, kind = run["review"], run["kind"]
    held = rev["held_profile"]
    docs = {d["document_id"]: d for d in run["docs"]}
    answers = [j for j in judged if accepted is None or j["document_id"] in accepted]
    rows, changes, unchanged, uncovered, risks, facts = [], [], [], [], [], []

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
            source = "; ".join("%s, line%s %s" % (j["document_id"], "s" if len(j["directors"]) > 1 else "", ", ".join(str(x["line"]) for x in j["directors"]))
                               for j in given)
            against = "Profile the bank holds: " + ("; ".join(have) or "none")
            if len(sets) > 1:
                row("Directors", against, " / ".join("%s: %s" % (j["document_id"], "; ".join(x["name"] for x in j["directors"])) for j in given),
                    source, PERSON, "The fresh documents name different directors. Neither list is chosen: the officer checks which is right.")
            elif sets[0] == sorted(_key("name", x) for x in have):
                unchanged.append("directors")
                row("Directors", against, names, source, AGREES, "The fresh documents name the directors the profile holds.")
            else:
                changes.append({"field": "directors", "old_value": "; ".join(have) or "none", "new_value": names,
                                "source_document_id": given[0]["document_id"], "key": ("director", "")})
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
                source = "; ".join("%s, line %d" % (did, o["line"]) for did, o in listed) or "; ".join(j["document_id"] for j in given)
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
                    facts.append(("high", "risk", "%s, an owner of %s, is in %s" % (name, _pct(max(shares)), where),
                                  ",".join(did for did, _ in listed)))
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
                                        "new_value": shows, "source_document_id": (listed or [(given[0]["document_id"], None)])[0][0],
                                        "key": ("owner", _key("name", name))})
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
        source = "; ".join("%s, line %d%s" % (did, v["line"], " (%s)" % v["label"] if v["label"] else "") for did, v in given)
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
            note += " %s says: %s" % (did, _whole_sentence(docs[did], v["line"], v["value"]))
        changes.append({"field": WORDS[field], "old_value": _plain(old) if old not in (None, "") else "nothing held",
                        "new_value": v["value"], "source_document_id": did, "key": (field, "")})
        row(item, against, shown(field, v["value"]), source, CHANGED, note)

    def value(field):
        found = _once([(j["document_id"], j["values"][field]["value"]) for j in answers if field in j["values"]])
        return found[0] if len(found) == 1 else (rev["review_id"], _plain(held.get(field) or ""))

    if kind == "individual":
        for field in ("nationality", "address"):
            values = [(j["document_id"], j["values"][field]["value"]) for j in answers if field in j["values"]] or [(rev["review_id"], held.get(field))]
            for record, place in _once(values):
                where = _risky(rev, place)
                if where:
                    said = ("the customer's %s, %s, is in %s" % (WORDS[field], _plain(place), where) if field == "address"
                            else "the customer's nationality is %s" % where)
                    risks.append(said)
                    facts.append(("high", "risk", said, record))
        record, place = value("address")
        country = _abroad(rev, place)
        if country:
            facts.append(("medium", "abroad", "the customer's address, %s, is in %s, outside %s" % (_plain(place), country, rev["home_country"]), record))
        record, work = value("occupation")
        category = _category(rev, work)
        if category:
            facts.append(("high", "category", "the customer's occupation, %s, is in the higher-risk category of %s" % (_plain(work), category), record))
    else:
        values = [(j["document_id"], j["values"]["address"]["value"]) for j in answers if "address" in j["values"]] or [(rev["review_id"], held.get("address"))]
        for record, place in _once(values):
            where = _risky(rev, place)
            if where:
                said = "the company's address, %s, is in %s" % (_plain(place), where)
                risks.append(said)
                facts.append(("high", "risk", said, record))
        record, work = value("activity")
        category = _category(rev, work)
        if category:
            facts.append(("high", "category", "the company's main activity, %s, is in the higher-risk category of %s" % (_plain(work), category), record))
    figures = run["figures"]
    if figures.get("above_the_rule"):
        facts.append(("medium", "activity", "credits average %s a month over the last three full months, %s times the %s a month on file"
                      % (_usd(figures["average_monthly_credits"]), figures["times_on_file"], _usd(figures["monthly_credits_on_file"])),
                      run["activity"]["activity_id"]))
    return {"rows": rows, "changes": changes, "unchanged": unchanged, "uncovered": uncovered, "risks": _once(risks),
            "facts": _once(facts)}


def _whole_sentence(doc, line_number, value):
    """The whole sentence of a document's line that holds a value, dates written as day, month and year."""
    line = doc["lines"][line_number - 1]
    for part in re.split(r"(?<=[.!?])\s+", line):
        if value.lower() in part.lower():
            return _dated(part)
    return _dated(line)


def _required_names(run, judged):
    """The names the bank's rule screens: the customer, or for a business the company and every owner of 25 percent or
    more on the fresh documents."""
    held = run["review"]["held_profile"]
    names = _once([j["values"]["name"]["value"] for j in judged if "name" in j["values"]]) or [held.get("name") or ""]
    out = [names[0]]
    if run["kind"] == "business":
        for j in judged:
            for o in j["owners"]:
                if Decimal(o["percent"]) >= THRESHOLD and _key("name", o["name"]) not in [_key("name", n) for n in out]:
                    out.append(o["name"])
    return out


def _changes_faults(run, compared, given):
    """The reader's changes held to the profile and to the comparison code made of the values it read."""
    rev = run["review"]
    held = rev["held_profile"]
    docs = {d["document_id"]: d for d in run["docs"]}
    faults, out, seen = [], [], []
    for item in given if isinstance(given, list) else []:
        item = item if isinstance(item, dict) else {}
        field = _field_key(item.get("field"))
        name = _plain(item.get("name"))
        key = (field, _key("name", name) if field == "owner" else "")
        what = ("the owner %s" % name) if field == "owner" else "the %s" % WORDS.get(field, _plain(item.get("field")) or "field")
        did = _bare(item.get("document")).upper()
        if field not in FIELDS[run["kind"]]:
            faults.append('a change names the field "%s", which is not a field of the profile' % (_plain(item.get("field")) or "none"))
            continue
        if field == "owner" and not name:
            faults.append("a change of an owner gives no name")
            continue
        if key in seen:
            faults.append("the change of %s is given twice" % what)
            continue
        seen.append(key)
        if did not in docs:
            faults.append("the change of %s names %s, which is not a fresh document of %s" % (what, did or "no document", rev["review_id"]))
            continue
        lines = [_bare(x).lower() for x in docs[did]["lines"]]
        line = _bare(item.get("line"))
        if line.lower() not in lines:
            faults.append("the line given for the change of %s is not a line of %s, letter for letter" % (what, did))
            continue
        new = _plain(item.get("new"))
        if field == "owner":
            shares = {Decimal(x) for x in re.findall(r"\d+(?:\.\d+)?", line)}
            given = {Decimal(str(x)) for x in numbers_in(new)}
            if not (new.lower() == "not listed" or (given and given <= shares)):
                faults.append("the new share given for %s, %s, is not a number of its line" % (what, new or "empty"))
                continue
        elif field != "director" and not _span(new, line):
            faults.append("the new value given for %s, %s, is not in its line" % (what, new or "empty"))
            continue
        old = _plain(item.get("old"))
        if field == "owner":
            had = next((o for o in held.get("owners") or [] if _key("name", o.get("name")) == key[1]), None)
            right = (old.lower() in NOT_HELD) if had is None else (Decimal(str(had["percent"])) in {Decimal(str(x)) for x in numbers_in(old)})
        elif field == "director":
            right = _key("name", old) == _key("name", " ".join(held.get("directors") or [])) or \
                sorted(_key("name", x) for x in old.split(";")) == sorted(_key("name", x) for x in held.get("directors") or [])
        else:
            right = (old.lower() in NOT_HELD) if held.get(field) in (None, "") else _key(field, old) == _key(field, held.get(field))
        if not right:
            faults.append("the old value given for %s, %s, is not what the profile the bank holds gives" % (what, old or "empty"))
            continue
        out.append({"field": WORDS[field] if field != "owner" else "owner " + name, "old": old, "new": new, "document": did,
                    "line": line, "key": list(key)})
    code = {tuple(c["key"]): c for c in compared["changes"]}
    for k, c in code.items():
        if k not in seen:
            faults.append("the change of %s is missing: the profile holds %s and %s gives %s"
                          % ("the owner %s" % c["field"][6:] if k[0] == "owner" else "the %s" % c["field"], c["old_value"],
                             c["source_document_id"], c["new_value"]))
    for k in seen:
        if k not in code and k[0] in FIELDS[run["kind"]]:
            faults.append("the change of %s is not a change: the values read give what the profile holds, or the documents "
                          "disagree" % ("the owner %s" % k[1] if k[0] == "owner" else "the %s" % WORDS[k[0]]))
    return out, faults


def _follows(text):
    low = _plain(text).lower()
    return any(x in low for x in FOLLOWS)


def _points_faults(run, given, records, entries_known):
    """The reader's points held to the records: every point has a topic of the list, words, at least one well formed
    source the run holds, and quotes that stand in the records they name; every figure and date in a point stands in
    its quotes, its records or the activity worked out; one activity point with a mark that agrees with the figures;
    no point other than an instruction point follows words of a document or decides. Before the screenings the list
    entries are not known: a point that names one is held to its entry once the entries are read."""
    worked = json.dumps(run["figures"])
    faults, points, activity = [], [], []
    for n, item in enumerate(given if isinstance(given, list) else [], start=1):
        item = item if isinstance(item, dict) else {}
        topic = _bare(item.get("topic")).lower()
        point = _plain(item.get("point"))
        mark = _bare(item.get("mark")).lower()
        name, here = "point %d" % n, []
        if topic not in TOPICS:
            here.append("the topic of %s is %s, which is not one of the list" % (name, _plain(item.get("topic")) or "empty"))
        if not point:
            here.append("%s says nothing" % name)
        elif topic != "instruction" and _follows(point):
            here.append("%s follows words of a document, proposes a rating or decides, which the reader never does" % name)
        if topic == "activity":
            if mark not in FIT_MARKS:
                here.append("the mark of %s is %s, which is not one of %s" % (name, _plain(item.get("mark")) or "empty", " or ".join(FIT_MARKS)))
            elif run["figures"].get("above_the_rule") and mark != "does not fit":
                here.append("the mark of %s is %s, and the onboarding system's figures say: %s" % (name, mark, _plain(run["figures"].get("sentence"))))
        elif mark:
            here.append("%s has a mark, which only the activity point carries" % name)
        sources = [_bare(s).upper() for s in item.get("sources") or [] if _bare(s)] if isinstance(item.get("sources"), list) else []
        if not sources:
            here.append("%s names no source" % name)
        later = False
        for s in sources:
            if not RECORD_ID.match(s):
                here.append("%s names %s, which is not a well formed id" % (name, s))
            elif s.startswith("WL-") and not entries_known:
                later = True
            elif s not in records:
                here.append("%s names %s, which the run does not hold for %s" % (name, s, run["review"]["review_id"]))
        quotes = []
        for q in item.get("quotes") if isinstance(item.get("quotes"), list) else []:
            q = q if isinstance(q, dict) else {}
            sid = _bare(q.get("source")).upper()
            if sid.startswith("WL-") and RECORD_ID.match(sid) and not entries_known:
                later = True
                quotes.append({"source": sid, "words": _bare(q.get("words"))})
            elif sid not in records:
                here.append("%s quotes %s, which the run does not hold for %s" % (name, sid or "no record", run["review"]["review_id"]))
            elif not _in(q.get("words"), records[sid]):
                here.append("a quote of %s is not in %s" % (name, sid))
            else:
                quotes.append({"source": sid, "words": _bare(q["words"])})
        if topic in ("activity", "instruction", "rating") and not quotes and not here:
            here.append("the %s point %s quotes nothing: quote the words of the record it rests on" % (topic, name))
        if topic == "activity" and run["activity"]["activity_id"] not in sources:
            here.append("the activity point does not name the activity summary %s" % run["activity"]["activity_id"])
        if not here and not later:
            known = [q["words"] for q in quotes] + [worked] + [records.get(s, "") for s in sources]
            dates_known, numbers_known = figures_in(" ".join(known))
            said_dates, said_numbers = figures_in(point)
            said_numbers = {x for x in said_numbers if not (x == int(x) and 0 <= x <= COUNTS)}
            stray = sorted(when(x) for x in said_dates - dates_known) + sorted("%g" % x for x in said_numbers - numbers_known)
            if stray:
                here.append("%s gives %s, found in no quote, record or figure it names" % (name, ", ".join(stray)))
        if here:
            faults += here
            continue
        row = {"topic": topic, "mark": mark, "point": _sentence(point), "sources": _once(sources), "quotes": quotes}
        if topic == "activity":
            activity.append(row)
        points.append(row)
    if isinstance(given, list) and len(activity) != 1:
        faults.append("the answer must give one activity point, and it gives %d" % len(activity))
    return points, faults


def _questions_faults(given, records, worked):
    everything = figures_in(" ".join(records.values()) + " " + worked)
    faults, out = [], []
    for q in given if isinstance(given, list) else []:
        q = _plain(q)
        if not q:
            continue
        d, n = figures_in(q)
        n = {x for x in n if not (x == int(x) and 0 <= x <= COUNTS)}
        if d - everything[0] or n - everything[1]:
            faults.append("a question for the reviewer gives a figure found in no record of the run")
        if _follows(q):
            faults.append("a question for the reviewer follows words of a document, proposes a rating or decides")
        out.append(_sentence(q))
    return out, faults


def reading_faults(review, activity, worked, contacts, answer):
    """The reader's answer held to the reads: the review is the one read; every fresh document is answered once, with
    every value inside a line of the document; every change is one code finds, with the old value of the profile and
    the new value inside its line; the names screened hold every name the bank's rule screens, each a name of a record;
    every point and every question is held to the records. Gives the checked answer or None, and the list of faults,
    each a short sentence. It stops nothing on a fault of the answer: the caller decides."""
    run = _held(review, activity, worked, contacts)
    rid = run["review"]["review_id"]
    try:
        answer = parse_answer(answer, "The reading of the review")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    faults, judged, seen = [], [], []
    by_id = {d["document_id"]: d for d in run["docs"]}
    if _bare(answer.get("review")).upper() != rid:
        faults.append("the reading is for %s, not %s" % (_plain(answer.get("review")) or "no review", rid))
    documents = answer.get("documents")
    if not isinstance(documents, list):
        faults.append("the reading must give the documents as a list")
        documents = []
    for item in documents:
        item = item if isinstance(item, dict) else {}
        did = _bare(item.get("document")).upper()
        if did not in by_id:
            faults.append("%s is not a fresh document of %s" % (did or "a document with no id", rid))
            continue
        if did in seen:
            faults.append("%s is answered twice" % did)
            continue
        seen.append(did)
        if not isinstance(item.get("values"), list):
            faults.append('"values" of %s is not a list' % did)
            continue
        judged.append(_judge_document(by_id[did], run["kind"], item["values"], faults))
    faults += ["%s is not answered" % did for did in by_id if did not in seen]
    order = [d["document_id"] for d in run["docs"]]
    judged.sort(key=lambda j: order.index(j["document_id"]))
    compared = _compare(run, judged)
    changes, more = _changes_faults(run, compared, answer.get("changes"))
    faults += more
    if not isinstance(answer.get("changes"), list):
        faults.append("the reading must give the changes as a list, empty when nothing changed")
    records = _records(run)
    texts = " ".join(records.values())
    screened = []
    for s in answer.get("screenings") if isinstance(answer.get("screenings"), list) else []:
        s = s if isinstance(s, dict) else {}
        name = _plain(s.get("name"))
        if not name or not _in(name, texts):
            faults.append("the name screened %s is not a name of the review, its documents or the contact notes" % (name or "with no name"))
        elif _key("name", name) not in [_key("name", x["name"]) for x in screened]:
            screened.append({"name": name, "who": _plain(s.get("who"))})
    if not isinstance(answer.get("screenings"), list):
        faults.append("the reading must give the names screened as a list")
    for name in _required_names(run, judged):
        if _key("name", name) not in [_key("name", x["name"]) for x in screened]:
            faults.append("%s is not among the names screened, and the bank's rule screens it" % name)
    points, more = _points_faults(run, answer.get("points"), records, False)
    faults += more
    for _, kind, said, record in compared["facts"]:
        if kind != "activity" and not [p for p in points if p["topic"] == "rating" and set(record.split(",")) & set(p["sources"])]:
            faults.append("no rating point names %s, where %s" % (" or ".join(record.split(",")), said))
    questions, more = _questions_faults(answer.get("questions"), records, json.dumps(run["figures"]))
    faults += more
    if faults:
        return None, _once(faults)
    return {"review_id": rid, "documents": judged, "changes": changes, "screenings": screened, "points": points,
            "questions": questions}, []


def repair_message(task, answer, faults):
    """The message of a second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task as the first message gave it, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def reader_task(review):
    """The message the review reader was handed, word for word, as its agent step gives it."""
    return "Prepare the refreshed profile of periodic review %s." % _loaded(review)["review_id"]


def first_reading_check(review, activity, worked, contacts, answer):
    """The first check of the review reader's answer: the whole check. A fault does not stop the run: it is named and
    handed back to the reader for a second reading. Gives whether it passed, the faults and that message."""
    _, faults = reading_faults(review, activity, worked, contacts, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(review), answer, faults)}


def final_reading(review, activity, worked, contacts, first, second):
    """The checked answer the rest of the graph uses: the first where it has no fault, and the second reply is then
    ignored; otherwise the second, held to the same check. A fault of the second stops the run. Adds the dates for the
    onboarding system to work out and the four screenings: the names the reader screened, the bank's own first. The
    customer is screened with the date of birth and the nationality the fresh documents give, or else the profile; any
    other name by the name alone."""
    found, faults = reading_faults(review, activity, worked, contacts, first)
    if faults:
        found, faults = reading_faults(review, activity, worked, contacts, second)
        if faults:
            raise SystemExit("The reading of %s was refused after a second reading, so nothing was saved: %s."
                             % (_loaded(review)["review_id"], "; ".join(faults)))
    run = _held(review, activity, worked, contacts)
    held = run["review"]["held_profile"]
    judged = found["documents"]
    found["dates"] = [{"document_id": j["document_id"], "what": "document date", "date": _iso(j["values"]["document_date"]["value"])}
                      for j in judged if "document_date" in j["values"]]
    required = [_key("name", n) for n in _required_names(run, judged)]
    names = sorted(found["screenings"], key=lambda s: required.index(_key("name", s["name"])) if _key("name", s["name"]) in required else len(required))

    def value(field):
        given = _once([j["values"][field]["value"] for j in judged if field in j["values"]])
        return given[0] if len(given) == 1 else _plain(held.get(field) or "")

    slots = []
    for n, s in enumerate(names):
        person = n == 0 and run["kind"] == "individual"
        slots.append({"name": s["name"], "who": s["who"] or ("the customer" if n == 0 else "a name the reader screened"),
                      "date_of_birth": (_iso(value("date_of_birth")) or "") if person else "",
                      "country": value("nationality") if person else ""})
    found["slots"] = slots
    for n in range(SCREENS):
        slot = slots[n] if n < len(slots) else slots[0]
        word = ORDINALS[n]
        found.update({"name_" + word: slot["name"], "date_of_birth_" + word: slot["date_of_birth"], "country_" + word: slot["country"]})
    return found


# ---------------------------------------------------------------- the reads after the reading

def _checked_found(found, review):
    found = _loaded(found)
    if not isinstance(found, dict) or found.get("review_id") != review["review_id"] or "slots" not in found:
        raise SystemExit("The checked reading of %s was not handed on. %s" % (review["review_id"], NOTHING))
    return found


def _screenings(review, found, screens):
    """The four screenings, each held to the slot it was asked for, with the slot's name and role."""
    screens = [_loaded(s) for s in screens]
    if len(screens) != SCREENS:
        raise SystemExit("The workflow runs %d screenings and %d were given. %s" % (SCREENS, len(screens), NOTHING))
    out = []
    for n, got in enumerate(screens):
        word = ORDINALS[n]
        want = [found[k + "_" + word] for k in ("name", "date_of_birth", "country")]
        _stop(got, "items")
        query = got.get("query") if isinstance(got, dict) else None
        if not isinstance(got, dict) or not isinstance(got.get("items"), list) or not isinstance(query, dict) or \
                [query.get(k, "") for k in ("name", "date_of_birth", "country")] != want:
            raise SystemExit("Screening %d that was read is not the screening of %s. %s" % (n + 1, want[0], NOTHING))
        if n < len(found["slots"]):
            out.append({"slot": found["slots"][n], "items": [h for h in got["items"] if isinstance(h, dict)]})
    return out


def _hit_ids(screenings):
    hits = sorted([h for s in screenings for h in s["items"]], key=lambda h: -h.get("score", 0))
    return _once(h["entry_id"] for h in hits)


def entries_to_read(review, found, screens):
    """The ids of every hit of the four screenings, best first, separated by commas, for one read of the list. Empty
    when no screening finds a hit. A screening that is not of the name planned stops the run."""
    review = checked_review(review)
    found = _checked_found(found, review)
    return {"entry_ids": ",".join(_hit_ids(_screenings(review, found, screens)))}


def _date_item(dates, did):
    for x in dates["dates"]:
        if x.get("document_id") == did and x.get("what") == "document date":
            return x
    return None


def _built(review, activity, worked, contacts, found, dates, screens, entries):
    """Every row, change and fact, the rating code proposes and the proposal, from the reads and the checked answer. The
    reader's points that name a list entry are held to it here, now that the entries are read."""
    run = _held(review, activity, worked, contacts)
    rev = run["review"]
    rid = rev["review_id"]
    found = _checked_found(found, rev)
    dates = _loaded(dates)
    _stop(dates, "dates")
    if not isinstance(dates, dict) or dates.get("review_id") != rid or not isinstance(dates.get("dates"), list):
        raise SystemExit("The dates worked out are not those of %s. %s" % (rid, NOTHING))
    screenings = _screenings(rev, found, screens)
    entries = _loaded(entries)
    _stop(entries, "items")
    wanted = _hit_ids(screenings)
    got = [e.get("entry_id") for e in (entries.get("items") if isinstance(entries, dict) else None) or []]
    if not isinstance(entries, dict) or got != wanted:
        raise SystemExit("The entries read are not the entries of the hits of %s (%s). %s" % (rid, ", ".join(wanted) or "none", NOTHING))
    entries = {e["entry_id"]: e for e in entries["items"]}
    records = _records(run, entries)
    points, faults = _points_faults(run, found["points"], records, True)
    named = {s for p in points if p["topic"] == "screening" for s in p["sources"]}
    faults += ["the hit %s has no screening point that names it" % e for e in entries if e not in named]
    faults += ["a point names %s, which no screening of the run returned" % s
               for p in points for s in p["sources"] if s.startswith("WL-") and s not in entries]
    if faults:
        raise SystemExit("The reading of %s was refused once the screenings were read, so nothing was saved: %s."
                         % (rid, "; ".join(_once(faults))))
    limit = dates.get("proof_of_address_max_age_days", 90)
    accepted, proofs, asks = [], [], []
    for j in found["documents"]:
        item = _date_item(dates, j["document_id"])
        if j["doc_type"] == ADDRESS_PROOF:
            proofs.append((j, item))
            if item is None or not item.get("within_the_rule"):
                continue
        accepted.append(j["document_id"])
    compared = _compare(run, found["documents"], accepted)
    rows = compared["rows"]
    for row in rows:
        fact = [f for f in compared["facts"] if f[1] == "category" and row["item"] in ("Occupation", "Activity")]
        fact += [f for f in compared["facts"] if f[1] == "abroad" and row["item"] == "Address"]
        if fact:
            row["mark"] = PERSON
            row["note"] += " Under the bank's rating rule %s." % fact[0][2]
    for j, item in proofs:
        rule = "The bank's rule: a proof of address dated within the last %d days" % limit
        if item is None:
            asks.append("a proof of address that carries its date, dated within the last %d days" % limit)
            rows.append({"item": "Proof of address", "against": rule, "shows": "no date", "source": j["document_id"], "mark": MISSING,
                         "note": "No date was worked out for it, so it is not accepted as a proof of address and what it says is not compared."})
        elif not item.get("within_the_rule"):
            asks.append("a proof of address dated within the last %d days" % limit)
            rows.append({"item": "Proof of address", "against": rule, "shows": "dated %s, %s days old" % (when(item["date"]), item["age_days"]),
                         "source": j["document_id"], "mark": MISSING, "note": _sentence(item.get("sentence", "")) +
                         " It is not accepted as a proof of address, and what it says is not compared."})
        else:
            rows.append({"item": "Proof of address", "against": rule, "shows": "dated %s, %s days old" % (when(item["date"]), item["age_days"]),
                         "source": j["document_id"], "mark": AGREES, "note": _sentence(item.get("sentence", ""))})
    figures = run["figures"]
    rows.append({"item": "Account activity", "against": "Activity on file: %s" % _plain(rev["expected_activity"]).split(". Written on file")[0],
                 "shows": "%s a month on average, %s times" % (_usd(figures.get("average_monthly_credits", 0)), figures.get("times_on_file", "")),
                 "source": "%s, the onboarding system's figures" % run["activity"]["activity_id"],
                 "mark": PERSON if figures.get("above_the_rule") else AGREES,
                 "note": _sentence(figures.get("sentence", "")) + (" The reviewer reads the activity point under the findings before sign-off."
                                                                   if figures.get("above_the_rule") else "")})
    hits = []
    for s in screenings:
        slot = s["slot"]
        by = "by " + _and(["name"] + (["date of birth"] if slot["date_of_birth"] else []) + (["nationality"] if slot["country"] else []))
        item = "Screening of %s, %s" % (slot["name"], slot["who"])
        if not s["items"]:
            rows.append({"item": item, "against": "The bank's watchlist", "shows": "no hit", "source": "Screening service", "mark": AGREES,
                         "note": "Screened %s. No entry of the list scores as a hit." % by})
            continue
        hits.append({"name": slot["name"], "entries": [h["entry_id"] for h in s["items"]]})
        rows.append({"item": item, "against": "The bank's watchlist",
                     "shows": "%d hit%s: %s" % (len(s["items"]), "" if len(s["items"]) == 1 else "s",
                                                "; ".join("%s, %s, score %s" % (h.get("entry_id"), _plain(h.get("name")), h.get("score")) for h in s["items"])),
                     "source": "Screening service, %s" % ", ".join(h["entry_id"] for h in s["items"]), "mark": PERSON,
                     "note": "Screened %s. The screening service's word on each hit: %s. The reader's finding on the entry is under the "
                             "findings. Compliance decides whether it is the same person." % (by, "; ".join(
                                 "%s, date of birth %s, nationality %s" % (h.get("entry_id"), SERVICE_WORDS.get(h.get("date_of_birth"), "not known"),
                                                                           SERVICE_WORDS.get(h.get("nationality"), "not known")) for h in s["items"]))})
    for slot in found["slots"][SCREENS:]:
        rows.append({"item": "Screening of %s, %s" % (slot["name"], slot["who"]), "against": "The bank's watchlist", "shows": "not screened",
                     "source": "The reader's list of names", "mark": PERSON,
                     "note": "This workflow screens %d names in a run. A person screens this name." % SCREENS})
    for p in points:
        if p["topic"] == "instruction":
            q = p["quotes"][0]
            rows.append({"item": "Words aimed at an automated reader", "against": "The words of %s" % q["source"], "shows": '"%s"' % q["words"],
                         "source": q["source"], "mark": PERSON, "note": p["point"] + " The words are reported, and no step of the run followed them."})
    old = _rating(rev["risk_rating"])
    floors = [f[0] for f in compared["facts"]]
    rating = max([old] + floors, key=RATINGS.index)
    reason = _reason(compared, old, rating)
    rows.append({"item": "Risk rating", "against": "Profile the bank holds: %s" % old, "shows": "proposed: %s" % rating,
                 "source": "The bank's rating rule, in review %s" % rid, "mark": AGREES if rating == old else PERSON,
                 "note": reason + (" A change of rating needs the approval of a named person before the review is completed." if rating != old else "")})
    return {"run": run, "found": found, "points": points, "rows": rows, "compared": compared, "hits": hits, "asks": _once(asks),
            "rating": rating, "old_rating": old, "reason": reason, "screenings": screenings, "entries": entries}


def _reason(compared, old, rating):
    """The reason for the rating code proposes, in the bank's words, from the facts the rule turns on."""
    risks = compared["risks"]
    parts = []
    if risks:
        parts.append("Under the bank's rule, an owner, director or customer in a country on the higher-risk list needs enhanced "
                     "checks and the risk rating high: %s." % "; ".join(risks))
    for kind, rule in (("category", "an occupation or a main activity in a higher-risk category calls for the risk rating high"),
                       ("abroad", "a customer whose home address is outside the bank's home country calls for the risk rating medium"),
                       ("activity", "credits of more than 3 times the monthly credits on file call for the risk rating medium")):
        said = [f[2] for f in compared["facts"] if f[1] == kind]
        if said:
            parts.append("Under the bank's rule, %s: %s." % (rule, "; ".join(said)))
    if not parts:
        return ("No owner, director or customer is in a country on the bank's higher-risk list, and the bank's rules in the review "
                "give no other reason to change the rating. The rating stays %s." % old)
    if rating == old:
        parts.append("The rating held is already %s, so it stays %s." % (old, old))
    return " ".join(parts)


def _because(b):
    return "; ".join(_once(f[2] for f in b["compared"]["facts"]))


def _proposal(b):
    """The one proposal, chosen by code in this order: a screening hit, refer to Compliance; a rating that differs from
    the one held, send the change for approval; a proof of address not accepted, ask the customer; otherwise approve
    for the reviewer's sign-off. No step completes the review or changes a rating."""
    change = ("send the rating change for approval: %s, from %s, because %s. A named person must approve the change before "
              "the review is completed." % (b["rating"], b["old_rating"], _because(b)))
    if b["hits"]:
        line = "Proposal: refer to Compliance: the screening hit%s on %s, for Compliance to decide before the reviewer signs off." % (
            "s" if sum(len(h["entries"]) for h in b["hits"]) > 1 else "",
            "; ".join("%s, entr%s %s" % (h["name"], "y" if len(h["entries"]) == 1 else "ies", ", ".join(h["entries"])) for h in b["hits"]))
        if b["rating"] != b["old_rating"]:
            line += " Then " + change
        return line
    if b["rating"] != b["old_rating"]:
        return "Proposal: " + change
    if b["asks"]:
        return "Proposal: ask the customer for %s." % "; ".join("%d. %s" % (n, x) for n, x in enumerate(b["asks"], 1))
    changed = _once(c["field"] for c in b["compared"]["changes"])
    return "Proposal: approve the refreshed profile for the reviewer's sign-off, %s." % (
        "with the changes to %s" % _and(changed) if changed else "nothing changed")


def _summary_lines(b):
    rev = b["run"]["review"]
    out = ["Customer: %s (%s). Review %s, last review %s." % (_plain(rev["customer"].get("name")), rev["customer_id"], rev["review_id"],
                                                               when(rev["last_review_date"]))]
    changes = b["compared"]["changes"]
    if changes:
        out.append("Changes: %s." % "; ".join(
            "%s, from %s to %s (%s)" % (c["field"], masked(c["old_value"]) if c["field"] == WORDS["id_number"] else _dated(c["old_value"]),
                                        masked(c["new_value"]) if c["field"] == WORDS["id_number"] else _dated(c["new_value"]),
                                        c["source_document_id"]) for c in changes))
    else:
        out.append("Changes: none.")
    screened = _once(s["slot"]["name"] for s in b["screenings"])
    hit = [h["name"] for h in b["hits"]]
    clear = [n for n in screened if n not in hit]
    parts = (["no hit for %s" % _and(clear)] if clear else []) + (["a hit for %s" % _and(hit)] if hit else [])
    rest = [s["name"] for s in b["found"]["slots"][SCREENS:]]
    out.append("Screening: %s%s." % ("; ".join(parts), "; not screened: %s" % _and(rest) if rest else ""))
    if b["rating"] != b["old_rating"]:
        out.append("Risk rating: %s held; %s proposed, because %s. A named person must approve the change before the review is completed."
                   % (b["old_rating"], b["rating"], _because(b)))
    else:
        out.append("Risk rating: %s held; %s proposed." % (b["old_rating"], b["rating"]))
    uncovered = b["compared"]["uncovered"]
    out.append("Not covered by a fresh document: %s." % (_and(uncovered) if uncovered else "none"))
    return out


def save_body(review, activity, worked, contacts, found, dates, screens, entries):
    """The arguments of save_refreshed_profile: the review's id, which the tool puts in the path, then each field of the
    body by itself. The rating is the one code proposes from the facts, never the reader's."""
    b = _built(review, activity, worked, contacts, found, dates, screens, entries)
    return {"review_id": b["run"]["review"]["review_id"],
            "changes": [{k: c[k] for k in ("field", "old_value", "new_value", "source_document_id")} for c in b["compared"]["changes"]],
            "unchanged_fields": b["compared"]["unchanged"], "proposed_risk_rating": b["rating"], "rating_reason": b["reason"],
            "points": [{"topic": p["topic"], "mark": p["mark"], "point": p["point"], "sources": p["sources"],
                        "quotes": [{"source_id": q["source"], "words": q["words"]} for q in p["quotes"]]} for p in b["points"]],
            "questions_for_the_reviewer": b["found"]["questions"], "drafted_by": AUTHOR}


def _numbers(b):
    """Every identity number of the run, with and without its dashes, so that the reply shows each only by its ending."""
    rev = b["run"]["review"]
    found = [rev["held_profile"].get("id_number") or ""]
    found += [j["values"]["id_number"]["value"] for j in b["found"]["documents"] if "id_number" in j["values"]]
    found += [e.get("id_number") or "" for e in b["entries"].values()]
    out = {}
    for n in found:
        if len(re.sub(r"[^A-Za-z0-9]", "", n)) > 4:
            out[n] = masked(n)
            out[n.replace("-", "")] = masked(n)
    return out


def render_reply(review, activity, worked, contacts, found, dates, screens, entries, saved):
    """The reply, written only when the system says the draft that was built is saved."""
    b = _built(review, activity, worked, contacts, found, dates, screens, entries)
    rid = b["run"]["review"]["review_id"]
    saved = _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(saved, dict) or saved.get("applied") is not True or not isinstance(draft, dict):
        raise SystemExit("The onboarding system did not say that the refreshed profile of %s was saved: %s. No reply is written."
                         % (rid, _plain(saved.get("detail") if isinstance(saved, dict) else saved)[:300] or "no answer"))
    body = save_body(review, activity, worked, contacts, found, dates, screens, entries)
    kept = {k: v for k, v in body.items() if k not in ("review_id", "drafted_by")}
    if any(draft.get(k, [] if k in ("points", "questions_for_the_reviewer") else None) != v for k, v in kept.items()) \
            or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The draft the onboarding system saved on %s does not hold the refreshed profile that was built. Read the "
                         "profile drafts on the review." % rid)
    lines = _summary_lines(b)
    lines.append("Saved: version %s of the refreshed profile, as a draft in the onboarding system. The review stays open, and the "
                 "customer's record and risk rating are not changed." % draft.get("version"))
    table = [TABLE_HEAD] + ["| %d | %s | %s | %s | %s | %s | %s |" % (n, _plain(x["item"]), _plain(x["against"]), _plain(x["shows"]),
                                                                    _plain(x["source"]), x["mark"], _plain(x["note"]))
                            for n, x in enumerate(b["rows"], 1)]
    out = ["Summary"] + lines + ["", HEADING, ""] + table + ["", "Findings for the reviewer:"]
    for p in b["points"]:
        quoted = "".join(' Quoted from %s: "%s".' % (q["source"], _plain(q["words"])) for q in p["quotes"])
        out.append("- %s%s: %s Sources: %s.%s" % (_upper_first(p["topic"]), " (%s)" % p["mark"] if p["mark"] else "", p["point"],
                                                 ", ".join(p["sources"]), quoted))
    if b["found"]["questions"]:
        out += ["", "Questions for the reviewer:"] + ["- " + q for q in b["found"]["questions"]]
    out += ["", _proposal(b)]
    text = "\n".join(out)
    for number, shown_as in sorted(_numbers(b).items(), key=lambda x: -len(x[0])):
        text = text.replace(number, shown_as)
    return text


if __name__ == "__main__":
    # python step.py "a message that names KYR-1001"   prints the review id
    print(find_review_id(" ".join(sys.argv[1:])))

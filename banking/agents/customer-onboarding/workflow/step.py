"""Customer Onboarding, the code steps of the workflow. Plain Python, standard library only.

The bank's onboarding system gives the application as the applicant typed it, the checklist of the documents the bank
requires with the id of each one received, the bank's rule on the age of a proof of address and the bank's date. Each
document is read as the text the scanner extracted, a line for each printed field ("Date of birth: 1990-04-18"), with
the document's date and its age in days. The screening service gives the hits of a name with their scores, and the
list gives each hit's entry. Every value the file compares is one of those fields, and each mark follows from the two
values by a fixed rule, so code writes every row, every line of the summary and the proposal, and the workflow has no
model step.

find_application_id(message)                       the one application id in the message
planned_reads(application, asked_for)               holds the read to the application asked for; gives the documents to read
planned_screening(application, identity, address)   what each of the two screenings is given
entries_to_read(application, identity, address, by_form, by_document)   the ids of every hit, for one read of the list
save_body(application, identity, address, by_form, by_document, entries)   the body of the save
render_reply(application, identity, address, by_form, by_document, entries, saved)   the reply the instructions set

application is what get_onboarding_application returns, identity and address what get_onboarding_document returns for
the identity document and for the proof of address, by_form and by_document what screen_name returns for the name on
the form and for the name on the identity document, entries what get_watchlist_entries returns and saved what
save_onboarding_file returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step
after it does not run.
"""
import json
import re
import sys
from datetime import date

APPLICATION_ID = r"\bONB-\d{4}\b"
AUTHOR = "Customer Onboarding (workflow form)"
NOTHING = "Nothing was checked or saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
READ_KEYS = ("application_id", "kind", "status", "applicant", "product", "received", "form", "read_on", "documents_received", "required_documents", "bank_rules")
DOCUMENT_KEYS = ("document_id", "application_id", "doc_type", "text", "document_date", "age_days_at_bank_date")
IDENTITY = "identity_document"
ADDRESS = "proof_of_address"
DOCUMENT_NAMES = {IDENTITY: "Identity document", ADDRESS: "Proof of address"}
FIELDS = (("full_name", "Full name"), ("date_of_birth", "Date of birth"), ("nationality", "Nationality"), ("id_number", "Identity number"), ("address", "Address"))
LABELS = {IDENTITY: {"full_name": "Surname and given names", "date_of_birth": "Date of birth", "nationality": "Nationality", "id_number": "Identity number"}, ADDRESS: {"full_name": "Account holder", "address": "Supply address"}}
EXPIRY_LABEL = "Date of expiry"
DATE_LABEL = "Document date"
ACCENTS = {"a": "àáâãäåā", "c": "çćč", "e": "èéêëēė", "i": "ìíîïī", "n": "ñń", "o": "òóôõöøō", "u": "ùúûüū", "y": "ýÿ", "s": "šś", "z": "žźż"}
SHORT_WORDS = {"rd": "road", "st": "street"}
CLOSE_SCORE = 90
MARKS = ("agrees", "differs", "missing", "needs a person")
HEADING = "Draft file. For the onboarding officer. Not issued."
COLUMNS = "| # | Item | Checked against | The file shows | Source | Mark | Note |"
NOT_TOLD = "the branch is not to open the account, and nothing is to be said to the applicant about the reason"


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def day(iso):
    """2026-11-24 as 24 Nov 2026. A value that is not a date is given as it is."""
    text = str(iso or "")
    if not re.match(r"^\d{4}-\d{2}-\d{2}", text):
        return _plain(text)
    return "%d %s %s" % (int(text[8:10]), MONTHS[int(text[5:7]) - 1], text[:4])


def ending(number):
    """An identity number shown by its last four characters only, as in ending 2045."""
    kept = re.sub(r"[^A-Za-z0-9]", "", str(number or ""))
    return "ending %s" % kept[-4:]


def _folded(text):
    """Letters without accents, in lower case."""
    out = str(text or "").lower()
    for plain, marked in ACCENTS.items():
        for letter in marked:
            out = out.replace(letter, plain)
    return out


def _name_words(name):
    return re.sub(r"[^a-z\- ]", " ", _folded(name)).split()


def _address_words(address):
    return sorted(SHORT_WORDS.get(w, w) for w in re.sub(r"[^a-z0-9 ]", " ", _folded(address)).split())


def same_value(field, form_value, document_value):
    """Whether the form and the document say the same, and a note when they do only by a rule that lets a small
    difference stand: capital letters and accents, the order of words in an address, Rd for Road and St for Street, a
    middle name left off the form. A one-letter difference in a name is a difference."""
    if field == "full_name":
        f, d = _name_words(form_value), _name_words(document_value)
        if f == d:
            return True, "" if str(form_value).strip() == str(document_value).strip() else "Only capital letters or accents differ, which the bank does not count."
        if len(f) == 2 and len(d) > 2 and f == [d[0], d[-1]]:
            return True, "The form leaves off a middle name the document shows, with the same first and last names, which the bank does not count."
        return False, ""
    if field == "address":
        if _address_words(form_value) == _address_words(document_value):
            return True, "" if str(form_value).strip() == str(document_value).strip() else "Only capital letters, accents, the order of words or Rd and St differ, which the bank does not count."
        return False, ""
    if field == "id_number":
        return re.sub(r"\s", "", str(form_value)).upper() == re.sub(r"\s", "", str(document_value)).upper(), ""
    if field == "nationality":
        return _folded(form_value).strip() == _folded(document_value).strip(), ""
    return str(form_value).strip() == str(document_value).strip(), ""


def printed(document, label):
    """The value of one printed field of a document's text ("Date of birth: 1990-04-18"), or "" when the text has none."""
    for line in str((document or {}).get("text") or "").splitlines():
        if line.strip().lower().startswith(label.lower() + ":"):
            return line.split(":", 1)[1].strip()
    return ""


def shown(field, value):
    """A value as the reply shows it: a date as 18 Apr 1990, an identity number by its last four characters."""
    if field == "id_number":
        return ending(value)
    if field == "date_of_birth":
        return day(value)
    return _plain(value)


def find_application_id(message):
    """The one application id the message names. The same id given twice is one id. No id, or two different ids,
    stops the run."""
    found = sorted(set(re.findall(APPLICATION_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one account opening application by its id, for example ONB-1001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_application(application, asked_for=""):
    """The read of the application, held to the application asked for, to the parts the file is written from and to an
    application from an individual."""
    application = _loaded(application)
    if not isinstance(application, dict) or not application.get("application_id"):
        raise SystemExit("The read of the application did not come back as one account opening application. %s" % NOTHING)
    aid = application["application_id"]
    if asked_for and aid != asked_for:
        raise SystemExit("The message names %s and the application that was read is %s. %s" % (asked_for, aid, NOTHING))
    missing = [k for k in READ_KEYS if k not in application]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the file is written from. %s" % (aid, ", ".join(missing), NOTHING))
    if application["kind"] != "individual":
        raise SystemExit("%s is an application from a %s. This workflow prepares the file of an application from an individual. %s"
                         % (aid, application["kind"], NOTHING))
    types = [r.get("type") for r in application["required_documents"]]
    if sorted(types) != sorted(DOCUMENT_NAMES):
        raise SystemExit("The bank's checklist for %s asks for %s, and this workflow is written for an identity document and a proof of address. %s"
                         % (aid, ", ".join(str(t) for t in types), NOTHING))
    max_age(application)
    return application


def max_age(application):
    """The most days old a proof of address may be, from the bank's own rule in the read."""
    rule = str((application.get("bank_rules") or {}).get("proof_of_address_max_age") or "")
    found = re.search(r"(\d+) days", rule)
    if not found:
        raise SystemExit("The read of %s gives no age in days for a proof of address in the bank's rules. %s" % (application["application_id"], NOTHING))
    return int(found.group(1))


def on_file(application):
    """The id of each required document received, by its type: "" for one not received."""
    return {r["type"]: (r.get("document_id") or "") if r.get("received") else "" for r in application["required_documents"]}


def planned_reads(application, asked_for=""):
    """The two documents to read. A Tool step cannot run only sometimes: where one required document is not received,
    its step reads the other one again, and the file marks it missing."""
    application = checked_application(application, asked_for)
    got = on_file(application)
    if not got[IDENTITY] and not got[ADDRESS]:
        raise SystemExit("%s holds neither an identity document nor a proof of address, so there is no document to check. "
                         "Ask the applicant for both. %s" % (application["application_id"], NOTHING))
    return {"identity_document_id": got[IDENTITY] or got[ADDRESS], "proof_of_address_id": got[ADDRESS] or got[IDENTITY]}


def checked_documents(application, identity, address):
    """The two document reads, held to the application: each is the document the checklist names for its type, or,
    where that type is not received, the other document read again. Gives the reads by type, None where not received."""
    application = checked_application(application)
    identity, address = _loaded(identity), _loaded(address)
    plan, got, aid = planned_reads(application), on_file(application), application["application_id"]
    out = {}
    for kind, read, wanted in ((IDENTITY, identity, plan["identity_document_id"]), (ADDRESS, address, plan["proof_of_address_id"])):
        if not isinstance(read, dict) or read.get("document_id") != wanted or read.get("application_id") != aid:
            raise SystemExit("The read of document %s of %s did not come back as that document. %s" % (wanted, aid, NOTHING))
        lacking = [k for k in DOCUMENT_KEYS if k not in read]
        if lacking:
            raise SystemExit("The read of %s lacks %s, which the file is written from. %s" % (wanted, ", ".join(lacking), NOTHING))
        if got[kind] and read["doc_type"] != kind:
            raise SystemExit("The checklist of %s gives %s as its %s, and the read of it is a %s. %s"
                             % (aid, wanted, kind.replace("_", " "), str(read["doc_type"]).replace("_", " "), NOTHING))
        out[kind] = read if got[kind] else None
    return application, out


def applicant_values(application, documents):
    """Name, date of birth and nationality as the identity document gives them, each one it does not give from the form."""
    form, card = application["form"], documents[IDENTITY]
    labels = LABELS[IDENTITY]
    return {f: (printed(card, labels[f]) if card else "") or str(form.get(f) or "") for f in ("full_name", "date_of_birth", "nationality")}


def planned_screening(application, identity, address):
    """What the two screenings are given: the name, date of birth and nationality on the form, and those on the identity
    document. Where the two are the same, the second screening is the same read again."""
    application, documents = checked_documents(application, identity, address)
    form, card = application["form"], applicant_values(application, documents)
    return {"form_name": str(form.get("full_name") or ""), "form_date_of_birth": str(form.get("date_of_birth") or ""),
            "form_country": str(form.get("nationality") or ""), "document_name": card["full_name"],
            "document_date_of_birth": card["date_of_birth"], "document_country": card["nationality"]}


def checked_screenings(application, identity, address, by_form, by_document):
    """The two screenings, held to what each was given."""
    plan = planned_screening(application, identity, address)
    out = []
    for what, read, prefix in (("the name on the form", by_form, "form_"), ("the name on the identity document", by_document, "document_")):
        read = _loaded(read)
        want = {"name": plan[prefix + "name"], "date_of_birth": plan[prefix + "date_of_birth"], "country": plan[prefix + "country"]}
        if not isinstance(read, dict) or not isinstance(read.get("items"), list) or read.get("query") != want:
            raise SystemExit("The screening of %s did not come back as the screening of %s, %s, %s. %s"
                             % (what, want["name"], want["date_of_birth"], want["country"], NOTHING))
        out.append(read)
    return out


def hits_of(by_form, by_document):
    """Every hit of the two screenings, one for each entry, with its best score, best first."""
    best = {}
    for read in (by_form, by_document):
        for hit in read["items"]:
            if hit["entry_id"] not in best or hit["score"] > best[hit["entry_id"]]["score"]:
                best[hit["entry_id"]] = hit
    return sorted(best.values(), key=lambda h: (-h["score"], h["entry_id"]))


def entries_to_read(application, identity, address, by_form, by_document):
    """The ids of every hit, for one read of the list. Empty where neither screening found a hit."""
    by_form, by_document = checked_screenings(application, identity, address, by_form, by_document)
    return {"entry_ids": ",".join(h["entry_id"] for h in hits_of(by_form, by_document))}


def checked_reads(application, identity, address, by_form, by_document, entries):
    """Every read, held to the others. Gives them in the shape the file is written from."""
    application, documents = checked_documents(application, identity, address)
    by_form, by_document = checked_screenings(application, identity, address, by_form, by_document)
    hits = hits_of(by_form, by_document)
    entries = _loaded(entries)
    if not isinstance(entries, dict) or not isinstance(entries.get("items"), list):
        raise SystemExit("The read of the list did not come back as a list of entries. %s" % NOTHING)
    want = [h["entry_id"] for h in hits]
    if [e.get("entry_id") for e in entries["items"]] != want:
        raise SystemExit("The entries read from the list (%s) are not the entries of the hits (%s). %s"
                         % (", ".join(str(e.get("entry_id")) for e in entries["items"]) or "none", ", ".join(want) or "none", NOTHING))
    return application, documents, hits, {e["entry_id"]: e for e in entries["items"]}


def judged_hit(hit, entry, person):
    """One hit judged from the entry's own values against the applicant's: strong only when the name matches closely
    (a score of 90 or more), the date of birth and the nationality both match the entry, and the entry's identity
    number, where it has one, is the applicant's own. Any other hit is a possible match."""
    nat = {_folded(entry.get("nationality")).strip(), _folded(entry.get("nationality_name")).strip()} - {""}
    said = {
        "date of birth": "not on the entry" if not entry.get("date_of_birth") else ("matches" if entry["date_of_birth"] == person["date_of_birth"] else "differs"),
        "nationality": "not on the entry" if not nat else ("matches" if _folded(person["nationality"]).strip() in nat else "differs"),
        "identity number": "not on the entry" if not entry.get("id_number") else (
            "matches" if same_value("id_number", entry["id_number"], person["id_number"])[0] else "differs"),
    }
    strong = hit["score"] >= CLOSE_SCORE and said["date of birth"] == "matches" and said["nationality"] == "matches" and said["identity number"] != "differs"
    return {"entry_id": hit["entry_id"], "name": entry.get("name") or hit.get("name"), "score": hit["score"],
            "category": entry.get("category") or hit.get("category"), "said": said, "strong": strong}


def screening(application, documents, hits, entries):
    """The screening of the applicant: every hit judged, the outcome and the top hit."""
    person = applicant_values(application, documents)
    card = documents[IDENTITY]
    person["id_number"] = (printed(card, LABELS[IDENTITY]["id_number"]) if card else "") or str(application["form"].get("id_number") or "")
    judged = [judged_hit(h, entries[h["entry_id"]], person) for h in hits]
    judged.sort(key=lambda j: (not j["strong"], -j["score"], j["entry_id"]))
    outcome = "no_match" if not judged else ("strong_match" if judged[0]["strong"] else "possible_match")
    return {"person": person, "judged": judged, "outcome": outcome, "top": judged[0] if judged else None}


def _hit_words(j):
    parts = ["%s %s" % (field, word) for field, word in j["said"].items()]
    return "%s, %s, a %s entry, score %d: %s" % (j["entry_id"], _plain(j["name"]), j["category"], j["score"], "; ".join(parts))


def file_rows(application, documents, screened):
    """The rows of the table, in the order the instructions set: each document the bank requires, each field of the
    form a document also gives, then the screening. Each row: item, checked against, shows, source, mark, note, plus
    what to ask the applicant for (ask) and the mismatches and missing items of the save."""
    aid, form, read_on = application["application_id"], application["form"], application["read_on"]
    limit, rows = max_age(application), []
    labels = {r["type"]: r.get("label") or DOCUMENT_NAMES[r["type"]] for r in application["required_documents"]}
    card, bill = documents[IDENTITY], documents[ADDRESS]
    if not card:
        rows.append({"item": "Identity document", "against": "The bank's requirement: %s" % labels[IDENTITY], "shows": "Not received",
                     "source": "%s, checklist of required documents" % aid, "mark": "missing",
                     "note": "The checklist marks it not received. Check whether the applicant has sent it.",
                     "ask": ["an identity document that is valid and not expired"], "missing": ["Identity document: not received."]})
    else:
        expiry = printed(card, EXPIRY_LABEL)
        cid = card["document_id"]
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", expiry):
            rows.append({"item": "Identity document", "against": "The bank's requirement: %s" % labels[IDENTITY],
                         "shows": "%s, no date of expiry given" % _plain(card.get("title") or "Identity document"), "source": "%s, %s" % (cid, EXPIRY_LABEL),
                         "mark": "missing", "note": "The extract gives no date of expiry, so whether the document is valid is not shown. Check the original.",
                         "ask": ["an identity document that shows its date of expiry and is not expired"],
                         "missing": ["Identity document %s: no date of expiry given." % cid]})
        elif date.fromisoformat(expiry) < date.fromisoformat(read_on):
            rows.append({"item": "Identity document", "against": "The bank's requirement: %s" % labels[IDENTITY],
                         "shows": "%s, expired on %s" % (_plain(card.get("title") or "Identity document"), day(expiry)), "source": "%s, %s" % (cid, EXPIRY_LABEL),
                         "mark": "differs", "note": "It expired before %s, the date of this reading. The bank requires a document that is not expired." % day(read_on),
                         "ask": ["an identity document that is valid and not expired, as %s expired on %s" % (cid, day(expiry))],
                         "missing": ["Identity document %s expired on %s." % (cid, day(expiry))]})
        else:
            rows.append({"item": "Identity document", "against": "The bank's requirement: %s" % labels[IDENTITY],
                         "shows": "%s, valid until %s" % (_plain(card.get("title") or "Identity document"), day(expiry)), "source": "%s, %s" % (cid, EXPIRY_LABEL),
                         "mark": "agrees", "note": "Not expired on %s, the date of this reading." % day(read_on), "ask": [], "missing": []})
    if not bill:
        rows.append({"item": "Proof of address", "against": "The bank's requirement: %s" % labels[ADDRESS], "shows": "Not received",
                     "source": "%s, checklist of required documents" % aid, "mark": "missing",
                     "note": "The checklist marks it not received. Check whether the applicant has sent it.",
                     "ask": ["a proof of address dated within the last %d days" % limit], "missing": ["Proof of address: not received."]})
    else:
        bid, dated = bill["document_id"], bill.get("document_date") or printed(bill, DATE_LABEL)
        age = bill.get("age_days_at_bank_date")
        if age is None and re.match(r"^\d{4}-\d{2}-\d{2}$", str(dated)):
            age = (date.fromisoformat(read_on) - date.fromisoformat(dated)).days
        found = re.search(r"text extract of an? ([^)]+)\)", str(bill.get("text") or ""))
        what = found.group(1).strip() if found else "proof of address"
        what = ("An " if what[:1].lower() in "aeiou" else "A ") + what
        if age is None:
            rows.append({"item": "Proof of address", "against": "The bank's requirement: %s" % labels[ADDRESS],
                         "shows": "%s with no document date" % what, "source": "%s, %s" % (bid, DATE_LABEL), "mark": "missing",
                         "note": "The document gives no date, so its age is not shown. Check the original.",
                         "ask": ["a proof of address that shows its date, dated within the last %d days" % limit],
                         "missing": ["Proof of address %s: no document date given." % bid]})
        elif age > limit:
            rows.append({"item": "Proof of address", "against": "The bank's requirement: %s" % labels[ADDRESS],
                         "shows": "%s dated %s, %d days old" % (what, day(dated), age), "source": "%s, %s" % (bid, DATE_LABEL), "mark": "differs",
                         "note": "Older than the %d days the bank allows on %s, the date of this reading." % (limit, day(read_on)),
                         "ask": ["a proof of address dated within the last %d days, as %s is dated %s, %d days old" % (limit, bid, day(dated), age)],
                         "missing": ["Proof of address %s is dated %s, %d days old, older than the %d days the bank allows." % (bid, day(dated), age, limit)]})
        else:
            rows.append({"item": "Proof of address", "against": "The bank's requirement: %s" % labels[ADDRESS],
                         "shows": "%s dated %s, %d days old" % (what, day(dated), age), "source": "%s, %s" % (bid, DATE_LABEL), "mark": "agrees",
                         "note": "Within the %d days the bank allows on %s, the date of this reading." % (limit, day(read_on)), "ask": [], "missing": []})
    for field, name in FIELDS:
        given = [(documents[k], LABELS[k][field]) for k in (IDENTITY, ADDRESS) if documents[k] and field in LABELS[k]]
        typed = str(form.get(field) or "")
        if not given:
            rows.append({"item": name, "against": "The application form", "shows": "Form: %s; no document on file gives it" % shown(field, typed),
                         "source": "%s, form" % aid, "mark": "missing", "note": "No document on file gives the %s, so it is not checked." % name.lower(),
                         "ask": ["a document that shows the %s" % name.lower()], "missing": ["%s: no document on file gives it." % name]})
            continue
        found = [(d["document_id"], label, printed(d, label)) for d, label in given]
        shows = "; ".join(["Form: %s" % shown(field, typed)] + ["%s: %s" % (i, shown(field, v) if v else "not given") for i, _, v in found])
        source = "; ".join("%s, %s" % (i, label) for i, label, _ in found)
        lacking = [i for i, _, v in found if not v]
        apart = [(i, v) for i, _, v in found if v and not same_value(field, typed, v)[0]]
        notes = [same_value(field, typed, v)[1] for _, _, v in found if v and same_value(field, typed, v)[0]]
        mismatches = [{"field": field, "form_value": typed, "document_value": v, "source_document_id": i,
                       "note": "A difference the bank counts. Neither value is chosen: the applicant shows which is right."} for i, v in apart]
        if apart:
            values = sorted(set(v for _, v in apart))
            note = "The form and the document%s do not say the same. Neither is chosen, and the difference is not taken for a typing error." % ("s" if len(apart) > 1 else "")
            ask = ["which %s is right, %s as on the form or %s as on %s, and a document that shows it"
                   % (name.lower(), shown(field, typed), " or ".join("%s" % shown(field, v) for v in values), " and ".join(i for i, _ in apart))]
            rows.append({"item": name, "against": "The application form", "shows": shows, "source": source, "mark": "differs",
                         "note": note, "ask": ask, "missing": [], "mismatches": mismatches})
        elif lacking:
            rows.append({"item": name, "against": "The application form", "shows": shows, "source": source, "mark": "missing",
                         "note": "%s gives no %s, so it is not checked against the form." % (" and ".join(lacking), name.lower()),
                         "ask": ["a document that shows the %s" % name.lower()], "missing": ["%s: not given on %s." % (name, " and ".join(lacking))]})
        else:
            note = " ".join(sorted(set(n for n in notes if n))) or "The form and the document%s say the same." % ("s" if len(found) > 1 else "")
            rows.append({"item": name, "against": "The application form", "shows": shows, "source": source, "mark": "agrees",
                         "note": note, "ask": [], "missing": []})
    person = screened["person"]
    asked = "%s, %s, %s" % (_plain(person["full_name"]), day(person["date_of_birth"]), _plain(person["nationality"]))
    if screened["outcome"] == "no_match":
        names = sorted(set([_plain(form.get("full_name") or ""), _plain(person["full_name"])]) - {""})
        rows.append({"item": "Screening of the applicant", "against": "The bank's watchlist", "shows": "No hit for %s" % " or ".join(names),
                     "source": "screen_name, %s" % "; ".join(names), "mark": "agrees",
                     "note": "Screened with the date of birth %s and the nationality %s. A screening is a read and stores nothing." % (day(person["date_of_birth"]), _plain(person["nationality"])),
                     "ask": [], "missing": []})
    else:
        top = screened["top"]
        word = "a strong match" if top["strong"] else "a possible match"
        shows = "; ".join(_hit_words(j) for j in screened["judged"])
        if top["said"]["identity number"] == "matches":
            shows += "; the identity number on %s is the applicant's own, %s" % (top["entry_id"], ending(person["id_number"]))
        rows.append({"item": "Screening of the applicant", "against": "The bank's watchlist, for %s" % asked, "shows": shows,
                     "source": "screen_name; %s" % "; ".join(j["entry_id"] for j in screened["judged"]), "mark": "needs a person",
                     "note": "%s is %s, judged from the entry's own values. Compliance decides it, and nothing is said to the applicant about the reason." % (top["entry_id"], word),
                     "ask": [], "missing": []})
    return rows


def proposal(rows, screened):
    """The proposal, by a fixed order: refer to compliance on any hit (a strong or a possible match), ask the applicant
    for each item that differs or is missing, approve when every row agrees."""
    if screened["top"]:
        top = screened["top"]
        word = "a strong match" if top["strong"] else "a possible match for Compliance to decide"
        return "refer_to_compliance", "refer to compliance, entry %s, %s: %s." % (top["entry_id"], word, NOT_TOLD)
    asks = [a for r in rows for a in r["ask"]]
    if asks:
        return "ask_applicant", "ask the applicant for: %s." % " ".join("%d. %s;" % (n, a) if n < len(asks) else "%d. %s" % (n, a) for n, a in enumerate(asks, start=1))
    return "approve", "approve: every document the bank requires is on file and in date, every field of the form agrees with the documents, and screening finds no hit."


def summary_lines(application, rows, screened):
    """The lines of the Summary before the "Saved:" line: the applicant, the documents, each difference and missing
    item (in one line where there are more than two), the screening. At most five, with no count of marks."""
    aid = application["application_id"]
    out = ["%s applies for the %s, application %s, received %s." % (_plain(application["applicant"]), _plain(application["product"]), aid, day(application["received"]))]
    got = on_file(application)
    out.append("Documents: the bank requires an identity document (%s) and a proof of address (%s)."
               % ("on file, " + got[IDENTITY] if got[IDENTITY] else "not received", "on file, " + got[ADDRESS] if got[ADDRESS] else "not received"))
    points = []
    for r in rows[:-1]:
        if r["mark"] == "differs" and r.get("mismatches"):
            points.append("%s differs between the form and the documents: %s." % (r["item"], r["shows"]))
        elif r["mark"] in ("differs", "missing"):
            points.append(r["missing"][0])
    if not points:
        out.append("Every field of the form agrees with the documents, and every required document is in date.")
    elif len(points) <= 2:
        out += points
    else:
        out.append(" ".join(points))
    top = screened["top"]
    if not top:
        person = screened["person"]
        out.append("Screening: %s, with the date of birth %s and the nationality %s."
                   % (rows[-1]["shows"].replace("No hit", "no hit"), day(person["date_of_birth"]), _plain(person["nationality"])))
    else:
        out.append("Screening: %s returns %s first with score %d, %s; Compliance decides it."
                   % (_plain(screened["person"]["full_name"]), top["entry_id"], top["score"], "a strong match" if top["strong"] else "a possible match"))
    return out


def save_body(application, identity, address, by_form, by_document, entries):
    """The body of the save: every detail read from the documents as each writes it, each mismatch with the form, the
    screening result, the missing items, the recommendation, the summary and the author."""
    application, documents, hits, by_id = checked_reads(application, identity, address, by_form, by_document, entries)
    screened = screening(application, documents, hits, by_id)
    rows = file_rows(application, documents, screened)
    details = []
    for kind in (IDENTITY, ADDRESS):
        d = documents[kind]
        if not d:
            continue
        for field, label in list(LABELS[kind].items()) + [("date_of_expiry" if kind == IDENTITY else "document_date", EXPIRY_LABEL if kind == IDENTITY else DATE_LABEL)]:
            value = printed(d, label)
            if value:
                details.append({"field": field, "value": value, "source_document_id": d["document_id"]})
    top = screened["top"]
    names = sorted(set([str(application["form"].get("full_name") or ""), screened["person"]["full_name"]]) - {""})
    word, line = proposal(rows, screened)
    return {
        "application_id": application["application_id"],
        "details_extracted": details,
        "mismatches": [m for r in rows for m in r.get("mismatches", [])],
        "screening_result": {"screened_name": "; ".join(names), "outcome": screened["outcome"],
                             "top_entry_id": top["entry_id"] if top else "", "top_score": top["score"] if top else 0,
                             "note": _hit_words(top) if top else "No hit for %s." % " or ".join(names)},
        "missing_items": [m for r in rows for m in r["missing"]],
        "recommendation": word,
        "summary": " ".join(summary_lines(application, rows, screened) + ["Proposal: " + line]),
        "drafted_by": AUTHOR,
    }


def render_reply(application, identity, address, by_form, by_document, entries, saved):
    """The reply in the shape the instructions set, written only when the system says the file that was built was saved."""
    body = save_body(application, identity, address, by_form, by_document, entries)
    application, documents, hits, by_id = checked_reads(application, identity, address, by_form, by_document, entries)
    saved = _loaded(saved)
    aid = application["application_id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The onboarding system did not say that the file of %s was saved. No reply was written. %s"
                         % (aid, (saved or {}).get("detail", "") if isinstance(saved, dict) else ""))
    kept = ("details_extracted", "mismatches", "screening_result", "missing_items", "recommendation", "summary", "drafted_by")
    if any(draft.get(k) != body[k] for k in kept):
        raise SystemExit("The saved file of %s, version %s, does not hold the file that was built. No reply was written. "
                         "Read the files on the application before relying on any of them." % (aid, draft["version"]))
    screened = screening(application, documents, hits, by_id)
    rows = file_rows(application, documents, screened)
    word, line = proposal(rows, screened)
    out = ["Summary"] + summary_lines(application, rows, screened) + [
        "Saved: the file is saved in the onboarding system as draft version %s. The application stays %s; nothing was decided or sent."
        % (draft["version"], _plain(saved.get("application_status") or application["status"]).replace("_", " ")),
        "", HEADING, "", COLUMNS, "|---|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["against"]), _plain(r["shows"]), _plain(r["source"]), r["mark"], _plain(r["note"]))
            for n, r in enumerate(rows, start=1)]
    return "\n".join(out + ["", "Proposal: " + line])


if __name__ == "__main__":
    # python step.py application.json identity.json address.json by_form.json by_document.json entries.json
    #                                                    prints the body of the save
    # python step.py "a message that names ONB-1001"     prints the application id
    if len(sys.argv) == 7 and all(a.endswith(".json") for a in sys.argv[1:]):
        reads = [json.load(open(a, encoding="utf-8")) for a in sys.argv[1:]]
        print(json.dumps(save_body(*reads), indent=1))
    else:
        print(find_application_id(" ".join(sys.argv[1:])))

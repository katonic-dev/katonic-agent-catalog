"""Sanctions Alert Review, the code steps of the workflow. Plain Python, standard library only.

The bank's screening system gives the customer's fields and the list entry's fields side by side, its own comparison
of each, and the earlier alerts on the same pair with how each was closed. The list entry is read on its own as well,
and the customer's contact history from the core system. Every field the review compares is a value the system holds,
and each mark follows from the two values by a fixed rule, so code writes every row of the table, every line of the
summary and the recommendation, and the workflow has no model step.

find_alert_id(message)                    the one alert id in the message
checked_read(alert, asked_for)            holds the read to the alert asked for; gives the entry and customer to read
review_rows(alert, entry, contacts)       the rows of the table, in the order the instructions set
recommendation(alert, entry, rows)        clear or escalate, with its one or two sentences of reason
save_body(alert, entry, contacts)         the body of the save: recommendation, reasons, comparison, author
render_reply(alert, entry, contacts, saved)   the reply, in the shape the agent's instructions set

alert is what get_screening_alert returns, entry what get_watchlist_entry returns, contacts what
list_customer_contacts returns and saved what record_alert_recommendation returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

ALERT_ID = r"(?<!same pair, )\bSCR-\d{4}\b"
AUTHOR = "Sanctions Alert Review (workflow form)"
NOTHING = "Nothing was compared or saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
READ_KEYS = ("alert_id", "status", "customer_id", "entry_id", "match_score", "screening_type", "created", "customer_fields", "list_entry_fields", "field_comparison", "earlier_alerts")
ENTRY_KEYS = ("entry_id", "category", "name", "aliases", "date_of_birth", "year_of_birth", "place_of_birth", "address", "nationality", "nationality_name", "id_number", "reason", "related_persons")
IDENTIFYING = ("Date of birth", "Place of birth", "Nationality", "Identity number")
RESULT_WORDS = {"matches": "matches", "partly matches": "partly_matches", "differs": "differs", "not on the entry": "not_on_entry", "noted": "noted"}
SYSTEM_WORDS = {"match": "matches", "partial": "partly matches", "differs": "differs", "unknown": "not on the entry"}
SYSTEM_FIELDS = {"Name": "name", "Date of birth": "date_of_birth", "Place of birth": "place_of_birth", "Nationality": "nationality", "Identity number": "id_number", "Address": "address"}
NONE_HELD = "none held"
CATEGORY_WORDS = {"sanctions": "a sanctions entry", "pep": "a politically exposed person entry, not a sanctions entry"}
PEP_SENTENCE = "It is a politically exposed person entry, not a sanctions entry: the relationship is a reason for enhanced due diligence and not a reason to refuse the customer."
DECIDES = "The compliance officer decides whether the alert is a true match."
HEADING = "Draft review. For the compliance officer. Not decided."
COLUMNS = "| # | Field | Customer's record | List entry | Source | Mark | Reason and what to check |"


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _held(value):
    return value not in (None, "", [])


def day(iso):
    """2026-11-24, or 2026-11-24T09:30:00, as 24 Nov 2026."""
    return "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1], iso[:4])


def _words(name):
    return [w for w in re.split(r"\s+", str(name or "").strip()) if w]


def _letters(word):
    return re.sub(r"[^a-z]", "", word.lower())


def _edits(a, b):
    """The fewest letters to add, take away or change to make a into b."""
    before = list(range(len(b) + 1))
    for i, x in enumerate(a, start=1):
        now = [i]
        for j, y in enumerate(b, start=1):
            now.append(min(before[j] + 1, now[j - 1] + 1, before[j - 1] + (x != y)))
        before = now
    return before[-1]


def word_relation(one, other):
    """How two words of a name stand: same, initial (one is the first letter of the other, with or without a full
    stop), spelling variant (at most one edit in every four letters of the longer word), or different."""
    a, b = _letters(one), _letters(other)
    if a == b and a:
        return "same"
    if (len(a) == 1 and b.startswith(a)) or (len(b) == 1 and a.startswith(b)):
        return "initial"
    if a and b and a[0] == b[0] and _edits(a, b) <= max(1, max(len(a), len(b)) // 4):
        return "spelling variant"
    return "different"


def find_alert_id(message):
    """The one alert id the message names. An id written right after "the same pair, " is an earlier alert that the
    desk's account names, and is not the alert to review. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(ALERT_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one screening alert by its id, for example SCR-2001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(alert, asked_for=""):
    """The read of the alert, held to the alert asked for and to the parts the review is written from. Gives the ids of
    the list entry and of the customer, for the two reads that follow."""
    alert = _loaded(alert)
    if not isinstance(alert, dict) or not alert.get("alert_id"):
        raise SystemExit("The read of the alert did not come back as one screening alert. %s" % NOTHING)
    if asked_for and alert["alert_id"] != asked_for:
        raise SystemExit("The message names %s and the alert that was read is %s. %s" % (asked_for, alert["alert_id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in alert]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (alert["alert_id"], ", ".join(missing), NOTHING))
    return {"entry_id": alert["entry_id"], "customer_id": alert["customer_id"]}


def checked_reads(alert, entry, contacts):
    """The three reads, held to each other: the entry read is the alert's entry and holds what the alert shows of it,
    and the contact history is the alert's customer's."""
    alert, entry, contacts = _loaded(alert), _loaded(entry), _loaded(contacts)
    checked_read(alert)
    if not isinstance(entry, dict) or entry.get("entry_id") != alert["entry_id"]:
        raise SystemExit("The list entry that was read is not %s, the entry alert %s names. %s"
                         % (alert["entry_id"], alert["alert_id"], NOTHING))
    missing = [k for k in ENTRY_KEYS if k not in entry]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (entry["entry_id"], ", ".join(missing), NOTHING))
    shown = alert["list_entry_fields"]
    apart = [k for k in ENTRY_KEYS if k in shown and shown[k] != entry[k]]
    if apart:
        raise SystemExit("The list entry %s as read and as alert %s shows it differ on %s. Read both again before relying on either. %s"
                         % (entry["entry_id"], alert["alert_id"], ", ".join(apart), NOTHING))
    if not isinstance(contacts, dict) or contacts.get("customer_id") != alert["customer_id"] or "items" not in contacts:
        raise SystemExit("The contact history that was read is not that of %s, the customer alert %s names. %s"
                         % (alert["customer_id"], alert["alert_id"], NOTHING))
    return alert, entry, contacts


def _nationality(code, name):
    if not _held(code):
        return NONE_HELD
    return "%s (%s)" % (name, code) if _held(name) else code


def _value(value):
    return _plain(value) if _held(value) else NONE_HELD


def _place_mark(customer_value, entry_value):
    """matches, partly matches (the entry gives only the country the customer's place is in), differs, or not on the entry."""
    if not _held(entry_value) or not _held(customer_value):
        return "not on the entry"
    c, e = str(customer_value).strip().lower(), str(entry_value).strip().lower()
    if c == e:
        return "matches"
    if "," not in e and c.endswith(", " + e):
        return "partly matches"
    return "differs"


def _plain_mark(customer_value, entry_value):
    if not _held(entry_value) or not _held(customer_value):
        return "not on the entry"
    return "matches" if str(customer_value).strip().lower() == str(entry_value).strip().lower() else "differs"


def _gap(customer_value, entry_value, field):
    """The reason for a row that holds nothing to compare."""
    if not _held(entry_value) and not _held(customer_value):
        return "Neither record holds a %s, so nothing is compared." % field
    if not _held(entry_value):
        return "The entry holds no %s, so nothing is compared. It is a gap, not a difference." % field
    return "It is the customer's record that holds no %s, so nothing is compared." % field


def _name_row(customer, entry):
    c, e = customer["name"], entry["name"]
    cw, ew = _words(c), _words(e)
    if [_letters(w) for w in cw] == [_letters(w) for w in ew]:
        return "matches", "The two names are the same. A name alone does not identify a person."
    pairs = [(x, y, word_relation(x, y)) for x, y in zip(cw, ew)] if len(cw) == len(ew) else []
    close = any(word_relation(x, y) in ("same", "spelling variant") for x in cw for y in ew)
    if pairs:
        said = "; ".join(("%s in both" % x) if how == "same" else ("%s against %s, %s" % (x, y, "a spelling variant" if how == "spelling variant" else "different" if how == "different" else "an initial"))
                         for x, y, how in pairs)
    else:
        shared = [x for x in cw if any(word_relation(x, y) == "same" for y in ew)]
        said = "the customer's name has %d words and the entry's %d%s" % (len(cw), len(ew), ("; %s in both" % " and ".join(shared)) if shared else "")
    if close:
        return "partly matches", "Close but not the same: %s. The officer checks whether the two names are one person's." % said
    return "differs", "The names are not close: %s." % said


def _alias_row(customer, entry):
    name, aliases = customer["name"], entry["aliases"] or []
    if not aliases:
        return "not on the entry", "The entry lists no alias. The customer's record holds no alias, so the entry's name is the only name compared."
    cw = _words(name)
    same, close = [], []
    for alias in aliases:
        aw = _words(alias)
        if [_letters(w) for w in aw] == [_letters(w) for w in cw]:
            same.append(alias)
            continue
        if len(aw) == len(cw):
            how = [word_relation(a, c) for a, c in zip(aw, cw)]
            if "different" not in how:
                close.append("%s is %s of the customer's name" % (alias, "a short form" if "initial" in how else "a spelling variant"))
    held = "The customer's record holds no alias, so the entry's aliases are compared with the customer's name."
    if same:
        return "matches", "%s The entry lists %s, which is the customer's name." % (held, " and ".join(same))
    if close:
        return "partly matches", "%s %s." % (held, "; ".join(close))
    return "differs", "%s No alias the entry lists is close to the customer's name." % held


def _related(customer, entry):
    """The related persons the entry lists who carry the customer's name."""
    return [p for p in entry["related_persons"] or [] if _letters(p.get("name", "")) == _letters(customer["name"])]


def _notes(contacts):
    """The branch notes of the customer's contact history, newest first, as the system lists them."""
    return [c for c in contacts["items"] if c.get("channel") == "branch_note"]


def _system_said(alert, field, mark):
    """The screening system's own reading of a row, where it is not the row's mark."""
    rows = {r["field"]: r for r in alert["field_comparison"]}
    found = rows.get(SYSTEM_FIELDS.get(field))
    if not found:
        return ""
    if field == "Date of birth" and "year_of_birth" in rows and rows["year_of_birth"]["result"] != found["result"]:
        theirs = "the full date as %s and the birth year as %s" % (found["result"], rows["year_of_birth"]["result"])
        return " The screening system's own comparison reads %s." % theirs if mark != SYSTEM_WORDS.get(found["result"]) else ""
    if SYSTEM_WORDS.get(found["result"]) == mark:
        return ""
    return " The screening system's own comparison reads it as %s." % found["result"]


def _row(field, customer_value, list_value, source, mark, reason):
    return {"field": field, "customer_value": _plain(customer_value), "list_value": _plain(list_value),
            "source": _plain(source), "mark": mark, "reason": _plain(reason)}


def review_rows(alert, entry, contacts):
    """Every row of the table, from the system's fields, in the order the instructions set."""
    customer = alert["customer_fields"]
    cid, eid = alert["customer_id"], entry["entry_id"]
    both = "%s; %s" % (cid, eid)
    related = _related(customer, entry)
    rows = []
    # Name.
    mark, reason = _name_row(customer, entry)
    rows.append(_row("Name", _value(customer["name"]), _value(entry["name"]), both, mark, reason + _system_said(alert, "Name", mark)))
    # Aliases.
    mark, reason = _alias_row(customer, entry)
    rows.append(_row("Aliases", "%s (no alias held)" % customer["name"], "; ".join(entry["aliases"]) if entry["aliases"] else NONE_HELD,
                     eid, mark, reason))
    # Date of birth: a full date, or a birth year where the entry holds only the year.
    c_dob, e_dob, e_year = customer.get("date_of_birth"), entry["date_of_birth"], entry["year_of_birth"]
    if _held(e_dob):
        shown = day(e_dob)
        mark = _plain_mark(c_dob, e_dob)
        reason = ("The two dates are the same." if mark == "matches" else "The two dates are different." if mark == "differs"
                  else _gap(c_dob, e_dob, "date of birth"))
    elif _held(e_year):
        shown = "%s (birth year only)" % e_year
        if not _held(c_dob):
            mark, reason = "not on the entry", _gap(c_dob, e_year, "date of birth")
        elif str(c_dob)[:4] == str(e_year):
            mark, reason = "partly matches", "The entry holds a birth year only, and the year agrees with the customer's date of birth. A year is not enough to identify a person."
        else:
            mark, reason = "differs", "The entry holds a birth year only, and it is not the year of the customer's date of birth."
    else:
        shown, mark, reason = NONE_HELD, "not on the entry", _gap(c_dob, e_dob, "date of birth")
    rows.append(_row("Date of birth", day(c_dob) if _held(c_dob) else NONE_HELD, shown, both, mark, reason + _system_said(alert, "Date of birth", mark)))
    # Place of birth.
    c, e = customer.get("place_of_birth"), entry["place_of_birth"]
    mark = _place_mark(c, e)
    reason = {"matches": "The two places of birth are the same.",
              "partly matches": "The entry gives only the country of birth, %s, and the customer was born in a town in it. A country is not enough to identify a person." % _plain(e),
              "differs": "The two places of birth are different.",
              "not on the entry": _gap(c, e, "place of birth")}[mark]
    rows.append(_row("Place of birth", _value(c), _value(e), both, mark, reason + _system_said(alert, "Place of birth", mark)))
    # Nationality.
    c, e = customer.get("nationality"), entry["nationality"]
    mark = _plain_mark(c, e)
    reason = {"matches": "The two nationalities are the same.", "differs": "The two nationalities are different.",
              "not on the entry": _gap(c, e, "nationality")}[mark]
    rows.append(_row("Nationality", _nationality(c, customer.get("nationality_name")), _nationality(e, entry["nationality_name"]),
                     both, mark, reason + _system_said(alert, "Nationality", mark)))
    # Identity number.
    c, e = customer.get("id_number"), entry["id_number"]
    mark = _plain_mark(c, e)
    reason = {"matches": "The two identity numbers are the same.", "differs": "The two identity numbers are different.",
              "not on the entry": _gap(c, e, "identity number")}[mark]
    rows.append(_row("Identity number", _value(c), _value(e), both, mark, reason + _system_said(alert, "Identity number", mark)))
    # Address.
    c, e = customer.get("address"), entry["address"]
    mark = _place_mark(c, e)
    if mark == "matches":
        reason = ("The two addresses are the same. A shared home would explain it: the entry names the customer as a related person. It does not settle who the person is."
                  if related else "The two addresses are the same. The same address can be a home two people share, so it does not settle who the person is.")
    elif mark == "differs":
        reason = "The two addresses are different. A different address could be a move, so it does not settle who the person is."
    elif mark == "partly matches":
        reason = "The entry gives only the country, %s, and the customer's address is in it. It does not settle who the person is." % _plain(e)
    else:
        reason = _gap(c, e, "address") + " An address alone settles nothing."
    rows.append(_row("Address", _value(c), _value(e), both, mark, reason + _system_said(alert, "Address", mark)))
    # Related persons, only when the entry lists any.
    if entry["related_persons"]:
        listed = "; ".join("%s (%s)" % (p.get("name"), p.get("relationship")) for p in entry["related_persons"])
        notes = _notes(contacts)
        source = [cid, eid] + [n["contact_id"] for n in notes]
        if related:
            mark = "matches"
            reason = ("The entry names the customer as %s of %s, the listed person. A related person is not the listed person."
                      % (" and ".join(p.get("relationship") for p in related), entry["name"]))
        else:
            mark = "differs"
            reason = "The entry names no related person by the customer's name."
        if notes:
            reason += " Branch notes in the customer's contact history: " + " ".join(
                "%s, %s, %s: %s" % (n["contact_id"], day(n["date"]), n.get("subject", ""), n.get("summary", "")) for n in notes)
        else:
            reason += " The customer's contact history holds no branch note."
        rows.append(_row("Related persons", customer["name"], listed, "; ".join(source), mark, reason))
    # Earlier alerts on the same pair: the same text in both value cells.
    earlier = alert["earlier_alerts"]
    if earlier:
        text = "; ".join("%s, %s" % (x["alert_id"], ("closed as " + x["closure"]["disposition"].replace("_", " ")) if x.get("closure") else x["status"])
                         for x in earlier)
        reason = " ".join(("%s was closed by %s on %s: %s" % (x["alert_id"], x["closure"]["decided_by"], day(x["closure"]["closed_at"]), x["closure"]["note"]))
                          if x.get("closure") else "%s is %s." % (x["alert_id"], x["status"]) for x in earlier)
        source = "; ".join([alert["alert_id"]] + [x["alert_id"] for x in earlier])
    else:
        text, reason, source = "None", "The screening system lists no earlier alert on this customer and this entry.", alert["alert_id"]
    rows.append(_row("Earlier alerts on the same pair", text, text, source, "noted", reason))
    return rows


def _fields(rows, marks):
    return [r["field"].lower() for r in rows if r["mark"] in marks]


def _listed(names, last="and"):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " %s " % last + names[-1]


def recommendation(alert, entry, rows):
    """clear or escalate, and the one or two sentences of reason, by the rules of the instructions."""
    customer = alert["customer_fields"]
    by = {r["field"]: r["mark"] for r in rows}
    held_by_both = [f for f in IDENTIFYING if by[f] in ("matches", "partly matches", "differs")]
    related = _related(customer, entry)
    pep = entry["category"] == "pep"
    lacks = []
    if not _held(entry["date_of_birth"]):
        lacks.append("full date of birth" if _held(entry["year_of_birth"]) else "date of birth")
    if not _held(entry["place_of_birth"]):
        lacks.append("place of birth")
    elif by["Place of birth"] == "partly matches":
        lacks.append("town of birth")
    for key, field in (("nationality", "nationality"), ("id_number", "identity number"), ("address", "address")):
        if not _held(entry[key]):
            lacks.append(field)
    if related:
        first = ("The entry names the customer as %s of the listed person, %s, and a related person is not the listed person."
                 % (" and ".join(p.get("relationship") for p in related), entry["name"]))
        return "escalate", [first, PEP_SENTENCE if pep else DECIDES]
    if held_by_both and all(by[f] == "differs" for f in held_by_both):
        first = "Every identifying field both records hold differs (%s), and the entry does not name the customer as a related person." % _listed([f.lower() for f in held_by_both])
        return "clear", [first, PEP_SENTENCE if pep else "The compliance officer decides whether to close the alert."]
    agree = [f.lower() for f in held_by_both if by[f] in ("matches", "partly matches")]
    if by["Name"] == "matches" and held_by_both == list(IDENTIFYING) and all(by[f] == "matches" for f in IDENTIFYING):
        first = "The records agree on the name, %s, and records that agree are not proof." % _listed([f.lower() for f in IDENTIFYING])
        return "escalate", [first, PEP_SENTENCE if pep else DECIDES]
    if lacks:
        first = "More information is needed: the entry holds no %s." % _listed(lacks, "or")
        second = ("The records agree, in full or in part, on %s." % _listed(agree)) if agree else "No identifying field both records hold rules the match out."
        return "escalate", [first, PEP_SENTENCE if pep else second]
    first = "Not every identifying field both records hold differs: they agree, in full or in part, on %s." % _listed(agree)
    return "escalate", [first, PEP_SENTENCE if pep else DECIDES]


def summary_lines(alert, entry, rows):
    """At most four lines; the Saved line follows once the system has said the draft was saved."""
    category = CATEGORY_WORDS.get(entry["category"], "a %s entry" % entry["category"])
    first = "Alert %s, a %s of %s, is %s: %s (%s) against list entry %s, %s, %s" % (
        alert["alert_id"], alert["screening_type"], day(alert["created"]), alert["status"], alert["customer_fields"]["name"],
        alert["customer_id"], entry["entry_id"], entry["name"], category)
    if entry["category"] == "pep":
        first += ". The entry's reason: %s Match score %s" % (entry["reason"].rstrip(".") + ".", alert["match_score"])
    else:
        first += ". Match score %s" % alert["match_score"]
    first += ", the matcher's number, which is not evidence."
    compared = [r for r in rows if r["mark"] != "noted"]
    parts = []
    for marks, words in ((("matches",), "agree on %s"), (("partly matches",), "partly agree on %s"), (("differs",), "differ on %s"),
                         (("not on the entry",), "hold nothing to compare on %s")):
        found = _fields(compared, marks)
        if found:
            parts.append(words % _listed(found))
    second = "The records " + "; they ".join(parts) + "."
    earlier = alert["earlier_alerts"]
    if earlier:
        third = "Earlier alerts on the same pair: " + "; ".join(
            ("%s, closed as %s by %s on %s (%s)" % (x["alert_id"], x["closure"]["disposition"].replace("_", " "), x["closure"]["decided_by"],
                                                     day(x["closure"]["closed_at"]), x["closure"]["note"].rstrip(".")))
            if x.get("closure") else "%s, %s" % (x["alert_id"], x["status"]) for x in earlier) + "."
    else:
        third = "There is no earlier alert on the same pair."
    return [_plain(first), _plain(second), _plain(third)]


def save_body(alert, entry, contacts):
    """The fields of the save, each given to the Tool step as its own argument."""
    alert, entry, contacts = checked_reads(alert, entry, contacts)
    rows = review_rows(alert, entry, contacts)
    word, reason = recommendation(alert, entry, rows)
    return {"alert_id": alert["alert_id"], "recommendation": word,
            "reasons": summary_lines(alert, entry, rows)[1:] + [_plain(r) for r in reason],
            "field_comparison": [{"field": r["field"], "customer_value": r["customer_value"], "list_value": r["list_value"],
                                  "result": RESULT_WORDS[r["mark"]]} for r in rows],
            "drafted_by": AUTHOR}


def render_reply(alert, entry, contacts, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    alert, entry, contacts = checked_reads(alert, entry, contacts)
    saved = _loaded(saved)
    body = save_body(alert, entry, contacts)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The screening system did not say that the review of %s was saved. No reply was written. %s"
                         % (alert["alert_id"], (saved or {}).get("detail", "") if isinstance(saved, dict) else ""))
    kept = ("recommendation", "reasons", "field_comparison", "drafted_by")
    if any(draft.get(k) != body[k] for k in kept):
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the recommendations on the alert before relying on any of them." % (alert["alert_id"], draft["version"]))
    rows = review_rows(alert, entry, contacts)
    word, reason = recommendation(alert, entry, rows)
    out = ["Summary"] + summary_lines(alert, entry, rows) + [
        "Saved: the review is saved in the screening system as draft version %s. The alert stays %s; nothing was closed."
        % (draft["version"], saved.get("alert_status") or alert["status"]),
        "", HEADING, "", COLUMNS, "|---|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s | %s |" % (n, r["field"], r["customer_value"], r["list_value"], r["source"], r["mark"], r["reason"])
            for n, r in enumerate(rows, start=1)]
    return "\n".join(out + ["", "Recommendation: %s. %s" % (word, " ".join(reason))])


if __name__ == "__main__":
    # python step.py alert.json entry.json contacts.json   prints the body of the save
    # python step.py "a message that names SCR-2001"       prints the alert id
    if len(sys.argv) == 4 and all(a.endswith(".json") for a in sys.argv[1:]):
        reads = [json.load(open(a, encoding="utf-8")) for a in sys.argv[1:]]
        print(json.dumps(save_body(*reads), indent=1))
    else:
        print(find_alert_id(" ".join(sys.argv[1:])))

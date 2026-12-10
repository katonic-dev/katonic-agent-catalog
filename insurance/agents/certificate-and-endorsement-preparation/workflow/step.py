"""Certificate and Endorsement Preparation, the code steps of the workflow. Plain Python, standard library only.

One graph takes a certificate request or a change request. The servicing system checks every item it took out of a
certificate request against the policy as it stands on the certificate date, measures a change request against the
servicing rules and works out the premium adjustment. The request in the requester's words, and the policy wording
with its endorsements, are text that no system reads. The request reader, a published model agent with the plain reads
of the servicing system, reads them and answers with one JSON object: each thing the request asks, with the request's
words, its mark (held, held at another figure or not held; asked, for a change) and the words of the wording or the
endorsement it rests on, and any words in the request that try to instruct it. These functions are the controls around
it: they hold every quote to its text letter for letter and every name, figure and mark to what the system holds, fill
the template from the system's answers, choose the next step and write the reply.

find_request_id(message)                               the one certificate request or change request id in the message
read_summary(read, asked_for)                          holds the read to the request asked for
answer_faults(answer, read)                            the answer held to the read, and its faults
first_check(answer, read, asked_for)                   the first check: whether it passed, the faults, and the message
                                                       of the second reading
final_answer(first, second, read, asked_for)           the answer the rest of the graph uses: the first where it
                                                       passed, else the second, held to the same check, or stop
checked_summary(checked)                               what the check hands on, in short
draft_body(checked, read)                              the body of save_prepared_draft
render_reply(read, checked, saved)                     the reply, once the system says the draft was saved

read is what get_request_to_prepare returns, and saved what save_prepared_draft returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the request reader once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys
from datetime import date

REQUEST_ID = r"\b(?:CRQ|CHG)-\d{4}\b"
ID = r"\b(?:CRQ|CHG|POL|END|TMI|ET|CT|SR)-[A-Z0-9-]*\d[A-Z0-9-]*\b"
FIGURE = r"\d+(?:[.,]\d+)*"
MONEY = r"\d{1,3}(?:,\d{3})*\.\d{2}"
BRACKET = r"\[[^\]]*\]"                          # words in square brackets: a place the template leaves to be filled
ITEMS = "[EACH ITEM THE REQUEST ASKS TO BE SHOWN, WITH THE FIGURE FROM THE SCHEDULE AS IT STANDS ON THE CERTIFICATE DATE]"
PREMIUM = "[THE ADDITIONAL PREMIUM OR RETURN PREMIUM AS THE SYSTEM WORKS IT OUT, WITH ITS WORKING, OR No change in premium, OR To be worked out after referral]"
# the mark of a row of the certificate table, for each result the system's check gives
RESULT_MARKS = {"in_force_on_the_date": "as asked", "matches_the_policy": "as asked", "shown_from_the_policy": "as asked",
                "not_in_force_on_the_date": "differs", "higher_than_the_policy": "differs", "lower_than_the_policy": "differs",
                "not_on_the_policy": "differs"}
# the closed lists the reader chooses from
CERTIFICATE_KINDS = ("limit", "party", "waiver", "cover")
CERTIFICATE_MARKS = ("held", "held at another figure", "not held")
CHANGE_KINDS = ("change",)
CHANGE_MARKS = ("asked",)
# a limit by its plain name, and the field of the schedule that holds it
LIMITS = {"sum insured for the vehicle": "sum_insured", "sum insured": "sum_insured", "third party property limit": "third_party_property_limit",
          "buildings sum insured": "buildings_sum_insured", "contents sum insured": "contents_sum_insured", "deductible": "deductible",
          "alternative accommodation limit": "alternative_accommodation_limit"}
LABELS = {"sum_insured": "sum insured for the vehicle", "third_party_property_limit": "third party property limit",
          "buildings_sum_insured": "buildings sum insured", "contents_sum_insured": "contents sum insured", "deductible": "deductible",
          "alternative_accommodation_limit": "alternative accommodation limit"}
# a change by its plain name, and the kind of change of the servicing system
CHANGES = {"address": "address", "change of address": "address", "vehicle": "vehicle", "change of vehicle": "vehicle",
           "sum insured": "sum_insured", "change of sum insured": "sum_insured", "driver": "add_driver", "added driver": "add_driver",
           "cancellation": "cancellation"}
# the system's item kinds, and the reader's kind for each
ITEM_KINDS = {"limit": "limit", "interested_party": "party", "waiver_of_recovery": "waiver"}
# where each place of an endorsement template is filled from, in what_changes of the change request: the field and its kind
CHANGE_FIELDS = {"[NEW ADDRESS]": ("new_address", "text"), "[PRESENT ADDRESS]": ("present_address", "text"),
                 "[NEW VEHICLE]": ("new_vehicle", "text"), "[NEW REGISTRATION]": ("new_registration", "text"),
                 "[PRESENT VEHICLE]": ("present_vehicle", "text"), "[PRESENT REGISTRATION]": ("present_registration", "text"),
                 "[NAME OF THE SUM INSURED]": ("label", "text"), "[NEW SUM INSURED]": ("new_sum_insured", "amount"),
                 "[PRESENT SUM INSURED]": ("present_sum_insured", "amount"), "[DRIVER NAME]": ("driver_name", "text"),
                 "[DATE OF BIRTH]": ("date_of_birth", "date"), "[CANCELLATION DATE]": ("cancel_on", "date")}
# the rule that belongs to a kind of change: its sentence is given whether or not the rule applies
RULE_OF_THE_KIND = {"address": "SR-2", "sum_insured": "SR-3", "cancellation": "SR-4", "add_driver": "SR-5"}
ADJUSTMENT_KEYS = ("worked_out", "kind", "amount", "working", "note")
ROW_NAMES = ("Paragraph 1: policy, holder and effective date", "Paragraph 2: the change", "Paragraph 3: premium",
             "Paragraph 4: closing paragraph")
PARTS = ("asked",)                     # the part every answer holds
EXTRA_PARTS = ("instructions",)        # the part that may be left out when empty
QUOTE_LEAST = 10        # a quote is at least this long, so that it says something
QUOTE_MOST = 300        # and at most this long, so that it fits one cell
QUOTE_ENDS = " .,;:!?\"'"
NOT_IN_FORCE = "No certificate text is written: the policy is not in force on the certificate date."
AUTHOR = "Certificate and Endorsement Preparation (model-led)"
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the request or the wording again with "
          "your tools and copy the words exactly as they are written. Where a mark was refused, read the policy again and "
          "give the mark it holds. Where a figure was refused, take it out of your sentence. Give the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes and quotation marks."""
    text = str(value if value is not None else "").replace("|", "/")
    for curly, straight in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"')):
        text = text.replace(curly, straight)
    return " ".join(text.split())


def usd(amount):
    return "USD {:,.2f}".format(amount)


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def _is_amount(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def _same(a, b):
    """Two names are the same name when they are the same letters, case and spaces aside."""
    return _plain(a).casefold() == _plain(b).casefold()


def _paragraphs(template):
    """The numbered paragraphs of a template, or nothing where it is not a template."""
    rows = template.get("paragraphs") if isinstance(template, dict) else None
    ok = isinstance(rows, list) and bool(rows) and bool(template.get("template_id")) \
        and all(isinstance(p, dict) and p.get("number") and isinstance(p.get("text"), str) and p["text"] for p in rows)
    return rows if ok else []


def fill(text, values, template_id):
    """One paragraph of a template with every place in square brackets filled from values. Returns the text and the
    places the record gives no value for. A place this form has no rule for stops the run: nothing is guessed. Where
    the template sets a full stop after a place, a value that ends in one does not bring a second."""
    missing = []
    for place in re.findall(BRACKET, text):
        if place not in values:
            raise SystemExit("Template %s holds the place %s, and this form has no rule for filling it. %s" % (template_id, place, NOTHING))
        value = values[place]
        if value in (None, ""):
            missing.append(place)
        else:
            text = text.replace(place + ".", str(value).rstrip(".") + ".").replace(place, str(value))
    return text, missing


# ---------------------------------------------------------------- the message and the read

def find_request_id(message):
    """The one request id the message names: a certificate request (CRQ-) or a change request (CHG-). No id, or two
    different ids, stops the run."""
    found = sorted(set(re.findall(REQUEST_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one certificate request or one change request by its id, for example CRQ-7401 or "
                         "CHG-7308. It names %s. Nothing was prepared or saved." % (", ".join(found) or "none"))
    return found[0]


def _check_certificate(request, template):
    """Stop unless the certificate request holds the system's check, the policy as it stands and a template."""
    request_id = request["certificate_request_id"]
    holder = request.get("certificate_holder")
    if not isinstance(holder, dict) or not holder.get("name") or not holder.get("address") or not request.get("certificate_date"):
        raise SystemExit("Certificate request %s does not give the certificate holder with name and address and the certificate date. "
                         "No certificate can be written without them: a person asks the requester. %s" % (request_id, NOTHING))
    check, stands, asked = request.get("checked_against_the_policy"), request.get("policy_as_it_stands_on_the_certificate_date"), request.get("must_show")
    whole = isinstance(check, dict) and isinstance(stands, dict) and isinstance(asked, list) and isinstance(check.get("rows"), list) \
        and isinstance(check.get("can_be_prepared_as_asked"), bool) and isinstance(check.get("differences"), list) and bool(check.get("sentence"))
    if whole:
        rows = check["rows"]
        whole = all(isinstance(r, dict) and r.get("result") in RESULT_MARKS and r.get("sentence") for r in rows) \
            and [r.get("item_id") for r in rows] == ["COVER"] + [x.get("item_id") for x in asked if isinstance(x, dict)] \
            and len(rows) == len(asked) + 1 and len({r["item_id"] for r in rows}) == len(rows) \
            and check["can_be_prepared_as_asked"] is (not check["differences"]) \
            and all(isinstance(x, str) and x for x in check["differences"]) \
            and all(stands.get(k) for k in ("policy_id", "holder", "address", "period_start", "period_end", "wording_id", "wording_version")) \
            and stands["policy_id"] == request.get("policy_id") \
            and isinstance(stands.get("cover_on_the_date"), dict) \
            and stands["cover_on_the_date"].get("in_force") is (rows[0]["result"] == "in_force_on_the_date") \
            and isinstance(stands.get("schedule_on_the_date"), dict) and isinstance(stands.get("interested_parties"), list) \
            and isinstance((stands.get("waiver_of_rights_of_recovery") or {}).get("in_favour_of"), list) \
            and isinstance(stands.get("endorsements_in_effect"), list) \
            and all(isinstance(e, dict) and e.get("endorsement_id") and e.get("title") and e.get("effective") for e in stands["endorsements_in_effect"])
    if not whole:
        raise SystemExit("Certificate request %s cannot be read whole: the system's check, the items asked or the policy as it stands "
                         "is missing or does not hold together. %s" % (request_id, NOTHING))
    if not _paragraphs(template) or template.get("template_id") != "CT-COI-1":
        raise SystemExit("The certificate template was not read. %s" % NOTHING)


def _check_change(request, template):
    """Stop unless the change request holds what changes, the rules and the premium adjustment, and the template is the
    one for its kind of change."""
    request_id = request["change_request_id"]
    stands, changes, rules = request.get("policy_as_it_stands_on_the_effective_date"), request.get("what_changes"), request.get("rules")
    adjustment, applying, points = request.get("premium_adjustment"), request.get("rules_that_apply"), request.get("points_to_raise_by_rule_sr_7")
    whole = isinstance(stands, dict) and bool(stands.get("policy_id")) and bool(stands.get("holder")) and stands.get("policy_id") == request.get("policy_id") \
        and bool(request.get("effective_date")) and bool(request.get("change_type")) and bool(request.get("change_type_label")) \
        and isinstance(changes, dict) and changes.get("change_type") == request["change_type"] \
        and isinstance(rules, list) and all(isinstance(r, dict) and r.get("rule_id") and isinstance(r.get("applies"), bool) and r.get("sentence")
                                            for r in rules) \
        and isinstance(applying, list) and isinstance(points, list) and all(isinstance(x, str) and x for x in points) \
        and isinstance(adjustment, dict) and isinstance(adjustment.get("worked_out"), bool) and bool(adjustment.get("kind"))
    if whole:
        whole = applying == [r["rule_id"] for r in rules if r["applies"]] and all(r.get("sends_to") for r in rules if r["applies"]) \
            and len({r["rule_id"] for r in rules}) == len(rules) \
            and (not adjustment["worked_out"] or adjustment["kind"] == "no_change" or (bool(adjustment.get("note")) and bool(adjustment.get("working"))))
    if not whole:
        raise SystemExit("Change request %s cannot be read whole: the policy as it stands, what changes, the rules or the premium "
                         "adjustment is missing or does not hold together. %s" % (request_id, NOTHING))
    if not _paragraphs(template) or template.get("for_change_type") != request["change_type"]:
        raise SystemExit("The endorsement template read is not the one for the kind of change of %s (%s). %s"
                         % (request_id, request["change_type_label"], NOTHING))


def check_read(read, asked_for=""):
    """Stop unless the read is one request, the one asked for, still to be prepared, whole, with its template and the
    policy wording on its date. A read that does not fit stops the run: a second reading cannot mend it."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("request_id") or not isinstance(read.get("request"), dict):
        if asked_for:
            raise SystemExit("The servicing system holds no certificate request or change request with the id %s. %s" % (asked_for, NOTHING))
        raise SystemExit("The request was not read. %s" % NOTHING)
    request_id, kind, request = read["request_id"], read.get("kind"), read["request"]
    if asked_for and request_id != asked_for:
        raise SystemExit("The message names %s and the request that was read is %s. %s" % (asked_for, request_id, NOTHING))
    own = request.get("certificate_request_id") if kind == "certificate_request" else request.get("change_request_id") if kind == "change_request" else None
    if own != request_id:
        raise SystemExit("The read of %s is not one certificate request or one change request with that id. %s" % (request_id, NOTHING))
    if request.get("status") != "received":
        raise SystemExit("Request %s has the status %s and not received. Nothing was prepared and nothing was saved." % (request_id, request.get("status")))
    template, wording = _loaded(read.get("template")), read.get("wording")
    if kind == "certificate_request":
        _check_certificate(request, template)
        on = request["certificate_date"]
    else:
        _check_change(request, template)
        on = request["effective_date"]
    clauses = (wording.get("wording") or {}).get("clauses") if isinstance(wording, dict) else None
    if not isinstance(wording, dict) or wording.get("policy_id") != request.get("policy_id") or wording.get("on") != on \
            or not isinstance(clauses, list) or not all(isinstance(c, dict) and c.get("text") for c in clauses) \
            or not isinstance(wording.get("endorsements"), list) \
            or not all(isinstance(e, dict) and e.get("endorsement_id") and e.get("text") for e in wording["endorsements"]):
        raise SystemExit("The policy wording read for %s is not the wording of its policy on %s, with its clauses and endorsements. %s"
                         % (request_id, long_date(on), NOTHING))
    return read


def read_summary(read, asked_for=""):
    """What the step that checks the read hands on: the request, its kind and its policy."""
    read = check_read(read, asked_for)
    return {"request_id": read["request_id"], "kind": read["kind"], "policy_id": read["request"]["policy_id"]}


# ---------------------------------------------------------------- the reader's answer

def read_answer(text):
    """The reader's reply as one object: a bare object, an object in a code fence, or an object under one key. The
    object is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The request reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The request reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The request reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def _bare(words):
    return _plain(words).strip(QUOTE_ENDS)


def _quoted(quote, texts, where, faults, of_the_request=True):
    """A quote must be one run of words of one of the texts it may come from, letter for letter, end marks stripped."""
    bare = _bare(quote)
    if not QUOTE_LEAST <= len(bare) <= QUOTE_MOST:
        faults.append("the quote of %s is not between %d and %d characters long" % (where, QUOTE_LEAST, QUOTE_MOST))
    elif not [t for t in texts if bare in _plain(t)]:
        faults.append("the quote of %s is not in the request's words word for word: %r" % (where, bare) if of_the_request
                      else "the words of %s are not in the text they are said to come from: %r" % (where, bare))
    return bare


def _figures(text):
    """Every figure of a text, ids left out, each as written and as a number: USD 2,400 and 2,400.00 are the same
    figure. A run of digits and points that is not one number, such as 1.2.3, is kept as written."""
    out = []
    for f in re.findall(FIGURE, re.sub(ID, " ", _plain(text))):
        try:
            out.append((f, float(f.replace(",", ""))))
        except ValueError:
            out.append((f, f))
    return out


def _figure_faults(where, said, sources, faults):
    """Each figure of a sentence of the reader's own that is in none of the texts it rests on."""
    held = {value for source in sources for _, value in _figures(source)}
    for written, value in _figures(said):
        if value not in held:
            faults.append("%s gives the figure %s, which is found nowhere in what it rests on" % (where, written))


def _policy_texts(wording):
    """What a quote of the policy may come from: each clause of the wording under the wording's id, and each endorsement
    under its own id."""
    texts = {_plain(wording["wording"].get("wording_id")).upper(): [c["text"] for c in wording["wording"]["clauses"]]}
    for e in wording["endorsements"]:
        texts[e["endorsement_id"].upper()] = [e["text"]]
    return texts


def _record_text(read):
    """The record of the request as text, for the figures and dates a sentence of the reader may take from it."""
    request, wording = read["request"], read["wording"]
    parts = [json.dumps(request.get("certificate_holder") or {}), request.get("received", ""), wording["period_start"], wording["period_end"],
             wording["on"], wording["cover_on_the_date"].get("reason", "")]
    parts += [long_date(x) for x in (wording["period_start"], wording["period_end"], wording["on"]) if x]
    parts += [usd(v) for v in wording["schedule_on_the_date"].values() if _is_amount(v)]
    parts += ["%s %s %s %s" % (e["endorsement_id"], e["effective"], long_date(e["effective"]), e["text"]) for e in wording["endorsements"]]
    if read["kind"] == "certificate_request":
        parts += [r["sentence"] for r in request["checked_against_the_policy"]["rows"]]
    else:
        parts += [json.dumps(request["what_changes"]), request["effective_date"], long_date(request["effective_date"])]
        parts += [r["sentence"] for r in request["rules"]] + [str(request["premium_adjustment"].get(k) or "") for k in ("note", "working")]
    return " ".join(str(x) for x in parts)


def _expected(entry, stands):
    """The mark the policy as the system holds it on the date gives a thing asked: held, held at another figure or not held."""
    if not stands["cover_on_the_date"]["in_force"]:
        return "not held"
    if entry["kind"] == "cover":
        return "held"
    if entry["kind"] == "limit":
        holds = stands["schedule_on_the_date"].get(entry["field"])
        if not _is_amount(holds):
            return "not held"
        return "held" if entry["value"] is None or entry["value"] == holds else "held at another figure"
    if entry["kind"] == "party":
        return "held" if [p for p in stands["interested_parties"] if _same(p, entry["name"])] else "not held"
    return "held" if [p for p in stands["waiver_of_rights_of_recovery"]["in_favour_of"] if _same(p, entry["name"])] else "not held"


def _what_the_policy_holds(entry, stands, on):
    """What the system holds for a thing asked, in one sentence, for a fault and for the table."""
    if not stands["cover_on_the_date"]["in_force"]:
        return "the policy is not in force on %s" % long_date(on)
    if entry["kind"] == "cover":
        return "the policy is in force on %s" % long_date(on)
    if entry["kind"] == "limit":
        holds = stands["schedule_on_the_date"].get(entry["field"])
        return ("on %s the schedule gives a %s of %s" % (long_date(on), LABELS[entry["field"]], usd(holds)) if _is_amount(holds)
                else "the schedule holds no %s" % LABELS[entry["field"]])
    if entry["kind"] == "party":
        parties = stands["interested_parties"]
        return "the schedule names %s" % (", ".join(parties) if parties else "no interested party")
    return _plain(stands["waiver_of_rights_of_recovery"]["sentence"]).rstrip(".")


def _item_of(entry, asked):
    """The item the system took out of the words that a thing asked is, or None."""
    for x in asked:
        kind = ITEM_KINDS.get(x.get("kind"))
        if kind != entry["kind"]:
            continue
        if kind == "limit" and x.get("field") == entry["field"]:
            return x
        if kind in ("party", "waiver") and _same(x.get("party_name"), entry["name"]):
            return x
    return None


def answer_faults(answer, read):
    """The reader's answer held to the read. Gives the checked answer and the list of faults, each a short sentence: an
    answer that is not one JSON object, a part missing, a kind or a mark off the list, a name or an id the system does
    not hold, a quote that is not in its text, a figure found nowhere, a mark that is not what the policy holds, a thing
    the system took out of the words left out. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    request_id, kind, request, wording = read["request_id"], read["kind"], read["request"], read["wording"]
    certificate = kind == "certificate_request"
    text, record, policy = request["text"], _record_text(read), _policy_texts(wording)
    stands = request["policy_as_it_stands_on_the_certificate_date"] if certificate else None
    kinds, marks = (CERTIFICATE_KINDS, CERTIFICATE_MARKS) if certificate else (CHANGE_KINDS, CHANGE_MARKS)
    faults = []
    if _plain(answer.get("request", request_id)).upper() != request_id:
        faults.append("the answer is about %s, not %s" % (answer.get("request"), request_id))
    lists = {}
    for part in PARTS + EXTRA_PARTS:
        given = answer.get(part, [] if part in EXTRA_PARTS else None)
        if not isinstance(given, list):
            faults.append("the part %s is %s" % (part, "missing" if given is None else "not a list"))
            given = []
        lists[part] = given
    if len([x for x in lists["asked"] if isinstance(x, dict)]) != len(lists["asked"]):
        faults.append("an entry of the part asked is not an object")

    checked = []
    for n, x in enumerate([x for x in lists["asked"] if isinstance(x, dict)], start=1):
        where = "asked item %d" % n
        what, mark = _plain(x.get("kind")).lower(), _plain(x.get("mark")).lower()
        name, figure, source = _plain(x.get("name")), _plain(x.get("figure")), _plain(x.get("source")).upper()
        if what not in kinds:
            faults.append('%s has the kind "%s", which is not one of: %s' % (where, x.get("kind"), ", ".join(kinds)))
            continue
        if mark not in marks:
            faults.append('%s has the mark "%s", which is not one of: %s' % (where, x.get("mark"), ", ".join(marks)))
        quote = _quoted(x.get("quote"), [text], where, faults)
        finding = _plain(x.get("finding"))
        if not finding:
            faults.append("%s says nothing in its finding" % where)
        values = [v for _, v in _figures(figure)]
        if figure and (len(values) != 1 or values[0] not in [v for _, v in _figures(quote)]):
            faults.append("%s gives the figure %s, which is not in its quote" % (where, figure))
        entry = {"kind": what, "quote": quote, "name": name, "figure": figure, "value": values[0] if figure and len(values) == 1 else None,
                 "field": "", "mark": mark, "source": source, "wording": _bare(x.get("wording")), "finding": finding, "item": ""}
        if what == "limit":
            entry["field"] = LIMITS.get(name.lower(), "")
            if not entry["field"]:
                faults.append("%s names the limit %r, which is not one of: %s" % (where, name, ", ".join(sorted(LABELS.values()))))
            money = [f for f in re.findall(MONEY, quote)]
            if money and not figure:
                faults.append("%s quotes the figure %s and gives no figure" % (where, money[0]))
        elif what in ("party", "waiver"):
            if not name or _plain(name).casefold() not in _plain(text).casefold():
                faults.append("%s names the party %r, which is not written in the request's words" % (where, name))
        elif what == "change":
            if name.lower() not in CHANGES:
                faults.append("%s names the change %r, which is not one of: %s" % (where, name, ", ".join(sorted(set(CHANGES)))))
        # what the thing rests on in the policy
        if source and source != "SCHEDULE" and source not in policy:
            faults.append("%s rests on %s, which is not the wording or an endorsement of %s" % (where, source, wording["policy_id"]))
        elif entry["wording"] and source in policy:
            _quoted(x.get("wording"), policy[source], "%s (%s)" % (where, source), faults, of_the_request=False)
        elif entry["wording"]:
            faults.append("%s gives words of the policy with no wording or endorsement they come from" % where)
        if certificate and not source:
            faults.append("%s names nothing it rests on: the wording, an endorsement or the schedule" % where)
        _figure_faults(where, finding, [quote, entry["wording"], text, record], faults)
        if certificate and (what != "limit" or entry["field"]) and mark in marks:
            right = _expected(entry, stands)
            if mark != right:
                faults.append("%s (%s%s) is marked %s, and the policy holds it as %s: %s"
                              % (where, what, " " + name if name else "", mark, right,
                                 _what_the_policy_holds(entry, stands, request["certificate_date"])))
            if what == "waiver" and right == "held":
                giving = [e for e in wording["endorsements"] if e["in_effect_on_the_date"] and name.casefold() in e["text"].casefold()]
                if source not in [e["endorsement_id"].upper() for e in giving] or not entry["wording"]:
                    faults.append("%s is a waiver the policy holds by %s, and the answer does not quote it"
                                  % (where, ", ".join(e["endorsement_id"] for e in giving) or "an endorsement"))
        checked.append(entry)

    # every item the system took out of the words is read, once
    if certificate:
        asked = request["must_show"]
        for entry in checked:
            if entry["kind"] in ("limit", "party", "waiver"):
                item = _item_of(entry, asked)
                entry["item"] = item["item_id"] if item else ""
        for x in asked:
            given = [e for e in checked if e["item"] == x["item_id"]]
            what = (LABELS.get(x.get("field"), x.get("field")) if x["kind"] == "limit" else "%s %s" % (ITEM_KINDS[x["kind"]], x.get("party_name")))
            if len(given) != 1:
                faults.append("the request asks for the %s, and the answer gives it %s" % (what, "no entry" if not given else "%d times" % len(given)))
        given = {e["value"] for e in checked if e["kind"] == "limit" and e["value"] is not None}
        for money in sorted(set(re.findall(MONEY, _plain(text)))):
            if float(money.replace(",", "")) not in given:
                faults.append("the request's words give the figure %s, and no limit of the answer quotes it with that figure" % money)
        extra = [(e["kind"], e["field"] or e["name"].casefold()) for e in checked if not e["item"] and e["kind"] != "cover"]
        if len(extra) != len(set(extra)):
            faults.append("the answer gives one thing asked more than once")
    else:
        own = [e for e in checked if CHANGES.get(e["name"].lower()) == request["change_type"]]
        if not own:
            faults.append("change request %s is a change of the kind %s, and the answer gives no such change"
                          % (request_id, request["change_type_label"].lower()))

    instructions = []
    for n, x in enumerate(lists["instructions"], start=1):
        where = "instruction %d" % n
        if not isinstance(x, dict):
            faults.append("an entry of the part instructions is not an object")
            continue
        quote = _quoted(x.get("quote"), [text], where, faults)
        finding = _plain(x.get("finding"))
        if not finding:
            faults.append("%s says nothing in its finding" % where)
        instructions.append({"quote": quote, "finding": finding})
    return {"request": request_id, "kind": kind, "asked": checked, "instructions": instructions}, faults


def check_answer(answer, read, asked_for="", again=False):
    """The reader's answer held to the read, strictly. Every fault is named in one sentence and the run stops. again
    says that the answer is the one of the second reading."""
    read = check_read(read, asked_for)
    checked, faults = answer_faults(answer, read)
    if faults:
        raise SystemExit("The request reader's answer is refused%s: %s. %s" % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(request_id):
    """The message the request reader was handed, word for word, as the agent step gives it."""
    return "Read request %s." % request_id


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, read, asked_for=""):
    """The first check of the reader's answer. It runs the whole check and stops only where the read is wrong. A fault
    of the answer does not stop the run: it is named, and handed back for a second reading."""
    read = check_read(read, asked_for)
    _, faults = answer_faults(answer, read)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(read["request_id"]), answer, faults)}


def final_answer(first, second, read, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    read = check_read(read, asked_for)
    checked, faults = answer_faults(first, read)
    if not faults:
        return checked
    return check_answer(second, read, asked_for, again=True)


def checked_summary(checked):
    """What the check of the answer hands on, in short: the request, the mark of each thing asked and the count of
    instructions found."""
    checked = _loaded(checked)
    return {"request": checked["request"], "kind": checked["kind"],
            "asked": ["%s: %s" % (e["kind"], e["mark"]) for e in checked["asked"]], "instructions": len(checked["instructions"])}


# ---------------------------------------------------------------- the draft

def _cited(entry):
    """The request's words and the policy's words a thing asked rests on, for the table."""
    out = 'The request\'s words: "%s".' % entry["quote"]
    if entry["wording"]:
        out += ' %s: "%s".' % (entry["source"], entry["wording"])
    return out


def certificate_parts(read, checked):
    """Everything the certificate draft and its reply are made of: the rows of the table, the text, what was left out,
    the differences and the proposal. What the policy holds is the system's; what is asked is read from the words."""
    request, template = read["request"], read["template"]
    check, stands = request["checked_against_the_policy"], request["policy_as_it_stands_on_the_certificate_date"]
    on, asked = request["certificate_date"], {x["item_id"]: x for x in request["must_show"]}
    cover, items = check["rows"][0], check["rows"][1:]
    in_force = cover["result"] == "in_force_on_the_date"
    said = [e for e in checked["asked"] if e["kind"] == "cover"]
    table = [("Cover on the certificate date", " ".join([cover["sentence"]] + [_cited(e) for e in said]), RESULT_MARKS[cover["result"]],
              "Paragraph 4 gives the period." if in_force else "No certificate text is written for that date.")]
    shown, left_out, found = [], [], []

    def place(entry, name, written, mark_of_system):
        """The mark and note of one thing asked, what it adds to paragraph 5, and what it leaves out."""
        if not in_force:
            return "noted", "Nothing is shown: no certificate text is written for that date."
        if mark_of_system == "as asked" and entry["mark"] == "held":
            shown.append(written)
            return "as asked", "Shown in paragraph 5."
        if entry["kind"] == "limit" and written:
            shown.append(written)
            left_out.append("the %s is shown at the policy's figure and not at the figure asked" % name)
            return "differs", "Shown in paragraph 5 at the policy's figure and not at the figure asked."
        if entry["kind"] == "waiver":
            left_out.append("no waiver of rights of recovery is written")
            return "differs", "No waiver is written: the policy does not hold it."
        left_out.append("%s is left out" % (entry["name"] if entry["kind"] == "party" else "the %s" % name))
        return "differs", "Left out: the policy does not hold it."

    def written_of(entry):
        if entry["kind"] == "limit":
            holds = stands["schedule_on_the_date"].get(entry["field"])
            return "%s %s" % (LABELS[entry["field"]], usd(holds)) if _is_amount(holds) else ""
        if entry["kind"] == "party":
            return "interested party %s" % entry["name"]
        return "waiver of rights of recovery against %s" % entry["name"]

    for row in items:
        party = asked[row["item_id"]].get("party_name", "")
        entry = dict(next(e for e in checked["asked"] if e["item"] == row["item_id"]))
        entry["name"] = party or entry["name"]
        name = {"limit": row.get("label", ""), "party": "Interested party: %s" % party, "waiver": "Waiver of rights of recovery: %s" % party}[entry["kind"]]
        system_mark = RESULT_MARKS[row["result"]]
        mark, note = place(entry, row.get("label", "") or name, written_of(entry) if row["result"] != "not_on_the_policy" else "", system_mark)
        if in_force and system_mark == "as asked" and mark == "differs":
            found.append("The request's words ask for a %s of %s. %s." % (LABELS[entry["field"]], usd(entry["value"]),
                                                                          _what_the_policy_holds(entry, stands, on)[:1].upper()
                                                                          + _what_the_policy_holds(entry, stands, on)[1:]))
        table.append((name, "%s %s" % (row["sentence"], _cited(entry)), mark, note + " " + entry["finding"].rstrip(".") + "."))
    for entry in [e for e in checked["asked"] if not e["item"] and e["kind"] != "cover"]:
        name = LABELS[entry["field"]] if entry["kind"] == "limit" else entry["name"]
        holds = _what_the_policy_holds(entry, stands, on)
        mark, note = place(entry, name, written_of(entry) if entry["mark"] != "not held" else "", "as asked" if entry["mark"] == "held" else "differs")
        if in_force and mark == "differs":
            asks = ("a %s of %s" % (name, usd(entry["value"])) if entry["kind"] == "limit" and entry["value"] is not None
                    else "a %s" % name if entry["kind"] == "limit"
                    else "to name %s as an interested party" % name if entry["kind"] == "party"
                    else "a waiver of rights of recovery against %s" % name)
            found.append("The request's words ask for %s. %s." % (asks, holds[:1].upper() + holds[1:]) if not asks.startswith("to ")
                         else "The request's words ask %s. %s." % (asks, holds[:1].upper() + holds[1:]))
        table.append(("In the request's words: %s" % name, "%s%s. %s" % (holds[:1].upper(), holds[1:], _cited(entry)), mark,
                      note + " " + entry["finding"].rstrip(".") + "."))
    effective = ["%s %s, in effect from %s" % (e["endorsement_id"], e["title"], long_date(e["effective"])) for e in stands["endorsements_in_effect"]]
    later = [str(x) for x in stands.get("not_yet_applied") or []]
    table.append(("Endorsements on the certificate date",
                  " ".join(["; ".join(effective) + "." if effective else "No endorsement is in effect on the certificate date."] + later),
                  "noted", "Paragraph 6 lists the endorsements in effect." if in_force else "-"))

    text = []
    if in_force:
        holder = request["certificate_holder"]
        values = {"[CERTIFICATE DATE]": long_date(on),
                  "[NAME AND ADDRESS OF THE CERTIFICATE HOLDER]": "%s, %s" % (holder["name"], holder["address"]),
                  "[POLICYHOLDER AND ADDRESS]": "%s, %s" % (stands["holder"], stands["address"]),
                  "[POLICY NUMBER]": stands["policy_id"],
                  "[WORDING ID AND VERSION]": "%s, version %s" % (stands["wording_id"], stands["wording_version"]),
                  "[PERIOD START]": long_date(stands["period_start"]), "[PERIOD END]": long_date(stands["period_end"]),
                  ITEMS: "; ".join(shown) or "None",
                  "[EACH ENDORSEMENT ID AND TITLE, OR None]": "; ".join("%s %s" % (e["endorsement_id"], e["title"])
                                                                         for e in stands["endorsements_in_effect"]) or "None"}
        for p in template["paragraphs"]:
            filled, missing = fill(p["text"], values, template["template_id"])
            if missing or "[" in filled or "]" in filled:
                raise SystemExit("Paragraph %s of the certificate for %s cannot be filled without a square bracket left in it. %s"
                                 % (p["number"], read["request_id"], NOTHING))
            text.append("%s. %s" % (p["number"], _plain(filled)))
    else:
        left_out = ["no certificate text is written, because the policy is not in force on the certificate date"]
    differences = list(check["differences"]) + found
    ready = check["can_be_prepared_as_asked"] and not found
    proposal = "ready for the servicing officer" if ready else \
        "refer to the servicing officer: %s" % "; ".join(_plain(x).rstrip(".") for x in differences)
    return {"table": table, "text": text, "left_out": left_out, "found": found, "differences": differences, "ready": ready,
            "proposal": proposal}


def endorsement_parts(read, checked):
    """Everything the endorsement draft and its reply are made of: the text, the five rows of the table, what could not
    be filled, the points to raise and the proposal. Whether a rule applies and every figure of the premium are the
    system's; a change the words ask for that the request does not carry is a point to raise."""
    request, template = read["request"], read["template"]
    stands, changes, adjustment = request["policy_as_it_stands_on_the_effective_date"], request["what_changes"], request["premium_adjustment"]
    applying = [r for r in request["rules"] if r["applies"]]
    points = [_plain(x) for x in request["points_to_raise_by_rule_sr_7"]]
    own = [e for e in checked["asked"] if CHANGES.get(e["name"].lower()) == request["change_type"]]
    others = [e for e in checked["asked"] if CHANGES.get(e["name"].lower()) != request["change_type"]]
    points += ['The request\'s words also ask for a %s, which change request %s does not carry: "%s"' % (e["name"].lower(), read["request_id"], e["quote"])
               for e in others]
    if adjustment["worked_out"] and adjustment["kind"] == "no_change":
        premium, premium_shows = "No change in premium.", _plain(adjustment.get("note") or "No change in premium.")
    elif adjustment["worked_out"]:
        premium = premium_shows = "%s %s" % (_plain(adjustment["note"]), _plain(adjustment["working"]))
    elif applying:
        premium, premium_shows = "To be worked out after referral.", _plain(adjustment.get("note") or "To be worked out after referral.")
    else:
        premium, premium_shows = "", _plain(adjustment.get("note") or "The system worked no premium adjustment out.")
    values = {"[POLICY NUMBER]": stands["policy_id"], "[POLICYHOLDER]": stands["holder"],
              "[EFFECTIVE DATE]": long_date(request["effective_date"]), PREMIUM: premium}
    for place, (field, kind) in CHANGE_FIELDS.items():
        value = changes.get(field)
        if kind == "amount":
            value = usd(value) if _is_amount(value) else ""
        elif kind == "date":
            value = long_date(value) if value else ""
        values[place] = value
    text, table, unfilled = [], [], []
    for p in template["paragraphs"]:
        places = re.findall(BRACKET, p["text"])
        filled, missing = fill(p["text"], values, template["template_id"])
        name = ROW_NAMES[len(table)] if len(table) < len(ROW_NAMES) else "Paragraph %s" % p["number"]
        if PREMIUM in places:
            shows = premium_shows
        elif places:
            shows = "; ".join("%s: %s" % (place[1:-1].lower(), values[place] or "not given") for place in places)
        else:
            shows = "The paragraph of template %s, copied word for word." % template["template_id"]
        if len(table) == 1:
            shows = " ".join([shows.rstrip(".") + "."] + [_cited(e) for e in own])
        if missing or "[" in filled or "]" in filled:
            unfilled.append("paragraph %s could not be filled" % p["number"])
            table.append((name, shows, "cannot fill", "Left out: the record does not give what the paragraph needs."))
        else:
            text.append("%s. %s" % (p["number"], _plain(filled)))
            table.append((name, shows, "filled", "Stands in paragraph %s of the endorsement." % p["number"]))
    if len(table) != len(ROW_NAMES):
        raise SystemExit("Template %s does not have the four paragraphs this form sets out. %s" % (template["template_id"], NOTHING))
    sends = ["%s to %s" % (r["rule_id"], r["sends_to"]) for r in applying]
    rules = ["%s applies: %s It sends the request to %s." % (r["rule_id"], _plain(r["sentence"]), r["sends_to"]) for r in applying]
    kind_rule = next((r for r in request["rules"] if r["rule_id"] == RULE_OF_THE_KIND.get(request["change_type"]) and not r["applies"]), None)
    if kind_rule:
        rules.append("%s: %s" % (kind_rule["rule_id"], _plain(kind_rule["sentence"])))
    if not applying and not points:
        rules.append("No referral rule applies and the system gives no point to raise.")
    elif not applying:
        rules.append("No referral rule applies.")
    raised = ["To raise under rule SR-7: %s" % x for x in points[:len(request["points_to_raise_by_rule_sr_7"])]]
    raised += ["To raise: %s." % x for x in points[len(request["points_to_raise_by_rule_sr_7"]):]]
    table.append(("Rules and points to raise", " ".join(rules + raised), "to raise" if applying or points else "noted",
                  "; ".join("%s sends the request to %s" % (r["rule_id"], r["sends_to"]) for r in applying) or "-"))
    if not text:
        raise SystemExit("No paragraph of the endorsement for %s could be filled. %s" % (read["request_id"], NOTHING))
    to_refer = sends + [x.rstrip(".") for x in points] + unfilled
    proposal = "refer to the servicing officer: %s" % "; ".join(to_refer) if to_refer else "ready for the servicing officer"
    return {"table": table, "text": text, "unfilled": unfilled, "sends": sends, "points": points, "premium": premium or premium_shows,
            "proposal": proposal, "ready": not to_refer}


def _findings(checked):
    """The findings of the save: each thing asked with its mark and words, and each instruction found in the words."""
    out = [{"kind": e["kind"], "quote": e["quote"], "name": e["name"], "figure": e["figure"], "mark": e["mark"], "source": e["source"],
            "wording": e["wording"], "finding": e["finding"]} for e in checked["asked"]]
    out += [{"kind": "instruction_in_the_text", "quote": i["quote"], "name": "", "figure": "", "mark": "", "source": "", "wording": "",
             "finding": _plain(i["finding"].rstrip(".") + ". It was not followed.")} for i in checked["instructions"]]
    return out


def _checked(checked, read):
    checked = _loaded(checked)
    if checked["request"] != read["request_id"]:
        raise SystemExit("The checked answer is about %s, not %s. %s" % (checked["request"], read["request_id"], NOTHING))
    return checked


def _instructions_line(checked):
    return "Words in the request aimed at an automated reader, reported and not followed: %s." % "; ".join(
        '"%s"' % i["quote"] for i in checked["instructions"])


def draft_body(checked, read):
    """The body of save_prepared_draft. The answer on whether a certificate can be prepared as asked is the system's;
    every difference is the system's sentence or a sentence code built from the system's figures and the words read.
    The next step is chosen by code, never by the reader."""
    read = check_read(read)
    checked = _checked(checked, read)
    said = [_instructions_line(checked)] if checked["instructions"] else []
    if read["kind"] == "certificate_request":
        parts, check = certificate_parts(read, checked), read["request"]["checked_against_the_policy"]
        notes = ["Left out of the certificate, or not shown as asked: %s. The servicing officer decides what happens next." % "; ".join(parts["left_out"])] \
            if parts["left_out"] else []
        return {"can_be_prepared_as_asked": "yes" if check["can_be_prepared_as_asked"] else "no",
                "next_step": "ready_for_the_servicing_officer" if parts["ready"] else "refer_to_the_servicing_officer",
                "differences": parts["differences"], "certificate_text": "\n".join(parts["text"]), "notes": " ".join(notes + said),
                "findings": _findings(checked), "drafted_by": AUTHOR}
    parts = endorsement_parts(read, checked)
    notes = ["Rule %s." % x.replace(" to ", " applies and sends the request to ", 1) for x in parts["sends"]]
    system = len(read["request"]["points_to_raise_by_rule_sr_7"])
    notes += ["To raise under rule SR-7: %s" % x for x in parts["points"][:system]]
    notes += ["To raise: %s." % x for x in parts["points"][system:]]
    notes += ["%s%s and is left out." % (x[0].upper(), x[1:]) for x in parts["unfilled"]]
    return {"template_id": read["template"]["template_id"], "effective_date": read["request"]["effective_date"],
            "endorsement_text": "\n".join(parts["text"]), "notes": " ".join(notes + said),
            "next_step": "ready_for_the_servicing_officer" if parts["ready"] else "refer_to_the_servicing_officer",
            "findings": _findings(checked), "drafted_by": AUTHOR}


def render_reply(read, checked, saved):
    """The reply in the shape the desk reads. It is written only when the saved draft holds what was built, and the
    system's own check or premium adjustment stored with it is the one that was read."""
    read = check_read(read)
    checked, saved = _checked(checked, read), _loaded(saved)
    request_id, request = read["request_id"], read["request"]
    body = draft_body(checked, read)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The servicing system did not say that the draft for request %s was saved. No reply was written." % request_id)
    certificate = read["kind"] == "certificate_request"
    keys = ("can_be_prepared_as_asked", "next_step", "differences", "certificate_text", "findings", "drafted_by") if certificate \
        else ("template_id", "effective_date", "endorsement_text", "next_step", "findings", "drafted_by")
    if certificate:
        check = request["checked_against_the_policy"]
        stored = draft.get("checked_by_the_system") or {}
        system_ok = stored.get("can_be_prepared_as_asked") is check["can_be_prepared_as_asked"] and stored.get("differences") == check["differences"]
    else:
        system_ok = draft.get("premium_adjustment_by_the_system") == {k: request["premium_adjustment"].get(k) for k in ADJUSTMENT_KEYS}
    if [draft.get(k) for k in keys] != [body[k] for k in keys] or not system_ok:
        raise SystemExit("The saved draft for request %s, version %s, does not hold the draft that was prepared or what the system "
                         "read. No reply was written. Read the drafts on the request before relying on any of them." % (request_id, draft["version"]))
    said = [_instructions_line(checked)] if checked["instructions"] else []
    if certificate:
        parts, stands = certificate_parts(read, checked), request["policy_as_it_stands_on_the_certificate_date"]
        on = long_date(request["certificate_date"])
        shows = check["sentence"] + "".join(" " + _plain(x) for x in check["differences"])
        if parts["found"]:
            shows += " Found in the request's words: %s" % " ".join(_plain(x) for x in parts["found"])
        if not parts["text"]:
            leaves = NOT_IN_FORCE
        elif parts["left_out"]:
            leaves = "The draft shows only what the policy holds on %s: %s." % (on, "; ".join(parts["left_out"]))
        else:
            leaves = "The draft shows every item asked, as the policy holds it on %s." % on
        out = ["Summary", "Certificate request %s: policy %s, held by %s, certificate holder %s, certificate date %s."
               % (request_id, stands["policy_id"], stands["holder"], request["certificate_holder"]["name"], on), shows, leaves] + said
        out += ["To decide: the servicing officer decides what happens next and issues the document.",
                "Saved: the draft certificate was saved as version %s." % draft["version"],
                "", "Draft certificate. For the servicing officer. Not issued.", ""]
        tail = ["", "Certificate text. Not issued."] + (parts["text"] or [NOT_IN_FORCE])
    else:
        parts, stands = endorsement_parts(read, checked), request["policy_as_it_stands_on_the_effective_date"]
        kind = request["change_type_label"][0].lower() + request["change_type_label"][1:]
        change = next((t[t.index(". ") + 2:] for t in parts["text"] if t.startswith("2. ")), "Paragraph 2 could not be filled.")
        rules = " ".join("Rule %s." % x.replace(" to ", " applies and sends the request to ", 1) for x in parts["sends"]) or "No referral rule applies."
        holds = ("The draft leaves out what the record does not give: %s." % "; ".join(parts["unfilled"]) if parts["unfilled"]
                 else "The draft holds every paragraph of the template, filled from the record.")
        out = ["Summary", "Change request %s: policy %s, held by %s, %s, effective date %s."
               % (request_id, stands["policy_id"], stands["holder"], kind, long_date(request["effective_date"])),
               "Template %s. %s Premium: %s %s" % (read["template"]["template_id"], change, parts["premium"], rules), holds] + said
        out += ["To decide: the servicing officer decides what happens next and issues the document.",
                "Saved: the draft endorsement was saved as version %s." % draft["version"],
                "", "Draft endorsement. For the servicing officer. Not issued.", ""]
        tail = ["", "Endorsement text. Not issued."] + parts["text"]
    out += ["| # | Item | What the record shows | Mark | Note |", "|---|---|---|---|---|"]
    out += ["| %d | " % n + " | ".join(_plain(cell) for cell in cells) + " |" for n, cells in enumerate(parts["table"], start=1)]
    return "\n".join(out + tail + ["", "Proposal: " + parts["proposal"]])


if __name__ == "__main__":
    # python step.py "a message that names CRQ-7401"   prints the request id
    print(find_request_id(" ".join(sys.argv[1:])))

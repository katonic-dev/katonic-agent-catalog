"""Certificate and Endorsement Preparation, the code steps of the two workflows of the workflow form. Plain Python,
standard library only.

No model takes part. The servicing system checks every item a certificate request asks for against the policy as it
stands on the certificate date, says for a change request which rules apply, and works out the premium adjustment.
The templates say what goes where. The code here fills them by a fixed table and does the rest.

The certificate workflow, from a certificate request:
find_certificate_request_id(message)             the one certificate request id in the message
certificate_body(read, template, asked_for)      checks the reads, fills the template, gives the body of save_certificate_draft
render_certificate_reply(read, template, saved)  the reply, in the shape the chat form's instructions set

The endorsement workflow, from a change request:
find_change_request_id(message)                  the one change request id in the message
endorsement_body(read, templates, asked_for)     checks the reads, fills the template, gives the body of save_endorsement_draft
render_endorsement_reply(read, templates, saved) the reply, in the shape the chat form's instructions set

read is what get_certificate_request or get_change_request returns, template what get_certificate_template returns,
templates what get_endorsement_templates returns, and saved what the save returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date

CERTIFICATE_REQUEST_ID = r"\bCRQ-\d{4}\b"
CHANGE_REQUEST_ID = r"\bCHG-\d{4}\b"
BRACKET = r"\[[^\]]*\]"                          # words in square brackets: a place the template leaves to be filled
ITEMS = "[EACH ITEM THE REQUEST ASKS TO BE SHOWN, WITH THE FIGURE FROM THE SCHEDULE AS IT STANDS ON THE CERTIFICATE DATE]"
PREMIUM = "[THE ADDITIONAL PREMIUM OR RETURN PREMIUM AS THE SYSTEM WORKS IT OUT, WITH ITS WORKING, OR No change in premium, OR To be worked out after referral]"
# the mark of a row of the certificate table, for each result the system's check gives
RESULT_MARKS = {"in_force_on_the_date": "as asked", "matches_the_policy": "as asked", "shown_from_the_policy": "as asked",
                "not_in_force_on_the_date": "differs", "higher_than_the_policy": "differs", "lower_than_the_policy": "differs",
                "not_on_the_policy": "differs"}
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
NOT_IN_FORCE = "No certificate text is written: the policy is not in force on the certificate date."
AUTHOR = "Certificate and Endorsement Preparation (workflow form)"
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def usd(amount):
    return "USD {:,.2f}".format(amount)


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def _is_amount(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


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


# ---------------------------------------------------------------- the certificate workflow

def find_certificate_request_id(message):
    """The one certificate request id the message names. No id, or two different ids, stops the run. So does a message
    that names a change request: that is the other workflow's work."""
    found = sorted(set(re.findall(CERTIFICATE_REQUEST_ID, message or "")))
    other = sorted(set(re.findall(CHANGE_REQUEST_ID, message or "")))
    if other and not found:
        raise SystemExit("This workflow prepares a certificate from a certificate request. The message names the change request %s: "
                         "the endorsement workflow takes it. Nothing was prepared or saved." % ", ".join(other))
    if len(found) != 1 or other:
        raise SystemExit("The message must name one certificate request by its id, for example CRQ-7401, and nothing else to prepare. "
                         "It names %s. Nothing was prepared or saved." % (", ".join(found + other) or "none"))
    return found[0]


def checked_certificate_read(read, template, asked_for=""):
    """Stop unless the read is the certificate request asked for, is still to be prepared, and holds the system's check,
    the policy as it stands and a template."""
    read, template = _loaded(read), _loaded(template)
    if not isinstance(read, dict) or not read.get("certificate_request_id"):
        raise SystemExit("The certificate request was not read. %s" % NOTHING)
    request_id = read["certificate_request_id"]
    if asked_for and request_id != asked_for:
        raise SystemExit("The message names %s and the certificate request that was read is %s. %s" % (asked_for, request_id, NOTHING))
    if read.get("status") != "received":
        raise SystemExit("Certificate request %s has the status %s and not received. No certificate was prepared and nothing was saved."
                         % (request_id, read.get("status")))
    holder = read.get("certificate_holder")
    if not isinstance(holder, dict) or not holder.get("name") or not holder.get("address") or not read.get("certificate_date"):
        raise SystemExit("Certificate request %s does not give the certificate holder with name and address and the certificate date. "
                         "No certificate can be written without them: a person asks the requester. %s" % (request_id, NOTHING))
    check, stands, asked = read.get("checked_against_the_policy"), read.get("policy_as_it_stands_on_the_certificate_date"), read.get("must_show")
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
            and stands["policy_id"] == read.get("policy_id") \
            and isinstance(stands.get("cover_on_the_date"), dict) \
            and stands["cover_on_the_date"].get("in_force") is (rows[0]["result"] == "in_force_on_the_date") \
            and isinstance(stands.get("endorsements_in_effect"), list) \
            and all(isinstance(e, dict) and e.get("endorsement_id") and e.get("title") and e.get("effective") for e in stands["endorsements_in_effect"])
    if not whole:
        raise SystemExit("Certificate request %s cannot be read whole: the system's check, the items asked or the policy as it stands "
                         "is missing or does not hold together. %s" % (request_id, NOTHING))
    if not _paragraphs(template):
        raise SystemExit("The certificate template was not read. %s" % NOTHING)
    return read, template


def certificate_parts(read, template):
    """Everything the draft and the reply are made of, from the system's check alone: the rows of the table, the text of
    the certificate, what was left out and the proposal. The certificate shows only what the check says the policy holds."""
    check, stands = read["checked_against_the_policy"], read["policy_as_it_stands_on_the_certificate_date"]
    asked = {x["item_id"]: x for x in read["must_show"]}
    cover, items = check["rows"][0], check["rows"][1:]
    in_force = cover["result"] == "in_force_on_the_date"
    table = [("Cover on the certificate date", cover["sentence"], RESULT_MARKS[cover["result"]],
              "Paragraph 4 gives the period." if in_force else "No certificate text is written for that date.")]
    shown, left_out = [], []
    for row in items:
        kind, result, party = row.get("kind"), row["result"], asked[row["item_id"]].get("party_name", "")
        if kind == "limit":
            name, written = row.get("label", ""), "%s %s" % (row.get("label", ""), usd(row["the_policy_holds"])) if _is_amount(row.get("the_policy_holds")) else ""
        elif kind == "interested_party":
            name, written = "Interested party: %s" % party, "interested party %s" % party
        elif kind == "waiver_of_recovery":
            name, written = "Waiver of rights of recovery: %s" % party, "waiver of rights of recovery against %s" % party
        else:
            raise SystemExit("Certificate request %s asks for an item of a kind this form does not know: %s. %s"
                             % (read["certificate_request_id"], kind, NOTHING))
        if not name or (kind != "limit" and not party):
            raise SystemExit("Certificate request %s holds an item with no name. %s" % (read["certificate_request_id"], NOTHING))
        if not in_force:
            mark, note = "noted", "Nothing is shown: no certificate text is written for that date."
        elif result in ("matches_the_policy", "shown_from_the_policy") and written:
            mark, note = "as asked", "Shown in paragraph 5."
            shown.append(written)
        elif result in ("higher_than_the_policy", "lower_than_the_policy") and written:
            mark, note = "differs", "Shown in paragraph 5 at the policy's figure and not at the figure asked."
            shown.append(written)
            left_out.append("the %s is shown at the policy's figure and not at the figure asked" % name)
        elif result == "not_on_the_policy":
            mark = "differs"
            note = "No waiver is written: the policy does not hold it." if kind == "waiver_of_recovery" else "Left out: the policy does not hold it."
            left_out.append("no waiver of rights of recovery is written" if kind == "waiver_of_recovery"
                            else "%s is left out" % (party if kind == "interested_party" else "the %s" % name))
        else:
            raise SystemExit("The system's check of certificate request %s gives the result %s for %s, and the record does not give "
                             "what that result needs. %s" % (read["certificate_request_id"], result, name, NOTHING))
        table.append((name, row["sentence"], mark, note))
    effective = ["%s %s, in effect from %s" % (e["endorsement_id"], e["title"], long_date(e["effective"])) for e in stands["endorsements_in_effect"]]
    later = [str(x) for x in stands.get("not_yet_applied") or []]
    table.append(("Endorsements on the certificate date",
                  " ".join(["; ".join(effective) + "." if effective else "No endorsement is in effect on the certificate date."] + later),
                  "noted", "Paragraph 6 lists the endorsements in effect." if in_force else "-"))

    text = []
    if in_force:
        holder = read["certificate_holder"]
        values = {"[CERTIFICATE DATE]": long_date(read["certificate_date"]),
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
                                 % (p["number"], read["certificate_request_id"], NOTHING))
            text.append("%s. %s" % (p["number"], _plain(filled)))
    else:
        left_out = ["no certificate text is written, because the policy is not in force on the certificate date"]
    ready = check["can_be_prepared_as_asked"]
    proposal = "ready for the servicing officer" if ready else \
        "refer to the servicing officer: %s" % "; ".join(_plain(x).rstrip(".") for x in check["differences"])
    return {"table": table, "text": text, "left_out": left_out, "ready": ready, "proposal": proposal}


def certificate_body(read, template, asked_for=""):
    """The body of save_certificate_draft. The answer on whether it can be prepared as asked and each difference are the
    system's own. The system checks both again when it saves."""
    read, template = checked_certificate_read(read, template, asked_for)
    parts, check = certificate_parts(read, template), read["checked_against_the_policy"]
    notes = "Left out of the certificate, or not shown as asked: %s. The servicing officer decides what happens next." % "; ".join(parts["left_out"]) \
        if parts["left_out"] else ""
    return {"can_be_prepared_as_asked": "yes" if parts["ready"] else "no",
            "next_step": "ready_for_the_servicing_officer" if parts["ready"] else "refer_to_the_servicing_officer",
            "differences": list(check["differences"]), "certificate_text": "\n".join(parts["text"]), "notes": notes, "drafted_by": AUTHOR}


def render_certificate_reply(read, template, saved):
    """The reply in the chat form's shape. Every row of the table is the system's sentence, word for word."""
    read, template = checked_certificate_read(read, template)
    saved = _loaded(saved)
    request_id, check, stands = read["certificate_request_id"], read["checked_against_the_policy"], read["policy_as_it_stands_on_the_certificate_date"]
    parts, body = certificate_parts(read, template), certificate_body(read, template)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The servicing system did not say that the draft for certificate request %s was saved. No reply was written." % request_id)
    stored = draft.get("checked_by_the_system") or {}
    if [draft.get(k) for k in ("can_be_prepared_as_asked", "next_step", "differences", "certificate_text")] != \
            [body[k] for k in ("can_be_prepared_as_asked", "next_step", "differences", "certificate_text")] \
            or stored.get("can_be_prepared_as_asked") is not check["can_be_prepared_as_asked"] or stored.get("differences") != check["differences"]:
        raise SystemExit("The saved draft for certificate request %s, version %s, does not hold the certificate that was prepared or the "
                         "check that was read. No reply was written. Read the drafts on the request before relying on any of them."
                         % (request_id, draft["version"]))
    shows = check["sentence"] + "".join(" " + _plain(x) for x in check["differences"])
    if not parts["text"]:
        leaves = NOT_IN_FORCE
    elif parts["left_out"]:
        leaves = "The draft shows only what the policy holds on %s: %s." % (long_date(read["certificate_date"]), "; ".join(parts["left_out"]))
    else:
        leaves = "The draft shows every item asked, as the policy holds it on %s." % long_date(read["certificate_date"])
    out = ["Summary",
           "Certificate request %s: policy %s, held by %s, certificate holder %s, certificate date %s."
           % (request_id, stands["policy_id"], stands["holder"], read["certificate_holder"]["name"], long_date(read["certificate_date"])),
           shows, leaves, "To decide: the servicing officer decides what happens next and issues the document.",
           "Saved: the draft certificate was saved as version %s." % draft["version"],
           "", "Draft certificate. For the servicing officer. Not issued.", "",
           "| # | Item | What the record shows | Mark | Note |", "|---|---|---|---|---|"]
    out += ["| %d | " % n + " | ".join(_plain(cell) for cell in cells) + " |" for n, cells in enumerate(parts["table"], start=1)]
    out += ["", "Certificate text. Not issued."] + (parts["text"] or [NOT_IN_FORCE]) + ["", "Proposal: " + parts["proposal"]]
    return "\n".join(out)


# ---------------------------------------------------------------- the endorsement workflow

def find_change_request_id(message):
    """The one change request id the message names. No id, or two different ids, stops the run. So does a message that
    names a certificate request: that is the other workflow's work."""
    found = sorted(set(re.findall(CHANGE_REQUEST_ID, message or "")))
    other = sorted(set(re.findall(CERTIFICATE_REQUEST_ID, message or "")))
    if other and not found:
        raise SystemExit("This workflow prepares an endorsement from a change request. The message names the certificate request %s: "
                         "the certificate workflow takes it. Nothing was prepared or saved." % ", ".join(other))
    if len(found) != 1 or other:
        raise SystemExit("The message must name one change request by its id, for example CHG-7308, and nothing else to prepare. "
                         "It names %s. Nothing was prepared or saved." % (", ".join(found + other) or "none"))
    return found[0]


def checked_change_read(read, templates, asked_for=""):
    """Stop unless the read is the change request asked for, is still to be prepared, and holds what changes, the rules
    and the premium adjustment. Returns the read and the one template that is for its kind of change."""
    read, templates = _loaded(read), _loaded(templates)
    if not isinstance(read, dict) or not read.get("change_request_id"):
        raise SystemExit("The change request was not read. %s" % NOTHING)
    request_id = read["change_request_id"]
    if asked_for and request_id != asked_for:
        raise SystemExit("The message names %s and the change request that was read is %s. %s" % (asked_for, request_id, NOTHING))
    if read.get("status") != "received":
        raise SystemExit("Change request %s has the status %s and not received. No endorsement was prepared and nothing was saved."
                         % (request_id, read.get("status")))
    stands, changes, rules = read.get("policy_as_it_stands_on_the_effective_date"), read.get("what_changes"), read.get("rules")
    adjustment, applying, points = read.get("premium_adjustment"), read.get("rules_that_apply"), read.get("points_to_raise_by_rule_sr_7")
    whole = isinstance(stands, dict) and bool(stands.get("policy_id")) and bool(stands.get("holder")) and stands.get("policy_id") == read.get("policy_id") \
        and bool(read.get("effective_date")) and bool(read.get("change_type")) and bool(read.get("change_type_label")) \
        and isinstance(changes, dict) and changes.get("change_type") == read["change_type"] \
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
    listed = templates.get("items") if isinstance(templates, dict) else templates
    mine = [t for t in listed if isinstance(t, dict) and t.get("for_change_type") == read["change_type"] and _paragraphs(t)] \
        if isinstance(listed, list) else []
    if len(mine) != 1:
        raise SystemExit("The endorsement templates do not hold one template for the kind of change of %s (%s). %s"
                         % (request_id, read["change_type_label"], NOTHING))
    return read, mine[0]


def endorsement_parts(read, template):
    """Everything the draft and the reply are made of: the text of the endorsement, the five rows of the table, what
    could not be filled and the proposal. Whether a rule applies and every figure of the premium are the system's."""
    stands, changes, adjustment = read["policy_as_it_stands_on_the_effective_date"], read["what_changes"], read["premium_adjustment"]
    applying = [r for r in read["rules"] if r["applies"]]
    points = [_plain(x) for x in read["points_to_raise_by_rule_sr_7"]]
    if adjustment["worked_out"] and adjustment["kind"] == "no_change":
        premium, premium_shows = "No change in premium.", _plain(adjustment.get("note") or "No change in premium.")
    elif adjustment["worked_out"]:
        premium = premium_shows = "%s %s" % (_plain(adjustment["note"]), _plain(adjustment["working"]))
    elif applying:
        premium, premium_shows = "To be worked out after referral.", _plain(adjustment.get("note") or "To be worked out after referral.")
    else:
        premium, premium_shows = "", _plain(adjustment.get("note") or "The system worked no premium adjustment out.")
    values = {"[POLICY NUMBER]": stands["policy_id"], "[POLICYHOLDER]": stands["holder"],
              "[EFFECTIVE DATE]": long_date(read["effective_date"]), PREMIUM: premium}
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
    own = next((r for r in read["rules"] if r["rule_id"] == RULE_OF_THE_KIND.get(read["change_type"]) and not r["applies"]), None)
    if own:
        rules.append("%s: %s" % (own["rule_id"], _plain(own["sentence"])))
    if not applying and not points:
        rules.append("No referral rule applies and the system gives no point to raise.")
    elif not applying:
        rules.append("No referral rule applies.")
    table.append(("Rules and points to raise", " ".join(rules + ["To raise under rule SR-7: %s" % x for x in points]),
                  "to raise" if applying or points else "noted",
                  "; ".join("%s sends the request to %s" % (r["rule_id"], r["sends_to"]) for r in applying) or "-"))
    to_refer = sends + [x.rstrip(".") for x in points] + unfilled
    proposal = "refer to the servicing officer: %s" % "; ".join(to_refer) if to_refer else "ready for the servicing officer"
    return {"table": table, "text": text, "unfilled": unfilled, "sends": sends, "points": points, "premium": premium or premium_shows,
            "proposal": proposal}


def endorsement_body(read, templates, asked_for=""):
    """The body of save_endorsement_draft. The effective date is the request's, as the request holds it. The system stores
    its own premium adjustment beside the draft."""
    read, template = checked_change_read(read, templates, asked_for)
    parts = endorsement_parts(read, template)
    notes = ["Rule %s." % x.replace(" to ", " applies and sends the request to ", 1) for x in parts["sends"]]
    notes += ["To raise under rule SR-7: %s" % x for x in parts["points"]]
    notes += ["%s%s and is left out." % (x[0].upper(), x[1:]) for x in parts["unfilled"]]
    if not parts["text"]:
        raise SystemExit("No paragraph of the endorsement for %s could be filled. %s" % (read["change_request_id"], NOTHING))
    return {"template_id": template["template_id"], "effective_date": read["effective_date"], "endorsement_text": "\n".join(parts["text"]),
            "notes": " ".join(notes), "drafted_by": AUTHOR}


def render_endorsement_reply(read, templates, saved):
    """The reply in the chat form's shape. The premium paragraph holds the system's note and working, or a set phrase."""
    read, template = checked_change_read(read, templates)
    saved = _loaded(saved)
    request_id, stands, adjustment = read["change_request_id"], read["policy_as_it_stands_on_the_effective_date"], read["premium_adjustment"]
    parts, body = endorsement_parts(read, template), endorsement_body(read, templates)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The servicing system did not say that the draft for change request %s was saved. No reply was written." % request_id)
    if [draft.get(k) for k in ("template_id", "effective_date", "endorsement_text")] != [body[k] for k in ("template_id", "effective_date", "endorsement_text")] \
            or draft.get("premium_adjustment_by_the_system") != {k: adjustment.get(k) for k in ADJUSTMENT_KEYS}:
        raise SystemExit("The saved draft for change request %s, version %s, does not hold the endorsement that was prepared or the "
                         "premium adjustment that was read. No reply was written. Read the drafts on the request before relying on any of them."
                         % (request_id, draft["version"]))
    kind = read["change_type_label"][0].lower() + read["change_type_label"][1:]
    change = next((t[t.index(". ") + 2:] for t in parts["text"] if t.startswith("2. ")), "Paragraph 2 could not be filled.")
    rules = " ".join("Rule %s." % x.replace(" to ", " applies and sends the request to ", 1) for x in parts["sends"]) or "No referral rule applies."
    if parts["unfilled"]:
        holds = "The draft leaves out what the record does not give: %s." % "; ".join(parts["unfilled"])
    else:
        holds = "The draft holds every paragraph of the template, filled from the record."
    out = ["Summary",
           "Change request %s: policy %s, held by %s, %s, effective date %s."
           % (request_id, stands["policy_id"], stands["holder"], kind, long_date(read["effective_date"])),
           "Template %s. %s Premium: %s %s" % (template["template_id"], change, parts["premium"], rules),
           holds, "To decide: the servicing officer decides what happens next and issues the document.",
           "Saved: the draft endorsement was saved as version %s." % draft["version"],
           "", "Draft endorsement. For the servicing officer. Not issued.", "",
           "| # | Item | What the record shows | Mark | Note |", "|---|---|---|---|---|"]
    out += ["| %d | " % n + " | ".join(_plain(cell) for cell in cells) + " |" for n, cells in enumerate(parts["table"], start=1)]
    out += ["", "Endorsement text. Not issued."] + parts["text"] + ["", "Proposal: " + parts["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py request.json template.json       prints the body of the save, for a certificate or a change request
    # python step.py "a message that names CRQ-7401"  prints the certificate request id
    if len(sys.argv) == 3:
        got, form = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:3]]
        build = certificate_body if "certificate_request_id" in got else endorsement_body
        print(json.dumps(build(got, form), indent=1))
    else:
        print(find_certificate_request_id(" ".join(sys.argv[1:])))

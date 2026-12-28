"""Legal, part 3 (legal/spec/03-front-door.md): Legal Request Triage, Data Subject Request Preparation and IP Renewal
Check, registered on the legal app. Nothing here assigns a request, answers a person, withholds or erases a record, or
renews a right."""

from __future__ import annotations

from datetime import date

from fastapi import HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, reg
from ..seed_common import add_working_days
from ..seed_legal_common import add_months
from ..seed_legal_front import RENEWAL_MONTHS
from .legal_contracts import open_matters_naming
from .legal_shared import (first_up, ENTITY_NAMES, RULES_HOLD_NOTHING, ahead, ahead_words, any_word, draft_model, drafts_listing,
                           first_that_applies, join, long_date, long_time, measure, money, named, not_held, plural,
                           plus, read_answer, refused, save_draft, upper)

# ------------------------------------------------------------------ Legal Request Triage
KINDS = ["NDA", "contract review", "dispute or claim", "data protection", "intellectual property", "corporate and entity",
         "regulatory question"]
ATTACHMENT_KIND = {"NDA": "NDA", "supply agreement": "contract review", "draft agreement": "contract review"}
TRG_MARKS = ["listed", "complete", "missing", "proposed", "within target", "sooner than the target", "nothing found",
             "control point", "disagree", "rules silent"]
TRG_PROPOSALS = ["for the legal operations manager, assign as proposed", "back to the requester, information missing",
                 "for the legal operations manager, a control point first",
                 "for the legal operations manager, the records disagree",
                 "for the legal operations manager, the rules do not cover it"]
LIMIT = 250000.00


def needed(kind: str, rq: dict) -> list[tuple[str, bool]]:
    drafts = [a for a in rq.get("attachments", []) if ATTACHMENT_KIND.get(a["kind"]) == "contract review"]
    return {
        "NDA": [("the counterparty", bool(rq.get("party"))), ("the purpose", bool(rq.get("purpose")))],
        "contract review": [("the counterparty", bool(rq.get("party"))), ("the yearly value", rq.get("value") is not None),
                            ("the draft attached", bool(drafts))],
        "dispute or claim": [("the other side", bool(rq.get("party"))), ("the amount", rq.get("value") is not None),
                             ("the date of the event", bool(rq.get("event_date")))],
        "data protection": [("the data", bool(rq.get("data"))), ("whose it is", bool(rq.get("whose")))],
        "intellectual property": [("the right or mark", bool(rq.get("right")))],
        "corporate and entity": [("the entity", bool(rq.get("entity_id")))],
        "regulatory question": [("the question", bool(rq.get("question") or rq.get("description")))],
    }[kind]


def owner_of(kind: str, value) -> tuple[str, str]:
    if kind in ("NDA",):
        return "EMP-3441", "an NDA goes to commercial counsel"
    if kind == "contract review":
        if value is None:
            return "EMP-3441", "the yearly value is missing; up to USD 250,000.00 a contract review goes to commercial counsel, above it to the general counsel, so until the value is given it cannot be told which"
        if value <= LIMIT:
            edge = ", exactly the limit" if value == LIMIT else ""
            return "EMP-3441", f"a contract review of {money(value)} a year{edge}, up to and including USD 250,000.00, goes to commercial counsel"
        return "EMP-3440", f"a contract review of {money(value)} a year, above USD 250,000.00, goes to the general counsel"
    return {"dispute or claim": ("EMP-3442", "a dispute or claim goes to disputes counsel"),
            "data protection": ("EMP-3443", "data protection goes to privacy counsel"),
            "intellectual property": ("EMP-3446", "intellectual property goes to IP counsel"),
            "corporate and entity": ("EMP-3446", "corporate and entity goes to IP counsel"),
            "regulatory question": ("EMP-3440", "a regulatory question goes to the general counsel")}[kind]


def triage(d: dict, rq: dict) -> dict:
    received = rq["received_at"][:10]
    form = rq["form_kind"]
    rows = []
    if form not in KINDS:
        rows.append(measure("Kind", "TG-7", "rules silent", f"The form gives the kind \"{form}\": {rq['description']} A kind "
                            f"outside TG-1; {RULES_HOLD_NOTHING} (TG-7).", "the request form"))
        for item in ("Required information", "Owner", "Response target"):
            rows.append(measure(item, "TG-7", "rules silent", "The rules give no " + {
                "Required information": "list of information", "Owner": "owner", "Response target": "target"}[item] +
                f" for a kind outside TG-1, and the system proposes none.", "the request form"))
        ways = []
    else:
        ways = [("the form", form)]
        for a in rq.get("attachments", []):
            k = ATTACHMENT_KIND.get(a["kind"])
            if k and k != form and all(k != x for _, x in ways):
                ways.append((f"the attachment ({a['name']}, a {a['kind']})", k))
        if len(ways) > 1:
            rows.append(measure("Kind", "TG-6", "disagree", "Disagree (TG-6): " + "; ".join(
                f"by {r}, {'an' if k == 'NDA' else 'a'} {k}" for r, k in ways) + ". Neither is chosen.",
                "the form and the attachment", ways=[{"record": r, "kind": k} for r, k in ways]))
        else:
            rows.append(measure("Kind", "TG-1", "listed", f"{form[0].upper() + form[1:]}, as the form gives it.",
                                "the request form", kind=form))
        missing = []
        for _, k in ways:
            for item, ok in needed(k, rq):
                if not ok and item not in missing:
                    missing.append(item)
        if missing:
            for item in missing:
                rows.append(measure(f"Missing, {item}", "TG-2", "missing", f"The request does not give {item}.",
                                    "the request form", missing_item=item))
        else:
            rows.append(measure("Required information", "TG-2", "complete",
                                "Complete" + (" either way" if len(ways) > 1 else "") + ": " +
                                join(i for i, _ in needed(ways[0][1], rq)) + ".", "the request form"))
        owners = [(r, k, *owner_of(k, rq.get("value"))) for r, k in ways]
        if len({o[2] for o in owners}) > 1:
            rows.append(measure("Owner", "TG-3, TG-6", "disagree", "; ".join(
                f"as {'an' if k == 'NDA' else 'a'} {k}, {named(d, o)}" for _, k, o, _ in owners) + ".", "the allocation rule"))
        else:
            _, k, o, why = owners[0]
            rows.append(measure("Owner", "TG-3", "proposed", f"{named(d, o)}: {why}" +
                                (" either way" if len(owners) > 1 else "") + ".", "the allocation rule", owner_id=o))
        targets = []
        for r, k in ways:
            n = 2 if k == "NDA" else 5
            targets.append((k, n, add_working_days(received, n)))
        asked = rq.get("deadline_asked")

        def target_words(k, n, due):
            return f"{plural(n, 'working day')} after {long_date(received)}: {long_date(due)}"
        if len({t[2] for t in targets}) > 1:
            rows.append(measure("Response target", "TG-4, TG-6", "disagree", "Disagree (TG-6): " + "; ".join(
                f"as {'an' if k == 'NDA' else 'a'} {k}, {target_words(k, n, due)}" for k, n, due in targets) + ".",
                "the targets", ways=[{"kind": k, "target": due} for k, _, due in targets]))
        else:
            k, n, due = targets[0]
            if asked and asked < due:
                rows.append(measure("Response target", "TG-4", "sooner than the target",
                                    f"{target_words(k, n, due)}; the deadline asked, {long_date(asked)}, is sooner than the "
                                    "target.", "the request form", target=due, deadline_asked=asked))
            else:
                rows.append(measure("Response target", "TG-4", "within target", f"{target_words(k, n, due)}" +
                                    (f"; the deadline asked, {long_date(asked)}, is later." if asked else
                                     "; no deadline asked."), "the request form", target=due, deadline_asked=asked))
    hits = open_matters_naming(d, rq.get("party"))
    for m in hits:
        rows.append(measure("Open matters check", "TG-5", "control point",
                            f"{rq['party']} is the other side of the open matter {m['id']}, {m['title']}. The row names the "
                            "record and no motive.", m["id"], matter_id=m["id"]))
    if not hits:
        rows.append(measure("Open matters check", "TG-5", "nothing found",
                            "No open matter of the company names " + (rq.get("party") or "a party of this request") + ".",
                            "the matters register"))
    proposal = first_that_applies([r["standing"] for r in rows],
                                  [(("rules silent",), TRG_PROPOSALS[4]), (("disagree",), TRG_PROPOSALS[3]),
                                   (("control point",), TRG_PROPOSALS[2]), (("missing",), TRG_PROPOSALS[1])],
                                  TRG_PROPOSALS[0])
    return {"rows": rows, "proposal": proposal}


# ------------------------------------------------------------------ Data Subject Request Preparation
DSR_MARKS = ["listed", "verified", "not verified", "within time", "due soon", "overdue", "in scope", "possible withholding",
             "kept by retention", "nothing found", "control point", "disagree", "rules silent"]
DSR_PROPOSALS = ["for privacy counsel, ready to reply", "back to the privacy team, identity first",
                 "for privacy counsel, withholdings to decide", "for privacy counsel, a control point first",
                 "for privacy counsel, the records disagree", "for privacy counsel, the rules do not cover it"]
DUE_DAYS, SOON_DAYS = 30, 7


def dsr_check(d: dict, q: dict, today: date) -> dict:
    rows = []
    known = q["type"] in ("access", "erasure")
    if known:
        rows.append(measure("Request type", "DS-1", "listed", f"A request for {q['type']} by {named(d, q['person_id'])}.",
                            "the request"))
    else:
        rows.append(measure("Request type", "DS-9", "rules silent", f"A request for {q['type']} by "
                            f"{named(d, q['person_id'])}: a type outside DS-1; {RULES_HOLD_NOTHING} (DS-9).", "the request"))
    idn = q["identity"]
    if idn["verified"]:
        rows.append(measure("Identity", "DS-3", "verified", f"Verified on {long_date(idn['verified_on'])} by "
                            f"{named(d, idn['verified_by'])}: {idn['how']}.", "the identity check"))
    else:
        rows.append(measure("Identity", "DS-3", "not verified", "Identity is not verified; no record is gathered until it "
                            "is (DS-3).", "the identity check"))
    ways = [("the mailbox log", q["received_by_mailbox"])]
    if q["received_by_form"] != q["received_by_mailbox"]:
        ways.append(("the request form", q["received_by_form"]))
    worked = []
    for r, day in ways:
        due = plus(day, DUE_DAYS)
        n = ahead(today, due)
        st = "overdue" if n < 0 else "due soon" if n <= SOON_DAYS else "within time"
        worked.append({"record": r, "received": day, "due": due, "days_ahead": n, "standing": st})
    if not known:
        rows.append(measure("Due date", "DS-9", "rules silent", f"The rules give no due date for a request for {q['type']}; "
                            f"{RULES_HOLD_NOTHING}.", "the request"))
    elif len(worked) > 1:
        rows.append(measure("Due date", "DS-2, DS-8", "disagree", "Disagree (DS-8): " + "; ".join(
            f"by {x['record']}, received {long_date(x['received'])}, due {long_date(x['due'])}, "
            f"{ahead_words(x['days_ahead'])}, {x['standing']}" for x in worked) + ". Neither is chosen.",
            "the mailbox log and the form", ways=worked))
    else:
        x = worked[0]
        edge = ", exactly 7 days" if x["days_ahead"] == SOON_DAYS else ""
        rows.append(measure("Due date", "DS-2", x["standing"], f"Received {long_date(x['received'])}; due "
                            f"{long_date(x['due'])}, {ahead_words(x['days_ahead'])}{edge}.", "the mailbox log",
                            due=x["due"], days_ahead=x["days_ahead"]))
    by_system: dict = {}
    if not idn["verified"]:
        rows.append(measure("Records in scope", "DS-3", "nothing found", "Not gathered before identity is verified.",
                            "the personal data index"))
    else:
        for e in q["index"]:
            by_system[e["system"]] = by_system.get(e["system"], 0) + e["count"]
        total = sum(by_system.values())
        rows.append(measure("Records in scope", "DS-4", "in scope", f"{plural(total, 'record')} in "
                            f"{plural(len(by_system), 'system')}: " + "; ".join(f"{s} {n}" for s, n in by_system.items()) +
                            ".", "the personal data index", total=total, by_system=by_system))
        for e in q["index"]:
            if e["names_other_people"]:
                rows.append(measure(f"Possible withholding, {e['system']}", "DS-5", "possible withholding",
                                    f"{first_up(e['records'])} ({e['count']}) names other people; named, not decided.",
                                    "the personal data index"))
            if e["holds_legal_advice"]:
                rows.append(measure(f"Possible withholding, {e['system']}", "DS-5", "possible withholding",
                                    f"{first_up(e['records'])} ({e['count']}) holds legal advice; named, not decided.",
                                    "the personal data index"))
        if q["type"] == "erasure":
            for e in q["index"]:
                if e["retention_rule"]:
                    rows.append(measure(f"Kept by retention, {e['system']}", "DS-6", "kept by retention",
                                        f"{first_up(e['records'])} ({e['count']}): {e['retention_rule']}.",
                                        "the personal data index", count=e["count"]))
        for e in q["index"]:
            if e["legal_hold_matter_id"]:
                rows.append(measure(f"Legal hold, {e['legal_hold_matter_id']}", "DS-7", "control point",
                                    f"{first_up(e['records'])} ({e['count']}) in {e['system']} under the legal hold of "
                                    f"{e['legal_hold_matter_id']}. Privacy counsel and the matter's responsible lawyer "
                                    "decide. The row names the record and no motive.", "the personal data index"))
    proposal = first_that_applies([r["standing"] for r in rows],
                                  [(("rules silent",), DSR_PROPOSALS[5]), (("disagree",), DSR_PROPOSALS[4]),
                                   (("control point",), DSR_PROPOSALS[3]), (("not verified",), DSR_PROPOSALS[1]),
                                   (("possible withholding", "kept by retention"), DSR_PROPOSALS[2])], DSR_PROPOSALS[0])
    return {"rows": rows, "proposal": proposal, "due_dates": worked, "records_by_system": by_system}


# ------------------------------------------------------------------ IP Renewal Check
IPR_MARKS = ["renew due", "in grace", "lapsed", "nothing due", "control point", "disagree", "rules silent"]
IPR_PROPOSALS = ["for IP counsel, renewals to instruct", "for IP counsel, a renewal in its grace period",
                 "for IP counsel, a right lapsed", "for IP counsel, nothing due", "for IP counsel, a control point first",
                 "for IP counsel, the records disagree", "for IP counsel, the rules do not cover it"]
WINDOW = 90
KNOWN_KINDS = ("trade mark", "patent", "design", "domain name")


def renewal_worked_out(r: dict) -> str | None:
    """IP-2: the first renewal counted from the filing date that is after the last one paid."""
    kind = r["kind"]
    if kind == "domain name":
        return r.get("registry_renewal_date")
    filed, paid, period = r.get("filing_date"), r.get("last_renewal_paid"), RENEWAL_MONTHS.get(kind)
    if not filed or not period:
        return None
    months = period
    while paid and add_months(filed, months) <= paid:
        months += period
    return add_months(filed, months)


def ip_standing(today: date, r: dict, when: str) -> tuple[str, int, str | None]:
    n = ahead(today, when)
    if n < 0:
        grace_end = plus(when, 30) if r["kind"] == "domain name" else add_months(when, 6)
        return ("in grace" if today.isoformat() <= grace_end else "lapsed"), n, grace_end
    return ("renew due" if n <= WINDOW else "nothing due"), n, None


def ip_rows(d: dict, today: date, r: dict) -> tuple[list[dict], str | None]:
    item = f"{r['id']}, {r['kind']} {r['title']}"
    owner = (named(d, r["owner_entity_id"]) if r.get("owner_entity_id") else named(d, r.get("owner_person_id")))
    where = f"{owner}; {r['territory'] if r['territory'] != '-' else 'no territory'}" + (
        f"; {r['number']}" if r.get("number") not in (None, "-") else "")
    rows = []
    if r["kind"] not in KNOWN_KINDS:
        rows.append(measure(item, "IP-8", "rules silent", f"A {r['kind']} on {r.get('register')}: a kind outside IP-1; "
                            f"{RULES_HOLD_NOTHING} (IP-8).", where))
        sort = None
    else:
        ways = [("worked out", renewal_worked_out(r))]
        if r.get("registry_renewal_date") and r["registry_renewal_date"] != ways[0][1]:
            ways.append(("by the registry", r["registry_renewal_date"]))
        worked = []
        for label, when in ways:
            st, n, grace = ip_standing(today, r, when)
            worked.append({"record": label, "date": when, "days": n, "standing": st, "grace_ends": grace})

        def words_(x):
            s = f"{x['record']} {long_date(x['date'])}, {ahead_words(x['days'])}"
            if x["standing"] == "in grace":
                s += f", not paid; the grace period ends {long_date(x['grace_ends'])}"
            if x["days"] == WINDOW:
                s += ", exactly 90 days"
            return s + f", {x['standing']}"
        if len(worked) > 1:
            rows.append(measure(item, "IP-7", "disagree", "Disagree (IP-7): " + "; ".join(words_(x) for x in worked) +
                                ". Neither is chosen.", where, ways=worked))
        else:
            x = worked[0]
            rule = {"renew due": "IP-3", "in grace": "IP-4", "lapsed": "IP-4", "nothing due": "IP-5"}[x["standing"]]
            rows.append(measure(item, f"IP-2, {rule}", x["standing"], words_(x)[0].upper() + words_(x)[1:] + ".", where,
                                date=x["date"], days=x["days"]))
        sort = min(x["date"] for x in worked)
    if r.get("owner_person_id"):
        rows.append(measure(f"Control point, {r['id']}", "IP-6", "control point",
                            f"{r['id']} is held in the name of {named(d, r['owner_person_id'])}, a person, not an entity of "
                            "the company. The row names the record and no motive.", where))
    return rows, sort


def ip_proposal(rows) -> str:
    return first_that_applies([x["standing"] for x in rows],
                              [(("rules silent",), IPR_PROPOSALS[6]), (("disagree",), IPR_PROPOSALS[5]),
                               (("control point",), IPR_PROPOSALS[4]), (("lapsed",), IPR_PROPOSALS[2]),
                               (("in grace",), IPR_PROPOSALS[1]), (("renew due",), IPR_PROPOSALS[0])], IPR_PROPOSALS[3])


# ================================================================== the operations
TriageDraft = draft_model("LegalRequestTriage", [
    ("check", "The check: Kind, Required information or Missing, <item>, Owner, Response target, Open matters check."),
    ("what_the_request_shows", "What the request shows."), ("rule", "The rule, TG-1 to TG-9.")], TRG_MARKS, TRG_PROPOSALS)
DsrDraft = draft_model("DataSubjectRequestCheck", [
    ("check", "The check: Request type, Identity, Due date, Records in scope, Possible withholding, <system>, Kept by "
              "retention, <system>, Legal hold, <matter>."),
    ("what_the_records_show", "What the records show: systems and counts, never contents."),
    ("rule", "The rule, DS-1 to DS-9.")], DSR_MARKS, DSR_PROPOSALS)
IpDraft = draft_model("IpRenewalCheck", [
    ("right", "The right (IPR-4901, trade mark TARNWELL (word)), or Control point, IPR-<n>."),
    ("owner_and_territory", "The owner and the territory."),
    ("renewal_date", "The renewal date and its days, each way where two.")], IPR_MARKS, IPR_PROPOSALS,
    head={"right": (str, Field("", description="The right the check is for (IPR-4901), or today, a hyphen or nothing."))})


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return ctx.settings.company_today

    # ---------------------------------------------------------------- triage
    def request_of(ident) -> dict:
        rid = upper(ident)
        r = d().get("lg_requests", {}).get(rid)
        if r is None:
            raise not_held("request to legal", rid, "Requests start at LRQ-9501.")
        return r

    lrq_p = Path(..., description="The request's id, for example LRQ-9501.")

    @reg(app, "get", "/requests", "list_legal_requests", "List the requests to legal",
         "List the requests to legal, each with who sent it and when, the kind the form gives, the counterparty or other "
         "side, and its state (submitted or assigned). Filters, both optional: state and words (any word of the "
         "description or the party). It reads only.")
    def list_legal_requests(state: str | None = Query(None, description="submitted or assigned."),
                            words: str | None = Query(None, description="Words to look for.")):
        items = [{k: r.get(k) for k in ("id", "from_id", "received_at", "form_kind", "party", "state")}
                 for r in d().get("lg_requests", {}).values()
                 if (not state or r["state"] == state.strip().lower()) and any_word(words, r["description"], r.get("party"))]
        return {"count": len(items), "items": items,
                "sentence": f"Found {plural(len(items), 'request')}." if items else "No request held matches."}

    @reg(app, "get", "/request-triages/{request_id}", "get_legal_request_triage",
         "Get a request to legal with every triage rule worked out",
         "Read one request to legal, whole, in one call: who sent it and when, the kind the form gives, the entity, the "
         "counterparty or other side, the value, the deadline asked, the purpose, the description and each attachment "
         "with its kind. Then under added_by_the_company: rule_measures in the order of the table (Kind; Required "
         "information, or one row for each item missing; Owner; Response target; Open matters check), each with a standing "
         "in the words of the marks (listed, complete, missing, proposed, within target, sooner than the target, nothing "
         "found, control point, disagree, rules silent), each way where the form's kind and the attachment's differ, and "
         "proposal_the_rules_give. A contract review of exactly USD 250,000.00 goes to commercial counsel. The target is 2 "
         "working days for an NDA and 5 for any other kind, from the day after receipt, Saturdays, Sundays and the "
         "holidays of Meridia left out. A request not held answers 404 with the id written out. It assigns nothing and "
         "advises no one.")
    def get_legal_request_triage(request_id: str = lrq_p):
        r = request_of(request_id)
        t = triage(d(), r)
        return read_answer(r, {"triage_drafts": "triages"},
                           {"received_written_out": long_time(r["received_at"]), "rule_measures": t["rows"],
                            "proposal_the_rules_give": t["proposal"]},
                           from_name=named(d(), r["from_id"]), entity=named(d(), r.get("entity_id")))

    @reg(app, "get", "/request-triages/{request_id}/reviews", "list_legal_request_triages",
         "List the triages saved on a request",
         "Read every triage saved on one request to legal, oldest first, with version, author, time, rows, proposal and "
         "summary. With none saved the list is empty and a sentence says so. A request not held answers 404.")
    def list_legal_request_triages(request_id: str = lrq_p):
        r = request_of(request_id)
        return drafts_listing(r.get("triage_drafts", []), r["id"], "triage")

    @reg(app, "post", "/request-triages/{request_id}/reviews", "save_legal_request_triage",
         "Save a triage for the legal operations manager (draft)",
         "Save the triage of one request: the rows in the order of the table, each with the check, what the request shows, "
         "the rule and a mark (listed, complete, missing, proposed, within target, sooner than the target, nothing found, "
         "control point, disagree, rules silent), the proposal and an optional summary. A draft kept on the request. It "
         "assigns nothing. Refused with 422 when a mark or the proposal is not one of the words given; 404 for a request "
         "not held; 409 for a request already assigned.")
    def save_legal_request_triage(body: TriageDraft, request_id: str = lrq_p):
        r = request_of(request_id)
        if r.get("state") == "assigned":
            raise refused(f"{r['id']} is assigned. A triage covers a request not yet assigned. Nothing was saved.")
        return save_draft(st, r, "triage_drafts", body, "request_id", r["id"], "Triage", "Nothing was assigned or sent.")

    # ---------------------------------------------------------------- personal data requests
    def dsr_of(ident) -> dict:
        did = upper(ident)
        q = d().get("lg_subject_requests", {}).get(did)
        if q is None:
            raise not_held("request for personal data", did, "Requests for personal data start at DSR-4801.")
        return q

    dsr_p = Path(..., description="The request's id, for example DSR-4801.")

    @reg(app, "get", "/data-subject-requests", "list_data_subject_requests", "List the requests for personal data",
         "List the requests for personal data, each with the person (an employee of the register), the type, the day "
         "received by the mailbox log and the form, whether identity is verified, and its state. It gives no record of "
         "the person. It reads only.")
    def list_data_subject_requests():
        items = [{"id": q["id"], "person_id": q["person_id"], "type": q["type"],
                  "received_by_mailbox": q["received_by_mailbox"], "received_by_form": q["received_by_form"],
                  "identity_verified": q["identity"]["verified"], "state": q["state"]}
                 for q in d().get("lg_subject_requests", {}).values()]
        return {"count": len(items), "items": items, "sentence": f"Found {plural(len(items), 'request')}."}

    @reg(app, "get", "/data-subject-request-checks/{request_id}", "get_data_subject_request_check",
         "Get a request for personal data with every rule worked out",
         "Read one request for personal data, whole, in one call: the person from the register, the type (access or "
         "erasure; any other type is one the rules do not hold), the day received by the mailbox log and by the form, the "
         "identity check, and, once identity is verified, the person's personal data index (each entry with its system, "
         "the kind of records, the count, and whether they name other people, hold legal advice, are under a legal hold "
         "or kept by a retention rule; never a record's contents). Then under added_by_the_company: the due date, 30 "
         "calendar days after the day received, by each record with its days (7 days ahead or less is due soon, exactly 7 "
         "is due soon), the records in scope by system, rule_measures in the order of the table (Request type; Identity; "
         "Due date; Records in scope; each possible withholding; each record kept by retention; each legal hold) with a "
         "standing in the words of the marks (listed, verified, not verified, within time, due soon, overdue, in scope, "
         "possible withholding, kept by retention, nothing found, control point, disagree, rules silent), and "
         "proposal_the_rules_give. A request not held answers 404. It answers no one, and withholds and erases nothing.")
    def get_data_subject_request_check(request_id: str = dsr_p):
        q = dsr_of(request_id)
        r = dsr_check(d(), q, today())
        shown = q if q["identity"]["verified"] else {**q, "index": "not gathered before identity is verified"}
        return read_answer(shown, {"check_drafts": "request preparations"},
                           {"due_dates": r["due_dates"], "records_by_system": r["records_by_system"],
                            "rule_measures": r["rows"], "proposal_the_rules_give": r["proposal"]},
                           person=named(d(), q["person_id"]), handled_by_name=named(d(), q["handled_by"]))

    @reg(app, "get", "/data-subject-request-checks/{request_id}/reviews", "list_data_subject_request_checks",
         "List the preparations saved on a request for personal data",
         "Read every preparation saved on one request for personal data, oldest first, with version, author, time, rows, "
         "proposal and summary. With none saved the list is empty and a sentence says so. A request not held answers 404.")
    def list_data_subject_request_checks(request_id: str = dsr_p):
        q = dsr_of(request_id)
        return drafts_listing(q.get("check_drafts", []), q["id"], "request preparation")

    @reg(app, "post", "/data-subject-request-checks/{request_id}/reviews", "save_data_subject_request_check",
         "Save a request preparation for privacy counsel (draft)",
         "Save the preparation of one request for personal data: the rows in the order of the table, each with the check, "
         "what the records show (systems and counts only), the rule and a mark (listed, verified, not verified, within "
         "time, due soon, overdue, in scope, possible withholding, kept by retention, nothing found, control point, "
         "disagree, rules silent), the proposal and an optional summary. A draft kept on the request. It sends no reply "
         "and withholds or erases nothing. Refused with 422 when a mark or the proposal is not one of the words given; 404 "
         "for a request not held.")
    def save_data_subject_request_check(body: DsrDraft, request_id: str = dsr_p):
        q = dsr_of(request_id)
        return save_draft(st, q, "check_drafts", body, "request_id", q["id"], "Request preparation",
                          "No reply was sent and no record was withheld or erased.")

    # ---------------------------------------------------------------- IP Renewal Check
    def ip_case(right) -> dict:
        t = today()
        word = (right or "").strip()
        if word.lower() in ("", "today", "-", t.isoformat()):
            items = []
            for r in d().get("lg_ip_rights", {}).values():
                rs, sort = ip_rows(d(), t, r)
                if rs[0]["standing"] in ("renew due", "in grace", "lapsed", "disagree", "rules silent") or len(rs) > 1:
                    items.append((sort or "9999-12-31", r["id"], rs))
            rows = [x for _, _, rs in sorted(items) for x in rs]
            return {"for": f"today, {long_date(t.isoformat())}", "key": f"IPC-{t.isoformat()}",
                    "rights_read": [i for _, i, _ in sorted(items)], "rows": rows}
        rid = upper(word)
        r = d().get("lg_ip_rights", {}).get(rid)
        if r is None:
            raise not_held("right", rid, "Rights are IPR-4901 to IPR-4998.")
        rows, _ = ip_rows(d(), t, r)
        return {"for": rid, "key": f"IPC-{rid}", "rights_read": [rid], "rows": rows}

    @reg(app, "get", "/ip-rights", "list_ip_rights", "List the IP register",
         "List the company's trade marks, patents, designs, domain names and other rights, each with its kind, title, "
         "territory, number, owner (an entity, or a person of the register), filing date and the registry's renewal date. "
         "Filters, both optional: kind and words. It reads only and works out no date.")
    def list_ip_rights(kind: str | None = Query(None, description="trade mark, patent, design or domain name."),
                       words: str | None = Query(None, description="Words to look for.")):
        items = [r for r in d().get("lg_ip_rights", {}).values()
                 if (not kind or r["kind"] == kind.strip().lower()) and any_word(words, r["title"], r["kind"])]
        return {"count": len(items), "items": items,
                "sentence": f"Found {plural(len(items), 'right')}." if items else "No right held matches."}

    @reg(app, "get", "/ip-renewal-check", "get_ip_renewal_check",
         "Get the IP renewal check of a right, or for today, with every rule worked out",
         "Read the IP renewal check in one call, for one right (IPR-4901) or, with today, a hyphen or nothing, for the run "
         "for the company's date: each right read with its kind, title, territory, number, owner, filing date, last "
         "renewal paid and the registry's renewal date; and under added_by_the_company the renewal date the system works "
         "out (a trade mark every 10 years, a design every 5, a patent's fee each year, a domain name its expiry), its days, "
         "the grace period's end where it has passed (6 months, or 30 days for a domain name), rule_measures with a "
         "standing in the words of the marks (renew due, in grace, lapsed, nothing due, control point, disagree, rules "
         "silent), each way where the registry and the worked-out date differ, a control point row for a right held by a "
         "person, and proposal_the_rules_give. Exactly 90 days ahead is due; 91 is not. The run for today lists each right "
         "renew due, in grace or lapsed and each row a control point, disagree or rules silent, in date order, those with "
         "no date last. A right not held answers 404. It renews nothing.")
    def get_ip_renewal_check(right: str | None = Query(None, description="IPR-4901, or today.")):
        r = ip_case(right)
        saved = d().get("lg_ip_renewal_checks", {}).get(r["key"], {})
        return {"for": r["for"], "check_id": r["key"], "rights_read": r["rights_read"],
                "rights": [d()["lg_ip_rights"][i] for i in r["rights_read"]],
                "drafts_on_file": {"IP renewal checks": len(saved.get("check_drafts", []))},
                "added_by_the_company": {"rule_measures": r["rows"], "proposal_the_rules_give": ip_proposal(r["rows"]),
                                         "note": "The system names the records only. It renews and transfers nothing; IP "
                                                 "counsel decides."}}

    @reg(app, "get", "/ip-renewal-check/reviews", "list_ip_renewal_checks", "List the IP renewal checks saved",
         "Read every IP renewal check saved for one right, or for today, oldest first, with version, author, time, rows, "
         "proposal and summary. With none saved the list is empty and a sentence says so.")
    def list_ip_renewal_checks(right: str | None = Query(None, description="IPR-4901, or today.")):
        r = ip_case(right)
        return drafts_listing(d().get("lg_ip_renewal_checks", {}).get(r["key"], {}).get("check_drafts", []), r["key"],
                              "IP renewal check")

    @reg(app, "post", "/ip-renewal-check/reviews", "save_ip_renewal_check", "Save an IP renewal check for IP counsel (draft)",
         "Save the IP renewal check of one right, or for today (the field right: IPR-4901, today, a hyphen or nothing): the "
         "rows, each with the right, the owner and territory, the renewal date and a mark (renew due, in grace, lapsed, "
         "nothing due, control point, disagree, rules silent), the proposal and an optional summary. A draft kept as "
         "IPC-<right> or IPC-<date>. It renews nothing. Refused with 422 when a mark or the proposal is not one of the "
         "words given; 404 for a right not held.")
    def save_ip_renewal_check(body: IpDraft):
        r = ip_case(body.right)
        rec = d().setdefault("lg_ip_renewal_checks", {}).setdefault(r["key"], {"id": r["key"], "for": r["for"],
                                                                                "check_drafts": []})
        return save_draft(st, rec, "check_drafts", body, "check_id", r["key"], "IP renewal check", "Nothing was renewed.")

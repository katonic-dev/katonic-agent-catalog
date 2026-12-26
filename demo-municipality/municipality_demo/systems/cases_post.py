"""Cases, the post: the items the post room scans and the shared mailboxes receive before anyone has sorted them (PST-),
the kinds of paper the authority sorts post into, the urgency rules, a search of the cases the authority holds in every
system, the figures the case system works out for an item, and the triages saved on an item. Registered on the cases app
by cases.build.

An item is served as it arrived. The system does not read it: what kind of paper it is, which case it belongs to and
whether it is urgent is the reader's work. The search of the authority's cases reads the same seed the other systems
serve (benefits, housing, licensing, parking and the case system's own requests) and gives for each case its id, its
system, its kind, the party's name and address and its status as recorded, and no more: it matches nothing to an item.

Given what a reader found (the kind, the cases proposed, each date the item gives with its words), the system works out
the figures: each date read and written out, the working days from the day of the check to it, the urgency rule each
date meets, the team for the kind and for each case, whether each case is open, and the registry's flag of each resident
named. Sums, dates and look-ups only.

The save of a triage is a draft. It checks the ids it cites and holds every quote to the item. It changes no item,
files nothing and opens nothing.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_cases_inbox import MONTH_NAMES
from ..seed_cases_post import DATE_KINDS, URGENCY_NOTE
from ..seed_common import long_date, long_time, working_days_after
from ..seed_registry import business_of, premises_of, resident_of, vulnerability_of
from .given_text import DraftedBy, NeededText, says_something
from .licensing_shared import clean_proposal, join, words

FIELD = "post_triage_drafts"
READER_MARKS = ("kind of paper", "case matched", "reference does not match", "not told apart", "no case found",
                "date given", "urgent, in the words", "vulnerable, in the words", "vulnerable, registry flag", "enclosure",
                "for another body", "instruction in the item")
SYSTEM_MARKS = ("case open", "case not open", "urgency rule met", "no urgency rule met", "team", "disagree")
MARK = Literal[READER_MARKS + SYSTEM_MARKS]
PROPOSAL = Literal["for the duty officer now, an urgency rule is met", "for the post room supervisor, no one open case is told",
                   "return to sender or pass on, post for another body",
                   "to the service inbox, a new request for a service", "for the case's team, the item with its case"]
ID = re.compile(r"\b(?:PST|HAA|HRA|LAP|BPA|PCN|REQ|FOI|ENF|RES|BUS|PRM)-\d{4}\b|\b(?:UR|PK)-\d{1,2}\b")
QUOTE_ENDS = " .,;:!?\"'"
OPEN_STATUSES = ("submitted", "awaiting check", "awaiting review", "under appeal", "issued", "open", "received")
SETS = {"PST": "cs_post_items", "HAA": "bn_applications", "HRA": "hs_applications", "LAP": "lc_licence_applications",
        "BPA": "lc_permit_applications", "PCN": "pk_notices", "REQ": "cs_requests", "FOI": "cs_information_requests",
        "ENF": "lc_violation_reports", "RES": "rg_residents", "BUS": "rg_businesses", "PRM": "rg_premises",
        "UR": "cs_post_urgency_rules", "PK": "cs_post_kinds"}
CASE_PREFIXES = ("HAA", "HRA", "LAP", "BPA", "PCN", "REQ", "FOI", "ENF")
TEAMS = {"hardship assistance application": "Benefits, hardship assistance team",
         "housing register application": "Housing, register team", "building permit application": "Building control",
         "penalty charge notice": "Parking appeals team", "information request": "Information governance team"}
MONTHS = {**{m.lower(): n for n, m in enumerate(MONTH_NAMES, start=1)},
          **{m[:3].lower(): n for n, m in enumerate(MONTH_NAMES, start=1)}, "sept": 9}


def _plain(text) -> str:
    return " ".join(str(text or "").replace("’", "'").replace("‘", "'").split())


def received_only(record: dict) -> dict:
    """An item as received: the saved triages left out, and only their count given."""
    return {**{k: v for k, v in record.items() if k != FIELD},
            "drafts_on_file": {"post_triages": len(record.get(FIELD, []))}}


def words_of(item: dict) -> list[str]:
    """The parts of an item a quote may come from: the sender as written, the reference as written, the subject and the
    text."""
    sender = item.get("sender_as_written") or {}
    return [_plain(x) for x in (sender.get("name"), sender.get("address"), sender.get("email"),
                                item.get("reference_as_written"), item.get("subject"), item.get("text")) if x]


def quote_is_in(item: dict, quote: str) -> bool:
    """A quote is in the item when one part holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    return says_something(bare) and any(bare in part for part in words_of(item))


def read_date(text: str, check: date) -> date | None:
    """A date as an item writes it: 10 December 2026, 10th of December, 10 Dec, 10/12/2026. A date with no year is taken
    in the year that puts it nearest to the day of the check. None when no date can be read."""
    text = _plain(text)
    found = re.search(r"\b(\d{1,2})[/.](\d{1,2})[/.](\d{4})\b", text)
    if found:
        try:
            return date(int(found.group(3)), int(found.group(2)), int(found.group(1)))
        except ValueError:
            return None
    found = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?([A-Za-z]+)\.?(?:,?\s+(\d{4}))?", text)
    if not found or found.group(2).lower() not in MONTHS:
        return None
    day, month = int(found.group(1)), MONTHS[found.group(2).lower()]
    years = [int(found.group(3))] if found.group(3) else [check.year - 1, check.year, check.year + 1]
    options = []
    for year in years:
        try:
            options.append(date(year, month, day))
        except ValueError:
            continue
    return min(options, key=lambda d: abs((d - check).days)) if options else None


def working_days_from(check: date, day: date) -> int:
    """Working days from the day of the check to the date: after the first, up to and including the second, holidays of
    Meridia passed over. Negative for a date before the day of the check."""
    if day >= check:
        return working_days_after(check.isoformat(), day.isoformat())
    return -working_days_after(day.isoformat(), check.isoformat())


class DateAsked(ForgivingModel):
    words: str = Field(..., description="The words of the item that give the date, copied exactly, for example 10 "
                                        "December 2026.")
    what: Literal[DATE_KINDS] = Field(..., description="What the date is for: hearing (a court or tribunal sits); loss of "
                                                       "home or heating (the sender says they will have no home, heating or "
                                                       "water by then); deadline (the item asks the authority to act by "
                                                       "then); other.")


class FiguresQuestion(ForgivingModel):
    kind: str | None = Field(None, description="The kind of paper the reader found, as the list of kinds writes it, for "
                                               "example evidence for an application.")
    case_ids: list[str] = Field(default_factory=list, description=(
        "The cases the reader proposes the item belongs to, by their ids, for example HAA-7123. May be empty."))
    dates: list[DateAsked] = Field(default_factory=list, description="Each date the item gives, with its words and what "
                                                                     "it is for. May be empty.")
    resident_ids: list[str] = Field(default_factory=list, description=(
        "Every resident the reader names, by the register's id, so the system can give the registry's flag of each. May "
        "be empty."))


class PostTriageRow(ForgivingModel):
    mark: MARK = Field(..., description="One of: " + "; ".join(READER_MARKS + SYSTEM_MARKS) + ".")
    finding: NeededText = Field(..., description="What the row finds, in one or two plain sentences.")
    quote: str = Field("", description="The words of the item the row rests on, copied exactly. Empty when the row rests "
                                       "on a record and not on the words.")
    source: str = Field("-", description="The ids of the records the row rests on, separated by commas: the item, a case, "
                                         "a resident, a kind, an urgency rule. A hyphen when none.")


class PostTriage(ForgivingModel):
    rows: list[PostTriageRow] = Field(..., min_length=1, description="One row for each finding, in the order of the "
                                                                      "table.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that holds: for the duty officer now, an urgency rule is met; for the post room supervisor, no one "
        "open case is told; return to sender or pass on, post for another body; to the service inbox, a new request for a "
        "service; for the case's team, the item with its case. A vulnerable person changes no proposal. Send the words "
        "without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the post room supervisor. May be left empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    item_p = Path(..., description="The post item's id, for example PST-7301.")
    case_p = Path(..., description="The case's id in its own system, for example HAA-7123, HRA-4301 or PCN-4253.")
    bus_p = Path(..., description="The business's id, for example BUS-2146.")

    def d() -> dict:
        return st.data

    def check_day() -> date:
        return st.settings.municipality_today

    def item_or_404(item_id: str) -> dict:
        p = d().get("cs_post_items", {}).get(item_id.strip().upper())
        if p is None:
            raise not_found("post item", item_id, "The case system holds no post item with that id. Nothing else was "
                                                  "looked up and nothing was saved.")
        return p

    def held(ident: str) -> bool:
        ident = ident.strip().upper()
        return ident in d().get(SETS.get(ident.split("-")[0], ""), {})

    def resident_party(rid):
        r = resident_of(d(), rid) or {}
        return r.get("name"), r.get("address")

    def premises_address(pid):
        return (premises_of(d(), pid) or {}).get("address")

    def cases() -> list[dict]:
        """Every case the authority holds in its systems, as one header each. Read fresh from the seed on each call."""
        out = []

        def add(cid, system, kind, party_id, name, address, status, opened, premises=None, team=None):
            out.append({"case_id": cid, "system": system, "kind": kind, "party_id": party_id, "party_name": name,
                        "party_address": address, "premises_id": premises, "status": status, "opened_on": opened,
                        "_team": team or TEAMS.get(kind)})

        for a in d().get("bn_applications", {}).values():
            add(a["id"], "benefits", "hardship assistance application", a.get("applicant_resident_id"),
                *resident_party(a.get("applicant_resident_id")), a.get("status"), a.get("applied_on"))
        for a in d().get("hs_applications", {}).values():
            add(a["id"], "housing", "housing register application", a.get("applicant_resident_id"),
                *resident_party(a.get("applicant_resident_id")), a.get("status"), a.get("applied_on"))
        for a in d().get("lc_licence_applications", {}).values():
            name, home = resident_party(a.get("applicant_resident_id"))
            add(a["id"], "licensing", f"{a.get('licence_kind')} application", a.get("applicant_resident_id"), name,
                home, a.get("status"), a.get("submitted_on"), a.get("premises_id"), "Licensing team")
        for a in d().get("lc_permit_applications", {}).values():
            who = a.get("applicant_id") or ""
            name = (resident_of(d(), who) or {}).get("name") or (business_of(d(), who) or {}).get("trading_name")
            add(a["id"], "licensing", "building permit application", who, name,
                premises_address(a.get("premises_id")) or a.get("site_described"), a.get("status"), a.get("submitted_on"),
                a.get("premises_id"))
        for a in d().get("lc_violation_reports", {}).values():
            add(a["id"], "licensing", f"enforcement case, {a.get('kind')}", a.get("business_id"),
                (business_of(d(), a.get("business_id")) or {}).get("trading_name"), premises_address(a.get("premises_id")),
                a.get("status"), a.get("reported_on"), a.get("premises_id"), "Licensing enforcement team")
        for a in d().get("pk_notices", {}).values():
            add(a["id"], "parking", "penalty charge notice", None, f"the keeper of vehicle {a.get('vehicle')}", None,
                a.get("status"), (a.get("issued_at") or "")[:10] or None)
        for a in d().get("cs_requests", {}).values():
            name, home = resident_party(a.get("resident_id"))
            add(a["id"], "cases", f"service request, {a.get('service_name')}", a.get("resident_id"), name,
                a.get("address") or home, a.get("status"), (a.get("requested_datetime") or "")[:10] or None,
                a.get("address_id"), a.get("agency_responsible") or "Citizen service desk")
        for a in d().get("cs_information_requests", {}).values():
            requester = a.get("requester") or {}
            name, home = resident_party(requester.get("resident_id"))
            add(a["id"], "cases", "information request", requester.get("resident_id"), name or requester.get("description"),
                home, a.get("status"), (a.get("received_at") or "")[:10] or None)
        return out

    def header(c: dict) -> dict:
        return {k: v for k, v in c.items() if not k.startswith("_")}

    def found_row(c: dict) -> dict:
        return {k: c[k] for k in ("case_id", "system", "kind", "party_name", "party_address", "status")}

    def case_or_none(case_id: str) -> dict | None:
        cid = case_id.strip().upper()
        return next((c for c in cases() if c["case_id"] == cid), None)

    def flat_ref(text) -> str:
        return "".join(ch for ch in str(text or "").upper() if ch.isalnum())

    def person(rid: str) -> dict:
        r = resident_of(d(), rid) or {}
        flag = vulnerability_of(d(), rid)
        return {"resident_id": rid, "name": r.get("name"), "vulnerability_flag": bool(flag),
                "vulnerability_reason": (flag or {}).get("reason"),
                "sentence": (f"The registry flags {rid} {r.get('name')} as vulnerable: {flag['reason']}." if flag else
                             f"The registry records no vulnerability flag for {rid} {r.get('name')}.")}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/post-items", "list_post_items", "List the unsorted post items",
         "List the items the post room scanned and the shared mailboxes received, as they arrived, before anyone sorted "
         "them: id, how it arrived (letter, email or hand delivered) with a note on it, the mailbox or desk it came to, "
         "the date and time received, the sender as written (name, address, email, any of which may be empty), the "
         "reference the sender quotes as written (or empty), the subject where there is one, the text in the sender's own "
         "words and the status (unsorted). Nothing is read into an item here: no kind, no case, no urgency. One filter, "
         "optional: words, matching any word over the id, the sender, the reference, the subject and the text. A list that "
         "finds nothing answers 200 with an empty list and a sentence. Saved triages are not listed: drafts_on_file only "
         "counts them. It reads only.")
    def list_post_items(q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to "
                                                                  "list everything.")):
        want = set(words(q or ""))
        items = [received_only(p) for p in d().get("cs_post_items", {}).values()
                 if not want or want & set(words(" ".join([p["id"]] + words_of(p))))]
        looked = f"any of the words {', '.join(sorted(want))}" if want else "every item"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The case system holds no post item that matches."))

    @reg(app, "get", "/post-items/{item_id}", "get_post_item", "Get one post item as received",
         "Read one post item as it arrived: id, how it arrived with a note on it (a letter scanned by the post room and "
         "typed in word for word; an email to a shared mailbox; a letter handed in at the front desk), the mailbox or "
         "desk, received_at, the sender as written (name, address, email, any of which may be empty), the reference the "
         "sender quotes exactly as written (or empty), the subject where there is one, the text in the sender's own words, "
         "and the status. Nothing is worked out or read into it here. Saved triages are not part of this read: "
         "drafts_on_file only counts them. An id the system does not hold answers 404 with the id written out.")
    def get_post_item(item_id: str = item_p):
        return received_only(item_or_404(item_id))

    @reg(app, "get", "/post-kinds", "get_post_kinds", "Get the kinds of paper the post is sorted into",
         "Read the kinds of paper the authority sorts its post into, PK-1 to PK-13: for each, its id, the kind in the "
         "words the post room uses (evidence for an application; appeal or request for review; objection or "
         "representation; reply to a question from an officer; complaint; request for information; change of "
         "circumstances; letter from a solicitor or representative; court or tribunal paper; payment or cheque; post for "
         "another body; advertising; new request for a service), what makes an item that kind, and the team that takes "
         "it, where 'the case's team' means the team of the case the item belongs to. It reads only.")
    def get_post_kinds():
        items = list(d().get("cs_post_kinds", {}).values())
        return listing(items, sentence=f"{len(items)} kinds of paper.")

    @reg(app, "get", "/post-urgency-rules", "get_post_urgency_rules", "Get the urgency rules of the post room",
         "Read the urgency rules UR-1 to UR-3: for each, its id, the kind of date it reads (hearing; loss of home or "
         "heating; deadline), the most working days after the day of the check at which it is met, the rule in words, the "
         "words that tend to come with it, and who is told. Then the kinds of date a reader may give (hearing, loss of "
         "home or heating, deadline, other), a note on how a date is read and the day of the check. Whether a date meets "
         "a rule is worked out by the figures operation of the post, not here. It reads only.")
    def get_post_urgency_rules():
        items = list(d().get("cs_post_urgency_rules", {}).values())
        return listing(items, date_kinds=list(DATE_KINDS), note=URGENCY_NOTE, day_of_check=check_day().isoformat(),
                       day_of_check_written_out=long_date(check_day().isoformat()),
                       sentence=f"{len(items)} urgency rules. The day of the check is {long_date(check_day().isoformat())}.")

    @reg(app, "get", "/authority-cases", "search_authority_cases", "Search the cases the authority holds in every system",
         "Search the cases the authority holds in its systems (hardship assistance applications, housing register "
         "applications, licence and building permit applications, enforcement cases, penalty charge notices, service "
         "requests and information requests), open and closed, read from the same records the other systems serve. Each "
         "case found gives its id, its system, its kind, the party's name and address as recorded (either may be empty) "
         "and its status as recorded, and no more. Filters, all optional, and a case must pass every one given: reference, "
         "a case id as written, matched with spaces, hyphens and case ignored, so a reference with a slip in it finds "
         "nothing or another case; name, matching any word of the party's name; address, matching when every word given "
         "is in the party's address. With no filter every case is listed. Nothing chooses between two cases that fit, and "
         "nothing is matched to an item. A search that finds nothing answers 200 with an empty list and a sentence. It "
         "reads only.")
    def search_authority_cases(
            reference: str | None = Query(None, description="A case id as written, for example HAA-7123. Spaces, hyphens "
                                                            "and case are ignored."),
            name: str | None = Query(None, description="Words of a name, for example a surname. Any word matches."),
            address: str | None = Query(None, description="Words of an address, for example 6 Tannery Yard. Every word "
                                                          "given must be in the address.")):
        ref, names, place = flat_ref(reference), set(words(name or "")), set(words(address or ""))
        found = [found_row(c) for c in cases()
                 if (not ref or flat_ref(c["case_id"]) == ref)
                 and (not names or names & set(words(c["party_name"] or "")))
                 and (not place or place <= set(words(c["party_address"] or "")))]
        looked = "; ".join(x for x in (f"reference {reference}" if ref else "",
                                        f"any of the name words {', '.join(sorted(names))}" if names else "",
                                        f"every one of the address words {', '.join(sorted(place))}" if place else "")
                           if x) or "every case"
        return listing(found, sentence=(f"Looked for: {looked}. Found {len(found)}." if found else
                                        f"Looked for: {looked}. The authority holds no case that matches."))

    @reg(app, "get", "/authority-cases/{case_id}", "get_authority_case", "Get the header of one case of any system",
         "Read the header of one case the authority holds, in any of its systems: id, system, kind, the party's id (a "
         "resident or a business, or empty), the party's name and address as recorded, the premises id where there is "
         "one, the status as recorded and the day it was opened. Nothing else of the case is served here, and nothing is "
         "worked out. An id the authority does not hold answers 404 with the id written out. It reads only.")
    def get_authority_case(case_id: str = case_p):
        c = case_or_none(case_id)
        if c is None:
            raise not_found("case", case_id, "The authority holds no case with that id in any system. Nothing else was "
                                             "looked up and nothing was saved.")
        return header(c)

    @reg(app, "get", "/businesses/{business_id}", "get_case_business", "Get one business as the authority records it",
         "Read one business of the city register as the case system reads it: id, trading name, activity, status, the "
         "owner's resident id and name with the registry's vulnerability flag of the owner, and the premises with its "
         "address. An id the register does not hold answers 404 with the id written out. It reads only.")
    def get_case_business(business_id: str = bus_p):
        b = business_of(d(), business_id.strip().upper())
        if b is None:
            raise not_found("business", business_id, "The register holds no business with that id. Nothing else was "
                                                     "looked up and nothing was saved.")
        owner = b.get("owner_resident_id")
        return {"id": b["id"], "trading_name": b.get("trading_name"), "activity": b.get("activity"),
                "status": b.get("status"), "owner": person(owner) if owner else None,
                "premises_id": b.get("premises_id"), "premises_address": premises_address(b.get("premises_id"))}

    @reg(app, "post", "/post-items/{item_id}/figures", "work_out_post_figures",
         "Work out the figures of a post item from what a reader found (reads only)",
         "Given what a reader found in one post item (the kind of paper, the cases it proposes, each date the item gives "
         "with its words and what it is for, and the residents it names), work out the figures. For each date: whether "
         "its words are in the item, the date read and written out (a date with no year is taken in the year nearest the "
         "day of the check), the working days from the day of the check to it (holidays of Meridia passed over; negative "
         "for a date before), the urgency rule it meets with who is told, or none, and a sentence. For the kind: whether "
         "it is one of the kinds of paper, its id and its team. For each case: whether the authority holds it, its system, "
         "kind and status, whether that status is open, the team for the case, and a sentence. For each resident named, "
         "and the resident party of each case: the registry's vulnerability flag with its reason. Last, the urgency rules "
         "met and every id that the authority does not hold. It sorts nothing, matches nothing and saves nothing. An item "
         "the system does not hold answers 404 with the id written out.")
    def work_out_post_figures(body: FiguresQuestion, item_id: str = item_p):
        p = item_or_404(item_id)
        check = check_day()
        not_held: list[str] = []
        kinds = {k["kind"]: k for k in d().get("cs_post_kinds", {}).values()}
        kind = _plain(body.kind).lower()
        k = kinds.get(kind)
        kind_out = {"kind": kind or None, "held": k is not None, "id": (k or {}).get("id"), "team": (k or {}).get("team"),
                    "sentence": (f"{k['id']}, {kind}: taken by {k['team']}." if k else
                                 f"The post room has no kind of paper called {kind or 'nothing'}.")}
        case_out, parties = [], []
        for cid in dict.fromkeys(c.strip().upper() for c in body.case_ids if c and c.strip()):
            c = case_or_none(cid)
            if c is None:
                not_held.append(cid)
                case_out.append({"case_id": cid, "held": False, "sentence": f"The authority holds no case {cid}."})
                continue
            is_open = (c["status"] or "") in OPEN_STATUSES
            team = c["_team"] or "the team of the case"
            if k and k["team"] != "the case's team" and not k["team"].endswith("with the case's team"):
                team_sentence = f"The kind is taken by {k['team']}; the case's own team is {team}."
            else:
                team_sentence = f"The case's team is {team}."
            case_out.append({"case_id": cid, "held": True, "system": c["system"], "kind": c["kind"],
                             "party_name": c["party_name"], "status": c["status"], "open": is_open, "team": team,
                             "sentence": (f"{cid}, {c['kind']} ({c['system']} system), status {c['status']}: "
                                          f"{'open' if is_open else 'not open'}. {team_sentence}")})
            if (c["party_id"] or "").startswith("RES-"):
                parties.append(c["party_id"])
        date_out, met = [], []
        rules = list(d().get("cs_post_urgency_rules", {}).values())
        for asked in body.dates:
            text = _plain(asked.words)
            day = read_date(text, check)
            row = {"words": text, "what": asked.what, "in_item": quote_is_in(p, text), "read_as": None,
                   "written_out": None, "working_days_from_check": None, "rule_met": None, "who_is_told": None}
            if day is None:
                row["sentence"] = f"No date can be read in the words {text}."
                date_out.append(row)
                continue
            n = working_days_from(check, day)
            rule = next((r for r in rules if r["date_kind"] == asked.what and 0 <= n <= r["most_working_days"]), None)
            row.update(read_as=day.isoformat(), written_out=long_date(day.isoformat()), working_days_from_check=n,
                       rule_met=(rule or {}).get("id"), who_is_told=(rule or {}).get("who_is_told"))
            when = (f"{n} working day{'' if n == 1 else 's'} after the day of the check" if n >= 0 else
                    f"{-n} working day{'' if n == -1 else 's'} before the day of the check")
            row["sentence"] = (f"{text}, read as {long_date(day.isoformat())}, a date of the kind {asked.what}, is {when}, "
                               + (f"so {rule['id']} is met: tell {rule['who_is_told']}." if rule else
                                  "and meets no urgency rule."))
            if rule and rule["id"] not in met:
                met.append(rule["id"])
            date_out.append(row)
        residents = []
        for rid in dict.fromkeys([r.strip().upper() for r in body.resident_ids if r and r.strip()] + parties):
            if not resident_of(d(), rid):
                not_held.append(rid)
                continue
            residents.append(person(rid))
        not_held = list(dict.fromkeys(not_held))
        return {"item_id": p["id"], "day_of_check": check.isoformat(),
                "day_of_check_written_out": long_date(check.isoformat()),
                "received_written_out": long_time(p["received_at"]), "kind": kind_out, "cases": case_out,
                "dates": date_out, "residents": residents, "urgency_rules_met": met, "ids_not_held": not_held,
                "sentence": (f"{p['id']}, received {long_time(p['received_at'])}, checked on "
                             f"{long_date(check.isoformat())}: {len(case_out)} case{'' if len(case_out) == 1 else 's'} "
                             f"proposed, {len(date_out)} date{'' if len(date_out) == 1 else 's'} read, urgency rules met: "
                             f"{join(met)}." + (f" Not held: {join(not_held)}." if not_held else " Every id given is held."))}

    @reg(app, "get", "/post-items/{item_id}/triages", "list_post_triages", "List the triages saved on a post item",
         "Read every triage saved on one post item, oldest first, each with its version number, who wrote it and when, its "
         "rows (mark, finding, quote, source), its proposal and its summary. A saved triage is a proposal for the post "
         "room supervisor: nothing is filed. With none saved the list is empty and a sentence says so. An id the system "
         "does not hold answers 404 with the id written out.")
    def list_post_triages(item_id: str = item_p):
        p = item_or_404(item_id)
        items = p.get(FIELD, [])
        return listing(items, item_id=p["id"], sentence=(
            f"{len(items)} saved triage{'' if len(items) == 1 else 's'} on {p['id']}." if items else
            f"No triage is saved on {p['id']}."))

    @reg(app, "post", "/post-items/{item_id}/triages", "save_post_triage",
         "Save the triage of a post item for the post room supervisor (draft)",
         "Save the triage of one post item: one row for each finding, each with a mark ("
         + "; ".join(READER_MARKS + SYSTEM_MARKS) + "), the finding in plain words, the words of the item it rests on "
         "copied exactly (or empty) and the ids of the records it rests on; then the proposal (for the duty officer now, an "
         "urgency rule is met; for the post room supervisor, no one open case is told; return to sender or pass on, post "
         "for another body; to the service inbox, a new request for a service; for the case's team, the item with its "
         "case) and an optional summary. This is a draft: stored with who wrote it, a time and a version number, earlier "
         "versions kept. It changes nothing else: the item stays unsorted, nothing is filed, no case is opened and no one "
         "is answered. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above, no "
         "row is sent, a row cites an id the authority does not hold, or a quote is not in the item. An id the system "
         "does not hold answers 404 and nothing is saved.")
    def save_post_triage(body: PostTriage, item_id: str = item_p):
        p = item_or_404(item_id)
        faults = []
        for n, row in enumerate(body.rows, start=1):
            for ident in ID.findall(row.source.upper()):
                if not held(ident):
                    faults.append(f"row {n} cites {ident}, which the authority does not hold")
            if row.quote.strip() and not quote_is_in(p, row.quote):
                faults.append(f"the quote of row {n} is not in {p['id']}")
        if faults:
            raise HTTPException(422, "The triage is not saved: " + "; ".join(faults) + ". Nothing was saved.")
        v = st.add_draft(p, FIELD, {"item_id": p["id"], "rows": [x.model_dump() for x in body.rows],
                                    "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "item_id": p["id"], "draft": v,
                "message": (f"Triage version {v['version']} is saved on {p['id']} as a draft. The item is unchanged, "
                            "nothing is filed and no case is opened.")}


"""Licensing, code enforcement as written: the raw reads a reader of a violation report needs, the operation that works
out its figures, and the check the save of a case file makes on every quote. Registered by licensing_enforcement.

The raw reads: a violation report as received, in its reporter's own words, with the list of its parts (the heading it
was filed under, the text, the caption of each photograph); one part's text; the premises and the businesses the
registry holds there; a search of the violation reports by premises, by business and by words, which gives ids, dates
and headings and never text; the steps taken on a case with the letters and notes as sent and anything that came back;
the enforcement policy section by section; and the texts of a list of reports, letters and sections in one call. None of
them says which earlier report is of the same kind, which section a report falls under or which step applies.

Given what a reader found, one operation works out the figures: the months from each earlier report it names and whether
it falls inside the 24 months, the count inside, the steps the system holds on the case with the days since the last,
the money owed with the days past due, the inspections of the premises, and the steps the policy's table lists for the
section and the count, each with its conditions as the policy words them. Sums, dates and look-ups only: it judges
nothing and chooses no step.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, model_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import long_date
from ..seed_licensing_inspections import reports_at
from ..seed_registry import business_of, business_of_premises, money_owed_by, owed_measure, premises_of, resident_of
from .given_text import DraftedBy, NeededText, says_something
from .licensing_shared import flat, join, same_date_months_before, words

QUOTE_ENDS = " .,;:!?\"'"
TEXT_ID = re.compile(r"\b(?:ENF|ENL)-\d{4}\b|\bEP-\d{1,2}\b")
OTHER_ID = re.compile(r"\b(?:PRM|BUS|OWE|INR|RES|STF)-\d{3,4}\b")
COMMON = {"about", "also", "been", "from", "have", "into", "just", "like", "made", "more", "only", "other", "said",
          "some", "such", "than", "that", "their", "them", "then", "there", "they", "this", "were", "what", "when",
          "where", "which", "with", "would", "your"}


def _plain(text) -> str:
    return " ".join(str(text or "").replace("’", "'").replace("‘", "'").split())


def text_parts(item: dict) -> list[str]:
    """The fields of a report, a letter or a policy section a quote may come from, each on its own."""
    if item.get("parts"):
        return [_plain(p["text"]) for p in item["parts"]]
    return [_plain(x) for x in [item.get("title")] + list(item.get("paragraphs") or []) + [item.get("came_back")] if x]


def quote_is_in(item: dict, quote: str) -> bool:
    bare = _plain(quote).strip(QUOTE_ENDS)
    return says_something(bare) and any(bare in part for part in text_parts(item))


def months_between(earlier: str, later: str) -> int:
    """Whole months from one day to another: 24 Nov 2024 to 23 Nov 2026 is 23."""
    a, b = date.fromisoformat(earlier[:10]), date.fromisoformat(later[:10])
    months = (b.year - a.year) * 12 + b.month - a.month
    return months - 1 if b.day < a.day else months


class TextList(ForgivingModel):
    ids: list[str] = Field(..., description=(
        "The reports (ENF-), letters and notes (ENL-) and policy sections (EP-) to read, by id, for example ENF-5583, "
        "ENL-5702 or EP-7. May be empty."))


class FiguresQuestion(ForgivingModel):
    kind: str = Field("", description=(
        "The kind of violation the reader puts the report under, in the policy's words, for example goods on the "
        "pavement. Empty where the policy does not cover it."))
    section: str = Field(..., description=(
        "The policy section the kind falls under, for example EP-7; EP-6 where the policy does not cover the kind."))
    same_kind: list[str] = Field(default_factory=list, description=(
        "Each earlier violation report the reader found to be of the same kind, by id, for example ENF-5583. May be "
        "empty."))
    last_step: str = Field("", description="The letter or note of the last step the reader found on the case, by id, "
                                           "for example ENL-5702. Empty where none was found.")
    cited_ids: list[str] = Field(default_factory=list, description=(
        "Every other id the reader cites (premises, businesses), for the system to say which it does not hold."))


STANDING = Literal["on file", "nothing held", "records disagree", "policy silent", "cannot tell"]
PROPOSAL = Literal["for the licensing manager, the records disagree: settle them first",
                   "for the licensing manager, the enforcement policy does not cover it",
                   "for the licensing manager, the options of the enforcement policy are set out"]


class CaseFileRow(ForgivingModel):
    part: NeededText = Field(..., description=(
        "The part of the file the row is about: the violation reported; the kind and the policy section; the premises and "
        "the business; earlier violations here; inspections here; enforcement steps taken; parts that disagree; money "
        "owed; options under the enforcement policy; what the file lacks; words aimed at a reader; a question for the "
        "licensing manager."))
    what_the_records_show: NeededText = Field(..., description=(
        "What the records show for the part, in one line, with the figures and dates as the system gave them."))
    source: str = Field("-", description="The records the fact comes from, by id. A hyphen when there is none.")
    standing: STANDING = Field(..., description="One of: on file; nothing held; records disagree; policy silent; cannot tell.")
    quote: str = Field("", description=(
        "The words of a report, a letter or a policy section the row rests on, copied exactly from one part or one "
        "paragraph. Empty when the row rests on no words. The record is named in source."))


def draft_model(st):
    """The body of the save of a case file. It holds every quote to a report, letter or section the row cites, and every
    id of the row to the records the system holds."""

    class EnforcementCaseFileDraft(ForgivingModel):
        rows: list[CaseFileRow] = Field(..., min_length=1, description="One row for each part of the file, in order.")
        proposal: PROPOSAL = Field(..., description=(
            "The first that applies: the records disagree (any row is records disagree); the enforcement policy does not "
            "cover it (any row is policy silent); otherwise the options of the enforcement policy are set out. Send the "
            "words without the word Proposal in front."))
        summary: str = Field("", description="The few lines of summary for the licensing manager. May be left empty.")
        drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

        @model_validator(mode="before")
        @classmethod
        def _proposal_as_written(cls, data):
            if isinstance(data, dict) and isinstance(data.get("proposal"), str):
                text = data["proposal"].strip()
                text = text[len("proposal:"):].strip() if text.lower().startswith("proposal:") else text
                data = {**data, "proposal": text.rstrip(".").strip()}
            return data

        @model_validator(mode="after")
        def _quotes_and_ids_held(self):
            faults = []
            for n, row in enumerate(self.rows, start=1):
                cited = list(dict.fromkeys(TEXT_ID.findall(row.source.upper())))
                held = {i: text_of(st.data, i) for i in cited}
                faults += [f"row {n} cites {i}, which the licensing system does not hold" for i, t in held.items() if t is None]
                faults += [f"row {n} cites {i}, which the licensing system does not hold"
                           for i in dict.fromkeys(OTHER_ID.findall(row.source.upper())) if not other_held(st.data, i)]
                if row.quote.strip() and not any(t and quote_is_in(t, row.quote) for t in held.values()):
                    faults.append(f"the words of row {n} are not in a report, letter or section it cites")
            if faults:
                raise ValueError("The case file is not saved: " + "; ".join(faults) + ". Nothing was saved.")
            return self

    return EnforcementCaseFileDraft


def other_held(data: dict, ident: str) -> bool:
    if ident.startswith("PRM-"):
        return ident in data.get("rg_premises", {})
    if ident.startswith("BUS-"):
        return ident in data.get("rg_businesses", {})
    if ident.startswith("OWE-"):
        return ident in data.get("rg_money_owed", {})
    if ident.startswith("INR-"):
        return ident in data.get("lc_inspection_reports", {})
    if ident.startswith("RES-"):
        return ident in data.get("rg_residents", {})
    return ident in data.get("rg_staff", {})


def as_written(data: dict, report: dict) -> dict:
    """A violation report as received: its premises, the heading it was filed under, who made it as they wrote it, and
    its parts with their words. No business id, no kind and no step."""
    words_of = data.get("lc_enforcement_words", {}).get("reports", {}).get(report["id"]) or {
        "channel": "an officer's report", "reporter_as_written": "-", "heading": report["id"],
        "parts": [{"part": "heading", "text": report["id"]}, {"part": "text", "text": report.get("what_was_seen")}]}
    n = len(words_of["parts"])
    return {"id": report["id"], "kind_of_record": "violation report", "channel": words_of["channel"],
            "reported_on": report["reported_on"], "reported_written_out": long_date(report["reported_on"]),
            "reporter_as_written": words_of["reporter_as_written"], "premises_id": report["premises_id"],
            "heading": words_of["heading"], "status": report.get("status"), "parts": words_of["parts"],
            "sentence": (f"{report['id']}, {words_of['channel']}, filed under \"{words_of['heading']}\", reported on "
                         f"{long_date(report['reported_on'])} at {report['premises_id']}: {n} parts.")}


def letter_as_sent(data: dict, ident: str) -> dict | None:
    letter = data.get("lc_enforcement_letters", {}).get(ident)
    if letter is None:
        return None
    report = data.get("lc_violation_reports", {}).get(letter["report_id"], {})
    step = (report.get("steps") or [{}] * (letter["step"] + 1))[letter["step"]]
    return {"id": ident, "kind_of_record": letter["kind"], "report_id": letter["report_id"], "sent_on": step.get("on"),
            "sent_written_out": long_date(step["on"]) if step.get("on") else None, "by": step.get("by"),
            "to": letter["to"], "paragraphs": list(letter["paragraphs"]), "came_back": letter.get("came_back"),
            "sentence": (f"{ident}, {letter['kind']} on {letter['report_id']}, dated "
                         f"{long_date(step['on']) if step.get('on') else 'with no date'}"
                         + (", with a note that it came back." if letter.get("came_back") else "."))}


def section_as_written(data: dict, ident: str) -> dict | None:
    s = data.get("lc_enforcement_words", {}).get("policy", {}).get(ident)
    if s is None:
        return None
    return {"id": ident, "kind_of_record": "policy section", "title": s["title"], "paragraphs": list(s["paragraphs"])}


def text_of(data: dict, ident: str) -> dict | None:
    """The words of one report, letter or note, or policy section, by its id."""
    ident = ident.strip().upper()
    if ident.startswith("ENF-"):
        r = data.get("lc_violation_reports", {}).get(ident)
        return as_written(data, r) if r else None
    if ident.startswith("ENL-"):
        return letter_as_sent(data, ident)
    return section_as_written(data, ident)


def letters_of(data: dict, report_id: str) -> list[str]:
    """The ids of the letters and notes of a report's steps, in the order of the steps."""
    found = [(x["step"], i) for i, x in data.get("lc_enforcement_letters", {}).items() if x["report_id"] == report_id]
    return [i for _, i in sorted(found)]


# The operations register() adds to the licensing system.
OPERATIONS = {"get_violation_report_as_received", "get_violation_report_part", "search_violation_reports",
              "get_enforcement_premises", "get_enforcement_steps", "get_enforcement_policy_text", "read_enforcement_texts",
              "work_out_enforcement_figures"}


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    vid_p = Path(..., description="The violation report's id, for example ENF-5601.")

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    def report_or_404(report_id: str) -> dict:
        r = d().get("lc_violation_reports", {}).get(report_id.strip().upper())
        if r is None:
            raise not_found("violation report", report_id, "The licensing system holds no violation report with that id. "
                                                           "Nothing else was looked up and nothing was saved.")
        return r

    @reg(app, "get", "/violation-reports/{report_id}/as-received", "get_violation_report_as_received",
         "Get one violation report as its reporter wrote it",
         "Read one violation report as it was received, open or closed: id, the channel (an officer's report, or a "
         "resident's complaint logged by the licensing team), the day reported and written out, the reporter as written, "
         "the premises by id, the heading it was filed under, its status, and its parts in order, each with its words: "
         "heading, text, and photo 1, photo 2 and so on, the caption of each photograph taken. Nothing is worked out or "
         "read into it: no business, no kind and no step is named. A quote is taken from one part. An id the system does "
         "not hold answers 404 with the id written out.")
    def get_violation_report_as_received(report_id: str = vid_p):
        return as_written(d(), report_or_404(report_id))

    @reg(app, "get", "/violation-reports/{report_id}/parts/{part}", "get_violation_report_part",
         "Get the words of one part of a violation report",
         "Read one part of a violation report as written: heading, text, or photo 1, photo 2 and so on. Gives the part's "
         "name and words. A part the report does not have answers 404 with the parts it has. It reads only.")
    def get_violation_report_part(report_id: str = vid_p,
                                  part: str = Path(..., description="The part's name, for example text or photo 1.")):
        r = as_written(d(), report_or_404(report_id))
        found = [p for p in r["parts"] if flat(p["part"]) == flat(part)]
        if not found:
            raise HTTPException(404, f"{r['id']} has no part {part}. Its parts are: {join([p['part'] for p in r['parts']])}.")
        return {"id": r["id"], **found[0]}

    @reg(app, "get", "/violation-reports", "search_violation_reports", "Search the violation reports",
         "Search every violation report the licensing system holds, open or closed. Gives for each its id, the day "
         "reported, the premises, the heading it was filed under and its status, and no text and no kind: read a report "
         "to know what it says. The same kind of thing may be filed under other words, and the same words may be about "
         "another kind. Filters, each optional and used together: premises_id; business_id, which finds the reports at "
         "the premises the registry holds that business at; and words, matching any word of four letters or more in the "
         "heading or the words of the report. Newest first. A search that finds nothing answers 200 with an empty list "
         "and a sentence. It reads only.")
    def search_violation_reports(
            premises_id: str | None = Query(None, description="Only reports at this premises, for example PRM-1139."),
            business_id: str | None = Query(None, description="Only reports at the premises of this business, for "
                                                               "example BUS-2139."),
            q: str | None = Query(None, description="Words to look for in the heading and the words of the report.")):
        data = d()
        places = set()
        if premises_id:
            places.add(premises_id.strip().upper())
        if business_id:
            b = business_of(data, business_id.strip().upper())
            places.add((b or {}).get("premises_id") or "none")
        want = {w for w in words(q or "") if len(w) >= 4 and w not in COMMON}
        found = []
        for r in data.get("lc_violation_reports", {}).values():
            if places and r["premises_id"] not in places:
                continue
            written = as_written(data, r)
            if want and not want & set(words(" ".join(p["text"] for p in written["parts"]))):
                continue
            found.append({"id": r["id"], "reported_on": r["reported_on"],
                          "reported_written_out": long_date(r["reported_on"]), "premises_id": r["premises_id"],
                          "heading": written["heading"], "status": r.get("status")})
        found.sort(key=lambda x: x["reported_on"], reverse=True)
        looked = "; ".join(x for x in (f"premises {premises_id}" if premises_id else "",
                                        f"the premises of {business_id}" if business_id else "",
                                        f"any of the words {', '.join(sorted(want))}" if want else "") if x) or "every report"
        return listing(found, sentence=(f"Looked for: {looked}. Found {len(found)}." if found else
                                        f"Looked for: {looked}. The licensing system holds no violation report that "
                                        "matches."))

    @reg(app, "get", "/enforcement-premises/{premises_id}", "get_enforcement_premises",
         "Get a premises and the businesses the registry holds there",
         "Read one premises as the registry holds it, for a violation report: id, address, district, and every business "
         "the registry holds at it, each with its id, trading name, activity and the owner of record by id and name. Raw "
         "records: it does not say whether a business is the one a report names. An id the registry does not hold answers "
         "404 with the id written out. It reads only.")
    def get_enforcement_premises(premises_id: str = Path(..., description="The premises id, for example PRM-1145.")):
        p = premises_of(d(), premises_id.strip().upper())
        if p is None:
            raise not_found("premises", premises_id, "The registry holds no premises with that id.")
        held = []
        for b in business_of_premises(d(), p["id"]):
            owner = resident_of(d(), b.get("owner_resident_id")) or {}
            held.append({"id": b["id"], "trading_name": b.get("trading_name"), "activity": b.get("activity"),
                         "owner_resident_id": b.get("owner_resident_id"), "owner_name": owner.get("name")})
        return {"id": p["id"], "address": p.get("address"), "district": p.get("district"), "businesses": held,
                "sentence": (f"{p['id']}, {p.get('address')}: the registry holds "
                             f"{join([b['id'] + ' ' + b['trading_name'] for b in held]) if held else 'no business'} there.")}

    @reg(app, "get", "/violation-reports/{report_id}/steps", "get_enforcement_steps",
         "Get the steps taken on a violation report with their letters as sent",
         "Read the enforcement steps taken on one violation report, oldest first: for each the letter or note (ENL-) with "
         "its kind, its date written out, who took it, to whom it was sent as written, its paragraphs and any note of what "
         "came back, such as a letter returned by the post. Raw records: no date is counted. A report with no step "
         "answers 200 with an empty list and a sentence. An id the system does not hold answers 404 with the id written "
         "out.")
    def get_enforcement_steps(report_id: str = vid_p):
        r = report_or_404(report_id)
        items = [letter_as_sent(d(), i) for i in letters_of(d(), r["id"])]
        return listing(items, report_id=r["id"], sentence=(f"{len(items)} step{'' if len(items) == 1 else 's'} on "
                                                            f"{r['id']}." if items else f"No step is taken on {r['id']}."))

    @reg(app, "get", "/enforcement-policy", "get_enforcement_policy_text", "Get the enforcement policy, section by section",
         "Read the enforcement policy as written, section by section: EP-1 to EP-9, each with its id, title and "
         "paragraphs. EP-1 to EP-3 give the steps the policy allows and the conditions on each, EP-4 the 24 months, EP-5 "
         "money owed, EP-6 the kinds it covers, and EP-7 to EP-9 one kind each. A quote is taken from a title or one "
         "paragraph. It judges no case.")
    def get_enforcement_policy_text():
        items = [section_as_written(d(), i) for i in d().get("lc_enforcement_words", {}).get("policy", {})]
        return listing(items, sentence=f"The enforcement policy has {len(items)} sections.")

    @reg(app, "post", "/enforcement-texts", "read_enforcement_texts",
         "Read the words of a list of reports, letters and policy sections (reads only)",
         "Read the words of each report (ENF-), letter or note (ENL-) and policy section (EP-) of a list in one call, in "
         "the order given, as the read of each gives it. Each id the system does not hold is named under not_held and "
         "gives no error. An empty list gives an empty answer. It reads only and saves nothing.")
    def read_enforcement_texts(body: TextList):
        items, missing = [], []
        for ident in dict.fromkeys(str(x).strip().upper() for x in body.ids if str(x).strip()):
            found = text_of(d(), ident)
            if found is None:
                missing.append(ident)
            else:
                items.append(found)
        return listing(items, not_held=missing, sentence=(f"{len(items)} read." + (
            f" The licensing system holds no {join(missing)}." if missing else "")))

    @reg(app, "post", "/violation-reports/{report_id}/figures", "work_out_enforcement_figures",
         "Work out the figures of a violation report from what a reader found (reads only)",
         "Given what a reader found on one violation report (the kind and the policy section it falls under, each earlier "
         "report it found to be of the same kind, the last step it found, and the other ids it cites), work out the "
         "figures. The 24 months: the first day of the window (EP-4: an earlier report on or after the same date 24 "
         "months before counts), and for each earlier report given its day, the whole months before this report and "
         "whether it falls inside, with the count inside. The steps the system holds on the case, oldest first, each with "
         "its letter, its date, a date to comply and whether it has passed, and what a visit found; the days from the last "
         "step to the authority date. The premises, the business the report is recorded against and the businesses the "
         "registry holds at the premises, and whether the one is among the others. The money owed by that business and "
         "its owner with the days past due (EP-5), where it is held at the premises. The inspections of the premises. The "
         "section given, its title and whether it is a kind the policy covers (EP-7 to EP-9). And the steps the policy's "
         "table lists for that kind, that count and the steps held (EP-1, EP-2 or EP-3), each with its conditions as the "
         "policy words them; none for a kind it does not cover. Last, every id given that the system does not hold. It "
         "judges nothing, chooses no step and saves nothing. An id the system does not hold answers 404.")
    def work_out_enforcement_figures(body: FiguresQuestion, report_id: str = vid_p):
        data, t = d(), today()
        r = report_or_404(report_id)
        reports = data.get("lc_violation_reports", {})
        policy = data.get("lc_enforcement_words", {}).get("policy", {})
        not_held: list[str] = []
        start = same_date_months_before(r["reported_on"], 24)
        earlier = []
        for ident in dict.fromkeys(str(x).strip().upper() for x in body.same_kind if str(x).strip()):
            x = reports.get(ident)
            if x is None:
                not_held.append(ident)
                continue
            months = months_between(x["reported_on"], r["reported_on"])
            inside = start <= x["reported_on"] < r["reported_on"]
            earlier.append({"report_id": ident, "reported_on": x["reported_on"],
                            "reported_written_out": long_date(x["reported_on"]), "months_before": months,
                            "inside": inside, "sentence": (
                                f"{ident}, reported on {long_date(x['reported_on'])}, {months} month"
                                f"{'' if months == 1 else 's'} before {r['id']}, "
                                + ("inside the 24 months." if inside else "before the 24 months, so it makes no repeat."))})
        count = sum(1 for e in earlier if e["inside"])
        steps = []
        for i, s in zip(letters_of(data, r["id"]), r.get("steps", [])):
            passed = bool(s.get("comply_by")) and s["comply_by"] < t
            steps.append({"letter_id": i, "kind": data["lc_enforcement_letters"][i]["kind"], "on": s["on"],
                          "on_written_out": long_date(s["on"]), "step": s["step"], "by": s["by"],
                          "comply_by_written_out": long_date(s["comply_by"]) if s.get("comply_by") else None,
                          "date_to_comply_passed": passed if s.get("comply_by") else None,
                          "found_complied": s.get("found_complied"),
                          "came_back": bool(data["lc_enforcement_letters"][i].get("came_back"))})
        last = None
        given = body.last_step.strip().upper()
        if given:
            found = [s for s in steps if s["letter_id"] == given]
            if not found:
                not_held.append(given)
            else:
                days = (date.fromisoformat(t) - date.fromisoformat(found[0]["on"])).days
                last = {"letter_id": given, "on_written_out": found[0]["on_written_out"], "days_since": days,
                        "sentence": f"The last step, {given} of {found[0]['on_written_out']}, was {days} day"
                                    f"{'' if days == 1 else 's'} before {long_date(t)}."}
        prem = premises_of(data, r["premises_id"]) or {}
        named = business_of(data, r.get("business_id")) or {}
        held = business_of_premises(data, r["premises_id"])
        is_held = r.get("business_id") in [b["id"] for b in held]
        owed = [owed_measure(o, t) for o in money_owed_by(data, r.get("business_id"), named.get("owner_resident_id"))] \
            if is_held else []
        section_id = body.section.strip().upper()
        section = policy.get(section_id)
        if section is None:
            not_held.append(section_id)
        covered = bool(section and section.get("kind"))
        kind_matches = (flat(body.kind) == section["kind"]) if covered else (section_id == "EP-6" and section is not None)
        rule = None
        if covered:
            notices = [s for s in r.get("steps", []) if s.get("comply_by") and s["comply_by"] < t]
            visits = [s for s in r.get("steps", []) if notices and s["on"] > notices[-1]["comply_by"]
                      and s.get("found_complied") is False]
            if notices and visits:
                rule = "EP-3"
            elif count or any(s["step"] == "a warning letter" for s in r.get("steps", [])):
                rule = "EP-2"
            else:
                rule = "EP-1"
        table = None
        if rule:
            p = policy[rule]
            table = {"section": rule, "title": p["title"],
                     "options": [{"option": o, "conditions": p["conditions"]} for o in p["options"]]}
        for ident in dict.fromkeys(str(x).strip().upper() for x in body.cited_ids if str(x).strip()):
            if not other_held(data, ident):
                not_held.append(ident)
        insp = [{"id": x["id"], "kind": x.get("kind"), "inspected_written_out": long_date(x["inspected_on"]),
                 "outcome": x.get("outcome"), "findings": len(x.get("findings") or [])} for x in reports_at(data, r["premises_id"])]
        return {
            "report_id": r["id"], "reported_written_out": long_date(r["reported_on"]), "day_of_the_file": long_date(t),
            "window_starts": start, "window_starts_written_out": long_date(start),
            "earlier": earlier, "same_kind_inside": count,
            "count_sentence": (f"{count} earlier report{'' if count == 1 else 's'} of the same kind inside the 24 months, "
                               f"which start on {long_date(start)}."),
            "steps_held": steps, "last_step": last,
            "premises": {"id": r["premises_id"], "address": prem.get("address")},
            "business_named": {"id": r.get("business_id"), "trading_name": named.get("trading_name")},
            "businesses_held": [{"id": b["id"], "trading_name": b.get("trading_name")} for b in held],
            "named_is_held": is_held,
            "money_owed": owed,
            "money_sentence": (" ".join(o["sentence"] for o in owed) + " EP-5: money owed is recovered apart and does not "
                               "change the step." if owed else
                               (f"No money owed by {r.get('business_id')} or its owner is held." if is_held else
                                "Not looked up: the business at the premises is not settled.")),
            "inspections": insp,
            "section": {"id": section_id, "title": (section or {}).get("title"), "kind": (section or {}).get("kind"),
                        "covered": covered},
            "kind_given": body.kind, "kind_matches": kind_matches,
            "table": table,
            "table_sentence": (f"{rule}, {policy[rule]['title'].lower()}, lists: {'; '.join(policy[rule]['options'])}."
                               if rule else "The policy's table lists no step for a kind it does not cover (EP-6)."),
            "ids_not_held": list(dict.fromkeys(not_held)),
        }

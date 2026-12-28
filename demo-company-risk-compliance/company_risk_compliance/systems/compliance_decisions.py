"""Compliance, the decisions part: the changes a member of staff makes in this system, and the rules of who decides. The
helper of every change is decisions.py.

A declaration is approved or refused by the declarant's line manager, one declaration of a week at a time. An ethics case
is opened on a speak-up report by the ethics and investigations lead. The report is held as it was sent, with names, and no
answer of that change gives them out: a refusal of 409 repeats no allegation, reason or note, and never says whom a report
names.
"""

import re
import unicodedata
from typing import Annotated, ClassVar, Literal

from fastapi import Path
from pydantic import AfterValidator, Field

from ..common import Ctx, conflict, not_found, reg
from ..seed_compliance_decisions import SET
from ..seed_compliance_investigations import case_record
from ..seed_compliance_speakup import CATEGORIES
from ..seed_register import named, people
from .compliance_investigations import DRAFTS as CHRONOLOGIES
from .decisions import (CLOSING, FEWEST_CHARACTERS, Note, Picks, Reason, StaffBody, StaffId, Text, Version, answer_of,
                        authority_read, characters_shown, decide, draft_agrees, measured, once, person_or_404,
                        quotes_hold, record_or_404, refused_when, rests_on_the_picks, saved_draft, starts_with, who_decides)
from .picking import not_shown
from .shared import plural, received_only, visible, words

DECIDED, OPENED = "Nothing was decided.", "Nothing was opened."


# ------------------------------------------------------------------ what a text of an ethics case may not hold

BETWEEN = r"[\W_]*"  # any run of characters that are not letters or figures: a space, a dash of any kind, a sign
EMP = rf"(?<![^\W_])EMP{BETWEEN}"
STAFF_NUMBER = re.compile(rf"{EMP}\d(?:{BETWEEN}\d){{2,}}", re.I)
TELEPHONE = re.compile(rf"\d(?:{BETWEEN}\d){{8,}}")  # nine figures or more with no letter between them
ISO_DAY = re.compile(r"\b20\d\d-[01]\d-[0-3]\d\b")
MAIL_ADDRESS = re.compile(r"[\w.+-]@[\w-]+\.[\w-]")  # the one character before the sign is enough to find one
WORD = re.compile(r"[^\W\d_]+")
IN_A_ROW = 6  # words taken from a passage about the reporter


def bare(text: str) -> str:
    """The text as it is searched: one form of each letter and figure, no accents and no characters that show nothing."""
    # One character at a time: a long run of accents, which are left out, is then never put in order. Each character is
    # worked out once, for some stand for many: U+FDFA alone is 18.
    form = {given: "".join(c for c in unicodedata.normalize("NFKD", given) if c.isspace() or visible(c)) for given in set(text)}
    return "".join(form[given] for given in text)


def identifier_in(d: dict, text: str) -> str | None:
    """The kind of the first identifier a text holds, or None: a mail address, a staff number, a telephone number, or a
    name of the register (a surname in any case, a first name with a capital)."""
    text = bare(text)
    if MAIL_ADDRESS.search(text):
        return "a mail address"
    if STAFF_NUMBER.search(text):
        return "a staff number"
    if TELEPHONE.search(ISO_DAY.sub(" ", text)):
        return "a telephone number"
    names = [bare(e["name"]).split() for e in people(d)]
    first, last = {n[0].casefold() for n in names}, {n[-1].casefold() for n in names}
    if any(w.casefold() in last or (w[0].isupper() and w.casefold() in first) for w in WORD.findall(text)):
        return "a name of the register"
    return None


def names_person(d: dict, report: dict, person: dict) -> bool:
    """Whether the report as sent names a person, by name or by staff number. Another person's full name does not count."""
    text = bare(" ".join(p["text"] for p in report["as_sent"]))
    if re.search(EMP + BETWEEN.join(person["id"][len("EMP-"):]) + r"(?!\d)", text, re.I):
        return True
    for e in people(d):
        if e["id"] != person["id"]:
            text = re.sub(rf"\b{re.escape(bare(e['name']))}\b", " ", text, flags=re.I)
    first, last = (bare(person["name"]).casefold().split()[i] for i in (0, -1))
    return any(w.casefold() == last or (w[0].isupper() and w.casefold() == first) for w in WORD.findall(text))


def from_the_reporter(report: dict, text: str) -> bool:
    """Whether a text takes six words in a row, or the whole of a shorter passage, from what the report says of the
    reporter. Words that stand in another passage as well tell nothing of them."""
    def runs(w: list, n: int) -> set:
        return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}

    given = words(bare(text))  # once for all the passages, for the text may be long
    passages = [(p["about_reporter"], words(bare(p["text"]))) for p in report["as_sent"]]
    others = [w for about, w in passages if not about]
    for about, w in passages:
        n = min(IN_A_ROW, len(w))
        if about and n and (runs(w, n) - set().union(*(runs(o, n) for o in others))) & runs(given, n):
            return True
    return False


# ------------------------------------------------------------------ the bodies

class DeclarationDecision(StaffBody):
    reason_needed_to: ClassVar[tuple] = ("refuse",)
    draft_version: Version
    decision: Literal["approve", "refuse"] = Field(..., description="Approve the declaration, or refuse it.")
    reason: Reason = Field("", description="To refuse, what the declarant must do. To approve a conflict of interest, the "
                                           "decisions the person keeps out of. In at least 10 characters.")
    note: Note = ""


def _allegation(value: str) -> str:
    value = " ".join(value.split()).rstrip(" .")
    if characters_shown(value) < FEWEST_CHARACTERS or not words(value):
        raise ValueError(f"an allegation has at least {FEWEST_CHARACTERS} characters. {CLOSING}")
    return value


def _each_once(values: list) -> list:
    if len({tuple(words(bare(v))) for v in values}) < len(values):
        raise ValueError(f"the same allegation is given twice. {CLOSING}")
    return values


class EthicsCaseOpening(StaffBody):
    draft_version: Version
    picks: Picks
    category: Literal[tuple(k for k, _ in CATEGORIES)] = Field(..., description=(  # type: ignore[valid-type]
        "The category of the case, from the fixed list K1 to K8 of list_speak_up_categories."))
    investigator_id: StaffId = Field(..., examples=["EMP-3691"], description=(
        "The employee id of the member of staff who investigates the case, for example EMP-3691."))
    allegations: Annotated[list[Annotated[Text, Field(max_length=300), AfterValidator(_allegation)]],
                           Field(min_length=1, max_length=5), AfterValidator(_each_once)] = Field(..., description=(
        "One to five allegations, each in 10 to 300 characters. People are named by role or code, never by name, staff "
        "number, telephone number or mail address."))
    reason: Reason = Field("", description="Why, in at least 10 characters. Needed where the category is not the one the "
                                           "picks propose.")
    note: Note = ""


def install(app, ctx: Ctx):
    st = ctx.store
    authority_read(app, st, "compliance", SET)

    def clause(number: str) -> str:
        """A clause of the policy library, quoted with its number."""
        text = next(c["text"] for p in st.data["cp_policies"].values() for c in p["clauses"] if c["number"] == number)
        return f"CPP-{number}: {text}"

    def decide_declaration(
            body: DeclarationDecision,
            declaration_week_id: str = Path(..., description="The declaration week's id, for example RXGW-9106."),
            declaration_id: str = Path(..., description="The declaration's id, a declaration of that week, for example RXGD-10.")):
        with st.lock:
            d = st.data
            week = record_or_404(d["cp_declaration_weeks"], "declaration week", declaration_week_id, DECIDED)
            ident = declaration_id.strip().upper()
            if ident not in week["declaration_ids"]:
                raise not_found("declaration", ident, f"The week {week['id']} holds no declaration with that id. {DECIDED}")
            g = d["cp_declarations"][ident]
            person_or_404(d, body.decided_by, DECIDED)
            once(d, g, DECIDED)
            if g["approved_by"]:
                raise conflict(f"{ident} is approved already, by {named(d, g['approved_by'])}. {DECIDED}")
            held = who_decides(d, "RX-AU-11", g, body.decided_by, {g["declarant_id"]: f"made the declaration {ident}"}, DECIDED)
            draft = saved_draft(week, "review_drafts", body.draft_version, "declaration review", DECIDED)
            measures = measured(app, "get_declaration_week_review", week["id"])["added_by_the_company"]["measures"]
            draft_agrees(draft, measures, DECIDED, item=ident)
            m = next(x for x in measures if x["item"] == ident)
            conflict_of_interest, cash = g["kind"] == "conflict", bool(g.get("cash_equivalent")) and g["direction"] == "received"
            if m["standing"] == "within" and not cash:
                raise conflict(f"{ident} needs no approval. {m['sentence']} {DECIDED}")
            if body.decision == "approve":
                if m["standing"] == "live tender" and not conflict_of_interest:
                    raise conflict(f"{m['sentence']} {clause('2.2')} {DECIDED}")
                if cash:
                    raise conflict(f"{ident} is recorded as cash or a cash equivalent. {clause('2.3')} {DECIDED}")
                if conflict_of_interest and not body.reason:
                    raise conflict(f"{ident} is a conflict of interest. {clause('3.3')} To approve it needs a reason that names "
                                   f"the decisions {named(d, g['declarant_id'])} keeps out of. {DECIDED}")
                g["approved_by"] = body.decided_by
            made = decide(st, g, decision=body.decision, decided_by=body.decided_by, held_as=held["as"],
                          rule_ids=held["rule_ids"], draft_version=body.draft_version, reason=body.reason, note=body.note,
                          declaration_week_id=week["id"])
            return {"applied": True, "kind": "change", "declaration_id": ident, "declaration_week_id": week["id"],
                    "decision": made, "declaration": dict(g),
                    "message": f"{ident} is {'approved' if body.decision == 'approve' else 'refused'} by "
                               f"{named(d, body.decided_by)}. The other declarations of the week are unchanged and no message "
                               "was sent. get_declaration_week_review shows the decision."}

    reg(app, "post", "/declaration-weeks/{declaration_week_id}/declarations/{declaration_id}/decision", "decide_declaration",
        "Approve or refuse a gift, hospitality or conflict declaration (change)",
        "Approve or refuse one declaration of a week, in the name of the declarant's line manager (RX-AU-11). It rests on a "
        "saved declaration review of that week, whose row on this declaration is compared with the records again. It writes the "
        "decision on the declaration and, to approve, the manager as approved_by. A refusal says in its reason what the "
        "declarant must do; the approval of a conflict of interest says in its reason which decisions the person keeps out of. "
        "It decides on one declaration, reaches no view about the person who made it and sends no message. " + refused_when(
            "week, or the week no such declaration,", DECIDED, "a decision or an approval is on the declaration already",
            "the person is not the declarant's line manager", "the review is not saved, or its mark on the declaration differs "
            "from what the records show", "the declaration needs no approval", "to approve, a gift or hospitality names a "
            "bidder in a live tender", "to approve, what was received is recorded as cash or a cash equivalent", "to approve, "
            "a conflict of interest has no reason")
        )(decide_declaration)

    def open_ethics_case(body: EthicsCaseOpening, report_id: str = Path(
            ..., description="The speak-up report's id, for example RXSR-9406.")):
        with st.lock:
            d = st.data
            r = record_or_404(d["cp_speakup_reports"], "speak-up report", report_id, OPENED)
            person_or_404(d, body.decided_by, OPENED)
            investigator = person_or_404(d, body.investigator_id, OPENED)
            once(d, r, OPENED)
            held = who_decides(d, "RX-AU-12", r, body.decided_by, {}, OPENED)
            draft = saved_draft(r, "intake_drafts", body.draft_version, "speak-up summary", OPENED)
            read = measured(app, "get_speak_up_review", r["id"], answer=answer_of(body.picks))
            measures = read["added_by_the_company"]["measures"]
            if any(not any(starts_with(row["item"], m["item"]) for m in measures) for row in draft["rows"]):
                raise conflict(f"Version {draft['version']} has a row on something the system does not measure here. It is not "
                               f"repeated, for it may hold a name (RX-SU-5). {OPENED}")
            draft_agrees(draft, measures, OPENED)
            # The words are looked up in the passages as the reads give them, with the identifiers removed.
            entries = {**{p["label"]: p["text"] for p in read["passages"]},
                       **{k["id"]: k["words"] for k in d["cp_speakup_categories"].values()}}
            rests_on_the_picks(draft, measures, list(entries), OPENED)
            quotes_hold(draft, entries, OPENED, not_shown, ids=[m["item"] for m in measures], measures=measures)
            for m in measures:
                if m["standing"] in ("not a choice", "check the words", "about the reporter"):
                    raise conflict(f"{m['sentence']} No case is opened on such a pick. {OPENED}")
            picked = measures[-1]
            proposed = picked["facts"]["passage"] if picked["standing"] == "proposed" else None
            if body.category != proposed and not body.reason:
                raise conflict(f"The picks propose {proposed or 'no category'} for {r['id']}, and {body.category} is given. That "
                               f"needs a reason (RX-SU-4). {OPENED}")
            texts = [(f"Allegation {n}", a) for n, a in enumerate(body.allegations, 1)]
            for where, text in [*texts, ("The reason", body.reason), ("The note", body.note)]:
                kind = identifier_in(d, text)
                if kind:
                    raise conflict(f"{where} holds {kind}. People are named by role or code only (RX-SU-5), and the text is not "
                                   f"repeated here. {OPENED}")
                if from_the_reporter(r, text):
                    raise conflict(f"{where} uses the words of a passage about the reporter, whom no one describes (RX-SU-3). "
                                   f"The text is not repeated here. {OPENED}")
            if names_person(d, r, investigator):
                raise conflict(f"This investigator cannot take this case (RX-AU-13). {OPENED}")
            cases = d["cp_ethics_cases"]
            cid = st.next_free("ethics_case", 9206, cases, lambda n: f"RXEC-{n}")
            allegations = [(f"A{n}", a) for n, a in enumerate(body.allegations, 1)]
            case = case_record(st.settings.company_today, cid, investigator["id"], 0, allegations,
                               [("L1", 0, "Ethics case opened on a speak-up report.", [a for a, _ in allegations])], [])
            cases[cid] = {**case, "report_id": r["id"], "category": body.category}
            r["status"] = f"ethics case {cid} is open"
            made = decide(st, r, decision="open", decided_by=body.decided_by, held_as=held["as"], rule_ids=held["rule_ids"],
                          draft_version=body.draft_version, reason=body.reason, note=body.note, ethics_case_id=cid)
            return {"applied": True, "kind": "change", "report_id": r["id"], "ethics_case_id": cid, "decision": made,
                    "ethics_case": received_only(cases[cid], CHRONOLOGIES),
                    "message": f"The ethics case {cid} is open on {r['id']}, with {plural(len(allegations), 'allegation')} and no "
                               "document yet. The report's words are unchanged. No one was told, the reporter least of all. "
                               "get_ethics_case_review reads the case, and get_speak_up_question shows the decision."}

    reg(app, "post", "/speak-up/reports/{report_id}/case", "open_ethics_case",
        "Open an ethics case on a speak-up report (change)",
        "Open an ethics case on a speak-up report, in the name of the ethics and investigations lead (RX-AU-12). It rests on a "
        "saved speak-up summary and on the picks it was made from: the system measures the picks again and compares the summary "
        "with what it finds. It writes a case with its investigator, its category, its allegations (A1 onwards) and the first "
        "entry of its log, and on the report the decision and the case's id. No one is told, least of all the reporter. A "
        "refusal of 409 repeats none of the words sent and does not say whom a report names. The investigator_id must be on the register as "
        "well. " + refused_when(
            "speak-up report", OPENED, "a case is open on the report", "the person is not the ethics and investigations lead",
            "the summary is not saved, has a row on something else, or a mark of it differs from what the picks and the records "
            "show", "a row of the summary names another passage or category than the one picked, quotes words that are not in it, or "
            "is marked proposed and quotes no run of three letters or figures or more", "a pick is not on its list, its words are "
            "not there, or the pick for who is a passage that describes the reporter", "the category is not "
            "the one the picks propose and no reason is given", "an allegation, the reason or the note holds a name of the "
            "register, a staff number, a telephone number or a mail address", "one of them takes six words in a row, or the "
            "whole of a shorter passage, from what the report says of the reporter", "the investigator cannot take the case "
            "(RX-AU-13)")
        )(open_ethics_case)

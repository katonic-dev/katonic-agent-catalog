"""Onboarding, part 5: the watchlist matches that Compliance decides, and its decision on an application.
Registered on the onboarding app by onboarding.build.

The bank looks for a match itself, in the records of an application or of a review, so that a file or a profile that
leaves a match out does not hide it. A match is an entry of the watchlist whose name or alias stands in the records
together with the entry's date of birth, or whose identity number does, or whose name is a near spelling of the
applicant's or the customer's own when the date of birth and the nationality agree.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Literal

from fastapi import Path
from pydantic import BaseModel, Field

from ..common import Ctx, conflict, not_found, reg
from ..fields import DraftVersion, PersonName, ReadableText
from ..store import now_iso
from .authority import draft_named, require, signed
from .screening import name_score

RULE = "MTB-AUTH-08"
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
STRONG_SCORE = 90


class ComplianceDecision(BaseModel):
    draft_version: DraftVersion = Field(..., description="The version of the saved file that is decided: the latest one, which refers the application to Compliance.")
    decision: Literal["same_person", "not_the_same_person"] = Field(
        ..., description="same_person: the match is the person on the watchlist, and the application is declined. "
                         "not_the_same_person: it is somebody else, and the onboarding officer goes on with the application.")
    decided_by: PersonName = Field(..., description="The person who decides, by name or staff id as list_bank_staff gives it.")
    reason: ReadableText = Field(..., description="Why, in a sentence: what agrees and what differs between the person and the entry.")


def _plain(text) -> str:
    return " ".join(str(text or "").split()).casefold()


def _holds(text: str, words: str) -> bool:
    return bool(words) and re.search(rf"(?<!\w){re.escape(words)}(?!\w)", text) is not None


def _written_days(iso: str) -> list[str]:
    """A date as the documents write it: 1984-06-11, 11 June 1984 and 11 Jun 1984."""
    if not iso:
        return []
    day = date.fromisoformat(iso)
    month = MONTHS[day.month - 1]
    return [iso, *(_plain(f"{d} {m} {day.year}") for d in (day.day, f"{day.day:02d}") for m in (month, month[:3]))]


def matches(data: dict, texts: list, person: dict | None = None) -> list[str]:
    """The ids of the watchlist entries the records match. texts are the words of the records; person is the applicant or
    the customer as a record holds them, with name, date_of_birth, nationality and id_number, for a near spelling."""
    text = " | ".join(_plain(t) for t in texts)
    person = person or {}
    name, born, number = person.get("name"), person.get("date_of_birth"), person.get("id_number")
    nationality = _plain(person.get("nationality"))
    out = []
    for e in data["watchlist"].values():
        names = [e["name"], *e["aliases"]]
        same_number = bool(e["id_number"]) and (number == e["id_number"] or _holds(text, _plain(e["id_number"])))
        near = bool(name and born) and born == e["date_of_birth"] and max(name_score(name, n) for n in names) >= STRONG_SCORE \
            and nationality in (_plain(e["nationality"]), _plain(e.get("nationality_name")))
        written = any(_holds(text, _plain(n)) for n in names) and any(_holds(text, x) for x in _written_days(e["date_of_birth"]))
        if same_number or near or written:
            out.append(e["entry_id"])
    return sorted(out)


def _document_texts(documents: dict) -> list:
    return [x.get(k) or "" for x in documents.values() for k in ("text", "document_text")]


def application_matches(data: dict, a: dict) -> list[str]:
    form = a["form"]
    person = {**{k: form.get(k) for k in ("date_of_birth", "nationality", "id_number")}, "name": form.get("full_name")}
    return matches(data, [*form.values(), *_document_texts(data["onb_documents"].get(a["application_id"], {}))], person)


def review_matches(data: dict, r: dict) -> list[str]:
    c = data["customers"][r["customer_id"]]
    person = {**{k: c.get(k) for k in ("name", "date_of_birth", "id_number")}, "nationality": c.get("nationality_name")}
    return matches(data, [*r["held_profile"].values(), *_document_texts(data["kyc_documents"].get(r["review_id"], {}))], person)


def refers(file: dict) -> bool:
    """Whether a saved file refers the application to Compliance, or gives a strong match."""
    return file["recommendation"] == "refer_to_compliance" or file["screening_result"]["outcome"] == "strong_match"


def file_entries(data: dict, file: dict) -> set:
    """The watchlist entries a saved file names, as its best hit or as the source of a point."""
    named = [file["screening_result"]["top_entry_id"]]
    for p in file.get("points", []):
        named += [*p["sources"], *(q["source_id"] for q in p["quotes"])]
    return {n.strip().upper() for n in named} & set(data["watchlist"])


def decided_entries(a: dict) -> set:
    return {e for x in a.get("compliance_decisions", []) for e in x["entry_ids"]}


def waiting_for_compliance(data: dict, a: dict) -> str:
    """Why an application cannot be approved before Compliance decides, or an empty text when nothing is left to decide."""
    left = [e for e in application_matches(data, a) if e not in decided_entries(a)]
    if left:
        return f"Its records match {', '.join(left)} by name and by date of birth or identity number"
    if a["files"] and refers(a["files"][-1]):
        file = a["files"][-1]
        named = file_entries(data, file)
        if named - decided_entries(a) or not (named or a.get("compliance_decisions")):
            return f"Version {file['version']} of its file refers it to Compliance" + (f" for {', '.join(sorted(named))}" if named else "")
    return ""


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    @reg(app, "post", "/applications/{application_id}/compliance-decision", "decide_compliance_referral",
         "Decide a match referred to Compliance (change)",
         "Decide whether the person of an application is the person on the watchlist, when the latest saved file refers the application to "
         "Compliance (recommendation refer_to_compliance). This is a change and needs the name of the person who decides: the Head of "
         "Compliance, under MTB-AUTH-08, and not the person who wrote the file (MTB-AUTH-10). same_person declines the application. "
         "not_the_same_person leaves its status as it is, and the onboarding officer then decides it with decide_onboarding_application. The "
         "decision holds for the watchlist entries the file names, given in entry_ids. Nothing is sent, and the applicant is told nothing "
         "about the reason. Refused with 404 for an unknown application, with 422 for a reason with no visible character, and with 409, "
         "and nothing changes, when the application is already "
         "approved or declined; when the file has no such version, or a later one is on file; when the file does not recommend "
         "refer_to_compliance; when Compliance already decided the entries it names; when the records match an entry the file does not name "
         "and the decision is not_the_same_person; and when the person is not on the register, is not the Head of Compliance or wrote the file.")
    def decide_compliance_referral(body: ComplianceDecision, application_id: str = Path(..., description="Application id, for example ONB-1003.")):
        data = st.data
        a = data["onb_applications"].get(application_id)
        if not a:
            raise not_found("application", application_id, "Use list_onboarding_applications to find ids.")
        with st.lock:
            if a["status"] in ("approved", "declined"):
                raise conflict(f"Application {application_id} is already {a['status']}. Nothing was changed.")
            file = draft_named(a, "files", body.draft_version, f"file on application {application_id}")
            latest = a["files"][-1]["version"]
            if latest != body.draft_version:
                raise conflict(f"Version {latest} of the file on {application_id} is the latest, and only the latest is decided. Nothing was changed.")
            if file["recommendation"] != "refer_to_compliance":
                raise conflict(f"Version {latest} of the file on {application_id} recommends {file['recommendation']}, not refer_to_compliance: "
                               "nothing is referred to Compliance. Nothing was changed.")
            named, before = file_entries(data, file), a.get("compliance_decisions", [])
            if before and not named - decided_entries(a):
                raise conflict(f"Compliance already decided the match on {application_id}: {before[-1]['decision']}, by {before[-1]['decided_by']} on "
                               f"{before[-1]['decided_on']}. Nothing was changed.")
            missed = [e for e in application_matches(data, a) if e not in named | decided_entries(a)]
            if missed and body.decision == "not_the_same_person":
                raise conflict(f"The records of {application_id} also match {', '.join(missed)}, which the file does not name. Save a file that names "
                               "it first. Nothing was changed.")
            person = require(data, body.decided_by, RULE, drafted_by=file["drafted_by"])
            record = {"decision": body.decision, "reason": body.reason, "entry_ids": sorted(named), "draft_version": latest,
                      **signed(st, person, "decided", RULE)}
            a.setdefault("compliance_decisions", []).append(record)
            if body.decision == "same_person":
                a["status"] = "declined"
                a["decision"] = {"decision": "decline", "decided_by": person["name"], "note": f"Decided by Compliance under {RULE}.",
                                 "message_to_applicant": "", "decided_at": now_iso(), "file_version": latest}
            st.save()
        return {"applied": True, "kind": "change", "application_id": application_id, "status": a["status"], "compliance_decision": record,
                "sentence": (f"{application_id} is declined. Say nothing to the applicant about the reason." if body.decision == "same_person" else
                             f"{application_id} is not the person on the watchlist. The onboarding officer decides the application.")}

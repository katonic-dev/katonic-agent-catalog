"""Cases, the release part: the text of the records marked for release on an information request, read for redaction,
added to the cases app.

For an information request the system gives, in one read, each record the information officer marked for release with
its title and text as held and the notes the authority holds on parts of it (a commercial note, a safety note); the
exemptions a part of a record may be redacted under (EX-1, EX-2, EX-8); and every resident and member of staff of the
registry named in the texts, each with whether EX-1 protects them: a living resident who is not the requester and whose
consent is not recorded. Members of staff named in their role are not protected. What it cannot do is read the texts for
the passages to redact. Nothing here redacts, releases or refuses a record.
"""

from __future__ import annotations

from ..common import Ctx
from ..seed_cases_release import PART_EXEMPTIONS
from ..seed_common import long_date
from ..seed_registry import name_of, staff_of
from .case_files import case_file_operations, draft_body, drafts_left_out

FIELD = "redaction_drafts"
STANDINGS = ("to redact", "nothing to redact")
PROPOSALS = ("for the information officer, passages are marked under a qualified exemption: a public interest test is "
             "needed before release",
             "for the information officer, passages are marked for redaction: check each before release",
             "for the information officer, nothing is marked: the records can be released as they are")

RedactionDraft = draft_body(
    "RedactionProposalDraft",
    part_words="one row for each passage marked, then one row for each record with nothing marked, each naming the record.",
    standings=STANDINGS, proposals=PROPOSALS,
    proposal_rule=("The first that applies: a passage marked under a qualified exemption (EX-2); any passage marked; "
                   "otherwise nothing is marked."))


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def lookup(ident: str):
        ident = ident.upper()
        return d().get("cs_release_texts", {}).get("RLS-" + ident[4:]) if ident.startswith("FOI-") else None

    def person(p: dict, kind: str, requester_id: str | None, where: list) -> dict:
        if kind == "staff":
            protected = False
            why = f"{p['id']} {p['name']}, {p['role']}, is named in that role: EX-1 does not protect a member of staff in role."
        elif p["id"] == requester_id:
            protected = False
            why = f"{p['id']} {p['name']} is the requester: EX-1 does not protect the requester's own information."
        elif p.get("date_of_death"):
            protected = False
            why = (f"{p['id']} {p['name']} died on {long_date(p['date_of_death'])}: EX-1 protects a living person, so it "
                   "does not apply.")
        else:
            protected = True
            why = (f"{p['id']} {p['name']} is a living resident, not the requester, and no consent or authority to act "
                   "is recorded: EX-1 protects them.")
        return {"id": p["id"], "name": p["name"], "kind": kind, "role": p.get("role"), "named_in": where,
                "is_requester": p["id"] == requester_id, "date_of_death": p.get("date_of_death"),
                "consent_recorded": False, "protected_by_ex1": protected, "sentence": why}

    def whole(r: dict) -> dict:
        data = d()
        req = data.get("cs_information_requests", {}).get(r["id"], {})
        held = data.get("cs_records_held", {})
        requester_id = (req.get("requester") or {}).get("resident_id")
        records = [{**x, "title": held.get(x["record_id"], {}).get("title")} for x in r["records"]]
        people = []
        for kind, table in (("resident", "rg_residents"), ("staff", "rg_staff")):
            for p in data.get(table, {}).values():
                where = [x["record_id"] for x in records if p["name"] in x["text"]]
                if where:
                    people.append(person(p, kind, requester_id, where))
        exemptions = [{"id": e, "title": data["cs_exemptions"][e]["title"], "exemption": data["cs_exemptions"][e]["exemption"],
                       "qualified": data["cs_exemptions"][e]["qualified"]} for e in PART_EXEMPTIONS]
        protected = [p for p in people if p["protected_by_ex1"]]
        marker = staff_of(data, records[0]["marked_by"]) or {}
        requester = (f"{requester_id} {name_of(data, requester_id)}" if requester_id
                     else (req.get("requester") or {}).get("description"))
        return {**drafts_left_out(r, FIELD, "redaction proposals"),
                "records": records, "requester": req.get("requester"), "request_text": req.get("text"),
                "part_exemptions": exemptions, "people_named": people,
                "added_by_the_authority": {
                    "case_line": (f"{r['id']}, from {requester}: {req.get('text')}"),
                    "for_whom": "the information officer",
                    "sentence": (f"{len(records)} record{'s' if len(records) != 1 else ''} marked for release by "
                                 f"{marker.get('id')} {marker.get('name')}: {', '.join(x['record_id'] for x in records)}. "
                                 f"{len(people)} {'person' if len(people) == 1 else 'people'} of the registry named, {len(protected)} "
                                 f"protected by EX-1"
                                 + (f": {', '.join(p['id'] + ' ' + p['name'] for p in protected)}." if protected else ".")),
                }}

    case_file_operations(
        app, st, base="/release-texts", param="request_id", example="FOI-6301", noun="information request",
        system="case system", lookup=lookup, whole=whole, field=FIELD, body=RedactionDraft,
        read_op="get_release_texts", read_summary="Get the records marked for release on an information request, for redaction",
        read_description=(
            "Read the records an information officer marked for release on one information request, in one call, to "
            "propose the passages to redact. The request's text and requester; records, each with its id, title, when "
            "and by whom it was marked, its text as held and the notes the authority holds on parts of it (a commercial "
            "note under EX-2, a safety note under EX-8); part_exemptions, the exemptions a part of a record may be "
            "redacted under (EX-1 personal information, EX-2 commercial confidence, EX-8 health and safety) with their "
            "words; and people_named, every resident and member of staff of the registry named in the texts, each with "
            "the records that name them and whether EX-1 protects them (a living resident who is not the requester, with "
            "no consent recorded) and a sentence that says why. Then, under added_by_the_authority: case_line, for_whom "
            "and a sentence. The system does not read the texts for passages. The read redacts, releases and refuses "
            "nothing. Saved proposals are not part of this read: drafts_on_file only counts them. A request with no "
            "record marked for release, or an id the system does not hold, answers 404 with the id written out."),
        list_op="list_redaction_proposals", list_summary="List the redaction proposals saved on an information request",
        save_op="save_redaction_proposal",
        save_summary="Save the passages proposed for redaction on an information request, for the information officer (draft)",
        save_description=(
            "Save the redaction proposal of one information request: one row for each passage marked, with the record, "
            "the passage and the whole sentence that holds it, the exemption as the source and the standing to redact, "
            "then one row for each record with nothing marked, standing nothing to redact; then the proposal (for the "
            "information officer: passages are marked under a qualified exemption, a public interest test is needed "
            "before release; passages are marked for redaction, check each before release; or nothing is marked, the "
            "records can be released as they are) and an optional summary. This is a draft: stored with who wrote it, a "
            "time and a version number, with earlier versions kept. It changes nothing else: no record is redacted, "
            "released or refused, and the request stays open. Refused with 422, and nothing saved, when a standing or "
            "the proposal is not one of the words above or no row is sent. An id the system does not hold answers 404 "
            "and nothing is saved."),
        draft_noun="redaction proposal", unchanged="The request and its records are unchanged.")

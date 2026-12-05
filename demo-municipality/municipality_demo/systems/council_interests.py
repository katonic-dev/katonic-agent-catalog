"""Council, part 4: the agenda of a meeting to come read against the register of members' interests, and the interest
check drafts saved on it. Registered on the council app by council.build.

For an agenda the system gives the meeting, then for each item every register entry of a member who sits on the committee
that names a business or a premises the item concerns (a possible interest), or a district the item covers (in the area),
or that no entry touches the item; and each member who sits on the committee with no register entry. It lists and makes
no finding about any member. Nothing here tells a member to leave the meeting.
"""

from __future__ import annotations

from ..common import Ctx
from ..seed_common import long_date
from ..seed_registry import business_of, premises_of
from .case_files import case_file_operations, draft_body, drafts_left_out, part

FIELD = "check_drafts"
STANDINGS = ("on file", "none found", "possible interest", "in the area", "not on the register")
PROPOSALS = ("for the monitoring officer, members sit on the committee with no register entry: obtain them before the "
             "meeting",
             "for the monitoring officer, possible interests are listed: check each with the member before the meeting",
             "for the monitoring officer, interests in the area are listed: check whether any is close enough to matter",
             "for the monitoring officer, no registered interest touches the agenda: nothing to raise before the meeting")

CheckDraft = draft_body(
    "InterestAgendaCheckDraft",
    part_words="The meeting; then for each item, each possible interest or the item with none found; then each member "
               "with no register entry.",
    standings=STANDINGS, proposals=PROPOSALS,
    proposal_rule=("The first that applies: a member not on the register; a possible interest; an interest in the area; "
                   "otherwise nothing to raise."))


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def lookup(ident: str):
        return st.data.get("cn_agendas", {}).get(ident.strip().upper())

    def named_business(bid):
        b = business_of(st.data, bid) or {}
        return f"{bid} {b['trading_name']}" if b.get("trading_name") else bid

    def named_premises(pid):
        p = premises_of(st.data, pid) or {}
        return f"{pid} {p['address']}" if p.get("address") else pid

    def whole(a: dict) -> dict:
        register_ = [r for r in st.data.get("cn_member_interests", {}).values() if r["member"] in a["members"]]
        on_register = {r["member"] for r in register_}
        parts = [part("The meeting", (f"The {a['committee']}, {long_date(a['meeting_date'])}. Members: "
                                      f"{', '.join(a['members'])}."), a["id"], "on file")]
        for item in a["items"]:
            name = f"Item {item['number']}, {item['title']}"
            found = []
            for r in register_:
                if r["business_id"] and r["business_id"] in item["businesses"]:
                    found.append((r, f"{r['kind']} of {named_business(r['business_id'])}, which the item concerns",
                                  "possible interest"))
                elif r["premises_id"] and r["premises_id"] in item["premises"]:
                    found.append((r, f"{r['kind']}, {named_premises(r['premises_id'])}, which the item concerns",
                                  "possible interest"))
                elif r["district"] and r["district"] in item["districts"]:
                    found.append((r, f"{r['kind']} in {r['district']}, the district the item covers", "in the area"))
            for r, what, standing in found:
                parts.append(part(name, (f"{r['member']}: {what}. Registered on {long_date(r['registered_on'])}. No "
                                         "finding is made."), r["id"], standing))
            if not found:
                parts.append(part(name, ("No register entry of a member who sits on the committee names a business, a "
                                         "premises or a district the item concerns."), a["id"], "none found"))
        for m in a["members"]:
            if m not in on_register:
                parts.append(part(f"Member: {m}", (f"{m} sits on the committee and has no entry in the register of "
                                                   "members' interests."), "-", "not on the register"))
        settle = [x for x in parts if x["standing"] in ("not on the register", "possible interest", "in the area")]
        return {"id": a["id"], "committee": a["committee"], "meeting_date": a["meeting_date"],
                "drafts_on_file": drafts_left_out(a, FIELD, "check drafts")["drafts_on_file"],
                "added_by_the_authority": {
                    "case_line": f"{a['id']}, the agenda of the {a['committee']} on {long_date(a['meeting_date'])}.",
                    "for_whom": "the monitoring officer",
                    "parts": parts,
                    "sentence": (f"{len(parts)} parts, {len(settle)} to check." if settle else
                                 f"{len(parts)} parts, nothing to check."),
                }}

    case_file_operations(
        app, st, base="/agendas", param="agenda_id", example="AGD-4701", noun="agenda", system="council system",
        lookup=lookup, whole=whole, field=FIELD, body=CheckDraft,
        read_op="get_agenda_interest_check", read_summary="Get one agenda read against the register of members' interests",
        read_description=(
            "Read the agenda of one meeting to come, whole, in one call, against the register of members' interests of "
            "the members who sit on the committee. Under added_by_the_authority: case_line; for_whom; parts, each with "
            "part, sentence, source and standing (on file, none found, possible interest, in the area, not on the "
            "register): the meeting with its members; for each item, each register entry that names a business or a "
            "premises the item concerns (possible interest) or a district the item covers (in the area), or the item with "
            "none found; then each member with no register entry. Then a sentence. The read makes no finding about any "
            "member. Saved check drafts are not part of this read: drafts_on_file only counts them. An agenda the system "
            "does not hold answers 404 with the id written out."),
        list_op="list_agenda_interest_checks", list_summary="List the interest check drafts saved on an agenda",
        save_op="save_agenda_interest_check",
        save_summary="Save the interest check of an agenda for the monitoring officer (draft)",
        save_description=(
            "Save the interest check of one agenda: one row for each part, each with what the records show, the source "
            "and the standing (on file, none found, possible interest, in the area, not on the register), then the "
            "proposal (for the monitoring officer: members sit on the committee with no register entry, obtain them "
            "before the meeting; possible interests are listed, check each with the member before the meeting; interests "
            "in the area are listed, check whether any is close enough to matter; or no registered interest touches the "
            "agenda, nothing to raise before the meeting) and an optional summary. This is a draft: stored with who wrote "
            "it, a time and a version number, with earlier versions kept. It makes no finding and tells no member "
            "anything. Refused with 422, and nothing saved, when a standing or the proposal is not one of the words above "
            "or no row is sent. An agenda the system does not hold answers 404 and nothing is saved."),
        draft_noun="check draft", unchanged="No finding is made about any member and the agenda is unchanged.")

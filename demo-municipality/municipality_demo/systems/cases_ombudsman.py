"""Cases, the ombudsman's enquiries: an enquiry about a complaint that has been through both stages, read as the parts of
the response pack, and the pack drafts saved on it. Registered on the cases app by cases.build.

For an enquiry the system gives the enquiry with the date the response is due, each stage of the complaint with the
working days it took against the complaint rules (CH-1 and CH-2), the chronology of the complaint's file in date order,
and the index of the documents the ombudsman asks for, each held or not held. A reply dated before the request it answers
is set apart, and neither date is chosen. An officer is named by role only and the resident not at all. Nothing here
sends a pack, answers the ombudsman or offers a remedy.
"""

from __future__ import annotations

from ..common import Ctx
from ..seed_cases_complaints import STAGE_1_DAYS, STAGE_2_DAYS
from ..seed_common import long_date, working_days_after
from .case_files import case_file_operations, draft_body, drafts_left_out, part
from .review_shared import plural

FIELD = "pack_drafts"
STANDINGS = ("on file", "on time", "late", "held", "not held", "records disagree")
PROPOSALS = ("for the complaints manager, the records disagree: settle them before the pack goes to the ombudsman",
             "for the complaints manager, documents the ombudsman asks for are not held: find them or say why before the "
             "pack goes",
             "for the complaints manager, a stage was answered outside the complaint rules' time: the covering letter "
             "should say so",
             "for the complaints manager, the pack is ready to check before it goes to the ombudsman")

PackDraft = draft_body(
    "OmbudsmanResponsePackDraft",
    part_words="The enquiry; Stage 1 (CH-1); Stage 2 (CH-2); Chronology 1, 2 and on; Document asked for 1, 2 and on.",
    standings=STANDINGS, proposals=PROPOSALS,
    proposal_rule=("The first that applies: the records disagree (any part is records disagree); documents not held (any "
                   "part is not held); a stage answered late (any part is late); otherwise ready to check."))


def _stage(name, rule, limit, asked, answered, asked_words):
    if answered["on"] < asked["on"]:
        return part(name, (f"The {answered['kind']} is dated {long_date(answered['on'])}, before {asked_words} on "
                           f"{long_date(asked['on'])}. Neither date is chosen, and the working days are not counted."),
                    f"{asked['document']}, {answered['document']}", "records disagree")
    days = working_days_after(asked["on"], answered["on"])
    late = days > limit
    return part(name, (f"{asked_words[0].upper()}{asked_words[1:]} on {long_date(asked['on'])}, the {answered['kind']} on "
                       f"{long_date(answered['on'])}: {plural(days, 'working day')}, "
                       f"{'over' if late else 'within'} the {limit} of {rule}."),
                rule, "late" if late else "on time")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def lookup(ident: str):
        return st.data.get("cs_ombudsman_enquiries", {}).get(ident.strip().upper())

    def whole(e: dict) -> dict:
        f = e["complaint"]
        by_kind = {ev["kind"]: ev for ev in f["events"]}
        docs = {d["id"]: d for d in f["documents"]}
        article = "an" if f["service_group"][0] in "AEIOU" else "a"
        parts = [part("The enquiry", (f"{e['id']} from the ombudsman, received on {long_date(e['received_on'])}, about "
                                      f"{f['id']}, {article} {f['service_group']} complaint: {f['about']} The "
                                      "response is due by "
                                      f"{long_date(e['respond_by'])}."), e["id"], "on file"),
                 _stage("Stage 1 (CH-1)", "CH-1", STAGE_1_DAYS, by_kind["complaint received"], by_kind["stage 1 reply"],
                        "the complaint received"),
                 _stage("Stage 2 (CH-2)", "CH-2", STAGE_2_DAYS, by_kind["escalated"], by_kind["stage 2 reply"],
                        "the request to go to stage 2")]
        for n, ev in enumerate(f["events"], start=1):
            parts.append(part(f"Chronology {n}", f"{long_date(ev['on'])}: {ev['what']}", ev["document"] or "-",
                              "on file"))
        for n, ask in enumerate(e["asks_for"], start=1):
            name = f"Document asked for {n}"
            if ask["document"] == "chronology":
                parts.append(part(name, f"{ask['item'][0].upper()}{ask['item'][1:]}: the chronology above, from the "
                                        "file's dated events.", f["id"], "on file"))
            elif ask["document"] in docs:
                d = docs[ask["document"]]
                parts.append(part(name, f"{ask['item'][0].upper()}{ask['item'][1:]}: held as {d['id']}, {d['title']}, "
                                        f"dated {long_date(d['dated'])}.", d["id"], "held"))
            else:
                parts.append(part(name, f"{ask['item'][0].upper()}{ask['item'][1:]}: not held on the file.", "-",
                                  "not held"))
        settle = [p for p in parts if p["standing"] in ("records disagree", "not held", "late")]
        return {"id": e["id"], "received_on": e["received_on"], "respond_by": e["respond_by"],
                "drafts_on_file": drafts_left_out(e, FIELD, "pack drafts")["drafts_on_file"],
                "added_by_the_authority": {
                    "case_line": (f"{e['id']}, the ombudsman's enquiry about complaint {f['id']}, the response due by "
                                  f"{long_date(e['respond_by'])}."),
                    "for_whom": "the complaints manager",
                    "parts": parts,
                    "sentence": (f"{len(parts)} parts, {len(settle)} to settle first." if settle else
                                 f"{len(parts)} parts, nothing to settle."),
                }}

    case_file_operations(
        app, st, base="/ombudsman-enquiries", param="enquiry_id", example="OEQ-8101", noun="ombudsman enquiry",
        system="case system", lookup=lookup, whole=whole, field=FIELD, body=PackDraft,
        read_op="get_ombudsman_enquiry_pack", read_summary="Get one ombudsman enquiry as the parts of the response pack",
        read_description=(
            "Read one enquiry from the ombudsman about a complaint that has been through both stages, whole, in one call, "
            "as the parts of the response pack. An officer is named by role only and the resident not at all. Under "
            "added_by_the_authority: case_line; for_whom; parts, each with part, sentence, source and standing (on file, "
            "on time, late, held, not held, records disagree): the enquiry with the date the response is due; stage 1 "
            "(CH-1, 10 working days) and stage 2 (CH-2, 20 working days), each with the working days it took, or records "
            "disagree where the reply is dated before the request it answers; the chronology, one part for each dated "
            "event of the complaint's file in date order; and one part for each document the ombudsman asks for, held "
            "(with its number D1, D2 and on within the file) or not held. Then a sentence. The read sends nothing. Saved "
            "pack drafts are not part of this read: drafts_on_file only counts them. An enquiry the system does not hold "
            "answers 404 with the id written out."),
        list_op="list_ombudsman_pack_drafts", list_summary="List the response pack drafts saved on an ombudsman enquiry",
        save_op="save_ombudsman_pack_draft",
        save_summary="Save the response pack of an ombudsman enquiry for the complaints manager (draft)",
        save_description=(
            "Save the response pack of one enquiry: one row for each part, each with what the records show, the source "
            "and the standing (on file, on time, late, held, not held, records disagree), then the proposal (for the "
            "complaints manager: the records disagree, settle them before the pack goes to the ombudsman; documents the "
            "ombudsman asks for are not held, find them or say why before the pack goes; a stage was answered outside the "
            "complaint rules' time, the covering letter should say so; or the pack is ready to check before it goes to "
            "the ombudsman) and an optional summary. This is a draft: stored with who wrote it, a time and a version "
            "number, with earlier versions kept. It sends nothing to the ombudsman and offers no remedy. Refused with "
            "422, and nothing saved, when a standing or the proposal is not one of the words above or no row is sent. An "
            "enquiry the system does not hold answers 404 and nothing is saved."),
        draft_noun="pack draft", unchanged="Nothing is sent to the ombudsman and no complaint is changed.")

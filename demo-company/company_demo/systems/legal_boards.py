"""Legal, Board Resolution Preparation, registered on the legal app: one whole-case read that works out every rule
(rule_measures in the order of the table, then proposal_the_rules_give), a listing of the drafts saved and one save of a
draft. Nothing here passes, signs or files a resolution."""

from __future__ import annotations

from datetime import date

from fastapi import Path, Query
from pydantic import Field

from ..common import Ctx, reg
from .legal_shared import (ENTITY_NAMES, ROW_COLUMNS, RULES_HOLD_NOTHING, ahead, ahead_words, any_word, draft_model,
                           drafts_listing, first_that_applies, held_record, join, long_date, measure, money, named,
                           not_held, plural, plus, read_answer, save_draft, standings_sentence, upper, written_out)

SILENT = RULES_HOLD_NOTHING

BD_MARKS = ["listed", "board", "delegated", "drafted", "not needed", "named", "nothing found", "control point",
            "not recorded", "rules silent"]
BD_PROPOSALS = ["for the general counsel, the delegation does not cover it", "back to the requester, information missing",
                "for the general counsel, a control point first", "for the general counsel, a resolution to put to the board",
                "for the general counsel, no resolution needed, the decision is delegated"]
BD_KINDS = ("lease", "bank account", "borrowing", "director appointment", "property sale")
BD_LIMITS = {"lease": (500000.00, "a lease with a total rent", "managing director"),
             "borrowing": (1000000.00, "borrowing", "EMP-3001")}
BD_ARTICLE = {"lease": "A lease", "bank account": "A bank account", "borrowing": "Borrowing",
              "director appointment": "The appointment of a director", "property sale": "The sale of property"}


def board_of(d: dict, entity: str) -> dict:
    return d.get("lg_boards", {}).get(f"BOARD-{entity}") or {"directors": [], "interests": [], "chair_id": None}


def md_of(d: dict, entity: str) -> str | None:
    for e in board_of(d, entity)["directors"]:
        if e not in ("EMP-3060", "EMP-3001"):
            return e
    return None


def bd_check(d: dict, r: dict) -> dict:
    ent = r["entity_id"]
    ent_words = f"{ENTITY_NAMES.get(ent, ent)} ({ent})"
    board = board_of(d, ent)
    rows = []
    kind = r["kind"]
    asked = (f"requested by {named(d, r['requested_by'])}, on {long_date(r['received_on'])}: {r['decision']}.")
    authority = None
    if kind not in BD_KINDS:
        rows.append(measure("Decision", "BD-1, BD-7", "rules silent", f"A {kind} for {ent_words}, {asked} A kind outside "
                            f"BD-1; {SILENT} (BD-7).", "the request"))
        for item, words in (("Authority", "The delegation names no one for a kind outside BD-1."),
                            ("Draft resolution", "The company has no resolution form for a kind outside BD-1."),
                            ("Signers", "No signer is named for a kind outside BD-1.")):
            rows.append(measure(item, "BD-7", "rules silent", words, "the delegation of authority"))
    else:
        rows.append(measure("Decision", "BD-1", "listed", f"{BD_ARTICLE[kind]} for {ent_words}, {asked}", "the request"))
        limit = BD_LIMITS.get(kind)
        if limit and r.get("value") is None:
            cap, what, who = limit
            whom = "the entity's managing director" if who == "managing director" else "the chief financial officer"
            rows.append(measure("Authority", "BD-3, BD-6", "not recorded", f"The request gives no value; {what} up to and "
                                f"including {money(cap)} is delegated to {whom} and above it reserved to the board, so "
                                "it cannot be told which (BD-6).", "the delegation of authority"))
            rows.append(measure("Draft resolution", "BD-6", "not recorded", "No resolution is drafted until the value is "
                                "given.", "the delegation of authority"))
            rows.append(measure("Signers", "BD-6", "not recorded", "No signer is named until the value is given.",
                                "the delegation of authority"))
        elif limit and r["value"] <= limit[0]:
            cap, what, who = limit
            holder = md_of(d, ent) if who == "managing director" else who
            edge = ", exactly the limit" if r["value"] == cap else ""
            authority = holder
            rows.append(measure("Authority", "BD-3", "delegated", f"Delegated to {named(d, holder)}: {what} of "
                                f"{money(r['value'])}{edge}, up to and including {money(cap)}; no board resolution is "
                                "needed.", "the delegation of authority", decided_by=holder))
            rows.append(measure("Draft resolution", "BD-3", "not needed", "No resolution: the decision is delegated.",
                                "the delegation of authority"))
            rows.append(measure("Signers", "BD-3", "not needed", f"No board signature: {named(d, holder)} decides under "
                                "the delegation.", "the delegation of authority"))
        else:
            why = (f"{limit[1]} of {money(r['value'])}, above {money(limit[0])}" if limit else
                   f"{BD_ARTICLE[kind][0].lower() + BD_ARTICLE[kind][1:]} is always reserved to the board")
            rows.append(measure("Authority", "BD-2", "board", f"Reserved to the board of {ent_words}: {why}.",
                                "the delegation of authority"))
            words = f"RESOLVED that the company {r['decision']}."
            rows.append(measure("Draft resolution", "BD-4, BD-8", "drafted", f"Written resolution of the board of "
                                f"{ent_words}: \"{words}\"", "the company's resolution form", resolution=words))
            signers = [named(d, e) + (" (chair)" if e == board.get("chair_id") else "") for e in board["directors"]]
            rows.append(measure("Signers", "BD-4", "named", f"Every director of the board of {ent_words}: "
                                f"{'; '.join(signers)}.", "the board", directors=board["directors"]))
    hits = [i for i in board["interests"] if r.get("party") and i["party"] in r["party"]]
    for i in hits:
        rows.append(measure("Interested director", "BD-5", "control point",
                            f"{named(d, i['director_id'])}, a director of the board of {ent_words}, declared on "
                            f"{long_date(i['declared_on'])} an interest in {i['party']}: {i['interest']}. The general "
                            "counsel decides how the board deals with it. The row names the record and no motive.",
                            "the register of interests", director_id=i["director_id"]))
    if not hits:
        rows.append(measure("Interested director", "BD-5", "nothing found", f"No director of the board of {ent_words} "
                            f"has declared an interest in {r.get('party') or 'a party to the decision'}.",
                            "the register of interests"))
    proposal = first_that_applies([x["standing"] for x in rows],
                                  [(("rules silent",), BD_PROPOSALS[0]), (("not recorded",), BD_PROPOSALS[1]),
                                   (("control point",), BD_PROPOSALS[2]), (("board",), BD_PROPOSALS[3])], BD_PROPOSALS[4])
    return {"rows": rows, "proposal": proposal, "decided_by": authority}


ResolutionDraft = draft_model("BoardResolutionDraft", ROW_COLUMNS, BD_MARKS, BD_PROPOSALS)


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return ctx.settings.company_today

    def held(record_set, ident, kind, hint):
        return held_record(d(), record_set, ident, kind, hint)

    def written(added: dict, **dates) -> dict:
        return written_out(added, **dates)

    bdr_p = Path(..., description="The decision request's id, for example BDR-5301.")

    def decision_of(ident):
        return held("lg_decision_requests", ident, "decision request", "Decision requests are BDR-5301 to BDR-5398.")

    @reg(app, "get", "/decision-requests", "list_decision_requests", "List the decisions requested of the boards",
         "List the decisions requested, each with the entity, who asked and when, the kind, the decision, the party and "
         "the value. It reads only.")
    def list_decision_requests():
        items = list(d().get("lg_decision_requests", {}).values())
        return {"count": len(items), "items": items, "sentence": f"Found {plural(len(items), 'decision request')}."}

    @reg(app, "get", "/board-resolution-preparations/{request_id}", "get_board_resolution_preparation",
         "Get a decision request with the delegation of authority worked out",
         "Read one decision requested, whole, in one call: the entity, who asked and when, the kind, the decision in the "
         "request's words, the party and the value; the board of the entity with its chair, its directors and their "
         "declared interests. Then under added_by_the_company: rule_measures in the order of the table (Decision; "
         "Authority; Draft resolution; Signers; Interested director, one row for each director with a declared interest "
         "in the party, or one row nothing found), each with a standing in the words of the marks (listed, board, "
         "delegated, drafted, not needed, named, nothing found, control point, not recorded, rules silent), "
         "standings_sentence and proposal_the_rules_give. A value exactly on a delegated limit is delegated. A request "
         "not held answers 404. It passes, signs and files nothing.")
    def get_board_resolution_preparation(request_id: str = bdr_p):
        r = decision_of(request_id)
        b = bd_check(d(), r)
        board = board_of(d(), r["entity_id"])
        return read_answer(r, {"check_drafts": "board resolution drafts"},
                           written({"rule_measures": b["rows"], "proposal_the_rules_give": b["proposal"]},
                                   received=r["received_on"]),
                           entity=named(d(), r["entity_id"]), requested_by_name=named(d(), r["requested_by"]),
                           board={"chair": named(d(), board.get("chair_id")),
                                  "directors": [named(d(), e) for e in board["directors"]],
                                  "interests": board["interests"]})

    @reg(app, "get", "/board-resolution-preparations/{request_id}/reviews", "list_board_resolution_drafts",
         "List the board resolution drafts saved on a decision request",
         "Read every board resolution draft saved on one decision request, oldest first, with version, author, time, "
         "rows, proposal and summary. With none saved the list is empty and a sentence says so. A request not held "
         "answers 404.")
    def list_board_resolution_drafts(request_id: str = bdr_p):
        r = decision_of(request_id)
        return drafts_listing(r.get("check_drafts", []), r["id"], "board resolution draft")

    @reg(app, "post", "/board-resolution-preparations/{request_id}/reviews", "save_board_resolution_draft",
         "Save a board resolution draft for the general counsel (draft)",
         "Save the preparation of one decision request: the rows in the order of the table, each with the check, what "
         "the records show, the rule and a mark (listed, board, delegated, drafted, not needed, named, nothing found, "
         "control point, not recorded, rules silent), the proposal and an optional summary. A draft kept on the request. "
         "It passes, signs and files nothing. Refused with 422 when a mark or the proposal is not one of the words given; "
         "404 for a request not held.")
    def save_board_resolution_draft(body: ResolutionDraft, request_id: str = bdr_p):
        r = decision_of(request_id)
        return save_draft(st, r, "check_drafts", body, "request_id", r["id"], "Board resolution draft",
                          "Nothing was passed, signed or filed.")

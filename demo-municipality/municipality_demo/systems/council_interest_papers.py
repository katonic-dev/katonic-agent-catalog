"""Council, the papers of an agenda and the register as declared: what a reader needs to check an agenda against the
members' interests, and the look-up the council system works out for it. Registered on the council app by
council_interests.register.

The raw reads serve what a reader needs: an agenda with its items and the list of their papers (and, asked for, the
papers' texts, the register entries of the committee's members as declared and the code of conduct); the text of one
paper; the register entries as declared, by member or by words; and the code of conduct's sections. None of them matches,
judges or marks anything.

One operation is the look-up. Given the parties a reader took off the papers and the register entries that may touch
them, it says for each pair how the two match in the council's index (the same identifier, the same address, the exact
name with another identifier or none, a name alike, or nothing), the district both lie in where the entry is a home,
whether the entry was in force on the day of the meeting, and the code section the kind of interest falls under. It names
no conflict and judges no member.

A saved check is checked here as well: a record it names must be one the system holds for the agenda, and a quote must be
in the text of the record it names.
"""

from __future__ import annotations

import re

from fastapi import Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import long_date
from .given_text import says_something
from .licensing_shared import flat, words

QUOTE_ENDS = " .,;:!?\"'"
PAPER_ID = re.compile(r"\bAGP-\d{4}-\d{1,2}[A-Z]?\b")
ENTRY_ID = re.compile(r"\bMIR-\d{4}\b")
SECTION_ID = re.compile(r"\bCOD-\d\b")
AGENDA_ID = re.compile(r"\bAGD-\d{4}\b")
PLAIN_WORDS = {"the", "a", "an", "of", "and", "ltd", "limited", "club", "society", "trust", "services", "group",
               "association", "collective", "company", "for", "in", "at"}
MATCH_SENTENCE = {
    "identifier": "The party and the entry are the same record in the council's index",
    "address": "The party and the entry are at the same address",
    "exact name": "The party and the entry have the same name and are different records in the council's index",
    "name alike": "The party and the entry have names alike and are different records in the council's index",
    "nothing": "The party and the entry do not match in the council's index",
}


def _plain(text) -> str:
    return " ".join(str(text if text is not None else "").replace("’", "'").replace("‘", "'").split())


def _norm(text) -> str:
    t = re.sub(r"[^a-z0-9 ]", " ", _plain(text).lower())
    t = " ".join(t.split())
    return t[4:] if t.startswith("the ") else t


def quote_is_in(text: str, quote: str) -> bool:
    bare = _plain(quote).strip(QUOTE_ENDS)
    return says_something(bare) and bare in _plain(text)


def papers_of(data: dict, agenda_id: str) -> list[dict]:
    return [p for p in data.get("cn_agenda_papers", {}).values() if p["agenda_id"] == agenda_id]


def entries_of(data: dict, agenda: dict) -> list[dict]:
    """The register entries of the members who sit on the agenda's committee, in the register's order."""
    return [r for r in data.get("cn_member_interests", {}).values() if r["member"] in agenda["members"]]


def declared(data: dict, entry_id: str) -> dict:
    return data.get("cn_declared", {}).get("entries", {}).get(entry_id, {})


def texts_of_agenda(data: dict, agenda: dict) -> dict:
    """The text of every record a check of the agenda may rest on, by id: the agenda, each of its papers, each register
    entry of a member of its committee as declared, and each section of the code of conduct."""
    out = {agenda["id"]: f"The {agenda['committee']}, {long_date(agenda['meeting_date'])}. Members: "
                         f"{', '.join(agenda['members'])}. " + " ".join(i["title"] for i in agenda["items"])}
    for p in papers_of(data, agenda["id"]):
        out[p["id"]] = p["text"]
    for r in entries_of(data, agenda):
        out[r["id"]] = declared(data, r["id"]).get("text", "")
    for s in data.get("cn_code_of_conduct", {}).values():
        out[s["id"]] = s["text"]
    return out


def check_save_faults(data: dict, agenda: dict, rows: list) -> list[str]:
    """The faults of a check sent to be saved: a record the system does not hold for the agenda, a quote not in the text
    of the record it names. A row with no quotes and a source of the agenda alone is as it always was."""
    held = texts_of_agenda(data, agenda)
    faults = []
    for n, row in enumerate(rows, start=1):
        cited = (PAPER_ID.findall(row.source) + ENTRY_ID.findall(row.source) + SECTION_ID.findall(row.source)
                 + AGENDA_ID.findall(row.source))
        faults += [f"row {n} names {i}, which is not a record of {agenda['id']}" for i in cited if i not in held]
        for q in row.quotes:
            sid = q.source.strip().upper()
            if sid not in held:
                faults.append(f"a quote of row {n} names {sid or 'no record'}, which is not a record of {agenda['id']}")
            elif not quote_is_in(held[sid], q.words):
                faults.append(f"a quote of row {n} is not in {sid}")
    return faults


class PairAsked(ForgivingModel):
    item: int = Field(..., ge=1, description="The item's number on the agenda.")
    party: str = Field(..., min_length=1, description="The party as the paper names it, for example Harbour Fresh.")
    paper: str = Field("", description="The paper that names the party, by id, for example AGP-4705-1.")
    entry: str = Field(..., min_length=1, description="The register entry that may touch the party, by id, for example "
                                                      "MIR-4815.")
    interest_in: str = Field("", description="What the entry says the interest is in, in its words, for example "
                                             "Quayside Provisions Ltd.")


class MatchQuestion(ForgivingModel):
    pairs: list[PairAsked] = Field(default_factory=list, description=(
        "Each party a reader took off the papers with a register entry that may touch it. May be empty."))


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    agenda_p = Path(..., description="The agenda's id, for example AGD-4701.")

    def d() -> dict:
        return st.data

    def agenda_or_404(agenda_id: str) -> dict:
        a = d().get("cn_agendas", {}).get(agenda_id.strip().upper())
        if a is None:
            raise not_found("agenda", agenda_id, "The council system holds no agenda with that id. Nothing else was "
                                                 "looked up and nothing was saved.")
        return a

    def paper_out(p: dict, with_text: bool) -> dict:
        out = {k: p[k] for k in ("id", "agenda_id", "item", "kind", "title")}
        return {**out, "text": p["text"]} if with_text else out

    def entry_out(r: dict) -> dict:
        return {"id": r["id"], "member": r["member"], "text": declared(d(), r["id"]).get("text", ""),
                "registered_on": r["registered_on"], "registered_written_out": long_date(r["registered_on"])}

    def sections() -> list[dict]:
        return [dict(s) for s in d().get("cn_code_of_conduct", {}).values()]

    # ------------------------------------------------------------ the raw reads
    @reg(app, "get", "/agendas/{agenda_id}/papers", "get_agenda_papers",
         "Get one agenda with the papers of its items",
         "Read the agenda of one meeting to come: its committee, the meeting date (and written out), the members who sit "
         "on the committee, the items with their numbers and titles, and the list of the items' papers (id, the item's "
         "number, kind: report or appendix, title). With with_text true, each paper's text as well, every register entry "
         "of the committee's members as the member declared it (id, member, the words and the day it was registered), "
         "and the sections of the code of conduct. Nothing is matched, judged or marked here. An agenda the system does "
         "not hold answers 404 with the id written out. It reads only.")
    def get_agenda_papers(agenda_id: str = agenda_p,
                          with_text: bool = Query(False, description="True to have the text of every paper, the register "
                                                                     "entries as declared and the code of conduct. Leave "
                                                                     "false for the lists only.")):
        a = agenda_or_404(agenda_id)
        papers = papers_of(d(), a["id"])
        out = {"id": a["id"], "committee": a["committee"], "meeting_date": a["meeting_date"],
               "meeting_written_out": long_date(a["meeting_date"]), "members": list(a["members"]),
               "items": [{"number": i["number"], "title": i["title"]} for i in a["items"]],
               "papers": [paper_out(p, with_text) for p in papers],
               "sentence": (f"{a['id']}: the {a['committee']}, {long_date(a['meeting_date'])}, {len(a['items'])} items, "
                            f"{len(papers)} papers.")}
        if with_text:
            out["register_entries"] = [entry_out(r) for r in entries_of(d(), a)]
            out["code_of_conduct"] = sections()
        return out

    @reg(app, "get", "/agenda-papers/{paper_id}", "get_agenda_paper", "Get the text of one agenda paper",
         "Read one paper of an agenda item as it was written: its id, the agenda's id, the item's number, its kind "
         "(report or appendix), title and text. A quote is taken from the text. Nothing is matched or marked here. An id "
         "the system does not hold answers 404 with the id written out. It reads only.")
    def get_agenda_paper(paper_id: str = Path(..., description="The paper's id, for example AGP-4705-1.")):
        p = d().get("cn_agenda_papers", {}).get(paper_id.strip().upper())
        if p is None:
            raise not_found("agenda paper", paper_id, "The council system holds no agenda paper with that id. Nothing "
                                                       "else was looked up.")
        return paper_out(p, True)

    @reg(app, "get", "/register-entries", "list_register_entries", "List the register of members' interests as declared",
         "List the entries of the register of members' interests as each member declared them: id, member, the words "
         "and the day each was registered. Filters, both optional: member, and words, matching any word over the "
         "entry's words. With no filter every entry is listed. A search that finds nothing answers 200 with an empty "
         "list and a sentence. It says nothing on whether an entry touches an item. It reads only.")
    def list_register_entries(
            member: str | None = Query(None, description="Only the entries of this member, for example Councillor Lise "
                                                         "Carrow."),
            q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list all.")):
        want = set(words(q or "")) - PLAIN_WORDS
        items = [entry_out(r) for r in d().get("cn_member_interests", {}).values()
                 if (not member or flat(r["member"]) == flat(member) or flat("Councillor " + member) == flat(r["member"]))
                 and (not want or want & set(words(declared(d(), r["id"]).get("text", ""))))]
        return listing(items, sentence=(f"Found {len(items)}." if items else
                                        "The council system holds no register entry that matches."))

    @reg(app, "get", "/code-of-conduct", "get_code_of_conduct", "Get the members' code of conduct",
         "Read the sections of the members' code of conduct as text, each with its id (COD-1 to COD-6): disclosable "
         "pecuniary interests, other registrable interests, gifts and hospitality, a member's home, when an interest is in "
         "force, and advice and the member's decision. It judges no member. It reads only.")
    def get_code_of_conduct():
        return listing(sections())

    # ------------------------------------------------------------ the look-up
    def index_names(ident: str) -> list[str]:
        idx = d().get("cn_interest_index", {})
        for x in idx.get("bodies", []) + idx.get("places", []):
            if x["id"] == ident:
                return list(x["names"])
        return [ident] if ident in idx.get("districts", []) else []

    def place(ident: str) -> dict | None:
        return next((x for x in d().get("cn_interest_index", {}).get("places", []) if x["id"] == ident), None)

    def number(ident: str) -> str | None:
        return next((x["number"] for x in d().get("cn_interest_index", {}).get("bodies", []) if x["id"] == ident), None)

    def described(ident: str | None) -> str:
        if not ident:
            return "not a record of the council's index"
        num = number(ident)
        return f"{ident} {index_names(ident)[0]}" + (f", number {num}" if num else "")

    def alike(a: str, b: str) -> bool:
        return bool((set(_norm(a).split()) - PLAIN_WORDS) & (set(_norm(b).split()) - PLAIN_WORDS))

    @reg(app, "post", "/agendas/{agenda_id}/interest-matches", "work_out_interest_matches",
         "Look up how the parties of an agenda's items and the register entries match (reads only)",
         "Given, for one agenda, each party a reader took off an item's papers (the item's number, the party as the paper "
         "names it and the paper's id) with a register entry that may touch it (the entry's id and what it says the "
         "interest is in), look each pair up in the council's index. For each pair: the party's identifier as the paper "
         "names it, the entry's identifier as the register holds it, how they match (identifier: the same record; "
         "address: the same address; exact name: the same name and different records; name alike: names alike and "
         "different records; nothing), the district both lie in where the entry is a member's home, whether the entry "
         "was in force on the meeting date or ended before it, and the code section the kind of interest falls under. "
         "Every id given that the system does not hold, or that is not a paper of the agenda or an entry of a member of "
         "its committee. Each pair has its sentence. It names no conflict, judges no member and saves nothing. An agenda "
         "the system does not hold answers 404 with the id written out.")
    def work_out_interest_matches(body: MatchQuestion, agenda_id: str = agenda_p):
        a = agenda_or_404(agenda_id)
        papers = {p["id"]: p for p in papers_of(d(), a["id"])}
        entries = {r["id"]: r for r in entries_of(d(), a)}
        held = d().get("cn_declared", {})
        districts = d().get("cn_interest_index", {}).get("districts", [])
        meeting = a["meeting_date"]
        not_held, out = [], []
        for pr in body.pairs:
            pid, eid = pr.paper.strip().upper(), pr.entry.strip().upper()
            paper, entry = papers.get(pid), entries.get(eid)
            if paper is None:
                not_held.append(pid or "no paper")
            if entry is None:
                not_held.append(eid)
            party_id = None
            if paper is not None and paper["item"] == pr.item:
                party_id = next((x["identifier"] for x in paper["parties"]
                                 if _norm(x["name"]) and (_norm(x["name"]) == _norm(pr.party)
                                                          or _norm(x["name"]) in _norm(pr.party)
                                                          or _norm(pr.party) in _norm(x["name"]))), None)
            entry_id = held.get("entries", {}).get(eid, {}).get("identifier") if entry else None
            district = None
            if entry_id in districts:
                party_place = place(party_id) if party_id else None
                if party_id == entry_id or (party_place and party_place["district"] == entry_id):
                    district = entry_id
                match = "nothing"
            elif party_id and entry_id and party_id == entry_id:
                match = "identifier"
            elif place(party_id or "") and place(entry_id or "") and place(party_id)["address"] == place(entry_id)["address"]:
                match = "address"
            elif entry_id and (_norm(pr.party) in {_norm(n) for n in index_names(entry_id)}
                               or (_plain(pr.interest_in) and _norm(pr.party) == _norm(pr.interest_in))):
                match = "exact name"
            elif entry_id and (alike(pr.party, pr.interest_in) or any(alike(pr.party, n) for n in index_names(entry_id))):
                match = "name alike"
            else:
                match = "nothing"
            if entry is None:
                in_force, force = None, f"{eid} is not an entry of a member who sits on the {a['committee']}."
            else:
                ended = held.get("entries", {}).get(eid, {}).get("ended_on")
                in_force = entry["registered_on"] <= meeting and (ended is None or ended >= meeting)
                force = (f"In force on the meeting date, {long_date(meeting)}: registered on "
                         f"{long_date(entry['registered_on'])}." if in_force else
                         f"Ended on {long_date(ended)}, before the meeting on {long_date(meeting)}." if ended else
                         f"Registered on {long_date(entry['registered_on'])}, after the meeting on {long_date(meeting)}.")
            kind = entry["kind"] if entry else None
            sid = held.get("section_of_kind", {}).get(kind) if kind else None
            section = d().get("cn_code_of_conduct", {}).get(sid) if sid else None
            match_said = MATCH_SENTENCE[match] + (f"; both lie in {district}" if district else "") + "."
            if match in ("exact name", "name alike"):
                match_said = (f"{MATCH_SENTENCE[match]}: the paper names {described(party_id)}, the entry is in "
                              f"{described(entry_id)}.")
            out.append({"item": pr.item, "party": _plain(pr.party), "paper": pid, "entry": eid,
                        "member": entry["member"] if entry else None, "interest_in": _plain(pr.interest_in),
                        "party_identifier": party_id, "party_written_out": described(party_id),
                        "entry_identifier": entry_id if entry_id not in districts else None,
                        "entry_written_out": described(entry_id) if entry_id not in districts else
                        (f"a home in {entry_id}" if entry_id else "not held"),
                        "match": match, "district": district, "match_sentence": match_said,
                        "in_force_on_meeting_date": in_force, "in_force_sentence": force,
                        "kind": kind, "code_section": sid, "code_section_title": section["title"] if section else None,
                        "sentence": f"{_plain(pr.party)} and {eid}: {match}. {force}"})
        not_held = list(dict.fromkeys(not_held))
        return {"agenda_id": a["id"], "committee": a["committee"], "meeting_date": meeting,
                "meeting_written_out": long_date(meeting), "pairs": out, "ids_not_held": not_held,
                "sentence": (f"{a['id']}: {len(out)} pair{'' if len(out) == 1 else 's'} looked up."
                             + (f" Not held: {', '.join(not_held)}." if not_held else " Every id given is held."))}

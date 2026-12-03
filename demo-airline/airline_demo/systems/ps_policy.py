"""Passenger, the part of Passenger Policy Q&A: the passenger policy PSP-1 to PSP-30, searched by any word and read one
section at a time. Registered on the passenger app by passenger.build. The same texts are written as documents in
aviation/library/passenger-policy by tools/make_policy_documents.py."""

from __future__ import annotations

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from .shared import plural, words


def _number(section_id: str) -> int:
    return int(section_id.split("-")[1])


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/policy", "search_passenger_policy", "Search the passenger policy",
         "Search the airline's passenger policy, the thirty numbered sections PSP-1 to PSP-30 for passengers. Each section "
         "found comes with its id, its title and its whole text. The words match any word, never all of them, over the id, "
         "the title and the text; with no words every section is listed in order. A search that finds nothing answers 200 "
         "with an empty list and a sentence saying what was looked for. The policy is the only source: where it is silent "
         "the search finds nothing that answers, and where two sections give different figures both are returned as "
         "written, neither corrected. It reads only, and reads no booking, claim or bag.")
    def search_passenger_policy(q: str | None = Query(None, description="Words to look for, for example cabin bag. Any word "
                                                                        "matches. Leave empty to list every section.")):
        want = set(words(q or ""))
        items = [s for s in sorted(d().get("ps_policy", {}).values(), key=lambda s: _number(s["id"]))
                 if not want or want & set(words(" ".join([s["id"], s["title"], s["text"]])))]
        looked = f"any of the words {', '.join(sorted(want))}" if want else "every section"
        return listing(items, sentence=(f"Looked for: {looked}. Found {plural(len(items), 'section')}." if items else
                                        f"Looked for: {looked}. No section of the passenger policy matches."))

    @reg(app, "get", "/policy/{section_id}", "get_policy_section", "Get one section of the passenger policy",
         "Read one section of the passenger policy: its id (PSP-1 to PSP-30), its title and its whole text, as written. An "
         "id the policy does not hold answers 404 with the id written out. It reads only.")
    def get_policy_section(section_id: str = Path(..., description="The section's id, for example PSP-6.")):
        s = d().get("ps_policy", {}).get(section_id.strip().upper())
        if s is None:
            raise not_found("policy section", section_id.strip().upper(),
                            "The passenger policy holds sections PSP-1 to PSP-30 only.")
        return s

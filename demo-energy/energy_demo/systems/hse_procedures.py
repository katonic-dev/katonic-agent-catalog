"""HSE, part 3: the safety procedures SP-1 to SP-24, searched by any word and read one procedure at a time (Safety
Procedures Q&A). Registered on the hse app by hse.build. The same texts are written as documents in energy/library/procedures
by tools/make_procedure_documents.py."""

from __future__ import annotations

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from .shared import plural, words


def _number(procedure_id: str) -> int:
    return int(procedure_id.split("-")[1])


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def held() -> dict:
        return st.data.get("hs_procedures", {})

    @reg(app, "get", "/procedures", "search_safety_procedures", "Search the safety procedures",
         "Search the safety procedures of the Tolland Alpha installation and the Brackwater terminal, the twenty-four numbered "
         "procedures SP-1 to SP-24. Each procedure found comes with its id, its title and its whole text. The words match any "
         "word, never all of them, over the id, the title and the text; with no words every procedure is listed in order. A "
         "search that finds nothing answers 200 with an empty list and a sentence saying what was looked for. The procedures "
         "are the only source: where they are silent the search finds nothing that answers, and where two procedures give "
         "different figures both are returned as written, neither corrected. It reads only, and reads no permit, incident or "
         "record of any person.")
    def search_safety_procedures(q: str | None = Query(None, description="Words to look for, for example muster time. Any "
                                                                         "word matches. Leave empty to list every procedure.")):
        want = set(words(q or ""))
        items = [p for p in sorted(held().values(), key=lambda p: _number(p["id"]))
                 if not want or want & set(words(" ".join([p["id"], p["title"], p["text"]])))]
        looked = f"any of the words {', '.join(sorted(want))}" if want else "every procedure"
        return listing(items, sentence=(f"Looked for: {looked}. Found {plural(len(items), 'procedure')}." if items else
                                        f"Looked for: {looked}. No safety procedure matches."))

    @reg(app, "get", "/procedures/{procedure_id}", "get_safety_procedure", "Get one safety procedure",
         "Read one safety procedure: its id (SP-1 to SP-24), its title and its whole text, as written. An id the procedures "
         "do not hold answers 404 with the id written out. It reads only.")
    def get_safety_procedure(procedure_id: str = Path(..., description="The procedure's id, for example SP-4.")):
        p = held().get(procedure_id.strip().upper())
        if p is None:
            raise not_found("safety procedure", procedure_id.strip().upper(),
                            "The safety procedures are SP-1 to SP-24 only.")
        return p

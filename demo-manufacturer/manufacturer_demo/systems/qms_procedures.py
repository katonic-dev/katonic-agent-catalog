"""QMS, the plant procedures PP-1 to PP-20, searched by any word and read one section at a time (Plant Procedures Q&A).
Registered on the QMS app by qms.build. The same texts are written as documents in manufacturing/library/procedures by
tools/make_procedure_documents.py."""

from __future__ import annotations

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from .checks import plural, words


def _number(section_id: str) -> int:
    return int(section_id.split("-")[1])


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/procedures", "search_plant_procedures", "Search the plant procedures",
         "Search the plant procedures of both plants, the twenty numbered sections PP-1 to PP-20 for everyone who works "
         "there. Each section found comes with its id, its title and its whole text. The words match any word, never all of "
         "them, over the id, the title and the text; with no words every section is listed in order. A search that finds "
         "nothing answers 200 with an empty list and a sentence saying what was looked for. The procedures are the only "
         "source: where they are silent the search finds nothing that answers, and where two sections give different "
         "figures both are returned as written, neither corrected. It reads only, and reads no order, batch, report or "
         "person.")
    def search_plant_procedures(q: str | None = Query(None, description="Words to look for, for example ear defenders. Any "
                                                                        "word matches. Leave empty to list every section.")):
        want = set(words(q or ""))
        items = [s for s in sorted(d().get("qms_procedures", {}).values(), key=lambda s: _number(s["id"]))
                 if not want or want & set(words(" ".join([s["id"], s["title"], s["text"]])))]
        looked = f"any of the words {', '.join(sorted(want))}" if want else "every section"
        return listing(items, sentence=(f"Looked for: {looked}. Found {plural(len(items), 'section')}." if items else
                                        f"Looked for: {looked}. No section of the plant procedures matches."))

    @reg(app, "get", "/procedures/{section_id}", "get_procedure_section", "Get one section of the plant procedures",
         "Read one section of the plant procedures: its id (PP-1 to PP-20), its title and its whole text, as written. An id "
         "the procedures do not hold answers 404 with the id written out. It reads only.")
    def get_procedure_section(section_id: str = Path(..., description="The section's id, for example PP-3.")):
        s = d().get("qms_procedures", {}).get(section_id.strip().upper())
        if s is None:
            raise not_found("procedure section", section_id.strip().upper(),
                            "The plant procedures hold sections PP-1 to PP-20 only.")
        return s

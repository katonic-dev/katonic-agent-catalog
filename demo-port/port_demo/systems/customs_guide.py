"""Customs, part 4: the customer service guide CG-1 to CG-40, searched by any word and read one section at a time (Customer
Shipment Q&A). Registered on the customs app by customs.build. The same texts are written as documents in
logistics/library/guide by tools/make_guide_documents.py."""

from __future__ import annotations

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from .terminal_shared import plural, words


def _number(section_id: str) -> int:
    return int(section_id.split("-")[1])


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/guide", "search_customer_guide", "Search the customer service guide",
         "Search the customer service guide of the operator, the forty numbered sections CG-1 to CG-40 on the terminal, the "
         "free zone warehouse and the freight services. Each section found comes with its id, its title, its whole text and "
         "the terminal's rules it repeats word for word (CG-6 to CG-9 repeat charge rules DD-1 to DD-9), with words_matched, "
         "the number of the words asked that the section holds. The words match any word, never all of them, over the id, "
         "the title and the text; sections holding more of the words come first, then in order of their number. With no words "
         "every section is listed in order. A search that finds nothing answers 200 with an empty list and a sentence saying "
         "what was looked for. The guide is the only source: where it is silent the search finds nothing that answers, and "
         "where two sections give different figures both are returned as written, neither corrected. It reads only, and reads "
         "no declaration, container, charge or shipment.")
    def search_customer_guide(q: str | None = Query(None, description="Words to look for, for example demurrage 40 ft. Any word "
                                                                      "matches. Leave empty to list every section.")):
        want = set(words(q or ""))
        found = []
        for s in sorted(d().get("cu_guide", {}).values(), key=lambda s: _number(s["id"])):
            hits = want & set(words(" ".join([s["id"], s["title"], s["text"]])))
            if not want or hits:
                found.append({**s, "words_matched": len(hits)})
        if want:
            found.sort(key=lambda s: (-s["words_matched"], _number(s["id"])))
        looked = f"any of the words {', '.join(sorted(want))}" if want else "every section"
        return listing(found, sentence=(f"Looked for: {looked}. Found {plural(len(found), 'section')}." if found else
                                        f"Looked for: {looked}. No section of the customer service guide matches."))

    @reg(app, "get", "/guide/{section_id}", "get_guide_section", "Get one section of the customer service guide",
         "Read one section of the customer service guide: its id (CG-1 to CG-40), its title, its whole text as written, and "
         "the terminal's rules it repeats word for word. An id the guide does not hold answers 404 with the id written out. It "
         "reads only.")
    def get_guide_section(section_id: str = Path(..., description="The section's id, for example CG-7.")):
        s = d().get("cu_guide", {}).get(section_id.strip().upper())
        if s is None:
            raise not_found("guide section", section_id.strip().upper(),
                            "The customer service guide holds sections CG-1 to CG-40 only.")
        return s

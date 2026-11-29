"""Cases, part 3: the service guide SG-1 to SG-40, searched by any word and read one section at a time. Registered on the
cases app by cases.build. The same texts are written as documents in government/library/service-guide."""

from __future__ import annotations

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from .licensing_shared import words


def _number(section_id: str) -> int:
    return int(section_id.split("-")[1])


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/guide", "search_service_guide", "Search the service guide",
         "Search the service guide of the city, the forty numbered sections SG-1 to SG-40 about the city's services, fees "
         "and procedures. Each section found comes with its id, its title and its whole text. The words match any word, never "
         "all of them, over the id, the title and the text; with no words every section is listed in order. A search that "
         "finds nothing answers 200 with an empty list and a sentence saying what was looked for. The guide is the only "
         "source: where it is silent the search finds nothing, and where two sections give different figures both are "
         "returned as written, neither corrected. It reads only and reads no case.")
    def search_service_guide(q: str | None = Query(None, description="Words to look for, for example bin collection. Any "
                                                                     "word matches. Leave empty to list every section.")):
        want = set(words(q or ""))
        items = [s for s in sorted(d().get("cs_guide_sections", {}).values(), key=lambda s: _number(s["id"]))
                 if not want or want & set(words(" ".join([s["id"], s["title"], s["text"]])))]
        looked = f"any of the words {', '.join(sorted(want))}" if want else "every section"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)} section{'' if len(items) == 1 else 's'}."
                                        if items else f"Looked for: {looked}. No section of the service guide matches."))

    @reg(app, "get", "/guide/{section_id}", "get_guide_section", "Get one section of the service guide",
         "Read one section of the service guide: its id (SG-1 to SG-40), its title and its whole text, as written. An id the "
         "guide does not hold answers 404 with the id written out. It reads only.")
    def get_guide_section(section_id: str = Path(..., description="The section's id, for example SG-7.")):
        s = d().get("cs_guide_sections", {}).get(section_id.strip().upper())
        if s is None:
            raise not_found("service guide section", section_id, "The service guide holds sections SG-1 to SG-40 only.")
        return s

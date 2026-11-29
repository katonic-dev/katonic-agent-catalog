"""Quality, part 4: the patient and staff guide GS-1 to GS-40, searched by any word and read one section at a time
(Patient and Staff Guide Q&A). Registered on the quality app by quality.build. The same texts are written as documents in
healthcare/library/guide by tools/make_guide_documents.py."""

from __future__ import annotations

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from .flow_shared import plural, words


def _number(section_id: str) -> int:
    return int(section_id.split("-")[1])


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/guide", "search_patient_guide", "Search the patient and staff guide",
         "Search the patient and staff guide of the hospital and clinics, the forty numbered sections GS-1 to GS-40 for "
         "patients, visitors and staff. Each section found comes with its id, its title and its whole text. The words match any "
         "word, never all of them, over the id, the title and the text; with no words every section is listed in order. A "
         "search that finds nothing answers 200 with an empty list and a sentence saying what was looked for. The guide is the "
         "only source: where it is silent the search finds nothing that answers, and where two sections give different figures "
         "both are returned as written, neither corrected. It reads only, and reads no incident, audit, credentialing file or "
         "patient.")
    def search_patient_guide(q: str | None = Query(None, description="Words to look for, for example visiting hours. Any word "
                                                                     "matches. Leave empty to list every section.")):
        want = set(words(q or ""))
        items = [s for s in sorted(d().get("ql_guide", {}).values(), key=lambda s: _number(s["id"]))
                 if not want or want & set(words(" ".join([s["id"], s["title"], s["text"]])))]
        looked = f"any of the words {', '.join(sorted(want))}" if want else "every section"
        return listing(items, sentence=(f"Looked for: {looked}. Found {plural(len(items), 'section')}." if items else
                                        f"Looked for: {looked}. No section of the patient and staff guide matches."))

    @reg(app, "get", "/guide/{section_id}", "get_guide_section", "Get one section of the patient and staff guide",
         "Read one section of the patient and staff guide: its id (GS-1 to GS-40), its title and its whole text, as written. An "
         "id the guide does not hold answers 404 with the id written out. It reads only.")
    def get_guide_section(section_id: str = Path(..., description="The section's id, for example GS-2.")):
        s = d().get("ql_guide", {}).get(section_id.strip().upper())
        if s is None:
            raise not_found("guide section", section_id.strip().upper(),
                            "The patient and staff guide holds sections GS-1 to GS-40 only.")
        return s

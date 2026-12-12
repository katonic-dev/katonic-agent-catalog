"""Records, the library part: the university library's own index of research papers. A paper's record is read as the
library catalogued it, with its abstract where the library holds one; a search reads the index and nothing else; one
read gives a paper with every work the index records as citing it; and an operation counts the citing works by year and,
once a reader has grouped them, by group. Nothing here judges a paper, grades a work or writes any part of a thesis: the
researcher and the supervisor decide what to pursue.
"""

from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_library import GROUPS
from .shared import draft_operations, join, plural, received_only, words

MARKS = ("contribution", "extend", "apply", "test", "dispute", "does not take it up", "not read", "open question",
         "instruction in a text", "count")
PROPOSALS = ("for the researcher, a record to complete", "for the researcher, points to look at",
             "for the researcher, the map ready")
DRAFTS = {"map_drafts": "literature_maps"}
ENTRY_KEYS = ("id", "kind", "title", "authors", "year", "journal", "cites")


class GroupedWork(ForgivingModel):
    work_id: str = Field(..., min_length=1, description="The id of a work the index records as citing the paper, for "
                                                        "example LIB-8102.")
    group: Literal[GROUPS] = Field(..., description="One of: " + ", ".join(GROUPS) + ".")  # type: ignore[valid-type]


class CountBody(ForgivingModel):
    groups: list[GroupedWork] = Field(default_factory=list, description="The group a reader gave each citing work. May "
                                                                        "be empty: the counts by year need none.")


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def index() -> dict:
        return d().get("rc_library_index", {})

    def paper_or_404(ident: str) -> dict:
        p = index().get(ident.strip().upper())
        if p is None:
            raise not_found("paper", ident.strip().upper(),
                            "The library index holds no paper with that id. Nothing else was looked up and nothing was "
                            "saved.")
        return p

    def entry(p: dict) -> dict:
        """An entry as a search lists it: the record without its abstract, and whether the library holds one."""
        return {**{k: p[k] for k in ENTRY_KEYS}, "abstract_held": p["abstract"] is not None}

    def citing(p: dict) -> list:
        return sorted((w for w in index().values() if p["id"] in w["cites"]), key=lambda w: (w["year"], w["id"]))

    @reg(app, "get", "/library/papers/{paper_id}", "get_library_paper", "Get one paper of the library index",
         "Read one paper as the university library catalogued it: id, kind (journal article, conference paper, thesis or "
         "report), title, authors (each with a name and an institution), year, journal, abstract and cites (the ids of the "
         "papers of the index it cites). The abstract is the text the library holds, as it holds it, and is null where the "
         "library holds none. The read gives the count of literature maps saved on the paper, never the maps. The index is "
         "the library's own: nothing here reads the web. An id the index does not hold answers 404 with the id written "
         "out.")
    def get_library_paper(paper_id: str = Path(..., description="The paper's id in the library index, for example LIB-8101.")):
        return received_only(paper_or_404(paper_id), DRAFTS)

    @reg(app, "get", "/library/search", "search_library_index", "Search the library index",
         "Search the university library's index of research papers. Filters, all optional: words over the id, the title, "
         "the abstract, the authors and the journal (any word matches, never all of them); cites, the id of a paper, which "
         "lists only the works the index records as citing it; and year_from, the earliest year. Each entry gives id, kind, "
         "title, authors, year, journal, cites and abstract_held (whether the library holds an abstract), oldest first; "
         "read an abstract with the read of one paper. A search that finds nothing answers 200 with an empty list and a "
         "sentence saying what was looked for. It reads only, and reads the library's index and nothing else.")
    def search_library_index(q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything."),
                             cites: str | None = Query(None, description="Only works the index records as citing this paper, for example LIB-8101."),
                             year_from: int | None = Query(None, description="Only works of this year or later.")):
        want = set(words(q))
        ident = (cites or "").strip().upper()
        found = []
        for p in index().values():
            text = " ".join([p["id"], p["title"], p["abstract"] or "", p["journal"]] + [a["name"] for a in p["authors"]])
            if ident and ident not in p["cites"]:
                continue
            if year_from is not None and p["year"] < year_from:
                continue
            if want and not want & set(words(text)):
                continue
            found.append(p)
        found.sort(key=lambda p: (p["year"], p["id"]))
        looked = "; ".join([f"works citing {ident}"] * bool(ident) + [f"year {year_from} or later"] * (year_from is not None)
                           + [f"any of the words {', '.join(sorted(want))}"] * bool(want)) or "every entry"
        return listing([entry(p) for p in found], sentence=(
            f"Looked for: {looked}. Found {len(found)} in the library index." if found else
            f"Looked for: {looked}. The library index holds no entry that matches."))

    @reg(app, "get", "/library/papers/{paper_id}/citing-works", "get_citing_works",
         "Get one paper with every work the index records as citing it",
         "Read one paper and every work the library index records as citing it, in one call. First the paper as catalogued, "
         "with its abstract (null where the library holds none) and the count of literature maps saved on it. Then "
         "citing_works: each work whole, oldest first, with its abstract as the library holds it (null where it holds "
         "none). The read groups nothing and judges nothing: what each work does with the paper is in its abstract. An id "
         "the index does not hold answers 404 with the id written out.")
    def get_citing_works(paper_id: str = Path(..., description="The paper's id in the library index, for example LIB-8101.")):
        p = paper_or_404(paper_id)
        return {**received_only(p, DRAFTS), "citing_works": [received_only(w, DRAFTS) for w in citing(p)]}

    @reg(app, "post", "/library/papers/{paper_id}/counts", "work_out_citation_counts",
         "Count the works that cite a paper, by year and by group (reads only)",
         "Count the works the library index records as citing one paper. Without groups: how many there are, and how many "
         "in each year, oldest year first, with a sentence. With groups (each a work's id and one of the groups extend, "
         "apply, test, dispute, does not take it up, not read): also how many works are in each group and which, in that "
         "order of groups, with a sentence, and the works no group was given for. works_without_abstract lists the works "
         "the library holds no abstract for. Refused with 422, and nothing counted, when a work is not one the index "
         "records as citing the paper, a work is given twice, or a work the library holds no abstract for is given any "
         "group but not read. It reads only and saves nothing. An id the index does not hold answers 404.")
    def work_out_citation_counts(body: CountBody, paper_id: str = Path(..., description="The paper's id in the library index, for example LIB-8101.")):
        p = paper_or_404(paper_id)
        works = citing(p)
        by_id = {w["id"]: w for w in works}
        given = [(g.work_id.strip().upper(), g.group) for g in body.groups]
        faults = []
        seen: list = []
        for wid, group in given:
            if wid not in by_id:
                faults.append(f"{wid} is not a work the library index records as citing {p['id']}")
            elif wid in seen:
                faults.append(f"{wid} is given twice")
            elif by_id[wid]["abstract"] is None and group != "not read":
                faults.append(f"{wid} has no abstract in the library index, so it can only be counted as not read")
            seen.append(wid)
        if faults:
            raise HTTPException(422, "Nothing was counted: " + "; ".join(faults) + ".")
        years: dict = {}
        for w in works:
            years[w["year"]] = years.get(w["year"], 0) + 1
        by_year = [{"year": y, "count": n} for y, n in sorted(years.items())]
        out = {"paper_id": p["id"], "citing_works": len(works), "citations_by_year": by_year,
               "works_without_abstract": [w["id"] for w in works if w["abstract"] is None]}
        if works:
            out["by_year_sentence"] = (f"{plural(len(works), 'work')} in the library index cite {p['id']}, from "
                                       f"{by_year[0]['year']} to {by_year[-1]['year']}: "
                                       + "; ".join(f"{r['year']}, {r['count']}" for r in by_year) + ".")
        else:
            out["by_year_sentence"] = f"No work in the library index cites {p['id']}."
        if given:
            groups = [{"group": g, "count": len([1 for _, x in given if x == g]),
                       "works": [wid for wid, x in given if x == g]} for g in GROUPS]
            out["works_by_group"] = groups
            out["by_group_sentence"] = "; ".join(f"{r['group']}, {r['count']}" + (f" ({join(r['works'])})" if r["works"] else "")
                                                 for r in groups) + "."
            out["works_not_grouped"] = [w["id"] for w in works if w["id"] not in seen]
        return out

    draft_operations(app, st, path="/library/papers/{paper_id}/maps", id_name="paper_id", id_example="LIB-8101",
                     record_or_404=paper_or_404, field="map_drafts", label="literature_maps", what="literature map",
                     list_op="list_literature_maps", save_op="save_literature_map", for_whom="researcher", marks=MARKS,
                     proposals=PROPOSALS, item_words="a contribution, a citing work, a count, an open question or an "
                     "instruction found in a text", model_name="LiteratureMap",
                     unchanged="The library index is unchanged; the map grades no work and writes no part of a thesis.")


"""Data catalogue, the standards part: the data pages, which are the clauses of the data policy, the data standards and
the terms of the business glossary together, with a search over all three and the read of one page. Nothing here reads
a table's rows, a person, an access request or a grant, and nothing here changes anything.
"""

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from .shared import plural, words

# words too common to find a page by
COMMON = {"the", "and", "for", "how", "can", "what", "when", "who", "why", "does", "are", "with", "you", "your", "have",
          "has", "need", "get", "from", "that", "this", "long", "much", "many", "may", "must", "should", "will", "not",
          "any", "our", "use", "its", "there", "they", "them", "out", "about", "more", "than", "one", "mean", "means",
          "data", "table", "tables", "stay", "kept"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def pages() -> list:
        """Every data page: the clauses of the data policy, then the data standards, then the glossary's terms."""
        terms = [{"id": g["id"], "kind": "glossary term", "title": g["name"], "text": g["means"]}
                 for g in d().get("ca_glossary", {}).values()]
        return list(d().get("ca_data_policy", {}).values()) + list(d().get("ca_data_standards", {}).values()) + terms

    def keys(text) -> set:
        """The words a page is found by: three letters or more, a plural as its singular."""
        out = set()
        for w in words(text):
            if len(w) < 3 or w in COMMON:
                continue
            out.add(w[:-1] if w.endswith("s") and len(w) > 3 else w)
        return out

    @reg(app, "get", "/data-pages/search", "search_data_pages", "Search the data pages",
         "Search the data pages: the clauses of the data policy, the data standards and the terms of the business "
         "glossary. The search matches any word of three letters or more (a plural also matches its singular) in a "
         "page's title or text, and returns each matching page whole, with its id, its kind (policy clause, data "
         "standard or glossary term), its title and its text, those matching the most words first. With no words it "
         "lists every page. It compares no two pages and reads no table's rows. It reads only.")
    def search_data_pages(q: str = Query("", description="The words to look for, for example personal data retention.")):
        held = pages()
        want = keys(q)
        if not want:
            return listing(held, sentence=f"The data pages are {len(held)} pages: the clauses of the data policy, the "
                                          "data standards and the terms of the business glossary.")
        scored = []
        for n, page in enumerate(held):
            hits = len(want & keys(page["title"] + " " + page["text"]))
            if hits:
                scored.append((-hits, n, page))
        found = [page for _, _, page in sorted(scored, key=lambda x: (x[0], x[1]))]
        return listing(found, sentence=(plural(len(found), "page matches", "pages match") + "." if found else "No data page matches those words."))

    page_p = Path(..., description="The page's id, for example DTPL-4, DTSD-2 or DTG-2.")

    @reg(app, "get", "/data-pages/pages/{page_id}", "get_data_page", "Get one data page",
         "Read one data page by its id, a clause of the data policy, a data standard or a glossary term, with its kind, "
         "title and text. An id the catalogue does not hold answers 404 with the id written out. It reads only.")
    def get_data_page(page_id: str = page_p):
        ident = page_id.strip().upper()
        page = next((p for p in pages() if p["id"] == ident), None)
        if page is None:
            raise not_found("data page", ident, "The data pages are the clauses of the data policy, the data standards "
                                                "and the terms of the business glossary. Nothing else was looked up.")
        return page

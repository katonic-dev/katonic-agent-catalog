"""Service desk, the help part: the IT help pages, which are the clauses of the IT policy and the how-to pages
together, with a search over both and the read of one page. Nothing here reads a person, an account, a ticket or a
request, and nothing here changes anything.
"""

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from .shared import words

# words too common to find a page by
COMMON = {"the", "and", "for", "how", "can", "what", "when", "who", "why", "does", "are", "with", "you", "your", "have",
          "has", "need", "get", "from", "that", "this", "long", "much", "many", "may", "must", "should", "will", "not",
          "any", "our", "use", "its", "there", "they", "them", "out", "about", "more", "than", "one"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def pages() -> list:
        """Every IT help page: the clauses of the IT policy, then the how-to pages."""
        clauses = [{"id": c["id"], "kind": "policy clause", "title": c["title"], "text": c["text"]}
                   for c in d().get("sd_it_policy", {}).values()]
        return clauses + list(d().get("sd_howto", {}).values())

    def keys(text) -> set:
        """The words a page is found by: three letters or more, a plural as its singular."""
        out = set()
        for w in words(text):
            if len(w) < 3 or w in COMMON:
                continue
            out.add(w[:-1] if w.endswith("s") and len(w) > 3 else w)
        return out

    @reg(app, "get", "/it-help/search", "search_it_help", "Search the IT help pages",
         "Search the IT help pages: the clauses of the IT policy and the how-to pages. The search matches any word of "
         "three letters or more (a plural also matches its singular) in a page's title or text, and returns each matching "
         "page whole, with its id, its kind (policy clause or how-to page), its title and its text, those matching the "
         "most words first. With no words it lists every page. It compares no two pages. It reads only.")
    def search_it_help(q: str = Query("", description="The words to look for, for example forgotten password.")):
        held = pages()
        want = keys(q)
        if not want:
            return listing(held, sentence=f"The IT help pages are {len(held)} pages: the clauses of the IT policy and "
                                          "the how-to pages.")
        scored = []
        for n, page in enumerate(held):
            hits = len(want & keys(page["title"] + " " + page["text"]))
            if hits:
                scored.append((-hits, n, page))
        found = [page for _, _, page in sorted(scored, key=lambda x: (x[0], x[1]))]
        return listing(found, sentence=("1 page matches." if len(found) == 1 else f"{len(found)} pages match." if found else
                                        "No IT help page matches those words."))

    page_p = Path(..., description="The page's id, for example ITP-3 or HOW-2.")

    @reg(app, "get", "/it-help/pages/{page_id}", "get_it_help_page", "Get one IT help page",
         "Read one IT help page by its id, a clause of the IT policy or a how-to page, with its kind, title and text. An "
         "id the system does not hold answers 404 with the id written out. It reads only.")
    def get_it_help_page(page_id: str = page_p):
        ident = page_id.strip().upper()
        page = next((p for p in pages() if p["id"] == ident), None)
        if page is None:
            raise not_found("IT help page", ident, "The IT help pages are the clauses of the IT policy and the how-to "
                                                   "pages. Nothing else was looked up.")
        return page

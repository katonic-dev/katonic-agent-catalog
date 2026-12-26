"""Security assurance, the pages part: the security pages, which are the clauses of the security policy and the
playbook pages together, with a search over both and the read of one page. Nothing here reads an alert, a case, an
incident, a request, an account or a person, and nothing here changes anything.
"""

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from .shared import plural, words

# words too common to find a page by
COMMON = {"the", "and", "for", "how", "can", "what", "when", "who", "why", "does", "are", "with", "you", "your", "have",
          "has", "need", "get", "from", "that", "this", "long", "much", "many", "may", "must", "should", "will", "not",
          "any", "our", "use", "its", "there", "they", "them", "out", "about", "more", "than", "one"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def pages() -> list:
        """Every security page: the clauses of the security policy, then the playbook pages."""
        return list(d().get("sa_policy_clauses", {}).values()) + list(d().get("sa_playbook_pages", {}).values())

    def keys(text) -> set:
        """The words a page is found by: three letters or more, a plural as its singular."""
        out = set()
        for w in words(text):
            if len(w) < 3 or w in COMMON:
                continue
            out.add(w[:-1] if w.endswith("s") and len(w) > 3 else w)
        return out

    @reg(app, "get", "/security-pages/search", "search_security_pages", "Search the security pages",
         "Search the security pages: the clauses of the security policy and the playbook pages. The search matches any "
         "word of three letters or more (a plural also matches its singular) in a page's title or text, and returns "
         "each matching page whole, with its id, its kind (policy clause or playbook page), its title and its text, "
         "those matching the most words first. With no words it lists every page. It compares no two pages. It reads "
         "only.")
    def search_security_pages(q: str = Query("", description="The words to look for, for example suspicious mail.")):
        held = pages()
        want = keys(q)
        if not want:
            return listing(held, sentence=f"The security pages are {len(held)} pages: the clauses of the security "
                                          "policy and the playbook pages.")
        scored = []
        for n, page in enumerate(held):
            hits = len(want & keys(page["title"] + " " + page["text"]))
            if hits:
                scored.append((-hits, n, page))
        found = [page for _, _, page in sorted(scored, key=lambda x: (x[0], x[1]))]
        return listing(found, sentence=(f"{plural(len(found), 'page matches', 'pages match')}." if found else
                                        "No security page matches those words."))

    page_p = Path(..., description="The page's id, for example SEPC-5 or SEPY-2.")

    @reg(app, "get", "/security-pages/pages/{page_id}", "get_security_page", "Get one security page",
         "Read one security page by its id, a clause of the security policy or a playbook page, with its kind, title "
         "and text. An id the system does not hold answers 404 with the id written out. It reads only.")
    def get_security_page(page_id: str = page_p):
        ident = page_id.strip().upper()
        page = next((p for p in pages() if p["id"] == ident), None)
        if page is None:
            raise not_found("security page", ident, "The security pages are the clauses of the security policy and "
                                                    "the playbook pages. Nothing else was looked up.")
        return page

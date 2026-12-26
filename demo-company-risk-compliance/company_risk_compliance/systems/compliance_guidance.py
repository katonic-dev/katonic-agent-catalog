"""Compliance, the guidance part: the compliance policy pages, which are the clauses of the compliance policies and the
guidance pages together, with a search over both and the read of one page. Nothing here reads a person, a declaration,
an attestation, a case or a report, and nothing here changes anything.
"""

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from .shared import plural, words

# words too common to find a page by
COMMON = {"the", "and", "for", "how", "can", "what", "when", "who", "why", "does", "are", "with", "you", "your", "have",
          "has", "need", "get", "from", "that", "this", "long", "much", "many", "may", "must", "should", "will", "not",
          "any", "our", "use", "its", "there", "they", "them", "out", "about", "more", "than", "one", "into", "was"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def pages() -> list:
        """Every compliance policy page: the clauses of the policies, then the guidance pages."""
        clauses = []
        for p in sorted(d().get("cp_policies", {}).values(), key=lambda x: int(x["id"].split("-")[1])):
            clauses += [{"id": f"CPP-{c['number']}", "kind": "policy clause",
                         "title": f"{p['title']}, clause {c['number']}", "text": c["text"]} for c in p["clauses"]]
        return clauses + list(d().get("cp_guidance", {}).values())

    def keys(text) -> set:
        """The words a page is found by: three letters or more, a plural as its singular."""
        out = set()
        for w in words(text):
            if len(w) < 3 or w in COMMON:
                continue
            out.add(w[:-1] if w.endswith("s") and len(w) > 3 else w)
        return out

    @reg(app, "get", "/compliance-policies/search", "search_compliance_policies", "Search the compliance policy pages",
         "Search the compliance policy pages: the clauses of the compliance policies (code of conduct, gifts and "
         "hospitality, conflicts of interest, anti-bribery, speak-up) and the guidance pages. The search matches any "
         "word of three letters or more (a plural also matches its singular) in a page's title or text, and returns "
         "each matching page whole, with its id, its kind (policy clause or guidance page), its title and its text, "
         "those matching the most words first. With no words it lists every page. It compares no two pages. It reads "
         "only.")
    def search_compliance_policies(q: str = Query("", description="The words to look for, for example gift tender.")):
        held = pages()
        want = keys(q)
        if not want:
            return listing(held, sentence=f"The compliance policy pages are {len(held)} pages: the clauses of the "
                                          "compliance policies and the guidance pages.")
        scored = []
        for n, page in enumerate(held):
            hits = len(want & keys(page["title"] + " " + page["text"]))
            if hits:
                scored.append((-hits, n, page))
        found = [page for _, _, page in sorted(scored, key=lambda x: (x[0], x[1]))]
        said = f"{plural(len(found), 'page')} {'matches' if len(found) == 1 else 'match'}."
        return listing(found, sentence=(said if found else "No compliance policy page matches those words."))

    page_p = Path(..., description="The page's id, for example CPP-2.1 or CPG-3.")

    @reg(app, "get", "/compliance-policies/pages/{page_id}", "get_compliance_policy_page",
         "Get one compliance policy page",
         "Read one compliance policy page by its id, a clause of a compliance policy or a guidance page, with its kind, "
         "title and text. An id the system does not hold answers 404 with the id written out. It reads only.")
    def get_compliance_policy_page(page_id: str = page_p):
        ident = page_id.strip().upper()
        page = next((p for p in pages() if p["id"] == ident), None)
        if page is None:
            raise not_found("compliance policy page", ident, "The compliance policy pages are the clauses of the "
                                                             "compliance policies and the guidance pages. Nothing else "
                                                             "was looked up.")
        return page

"""Procurement, part 3: the procurement policy, sections PP-1 to PP-40 (Procurement Policy Q&A), registered on the
procurement app.

A search matches any word over the id, the title and the text, and lists every section when the text is empty. A section
that restates a rule of the systems names the rules it restates, and says them word for word. The policy is the only source:
where it is silent the search finds nothing that answers, and where two sections give different figures (PP-16 and PP-17)
both are returned as written, neither corrected. Nothing here reads a requisition, an order, a quote, a contract or a spend
line. The finance policy already holds `get_policy_section`, so this section read is `get_procurement_policy_section`.
"""

from __future__ import annotations

from fastapi import HTTPException, Path, Query

from ..common import Ctx, listing, reg
from .procurement_shared import plural, words


def _number(sid: str) -> int:
    return int(sid.split("-")[1])


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/policy", "search_procurement_policy", "Search the procurement policy",
         "Search the procurement policy of the company, the forty numbered sections PP-1 to PP-40 (who decides, "
         "requisitions, approval limits, budgets, catalogue and contract prices, quotes by value, requests for quotation, "
         "sole source, purchase orders and their changes, purchasing cards, purchases with no purchase order, contracts, "
         "off-contract spend, new suppliers, declarations of interest, supplier performance and risk, payment terms, "
         "signing contracts, the standard clause library, contract term, notice dates, price reviews). Each section found "
         "comes with its id, its title, its whole text, written_in_full (false for a section held by its title only, which "
         "gives no rule) and the rules of the systems it restates word for word, with words_matched, the number of the "
         "words asked that the section holds. The words match any word, never all of them, over the id, the title and the "
         "text; sections holding more of the words come first, then in order of their number. With no words every section "
         "is listed in order. A search that finds nothing answers 200 with an empty list and a sentence saying what was "
         "looked for. The policy is the only source: where it is silent the search finds nothing that answers, and where "
         "two sections give different figures both are returned as written, neither corrected. It reads only, and reads no "
         "requisition, order, quote, supplier record, contract or spend line.")
    def search_procurement_policy(q: str | None = Query(None, description="Words to look for, for example purchasing card "
                                                                           "limit. Any word matches. Leave empty to list "
                                                                           "every section.")):
        want = set(words(q or ""))
        hits_out = []
        for s in sorted(d().get("pc_policy", {}).values(), key=lambda s: _number(s["id"])):
            hits = want & set(words(" ".join([s["id"], s["title"], s["text"]])))
            if not want or hits:
                hits_out.append({**s, "words_matched": len(hits)})
        if want:
            hits_out.sort(key=lambda s: (-s["words_matched"], _number(s["id"])))
        looked = f"any of the words {', '.join(sorted(want))}" if want else "every section"
        return listing(hits_out, sentence=(f"Looked for: {looked}. Found {plural(len(hits_out), 'section')}." if hits_out else
                                           f"Looked for: {looked}. No section of the procurement policy matches."))

    @reg(app, "get", "/policy/{section_id}", "get_procurement_policy_section", "Get one section of the procurement policy",
         "Read one section of the procurement policy: its id (PP-1 to PP-40), its title, its whole text as written, "
         "written_in_full (false for a section held by its title only, which gives no rule), and the rules of the systems "
         "it restates word for word (for example PP-8 restates PU-4, PP-32 restates CT-2 and CT-3). An id the policy does "
         "not hold answers 404 with the id written out. It reads only.")
    def get_procurement_policy_section(section_id: str = Path(..., description="The section's id, for example PP-8.")):
        sid = section_id.strip().upper()
        s = d().get("pc_policy", {}).get(sid)
        if s is None:
            raise HTTPException(404, f"No procurement policy section with id {sid}. The procurement policy holds sections "
                                     "PP-1 to PP-40 only.")
        return s

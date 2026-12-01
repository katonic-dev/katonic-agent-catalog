"""Sales, part 4: the sales policy, sections SLP-1 to SLP-40 (Product and Policy Q&A), registered on the sales app.

A search matches any word over the id, the title and the text, and lists every section when the text is empty. A section
that restates a rule of the systems names the rules it restates and says them word for word. The policy is the only source:
where it is silent the search finds nothing that answers, and where two sections give different figures (SLP-12 and SLP-18)
both are returned as written, neither corrected. Nothing here reads a lead, a deal, a quote, an order form or a renewal.
"""

from __future__ import annotations

from fastapi import HTTPException, Path, Query

from ..common import Ctx, listing, reg
from .procurement_shared import plural, words


def _number(sid: str) -> int:
    return int(sid.split("-")[1])


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/policy", "search_sales_policy", "Search the sales policy",
         "Search the sales policy of the company, the forty numbered sections SLP-1 to SLP-40 (who decides, leads and the fit "
         "score, routing, duplicate records, opportunity records, discounts and who approves them, margin, quote validity, "
         "payment terms, deal approval, order forms, price book changes, partners and registered deals, activities, stalled "
         "deals, forecast categories and calls, quotas, renewals, and the product range: press-fit fittings, valves, "
         "brackets and supports, installation and commissioning, planned maintenance). Each section found comes with its "
         "id, its title, its whole text, written_in_full (false for a section held by its title only, which gives no rule) "
         "and the rules of the systems it restates word for word, with words_matched, the number of the words asked that the "
         "section holds. The words match any word, never all of them; sections holding more of the words come first, then "
         "in order of their number. With no words every section is listed in order. A search that finds nothing answers 200 "
         "with an empty list and a sentence. The policy is the only source: where it is silent the search finds nothing that "
         "answers, and where two sections give different figures both are returned as written, neither corrected. It reads "
         "only, and reads no lead, deal, quote, order form or renewal.")
    def search_sales_policy(q: str | None = Query(None, description="Words to look for, for example discount approve. Any "
                                                                     "word matches. Leave empty to list every section.")):
        want = set(words(q or ""))
        out = []
        for s in sorted(st.data.get("sl_policy", {}).values(), key=lambda s: _number(s["id"])):
            hits = want & set(words(" ".join([s["id"], s["title"], s["text"]])))
            if not want or hits:
                out.append({**s, "words_matched": len(hits)})
        if want:
            out.sort(key=lambda s: (-s["words_matched"], _number(s["id"])))
        looked = f"any of the words {', '.join(sorted(want))}" if want else "every section"
        return listing(out, sentence=(f"Looked for: {looked}. Found {plural(len(out), 'section')}." if out else
                                      f"Looked for: {looked}. No section of the sales policy matches."))

    @reg(app, "get", "/policy/{section_id}", "get_sales_policy_section", "Get one section of the sales policy",
         "Read one section of the sales policy: its id (SLP-1 to SLP-40), its title, its whole text as written, "
         "written_in_full (false for a section held by its title only) and the rules of the systems it restates word for "
         "word (for example SLP-10 restates QC-4). An id the policy does not hold answers 404 with the id written out. It "
         "reads only.")
    def get_sales_policy_section(section_id: str = Path(..., description="The section's id, for example SLP-10.")):
        sid = section_id.strip().upper()
        s = st.data.get("sl_policy", {}).get(sid)
        if s is None:
            raise HTTPException(404, f"No sales policy section with id {sid}. The sales policy holds sections SLP-1 to SLP-40 "
                                     "only.")
        return s

"""Ledger, part 5: the finance policy, sections FP-1 to FP-40 (Finance Policy Q&A), registered on the ledger app.

A search matches any word over the id, the title and the text, and lists every section when the text is empty. A section
that restates a rule of the systems names the rules it restates, and says them word for word. The policy is the only source:
where it is silent the search finds nothing that answers, and where two sections give different figures (FP-10 and FP-22)
both are returned as written, neither corrected. Nothing here reads a claim, an invoice, a journal, a customer or a budget.
"""

from __future__ import annotations

from fastapi import HTTPException, Path, Query

from ..common import Ctx, listing, reg
from .ledger_shared import plural, words


def _number(sid: str) -> int:
    return int(sid.split("-")[1])


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/policy", "search_finance_policy", "Search the finance policy",
         "Search the finance policy of the company, the forty numbered sections FP-1 to FP-40 (approval limits, purchase "
         "orders, paying vendors, travel, hotels and meals, taxis and mileage, expense claims, corporate cards, home working, "
         "manual journals, lock dates, the month-end close, customer terms, credit limits, collections, disputes, "
         "write-offs, budgets, variance commentary, delegation). Each section found comes with its id, its title, its whole "
         "text, written_in_full (false for a section held by its title only, which gives no rule) and the rules of the "
         "systems it restates word for word, with words_matched, the number of the words asked that the section holds. The "
         "words match any word, never all of them, over the id, the title and the text; sections holding more of the words "
         "come first, then in order of their number. With no words every section is listed in order. A search that finds "
         "nothing answers 200 with an empty list and a sentence saying what was looked for. The policy is the only source: "
         "where it is silent the search finds nothing that answers, and where two sections give different figures both are "
         "returned as written, neither corrected. It reads only, and reads no claim, invoice, journal, customer or budget.")
    def search_finance_policy(q: str | None = Query(None, description="Words to look for, for example hotel team lead. Any "
                                                                       "word matches. Leave empty to list every section.")):
        want = set(words(q or ""))
        hits_out = []
        for s in sorted(d().get("gl_policy", {}).values(), key=lambda s: _number(s["id"])):
            hits = want & set(words(" ".join([s["id"], s["title"], s["text"]])))
            if not want or hits:
                hits_out.append({**s, "words_matched": len(hits)})
        if want:
            hits_out.sort(key=lambda s: (-s["words_matched"], _number(s["id"])))
        looked = f"any of the words {', '.join(sorted(want))}" if want else "every section"
        return listing(hits_out, sentence=(f"Looked for: {looked}. Found {plural(len(hits_out), 'section')}." if hits_out else
                                           f"Looked for: {looked}. No section of the finance policy matches."))

    @reg(app, "get", "/policy/{section_id}", "get_policy_section", "Get one section of the finance policy",
         "Read one section of the finance policy: its id (FP-1 to FP-40), its title, its whole text as written, "
         "written_in_full (false for a section held by its title only, which gives no rule), and the rules of the systems "
         "it restates word for word (for example FP-16 restates GL-1 to GL-3 and GL-5 to GL-7). An id the policy does not "
         "hold answers 404 with the id written out. It reads only.")
    def get_policy_section(section_id: str = Path(..., description="The section's id, for example FP-8.")):
        s = d().get("gl_policy", {}).get(section_id.strip().upper())
        if s is None:
            raise HTTPException(404, f"No policy section with id {section_id.strip().upper()}. The finance policy holds "
                                     "sections FP-1 to FP-40 only.")
        return s

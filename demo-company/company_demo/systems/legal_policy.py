"""Legal, part 4: the legal policy, sections LGP-1 to LGP-40 (Legal Policy Q&A), registered on the legal app.

A search matches any word over the id, the title and the text, and lists every section when the text is empty. A section
that restates a rule of the system names the rules it restates and says them word for word. The policy is the only source:
where it is silent the search finds nothing that answers, and where two sections differ (LGP-9 and LGP-10 on who signs an
NDA) both are returned as written. Nothing here reads a request, contract, matter or invoice.
"""

from __future__ import annotations

from fastapi import HTTPException, Path, Query

from ..common import Ctx, listing, reg
from .legal_shared import plural, words


def _number(sid: str) -> int:
    return int(sid.split("-")[1])


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/policy", "search_legal_policy", "Search the legal policy",
         "Search the legal policy of the company, the forty numbered sections LGP-1 to LGP-40 (who decides, asking legal "
         "for help, response targets, who handles a request, NDAs and their positions, signing an NDA, signing authority, "
         "customer terms and markups, liability caps, signature packets, contract obligations, disputes, deadlines, legal "
         "holds, privilege, releasing documents, engaging outside counsel, law firm invoices, matter budgets, requests for "
         "personal data, withholding and erasure, the IP register and renewals, domain names, regulatory questions). Each "
         "section found comes with its id, its title, its whole text, written_in_full (false for a section held by its "
         "title only, which gives no rule), the rules it restates word for word, and words_matched. The words match any "
         "word, never all of them; sections holding more of the words come first, then in order of their number. With no "
         "words every section is listed in order. A search that finds nothing answers 200 with an empty list and a "
         "sentence. Where two sections differ both are returned as written. It reads only.")
    def search_legal_policy(q: str | None = Query(None, description="Words to look for, for example sign NDA. Any word "
                                                                     "matches. Leave empty to list every section.")):
        want = set(words(q or ""))
        out = []
        for s in sorted(st.data.get("lg_policy", {}).values(), key=lambda s: _number(s["id"])):
            hits = want & set(words(" ".join([s["id"], s["title"], s["text"]])))
            if not want or hits:
                out.append({**s, "words_matched": len(hits)})
        if want:
            out.sort(key=lambda s: (-s["words_matched"], _number(s["id"])))
        looked = f"any of the words {', '.join(sorted(want))}" if want else "every section"
        return listing(out, sentence=(f"Looked for: {looked}. Found {plural(len(out), 'section')}." if out else
                                      f"Looked for: {looked}. No section of the legal policy matches."))

    @reg(app, "get", "/policy/{section_id}", "get_legal_policy_section", "Get one section of the legal policy",
         "Read one section of the legal policy: its id (LGP-1 to LGP-40), its title, its whole text as written, "
         "written_in_full, and the rules it restates word for word (for example LGP-6 restates TG-3, LGP-27 restates DS-2 "
         "and DS-3). An id the policy does not hold answers 404 with the id written out. It reads only.")
    def get_legal_policy_section(section_id: str = Path(..., description="The section's id, for example LGP-6.")):
        sid = section_id.strip().upper()
        s = st.data.get("lg_policy", {}).get(sid)
        if s is None:
            raise HTTPException(404, f"No legal policy section with id {sid}. The legal policy holds sections LGP-1 to "
                                     "LGP-40 only.")
        return s

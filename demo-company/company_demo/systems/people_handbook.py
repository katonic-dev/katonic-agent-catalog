"""People, part 4: the employee handbook, sections HB-1 to HB-40 (Handbook Q&A), and the people rules with the grade table,
registered on the people app.

A search matches any word over the id, the title and the text, and lists every section when the text is empty. A section
that restates a rule of the systems names the rules it restates and says them word for word. The handbook is the only
source: where it is silent the search finds nothing that answers, and where two sections give different figures (HB-18
and HB-19) both are returned as written, neither corrected. Nothing here reads a grievance, a review, a leaver, a leave
request, a payslip or an employee.
"""

from __future__ import annotations

from fastapi import HTTPException, Path, Query

from ..common import Ctx, listing, reg
from .people_shared import plural, words


def _number(sid: str) -> int:
    return int(sid.split("-")[1])


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/handbook", "search_handbook", "Search the employee handbook",
         "Search the employee handbook of the company, the forty numbered sections HB-1 to HB-40 (contacting the HR team, "
         "contracts and grades, probation, working hours, overtime, time sheets, annual leave, block days, public holidays, "
         "sick leave, family care leave, expenses, pay day, pay reviews, variable pay, flexible and part-time working, "
         "working from home, conduct, gifts, conflicts of interest, grievances, the formal stage, discipline, harassment, "
         "equal treatment, health and safety, personal data, equipment, resigning, the last day, references, training, "
         "driving for work, pension, employee assistance, whistleblowing, changes). Each section found comes with its id, "
         "its title, its whole text, written_in_full and restates (the rules of the systems it restates word for word), "
         "with words_matched, the number of the words asked that the section holds. The words match any word, never all of "
         "them, over the id, the title and the text; sections holding more of the words come first, then in order of their "
         "number. With no words every section is listed in order. A search that finds nothing answers 200 with an empty "
         "list and a sentence saying what was looked for. The handbook is the only source: where it is silent the search "
         "finds nothing that answers, and where two sections give different figures both are returned as written, neither "
         "corrected. It reads only, and reads no one's case.")
    def search_handbook(q: str | None = Query(None, description="Words to look for, for example annual leave notice. Any "
                                                                "word matches. Leave empty to list every section.")):
        want = set(words(q or ""))
        out = []
        for s in sorted(d().get("pp_handbook", {}).values(), key=lambda s: _number(s["id"])):
            hits = want & set(words(" ".join([s["id"], s["title"], s["text"]])))
            if not want or hits:
                out.append({**s, "words_matched": len(hits)})
        if want:
            out.sort(key=lambda s: (-s["words_matched"], _number(s["id"])))
        looked = f"any of the words {', '.join(sorted(want))}" if want else "every section"
        return listing(out, sentence=(f"Looked for: {looked}. Found {plural(len(out), 'section')}." if out else
                                      f"Looked for: {looked}. No section of the employee handbook matches."))

    @reg(app, "get", "/handbook/{section_id}", "get_handbook_section", "Get one section of the employee handbook",
         "Read one section of the employee handbook: its id (HB-1 to HB-40), its title, its whole text as written, "
         "written_in_full, and the rules of the systems it restates word for word (for example HB-5 restates PB-1 to PB-4 "
         "and PB-7). An id the handbook does not hold answers 404 with the id written out. It reads only.")
    def get_handbook_section(section_id: str = Path(..., description="The section's id, for example HB-9.")):
        key = section_id.strip().upper()
        s = d().get("pp_handbook", {}).get(key)
        if s is None:
            raise HTTPException(404, f"No handbook section with id {key}. The employee handbook holds sections HB-1 to "
                                     "HB-40 only.")
        return s

    @reg(app, "get", "/rules", "list_people_rules", "List the people rules and the grade table",
         "List the rules the people system works out, each with its id and text: the requisition rules RQ-1 to RQ-7, the "
         "screening rules SC-1 to SC-6, the offer rules OF-1 to OF-9, the onboarding rules ON-1 to ON-9, the grievance rules "
         "GR-1 to GR-7, the probation rules PB-1 to PB-7 and the leaving rules OB-1 to OB-9; then the grade table, one row "
         "per grade G1 to G7 with the salary band (a full-time yearly salary), the annual leave for a full-time contract, "
         "the pension's company share, the car allowance for a position that drives for work and the probation length; and "
         "the contract templates by contract type. It reads only.")
    def list_people_rules():
        items = list(d().get("pp_rules", {}).values())
        return {"count": len(items), "items": items, "grade_table": list(d().get("pp_grade_table", {}).values()),
                "contract_templates": list(d().get("pp_contract_templates", {}).values()),
                "sentence": f"{plural(len(items), 'rule')} held, with the grade table and the contract templates."}

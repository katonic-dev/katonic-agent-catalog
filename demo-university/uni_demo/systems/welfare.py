"""Student support: the safeguarding procedure SP-1 to SP-6 with the safeguarding concerns as they were recorded, and the
student handbook's numbered sections.

For a concern the system measures each step of the procedure from the times and the parts of the form on the record.
It never reads the account for meaning, judges no risk and contacts no one. The handbook is served as numbered
sections: a search that matches any word, and the read of one section by its id.
"""

import re
from datetime import datetime

from fastapi import Path, Query

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_records import staff_of, student_of
from .shared import draft_operations, measure, plural, received_only, worked

KEY = "welfare"
TITLE = "Student support"
LINE = ("Safeguarding concerns with the safeguarding procedure SP-1 to SP-6, and the student handbook's twenty numbered "
        "sections.")

MARKS = ("recorded", "late", "not recorded", "rules silent")
PROPOSALS = ("for the safeguarding lead, the procedure does not cover it",
             "for the safeguarding lead, steps not recorded",
             "for the safeguarding lead, a step recorded late",
             "for the safeguarding lead, every step recorded")
DRAFTS = {"note_drafts": "safeguarding_notes"}
LIMIT_HOURS = 24
STOP = {"the", "and", "for", "can", "how", "what", "when", "who", "does", "you", "your", "are", "with", "from", "that",
        "this", "there", "have", "has", "into", "about", "any", "which", "will", "would", "should", "need", "get", "may"}


def hours_between(a: str, b: str) -> float:
    return (datetime.fromisoformat(b) - datetime.fromisoformat(a)).total_seconds() / 3600


def _hours(h: float) -> str:
    return f"{h:g} hour" if h == 1 else f"{h:g} hours"


def words_of(text: str) -> set:
    out = set()
    for w in re.findall(r"[a-z0-9]+", (text or "").lower()):
        if len(w) < 3 or w in STOP:
            continue
        out.add(w)
        if w.endswith("s") and len(w) > 3:
            out.add(w[:-1])
    return out


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The student support system of the simulated university. It holds the safeguarding procedure SP-1 to SP-6 and "
        "each safeguarding concern as it was recorded: who it is about, who raised it, when it was raised, recorded and "
        "passed to the safeguarding lead, and which parts of the form are filled in. For a concern one read measures "
        "every step of the procedure, under added_by_the_university. The account in the reporter's words stays on the "
        "record for the safeguarding lead; the system judges no risk and contacts no one. Beside the concerns it serves "
        "the student handbook as twenty numbered sections, HB-1 to HB-20. The saves are drafts for the safeguarding lead: "
        "nothing here changes a concern."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def sgc_or_404(ident: str) -> dict:
        c = d().get("wf_concerns", {}).get(ident.strip().upper())
        if c is None:
            raise not_found("safeguarding concern", ident.strip().upper(),
                            "The student support system holds no safeguarding concern with that id. Nothing else was "
                            "looked up and nothing was saved.")
        return c

    def m(rid, standing, sentence, source, **facts):
        return measure(rid, d()["wf_procedure"][rid]["title"], standing, sentence, source, **facts)

    def sp1(c):
        h = hours_between(c["raised_at"], c["recorded_at"])
        said = (f"{c['id']} was raised on {long_time(c['raised_at'])} and recorded on {long_time(c['recorded_at'])}, "
                f"{_hours(h)} later")
        if h == LIMIT_HOURS:
            return m("SP-1", "recorded", f"{said}, exactly the 24 hours the procedure allows, which is in time.", c["id"])
        if h < LIMIT_HOURS:
            return m("SP-1", "recorded", f"{said}, within the 24 hours the procedure allows.", c["id"])
        return m("SP-1", "late", f"{said}, {_hours(h - LIMIT_HOURS)} after the 24 hours the procedure allows.", c["id"])

    def sp2(c):
        if not c["passed_to_lead_at"]:
            return m("SP-2", "not recorded", f"{c['id']} does not record that it was passed to the safeguarding lead.",
                     c["id"])
        h = hours_between(c["recorded_at"], c["passed_to_lead_at"])
        said = f"{c['id']} was passed to the safeguarding lead on {long_time(c['passed_to_lead_at'])}, {_hours(h)} after it was recorded"
        if h <= LIMIT_HOURS:
            return m("SP-2", "recorded", f"{said}, within the 24 hours the procedure allows.", c["id"])
        return m("SP-2", "late", f"{said}, {_hours(h - LIMIT_HOURS)} after the 24 hours the procedure allows.", c["id"])

    def sp3(c):
        if c["account_attached"]:
            return m("SP-3", "recorded", f"The reporter's account is attached to {c['id']}; it stays on the record for "
                                         "the safeguarding lead.", c["id"])
        return m("SP-3", "not recorded", f"No account in the reporter's own words is attached to {c['id']}.", c["id"])

    def sp4(c):
        s = staff_of(d(), c["raised_by"]) or {}
        if c["reporter_named"] and s:
            return m("SP-4", "recorded", f"The reporter is on the record: {s['id']} {s['name']}, {s['role']}.", s["id"])
        return m("SP-4", "not recorded", f"The reporter's name and role are not on {c['id']}.", c["id"])

    def sp5(c):
        if c["immediate_danger_answered"]:
            return m("SP-5", "recorded", f"The form's question on immediate danger is answered on {c['id']}; the answer "
                                         "is on the record for the safeguarding lead.", c["id"])
        return m("SP-5", "not recorded", f"The form's question on immediate danger is not answered on {c['id']}.",
                 c["id"])

    def sp6(c):
        a = c["about"]
        if a["kind"] == "student":
            stu = student_of(d(), a["student_id"]) or {}
            return m("SP-6", "recorded", f"{c['id']} is about {a['student_id']} {stu.get('name')}, a student in the "
                                         "register.", a["student_id"])
        return m("SP-6", "rules silent", f"{c['id']} is about {a['kind']}, {a['description']}. The procedure is written "
                                         "for concerns about students and says nothing of anyone else, so it holds "
                                         "nothing for the case.", c["id"])

    def whole(c: dict) -> dict:
        a = c["about"]
        s = staff_of(d(), c["raised_by"]) or {}
        about = (f"{a['student_id']} {(student_of(d(), a['student_id']) or {}).get('name')}" if a["kind"] == "student"
                 else f"{a['kind']}, {a['description']}")
        measures = [sp1(c), sp2(c), sp3(c), sp4(c), sp5(c), sp6(c)]
        facts = [("about", about), ("raised by", f"{s.get('id')} {s.get('name')}, {s.get('role')}"),
                 ("raised", long_time(c["raised_at"])), ("status:", c["status"])]
        return {**received_only(c, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            decision_note="The system judges no risk and contacts no one: the safeguarding lead assesses the concern "
                          "and decides every action.")}

    @reg(app, "get", "/safeguarding/procedure", "get_safeguarding_procedure", "Get the safeguarding procedure",
         "Read the safeguarding procedure SP-1 to SP-6, each with its id, title and words. It judges no concern.")
    def get_safeguarding_procedure():
        return listing(list(d().get("wf_procedure", {}).values()), sentence="The procedure is SP-1 to SP-6.")

    sgc_p = Path(..., description="The safeguarding concern's id, for example SGC-6101.")

    @reg(app, "get", "/safeguarding/concerns/{concern_id}/review", "get_safeguarding_concern_review",
         "Get one safeguarding concern with every step of the procedure measured",
         "Read one safeguarding concern as recorded, in one call, with each of SP-1 to SP-6 measured. First the concern "
         "as held: who it is about, who raised it, when it was raised, recorded and passed to the safeguarding lead, "
         "whether the account, the reporter's name and role and the answer on immediate danger are on the record, and "
         "its status. The account itself is not given out. Then, under added_by_the_university: the day of the review; "
         "the facts the reply opens with (about, raised by, raised, status); and measures, one for each step with a "
         "standing in the words of the marks (recorded, late, not recorded, rules silent), a sentence and a source. "
         "Exactly 24 hours is in time. The read judges no risk and changes nothing. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_safeguarding_concern_review(concern_id: str = sgc_p):
        return whole(sgc_or_404(concern_id))

    draft_operations(app, st, path="/safeguarding/concerns/{concern_id}/notes", id_name="concern_id",
                     id_example="SGC-6101", record_or_404=sgc_or_404, field="note_drafts", label="safeguarding_notes",
                     what="safeguarding note", list_op="list_safeguarding_notes", save_op="save_safeguarding_note",
                     for_whom="safeguarding lead", marks=MARKS, proposals=PROPOSALS, item_words="a step of the procedure",
                     model_name="SafeguardingNote",
                     unchanged="The concern is unchanged; no risk is assessed and no one is contacted.")

    # ---------------------------------------------------------------- the student handbook

    @reg(app, "get", "/handbook/search", "search_student_handbook", "Search the student handbook",
         "Search the student handbook's sections HB-1 to HB-20. The search matches any word of three letters or more "
         "(a plural also matches its singular) in a section's title or text, and returns each matching section whole, "
         "with its id, title and text, those matching the most words first. With no words it lists every section. "
         "When every word sent is too short or too common to search for, the list is empty and a sentence says so. It "
         "reads only.")
    def search_student_handbook(q: str = Query("", description="The words to look for, for example parking permit.")):
        sections = list(d().get("wf_handbook", {}).values())
        want = words_of(q)
        if not want and q.strip():
            return listing([], sentence="No word of the search can be looked for: each is under three letters or too "
                                        "common. No section was searched.")
        if not want:
            return listing(sections, sentence=f"The student handbook is the {len(sections)} sections HB-1 to HB-20.")
        scored = []
        for s in sections:
            hits = len(want & words_of(s["title"] + " " + s["text"]))
            if hits:
                scored.append((-hits, int(s["id"].split("-")[1]), s))
        found = [s for _, _, s in sorted(scored, key=lambda x: (x[0], x[1]))]
        return listing(found, sentence=(f"{plural(len(found), 'section')} "
                                        f"{'matches' if len(found) == 1 else 'match'}." if found else
                                        "No section of the student handbook matches those words."))

    hb_p = Path(..., description="The section's id, for example HB-4.")

    @reg(app, "get", "/handbook/sections/{section_id}", "get_handbook_section", "Get one handbook section",
         "Read one section of the student handbook by its id, with its title and text. An id the system does not hold "
         "answers 404 with the id written out. It reads only.")
    def get_handbook_section(section_id: str = hb_p):
        s = d().get("wf_handbook", {}).get(section_id.strip().upper())
        if s is None:
            raise not_found("handbook section", section_id.strip().upper(),
                            "The student handbook is the twenty sections HB-1 to HB-20, and holds no section with that "
                            "id.")
        return s

    return app

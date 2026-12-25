"""Records: the student records system. The register (schools, programmes, courses, staff, students) every other system
reads and none changes, and the parts of the records system each agent reads, which register their operations on the
same app: attendance, extension requests, academic integrity cases and course evaluations.
"""

from fastapi import Path, Query

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import long_date, whole_years_on
from ..seed_records import name_of, programme_of, school_of, staff_of, student_of
from .decisions import decision_rules_read
from .shared import flat, words

KEY = "records"
TITLE = "Student records"
LINE = ("The student records system: the register of schools, programmes, courses, staff and students; attendance; "
        "extension requests; academic integrity cases; course evaluations; the library index of research papers.")

# The parts of the records system, each a module with install(app, ctx). A part is added here as it is built.
from . import (records_advising, records_attendance, records_data_returns, records_evaluations,  # noqa: E402
               records_exam_boards, records_extensions, records_graduation, records_integrity, records_interruptions,
               records_library, records_monitoring, records_outcomes, records_registration, records_sponsorship)

PARTS: list = [records_attendance, records_extensions, records_integrity, records_evaluations, records_graduation,
               records_registration, records_exam_boards, records_sponsorship, records_interruptions, records_monitoring,
               records_outcomes, records_data_returns, records_advising, records_library]


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The student records system of the simulated university. It holds the register: the four schools, the "
        "programmes with their school and level, the courses (modules) with their programme, credits and course leader, "
        "the staff with their role and school, and the students with their date of birth, programme, year of study, mode "
        "of study, fee status and personal tutor. Every other system reads the register and none changes it. Beside the "
        "register it holds the parts each agent reads, under added_by_the_university with every rule measured. The saves "
        "are drafts for a named member of staff. Four operations are changes, each made in the name of the member of staff "
        "who decides and refused when a decision rule forbids it: an extension request, a module registration request, a "
        "report to the immigration authority and a mark change. Nothing here admits, penalises or awards."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.university_today.isoformat()

    @reg(app, "get", "/students", "list_students", "List or search the students",
         "List the students the register holds: id, name, date_of_birth, programme_id, year_of_study, mode (full-time or "
         "part-time), fee_status (home or international) and personal_tutor_id. Filters, all optional: words over the id and "
         "the name (any word matches, never all of them) and a programme. A search that finds nothing answers 200 with an "
         "empty list and a sentence saying what was looked for. It reads only.")
    def list_students(q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything."),
                      programme_id: str | None = Query(None, description="Only students of this programme, for example PRG-22.")):
        want = set(words(q))
        items = [s for s in d().get("rc_students", {}).values()
                 if (not programme_id or s["programme_id"] == programme_id.strip().upper())
                 and (not want or want & set(words(f"{s['id']} {s['name']}")))]
        looked = "; ".join([f"programme {programme_id}"] * bool(programme_id) +
                           [f"any of the words {', '.join(sorted(want))}"] * bool(want)) or "every student"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The register holds no student that matches."))

    @reg(app, "get", "/students/{student_id}", "get_student", "Get one student",
         "Read one student: id, name, date_of_birth, programme_id, year_of_study, mode, fee_status and personal_tutor_id. "
         "Under added_by_the_university: the age in whole years on the university date (a birthday on that date gives the "
         "new age), the date of birth written out, the programme and its school by name, and the personal tutor by name. An "
         "id the register does not hold answers 404 with the id written out. It reads only.")
    def get_student(student_id: str = Path(..., description="The student id, for example STU-24001.")):
        s = student_of(d(), student_id)
        if s is None:
            raise not_found("student", student_id.strip().upper(),
                            "The register holds no student with that id. Nothing else was looked up.")
        prog = programme_of(d(), s["programme_id"]) or {}
        return {**s, "added_by_the_university": {
            "age_in_whole_years": whole_years_on(s["date_of_birth"], today()),
            "date_of_birth_written_out": long_date(s["date_of_birth"]),
            "programme": {"id": prog.get("id"), "name": prog.get("name"),
                          "school": name_of(d(), prog.get("school_id"))},
            "personal_tutor": {"id": s["personal_tutor_id"], "name": name_of(d(), s["personal_tutor_id"])}}}

    @reg(app, "get", "/staff", "list_staff", "List the staff",
         "List the staff the register holds: id, name, role (for example lecturer, admissions tutor, extensions officer, "
         "safeguarding lead, head of school) and school_id (empty for a central office). Filters, both optional: a role and "
         "a school, matched ignoring case. A list that finds nothing answers 200 with an empty list and a sentence. It reads "
         "only.")
    def list_staff(role: str | None = Query(None, description="Only staff with this role, for example lecturer."),
                   school_id: str | None = Query(None, description="Only staff of this school, for example SCL-11.")):
        items = [x for x in d().get("rc_staff", {}).values()
                 if (not role or flat(x["role"]) == flat(role))
                 and (not school_id or x.get("school_id") == school_id.strip().upper())]
        return listing(items, sentence=f"Found {len(items)}." if items else "The register holds no member of staff that matches.")

    @reg(app, "get", "/programmes", "list_programmes", "List the programmes and their courses",
         "List the schools, the programmes (id, name, school_id, level, years) and the courses (id, title, programme_id, "
         "credits, leader_id) the register holds. No filter. It reads only.")
    def list_programmes():
        return listing(list(d().get("rc_programmes", {}).values()),
                       schools=list(d().get("rc_schools", {}).values()),
                       courses=list(d().get("rc_courses", {}).values()),
                       sentence=f"The register holds {len(d().get('rc_programmes', {}))} programmes in "
                                f"{len(d().get('rc_schools', {}))} schools.")

    @reg(app, "get", "/staff/{staff_id}", "get_staff_member", "Get one member of staff",
         "Read one member of staff: id, name, role and school_id, and under added_by_the_university the school by name. An "
         "id the register does not hold answers 404 with the id written out. It reads only.")
    def get_staff_member(staff_id: str = Path(..., description="The staff id, for example STF-401.")):
        x = staff_of(d(), staff_id)
        if x is None:
            raise not_found("member of staff", staff_id.strip().upper(),
                            "The register holds no member of staff with that id. Nothing else was looked up.")
        school = school_of(d(), x.get("school_id"))
        return {**x, "added_by_the_university": {"school": school["name"] if school else "a central office"}}

    decision_rules_read(app, st, path="/decisions/rules", op="get_records_decision_rules",
                        rule_set="rc_decision_rules", of_what="student records")

    for part in PARTS:
        part.install(app, ctx)
    return app

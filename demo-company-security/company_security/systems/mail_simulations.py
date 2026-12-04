"""Mail security, the simulation part: the simulation rules SE-PS-1 to SE-PS-5, the closed phishing simulations and
their results by department. One read summarises a simulation by department, the small departments merged into one
line, with the click rate, the report rate and the training proposed for each. Nothing here names a person, books
training or sends anything.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, percent
from ..seed_mail_simulations import CLICK_LIMIT, REPORT_FLOOR, SMALL
from ..seed_register import department_of, named
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("credential session", "short course", "report reminder", "no training")
PROPOSALS = (
    "for the awareness officer, book the credential session for each department marked credential session, then the "
    "rest of the plan",
    "for the awareness officer, book the short course for each department marked short course, then the rest of the "
    "plan",
    "for the awareness officer, send the reminder on the report button to each department marked report reminder",
    "for the awareness officer, record the results: no training is proposed")
DRAFTS = {"summary_drafts": "simulation_summaries"}


def pct(value) -> str:
    return f"{int(value) if value == int(value) else value}%"


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def simulation_or_404(ident: str) -> dict:
        r = d().get("ml_simulations", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("simulation", ident.strip().upper(),
                            "Mail security holds no phishing simulation with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def measured(item: str, title: str, source: str, n: int, clicked: int, entered: int, reported: int,
                 note: str) -> dict:
        click, report = percent(clicked, n), percent(reported, n)
        plan = []
        if entered:
            plan.append(f"the credential session, because {plural(entered, 'recipient')} entered a password on the "
                        "practice page")
        if click >= CLICK_LIMIT:
            edge = f", exactly the {pct(CLICK_LIMIT)} that counts" if click == CLICK_LIMIT else ""
            plan.append(f"the short course, because {pct(click)} clicked{edge}")
        if report < REPORT_FLOOR:
            plan.append(f"the reminder on the report button, because {pct(report)} reported, fewer than "
                        f"{pct(REPORT_FLOOR)}")
        standing = ("credential session" if entered else "short course" if click >= CLICK_LIMIT else
                    "report reminder" if report < REPORT_FLOOR else "no training")
        enough = (f" {pct(report)} reported, exactly the {pct(REPORT_FLOOR)} that is enough."
                  if report == REPORT_FLOOR else "")
        tail = f"Proposed: {'; '.join(plan)}." if plan else "No training is proposed."
        return measure(item, title, standing,
                       f"{title}{note}: {plural(n, 'mail')} delivered, {clicked} clicked ({pct(click)}), {entered} "
                       f"entered a password, {reported} reported ({pct(report)}). {tail}{enough}", source,
                       delivered=n, click_rate=click, report_rate=report)

    def whole(sim: dict) -> dict:
        results = [d()["ml_simulation_results"][x] for x in sim["result_ids"]]
        big = [r for r in results if r["delivered"] >= SMALL]
        small = [r for r in results if r["delivered"] < SMALL]
        rows = []
        for r in big:
            dep = department_of(d(), r["department_id"])
            note = f" (exactly {SMALL} recipients, shown on its own)" if r["delivered"] == SMALL else ""
            rows.append(measured(r["department_id"], dep["name"], r["id"], r["delivered"], r["clicked"],
                                 r["entered_a_password"], r["reported"], note))
        if small:
            rows.append(measured("small departments", "Small departments", join(r["id"] for r in small),
                                 sum(r["delivered"] for r in small), sum(r["clicked"] for r in small),
                                 sum(r["entered_a_password"] for r in small), sum(r["reported"] for r in small),
                                 f" ({plural(len(small), 'department')} with fewer than {SMALL} recipients each, "
                                 "merged so that no person can be read from the figures)"))
        rows.sort(key=lambda m: (MARKS.index(m["standing"]), -m["facts"]["click_rate"], m["item"]))
        total, clicked = sum(r["delivered"] for r in results), sum(r["clicked"] for r in results)
        reported = sum(r["reported"] for r in results)
        facts = [("simulation", sim["name"]), ("sent on", long_date(sim["sent_on"])),
                 ("closed on", long_date(sim["closed_on"])), ("owner", named(d(), sim["owner_id"])),
                 ("mails delivered", str(total)),
                 ("clicked", f"{clicked} ({pct(percent(clicked, total))})"),
                 ("reported", f"{reported} ({pct(percent(reported, total))})")]
        return {**received_only(sim, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, rows,
            decision_note="The system names no person and books no training: the awareness officer decides.")}

    @reg(app, "get", "/simulations/rules", "get_simulation_rules", "Get the phishing simulation rules",
         "Read the simulation rules SE-PS-1 to SE-PS-5 of the awareness standard, each with its id, title and words, "
         "with the size under which a department is merged, the click rate at which the short course is proposed and "
         "the report rate under which the reminder is proposed. It summarises no simulation.")
    def get_simulation_rules():
        return listing(list(d().get("ml_simulation_rules", {}).values()), small_department=SMALL,
                       click_limit_percent=CLICK_LIMIT, report_floor_percent=REPORT_FLOOR,
                       sentence="The simulation rules are SE-PS-1 to SE-PS-5: results by department, no individual "
                                "listed.")

    sid_p = Path(..., description="The simulation's id, for example SEPZ-21.")

    @reg(app, "get", "/simulations/{simulation_id}/results", "get_simulation_results",
         "Get one phishing simulation with its results by department",
         "Read one closed phishing simulation whole, in one call, with its results by department. First the simulation "
         "as held. Then, under added_by_the_company: the day of the review; the facts the reply opens with "
         "(simulation, sent on, closed on, owner, mails delivered, clicked, reported); and measures, one for each "
         "department and one for the small departments merged, each with a standing in the words of the marks "
         "(credential session, short course, report reminder, no training), a sentence with the mails delivered, the "
         "click rate, the passwords entered, the report rate and the training proposed, a source and the facts. "
         "Exactly 20% clicking counts for the short course, exactly 30% reporting is enough, and a department of "
         "exactly 5 is shown on its own. No person is named. The read changes nothing. An id the system does not "
         "hold answers 404 with the id written out.")
    def get_simulation_results(simulation_id: str = sid_p):
        return whole(simulation_or_404(simulation_id))

    draft_operations(app, st, path="/simulations/{simulation_id}/summaries", id_name="simulation_id",
                     id_example="SEPZ-21", record_or_404=simulation_or_404, field="summary_drafts",
                     label="simulation_summaries", what="simulation summary", list_op="list_simulation_summaries",
                     save_op="save_simulation_summary", for_whom="awareness officer", marks=MARKS,
                     proposals=PROPOSALS, item_words="a department", model_name="SimulationSummary",
                     unchanged="The simulation and its results are unchanged; no training is booked and no person is "
                               "named.")

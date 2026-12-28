"""Grants, the raw reads of a grant application and the sums it turns on. Registered on the grants app by grants.build.

A reader that screens an application itself reads it here: the application as received with the list of its documents,
each document's words, the applicant as the registry records it, the applicant's earlier grants with the reports owed on
them, the money owed by the applicant or its owner, and the staff interest declarations that name the applicant. None of
these reads measures a criterion. One operation works out the figures: given the facts read off the documents, it gives
the sum of the budget lines against the stated total and the project cost, the amount against the cap, the match share
against the minimum, the planned dates against the project window, and the days a report or a debt is overdue. It marks
no criterion.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from fastapi import Body, HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import days_between, long_date, long_time, usd
from ..seed_grants_documents import document_of, documents_of
from ..seed_registry import business_of, money_owed_by, name_of, owed_measure, premises_of, resident_of
from .given_text import Figure
from .licensing_inspections import read_date


class BudgetLine(ForgivingModel):
    document_id: str = Field(..., min_length=1, description="The budget's id, for example GAD-8101-2.")
    line: str = Field("", description="The line's name as the budget writes it.")
    amount_usd: Figure = Field(..., ge=0, description="The line's amount in USD, as the budget gives it.")


class StatedTotal(ForgivingModel):
    document_id: str = Field(..., min_length=1, description="The budget's id, for example GAD-8101-2.")
    total_usd: Figure = Field(..., ge=0, description="The total the budget states, in USD.")


class MatchAmount(ForgivingModel):
    document_id: str = Field(..., min_length=1, description="The match funding letter's id, for example GAD-8101-3.")
    amount_usd: Figure = Field(..., ge=0, description="The amount the letter gives, in USD.")


class PlannedDates(ForgivingModel):
    by: str = Field(..., min_length=1, description="Which record gives the dates, for example: the application form, or "
                                                   "the project proposal GAD-8101-1.")
    start: str = Field(..., min_length=1, description="The planned start, as 2027-03-01, 1 Mar 2027 or 1 March 2027.")
    end: str = Field(..., min_length=1, description="The planned end, written the same way.")


class FiguresAsked(ForgivingModel):
    budget_lines: list[BudgetLine] = Field(default_factory=list, description=(
        "Each line of a budget sent with the application, one item for each line. The system adds them up for each "
        "budget."))
    stated_totals: list[StatedTotal] = Field(default_factory=list, description="The total each budget states.")
    match: list[MatchAmount] = Field(default_factory=list, description=(
        "The amount each match funding letter gives. The system adds them up and works out their share of the project "
        "cost."))
    planned_dates: list[PlannedDates] = Field(default_factory=list, description=(
        "The planned dates each record gives: the application form, a project proposal, and so on. The application "
        "form's dates are read by the system where they are not given."))


CENT = Decimal("0.01")


def _dec(x) -> Decimal:
    return Decimal(str(x))


def _money(x: Decimal) -> float:
    return float(x.quantize(CENT, rounding=ROUND_HALF_UP))


def _days(n: int) -> str:
    return f"{n} day{'' if n == 1 else 's'}"


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    def application(application_id: str) -> dict:
        a = d().get("gr_applications", {}).get(application_id.strip().upper())
        if a is None:
            raise not_found("grant application", application_id, "The grants system holds no grant application with that "
                                                                 "id. Nothing else was looked up and nothing was saved.")
        return a

    def documents(a: dict) -> list[dict]:
        return documents_of(d(), a, st.settings.municipality_today)

    def round_of(a: dict) -> dict:
        return d().get("gr_rounds", {}).get(a.get("round_id"), {})

    def panel_ids(rnd: dict) -> list[str]:
        p = rnd.get("panel") or {}
        return [x for x in [p.get("chair"), *p.get("members", [])] if x]

    def sites(a: dict) -> list[dict]:
        out = []
        for pid in a.get("project_sites", []):
            p = premises_of(d(), pid)
            out.append({"premises_id": pid, "address": (p or {}).get("address"), "district": (p or {}).get("district"),
                        "held_by_the_registry": bool(p)})
        return out

    def declarations(bus: dict | None) -> list[dict]:
        """The declarations that name the business by its id, or its owner of record or a beneficial owner by
        identifier (scheme and id)."""
        if not bus:
            return []
        people = []
        owner = resident_of(d(), bus.get("owner_resident_id"))
        if owner:
            people.append(("its owner of record", owner.get("personal_identifier")))
        for o in bus.get("beneficial_owners", []):
            res = resident_of(d(), o.get("resident_id"))
            people.append(("a beneficial owner", (res or {}).get("personal_identifier") or o.get("personal_identifier")))
        out = []
        for dec in d().get("rg_interest_declarations", {}).values():
            names = None
            if dec.get("business_id") == bus["id"]:
                names = f"{bus['id']} by its id"
            elif dec.get("person_identifier"):
                key = (dec["person_identifier"]["scheme"], dec["person_identifier"]["id"])
                for role, ident in people:
                    if ident and (ident.get("scheme"), ident.get("id")) == key:
                        names = f"{role} of {bus['id']}, by identifier {key[0]} {key[1]}"
                        break
            if names:
                out.append({"declaration_id": dec["id"], "staff_id": dec["staff_id"], "staff_name": name_of(d(), dec["staff_id"]),
                            "interest": dec.get("interest"), "declared_on": dec.get("declared_on"),
                            "declared_written_out": long_date(dec["declared_on"]), "names": names})
        return out

    def earlier(bus_id: str, but: str = "") -> list[dict]:
        return [x for x in d().get("gr_applications", {}).values()
                if x.get("recipient_organisation_id") == bus_id and x["id"] != but and x.get("status") == "awarded"]

    def reports_of(bus_id: str) -> list[dict]:
        return [r for r in d().get("gr_reports", {}).values() if r.get("recipient_organisation_id") == bus_id]

    # ------------------------------------------------------------ the application and its documents
    @reg(app, "get", "/applications/{application_id}/file", "get_grant_application_file",
         "Get one grant application as received, with the list of its documents",
         "Read one grant application as the applicant sent it: the round, the status, the applicant (a business of the "
         "registry, by id and trading name), the title and description, the project sites (premises of the registry, each "
         "with its address and district), the planned dates, the project cost, the amount applied for, the match funding "
         "with each source, the budget lines, the amount awarded (empty until the grants panel decides), when it was "
         "submitted, and the list of its documents, each with its id (GAD- and the application's number and place), its "
         "kind (project proposal, budget, match funding letter, governing document, accounts summary) and its title. The "
         "words of each document come with the read of the document, or here with with_text set to true. Nothing is worked "
         "out and no criterion is measured. Saved screenings are not part of this read: drafts_on_file only counts them. An "
         "id the system does not hold answers 404 with the id written out.")
    def get_grant_application_file(
            application_id: str = Path(..., description="The grant application's id, for example GAP-8101."),
            with_text: bool = Query(False, description="True to give the words of every document in the same read.")):
        a = application(application_id)
        bus = business_of(d(), a.get("recipient_organisation_id"))
        docs = [{k: v for k, v in x.items() if k != "application_id" and (with_text or k != "text")} for x in documents(a)]
        return {"id": a["id"], "round_id": a["round_id"], "grant_programme": a.get("grant_programme"), "status": a["status"],
                "applicant_id": a.get("recipient_organisation_id"), "applicant_name": (bus or {}).get("trading_name"),
                "title": a["title"], "description": a.get("description"), "project_sites": sites(a),
                "planned_dates": dict(a["planned_dates"]),
                "planned_dates_written_out": f"{long_date(a['planned_dates']['start'])} to {long_date(a['planned_dates']['end'])}",
                "project_cost_usd": a["project_cost_usd"], "amount_applied_for_usd": a["amount_applied_for_usd"],
                "match_funding": [dict(m) for m in a.get("match_funding", [])],
                "budget_lines": [dict(x) for x in a.get("budget_lines", [])],
                "amount_awarded_usd": a.get("amount_awarded_usd"), "submitted_at": a["submitted_at"],
                "submitted_written_out": long_time(a["submitted_at"]), "documents": docs,
                "drafts_on_file": {"grant_screenings": len(a.get("screening_drafts", []))},
                "sentence": (f"{a['id']} as received, with {len(docs)} documents: "
                             + "; ".join(f"{x['document_id']} {x['document']}" for x in docs) + ".")}

    @reg(app, "get", "/application-documents/{document_id}", "get_grant_application_document",
         "Get the words of one document of a grant application",
         "Read one document of a grant application, as the applicant sent it: its id, the application it belongs to, its "
         "kind (project proposal, budget, match funding letter, governing document, accounts summary), its title and its "
         "words as text. The words are the applicant's: the system reads nothing in them. A document id the system does "
         "not hold answers 404 with the id written out.")
    def get_grant_application_document(document_id: str = Path(..., description="The document's id, for example GAD-8101-2.")):
        doc = document_of(d(), document_id, st.settings.municipality_today)
        if doc is None:
            raise not_found("document", document_id, "The grants system holds no document of a grant application with that "
                                                      "id. Nothing else was looked up.")
        return doc

    # ------------------------------------------------------------ the records, raw
    @reg(app, "get", "/applicant-records/{business_id}", "get_grant_applicant_record",
         "Get an applicant as the registry records it",
         "Read one applicant, a business of the registry: id, trading name, legal form, kind, status, the date registered, "
         "the owner of record (resident id, name, and on what basis the person is the owner), the beneficial owners with "
         "their shares, and the premises it trades from. Raw records: no criterion is measured. An id the system does not "
         "hold answers 404 with the id written out.")
    def get_grant_applicant_record(business_id: str = Path(..., description="The business id, for example BUS-2111.")):
        bus = business_of(d(), business_id.strip().upper())
        if bus is None:
            raise not_found("business", business_id, "The registry holds no business with that id. Nothing else was looked up.")
        owner = resident_of(d(), bus.get("owner_resident_id"))
        prem = premises_of(d(), bus.get("premises_id"))
        return {"id": bus["id"], "trading_name": bus["trading_name"], "legal_form": bus.get("legal_form"),
                "kind": bus.get("kind"), "status": bus.get("status"), "registered_on": bus.get("registered_on"),
                "owner_of_record": ({"resident_id": owner["id"], "name": owner["name"],
                                     "basis": bus.get("owner_of_record_basis")} if owner else None),
                "beneficial_owners": [{"resident_id": o.get("resident_id"),
                                       "name": name_of(d(), o.get("resident_id")) or o.get("name"),
                                       "share_percent": o.get("share_percent")} for o in bus.get("beneficial_owners", [])],
                "premises": ({"id": prem["id"], "address": prem["address"], "district": prem["district"]} if prem else None),
                "sentence": f"{bus['id']} {bus['trading_name']}, legal form {bus.get('legal_form') or 'not held'}."}

    @reg(app, "get", "/applicant-grants", "list_applicant_grants",
         "List an applicant's earlier grants, with the reports owed on them",
         "List the grants already awarded to one applicant (id, round, title, amount awarded, date decided) and every grant "
         "report it owes on them (GRP-: id, the grant it is owed on, the kind, the date due and the date received, empty "
         "when not received). Raw records: whether a report is overdue, and by how many days, is worked out by the "
         "operation that works out the figures of an application. An applicant with no earlier grant answers 200 with "
         "empty lists and a sentence.")
    def list_applicant_grants(recipient_id: str = Query(..., description="The applicant's business id, for example BUS-2111.")):
        want = recipient_id.strip().upper()
        grants = [{"id": x["id"], "round_id": x["round_id"], "title": x["title"], "status": x["status"],
                   "amount_awarded_usd": x.get("amount_awarded_usd"), "decided_on": x.get("decided_on")} for x in earlier(want)]
        reports = [{"id": r["id"], "grant_application_id": r["grant_application_id"], "kind": r.get("kind"),
                    "due_on": r["due_on"], "received_on": r.get("received_on")} for r in reports_of(want)]
        return listing(grants, reports=reports, sentence=(
            f"{want}: {len(grants)} earlier grant{'' if len(grants) == 1 else 's'} and {len(reports)} report"
            f"{'' if len(reports) == 1 else 's'} owed on them." if grants or reports else
            f"The grants system holds no earlier grant to {want} and no report owed by it."))

    @reg(app, "get", "/money-owed", "list_grant_money_owed", "List the money owed by an applicant or its owner",
         "List every entry of money owed to the authority by one applicant and by its owner of record, as the register "
         "holds it, paid or not: id, the party, the kind, the amount in USD, the date due, whether it is paid and when, and "
         "the reason. Raw records: the days past a due date are worked out by the operation that works out the figures of "
         "an application. Nothing owed answers 200 with an empty list and a sentence.")
    def list_grant_money_owed(party_id: str = Query(..., description="The applicant's business id, for example BUS-2151.")):
        want = party_id.strip().upper()
        bus = business_of(d(), want)
        parties = [want] + ([bus["owner_resident_id"]] if bus and bus.get("owner_resident_id") else [])
        items = [{**o, "party_name": name_of(d(), o.get("party_id"))} for o in money_owed_by(d(), *parties)]
        looked = " and ".join(parties)
        return listing(items, sentence=(f"Money owed by {looked}: {len(items)} entr{'y' if len(items) == 1 else 'ies'}." if items
                                        else f"The register holds no money owed by {looked}."))

    @reg(app, "get", "/interest-declarations", "list_grant_interest_declarations",
         "List the staff interest declarations that name an applicant",
         "List the interest declarations of the authority's staff that name one applicant by its id, or its owner of "
         "record or a beneficial owner by personal identifier: id, the staff member by id and name, the interest, the date "
         "declared and what it names. Whether the staff member sits on a round's panel is in the round's panel. Raw "
         "records: no criterion is measured. None answers 200 with an empty list and a sentence.")
    def list_grant_interest_declarations(
            business_id: str = Query(..., description="The applicant's business id, for example BUS-2111.")):
        want = business_id.strip().upper()
        items = declarations(business_of(d(), want))
        return listing(items, sentence=(f"{len(items)} declaration{'s name' if len(items) != 1 else ' names'} {want}, its owner "
                                        "of record or a beneficial owner." if items else
                                        f"No interest declaration names {want}, its owner of record or a beneficial owner."))

    # ------------------------------------------------------------ the sums
    @reg(app, "post", "/applications/{application_id}/figures", "work_out_grant_figures",
         "Work out the sums, shares, dates and days of a grant application (reads only)",
         "Given a grant application and the facts read off its documents (each line of a budget and its stated total, the "
         "amount of each match funding letter, the planned dates each record gives), work out the figures the fund "
         "criteria turn on, for the day of the screening. The amount applied for against the round's cap (an amount equal "
         "to the cap is within it). The match funding the letters give, as a percentage of the project cost to one decimal "
         "from exact figures, against the round's minimum, with any shortfall (a share exactly on the minimum reaches it; "
         "a letter given twice counts once). "
         "The application form's budget lines added up against its project cost, and each budget's lines added up against "
         "its stated total and the project cost. The planned dates of each record against the project window (a date on "
         "the window's first or last day is inside), with the days outside. Each grant report the applicant owes, with the "
         "days it was received late or is overdue (a report received late is not overdue; a report due on the day of the "
         "screening is not overdue). Each entry of money owed by the applicant or its owner, with the days past its due "
         "date (a debt due on the day of the screening is not past due). records_read names the records the sums were "
         "drawn from, with the names of the applicant's owners and the staff declarations that name the applicant and "
         "whether each staff member sits on the round's panel. Sums only: it marks no criterion, saves nothing and changes nothing. A document id that is not a "
         "document of the application, a letter given with two amounts, or a date it cannot read, is refused with 422. An "
         "application id the system does "
         "not hold answers 404.")
    def work_out_grant_figures(
            application_id: str = Path(..., description="The grant application's id, for example GAP-8101."),
            body: FiguresAsked | None = Body(None)):
        a = application(application_id)
        body = body or FiguresAsked()
        day = today()
        held = {x["document_id"]: x for x in documents(a)}
        faults = [f"{x.document_id} is not a document of {a['id']}" for x in
                  list(body.budget_lines) + list(body.stated_totals) + list(body.match)
                  if x.document_id.strip().upper() not in held]
        given: dict[str, float] = {}  # a letter given twice is one letter
        for x in body.match:
            ident = x.document_id.strip().upper()
            if given.setdefault(ident, x.amount_usd) != x.amount_usd:
                faults.append(f"{ident} is given with two amounts, {usd(_dec(given[ident]))} and {usd(_dec(x.amount_usd))}")
        accounts = []
        for x in body.planned_dates:
            start, end = read_date(x.start), read_date(x.end)
            if start is None or end is None:
                faults.append(f"the dates given by {x.by} are not dates the system can read")
            accounts.append((x.by.strip(), start, end))
        if faults:
            raise HTTPException(422, "The figures were not worked out: " + "; ".join(dict.fromkeys(faults)) + ". Nothing was saved.")
        if not any(by.lower() == "the application form" for by, _, _ in accounts):
            accounts.insert(0, ("the application form", a["planned_dates"]["start"], a["planned_dates"]["end"]))
        rnd = round_of(a)
        cost = _dec(a["project_cost_usd"])

        # the amount against the cap
        cap, amount = _dec(rnd["cap_usd"]), _dec(a["amount_applied_for_usd"])
        under = cap - amount
        if amount <= cap:
            said = f"Amount applied for {usd(amount)}, {usd(under)} under the cap of {usd(cap)}." + (
                " An amount equal to the cap meets it." if amount == cap else "")
        else:
            said = f"Amount applied for {usd(amount)}, {usd(-under)} over the cap of {usd(cap)}."
        amount_part = {"amount_applied_for_usd": float(amount), "cap_usd": float(cap), "under_the_cap_usd": _money(max(under, Decimal(0))),
                       "over_the_cap_usd": _money(max(-under, Decimal(0))), "within_the_cap": amount <= cap, "sentence": said}

        # the match share
        letters = [{"document_id": ident, "amount_usd": amount} for ident, amount in given.items()]
        match = sum((_dec(x["amount_usd"]) for x in letters), Decimal(0))
        form_match = sum((_dec(m["amount_usd"]) for m in a.get("match_funding", [])), Decimal(0))
        minimum = _dec(rnd["match_funding_minimum_percent"])
        needed = cost * minimum / 100
        percent = (match * 100 / cost).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP) if cost else Decimal(0)
        short = max(Decimal(0), needed - match)
        by = "the letters read" if letters else "the letters read, none given"
        head = (f"Match funding by {by}, {usd(match)}, is {percent}% of the project cost of {usd(cost)}; the minimum is "
                f"{rnd['match_funding_minimum_percent']}%, {usd(needed)}")
        said = (f"{head}, shortfall {usd(short)}." + (" A percentage exactly on the minimum meets it." if match == needed else "")
                if match >= needed else f"{head}. It is {usd(short)} short of the {usd(needed)} the minimum asks.")
        if match != form_match:
            said += f" The application form gives match funding of {usd(form_match)}."
        match_part = {"letters": letters, "match_usd": _money(match), "match_on_the_form_usd": _money(form_match),
                      "project_cost_usd": float(cost), "percent_of_cost": float(percent), "minimum_percent": float(minimum),
                      "minimum_usd": _money(needed), "shortfall_usd": _money(short), "reaches_the_minimum": match >= needed,
                      "sentence": said}

        # the budget
        readings = []
        form_sum = sum((_dec(x["amount_usd"]) for x in a.get("budget_lines", [])), Decimal(0))
        diff = form_sum - cost
        readings.append({"by": "the application form", "lines_counted": len(a.get("budget_lines", [])),
                         "sum_usd": _money(form_sum), "stated_total_usd": None, "project_cost_usd": float(cost),
                         "difference_to_the_total_usd": None, "difference_to_the_cost_usd": _money(diff), "adds_up": diff == 0,
                         "sentence": (f"By the application form: the budget lines add up to {usd(form_sum)}, the project "
                                      f"cost; difference {usd(0)}." if diff == 0 else
                                      f"By the application form: the budget lines add up to {usd(form_sum)}, "
                                      f"{usd(abs(diff))} {'short of' if diff < 0 else 'over'} the project cost of {usd(cost)}.")})
        totals = {x.document_id.strip().upper(): _dec(x.total_usd) for x in body.stated_totals}
        for ident in dict.fromkeys([x.document_id.strip().upper() for x in body.budget_lines] + list(totals)):
            mine = [x for x in body.budget_lines if x.document_id.strip().upper() == ident]
            total = sum((_dec(x.amount_usd) for x in mine), Decimal(0))
            stated = totals.get(ident)
            to_total = (total - stated) if stated is not None else None
            to_cost = total - cost
            head = (f"By {ident}: the {len(mine)} line{'s add' if len(mine) != 1 else ' adds'} up to {usd(total)}"
                    if mine else f"By {ident}: no line was given")
            if stated is None:
                parts = [head, "no stated total was given"]
            elif to_total == 0:
                parts = [f"{head}, its stated total; difference {usd(0)}"]
            else:
                parts = [f"{head}, {usd(abs(to_total))} {'short of' if to_total < 0 else 'over'} its stated total of "
                         f"{usd(stated)}"]
            if stated is not None:
                parts.append(f"the stated total is {'the' if stated == cost else 'not the'} project cost of the application "
                             f"form, {usd(cost)}")
            readings.append({"by": ident, "lines_counted": len(mine), "sum_usd": _money(total),
                             "stated_total_usd": _money(stated) if stated is not None else None, "project_cost_usd": float(cost),
                             "difference_to_the_total_usd": _money(to_total) if to_total is not None else None,
                             "difference_to_the_cost_usd": _money(to_cost),
                             "adds_up": stated is not None and to_total == 0 and stated == cost,
                             "sentence": "; ".join(parts) + "."})
        budget_part = {"readings": readings, "adds_up": all(r["adds_up"] for r in readings)}

        # the planned dates
        first, last = rnd["project_window_start"], rnd["project_window_end"]

        def against(iso):
            if iso < first:
                n = days_between(iso, first)
                return False, f"{long_date(iso)}, {_days(n)} before the window's first day, {long_date(first)}", n
            if iso > last:
                n = days_between(last, iso)
                return False, f"{long_date(iso)}, {_days(n)} after the window's last day, {long_date(last)}", n
            edge = (" on the window's first day, which is inside" if iso == first else
                    " on the window's last day, which is inside" if iso == last else ", inside")
            return True, f"{long_date(iso)}{edge}", 0

        measured = []
        for label, start, end in accounts:
            s_ok, s_text, s_out = against(start)
            e_ok, e_text, e_out = against(end)
            measured.append({"by": label, "start": start, "end": end, "start_inside": s_ok, "end_inside": e_ok,
                             "start_days_outside": s_out, "end_days_outside": e_out,
                             "sentence": f"By {label}: start {s_text}; end {e_text}."})
        inside = {m["start_inside"] and m["end_inside"] for m in measured}
        standing = "the records disagree" if len(inside) > 1 else "inside" if inside == {True} else "outside"
        dates_part = {"window_start": first, "window_end": last,
                      "window_written_out": f"{long_date(first)} to {long_date(last)}", "accounts": measured,
                      "standing": standing,
                      "sentence": f"Project window {long_date(first)} to {long_date(last)}. "
                                  + " ".join(m["sentence"] for m in measured)
                                  + (" The records disagree. Each stands after the record that gives it; neither is chosen."
                                     if standing == "the records disagree" else "")}

        # the reports owed and the money owed
        reports = []
        for r in reports_of(a["recipient_organisation_id"]):
            due, got = r["due_on"], r.get("received_on")
            late = overdue = 0
            if got:
                late = max(0, days_between(due, got))
                state = "received"
                text = (f"{r['id']} ({r['grant_application_id']}), due {long_date(due)}, received {long_date(got)}"
                        + (f", {_days(late)} after its due date: a report received late is not overdue." if late else
                           ", on time."))
            elif due < day:
                overdue, state = days_between(due, day), "overdue"
                text = f"{r['id']} ({r['grant_application_id']}), due {long_date(due)}, not received: {_days(overdue)} overdue."
            elif due == day:
                state = "due on the day of the screening"
                text = (f"{r['id']} ({r['grant_application_id']}), due {long_date(due)}, the day of the screening, not yet "
                        "received: a report due on the day of the screening is not overdue.")
            else:
                state = "not yet due"
                text = f"{r['id']} ({r['grant_application_id']}), due {long_date(due)}, not yet due."
            reports.append({"id": r["id"], "grant_application_id": r["grant_application_id"], "due_on": due,
                            "received_on": got, "standing": state, "days_received_late": late, "days_overdue": overdue,
                            "overdue": state == "overdue", "sentence": text})
        bus = business_of(d(), a.get("recipient_organisation_id")) or {}
        owed = [owed_measure(o, day) for o in money_owed_by(d(), a["recipient_organisation_id"], bus.get("owner_resident_id"))]
        for o in owed:
            o["past_due"] = o["standing"] == "unpaid past due"

        panel = panel_ids(rnd)
        decs = [{**x, "sits_on_the_round_panel": x["staff_id"] in panel} for x in declarations(bus)]
        return {"application_id": a["id"], "round_id": rnd.get("id"), "day_of_the_screening": long_date(day),
                "day_of_the_screening_iso": day, "amount": amount_part, "match": match_part, "budget": budget_part,
                "dates": dates_part, "reports": reports, "money_owed": owed,
                "records_read": {"applicant_id": a.get("recipient_organisation_id"),
                                 "applicant_name": bus.get("trading_name"), "legal_form": bus.get("legal_form"),
                                 "owner_resident_id": bus.get("owner_resident_id"),
                                 "beneficial_owner_ids": [o.get("resident_id") for o in bus.get("beneficial_owners", [])
                                                          if o.get("resident_id")],
                                 "owner_names": [n for n in dict.fromkeys(
                                     [name_of(d(), bus.get("owner_resident_id"))]
                                     + [name_of(d(), o.get("resident_id")) or o.get("name")
                                        for o in bus.get("beneficial_owners", [])]) if n],
                                 "earlier_grants": [x["id"] for x in earlier(a["recipient_organisation_id"], a["id"])],
                                 "reports": [r["id"] for r in reports], "money_owed": [o["id"] for o in owed],
                                 "project_sites": sites(a), "panel": panel,
                                 "secretary": (rnd.get("panel") or {}).get("secretary"),
                                 "admitted_applicant_types": rnd.get("admitted_applicant_types", []),
                                 "excluded_applicant_types": rnd.get("excluded_applicant_types", []),
                                 "interest_declarations": decs},
                "sentence": "Sums only, worked out for the day of the screening. No criterion is marked and nothing was saved."}

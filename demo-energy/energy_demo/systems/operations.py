"""Operations: control of work and management of change on the Tolland Alpha installation.

It holds the people with their competences, the permits to work with their isolations and gas tests, the control of work
rules CW-1 to CW-6, the changes with their reviews and approvals, and the management of change procedure MC-1 to MC-6.
The checks of a permit (operations_permits) and of a change (operations_changes) register their operations on this app.
Nothing here authorises a permit, approves a change or declares anything safe.
"""

from __future__ import annotations

from fastapi import HTTPException, Path, Query

from ..common import Ctx, listing, make_subapp, reg
from . import operations_changes, operations_overrides, operations_permits, operations_shifts
from .shared import plural, words

KEY = "operations"
TITLE = "Operations"
LINE = ("Control of work and management of change: the people with their competences, permits to work with their isolations "
        "and gas tests, the control of work rules, changes with their reviews and approvals, and the change procedure.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The operations system of the simulated oil and gas company. It holds the people of the Tolland Alpha installation with "
        "their competences and expiry dates, the permits to work (hot work, cold work, confined space entry and others) with "
        "their isolation points and certificates, gas tests and task risk assessments, the control of work rules CW-1 to CW-6, "
        "the changes with their risk class, reviews, approvals and documents, and the management of change procedure MC-1 to "
        "MC-6, the override and inhibit register of each area with the safety system override rules SBR-1 to SBR-5, and the "
        "log of each shift with its live permits, overrides, standing alarms, production and events, with the shift handover "
        "rules SHR-1 to SHR-5. The "
        "saves are drafts. Nothing here authorises a permit, approves a change or declares anything safe."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def one(records: str, kind: str, ident: str) -> dict:
        r = d().get(records, {}).get(ident.strip().upper())
        if r is None:
            raise HTTPException(404, f"No {kind} with id {ident.strip().upper()}. The operations system holds no {kind} with "
                                     "that id. Nothing else was looked up and nothing was saved.")
        return {k: v for k, v in r.items() if not k.endswith("_drafts")}

    @reg(app, "get", "/people", "list_people", "List the people of the installation with their competences",
         "List the people of the Tolland Alpha installation as held: id, name, role, installation and competences, each with "
         "the competence and its expiry date. A competence is in date on its expiry date. Words match any word of the id, the "
         "name, the role or a competence; with no words everyone is listed. It reads only.")
    def list_people(q: str | None = Query(None, description="Words to look for, for example gas tester. Any word matches.")):
        want = set(words(q))
        items = [p for p in d()["op_people"].values() if not want or want & set(words(
            " ".join([p["id"], p["name"], p["role"]] + [c["competence"] for c in p["competences"]])))]
        return listing(items, sentence=f"Found {plural(len(items), 'person', 'people')}.")

    @reg(app, "get", "/people/{person_id}", "get_person", "Get one person with their competences",
         "Read one person as held: id, name, role, installation and each competence with its expiry date. An id the system "
         "does not hold answers 404 with the id written out. It reads only.")
    def get_person(person_id: str = Path(..., description="The person's id, for example PER-3001.")):
        return one("op_people", "person", person_id)

    @reg(app, "get", "/control-of-work-rules", "get_control_of_work_rules", "Get the control of work rules CW-1 to CW-6",
         "Read the control of work rules CW-1 to CW-6, each with its id, title and words. It judges no permit: the review read "
         "of a permit does that.")
    def get_control_of_work_rules():
        return listing(list(d()["op_control_of_work_rules"].values()), sentence="The control of work rules are CW-1 to CW-6.")

    @reg(app, "get", "/permits/{permit_id}", "get_permit", "Get one permit to work as held",
         "Read one permit to work as held: id, permit type, installation, asset, area, description, performing authority, gas "
         "tester, start and end, each isolation point with its certificate and who verified it and when, each gas test with "
         "its readings, the task risk assessment and the status (requested or live). Nothing is worked out here: the review "
         "read does that. An id the system does not hold answers 404 with the id written out.")
    def get_permit(permit_id: str = Path(..., description="The permit's id, for example PTW-4101.")):
        return one("op_permits", "permit to work", permit_id)

    @reg(app, "get", "/change-procedure", "get_change_procedure", "Get the management of change procedure MC-1 to MC-6",
         "Read the management of change procedure MC-1 to MC-6, each with its id, title and words, and the reviews and "
         "approvals each risk class needs. It judges no change: the review read of a change does that.")
    def get_change_procedure():
        return listing(list(d()["op_change_procedure"].values()), sentence="The procedure is MC-1 to MC-6.")

    @reg(app, "get", "/changes/{change_id}", "get_change", "Get one change request as held",
         "Read one change request as held: id, title, change type (permanent or temporary), risk class, asset, owner, start "
         "and end dates, status, each review and approval recorded with who and when, the documents to update and any "
         "pre-start-up review. Nothing is worked out here: the review read does that. An id the system does not hold answers "
         "404 with the id written out.")
    def get_change(change_id: str = Path(..., description="The change's id, for example MOC-3101.")):
        return one("op_changes", "change request", change_id)

    operations_permits.register(app, ctx)
    operations_changes.register(app, ctx)
    operations_overrides.register(app, ctx)
    operations_shifts.register(app, ctx)
    return app

"""Data warehouse, the grants part: the recertification rules DT-RA-1 to DT-RA-4, the grants on restricted and personal
tables and the recertifications. One read gives each grant on one data owner's sensitive tables measured: in use,
unused for 90 days or more, or held by someone whose department has changed since it was granted. Nothing here revokes,
keeps or changes a grant.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_catalogue_tables import table_words
from ..seed_common import days_between, long_date, long_time
from ..seed_register import department_of, employee_of, named
from ..seed_warehouse_grants import WINDOW
from .shared import draft_operations, measure, received_only, worked

MARKS = ("in use", "unused", "role changed")
PROPOSALS = ("for the data owner, revoke or keep each grant whose holder's role has changed",
             "for the data owner, revoke or keep each grant unused for 90 days",
             "for the data owner, confirm the grants: each is in use by a holder whose role has not changed")
DRAFTS = {"recert_drafts": "recertification_lists"}
SENSITIVE = ("restricted", "personal")


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def recert_or_404(ident: str) -> dict:
        r = d().get("wh_recertifications", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("access recertification", ident.strip().upper(),
                            "The data warehouse holds no access recertification with that id. Nothing else was looked "
                            "up and nothing was saved.")
        return r

    def dep_words(dep_id: str) -> str:
        dep = department_of(d(), dep_id)
        return f"{dep_id} {dep['name']}" if dep else dep_id

    def policy_for(classification: str) -> dict:
        return next(p for p in d()["wh_access_policy"].values() if p["classification"] == classification)

    def whole(r: dict) -> dict:
        today = st.settings.company_today.isoformat()
        tables = {t["id"]: t for t in d()["ca_tables"].values()
                  if t["owner_id"] == r["owner_id"] and t["classification"] in SENSITIVE}
        # left out: a grant revoked in another recertification and not decided on in this one, and one
        # made by an access request since this one opened
        mine = {x["item"] for x in r.get("grant_decisions", [])}
        grants = [g for g in d().get("wh_grants", {}).values() if g["table_id"] in tables and (g["id"] in mine or not (
            g.get("revoked_on") or g.get("access_request_id") and g["granted_at"][:10] >= r["opened_at"][:10]))]
        rows = []
        for g in grants:
            t = tables[g["table_id"]]
            holder = employee_of(d(), g["holder_id"]) or {}
            now_dep = holder.get("department_id")
            if g["last_used_at"]:
                idle = days_between(g["last_used_at"], today)
                use = (f"last used {long_date(g['last_used_at'])}, {idle} day{'' if idle == 1 else 's'} before the "
                       f"recertification")
            else:
                idle = days_between(g["granted_at"], today)
                use = (f"never used since it was granted {long_date(g['granted_at'])}, {idle} days before the "
                       f"recertification")
            head = (f"{g['id']}: {named(d(), g['holder_id'])}, {holder.get('title', '')}, reads "
                    f"{table_words(d(), t['id'])} ({t['classification']}); {use}")
            if now_dep != g["department_at_grant"]:
                p = policy_for(t["classification"])
                allowed = p["departments"] == "every department" or now_dep in p["departments"]
                listed = (f"the access policy {p['id']} lists it for {t['classification']} data" if allowed else
                          f"the access policy {p['id']} does not list it for {t['classification']} data")
                rows.append(measure(g["id"], f"{g['holder_id']} on {t['id']}", "role changed",
                                    f"{head}. It was granted when the holder was in {dep_words(g['department_at_grant'])}; "
                                    f"the holder is now in {dep_words(now_dep)}, and {listed}.", g["id"], idle=idle))
            elif idle >= WINDOW:
                edge = ", exactly the 90 days that make it unused" if idle == WINDOW else ""
                rows.append(measure(g["id"], f"{g['holder_id']} on {t['id']}", "unused",
                                    f"{head}{edge}: no use for {WINDOW} days or more.", g["id"], idle=idle))
            else:
                rows.append(measure(g["id"], f"{g['holder_id']} on {t['id']}", "in use",
                                    f"{head}: in use, and the holder is still in {dep_words(now_dep)}.", g["id"],
                                    idle=idle))
        facts = [("data owner", named(d(), r["owner_id"])),
                 ("sensitive tables", ", ".join(f"{t['id']} {t['name']}" for t in tables.values())),
                 ("grants", str(len(grants))), ("opened", long_time(r["opened_at"])), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today), facts, rows,
            decision_note="The system revokes and keeps no grant: the data owner decides.")}

    @reg(app, "get", "/recertifications/rules", "get_recertification_rules",
         "Get the rules of a sensitive data access recertification",
         "Read the rules of a sensitive data access recertification, DT-RA-1 to DT-RA-4, each with its id, title and "
         "words: in scope, unused, role changed and decision. It judges no recertification.")
    def get_recertification_rules():
        return listing(list(d().get("wh_recert_rules", {}).values()),
                       sentence="The rules of a sensitive data access recertification are DT-RA-1 to DT-RA-4.")

    @reg(app, "get", "/grants", "list_grants", "List the grants on restricted and personal tables",
         "List the grants of read access on restricted and personal tables: id, holder_id, table_id, "
         "department_at_grant, granted_at and last_used_at (null where never used). A grant made by an access request also "
         "gives columns, ends_on and access_request_id, and a revoked one gives revoked_on and revoked_in, the "
         "recertification. No filter. It reads only.")
    def list_grants():
        items = list(d().get("wh_grants", {}).values())
        return listing(items, sentence=f"The warehouse holds {len(items)} grants on sensitive tables.")

    rid_p = Path(..., description="The recertification's id, for example DTRT-501.")

    @reg(app, "get", "/recertifications/{recertification_id}/review", "get_recertification_review",
         "Get one recertification with each grant on the owner's sensitive tables measured",
         "Read one access recertification whole, in one call. First the recertification as opened: its data owner, when "
         "and its status. Then, under added_by_the_company: the day of the review; the facts the reply opens with (data "
         "owner, sensitive tables, grants, opened, status); and measures, one for each grant of read access on the "
         "owner's restricted and personal tables, each with the grant's id as the item, the holder and table as the "
         "title, a standing in the words of the marks (in use, unused, role changed), a sentence with the holder, the "
         "last use and the department then and now, and a source. A grant last used exactly 90 days before is unused. "
         "A grant revoked in another recertification is left out, unless this one has decided on it, and so is "
         "one made by an access request on the day the recertification opened or after it. The "
         "decisions made on its grants are in grant_decisions, once there is one. "
         "The read changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_recertification_review(recertification_id: str = rid_p):
        return whole(recert_or_404(recertification_id))

    draft_operations(app, st, path="/recertifications/{recertification_id}/lists", id_name="recertification_id",
                     id_example="DTRT-501", record_or_404=recert_or_404, review_of=whole, field="recert_drafts",
                     label="recertification_lists", what="recertification list", list_op="list_recertification_lists",
                     save_op="save_recertification_list", for_whom="data owner", marks=MARKS, proposals=PROPOSALS,
                     item_words="a grant", model_name="RecertificationList",
                     unchanged="Every grant is unchanged; none is revoked.")

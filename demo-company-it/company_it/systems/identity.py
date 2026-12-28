"""Identity: the directory and identity governance system. The base holds the register (a copy of Tarnwell Group's), the
groups, the business systems with their owners, the role profiles and the accounts with their memberships. Each agent's
part registers its own operations on the same app: reset requests, access requests, the HR feed of joiners, movers and
leavers, access reviews and contractor accounts.
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_identity import account_of, accounts_of_employee, group_of, memberships_of
from ..seed_register import department_of, employee_of, named
from .shared import parts_of

KEY = "identity"
TITLE = "Identity and access"
LINE = ("The directory and identity governance system: people, accounts and their groups, business systems, role "
        "profiles, and the reset requests, access requests, joiners, movers, leavers and reviews the agents read.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The directory and identity governance system of the simulated company. It holds a copy of the company's register "
        "(entities, departments, cost centres, employees), the directory groups with their business system and "
        "sensitivity, the business systems with their owners, the role profiles of each department, and the accounts "
        "with their group memberships and sign-in methods. Beside them it holds the records each agent reads, under "
        "added_by_the_company with every rule measured. The saves are drafts for a named person. Access is "
        "granted or removed only by an operation marked (change), in the name of a member of staff: "
        "get_identity_authority_rules says who decides. No operation resets a password or disables an account."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def with_groups(account: dict) -> dict:
        held = []
        for m in memberships_of(d(), account["id"]):
            g = group_of(d(), m["group_id"]) or {}
            held.append({**m, "group": g.get("name"), "kind": g.get("kind"), "sensitivity": g.get("sensitivity")})
        return {**account, "memberships": held}

    @reg(app, "get", "/people/{employee_id}", "get_directory_person", "Get one person and the accounts they hold",
         "Read one person of the register as the directory holds them: id, name, title, entity_id, department_id, "
         "cost_centre_id, grade, manager_id and start_date. Under added_by_the_company: the department and the manager by "
         "name, and every account the person holds, with its kind (employee or admin) and status. An id the register does "
         "not hold answers 404 with the id written out. It reads only.")
    def get_directory_person(employee_id: str = Path(..., description="The employee id, for example EMP-3018.")):
        e = employee_of(d(), employee_id)
        if e is None:
            raise not_found("person", employee_id.strip().upper(), "The register holds no person with that id.")
        dep = department_of(d(), e["department_id"]) or {}
        return {**e, "added_by_the_company": {
            "department": dep.get("name"), "manager": named(d(), e["manager_id"]),
            "accounts": [{"id": a["id"], "kind": a["kind"], "status": a["status"]} for a in accounts_of_employee(d(), e["id"])]}}

    @reg(app, "get", "/accounts/{account_id}", "get_directory_account", "Get one account with its groups",
         "Read one account: id, employee_id, name, user_name, kind (employee, admin, contractor or service), status, "
         "created_on, last_sign_in, password_last_set, sign_in_methods and locked, and its memberships, each with the "
         "group's name, kind and sensitivity and when and how it was added. An id the directory does not hold answers 404 "
         "with the id written out. It reads only.")
    def get_directory_account(account_id: str = Path(..., description="The account id, for example USR-3018.")):
        a = account_of(d(), account_id)
        if a is None:
            raise not_found("account", account_id.strip().upper(), "The directory holds no account with that id.")
        return with_groups(a)

    @reg(app, "get", "/groups", "list_directory_groups", "List the directory groups and business systems",
         "List the directory groups (id, name, kind: birthright, application, file share or privileged; business_system_id; "
         "sensitivity: standard, sensitive or privileged) and the business systems with their owner. No filter. It reads "
         "only.")
    def list_directory_groups():
        return listing(list(d().get("id_groups", {}).values()),
                       business_systems=list(d().get("id_business_systems", {}).values()),
                       sentence=f"The directory holds {len(d().get('id_groups', {}))} groups.")

    @reg(app, "get", "/role-profiles", "list_role_profiles", "List the role profiles",
         "List the role profiles, one for each department: id, name, department_id, the groups beyond the birthright ones, "
         "the software products and the device models a person of that department receives. No filter. It reads only.")
    def list_role_profiles():
        items = list(d().get("id_role_profiles", {}).values())
        return listing(items, sentence=f"The directory holds {len(items)} role profiles.")

    for part in parts_of(KEY):
        part.install(app, ctx)
    return app

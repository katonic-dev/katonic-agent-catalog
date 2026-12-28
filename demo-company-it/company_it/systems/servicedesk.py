"""Service desk: the IT service management system. The base holds the IT services, the configuration items, the support
groups, the ticket categories, the priority matrix with its targets and the IT policy. Each agent's part registers its
own operations on the same app: tickets, incidents, problems, changes, knowledge, service levels and controls.
"""

from fastapi import Path, Query

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_servicedesk import IT_POLICY
from ..seed_register import named
from .shared import parts_of, words

KEY = "servicedesk"
TITLE = "Service desk"
LINE = ("The IT service management system: IT services, configuration items, support groups, ticket categories, the "
        "priority matrix, the IT policy, and the tickets, incidents, problems, changes and knowledge articles the agents read.")


def build(ctx: Ctx):
    clauses = f"{IT_POLICY[0][0]} to {IT_POLICY[-1][0]}"
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The IT service management system of the simulated company. It holds the IT services with their tier, owner, "
        "support group and hours, the configuration items behind them, the support groups with their members, the ticket "
        f"categories, the priority matrix with its targets and the IT policy {clauses}. Beside them it holds the "
        "records each agent reads, under added_by_the_company with every rule measured. The saves are drafts for a named "
        "person. A change is approved, a ticket closed or reopened, a problem record opened, a help page published and an "
        "incident update sent only by an operation marked (change), in the name of a member of staff: "
        "get_servicedesk_authority_rules says who decides. No operation sends a real message."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/services", "list_it_services", "List the IT services",
         "List the IT services the company runs: id, name, tier (1 is the most critical), owner_id, support_group_id and "
         "the hours in which it is supported. No filter. It reads only.")
    def list_it_services():
        items = list(d().get("sd_services", {}).values())
        return listing(items, sentence=f"The company runs {len(items)} IT services.")

    @reg(app, "get", "/services/{service_id}", "get_it_service", "Get one IT service with its configuration items",
         "Read one IT service: id, name, tier, owner_id, support_group_id and hours, and under added_by_the_company the "
         "owner and the support group by name and the configuration items behind the service. An id the system does not "
         "hold answers 404 with the id written out. It reads only.")
    def get_it_service(service_id: str = Path(..., description="The service id, for example SVC-101.")):
        s = d().get("sd_services", {}).get(service_id.strip().upper())
        if s is None:
            raise not_found("IT service", service_id.strip().upper(), "The service desk holds no IT service with that id.")
        group = d()["sd_support_groups"].get(s["support_group_id"], {})
        cis = [c for c in d().get("sd_configuration_items", {}).values() if c["service_id"] == s["id"]]
        return {**s, "added_by_the_company": {"owner": named(d(), s["owner_id"]), "support_group": group.get("name"),
                                               "configuration_items": cis}}

    @reg(app, "get", "/configuration-items/{ci_id}", "get_configuration_item", "Get one configuration item",
         "Read one configuration item: id, name, kind (server, application, database, network device, cloud account), "
         "service_id, environment and support_group_id. An id the system does not hold answers 404 with the id written "
         "out. It reads only.")
    def get_configuration_item(ci_id: str = Path(..., description="The configuration item id, for example CI-2005.")):
        c = d().get("sd_configuration_items", {}).get(ci_id.strip().upper())
        if c is None:
            raise not_found("configuration item", ci_id.strip().upper(), "The service desk holds no configuration item with that id.")
        return dict(c)

    @reg(app, "get", "/priority-matrix", "get_priority_matrix", "Get the priority matrix and its targets",
         "Read how a ticket's priority is set: the three impacts, the three urgencies, the priority of each pair (P1 to P4), "
         "and for each priority the first response target, the resolution target and how its clock runs. It reads only.")
    def get_priority_matrix():
        return dict(d().get("sd_priority_matrix", {}))

    @reg(app, "get", "/it-policy", "list_it_policy_clauses", "List or search the IT policy",
         f"List the clauses of the IT policy, {clauses}, each with its id, title and words. With words to look for, "
         "only the clauses whose title or words hold any of them, in clause order; a search that finds nothing answers "
         "200 with an empty list and a sentence. It reads only.")
    def list_it_policy_clauses(q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list every clause.")):
        want = set(words(q))
        items = [c for c in d().get("sd_it_policy", {}).values()
                 if not want or want & set(words(f"{c['title']} {c['text']}"))]
        return listing(items, sentence=(f"Found {len(items)} clauses." if items else
                                        "No clause of the IT policy holds any of those words."))

    @reg(app, "get", "/it-policy/{clause_id}", "get_it_policy_clause", "Get one clause of the IT policy",
         f"Read one clause of the IT policy by its id, {clauses}: its id, title and words, as the policy holds them. "
         "An id the policy does not hold answers 404 with the id written out. It reads only.")
    def get_it_policy_clause(clause_id: str = Path(..., description="The clause id, for example ITP-5.")):
        c = d().get("sd_it_policy", {}).get(clause_id.strip().upper())
        if c is None:
            raise not_found("clause of the IT policy", clause_id.strip().upper(), f"The IT policy is {clauses}.")
        return dict(c)

    for part in parts_of(KEY):
        part.install(app, ctx)
    return app

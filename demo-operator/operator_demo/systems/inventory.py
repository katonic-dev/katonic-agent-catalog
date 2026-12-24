"""Inventory: sites, equipment and links, services, and what depends on what."""

from __future__ import annotations

import copy

from fastapi import Path, Query

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import long_date
from ..seed_inventory import CUSTOMER_PREMISES, dependents, resource_view, service_on
from . import inventory_network, inventory_serviceability

KEY = "inventory"
TITLE = "Inventory"
LINE = ("Sites, equipment and links, services, and what depends on what: which services and customers rest on each piece of "
        "equipment. Ports, and what the network itself reports as in service, compared with the inventory.")

CLOSED_TICKET = ("closed", "resolved", "cancelled", "rejected")

WORDS_NOTE = ("A resource uses the words of the public standard TMF639 for its three states (administrativeState, operationalState, "
              "usageState) and a service uses the word state of TMF638. Everything else is the operator's own and is in plain words. "
              "The operator is not an implementation of those standards.")


def _words(text: str) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() or c == "-" else " " for c in text).split() if w]


def _id_runs(ids) -> str:
    """Ids in order, each run of numbers that follow one another as its first and last: SIT-101 to SIT-112, SIT-152 and SIT-153."""
    numbers = sorted(int(i.split("-")[1]) for i in ids)
    runs = []
    for n in numbers:
        if runs and n == runs[-1][1] + 1:
            runs[-1][1] = n
        else:
            runs.append([n, n])
    words = [f"SIT-{a}" if a == b else f"SIT-{a} and SIT-{b}" if b == a + 1 else f"SIT-{a} to SIT-{b}" for a, b in runs]
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The inventory of the simulated operator. It holds twenty-six sites in three regions, the equipment at each site, the links "
        "between the equipment, and the services that rest on them. It works out what depends on what, so that nobody has to "
        "count: for a piece of equipment or a link, every service that rests on it, whether each has a second path, the business "
        "customers by id and name, and the number of home and mobile lines. It also holds the ports of some equipment and, for "
        "each region, a report taken from the network itself, and it works out every difference between the two. For a business "
        "customer's address it says whether a service can be delivered there, by which access and at what top speed. Twelve "
        "operations read. One saves a draft of findings for the inventory team. One is a change held for a named member of the "
        "inventory team: it corrects one port record. Nothing here changes the network. " + WORDS_NOTE))
    st = ctx.store

    def d() -> dict:
        return st.data

    site_p = Path(..., description="The site's id, for example SIT-104.")
    res_p = Path(..., description="The id of a piece of equipment or a link, for example RES-2021.")
    svc_p = Path(..., description="The service's id, for example SVC-3008.")

    def site_or_404(site_id: str) -> dict:
        s = d()["inv_sites"].get(site_id.strip().upper())
        if s is None:
            raise not_found("site", site_id, f"The inventory holds no site with that id. Sites are {_id_runs(d()['inv_sites'])}. Nothing else was looked up.")
        return s

    def resource_or_404(resource_id: str) -> dict:
        r = d()["inv_resources"].get(resource_id.strip().upper())
        if r is None:
            raise not_found("equipment or link", resource_id, "The inventory holds no equipment and no link with that id. Nothing else was looked up.")
        return r

    def service_or_404(service_id: str) -> dict:
        s = d()["inv_services"].get(service_id.strip().upper())
        if s is None:
            raise not_found("service", service_id, "The inventory holds no service with that id. Nothing else was looked up.")
        return s

    def site_view(site: dict) -> dict:
        held = [resource_view(d(), rid) for rid, r in d()["inv_resources"].items() if not r["is_link"] and r["site_id"] == site["id"]]
        links = [resource_view(d(), rid) for rid, r in d()["inv_resources"].items()
                 if r["is_link"] and any(e != CUSTOMER_PREMISES and d()["inv_resources"][e]["site_id"] == site["id"] for e in r["ends"])]
        return {**site, "equipment": held, "equipment_count": len(held), "links_that_end_here": links, "link_count": len(links)}

    def open_tickets_and_outages(ids: set) -> tuple[list, list]:
        tickets = [t["id"] for t in d().get("as_tickets", {}).values()
                   if t.get("status") not in CLOSED_TICKET and any(e.get("id") in ids for e in t.get("relatedEntity", []))]
        outages = [o["id"] for o in d().get("as_outages", {}).values()
                   if o.get("end") is None and (ids & (set(o.get("resources", [])) | set(o.get("services_affected", []))))]
        return sorted(tickets), sorted(outages)

    def full_resource(r: dict) -> dict:
        view = resource_view(d(), r["id"])
        tickets, outages = open_tickets_and_outages({r["id"]})
        return {**view, **dependents(d(), r["id"]), "open_tickets": tickets, "open_outages": outages,
                "open_tickets_and_outages_sentence": (
                    f"Open trouble tickets that name {r['id']}: {', '.join(tickets) or 'none'}. "
                    f"Outages on it that have not ended: {', '.join(outages) or 'none'}.")}

    def full_service(s: dict) -> dict:
        out = copy.deepcopy(s)
        res = d()["inv_resources"]
        out["path_named"] = [{"position": i + 1, "resource_id": rid, "name": res[rid]["name"], "role": res[rid]["role"],
                              "site_ids": resource_view(d(), rid).get("site_ids") or [res[rid]["site_id"]],
                              "if_it_fails": service_on(d(), s, rid)["standing"]} for i, rid in enumerate(s["path"])]
        only_way = [row["resource_id"] for row in out["path_named"] if row["if_it_fails"] == "no second path"]
        out["rests_with_no_second_path_on"] = only_way
        out["has_a_second_path_for_every_part"] = not only_way
        out["second_path_sentence"] = (
            f"{s['id']} has a second path for every part of its path." if not only_way else
            f"{s['id']} has no second path if any of these fails: {', '.join(only_way)}. For every other part of its path it has one.")
        out["customer"] = ({"customer_id": s["customer_id"], "customer_name": s["customer_name"]} if s["customer_id"] else None)
        out["customer_sentence"] = (
            f"{s['id']} is the service of one business customer, {s['customer_name']} ({s['customer_id']})." if s["customer_id"] else
            f"{s['id']} is not one customer's service. It carries {s['home_lines']:,} home lines and {s['mobile_lines']:,} mobile lines. "
            "The inventory gives the count of lines, not a list of people.")
        out["contract_sentence"] = (f"The contract is {s['contract_id']}, held in the business system." if s["contract_id"] else
                                    "The inventory holds no contract id for this service.")
        tickets, outages = open_tickets_and_outages({s["id"]} | set(s["path"]))
        own_tickets, own_outages = open_tickets_and_outages({s["id"]})
        out["open_tickets"] = own_tickets
        out["open_outages"] = own_outages
        out["open_tickets_on_its_path"] = [t for t in tickets if t not in own_tickets]
        out["open_outages_on_its_path"] = [o for o in outages if o not in own_outages]
        if s.get("single_line"):   # one customer's line, added by the orders area: the older services carry none of this
            port = next((p for p in d().get("inv_ports", {}).values() if p["service_id"] == s["id"]), None)
            out["port"] = copy.deepcopy(port)
            since = (f"It has been in service since {long_date(s['in_service_since'])}." if s["in_service_since"]
                     else "It is not yet in service: the inventory holds no date for that.")
            if port:
                where = (f"The inventory holds {s['id']} on port {port['number']} of {port['resource_id']}, with speed profile "
                         f"{port['speed_profile']}.")
            elif s["path"]:
                where = f"The inventory holds {s['id']} on no port."
            else:
                where = (f"A mobile line is on no port and is not tied to one piece of equipment. The record of {s['id']} is kept "
                         f"on {s['resource_id']}, whose operational state is {res[s['resource_id']]['operationalState']}.")
            out["line_sentence"] = f"{s['id']} is one line, {s['plan_name']}. Its state is {s['state']}. {since} {where}"
            out["customer_sentence"] = (f"{s['id']} is one customer's line. The inventory holds no customer on a single line: the "
                                        "customer system and the orders system hold whose line it is.")
            if not s["path"]:
                out["second_path_sentence"] = f"The inventory holds no path for {s['id']}: a mobile line rests on no one piece of equipment."
        return out

    # ------------------------------------------------------------ sites
    @reg(app, "get", "/sites", "list_sites", "List the sites",
         "Read every site of the operator, whole, or the sites of one region. Each site comes back with its id, name, region (Port "
         "Ilvane, Marlow Reach or Tallowby), kind (core site, aggregation site, or access site with radio site or fibre cabinet in "
         "brackets), address, power arrangement, the equipment at it and the links that end at it, with a count of each. A region "
         "with no site answers with an empty list and a sentence that says so. Reads only: it changes nothing.")
    def list_sites(region: str = Query("", description="A region's name, for example Tallowby. Leave empty for every site.")):
        want = region.strip().lower()
        items = [site_view(s) for s in d()["inv_sites"].values() if not want or s["region"].lower() == want]
        note = (f"The inventory holds no site in a region named {region}. The regions are Port Ilvane, Marlow Reach and Tallowby."
                if not items else f"Sites listed: {len(items)}.")
        return listing(items, sentence=note)

    @reg(app, "get", "/sites/{site_id}", "get_site", "Get one site",
         "Read one site, whole: its id, name, region, kind, address, power arrangement, every piece of equipment at it (each with "
         "its role, model, software version and states) and every link that ends at it. It does not say what depends on the site: "
         "ask for the piece of equipment to get that. A site the inventory does not hold answers 404 with the id written out.")
    def get_site(site_id: str = site_p):
        return site_view(site_or_404(site_id))

    @reg(app, "get", "/sites/{site_id}/resources", "list_resources_at_site", "List the equipment at a site",
         "Read every piece of equipment at one site and every link that ends at it, each with what depends on it worked out by the "
         "inventory: the services that rest on it, whether each service has a second path, the business customers by id and name, "
         "and the count of home and mobile lines. Whole records, one call. A site the inventory does not hold answers 404.")
    def list_resources_at_site(site_id: str = site_p):
        view = site_view(site_or_404(site_id))
        items = [full_resource(d()["inv_resources"][r["id"]]) for r in view["equipment"] + view["links_that_end_here"]]
        return listing(items, site_id=view["id"], site_name=view["name"],
                       sentence=f"{view['id']} holds {view['equipment_count']} pieces of equipment and {view['link_count']} links end at it.")

    # ------------------------------------------------------------ equipment and links
    @reg(app, "get", "/resources", "search_resources", "Search the equipment and links",
         "Find equipment and links by words: an id, a name, a role (core router, aggregation router, access switch, radio unit, "
         "fibre line terminal, log collection server, link), a model, a site id or a region. A record matches when it holds any one "
         "of the words, never only when it holds all of them. With no words every piece of equipment and every link is listed. Each "
         "comes back with its site and region and its states, without the dependency figures: ask for one piece of equipment to "
         "get those. Nothing found answers with an empty list and a sentence that says what was looked for.")
    def search_resources(text: str = Query("", description="Words to look for. Leave empty to list everything.")):
        words = _words(text)
        items = []
        for rid in d()["inv_resources"]:
            view = resource_view(d(), rid)
            hay = _words(" ".join(str(v) for v in (view["id"], view["name"], view["role"], view["model"], view.get("site_id") or "",
                                                   view.get("site_name") or "", view["region"] or "", " ".join(view.get("site_ids") or []))))
            if not words or any(w in hay for w in words):
                items.append(view)
        note = (f"The inventory holds no equipment and no link that matches any of these words: {text.strip()}." if not items
                else f"Records listed: {len(items)}.")
        return listing(items, looked_for=text.strip(), sentence=note)

    @reg(app, "get", "/resources/{resource_id}", "get_resource", "Get one piece of equipment or one link, with what depends on it",
         "Read one piece of equipment or one link, whole, in one call: its id, name, role, model, software version, site and region "
         "(for a link, its two ends and the sites at them), its states, and what depends on it, worked out by the inventory. "
         "services_depending lists every service that rests on it, each with its standing if this one fails: no second path, or "
         "has a second path through a named link. customers_depending gives the business customers by id and name with their "
         "service and contract, and the count of home lines and mobile lines. downstream_resources and downstream_sites list the "
         "equipment and the other sites that lose every way to the core if this one fails. A sentence gives the same figures in "
         "words. open_tickets and open_outages name the trouble tickets and outages on it that are still open, by id. To depend on "
         "a piece of equipment is not to be affected by a fault on it: this read says what rests on what, not what is down. Use "
         "the figures as given and count nothing. An id the inventory does not hold answers 404 with the id written out.")
    def get_resource(resource_id: str = res_p):
        return full_resource(resource_or_404(resource_id))

    @reg(app, "get", "/resources/{resource_id}/services", "list_services_on_resource", "List the services that rest on a piece of equipment or a link",
         "Read every service that rests on one piece of equipment or one link, each service whole (its kind, customer, contract, "
         "path and lines) with its standing if this one fails: no second path, or has a second path through a named link. Where no "
         "service rests on it the list is empty and a sentence says so. An id the inventory does not hold answers 404.")
    def list_services_on_resource(resource_id: str = res_p):
        r = resource_or_404(resource_id)
        dep = dependents(d(), r["id"])
        items = [{**full_service(d()["inv_services"][s["service_id"]]), "if_this_fails": s["standing"], "if_this_fails_sentence": s["sentence"]}
                 for s in dep["services_depending"]]
        return listing(items, resource_id=r["id"], sentence=dep["sentence"])

    # ------------------------------------------------------------ services
    @reg(app, "get", "/services", "search_services", "Search the services",
         "Find services by words: an id, a name, a kind (business site-to-site connection, business internet access, mobile cell "
         "coverage, block of home broadband lines), a customer's id or name, a contract id, or the id of equipment on the path. A "
         "service matches when it holds any one of the words. With no words every service is listed. Each comes back whole, as the "
         "read of one service gives it. Nothing found answers with an empty list and a sentence that says what was looked for.")
    def search_services(text: str = Query("", description="Words to look for. Leave empty to list every service.")):
        words = _words(text)
        items = []
        for s in d()["inv_services"].values():
            hay = _words(" ".join(str(v) for v in (s["id"], s["name"], s["kind"], s["customer_id"] or "", s["customer_name"] or "",
                                                   s["contract_id"] or "", " ".join(s["path"]))))
            if not words or any(w in hay for w in words):
                items.append(full_service(s))
        note = (f"The inventory holds no service that matches any of these words: {text.strip()}." if not items
                else f"Services listed: {len(items)}.")
        return listing(items, looked_for=text.strip(), sentence=note)

    @reg(app, "get", "/services/{service_id}", "get_service", "Get one service with its path",
         "Read one service, whole, in one call: its id, name, kind and state; its path, the equipment and links it rests on in order "
         "from the customer's end to the core, each named, with what happens to the service if that one fails; the parts it has no "
         "second path for; its customer by id and name where the service is one business customer's, or the count of home and "
         "mobile lines where it is not (a block of home lines gives a count, never a list of people); its contract id in the "
         "business system; and the trouble tickets and outages still open on the service itself and, apart, on its path, by id. An "
         "id the inventory does not hold answers 404 with the id written out. It reads only.")
    def get_service(service_id: str = svc_p):
        return full_service(service_or_404(service_id))

    inventory_network.register(app, ctx)   # ports, what the network reports, the reconciliation, its drafts and the held change
    inventory_serviceability.register(app, ctx)   # serviceability by address, for the business customers area
    return app

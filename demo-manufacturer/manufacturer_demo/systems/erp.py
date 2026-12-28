"""ERP: the company's master data (plants, lines, work centres, people, items, suppliers, customers) and the planning
records built on it. Every other system reads the master data and none changes it.

Each agent that works on ERP records registers its operations from a module of its own (erp_<part>.py), listed in PARTS.
"""

from __future__ import annotations

from fastapi import Path, Query

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_erp import item_of, name_of, person_of, supplier_of
from . import erp_alternates, erp_bom, erp_decisions, erp_exceptions, erp_late, erp_planning, erp_readiness, erp_variance
from .checks import flat, plural, words

KEY = "erp"
TITLE = "ERP"
LINE = "Master data (plants, lines, work centres, people, items, suppliers, customers) and the planning records."

# The modules that register the operations of one agent's records on this app, each with register(app, ctx).
PARTS: list = [erp_readiness, erp_bom, erp_planning, erp_late, erp_exceptions, erp_variance, erp_alternates,
               erp_decisions]


def looked_for(found_words, **filters) -> str:
    parts = [f"{k.replace('_', ' ')} {v}" for k, v in filters.items() if v]
    if found_words:
        parts.append(f"any of the words {', '.join(sorted(found_words))}")
    return "; ".join(parts) or "everything"


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The ERP of the simulated manufacturer, a maker of centrifugal pumps and gate valves with two plants. It holds the "
        "master data every other system reads: the two plants with their lines and work centres, the people with their role, "
        "plant and the operations they are qualified for, the items (finished, made, bought and batch items), the suppliers "
        "and the customers; and the planning records each part adds. Every figure a rule turns on is worked out by the system "
        "and returned with a sentence. The saves are drafts. Three changes, each in the name of a "
        "member of staff, release a production order, act on an exception message and record the change board's decision."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/lines", "list_lines", "List the plants, lines and work centres",
         "List the two plants (id, name, town), the lines (id, name, plant_id) and the work centres (id, name, line_id) the "
         "ERP holds. A plant id gives only its lines and their work centres. It reads only.")
    def list_lines(plant_id: str | None = Query(None, description="Only this plant, for example PLT-1.")):
        pid = (plant_id or "").strip().upper()
        plants = [p for p in d().get("erp_plants", {}).values() if not pid or p["id"] == pid]
        lines = [x for x in d().get("erp_lines", {}).values() if not pid or x["plant_id"] == pid]
        centres = [w for w in d().get("erp_work_centres", {}).values() if w["line_id"] in {x["id"] for x in lines}]
        return listing(lines, plants=plants, work_centres=centres,
                       sentence=f"{plural(len(plants), 'plant')}, {plural(len(lines), 'line')} and "
                                f"{plural(len(centres), 'work centre')}." if lines
                       else f"The ERP holds no plant {pid}.")

    @reg(app, "get", "/people", "list_people", "List or search the people",
         "List the people the ERP holds: id, name, role, plant_id and skills (the operations a person is qualified for: "
         "turning, milling, pump assembly, pump testing, painting, compound mixing, moulding, valve assembly, maintenance). "
         "Filters, all optional: a role, a plant and a skill, each matched ignoring case. A list that finds nothing answers "
         "200 with an empty list and a sentence. It reads only.")
    def list_people(role: str | None = Query(None, description="Only this role, for example shift supervisor."),
                    plant_id: str | None = Query(None, description="Only this plant, for example PLT-2."),
                    skill: str | None = Query(None, description="Only people qualified for this operation, for example moulding.")):
        items = [p for p in d().get("erp_people", {}).values()
                 if (not role or flat(p["role"]) == flat(role))
                 and (not plant_id or p["plant_id"] == plant_id.strip().upper())
                 and (not skill or flat(skill) in [flat(s) for s in p["skills"]])]
        what = looked_for(set(), role=role, plant=plant_id, skill=skill)
        return listing(items, sentence=(f"Looked for: {what}. Found {len(items)}." if items else
                                        f"Looked for: {what}. The ERP holds no person that matches."))

    @reg(app, "get", "/people/{person_id}", "get_person", "Get one person",
         "Read one person: id, name, role, plant_id and skills, and the plant by name. An id the ERP does not hold answers "
         "404 with the id written out. It reads only.")
    def get_person(person_id: str = Path(..., description="The person's id, for example EMP-403.")):
        p = person_of(d(), person_id)
        if p is None:
            raise not_found("person", person_id.strip().upper(), "The ERP holds no person with that id.")
        return {**p, "added_by_the_company": {"plant_name": name_of(d(), p["plant_id"])}}

    @reg(app, "get", "/items", "list_items", "List or search the items",
         "List the items of the item master: id, name, kind (finished, made, bought or batch) and unit. Filters, both optional: "
         "a kind and words over the id and the name, matching any word. A list that finds nothing answers 200 with an empty "
         "list and a sentence. It reads only.")
    def list_items(kind: str | None = Query(None, description="finished, made, bought or batch."),
                   q: str | None = Query(None, description="Words to look for. Any word matches.")):
        want = set(words(q))
        items = [x for x in d().get("erp_items", {}).values()
                 if (not kind or flat(x["kind"]) == flat(kind))
                 and (not want or want & set(words(f"{x['id']} {x['name']}")))]
        what = looked_for(want, kind=kind)
        return listing(items, sentence=(f"Looked for: {what}. Found {len(items)}." if items else
                                        f"Looked for: {what}. The item master holds no item that matches."))

    @reg(app, "get", "/items/{item_id}", "get_item", "Get one item",
         "Read one item of the item master: id, name, kind and unit. An id the ERP does not hold answers 404 with the id "
         "written out. It reads only.")
    def get_item(item_id: str = Path(..., description="The item's id, for example ITM-2201.")):
        x = item_of(d(), item_id)
        if x is None:
            raise not_found("item", item_id.strip().upper(), "The item master holds no item with that id.")
        return x

    @reg(app, "get", "/suppliers", "list_suppliers", "List the suppliers",
         "List the suppliers the ERP holds: id, name and what they supply. It reads only.")
    def list_suppliers():
        items = list(d().get("erp_suppliers", {}).values())
        return listing(items, sentence=f"{len(items)} suppliers.")

    @reg(app, "get", "/suppliers/{supplier_id}", "get_supplier", "Get one supplier",
         "Read one supplier: id, name and what they supply. An id the ERP does not hold answers 404 with the id written out. "
         "It reads only.")
    def get_supplier(supplier_id: str = Path(..., description="The supplier's id, for example SUP-3101.")):
        x = supplier_of(d(), supplier_id)
        if x is None:
            raise not_found("supplier", supplier_id.strip().upper(), "The ERP holds no supplier with that id.")
        return x

    for part in PARTS:
        part.register(app, ctx)
    return app

"""Assets: hardware and software asset management with device management. The base holds the device models with their
support dates, the devices with their state, the stock, the software of the approved catalogue and its seats. Each
agent's part registers its own operations on the same app: licence positions, reclamation, renewals, register
reconciliation, end of support, patches and device compliance.
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_assets import device_of, devices, devices_of_employee, seats, seats_of_employee, software
from ..seed_register import employee_of, named
from .shared import parts_of

KEY = "assets"
TITLE = "IT assets"
LINE = ("The hardware and software asset system with device management: device models, devices, stock, software of the "
        "approved catalogue and its seats, and the patches, licences and compliance records the agents read.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The hardware and software asset system of the simulated company, with device management. It holds the device "
        "models with their warranty years and end-of-support dates, every device with its model, serial, holder, state, "
        "encryption and last check-in, the devices in stock, the software products of the approved catalogue with the "
        "seats bought, and the seats each person holds with when they were last used. Beside them it holds the records "
        "each agent reads, under added_by_the_company with every rule measured. The saves are drafts for a named person. An "
        "exception for a device and a software renewal are decided only by an operation marked (change), in the name of a "
        "member of staff: get_assets_authority_rules says who decides. No operation removes, wipes or reassigns anything."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/devices/{device_id}", "get_device", "Get one device",
         "Read one device: id, model_id, kind, serial, assigned_to (empty for a device in stock), status, purchased_on, "
         "warranty_until, os_version, encrypted, managed and last_check_in. Under added_by_the_company: the model by name "
         "with its end of support, and the holder by name. An id the system does not hold answers 404 with the id written "
         "out. It reads only.")
    def get_device(device_id: str = Path(..., description="The device id, for example DVC-3018.")):
        x = device_of(d(), device_id)
        if x is None:
            raise not_found("device", device_id.strip().upper(), "The asset system holds no device with that id.")
        model = d()["as_models"].get(x["model_id"], {})
        return {**x, "added_by_the_company": {"model": model.get("name"), "end_of_support": model.get("end_of_support"),
                                               "holder": named(d(), x["assigned_to"]) if x.get("assigned_to") else "in stock"}}

    @reg(app, "get", "/people/{employee_id}/assets", "list_assets_of_person", "List the devices and seats a person holds",
         "List what one person of the register holds: the devices assigned to them, each with its model, serial and state, "
         "and the software seats, each with the product and the date it was last used. A person who holds nothing answers "
         "200 with empty lists and a sentence. An id the register does not hold answers 404. It reads only.")
    def list_assets_of_person(employee_id: str = Path(..., description="The employee id, for example EMP-3018.")):
        e = employee_of(d(), employee_id)
        if e is None:
            raise not_found("person", employee_id.strip().upper(), "The register holds no person with that id.")
        held, seated = devices_of_employee(d(), e["id"]), seats_of_employee(d(), e["id"])
        return listing(held, employee_id=e["id"], seats=seated,
                       sentence=f"{named(d(), e['id'])} holds {len(held)} devices and {len(seated)} software seats.")

    @reg(app, "get", "/software", "list_software_products", "List the software of the approved catalogue",
         "List the software products of the approved catalogue: id, name, metric (per user), approved, seats_bought, "
         "price_per_seat_per_year in USD and contract_owner_id, and under added_by_the_company for each the number of seats "
         "assigned. No filter. It reads only.")
    def list_software_products():
        assigned: dict = {}
        for s in seats(d()):
            assigned[s["product_id"]] = assigned.get(s["product_id"], 0) + 1
        items = [{**p, "added_by_the_company": {"seats_assigned": assigned.get(p["id"], 0)}}
                 for p in software(d()).values()]
        return listing(items, sentence=f"The approved catalogue holds {len(items)} products.")

    @reg(app, "get", "/device-models", "list_device_models", "List the device models and the stock",
         "List the device models (id, name, kind, warranty years, end of support) and, for each model, the devices in stock "
         "by id. No filter. It reads only.")
    def list_device_models():
        stock: dict = {}
        for x in devices(d()):
            if x.get("status") == "in stock":
                stock.setdefault(x["model_id"], []).append(x["id"])
        items = [{**m, "in_stock": sorted(stock.get(m["id"], []))} for m in d().get("as_models", {}).values()]
        return listing(items, sentence=f"The asset system holds {len(items)} device models.")

    for part in parts_of(KEY):
        part.install(app, ctx)
    return app

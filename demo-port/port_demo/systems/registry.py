"""Registry: the fixed register. Parties (shipping lines, the vessel operator, customers, customs brokers, carriers) with
their kind; vessels with their operator, length overall and maximum draught; locations (the six berths with their limits,
the ten yard blocks with their capacity and reefer plugs, the bonded warehouse, the depots) and the operator's simulated
location codes; drivers with their employer and dangerous goods training; vehicles with their owner and weight; the members of
staff who decide, each with a role.

Every other system reads the register and none changes it. Every operation here reads.
"""

from __future__ import annotations

from fastapi import Path, Query

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_registry import (QUAY_CRANES, country_of, driver_of, employer_text, location_code_of, location_of, named,
                             party_of, read_container_number, staff_of, vehicle_of, vessel_of)

KEY = "registry"
TITLE = "Registry"
LINE = "The fixed register: parties, vessels, locations (berths, yard blocks, the warehouse, depots), drivers, vehicles and staff."


def words(text) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() or c == "-" else " " for c in str(text or "")).split() if w]


def flat(text) -> str:
    return " ".join(str(text or "").strip().lower().replace("_", " ").replace("-", " ").split())


def looked_for(found_words, **filters) -> str:
    parts = [f"{k.replace('_', ' ')} {v}" for k, v in filters.items() if v]
    if found_words:
        parts.append(f"any of the words {', '.join(sorted(found_words))}")
    return "; ".join(parts) or "everything"


def answer(items: list, what: str, kind: str) -> dict:
    return listing(items, sentence=(f"Looked for: {what}. Found {len(items)}." if items else
                                    f"Looked for: {what}. The register holds no {kind} that matches."))


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The fixed register of the simulated port and logistics operator. It holds the parties (shipping lines, a vessel "
        "operator, customers, customs brokers, road and rail carriers), each with one kind; the vessels with their operator, "
        "type, length overall and maximum draught; the locations (the six berths with their maximum length, maximum draught "
        "and the cranes each takes, the ten yard blocks with their capacity in TEU and reefer plugs, the bonded warehouse, "
        "the depots) and the operator's own simulated location codes; the drivers with their employer and whether they are "
        "trained for dangerous goods; the vehicles with their owner, kind and weight; and the members of staff who decide, each "
        "with a role. It also checks a container number's "
        "check digit. Every other system reads the register and none changes it. Every operation here reads."))
    st = ctx.store

    def d() -> dict:
        return st.data

    # ------------------------------------------------------------ parties
    @reg(app, "get", "/parties", "list_parties", "List or search the parties",
         "List the parties the register holds: id, name, kind (shipping line, shipping line (feeder), vessel operator (cable "
         "laying), customer, customer (shipper and consignee), customs broker, carrier (road), carrier (rail)) and country. "
         "Filters, both optional: a kind word (customer matches both kinds of customer; carrier matches road and rail) and "
         "words over the id and the name. The words match any word, never all of them; with no words everything is listed. A "
         "search that finds nothing answers 200 with an empty list and a sentence saying what was looked for. The operator's "
         "own trucking arm is not a party: its drivers and vehicles are the own fleet. It reads only.")
    def list_parties(kind: str | None = Query(None, description="A kind or a word of it, for example shipping line or customer."),
                     q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        want = set(words(q))
        items = [x for x in d().get("rg_parties", {}).values()
                 if (not kind or flat(kind) in flat(x.get("kind")))
                 and (not want or want & set(words(f"{x['id']} {x.get('name', '')}")))]
        return answer(items, looked_for(want, kind=kind), "party")

    @reg(app, "get", "/parties/{party_id}", "get_party", "Get one party",
         "Read one party: id, name, kind and country. Under added_by_the_operator: the vessels it operates (for a shipping "
         "line or a vessel operator), and the drivers and vehicles it employs or owns (for a carrier). An id the register does "
         "not hold answers 404 with the id written out. It reads only.")
    def get_party(party_id: str = Path(..., description="The party id, for example PTY-1101.")):
        x = party_of(d(), party_id)
        if x is None:
            raise not_found("party", party_id.strip().upper(), "The register holds no party with that id. Nothing else was looked up.")
        return {**x, "added_by_the_operator": {
            "vessels_operated": [v["id"] for v in d().get("rg_vessels", {}).values() if v.get("operator_id") == x["id"]],
            "drivers_employed": [v["id"] for v in d().get("rg_drivers", {}).values() if v.get("employer") == x["id"]],
            "vehicles_owned": [v["id"] for v in d().get("rg_vehicles", {}).values() if v.get("owner") == x["id"]]}}

    # ------------------------------------------------------------ vessels
    @reg(app, "get", "/vessels", "list_vessels", "List or search the vessels",
         "List the vessels the register holds: id, name, operator_id, type (container ship, feeder, cable-laying vessel), "
         "length_overall_m and maximum_draught_m, in metres. Filters, both optional: an operator and words over the id and the "
         "name, matching any word. A search that finds nothing answers 200 with an empty list and a sentence. A vessel's "
         "arrival draught on a call is the one the call's records give, not the register's maximum. It reads only.")
    def list_vessels(operator_id: str | None = Query(None, description="Only vessels of this operator, for example PTY-1104."),
                     q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        want = set(words(q))
        items = [x for x in d().get("rg_vessels", {}).values()
                 if (not operator_id or x.get("operator_id") == operator_id.strip().upper())
                 and (not want or want & set(words(f"{x['id']} {x.get('name', '')}")))]
        return answer(items, looked_for(want, operator=operator_id), "vessel")

    @reg(app, "get", "/vessels/{vessel_id}", "get_vessel", "Get one vessel",
         "Read one vessel: id, name, operator_id, type, length_overall_m and maximum_draught_m. Under added_by_the_operator: "
         "the operator by name, and the berths whose maximum length takes the vessel's length overall (equal to the maximum "
         "takes it). An id the register does not hold answers 404 with the id written out. It reads only.")
    def get_vessel(vessel_id: str = Path(..., description="The vessel id, for example VSL-201.")):
        x = vessel_of(d(), vessel_id)
        if x is None:
            raise not_found("vessel", vessel_id.strip().upper(), "The register holds no vessel with that id. Nothing else was looked up.")
        fits = [b["id"] for b in d().get("rg_locations", {}).values()
                if b.get("kind") == "berth" and x["length_overall_m"] <= b["maximum_length_m"]]
        return {**x, "added_by_the_operator": {
            "operator": named(d(), x.get("operator_id")),
            "berths_long_enough": fits,
            "sentence": (f"{x['name']} ({x['id']}), {x['length_overall_m']:.1f} m, fits the length of {', '.join(fits)}." if fits else
                         f"{x['name']} ({x['id']}), {x['length_overall_m']:.1f} m, is longer than every berth.")}}

    # ------------------------------------------------------------ locations
    @reg(app, "get", "/locations", "list_locations", "List the berths, yard blocks, warehouse, depots and location codes",
         "List the locations the register holds: the berths (id, name, maximum_length_m, maximum_draught_m, "
         "cranes_the_berth_takes, cargo_work yes or no), the yard blocks (id, use, capacity_teu, reefer_plugs), the warehouse "
         "(id, name, pallet_positions, bonded) and the depots (id, name, use), then the operator's simulated location codes "
         "(code, name, functions, country_code QM). Filter, optional: kind (berth, yard block, warehouse, depot or location "
         "code). Only the ten yard blocks listed are held of the range BLK-A1 to BLK-F9. The terminal holds 10 quay cranes in "
         "all. A list that finds nothing answers 200 with an empty list and a sentence. It reads only.")
    def list_locations(kind: str | None = Query(None, description="berth, yard block, warehouse, depot or location code. Leave empty for all.")):
        want = flat(kind).rstrip("s") if kind else ""
        items = [x for x in d().get("rg_locations", {}).values() if not want or flat(x.get("kind")) == want]
        if not want or want == "location code":
            items += [{**x, "kind": "location code"} for x in d().get("rg_location_codes", {}).values()]
        out = answer(items, looked_for(set(), kind=kind), "location")
        out["quay_cranes_in_all"] = QUAY_CRANES
        return out

    @reg(app, "get", "/locations/{location_id}", "get_location", "Get one berth, yard block, warehouse, depot or location code",
         "Read one location by its id (BER-31, BLK-A1, WHS-41, DEP-53) or one of the operator's location codes (QMILV, QMRWD, "
         "QMNGZ). A berth gives its limits and the cranes it takes; a yard block its use, capacity in TEU and reefer plugs; a "
         "location code its name, functions and the location it stands for. A location the register does not hold, a yard "
         "block outside the ten held for example, answers 404 with the id written out. It reads only.")
    def get_location(location_id: str = Path(..., description="The location id or code, for example BER-31, BLK-D2 or QMRWD.")):
        x = location_of(d(), location_id) or location_code_of(d(), location_id)
        if x is None:
            raise not_found("location", location_id.strip().upper(),
                            "The register holds no berth, yard block, warehouse, depot or location code with that id. "
                            "Nothing else was looked up.")
        if "code" in x:
            return {**x, "id": x["code"], "kind": "location code", "added_by_the_operator": {
                "country": (country_of(d(), x.get("country_code")) or {}).get("name"),
                "location": named(d(), x.get("location_id")) if x.get("location_id") else None}}
        return x

    # ------------------------------------------------------------ drivers and vehicles
    @reg(app, "get", "/drivers", "list_drivers", "List the drivers",
         "List the drivers the register holds: id, name, employer (own fleet, or the carrier's party id), heavy_goods_licence "
         "and dangerous_goods_trained, yes or no. Filters, both optional: an employer (own fleet or a party id) and trained "
         "for dangerous goods only. Duty records and hours are the freight system's. A list that finds nothing answers 200 "
         "with an empty list and a sentence. It reads only.")
    def list_drivers(employer: str | None = Query(None, description="own fleet, or a carrier's party id such as PTY-1129."),
                     dangerous_goods_trained: bool | None = Query(None, description="Only drivers trained (true) or not trained (false) for dangerous goods.")):
        items = [x for x in d().get("rg_drivers", {}).values()
                 if (not employer or flat(x.get("employer")) == flat(employer))
                 and (dangerous_goods_trained is None or x.get("dangerous_goods_trained") == dangerous_goods_trained)]
        trained = None if dangerous_goods_trained is None else ("yes" if dangerous_goods_trained else "no")
        return answer(items, looked_for(set(), employer=employer, dangerous_goods_trained=trained), "driver")

    @reg(app, "get", "/drivers/{driver_id}", "get_driver", "Get one driver",
         "Read one driver: id, name, employer, heavy_goods_licence and dangerous_goods_trained. Under added_by_the_operator: "
         "the employer in words. An id the register does not hold answers 404 with the id written out. It reads only.")
    def get_driver(driver_id: str = Path(..., description="The driver id, for example DRV-601.")):
        x = driver_of(d(), driver_id)
        if x is None:
            raise not_found("driver", driver_id.strip().upper(), "The register holds no driver with that id. Nothing else was looked up.")
        return {**x, "added_by_the_operator": {"employer_in_words": employer_text(d(), x.get("employer"))}}

    @reg(app, "get", "/vehicles", "list_vehicles", "List the vehicles",
         "List the vehicles the register holds: id, kind (tractor unit or rigid truck), owner (own fleet, or the carrier's party "
         "id), gross_combined_tonnes and dangerous_goods_equipped, yes or no. Filter, optional: an owner. Inspections are the "
         "freight system's. A list that finds nothing answers 200 with an empty list and a sentence. It reads only.")
    def list_vehicles(owner: str | None = Query(None, description="own fleet, or a carrier's party id such as PTY-1130.")):
        items = [x for x in d().get("rg_vehicles", {}).values() if not owner or flat(x.get("owner")) == flat(owner)]
        return answer(items, looked_for(set(), owner=owner), "vehicle")

    @reg(app, "get", "/vehicles/{vehicle_id}", "get_vehicle", "Get one vehicle",
         "Read one vehicle: id, kind, owner, gross_combined_tonnes and dangerous_goods_equipped. Under added_by_the_operator: "
         "the owner in words. An id the register does not hold answers 404 with the id written out. It reads only.")
    def get_vehicle(vehicle_id: str = Path(..., description="The vehicle id, for example VEH-707.")):
        x = vehicle_of(d(), vehicle_id)
        if x is None:
            raise not_found("vehicle", vehicle_id.strip().upper(), "The register holds no vehicle with that id. Nothing else was looked up.")
        return {**x, "added_by_the_operator": {"owner_in_words": employer_text(d(), x.get("owner"))}}

    # ------------------------------------------------------------ staff
    @reg(app, "get", "/staff", "list_staff", "List the members of staff who decide",
         "List the members of staff the register holds: id, name, role, system (terminal, customs or freight) and decides, what "
         "the role decides, with its limit where it has one. A change in any system names the person by this id. Filters, both "
         "optional: a system, and a role or words of it (harbour finds the harbour duty officer and the harbour master). The "
         "rules a decision follows are read in each system. A list that finds nothing answers 200 with an empty list and a "
         "sentence. It reads only.")
    def list_staff(system: str | None = Query(None, description="Only staff who decide in this system: terminal, customs or freight."),
                   role: str | None = Query(None, description="A role or words of it, for example release desk officer.")):
        items = [x for x in d().get("rg_staff", {}).values()
                 if (not system or flat(x.get("system")) == flat(system)) and (not role or flat(role) in flat(x.get("role")))]
        return answer(items, looked_for(set(), system=system, role=role), "member of staff")

    @reg(app, "get", "/staff/{staff_id}", "get_staff_member", "Get one member of staff",
         "Read one member of staff: id, name, role, system (terminal, customs or freight) and decides, what the role decides, "
         "with its limit where it has one. An id the register does not hold answers 404 with the id written out. It reads only.")
    def get_staff_member(staff_id: str = Path(..., description="The staff id, for example STF-901.")):
        x = staff_of(d(), staff_id)
        if x is None:
            raise not_found("member of staff", staff_id.strip().upper(),
                            "The register holds no member of staff with that id. Nothing else was looked up.")
        return x

    # ------------------------------------------------------------ container numbers
    @reg(app, "get", "/container-numbers/{container_number}", "check_container_number", "Check a container number's check digit",
         "Read a container number as written (spaces, hyphens and case do not matter, for example ILVU 400311 1 or "
         "ILVU4003111) and work out its check digit the standard way: each of the ten characters before the check digit takes "
         "a value (a digit its own value; a letter 10 for A upward, passing over 11, 22 and 33), each value is multiplied by 2 "
         "to the power of its place from 0, the sum is divided by 11 and the remainder is the digit, a remainder of 10 giving "
         "0. Gives: written, owner_code, serial, check_digit_given, check_digit_worked_out, check_digit_right (yes or no) and a "
         "sentence. A text that is not four letters, six digits and a digit answers 200 with check_digit_right empty and a "
         "sentence saying it cannot be read. It says nothing about where the container is: the terminal holds containers. It "
         "reads only.")
    def check_container_number(container_number: str = Path(..., description="The container number, for example ILVU 400311 1.")):
        return read_container_number(container_number)

    return app

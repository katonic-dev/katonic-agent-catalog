"""Registry: the fixed city register. Premises with their district, zone and heritage flag; businesses with their owners
and beneficial owners; residents with the registry's vulnerability flag; the authority's staff; money owed to the authority.

Every other system reads the register and none changes it. Every operation here reads.
"""

from __future__ import annotations


from fastapi import Path, Query

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import long_date, whole_months_between
from ..seed_registry import (business_of, business_of_premises, businesses_owned_by, money_owed_by, name_of, owed_measure,
                             premises_of, resident_of, residents_at)

KEY = "registry"
TITLE = "Registry"
LINE = "The city register: premises, businesses, residents, staff and money owed to the authority."


def _words(text: str) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() or c == "-" else " " for c in text or "").split() if w]


def _flat(text: str) -> str:
    return " ".join((text or "").strip().lower().replace("_", " ").replace("-", " ").split())


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The fixed city register of the simulated authority. It holds the premises of the city with their address, district, "
        "zone (commercial, mixed use, residential, industrial) and whether they are in the heritage area; the businesses with "
        "their owner, their beneficial owners and their history; the residents, with the registry's vulnerability flag and "
        "its reason where one is recorded; the authority's staff with their roles; and the money owed to the authority (fines "
        "and unpaid fees). Every other system reads the register and none changes it. Every operation here reads; the days "
        "a debt is past its due date are worked out by the system for the authority date."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    def looked(words, **filters) -> str:
        parts = [f"{k.replace('_', ' ')} {v}" for k, v in filters.items() if v]
        if words:
            parts.append(f"any of the words {', '.join(sorted(words))}")
        return "; ".join(parts) or "everything"

    # ------------------------------------------------------------ premises
    prm_p = Path(..., description="The premises id, for example PRM-1104.")

    def premises_or_404(premises_id: str) -> dict:
        p = premises_of(d(), premises_id.strip().upper())
        if p is None:
            raise not_found("premises", premises_id, "The registry holds no premises with that id. Nothing else was looked up.")
        return p

    def premises_whole(p: dict) -> dict:
        consents = [{**c, "issued_written_out": long_date(c["issued_on"])} for c in p.get("heritage_consents", [])]
        businesses = [{"id": b["id"], "trading_name": b["trading_name"], "status": b.get("status")}
                      for b in business_of_premises(d(), p["id"])]
        people = [{"id": r["id"], "name": r["name"], "vulnerability_flag": r.get("vulnerability_flag"),
                   "vulnerability_reason": r.get("vulnerability_reason")} for r in residents_at(d(), p["id"])]
        adjoining = [{"id": a, "address": (premises_of(d(), a) or {}).get("address")} for a in p.get("adjoining_premises", [])]
        return {**p, "heritage_consents": consents, "added_by_the_authority": {
            "businesses_here": businesses, "residents_here": people, "adjoining_premises_written_out": adjoining,
            "sentence": (f"{p['id']}, {p['address']}, is in {p['district']}, zoned {p['zone']}, "
                         f"{'in the heritage area' if p.get('heritage_area') else 'not in the heritage area'}.")}}

    @reg(app, "get", "/premises", "list_premises", "List or search the premises",
         "List the premises the registry holds: id, address, district, zone (commercial, mixed use, residential, industrial), "
         "heritage_area (yes or no), the adjoining premises and any heritage consent with its use and date. Filters, all "
         "optional: words, a district and a zone. The words match any word, never all of them, over the id, the address and "
         "the district; with no words everything is listed. A search that finds nothing answers 200 with an empty list and a "
         "sentence saying what was looked for. It reads only.")
    def list_premises(q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything."),
                      district: str | None = Query(None, description="Only premises in this district, for example Old Harbour."),
                      zone: str | None = Query(None, description="Only premises in this zone, for example mixed use.")):
        words = set(_words(q or ""))
        items = []
        for p in d().get("rg_premises", {}).values():
            if district and _flat(p.get("district")) != _flat(district):
                continue
            if zone and _flat(p.get("zone")) != _flat(zone):
                continue
            if words and not words & set(_words(" ".join([p["id"], p.get("address", ""), p.get("district", "")]))):
                continue
            items.append(p)
        what = looked(words, district=district, zone=zone)
        return listing(items, sentence=(f"Looked for: {what}. Found {len(items)}." if items else
                                        f"Looked for: {what}. The registry holds no premises that match."))

    @reg(app, "get", "/premises/{premises_id}", "get_premises", "Get one premises with who is there",
         "Read one premises: id, address, district, zone, heritage_area (yes or no), the adjoining premises and each heritage "
         "consent held for it (reference, the use consented, the date issued). Under added_by_the_authority: the businesses "
         "the registry holds at the premises, the residents whose address it is with any vulnerability flag and its reason, "
         "the adjoining premises with their addresses, and a sentence. An id the registry does not hold answers 404 with the "
         "id written out. It reads only.")
    def get_premises(premises_id: str = prm_p):
        return premises_whole(premises_or_404(premises_id))

    # ------------------------------------------------------------ businesses
    bus_p = Path(..., description="The business id, for example BUS-2101.")

    def business_whole(b: dict) -> dict:
        owner = resident_of(d(), b.get("owner_resident_id")) or {}
        owners = [{"resident_id": o["resident_id"], "name": name_of(d(), o["resident_id"]) or o.get("name"),
                   "share_percent": o["share_percent"]} for o in b.get("beneficial_owners", [])]

        def owner_said(o: dict) -> str:
            if o["resident_id"]:
                return f"{o['resident_id']} {name_of(d(), o['resident_id'])} {o['share_percent']} percent"
            ident = o.get("personal_identifier") or {}
            number = f"{ident['scheme']} {ident['id']}, " if ident else ""
            return f"{o.get('name')} ({number}not a resident) {o['share_percent']} percent"

        owed = [owed_measure(o, today()) for o in money_owed_by(d(), b["id"], b.get("owner_resident_id"))]
        prem = premises_of(d(), b.get("premises_id"))
        history = [{**h, "on_written_out": long_date(h["on"])} for h in b.get("history", [])]
        unpaid = [o for o in owed if o["standing"] == "unpaid past due"]
        return {**b, "history": history, "added_by_the_authority": {
            "owner": {"id": owner.get("id"), "name": owner.get("name"), "address": owner.get("address"),
                      "basis": b.get("owner_of_record_basis")} if owner else None,
            "beneficial_owners_named": owners,
            "beneficial_owners_sentence": ("; ".join(owner_said(o) for o in b["beneficial_owners"])
                                           if owners else f"The registry records no beneficial owner of {b['id']}."),
            "premises": ({"id": prem["id"], "address": prem["address"], "district": prem["district"], "zone": prem["zone"],
                          "heritage_area": prem.get("heritage_area")} if prem else None),
            "premises_sentence": (f"{b['id']} trades from {prem['id']}, {prem['address']}." if prem else
                                  f"The registry holds no premises for {b['id']}."),
            "registered_written_out": long_date(b["registered_on"]),
            "money_owed_by_the_business_or_its_owner": owed,
            "money_owed_sentence": (f"{len(unpaid)} entr{'y' if len(unpaid) == 1 else 'ies'} unpaid past the due date: "
                                    + "; ".join(o["sentence"] for o in unpaid) if unpaid else
                                    "No money owed by the business or its owner is unpaid past its due date."),
            "other_businesses_of_the_owner": [x["id"] for x in businesses_owned_by(d(), b.get("owner_resident_id"))
                                              if x["id"] != b["id"]],
        }}

    @reg(app, "get", "/businesses", "list_businesses", "List or search the businesses",
         "List the businesses the registry holds: id, trading name, activity, kind (company, sole trader, registered charity), "
         "the owner's resident id, the beneficial owners with their shares in percent, the premises id (empty for a business "
         "with no premises), the registration date, the status (trading or closed) and the history. Filters, both optional: "
         "words and an owner. The words match any word, never all of them, over the id, the trading name and the activity; "
         "with no words everything is listed. A search that finds nothing answers 200 with an empty list and a sentence. "
         "It reads only.")
    def list_businesses(q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything."),
                        owner_id: str | None = Query(None, description="Only businesses whose owner is this resident, for example RES-3121.")):
        words = set(_words(q or ""))
        items = []
        for b in d().get("rg_businesses", {}).values():
            if owner_id and b.get("owner_resident_id") != owner_id.strip().upper():
                continue
            if words and not words & set(_words(" ".join([b["id"], b.get("trading_name", ""), b.get("activity", "")]))):
                continue
            items.append(b)
        what = looked(words, owner=owner_id)
        return listing(items, sentence=(f"Looked for: {what}. Found {len(items)}." if items else
                                        f"Looked for: {what}. The registry holds no business that matches."))

    @reg(app, "get", "/businesses/{business_id}", "get_business", "Get one business with its owners, premises and money owed",
         "Read one business whole: id, trading name, activity, kind, owner_resident_id (for a registered charity the chair of "
         "trustees is the owner of record, and owner_of_record_basis says so), the beneficial owners with their shares in "
         "percent, the premises id, the registration date, the status and the registry's history of the business (each event "
         "with its date). Under added_by_the_authority: the owner with name and address; the beneficial owners by name; the "
         "premises with district, zone and heritage flag, or the sentence that the registry holds none; and every entry of "
         "money owed by the business or by its owner, each with its standing (paid; unpaid, not past due; unpaid past due), "
         "the days past its due date worked out for the authority date and a sentence. A debt due on the authority date is "
         "not past its due date. An id the registry does not hold answers 404 with the id written out. It reads only.")
    def get_business(business_id: str = bus_p):
        b = business_of(d(), business_id.strip().upper())
        if b is None:
            raise not_found("business", business_id, "The registry holds no business with that id. Nothing else was looked up.")
        return business_whole(b)

    # ------------------------------------------------------------ residents
    res_p = Path(..., description="The resident id, for example RES-3131.")

    def resident_whole(r: dict) -> dict:
        age = whole_months_between(r["date_of_birth"], today()) // 12
        return {**r, "added_by_the_authority": {
            "age_in_whole_years": age,
            "date_of_birth_written_out": long_date(r["date_of_birth"]),
            "vulnerability_sentence": (f"The registry flags {r['id']} {r['name']} as vulnerable: {r['vulnerability_reason']}."
                                       if r.get("vulnerability_flag") else
                                       f"The registry records no vulnerability flag for {r['id']}."),
            "businesses_owned": [b["id"] for b in businesses_owned_by(d(), r["id"])],
            "money_owed": [owed_measure(o, today()) for o in money_owed_by(d(), r["id"])],
        }}

    @reg(app, "get", "/residents", "list_residents", "List or search the residents",
         "List the residents the registry holds: id, name, address, the premises id where the address is a premises of the "
         "register, the date of birth, and vulnerability_flag (yes or no) with vulnerability_reason. The flag is a record of "
         "the registry, never a judgement. One filter, optional: words, matching any word, never all of them, over the id, "
         "the name and the address; with no words everything is listed. A search that finds nothing answers 200 with an empty "
         "list and a sentence. It reads only.")
    def list_residents(q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        words = set(_words(q or ""))
        items = [r for r in d().get("rg_residents", {}).values()
                 if not words or words & set(_words(" ".join([r["id"], r.get("name", ""), r.get("address", "")])))]
        what = looked(words)
        return listing(items, sentence=(f"Looked for: {what}. Found {len(items)}." if items else
                                        f"Looked for: {what}. The registry holds no resident that matches."))

    @reg(app, "get", "/residents/{resident_id}", "get_resident", "Get one resident with the vulnerability flag",
         "Read one resident: id, name, address, the premises id, the date of birth, vulnerability_flag (yes or no) and "
         "vulnerability_reason, the registry's own words (for example a registered disability). Under added_by_the_authority: "
         "the age in whole years on the authority date, the date of birth written out, a sentence on the flag, the businesses "
         "the resident owns and the money the resident owes with its standing and days past due. The flag is a record of the "
         "registry, never a judgement. An id the registry does not hold answers 404 with the id written out. It reads only.")
    def get_resident(resident_id: str = res_p):
        r = resident_of(d(), resident_id.strip().upper())
        if r is None:
            raise not_found("resident", resident_id, "The registry holds no resident with that id. Nothing else was looked up.")
        return resident_whole(r)

    # ------------------------------------------------------------ staff
    @reg(app, "get", "/staff", "list_staff", "List the authority's staff",
         "List the authority's staff the registry holds: id, name, role (for example licensing officer, building control "
         "officer, environmental health manager, food inspector) and team. One filter, optional: a role, matched ignoring "
         "case. A list that finds nothing answers 200 with an empty list and a sentence. It reads only.")
    def list_staff(role: str | None = Query(None, description="Only staff with this role, for example licensing officer.")):
        items = [s for s in d().get("rg_staff", {}).values() if not role or _flat(s.get("role")) == _flat(role)]
        what = looked(set(), role=role)
        return listing(items, sentence=(f"Looked for: {what}. Found {len(items)}." if items else
                                        f"Looked for: {what}. The registry holds no staff member that matches."))

    @reg(app, "get", "/staff/{staff_id}", "get_staff_member", "Get one staff member",
         "Read one staff member: id, name, role and team, and under added_by_the_authority the interest declarations the "
         "registry holds for the staff member (empty when none is held). An id the registry does not hold answers 404 with "
         "the id written out. It reads only.")
    def get_staff_member(staff_id: str = Path(..., description="The staff id, for example STF-401.")):
        s = d().get("rg_staff", {}).get(staff_id.strip().upper())
        if s is None:
            raise not_found("staff member", staff_id, "The registry holds no staff member with that id. Nothing else was looked up.")
        decs = [x for x in d().get("rg_interest_declarations", {}).values() if x.get("staff_id") == s["id"]]
        return {**s, "added_by_the_authority": {"interest_declarations": decs}}

    # ------------------------------------------------------------ money owed
    @reg(app, "get", "/money-owed", "list_money_owed", "List the money owed to the authority",
         "List the entries of money owed to the authority: id, the party (a business or a resident) with its name, the kind "
         "(fine or unpaid fee), the amount in USD, the date due, whether it is paid and when, the reason, and worked out for "
         "the authority date the standing (paid; unpaid, not past due; unpaid past due), the days past its due date and a "
         "sentence. A debt due on the authority date is not past its due date. Filters, both optional: a party id (a business "
         "or a resident; a business also brings the money owed by its owner) and unpaid only. A list that finds nothing "
         "answers 200 with an empty list and a sentence. It reads only.")
    def list_money_owed(party_id: str | None = Query(None, description="A business or resident id, for example BUS-2137 or RES-3123."),
                        unpaid_only: bool = Query(False, description="Only entries not yet paid.")):
        want = party_id.strip().upper() if party_id else ""
        if want:
            bus = business_of(d(), want)
            entries = money_owed_by(d(), want, (bus or {}).get("owner_resident_id"))
        else:
            entries = list(d().get("rg_money_owed", {}).values())
        items = [{**owed_measure(o, today()), "party_name": name_of(d(), o.get("party_id")), "reason": o.get("reason")}
                 for o in entries if not (unpaid_only and o.get("paid"))]
        what = looked(set(), party=want, unpaid_only="yes" if unpaid_only else "")
        return listing(items, sentence=(f"Looked for: {what}. Found {len(items)}." if items else
                                        f"Looked for: {what}. The registry holds no money owed that matches."))

    return app



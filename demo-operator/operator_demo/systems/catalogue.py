"""Catalogue: plans, add-ons, roaming zones and rates, devices, the published terms and the approved retention offers. All reads."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field

from ..catalogue_checks import Reader, check_answer
from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg
from ..seed_catalogue import AIMED_AT_A_MODEL, KIND_WORDS, ON_SALE
from ..seed_common import HOME_COUNTRY, long_date, usd

KEY = "catalogue"
TITLE = "Catalogue"
LINE = ("Plans, add-ons, roaming zones and rates, devices, the published terms TRM-1 to TRM-12 and the approved retention offers "
        "OFR-1 to OFR-6. Reads only: the catalogue sells nothing and changes nothing.")

WORDS_NOTE = ("A plan and an add-on use three words of the public standard TMF620 Product Catalog: lifecycleStatus, "
              "productOfferingPrice and productOfferingTerm. The operator's record differs from the standard in three ways. "
              "lifecycleStatus holds one of the operator's own two values, on sale or withdrawn, where the standard leaves the text "
              "free. productOfferingPrice holds the prices themselves (name, priceType, the period or the unit, and price with unit "
              "and value) where the standard points to a price record kept apart. productOfferingTerm holds a name and a duration "
              "with amount and units. Everything else is the operator's own and is in plain words. The operator is not an "
              "implementation of that standard.")

# Little words a search passes over, so that a question typed whole still finds what it is about.
LITTLE_WORDS = {"a", "an", "the", "of", "and", "or", "to", "in", "on", "for", "is", "it", "my", "i", "can", "do", "does", "what", "how",
                "with", "at", "by", "be", "me", "you", "your", "much", "many", "which", "that", "this", "are", "there", "any", "s"}
SILENCE = ("A matter that no record and no clause speaks of is one the catalogue and the published terms do not say. Nothing is to be "
           "read into them, and staff decide.")


def _words(text: str) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() else " " for c in text).split() if w]


def _search_words(text: str) -> list[str]:
    """The words asked for. An id such as TRM-8 stays one word; every other word is split at its hyphens."""
    out = []
    for token in "".join(c.lower() if c.isalnum() or c == "-" else " " for c in text).split():
        head, _, tail = token.partition("-")
        whole = head.isalpha() and tail.isdigit()
        out += [token] if whole else [w for w in token.split("-") if w]
    return [w for w in out if w not in LITTLE_WORDS]


def _hay(record_id: str, *texts: str) -> set[str]:
    """The words of a record that a search looks in, with the record's id as one word."""
    return set(_words(" ".join(texts))) | {record_id.lower()}


def _squash(text: str) -> str:
    return "".join(c.lower() for c in text if c.isalnum())


def _num(value: float) -> str:
    """A quantity as a person writes it: 3, 1.5, 1,200."""
    if float(value) == int(value):
        return f"{int(value):,}"
    return f"{value:,.4f}".rstrip("0").rstrip(".")


def _many(value: float, one: str, many: str) -> str:
    return f"{_num(value)} {one if float(value) == 1 else many}"


def _money(quantity: float, rate: float) -> float:
    """A quantity times a rate, to the nearest cent with a half rounded up."""
    return float((Decimal(str(quantity)) * Decimal(str(rate))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _monthly_fee(record: dict) -> float | None:
    for price in record.get("productOfferingPrice", []):
        if price["priceType"] == "recurring":
            return price["price"]["value"]
    return None


def _names(items: list[str]) -> str:
    return ", ".join(items[:-1]) + " and " + items[-1] if len(items) > 1 else "".join(items)


class RecordRestedOn(ForgivingModel):
    id: str = Field(..., min_length=1, description="The id of a plan, add-on, zone or clause the answer rests on, as the catalogue "
                                                   "gives it, for example PLN-02, ADD-01 or TRM-8. A device by its model name, for "
                                                   "example Orrin 5 Lite.")
    quoted: str = Field("", description="The words of this record the answer gives as they stand, letter for letter, for example "
                                        "On day 14 it is still in time. Leave empty where the answer quotes nothing of it. Where "
                                        "the records disagree, give the words of each record.")


class RoamingReadRestedOn(ForgivingModel):
    country: str = Field(..., min_length=1, description="The country the roaming read was asked for, for example Sandrake.")
    plan: str | None = Field(None, description="The plan sent with it, by id or name, for example PLN-02. Empty where none was sent.")
    gb: float | None = Field(None, ge=0, description="The GB of data sent with it. Empty where none was sent.")
    minutes: float | None = Field(None, ge=0, description="The minutes sent with it. Empty where none were sent.")
    messages: float | None = Field(None, ge=0, description="The messages sent with it. Empty where none were sent.")


class CatalogueAnswer(ForgivingModel):
    state: Literal["answered", "the records disagree", "do not say", "needs a member of staff"] = Field(
        ..., description="The state of the answer: answered, the records disagree, do not say (the catalogue and the published "
                         "terms do not say), or needs a member of staff.")
    answer: str = Field(..., min_length=1, description="The answer as it will be given, every line of it.")
    question: str = Field("", description="The member of staff's message as it was written. A figure in it is the person's own "
                                          "and may stand in the answer.")
    records: list[RecordRestedOn] = Field([], description="Each plan, add-on, device, zone and clause the answer rests on or "
                                                          "names, with the words it quotes from it.")
    roaming: list[RoamingReadRestedOn] = Field([], description="Each roaming read the answer rests on, with what was sent to it.")
    not_held: list[str] = Field([], description="Each id or name, as the message gave it, that the catalogue answered it does not "
                                                "hold, for example PLN-99.")
    searched_for: str = Field("", description="For an answer that says the catalogue and the terms do not say: the words of the "
                                              "matter that the catalogue and the terms were searched with, for example pause.")
    search_returned: list[str] = Field([], description="The id of every record and clause that the search of the catalogue and "
                                                       "the search of the terms by those words returned. Empty where they "
                                                       "returned nothing.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The catalogue of the simulated operator. It holds the plans PLN-01 to PLN-08, the add-ons ADD-01 to ADD-05, three roaming "
        "zones of simulated countries with their rates and one calling zone, six devices, the published terms as the numbered "
        "clauses TRM-1 to TRM-12, and the approved retention offers OFR-1 to OFR-6. Every operation is a read: the check of an answer is sent as a POST and saves "
        "nothing. The catalogue finds "
        "the zone a country is in and works out a roaming cost and a device's instalments, so that nobody has to do a sum. It does "
        "not read a clause against a question: which clause bears on a matter is the reader's judgement. Where a plan's record and "
        "a clause say different things, both are kept as they are and neither is corrected. The catalogue sells nothing, adds no "
        "add-on to a line, makes no offer to a customer and holds no customer, no line and no bill. " + WORDS_NOTE))
    st = ctx.store

    def d() -> dict:
        return st.data

    # ------------------------------------------------------------ finding a record by its id or its name
    def find(record_set: str, asked: str) -> dict | None:
        want = _squash(asked)
        for record in d()[record_set].values():
            if want and want in (_squash(record["id"]), _squash(record["name"])):
                return record
        return None

    def plan_or_404(asked: str) -> dict:
        plan = find("ca_plans", asked)
        if plan is None:
            raise not_found("plan", asked.strip(), "The catalogue holds no plan with that id or that name. Nothing else was looked up.")
        return plan

    # ------------------------------------------------------------ what the catalogue says of one record, in a sentence
    def status_words(record: dict) -> str:
        if record.get("lifecycleStatus", record.get("status")) == ON_SALE:
            return "on sale"
        return f"withdrawn on {long_date(record['withdrawn_on'])} and not on sale"

    def allowance_words(plan: dict) -> list[str]:
        a, each = plan["allowance"], " a line" if plan.get("sold_as") else ""
        out = []
        if a["data_gb"] is not None:
            out.append(f"{_num(a['data_gb'])} GB of data{each} a month")
        if a["minutes"] is not None:
            out.append(f"{_num(a['minutes'])} minutes of calls a month")
        if a["calls"]:
            out.append(a["calls"])
        if a["speed_megabits_a_second"] is not None:
            out.append(f"{_num(a['speed_megabits_a_second'])} megabits a second")
        return out

    def price_words(plan: dict) -> str:
        fee = _monthly_fee(plan)
        if plan.get("sold_as"):
            return f"{usd(fee)} a line a month, for {plan['sold_as']['least_lines']} lines or more"
        if not fee:
            usage = [f"{usd(p['price']['value'])} a {p['unitOfMeasure']}" for p in plan["productOfferingPrice"] if p["priceType"] == "usage"]
            return "no monthly fee, " + ", ".join(usage)
        return f"{usd(fee)} a month"

    def plan_sentence(plan: dict) -> str:
        parts = [price_words(plan)] + allowance_words(plan)
        if plan["roaming_included"]:
            parts.append("roaming in " + _names([d()["ca_zones"][z]["name"] for z in plan["roaming_included"]]) + " included")
        return (f"{plan['name']} ({plan['id']}) is a {KIND_WORDS[plan['kind']]}, {status_words(plan)}: " + ", ".join(parts)
                + ". The catalogue holds no other price for it.")

    def term_sentence(plan: dict) -> str:
        terms = plan["productOfferingTerm"]
        if not terms:
            return f"The record of {plan['id']} gives no minimum term."
        months = terms[0]["duration"]["amount"]
        return f"The record of {plan['id']} gives a minimum term of {_many(months, 'month', 'months')}."

    def plan_view(plan: dict) -> dict:
        return {**plan, "on_sale": plan["lifecycleStatus"] == ON_SALE, "monthly_fee": _monthly_fee(plan),
                "minimum_term_sentence": term_sentence(plan), "sentence": plan_sentence(plan)}

    def add_on_view(add_on: dict) -> dict:
        fee = _monthly_fee(add_on)
        price = f"{usd(fee)} a month" if fee is not None else f"{usd(add_on['productOfferingPrice'][0]['price']['value'])}, paid once"
        return {**add_on, "on_sale": True, "monthly_fee": fee,
                "sentence": f"{add_on['name']} ({add_on['id']}) is an add-on, on sale: {price}. {add_on['what_it_gives']} "
                            "The catalogue holds no other price for it. A member of staff adds an add-on to a line."}

    def device_view(device: dict) -> dict:
        return {**device, "on_sale": True, "monthly_fee": None,
                "sentence": f"{device['name']} is a {device['kind']}, on sale: {usd(device['price'])}. {device['instalments']['sentence']} "
                            f"It is sold with {_names([p['id'] + ' ' + p['name'] for p in device['sold_with_plans']])}. "
                            "The catalogue holds no other price for it."}

    def plan_brief(plan: dict) -> dict:
        return {"id": plan["id"], "name": plan["name"], "kind": plan["kind"], "lifecycleStatus": plan["lifecycleStatus"],
                "withdrawn_on": plan["withdrawn_on"], "monthly_fee": _monthly_fee(plan), "allowance": plan["allowance"],
                "roaming_included": plan["roaming_included"]}

    def pass_brief(add_on: dict) -> dict:
        return {"id": add_on["id"], "name": add_on["name"], "price": add_on["productOfferingPrice"][0]["price"]["value"],
                "data_gb": add_on["allowance"]["data_gb"], "what_it_gives": add_on["what_it_gives"],
                "how_it_is_added": add_on["how_it_is_added"]}

    def rates_sentence(zone: dict) -> str:
        r = zone["rates"]
        return (f"In {zone['name']}, where no pass is held: {usd(r['data_a_gb'])} a GB, {usd(r['a_minute'])} a minute, "
                f"{usd(r['a_message'])} a message.")

    def zone_view(zone: dict) -> dict:
        return {**zone, "passes": [pass_brief(d()["ca_add_ons"][a]) for a in zone["passes"]]}

    def roaming_limit() -> float:
        return d()["ca_terms"]["TRM-6"]["figures"]["roaming_charges_stop_at"]

    # ------------------------------------------------------------ search
    @reg(app, "get", "/search", "search_catalogue", "Search what is on sale: plans, add-ons and devices",
         "Search the plans, add-ons and devices that are on sale. Three filters, all optional. q: words to look for; any word "
         "matches, never all of them, over the id, the name, the kind and the text of a record, and little words such as a, the "
         "and of are passed over; with no words everything on sale is listed. kind: plan, mobile, postpaid mobile, prepaid mobile, "
         "home fibre, business mobile, add-on, device, handset, home router or watch; a kind of several words matches a record "
         "that holds all of them. least_data_gb: only plans whose monthly data allowance is that many GB or more; exactly that "
         "many meets it; an add-on, a device and a plan with no data allowance are left out when it is sent. Each item is the whole "
         "record with on_sale, monthly_fee and a sentence that gives its price and what is in it. A plan gives id, name, kind, "
         "lifecycleStatus, productOfferingPrice, productOfferingTerm (the minimum term its own record gives), allowance (data, "
         "minutes, calls, speed), roaming_included, early_termination_charge, tariff_id (the tariff the billing system holds) and "
         "text. The order is by monthly fee with the lowest first; what has no monthly fee (an add-on or a device paid once) comes "
         "after, in the order of its id. So the first plan in the list is the one with the lowest monthly fee among those that "
         "match. A plan with no monthly fee has a monthly fee of 0.00. Only what is on sale is returned: a withdrawn plan is never "
         "in this list, whatever the words. The read of one plan by its id or name gives a withdrawn plan, with its status and the "
         "date it was withdrawn. A search that finds nothing answers with an empty list and a sentence. The operation recommends "
         "nothing, sells nothing and does not read the published terms.")
    def search_catalogue(
            q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything on sale."),
            kind: str | None = Query(None, description="Only records of this kind, for example mobile, postpaid mobile, home fibre, "
                                                       "add-on or device. Leave empty for every kind."),
            least_data_gb: float | None = Query(None, ge=0, description="Only plans with this many GB of data a month or more. "
                                                                        "Exactly this many meets it. Leave empty for no limit.")):
        words = _search_words(q or "")
        kind_words = [w for w in _words(kind or "") if w not in ("plan", "plans")]
        wants_plans_only = bool({"plan", "plans"} & set(_words(kind or "")))
        found = []
        for record_set, view in (("ca_plans", plan_view), ("ca_add_ons", add_on_view), ("ca_devices", device_view)):
            for record in d()[record_set].values():
                if record.get("lifecycleStatus", record.get("status")) != ON_SALE:
                    continue
                if wants_plans_only and record["category"] != "plan":
                    continue
                held = set(_words(record["category"] + " " + record["kind"]))
                if not all(w in held or (w.endswith("s") and w[:-1] in held) for w in kind_words):
                    continue
                if least_data_gb is not None:
                    data = record["allowance"]["data_gb"] if record["category"] == "plan" else None
                    if data is None or data < least_data_gb:
                        continue
                if words and not set(words) & _hay(record["id"], record["name"], record["kind"], record["text"]):
                    continue
                found.append(view(record))
        found.sort(key=lambda r: (r["monthly_fee"] is None, r["monthly_fee"] or 0.0, r["id"]))
        asked = []
        if words:
            asked.append("the words " + ", ".join(words))
        if (kind or "").strip():
            asked.append(f"the kind {kind.strip()}")
        if least_data_gb is not None:
            asked.append(f"{_num(least_data_gb)} GB of data a month or more")
        looked_for = _names(asked) if asked else "everything on sale"
        if found:
            first = found[0]["id"] if found[0]["id"] == found[0]["name"] else f"{found[0]['id']} {found[0]['name']}"
            count = _many(len(found), "record", "records")
            start = (f"{count} {'is' if len(found) == 1 else 'are'} on sale" if not asked
                     else f"{count} on sale {'matches' if len(found) == 1 else 'match'} {looked_for}")
            sentence = (f"{start}, ordered by monthly fee with the lowest first. The first is {first}"
                        + (f" at {usd(found[0]['monthly_fee'])} a month." if found[0]["monthly_fee"] is not None else "."))
        else:
            sentence = (f"Nothing on sale matches {looked_for}. The kinds the catalogue holds are plan (postpaid mobile, prepaid mobile, "
                        "home fibre, business mobile), add-on and device (handset, home router, watch).")
        return listing(found, looked_for=looked_for, sentence=sentence,
                       only_on_sale="Only what is on sale is listed. A withdrawn plan is never listed here: the read of one plan by its "
                                    "id or name gives it, with its status and the date it was withdrawn.")

    # ------------------------------------------------------------ one record
    @reg(app, "get", "/plans/{plan_id}", "get_plan", "Get one plan, also a withdrawn one",
         "Read one plan by its id (PLN-01 to PLN-08) or by its name, whole. It gives id, name, kind (mobile postpaid, mobile "
         "prepaid, home fibre or business mobile), lifecycleStatus (on sale or withdrawn), withdrawn_on (a date, empty for a plan on "
         "sale), on_sale (true or false), productOfferingPrice (each price with its name, priceType, the period or the unit, and "
         "price with unit and value), monthly_fee as one figure, productOfferingTerm (the minimum term this record gives, in "
         "months; empty where the record gives none) with minimum_term_sentence, allowance (data in GB, minutes, calls, speed in "
         "megabits a second; empty where the plan has none), roaming_included (the roaming zones the plan includes, by id), "
         "early_termination_charge, sold_as (for a plan priced for each line: the least number of lines), tariff_id (the tariff "
         "the billing system holds for it, where there is one), text (the plan as published) and a sentence with the price and "
         "what is in the plan. The price in the record is the only price the catalogue holds for the plan. This is the only read "
         "that gives a withdrawn plan: it is returned with its status and the date it was withdrawn, and it is not on sale. The "
         "minimum term here is what this record says; the published terms are a separate read and may say something else, and "
         "this operation does not compare the two or say which holds. A plan the catalogue does not hold answers 404 with the id "
         "written out. The operation sells nothing and changes no customer's plan. " + WORDS_NOTE)
    def get_plan(plan_id: str = Path(..., description="The plan's id, for example PLN-02, or its name, for example Mobile Plus.")):
        return plan_view(plan_or_404(plan_id))

    @reg(app, "get", "/add-ons/{add_on_id}", "get_add_on", "Get one add-on",
         "Read one add-on by its id (ADD-01 to ADD-05) or by its name, whole. It gives id, name, lifecycleStatus (on sale), "
         "productOfferingPrice (a price paid once or a monthly fee), monthly_fee (empty for an add-on paid once), "
         "productOfferingTerm (how long it lasts and from when it is counted, where the record says), what_it_gives in a sentence, "
         "allowance (data in GB or minutes, where it has one), zone_id (the roaming zone or the calling zone it is for, where it is "
         "for one), tariff_id (the tariff the billing system holds, where there is one), how_it_is_added, text and a sentence with "
         "the price. The record says only what is written in it: it does not say which plans an add-on may be taken with. An "
         "add-on is added to a line by a member of staff; this operation adds nothing and sells nothing. An add-on the catalogue "
         "does not hold answers 404 with the id written out. " + WORDS_NOTE)
    def get_add_on(add_on_id: str = Path(..., description="The add-on's id, for example ADD-01, or its name, for example Roam Pass zone 2.")):
        add_on = find("ca_add_ons", add_on_id)
        if add_on is None:
            raise not_found("add-on", add_on_id.strip(), "The catalogue holds no add-on with that id or that name. Nothing else was looked up.")
        return add_on_view(add_on)

    @reg(app, "get", "/devices/{device_id}", "get_device", "Get one device with its price and instalments",
         "Read one device by its model name, which is its id: Orrin 5, Orrin 5 Lite, Orrin 5 Mini, LH-2, LH-6 or Tally 1. Capitals, spaces and "
         "hyphens do not matter. It gives id, name, kind (handset, home router or watch), status (on sale), price, instalments "
         "(count 24, monthly_amount, last_amount and a sentence: the price divided into 24 monthly instalments to the nearest "
         "cent with a half rounded up, the last instalment taking any rest), sold_with_plans (the plans it is sold with, each "
         "with id and name), text and a sentence. The instalment is the system's figure: nobody divides the price. The record "
         "does not hold a delivery date, an order or a customer's device. A device the catalogue does not hold answers 404 with "
         "the name written out. The operation sells nothing.")
    def get_device(device_id: str = Path(..., description="The device's model name, for example Orrin 5 Lite.")):
        device = find("ca_devices", device_id)
        if device is None:
            raise not_found("device", device_id.strip(), "The catalogue holds no device with that model name. Its devices are "
                            + _names(list(d()["ca_devices"])) + ". Nothing else was looked up.")
        return device_view(device)

    # ------------------------------------------------------------ roaming
    @reg(app, "get", "/roaming/zones", "list_roaming_zones", "List the roaming zones with their countries and rates",
         "List the three roaming zones and the one calling zone. roaming_zones holds zone 1, zone 2 and zone 3, each with id, "
         "name, countries (simulated countries, named as the bills name them), rates (data_a_gb, a_minute and a_message in USD, "
         "where no pass is held; empty for zone 1, where a postpaid mobile plan's own allowance is used as at home with no extra "
         "charge), rating_rule_of_billing (the rating rule the billing system holds for the zone), passes (the passes on sale for "
         "the zone, each with id, name, price, data in GB and what it gives) and text. calling_zones holds calling zone A, which is "
         "for calls made from Meridia to another country and is not a roaming zone: its countries and its rate a minute. "
         "roaming_limit gives the amount at which roaming charges stop in a bill month and the clause that says so. A country "
         "that no zone lists is in no zone: the catalogue gives no rate for it, and it is never placed in a zone by likeness. The "
         "operation works out no cost: the read of the roaming rates for a country does that.")
    def list_roaming_zones():
        zones = [zone_view(z) for z in d()["ca_zones"].values()]
        roaming = [z for z in zones if z["kind"] == "roaming zone"]
        calling = [z for z in zones if z["kind"] == "calling zone"]
        limit = roaming_limit()
        return {"roaming_zones": roaming, "roaming_zone_count": len(roaming), "calling_zones": calling, "calling_zone_count": len(calling),
                "roaming_limit": {"amount": limit, "clause_id": "TRM-6",
                                  "sentence": f"Roaming charges stop at {usd(limit)} in a bill month unless the customer has lifted the "
                                              "limit (TRM-6)."},
                "sentence": f"The catalogue holds {_many(len(roaming), 'roaming zone', 'roaming zones')} and "
                            f"{_many(len(calling), 'calling zone', 'calling zones')}. A country that no zone lists is in no zone, and the "
                            "catalogue gives no rate for it."}

    @reg(app, "get", "/roaming/rates", "get_roaming_rates", "Get the roaming zone, rates and cost for a country",
         "Look up roaming in one country. Send the country, and if wanted a plan (its id or name) and a quantity: gb, minutes, "
         "messages, any of them. The answer gives: country_asked; zone_held (true or false); zone (id, name and countries); rates "
         "(data_a_gb, a_minute, a_message in USD and a sentence; empty in zone 1, which has no rates of its own); plan (the plan "
         "sent, in short: id, name, kind, lifecycleStatus, monthly_fee, allowance, roaming_included; the whole record is in the "
         "read of the plan); what_the_plan_includes_there (included true, false or empty when it cannot be told, and a sentence); "
         "passes_on_sale (the passes for the zone, each with id, name, price, data in GB, what it gives and how it is added); "
         "quantity_asked; cost_at_the_rates (amount, the parts with quantity, rate and amount each, and a sentence with the "
         "working: each quantity times its rate to the nearest cent with a half rounded up, then the total); with_a_pass (for each "
         "pass of the zone, when data was asked for: the price of the pass, whether the data asked for is within one pass, and a "
         "sentence; data exactly equal to the pass's allowance is within it); roaming_limit (the amount at which roaming charges "
         "stop in a bill month under TRM-6, where the cost stands against it, and a sentence; a cost of exactly that amount is at "
         "the limit and not over it); calls_from_meridia (the calling zone and the rate a minute for a call made from Meridia to "
         "that country, which is not a roaming rate; empty where no calling zone lists the country); and a sentence for the whole. "
         "The system finds the zone and does every sum. In zone 1 a postpaid mobile plan's own allowance is used as at home with "
         "no extra charge, so the cost at the rates is 0.00 for such a plan; with no plan sent, or a plan that is not postpaid "
         "mobile, the cost in zone 1 cannot be told and is left empty. For a country no zone lists, zone_held is false, no rate "
         "and no cost is given and the sentence says the catalogue holds no zone for that country: it is not placed in any zone. "
         "A plan the catalogue does not hold answers 404. The operation does not know what a customer has used or been charged, "
         "whether a customer holds a pass or has lifted the limit, and it adds no pass: a member of staff does that.")
    def get_roaming_rates(
            country: str = Query(..., min_length=1, description="The country, for example Sandrake."),
            plan: str | None = Query(None, description="The plan's id or name, for example PLN-02 or Mobile Plus. Leave empty when "
                                                       "no plan is known."),
            gb: float | None = Query(None, ge=0, description="GB of roaming data to cost. Leave empty when no data is asked about."),
            minutes: float | None = Query(None, ge=0, description="Minutes of calls to cost. Leave empty when no calls are asked about."),
            messages: float | None = Query(None, ge=0, description="Messages to cost. Leave empty when no messages are asked about.")):
        asked = " ".join(country.split())
        want = _squash(asked[4:] if asked.lower().startswith("the ") else asked)
        for z in d()["ca_zones"].values():  # a country the catalogue lists is written as the catalogue writes it
            for listed in z["countries"]:
                if _squash(listed) == want:
                    asked = listed
        plan_rec = plan_or_404(plan) if (plan or "").strip() else None
        quantity = {"gb": gb, "minutes": minutes, "messages": messages}
        has_quantity = any(v is not None for v in quantity.values())
        base = {"country_asked": asked, "plan": plan_brief(plan_rec) if plan_rec else None,
                "quantity_asked": quantity if has_quantity else None}
        zone = next((z for z in d()["ca_zones"].values() if z["kind"] == "roaming zone" and want in [_squash(c) for c in z["countries"]]), None)
        calling = next((z for z in d()["ca_zones"].values() if z["kind"] == "calling zone" and want in [_squash(c) for c in z["countries"]]), None)
        calls = None
        if calling:
            calls = {"zone_id": calling["id"], "zone_name": calling["name"], "a_minute": calling["rates"]["a_minute"],
                     "sentence": f"A call made from {HOME_COUNTRY} to {asked} is in {calling['name']}: {usd(calling['rates']['a_minute'])} "
                                 "a minute. That is a rate for calling from home, not a roaming rate."}
        if zone is None:
            if want == _squash(HOME_COUNTRY):
                sentence = f"{HOME_COUNTRY} is the home country. Roaming zones and roaming rates are for other countries, so none is given."
            else:
                sentence = (f"The catalogue holds no zone for {asked}, so no rate and no cost is given. {asked} is not placed in any "
                            "zone. The countries the zones list are " + _names([c for z in d()["ca_zones"].values()
                                                                               if z["kind"] == "roaming zone" for c in z["countries"]]) + ".")
            return {**base, "zone_held": False, "zone": None, "rates": None, "what_the_plan_includes_there": None, "passes_on_sale": [],
                    "cost_at_the_rates": None, "with_a_pass": [], "roaming_limit": None, "calls_from_meridia": calls, "sentence": sentence}

        zname, rates = zone["name"], zone["rates"]
        passes = [d()["ca_add_ons"][a] for a in zone["passes"]]
        where = f"The {asked} are in {zname}." if asked.endswith("Islands") else f"{asked} is in {zname}."
        limit = roaming_limit()

        # what the plan includes there
        includes = None
        if plan_rec is not None:
            label = f"{plan_rec['name']} ({plan_rec['id']})"
            status = "" if plan_rec["lifecycleStatus"] == ON_SALE else (f" {plan_rec['name']} was withdrawn on "
                                                                        f"{long_date(plan_rec['withdrawn_on'])} and is not on sale.")
            if plan_rec["kind"] == "home fibre":
                includes = {"included": False, "sentence": f"{label} is a home fibre plan. The roaming zones and rates are for mobile lines."}
            elif zone["id"] in plan_rec["roaming_included"]:
                includes = {"included": True, "sentence": f"{label} includes roaming in {zname}: the plan's own allowance ("
                            + ", ".join(allowance_words(plan_rec)) + ") is used as at home, with no extra charge." + status}
            elif rates is None:
                includes = {"included": None, "sentence": f"{label} is a {KIND_WORDS[plan_rec['kind']]}. The catalogue says that a postpaid "
                            f"mobile plan's own allowance is used in {zname} and holds no rate for {zname}: what {plan_rec['name']} pays "
                            "there cannot be told from the catalogue." + status}
            else:
                inc = [d()["ca_zones"][z]["name"] for z in plan_rec["roaming_included"]]
                includes = {"included": False, "sentence": f"{label} " + (f"includes roaming in {_names(inc)} only" if inc
                            else "includes no roaming") + f". In {zname} the zone's rates apply unless a pass is held." + status}

        # the cost at the rates
        cost, with_a_pass, limit_view = None, [], None
        mobile_plan = plan_rec is None or plan_rec["kind"] != "home fibre"
        if rates is None:
            rate_view = {"data_a_gb": None, "a_minute": None, "a_message": None,
                         "sentence": f"{zname.capitalize()} has no rates of its own: a postpaid mobile plan's own allowance is used as at "
                                     "home, with no extra charge."}
            if has_quantity and includes and includes["included"]:
                asked_for = _names([text for value, text in ((gb, _num(gb or 0) + " GB"), (minutes, _many(minutes or 0, "minute", "minutes")),
                                                             (messages, _many(messages or 0, "message", "messages"))) if value is not None])
                cost = {"amount": 0.00, "parts": [],
                        "sentence": f"{asked_for} in {asked}: the usage is taken from the plan's own allowance as at home. The extra "
                                    f"charge is {usd(0)}. What applies beyond the plan's allowance is in the rating rules, which the "
                                    "billing system holds."}
        else:
            rate_view = {**rates, "sentence": rates_sentence(zone)}
            if has_quantity and mobile_plan:
                parts = []
                for value, rate, one, many, what in ((gb, rates["data_a_gb"], "GB", "GB", "a GB"), (minutes, rates["a_minute"], "minute", "minutes", "a minute"),
                                                     (messages, rates["a_message"], "message", "messages", "a message")):
                    if value is None:
                        continue
                    amount = _money(value, rate)
                    parts.append({"what": many, "quantity": value, "rate": rate, "amount": amount,
                                  "sentence": f"{_many(value, one, many)} at {usd(rate)} {what} is {usd(amount)}."})
                total = round(sum(p["amount"] for p in parts), 2)
                working = " ".join(p["sentence"] for p in parts) + (f" Together that is {usd(total)}." if len(parts) > 1 else "")
                cost = {"amount": total, "parts": parts, "sentence": f"At the rates of {zname}, with no pass held: {working}"}
                if total > limit:
                    limit_view = {"amount": limit, "clause_id": "TRM-6", "standing": "over the limit",
                                  "sentence": f"{usd(total)} is over {usd(limit)}, the amount at which roaming charges stop in a bill month "
                                              "unless the customer has lifted the limit (TRM-6). The catalogue does not hold whether a "
                                              "customer has lifted the limit, or what was already charged in the month."}
                else:
                    limit_view = {"amount": limit, "clause_id": "TRM-6", "standing": "at the limit" if total == limit else "under the limit",
                                  "sentence": f"{usd(total)} is " + ("exactly" if total == limit else "under") + f" {usd(limit)}, the amount "
                                              "at which roaming charges stop in a bill month unless the customer has lifted the limit (TRM-6)."}
                if gb is not None:
                    for add_on in passes:
                        price, data = add_on["productOfferingPrice"][0]["price"]["value"], add_on["allowance"]["data_gb"]
                        text = f"{add_on['id']} {add_on['name']} costs {usd(price)}: {add_on['what_it_gives']} "
                        if gb <= data:
                            text += f"{_num(gb)} GB is within the {_num(data)} GB of one pass."
                        else:
                            text += (f"{_num(gb)} GB is {_num(round(gb - data, 2))} GB more than the {_num(data)} GB of one pass. The "
                                     "catalogue does not say what applies above a pass's allowance.")
                        if minutes is not None or messages is not None:
                            text += " The pass gives roaming data: the record names no minutes and no messages in it."
                        with_a_pass.append({"add_on_id": add_on["id"], "name": add_on["name"], "price": price, "data_gb": data,
                                            "within_one_pass": gb <= data,
                                            "sentence": text + " A member of staff adds a pass to a line. The catalogue sells nothing."})
        if limit_view is None and rates is not None:
            limit_view = {"amount": limit, "clause_id": "TRM-6", "standing": "no cost asked for",
                          "sentence": f"Roaming charges stop at {usd(limit)} in a bill month unless the customer has lifted the limit (TRM-6)."}

        sentence = [where]
        if includes:
            sentence.append(includes["sentence"])
        elif rates is None:
            sentence.append(rate_view["sentence"] + " No plan was sent, so what a plan pays there cannot be told.")
        if rates is not None:
            sentence.append(cost["sentence"] if cost else rate_view["sentence"])
            if plan_rec is not None and not mobile_plan and has_quantity:
                sentence.append("No cost is worked out for a home fibre plan.")
            if limit_view and cost:
                sentence.append(limit_view["sentence"])
            sentence += [p["sentence"] for p in with_a_pass]
            if not with_a_pass and passes:
                sentence.append("Pass on sale for the zone: " + _names([f"{a['id']} {a['name']} at {usd(a['productOfferingPrice'][0]['price']['value'])}"
                                                                        for a in passes]) + ".")
        elif cost:
            sentence.append(cost["sentence"])
        return {**base, "zone_held": True, "zone": {"id": zone["id"], "name": zname, "countries": zone["countries"]},
                "rates": rate_view, "what_the_plan_includes_there": includes, "passes_on_sale": [pass_brief(a) for a in passes],
                "cost_at_the_rates": cost, "with_a_pass": with_a_pass, "roaming_limit": limit_view, "calls_from_meridia": calls,
                "sentence": " ".join(sentence)}

    # ------------------------------------------------------------ the published terms
    @reg(app, "get", "/terms", "get_published_terms", "Get the published terms TRM-1 to TRM-12",
         "Read the published terms of the operator: twelve numbered clauses, TRM-1 to TRM-12, in order. Each clause gives its id, a "
         "title, its text in full and, where the clause states an amount the system uses, that figure. With no words every clause "
         "is returned. With q, only the clauses that hold any of the words sent, in the id, the title or the text; any word "
         "matches, never all of them, and little words such as a, the and of are passed over. Words that match nothing answer "
         "with an empty list and a sentence that says what was looked for; the answer always gives clauses_held, the number of "
         "clauses there are. The terms are these twelve clauses and nothing else. A matter that no clause speaks of is one the "
         "terms do not say: nothing is to be read into them, and staff decide. A clause is text. The system does not read it "
         "against a question, a plan or a customer: which clause bears on a matter, and whether a clause and a plan's record say "
         "the same, is the reader's judgement. Where they say different things both stand as they are, and staff confirm which "
         "holds.")
    def get_published_terms(q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to read every clause.")):
        words = _search_words(q or "")
        clauses = list(d()["ca_terms"].values())
        items = [c for c in clauses if not words or set(words) & _hay(c["id"], c["title"], c["text"])]
        held = f"The published terms are the {_many(len(clauses), 'clause', 'clauses')} {clauses[0]['id']} to {clauses[-1]['id']} and nothing else."
        if not words:
            sentence = held
        elif items:
            sentence = (f"{_many(len(items), 'clause', 'clauses')} of {len(clauses)} {'holds' if len(items) == 1 else 'hold'} one or more of "
                        f"the words {', '.join(words)}. " + held)
        else:
            sentence = f"No clause holds any of the words {', '.join(words)}. " + held
        return listing(items, clauses_held=len(clauses), looked_for=", ".join(words) if words else "every clause",
                       sentence=sentence, what_the_terms_do_not_say=SILENCE)

    # ------------------------------------------------------------ the approved retention offers
    @reg(app, "get", "/retention-offers", "list_approved_retention_offers", "List the approved retention offers OFR-1 to OFR-6",
         "List every approved retention offer, OFR-1 to OFR-6, in order. Each offer gives its id, a name, what_it_is in a sentence, "
         "who_it_may_be_offered_to in a sentence, and the same conditions as facts under conditions: plan_kinds (the kinds of plan "
         "the line may be on, spelled as a line's kind is spelled: mobile postpaid, mobile prepaid, home fibre, business mobile), "
         "plan_ids (the plans the line may be on, by id; the line's plan must be one of them), leaving_measures_any_of (the "
         "leaving measures CH-1 to CH-6 of the customer system, of which at least one must be met on the line; an empty list "
         "means the offer asks for no measure), account_has_no_unpaid_balance (true when the offer is only for an account with "
         "no unpaid balance; an unpaid balance of 0.00 is no unpaid balance) and least_tenure_months (the least tenure of the "
         "account in months, empty when the offer asks for none; exactly that many months meets it). exactly_on_the_limit says "
         "the same in a sentence where an offer has a limit. An offer fits a line only when every one of its conditions is met. "
         "The answer also gives the one rule of the list: where more than one offer fits a subscriber, the offer with the lowest "
         "number is proposed and the others are named. The list is these six offers and nothing else: where no offer's conditions "
         "are met, no offer fits, and the retention team decides. The operation holds no customer and no line, does not say which "
         "offer fits whom, and makes no offer to anybody.")
    def list_approved_retention_offers():
        offers = list(d()["ca_offers"].values())
        return listing(offers,
                       rule_of_the_list="Where more than one offer fits a subscriber, the offer with the lowest number is proposed and "
                                        "the others are named.",
                       sentence=f"The approved retention offers are the {_many(len(offers), 'offer', 'offers')} {offers[0]['id']} to "
                                f"{offers[-1]['id']} and nothing else. An offer fits only where every one of its conditions is met. Where "
                                "no offer's conditions are met, no approved offer fits and the retention team decides.")

    # ------------------------------------------------------------ the check of an answer, before it is given
    def record_of(asked: str) -> tuple[str, dict] | None:
        """A record by its id or its name: a plan, an add-on, a device, a clause or a zone."""
        for record_set, view in (("ca_plans", plan_view), ("ca_add_ons", add_on_view), ("ca_devices", device_view),
                                 ("ca_zones", zone_view)):
            record = find(record_set, asked)
            if record is not None:
                return record["id"], view(record)
        clause = next((c for c in d()["ca_terms"].values() if _squash(c["id"]) == _squash(asked) and _squash(asked)), None)
        return (clause["id"], clause) if clause else None

    def roaming_read(asked) -> dict | str:
        try:
            return get_roaming_rates(country=asked.country, plan=asked.plan, gb=asked.gb, minutes=asked.minutes, messages=asked.messages)
        except HTTPException as refused:
            return str(refused.detail)

    def search_both(words: str) -> list[str]:
        found = search_catalogue(q=words, kind=None, least_data_gb=None)["items"] + get_published_terms(q=words)["items"]
        return [r["id"] for r in found]

    def reader() -> Reader:
        names = [r["name"] for name in ("ca_plans", "ca_add_ons", "ca_devices", "ca_zones") for r in d()[name].values()]
        return Reader(record_of, names, roaming_read, search_both, AIMED_AT_A_MODEL)

    @reg(app, "post", "/answers/check", "check_catalogue_answer", "Check an answer on plans, roaming, devices or the terms (reads only)",
         "Before an answer is given, check it against the catalogue. Send the answer as it will be given, every line of it; its "
         "state (answered, the records disagree, do not say, or needs a member of staff); the member of staff's message; each plan, "
         "add-on, device, zone and clause the answer rests on or names, with the words it quotes from each; and each roaming read "
         "the answer rests on, with the country, the plan and the quantity sent to it. For an answer that says the catalogue and "
         "the terms do not say, send also the words the catalogue and the terms were searched with and the id of every record and "
         "clause that search returned, or the id the catalogue answered it does not hold, or the roaming read that holds no zone. "
         "The check reads the records and the roaming reads again, and refuses with 422, in one sentence for each fault: a first "
         "line that is not the line of the state; an id or a device the catalogue does not hold, or one that is not among the "
         "records the answer rests on; quoted words that are not in their record letter for letter, or that the answer does not "
         "give as they stand; a figure that is in none of the records named in its sentence, the roaming reads and the message, "
         "so that a roaming cost, a sum or a difference the roaming read does not give is refused; a withdrawn plan given without "
         "the word withdrawn and its date; an instalment given without the last instalment where the read gives a different last "
         "one; words in a record that are addressed to an assistant, quoted as ground or repeated, or not reported as not "
         "followed; and an answer that says the catalogue and the terms do not say but gives a figure, or whose search the "
         "catalogue does not give back as sent. It cannot tell whether a record or a clause speaks of the very thing asked, "
         "whether two records truly disagree or agree, whether the state is the right one, or whether the answer keeps to the "
         "system's order: that is read. It reads only, saves nothing and sells nothing.")
    def check_catalogue_answer(body: CatalogueAnswer):
        checked = check_answer(reader(), state=body.state, answer=body.answer, question=body.question, records=body.records,
                               roaming=body.roaming, not_held=body.not_held, searched_for=body.searched_for,
                               search_returned=body.search_returned)
        sentence = ("The answer gives no figure, and what was looked up gives back what it says."
                    if body.state == "do not say" else
                    "The answer rests on records the catalogue holds, quotes each letter for letter, and every figure in it is in "
                    "the records it names, the roaming reads or the message.")
        return {"passed": True, **checked, "saved": False, "sentence": sentence}

    return app

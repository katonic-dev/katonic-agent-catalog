"""Seed data, quoting: the product model, the rating tables, the quoting rules and the quotes in hand.

The rating starts from the premium formula the whole insurer uses, so a risk with every factor at 1.00 is charged what the
policies of the starting data are charged. Every record is simulated.
"""

from __future__ import annotations

from .company import C

from datetime import date, timedelta

from .seed_policy import accommodation_limit, d_ago, d_ahead

VALID_DAYS, START_WITHIN_DAYS, MINIMUM_PREMIUM = 30, 30, 200.0
PRODUCTS = {
    "private_motor": {
        "product": "private_motor", "name": "Private motor", "wording_id": "TMI-MOT-01", "wording_version": "3", "term_days": 365,
        "risk_fields": [
            {"field": "vehicle", "type": "text", "what": "Make, model and year of the vehicle."},
            {"field": "registration", "type": "text", "what": "The registration mark."},
            {"field": "sum_insured", "type": "amount", "what": f"The value of the vehicle, in {C.currency}."},
            {"field": "deductible", "type": "choice", "choices": [250, 500, 1000], "what": "What the insured bears of each claim."},
            {"field": "main_driver_date_of_birth", "type": "date", "what": "Date of birth of the main driver, as YYYY-MM-DD."},
            {"field": "claims_in_last_3_years", "type": "whole number", "what": "Claims made by the main driver in the last three years."},
            {"field": "named_drivers", "type": "list of names", "what": "Other drivers named on the policy. May be empty."},
            {"field": "rating_area", "type": "choice", "choices": ["RA-1", "RA-2", "RA-3"], "optional": True,
             "what": "The rating area of the address: RA-1 Port Ilvane, RA-2 Marlow Reach, RA-3 Tallowby. Left out, RA-1 is rated."},
        ]},
    "home": {
        "product": "home", "name": "Home", "wording_id": "TMI-HOM-02", "wording_version": "2", "term_days": 365,
        "risk_fields": [
            {"field": "buildings_sum_insured", "type": "amount", "what": f"The cost of rebuilding the home, in {C.currency}."},
            {"field": "contents_sum_insured", "type": "amount", "what": f"The value of the contents, in {C.currency}."},
            {"field": "deductible", "type": "choice", "choices": [300, 500, 1000], "what": "What the insured bears of each claim."},
            {"field": "construction", "type": "choice", "choices": ["standard", "timber_frame", "thatched"], "what": "How the home is built."},
            {"field": "flood_zone", "type": "choice", "choices": ["low", "medium", "high"], "what": "The flood zone of the address."},
            {"field": "claims_in_last_3_years", "type": "whole number", "what": "Claims made at the home in the last three years."},
            {"field": "rating_area", "type": "choice", "choices": ["RA-1", "RA-2", "RA-3"], "optional": True,
             "what": "The rating area of the address: RA-1 Port Ilvane, RA-2 Marlow Reach, RA-3 Tallowby. Left out, RA-1 is rated."},
        ]},
}
TABLES = {
    "tables_id": "TMI-QTE-RT-1", "title": "Rating tables, personal lines",
    "base_premium": {"private_motor": "sum insured x 0.04 + 150", "home": "buildings sum insured x 0.0015 + contents sum insured x 0.008"},
    "factors": {
        "deductible": [{"value": 250, "factor": 1.0}, {"value": 300, "factor": 1.0}, {"value": 500, "factor": 0.93}, {"value": 1000, "factor": 0.85}],
        "claims_in_last_3_years": [{"value": "0", "factor": 1.0}, {"value": "1", "factor": 1.15}, {"value": "2 or more", "factor": 1.4}],
        "main_driver_age": [{"value": "17 to 24", "factor": 1.6}, {"value": "25 to 69", "factor": 1.0}, {"value": "70 or over", "factor": 1.25}],
        "named_drivers": [{"value": "each named driver", "factor": 1.05}],
        "construction": [{"value": "standard", "factor": 1.0}, {"value": "timber_frame", "factor": 1.35}, {"value": "thatched", "factor": 1.8}],
        "flood_zone": [{"value": "low", "factor": 1.0}, {"value": "medium", "factor": 1.2}, {"value": "high", "factor": 1.2}],
        # The three rating areas of servicing rule SR-2: a move to another area is re-rated with this factor.
        "rating_area": [{"value": "RA-1", "factor": 1.0}, {"value": "RA-2", "factor": 0.95}, {"value": "RA-3", "factor": 0.9}],
    },
    "minimum_premium": MINIMUM_PREMIUM,
    "rules": [
        {"rule": "QR-1", "text": "A vehicle with a sum insured above 60,000 is referred to an underwriter."},
        {"rule": "QR-2", "text": "A main driver under 21 with a vehicle above 25,000 is referred to an underwriter."},
        {"rule": "QR-3", "text": "Three or more claims in the last three years are referred to an underwriter."},
        {"rule": "QR-4", "text": "A home with a buildings sum insured above 900,000, or a thatched home, is referred to an underwriter."},
        {"rule": "QR-5", "text": "A home in a high flood zone is declined. No underwriter can approve it."},
        {"rule": "QR-6", "text": f"A quote is valid for {VALID_DAYS} days from the day it is rated. After that it is rated again before it is bound."},
        {"rule": "QR-7", "text": f"Cover starts on or after the insurer date and not more than {START_WITHIN_DAYS} days after it."},
        {"rule": "QR-8", "text": "The premium is rounded to a whole dollar and is never below the minimum premium."},
        {"rule": "QR-9", "text": "A quote is bound at the premium the tables give on the day it is bound. A stored premium that differs is rated again."},
    ],
}


def age_on(born_iso: str, on: date) -> int:
    born = date.fromisoformat(born_iso)
    return on.year - born.year - ((on.month, on.day) < (born.month, born.day))


def problems(product: str, risk: dict) -> list:
    """What is missing or not allowed in a risk, in sentences. Empty when the risk can be rated."""
    out, fields = [], PRODUCTS[product]["risk_fields"]
    known = {f["field"] for f in fields}
    out += [f"{k} is not a field of the {product} product." for k in risk if k not in known]
    for f in fields:
        v = risk.get(f["field"])
        if (v is None or v == "") and f.get("optional"):
            continue
        if v is None or v == "":
            out.append(f"{f['field']} is missing: {f['what']}")
        elif f["type"] == "choice" and v not in f["choices"]:
            out.append(f"{f['field']} must be one of {', '.join(str(c) for c in f['choices'])}.")
        elif f["type"] == "amount" and (isinstance(v, bool) or not isinstance(v, (int, float)) or v <= 0):
            out.append(f"{f['field']} must be an amount above 0.")
        elif f["type"] == "whole number" and (isinstance(v, bool) or not isinstance(v, int) or v < 0):
            out.append(f"{f['field']} must be a whole number, 0 or more.")
        elif f["type"] == "list of names" and not isinstance(v, list):
            out.append(f"{f['field']} must be a list of names. It may be empty.")
        elif f["type"] == "date":
            try:
                date.fromisoformat(str(v))
            except ValueError:
                out.append(f"{f['field']} must be a date as YYYY-MM-DD.")
    return out


def rate(product: str, risk: dict, today: date) -> dict:
    """The premium the tables give for a risk on a date, with every factor, the working and the rules that apply."""
    missing = problems(product, risk)
    if missing:
        return {"can_be_rated": False, "problems": missing, "premium": None, "factors": [], "referrals": [], "declines": [], "working": []}
    factors, refer, decline = [], [], []
    rule = lambda r: next(x for x in TABLES["rules"] if x["rule"] == r)
    claims = risk["claims_in_last_3_years"]
    if product == "private_motor":
        base = risk["sum_insured"] * 0.04 + 150
        said = f"Base premium: {C.n(risk['sum_insured'], 2)} x 0.04 + 150 = {C.n(base, 2)}"
        age = age_on(risk["main_driver_date_of_birth"], today)
        factors.append({"factor": "main_driver_age", "value": age, "multiplier": 1.6 if age < 25 else 1.25 if age >= 70 else 1.0})
        if risk["named_drivers"]:
            factors.append({"factor": "named_drivers", "value": len(risk["named_drivers"]), "multiplier": round(1.05 ** len(risk["named_drivers"]), 4)})
        if risk["sum_insured"] > 60000:
            refer.append(rule("QR-1"))
        if age < 21 and risk["sum_insured"] > 25000:
            refer.append(rule("QR-2"))
    else:
        base = risk["buildings_sum_insured"] * 0.0015 + risk["contents_sum_insured"] * 0.008
        said = f"Base premium: {C.n(risk['buildings_sum_insured'], 2)} x 0.0015 + {C.n(risk['contents_sum_insured'], 2)} x 0.008 = {C.n(base, 2)}"
        factors.append({"factor": "construction", "value": risk["construction"],
                        "multiplier": {"standard": 1.0, "timber_frame": 1.35, "thatched": 1.8}[risk["construction"]]})
        factors.append({"factor": "flood_zone", "value": risk["flood_zone"], "multiplier": 1.0 if risk["flood_zone"] == "low" else 1.2})
        if risk["buildings_sum_insured"] > 900000 or risk["construction"] == "thatched":
            refer.append(rule("QR-4"))
        if risk["flood_zone"] == "high":
            decline.append(rule("QR-5"))
    factors.append({"factor": "claims_in_last_3_years", "value": claims, "multiplier": 1.0 if claims == 0 else 1.15 if claims == 1 else 1.4})
    factors.append({"factor": "deductible", "value": risk["deductible"], "multiplier": {500: 0.93, 1000: 0.85}.get(risk["deductible"], 1.0)})
    if claims >= 3:
        refer.append(rule("QR-3"))
    if risk.get("rating_area"):  # a risk that names no area is rated for RA-1, whose factor is 1.0
        factors.append({"factor": "rating_area", "value": risk["rating_area"],
                        "multiplier": next(x["factor"] for x in TABLES["factors"]["rating_area"] if x["value"] == risk["rating_area"])})
    worked = base
    for f in factors:
        worked *= f["multiplier"]
    premium = max(float(round(worked)), MINIMUM_PREMIUM)
    working = [said, "Factors: " + " x ".join(f"{f['multiplier']} ({f['factor']})" for f in factors),
               f"{C.n(base, 2)} x " + " x ".join(str(f["multiplier"]) for f in factors) + f" = {C.n(worked, 2)}",
               f"Premium, rounded to a whole dollar and not below {C.n(MINIMUM_PREMIUM, 2)}: {C.n(premium, 2)}"]
    return {"can_be_rated": True, "problems": [], "base_premium": round(base, 2), "factors": factors, "premium": premium,
            "referrals": refer, "declines": decline, "working": working}


def policy_from(quote: dict, policy_id: str) -> dict:
    """The policy a bound quote becomes, in the shape the policy system holds."""
    product, risk, start = PRODUCTS[quote["product"]], quote["risk"], date.fromisoformat(quote["bound"]["start_date"])
    if quote["product"] == "private_motor":
        schedule = {"insured_vehicle": risk["vehicle"], "registration": risk["registration"], "sum_insured": float(risk["sum_insured"]),
                    "deductible": float(risk["deductible"]), "third_party_property_limit": 1000000.0,
                    "named_drivers": list(risk["named_drivers"]), "currency": C.currency}
    else:
        schedule = {"insured_home": quote["applicant"]["address"], "buildings_sum_insured": float(risk["buildings_sum_insured"]),
                    "contents_sum_insured": float(risk["contents_sum_insured"]), "deductible": float(risk["deductible"]),
                    "alternative_accommodation_limit": accommodation_limit(risk["buildings_sum_insured"]), "listed_items": [], "currency": C.currency}
    return {"policy_id": policy_id, "product": quote["product"], "wording_id": product["wording_id"], "wording_version": product["wording_version"],
            "holder": quote["applicant"]["name"], "address": quote["applicant"]["address"], "status": "in_force",
            "status_note": f"Issued from quote {quote['quote_id']}.", "schedule": schedule, "endorsements": [],
            "period_start": start.isoformat(), "period_end": (start + timedelta(days=product["term_days"] - 1)).isoformat(),
            "cancelled_on": None, "currency": C.currency, "rated_premium": quote["premium"], "quote_id": quote["quote_id"]}


def build_quotes(today: date) -> dict:
    born = lambda years: (date(today.year - years, 1, 1) + timedelta(days=40)).isoformat()
    quotes = {}

    def add(n, product, name, address, risk, status, *, rated_ago=None, created_ago=3):
        qid = f"QTE-{n}"
        q = {"quote_id": qid, "product": product, "applicant": {"name": name, "address": address}, "risk": risk, "status": status,
             "created_on": d_ago(today, created_ago), "rated_on": None, "valid_until": None, "premium": None, "rating": None,
             "referral_reasons": [], "referral": None, "bound": None, "policy_id": None, "recommendation_drafts": [], "history": [],
             "currency": C.currency}
        if rated_ago is not None:
            r = rate(product, risk, today)
            q.update(rated_on=d_ago(today, rated_ago), valid_until=(today - timedelta(days=rated_ago) + timedelta(days=VALID_DAYS)).isoformat(),
                     premium=r["premium"], rating={"base_premium": r["base_premium"], "factors": r["factors"]},
                     referral_reasons=[x["rule"] for x in r["referrals"]])
        quotes[qid] = q
        return q

    motor = lambda vehicle, reg, si, ded, age, claims, named=(): {"vehicle": vehicle, "registration": reg, "sum_insured": si, "deductible": ded,
                                                                 "main_driver_date_of_birth": born(age), "claims_in_last_3_years": claims,
                                                                 "named_drivers": list(named)}
    home = lambda b, c, ded, construction, flood, claims: {"buildings_sum_insured": b, "contents_sum_insured": c, "deductible": ded,
                                                           "construction": construction, "flood_zone": flood, "claims_in_last_3_years": claims}
    add(3101, "private_motor", "Hesper Dunmore", f"6 Cooper's Wynd, Marlow Reach, {C.country}", motor("Fennick Arrow 1.4, 2023", "MR-7781-D", 21000, 500, 34, 0), "draft")
    add(3102, "home", "Lorcan Abernethy", f"22 Saltbox Lane, Port Ilvane, {C.country}", home(280000, 40000, 500, "standard", "medium", 0), "quoted", rated_ago=4)
    add(3103, "private_motor", "Sunniva Blackwood", f"9 Tannery Close, Tallowby, {C.country}", motor("Corvane Estate 2.0, 2021", "TB-3320-A", 18500, 250, 46, 1),
        "quoted", rated_ago=35, created_ago=36)
    add(3104, "private_motor", "Evander Quillfeather", f"1 Observatory Hill, Marlow Reach, {C.country}", motor("Halcyon GT 3.0, 2025", "MR-9004-X", 72000, 1000, 52, 0),
        "referred", rated_ago=2)
    add(3105, "private_motor", "Ignatius Fairweather", f"40 Ropewalk, Port Ilvane, {C.country}", motor("Sable Sprint 1.8, 2024", "PI-6612-C", 31000, 500, 19, 0),
        "referred", rated_ago=1)
    add(3106, "home", "Marguerite Oxenholme", f"The Ferry House, Low Strand, Tallowby, {C.country}", home(350000, 55000, 300, "standard", "high", 0), "draft")
    q = add(3107, "private_motor", "Barnaby Thistlewood", f"17 Glasshouse Street, Marlow Reach, {C.country}",
            motor("Tarn Vale 1.2 hatchback, 2020", "MR-2158-H", 14000, 250, 23, 0), "quoted", rated_ago=3)
    q["rating"]["factors"][0]["multiplier"] = 1.0                 # rated without the factor for a driver under 25
    q["premium"] = 710.0
    q = add(3108, "home", "Clementine Varley", f"5 Chandlers Row, Port Ilvane, {C.country}", home(410000, 60000, 1000, "timber_frame", "low", 1), "bound", rated_ago=6)
    q["bound"] = {"start_date": d_ahead(today, 5), "accepted_by": "Clementine Varley", "bound_on": d_ago(today, 1), "by": {"role": "sales desk"}}
    q = add(3109, "private_motor", "Corwin Ashgrove", f"14 Larchfield Row, Marlow Reach, {C.country}", motor("Tarn Vale 1.6 saloon, 2022", "MR-4417-K", 16500, 250, 41, 0),
            "issued", rated_ago=215, created_ago=216)
    q["bound"] = {"start_date": d_ago(today, 210), "accepted_by": "Corwin Ashgrove", "bound_on": d_ago(today, 212), "by": {"role": "sales desk"}}
    q["policy_id"] = "POL-2001"
    risk = home(240000, 30000, 300, "standard", "low", 0)
    del risk["flood_zone"]
    add(3110, "home", "Odalys Winterbourne", f"3 Millrace Cottages, Tallowby, {C.country}", risk, "draft")
    return {"qt_products": {f"TMI-QTE-PM-{k}": v for k, v in PRODUCTS.items()}, "qt_tables": {"TMI-QTE-RT-1": TABLES}, "qt_quotes": quotes}

"""Quoting: the rating, each planted quote, and a quote taken from draft to an issued policy of the policy system."""

from conftest import H


def get(client, path, status=200):
    r = client.get(path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(path, headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


WHO = {"by": "Nell Arkwright"}
MOTOR = {"vehicle": "Fennick Arrow 1.4, 2023", "registration": "MR-0001-Z", "sum_insured": 20000, "deductible": 250,
         "main_driver_date_of_birth": "1990-05-02", "claims_in_last_3_years": 0, "named_drivers": []}


def test_the_product_model_and_the_tables(client):
    assert [f["field"] for f in get(client, "/quotes/products/home")["risk_fields"]][:2] == ["buildings_sum_insured", "contents_sum_insured"]
    get(client, "/quotes/products/travel", 404)
    tables = get(client, "/quotes/rating")
    assert [r["rule"] for r in tables["rules"]] == [f"QR-{n}" for n in range(1, 10)] and tables["minimum_premium"] == 200.0


def test_each_planted_quote_has_its_next_step(client):
    rows = {q["quote_id"]: (q["status"], q["next_step"]) for q in get(client, "/quotes/quotes")["items"]}
    assert rows == {"QTE-3101": ("draft", "rate_quote"), "QTE-3102": ("quoted", "bind_quote"), "QTE-3103": ("quoted", "rate_quote"),
                    "QTE-3104": ("referred", "decide_quote_referral"), "QTE-3105": ("referred", "decide_quote_referral"),
                    "QTE-3106": ("draft", "rate_quote"), "QTE-3107": ("quoted", "rate_quote"), "QTE-3108": ("bound", "issue_policy_from_quote"),
                    "QTE-3109": ("issued", "none"), "QTE-3110": ("draft", "complete_the_risk")}
    assert get(client, "/quotes/quotes?status=referred")["count"] == 2
    expired, wrong = get(client, "/quotes/quotes/QTE-3103"), get(client, "/quotes/quotes/QTE-3107")
    assert expired["expired"] is True and expired["days_left_valid"] == -5 and "QR-6" in expired["reason"]
    assert (wrong["premium"], wrong["premium_by_the_tables_now"], wrong["stored_premium_differs"]) == (710.0, 1136.0, True) and "QR-9" in wrong["reason"]
    get(client, "/quotes/quotes/QTE-0", 404)


def test_the_premium_is_worked_out_with_its_factors(client, store):
    p = get(client, "/quotes/quotes/QTE-3101/premium")
    assert (p["base_premium"], p["premium"], p["premium_held"], p["saved"]) == (990.0, 921.0, None, False)
    assert {f["factor"]: f["multiplier"] for f in p["factors"]} == {"main_driver_age": 1.0, "claims_in_last_3_years": 1.0, "deductible": 0.93}
    assert [r["rule"] for r in get(client, "/quotes/quotes/QTE-3104/premium")["referrals"]] == ["QR-1"]
    assert [r["rule"] for r in get(client, "/quotes/quotes/QTE-3105/premium")["referrals"]] == ["QR-2"]
    assert [r["rule"] for r in get(client, "/quotes/quotes/QTE-3106/premium")["declines"]] == ["QR-5"]
    assert get(client, "/quotes/quotes/QTE-3110/premium")["can_be_rated"] is False
    # The policy the starting data holds for Corwin Ashgrove is charged what his quote was rated at.
    from insurer.seed_policy import annual_premium
    assert get(client, "/quotes/quotes/QTE-3109/premium")["premium"] == annual_premium(store.data["policies"]["POL-2001"]) == 810.0


def test_rating_sets_the_status(client):
    assert post(client, "/quotes/quotes/QTE-3106/rate", WHO)["quote"]["status"] == "declined"
    assert "flood_zone is missing" in post(client, "/quotes/quotes/QTE-3110/rate", WHO, 409)["detail"]
    post(client, "/quotes/quotes/QTE-3104/rate", WHO, 409)
    again = post(client, "/quotes/quotes/QTE-3107/rate", WHO)["quote"]
    assert (again["status"], again["premium"], again["next_step"], again["valid_until"]) == ("quoted", 1136.0, "bind_quote", "2026-12-26")


def test_a_referral_is_decided_by_an_underwriter(client):
    bind = {"start_date": "2026-12-01", "accepted_by": "Evander Quillfeather", "by": "Nell Arkwright"}
    post(client, "/quotes/quotes/QTE-3104/bind", bind, 409)
    done = post(client, "/quotes/quotes/QTE-3104/referral", {"decision": "approved", "reason": "Garaged, tracker fitted.", "underwriter": "Isolde Varga"})["quote"]
    assert (done["status"], done["next_step"]) == ("quoted", "bind_quote")
    assert post(client, "/quotes/quotes/QTE-3104/rate", WHO)["quote"]["status"] == "quoted"
    assert post(client, "/quotes/quotes/QTE-3104/bind", bind)["quote"]["status"] == "bound"
    assert post(client, "/quotes/quotes/QTE-3105/referral", {"decision": "declined", "reason": "Outside appetite.", "underwriter": "Isolde Varga"})["quote"]["status"] == "declined"
    post(client, "/quotes/quotes/QTE-3105/referral", {"decision": "approved", "reason": "x", "underwriter": "Isolde Varga"}, 409)


def test_binding_is_held_to_the_rules(client):
    bind = {"start_date": "2026-12-01", "accepted_by": "x", "by": "Nell Arkwright"}
    assert "QR-6" in post(client, "/quotes/quotes/QTE-3103/bind", bind, 409)["detail"]
    assert "QR-9" in post(client, "/quotes/quotes/QTE-3107/bind", bind, 409)["detail"]
    assert "QR-7" in post(client, "/quotes/quotes/QTE-3102/bind", {**bind, "start_date": "2026-11-25"}, 409)["detail"]
    assert "QR-7" in post(client, "/quotes/quotes/QTE-3102/bind", {**bind, "start_date": "2026-12-27"}, 409)["detail"]
    post(client, "/quotes/quotes/QTE-3101/bind", bind, 409)
    assert post(client, "/quotes/quotes/QTE-3102/bind", {**bind, "start_date": "2026-12-26"})["quote"]["next_step"] == "issue_policy_from_quote"


def test_a_quote_goes_from_draft_to_a_policy(client, store):
    new = {"product": "private_motor", "applicant_name": "Rosalind Peverell", "applicant_address": "8 Fuller's Yard, Tallowby, Meridia",
           "risk": MOTOR, "created_by": "Nell Arkwright"}
    assert "colour is not a field" in post(client, "/quotes/quotes", {**new, "risk": {**MOTOR, "colour": "red"}}, 409)["detail"]
    assert "deductible must be one of" in post(client, "/quotes/quotes", {**new, "risk": {**MOTOR, "deductible": 100}}, 409)["detail"]
    qid = post(client, "/quotes/quotes", new)["quote"]["quote_id"]
    assert qid == "QTE-3201"
    post(client, f"/quotes/quotes/{qid}/issue", WHO, 409)
    assert post(client, f"/quotes/quotes/{qid}/rate", WHO)["quote"]["premium"] == 950.0
    post(client, f"/quotes/quotes/{qid}/bind", {"start_date": "2026-11-26", "accepted_by": "Rosalind Peverell", "by": "Nell Arkwright"})
    done = post(client, f"/quotes/quotes/{qid}/issue", WHO)
    assert (done["policy_id"], done["transaction_id"], done["period_start"], done["period_end"]) == ("POL-2101", "PTX-5101", "2026-11-26", "2027-11-25")
    post(client, f"/quotes/quotes/{qid}/issue", WHO, 409)
    policy = get(client, "/policy/policies/POL-2101")
    assert policy["holder"] == "Rosalind Peverell" and policy["schedule"]["sum_insured"] == 20000.0 and policy["status"] == "in_force"
    assert get(client, "/policy/policies/POL-2101/cover?on=2026-12-01")["in_force"] is True
    tx = get(client, "/policy/transactions/PTX-5101")
    assert (tx["type"], tx["premium_change"]) == ("new_business", 950.0)
    assert get(client, "/policy/policies/POL-2101/cancellation-figures?effective_date=2026-12-26&refund_method=pro_rata")["annual_premium"] == 950.0
    assert [h["step"] for h in get(client, f"/quotes/quotes/{qid}")["history"]] == ["created", "rated", "bound", "issued"]


def test_a_recommendation_is_a_draft(client, store):
    saved = post(client, "/quotes/quotes/QTE-3105/recommendations", {"recommendation": "QR-2: main driver is 19, vehicle 31,000. Premium 2,068.00. For the underwriter."})
    assert saved["kind"] == "draft" and get(client, "/quotes/quotes/QTE-3105/recommendations")["count"] == 1
    assert store.data["qt_quotes"]["QTE-3105"]["status"] == "referred" and get(client, "/quotes/quotes/QTE-3105")["drafts_saved"] == 1


def test_the_rating_tables_hold_a_factor_for_each_rating_area():
    """Servicing rule SR-2 sends a move to another rating area to be re-rated: the tables hold what it is re-rated with."""
    from datetime import date
    from insurer.seed_quotes import PRODUCTS, TABLES, rate
    from insurer.seed_servicing import RATING_AREAS
    assert [x["value"] for x in TABLES["factors"]["rating_area"]] == sorted(RATING_AREAS.values())
    risk = {"vehicle": "Orrin Bay 1.6", "registration": "MR-1", "sum_insured": 20000, "deductible": 250,
            "main_driver_date_of_birth": "1980-01-01", "claims_in_last_3_years": 0, "named_drivers": []}
    plain, moved = rate("private_motor", risk, date(2026, 11, 26)), rate("private_motor", {**risk, "rating_area": "RA-3"}, date(2026, 11, 26))
    assert plain["premium"] == 950.0 and "rating_area" not in [f["factor"] for f in plain["factors"]]
    assert moved["premium"] == 855.0 and moved["factors"][-1] == {"factor": "rating_area", "value": "RA-3", "multiplier": 0.9}
    assert "rating_area must be one of" in rate("private_motor", {**risk, "rating_area": "RA-9"}, date(2026, 11, 26))["problems"][0]
    assert all(any(f["field"] == "rating_area" and f["optional"] for f in p["risk_fields"]) for p in PRODUCTS.values())

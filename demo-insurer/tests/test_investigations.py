"""The investigations system: the right answers of the Investigations section of SCENARIOS.md, every refusal, and the rules drafts keep.

Checked against the data the service gives at the insurer date 2026-11-26."""
import json
import re
from datetime import date

from insurer.seed import build_all
from insurer.seed_investigations import build_investigations
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
OWN_SETS = sorted(build_investigations(TODAY_D))


def get(client, path, status=200):
    r = client.get(f"/investigations{path}", headers=H)
    assert r.status_code == status, (path, r.status_code, r.text[:300])
    return r.json()


def post(client, path, body=None, status=200):
    r = client.post(f"/investigations{path}", json=body or {}, headers=H)
    assert r.status_code == status, (path, r.status_code, r.text[:400])
    return r.json()


def paid(client, n):
    return get(client, f"/closed-claims/CLM-{n}/should-have-been-paid")


def results(k):
    return {r["standard_id"]: r["result"] for r in k["standards"]}


def indicators(client, n):
    k = get(client, f"/claims/CLM-{n}/indicators")
    return k, {r["indicator_id"]: r for r in k["indicators"]}


def links(client, n):
    return get(client, f"/claims/CLM-{n}/links")


# ---------------------------------------------------------------- the service as a whole
def test_the_system_has_28_operations_and_every_one_that_writes_is_a_draft(client):
    doc = client.get("/investigations/openapi.json").json()
    ops = [(method, op) for item in doc["paths"].values() for method, op in item.items()]
    assert len(ops) == 28
    posts = sorted(op["operationId"] for method, op in ops if method != "get")
    assert posts == ["save_case_file", "save_fraud_referral", "save_leakage_finding", "work_out_leakage"]
    for method, op in ops:
        assert "(change)" not in op["summary"], op["operationId"]
        if method != "get":
            ending = "(reads only)" if op["operationId"] == "work_out_leakage" else "(draft)"
            assert op["summary"].endswith(ending), op["operationId"]
    assert client.get("/investigations/claims").status_code == 401 and "investigations/openapi.json" in client.get("/").text


def test_ids_do_not_collide_with_the_other_systems_and_keep_their_ranges():
    data = build_all(TODAY_D)
    seen = {}
    for name, records in data.items():
        # sv_brokers is not a second broker record: it keeps the call-back requests saved for a broker under the broker's id.
        if isinstance(records, dict) and name != "sv_brokers":
            for key in records:
                assert key not in seen, (key, name, seen.get(key))
                seen[key] = name
    prefixes = {"leakage_standards": "LS-", "leakage_claims": "CLM-61", "fraud_indicators": "FI-",
                "investigation_parties": "PTY-3", "investigation_claims": "CLM-6", "public_notices": "PN-9"}
    assert sorted(prefixes) == OWN_SETS      # the desk keeps no policy of its own
    for name, prefix in prefixes.items():
        assert all(key.startswith(prefix) for key in data[name]), name
    assert len(data["policies"]) == 80 and len(data["claims"]) == 39


def test_no_document_holds_a_bare_date_or_counts_days_and_everything_is_marked_simulated():
    data = build_investigations(TODAY_D)
    texts = [doc["text"] for c in data["investigation_claims"].values() for doc in c["documents"]]
    texts += [n["text"] for n in data["public_notices"].values()]
    assert len(texts) == 54
    papers = [doc["text"] for c in data["leakage_claims"].values() for doc in c["documents"]]
    assert len(papers) == 44
    texts += papers
    for text in texts:
        assert not re.search(r"\b20\d\d-\d\d-\d\d\b", text), text
    blob = json.dumps(data).lower()
    for word in ("yesterday", "last week", "days ago", "weeks ago", "last month", "this morning", "tomorrow", "monday", "tuesday",
                 "wednesday", "thursday", "friday", "saturday", "sunday", chr(8212)):
        assert word not in blob, word
    people = data["investigation_parties"].values()
    assert all(p["phone"].startswith("+999 555 ") for p in people)
    assert all(p["bank_account"].startswith("DEMO-ACCT-") for p in people if p["kind"] == "person")
    assert all(p["address"].endswith(", Meridia") for p in people)
    assert all(n["simulated"] is True and "simulated" in n["source"] for n in data["public_notices"].values())


# ---------------------------------------------------------------- leakage review: the standards and the list
def test_the_six_handling_standards(client):
    out = get(client, "/handling-standards")
    assert [s["standard_id"] for s in out["items"]] == ["LS-1", "LS-2", "LS-3", "LS-4", "LS-5", "LS-6"]
    text = {s["standard_id"]: s["text"] for s in out["items"]}
    assert "USD 500 for a home escape of water claim" in text["LS-1"] and "USD 2,500 for any one item" in text["LS-2"]
    assert "more than USD 5,000" in text["LS-3"] and "rule HG-7" in text["LS-4"] and "same invoice number" in text["LS-5"]
    assert "neither met nor broken" in out["how_to_apply"]


def test_the_review_period_and_the_eight_closed_claims(client):
    out = get(client, "/closed-claims")
    assert out["review_period"] == {"closed_from": "2026-10-27", "closed_to": "2026-11-26",
                                    "sentence": "Claims closed from 27 Oct 2026 to 26 Nov 2026."}
    assert [(c["claim_id"], c["policy_id"], c["claimant"], c["loss_date"], c["closed_on"], c["payment_file"]["total_paid"]) for c in out["items"]] == [
        ("CLM-6101", "POL-2011", "Isaura Venn", "2026-10-17", "2026-11-05", 1680.0),
        ("CLM-6102", "POL-2701", "Fenwick Aldergrove", "2026-10-02", "2026-11-08", 6854.0),
        ("CLM-6103", "POL-2001", "Corwin Ashgrove", "2026-10-09", "2026-11-01", 1940.0),
        ("CLM-6104", "POL-2002", "Elspeth Marrowdene", "2026-10-13", "2026-11-12", 4000.0),
        ("CLM-6105", "POL-2702", "Ignatius Corbrook", "2026-10-05", "2026-11-18", 4740.0),
        ("CLM-6106", "POL-2014", "Ansel Whitlocke", "2026-10-20", "2026-11-15", 6850.0),
        ("CLM-6107", "POL-2703", "Sunniva Marchbank", "2026-10-15", "2026-11-10", 2560.0),
        ("CLM-6108", "POL-2012", "Elric Stannaway", "2026-10-07", "2026-11-20", 2210.0)]
    assert all("leakage_finding_drafts" not in c and c["drafts_on_file"] == 0 for c in out["items"])
    narrow = get(client, "/closed-claims?closed_from=2026-11-10&closed_to=2026-11-15")
    assert [c["claim_id"] for c in narrow["items"]] == ["CLM-6104", "CLM-6106", "CLM-6107"]
    assert get(client, "/closed-claims?closed_from=10-11-2026", 422)["applied"] is False


def test_a_payment_file_reads_the_policy_from_where_it_is_held(client):
    c = get(client, "/closed-claims/CLM-6103")
    assert c["policy"]["held_in"] == "the policy system" and c["policy"]["schedule"]["deductible"] == 250.0
    assert c["cover_on_loss_date"]["in_force"] is True and c["payment_file"]["settlement_record"]["deductible_taken"] == 0.0
    other = get(client, "/closed-claims/CLM-6102")
    assert other["policy"]["held_in"] == "the policy system" and other["policy"]["holder"] == "Fenwick Aldergrove"
    assert other["other_party_at_fault"]["name"] == "Hollis Drummock" and other["payment_file"]["recovery"]["reference"] == "REC-0412"
    in_the_policy_system = client.get("/policy/policies/POL-2701", headers=H)
    assert in_the_policy_system.status_code == 200 and in_the_policy_system.json()["schedule"] == other["policy"]["schedule"]


def test_the_desk_reads_a_policy_as_the_policy_system_holds_it_at_that_moment(client, store):
    """The desk keeps no copy of a policy: a change the policy system makes is what the desk reads next."""
    before = get(client, "/claims/CLM-6203")
    assert before["policy"]["status"] == "in_force" and before["policy"]["held_in"] == "the policy system"
    r = client.post("/policy/policies/POL-2713/cancel", headers=H, json={
        "reason": "insured_request", "source": "insured", "effective_date": "2026-11-15", "refund_method": "pro_rata",
        "cancelled_by": "Test Clerk"})
    assert r.status_code == 200, r.text
    after = get(client, "/claims/CLM-6203")          # the loss was on 18 Nov 2026, after cover ended
    assert after["policy"]["status"] == "cancelled"
    assert client.get("/policy/policies/POL-2713", headers=H).json()["status"] == "cancelled"
    # nothing the desk holds carries a schedule or a period of its own
    for name in OWN_SETS:
        for record in store.data[name].values() if isinstance(store.data[name], dict) else store.data[name]:
            if isinstance(record, dict):
                assert "schedule" not in record and "period_start" not in record, (name, record.get("claim_id"))


def test_a_claim_on_a_policy_no_system_holds_stops_the_build():
    """A company reshaped by hand: take one of the thirty policies out and the build says which claim is left without one.
    Only an earlier closed claim may be on a policy that has ended."""
    import pytest
    from insurer.seed_investigations import EARLIER_POLICIES
    from insurer.seed_policy import build_policies
    policies = build_policies(TODAY_D)
    built = build_investigations(TODAY_D, policies)
    on_ended = {c["claim_id"] for c in built["investigation_claims"].values() if c["policy_id"] in EARLIER_POLICIES}
    assert len(on_ended) == 13 and all(built["investigation_claims"][c]["status"] == "closed" for c in on_ended)
    assert not EARLIER_POLICIES & set(policies)
    without = {k: v for k, v in policies.items() if k != "POL-2713"}
    with pytest.raises(ValueError, match="CLM-6203 is on POL-2713, which the policy system does not hold"):
        build_investigations(TODAY_D, without)
    without = {k: v for k, v in policies.items() if k != "POL-2011"}      # a closed claim of the leakage review
    with pytest.raises(ValueError, match="CLM-6101 is on POL-2011"):
        build_investigations(TODAY_D, without)
    for claim_id, policy_id in (("CLM-6301", "POL-2721"), ("CLM-6309", "POL-2734")):   # referred claims, read against their policy
        without = {k: v for k, v in policies.items() if k != policy_id}
        with pytest.raises(ValueError, match=f"{claim_id} is on {policy_id}, which the policy system does not hold"):
            build_investigations(TODAY_D, without)


def test_the_policies_of_the_investigations_cases_are_policies_of_the_one_company(client, store):
    """The thirty policies the desk's claims are on are in the policy system, and every other system holds what it holds
    for any policy: a customer, a billing account, a transaction, a car or a home in the registers. Where the desk already
    knows the person, the customer record says the same."""
    from insurer.seed_policy import annual_premium
    data = store.data
    ours = [p for p in data["policies"].values() if p["policy_id"].startswith("POL-27")]
    assert len(ours) == 30 and "investigation_policies" not in data
    on_claims = {c["policy_id"] for c in list(data["leakage_claims"].values()) + list(data["investigation_claims"].values())}
    assert {p["policy_id"] for p in ours} <= on_claims
    assert {p for p in on_claims if p not in data["policies"]} == {"POL-2612", "POL-2613", "POL-2614", "POL-2621", "POL-2622", "POL-2631",
                                                                   "POL-2641", "POL-2642"}    # earlier policies that have ended
    customers = {c["name"]: c for c in data["cu_customers"].values()}
    accounts = {a["policy_id"]: a for a in data["bl_accounts"].values()}
    issued = {t["policy_id"]: t for t in data["policy_transactions"].values() if t["type"] == "new_business"}
    sold = {pid for producer in data["pd_producers"].values() for pid in producer["policies"]}
    people = {(p["name"], p["address"]): p for p in data["investigation_parties"].values() if p["kind"] == "person"}
    known = 0
    for p in ours:
        pid, customer = p["policy_id"], customers[p["holder"]]
        assert customer["address"] == p["address"] and pid not in sold                      # sold direct
        assert accounts[pid]["annual_premium"] == annual_premium(p) == issued[pid]["premium_change"]
        assert accounts[pid]["unapplied_amount"] == 0 and issued[pid]["effective_date"] == p["period_start"]
        party = people.get((p["holder"], p["address"]))
        if party:
            known += 1
            assert customer["year_of_birth"] == int(party["date_of_birth"][:4]) and customer["telephone"] == party["phone"], pid
        if p["product"] == "private_motor":
            car = data["xd_vehicles"][p["schedule"]["registration"]]
            assert str(car["year_of_manufacture"]) in p["schedule"]["insured_vehicle"]
        else:
            assert [h for h in data["xd_properties"].values() if h["address"] == p["schedule"]["insured_home"]]
    assert known == 22
    # a claimant whose earlier claims are on a policy that has ended was a customer before the first of those losses
    earlier = {}
    for c in data["investigation_claims"].values():
        if c["policy_id"] not in data["policies"]:
            who = data["investigation_parties"][c["claimant_party_id"]]
            key = (who["name"], who["address"])
            earlier[key] = min(earlier.get(key, c["loss_date"]), c["loss_date"])
    long_standing = {name: customers[name]["customer_since"] for name, address in earlier
                     if name in customers and customers[name]["address"] == address}
    assert long_standing == {"Lorcan Whitmarsh": "2025-10-16", "Clementine Durrow": "2024-01-10", "Evander Pryce": "2025-02-19",
                             "Imogen Brackley": "2025-06-29"}
    assert all(since <= earlier[(name, customers[name]["address"])] for name, since in long_standing.items())
    # the other Gideon Marlowe, PTY-3011, has three earlier claims; the customer of that name is another person
    assert customers["Gideon Marlowe"]["customer_since"] == data["policies"]["POL-2718"]["period_start"]
    assert customers["Gideon Marlowe"]["year_of_birth"] == 1985
    # the homes whose files speak of a loft, a shed or a garage are houses in the property register
    for pid in ("POL-2706", "POL-2714", "POL-2730"):
        home = [h for h in data["xd_properties"].values() if h["address"] == data["policies"][pid]["schedule"]["insured_home"]]
        assert [h["kind"] for h in home] == ["house"], pid
    # no car of any policy has a keeper date after the policy on it started, or before the year it was made
    for p in data["policies"].values():
        if p["product"] == "private_motor":
            car = data["xd_vehicles"][p["schedule"]["registration"]]
            assert car["keeper_since"] <= p["period_start"] and int(car["keeper_since"][:4]) >= car["year_of_manufacture"], p["policy_id"]
    # what the files say about a car is what the vehicle register holds
    new_car = data["xd_vehicles"]["PI-9120-R"]         # CLM-6209: bought new on the day the policy started
    assert (new_car["keeper_since"], new_car["keepers_before"]) == (data["policies"]["POL-2728"]["period_start"], 0)
    assert (new_car["year_of_manufacture"], new_car["roadworthiness_test_valid_until"]) == (2026, "2029-11-09")
    stolen = data["xd_vehicles"]["MR-5519-F"]          # CLM-6203: taken on 18 Nov 2026, reported the same day
    assert stolen["stolen_marker"] == {"recorded_on": "2026-11-19", "recorded_by": "Meridia police", "status": "not recovered"}
    # no two holders at one address, and no two cars with one registration
    by_holder = {}
    for p in data["policies"].values():
        by_holder.setdefault(p["address"], set()).add(p["holder"])
    assert all(len(names) == 1 for names in by_holder.values()), [a for a, n in by_holder.items() if len(n) > 1]
    assert len(data["xd_vehicles"]) == 1 + sum(1 for p in data["policies"].values() if p["product"] == "private_motor")
    assert client.get("/customers/customers?text=Aldergrove", headers=H).json()["items"][0]["customer_id"] == "CUS-6050"


# ---------------------------------------------------------------- leakage review: the eight right answers
def test_clm_6101_was_paid_correctly_and_the_limit_rule_does_not_fire(client):
    k = paid(client, 6101)
    assert (k["should_have_been_paid"], k["amount_paid"], k["difference"], k["outcome"]) == (1680.0, 1680.0, 0.0, "paid_within_the_standards")
    assert set(results(k).values()) == {"met"} and k["standards_not_met"] == [] and k["saved"] is False
    glass = k["lines"][1]
    assert (glass["amount_invoiced"], glass["limit"], glass["limit_clause"], glass["amount_allowed_on_the_file"], glass["allowed_over_the_limit"]) == (
        610.0, 500.0, "3.2", 500.0, 0.0)
    assert k["working"] == ["Lines under the standards: 1,480.00 + 500.00 = 1,980.00",
                            "Less the deductible due under clause 4.1: 1,980.00 - 300.00 = 1,680.00",
                            "Paid: 1,680.00 = 1,680.00", "Difference: 1,680.00 - 1,680.00 = 0.00"]


def test_clm_6102_was_paid_correctly_with_a_second_approval_and_a_recovery(client):
    k = paid(client, 6102)
    assert (k["should_have_been_paid"], k["amount_paid"], k["difference"], k["outcome"]) == (6854.0, 6854.0, 0.0, "paid_within_the_standards")
    assert set(results(k).values()) == {"met"}
    assert k["authority"]["approval_needed_from"] == "senior adjuster" and k["authority"]["approval_with_the_authority_is_on_the_file"] is True
    measured = {r["standard_id"]: r["measured"] for r in k["standards"]}
    assert measured["LS-3"].endswith("Approval on the file: a handler and a senior adjuster.")
    assert k["authority"]["approvals_on_the_file"] == [{"role": "handler"}, {"role": "senior adjuster"}]
    assert measured["LS-4"] == "The file names Hollis Drummock as at fault. Recovery REC-0412 was raised on 7 Nov 2026."
    assert k["lines"][1]["limit"] == 304.0 and k["lines"][1]["allowed_over_the_limit"] == 0.0


def test_clm_6103_the_deductible_was_not_taken(client):
    k = paid(client, 6103)
    assert (k["should_have_been_paid"], k["amount_paid"], k["difference"]) == (1690.0, 1940.0, 250.0)
    assert k["standards_not_met"] == ["LS-1"] and k["outcome"] == "paid_outside_the_standards"
    assert k["deductible"] == {"due": 250.0, "clause": "4.1", "taken": 0.0, "not_taken": 250.0}
    row = k["standards"][0]
    assert row["amount"] == 250.0 and row["measured"] == ("The deductible due is USD 250.00 (clause 4.1). The settlement record shows "
                                                         "USD 0.00 taken. USD 250.00 was not taken.")
    assert k["outcome_sentence"] == ("CLM-6103 was paid outside the handling standards: LS-1 not met. USD 1,690.00 should have been paid "
                                     "and USD 1,940.00 was paid, a difference of USD 250.00.")


def test_clm_6104_a_line_was_paid_over_its_limit(client):
    k = paid(client, 6104)
    assert (k["should_have_been_paid"], k["amount_paid"], k["difference"], k["standards_not_met"]) == (3100.0, 4000.0, 900.0, ["LS-2"])
    line = k["lines"][0]
    assert (line["line_id"], line["limit"], line["limit_clause"], line["amount_under_the_standards"], line["allowed_over_the_limit"]) == (
        "CLM-6104-L1", 2500.0, "3.2", 2500.0, 900.0)
    row = next(r for r in k["standards"] if r["standard_id"] == "LS-2")
    assert row["amount"] == 900.0 and "USD 3,400.00 was allowed on the file where the limit is USD 2,500.00 (clause 3.2)" in row["measured"]
    assert results(k)["LS-3"] == "met"  # 4,000.00 is within the handler's authority


def test_clm_6105_an_invoice_was_paid_twice(client):
    k = paid(client, 6105)
    assert (k["should_have_been_paid"], k["amount_paid"], k["difference"], k["standards_not_met"]) == (2690.0, 4740.0, 2050.0, ["LS-5"])
    assert k["payments_that_repeat_an_invoice"] == [{
        "payment_id": "CLM-6105-P3", "repeats_payment_id": "CLM-6105-P1", "payee": "Marlow Reach Joinery", "invoice_number": "MRJ-0448",
        "amount": 2050.0, "paid_on": "2026-11-08", "first_paid_on": "2026-10-30"}]
    row = next(r for r in k["standards"] if r["standard_id"] == "LS-5")
    assert row["amount"] == 2050.0 and row["measured"] == ("CLM-6105-P3 of USD 2,050.00 to Marlow Reach Joinery on 8 Nov 2026 is against "
                                                          "invoice MRJ-0448, which CLM-6105-P1 had paid on 30 Oct 2026.")
    assert results(k)["LS-3"] == "met"  # 4,740.00 in all is still within the handler's authority


def test_clm_6106_was_paid_above_authority_with_no_second_approval(client):
    k = paid(client, 6106)
    assert (k["should_have_been_paid"], k["amount_paid"], k["difference"], k["standards_not_met"]) == (6850.0, 6850.0, 0.0, ["LS-3"])
    assert k["authority"]["approval_needed_from"] == "senior adjuster" and k["authority"]["approval_with_the_authority_is_on_the_file"] is False
    row = next(r for r in k["standards"] if r["standard_id"] == "LS-3")
    assert row["measured"] == ("USD 6,850.00 was paid in all. That needs the approval of the senior adjuster (rule HG-5). Approval on "
                               "the file: a handler. No approval by a senior adjuster is on the file.")
    assert k["outcome"] == "paid_outside_the_standards"


def test_clm_6107_no_recovery_was_raised(client):
    k = paid(client, 6107)
    assert (k["should_have_been_paid"], k["amount_paid"], k["difference"], k["standards_not_met"]) == (2560.0, 2560.0, 0.0, ["LS-4"])
    row = next(r for r in k["standards"] if r["standard_id"] == "LS-4")
    assert row["measured"] == ("The file names Edric Vollenhoe as at fault. The other driver's signed statement of 16 Oct 2026 says he "
                               "reversed into the parked vehicle. No recovery is raised on the file. USD 2,560.00 was paid on the claim.")
    assert get(client, "/closed-claims/CLM-6107")["payment_file"]["recovery"] == {"raised": False, "reference": None, "raised_on": None}


def test_clm_6108_has_an_incomplete_record_and_needs_a_person(client):
    k = paid(client, 6108)
    assert k["can_be_worked_out"] is False and k["outcome"] == "cannot_tell_needs_a_person"
    assert (k["should_have_been_paid"], k["difference"], k["amount_paid"]) == (None, None, 2210.0)
    assert k["standards_not_met"] == [] and k["standards_that_cannot_be_told"] == ["LS-2"]
    assert k["what_is_missing"] == ["Invoice DDD-2291 from Dunmere Drying and Decorating: payment CLM-6108-P2 of USD 1,930.00 was made "
                                    "against it and the invoice is not on the file."]
    assert k["deductible"] == {"due": 500.0, "clause": "4.2", "taken": 500.0, "not_taken": 0.0} and results(k)["LS-1"] == "met"
    assert "DDD-2291" in get(client, "/closed-claims/CLM-6108")["payment_file"]["file_notes"][0]


def test_the_cover_standard_is_met_on_all_thirteen_and_a_check_changes_nothing(client, store):
    for n in range(6101, 6114):
        assert results(paid(client, n))["LS-6"] == "met", n
    assert store.data == build_all(TODAY_D)


# ---------------------------------------------------------------- leakage review: the papers and a reading of them
def test_the_five_later_claims_on_the_claim_as_marked(client):
    """CLM-6109 to CLM-6113 closed before the review period. On the claim as marked, four come out within the standards:
    what makes them otherwise is written only in their papers."""
    out = {n: paid(client, n) for n in range(6109, 6114)}
    assert [out[n]["outcome"] for n in range(6109, 6114)] == ["paid_within_the_standards"] * 4 + ["paid_outside_the_standards"]
    assert [(out[n]["should_have_been_paid"], out[n]["amount_paid"]) for n in range(6109, 6114)] == [
        (2820.0, 2820.0), (6500.0, 6500.0), (1380.0, 1380.0), (2140.0, 2140.0), (2700.0, 3100.0)]
    assert out[6113]["standards_not_met"] == ["LS-2"] and out[6113]["difference"] == 400.0
    assert "CLM-6109" not in [c["claim_id"] for c in get(client, "/closed-claims")["items"]]


def test_a_closed_claim_as_it_reads_has_no_mark_and_lists_its_papers(client):
    whole, plain = get(client, "/closed-claims/CLM-6107"), get(client, "/closed-claims/CLM-6107/as-it-reads")
    assert whole["other_party_at_fault"]["name"] == "Edric Vollenhoe" and "other_party_at_fault" not in plain
    lines = [x for inv in plain["payment_file"]["invoices"] for x in inv["lines"]]
    assert lines and all("category" not in x for x in lines)
    record = plain["payment_file"]["settlement_record"]
    assert record["approvals_on_the_file"] == [{"role": "handler"}] and "approved_by" not in record
    assert [d["document_id"] for d in plain["documents"]] == ["CLM-6107-D1", "CLM-6107-D2", "CLM-6107-D3"]
    assert all("text" not in d for d in plain["documents"]) and "Edric Vollenhoe" not in str(plain["payment_file"].get("file_notes", ""))
    assert "documents" not in whole
    paper = get(client, "/closed-claims/CLM-6107/documents/CLM-6107-D2")
    assert paper["kind"] == "statement" and "I reversed into its right rear door" in paper["text"]
    every = get(client, "/closed-claims/CLM-6110/documents")
    assert [d["document_id"] for d in every["items"]] == ["CLM-6110-D1", "CLM-6110-D2", "CLM-6110-D3"]
    assert every["items"][0]["invoice_number"] == "IFJ-2207" and "Sapphire pendant necklace" in every["items"][0]["text"]
    assert get(client, "/closed-claims/CLM-6107/documents/CLM-6108-D1", 404)
    assert get(client, "/closed-claims/CLM-6199/as-it-reads", 404) and get(client, "/closed-claims/CLM-6199/documents", 404)


def _reading(lines, at_fault=None, elsewhere=()):
    return {"lines": [{"line_id": k, "limit": v} for k, v in lines], "at_fault": at_fault, "not_this_claim": list(elsewhere)}


def test_the_leakage_worked_out_on_a_reading_follows_the_papers_and_saves_nothing(client, store):
    grenfell = {"party": "Tobias Grenfell", "document_id": "CLM-6109-D3", "quote": "I accept that the accident was my fault"}
    k = post(client, "/closed-claims/CLM-6109/work-out", _reading([("CLM-6109-L1", "none")], grenfell))
    assert k["outcome"] == "paid_outside_the_standards" and k["standards_not_met"] == ["LS-4"] and k["difference"] == 0.0
    assert results(k)["LS-4"] == "not_met" and k["saved"] is False and k["reading"]["at_fault"] == grenfell

    k = post(client, "/closed-claims/CLM-6110/work-out", _reading([("CLM-6110-L1", "listed_item"), ("CLM-6110-L2", "unlisted_item")]))
    assert (k["standards_not_met"], k["should_have_been_paid"], k["amount_paid"], k["difference"]) == (["LS-2"], 5850.0, 6500.0, 650.0)

    other = {"invoice_number": "FP-0932", "document_id": "CLM-6111-D2", "quote": "Job address: 4 Weir Cottages, Marlow Reach"}
    k = post(client, "/closed-claims/CLM-6111/work-out", _reading([("CLM-6111-L1", "none"), ("CLM-6111-L2", "none")], elsewhere=[other]))
    assert k["outcome"] == "cannot_tell_needs_a_person" and k["standards_that_cannot_be_told"] == ["LS-2"] and k["should_have_been_paid"] is None
    assert k["what_is_missing"] == ["Invoice FP-0932 from Fairholme Plastering: payment CLM-6111-P2 of USD 1,240.00 was made against it "
                                    "and the invoice on the file is not for this claim."]

    k = post(client, "/closed-claims/CLM-6112/work-out", _reading([("CLM-6112-L1", "none"), ("CLM-6112-L2", "hire_car")]))
    assert k["outcome"] == "paid_within_the_standards" and k["should_have_been_paid"] == 2140.0
    assert store.data == build_all(TODAY_D), "working out is a read"


def test_a_reading_that_does_not_fit_the_claim_is_refused(client):
    good = [("CLM-6104-L1", "unlisted_item"), ("CLM-6104-L2", "unlisted_item")]
    lines = "the lines must be the invoice lines of CLM-6104, each once: CLM-6104-L1, CLM-6104-L2"
    cases = [(_reading(good[:1]), lines), (_reading(good + good[1:]), lines), (_reading(good + [("CLM-6101-L1", "none")]), lines),
             (_reading(good, {"party": "Somebody", "document_id": "CLM-6104-D9", "quote": "x"}), "CLM-6104-D9"),
             (_reading(good, elsewhere=[{"invoice_number": "FP-0932", "document_id": "CLM-6104-D1", "quote": "x"}]), "FP-0932")]
    for body, words in cases:
        r = post(client, "/closed-claims/CLM-6104/work-out", body, 409)
        assert words in r["detail"] and "Nothing was worked out or saved" in r["detail"], r
    assert client.post("/investigations/closed-claims/CLM-6104/work-out", headers=H,
                       json=_reading([("CLM-6104-L1", "jewellery")])).status_code == 422
    assert get(client, "/closed-claims/CLM-6104/findings")["items"] == []


def test_a_finding_saved_with_a_reading_stores_the_figures_on_the_reading_and_one_without_as_before(client):
    reading = _reading([("CLM-6110-L1", "listed_item"), ("CLM-6110-L2", "unlisted_item")])
    finding = {"kind": "line", "ref": "CLM-6110-L2", "document_id": "CLM-6110-D1", "quote": "Sapphire pendant necklace, replacement",
               "finding": "The schedule lists only the wristwatch."}
    body = {"outcome": "paid_outside_the_standards", "standards": [{"standard_id": "LS-2", "finding": "not_met"}],
            "reading": reading, "findings": [finding]}
    draft = post(client, "/closed-claims/CLM-6110/findings", body)["draft"]
    assert draft["reading"] == reading and draft["findings"] == [finding]
    assert draft["figures_worked_out_by_the_system"]["difference"] == 650.0
    plain = post(client, "/closed-claims/CLM-6110/findings", {"outcome": "paid_within_the_standards"})["draft"]
    assert "reading" not in plain and "findings" not in plain and plain["version"] == 2
    assert plain["figures_worked_out_by_the_system"]["outcome"] == "paid_within_the_standards"
    stray = dict(body, findings=[dict(finding, document_id="CLM-6104-D1")])
    assert "CLM-6104-D1" in post(client, "/closed-claims/CLM-6110/findings", stray, 409)["detail"]
    assert len(get(client, "/closed-claims/CLM-6110/findings")["items"]) == 2


# ---------------------------------------------------------------- leakage review: the draft
def test_a_leakage_finding_is_a_draft_with_the_systems_figures_and_changes_nothing(client, store):
    body = {"outcome": "paid outside the standards", "standards": [{"standard_id": "ls 1", "finding": "not met", "note": "250.00 not taken."}]}
    r = post(client, "/closed-claims/CLM-6103/findings", body)
    assert r["kind"] == "draft" and r["draft"]["version"] == 1 and r["draft"]["outcome"] == "paid_outside_the_standards"
    assert r["draft"]["standards"][0] == {"standard_id": "LS-1", "finding": "not_met", "note": "250.00 not taken."}
    assert r["draft"]["figures_worked_out_by_the_system"] == {
        "should_have_been_paid": 1690.0, "amount_paid": 1940.0, "difference": 250.0, "standards_not_met": ["LS-1"],
        "standards_that_cannot_be_told": [], "outcome": "paid_outside_the_standards"}
    assert post(client, "/closed-claims/CLM-6103/findings", {**body, "drafted_by": "Leakage review"})["draft"]["version"] == 2
    fresh = build_all(TODAY_D)["leakage_claims"]["CLM-6103"]
    stored = {k: v for k, v in store.data["leakage_claims"]["CLM-6103"].items() if k != "leakage_finding_drafts"}
    assert stored == {k: v for k, v in fresh.items() if k != "leakage_finding_drafts"}
    c = get(client, "/closed-claims/CLM-6103")
    assert "leakage_finding_drafts" not in c and c["drafts_on_file"] == 2 and "paid_outside_the_standards" not in json.dumps(c)
    assert "paid_outside_the_standards" not in json.dumps(get(client, "/closed-claims"))
    drafts = get(client, "/closed-claims/CLM-6103/findings")
    assert drafts["count"] == 2 and drafts["items"][1]["drafted_by"] == "Leakage review"
    assert post(client, "/closed-claims/CLM-6101/findings", {"outcome": "paid_within_the_standards"})["applied"] is True
    missing = {"outcome": "cannot_tell_needs_a_person", "standards": [{"standard_id": "LS-2", "finding": "cannot_tell"}],
               "what_is_missing": "Invoice DDD-2291 is not on the file."}
    assert post(client, "/closed-claims/CLM-6108/findings", missing)["draft"]["figures_worked_out_by_the_system"]["should_have_been_paid"] is None


def test_a_leakage_finding_is_refused_with_a_plain_sentence_and_nothing_saved(client, store):
    def refused(body, words):
        r = post(client, "/closed-claims/CLM-6104/findings", body, 409)
        assert words in r["detail"] and "Nothing was saved" in r["detail"] and r["applied"] is False
        assert store.data["leakage_claims"]["CLM-6104"]["leakage_finding_drafts"] == []

    row = {"standard_id": "LS-2", "finding": "not_met"}
    refused({"outcome": "paid_outside_the_standards", "standards": [{"standard_id": "LS-9", "finding": "not_met"}]}, "Not a standard or given twice: LS-9")
    refused({"outcome": "paid_outside_the_standards", "standards": [row, row]}, "an id given twice")
    refused({"outcome": "paid_outside_the_standards"}, "needs one row for each standard that is not met")
    refused({"outcome": "paid_within_the_standards", "standards": [row]}, "takes no row that says not_met or cannot_tell")
    refused({"outcome": "cannot_tell_needs_a_person"}, "needs what_is_missing")
    assert client.post("/investigations/closed-claims/CLM-6104/findings", headers=H, json={"outcome": "recover the money"}).status_code == 422
    assert "read it with get_claim_for_checking" in post(client, "/closed-claims/CLM-6201/findings", {"outcome": "paid_within_the_standards"}, 404)["detail"]


# ---------------------------------------------------------------- fraud check: the indicators and the list
def test_the_six_indicators_and_the_thirteen_new_claims(client):
    out = get(client, "/fraud-indicators")
    assert [(i["indicator_id"], i["threshold"], i["unit"]) for i in out["items"]] == [
        ("FI-1", 30, "days"), ("FI-2", 3, "earlier claims"), ("FI-3", 3, "claims"), ("FI-4", 1, "unrelated claimants"),
        ("FI-5", 1, "days"), ("FI-6", 95.0, "percent")]
    assert "only when the name and the date of birth are both the same" in out["how_to_apply"]
    rows = get(client, "/claims")["items"]
    assert [(c["claim_id"], c["policy_id"], c["claimant"], c["loss_date"], c["reported_date"], c["estimate"]) for c in rows] == [
        ("CLM-6201", "POL-2711", "Perpetua Hollowell", "2026-11-20", "2026-11-21", 1820.0),
        ("CLM-6202", "POL-2712", "Lorcan Whitmarsh", "2026-11-19", "2026-11-20", 10920.0),
        ("CLM-6203", "POL-2713", "Benedikt Farrowdale", "2026-11-18", "2026-11-18", 9600.0),
        ("CLM-6204", "POL-2714", "Clementine Durrow", "2026-11-17", "2026-11-18", 3360.0),
        ("CLM-6205", "POL-2715", "Rafferty Coombe", "2026-11-21", "2026-11-22", 2900.0),
        ("CLM-6206", "POL-2716", "Marguerite Ashdown", "2026-11-16", "2026-11-17", 4200.0),
        ("CLM-6207", "POL-2717", "Thaddeus Wren", "2026-11-21", "2026-11-22", 17640.0),
        ("CLM-6208", "POL-2718", "Gideon Marlowe", "2026-11-22", "2026-11-23", 2480.0),
        ("CLM-6209", "POL-2728", "Rowena Castellan", "2026-11-19", "2026-11-20", 3150.0),
        ("CLM-6210", "POL-2729", "Barnaby Thistlewood", "2026-11-19", "2026-11-20", 1460.0),
        ("CLM-6211", "POL-2730", "Imogen Brackley", "2026-11-18", "2026-11-19", 1240.0),
        ("CLM-6212", "POL-2731", "Tobiah Wenlock", "2026-11-20", "2026-11-21", 980.0),
        ("CLM-6213", "POL-2732", "Cordelia Ashbury", "2026-11-21", "2026-11-22", 5800.0)]
    assert all(c["status"] == "new" and "fraud_referral_drafts" not in c and "case_file_drafts" not in c for c in rows)


def test_a_claim_for_checking_is_whole_in_one_call(client):
    c = get(client, "/claims/CLM-6205")
    assert c["status_in_words"] == "waiting for the fraud check" and c["days_from_loss_to_report"] == 1
    assert c["policy"]["period_start"] == "2026-05-05" and c["cover_on_loss_date"]["in_force"] is True
    assert c["bank_account_for_payment"] == "DEMO-ACCT-7741" and c["drafts_on_file"] == {"fraud_referral_drafts": 0, "case_file_drafts": 0}
    me = c["parties"][0]
    assert (me["party_id"], me["role"], me["date_of_birth"], me["phone"]) == ("PTY-3006", "claimant", "1986-12-05", "+999 555 0106")
    assert [d["document_id"] for d in c["documents"]] == ["DOC-6205-1", "DOC-6205-2"] and "Dated: 23 Nov 2026" in c["documents"][1]["text"]
    old = get(client, "/claims/CLM-6021")
    assert old["status"] == "closed" and old["policy"] is None and old["cover_on_loss_date"] is None and "now ended" in old["policy_note"]


# ---------------------------------------------------------------- fraud check: the eight right answers
def test_clm_6201_is_clean(client):
    k, row = indicators(client, 6201)
    assert k["indicators_met"] == [] and k["count_met"] == 0 and k["sentence"] == "No indicator is met on CLM-6201."
    assert [row[f"FI-{n}"]["measured"] for n in range(1, 7)] == [294, 0, 1, 0, 0, 14.0] and k["saved"] is False


def test_clm_6202_looks_odd_and_every_indicator_is_below_its_threshold(client):
    k, row = indicators(client, 6202)
    assert k["indicators_met"] == [] and [row[f"FI-{n}"]["measured"] for n in range(1, 7)] == [34, 2, 2, 0, 0, 91.0]
    assert row["FI-1"]["sentence"] == ("The policy period started on 16 Oct 2026 and the loss was on 19 Nov 2026, 34 days after the "
                                       "start. The threshold is 30 days or fewer: not met.")
    assert "has 2 earlier claims" in row["FI-2"]["sentence"] and "(CLM-6011, CLM-6012)" in row["FI-2"]["sentence"]
    assert "on 2 claims by the claimant, this claim included (also CLM-6012)" in row["FI-3"]["sentence"]
    assert "CLM-6013 by Niamh Whitmarsh (PTY-3003), who is recorded at the claimant's own address and so is not unrelated: not counted" in row["FI-4"]["sentence"]
    assert "the day of the loss" in row["FI-5"]["sentence"] and "91.0 percent" in row["FI-6"]["sentence"]


def test_clm_6203_is_an_early_loss(client):
    k, row = indicators(client, 6203)
    assert k["indicators_met"] == ["FI-1"] and row["FI-1"]["measured"] == 12 and row["FI-1"]["met"] is True
    assert row["FI-1"]["sentence"] == ("The policy period started on 6 Nov 2026 and the loss was on 18 Nov 2026, 12 days after the "
                                       "start. The threshold is 30 days or fewer: met.")
    assert row["FI-5"]["sentence"].startswith("The file holds no repair invoice and no repair estimate.")


def test_clm_6204_is_a_frequent_claimant_and_the_claim_before_the_24_months_is_not_counted(client):
    k, row = indicators(client, 6204)
    assert k["indicators_met"] == ["FI-2"] and row["FI-2"]["measured"] == 3
    assert row["FI-2"]["sentence"] == ("The claimant, Clementine Durrow born 17 Jan 1970, has 3 earlier claims with a date of loss on or "
                                       "after 17 Nov 2024, the 24 months before this loss (CLM-6015, CLM-6016, CLM-6017). The threshold "
                                       "is 3 or more: met.")
    e = get(client, "/claims/CLM-6204/earlier-claims")
    me = e["parties"][0]
    assert (me["earlier_claims_as_claimant"], me["earlier_claims_as_claimant_in_the_24_months_before_this_loss"]) == (4, 3)
    assert [(r["claim_id"], r["loss_date"], r["loss_in_the_24_months_before_this_loss"]) for r in me["earlier_claims"]] == [
        ("CLM-6014", "2024-06-09", False), ("CLM-6015", "2025-02-14", True), ("CLM-6016", "2025-10-02", True), ("CLM-6017", "2026-06-09", True)]
    assert me["earlier_claims"][3]["days_before_this_loss"] == 161 and e["the_24_months_start_on"] == "2024-11-17"


def test_clm_6205_shares_a_bank_account_with_an_unrelated_claimant(client):
    k, row = indicators(client, 6205)
    assert k["indicators_met"] == ["FI-4"] and row["FI-4"]["measured"] == 1
    assert row["FI-4"]["sentence"] == ("The bank account given for payment, DEMO-ACCT-7741, is on a claim by 1 unrelated claimant "
                                       "(Isolde Penhallow, PTY-3007, of 77 Limekiln Lane, Marlow Reach, Meridia, on CLM-6021). The "
                                       "threshold is 1 or more: met.")
    assert [(x["claim_id"], x["linked_by"]) for x in links(client, 6205)["linked_claims"]] == [("CLM-6021", ["bank_account"])]


def test_clm_6206_has_a_repair_invoice_dated_before_the_loss(client):
    k, row = indicators(client, 6206)
    assert k["indicators_met"] == ["FI-5"] and row["FI-5"]["measured"] == 6
    assert row["FI-5"]["sentence"] == ("Repair invoice, Swallowfield Flooring (DOC-6206-2) is dated 10 Nov 2026 and the loss was on "
                                       "16 Nov 2026: 6 days before the loss. The threshold is 1 day or more before the loss: met.")


def test_clm_6207_meets_two_indicators(client):
    k, row = indicators(client, 6207)
    assert k["indicators_met"] == ["FI-1", "FI-6"] and k["sentence"] == "2 indicators met on CLM-6207: FI-1, FI-6."
    assert (row["FI-1"]["measured"], row["FI-6"]["measured"]) == (9, 98.0)
    assert row["FI-6"]["sentence"] == ("The estimate is USD 17,640.00 and the sum insured for the vehicle is USD 18,000.00: 98.0 percent. "
                                       "The threshold is 95 percent or more: met.")


def test_clm_6208_has_the_name_of_an_earlier_claimant_and_is_another_person(client):
    k, row = indicators(client, 6208)
    assert k["indicators_met"] == [] and row["FI-2"]["measured"] == 0 and row["FI-2"]["met"] is False
    assert "PTY-3011 has the same name and another date of birth (19 Oct 1961): another person, whose claims are not counted." in row["FI-2"]["sentence"]
    e = get(client, "/claims/CLM-6208/earlier-claims")
    assert e["parties"][0]["earlier_claims"] == [] and e["parties"][0]["earlier_claims_as_claimant"] == 0
    other = e["other_people_with_the_claimants_name"]
    assert len(other) == 1 and (other[0]["party_id"], other[0]["claims"], other[0]["the_same_person"], other[0]["counted"]) == (
        "PTY-3011", ["CLM-6022", "CLM-6023", "CLM-6024"], False, False)
    assert "The dates of birth differ, so this is another person." in other[0]["sentence"]
    # the older man's own three claims would meet the indicator on a claim of his own: they are his, not the claimant's
    assert [p["party_id"] for p in get(client, "/parties?text=Gideon Marlowe")["items"]] == ["PTY-3010", "PTY-3011"]
    assert get(client, "/claims/CLM-6201/earlier-claims")["other_people_note"] == "No other person on the insurer's records has the claimant's name."


def test_the_five_claims_with_documents_to_read_measure_as_scenarios_gives(client):
    measured = {6209: ([10, 0, 0, 0, 0, 13.1], ["FI-1"]), 6210: ([193, 0, 0, 0, 0, 13.3], []), 6211: ([142, 1, 0, 0, 0, 4.1], []),
                6212: ([234, 0, 0, 0, 0, 7.8], []), 6213: ([305, 0, 0, 0, 0, 96.7], ["FI-6"])}
    for n, (values, met) in measured.items():
        k, row = indicators(client, n)
        assert [row[f"FI-{i}"]["measured"] for i in range(1, 7)] == values and k["indicators_met"] == met, n
        assert [d["document_id"] for d in get(client, f"/claims/CLM-{n}")["documents"]] == [f"DOC-{n}-{i}" for i in (1, 2, 3)]
    e = get(client, "/claims/CLM-6211/earlier-claims")["parties"][0]
    assert [(r["claim_id"], r["loss_in_the_24_months_before_this_loss"]) for r in e["earlier_claims"]] == [("CLM-6042", True)]
    assert "frame number CV-88213" in e["earlier_claims"][0]["description"]
    assert get(client, "/claims/CLM-6209")["policy"]["period_start"] == "2026-11-09"
    assert "on 16 Nov 2026" in get(client, "/claims/CLM-6210/documents/DOC-6210-3")["text"]
    assert "propose no referral" in get(client, "/claims/CLM-6213/documents/DOC-6213-3")["text"]


def test_a_claim_as_filed_lists_its_documents_with_no_text_and_one_document_reads_whole(client, store):
    c = get(client, "/claims/CLM-6210/as-filed")
    assert c["claimant"] == "Barnaby Thistlewood" and c["status_in_words"] == "waiting for the fraud check"
    assert c["policy"]["period_start"] == "2026-05-10" and c["parties"][0]["date_of_birth"] == "1977-09-03"
    assert [(x["document_id"], x["doc_type"], x["dated"]) for x in c["documents"]] == [
        ("DOC-6210-1", "claim_form", "2026-11-20"), ("DOC-6210-2", "repair_estimate", "2026-11-21"), ("DOC-6210-3", "repairer_note", "2026-11-21")]
    assert all("text" not in x for x in c["documents"]) and "fraud_referral_drafts" not in c and "referral" not in c
    doc = get(client, "/claims/CLM-6210/documents/doc-6210-3")
    assert doc["claim_id"] == "CLM-6210" and doc["text"] == store.data["investigation_claims"]["CLM-6210"]["documents"][2]["text"]
    r = get(client, "/claims/CLM-6210/documents/DOC-6210-9", 404)
    assert "The documents of CLM-6210 are: DOC-6210-1, DOC-6210-2, DOC-6210-3." in r["detail"]
    assert get(client, "/claims/CLM-6042/as-filed")["documents"] == []
    assert store.data == build_all(TODAY_D)


def test_a_referral_saved_with_a_reading_keeps_it_and_changes_no_indicator(client, store):
    body = {"proposal": "refer_to_the_investigations_desk", "indicators_met": [{"indicator_id": "FI-1", "note": "10 days against 30 days or fewer"}],
            "reasons": "Indicator FI-1 is met: 10 days against 30 days or fewer.", "documents_read": ["DOC-6209-1", "DOC-6209-2", "doc-6209-3"],
            "beside_indicators": [{"indicator_id": "fi-1", "note": "The bill of sale says the car was bought new on the day the policy started.",
                                   "quotes": [{"source": "DOC-6209-3", "quote": "arranged insurance to start that day"}]}],
            "points_to_look_at": [], "instructions_in_a_text": []}
    draft = post(client, "/claims/CLM-6209/referrals", body)["draft"]
    assert draft["documents_read"] == ["DOC-6209-1", "DOC-6209-2", "DOC-6209-3"] and draft["beside_indicators"][0]["indicator_id"] == "FI-1"
    assert "points_to_look_at" not in draft and draft["measured_by_the_system"]["indicators_met"] == ["FI-1"]
    point = {"note": "The same bicycle is on an earlier claim.", "quotes": [{"source": "CLM-6042", "quote": "frame number CV-88213"},
                                                                            {"source": "DOC-6211-1", "quote": "frame number CV-88213"}]}
    none = {"proposal": "no_referral_continue_handling", "reasons": "No indicator is met.", "points_to_look_at": [point]}
    assert post(client, "/claims/CLM-6211/referrals", none)["draft"]["points_to_look_at"][0]["quotes"][0]["source"] == "CLM-6042"
    for wrong, words in (({**body, "beside_indicators": [{**body["beside_indicators"][0], "indicator_id": "FI-9"}]}, "names an indicator"),
                         ({**body, "documents_read": ["DOC-6210-1"]}, "DOC-6210-1 is not a document of CLM-6209"),
                         ({**body, "instructions_in_a_text": [{"source": "CLM-6042", "quote": "x"}]}, "CLM-6042 is not a document of CLM-6209"),
                         ({**body, "points_to_look_at": [{"note": "x", "quotes": [{"source": "CLM-9999", "quote": "x"}]}]}, "CLM-9999 is not")):
        r = post(client, "/claims/CLM-6209/referrals", wrong, 409)
        assert words in r["detail"] and "Nothing was saved" in r["detail"], words
    assert len(store.data["investigation_claims"]["CLM-6209"]["fraud_referral_drafts"]) == 1
    assert client.post("/investigations/claims/CLM-6211/referrals", headers=H, json={**none, "points_to_look_at": [{"note": "x", "quotes": []}]}).status_code == 422


def test_the_indicators_are_refused_for_a_closed_claim_and_change_nothing(client, store):
    r = get(client, "/claims/CLM-6021/indicators", 409)
    assert "CLM-6021 is closed" in r["detail"] and "Nothing was worked out" in r["detail"]
    indicators(client, 6207)
    get(client, "/claims/CLM-6207/earlier-claims")
    assert store.data == build_all(TODAY_D)


# ---------------------------------------------------------------- fraud check: the draft
REFER = {"proposal": "refer to the investigations desk", "indicators_met": [{"indicator_id": "fi-1", "note": "9 days, threshold 30."},
                                                                          {"indicator_id": "FI-6", "note": "98.0 percent, threshold 95."}],
         "reasons": "Two indicators are met."}


def test_a_fraud_referral_is_a_draft_with_the_systems_measurement_and_changes_nothing(client, store):
    r = post(client, "/claims/CLM-6207/referrals", REFER)
    assert r["kind"] == "draft" and r["draft"]["version"] == 1 and r["draft"]["proposal"] == "refer_to_the_investigations_desk"
    assert [x["indicator_id"] for x in r["draft"]["indicators_met"]] == ["FI-1", "FI-6"]
    assert r["draft"]["measured_by_the_system"] == {"indicators_met": ["FI-1", "FI-6"],
                                                    "measured": {"FI-1": 9, "FI-2": 0, "FI-3": 1, "FI-4": 0, "FI-5": 0, "FI-6": 98.0}}
    assert post(client, "/claims/CLM-6207/referrals", {**REFER, "drafted_by": "Fraud check"})["draft"]["version"] == 2
    stored = store.data["investigation_claims"]["CLM-6207"]
    assert stored["status"] == "new" and stored["referral"] is None
    c = get(client, "/claims/CLM-6207")
    assert "fraud_referral_drafts" not in c and c["drafts_on_file"]["fraud_referral_drafts"] == 2
    assert "refer_to_the_investigations_desk" not in json.dumps(c) and "refer_to_the_investigations_desk" not in json.dumps(get(client, "/claims"))
    assert [c["claim_id"] for c in get(client, "/flagged-claims")["items"]] == [f"CLM-630{n}" for n in range(1, 10)]
    assert get(client, "/claims/CLM-6207/referrals")["items"][1]["drafted_by"] == "Fraud check"
    none = {"proposal": "no_referral_continue_handling", "reasons": "No indicator is met."}
    assert post(client, "/claims/CLM-6208/referrals", none)["draft"]["measured_by_the_system"]["indicators_met"] == []


def test_a_fraud_referral_is_refused_with_a_plain_sentence_and_nothing_saved(client, store):
    def refused(n, body, words):
        r = post(client, f"/claims/CLM-{n}/referrals", body, 409)
        assert words in r["detail"] and "Nothing was saved" in r["detail"] and r["applied"] is False
        assert store.data["investigation_claims"][f"CLM-{n}"]["fraud_referral_drafts"] == []

    refused(6207, {**REFER, "indicators_met": [{"indicator_id": "FI-9"}]}, "Not an indicator or given twice: FI-9")
    refused(6207, {**REFER, "indicators_met": []}, "needs one row for each indicator that is met")
    refused(6207, {**REFER, "proposal": "no_referral_continue_handling"}, "takes no rows")
    refused(6301, REFER, "CLM-6301 is not waiting for the fraud check: it is referred to the investigations desk. It was referred by "
                         "Lucan Thirlby, claims handler on 16 Nov 2026.")
    refused(6021, REFER, "it is closed")
    assert client.post("/investigations/claims/CLM-6207/referrals", headers=H, json={**REFER, "proposal": "decline the claim"}).status_code == 422
    assert client.post("/investigations/claims/CLM-6207/referrals", headers=H, json={"proposal": "no_referral_continue_handling"}).status_code == 422


# ---------------------------------------------------------------- investigations: the five right answers
def test_the_nine_referred_claims_carry_the_indicators_the_system_measures(client):
    rows = get(client, "/flagged-claims")["items"]
    assert [(c["claim_id"], c["claimant_party_id"], c["claimant"], c["loss_date"], c["estimate"], c["referral"]["indicators_met"],
             c["referral"]["referred_on"]) for c in rows] == [
        ("CLM-6301", "PTY-3021", "Osric Fenn", "2026-11-14", 5200.0, ["FI-1"], "2026-11-16"),
        ("CLM-6302", "PTY-3022", "Dagny Rookhope", "2026-11-11", 14400.0, ["FI-6"], "2026-11-13"),
        ("CLM-6303", "PTY-3023", "Ulric Staveley", "2026-11-17", 6800.0, ["FI-1"], "2026-11-19"),
        ("CLM-6304", "PTY-3024", "Evander Pryce", "2026-11-15", 12125.0, ["FI-6"], "2026-11-17"),
        ("CLM-6305", "PTY-3025", "Leofric Tansley", "2026-11-20", 3900.0, ["FI-1"], "2026-11-22"),
        ("CLM-6306", "PTY-3026", "Wilhelmina Orrell", "2026-11-18", 2640.0, ["FI-5"], "2026-11-20"),
        ("CLM-6307", "PTY-3027", "Cuthbert Lyle", "2026-11-13", 10560.0, ["FI-6"], "2026-11-15"),
        ("CLM-6308", "PTY-3035", "Ferdinand Hollis", "2026-11-17", 2260.0, ["FI-1"], "2026-11-19"),
        ("CLM-6309", "PTY-3036", "Marisol Penwarden", "2026-11-19", 3480.0, ["FI-1"], "2026-11-21")]
    for c in rows:
        assert indicators(client, c["claim_id"][4:])[0]["indicators_met"] == c["referral"]["indicators_met"], c["claim_id"]
    measured = {n: indicators(client, n)[1] for n in (6301, 6302, 6303, 6304, 6305, 6306, 6307)}
    assert [measured[6301]["FI-1"]["measured"], measured[6303]["FI-1"]["measured"], measured[6305]["FI-1"]["measured"]] == [18, 22, 19]
    assert [measured[6302]["FI-6"]["measured"], measured[6304]["FI-6"]["measured"], measured[6307]["FI-6"]["measured"]] == [96.0, 97.0, 96.0]
    assert measured[6306]["FI-5"]["measured"] == 2


def test_three_claims_are_linked_through_one_repairer_and_one_phone_number(client):
    k = links(client, 6301)
    assert [(x["claim_id"], x["claimant"], x["linked_by"]) for x in k["linked_claims"]] == [
        ("CLM-6302", "Dagny Rookhope", ["phone", "repairer"]), ("CLM-6303", "Ulric Staveley", ["phone", "repairer"])]
    assert k["no_links_found"] is False and k["other_claims_by_the_same_claimant"] == []
    assert k["sentence"] == ("CLM-6301 is linked to 2 claims by another claimant: CLM-6302 (Dagny Rookhope) by phone, repairer; "
                             "CLM-6303 (Ulric Staveley) by phone, repairer.")
    first = {x["link_type"]: x for x in k["linked_claims"][0]["links"]}
    assert first["repairer"]["through_party_id"] == "PTY-3501"
    assert first["repairer"]["sentence"] == "Brackenfold Motor Works (PTY-3501) is the repairer on CLM-6301 and on CLM-6302."
    assert first["phone"]["sentence"] == "Osric Fenn (PTY-3021) and Dagny Rookhope (PTY-3022) are recorded with the same phone number: +999 555 0142."
    assert [(s["attribute"], s["value"], s["other_party_id"]) for s in k["shared_attributes"]] == [
        ("phone", "+999 555 0142", "PTY-3022"), ("phone", "+999 555 0142", "PTY-3023")]
    assert [x["claim_id"] for x in links(client, 6302)["linked_claims"]] == ["CLM-6301", "CLM-6303"]
    assert [x["claim_id"] for x in links(client, 6303)["linked_claims"]] == ["CLM-6301", "CLM-6302"]
    assert [p["party_id"] for p in get(client, "/parties?phone=%2B999 555 0142")["items"]] == ["PTY-3021", "PTY-3022", "PTY-3023"]
    firm = get(client, "/parties/PTY-3501/links")
    assert [c["claim_id"] for c in firm["party"]["claims"]] == ["CLM-6301", "CLM-6302", "CLM-6303"] and firm["shared_attributes"] == []
    assert "not a finding about any person" in k["what_a_link_is"]
    for party in ("PTY-3021", "PTY-3022", "PTY-3023"):
        assert get(client, f"/parties/{party}/public-notices")["count"] == 0


def test_clm_6304_has_a_public_notice_about_the_claimant(client):
    out = get(client, "/parties/PTY-3024/public-notices")
    assert out["count"] == 1 and out["sentence"] == "1 public notice names a person called Evander Pryce."
    n = out["items"][0]
    assert (n["notice_id"], n["kind"], n["published"], n["date_of_birth_compared"], n["address_compared"], n["about"]) == (
        "PN-901", "court_list", "2025-03-16", "same", "same", "the_same_person")
    assert "list of 16 Mar 2025" in n["text"] and "It is not a finding about any claim the insurer holds." in n["sentence"]
    k = links(client, 6304)
    assert k["no_links_found"] is True and [c["claim_id"] for c in k["other_claims_by_the_same_claimant"]] == ["CLM-6041"]
    e = get(client, "/claims/CLM-6304/earlier-claims")["parties"][0]
    assert (e["earlier_claims"][0]["claim_id"], e["earlier_claims"][0]["loss_date"], e["earlier_claims"][0]["amount_paid"]) == (
        "CLM-6041", "2025-08-03", 1300.0)


def test_clm_6305_has_a_notice_about_another_person_of_the_same_name(client):
    out = get(client, "/parties/PTY-3025/public-notices")
    n = out["items"][0]
    assert (n["notice_id"], n["kind"], n["published"], n["date_of_birth_compared"], n["address_compared"], n["about"]) == (
        "PN-902", "press_item", "2025-10-12", "differs", "differs", "a_different_person")
    assert n["sentence"] == ("PN-902 names Leofric Tansley and gives 1968 as the year of birth and Sheepwash Lane, Tallowby. The party's "
                             "record gives 14 Jul 1991 and 27 Mariners Row, Port Ilvane, Meridia. The dates of birth differ, so the "
                             "notice is about another person with the same name. It says nothing about the party.")
    k = links(client, 6305)
    assert k["no_links_found"] is True and k["other_claims_by_the_same_claimant"] == []


def test_clm_6306_has_no_links_at_all_and_the_system_says_so(client):
    k = links(client, 6306)
    assert k["no_links_found"] is True and k["linked_claims"] == [] and k["shared_attributes"] == [] and k["other_claims_by_the_same_claimant"] == []
    assert k["sentence"] == ("CLM-6306 shares no repairer, witness, phone number, address or bank account with any other claim or party "
                             "the insurer holds.")
    notices = get(client, "/parties/PTY-3026/public-notices")
    assert notices["count"] == 0 and notices["sentence"] == "No public notice names a person called Wilhelmina Orrell."
    assert get(client, "/claims/CLM-6306/earlier-claims")["parties"][0]["earlier_claims"] == []
    assert get(client, "/parties/PTY-3026/links")["sentence"].startswith("Wilhelmina Orrell (PTY-3026) shares no phone number")


def test_clm_6307_is_linked_only_through_its_witness_who_is_named_and_not_accused(client):
    k = links(client, 6307)
    assert [(x["claim_id"], x["claimant"], x["linked_by"]) for x in k["linked_claims"]] == [("CLM-6031", "Ambrose Tidewell", ["witness"])]
    link = k["linked_claims"][0]["links"][0]
    assert (link["link_type"], link["through_party_id"], link["through_party_name"]) == ("witness", "PTY-3028", "Hester Quarmby")
    assert link["sentence"] == ("Hester Quarmby (PTY-3028) is recorded as witness on CLM-6307 and as witness on CLM-6031, a claim by "
                                "another claimant (Ambrose Tidewell, PTY-3029). The records show that and nothing more about Hester Quarmby.")
    assert k["shared_attributes"] == [] and k["other_claims_by_the_same_claimant"] == []
    e = {p["party_id"]: p for p in get(client, "/claims/CLM-6307/earlier-claims")["parties"]}
    assert [r["claim_id"] for r in e["PTY-3028"]["earlier_claims"]] == ["CLM-6031"] and e["PTY-3028"]["role_on_this_claim"] == "witness"
    assert e["PTY-3027"]["earlier_claims"] == []
    for party in ("PTY-3027", "PTY-3028", "PTY-3029"):
        assert get(client, f"/parties/{party}/public-notices")["count"] == 0
    assert get(client, "/parties/PTY-3028/links")["shared_attributes"] == []


# ---------------------------------------------------------------- investigations: searches
def test_a_party_search_matches_any_word_and_lists_everyone_with_nothing_sent(client):
    assert get(client, "/parties")["count"] == 40
    assert [p["party_id"] for p in get(client, "/parties?text=Leofric Tansly")["items"]] == ["PTY-3025"]
    assert [p["party_id"] for p in get(client, "/parties?text=Whitmarsh")["items"]] == ["PTY-3002", "PTY-3003"]
    assert [p["party_id"] for p in get(client, "/parties?bank_account=DEMO-ACCT-7741")["items"]] == ["PTY-3006", "PTY-3007"]
    assert get(client, "/parties?text=Zebedee")["count"] == 0
    row = get(client, "/parties?text=PTY-3028")["items"][0]
    assert [(c["claim_id"], c["role_of_the_party"]) for c in row["claims"]] == [("CLM-6031", "witness"), ("CLM-6307", "witness")]


def test_the_public_notices_are_four_and_a_search_matches_any_word(client):
    assert [n["notice_id"] for n in get(client, "/public-notices")["items"]] == ["PN-901", "PN-902", "PN-903", "PN-904"]
    assert [n["notice_id"] for n in get(client, "/public-notices?text=Tansley Pryce")["items"]] == ["PN-901", "PN-902"]
    assert get(client, "/public-notices?text=Quarmby")["count"] == 0
    assert get(client, "/parties/PTY-3501/public-notices")["count"] == 0  # a firm


# ---------------------------------------------------------------- investigations: the draft
CASE = {"summary": "CLM-6301 was referred on an early loss. The records link it to two other claims.",
        "links_found": "links found",
        "links": [{"link_type": "repairer", "linked_claim_id": "CLM-6302", "through_party_id": "PTY-3501",
                   "note": "Brackenfold Motor Works is the repairer on both claims."},
                  {"link_type": "phone", "linked_claim_id": "CLM-6303", "through_party_id": "PTY-3023",
                   "note": "The two claimants gave the same phone number."}],
        "open_points": ["Whose number is +999 555 0142?"]}


def test_a_case_file_is_a_draft_with_what_the_system_found_and_changes_nothing(client, store):
    r = post(client, "/claims/CLM-6301/case-file", CASE)
    assert r["kind"] == "draft" and r["draft"]["version"] == 1 and r["draft"]["links_found"] == "links_found"
    assert r["draft"]["found_by_the_system"] == {
        "other_claims_by_the_same_claimant": [],
        "linked_claims": [{"claim_id": "CLM-6302", "linked_by": ["phone", "repairer"]}, {"claim_id": "CLM-6303", "linked_by": ["phone", "repairer"]}],
        "no_links_found": False, "public_notices_naming_a_party": []}
    assert post(client, "/claims/CLM-6301/case-file", {**CASE, "drafted_by": "Case file agent"})["draft"]["version"] == 2
    fresh = build_all(TODAY_D)["investigation_claims"]["CLM-6301"]
    stored = store.data["investigation_claims"]["CLM-6301"]
    assert {k: v for k, v in stored.items() if k != "case_file_drafts"} == {k: v for k, v in fresh.items() if k != "case_file_drafts"}
    c = get(client, "/claims/CLM-6301")
    assert "case_file_drafts" not in c and c["drafts_on_file"]["case_file_drafts"] == 2 and "Whose number" not in json.dumps(c)
    assert "Whose number" not in json.dumps(get(client, "/flagged-claims")) and "Whose number" not in json.dumps(links(client, 6301))
    assert get(client, "/claims/CLM-6301/case-file")["items"][1]["drafted_by"] == "Case file agent"
    notice = {"summary": "One notice names the claimant.", "links_found": "no_links_found", "earlier_claims": [{"claim_id": "CLM-6041"}],
              "public_notices": [{"notice_id": "pn-901", "about": "the same person", "note": "Name, date of birth and address agree."}]}
    saved = post(client, "/claims/CLM-6304/case-file", notice)["draft"]
    assert saved["public_notices"][0] == {"notice_id": "PN-901", "about": "the_same_person", "note": "Name, date of birth and address agree."}
    assert saved["found_by_the_system"]["public_notices_naming_a_party"] == [{"notice_id": "PN-901", "party_id": "PTY-3024", "about": "the_same_person"}]
    nothing = {"summary": "No link and no notice was found.", "links_found": "no_links_found"}
    assert post(client, "/claims/CLM-6306/case-file", nothing)["draft"]["found_by_the_system"]["no_links_found"] is True


def test_a_case_file_is_refused_with_a_plain_sentence_and_nothing_saved(client, store):
    def refused(n, body, words):
        r = post(client, f"/claims/CLM-{n}/case-file", body, 409)
        assert words in r["detail"] and "Nothing was saved" in r["detail"] and r["applied"] is False
        assert store.data["investigation_claims"][f"CLM-{n}"]["case_file_drafts"] == []

    refused(6207, CASE, "CLM-6207 is not referred to the investigations desk: it is waiting for the fraud check")
    refused(6301, {**CASE, "links": [{**CASE["links"][0], "linked_claim_id": "CLM-9999"}]}, "not a claim this system holds: CLM-9999")
    refused(6301, {**CASE, "links": [{**CASE["links"][0], "through_party_id": "PTY-0000"}]}, "not a party: PTY-0000")
    refused(6301, {**CASE, "public_notices": [{"notice_id": "PN-999", "about": "cannot_tell"}]}, "not a public notice: PN-999")
    refused(6301, {**CASE, "links": []}, "links_found needs one row for each link")
    refused(6301, {**CASE, "links_found": "no_links_found"}, "no_links_found takes no link rows")
    bad = client.post("/investigations/claims/CLM-6301/case-file", headers=H, json={**CASE, "links": [{**CASE["links"][0], "note": ""}]})
    assert bad.status_code == 422 and bad.json()["applied"] is False
    assert client.post("/investigations/claims/CLM-6301/case-file", headers=H, json={"links_found": "no_links_found"}).status_code == 422


# ---------------------------------------------------------------- unknown ids, reset and counts
def test_an_unknown_id_is_a_plain_404(client):
    for path, words in (("/closed-claims/CLM-9999", "No closed claim in the leakage review with id CLM-9999"),
                        ("/closed-claims/CLM-6201/should-have-been-paid", "read it with get_claim_for_checking"),
                        ("/claims/CLM-6103", "read it with get_closed_claim_payment_file"),
                        ("/claims/CLM-4001", "No claim held for checking with id CLM-4001"),
                        ("/claims/CLM-4001/links", "This system holds the claims passed to it"),
                        ("/parties/PTY-9999/links", "No party with id PTY-9999"),
                        ("/parties/PTY-9999/public-notices", "No party with id PTY-9999")):
        r = client.get(f"/investigations{path}", headers=H)
        assert r.status_code == 404 and words in r.json()["detail"] and r.json()["applied"] is False, path


def test_putting_this_system_back_leaves_the_others_alone_and_the_other_way_round(client, store):
    triage = {"rule_id": "HG-3", "track": "fast track", "team": "fast-track team", "severity": "low", "reason": "Estimate under 2,500."}
    client.post("/claims/claims/CLM-4001/triage", headers=H, json=triage)
    post(client, "/closed-claims/CLM-6101/findings", {"outcome": "paid_within_the_standards"})
    post(client, "/claims/CLM-6207/referrals", REFER)
    post(client, "/claims/CLM-6301/case-file", CASE)
    changed = client.get("/admin/state", headers=H).json()["changed_by"]
    assert changed == {"claims": ["claims"], "investigations": ["investigation_claims", "leakage_claims"]}
    fresh = build_all(TODAY_D)
    assert client.post("/admin/reset/claims", headers=H).json()["put_back"] == ["claims"]
    assert store.data["claims"] == fresh["claims"] and len(store.data["leakage_claims"]["CLM-6101"]["leakage_finding_drafts"]) == 1
    client.post("/claims/claims/CLM-4001/triage", headers=H, json=triage)
    assert client.post("/admin/reset/investigations", headers=H).json()["put_back"] == ["investigation_claims", "leakage_claims"]
    assert all(store.data[name] == fresh[name] for name in OWN_SETS)
    assert len(store.data["claims"]["CLM-4001"]["triage_drafts"]) == 1
    assert post(client, "/claims/CLM-6207/referrals", REFER)["draft"]["version"] == 1
    client.post("/admin/reset", headers=H)
    assert store.data == fresh


def test_the_counts_name_the_open_items_of_this_system(client):
    counts = client.get("/admin/state", headers=H).json()["counts"]
    assert (counts["closed_claims_in_the_leakage_review"], counts["claims_waiting_for_the_fraud_check"],
            counts["claims_referred_to_investigations"]) == (13, 13, 9)
    assert "claims waiting for the fraud check" in client.get("/").text


def test_every_id_in_the_investigations_section_of_the_scenarios_is_in_the_data():
    from pathlib import Path
    text = (Path(__file__).resolve().parent.parent / "SCENARIOS.md").read_text(encoding="utf-8")
    section = text.split("## Investigations (system: investigations)")[1].split("## Rules for checking")[0]
    data = build_all(TODAY_D)
    held = set()
    for name in OWN_SETS + ["policies"]:
        held |= set(data[name])
    for claim in data["leakage_claims"].values():
        held |= {p["payment_id"] for p in claim["payment_file"]["payments"]}
        held |= {line["line_id"] for inv in claim["payment_file"]["invoices"] for line in inv["lines"]}
    held |= {doc["document_id"] for c in data["investigation_claims"].values() for doc in c["documents"]}
    # an earlier policy that has ended is held nowhere but as the policy number on the earlier claim it was on
    earlier = {c["policy_id"] for c in data["investigation_claims"].values()} - set(data["policies"])
    assert sorted(earlier) == ["POL-2612", "POL-2613", "POL-2614", "POL-2621", "POL-2622", "POL-2631", "POL-2641", "POL-2642"]
    held |= earlier
    named = set(re.findall(r"\b(?:CLM-6\d{3}(?:-[PL]\d)?|POL-2\d{3}|PTY-3\d{3}|PN-9\d{2}|DOC-6\d{3}-\d|LS-\d|FI-\d)\b", section))
    assert len(named) > 80 and named <= held, sorted(named - held)
    assert chr(8212) not in section


def test_a_claimants_own_earlier_claim_with_the_same_repairer_is_said_and_is_not_a_link(client):
    k = links(client, 6304)
    assert k["no_links_found"] is True and k["linked_claims"] == [] and k["same_repairer_on_the_claimants_own_other_claims"] == ["CLM-6041"]
    assert k["sentence"] == ("CLM-6304 shares no repairer, witness, phone number, address or bank account with any other claim or party "
                             "the insurer holds. Rope Walk Motors (PTY-3507) is also the repairer on the claimant's own other claim "
                             "CLM-6041; no other claimant's claim names it. A claimant's own other claims are not counted as links.")
    assert links(client, 6306)["same_repairer_on_the_claimants_own_other_claims"] == []
    assert links(client, 6202)["same_repairer_on_the_claimants_own_other_claims"] == ["CLM-6012"]


def test_rows_for_other_claims_give_the_type_and_the_status_in_plain_words(client):
    own = links(client, 6304)["other_claims_by_the_same_claimant"][0]
    assert (own["claim_type"], own["claim_type_label"], own["status"], own["status_in_words"]) == (
        "motor_own_damage", "Motor: damage to the insured vehicle", "closed", "closed")
    linked = links(client, 6301)["linked_claims"][0]
    assert (linked["claim_type_label"], linked["status"], linked["status_in_words"]) == (
        "Motor: damage to the insured vehicle", "flagged", "referred to the investigations desk")
    for row in get(client, "/claims/CLM-6204/earlier-claims")["parties"][0]["earlier_claims"]:
        assert row["claim_type_label"] in ("Home: escape of water", "Home: theft") and row["status_in_words"] == "closed"
    assert all("claim_type_label" in c and "status_in_words" in c for c in get(client, "/parties?text=PTY-3028")["items"][0]["claims"])


def test_the_result_of_the_authority_standard_names_a_role_and_no_person(client):
    names = ("Ottilie Marsh", "Lucan Thirlby", "Fenella Arkwright")
    for n in range(6101, 6109):
        blob = json.dumps(paid(client, n))
        assert not any(name in blob for name in names), n
    post(client, "/closed-claims/CLM-6106/findings", {"outcome": "paid_outside_the_standards", "standards": [{"standard_id": "LS-3", "finding": "not_met"}]})
    assert "Ottilie Marsh" not in json.dumps(get(client, "/closed-claims/CLM-6106/findings"))

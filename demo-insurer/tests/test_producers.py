"""Producers and commissions: the check finds each planted line, and a statement with findings cannot be approved."""

from conftest import H


def get(client, path, status=200):
    r = client.get("/producers" + path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post("/producers" + path, headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def test_the_plan_and_the_producers(client):
    plan = get(client, "/plan")
    assert plan["rates"] == {"private_motor": 0.10, "home": 0.15} and [r["rule"] for r in plan["rules"]] == ["CP-1", "CP-2", "CP-3", "CP-4", "CP-5"]
    assert get(client, "/producers")["count"] == 6   # three agencies and three brokers, on one register
    p = get(client, "/producers/PRD-7103")
    assert {l["line"]: l["in_force_today"] for l in p["licences"]} == {"motor": True, "home": False} and "POL-2013" not in p["policies"]
    get(client, "/producers/PRD-0", 404)


def test_the_check_finds_each_planted_line(client):
    assert get(client, "/statements")["count"] == 7
    found = {s: get(client, f"/statements/{s}/check") for s in ("CST-7200", "CST-7201", "CST-7202", "CST-7203")}
    assert found["CST-7200"]["agrees_with_the_plan"] is True
    assert [(f["kind"], f["rule"], f["transaction_id"], f["difference"]) for f in found["CST-7201"]["findings"]] == [
        ("paid_before", "CP-3", "PTX-5036", 42.6), ("line_missing", "CP-2", "PTX-5015", 28.16)]
    assert (found["CST-7201"]["statement_total"], found["CST-7201"]["total_by_the_plan"], found["CST-7201"]["overpaid_by"]) == (805.1, 734.34, 70.76)
    assert [(f["kind"], f["line_id"], f["amount_by_the_plan"], f["difference"]) for f in found["CST-7202"]["findings"]] == [("amount_differs", "CST-7202-01", 93.0, 46.5)]
    assert [(f["kind"], f["rule"], f["transaction_id"], f["difference"]) for f in found["CST-7203"]["findings"]] == [("licence_not_in_force", "CP-4", "PTX-5018", 108.9)]
    for s in found.values():
        assert round(sum(f["difference"] for f in s["findings"]), 2) == s["overpaid_by"] and s["saved"] is False
    get(client, "/statements/CST-0/check", 404)


def test_a_statement_with_findings_cannot_be_approved(client, store):
    body = {"status": "approved", "reason": "Checked.", "decided_by": "Greta Lindqvist"}
    assert "2 findings" in post(client, "/statements/CST-7201/status", body, 409)["detail"]
    assert post(client, "/statements/CST-7201/status", {**body, "status": "held"})["status"] == "held"
    post(client, "/statements/CST-7201/status", {**body, "status": "held"}, 409)
    post(client, "/statements/CST-7200/status", body, 409)
    assert store.data["pd_statements"]["CST-7201"]["status_history"][0]["by"] == {"name": "Greta Lindqvist"}


def test_a_statement_that_agrees_can_be_approved(client, store):
    """With the held line taken off, the statement agrees with the plan and can be approved."""
    st = store.data["pd_statements"]["CST-7203"]
    st["lines"] = [l for l in st["lines"] if l["transaction_id"] != "PTX-5018"]
    st["total"] = round(sum(l["amount"] for l in st["lines"]), 2)
    assert get(client, "/statements/CST-7203/check")["agrees_with_the_plan"] is True
    assert post(client, "/statements/CST-7203/status", {"status": "approved", "reason": "Agrees.", "decided_by": "Greta Lindqvist"})["status"] == "approved"


def test_a_review_is_a_draft(client, store):
    saved = post(client, "/statements/CST-7202/reviews", {"finding": "CST-7202-01 pays PTX-5012 at 0.15; the plan gives 0.10.", "recommendation": "Hold."})
    assert saved["kind"] == "draft" and saved["draft"]["version"] == 1
    assert get(client, "/statements/CST-7202/reviews")["count"] == 1 and store.data["pd_statements"]["CST-7202"]["status"] == "prepared"


def test_one_register_holds_the_agencies_and_the_brokers_and_a_policy_has_one_of_them_or_none(client, store):
    """Servicing's brokers are on the commission desk's register: one record for each, and no policy in two books."""
    producers = store.data["pd_producers"]
    assert [(p["producer_id"], p["kind"]) for p in producers.values()] == [
        ("PRD-7101", "agency"), ("PRD-7102", "agency"), ("PRD-7103", "agency"),
        ("BRK-7501", "broker"), ("BRK-7502", "broker"), ("BRK-7503", "broker")]
    books = [pid for p in producers.values() for pid in p["policies"]]
    assert len(books) == len(set(books)) and set(books) <= set(store.data["policies"])
    assert producers["BRK-7501"]["policies"] == ["POL-2009", "POL-2010", "POL-2018", "POL-2811"]
    # sold direct, in the book of nobody: eight of the first policies, five of the servicing cases, the thirty of investigations
    direct = set(store.data["policies"]) - set(books)
    assert direct == {"POL-2001", "POL-2005", "POL-2017", "POL-2022", "POL-2026", "POL-2030", "POL-2034", "POL-2038", "POL-2801",
                      "POL-2802", "POL-2803", "POL-2821", "POL-2823"} | {p for p in store.data["policies"] if p.startswith("POL-27")}
    assert (len(direct), len(books)) == (43, 37)
    from insurer.seed_producers import SOLD_DIRECT
    assert SOLD_DIRECT <= set(store.data["policies"]) and SOLD_DIRECT <= direct      # it names no policy that is not there
    # what servicing gives for a broker is the register's record
    r = client.get("/servicing/brokers/BRK-7501", headers=H)
    assert r.status_code == 200, r.text
    given, held = r.json(), producers["BRK-7501"]
    assert (given["name"], given["address"], given["contact"]) == (held["name"], held["address"], held["contact"])
    assert [row["policy_id"] for row in given["policies_placed"]] == held["policies"]
    assert set(store.data["sv_brokers"]["BRK-7501"]) == {"broker_id", "call_back_requests"}
    # the broker on a billing account is that policy's broker on the register, by id and by name
    from insurer.seed_producers import broker_of
    agency_billed = [a for a in store.data["bl_accounts"].values() if a["billing_method"] == "agency_bill"]
    assert [a["account_id"] for a in agency_billed] == ["BA-9113"]
    for a in store.data["bl_accounts"].values():
        if a["billing_method"] == "agency_bill":
            assert a["broker_id"] == broker_of(store.data, a["policy_id"]) and a["broker"] == producers[a["broker_id"]]["name"]
        else:
            assert a["broker"] is None and a["broker_id"] is None, a["account_id"]
    # the totals of the statements that agree with the plan, with the transactions each one pays on
    for sid, total, paid_on in (("CST-7200", 42.6, ["PTX-5036"]), ("CST-7204", 132.0, ["PTX-5020", "PTX-5046"]),
                                ("CST-7205", 93.0, ["PTX-5047"])):
        statement = store.data["pd_statements"][sid]
        assert statement["total"] == total and [line["transaction_id"] for line in statement["lines"]] == paid_on, sid
    # each broker has a statement of its own, and it agrees with the plan
    for sid, bid in (("CST-7204", "BRK-7501"), ("CST-7205", "BRK-7502"), ("CST-7206", "BRK-7503")):
        checked = get(client, f"/statements/{sid}/check")
        assert checked["producer_id"] == bid and checked["agrees_with_the_plan"] is True and checked["findings"] == []

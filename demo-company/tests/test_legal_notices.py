"""Legal, Contract Expiry and Notice Watch: every right answer of its section in scenarios/legal-governance.md proved
against the service, the 90-day edge that must not fire one day later, the run for today, and the draft save."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/legal{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/legal{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def watch(client, contract):
    return get(client, f"/contract-notice-watch?contract={contract}")


def marks(read):
    return [(m["item"].split(",")[0], m["standing"]) for m in read["added_by_the_company"]["rule_measures"]]


def test_each_contract_takes_the_mark_and_the_proposal_of_the_scenarios(client):
    want = {"LCT-5101": ("notice due", "for commercial counsel, notices to send"),
            "LCT-5102": ("nothing due", "for commercial counsel, no notice to send"),
            "LCT-5103": ("notice due", "for commercial counsel, notices to send"),
            "LCT-5104": ("passed", "for commercial counsel, a notice day has passed"),
            "LCT-5105": ("expires", "for the contract owner, a contract expiring"),
            "LCT-5106": ("notice given", "for commercial counsel, no notice to send"),
            "LCT-5107": ("not recorded", "for commercial counsel, a record is incomplete")}
    for contract, (mark, proposal) in want.items():
        read = watch(client, contract)
        assert marks(read) == [(contract, mark)], contract
        assert read["added_by_the_company"]["proposal_the_rules_give"] == proposal, contract
        assert read["watch_id"] == "CNW-" + contract and read["contracts_read"] == [contract]


def test_exactly_90_days_is_due_and_91_days_is_not(client):
    def sentence(c):
        return watch(client, c)["added_by_the_company"]["rule_measures"][0]["sentence"]
    assert "30 Dec 2026" in sentence("LCT-5101")
    assert "28 Feb 2027" in sentence("LCT-5103") and "90 days" in sentence("LCT-5103")
    assert "1 Mar 2027" in sentence("LCT-5102") and "91 days" in sentence("LCT-5102")


def test_the_run_for_today_lists_in_date_order_with_no_date_last(client):
    read = watch(client, "today")
    assert read["contracts_read"] == ["LCT-5104", "LCT-5101", "LCT-5105", "LCT-5103", "LCT-5107"]
    assert read["added_by_the_company"]["proposal_the_rules_give"] == "for commercial counsel, a record is incomplete"
    assert watch(client, "-")["watch_id"] == watch(client, "")["watch_id"] == read["watch_id"]
    assert read["watch_id"].startswith("CNW-20")


def test_a_contract_not_held_answers_404_with_its_id(client):
    detail = get(client, "/contract-notice-watch?contract=LCT-5199", 404)["detail"]
    assert detail == "No term contract with id LCT-5199 is held by the legal system. Term contracts are LCT-5101 to LCT-5198."


def test_the_register_lists_every_contract(client):
    assert [c["id"] for c in get(client, "/term-contracts")["items"]] == [f"LCT-510{n}" for n in range(1, 8)]


def test_a_save_is_a_draft_kept_by_contract_and_bad_words_are_refused(client):
    body = {"contract": "LCT-5101", "rows": [{"check": "LCT-5101, lease", "what_the_records_show": "x", "rule": "CE-3",
                                             "mark": "notice due"}], "proposal": "for commercial counsel, notices to send"}
    saved = post(client, "/contract-notice-watch/reviews", body)
    assert saved["applied"] is True and saved["watch_id"] == "CNW-LCT-5101" and saved["draft"]["version"] == 1
    assert post(client, "/contract-notice-watch/reviews", body)["draft"]["version"] == 2
    post(client, "/contract-notice-watch/reviews", dict(body, proposal="send it"), 422)
    post(client, "/contract-notice-watch/reviews", dict(body, rows=[dict(body["rows"][0], mark="fine")]), 422)

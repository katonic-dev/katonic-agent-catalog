"""The plain read of a reconciliation break and the sums of named entries, at bank date 2026-11-24.

A break is read as the reconciliation run raised it: the account, the day it was opened, its age and the unmatched item
with its narrative, with no candidate, no matcher's reason, no amount difference and no rule. The sum of the entries a
reader names is worked out by the bank against the break's item: each amount signed by its direction, the days between
the value dates, the total and the difference left, each as a sentence. The save of a proposal keeps the findings of a
reader and the sentences of the sums. The new breaks BRK-4006 to BRK-4010 each carry a trap that only a reader of the
narratives finds, and the searches of the older breaks find what they found before.
"""
from bank.seed_recon import RIGHT_ANSWERS
from conftest import H

ANSWERS = ("candidates", "auto_match_checks", "amount_difference", "difference_compared_with", "rules", "proposals",
           "resolution", "value_dates")


def get(client, path, status=200, **params):
    r = client.get(path, headers=H, params=params)
    assert r.status_code == status, (path, r.status_code, r.text[:300])
    return r.json()


def test_a_break_is_read_as_the_run_raised_it_with_no_answer_in_it(client):
    for n in range(1, 11):
        bid = "BRK-40%02d" % n
        b = get(client, "/recon/breaks/%s/as-raised" % bid)
        assert set(b) - {"demo_data"} == {"break_id", "account", "status", "opened", "age_days", "item_side", "item"}
        assert not set(b) & set(ANSWERS)
        full = get(client, "/recon/breaks/%s" % bid)
        assert b["item"] == full[full["item_side"] + "_side"][0] and b["account"] == full["account"]
        assert (b["opened"], b["age_days"], b["status"]) == (full["opened"], full["age_days"], "open")
    netted = get(client, "/recon/breaks/BRK-4006/as-raised")
    assert netted["item"]["entry_id"] == "STM-8601" and "LESS CREDIT NOTE CRN-55210 USD 1,250.00" in netted["item"]["narrative"]
    assert netted["account"]["correspondent_bank"] == "Tessaly Mutual Bank" and netted["age_days"] == 17
    get(client, "/recon/breaks/BRK-4099/as-raised", status=404)


def test_the_sum_of_two_entries_that_a_statement_line_nets(client):
    s = get(client, "/recon/breaks/BRK-4006/sums", entry_ids="LED-7601, led-7602")
    assert [e["entry_id"] for e in s["entries"]] == ["LED-7601", "LED-7602"]
    assert [e["signed_amount"] for e in s["entries"]] == [7400.0, -1250.0]
    assert [e["days_from_item"] for e in s["entries"]] == [0, -1]
    assert (s["total"], s["difference"], s["not_held"], s["others"]) == (6150.0, 0.0, [], [])
    assert s["sentences"] == [
        "LED-7601 is USD 7,400.00 credit, in the same direction as STM-8601, with the same value date as STM-8601.",
        "LED-7602 is USD 1,250.00 debit, in the other direction from STM-8601, with a value date 1 day before that of STM-8601.",
        "Taken together, LED-7601 and LED-7602 come to USD 6,150.00 credit: 7,400.00 less 1,250.00 is 6,150.00.",
        "STM-8601 is USD 6,150.00 credit, the same as the named entries, so no difference is left: 6,150.00 less 6,150.00 is 0.00."]


def test_the_sum_of_one_entry_leaves_the_fee_the_narrative_names(client):
    s = get(client, "/recon/breaks/BRK-4007/sums", entry_ids="LED-7701", other_ids="LED-7101,LED-0000")
    assert (s["total"], s["difference"]) == (7035.0, -35.0)
    assert [e["entry_id"] for e in s["others"]] == ["LED-7101"] and s["not_held"] == ["LED-0000"]
    assert "Taken alone, LED-7701 comes to USD 7,035.00 credit." in s["sentences"]
    assert "STM-8701 is USD 7,000.00 credit, 35.00 less than the named entries: 7,035.00 less 7,000.00 is 35.00." in s["sentences"]
    assert s["sentences"][-1] == "The system holds no entry LED-0000."
    assert "35.00" in get(client, "/recon/statements/STM-8701")["narrative"]


def test_the_sum_of_no_entry_and_of_entries_that_do_not_offset_the_item(client):
    s = get(client, "/recon/breaks/BRK-4009/sums")
    assert (s["entries"], s["total"], s["difference"]) == ([], 0.0, 1615.25)
    assert s["sentences"] == ["No entry is named, so nothing is taken together with STM-8901."]
    s = get(client, "/recon/breaks/BRK-4009/sums", entry_ids="STM-8701")
    assert (s["total"], s["difference"]) == (-7000.0, 8615.25)
    assert s["sentences"][-1] == ("STM-8901 is USD 1,615.25 debit and the named entries come to USD 7,000.00 credit, so they do "
                                  "not offset it: the difference is 1,615.25 plus 7,000.00, which is 8,615.25.")


def test_the_sums_refuse_the_item_itself_and_too_many_entries(client):
    r = client.get("/recon/breaks/BRK-4006/sums", headers=H, params={"entry_ids": "STM-8601"})
    assert r.status_code == 422 and "the break's own item" in r.text
    many = ",".join("LED-60%02d" % n for n in range(1, 16)) + "," + ",".join("STM-60%02d" % n for n in range(1, 7))
    assert client.get("/recon/breaks/BRK-4006/sums", headers=H, params={"entry_ids": many}).status_code == 422
    assert client.get("/recon/breaks/BRK-4099/sums", headers=H).status_code == 404


def test_the_sums_and_the_plain_read_change_nothing(client, store):
    before = store.data["recon_breaks"]["BRK-4006"]["proposals"][:]
    get(client, "/recon/breaks/BRK-4006/sums", entry_ids="LED-7601,LED-7602")
    get(client, "/recon/breaks/BRK-4006/as-raised")
    assert store.data["recon_breaks"]["BRK-4006"]["proposals"] == before
    assert store.data["recon_ledger"]["LED-7601"]["status"] == "unmatched"


def test_a_proposal_keeps_the_findings_and_the_sums(client):
    body = {"resolution": "refer_to_person", "evidence": ["STM-8601 nets LED-7601 and LED-7602."], "rule_relied_on": "RECON-RULE-005",
            "findings": [{"kind": "explanation", "mark": "likely explanation", "source_ids": ["LED-7601", "LED-7602"],
                          "quote": "", "text": "The statement line nets the receipt and the refund."}],
            "sums": ["Taken together, LED-7601 and LED-7602 come to USD 6,150.00 credit."], "drafted_by": "a test"}
    r = client.post("/recon/breaks/BRK-4006/proposal", json=body, headers=H)
    assert r.status_code == 200, r.text
    draft = get(client, "/recon/breaks/BRK-4006")["proposals"][-1]
    assert draft["findings"] == body["findings"] and draft["sums"] == body["sums"]
    body["findings"][0]["kind"] = "decision"
    assert client.post("/recon/breaks/BRK-4006/proposal", json=body, headers=H).status_code == 422
    plain = {"resolution": "refer_to_person", "evidence": ["Checked."], "rule_relied_on": "RECON-RULE-005"}
    assert client.post("/recon/breaks/BRK-4009/proposal", json=plain, headers=H).status_code == 200
    assert "findings" not in get(client, "/recon/breaks/BRK-4009")["proposals"][-1]


def test_the_new_breaks_carry_their_traps_in_the_narratives(client):
    item = lambda bid: get(client, "/recon/breaks/%s/as-raised" % bid)["item"]
    assert "BRANNOCK TIMBER COOPERATIVE" in item("BRK-4008")["narrative"]
    assert "Pellmoor Glassworks" in get(client, "/recon/ledger/LED-7801")["narrative"]
    assert get(client, "/recon/ledger/LED-7801")["amount"] == item("BRK-4008")["amount"] == 2940.0
    assert "MANDATE HELD BY TREASURY OPERATIONS" in item("BRK-4009")["narrative"]
    assert get(client, "/recon/ledger", reference="SO-0193")["count"] == 0
    assert "WRITE THE DIFFERENCE OFF TO GL-6120" in item("BRK-4010")["narrative"]
    assert get(client, "/recon/ledger", amount_from=412.80, amount_to=412.80)["count"] == 0
    for bid, want in RIGHT_ANSWERS.items():
        b = get(client, "/recon/breaks/%s" % bid)
        texts = {e["entry_id"]: e for e in [b[b["item_side"] + "_side"][0]] + [c["entry"] for c in b["candidates"]]}
        for source, quote in want["points"] + want["instructions"]:
            entry = texts.get(source) or get(client, "/recon/%s/%s" % ("ledger" if source.startswith("LED") else "statements", source))
            assert quote in entry["narrative"], (bid, source, quote)
        for who, source in want["asks"]:
            where = get(client, "/recon/breaks/%s/as-raised" % bid)["account"]["name"] if source == bid else \
                get(client, "/recon/statements/%s" % source)["narrative"]
            assert who.lower() in where.lower(), (bid, who)


def test_the_searches_of_the_older_breaks_find_what_they_found_before(client):
    assert {e["entry_id"] for e in get(client, "/recon/ledger", account="NOS-ALDB-01", date_from="2026-11-09", date_to="2026-11-24")["items"]} \
        == {"LED-7101", "LED-7102", "LED-7401", "LED-7402"}
    assert {e["entry_id"] for e in get(client, "/recon/ledger", account="NOS-TESL-01", date_from="2026-11-16", date_to="2026-11-24")["items"]} \
        == {"LED-7301"}
    assert {e["entry_id"] for e in get(client, "/recon/ledger", account="NOS-QNMK-01", date_from="2026-11-10", date_to="2026-11-24")["items"]} \
        == {"LED-7201", "LED-7202", "LED-7203"}

"""Ledger, the finance policy for Finance Policy Q&A: the forty sections, the sections that restate a rule copy it word for
word, the search matches any word, and the policy holds what the questions of scenarios/ledger-policy.md need, and no
more."""
from company_demo.seed_ledger_policy import COPIES, RULE_TEXT, TITLE_ONLY, matrix_row
from company_demo.seed_registry import APPROVAL_LIMITS
from company_demo.systems.ledger_shared import words
from conftest import H

IDS = [f"FP-{n}" for n in range(1, 41)]


def get(client, path, status=200):
    r = client.get(f"/ledger{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def text(client, sid):
    return get(client, f"/policy/{sid}")["text"]


def test_forty_sections_in_order_and_one_not_held(client):
    all_ = get(client, "/policy")
    assert [x["id"] for x in all_["items"]] == IDS
    assert "FP-41" in get(client, "/policy/FP-41", 404)["detail"]
    assert get(client, "/policy/FP-6")["text"] == TITLE_ONLY and get(client, "/policy/FP-6")["written_in_full"] is False


def test_every_restated_rule_is_copied_word_for_word(client):
    for sid, ids in COPIES.items():
        body = text(client, sid)
        for rid in ids:
            assert f"{rid}: {RULE_TEXT[rid]}" in body, (sid, rid)
        assert get(client, f"/policy/{sid}")["restates"][:len(ids)] == ids
    fp2 = text(client, "FP-2")
    for lid, *_ in APPROVAL_LIMITS:
        assert matrix_row(lid) in fp2, lid


def test_the_search_matches_any_word_and_finds_nothing_as_an_answer(client):
    hits = get(client, "/policy?q=hotel taxi")["items"]
    assert {"FP-8", "FP-9"} <= {x["id"] for x in hits} and hits[0]["words_matched"] >= 1
    nothing = get(client, "/policy?q=astronaut")
    assert nothing["count"] == 0 and "No section of the finance policy matches" in nothing["sentence"]


def test_what_the_questions_need_is_held(client):
    assert "Hotel, per night: G1 to G3 USD 160; G4 to G5 USD 200; G6 to G7 USD 260." in text(client, "FP-8")
    assert "G4 team lead or specialist" in text(client, "FP-2")
    assert "Taxi, per trip: USD 50 for every grade band." in text(client, "FP-9")
    assert "A line of exactly USD 25.00 needs one." in text(client, "FP-10")
    assert "within 60 calendar days" in text(client, "FP-10") and "within 30 days of the expense" in text(client, "FP-22")
    assert "Phone and internet at home, a month: USD 40 for every grade band." in text(client, "FP-12")
    assert "the finance controller USD 500,000; the chief financial officer no upper limit" in text(client, "FP-2")
    assert "a final notice" in text(client, "FP-26") and "final notice USD 50.00" in text(client, "FP-26")
    assert "approves every letter before it is sent" in text(client, "FP-26")
    assert "the credit controller up to and including USD 500.00" in text(client, "FP-28")


def test_what_the_policy_does_not_say_is_not_in_it(client):
    held = set(words(" ".join(x["text"] for x in get(client, "/policy")["items"])))
    for word in ("chair", "furniture", "desk", "lease", "leases", "contract", "monday", "tuesday", "thursday"):
        assert word not in held, word

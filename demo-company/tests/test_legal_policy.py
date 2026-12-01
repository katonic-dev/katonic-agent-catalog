"""Legal, the legal policy LGP-1 to LGP-40 (Legal Policy Q&A): the reads, the answers the area file gives for its test
questions, and the documents in ../legal/library/policy kept in step with the data, the sections that restate a rule
copying it word for word."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import make_legal_policy_documents as docs  # noqa: E402
from company_demo.seed_legal_front import COPIES, TITLE_ONLY, rule_text  # noqa: E402

from conftest import H  # noqa: E402

IDS = [f"LGP-{n}" for n in range(1, 41)]


def get(client, path, status=200):
    r = client.get(f"/legal{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def text(client, sid):
    return get(client, f"/policy/{sid}")["text"]


def test_every_section_is_held_in_order_and_an_empty_search_lists_them_all(client):
    out = get(client, "/policy")
    assert [s["id"] for s in out["items"]] == IDS and out["count"] == 40
    assert {s["id"] for s in out["items"] if not s["written_in_full"]} == TITLE_ONLY
    assert get(client, "/policy/lgp-6")["id"] == "LGP-6"
    assert "LGP-99" in get(client, "/policy/LGP-99", 404)["detail"]


def test_a_search_matches_any_word_and_puts_more_first(client):
    out = get(client, "/policy?q=sign NDA")
    assert {"LGP-9", "LGP-10"} <= {s["id"] for s in out["items"][:4]}
    assert get(client, "/policy?q=retainer")["items"] == []
    assert "No section of the legal policy matches" in get(client, "/policy?q=retainer")["sentence"]


def test_a_contract_review_above_and_exactly_at_250000(client):
    t = text(client, "LGP-6")
    assert "up to and including USD 250,000.00 a year, commercial counsel (EMP-3441)" in t
    assert "above USD 250,000.00, and a regulatory question, the general counsel (EMP-3440)" in t


def test_who_signs_an_nda_two_sections_disagree(client):
    assert "Only a lawyer of the legal team may sign an NDA" in text(client, "LGP-9")
    assert "the managing director of the entity it binds" in text(client, "LGP-10")


def test_personal_data_requests_are_due_in_30_days_and_no_date_is_worked_out(client):
    t = text(client, "LGP-27")
    assert "30 calendar days after the day received" in t and "No record is gathered before identity is verified" in t
    assert "Dec" not in t and "2026" not in t


def test_paying_a_firm_ahead_is_not_covered_and_invoices_are_the_responsible_lawyers(client):
    assert all("retainer" not in s["text"].lower() and "in advance" not in s["text"].lower()
               for s in get(client, "/policy")["items"])
    assert "The responsible lawyer of a matter approves a law firm's invoice for payment" in text(client, "LGP-2")
    assert "The responsible lawyer approves an amount for payment" in text(client, "LGP-25")


def test_the_sections_that_restate_a_rule_copy_it_word_for_word_as_the_rules_serve_it(client):
    rules = {x["id"]: x["text"] for x in get(client, "/rules")["items"]}
    for sid, rids in COPIES.items():
        t = text(client, sid)
        for rid in rids:
            assert f"{rid}: {rules[rid]}" in t, (sid, rid)
            assert rules[rid] == rule_text(rid)


# ---------------------------------------------------------------- the documents
def test_there_is_one_file_for_each_of_the_forty_sections_and_no_other():
    names = sorted(p.name for p in docs.OUT.glob("*.md"))
    assert names == sorted([f"{f}.md" for f in docs.FILES.values()] + ["README.md"])


@pytest.mark.parametrize("section", docs.SECTIONS, ids=[s[0] for s in docs.SECTIONS])
def test_the_markdown_file_is_what_the_data_gives(section):
    assert (docs.OUT / f"{docs.FILES[section[0]]}.md").read_text(encoding="utf-8") == docs.markdown(section)


def test_every_section_is_in_its_document_word_for_word_as_the_legal_system_serves_it(client):
    for s in get(client, "/policy")["items"]:
        body = (docs.OUT / f"{docs.FILES[s['id']]}.md").read_text(encoding="utf-8")
        assert f"**{s['id']} {s['title']}.** {s['text']}" in body


def test_the_folder_has_a_readme_that_is_what_the_script_writes():
    assert (docs.OUT / "README.md").read_text(encoding="utf-8") == docs.readme()

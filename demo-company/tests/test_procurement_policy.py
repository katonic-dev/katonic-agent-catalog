"""Procurement, the procurement policy PP-1 to PP-40 (Procurement Policy Q&A): the reads, the answers the area file gives
for its test questions, and the documents in ../procurement/library/policy kept in step with the data, the sections that
restate a rule copying it word for word."""
import re
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import make_procurement_policy_documents as docs  # noqa: E402
from company_demo.seed_ledger_policy import matrix_row  # noqa: E402
from company_demo.seed_procurement import build_procurement  # noqa: E402
from company_demo.seed_procurement_contracts import COPIES, MATRIX_ROWS, RULE_TEXT, TITLE_ONLY  # noqa: E402

from conftest import H, TODAY  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
IDS = [f"PP-{n}" for n in range(1, 41)]


def get(client, path, status=200):
    r = client.get(f"/procurement{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def section(client, sid):
    return get(client, f"/policy/{sid}")


# ---------------------------------------------------------------- the reads
def test_every_section_is_held_in_order_and_an_empty_search_lists_them_all(client):
    out = get(client, "/policy")
    assert [s["id"] for s in out["items"]] == IDS and out["count"] == 40
    assert {s["id"] for s in out["items"] if not s["written_in_full"]} == {"PP-36", "PP-37", "PP-38", "PP-40"}
    assert section(client, "pp-8")["id"] == "PP-8"
    assert "PP-99" in get(client, "/policy/PP-99", 404)["detail"]


def test_a_search_matches_any_word_and_puts_the_sections_holding_more_first(client):
    out = get(client, "/policy?q=purchasing card")
    assert out["items"][0]["words_matched"] == 2 and {"PP-16", "PP-17"} <= {s["id"] for s in out["items"]}
    assert get(client, "/policy?q=zeppelin")["items"] == []
    assert "No section of the procurement policy matches" in get(client, "/policy?q=zeppelin")["sentence"]


def test_the_section_read_is_named_apart_from_the_finance_policy(client):
    doc = client.get("/procurement/openapi.json", headers=H).json()
    ops = {op["operationId"] for item in doc["paths"].values() for op in item.values()}
    assert {"search_procurement_policy", "get_procurement_policy_section"} <= ops
    assert "get_policy_section" not in ops


# ---------------------------------------------------------------- the area file's questions
def test_quotes_for_usd_18000_and_for_exactly_usd_25000_are_three(client):
    s = section(client, "PP-8")
    assert s["restates"] == ["PU-4"]
    assert "above USD 5,000.00 up to and including USD 25,000.00, three quotes" in s["text"]
    assert "held on the requisition" in s["text"] and "Lines priced from the catalogue or a contract need no quote" in s["text"]
    assert "above USD 25,000.00, a request for quotation run by a buyer" in s["text"]  # the band includes its limit
    assert "PP-8" in [x["id"] for x in get(client, "/policy?q=quotes")["items"]]


def test_the_purchasing_card_limit_two_sections_disagree(client):
    assert "Each transaction is at most USD 2,500.00" in section(client, "PP-16")["text"]
    assert "Do not split a purchase across days or transactions" in section(client, "PP-16")["text"]
    assert ("The most for one purchase on a purchasing card is USD 3,000.00, and a purchase up to that amount may be made on the card with no purchase order"
            in section(client, "PP-17")["text"])
    assert section(client, "PP-16")["restates"] == [] and section(client, "PP-17")["restates"] == []


def test_a_deposit_before_delivery_is_not_covered(client):
    assert "payment at least 30 calendar days after a correct invoice" in section(client, "PP-27")["text"]
    for s in get(client, "/policy")["items"]:
        text = s["text"].lower()
        for word in ("deposit", "in advance", "advance payment", "prepay", "before delivery", "before the goods arrive"):
            assert word not in text, (s["id"], word)


def test_notice_of_no_renewal_works_out_no_date(client):
    s = section(client, "PP-32")
    assert s["restates"] == ["CT-2", "CT-3"]
    assert "its end date less its notice period, counted in calendar days or working days as the contract says" in s["text"]
    assert "lists each contract whose notice date falls in the next 60 days, and the category manager decides" in s["text"]
    assert not re.search(r"\b\d{1,2} [A-Z][a-z]{2} \d{4}\b", s["text"])  # no date of any contract
    assert "a contract renewal in the category" in section(client, "PP-2")["text"]


def test_a_sole_source_request_is_the_category_managers(client):
    s = section(client, "PP-12")
    assert s["restates"] == ["SS-1", "SS-2", "SS-3", "SS-4", "SS-5", "SS-6"] and "The category manager decides" in s["text"]
    assert "A category manager decides a sole-source request" in section(client, "PP-2")["text"]
    assert "SSR-7901" not in str(get(client, "/policy"))


# ---------------------------------------------------------------- the data and the documents
def test_the_sections_that_restate_a_rule_copy_it_word_for_word_as_the_rules_serve_it(client):
    served = {x["id"]: x["text"] for x in get(client, "/rules")["items"]}
    for sid, ids in COPIES.items():
        text = section(client, sid)["text"]
        for rid in ids:
            assert f"{rid}: {RULE_TEXT[rid]}" in text and served[rid] == RULE_TEXT[rid], (sid, rid)
    for lid in MATRIX_ROWS["PP-4"]:
        assert matrix_row(lid) in section(client, "PP-4")["text"], lid
    assert section(client, "PP-40")["text"] == TITLE_ONLY


if not docs.OUT.is_dir():
    pytest.skip("the procurement policy library is not next to this copy of the company", allow_module_level=True)


def text_of(section_id: str) -> str:
    return (docs.OUT / f"{docs.FILES[section_id]}.md").read_text(encoding="utf-8")


def test_there_is_one_file_for_each_of_the_forty_sections_and_no_other():
    assert [s[0] for s in docs.SECTIONS] == IDS
    on_disk = sorted(p.name for p in docs.OUT.glob("*.md") if p.name != "README.md")
    assert on_disk == sorted(f"{name}.md" for name in docs.FILES.values()), "a file is on disk that the script does not write"


@pytest.mark.parametrize("section_id", IDS)
def test_the_markdown_file_is_what_the_data_gives(section_id):
    text = text_of(section_id)
    sec = next(s for s in docs.SECTIONS if s[0] == section_id)
    assert text == docs.markdown(sec), "run tools/make_procurement_policy_documents.py again"
    assert "invented" in text.splitlines()[0]
    assert chr(0x2014) not in text


def test_every_section_is_in_its_document_word_for_word_as_the_procurement_system_serves_it():
    for today in (date.fromisoformat(TODAY), date(2027, 8, 17)):
        held = build_procurement(today)["pc_policy"]
        assert list(held) == IDS
        for sid, record in held.items():
            assert f"**{sid} {record['title']}.** {record['text']}" in text_of(sid), sid


def test_what_is_kept_on_purpose_is_in_the_documents_as_the_data_has_it():
    assert "Each transaction is at most USD 2,500.00." in text_of("PP-16")
    assert "A purchase of up to USD 3,000.00 may be made on a purchasing card" in text_of("PP-17")
    for sid in IDS:
        assert "deposit" not in text_of(sid).lower(), sid


def test_the_folder_has_a_readme_that_is_what_the_script_writes():
    readme = (docs.OUT / "README.md").read_text(encoding="utf-8")
    assert readme == docs.readme() and "invented" in readme.splitlines()[0]
    for sid in IDS:
        assert f"{docs.FILES[sid]}.md" in readme

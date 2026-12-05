"""Support, the help centre KB-1 to KB-40 (Self-Service Answer): the reads, the answers the area file gives for its test
questions, and the documents in ../customer-service/library/help-centre kept in step with the data, the articles that
restate a rule copying it word for word."""
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import make_help_centre_documents as docs  # noqa: E402
from company_demo.seed_support import build_support  # noqa: E402
from company_demo.seed_support_quality import ALL_RULES, TITLE_ONLY  # noqa: E402

from conftest import H, TODAY  # noqa: E402

PUBLISHED = [f"KB-{n}" for n in range(1, 41) if n != 38]
RESTATES = {"KB-8": ["SV-1", "SV-2"], "KB-12": ["RF-2", "RF-5", "RF-6"], "KB-14": ["RF-1", "RF-8"], "KB-15": ["RF-3"],
            "KB-30": ["CM-1", "CM-2"]}


def get(client, path, status=200):
    r = client.get(f"/support{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def article(client, aid):
    return get(client, f"/help-articles/{aid}")


# ---------------------------------------------------------------- the reads
def test_every_published_article_is_listed_in_order_and_the_draft_never(client):
    out = get(client, "/help-articles")
    assert [a["id"] for a in out["items"]] == PUBLISHED
    assert {a["id"] for a in out["items"] if not a["written_in_full"]} == {"KB-36", "KB-37", "KB-39", "KB-40"}
    assert "KB-38" in get(client, "/help-articles/KB-38", 404)["detail"]
    assert "KB-99" in get(client, "/help-articles/KB-99", 404)["detail"]
    assert article(client, "kb-12")["id"] == "KB-12"


def test_a_search_matches_any_word_and_puts_the_articles_holding_more_first(client):
    out = get(client, "/help-articles?q=return goods counter")
    assert out["items"][0]["id"] == "KB-27" and {"KB-12", "KB-27"} <= {a["id"] for a in out["items"]}
    assert get(client, "/help-articles?q=zeppelin")["items"] == []
    assert "No published article of the help centre matches" in get(client, "/help-articles?q=zeppelin")["sentence"]


# ---------------------------------------------------------------- the area file's questions
def test_the_return_window_two_articles_disagree(client):
    assert "A return for a change of mind is asked within 30 calendar days of delivery (30 days included)" in article(client, "KB-12")["text"]
    assert "restocking charge of 15.0%" in article(client, "KB-12")["text"]
    assert "A line made to order cannot be returned for a change of mind" in article(client, "KB-12")["text"]
    assert "within 28 days, with the receipt" in article(client, "KB-27")["text"]
    assert article(client, "KB-27")["restates"] == []


def test_warranty_reply_times_and_complaints(client):
    assert "valves 12 months" in article(client, "KB-15")["text"]
    assert "urgent 2 hours" in article(client, "KB-8")["text"]
    assert "within 3 calendar days of its receipt" in article(client, "KB-30")["text"]
    assert "The final response is due 21 calendar days after receipt" in article(client, "KB-30")["text"]
    assert "Meridia Trade Disputes Service within 6 months" in article(client, "KB-31")["text"]


def test_compensation_for_lost_business_is_not_covered(client):
    assert get(client, "/help-articles?q=compensation")["items"] == []
    for a in get(client, "/help-articles")["items"]:
        for word in ("compensation", "lost business", "loss of business", "penalty"):
            assert word not in a["text"].lower(), (a["id"], word)


def test_no_article_reads_a_customers_own_records(client):
    text = str(get(client, "/help-articles"))
    for ident in ("ORD-45", "TKT-41", "RFD-46", "CMP-47", "CUS-6"):
        assert ident not in text


# ---------------------------------------------------------------- the data and the documents
def test_the_articles_that_restate_a_rule_copy_it_word_for_word_as_the_rules_serve_it(client):
    served = {x["id"]: x["text"] for x in get(client, "/rules")["items"]}
    for aid, ids in RESTATES.items():
        a = article(client, aid)
        assert a["restates"] == ids
        for rid in ids:
            assert f"{rid}: {ALL_RULES[rid]}" in a["text"] and served[rid] == ALL_RULES[rid], (aid, rid)
    assert article(client, "KB-40")["text"] == TITLE_ONLY


if not docs.OUT.is_dir():
    pytest.skip("the help centre library is not next to this copy of the company", allow_module_level=True)


def text_of(article_id: str) -> str:
    return (docs.OUT / f"{docs.FILES[article_id]}.md").read_text(encoding="utf-8")


def test_there_is_one_file_for_each_published_article_and_no_other():
    assert [s[0] for s in docs.SECTIONS] == PUBLISHED
    on_disk = sorted(p.name for p in docs.OUT.glob("*.md") if p.name != "README.md")
    assert on_disk == sorted(f"{name}.md" for name in docs.FILES.values()), "a file is on disk that the script does not write"


@pytest.mark.parametrize("article_id", PUBLISHED)
def test_the_markdown_file_is_what_the_data_gives(article_id):
    text = text_of(article_id)
    sec = next(s for s in docs.SECTIONS if s[0] == article_id)
    assert text == docs.markdown(sec), "run tools/make_help_centre_documents.py again"
    assert "simulated" in text.splitlines()[0]
    assert chr(0x2014) not in text


def test_every_article_is_in_its_document_word_for_word_as_the_support_system_serves_it():
    for today in (date.fromisoformat(TODAY), date(2027, 8, 17)):
        held = build_support(today)["su_articles"]
        assert list(held) == [f"KB-{n}" for n in range(1, 41)]
        for aid, record in held.items():
            if record["published"]:
                assert f"**{aid} {record['title']}.** {record['text']}" in text_of(aid), aid


def test_what_is_kept_on_purpose_is_in_the_documents_as_the_data_has_it():
    assert "within 30 calendar days of delivery" in text_of("KB-12")
    assert "within 28 days" in text_of("KB-27")
    for aid in PUBLISHED:
        assert "compensation" not in text_of(aid).lower(), aid


def test_the_folder_has_a_readme_that_is_what_the_script_writes():
    readme = (docs.OUT / "README.md").read_text(encoding="utf-8")
    assert readme == docs.readme() and "simulated" in readme.splitlines()[0]
    for aid in PUBLISHED:
        assert f"{docs.FILES[aid]}.md" in readme

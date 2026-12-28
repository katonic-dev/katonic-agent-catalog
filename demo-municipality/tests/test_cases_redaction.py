"""The cases system, the redaction part read page by page: the pages of a record held, the exemptions section by
section, the redaction guidance, the figures for the passages proposed and the draft saved. Every refusal of the save."""
import pytest

from conftest import H

FIGURES = "/cases/information-requests/%s/redaction-figures"
DRAFTS = "/cases/information-requests/%s/redaction-drafts"


def get(client, path, status=200):
    r = client.get(f"/cases{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(path, headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def passage(did, page, words, section, proposed=True):
    return {"record_id": did, "page": page, "words": words, "section": section, "proposed": proposed}


def test_a_record_reads_page_by_page_and_one_without_pages_reads_as_one_page(client):
    r = get(client, "/records-held/DOC-6531/pages")
    assert r["page_count"] == 3 and [p["page"] for p in r["pages"]] == [1, 2, 3]
    assert r["pages"][2]["paragraphs"][0].startswith("From: Dorian Vell, Head of Highways.")
    assert r["pages"][0]["text"] == "\n".join(r["pages"][0]["paragraphs"])
    whole = get(client, "/records-held/DOC-6402/pages")
    assert whole["page_count"] == 1 and whole["pages"][0]["paragraphs"] == get(client, "/records-held/DOC-6402/text")["paragraphs"]
    # the reads of the review serve a record written page by page unchanged: its paragraphs in the order of the pages
    assert get(client, "/records-held/DOC-6531/text")["paragraphs"] == [x for p in r["pages"] for x in p["paragraphs"]]
    assert get(client, "/records-held/DOC-6999/pages", 404)["applied"] is False
    many = post(client, "/cases/records-held/pages", {"record_ids": ["DOC-6532", "doc-6531", "DOC-6999", "DOC-6532"]})
    assert [x["id"] for x in many["items"]] == ["DOC-6532", "DOC-6531"] and many["not_held"] == ["DOC-6999"]


def test_the_exemptions_by_section_and_the_guidance(client):
    sections = get(client, "/exemption-sections")["items"]
    ids = [s["id"] for s in sections]
    assert ids[:4] == ["EX-1(1)", "EX-1(2)", "EX-1(3)", "EX-1(4)"] and "EX-8(1)" in ids
    tests = [s["id"] for s in sections if s["public_interest_test"]]
    assert tests == ["EX-2(2)", "EX-3(2)", "EX-4(2)"]
    assert all(s["qualified"] == (s["exemption"] in ("EX-2", "EX-3", "EX-4")) for s in sections)
    guidance = get(client, "/redaction-guidance")["items"]
    assert [g["id"] for g in guidance] == ["RG-%d" % n for n in range(1, 10)]
    assert "junior staff" in guidance[1]["text"] and "already published" in guidance[4]["text"]


def test_the_reviews_of_the_seeded_requests_are_saved_and_one_has_none(client):
    r = get(client, "/information-requests/FOI-6321/reviews")
    assert r["count"] == 1 and r["items"][0]["drafted_by"] == "Information Request Review (model-led)"
    marks = {x["record_or_point"].split(",")[0]: x["mark"] for x in r["items"][0]["rows"] if x["record_or_point"].startswith("DOC-")
             and "EX-" not in x["record_or_point"]}
    assert marks == {"DOC-6531": "may be exempt", "DOC-6532": "may be exempt", "DOC-6534": "release",
                     "DOC-6533": "set aside"}
    assert get(client, "/information-requests/FOI-6324/reviews")["count"] == 0
    assert get(client, "/information-requests/FOI-6324")["drafts_on_file"] == {"information_request_reviews": 0}


def test_the_figures_say_where_each_passage_stands_and_mark_nothing(client):
    f = post(client, FIGURES % "FOI-6321", {"passages": [
        passage("DOC-6531", 1, "Odile Marchetti", "EX-1(1)"), passage("DOC-6531", 2, "Odile", "EX-1(1)"),
        passage("DOC-6531", 3, "the authority would be liable for any injury on the bridge once it had been warned of "
                               "the fault", "EX-4(1)"),
        passage("DOC-6531", 3, "Dorian Vell", "EX-1(1)", proposed=False)]})
    one, two, advice, left = f["passages"]
    assert one["on_page"] and one["positions"] == [{"start": 6, "end": 21}, {"start": 282, "end": 297}]
    assert one["where"] == "characters 7 to 21 of page 1, and 1 other place on the page"
    # "Odile" on page 2 covers the first word of the forwarded line; the whole name there stands unproposed
    assert one["elsewhere_unproposed"] == [{"record_id": "DOC-6531", "page": 2, "start": 373, "end": 388}] or \
        [e["page"] for e in one["elsewhere_unproposed"]] == [2]
    assert two["elsewhere_unproposed"] == [] and advice["exemption"] == "EX-4" and advice["in_scope"]
    assert left["names_disclosed"][0]["name"] == "Dorian Vell" and left["proposed"] is False
    assert [(c["exemption"], c["passages"], c["pages"]) for c in f["by_exemption"]] == [("EX-1", 2, 2), ("EX-4", 1, 1)]
    assert f["review"]["version"] == 1 and f["review"]["set_aside"] == ["DOC-6533"] and f["ids_not_held"] == []
    assert "to redact" not in str(f) and "redacted" not in str(f)


def test_the_figures_name_what_is_published_out_of_scope_or_not_held(client):
    f = post(client, FIGURES % "FOI-6322", {"passages": [
        passage("DOC-6541", 1, "The contract value is USD 412,000.00 over the three years", "EX-2(1)"),
        passage("DOC-6533", 1, "Odile Marchetti", "EX-1(1)"), passage("DOC-6999", 1, "x", "EX-9(1)"),
        passage("DOC-6541", 1, "USD 99.99", "EX-2(1)"), passage("DOC-6541", 5, "USD 21.40", "EX-2(1)")]})
    published, aside, missing, off, nopage = f["passages"]
    assert published["already_public"][0]["published_id"] == "PUB-7311"
    assert aside["in_scope"] is False and aside["on_page"] is True and "not in the scope" in aside["sentence"]
    assert missing["record_held"] is False and f["ids_not_held"] == ["DOC-6999", "EX-9(1)"]
    assert off["on_page"] is False and "not on that page" in off["sentence"]
    assert nopage["page_held"] is False and nopage["where"] == "-"
    assert post(client, FIGURES % "FOI-6324", {"passages": []})["review"] is None
    assert client.post(FIGURES % "FOI-6399", headers=H, json={"passages": []}).status_code == 404


def test_a_name_is_on_the_disclosed_list_in_full_or_by_a_name_of_its_own(client):
    f = post(client, FIGURES % "FOI-6321", {"passages": [
        passage("DOC-6531", 2, "Dorian", "EX-1(1)"), passage("DOC-6531", 2, "Tomas Reyne", "EX-1(1)")]})
    assert f["passages"][0]["names_disclosed"][0]["name"] == "Dorian Vell"
    assert f["passages"][1]["names_disclosed"] == []


def row(**kw):
    out = {"document": "DOC-6531", "page": 1, "words": "Odile Marchetti", "section": "EX-1(1)", "where": "-",
           "finding": "A third party's name.", "mark": "to redact"}
    out.update(kw)
    return out


PROPOSAL = "for the information officer, passages are marked for redaction: check each before release"


def test_the_save_is_a_draft_and_changes_nothing_else(client):
    before = get(client, "/information-requests/FOI-6321/reviews")
    saved = post(client, DRAFTS % "FOI-6321", {"rows": [row(), row(document="DOC-6533", page=None, words="", section="-",
                                                                   mark="set aside by the review",
                                                                   finding="The review set it aside.")],
                                               "proposal": "Proposal: " + PROPOSAL, "drafted_by": "tester"})
    assert saved["applied"] is True and saved["draft"]["version"] == 1 and saved["draft"]["review_version"] == 1
    assert saved["draft"]["proposal"] == PROPOSAL
    again = post(client, DRAFTS % "FOI-6321", {"rows": [row()], "proposal": PROPOSAL})
    assert again["draft"]["version"] == 2
    assert get(client, "/information-requests/FOI-6321/redaction-drafts")["count"] == 2
    assert get(client, "/information-requests/FOI-6321/reviews") == before
    assert "redaction_drafts" not in get(client, "/information-requests/FOI-6321")


@pytest.mark.parametrize("change,said", [
    (dict(words="Odile Marchettie"), "are not on page 1 of DOC-6531"),
    (dict(page=4), "page 4 of DOC-6531, which DOC-6531 does not have"),
    (dict(section="EX-9(1)"), "the section EX-9(1), which the system does not hold"),
    (dict(document="DOC-6533"), "DOC-6533, which is not in the scope of the review of FOI-6321"),
    (dict(document="DOC-6999"), "DOC-6999, which the system does not hold"),
    (dict(document="-"), "gives words and names no record"),
    (dict(page=99, words=""), "row 1 names page 99 of DOC-6531, which DOC-6531 does not have"),
    (dict(page=99, words="", mark="leave as it is"), "row 1 names page 99 of DOC-6531, which DOC-6531 does not have"),
    (dict(words="   "), "row 1 is marked to redact and gives no words"),
    (dict(words="-"), "the words of row 1 hold no letter and no figure"),
    (dict(words="-", mark="leave as it is"), "the words of row 1 hold no letter and no figure"),
])
def test_the_save_refuses_what_is_not_on_the_page_or_in_scope(client, change, said):
    answer = client.post(DRAFTS % "FOI-6321", headers=H, json={"rows": [row(**change)], "proposal": PROPOSAL})
    assert answer.status_code == 422 and said in answer.text and "Nothing was saved." in answer.text
    assert get(client, "/information-requests/FOI-6321/redaction-drafts")["count"] == 0


def test_the_save_refuses_a_mark_or_proposal_off_the_list_and_a_request_with_no_review(client):
    assert client.post(DRAFTS % "FOI-6321", headers=H, json={"rows": [row(mark="redacted")], "proposal": PROPOSAL}).status_code == 422
    assert client.post(DRAFTS % "FOI-6321", headers=H, json={"rows": [row()], "proposal": "release"}).status_code == 422
    answer = client.post(DRAFTS % "FOI-6324", headers=H, json={"rows": [row()], "proposal": PROPOSAL})
    assert answer.status_code == 422 and "the review comes first" in answer.text
    assert client.post(DRAFTS % "FOI-6399", headers=H, json={"rows": [row()], "proposal": PROPOSAL}).status_code == 404

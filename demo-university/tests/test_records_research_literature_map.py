"""The records system, the library part Research Literature Map reads: held to SCENARIOS.md."""
import pytest

from conftest import H

# The works the index records as citing each case, oldest first, and the works it holds no abstract for.
CITING = {
    "LIB-8101": ["LIB-8102", "LIB-8103", "LIB-8104", "LIB-8105", "LIB-8106"],
    "LIB-8121": ["LIB-8122", "LIB-8123", "LIB-8124", "LIB-8125"],
    "LIB-8141": ["LIB-8142", "LIB-8143", "LIB-8144", "LIB-8145"],
    "LIB-8161": ["LIB-8162", "LIB-8163", "LIB-8164", "LIB-8165"],
    "LIB-8181": ["LIB-8182", "LIB-8183", "LIB-8184", "LIB-8185"],
    "LIB-8201": ["LIB-8202", "LIB-8203"],
}
WITHOUT_ABSTRACT = {"LIB-8141": ["LIB-8144"]}
BY_YEAR = {
    "LIB-8101": "5 works in the library index cite LIB-8101, from 2020 to 2025: 2020, 1; 2021, 1; 2023, 1; 2024, 1; 2025, 1.",
    "LIB-8141": "4 works in the library index cite LIB-8141, from 2019 to 2025: 2019, 1; 2022, 1; 2023, 1; 2025, 1.",
}


def counts(client, ident, groups=None):
    return client.post("/records/library/papers/%s/counts" % ident, json={"groups": groups or []}, headers=H)


@pytest.mark.parametrize("ident", sorted(CITING))
def test_the_read_gives_the_paper_and_every_work_that_cites_it(client, ident):
    body = client.get("/records/library/papers/%s/citing-works" % ident, headers=H).json()
    assert body["id"] == ident and [w["id"] for w in body["citing_works"]] == CITING[ident]
    assert all(ident in w["cites"] for w in body["citing_works"])
    assert [w["id"] for w in body["citing_works"] if w["abstract"] is None] == WITHOUT_ABSTRACT.get(ident, [])
    assert "added_by_the_university" not in body and body["drafts_on_file"] == {"literature_maps": 0}


def test_the_paper_of_the_incomplete_case_has_no_abstract(client):
    assert client.get("/records/library/papers/LIB-8201", headers=H).json()["abstract"] is None


def test_the_search_lists_entries_without_abstracts_and_reads_only_the_index(client):
    found = client.get("/records/library/search", params={"cites": "LIB-8141"}, headers=H).json()
    assert [e["id"] for e in found["items"]] == CITING["LIB-8141"]
    assert all("abstract" not in e for e in found["items"])
    assert [e["abstract_held"] for e in found["items"]] == [True, True, False, True]
    words = client.get("/records/library/search", params={"q": "rating curves"}, headers=H).json()
    assert {"LIB-8161", "LIB-8170"} <= {e["id"] for e in words["items"]}
    none = client.get("/records/library/search", params={"q": "zebra"}, headers=H).json()
    assert none["count"] == 0 and "holds no entry that matches" in none["sentence"]
    late = client.get("/records/library/search", params={"cites": "LIB-8101", "year_from": 2024}, headers=H).json()
    assert [e["id"] for e in late["items"]] == ["LIB-8105", "LIB-8106"]


@pytest.mark.parametrize("ident", sorted(BY_YEAR))
def test_the_counts_by_year_are_the_systems(client, ident):
    body = counts(client, ident).json()
    assert body["by_year_sentence"] == BY_YEAR[ident] and body["citing_works"] == len(CITING[ident])
    assert "works_by_group" not in body


def test_the_counts_by_group_follow_the_groups_given(client):
    groups = [{"work_id": "LIB-8142", "group": "apply"}, {"work_id": "LIB-8143", "group": "not read"},
              {"work_id": "LIB-8144", "group": "not read"}, {"work_id": "LIB-8145", "group": "extend"}]
    body = counts(client, "LIB-8141", groups).json()
    assert body["by_group_sentence"] == ("extend, 1 (LIB-8145); apply, 1 (LIB-8142); test, 0; dispute, 0; does not take "
                                         "it up, 0; not read, 2 (LIB-8143 and LIB-8144).")
    assert body["works_not_grouped"] == [] and body["works_without_abstract"] == ["LIB-8144"]


@pytest.mark.parametrize("groups, said", [
    ([{"work_id": "LIB-8144", "group": "apply"}], "LIB-8144 has no abstract in the library index"),
    ([{"work_id": "LIB-8102", "group": "apply"}], "LIB-8102 is not a work the library index records as citing LIB-8141"),
    ([{"work_id": "LIB-8142", "group": "apply"}, {"work_id": "LIB-8142", "group": "test"}], "LIB-8142 is given twice"),
])
def test_a_count_with_a_wrong_group_is_refused(client, groups, said):
    r = counts(client, "LIB-8141", groups)
    assert r.status_code == 422 and said in r.json()["detail"] and "Nothing was counted" in r.json()["detail"]


def test_a_group_off_the_list_is_refused(client):
    assert counts(client, "LIB-8141", [{"work_id": "LIB-8142", "group": "praises"}]).status_code == 422


def test_a_paper_not_held_is_a_404(client):
    for path in ("/records/library/papers/LIB-8999", "/records/library/papers/LIB-8999/citing-works"):
        r = client.get(path, headers=H)
        assert r.status_code == 404 and "No paper with id LIB-8999." in r.json()["detail"]
        assert "nothing was saved" in r.json()["detail"]
    assert counts(client, "LIB-8999").status_code == 404


def test_the_count_saves_nothing(client):
    before = client.get("/admin/changes", headers=H).json()
    counts(client, "LIB-8101", [{"work_id": "LIB-8102", "group": "extend"}])
    assert client.get("/admin/changes", headers=H).json() == before


def test_a_save_is_a_draft_and_changes_nothing_else(client):
    before = client.get("/records/library/papers/LIB-8101", headers=H).json()
    body = {"rows": [{"item": "x", "what_the_records_show": "y", "source": "-", "mark": "contribution"}],
            "proposal": "for the researcher, the map ready", "summary": "", "drafted_by": "test"}
    saved = client.post("/records/library/papers/LIB-8101/maps", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert client.post("/records/library/papers/LIB-8101/maps", json={**body, "proposal": "pursue it"}, headers=H).status_code == 422
    after = client.get("/records/library/papers/LIB-8101", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert after["drafts_on_file"] == {"literature_maps": 1}
    listed = client.get("/records/library/papers/LIB-8101/maps", headers=H).json()
    assert listed["count"] == 1 and listed["items"][0]["drafted_by"] == "test"

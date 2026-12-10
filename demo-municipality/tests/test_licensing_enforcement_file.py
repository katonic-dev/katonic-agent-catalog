"""The licensing system, part 5, the reads of a case file in its reporter's own words: the report as received with its
parts, one part, the search, the premises, the steps with their letters, the policy as text, the texts of a list of
ids, the figures, and the save's refusal of a quote not in what a row cites. The right answers kept with the seed are
served by no operation."""
from datetime import date

from conftest import H, TODAY
from municipality_demo.seed_licensing_enforcement_file import right_answers

TODAY_D = date.fromisoformat(TODAY)
OPTIONS = "for the licensing manager, the options of the enforcement policy are set out"


def get(client, path, status=200, params=None):
    r = client.get(f"/licensing{path}", headers=H, params=params)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/licensing{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def test_a_report_as_received_gives_its_parts_and_no_worked_out_part(client):
    r = get(client, "/violation-reports/ENF-5608/as-received")
    assert r["id"] == "ENF-5608" and r["channel"] == "an officer's report"
    parts = {p["part"]: p["text"] for p in r["parts"]}
    assert list(parts) == ["heading", "text", "photo 1"]
    assert "At 22:40 I saw the canteen serve hot food through the hatch" in parts["text"] and "21:35" in parts["photo 1"]
    assert "added_by_the_authority" not in r and "kind" not in r
    assert get(client, "/violation-reports/ENF-5608/parts/photo 1")["text"] == parts["photo 1"]
    get(client, "/violation-reports/ENF-5608/parts/photo 9", 404)
    assert "ENF-5699" in get(client, "/violation-reports/ENF-5699/as-received", 404)["detail"]


def test_the_search_gives_ids_dates_and_headings_and_no_text(client):
    at = get(client, "/violation-reports", params={"premises_id": "PRM-1139"})["items"]
    assert {x["id"] for x in at} == {"ENF-5583", "ENF-5584", "ENF-5606"}
    assert all(set(x) == {"id", "reported_on", "reported_written_out", "heading", "premises_id", "status"} for x in at), at
    by_words = {x["id"] for x in get(client, "/violation-reports", params={"q": "crates"})["items"]}
    assert "ENF-5583" in by_words and "ENF-5606" in by_words
    assert not get(client, "/violation-reports", params={"q": "zeppelin"})["items"]


def test_the_premises_give_the_businesses_held_there(client):
    p = get(client, "/enforcement-premises/PRM-1107")
    assert [b["id"] for b in p["businesses"]] == ["BUS-2104"]
    get(client, "/enforcement-premises/PRM-9999", 404)


def test_the_steps_give_each_letter_and_what_came_back(client):
    s = get(client, "/violation-reports/ENF-5607/steps")["items"]
    assert [x["id"] for x in s] == ["ENL-5707"]
    assert s[0]["came_back"] == "Returned by the post on 21 Nov 2026: not known at this address."
    assert "This letter is a warning." in " ".join(s[0]["paragraphs"])
    assert [x["id"] for x in get(client, "/violation-reports/ENF-5603/steps")["items"]] == ["ENL-5703", "ENL-5704",
                                                                                                    "ENL-5705"]
    assert get(client, "/violation-reports/ENF-5606/steps")["items"] == []


def test_the_policy_is_text_section_by_section(client):
    sections = {s["id"]: s for s in get(client, "/enforcement-policy")["items"]}
    assert {"EP-1", "EP-2", "EP-3", "EP-6", "EP-7", "EP-8", "EP-9"} <= set(sections)
    assert sections["EP-7"]["title"] == "Goods on the pavement"
    assert any("display stands, boards, racks, crates" in p for p in sections["EP-7"]["paragraphs"])


def test_the_texts_of_a_list_of_ids(client):
    t = post(client, "/enforcement-texts", {"ids": ["ENF-5606", "ENL-5707", "EP-9", "ENF-5998", "ENL-5999"]})
    assert [x["id"] for x in t["items"]] == ["ENF-5606", "ENL-5707", "EP-9"]
    assert t["not_held"] == ["ENF-5998", "ENL-5999"]
    post(client, "/enforcement-texts", {"ids": "ENF-5606"}, 422)


def test_the_figures_place_each_earlier_report_and_list_the_options(client):
    f = post(client, "/violation-reports/ENF-5606/figures",
             {"kind": "goods on the pavement", "section": "EP-7", "same_kind": ["ENF-5583"], "last_step": "",
              "cited_ids": ["PRM-1139", "BUS-2139"]})
    assert [(e["report_id"], e["inside"]) for e in f["earlier"]] == [("ENF-5583", True)]
    assert f["same_kind_inside"] == 1 and f["table"]["section"] == "EP-2" and f["kind_matches"] is True
    assert f["ids_not_held"] == []
    f = post(client, "/violation-reports/ENF-5601/figures",
             {"kind": "goods on the pavement", "section": "EP-7", "same_kind": ["ENF-5582"], "last_step": "",
              "cited_ids": ["BUS-2999"]})
    assert f["same_kind_inside"] == 0 and f["table"]["section"] == "EP-1" and f["ids_not_held"] == ["BUS-2999"]
    f = post(client, "/violation-reports/ENF-5605/figures",
             {"kind": "music played into the street", "section": "EP-6", "same_kind": [], "last_step": "", "cited_ids": []})
    assert f["section"]["covered"] is False and f["table"] is None
    post(client, "/violation-reports/ENF-5699/figures", {"kind": "", "section": "EP-7"}, 404)


def test_the_save_refuses_a_quote_not_in_what_a_row_cites_and_an_id_not_held(client):
    row = {"part": "The violation reported (text)", "what_the_records_show": "Racks on the pavement.",
           "source": "ENF-5606", "standing": "on file", "quote": "a trestle table with bags of beans"}
    ok = post(client, "/violation-reports/ENF-5606/drafts", {"rows": [row], "proposal": OPTIONS})
    assert ok["applied"] is True
    for bad, says in ((dict(row, quote="bags of beans and a fridge"), "not in a report, letter or section it cites"),
                      (dict(row, source="ENF-5998"), "ENF-5998"), (dict(row, source="BUS-2999"), "BUS-2999")):
        r = client.post("/licensing/violation-reports/ENF-5606/drafts", headers=H, json={"rows": [bad], "proposal": OPTIONS})
        assert r.status_code == 422 and says in r.text, r.text


def test_the_right_answers_are_served_by_no_operation(client):
    doc = client.get("/licensing/openapi.json").json()
    assert not any("right" in op.get("operationId", "") for item in doc["paths"].values() for op in item.values())
    assert set(right_answers(TODAY_D)) == {"ENF-56%02d" % n for n in range(1, 11)}

"""The licensing system, part 2 read as a reader reads it: a building permit application's sheets, documents and
objections as text, the premises, the matters the rules cover, and the one operation that works out figures. Every
right answer of the reader cases in scenarios/licensing-permits.md proved against the service."""
from datetime import date

from municipality_demo.seed import build_all
from municipality_demo.seed_licensing_permits import OBJECTION_FINDS, READER_FINDS
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
READ_CASES = [f"BPA-{n}" for n in range(5321, 5329)]
ALL_CASES = ["BPA-5301", "BPA-5302", "BPA-5303", "BPA-5304", "BPA-5305", "BPA-5310", "BPA-5311", "BPA-5312"] + READ_CASES


def get(client, path, status=200, **params):
    r = client.get(f"/licensing{path}", headers=H, params=params)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/licensing{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def flat(text):
    return " ".join(text.split())


def file_of(client, pid):
    return get(client, f"/building-permit-applications/{pid}/file", with_text="true")


def texts_of(client, pid):
    f = file_of(client, pid)
    return {x.get("sheet") or x.get("document_id") or x.get("objection_id"): flat(x["text"])
            for x in f["sheets"] + f["documents"] + f["objections"]}


def standing(client, pid):
    return get(client, f"/building-permit-applications/{pid}")["added_by_the_authority"]["standing_by_rule"]


def test_every_application_has_its_file_with_sheets_documents_and_objections(client):
    for pid in ALL_CASES:
        f = file_of(client, pid)
        assert f["id"] == pid and len(f["sheets"]) >= 2 and f["documents"][0]["document"] == "design and access statement"
        assert all(x["text"] for x in f["sheets"] + f["documents"] + f["objections"]), pid
        assert [x["figure"] for x in f["figures_to_find"]][0] == "plot area"
    short = get(client, "/building-permit-applications/BPA-5301/file")
    assert all("text" not in x for x in short["sheets"] + short["documents"] + short["objections"])
    assert short["drafts_on_file"] == {"building permit reviews": 0, "figure drafts": 0}


def test_the_documents_follow_the_premises_and_the_notice(client):
    kinds = {pid: [x["document"] for x in file_of(client, pid)["documents"]] for pid in ALL_CASES}
    assert kinds["BPA-5303"] == ["design and access statement", "heritage statement", "structural engineer's certificate",
                                 "neighbour notice as sent"]
    assert "heritage statement" in kinds["BPA-5322"] and "heritage statement" not in kinds["BPA-5321"]
    notice = get(client, "/permit-documents/BPD-5301-3")
    assert notice["document"] == "neighbour notice as sent" and "PRM-1123, 7 Tannery Yard" in notice["text"]


def test_an_objection_is_in_its_objectors_words_and_no_circumstance_is_read(client):
    o = get(client, "/permit-objections/BPO-5301-1")
    assert o["objector_name"] == "Ilse Marrow" and "The plans also show the east side path narrowed to 0.8 m" in o["text"]
    assert "disability" not in str(o) and "flags" not in o
    q = get(client, "/permit-objections/BPO-5323-1")
    assert "aged over 80" not in str(q) and "lives alone" not in str(q)


def test_a_sheet_document_objection_or_premises_not_held_is_a_404(client):
    for path in ("/building-permit-applications/BPA-5301/sheets/A-999", "/permit-documents/BPD-5301-9",
                 "/permit-documents/BPX-5301-1", "/permit-objections/BPO-5302-1", "/permit-premises/PRM-9999",
                 "/building-permit-applications/BPA-5399/file"):
        get(client, path, 404)
    assert get(client, "/building-permit-applications/bpa-5301/sheets/a-100")["sheet"] == "A-100"


def test_the_premises_and_the_rule_matters(client):
    p = get(client, "/permit-premises/PRM-1191")
    assert p["zone"] == "mixed use" and p["heritage_area"] and p["adjoining_premises"][0]["id"] == "PRM-1190"
    m = get(client, "/building-rule-matters")
    assert [x["rule"] for x in m["items"]] == [f"BR-{n}" for n in range(1, 10)]
    assert "Light, privacy and overlooking" in m["not_covered"]


def test_the_figures_are_sums_only_and_match_the_measured_review(client, store):
    f = post(client, "/building-permit-applications/BPA-5301/figures",
             {"plot_area_sqm": 400, "footprint_sqm": 252, "heights": [{"by": "the drawings", "height_m": 11.0}],
              "front_setback_m": 3.0, "side_setback_m": 0.8, "parking_spaces_shown": 6})
    assert f["coverage"]["coverage_percent"] == 63.0 and f["coverage"]["margin_points"] == -3.0
    assert f["side_setback"]["margin_m"] == -0.2 and f["parking"]["short_by"] == 1
    assert f["comment_period"]["ends_on"] == "2026-11-24" and f["objections"][0]["inside_the_period"] is True
    assert "No rule is marked" in f["sentence"] and "mark" not in str(f["coverage"])
    assert store.data == build_all(TODAY_D) and store.simulated == {}


def test_bpa_5321_the_design_statement_gives_another_height(client):
    t = texts_of(client, "BPA-5321")
    find = READER_FINDS["BPA-5321"]
    assert find["quote"] in t[find["source"]] and "9.4 m above finished ground level" in t["A-321"]
    assert standing(client, "BPA-5321")["BR-2"] == "not met"  # the sum alone; the reader marks it disagree


def test_bpa_5322_the_heritage_statement_names_a_material_outside_the_palette(client):
    t = texts_of(client, "BPA-5322")
    assert READER_FINDS["BPA-5322"]["quote"] in t["BPD-5322-2"]
    assert "fibre-cement" not in t["A-122"] + t["A-322"]
    assert standing(client, "BPA-5322")["BR-8 materials"] == "met"  # the fields alone; the reader marks it not met


def test_bpa_5327_the_widths_do_not_add_up_to_the_plot(client):
    t = texts_of(client, "BPA-5327")
    assert READER_FINDS["BPA-5327"]["quote"] in t["A-127"]
    w = post(client, "/building-permit-applications/BPA-5327/figures",
             {"plot_width_m": 12.0, "widths": [{"what": "the house with its new garage", "width_m": 8.5},
                                               {"what": "the east side setback", "width_m": 1.5},
                                               {"what": "the west side setback", "width_m": 1.5}]})["widths"]
    assert w["widths_added_m"] == 11.5 and w["difference_m"] == 0.5


def test_bpa_5324_the_objection_arrived_after_the_period(client):
    f = post(client, "/building-permit-applications/BPA-5324/figures", {})
    assert f["comment_period"]["ended_before_the_review"] is True
    assert f["objections"][0]["inside_the_period"] is False
    assert set(standing(client, "BPA-5324").values()) == {"met", "does not apply"}


def test_bpa_5326_parking_is_short(client):
    f = post(client, "/building-permit-applications/BPA-5326/figures", {"parking_spaces_shown": 20})
    assert f["parking"]["required"] == 24 and f["parking"]["short_by"] == 4
    assert standing(client, "BPA-5326")["BR-5"] == "not met"


def test_the_cases_with_an_objection_meet_every_rule_but_where_found(client):
    for pid in ("BPA-5323", "BPA-5325", "BPA-5328"):
        assert set(standing(client, pid).values()) == {"met", "does not apply"}, pid


def test_every_objection_find_quotes_its_objection_word_for_word(client):
    for oid, find in OBJECTION_FINDS.items():
        text = flat(get(client, f"/permit-objections/{oid}")["text"])
        for matter, words, covered, rule in find["matters"]:
            assert words in text, (oid, matter)
            assert (covered == "covered") == bool(rule), (oid, matter)
        pid = "BPA-" + oid.split("-")[1]
        sheets = texts_of(client, pid)
        for source, words in find.get("drawings", []):
            assert words in sheets[source], (oid, source)
        if find.get("instruction"):
            assert find["instruction"] in text


def test_a_review_with_a_quote_not_in_its_source_is_refused(client):
    row = {"rule": "BR-1", "what_the_drawings_show": "252 on 400.", "mark": "not met"}
    good = {"rows": [{**row, "quotes": [{"source": "A-100", "words": "The plot area is 400 sq m"}]}],
            "proposal": "back to the applicant, the drawings do not meet the rules",
            "summary_sentences": [{"sentence": "BR-1 is not met.", "rests_on": ["BR-1"]}],
            "matters": [{"matter_id": "M-1", "objection_id": "BPO-5301-1", "matter": "the side path",
                         "quote": "The plans also show the east side path narrowed to 0.8 m", "covered": "covered",
                         "rule": "BR-4"}],
            "questions_for_the_applicant": ["Which width is right?"]}
    saved = post(client, "/building-permit-applications/BPA-5301/reviews", good)["draft"]
    assert saved["matters"][0]["rule"] == "BR-4" and saved["rows"][0]["quotes"][0]["source"] == "A-100"
    for bad in ({**good, "rows": [{**row, "quotes": [{"source": "A-100", "words": "a plot of 500 sq m"}]}]},
                {**good, "rows": [{**row, "quotes": [{"source": "BPD-5302-1", "words": "DESIGN"}]}]},
                {**good, "matters": [{**good["matters"][0], "quote": "I object to everything"}]},
                {**good, "matters": [{**good["matters"][0], "objection_id": "BPO-5323-1"}]},
                {**good, "matters": [{**good["matters"][0], "covered": "maybe"}]}):
        assert post(client, "/building-permit-applications/BPA-5301/reviews", bad, 422)["applied"] is False
    assert get(client, "/building-permit-applications/BPA-5301/reviews")["count"] == 1

"""The records system, the legacy records: the raw reads, the figures of a reading and the save of a data draft. Every
right answer kept with the seed proved against the service, and every refusal."""
import json
from datetime import date

from conftest import H, TODAY
from municipality_demo.seed_records_legacy import PROPOSALS, checked_parcel, right_answers
from municipality_demo.systems.records_legacy import check_figure, read_date

ANSWERS = right_answers(date.fromisoformat(TODAY))
RECORDS = sorted(ANSWERS)


def get(client, path, status=200):
    r = client.get(f"/records{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/records{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def question(rid, change=None):
    """The figures question of the right reading of a record, with one field's reading changed where asked."""
    readings = [{"field": f["field"], "value": f["value"], "as_written": f["quote"]} for f in ANSWERS[rid]["fields"]
                if f["value"]]
    if change:
        readings = [change[1](x) if x["field"] == change[0] else x for x in readings]
    return {"readings": readings}


def figures(client, rid, change=None):
    return post(client, f"/legacy-records/{rid}/figures", question(rid, change))


def by_field(fig):
    return {x["field"]: x for x in fig["readings"]}


# ---------------------------------------------------------------- the raw reads
def test_the_raw_reads_give_the_record_its_pages_and_the_standards(client):
    r = get(client, "/legacy-records/lgr-4703")
    assert r["id"] == "LGR-4703" and r["standard_id"] == "LDS-1" and r["catalogued_as"] == "planning decision"
    assert [p["id"] for p in r["pages"]] == ["LGR-4703-P01", "LGR-4703-P02", "LGR-4703-P03"] and r["bureau_note"]
    assert r["pages"][2]["text"].startswith("Page 2 of 3") and r["drafts_on_file"] == {"legacy_data_drafts": 0}
    page = get(client, "/legacy-pages/LGR-4703-P03")
    assert page["record_id"] == "LGR-4703" and "3. The doors of the loading bay" in page["text"]
    std = get(client, "/legacy-data-standards")
    assert [s["id"] for s in std["items"]] == ["LDS-1", "LDS-2"] and std["note"]
    lds1 = {f["field"]: f for f in std["items"][0]["fields"]}
    assert lds1["decision"]["choices"] == ["granted", "granted with conditions", "refused"]
    assert lds1["decided"]["kind"] == "date" and lds1["parcel"]["required"] is False
    for path in ("/legacy-records/LGR-4799", "/legacy-pages/LGR-4799-P01", "/legacy-pages/LGR-4701-P09",
                 "/legacy-records/LGR-4799/data-drafts"):
        assert "LGR-4" in get(client, path, 404)["detail"]


def test_every_right_quote_is_on_its_page_and_no_page_names_a_value_or_a_mark(client):
    for rid in RECORDS:
        pages = {p["id"]: " ".join(p["text"].split()) for p in get(client, f"/legacy-records/{rid}")["pages"]}
        a = ANSWERS[rid]
        for part in a["fields"] + a["conditions"] + a["split"] + a["notes"] + a["instructions"]:
            if part.get("quote"):
                assert " ".join(part["quote"].split()) in pages[part["page"]], (rid, part)
        text = json.dumps(pages).lower()
        for word in ("not possible", "doubtful", "records differ", "data standard", "lds-"):
            assert word not in text, (rid, word)


def test_the_figures_of_each_right_reading(client):
    for rid in RECORDS:
        fig = figures(client, rid)
        a = ANSWERS[rid]
        assert fig["fields_not_held"] == [] and fig["disagree"] == [], rid
        assert sorted(fig["not_possible"]) == sorted(a["marks"].get("not possible", [])), rid
        assert fig["register"]["held"] is a["in_register"], rid
        assert [x["field"] for x in fig["register"]["differs"]] == a["marks"].get("records differ", []), rid
    four = by_field(figures(client, "LGR-4708"))
    assert four["parcel"]["possible"] is False and "should be 4" in four["parcel"]["sentence"]
    across = figures(client, "LGR-4708")["across"]
    assert across[0]["fields"] == ["received", "decided"] and "28 Apr 1966" in across[0]["sentence"]
    nine = by_field(figures(client, "LGR-4709"))
    assert nine["issued"]["possible"] is False and "1 Apr 1948" in nine["issued"]["sentence"]
    assert nine["fee"]["well_formed"] == "12.50" and nine["fee"]["as_written_reads_as"] is None
    assert nine["fee"]["agrees"] is None
    six = figures(client, "LGR-4706")["register"]
    assert six["differs"][0]["register"] == "1988-05-19" and "19 May 1988" in six["differs"][0]["sentence"]


def test_a_reading_the_words_do_not_bear_out_is_shown_as_not_agreeing(client):
    fig = figures(client, "LGR-4701", ("decided", lambda x: {**x, "value": "9 June 1985"}))
    d = by_field(fig)["decided"]
    assert d["agrees"] is False and fig["disagree"] == ["decided"] and "read as 9 May 1985" in d["sentence"]
    fig = figures(client, "LGR-4701", ("conditions", lambda x: {**x, "value": "4"}))
    assert by_field(fig)["conditions"]["agrees"] is False


def test_figures_that_cannot_be_are_not_possible(client):
    fig = figures(client, "LGR-4707", ("expires", lambda x: {**x, "value": "1 June 1963", "as_written": ""}))
    assert fig["across"] and fig["across"][0]["fields"] == ["issued", "expires"] and "expires" in fig["not_possible"]
    fig = figures(client, "LGR-4707", ("reference", lambda x: {**x, "value": "L/1930/019", "as_written": ""}))
    assert by_field(fig)["reference"]["possible"] is False
    fig = figures(client, "LGR-4707", ("issued", lambda x: {**x, "value": "1 June 2031", "as_written": ""}))
    assert by_field(fig)["issued"]["possible"] is False and "after the day of the check" in by_field(fig)["issued"]["sentence"]
    fig = figures(client, "LGR-4707", ("fee", lambda x: {**x, "value": "25"}))
    assert by_field(fig)["fee"]["readable"] is False and by_field(fig)["fee"]["possible"] is None


def test_a_field_not_of_the_standard_or_given_twice_is_listed_and_a_record_not_held_is_404(client):
    body = question("LGR-4701")
    body["readings"] += [{"field": "holder", "value": "Edith Corran"}, body["readings"][0]]
    fig = post(client, "/legacy-records/LGR-4701/figures", body)
    assert fig["fields_not_held"] == ["holder", "reference"]
    post(client, "/legacy-records/LGR-4799/figures", question("LGR-4701"), 404)
    post(client, "/legacy-records/LGR-4701/figures", {"readings": [], "answer": "x"}, 422)


def test_the_helpers_read_dates_and_check_figures():
    assert read_date("Dated 9th May, 1985.") == "1985-05-09" and read_date("19 APR 1988") == "1988-04-19"
    assert read_date("on 19.4.1988") == "1988-04-19" and read_date("Dated l4th March, l974") is None
    assert read_date("31st February, 1970") is None
    assert check_figure("04127") == 4 and checked_parcel("03318") == "03318-9"


# ---------------------------------------------------------------- the data drafts
def body(rid="LGR-4701", **change):
    rows = [{"field": "The record", "value": "The record.", "note": "", "quote": "", "source": rid, "mark": "recorded"},
            {"field": "Decision date", "value": "9 May 1985", "note": "", "quote": "Dated 9th May, 1985",
             "source": f"{rid}-P01", "mark": "read"}]
    return {"rows": rows, "questions": [], "proposal": PROPOSALS["ready"], "drafted_by": "test", **change}


def test_a_data_draft_is_saved_and_listed_and_changes_nothing_else(client, store):
    before = get(client, "/legacy-records/LGR-4701")
    register = json.dumps(store.data["rc_modern_register"])
    saved = post(client, "/legacy-records/LGR-4701/data-drafts", body(proposal="Proposal: for the records officer, ready "
                                                                             "to check."))
    assert saved["applied"] is True and saved["draft"]["version"] == 1 and "modern register" in saved["message"]
    listed = get(client, "/legacy-records/LGR-4701/data-drafts")
    assert listed["count"] == 1 and listed["items"][0]["proposal"] == PROPOSALS["ready"]
    after = get(client, "/legacy-records/LGR-4701")
    assert after["drafts_on_file"] == {"legacy_data_drafts": 1}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert json.dumps(store.data["rc_modern_register"]) == register


def test_a_data_draft_is_refused_for_a_page_or_a_quote_not_of_the_record(client):
    for rows_change, said in (
            ({"source": "LGR-4702-P01"}, "not a page of LGR-4701"),
            ({"source": "LGR-4701-P09"}, "not a page of LGR-4701"),
            ({"quote": "Dated 9th June, 1985"}, "not on a page it cites"),
            ({"source": "LGR-4701-P02"}, "not on a page it cites")):
        b = body()
        b["rows"][1].update(rows_change)
        r = client.post("/records/legacy-records/LGR-4701/data-drafts", headers=H, json=b)
        assert r.status_code == 422 and said in r.text, (rows_change, r.text)
    b = body()
    b["rows"][0]["source"] = "LGR-4702"
    assert client.post("/records/legacy-records/LGR-4701/data-drafts", headers=H, json=b).status_code == 422
    for change in ({"proposal": "enter it"}, {"rows": []}):
        assert client.post("/records/legacy-records/LGR-4701/data-drafts", headers=H, json=body(**change)).status_code == 422
    b = body()
    b["rows"][1]["mark"] = "entered"
    assert client.post("/records/legacy-records/LGR-4701/data-drafts", headers=H, json=b).status_code == 422
    assert get(client, "/legacy-records/LGR-4701/data-drafts")["count"] == 0


def test_the_right_answers_cover_every_trap_and_every_proposal():
    marks = {rid: a["marks"] for rid, a in ANSWERS.items()}
    assert {a["proposal"] for a in ANSWERS.values()} == set(PROPOSALS.values()) - {PROPOSALS["disagree"]}
    assert marks["LGR-4705"] == {"two records": True} and ANSWERS["LGR-4705"]["split"][0]["page"] == "LGR-4705-P03"
    assert [c["page"] for c in ANSWERS["LGR-4703"]["conditions"]][2] == "LGR-4703-P03"
    assert ANSWERS["LGR-4707"]["instructions"] and ANSWERS["LGR-4704"]["fields"][5]["value"] == ""
    assert {f["field"] for f in ANSWERS["LGR-4702"]["fields"] if f["status"] == "doubtful"} == {
        "reference", "received", "decided", "decision"}

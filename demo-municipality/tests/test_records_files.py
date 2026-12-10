"""The records system, the file samples: the raw reads, the figures of a reading and the save of a classification.
Every right answer kept with the seed proved against the service, and every refusal."""
import json
from datetime import date

import pytest

from conftest import H, TODAY
from municipality_demo.seed_records import all_series
from municipality_demo.seed_records_files import right_answers

ANSWERS = right_answers(date.fromisoformat(TODAY), all_series(date.fromisoformat(TODAY)))


def get(client, path, status=200, **params):
    r = client.get(f"/records{path}", headers=H, params=params)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/records{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def question(sid, change=None):
    """The figures question of the right reading of a series, with one file's entry changed where asked."""
    files = []
    for f in ANSWERS[sid]["files"]:
        entry = {"file_id": f["file"], "outcome": f["outcome"],
                 "readings": [{"class_id": k["class"], "page_id": k["on"], "date_as_written": k["date"]}
                              for k in f["kinds"]]}
        if change and f["file"] == change[0]:
            entry = change[1](entry)
        files.append(entry)
    return {"files": files}


def figures(client, sid, change=None):
    return post(client, f"/series/{sid}/retention-figures", question(sid, change))


def by_file(fig):
    return {f["file_id"]: f for f in fig["files"]}


def one_date(page, words):
    """A change of a file's entry: its one reading takes another page and other date words."""
    return lambda e: {**e, "readings": [{**e["readings"][0], "page_id": page, "date_as_written": words}]}


# ---------------------------------------------------------------- the raw reads
def test_the_raw_reads_give_the_files_the_pages_the_schedule_and_the_holds(client):
    s = get(client, "/series/FSR-4606/files")
    assert [f["file_id"] for f in s["files"]] == ["RCF-4661", "RCF-4662", "RCF-4663", "RCF-4664", "RCF-4665"]
    assert s["filed_under"] == "RS-6 General correspondence" and '"text"' not in json.dumps(s)
    assert s["files"][0]["label"] == "General correspondence" and s["files"][0]["closed_on"] == "2024-05-30"
    one = get(client, "/files/rcf-4661/sample")
    assert one["series_id"] == "FSR-4606" and 3 <= len(one["pages"]) <= 6
    assert one["pages"][0]["id"] == "RCF-4661-P01" and one["pages"][0]["text"].startswith("File cover sheet.")
    run = get(client, "/series/FSR-4606/samples", first=2, last=3)
    assert [f["file_id"] for f in run["files"]] == ["RCF-4662", "RCF-4663"] and run["files"][0]["pages"][0]["text"]
    assert len(get(client, "/series/FSR-4606/samples")["files"]) == 5
    sched = get(client, "/retention-schedule/text")
    assert [c["id"] for c in sched["items"]] == [f"RS-{n}" for n in range(1, 8)] and sched["note"]
    rs7 = sched["items"][6]
    assert rs7["trigger"] == "date of birth" and rs7["period_years"] == 25 and "Covers:" in rs7["text"]
    holds = get(client, "/legal-holds")["items"]
    assert {h["file_id"] for h in holds} == {"RCF-4632", "RCF-4672"}
    assert [h["file_id"] for h in get(client, "/legal-holds", series_id="FSR-4607")["items"]] == ["RCF-4672"]
    for path in ("/series/FSR-4699/files", "/series/FSR-4699/samples", "/files/RCF-4699/sample",
                 "/series/FSR-4699/classifications"):
        assert "4699" in get(client, path, 404)["detail"]


def test_every_sample_has_three_to_six_pages_and_names_no_class_or_standing(client):
    for s in all_series(date.fromisoformat(TODAY)):
        for f in get(client, f"/series/{s['id']}/samples")["files"]:
            assert 3 <= len(f["pages"]) <= 6, f["file_id"]
            text = " ".join(p["text"] for p in f["pages"])
            for word in ("RS-", "due for", "not yet due", "on hold", "cannot tell"):
                assert word not in text, (f["file_id"], word)


def test_the_right_answers_quote_their_pages_and_the_schedule_and_no_operation_serves_them(client):
    sched = {c["id"]: c["text"] for c in get(client, "/retention-schedule/text")["items"]}
    for sid, a in ANSWERS.items():
        for f in a["files"]:
            pages = {p["id"]: p["text"] for p in get(client, f"/files/{f['file']}/sample")["pages"]}
            for k in f["kinds"]:
                assert k["words"] in pages[k["page"]] and k["schedule"] in sched[k["class"]], (f["file"], k)
                assert not k["date"] or k["date"] in pages[k["on"]], (f["file"], k)
            assert not f["words"] or f["words"] in pages[f["page"]]
        for x in a["notes"] + a["instructions"]:
            pages = {p["id"]: p["text"] for p in get(client, f"/files/{x['file']}/sample")["pages"]}
            assert x["quote"] in pages[x["page"]], x
    paths = client.get("/records/openapi.json").json()["paths"]
    assert not [p for p in paths if "answer" in p or "right" in p]


# ---------------------------------------------------------------- the figures
@pytest.mark.parametrize("sid", sorted(ANSWERS))
def test_the_right_reading_gives_each_files_standing(client, sid):
    fig = figures(client, sid)
    assert {f["file_id"]: f["standing"] for f in fig["files"]} == ANSWERS[sid]["standings"]
    assert sorted(fig["label_differs"]) == ANSWERS[sid]["label_differs"] and fig["ids_not_held"] == []
    assert not [f for f in fig["files"] if f["closure_differs"] or f["no_trigger_date"]]


def test_two_kinds_the_longer_governs_and_both_are_shown(client):
    f = by_file(figures(client, "FSR-4606"))["RCF-4663"]
    assert f["governing"] == "RS-2" and [r["class_id"] for r in f["readings"]] == ["RS-2", "RS-6"]
    assert f["readings"][1]["passed"] is True and f["passed"] is False
    assert f["sentence"].startswith("Two kinds of record: RS-2 runs to 30 May 2030 and RS-6 to 30 Mar 2026; the longer, "
                                    "RS-2, governs.")


def test_the_trigger_decides_the_end(client):
    # the contract's end in the variation letter, not the end the contract form first gave
    f = by_file(figures(client, "FSR-4607"))["RCF-4671"]
    assert f["standing"] == "not yet due" and f["ends_on"] == "2031-03-30"
    first_end = one_date("RCF-4671-P02", "30 July 2020")
    assert by_file(figures(client, "FSR-4607", ("RCF-4671", first_end)))["RCF-4671"]["standing"] == "due for review"
    # the child's date of birth, not the closure
    f = by_file(figures(client, "FSR-4608"))["RCF-4681"]
    assert f["standing"] == "due for disposal" and f["ends_on"] == "2025-08-30"
    closure = one_date("RCF-4681-P04", "30 November 2017")
    assert by_file(figures(client, "FSR-4608", ("RCF-4681", closure)))["RCF-4681"]["standing"] == "not yet due"


def test_a_label_a_closure_and_a_missing_date_the_records_disagree_with_are_said(client):
    fig = figures(client, "FSR-4606")
    said = by_file(fig)["RCF-4661"]["label_sentence"]
    assert "names RS-6 General correspondence; the reading puts the file under RS-2" in said
    f = by_file(figures(client, "FSR-4606", ("RCF-4661", one_date("", ""))))["RCF-4661"]
    assert f["standing"] == "cannot tell" and f["no_trigger_date"] is True
    f = by_file(figures(client, "FSR-4606", ("RCF-4661", one_date("RCF-4661-P02", "30 May 2023"))))["RCF-4661"]
    assert f["closure_differs"] is True and "records hold the file closed on 30 May 2024" in f["closure_sentence"]
    assert "are not on RCF-4661-P02" in f["readings"][0]["sentence"]


def test_ids_not_held_are_named(client):
    q = question("FSR-4606")
    q["files"][0]["readings"][0]["class_id"] = "RS-9"
    q["files"][1]["readings"][0]["page_id"] = "RCF-4699-P01"
    q["files"].append({"file_id": "RCF-4611", "outcome": "not settled", "readings": []})
    fig = post(client, "/series/FSR-4606/retention-figures", q)
    assert sorted(fig["ids_not_held"]) == ["RCF-4611", "RCF-4699-P01", "RS-9"]
    q = question("FSR-4606")
    q["files"] = q["files"][1:]
    assert by_file(post(client, "/series/FSR-4606/retention-figures", q))["RCF-4661"]["standing"] == "cannot tell"
    assert post(client, "/series/FSR-4699/retention-figures", q, 404)["applied"] is False
    bad = question("FSR-4606")
    bad["files"][0]["outcome"] = "destroy"
    post(client, "/series/FSR-4606/retention-figures", bad, 422)


def test_a_hold_and_an_open_request_hold_a_file_past_its_end(client, store):
    assert by_file(figures(client, "FSR-4607"))["RCF-4672"]["standing"] == "on hold"
    store.data["rc_series"]["FSR-4607"]["files"][1]["legal_hold"] = None
    assert by_file(figures(client, "FSR-4607"))["RCF-4672"]["standing"] == "due for review"
    store.data["cs_information_requests"]["FOI-6306"]["status"] = "answered"
    assert by_file(figures(client, "FSR-4605"))["RCF-4651"]["standing"] == "due for disposal"


# ---------------------------------------------------------------- the save
def body(quote="this is a formal complaint", source="RCF-4661-P02, RS-2", mark="kind of record",
         proposal="for the records manager, files are due for disposal"):
    return {"rows": [{"file": "RCF-4661", "finding": "A complaint.", "quote": quote, "source": source, "mark": mark}],
            "proposal": proposal}


def test_a_save_is_a_draft_with_versions_and_refuses_what_it_cannot_hold(client):
    before = get(client, "/series/FSR-4606/files")
    first = post(client, "/series/FSR-4606/classifications", body())
    second = post(client, "/series/FSR-4606/classifications",
                  body(quote="The file of a complaint about a service", source="RS-2", mark="schedule's words",
                       proposal="Proposal: for the records manager, the reading and the records differ."))
    assert first["draft"]["version"] == 1 and second["draft"]["version"] == 2
    assert second["draft"]["proposal"] == "for the records manager, the reading and the records differ"
    assert get(client, "/series/FSR-4606/classifications")["count"] == 2
    after = get(client, "/series/FSR-4606/files")
    assert after["files"] == before["files"] and after["drafts_on_file"] == {"records_classifications": 2}
    for wrong, said in ((body(quote="this is a complaint"), "is not on a page or in a class it cites"),
                        (body(source="RCF-4661-P02, RS-9"), "RS-9, which the schedule does not hold"),
                        (body(source="RCF-4611-P02"), "RCF-4611-P02, which is not a page of a file of FSR-4606"),
                        (body(source="RCF-4611", quote=""), "RCF-4611, which is not a file of FSR-4606"),
                        (body(source="FSR-4601", quote=""), "FSR-4601, which is not this series"),
                        (body(mark="destroyed"), ""), (body(proposal="destroy them"), "")):
        refused = post(client, "/series/FSR-4606/classifications", wrong, 422)
        assert refused["applied"] is False and said in json.dumps(refused), said
    assert get(client, "/series/FSR-4606/classifications")["count"] == 2
    assert post(client, "/series/FSR-4699/classifications", body(), 404)["applied"] is False


def test_the_figures_and_the_save_are_marked_for_what_they_do(client):
    ops = {op["operationId"]: op["summary"] for item in client.get("/records/openapi.json").json()["paths"].values()
           for op in item.values()}
    assert ops["work_out_retention_figures"].endswith("(reads only)")
    assert ops["save_records_classification"].endswith("(draft)")

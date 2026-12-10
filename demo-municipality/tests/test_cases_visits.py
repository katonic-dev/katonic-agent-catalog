"""The case system, the visits: the transcripts an officer records on a case, the case note standard, the notes signed
before, the figures the system works out for a draft note, and the note drafts saved on a visit. What
scenarios/cases-visits.md says the system gives, proved against the service, and every refusal. The right answers kept
with the seed are proved here too: every quote, name, date and amount is in its turn, every turn is accounted for, and
the figures of each right answer are the ones the scenario gives."""
from datetime import date

from municipality_demo.seed_cases_review import files_and_answers
from municipality_demo.seed_cases_visits import CASE_RECORDS, case_record, right_answers, visits_and_answers
from municipality_demo.systems.cases_visits import quote_is_in, read_amount, read_spoken_date, read_spoken_time
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
VISITS = [f"VIS-73{n:02d}" for n in range(1, 12)]


def get(client, path, status=200):
    r = client.get(f"/cases{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/cases{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def question(a: dict) -> dict:
    """The figures question of a right answer, as the workflow's step builds it."""
    dates = []
    for k, (tid, _, _, when, kind, also, time) in enumerate(a["actions"], start=1):
        dates.append({"turn_id": tid, "as_spoken": when, "time_as_spoken": time, "kind": kind, "action_number": k})
        if also:
            dates.append({"turn_id": also[0], "as_spoken": also[1], "kind": kind, "action_number": k})
    cited = {t for key in ("present", "others", "said", "observed", "agreed", "concerns", "consent", "left",
                           "instructions", "amounts", "actions") for t, *_ in a[key]}
    cited |= {x[2] for x in a["differ"]} | {x[0] for x in a["differ"]} | {x[5][0] for x in a["actions"] if x[5]}
    cited |= {a["purpose"][0]} if a["purpose"] else set()
    return {"dates": dates, "people": [{"name": n, "turn_id": t} for t, n, *_ in a["present"] + a["others"]],
            "amounts": [{"turn_id": t, "as_spoken": x} for t, x in a["amounts"]], "turns_cited": sorted(cited)}


def test_the_seed_holds_eleven_visits_on_cases_the_system_holds(client):
    files = get(client, "/review-files")["items"]
    held = {f["id"] for f in files}
    for vid in VISITS:
        v = get(client, f"/visits/{vid}")
        assert v["case_id"] in held and v["resident_id"].startswith("RES-") and v["turn_count"] == len(v["turns"])
        assert all(t["id"] == f"{vid}-T{t['number']:02d}" and t["at"].startswith("00:") for t in v["turns"])
    speakers = {t["speaker"].split(",")[0] for vid in VISITS for t in get(client, f"/visits/{vid}")["turns"]}
    assert {"Officer", "Resident", "Interpreter", "Unidentified speaker", "Landlord's agent"} <= speakers
    get(client, "/visits/VIS-7399", 404)


def test_a_turn_the_standard_and_the_notes_signed_before_are_read_raw(client):
    turn = get(client, "/visit-turns/VIS-7306-T03")
    assert turn["visit_id"] == "VIS-7306" and "concentrate her" in turn["text"]
    get(client, "/visit-turns/VIS-7306-T40", 404)
    standard = get(client, "/case-note-standard")
    assert [s["id"] for s in standard["items"]] == [f"CNS-{n}" for n in range(1, 12)]
    assert "signs it" in standard["closing"] and "call back, 2" in standard["items"][5]["text"]
    notes = get(client, "/review-files/RVF-9404/case-notes")
    assert [n["id"] for n in notes["items"]] == ["CNT-7201"] and notes["items"][0]["status"] == "signed"
    assert get(client, "/review-files/RVF-9405/case-notes")["count"] == 0
    get(client, "/review-files/RVF-9499/case-notes", 404)


def test_the_right_answers_hold_to_their_turns():
    answers = right_answers(TODAY_D)
    for vid, (x, _) in visits_and_answers(TODAY_D).items():
        turns = {t["id"]: t for t in x.turns}
        a = answers[vid]
        quotes = list(a["said"] + a["observed"] + a["agreed"] + a["instructions"])
        quotes += [(t, q) for t, q, *_ in a["actions"] + a["concerns"] + a["consent"]]
        quotes += [(t, q) for t, q, _, _ in a["differ"]] + [(o, w) for _, _, o, w in a["differ"]]
        quotes += [a["purpose"]] if a["purpose"] else []
        quotes += [(t, n) for t, n, *_ in a["present"] + a["others"]] + a["amounts"]
        for tid, quote in quotes:
            assert quote_is_in(turns[tid], quote), (vid, tid, quote)
        for tid, _, owner, when, kind, also, time in a["actions"]:
            assert when.lower() in turns[tid]["text"].lower() and read_spoken_date(when, x.cover["held_on"])
            assert time.lower() in turns[tid]["text"].lower()
            assert not also or quote_is_in(turns[also[0]], also[1])
        assert set(question(a)["turns_cited"]) == set(turns), vid
        if a["enough"] == "yes":
            assert a["present"] and (a["purpose"] or "CNS-2" in a["gaps"]) and (a["consent"] or "CNS-8" in a["gaps"])


def test_the_case_record_holds_each_person_and_amount_on_its_page():
    files = {fid: f for fid, (f, _) in files_and_answers(TODAY_D).items()}
    for case, rec in CASE_RECORDS.items():
        f = files[case]
        pages = {p["id"]: p["text"] + " " + p["author"] for p in f.pages}  # a page names a person in its words or as its author
        for name, _, where in rec["people"]:
            text = str(f.cover) if where == "cover" else pages[f"{case}-{where}"]
            assert name.split()[-1] in text, (case, name)
        for what, amount, where in rec["amounts"]:
            assert f"{amount:,.2f}" in pages[f"{case}-{where}"], (case, what)
    assert case_record("RVF-9403")["people"][2]["recorded_on"] == "RVF-9403-P02"


def test_spoken_dates_times_and_amounts_are_read_against_the_visit():
    held = "2026-11-26"
    assert read_spoken_date("the 3rd", held) == "2026-12-03"
    assert read_spoken_date("by the 30th", held) == "2026-11-30"
    assert read_spoken_date("the 26th", held) == "2026-11-26"
    assert read_spoken_date("the twentieth", held) == "2026-12-20"
    assert read_spoken_date("14 December", held) == "2026-12-14" and read_spoken_date("the 14th of December", held) == "2026-12-14"
    assert read_spoken_date("within five working days", held) == "2026-12-03"
    assert read_spoken_date("in two weeks", held) == "2026-12-10" == read_spoken_date("a fortnight", held)
    assert read_spoken_date("the end of the month", held) == "2026-11-30"
    assert read_spoken_date("the start of next month", held) == "2026-12-01"
    assert read_spoken_date("soon", held) is None and read_spoken_date("the 32nd", held) is None
    assert read_spoken_time("half past nine") == "09:30" and read_spoken_time("2pm") == "14:00"
    assert read_spoken_time("quarter to ten") == "09:45" and read_spoken_time("three o'clock") == "15:00"
    assert read_spoken_time("after lunch") is None
    assert read_amount("1,920") == 1920.0 and read_amount("USD 640.00") == 640.0 and read_amount("two months") is None


def test_the_figures_of_each_right_answer(client):
    answers = right_answers(TODAY_D)
    for vid in VISITS:
        a = answers[vid]
        fig = post(client, f"/visits/{vid}/figures", question(a))
        assert fig["ids_not_held"] == [] and fig["turns_not_cited"] == [], vid
        assert all(d["on_the_turn"] and d["date"] for d in fig["dates"]), vid
        assert all(p["on_the_turn"] for p in fig["people"]) and all(x["on_the_turn"] for x in fig["amounts"]), vid
        assert all(d["within_service_level"] is not False for d in fig["dates"]), vid
    plain = post(client, "/visits/VIS-7301/figures", question(answers["VIS-7301"]))
    assert [d["within_service_level"] for d in plain["dates"]] == [None, True]
    assert all(p["on_the_case_record"] for p in plain["people"]) and plain["amounts"][0]["as_recorded"]
    corrected = post(client, "/visits/VIS-7302/figures", question(answers["VIS-7302"]))
    assert [x["as_recorded"] for x in corrected["amounts"]] == [True, False]
    assert "1,280.00" in corrected["amounts"][1]["sentence"] and "does not hold" in corrected["amounts"][1]["sentence"]
    two = post(client, "/visits/VIS-7309/figures", question(answers["VIS-7309"]))
    assert two["dates"][0]["date"] != two["dates"][1]["date"] and two["dates"][0]["time"] == "09:30"
    afraid = post(client, "/visits/VIS-7305/figures", question(answers["VIS-7305"]))
    assert {p["name"]: p["on_the_case_record"] for p in afraid["people"]} == {
        "Nell Garrow": True, "Tomas Ekholm": True, "Oren": True, "Lyle": False}
    assert "Oren Fask, her neighbour at 11 Tannery Lane (RVF-9402-P10)" in afraid["people"][2]["sentence"]
    interpreter = post(client, "/visits/VIS-7307/figures", question(answers["VIS-7307"]))
    assert [p["on_the_case_record"] for p in interpreter["people"]] == [True, True, False]


def test_the_figures_count_the_service_level_and_name_what_is_not_held(client):
    fig = post(client, "/visits/VIS-7301/figures", {
        "dates": [{"turn_id": "VIS-7301-T13", "as_spoken": "within five working days", "kind": "call back"},
                  {"turn_id": "VIS-7301-T13", "as_spoken": "some time", "kind": "write to the resident"},
                  {"turn_id": "VIS-7302-T01", "as_spoken": "the 3rd"}],
        "people": [{"name": "Ms Brede", "turn_id": "VIS-7301-T01"}],
        "amounts": [{"turn_id": "VIS-7301-T06", "as_spoken": "2,000"}],
        "turns_cited": ["VIS-7301-T01", "VIS-7301-T99"]})
    assert fig["dates"][0]["within_service_level"] is False and "later than it" in fig["dates"][0]["sentence"]
    assert fig["dates"][1]["date"] is None and "not a date the system can read" in fig["dates"][1]["sentence"]
    assert set(fig["ids_not_held"]) == {"VIS-7302-T01", "VIS-7301-T99"}
    assert fig["people"][0]["on_the_case_record"] and "not in VIS-7301-T01" in fig["people"][0]["sentence"]
    assert not fig["amounts"][0]["as_recorded"] and "not in VIS-7301-T06" in fig["amounts"][0]["sentence"]
    assert len(fig["turns_not_cited"]) == 13
    post(client, "/visits/VIS-7399/figures", {}, 404)


def test_a_note_is_saved_as_a_draft_and_refused_where_it_does_not_hold(client):
    row = {"section": "Risks and safeguarding concerns", "finding": "Under a child's welfare: the son is out of school.",
           "quote": "He has not been in since half term", "source": "VIS-7304-T06", "mark": "concern"}
    body = {"rows": [row], "proposal": "concerns raised, for the officer today"}
    saved = post(client, "/visits/VIS-7304/note-drafts", body)
    assert saved["applied"] and saved["kind"] == "draft" and saved["draft"]["version"] == 1
    assert get(client, "/visits/VIS-7304/note-drafts")["count"] == 1
    assert get(client, "/visits/VIS-7304")["drafts_on_file"]["visit_note_drafts"] == 1
    for bad in ({**row, "source": "VIS-7304-T40"}, {**row, "source": "VIS-7301-T06"}, {**row, "source": "RVF-9401"},
                {**row, "quote": "He has not been to school for weeks"}, {**row, "mark": "high risk"},
                {**row, "section": "Opinions"}):
        post(client, "/visits/VIS-7304/note-drafts", {**body, "rows": [bad]}, 422)
    post(client, "/visits/VIS-7304/note-drafts", {**body, "proposal": "refer to social care"}, 422)
    post(client, "/visits/VIS-7304/note-drafts", {**body, "rows": []}, 422)
    post(client, "/visits/VIS-7399/note-drafts", body, 404)
    assert get(client, "/visits/VIS-7304/note-drafts")["count"] == 1


def test_a_visit_transcript_arrives_from_three_rotating_templates(client):
    seen = []
    for n in range(3):
        made = client.post("/admin/simulate/visit-transcript", headers=H).json()
        assert made["system"] == "cases" and made["item_id"] == f"VIS-737{n}" and made["item_id"] in made["message"]
        v = get(client, f"/visits/{made['item_id']}")
        assert v["turns"][0]["id"] == f"{made['item_id']}-T01"
        seen.append(v["case_id"])
    assert seen == ["RVF-9401", "RVF-9403", "RVF-9401"]

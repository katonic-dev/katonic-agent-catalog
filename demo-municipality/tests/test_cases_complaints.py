"""The case system, the complaints register: a calendar year read as the parts of the yearly report. What
scenarios/cases-complaints.md says the system gives, proved against the service, and every refusal."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/cases{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/cases{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def parts(client, year):
    return {p["part"]: p for p in get(client, f"/complaint-years/{year}")["added_by_the_authority"]["parts"]}


def test_a_whole_year_gives_each_part_against_the_target(client):
    p = parts(client, "2025")
    assert p["The year"]["sentence"].endswith("22 complaints received at stage 1, 3 taken to stage 2.")
    assert p["Stage 1 answers (CH-1)"]["sentence"].startswith("18 of 22") and p["Stage 1 answers (CH-1)"]["standing"] == "below target"
    assert "67%" in p["Stage 2 answers (CH-2)"]["sentence"] and p["Stage 2 answers (CH-2)"]["standing"] == "below target"
    assert "OMB-7301 on CPL-7211, upheld, the remedy complied with" in p["The ombudsman"]["sentence"]
    assert "Records that disagree" not in p


def test_a_count_under_five_is_not_shown_and_five_is(client):
    assert parts(client, "2025")["By service"]["sentence"].startswith("Environment fewer than 5, Streets 6, Waste 13.")
    assert parts(client, "2026")["By service"]["sentence"] == "Environment 5, Waste 6."


def test_the_read_names_no_resident_and_no_officer(client):
    r = get(client, "/complaint-years/2025")
    assert set(r) - {"demo_data"} == {"id", "year", "drafts_on_file", "added_by_the_authority"}
    assert "STF-" not in str(r) and "RES-" not in str(r)


def test_an_answer_before_the_complaint_is_set_apart_and_left_out_of_the_count(client):
    p = parts(client, "2024")
    assert p["Records that disagree"]["sentence"] == ("CPL-7104: the dates entered by hand put the answer on 11 Oct 2024, "
                                                      "before it was received on 14 Oct 2024. Neither date is chosen.")
    assert p["Records that disagree"]["standing"] == "records disagree"
    assert p["Stage 1 answers (CH-1)"]["sentence"].startswith("11 of 11")


def test_no_outcome_is_to_check_and_the_authority_year_is_not_final(client):
    assert parts(client, "2023")["Outcomes"]["standing"] == "to check"
    assert "CPL-7014, CPL-7015" in parts(client, "2023")["Outcomes"]["sentence"]
    year = parts(client, "2026")["The year"]
    assert year["standing"] == "not final" and "the counts to 30 Nov 2026 are not final" in year["sentence"]


def test_a_year_not_held_answers_404(client):
    r = client.get("/cases/complaint-years/2019", headers=H)
    assert r.status_code == 404 and "2019" in r.text and "nothing was saved" in r.text


def test_a_save_is_a_draft_with_versions_and_the_year_is_unchanged(client):
    before = get(client, "/complaint-years/2025")
    body = {"rows": [{"part": "The year", "what_the_records_show": "x", "source": "CH-1", "standing": "on file"}],
            "proposal": "Proposal: for the complaints manager, the report is ready to check before it goes to the committee.",
            "summary": "s", "drafted_by": "test"}
    first = post(client, "/complaint-years/2025/drafts", body)
    second = post(client, "/complaint-years/2025/drafts", body)
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    assert second["draft"]["version"] == 2 and first["draft"]["proposal"] == body["proposal"][10:-1]
    after = get(client, "/complaint-years/2025")
    assert after["drafts_on_file"] == {"report drafts": 2}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_save_with_a_standing_or_proposal_off_the_list_is_refused(client):
    ok = "for the complaints manager, the report is ready to check before it goes to the committee"
    row = {"part": "The year", "what_the_records_show": "x", "source": "-", "standing": "approved"}
    post(client, "/complaint-years/2024/drafts", {"rows": [row], "proposal": ok}, 422)
    row["standing"] = "on file"
    post(client, "/complaint-years/2024/drafts", {"rows": [row], "proposal": "publish the report"}, 422)
    post(client, "/complaint-years/2024/drafts", {"rows": [], "proposal": ok}, 422)
    post(client, "/complaint-years/2019/drafts", {"rows": [row], "proposal": ok}, 404)
    assert get(client, "/complaint-years/2024/drafts")["count"] == 0


def test_the_list_of_a_year_holds_no_words_and_every_complaint(client):
    r = get(client, "/complaint-years/2025/complaints")
    assert len(r["items"]) == 22 and r["services"] == ["Environment", "Streets", "Waste"]
    first = r["items"][0]
    assert "complaint" not in first and "reply" not in first and first["outcome"]
    assert {x["id"] for x in r["items"] if x["lesson_note_held"]} >= {"CPL-7211", "CPL-7214"}
    assert get(client, "/complaint-years/2019/complaints", 404)


def test_the_words_are_read_by_service_in_runs_and_one_by_one(client):
    waste = get(client, "/complaint-years/2025/texts?service=Waste")
    assert waste["year"] == "2025" and all(x["id"].startswith("CPL-72") for x in waste["items"])
    one = get(client, "/complaints/CPL-7203/texts")
    assert one["complaint"].startswith("Please can you deliver a second recycling bin to my house")
    assert get(client, "/complaint-years/2026/texts?service=Streets")["items"] == []
    assert "lesson_note" in get(client, "/complaints/CPL-7211/texts")
    get(client, "/complaints/CPL-9999/texts", 404)


def test_last_years_report_is_read_or_said_not_held(client):
    r = get(client, "/complaint-years/2025/last-year-report")
    assert r["report"]["id"] == "CRP-7190"
    assert get(client, "/complaint-years/2023/last-year-report")["report"] is None


def test_the_system_counts_each_theme_and_names_every_id_it_does_not_hold(client):
    body = {"themes": [{"complaints": ["CPL-7201", "CPL-7204", "CPL-7101"], "last_year": "Missed collections"},
                       {"complaints": ["CPL-7201"], "last_year": ""}]}
    r = post(client, "/complaint-years/2025/theme-figures", body)
    assert r["themes"][0]["count"] == 2 and r["themes"][0]["sentence"].startswith("Theme 1:")
    assert r["ids_not_held"] == ["CPL-7101"] and "CPL-7201" in r["under_more_than_one"]["complaints"]
    assert r["themes"][0]["last_year"]["heading"] == "Missed collections"
    assert r["no_theme"]["count"] == 22 - 2

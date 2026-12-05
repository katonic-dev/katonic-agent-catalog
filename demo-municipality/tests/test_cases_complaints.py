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

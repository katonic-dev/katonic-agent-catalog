"""The case system, the review files: the cover and pages a reviewing officer reads, the figures the system works out for
a file, and the summaries saved on one. What scenarios/cases-review.md says the system gives, proved against the
service, and every refusal. The right answers kept with the seed are proved here too: every quote is on its page, and
the figures give the proposal the scenario says."""
from datetime import date

from municipality_demo.seed_cases_review import right_answers
from municipality_demo.systems.cases_review import quote_is_on, read_page_date
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
FILES = [f"RVF-940{n}" for n in range(1, 7)]
# what the figures give for each file: (counts as received, clock moved, due, working days left, near the deadline)
FIGURES = {
    "RVF-9401": ("2026-11-20", False, "18 Dec 2026", 14, False),
    "RVF-9402": ("2026-11-18", True, "16 Dec 2026", 12, False),
    "RVF-9403": ("2026-11-11", False, "10 Dec 2026", 8, False),
    "RVF-9404": ("2026-11-03", False, "2 Dec 2026", 2, True),
    "RVF-9405": ("2026-11-17", True, "15 Dec 2026", 11, False),
    "RVF-9406": ("2026-11-24", False, "22 Dec 2026", 16, False),
}


def get(client, path, status=200):
    r = client.get(f"/cases{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/cases{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def test_the_seed_holds_six_files_of_fifteen_to_twenty_five_pages(client):
    listed = get(client, "/review-files")
    assert sorted(x["id"] for x in listed["items"]) == FILES
    for fid in FILES:
        cover = get(client, f"/review-files/{fid}")
        assert 15 <= len(cover["pages"]) <= 25
        assert all("text" not in p and "refers_to" not in p for p in cover["pages"])
        assert cover["status"] == "ready for review" and cover["asked_by"]["resident_id"].startswith("RES-")
        kinds = {p["kind"] for p in cover["pages"]}
        assert {"decision letter", "request for review"} <= kinds


def test_a_page_and_a_run_of_pages_give_the_text_and_nothing_worked_out(client):
    page = get(client, "/review-pages/RVF-9403-P10")
    assert page["review_file_id"] == "RVF-9403" and "Sven Corrie" in page["text"]
    assert "refers_to" not in page and "misfiled" not in str(page).lower()
    run = get(client, "/review-files/RVF-9403/pages?first=3&last=5")
    assert [p["number"] for p in run["pages"]] == [3, 4, 5]
    whole = get(client, "/review-files/RVF-9403/pages")
    assert len(whole["pages"]) == whole["page_count"] == 16
    assert get(client, "/review-rules")["count"] == 5
    get(client, "/review-pages/RVF-9499-P01", 404)
    get(client, "/review-files/RVF-9499", 404)


def test_the_right_answers_are_on_their_pages():
    answers = right_answers(TODAY_D)
    from municipality_demo.seed_cases_review import files_and_answers
    for fid, (f, _) in files_and_answers(TODAY_D).items():
        pages = {p["id"]: p for p in f.pages}
        a = answers[fid]
        quotes = [a["asks"], a["decision"]] + [(p, q) for p, _, q in a["events"]]
        quotes += [(p, q) for p, q, *_ in a["points"]] + [(by, w) for _, _, _, by, w in a["points"] if by]
        quotes += [(p, q) for p, q, _, _ in a["disagree"]] + [(o, w) for _, _, o, w in a["disagree"]]
        for key in ("misfiled", "missing", "vulnerable", "danger", "instructions"):
            quotes += a[key]
        for pid, quote in quotes:
            assert quote_is_on(pages[pid], quote), (fid, pid, quote)
        for pid, when, _ in a["events"]:
            assert when in pages[pid]["text"] and read_page_date(when, pages[pid]["dated"]), (fid, pid, when)
        used = {x[0] for x in quotes} | {o for _, _, o, _ in a["disagree"]}
        assert used | set(a["nothing"]) == set(pages), fid


def test_the_figures_give_the_deadline_the_gaps_and_the_flag(client):
    answers = right_answers(TODAY_D)
    for fid, (counted, moved, due, left, near) in FIGURES.items():
        a = answers[fid]
        events = [{"page_id": p, "date_as_written": d} for p, d, _ in a["events"]]
        fig = post(client, f"/review-files/{fid}/figures", {"events": events, "resident_id": a["resident"]})
        assert (fig["counts_as_received"], fig["clock_moved"], fig["due_written_out"], fig["working_days_left"],
                fig["overdue_or_due_within_two_working_days"]) == (counted, moved, due, left, near), fid
        assert fig["ids_not_held"] == [] and all(e["on_the_page"] and e["date"] for e in fig["events"])
        dates = [fig["events"][n - 1]["date"] for n in fig["events_in_order"]]
        assert dates == sorted(dates)
        assert bool(fig["gaps"]) == bool(a["missing"]), fid
        assert fig["resident"]["vulnerability_flag"] == a["flagged"], fid


def test_the_figures_read_dates_as_written_and_name_what_is_not_held(client):
    fig = post(client, "/review-files/RVF-9402/figures", {"events": [
        {"page_id": "RVF-9402-P05", "date_as_written": "23 October"},
        {"page_id": "RVF-9402-P02", "date_as_written": "no date here"},
        {"page_id": "RVF-9401-P02", "date_as_written": "2 Oct 2026"}], "resident_id": "RES-9999"})
    assert fig["events"][0]["date"] == "2026-10-23"
    assert fig["events"][1]["date"] is None and "not a date the system can read" in fig["events"][1]["sentence"]
    assert fig["events_in_order"][-1] == 2
    assert set(fig["ids_not_held"]) == {"RVF-9401-P02", "RES-9999"}
    gaps = post(client, "/review-files/RVF-9403/figures", {"events": []})["gaps"]
    assert len(gaps) == 1 and {"RVF-9403-P01", "RVF-9403-P08"} <= set(gaps[0]["referred_to_by"])
    post(client, "/review-files/RVF-9499/figures", {"events": []}, 404)


def test_a_summary_is_saved_as_a_draft_and_refused_where_it_does_not_hold(client):
    row = {"section": "Looks misfiled", "finding": "The page is about another person.",
           "quote": "Mr Sven Corrie, 4 Kiln Terrace", "source": "RVF-9403-P10", "mark": "looks misfiled"}
    body = {"rows": [row], "proposal": "back to the records team, a page misfiled or not held"}
    saved = post(client, "/review-files/RVF-9403/summaries", body)
    assert saved["applied"] and saved["kind"] == "draft" and saved["draft"]["version"] == 1
    assert get(client, "/review-files/RVF-9403/summaries")["count"] == 1
    assert get(client, "/review-files/RVF-9403")["drafts_on_file"]["review_file_summaries"] == 1
    for bad in ({**row, "source": "RVF-9403-P40"}, {**row, "source": "RVF-9401-P02"},
                {**row, "quote": "Mr Sven Corrie rang to complain"}, {**row, "mark": "proven"}):
        post(client, "/review-files/RVF-9403/summaries", {**body, "rows": [bad]}, 422)
    post(client, "/review-files/RVF-9403/summaries", {**body, "proposal": "uphold the review"}, 422)
    assert get(client, "/review-files/RVF-9403/summaries")["count"] == 1


def test_a_file_ready_for_review_arrives(client):
    before = get(client, "/review-files")["count"]
    made = client.post("/admin/simulate/review-file-ready", headers=H).json()
    assert made["item_id"].startswith("RVF-94") and made["item_id"] in made["message"]
    assert get(client, "/review-files")["count"] == before + 1
    assert len(get(client, f"/review-files/{made['item_id']}")["pages"]) >= 15

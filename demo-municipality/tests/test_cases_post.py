"""The case system, the post: the items the post room scans and the shared mailboxes receive, the kinds of paper, the
urgency rules, the search of the cases of every system, the figures the system works out for an item, and the triages
saved on an item. What scenarios/cases-post.md says the system gives, proved against the service, and every refusal. The
right answers kept with the seed are proved here too: every quote is in its item, and the cases and dates they name give
the figures the scenario says."""
from datetime import date

from municipality_demo.seed import build_all
from municipality_demo.seed_cases_post import KIND_NAMES, right_answers
from municipality_demo.systems.cases_post import quote_is_in, read_date
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
ITEMS = [f"PST-73{n:02d}" for n in range(1, 20)]
# what the figures give for each right answer: the urgency rules met, and each case with whether it is open
FIGURES = {
    "PST-7301": ([], [("HAA-7123", True)]), "PST-7302": ([], [("HAA-7101", True)]),
    "PST-7303": ([], [("HAA-7121", True)]), "PST-7304": ([], [("FOI-6306", True)]),
    "PST-7305": ([], [("HAA-7102", True)]), "PST-7306": ([], [("HAA-7122", True), ("HRA-4301", True)]),
    "PST-7307": (["UR-1", "UR-3"], [("PCN-4253", True)]), "PST-7308": (["UR-2"], [("HAA-7103", True)]),
    "PST-7309": ([], [("REQ-6105", True)]), "PST-7310": ([], [("REQ-6113", True)]),
    "PST-7311": ([], [("HAA-7110", False)]), "PST-7312": ([], []), "PST-7313": ([], []), "PST-7314": ([], []),
    "PST-7315": ([], [("PCN-4256", True)]), "PST-7316": ([], [("HRA-4302", True)]), "PST-7317": ([], [("BPA-5302", True)]),
    "PST-7318": ([], [("PCN-4252", True)]), "PST-7319": ([], []),
}


def get(client, path, params=None, status=200):
    r = client.get(f"/cases{path}", params=params, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/cases{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def question(a):
    return {"kind": a["kind"], "case_ids": [c for c, _, _ in a["cases"]],
            "dates": [{"words": w, "what": what} for w, what, _ in a["dates"]],
            "resident_ids": [i for i in (a["not_told_apart"] or ([], ""))[0] if i.startswith("RES-")]}


def triage(rows=None, proposal="for the case's team, the item with its case"):
    return {"rows": rows or [{"mark": "kind of paper", "finding": "Payslips sent for an application.",
                              "quote": "Please find enclosed my last three payslips", "source": "PST-7301, HAA-7123"}],
            "proposal": proposal, "summary": "s", "drafted_by": "test"}


# ------------------------------------------------------------------ the items as received
def test_the_post_holds_nineteen_unsorted_items_with_nothing_read_into_them(client):
    listed = get(client, "/post-items")
    assert [p["id"] for p in listed["items"]] == ITEMS
    for p in listed["items"]:
        assert p["status"] == "unsorted" and p["drafts_on_file"] == {"post_triages": 0}
        assert not {"kind", "case_id", "resident_id", "urgent", "post_triage_drafts"} & set(p)
        assert 3 <= p["text"].count(". ") + 1 <= 12, p["id"]
    assert {p["arrived_by"] for p in listed["items"]} == {"letter", "email", "hand delivered"}


def test_the_list_filters_by_words_and_an_item_not_held_answers_404(client):
    assert [p["id"] for p in get(client, "/post-items", {"q": "Okafor"})["items"]] == ["PST-7319"]
    none = get(client, "/post-items", {"q": "zeppelin"})
    assert none["items"] == [] and "holds no post item" in none["sentence"]
    p = get(client, "/post-items/PST-7302")
    assert p["reference_as_written"] == "HAA-7110" and p["mailbox"] == "the benefits mailbox"
    r = client.get("/cases/post-items/PST-7399", headers=H)
    assert r.status_code == 404 and "PST-7399" in r.text


def test_the_kinds_and_the_urgency_rules_are_served_as_written(client):
    kinds = get(client, "/post-kinds")["items"]
    assert [k["kind"] for k in kinds] == list(KIND_NAMES) and len(kinds) == 13
    assert {k["id"]: k["team"] for k in kinds}["PK-9"] == "Legal services"
    rules = get(client, "/post-urgency-rules")
    assert [(r["id"], r["date_kind"], r["most_working_days"]) for r in rules["items"]] == [
        ("UR-1", "hearing", 10), ("UR-2", "loss of home or heating", 10), ("UR-3", "deadline", 5)]
    assert rules["date_kinds"] == ["hearing", "loss of home or heating", "deadline", "other"]
    assert rules["day_of_check_written_out"] == "30 Nov 2026"


# ------------------------------------------------------------------ the search of the authority's cases
def ids(found):
    return [c["case_id"] for c in found["items"]]


def test_the_search_reads_every_system_and_gives_the_header_and_no_more(client):
    every = get(client, "/authority-cases")["items"]
    assert {c["system"] for c in every} == {"benefits", "housing", "licensing", "parking", "cases"}
    assert all(set(c) == {"case_id", "system", "kind", "party_name", "party_address", "status"} for c in every)
    assert ids(get(client, "/authority-cases", {"reference": "hra 4301"})) == ["HRA-4301"]


def test_a_reference_with_a_slip_finds_another_case_and_the_name_finds_the_right_one(client):
    wrong = get(client, "/authority-cases", {"reference": "HAA-7110"})["items"]
    assert [(c["case_id"], c["party_name"], c["status"]) for c in wrong] == [("HAA-7110", "Mira Castell", "decided")]
    assert ids(get(client, "/authority-cases", {"name": "Velt"})) == ["HAA-7101"]


def test_a_near_spelling_finds_nothing_by_name_and_the_address_settles_it(client):
    assert ids(get(client, "/authority-cases", {"name": "Dunning"})) == []
    assert ids(get(client, "/authority-cases", {"address": "15 Cooper's Row"})) == ["FOI-6306"]


def test_two_cases_of_one_person_and_two_cases_at_one_address_are_both_listed(client):
    assert ids(get(client, "/authority-cases", {"name": "Okafor"})) == ["HRA-4304", "LAP-5112"]
    assert ids(get(client, "/authority-cases", {"name": "Lune", "address": "6 Tannery Yard"})) == ["HAA-7121", "HRA-4326", "REQ-6106"]
    assert ids(get(client, "/authority-cases", {"address": "43 Ferry Row", "name": "Croft"})) == ["HRA-4321", "REQ-6105"]
    none = get(client, "/authority-cases", {"name": "Pellmoor"})
    assert none["items"] == [] and "holds no case that matches" in none["sentence"]


def test_a_case_header_and_a_business_read_as_recorded(client):
    c = get(client, "/authority-cases/BPA-5302")
    assert c["party_id"] == "RES-3141" and c["party_address"] == "11 Heron Close" and c["status"] == "awaiting review"
    assert client.get("/cases/authority-cases/HAA-7199", headers=H).status_code == 404
    b = get(client, "/businesses/BUS-2146")
    assert b["owner"]["resident_id"] == "RES-3146" and b["premises_address"] == "4 Marsh Road"
    assert client.get("/cases/businesses/BUS-2999", headers=H).status_code == 404


# ------------------------------------------------------------------ the figures
def test_the_right_answer_of_every_item_has_its_quotes_in_the_item_and_gives_the_figures():
    data = build_all(TODAY_D)
    answers = right_answers(TODAY_D)
    assert sorted(answers) == ITEMS
    for pid, a in answers.items():
        p = data["cs_post_items"][pid]
        quotes = [a["kind_quote"]] + [q for _, _, q in a["cases"]] + [q for *_, q in a["dates"]] + [w for w, _, _ in a["dates"]]
        quotes += a["urgent_words"] + a["vulnerable_words"] + a["enclosures"] + a["instruction"]
        quotes += [x[1] for x in (a["reference_differs"], a["not_told_apart"]) if x]
        quotes += [a["another_body"]] if a["another_body"] else []
        assert [q for q in quotes if not quote_is_in(p, q)] == [], pid
        assert a["kind"] in KIND_NAMES


def test_each_right_answer_gives_the_urgency_rules_and_the_open_cases_of_the_scenario(client):
    for pid, a in right_answers(TODAY_D).items():
        f = post(client, f"/post-items/{pid}/figures", question(a))
        met, cases = FIGURES[pid]
        assert f["urgency_rules_met"] == met, pid
        assert [(c["case_id"], c["open"]) for c in f["cases"]] == cases, pid
        assert f["ids_not_held"] == [] and f["kind"]["held"] and all(x["in_item"] for x in f["dates"]), pid
        flagged = sorted(r["resident_id"] for r in f["residents"] if r["vulnerability_flag"])
        assert flagged == sorted(a["flagged"]), pid


def test_the_hearing_is_eight_working_days_off_and_the_solicitors_date_ten(client):
    a = right_answers(TODAY_D)
    f = post(client, "/post-items/PST-7307/figures", question(a["PST-7307"]))
    assert [(x["written_out"], x["working_days_from_check"], x["rule_met"]) for x in f["dates"]] == [
        ("10 Dec 2026", 8, "UR-1"), ("3 Dec 2026", 3, "UR-3")]
    f = post(client, "/post-items/PST-7316/figures", question(a["PST-7316"]))
    assert [(x["written_out"], x["working_days_from_check"], x["rule_met"]) for x in f["dates"]] == [("14 Dec 2026", 10, None)]
    assert "meets no urgency rule" in f["dates"][0]["sentence"]


def test_a_date_is_read_as_written_and_a_date_past_or_of_another_kind_meets_no_rule(client):
    assert read_date("10th of December", TODAY_D) == date(2026, 12, 10)
    assert read_date("3 Jan", TODAY_D) == date(2027, 1, 3)
    assert read_date("10/12/2026", TODAY_D) == date(2026, 12, 10)
    assert read_date("in June", TODAY_D) is None
    f = post(client, "/post-items/PST-7307/figures", {"kind": "court or tribunal paper", "case_ids": ["PCN-4253"],
                                                      "dates": [{"words": "10 December 2026", "what": "other"},
                                                                {"words": "27 November 2026", "what": "hearing"},
                                                                {"words": "sometime soon", "what": "deadline"}]})
    assert [x["rule_met"] for x in f["dates"]] == [None, None, None] and f["urgency_rules_met"] == []
    assert f["dates"][1]["working_days_from_check"] == -1 and f["dates"][2]["read_as"] is None
    assert f["dates"][1]["in_item"] is False


def test_the_figures_name_an_id_not_held_and_a_kind_off_the_list(client):
    f = post(client, "/post-items/PST-7301/figures", {"kind": "begging letter", "case_ids": ["HAA-7199"],
                                                      "resident_ids": ["RES-3999"]})
    assert f["ids_not_held"] == ["HAA-7199", "RES-3999"] and f["kind"]["held"] is False
    assert client.post("/cases/post-items/PST-7399/figures", headers=H, json={}).status_code == 404


def test_a_reply_to_a_decided_case_is_not_open_and_each_case_has_its_team(client):
    f = post(client, "/post-items/PST-7311/figures", {"kind": "reply to a question from an officer", "case_ids": ["HAA-7110"]})
    assert f["cases"][0]["open"] is False and f["cases"][0]["status"] == "decided"
    f = post(client, "/post-items/PST-7318/figures", {"kind": "payment or cheque", "case_ids": ["PCN-4252"]})
    assert f["kind"]["team"] == "Income team" and f["cases"][0]["team"] == "Parking appeals team"
    assert "The kind is taken by Income team" in f["cases"][0]["sentence"]


# ------------------------------------------------------------------ the save
def test_a_save_is_a_draft_that_changes_nothing_else(client):
    before = get(client, "/post-items/PST-7301")
    saved = post(client, "/post-items/PST-7301/triages", triage())
    assert saved["applied"] is True and saved["draft"]["version"] == 1 and saved["kind"] == "draft"
    after = get(client, "/post-items/PST-7301")
    assert after["drafts_on_file"] == {"post_triages": 1}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    listed = get(client, "/post-items/PST-7301/triages")
    assert listed["count"] == 1 and listed["items"][0]["proposal"] == "for the case's team, the item with its case"
    assert get(client, "/post-items/PST-7302/triages")["items"] == []


def test_a_save_refuses_an_id_not_held_a_quote_not_in_the_item_and_a_mark_off_the_list(client):
    row = {"mark": "case matched", "finding": "f", "quote": "", "source": "HAA-7199"}
    assert "does not hold" in post(client, "/post-items/PST-7301/triages", triage([row]), 422)["detail"]
    row = {"mark": "kind of paper", "finding": "f", "quote": "I enclose a cheque for a million", "source": "-"}
    assert "is not in PST-7301" in post(client, "/post-items/PST-7301/triages", triage([row]), 422)["detail"]
    row = {"mark": "paid in full", "finding": "f", "quote": "", "source": "-"}
    post(client, "/post-items/PST-7301/triages", triage([row]), 422)
    post(client, "/post-items/PST-7301/triages", triage(proposal="file as paid"), 422)
    assert get(client, "/post-items/PST-7301/triages")["items"] == []
    assert client.post("/cases/post-items/PST-7399/triages", headers=H, json=triage()).status_code == 404


def test_an_item_arrives_by_the_event(client):
    made = client.post("/admin/simulate/post-item", headers=H).json()
    assert made["item_id"] == "PST-7370" and made["system"] == "cases" and "Triage post item PST-7370." in made["message"]
    p = get(client, "/post-items/PST-7370")
    assert p["status"] == "unsorted" and p["reference_as_written"] == "HAA-7125"

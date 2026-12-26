"""The council system: agenda items and the council paper rules. Every right answer of scenarios/council.md for the papers
proved against the service, and every refusal."""
from municipality_demo.systems.council import publish_by
from conftest import H

RULES = [f"CP-{n}" for n in range(1, 8)]
ITEMS = ["AGI-4101", "AGI-4102", "AGI-4103", "AGI-4104", "AGI-4105"]
ALL_ITEMS = ITEMS + ["AGI-4106", "AGI-4107", "AGI-4108", "AGI-4109", "AGI-4110"]


def get(client, path, status=200):
    r = client.get(f"/council{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/council{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def measures(client, iid):
    return {m["rule"]: m for m in get(client, f"/agenda-items/{iid}/paper-check")["added_by_the_authority"]["rule_measures"]}


def standings(client, iid):
    return {r: m["standing"] for r, m in measures(client, iid).items()}


def paper(mark="met", proposal="for the committee clerk, the paper is ready to publish"):
    return {"sections": [{"section": "Purpose", "what_the_paper_says": "To ask.", "source": "AGI-4101", "mark": mark}],
            "proposal": proposal}


def test_the_rules_and_the_committees(client):
    b = get(client, "/paper-rules")
    assert [r["id"] for r in b["items"]] == RULES
    full = next(c for c in b["committees"] if c["name"] == "Full Council")
    assert "set a fee or charge" in full["may_decide"]


def test_the_list_the_plain_read_and_not_held(client):
    assert [r["id"] for r in get(client, "/agenda-items")["items"]] == ALL_ITEMS
    assert [r["id"] for r in get(client, "/agenda-items?q=youth zebra")["items"]] == ["AGI-4103"]
    assert get(client, "/agenda-items?q=zebra")["items"] == []
    a = get(client, "/agenda-items/agi-4105")
    assert a["meeting_date"] is None and "added_by_the_authority" not in a and a["drafts_on_file"] == {"council_papers": 0}
    for path in ("/agenda-items/AGI-4199", "/agenda-items/AGI-4199/paper-check", "/agenda-items/AGI-4199/papers"):
        b = get(client, path, 404)
        assert "AGI-4199" in b["detail"] and b["applied"] is False
    assert post(client, "/agenda-items/AGI-4199/papers", paper(), 404)["applied"] is False


def test_agi_4101_ready_to_publish(client):
    m = measures(client, "AGI-4101")
    assert standings(client, "AGI-4101") == {**{r: "met" for r in RULES}, "CP-5": "does not apply", "CP-6": "does not apply"}
    assert m["CP-7"]["sentence"] == ("The meeting is on 17 Dec 2026; the paper must be published by 9 Dec 2026, leaving 5 "
                                     "clear working days.")
    assert m["CP-5"]["sentence"] == "Not a key decision: it spends USD 240,000.00, under USD 500,000.00."


def test_agi_4102_a_decision_reserved_to_full_council(client):
    assert standings(client, "AGI-4102")["CP-1"] == "not met"
    assert measures(client, "AGI-4102")["CP-1"]["sentence"] == (
        "Decision 1 is to set a fee or charge, which is reserved to Full Council: the Transport Committee may not take it.")


def test_agi_4103_missing_parts(client):
    s = standings(client, "AGI-4103")
    assert s["CP-2"] == s["CP-4"] == "missing" and "not met" not in s.values()
    added = get(client, "/agenda-items/AGI-4103/paper-check")["added_by_the_authority"]
    assert added["for_the_report_author"] == [
        "the name of the finance officer who signed the financial implications off",
        "an equality impact assessment, or a screening that finds no assessment is needed"]


def test_agi_4104_the_forward_plan_and_the_exempt_paragraph(client):
    m = measures(client, "AGI-4104")
    assert m["CP-5"]["standing"] == "not met" and m["CP-5"]["facts"]["days"] == 21
    assert m["CP-6"]["standing"] == "met" and "paragraph 3" in m["CP-6"]["sentence"]
    assert "published by 2 Dec 2026" in m["CP-7"]["sentence"]


def test_agi_4105_no_meeting_date_cannot_tell(client):
    m = measures(client, "AGI-4105")
    assert m["CP-7"]["standing"] == "cannot tell"
    assert get(client, "/agenda-items/AGI-4105/paper-check")["added_by_the_authority"]["meeting_written_out"] == "no date set"


def test_five_clear_working_days_skip_the_weekend():
    assert publish_by("2026-12-17") == "2026-12-09" and publish_by("2026-12-10") == "2026-12-02"


def test_a_save_is_a_draft_with_versions_and_refuses_a_wrong_word(client):
    first = post(client, "/agenda-items/AGI-4101/papers", paper())
    second = post(client, "/agenda-items/AGI-4101/papers", {**paper(), "proposal": "Proposal: back to the report author for what is missing."})
    assert first["draft"]["version"] == 1 and second["draft"]["version"] == 2
    assert second["draft"]["proposal"] == "back to the report author for what is missing"
    assert get(client, "/agenda-items/AGI-4101")["status"] == "in preparation"
    assert get(client, "/agenda-items/AGI-4101/papers")["count"] == 2
    assert post(client, "/agenda-items/AGI-4101/papers", paper(mark="approved"), 422)["applied"] is False
    assert post(client, "/agenda-items/AGI-4101/papers", paper(proposal="publish it"), 422)["applied"] is False
    assert post(client, "/agenda-items/AGI-4101/papers", {"sections": [], "proposal": "back to the report author for what is missing"}, 422)


# ---- public consultations

def summary(proposal="for the engagement lead, the summary is ready to report"):
    return {"rows": [{"theme": "T1 Longer evening opening", "count": 3, "responses": "CSR-4411", "example": "-"}],
            "proposal": proposal}


def for_summary(client, cid):
    return get(client, f"/consultations/{cid}/for-summary")["added_by_the_authority"]


def test_the_consultations_and_not_held(client):
    items = get(client, "/consultations")["items"]
    assert [c["id"] for c in items] == ["CST-4401", "CST-4402", "CST-4403", "CST-4404", "CST-4405", "CST-4406"]
    assert items[1]["responses_received"] == 6 and "responses" not in items[1]
    c = get(client, "/consultations/cst-4401")
    assert len(c["responses"]) == 5 and c["drafts_on_file"] == {"consultation_summaries": 0}
    for path in ("/consultations/CST-4499", "/consultations/CST-4499/for-summary", "/consultations/CST-4499/summaries"):
        b = get(client, path, 404)
        assert "CST-4499" in b["detail"] and b["applied"] is False
    assert post(client, "/consultations/CST-4499/summaries", summary(), 404)["applied"] is False


def test_cst_4401_closed_and_every_response_counts(client):
    a = for_summary(client, "CST-4401")
    assert a["is_open"] is False and a["state_sentence"] == "The consultation closed on 20 Nov 2026: 5 responses count."
    assert len(a["counted_responses"]) == 5 and a["late_responses"] == []


def test_cst_4402_late_responses_are_not_counted(client):
    a = for_summary(client, "CST-4402")
    assert [r["id"] for r in a["counted_responses"]] == ["CSR-4421", "CSR-4422", "CSR-4423", "CSR-4424"]
    assert [(r["id"], r["days_after_the_close"]) for r in a["late_responses"]] == [("CSR-4425", 2), ("CSR-4426", 1)]


def test_cst_4403_still_open(client):
    a = for_summary(client, "CST-4403")
    assert a["is_open"] is True and "the counts are not final" in a["state_sentence"]


def test_a_summary_is_a_draft_with_versions_and_refuses_a_wrong_word(client):
    first = post(client, "/consultations/CST-4401/summaries", summary())
    second = post(client, "/consultations/CST-4401/summaries",
                  summary("Proposal: for the engagement lead, responses fit no theme on the list."))
    assert first["draft"]["version"] == 1 and second["draft"]["version"] == 2
    assert second["draft"]["proposal"] == "for the engagement lead, responses fit no theme on the list"
    assert get(client, "/consultations/CST-4401/summaries")["count"] == 2
    assert post(client, "/consultations/CST-4401/summaries", summary("publish it"), 422)["applied"] is False
    bad = summary()
    bad["rows"][0]["count"] = -1
    assert post(client, "/consultations/CST-4401/summaries", bad, 422)["applied"] is False


def test_a_response_given_twice_is_counted_once(client):
    ids = [f"CSR-441{n}" for n in range(1, 6)]
    question = {"responses": [{"response_id": i, "themes": ["T1"]} for i in ids], "campaigns": [{"responses": [ids[0], ids[0]]}]}
    r = client.post("/council/consultations/CST-4401/figures", headers=H, json=question).json()
    assert r["campaigns"][0]["count"] == 1 and r["campaigns"][0]["responses"] == ids[:1]
    assert r["campaigns"][0]["sentence"].startswith("Campaign 1: 1 response carries one text")
    alone = client.post("/council/consultations/CST-4401/figures", headers=H, json={**question, "campaigns": []}).json()
    assert r["counted_once"] == alone["counted_once"]


def test_a_response_that_stands_in_two_campaigns_is_counted_once_and_none_drops_out(client):
    ids = [f"CSR-441{n}" for n in range(1, 6)]
    a, b, c, d, _ = ids
    for given, kept in (([[a, b], [b, c]], [[a, b], [c]]), ([[a, b], [c, b]], [[a, b], [c]]), ([[a, b], [b, a]], [[a, b]]),
                        ([[b, c], [a, b]], [[b, c], [a]]), ([[a, b], [b, c], [c, d]], [[a, b], [c], [d]])):
        r = client.post("/council/consultations/CST-4401/figures", headers=H, json={
            "responses": [{"response_id": i, "themes": ["T1"]} for i in ids], "campaigns": [{"responses": g} for g in given]}).json()
        assert [g["responses"] for g in r["campaigns"]] == kept
        alone = [i for i in ids if not any(i in g for g in kept)]
        assert r["counted"] == 5 and r["counted_once"] == len(kept) + len(alone) == r["themes"][0]["count"]
        assert sum(g["count"] for g in r["campaigns"]) + len(alone) == 5
        assert r["in_two_campaigns"][0]["sentence"].endswith("it is counted in campaign 1 only.")

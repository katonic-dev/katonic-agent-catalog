"""The council system: agenda items and the council paper rules. Every right answer of scenarios/council.md for the papers
proved against the service, and every refusal."""
from municipality_demo.systems.council import publish_by
from conftest import H

RULES = [f"CP-{n}" for n in range(1, 8)]
ITEMS = ["AGI-4101", "AGI-4102", "AGI-4103", "AGI-4104", "AGI-4105"]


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
    assert [r["id"] for r in get(client, "/agenda-items")["items"]] == ITEMS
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

"""People, salary proposals: every right answer of Salary Benchmark Check on scenarios/people-benchmark.md proved against
the service, the rules that must not fire and the drafts."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/people{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/people{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def test_each_proposal_gives_its_marks_and_proposal(client):
    want = {
        "SBP-5501": (["met", "does not apply", "met", "does not apply"], "for the reward manager, inside the band"),
        "SBP-5502": (["met", "does not apply", "out of band", "does not apply"], "for the reward manager, an out-of-band salary to decide"),
        "SBP-5503": (["met", "met", "met", "met"], "for the reward manager, inside the band"),
        "SBP-5504": (["cannot tell", "does not apply", "cannot tell", "met"], "for the reward manager, the band cannot be told"),
        "SBP-5505": (["met", "does not apply", "met", "disagree"], "for the reward manager, the records disagree"),
    }
    for pid, (standings, proposal) in want.items():
        a = get(client, f"/salary-proposals/{pid}/benchmark")["added_by_the_company"]
        assert [m["rule"] for m in a["rule_measures"]] == ["SB-1", "SB-2", "SB-3", "SB-4"]
        assert [m["standing"] for m in a["rule_measures"]] == standings, pid
        assert a["proposal_the_rules_give"] == proposal, pid


def test_the_band_the_equivalent_and_the_edges(client):
    a = get(client, "/salary-proposals/SBP-5501/benchmark")["added_by_the_company"]["rule_measures"]
    assert a[0]["facts"]["band_minimum"] == 37800.0 and a[0]["facts"]["band_maximum"] == 52500.0
    assert a[2]["facts"]["position_in_band_percent"] == 100.0  # exactly at the top is inside
    b = get(client, "/salary-proposals/SBP-5502/benchmark")["added_by_the_company"]["rule_measures"]
    assert b[2]["facts"]["over_by"] == 2100.0
    c = get(client, "/salary-proposals/SBP-5503/benchmark")["added_by_the_company"]["rule_measures"]
    assert c[1]["facts"]["full_time_equivalent"] == 22000.0 and c[2]["standing"] == "met"


def test_the_grade_against_the_register(client):
    e = get(client, "/salary-proposals/SBP-5505/benchmark")["added_by_the_company"]["rule_measures"][3]
    assert e["facts"] == {"grade_on_the_register": "G4", "grade_proposed": "G6"}
    assert "Salary proposal SBP-5501: a new hire, installation engineer" in \
        get(client, "/salary-proposals/SBP-5501/benchmark")["added_by_the_company"]["case_sentence"]


def test_a_proposal_not_held(client):
    assert "SBP-5599" in get(client, "/salary-proposals/SBP-5599/benchmark", 404)["detail"]


def test_a_draft_is_saved_with_a_version(client):
    body = {"rows": [{"check": "SB-3 against the band", "what_the_records_show": "x", "source": "the band", "mark": "out of band"}],
            "proposal": "Proposal: for the reward manager, an out-of-band salary to decide.", "drafted_by": "a test"}
    first = post(client, "/salary-proposals/SBP-5502/benchmarks", body)
    assert first["applied"] is True and first["draft"]["version"] == 1
    assert post(client, "/salary-proposals/SBP-5502/benchmarks", body)["draft"]["version"] == 2
    assert get(client, "/salary-proposals/SBP-5502/benchmarks")["count"] == 2
    assert get(client, "/salary-proposals/SBP-5502/benchmark")["salary_proposed"] == 61000.0
    post(client, "/salary-proposals/SBP-5502/benchmarks", {**body, "proposal": "approve"}, 422)
    post(client, "/salary-proposals/SBP-5599/benchmarks", body, 404)

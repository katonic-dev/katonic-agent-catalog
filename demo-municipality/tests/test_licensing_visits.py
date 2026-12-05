"""The licensing system, part 6: pre-inspection briefs of inspections booked at premises. Every right answer of
scenarios/licensing-visits.md proved against the service, and every refusal."""
from datetime import date

from municipality_demo.seed import build_all
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)


def get(client, path, status=200):
    r = client.get(f"/licensing{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/licensing{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def parts(client, bid):
    return {p["part"]: p for p in get(client, f"/inspection-bookings/{bid}")["added_by_the_authority"]["parts"]}


def test_findings_left_open_with_one_repeat_and_one_put_right(client):
    p = parts(client, "INB-5701")
    f = p["Findings to check again"]
    assert f["standing"] == "to check again" and f["source"] == "INR-5401"
    assert "FND-5501 (IS-3, major)" in f["sentence"] and "a repeat of FND-5580" in f["sentence"]
    assert "FND-5504 (no standard item)" in f["sentence"] and "not listed: FND-5505" in f["sentence"]
    assert p["Violation reports open here"]["source"] == "ENF-5605"


def test_a_passed_last_inspection_leaves_nothing_to_check(client):
    p = parts(client, "INB-5702")
    assert p["The last inspection of this kind"]["source"] == "INR-5460"
    assert p["Findings to check again"]["standing"] == "nothing held"
    assert p["Violation reports open here"]["standing"] == "nothing held"


def test_a_finding_one_day_before_the_window_is_no_repeat(client):
    f = parts(client, "INB-5703")["Findings to check again"]["sentence"]
    assert "Emergency lighting out on the stair, a repeat of FND-5591" in f
    assert "FND-5592" not in f and "counts from 27 Nov 2024" in f


def test_a_condition_outstanding_on_a_licence_at_the_premises(client):
    lic = parts(client, "INB-5703")["Licences held here"]
    assert lic["source"] == "LIC-5201, LIC-5213" and "(outstanding, FND-5511 of INR-5402)" in lic["sentence"]


def test_records_that_disagree_on_the_business(client):
    p = parts(client, "INB-5704")
    assert p["The premises and the business"]["standing"] == "records disagree"
    assert "BUS-2136 Rope Walk Tailors" in p["The premises and the business"]["sentence"]


def test_premises_with_no_licence_and_no_inspection(client):
    p = parts(client, "INB-5705")
    assert p["Licences held here"]["standing"] == p["The last inspection of this kind"]["standing"] == "nothing held"
    assert p["Violation reports open here"]["source"] == "ENF-5601"


def test_an_id_the_system_does_not_hold(client):
    r = client.get("/licensing/inspection-bookings/INB-5799", headers=H)
    assert r.status_code == 404 and "INB-5799" in r.text and "nothing was saved" in r.text


def test_a_save_is_a_draft_with_versions_and_the_booking_is_unchanged(client):
    before = get(client, "/inspection-bookings/INB-5701")
    body = {"rows": [{"part": "The inspection booked", "what_the_records_show": "x", "source": "INB-5701",
                      "standing": "on file"}],
            "proposal": "Proposal: for the inspector, the brief is ready, with findings to check again.",
            "summary": "s", "drafted_by": "test"}
    first = post(client, "/inspection-bookings/INB-5701/drafts", body)
    second = post(client, "/inspection-bookings/INB-5701/drafts", body)
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    assert second["draft"]["version"] == 2 and first["draft"]["proposal"] == body["proposal"][10:-1]
    assert get(client, "/inspection-bookings/INB-5701/drafts")["count"] == 2
    after = get(client, "/inspection-bookings/INB-5701")
    assert after["drafts_on_file"] == {"pre-inspection briefs": 2}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_save_with_a_standing_or_proposal_off_the_list_is_refused(client):
    ok = "for the inspector, the brief is ready, with no earlier finding to check"
    row = {"part": "p", "what_the_records_show": "x", "source": "-", "standing": "safe to visit"}
    post(client, "/inspection-bookings/INB-5702/drafts", {"rows": [row], "proposal": ok}, 422)
    row["standing"] = "on file"
    post(client, "/inspection-bookings/INB-5702/drafts", {"rows": [row], "proposal": "cancel the visit"}, 422)
    post(client, "/inspection-bookings/INB-5702/drafts", {"rows": [], "proposal": ok}, 422)
    post(client, "/inspection-bookings/INB-5799/drafts", {"rows": [row], "proposal": ok}, 404)
    assert get(client, "/inspection-bookings/INB-5702/drafts")["count"] == 0


def test_a_new_inspection_booking_arrives_from_three_rotating_templates(client, store):
    seen = []
    for n in range(4):
        made = client.post("/admin/simulate/inspection-booked", headers=H).json()
        assert made["system"] == "licensing" and made["item_id"] == f"INB-575{n + 1}" and made["item_id"] in made["message"]
        booking = get(client, f"/inspection-bookings/{made['item_id']}")
        assert booking["id"] == made["item_id"] and booking["booked_on"] == TODAY and booking["status"] == "booked"
        seen.append(booking["premises_id"])
    assert len(set(seen[:3])) == 3 and seen[3] == seen[0]
    client.post("/admin/reset/licensing", headers=H)
    assert store.data == build_all(TODAY_D) and store.simulated == {}

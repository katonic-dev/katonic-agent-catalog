"""The dates of a loss report, worked out by the claims system, and the words of the report a claim file may carry.

The insurer runs at INSURER_TODAY=2026-11-26. Each answer is held to "Loss reports" in SCENARIOS.md.
"""
from conftest import H


def dates(client, report_id, status=200, **query):
    answer = client.get("/claims/loss-reports/%s/dates" % report_id, headers=H, params=query)
    assert answer.status_code == status, answer.text
    return answer.json()


def test_a_policy_and_a_date_give_cover_on_the_date_of_the_loss_from_the_policy(client):
    got = dates(client, "LR-3005", policy_id="POL-2002", loss_date="2026-11-24")
    assert (got["loss_report_id"], got["received"], got["policy_id"], got["loss_date"]) == ("LR-3005", "2026-11-26", "POL-2002", "2026-11-24")
    assert got["days_from_loss_to_report"] == 2 and got["reported"] == "2 days after the loss" and got["loss_date_after_received"] is False
    assert got["cover_on_loss_date"]["checked"] is True and got["cover_on_loss_date"]["in_force"] is True
    cover = client.get("/policy/policies/POL-2002/cover", headers=H, params={"on": "2026-11-24"}).json()
    assert cover["reason"] == got["cover_on_loss_date"]["reason"]


def test_a_loss_before_the_policy_began_is_not_in_force(client):
    got = dates(client, "LR-3007", policy_id="POL-2022", loss_date="2026-11-18")
    assert got["cover_on_loss_date"] == {"checked": True, "in_force": False,
                                         "reason": "The policy period started on 20 Nov 2026. 18 Nov 2026 is 2 days before the start."}
    assert dates(client, "LR-3003", policy_id="POL-2013", loss_date="2026-11-24")["cover_on_loss_date"]["in_force"] is False


def test_with_no_policy_or_no_date_cover_is_not_checked(client):
    for query in ({}, {"policy_id": "POL-2012"}, {"loss_date": "2026-11-23"}, {"policy_id": "", "loss_date": ""}):
        got = dates(client, "LR-3006", **query)
        assert got["cover_on_loss_date"]["checked"] is False and got["cover_on_loss_date"]["in_force"] is None
        assert got["cover_on_loss_date"]["reason"].startswith("Cover on the date of the loss was not checked")
    assert dates(client, "LR-3002")["days_from_loss_to_report"] is None


def test_a_date_after_the_report_is_said_so_and_a_wrong_id_or_date_is_refused(client):
    assert dates(client, "LR-3001", loss_date="2026-11-27")["loss_date_after_received"] is True
    dates(client, "LR-3999", status=404)
    dates(client, "LR-3001", status=404, policy_id="POL-2021", loss_date="2026-11-25")
    dates(client, "LR-3001", status=422, loss_date="25 Nov 2026")


def test_a_claim_file_keeps_the_words_it_rests_on_and_one_without_them_is_stored_as_before(client):
    body = {"policy_id": "POL-2011", "claim_type": "motor_own_damage", "loss_date": "2026-11-25", "loss_place": "Marlow Reach retail park",
            "what_happened": "Reversed into a bollard.", "people_injured": "no", "another_party_involved": "no",
            "cover_in_force_on_loss_date": "yes", "missing_items": [], "proposal": "register", "drafted_by": "a test"}
    plain = client.post("/claims/loss-reports/LR-3001/claim-file", headers=H, json=body).json()
    assert "quotes" not in plain["draft"]
    quoted = client.post("/claims/loss-reports/LR-3001/claim-file", headers=H,
                         json=dict(body, quotes=[{"item": "date of the loss", "words": "On 25 Nov 2026 at about 18:30"}])).json()
    assert quoted["draft"]["version"] == 2 and quoted["draft"]["quotes"] == [{"item": "date of the loss", "words": "On 25 Nov 2026 at about 18:30"}]
    refused = client.post("/claims/loss-reports/LR-3001/claim-file", headers=H, json=dict(body, quotes=[{"item": "place", "words": ""}]))
    assert refused.status_code == 422

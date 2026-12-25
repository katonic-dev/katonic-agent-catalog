"""The assets system, part 4: contractors' permit requests and the permit rules. Every right answer of
scenarios/assets-permits.md proved against the service, and every refusal."""
from pathlib import Path

import pytest

from conftest import H

SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "assets-permits.md"
CASES = ["PRQ-5101", "PRQ-5102", "PRQ-5103", "PRQ-5104", "PRQ-5199"]


def get(client, path, status=200):
    r = client.get(f"/assets{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/assets{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def body(rule="PW-1", mark="in place", proposal="for the permit issuer, no gap found"):
    return {"rows": [{"check": f"{rule}, a point", "what_the_records_show": "Shows.", "rule": rule, "source": "PRQ-5101", "mark": mark}],
            "proposal": proposal}


def test_the_list_and_a_filter_by_status(client):
    every = get(client, "/permit-requests")
    assert [r["id"] for r in every["items"]] == CASES[:4]
    assert all(r["drafts_on_file"] == {"permit_checks": 0} and "added_by_the_utility" not in r for r in every["items"])
    assert get(client, "/permit-requests?status=awaiting check")["count"] == 4 and get(client, "/permit-requests?status=issued")["count"] == 0


@pytest.mark.parametrize("rid, sentence", [
    ("PRQ-5101", "In place: PW-1, FUS-1212, Kiln Street; PW-1, the 11 kV line at pole 8, Kiln Street; PW-2, permit holder CW-1101; PW-3, CW-1102; PW-3, CW-1103; PW-4, method statement. Gap: none. Cannot be told: none."),
    ("PRQ-5102", "In place: PW-2, permit holder CW-1104; PW-3, CW-1104; PW-4, method statement. Gap: PW-1, the low voltage board of TX-633, Weir Lane; PW-1, FUS-1222, Weir Lane. Cannot be told: none."),
    ("PRQ-5103", "In place: PW-1, the 11 kV line at pole 2, Cooper's Yard; PW-3, CW-1107; PW-4, method statement. Gap: PW-2, permit holder CW-1105; PW-3, CW-1106. Cannot be told: none."),
    ("PRQ-5104", "In place: PW-1, FUS-1121, Saltings Road; PW-2, permit holder CW-1108; PW-3, CW-1108; PW-4, method statement. Gap: none. Cannot be told: PW-3, CW-1109.")])
def test_each_request_is_checked_as_the_scenarios_say(client, rid, sentence):
    w = get(client, f"/permit-requests/{rid}")["added_by_the_utility"]
    assert w["standings_sentence"] == sentence


def test_the_sentences_of_the_gaps(client):
    w = get(client, "/permit-requests/PRQ-5103")["added_by_the_utility"]
    assert w["check_measures"][1]["sentence"] == ("CW-1105, Rhona Sallis, holds authorised person, 11 kV card AP-30617, which expired "
                                                  "on 2 Nov 2026, before the planned start on 4 Dec 2026.")
    assert w["check_measures"][2]["sentence"].startswith("CW-1106, Benno Kett, holds no card for tree work near live lines.")
    w = get(client, "/permit-requests/PRQ-5102")["added_by_the_utility"]
    assert w["check_measures"][0]["sentence"] == "ISL-6103: the low voltage board of TX-633, Weir Lane is recorded as locked off and is not earthed."
    assert w["check_measures"][1]["sentence"] == "No isolation is recorded at FUS-1222, Weir Lane."


def test_a_request_not_held(client):
    assert "No permit request with id PRQ-5199" in get(client, "/permit-requests/PRQ-5199", status=404)["detail"]
    post(client, "/permit-requests/PRQ-5199/checks", body(), status=404)


def test_a_check_is_a_draft_with_versions_and_the_request_is_unchanged(client):
    before = get(client, "/permit-requests/PRQ-5101")
    first = post(client, "/permit-requests/PRQ-5101/checks", body(proposal="Proposal: for the permit issuer, no gap found."))
    second = post(client, "/permit-requests/PRQ-5101/checks", body())
    assert first["draft"]["version"] == 1 and second["draft"]["version"] == 2
    assert first["draft"]["proposal"] == "for the permit issuer, no gap found"
    assert get(client, "/permit-requests/PRQ-5101/checks")["count"] == 2
    after = get(client, "/permit-requests/PRQ-5101")
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert after["status"] == "awaiting check"


@pytest.mark.parametrize("bad", [body(rule="PW-9"), body(mark="fine"), body(proposal="issue it"),
                                 {"rows": [], "proposal": "for the permit issuer, no gap found"}])
def test_a_check_that_does_not_fit_is_refused(client, bad):
    post(client, "/permit-requests/PRQ-5101/checks", bad, status=422)
    assert get(client, "/permit-requests/PRQ-5101/checks")["count"] == 0


def test_every_case_is_on_the_scenarios_page():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert all(c in text for c in CASES)


def test_the_isolation_records_stand_apart_from_the_outages_and_the_page_says_so(client):
    """ISL-6101 and ISL-6105 name fuses that feed customers, and no outage records those customers off."""
    text = SCENARIOS.read_text(encoding="utf-8")
    for rid, isolation, fuse, customers in (("PRQ-5101", "ISL-6101", "FUS-1212", 266), ("PRQ-5104", "ISL-6105", "FUS-1121", 38)):
        assert get(client, f"/permit-requests/{rid}")["points_of_isolation"][0]["isolation_id"] == isolation
        fed = client.get(f"/network/devices/{fuse}", headers=H).json()["added_by_the_utility"]["customers_behind_it"]
        assert fed == customers and f"{isolation} names {fuse} ({customers} customers)" in text
    assert "An isolation record takes no customer off supply in the network, outage or meter records" in text

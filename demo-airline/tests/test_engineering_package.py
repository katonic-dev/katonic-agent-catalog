"""The engineering system, the part of Maintenance Work Package Draft: each planned check with the lines of its work
package grouped by zone. The right answers of scenarios/engineering.md proved against the service."""
from conftest import H


def read(client, cid, status=200):
    r = client.get(f"/engineering/planned-checks/{cid}/work-package", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, cid):
    return {k.split(" ")[0]: v for k, v in read(client, cid)["added_by_the_system"]["standing_by_item"].items()}


def test_each_check_gives_the_standings_of_its_scenario(client):
    assert standings(client, "CHK-9101") == {"DIR-0601": "ready", "DFR-3111": "parts short", "DFR-3112": "ready",
                                             "MPT-101": "ready", "MPT-102": "ready", "MPT-104": "ready"}
    assert standings(client, "CHK-9102") == {"DFR-3121": "ready", "MPT-103": "ready", "MPT-101": "ready"}
    assert standings(client, "CHK-9103") == {"DIR-0601": "ready", "DFR-3132": "ready", "MPT-102": "cannot tell",
                                             "DFR-3131": "cannot tell"}
    assert standings(client, "CHK-9104") == {"MPT-202": "ready", "DFR-3141": "ready"}


def test_the_lines_come_by_zone_and_a_line_with_no_job_card_last(client):
    rows = read(client, "CHK-9103")["added_by_the_system"]["rows"]
    assert [r["facts"]["zone"] for r in rows] == ["100", "200", "700", None]


def test_exactly_the_quantity_needed_is_enough(client):
    rows = {r["source"]: r for r in read(client, "CHK-9102")["added_by_the_system"]["rows"]}
    assert rows["MPT-103"]["standing"] == "ready" and rows["MPT-103"]["facts"]["parts_short"] == []
    assert "6 in stores, exactly the quantity needed, which is enough" in rows["MPT-103"]["sentence"]


def test_a_complied_directive_and_a_closed_defect_are_not_drawn_in(client):
    assert "DIR-0601" not in standings(client, "CHK-9102")
    assert "DIR-0602" not in standings(client, "CHK-9104")


def test_a_check_not_held_answers_404(client):
    assert read(client, "CHK-9199", 404)["detail"] == (
        "No planned check with id CHK-9199. The engineering system holds no planned check with that id. Nothing else "
        "was looked up and nothing was saved.")


def test_the_planned_checks_and_directives_are_listed(client):
    assert client.get("/engineering/planned-checks", headers=H).json()["count"] == 4
    assert client.get("/engineering/directives", headers=H).json()["count"] == 2


def test_a_draft_is_saved_and_changes_nothing(client):
    before = read(client, "CHK-9101")
    body = {"rows": [{"item": "DFR-3111 Weather radar display flickers on the first officer's side",
                      "what_the_records_show": "x", "mark": "parts short"}],
            "proposal": "for the maintenance planner, parts to order before the check", "summary": "s"}
    r = client.post("/engineering/planned-checks/CHK-9101/work-packages", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = read(client, "CHK-9101")
    assert after["drafts_on_file"] == {"work_packages": 1}
    assert after["added_by_the_system"] == before["added_by_the_system"]
    bad = dict(body, proposal="order the part")
    assert client.post("/engineering/planned-checks/CHK-9101/work-packages", json=bad, headers=H).status_code == 422

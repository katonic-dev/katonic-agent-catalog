"""The network system, part 2: applications for a new connection and the checklist. Every right answer of
scenarios/network-connections.md proved against the service, and every refusal."""
import copy
from datetime import date
from pathlib import Path

import pytest

from utility_demo.seed import build_all
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
ITEMS = ["CL-1", "CL-2", "CL-3", "CL-4", "CL-5", "CL-6"]
CASES = ["NC-8101", "NC-8102", "NC-8103", "NC-8104", "NC-8105", "NC-8199"]
SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "network-connections.md"
README = Path(__file__).resolve().parent.parent / "scenarios" / "network-connections-readme.md"


def get(client, path, status=200):
    r = client.get(f"/network{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/network{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def application(client, aid):
    body = get(client, f"/connection-applications/{aid}")
    return body, body["added_by_the_utility"]


def standings(client, aid):
    return application(client, aid)[1]["standing_by_item"]


def check_body(mark="met", proposal="for the connections engineer, complete", **extra):
    return {"rows": [{"check": i, "what_the_application_shows": f"What {i} shows.", "source": "NC-8101", "mark": mark}
                     for i in ITEMS], "proposal": proposal, **extra}


# ------------------------------------------------------------------ the checklist, the list, not held

def test_the_checklist_has_four_documents_and_two_network_checks(client):
    body = get(client, "/connection-checklist")
    assert [i["id"] for i in body["items"]] == ITEMS
    assert [i["kind"] for i in body["items"]] == ["document"] * 4 + ["network"] * 2
    assert "A load exactly equal to the headroom fits." in body["items"][4]["what_is_checked"]


def test_the_list_and_a_search_that_matches_any_word(client):
    every = get(client, "/connection-applications")
    assert [a["id"] for a in every["items"]] == CASES[:5]
    assert all(a["drafts_on_file"] == {"connection_checks": 0} and "added_by_the_utility" not in a for a in every["items"])
    assert [a["id"] for a in get(client, "/connection-applications?q=Brook zebra")["items"]] == ["NC-8104", "NC-8105"]
    none = get(client, "/connection-applications?q=zebra")
    assert none["count"] == 0 and none["sentence"] == ("Looked for: any of the words zebra. The network system holds no "
                                                       "connection application that matches.")
    assert get(client, "/connection-applications?status=Awaiting check")["count"] == 5


def test_an_application_the_system_does_not_hold_is_a_404_that_writes_out_the_id(client):
    for path in ("/connection-applications/NC-8199", "/connection-applications/NC-8199/checks"):
        body = get(client, path, 404)
        assert body["detail"].startswith("No connection application with id NC-8199.") and body["applied"] is False
    assert "nothing was saved" in post(client, "/connection-applications/NC-8199/checks", check_body(), 404)["detail"]


def test_one_read_gives_the_whole_application(client):
    body, added = application(client, "nc-8101")
    assert body["id"] == "NC-8101" and body["status"] == "awaiting check" and body["load_kva"] == 15
    assert body["supplying_transformer_id"] == "TX-651" and len(body["documents_supplied"]) == 4
    assert added["supplying_transformer"] == {"id": "TX-651", "place": "Orchard Gate", "feeder_id": "FDR-131",
                                              "region": "Tallowby", "rating_kva": 315, "peak_load_kva": 166,
                                              "headroom_kva": 149, "customers": 63}
    assert [m["checklist_item"] for m in added["checklist_measures"]] == ITEMS
    assert body["drafts_on_file"] == {"connection_checks": 0}


# ------------------------------------------------------------------ the five cases

def test_nc_8101_every_check_met(client):
    _, added = application(client, "NC-8101")
    assert added["standing_by_item"] == {i: "met" for i in ITEMS}
    cl5 = added["checklist_measures"][4]
    assert cl5["facts"]["headroom_kva"] == 149 and cl5["facts"]["headroom_left_kva"] == 134
    assert added["usage_points_at_the_address"] == []


def test_nc_8102_the_load_does_not_fit_by_170_kva(client):
    _, added = application(client, "NC-8102")
    assert added["standing_by_item"] == {**{i: "met" for i in ITEMS}, "CL-5": "not met"}
    cl5 = added["checklist_measures"][4]
    assert (cl5["facts"]["load_kva"], cl5["facts"]["headroom_kva"], cl5["facts"]["over_by_kva"]) == (250, 80, 170)
    assert cl5["sentence"] == ("TX-612 at Chandlers Walk is rated 315 kVA with a peak load of 235 kVA, so its headroom is 80 kVA. "
                               "The load asked, 250 kVA, is more than the headroom by 170 kVA.")
    assert added["checklist_measures"][0]["sentence"] == "NC-8102 holds the car park owner's written consent."


def test_nc_8103_the_contractors_certificate_is_missing(client):
    _, added = application(client, "NC-8103")
    assert added["standing_by_item"] == {**{i: "met" for i in ITEMS}, "CL-4": "not met"}
    assert added["checklist_measures"][3]["sentence"] == ("NC-8103 does not hold the electrical contractor's certificate for the "
                                                          "installation.")
    assert added["checklist_measures"][4]["facts"]["headroom_kva"] == 125


def test_nc_8104_the_model_already_holds_up_4116_at_the_address(client):
    _, added = application(client, "NC-8104")
    assert added["standing_by_item"] == {**{i: "met" for i in ITEMS}, "CL-6": "disagree"}
    assert [u["id"] for u in added["usage_points_at_the_address"]] == ["UP-4116", "UP-4127"]
    assert [u["life_support_registered"] for u in added["usage_points_at_the_address"]] == [False, False]
    cl6 = added["checklist_measures"][5]
    assert cl6["facts"]["electricity_usage_points"] == ["UP-4116"] and cl6["facts"]["other_usage_points"] == ["UP-4127"]
    assert cl6["sentence"] == ("NC-8104 asks for a new connection at 11 Brook End, Tallowby, and the network model already holds "
                               "the electricity usage point UP-4116 on TX-653 with meter MTR-5116 at that address. The model also "
                               "holds UP-4127, a water usage point, at the address; a usage point of another service does not count.")
    assert cl6["source"] == "UP-4116"


def test_nc_8105_a_load_exactly_equal_to_the_headroom_fits(client):
    _, added = application(client, "NC-8105")
    assert added["standing_by_item"] == {i: "met" for i in ITEMS}
    cl5 = added["checklist_measures"][4]
    assert (cl5["facts"]["load_kva"], cl5["facts"]["headroom_kva"], cl5["facts"]["fits"]) == (114, 114, True)
    assert cl5["sentence"].endswith("The load asked, 114 kVA, is exactly the headroom, and a load exactly equal to the headroom fits.")
    assert added["usage_points_at_the_address"] == []


def test_one_kva_over_the_headroom_does_not_fit(client, store):
    store.data["nw_connection_applications"]["NC-8105"]["load_kva"] = 115
    cl5 = application(client, "NC-8105")[1]["checklist_measures"][4]
    assert cl5["standing"] == "not met" and cl5["facts"]["over_by_kva"] == 1


def test_a_load_or_transformer_not_given_is_not_stated(client, store):
    rec = store.data["nw_connection_applications"]["NC-8101"]
    rec["load_kva"] = None
    m = standings(client, "NC-8101")
    assert m["CL-3"] == "not stated" and m["CL-5"] == "not stated"
    rec["load_kva"], rec["supplying_transformer_id"] = 15, "TX-699"
    cl5 = application(client, "NC-8101")[1]["checklist_measures"][4]
    assert cl5["standing"] == "not stated" and "holds no distribution transformer with that id" in cl5["sentence"]


def test_the_address_match_ignores_case_and_punctuation():
    from utility_demo.systems.network_connections import same_address
    assert same_address("11 Brook End, Tallowby", "11 brook end tallowby")
    assert same_address("6 Cooper's Yard, Marlow Reach", "6 Coopers Yard Marlow Reach")
    assert not same_address("11 Brook End, Tallowby", "Unit 3, Brook End Yard, Tallowby")
    assert not same_address("", "")


# ------------------------------------------------------------------ drafts

def test_a_check_is_a_draft_that_changes_nothing_and_is_not_part_of_the_read(client, store):
    before = copy.deepcopy(get(client, "/connection-applications/NC-8104"))
    model = copy.deepcopy({k: v for k, v in store.data.items() if k.startswith("nw_") and k != "nw_connection_applications"})
    first = post(client, "/connection-applications/NC-8104/checks", check_body("disagree", "back to the applicant"))
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    assert "number" not in first["draft"]["rows"][0]
    after = get(client, "/connection-applications/NC-8104")
    assert after["status"] == "awaiting check" and after["drafts_on_file"] == {"connection_checks": 1}
    assert {**after, "drafts_on_file": before["drafts_on_file"]} == before, "nothing but the count of drafts changed"
    assert "check_drafts" not in after
    assert {k: v for k, v in store.data.items() if k.startswith("nw_") and k != "nw_connection_applications"} == model
    second = post(client, "/connection-applications/NC-8104/checks", check_body("disagree", "back to the applicant",
                                                                                drafted_by="reviewer two"))
    assert second["draft"]["version"] == 2
    listed = get(client, "/connection-applications/NC-8104/checks")
    assert [v["version"] for v in listed["items"]] == [1, 2] and listed["items"][1]["drafted_by"] == "reviewer two"


def test_a_check_takes_the_words_an_agent_writes_and_refuses_others(client):
    saved = post(client, "/connection-applications/NC-8102/checks",
                 check_body("Not_Met", "Proposal: for the connections engineer, a network study is needed."))["draft"]
    assert saved["proposal"] == "for the connections engineer, a network study is needed" and saved["rows"][0]["mark"] == "not met"
    assert post(client, "/connection-applications/NC-8103/checks", check_body("missing"), 422)["applied"] is False
    assert post(client, "/connection-applications/NC-8103/checks", check_body(proposal="approve it"), 422)["applied"] is False
    assert post(client, "/connection-applications/NC-8103/checks", {"rows": [], "proposal": "back to the applicant"},
                422)["applied"] is False
    assert get(client, "/connection-applications/NC-8103/checks")["count"] == 0


def test_the_part_has_its_operations_one_draft_and_one_change(client):
    doc = client.get("/network/openapi.json").json()
    ops = {op["operationId"]: (m, op["summary"]) for item in doc["paths"].values() for m, op in item.items()}
    mine = {"get_connection_checklist", "list_connection_applications", "get_connection_application",
            "list_connection_checks", "save_connection_check", "decide_connection_application"}
    assert mine <= set(ops)
    assert [n for n, (m, _) in ops.items() if m == "post" and n in mine] == ["save_connection_check", "decide_connection_application"]
    assert ops["save_connection_check"][1].endswith("(draft)") and ops["decide_connection_application"][1].endswith("(change)")


# ------------------------------------------------------------------ reset, arrivals, the scenarios file

def test_reset_puts_the_applications_back_and_leaves_another_systems_draft_alone(client, store):
    fresh = build_all(TODAY_D)
    post(client, "/connection-applications/NC-8101/checks", check_body())
    assert client.get("/admin/state", headers=H).json()["changed_by"] == {"network": ["nw_connection_applications"]}
    put_back = client.post("/admin/reset/network", headers=H).json()
    assert put_back["applied"] is True and put_back["put_back"] == ["nw_connection_applications"]
    assert store.data == fresh and get(client, "/connection-applications/NC-8101/checks")["count"] == 0

    saved = client.post("/assets/work-orders/WO-9001/summaries", headers=H, json={
        "rows": [{"finding": "crew skills", "what_the_record_shows": "CRW-21 holds overhead lines.", "mark": "ready"}],
        "proposal": "for the planner, a point to settle first"})
    if saved.status_code != 200:
        pytest.skip("the assets system has no draft operation yet")
    post(client, "/connection-applications/NC-8101/checks", check_body())
    theirs = copy.deepcopy(store.data["am_work_orders"])
    client.post("/admin/reset/network", headers=H)
    assert store.data["am_work_orders"] == theirs and store.data["nw_connection_applications"] == fresh["nw_connection_applications"]


def test_a_new_application_arrives_from_three_rotating_templates(client, store):
    seen = []
    for n in range(4):
        made = client.post("/admin/simulate/connection-application", headers=H).json()
        assert made["system"] == "network" and made["item_id"] == f"NC-815{n + 1}" and made["item_id"] in made["message"]
        body, added = application(client, made["item_id"])
        assert body["status"] == "awaiting check" and added["supplying_transformer"] is not None
        seen.append(body["address"])
    assert len(set(seen[:3])) == 3 and seen[3] == seen[0]
    assert standings(client, "NC-8152")["CL-2"] == "not met"
    client.post("/admin/reset/network", headers=H)
    assert store.data == build_all(TODAY_D) and store.simulated == {}


def test_the_count_on_the_landing_page(client):
    counts = client.get("/admin/state", headers=H).json()["counts"]
    assert counts["connection applications awaiting check"] == 5 and counts["feeders"] == 5


def test_no_sentence_the_service_returns_holds_a_field_name(client, store):
    def values(node):
        if isinstance(node, dict):
            for v in node.values():
                yield from values(v)
        elif isinstance(node, list):
            for v in node:
                yield from values(v)
        elif isinstance(node, str):
            yield node

    answers = [get(client, "/connection-checklist"), get(client, "/connection-applications"),
               get(client, "/connection-applications?q=zebra"), get(client, "/connection-applications/NC-8199", 404)]
    for aid in store.data["nw_connection_applications"]:
        answers += [get(client, f"/connection-applications/{aid}"), get(client, f"/connection-applications/{aid}/checks")]
    for answer in answers:
        for text in values(answer):
            assert "_" not in text, text


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.startswith("### Connection applications")
    for cid in CASES + ITEMS + ["UP-4116", "UP-4127", "TX-651", "TX-612", "TX-653"]:
        assert cid in text, cid
    for figure in ("149 kVA", "80 kVA", "170 kVA", "114 kVA", "| # |"):
        assert figure in text, figure
    assert "| network (connection applications) |" in README.read_text(encoding="utf-8")

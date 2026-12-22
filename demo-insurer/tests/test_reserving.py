"""Reserving data: the triangles, the planted cells, the chain ladder and the position."""

from conftest import H


def get(client, path, status=200):
    r = client.get("/reserving" + path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def test_the_triangles(client):
    assert [(t["triangle_id"], t["line"], t["measure"]) for t in get(client, "/triangles")["items"]] == [
        ("TRI-6601", "motor", "paid"), ("TRI-6602", "motor", "incurred"), ("TRI-6603", "home", "paid"), ("TRI-6604", "home", "incurred")]
    t = get(client, "/triangles/TRI-6604")
    assert list(t["rows"]) == ["2021", "2022", "2023", "2024", "2025", "2026"] and [len(c) for c in t["rows"].values()] == [6, 5, 4, 3, 2, 1]
    assert "27 November 2025 to 26 November 2026" in t["accident_year_is"]   # the latest year is a whole year when valued
    get(client, "/triangles/TRI-0", 404)


def test_the_checks_find_the_planted_cells(client):
    kinds = {t: [(f["kind"], f["accident_year"], f["age_months"]) for f in get(client, f"/triangles/{t}/checks")["findings"]]
             for t in ("TRI-6601", "TRI-6602", "TRI-6603", "TRI-6604")}
    assert kinds == {"TRI-6601": [("paid_above_incurred", "2024", 36)],
                     "TRI-6602": [("paid_above_incurred", "2024", 36), ("factor_out_of_line", "2025", 24)],
                     "TRI-6603": [("cumulative_amount_falls", "2022", 48)], "TRI-6604": []}


def test_the_chain_ladder_adds_up(client):
    c = get(client, "/triangles/TRI-6604/chain-ladder")
    assert [l["selected"] for l in c["development_factors"]] == [1.2169, 1.0712, 1.0298, 1.0112, 1.0041]
    assert c["factors_to_ultimate"][-1] == 1.0 and c["by_accident_year"][0]["still_to_come"] == 0.0
    assert (c["latest_total"], c["still_to_come_total"]) == (1737300.0, 152480.51)
    assert round(sum(r["still_to_come"] for r in c["by_accident_year"]), 2) == c["still_to_come_total"]
    three = get(client, "/triangles/TRI-6604/chain-ladder?average=latest_3")
    assert three["still_to_come_total"] == 157937.43 and three["development_factors"][0]["years_averaged"] == ["2023", "2024", "2025"]
    assert client.get("/reserving/triangles/TRI-6604/chain-ladder?average=mine", headers=H).status_code == 422


def test_the_position_and_the_open_claims(client):
    rows = {r["line"]: r for r in get(client, "/position")["items"]}
    assert (rows["motor"]["carried_ibnr"], rows["motor"]["indicated_by_the_chain_ladder"], rows["motor"]["carried_is_lower"], rows["motor"]["data_findings_on_the_line"]) == (150000.0, 221296.43, True, 3)
    assert (rows["home"]["carried_less_indicated"], rows["home"]["carried_is_lower"], rows["home"]["data_findings_on_the_line"]) == (7519.49, False, 1)
    open_claims = {r["line"]: r for r in get(client, "/open-claims")["items"]}
    assert open_claims["motor"]["claims"] + open_claims["home"]["claims"] == 39
    assert round(open_claims["motor"]["case_reserves"] + open_claims["home"]["case_reserves"], 2) == 260865.0
    assert round(open_claims["motor"]["paid"] + open_claims["home"]["paid"], 2) == 5150.0


def test_a_selection_is_a_draft(client, store):
    r = client.post("/reserving/position/selections", headers=H, json={
        "line": "motor", "method": "Chain ladder on incurred, all years, 2025 set aside at 24 months.", "selected_ibnr": 160000,
        "reasons": "TRI-6602: the factor of 2025 from 12 to 24 months is 1.62 against 1.1594 for the other years."})
    assert r.status_code == 200 and r.json()["kind"] == "draft"
    assert get(client, "/position/selections")["count"] == 1 and store.data["rv_position"]["RSV-6600"]["carried_ibnr"]["motor"] == 150000.0

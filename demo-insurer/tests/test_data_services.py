"""The external data services: what each holds beside the insurer's own records, and the cases of SCENARIOS.md."""

from conftest import H


def get(client, path, status=200):
    r = client.get("/data" + path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def test_the_register_agrees_with_every_motor_schedule_but_one(client, store):
    differs = []
    for p in store.data["policies"].values():
        if p["product"] != "private_motor":
            continue
        v = get(client, f"/vehicles/{p['schedule']['registration']}")
        text = p["schedule"]["insured_vehicle"]
        if not (text.startswith(f"{v['make']} {v['model']}") and text.endswith(str(v["year_of_manufacture"]))):
            differs.append(p["policy_id"])
    assert differs == ["POL-2025"]
    assert get(client, "/vehicles/PI-6318-V")["year_of_manufacture"] == 2020  # the schedule says 2022


def test_stolen_markers_and_the_theft_without_one(client, store):
    marked = {c["claim_id"]: get(client, f"/vehicles/{store.data['policies'][c['policy_id']]['schedule']['registration']}")["stolen_marker"]
              for c in store.data["claims"].values() if c["claim_type"] == "motor_theft"}
    assert marked["CLM-4032"] is None and all(m for k, m in marked.items() if k != "CLM-4032") and len(marked) == 4
    assert marked["CLM-4003"]["recorded_on"] == "2026-11-08"  # the day after the loss
    # the register holds a theft whichever desk has the claim: CLM-6203 of the investigations desk, taken on 18 Nov 2026
    theft = store.data["investigation_claims"]["CLM-6203"]
    car = get(client, f"/vehicles/{store.data['policies'][theft['policy_id']]['schedule']['registration']}")
    assert (car["registration"], car["stolen_marker"]["recorded_on"]) == ("MR-5519-F", "2026-11-19")
    assert sum(1 for v in store.data["xd_vehicles"].values() if v["stolen_marker"]) == 4


def test_a_write_off_marker_and_a_registration_the_register_does_not_hold(client):
    v = get(client, "/vehicles/mr-2290-s")
    assert v["write_off_marker"]["category"] == "repairable_structural_damage" and v["keepers_before"] == 3
    assert get(client, "/vehicles/PI-4471-V")["roadworthiness_test_valid_on_the_insurer_date"] is False
    assert "holds no vehicle" in get(client, "/vehicles/ZZ-0000-Z", 404)["detail"]


def test_a_car_first_kept_years_after_it_was_made_has_a_keeper_before(store):
    cars = store.data["xd_vehicles"]
    for car in cars.values():
        if int(car["keeper_since"][:4]) > car["year_of_manufacture"] + 1:
            assert car["keepers_before"] >= 1, car["registration"]
    assert cars["PI-9120-R"]["keepers_before"] == 0 and cars["MR-2290-S"]["keepers_before"] == 3   # bought new; three before
    assert {car["keepers_before"] for car in cars.values()} == {0, 1, 2, 3}


def test_the_weather_beside_three_claims(client):
    storm = get(client, "/weather?town=Port Ilvane&on=2026-11-18")["day"]
    assert storm["storm"] is True and storm["warning"]["kind"] == "storm" and storm["strongest_gust_kmh"] == 96.0  # CLM-4030
    ice = get(client, "/weather?town=marlow reach&on=2026-11-21&days_before=1")
    assert ice["frost_on_any_of_these_days"] is False and ice["day"]["lowest_temperature_c"] == 6.0  # CLM-4028 says ice
    assert "no frost" in ice["day"]["sentence"] and len(ice["days_before"]) == 1
    pipe = get(client, "/weather?town=Port Ilvane&on=2026-11-10&days_before=2")
    assert [d["frost"] for d in pipe["days_before"]] + [pipe["day"]["frost"]] == [True, True, True]  # CLM-4010


def test_the_weather_beside_the_claims_of_the_investigations_desk(client, store):
    """A claim of the investigations desk is on a policy of the policy system, so the weather record of the town and the
    day of the loss is the record for that claim too. Where a claim names the weather, the record holds it."""
    def day_of(claim_id):
        claim = {**store.data["investigation_claims"], **store.data["leakage_claims"]}[claim_id]
        town = store.data["policies"][claim["policy_id"]]["address"].split(",")[1].strip()
        return town, claim["loss_date"], get(client, f"/weather?town={town}&on={claim['loss_date']}")["day"]

    town, on, day = day_of("CLM-6202")      # the car left the road in heavy rain
    assert (town, on, day["rain_mm"], day["heavy_rain"], day["storm"]) == ("Port Ilvane", "2026-11-19", 28.5, True, False)
    town, on, day = day_of("CLM-6106")      # the road was wet after heavy rain
    assert (town, on, day["rain_mm"], day["heavy_rain"]) == ("Marlow Reach", "2026-10-20", 26.5, True)
    town, on, day = day_of("CLM-6213")      # the harbour wall was overtopped in the storm
    assert (town, on, day["strongest_gust_kmh"], day["storm"]) == ("Port Ilvane", "2026-11-21", 82.0, True)
    assert (day["warning"]["kind"], day["warning"]["level"]) == ("storm", "yellow")
    town, on, day = day_of("CLM-6101")      # a branch fell on the parked car in a storm
    assert (town, on, day["strongest_gust_kmh"], day["storm"]) == ("Marlow Reach", "2026-10-17", 80.0, True)
    assert (day["warning"]["kind"], day["warning"]["level"]) == ("storm", "yellow")


def test_the_weather_tests_are_on_the_limit_and_the_record_has_an_edge(client, store):
    key = next(k for k, w in store.data["xd_weather"].items() if w["town"] == "Tallowby" and w["date"] == "2026-11-02")
    store.data["xd_weather"][key].update(lowest_temperature_c=0.0, strongest_gust_kmh=75.0, rain_mm=25.0)
    day = get(client, "/weather?town=Tallowby&on=2026-11-02")["day"]
    assert (day["frost"], day["storm"], day["heavy_rain"]) == (True, True, True)
    get(client, "/weather?town=Tallowby&on=2026-09-26", 404)
    assert get(client, "/weather?town=Tallowby&on=2026-09-27")["day"]["date"] == "2026-09-27"
    get(client, "/weather?town=Hartsfell&on=2026-11-02", 422)
    get(client, "/weather?town=Tallowby&on=2 Nov", 422)
    warnings = get(client, "/weather/warnings")
    assert warnings["total"] == 6 and [(w["date"], w["town"], w["kind"]) for w in warnings["items"]] == [
        ("2026-11-21", "Port Ilvane", "storm"), ("2026-11-18", "Port Ilvane", "storm"), ("2026-11-10", "Port Ilvane", "frost"),
        ("2026-11-09", "Port Ilvane", "frost"), ("2026-11-08", "Port Ilvane", "frost"), ("2026-10-17", "Marlow Reach", "storm")]
    assert get(client, "/weather/warnings?town=Tallowby")["total"] == 0 and get(client, "/weather/warnings?limit=1")["next_offset"] == 1
    assert get(client, "/weather/warnings?town=Marlow Reach")["total"] == 1


def test_screening_sets_the_other_facts_beside_the_name(client):
    strong = get(client, "/screening?name=Evander Pollock&year_of_birth=1968&town=Port Ilvane")
    m = strong["matches"][0]
    assert strong["result"] == "possible_match" and (m["entry_id"], m["match_score"]) == ("WLE-9701", 100)
    assert m["year_of_birth"]["result"] == "agrees" and m["town"]["result"] == "agrees" and "compliance officer" in strong["what_to_do"]
    same_name = get(client, "/screening?name=hollis varden&year_of_birth=1987&town=Port Ilvane")["matches"][0]
    assert same_name["match_score"] == 100 and same_name["year_of_birth"]["result"] == "differs" and same_name["town"]["result"] == "differs"
    assert get(client, "/screening?name=Hollis Varden")["matches"][0]["year_of_birth"]["result"] == "not_sent"
    close = get(client, "/screening?name=Tobin Halewood")["matches"][0]
    assert (close["entry_id"], close["match_score"], close["name_match"]) == ("WLE-9704", 85, "close")
    firm = get(client, "/screening?name=Quarry Bank Motors&kind=organisation&town=Marlow Reach")["matches"][0]
    assert (firm["match_score"], firm["town"]["result"]) == (70, "differs")
    none = get(client, "/screening?name=Corwin Ashgrove")
    assert none["result"] == "no_match" and none["matches"] == [] and none["entries_screened"] == 3
    assert get(client, "/screening?name=Quarry Bank Motors")["result"] == "no_match"  # screened as a person
    assert get(client, "/screening/entries/WLE-9701")["category"] == "sanctions"
    get(client, "/screening/entries/WLE-0000", 404)


def test_an_address_is_found_in_two_steps(client, store):
    found = get(client, "/addresses?text=3 chandlers quay, Tallowby")
    assert found["items"] == [{"property_id": "PRP-9812", "address": "3 Chandlers Quay, Tallowby, Meridia", "match": "exact"}]
    assert get(client, "/properties/PRP-9812")["use"] == "short_term_let"  # POL-2024, the home of CLM-4019
    assert get(client, "/addresses?text=Chandlers")["items"][0]["match"] == "partial"
    assert get(client, "/addresses?text=1 Nowhere Lane")["total"] == 0
    uses = {p["property_id"]: p["use"] for p in store.data["xd_properties"].values() if p["use"] != "owner_occupied"}
    assert uses == {"PRP-9812": "short_term_let", "PRP-9810": "second_home"}
    assert len(store.data["xd_properties"]) == sum(1 for p in store.data["policies"].values() if p["product"] == "home")
    get(client, "/properties/PRP-0000", 404)


def test_the_data_services_only_read(client):
    doc = client.get("/data/openapi.json").json()
    ops = [op for item in doc["paths"].values() for op in item.values()]
    assert len(ops) == 7 and {op["x-effect"] for op in ops} == {"read"}

"""The vehicle register of the data services follows the schedule as it stands on the insurer date. A claim reads the
schedule on the date of its loss, so the register also holds every registration the schedule named before."""

from datetime import date
from pathlib import Path

from conftest import H, TODAY

from insurer.seed import build_all
from insurer.seed_data_services import build_vehicles
from insurer.seed_policy import schedule_on

DAY = date.fromisoformat(TODAY)
OLD, NEW = "PI-9031-C", "PI-7755-N"      # POL-2004: the car at the start of the period, and the car an endorsement puts on it
THEFT = "CLM-4004"                        # the theft on POL-2004, on 19 Nov 2026


def change_of_vehicle(effective: str, changes: dict | None = None, endorsement_id: str = "END-2004-T") -> dict:
    return {"endorsement_id": endorsement_id, "title": "Change of vehicle", "effective": effective,
            "changes": changes or {"insured_vehicle": "Orrin Bay 2.0 estate, 2024", "registration": NEW},
            "text": "From the effective date of this endorsement the insured vehicle is the one named here."}


def company(*endorsements: dict, policy_id: str = "POL-2004") -> tuple[dict, dict]:
    """The company as built with endorsements added to one policy in memory, and the register built from it."""
    data = build_all(DAY)
    data["policies"][policy_id]["endorsements"].extend(endorsements)
    claims = {**data["claims"], **data["investigation_claims"], **data["leakage_claims"]}
    return data, build_vehicles(DAY, data["policies"], claims)


def test_the_register_of_the_company_as_built_holds_one_car_for_each_motor_schedule():
    data, cars = company()
    assert cars == data["xd_vehicles"]
    motor = [p for p in data["policies"].values() if p["product"] == "private_motor"]
    assert list(cars) == [p["schedule"]["registration"] for p in motor] + ["PI-4471-V"]
    assert cars[OLD]["stolen_marker"]["recorded_on"] == "2026-11-20" and (cars[OLD]["make"], cars[OLD]["year_of_manufacture"]) == ("Halden Crest", 2023)


def test_a_change_of_vehicle_before_the_loss_puts_the_new_car_and_its_marker_in_the_register():
    data, cars = company(change_of_vehicle("2026-11-10"))
    new, old = cars[NEW], cars[OLD]
    assert (new["make"], new["model"], new["year_of_manufacture"]) == ("Orrin Bay", "2.0 estate", 2024)
    # the car stolen on 19 Nov 2026 is the one the schedule named on that day: the new one
    assert new["stolen_marker"] == {"recorded_on": "2026-11-20", "recorded_by": new["stolen_marker"]["recorded_by"], "status": "not recovered"}
    # the register does not forget the car the schedule named before, and that car was not stolen
    assert (old["make"], old["model"], old["year_of_manufacture"], old["stolen_marker"]) == ("Halden Crest", "1.8 hatchback", 2023, None)
    assert len(cars) == len(data["xd_vehicles"]) + 1
    assert sum(1 for v in cars.values() if v["stolen_marker"]) == 4


def test_a_change_of_vehicle_after_the_loss_leaves_the_marker_on_the_car_that_was_stolen():
    data, cars = company(change_of_vehicle("2026-11-22"))
    assert cars[OLD]["stolen_marker"]["recorded_on"] == "2026-11-20"
    assert cars[NEW]["stolen_marker"] is None and cars[NEW]["year_of_manufacture"] == 2024
    assert sum(1 for v in cars.values() if v["stolen_marker"]) == 4


def test_a_new_registration_on_the_same_car_is_held_beside_the_old_one():
    data, cars = company(change_of_vehicle("2026-11-10", {"registration": NEW}))
    assert {k: v for k, v in cars[NEW].items() if k not in ("registration", "stolen_marker")} \
        == {k: v for k, v in cars[OLD].items() if k not in ("registration", "stolen_marker")}
    assert cars[NEW]["registration"] == NEW and cars[NEW]["stolen_marker"] and cars[OLD]["stolen_marker"] is None


def test_every_car_the_schedule_named_up_to_the_insurer_date_is_held():
    second = change_of_vehicle("2026-11-24", {"insured_vehicle": "Tarn Vale 1.4 hatchback, 2025", "registration": "PI-8866-M"},
                               "END-2004-U")
    data, cars = company(change_of_vehicle("2026-11-10"), second)
    assert {OLD, NEW, "PI-8866-M"} <= set(cars) and len(cars) == len(data["xd_vehicles"]) + 2
    assert cars["PI-8866-M"]["year_of_manufacture"] == 2025 and cars["PI-8866-M"]["stolen_marker"] is None
    assert cars[NEW]["stolen_marker"]["recorded_on"] == "2026-11-20"      # the car on the schedule on the day of the theft


def test_a_change_that_has_not_taken_effect_is_not_in_the_register():
    data, cars = company(change_of_vehicle("2026-11-27"))      # the day after the insurer date
    assert cars == data["xd_vehicles"]
    # a cancelled policy: an endorsement dated on the day it stopped never took effect
    cancelled = next(p for p in data["policies"].values() if p["product"] == "private_motor" and p["status"] == "cancelled")
    late = change_of_vehicle(cancelled["cancelled_on"], endorsement_id="END-T-LATE")
    data, cars = company(late, policy_id=cancelled["policy_id"])
    assert cars == data["xd_vehicles"]


def test_a_change_of_the_vehicle_on_the_same_registration_is_read_as_a_correction():
    # one registration is one record: it holds the vehicle as the schedule names it on the insurer date
    data, cars = company(change_of_vehicle("2026-11-22", {"insured_vehicle": "Orrin Bay 2.0 estate, 2024"}))
    assert len(cars) == len(data["xd_vehicles"])
    assert (cars[OLD]["make"], cars[OLD]["model"], cars[OLD]["year_of_manufacture"]) == ("Orrin Bay", "2.0 estate", 2024)
    assert cars[OLD]["stolen_marker"]["recorded_on"] == "2026-11-20"


def test_a_case_of_the_build_stays_on_the_car_its_policy_started_with():
    # A case of the build is a fact about one car, so it stays on that car when an endorsement puts another on the policy.
    # POL-2025: the register holds a car two years older than the schedule said of it.
    data, cars = company(change_of_vehicle("2026-11-10"), policy_id="POL-2025")
    before = data["policies"]["POL-2025"]["schedule"]
    assert cars[before["registration"]] == data["xd_vehicles"][before["registration"]]
    assert cars[before["registration"]]["year_of_manufacture"] == int(before["insured_vehicle"][-4:]) - 2
    assert cars[NEW]["year_of_manufacture"] == 2024                                   # the new car is as the schedule names it
    # POL-2022: the earlier write-off and the three keepers stay on the car CLM-4017 names
    data, cars = company(change_of_vehicle("2026-11-22"), policy_id="POL-2022")
    before = data["policies"]["POL-2022"]["schedule"]
    assert cars[before["registration"]] == data["xd_vehicles"][before["registration"]]
    assert cars[before["registration"]]["write_off_marker"]["category"] == "repairable_structural_damage"
    assert (cars[before["registration"]]["keepers_before"], cars[NEW]["write_off_marker"]) == (3, None)
    # POL-2728: the car bought new on the day the policy started is still the one with no keeper before
    data, cars = company(change_of_vehicle("2026-11-22"), policy_id="POL-2728")
    before = data["policies"]["POL-2728"]
    bought = cars[before["schedule"]["registration"]]
    assert bought == data["xd_vehicles"][before["schedule"]["registration"]]
    assert (bought["keeper_since"], bought["keepers_before"]) == (before["period_start"], 0)
    assert cars[NEW]["keeper_since"] == "2026-11-22"      # the other car is kept from the day it came on the policy


def test_a_car_an_endorsement_puts_on_the_policy_is_kept_from_that_day():
    """The holder keeps a car put on the policy from the day of the endorsement, so no keeper date is before the year the
    car was made. A new number plate or a correction of the schedule is the same car: its keeper date stays."""
    made_this_year = {"insured_vehicle": "Orrin Bay 2.0 estate, 2026", "registration": NEW}
    for policy_id in ("POL-2004", "POL-2008", "POL-2011", "POL-2014"):
        data, cars = company(change_of_vehicle("2026-11-10", made_this_year), policy_id=policy_id)
        assert cars[NEW]["keeper_since"] == "2026-11-10", policy_id
        assert int(cars[NEW]["keeper_since"][:4]) >= cars[NEW]["year_of_manufacture"] == 2026
        started = data["policies"][policy_id]["schedule"]["registration"]      # the car the policy started with is as it was
        assert {**cars[started], "stolen_marker": None} == {**data["xd_vehicles"][started], "stolen_marker": None}
    data, cars = company(change_of_vehicle("2026-11-10", {"registration": NEW}))
    assert cars[NEW]["keeper_since"] == cars[OLD]["keeper_since"] == data["xd_vehicles"][OLD]["keeper_since"]
    data, cars = company(change_of_vehicle("2026-11-22", {"insured_vehicle": "Orrin Bay 2.0 estate, 2024"}))
    assert cars[OLD]["keeper_since"] == data["xd_vehicles"][OLD]["keeper_since"]


def test_a_case_of_the_build_follows_its_car_to_a_new_number_plate():
    """A new number plate is the same car: the register holds the case of the build under the old plate and the new one."""
    def both(policy_id):
        data, cars = company(change_of_vehicle("2026-11-21", {"registration": NEW}), policy_id=policy_id)
        old = data["policies"][policy_id]["schedule"]["registration"]
        assert cars[old] == data["xd_vehicles"][old]
        assert {k: v for k, v in cars[NEW].items() if k != "registration"} == {k: v for k, v in cars[old].items() if k != "registration"}
        return data, cars[NEW]
    data, new = both("POL-2025")
    assert new["year_of_manufacture"] == int(data["policies"]["POL-2025"]["schedule"]["insured_vehicle"][-4:]) - 2
    data, new = both("POL-2022")
    assert (new["write_off_marker"]["category"], new["keepers_before"]) == ("repairable_structural_damage", 3)
    data, new = both("POL-2728")
    assert (new["keeper_since"], new["keepers_before"]) == (data["policies"]["POL-2728"]["period_start"], 0)


def test_the_older_car_of_pol_2025_is_a_fact_of_the_car_and_not_of_the_schedule_as_it_stands():
    """POL-2025's schedule corrected to the year the register holds: the two then agree, and the register does not move."""
    start = build_all(DAY)["policies"]["POL-2025"]["schedule"]
    text, year = start["insured_vehicle"].rsplit(",", 1)
    corrected = change_of_vehicle("2026-11-20", {"insured_vehicle": f"{text}, {int(year) - 2}"})
    data, cars = company(corrected, policy_id="POL-2025")
    assert cars[start["registration"]] == data["xd_vehicles"][start["registration"]]
    assert cars[start["registration"]]["year_of_manufacture"] == int(year) - 2


def test_a_car_put_back_on_the_policy_is_the_car_it_was():
    """POL-2022: another car for two days, then the first car again. The register holds the first car with its case, and the
    other car without it, kept from the day it came on the policy."""
    start = build_all(DAY)["policies"]["POL-2022"]["schedule"]
    back = change_of_vehicle("2026-11-23", {"insured_vehicle": start["insured_vehicle"], "registration": start["registration"]},
                             "END-2022-BACK")
    data, cars = company(change_of_vehicle("2026-11-21"), back, policy_id="POL-2022")
    assert cars[start["registration"]] == data["xd_vehicles"][start["registration"]]
    assert cars[start["registration"]]["write_off_marker"]["category"] == "repairable_structural_damage"
    assert (cars[NEW]["write_off_marker"], cars[NEW]["keeper_since"]) == (None, "2026-11-21")


def test_a_schedule_put_back_word_for_word_in_two_steps_names_the_first_car_again():
    """POL-2022: another car, then the old number plate and the first vehicle come back in two endorsements, in either
    order. The schedule then reads word for word as at the start, so the register holds the first car with its case, as
    built. A car put back with other words for the vehicle is read as another car that takes over the number plate."""
    start = build_all(DAY)["policies"]["POL-2022"]["schedule"]
    plate, words = {"registration": start["registration"]}, {"insured_vehicle": start["insured_vehicle"]}
    for one, two in ((plate, words), (words, plate)):
        data, cars = company(change_of_vehicle("2026-11-21"), change_of_vehicle("2026-11-23", one, "END-2022-B1"),
                             change_of_vehicle("2026-11-24", two, "END-2022-B2"), policy_id="POL-2022")
        assert schedule_on(data["policies"]["POL-2022"], TODAY) == start
        assert cars[start["registration"]] == data["xd_vehicles"][start["registration"]]
        assert cars[start["registration"]]["write_off_marker"]["category"] == "repairable_structural_damage"
        assert (cars[NEW]["write_off_marker"], cars[NEW]["keeper_since"]) == (None, "2026-11-21")
    other_words = {"insured_vehicle": start["insured_vehicle"][:-4] + "2023", "registration": start["registration"]}
    data, cars = company(change_of_vehicle("2026-11-22"), change_of_vehicle("2026-11-24", other_words, "END-2022-B1"),
                         policy_id="POL-2022")
    back = cars[start["registration"]]
    assert (back["year_of_manufacture"], back["keeper_since"], back["write_off_marker"]) == (2023, "2026-11-24", None)


def test_a_case_of_the_build_stays_on_its_car_when_a_policy_listed_later_names_the_same_car():
    """One registration is one record, and a case of the build is a fact of the car. An endorsement that puts the car of a
    case on the motor policy listed last leaves the case on that car. So does a policy added at the end of the list that
    starts its period on the same car."""
    facts = {"POL-2025": ("year_of_manufacture",), "POL-2022": ("write_off_marker", "keepers_before"),
             "POL-2728": ("keeper_since", "keepers_before", "roadworthiness_test_valid_until")}
    data = build_all(DAY)
    claims = {**data["claims"], **data["investigation_claims"], **data["leakage_claims"]}
    last = [p for p in data["policies"].values() if p["product"] == "private_motor"][-1]
    assert last["policy_id"] not in facts and last["endorsements"] == []
    for policy_id, fields in facts.items():
        start = data["policies"][policy_id]["schedule"]
        same_car = {"insured_vehicle": start["insured_vehicle"], "registration": start["registration"]}
        planted = {k: data["xd_vehicles"][start["registration"]][k] for k in fields}
        # the endorsement of 22 Nov 2026 on the policy listed last
        last["endorsements"] = [change_of_vehicle("2026-11-22", same_car, "END-LAST-T")]
        cars = build_vehicles(DAY, data["policies"], claims)
        assert {k: cars[start["registration"]][k] for k in fields} == planted, policy_id
        last["endorsements"] = []
        # a second policy at the end of the list that starts on the same car
        data["policies"]["POL-2999"] = {**last, "policy_id": "POL-2999", "schedule": {**last["schedule"], **same_car}}
        cars = build_vehicles(DAY, data["policies"], claims)
        assert {k: cars[start["registration"]][k] for k in fields} == planted, policy_id
        del data["policies"]["POL-2999"]
    assert build_vehicles(DAY, data["policies"], claims) == data["xd_vehicles"]      # the company is as it was built
    # the planted facts are the ones the build names
    built = data["xd_vehicles"]
    assert built[data["policies"]["POL-2022"]["schedule"]["registration"]]["write_off_marker"]["category"] == "repairable_structural_damage"
    assert built[data["policies"]["POL-2025"]["schedule"]["registration"]]["year_of_manufacture"] \
        == int(data["policies"]["POL-2025"]["schedule"]["insured_vehicle"][-4:]) - 2
    assert built[data["policies"]["POL-2728"]["schedule"]["registration"]]["keeper_since"] == data["policies"]["POL-2728"]["period_start"]


def test_another_car_on_the_number_plate_of_a_case_takes_no_case():
    """A policy listed later names the number plate of a case of the build with other words for the vehicle: the record is
    then that other car, and the facts planted on the first car are not on it."""
    data = build_all(DAY)
    claims = {**data["claims"], **data["investigation_claims"], **data["leakage_claims"]}
    last = [p for p in data["policies"].values() if p["product"] == "private_motor"][-1]
    plate = data["policies"]["POL-2022"]["schedule"]["registration"]
    other_car = {"insured_vehicle": "Orrin Bay 2.0 estate, 2024", "registration": plate}
    assert other_car["insured_vehicle"] != data["policies"]["POL-2022"]["schedule"]["insured_vehicle"]
    assert data["xd_vehicles"][plate]["write_off_marker"] is not None and data["xd_vehicles"][plate]["keepers_before"] == 3
    last["endorsements"] = [change_of_vehicle("2026-11-22", other_car, "END-LAST-T")]
    car = build_vehicles(DAY, data["policies"], claims)[plate]
    assert (car["make"], car["year_of_manufacture"], car["write_off_marker"]) == ("Orrin Bay", 2024, None)
    last["endorsements"] = []
    data["policies"]["POL-2999"] = {**last, "policy_id": "POL-2999", "schedule": {**last["schedule"], **other_car}}
    car = build_vehicles(DAY, data["policies"], claims)[plate]
    assert (car["make"], car["write_off_marker"]) == ("Orrin Bay", None)


def test_the_guide_says_how_the_vehicle_register_follows_a_schedule():
    guide = (Path(__file__).resolve().parent.parent / "docs" / "make-it-your-own.md").read_text(encoding="utf-8")
    row = next(line for line in guide.splitlines() if "`seed_data_services.py`" in line)
    for words in ("except the watchlist, which is a list of its own (`WATCHLIST`)",
                  "every registration a motor schedule has named up to the insurer date",
                  "the car the schedule named on the date of the loss", "the same car with a new number plate",
                  "a correction of the same car", "puts another car on the policy, kept by the holder from that day",
                  "names again, word for word, a registration and a vehicle it named before is the car it named then",
                  "stay on the car the policy started with"):
        assert words in row, words


def test_the_claim_file_and_the_register_name_the_same_car(client, store):
    store.data["policies"]["POL-2004"]["endorsements"].append(change_of_vehicle("2026-11-10"))
    claims = {**store.data["claims"], **store.data["investigation_claims"], **store.data["leakage_claims"]}
    store.data["xd_vehicles"] = build_vehicles(DAY, store.data["policies"], claims)
    r = client.get(f"/claims/claims/{THEFT}", headers=H)
    assert r.status_code == 200, r.text
    registration = r.json()["insured_vehicle_registration"]
    assert registration == NEW and "Orrin Bay 2.0 estate, 2024" in r.json()["insured_item"]
    v = client.get(f"/data/vehicles/{registration}", headers=H)
    assert v.status_code == 200, v.text
    assert r.json()["insured_item"].startswith(f"{v.json()['make']} {v.json()['model']}, {v.json()['year_of_manufacture']}")
    assert v.json()["stolen_marker"]["recorded_on"] == "2026-11-20"
    assert client.get(f"/data/vehicles/{OLD}", headers=H).json()["stolen_marker"] is None

"""The registry: the fixed register every other system reads. Every count of the area file, the reads, the 404s, the
container check digit and the helpers other systems import."""
from datetime import date
from pathlib import Path

from port_demo import seed_registry as rg
from port_demo.seed import build_all
from conftest import H, TODAY

ROOT = Path(__file__).resolve().parent.parent
ALL_OPS = {"list_parties", "get_party", "list_vessels", "get_vessel", "list_locations", "get_location", "list_drivers",
           "get_driver", "list_vehicles", "get_vehicle", "check_container_number",
           "list_staff", "get_staff_member"}


def get(client, path, status=200):
    r = client.get(f"/registry{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def test_the_operations_all_read(client):
    doc = client.get("/registry/openapi.json").json()
    ops = {op["operationId"]: m for item in doc["paths"].values() for m, op in item.items()}
    assert set(ops) == ALL_OPS and set(ops.values()) == {"get"}


def test_the_register_holds_what_the_area_file_fixes(client):
    parties = get(client, "/parties")["items"]
    assert [p["id"] for p in parties] == ([f"PTY-{n}" for n in range(1101, 1141)] + [f"PTY-{n}" for n in range(1150, 1170)]
                                          + [f"PTY-{n}" for n in range(1170, 1186)])
    assert get(client, "/parties/PTY-1106")["kind"] == "vessel operator (cable laying)"
    assert get(client, "/parties", ) and len(get(client, "/vessels")["items"]) == 20
    assert {x["id"] for x in get(client, "/locations?kind=berth")["items"]} == {f"BER-3{n}" for n in range(1, 7)}
    blocks = get(client, "/locations?kind=yard block")["items"]
    assert len(blocks) == 10 and sum(b["reefer_plugs"] for b in blocks) == 180
    codes = get(client, "/locations?kind=location code")["items"]
    assert [c["code"] for c in codes] == ["QMILV", "QMRWD", "QMNGZ"]
    assert get(client, "/locations")["quay_cranes_in_all"] == 10
    assert get(client, "/locations/WHS-41")["pallet_positions"] == 4800
    assert get(client, "/locations/QMRWD")["functions"] == ["rail terminal", "road terminal"]
    assert len(get(client, "/drivers")["items"]) == 21 and len(get(client, "/vehicles")["items"]) == 20
    assert get(client, "/drivers/DRV-640")["name"] == "Ulla Brenner" and get(client, "/parties/PTY-1185")["kind"] == "customer"
    trained = get(client, "/drivers?dangerous_goods_trained=true")["items"]
    assert [x["id"] for x in trained] == ["DRV-601", "DRV-602", "DRV-605", "DRV-608", "DRV-611", "DRV-615", "DRV-618"]
    assert [x["id"] for x in get(client, "/vehicles?owner=own fleet")["items"]] == [f"VEH-{n}" for n in range(701, 717)]
    assert get(client, "/vehicles/VEH-707")["dangerous_goods_equipped"] is True
    assert get(client, "/vehicles/VEH-719")["gross_combined_tonnes"] == 18


def test_reads_work_out_what_the_register_implies(client):
    assert get(client, "/parties/PTY-1104")["added_by_the_operator"]["vessels_operated"] == [
        "VSL-204", "VSL-206", "VSL-208", "VSL-213", "VSL-218"]
    assert get(client, "/parties/PTY-1129")["added_by_the_operator"]["drivers_employed"] == ["DRV-615", "DRV-616"]
    tarn = get(client, "/vessels/VSL-215")["added_by_the_operator"]
    assert tarn["berths_long_enough"] == [] and "longer than every berth" in tarn["sentence"]
    assert get(client, "/vessels/VSL-201")["added_by_the_operator"]["berths_long_enough"] == ["BER-31", "BER-32"]
    assert get(client, "/drivers/DRV-618")["added_by_the_operator"]["employer_in_words"] == "Swanmere Logistics (PTY-1131)"


def test_a_search_matches_any_word_and_an_empty_one_says_so(client):
    found = get(client, "/parties?q=Corvane Teskar")["items"]
    assert [p["id"] for p in found] == ["PTY-1101", "PTY-1104"]
    assert len(get(client, "/parties?kind=customer")["items"]) == 53
    assert len(get(client, "/parties?kind=carrier")["items"]) == 6
    none = get(client, "/parties?q=nobody")
    assert none["count"] == 0 and "holds no party" in none["sentence"]


def test_records_not_held_are_404s_that_write_out_the_id(client):
    for path, ident in (("/parties/PTY-1199", "PTY-1199"), ("/parties/NOPE", "NOPE"), ("/vessels/VSL-299", "VSL-299"),
                        ("/locations/BLK-F9", "BLK-F9"), ("/drivers/DRV-699", "DRV-699"), ("/vehicles/VEH-799", "VEH-799")):
        assert ident in get(client, path, 404)["detail"]


def test_the_container_check_digit_is_the_standard_one(client):
    assert rg.check_digit("CSQU", "305438") == 3  # the standard's own worked example
    for number in ("ILVU 400311 1", "ILVU 400501 1", "ILVU 400567 0", "ILVU 400578 9", "ILVU 410234 6", "ILVU 410245 4"):
        assert rg.container_number(number[:4], number[5:11]) == number
    good = get(client, "/container-numbers/ilvu-4003111")
    assert good["written"] == "ILVU 400311 1" and good["check_digit_right"] is True
    bad = get(client, "/container-numbers/ILVU 400311 7")
    assert bad["check_digit_right"] is False and bad["check_digit_worked_out"] == 1 and "would be ILVU 400311 1" in bad["sentence"]
    assert get(client, "/container-numbers/12345")["check_digit_right"] is None


def test_the_helpers_read_with_get_and_work_while_a_set_is_empty():
    d = build_all(date.fromisoformat(TODAY))
    assert rg.name_of(d, "pty-1101") == "Corvane Line" and rg.named(d, "BER-36") == "Lay-by Quay (BER-36)"
    assert rg.party_of({}, "PTY-1101") is None and rg.vessel_of({}, None) is None and rg.name_of({}, "X") is None
    assert rg.kind_of(d, "PTY-1125") == "customs broker" and len(rg.berths(d)) == 6 and len(rg.yard_blocks(d)) == 10
    assert rg.read_container_number("ILVU4003111")["check_digit_right"] is True


def test_the_scenarios_section_names_the_register():
    text = (ROOT / "scenarios" / "registry.md").read_text(encoding="utf-8")
    assert text.startswith("## Registry (system: registry)")
    for ident in ("PTY-1101", "PTY-1140", "PTY-1199", "VSL-215", "BER-36", "BLK-F1", "WHS-41", "DEP-59", "QMNGZ", "DRV-620",
                  "VEH-720", "ILVU 400311 1"):
        assert ident in text, ident
    assert "| registry | /registry |" in (ROOT / "scenarios" / "registry-readme.md").read_text(encoding="utf-8")

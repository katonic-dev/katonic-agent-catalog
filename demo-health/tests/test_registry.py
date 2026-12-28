"""The registry: the fixed register every system reads. Its reads, its helpers and its notes."""
from datetime import date
from pathlib import Path

from health_demo.seed import build_all
from health_demo.seed_registry import age_on, cover_on, flag_of
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
ROOT = Path(__file__).resolve().parent.parent
ALL_OPS = {"list_patients", "get_patient", "list_practitioners", "get_practitioner", "list_locations", "get_location",
           "list_organisations", "get_organisation", "get_decision_rules"}


def get(client, path, status=200):
    r = client.get(f"/registry{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def test_the_register_holds_what_the_area_file_fixes():
    d = build_all(TODAY_D)
    assert [p for p in d["rg_patients"]] == [f"PAT-{n}" for n in range(1101, 1141)] + [f"PAT-{n}" for n in range(1150, 1170)] + [
        f"PAT-{n}" for n in range(1170, 1191)]
    assert list(d["rg_practitioners"]) == [f"PRC-{n}" for n in range(201, 231)] + [f"PRC-{n}" for n in range(298, 290, -1)] + [
        f"PRC-{n}" for n in range(240, 255)]
    assert list(d["rg_organisations"]) == [f"ORG-{n}" for n in range(501, 521)]
    beds = [x for x in d["rg_locations"].values() if x["kind"] == "bed"]
    assert len(beds) == 130 and {x["ward_id"] for x in beds} == {f"WRD-3{n}" for n in range(1, 7)}
    assert "BED-3618" in d["rg_locations"] and "BED-3619" not in d["rg_locations"]
    assert [x["id"] for x in d["rg_locations"].values() if x["kind"] == "clinic"] == ["CLN-41", "CLN-42", "CLN-43"]
    flagged = {p["id"]: p["flag_kind"] for p in d["rg_patients"].values() if p["flag_kind"]}
    assert flagged == {"PAT-1105": "safeguarding", "PAT-1114": "vulnerability", "PAT-1122": "safeguarding",
                       "PAT-1153": "vulnerability", "PAT-1159": "vulnerability", "PAT-1167": "vulnerability",
                       "PAT-1171": "safeguarding", "PAT-1186": "vulnerability", "PAT-1190": "vulnerability"}


def test_dates_of_birth_ages_and_covers_as_the_cases_need():
    d = build_all(TODAY_D)
    p = d["rg_patients"]
    assert p["PAT-1101"]["date_of_birth"] == "1968-03-04" and age_on(p["PAT-1101"], "2026-11-27") == 58
    assert p["PAT-1105"]["date_of_birth"] == "2010-11-21" and age_on(p["PAT-1105"], "2026-11-21") == 16
    assert age_on(p["PAT-1105"], "2026-11-20") == 15
    assert cover_on(p["PAT-1106"], "2026-11-25")["payer_id"] == "ORG-503" and cover_on(p["PAT-1106"], "2026-11-26") is None
    assert cover_on(p["PAT-1118"], TODAY)["kind"] == "self-pay"
    assert flag_of(d, "PAT-1101") is None and flag_of(d, "PAT-1122")["reason"].startswith("a safeguarding concern")


def test_the_plain_read_of_a_patient_answers_with_the_id_and_what_was_worked_out(client):
    b = get(client, "/patients/pat-1106")
    assert b["id"] == "PAT-1106" and b["added_by_the_organisation"]["cover_today"] is None
    assert b["added_by_the_organisation"]["cover_sentence"] == ("PAT-1106 has no cover in force on 30 Nov 2026. The last cover, "
                                                                "with Tallowby Mutual Health (ORG-503), ended on 25 Nov 2026.")
    b = get(client, "/patients/PAT-1114")
    assert b["added_by_the_organisation"]["flag_sentence"] == (
        "The register holds a vulnerability flag for PAT-1114 Ruben Fairweather: \"a learning disability; letters in easy "
        "read and a phone call to his carer\".")
    assert get(client, "/patients/PAT-1105")["added_by_the_organisation"]["age_in_whole_years"] == 16


def test_a_record_not_held_is_a_404_that_writes_out_the_id(client):
    for path, kind, ident in (("/patients/PAT-1199", "patient", "PAT-1199"), ("/practitioners/PRC-299", "practitioner", "PRC-299"),
                              ("/locations/BED-3999", "location", "BED-3999"), ("/organisations/ORG-599", "organisation", "ORG-599")):
        b = get(client, path, 404)
        assert b["detail"].startswith(f"No {kind} with id {ident}.") and b["applied"] is False


def test_the_lists_and_a_search_that_matches_any_word(client):
    assert get(client, "/patients")["count"] == 81
    assert [p["id"] for p in get(client, "/patients?q=hester zebra rowe")["items"]] == ["PAT-1101", "PAT-1140"]
    assert [p["id"] for p in get(client, "/patients?flagged_only=true")["items"]] == ["PAT-1105", "PAT-1114", "PAT-1122", "PAT-1153", "PAT-1159", "PAT-1167",
                                                                               "PAT-1171", "PAT-1186", "PAT-1190"]
    none = get(client, "/patients?q=zebra")
    assert none["count"] == 0 and none["sentence"] == "Looked for: any of the words zebra. The register holds no patient that matches."
    assert [x["id"] for x in get(client, "/practitioners?role=ward manager")["items"]] == [f"PRC-21{n}" for n in range(3, 9)]
    assert [x["id"] for x in get(client, "/practitioners?specialty=cardiology")["items"]] == ["PRC-203", "PRC-229"]
    assert get(client, "/locations?ward_id=WRD-35")["count"] == 16 and get(client, "/locations?kind=ward")["count"] == 6
    assert get(client, "/locations/WRD-34")["added_by_the_organisation"]["ward_manager"] == "Owain Petch"
    assert get(client, "/organisations?kind=payer")["count"] == 3
    assert get(client, "/organisations?kind=referring practice")["count"] == 12
    assert get(client, "/organisations/ORG-516")["kind"] == "care home"


def test_the_operations_and_their_summaries(client):
    doc = client.get("/registry/openapi.json").json()
    ops = {op["operationId"]: (m, op["summary"]) for item in doc["paths"].values() for m, op in item.items()}
    assert set(ops) == ALL_OPS and all(m == "get" for m, _ in ops.values())


def test_the_scenarios_section_and_the_note():
    text = (ROOT / "scenarios" / "registry.md").read_text(encoding="utf-8")
    assert text.startswith("## Registry (system: registry)")
    for figure in ("PAT-1105", "PAT-1114", "PAT-1122", "PAT-1199", "BED-3101", "130 beds", "PRC-228"):
        assert figure in text, figure
    assert "| registry | /registry |" in (ROOT / "scenarios" / "registry-readme.md").read_text(encoding="utf-8")

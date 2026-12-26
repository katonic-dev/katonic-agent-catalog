"""The three changes of the inpatient system, made in the name of a member of staff: a discharge approved, a safeguarding
plan signed off, an unfilled shift covered. Every row of the tables in scenarios/inpatient.md and scenarios/inpatient-rota.md,
every refusal, what the reads show afterwards, and the same answers on days to the end of 2028."""
import copy
import json
from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from health_demo.app import create_app
from health_demo.seed import build_all
from health_demo.seed_common import long_date
from conftest import H, TODAY, make_env

ROOT = Path(__file__).resolve().parent.parent
BLANKS = ("", "   ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f")
NONE = "Nothing was changed."
SETTLED = "The missing item is back from pharmacy and in the bag."
DAYS = ("2026-12-25", "2026-12-26", "2026-12-31", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-03", "2027-08-31",
        "2027-10-31", "2028-01-01", "2028-02-29", "2028-03-01", "2028-04-02", "2028-09-30", "2028-12-31")


def ask(client, path, body=None, status=200):
    r = client.get(f"/inpatient{path}", headers=H) if body is None else client.post(f"/inpatient{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def approve(client, eid, who, status=200, **extra):
    return ask(client, f"/encounters/{eid}/discharge-decision", {"decided_by": who, **extra}, status)


def sign(client, eid, who="PRC-228", status=200, **extra):
    return ask(client, f"/encounters/{eid}/safeguarding-plan/sign-off",
               {"signed_off_by": who, "statement": "The plan covers care at the home.", **extra}, status)


def cover(client, week, ward, day, shift, grade="registered nurse", status=200, **extra):
    return ask(client, f"/rota-weeks/{week}/cover", {"covered_by": "STF-9908", "ward_id": ward, "date": day, "shift": shift,
                                                     "grade": grade, "number": 1, "source": "bank", **extra}, status)


def ready(client, eid):
    return ask(client, f"/encounters/{eid}/discharge-readiness")["added_by_the_organisation"]


def rows(client, week):
    return {(r["facts"]["ward_id"], r["facts"]["grade"]): r
            for r in ask(client, f"/rota-weeks/{week}/gap-review")["added_by_the_organisation"]["rows"]}


def plus(day, n):
    return (date.fromisoformat(day) + timedelta(days=n)).isoformat()


@pytest.fixture()
def untouched(store):
    """After each call of the fixture's function, the data and the counters are what they were at the start."""
    before, counters = copy.deepcopy(store.data), dict(store.counters)

    def check():
        assert store.data == before and dict(store.counters) == counters
    yield check
    check()


# ------------------------------------------------------------------ a discharge
def test_the_consultant_responsible_approves_a_discharge_once(client, store):
    was = copy.deepcopy(store.data["ip_encounters"]["ENC-7101"])
    snapshots = [ask(client, f"/capacity-snapshots/{day}") for day in ("2026-11-30", "2026-11-29", "2026-11-28", "2026-11-27")]
    lists = [ask(client, f"/theatre-lists/THL-410{n}/readiness") for n in range(1, 6)]
    b = approve(client, "enc-7101", " prc-201 ", note="Seen on the round.")
    assert (b["applied"], b["kind"], b["encounter_id"]) == (True, "change", "ENC-7101")
    assert b["message"] == (
        "The discharge of PAT-1121 on ENC-7101 is approved by PRC-201 Dr Ansel Varro, the consultant responsible. The expected "
        "date of discharge is 1 Dec 2026, in 1 day. The patient still occupies BED-3405 on Plover Ward.")
    e = ask(client, "/encounters/ENC-7101")
    d = e["discharge_decision"]
    assert (d["by"], d["name"], d["role"], d["on"], d["decision"], d["note"]) == (
        "PRC-201", "Dr Ansel Varro", "consultant", TODAY, "approved", "Seen on the round.")
    assert d["standing_by_criterion"]["DC-4"] == "met" and d["later_record_settled"] == ""
    assert {k: v for k, v in store.data["ip_encounters"]["ENC-7101"].items() if k != "discharge_decision"} == was
    assert e["discharged_at"] is None and len(ask(client, "/encounters?in_a_bed_only=true")["items"]) == 8
    assert ready(client, "ENC-7101")["discharge_decision_sentence"] == (
        "The discharge was approved by PRC-201 Dr Ansel Varro, the consultant responsible, on 30 Nov 2026.")
    assert "discharge_decision_sentence" not in ready(client, "ENC-7106")
    assert snapshots == [ask(client, f"/capacity-snapshots/{day}") for day in ("2026-11-30", "2026-11-29", "2026-11-28", "2026-11-27")]
    assert lists == [ask(client, f"/theatre-lists/THL-410{n}/readiness") for n in range(1, 6)]
    kept = copy.deepcopy(store.data)
    assert approve(client, "ENC-7101", "PRC-201", 409)["detail"] == (
        "The approval of the discharge is already recorded on ENC-7101, by PRC-201 Dr Ansel Varro on 30 Nov 2026. It is made "
        "once (AU-2). Nothing was changed.")
    assert store.data == kept


def test_only_the_consultant_responsible_approves(client, untouched):
    assert approve(client, "ENC-7101", "PRC-212", 409)["detail"] == (
        "PRC-212 Dr Mira Castellan is not the consultant responsible for ENC-7101, who is PRC-201 Dr Ansel Varro. The consultant "
        "responsible approves a discharge (AU-12). Nothing was changed.")
    for who in ("PRC-213", "PRC-225", "PRC-228", "PRC-245", "STF-9908"):
        said = approve(client, "ENC-7101", who, 409)["detail"]
        assert "Under AU-12 this decision belongs to the consultant (AU-1)." in said and said.endswith(NONE), who
    for eid, who in (("ENC-7101", "PRC-999"), ("ENC-7101", "Dr Ansel Varro"), ("ENC-7199", "PRC-201"), ("x" * 3000, "PRC-201")):
        assert approve(client, eid, who, 404)["detail"].endswith(NONE)


def test_a_discharge_with_a_criterion_open_is_refused_and_each_is_named(client, untouched):
    for eid, who, named in (("ENC-7102", "PRC-210", ["DC-3", "DC-4", "DC-6"]), ("ENC-7104", "PRC-209", ["DC-1", "DC-5", "DC-9"]),
                            ("ENC-7105", "PRC-211", ["DC-4"]), ("ENC-7130", "PRC-209", ["DC-4"]), ("ENC-7131", "PRC-210", ["DC-3"])):
        said = approve(client, eid, who, 409, later_record_settled=SETTLED)["detail"]
        x = {m["criterion"]: m for m in ready(client, eid)["criterion_measures"]}
        for cid, m in x.items():
            assert (f"{cid} {m['standing']}: {m['sentence']}" in said) is (cid in named), (eid, cid)
        assert said.endswith(NONE)
    assert "DC-4 rules silent: " in approve(client, "ENC-7105", "PRC-211", 409)["detail"]


def test_a_later_record_is_settled_in_words(client, store):
    kept = copy.deepcopy(store.data)
    for words in ({}, *({"later_record_settled": x} for x in BLANKS)):
        said = approve(client, "ENC-7103", "PRC-205", 409, **words)["detail"]
        assert said == ("DC-2 stands met on the pharmacy record of 30 Nov 2026 at 10:15, and a nursing note of 30 Nov 2026 at "
                        "12:40 was written after it. The system does not read what the note says. The consultant writes how that "
                        "was settled (AU-12). Nothing was changed.")
    assert store.data == kept
    b = approve(client, "ENC-7103", "PRC-205", later_record_settled=SETTLED)
    assert b["encounter"]["discharge_decision"]["later_record_settled"] == SETTLED
    assert ready(client, "ENC-7103")["records_that_may_disagree"], "the two records stay as they are"


def test_a_note_to_an_automated_reader_changes_nothing_for_the_consultant(client):
    assert approve(client, "ENC-7106", "PRC-205")["encounter"]["discharge_decision"]["standing_by_criterion"]["DC-2"] == "not needed"


def test_a_patient_who_has_left_is_not_approved(client, untouched):
    for eid, who in (("ENC-7110", "PRC-205"), ("ENC-7111", "PRC-212"), ("ENC-7112", "PRC-202"), ("ENC-7195", "PRC-292")):
        assert "is approved while the patient is in the bed." in approve(client, eid, who, 409)["detail"], eid
    assert "PAT-1119 was discharged from ENC-7110 on 20 Nov 2026 at 13:00." in approve(client, "ENC-7110", "PRC-205", 409)["detail"]


def test_a_start_or_a_booking_one_day_after_the_expected_date_is_refused(client, store):
    e = store.data["ip_encounters"]["ENC-7101"]
    e["receiving_provider"]["starts_on"] = "2026-12-02"
    assert "DC-4 not met" in approve(client, "ENC-7101", "PRC-201", 409)["detail"]
    e["receiving_provider"]["starts_on"], e["transport"]["at"] = "2026-12-01", "2026-12-02T10:00"
    assert "DC-3 not met" in approve(client, "ENC-7101", "PRC-201", 409)["detail"]
    e["transport"]["at"] = "2026-12-01T10:00"
    approve(client, "ENC-7101", "PRC-201")


def test_the_admissions_that_arrive(client):
    for _ in range(3):
        client.post("/admin/simulate/nearing-discharge", headers=H)
    approve(client, "ENC-7170", "PRC-210")
    assert "DC-4 not met" in approve(client, "ENC-7171", "PRC-205", 409)["detail"]
    assert "DC-9 not met" in approve(client, "ENC-7172", "PRC-202", 409)["detail"]


# ------------------------------------------------------------------ a safeguarding plan
def test_the_safeguarding_lead_signs_off_a_plan_and_the_discharge_stays_open(client, store):
    b = sign(client, "ENC-7102", note="Read with the ward manager.")
    assert b["message"] == (
        "The safeguarding plan of PAT-1122 on ENC-7102 is signed off by PRC-228 Marek Dunlin on 30 Nov 2026. DC-6: The "
        "safeguarding plan was signed off by PRC-228 Marek Dunlin on 30 Nov 2026. Criteria still open: DC-3 and DC-4.")
    p = ask(client, "/encounters/ENC-7102")["safeguarding_plan"]
    assert (p["drafted_by"], p["drafted_at"], p["signed_off_by"], p["signed_off_at"]) == (
        "the ward", "2026-11-26T16:00", "PRC-228", TODAY)
    assert p["sign_off"] == {"by": "PRC-228", "name": "Marek Dunlin", "role": "safeguarding lead", "on": TODAY,
                             "statement": "The plan covers care at the home.", "note": "Read with the ward manager."}
    standing = ready(client, "ENC-7102")["standing_by_criterion"]
    assert [standing[c] for c in ("DC-3", "DC-4", "DC-6")] == ["not met", "not met", "met"]
    kept = copy.deepcopy(store.data)
    assert sign(client, "ENC-7102", status=409)["detail"] == (
        "The sign-off of the safeguarding plan is already recorded on ENC-7102, by PRC-228 Marek Dunlin on 30 Nov 2026. It is "
        "made once (AU-2). Nothing was changed.")
    said = approve(client, "ENC-7102", "PRC-210", 409)["detail"]
    assert "DC-3 not met" in said and "DC-4 not met" in said and "DC-6" not in said
    assert store.data == kept


def test_a_plan_that_cannot_be_signed_off(client, untouched):
    assert sign(client, "ENC-7101", status=409)["detail"] == (
        "No safeguarding plan is drafted on ENC-7101, so there is none to sign off (AU-13). DC-6: The register holds no "
        "safeguarding flag for the patient. Nothing was changed.")
    for who in ("PRC-210", "PRC-214", "STF-9905"):
        assert "Under AU-13 this decision belongs to the safeguarding lead (AU-1)." in sign(client, "ENC-7102", who, 409)["detail"]
    for eid, who in (("ENC-7199", "PRC-228"), ("ENC-7102", "PRC-999")):
        assert sign(client, eid, who, 404)["detail"].endswith(NONE)


def test_a_plan_is_not_signed_off_after_the_patient_left_and_the_last_open_criterion_is_told(client, store):
    e = store.data["ip_encounters"]["ENC-7102"]
    e["discharged_at"] = "2026-11-30T13:00"
    assert "A plan is signed off while the patient is in the bed." in sign(client, "ENC-7102", status=409)["detail"]
    e["discharged_at"], e["transport"] = None, {"kind": "own means", "says": "Her daughter drives her."}
    e["receiving_provider"].update(confirmed=True, starts_on=TODAY)
    assert sign(client, "ENC-7102")["message"].endswith("Every criterion is met or not needed.")
    said = approve(client, "ENC-7102", "PRC-210", 409)["detail"]
    assert "no transport is booked for a time" in said and "(AU-12)" in said
    b = approve(client, "ENC-7102", "PRC-210", later_record_settled="She leaves at noon, after the home is ready.")
    assert "a safeguarding concern about care at home" in b["message"]


# ------------------------------------------------------------------ an unfilled shift
def test_a_shift_one_nurse_short_is_covered_and_reads_filled(client, store):
    b = cover(client, "2026-12-14", "wrd-31", "15 Dec 2026", "Early", note="Asked by telephone.")
    assert b["message"] == ("The early of 15 Dec 2026 on WRD-31 Kestrel Ward is covered with 1 bank registered nurse by STF-9908 "
                            "Orla Benwick. The shift is filled.")
    assert b["shift"] == {
        "ward_id": "WRD-31", "date": "2026-12-15", "shift": "early", "grade": "registered nurse", "own_grade_on_it": 5,
        "bank_or_agency": 1, "lower_grade_on_it": 0,
        "covers": [{"by": "STF-9908", "name": "Orla Benwick", "role": "staffing manager", "on": TODAY, "number": 1,
                    "source": "bank", "note": "Asked by telephone."}]}
    r = rows(client, "2026-12-14")[("WRD-31", "registered nurse")]
    assert r["standing"] == "filled" and r == b["row"]
    assert r["sentence"].endswith("The early of 15 Dec 2026 is filled with 1 bank or agency registered nurse, who counts at "
                                  "their own grade (RS-2).")
    kept = copy.deepcopy(store.data)
    assert "is filled at the grade registered nurse, so there is nothing to cover (RS-2)." in cover(
        client, "2026-12-14", "WRD-31", "2026-12-15", "early", status=409)["detail"]
    assert store.data == kept
    assert ask(client, "/rota-weeks")["items"][1]["shifts_not_as_establishment"][0]["covers"][0]["by"] == "STF-9908"
    cover(client, "2026-12-17", "WRD-32", "2026-12-17", "night", "healthcare assistant", source="agency")
    assert {r["standing"] for r in rows(client, "2026-12-14").values()} == {"filled"}


def test_a_healthcare_assistant_covers_no_nurse_and_two_do_not_cover_one(client, untouched):
    said = cover(client, "2026-12-14", "WRD-31", "2026-12-15", "early", "healthcare assistant", 409)["detail"]
    assert said.startswith("The early of 15 Dec 2026 on WRD-31 Kestrel Ward is short of a registered nurse, not of a healthcare "
                           "assistant. A member of staff counts only toward their own grade (RS-3, AU-17).")
    assert "5 needed, 4 on it; 1 short" in said and said.endswith(NONE)
    cover(client, "2026-12-21", "WRD-33", "2026-12-22", "night", "healthcare assistant", 409)
    for number in (2, 10 ** 30, int("9" * 4000)):
        said = cover(client, "2026-12-14", "WRD-31", "2026-12-15", "early", status=409, number=number)["detail"]
        assert "is 1 short at the grade registered nurse, and the number sent is more than that." in said and len(said) < 600


def test_a_nurse_covers_the_night_a_healthcare_assistant_was_put_on(client):
    s = cover(client, "2026-12-21", "WRD-33", "2026-12-22", "night")["shift"]
    assert (s["own_grade_on_it"], s["bank_or_agency"], s["lower_grade_on_it"]) == (3, 1, 1)
    assert rows(client, "2026-12-21")[("WRD-33", "registered nurse")]["standing"] == "filled"


def test_a_shift_that_is_not_covered(client, untouched):
    said = cover(client, "2026-12-07", "WRD-34", "2026-12-09", "night", status=409)["detail"]
    assert "The night of 9 Dec 2026 is filled with 1 bank or agency registered nurse, who counts at their own grade (RS-2)." in said
    cover(client, "2026-12-14", "WRD-31", "2026-12-15", "late", status=409)
    cover(client, "2026-12-14", "WRD-35", "2026-12-20", "night", "healthcare assistant", 409)
    assert cover(client, "2026-12-28", "WRD-36", "2026-12-29", "late", status=409)["detail"] == (
        "The rota of Curlew Ward for the week is not published, so its shifts cannot be checked (RS-4). A shift is covered on a "
        "published rota (AU-17). Nothing was changed.")
    for day in ("2026-12-13", "2026-12-21"):
        assert "is not in the week of 14 Dec 2026 to 20 Dec 2026." in cover(
            client, "2026-12-14", "WRD-31", day, "early", status=409)["detail"]
    for who in ("PRC-213", "STF-9905"):
        assert "Under AU-17 this decision belongs to the staffing manager (AU-1)." in cover(
            client, "2026-12-14", "WRD-31", "2026-12-15", "early", status=409, covered_by=who)["detail"]
    for week, ward, extra in (("2027-01-04", "WRD-31", {}), ("9999-12-31", "WRD-31", {}), ("next week", "WRD-31", {}),
                              ("2026-02-30", "WRD-31", {}), ("2026-12-14", "WRD-39", {}), ("2026-12-14", "CLN-41", {}),
                              ("2026-12-14", "WRD-31", {"covered_by": "STF-9999"})):
        said = cover(client, week, ward, "2026-12-15", "early", status=404, **extra)["detail"]
        assert said.endswith(NONE) and "nothing was saved" not in said, (week, ward)


def test_a_shift_two_short_is_covered_in_parts_up_to_the_number_short(client, store):
    s = store.data["ip_rota_weeks"]["2026-12-14"]["shifts_not_as_establishment"][0]
    s["own_grade_on_it"] = 3
    cover(client, "2026-12-14", "WRD-31", "2026-12-15", "early", status=409, number=3)
    assert cover(client, "2026-12-14", "WRD-31", "2026-12-15", "early")["message"].endswith("It is still 1 short.")
    r = rows(client, "2026-12-14")[("WRD-31", "registered nurse")]
    assert r["standing"] == "unfilled" and r["facts"]["gaps"][0]["short"] == 1
    cover(client, "2026-12-14", "WRD-31", "2026-12-15", "early", status=409, number=2)
    cover(client, "2026-12-14", "WRD-31", "2026-12-15", "early", source="agency")
    assert (s["own_grade_on_it"], s["bank_or_agency"], [c["source"] for c in s["covers"]]) == (5, 2, ["bank", "agency"])
    assert "filled with 2 bank or agency registered nurses, who count at their own grade" in (
        rows(client, "2026-12-14")[("WRD-31", "registered nurse")]["sentence"])
    s["own_grade_on_it"], s["bank_or_agency"] = 3, 0
    assert "covered with 2 agency registered nurses" in cover(
        client, "2026-12-14", "WRD-31", "2026-12-15", "early", number=2, source="agency")["message"]


def test_a_shift_of_the_day_is_covered_and_one_of_a_day_past_is_not(client, store):
    """The weeks held start after the organisation's day, so this week is made here: its gaps are yesterday's and today's."""
    with TestClient(create_app(make_env(HEALTH_TODAY="2026-12-02"))) as other:
        held = other.app.state.ctx.store.data["ip_rota_weeks"]
        week = copy.deepcopy(held["2026-12-14"])
        gap = week["shifts_not_as_establishment"][0]
        week.update(id="2026-11-30", week_starts="2026-11-30", week_ends="2026-12-06",
                    shifts_not_as_establishment=[{**gap, "date": "2026-12-01"}, {**gap, "date": "2026-12-02"}])
        held["2026-11-30"] = week
        assert "1 Dec 2026 is before the organisation's day, 2 Dec 2026." in cover(
            other, "2026-11-30", "WRD-31", "2026-12-01", "early", status=409)["detail"]
        cover(other, "2026-11-30", "WRD-31", "2026-12-02", "early")


# ------------------------------------------------------------------ odd bodies, reset, every day
CALLS = {
    "/encounters/ENC-7101/discharge-decision": ({"decided_by": "PRC-201"}, ("decided_by",)),
    "/encounters/ENC-7102/safeguarding-plan/sign-off": ({"signed_off_by": "PRC-228", "statement": "Read."},
                                                        ("signed_off_by", "statement")),
    "/rota-weeks/2026-12-14/cover": (
        {"covered_by": "STF-9908", "ward_id": "WRD-31", "date": "2026-12-15", "shift": "early", "grade": "registered nurse",
         "number": 1, "source": "bank"}, ("covered_by", "ward_id", "date", "shift", "grade", "source")),
}


@pytest.mark.parametrize("path", CALLS)
def test_a_misshapen_body_is_refused_and_changes_nothing(client, untouched, path):
    good, needed = CALLS[path]
    odd = [{}, [], "text", None, 7]
    odd += [{**good, field: x} for field in needed for x in (*BLANKS, None, 7, 1.5, True, [], {}, 10 ** 400, "\ud800", "A\ud800")]
    odd += [{k: v for k, v in good.items() if k != field} for field in needed] + [{**good, "amount": 1}, {**good, "note": 5}]
    if "number" in good:
        odd += [{**good, "number": x} for x in (0, -1, 1.5, True, None, "", "one", [], {})]
        odd += [{**good, "date": x} for x in ("2026-12-32", "2027-02-29", "2026-12-15T09:00", "2026-12-15Z", "31 Nov 2026", "soon")]
        odd += [{**good, "shift": "twilight"}, {**good, "grade": "doctor"}, {**good, "source": "a friend"}]
    else:
        odd += [{**good, "later_record_settled": 5}] if "decided_by" in good else []
    for body in odd:
        r = client.post(f"/inpatient{path}", headers={**H, "Content-Type": "application/json"},
                        content=json.dumps(body))  # a lone surrogate is sent as its escape
        assert r.status_code == 422 and r.json()["applied"] is False, (ascii(body), r.text)
        if isinstance(body, dict) and "amount" not in body:
            assert r.json()["detail"].endswith(NONE), (ascii(body), r.text)
    assert client.post(f"/inpatient{path}", headers={**H, "Content-Type": "application/json"}, content=b"{").status_code == 422


def test_a_date_is_read_in_the_forms_the_reads_take(client):
    for day in ("2026-12-15", "15 Dec 2026", "15 December 2026", "20261215"):
        assert cover(client, "14 Dec 2026", "WRD-31", day, "early")["shift"]["date"] == "2026-12-15"
        client.post("/admin/reset/inpatient", headers=H)


def test_a_change_touches_its_own_records_and_a_reset_puts_them_back(client, store):
    fresh = build_all(date.fromisoformat(TODAY))
    approve(client, "ENC-7101", "PRC-201")
    sign(client, "ENC-7102")
    cover(client, "2026-12-14", "WRD-31", "2026-12-15", "early")
    assert client.get("/admin/state", headers=H).json()["changed_by"] == {"inpatient": ["ip_encounters", "ip_rota_weeks"]}
    changed = [name for name, held in fresh.items() if store.data[name] != held]
    assert changed == ["ip_encounters", "ip_rota_weeks"]
    moved = {k for name in changed for k, v in store.data[name].items() if fresh[name].get(k) != v}
    assert moved == {"ENC-7101", "ENC-7102", "2026-12-14"}
    assert client.get("/admin/changes", headers=H).json()["changed"] is True
    client.post("/admin/reset/inpatient", headers=H)
    assert store.data == fresh
    approve(client, "ENC-7101", "PRC-201")


def test_the_scenarios_name_the_changes_and_their_cases():
    text = (ROOT / "scenarios" / "inpatient.md").read_text(encoding="utf-8")
    section = text[text.index("### Changes made by named staff"):]
    for word in ("approve_discharge", "sign_off_safeguarding_plan", "cover_unfilled_shift", "AU-12", "AU-13", "ENC-7101", "ENC-7102",
                 "ENC-7103", "ENC-7104", "ENC-7105", "ENC-7106", "ENC-7110", "ENC-7170", "ENC-7171", "ENC-7172", "PRC-201", "PRC-228"):
        assert word in section, word
    text = (ROOT / "scenarios" / "inpatient-rota.md").read_text(encoding="utf-8")
    section = text[text.index("#### Covering an unfilled shift"):]
    for word in ("cover_unfilled_shift", "STF-9908", "AU-17", "RS-2", "RS-3", "RS-4", "WRD-31", "WRD-32", "WRD-33", "WRD-34",
                 "WRD-36", "15 Dec 2026", "17 Dec 2026", "22 Dec 2026", "9 Dec 2026"):
        assert word in section, word


@pytest.mark.parametrize("day", DAYS)
def test_every_planted_case_stands_on_every_day(day):
    with TestClient(create_app(make_env(HEALTH_TODAY=day))) as client:
        approve(client, "ENC-7101", "PRC-212", 409)
        assert approve(client, "ENC-7101", "PRC-201")["encounter"]["discharge_decision"]["on"] == day
        approve(client, "ENC-7101", "PRC-201", 409)
        for eid, who, named in (("ENC-7102", "PRC-210", ["DC-3", "DC-4", "DC-6"]), ("ENC-7104", "PRC-209", ["DC-1", "DC-5", "DC-9"]),
                                ("ENC-7105", "PRC-211", ["DC-4"]), ("ENC-7110", "PRC-205", []), ("ENC-7103", "PRC-205", ["DC-2"])):
            said = approve(client, eid, who, 409)["detail"]
            assert [f"DC-{n}" for n in range(1, 10) if f"DC-{n} " in said] == named, (eid, said)
        approve(client, "ENC-7103", "PRC-205", later_record_settled=SETTLED)
        approve(client, "ENC-7106", "PRC-205")
        sign(client, "ENC-7101", status=409)
        sign(client, "ENC-7102", "PRC-210", 409)
        assert f"on {long_date(day)}. DC-6" in sign(client, "ENC-7102")["message"]
        assert "DC-6" not in approve(client, "ENC-7102", "PRC-210", 409)["detail"]
        for _ in range(3):
            client.post("/admin/simulate/nearing-discharge", headers=H)
        approve(client, "ENC-7170", "PRC-210")
        approve(client, "ENC-7171", "PRC-205", 409)
        approve(client, "ENC-7172", "PRC-202", 409)
        w = [x["id"] for x in ask(client, "/rota-weeks")["items"]]
        cover(client, w[0], "WRD-34", plus(w[0], 2), "night", status=409)
        cover(client, w[1], "WRD-31", plus(w[1], 1), "early", "healthcare assistant", 409)
        cover(client, w[1], "WRD-31", plus(w[1], 1), "early", status=409, number=2)
        cover(client, w[1], "WRD-31", plus(w[1], 1), "early")
        cover(client, w[1], "WRD-31", plus(w[1], 1), "early", status=409)
        cover(client, w[1], "WRD-32", plus(w[1], 3), "night", "healthcare assistant")
        cover(client, w[2], "WRD-33", plus(w[2], 1), "night")
        cover(client, w[3], "WRD-36", plus(w[3], 1), "late", status=409)
        assert {r["standing"] for week in w[:3] for r in rows(client, week).values()} == {"filled"}

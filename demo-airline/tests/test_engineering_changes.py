"""The engineering system, the changes of a named person: the filing of a mandatory occurrence with the authority, the
extension of a deferral and the closure of a deferred defect. The right answers of scenarios/engineering.md proved
against the service."""
import json
from datetime import date

from change_checks import EVERY_DAY, SOME_DAYS, accepted, refused, set_day, state
from conftest import H

FILING = {"draft_version": 1, "filed_by": "Ilse Marrant", "role": "safety manager"}
EXTENSION = {"days": 5, "reason": "The light assembly is fitted at the next stop in Marlow Reach.",
             "granted_by": "Tobin Arkwell", "draft_version": 1}
CLOSURE = {"rectification": "Light assembly replaced and tested.", "certifying_signature": "CE-0417",
           "closed_by": "Tobin Arkwell"}
ROW = {"item": "x", "what_the_records_show": "x"}


def triaged(client, rid):
    body = {"rows": [{**ROW, "mark": "applies"}], "proposal": "for the safety manager, a mandatory report to file"}
    assert client.post(f"/engineering/safety-reports/{rid}/triages", json=body, headers=H).status_code == 200


def reviewed(client, aid):
    body = {"rows": [{**ROW, "mark": "due"}], "proposal": "for the maintenance controller, a deferral due today"}
    assert client.post(f"/engineering/aircraft/{aid}/deferral-reviews", json=body, headers=H).status_code == 200


def file_(rid):
    return f"/engineering/safety-reports/{rid}/authority-report"


def extend(did):
    return f"/engineering/deferred-defects/{did}/extension"


def close(did):
    return f"/engineering/deferred-defects/{did}/closure"


def get(client, path):
    r = client.get(f"/engineering{path}", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def rows(client, path):
    return {r["item"].split(" ")[0]: r for r in get(client, path)["added_by_the_system"]["rows"]}


def on_hand(store, part):
    return next(p["on_hand"] for p in store.data["en_stores"] if p["part_number"] == part)


def moved(before: str, store) -> set:
    """The record sets a change moved."""
    was, held = json.loads(before)[0], json.loads(state(store))[0]
    return {k for k in held if held[k] != was.get(k)}


# ------------------------------------------------------------------ the rules
def test_the_rules_are_listed_with_their_figures(client):
    got = get(client, "/control-rules")
    rules = {r["id"]: r for r in got["items"]}
    assert list(rules) == ["DER-1", "DER-2", "DER-3", "DER-4", "DER-5", "AOR-1", "AOR-2", "AOR-3"]
    assert rules["DER-3"]["most_days"] == {"B": 1, "C": 5, "D": 60}
    assert "category B, 1 day; category C, 5 days; category D, 60 days" in rules["DER-3"]["text"]
    assert rules["AOR-2"]["roles"] == ["safety manager"] and rules["AOR-3"]["file_within_days"] == 3


def test_the_extension_on_file_keeps_the_rules(store):
    x = store.data["en_defects"]["DFR-3141"]
    assert x["extension"]["days"] <= store.data["en_control_rules"]["DER-3"]["most_days"][x["category"]]


# ------------------------------------------------------------------ the filing with the authority
def test_a_report_on_its_last_day_is_filed_on_time_and_the_reads_show_it(client, store):
    triaged(client, "ASR-8102")
    before, others = state(store), get(client, "/safety-reports/ASR-8103/triage")
    a = accepted(client, file_("ASR-8102"), FILING)
    assert a["authority_report"] == {
        "reference": "AOF-8201", "by": "Ilse Marrant", "role": "safety manager", "on": "2026-11-30", "draft_version": 1,
        "criteria": ["SRT-3"], "last_day": "2026-11-30", "days_to_spare": 0, "standing": "on time"}
    assert "on the last day to file, 30 Nov 2026: on time, 0 days to spare" in a["message"]
    assert "nothing was sent" in a["message"]
    assert moved(before, store) == {"en_safety_reports"}
    case = get(client, "/safety-reports/ASR-8102/triage")
    row = case["added_by_the_system"]["rows"][2]
    assert row["standing"] == "applies" and row["facts"]["filed_as"] == "AOF-8201"
    assert "was filed with the authority on 30 Nov 2026 as AOF-8201, on time, by 30 Nov 2026." in row["sentence"]
    assert "due today" not in row["sentence"]
    assert case["authority_report"]["reference"] == "AOF-8201"
    listed = {x["id"]: x["authority_report"] for x in get(client, "/safety-reports")["items"]}
    assert listed["ASR-8102"] == "AOF-8201" and listed["ASR-8103"] is None
    assert get(client, "/safety-reports/ASR-8103/triage") == others


def test_the_triage_read_says_what_a_filed_report_carries(client):
    said = client.get("/engineering/openapi.json").json()["paths"]["/safety-reports/{report_id}/triage"]["get"]["description"]
    assert ("authority_report (its reference, who filed it, on which day, the criteria it applies under, the last day to file "
            "and its standing, on time or late)") in said


def test_an_accident_and_a_serious_incident_are_filed_with_days_to_spare(client):
    for rid, n, ref, spare, criteria in (("ASR-8103", 1, "AOF-8201", 1, ["SRT-2", "SRT-3"]),
                                         ("ASR-8104", 2, "AOF-8202", 2, ["SRT-1", "SRT-3"])):
        for _ in range(n):
            triaged(client, rid)
        filing = accepted(client, file_(rid), {**FILING, "draft_version": n})["authority_report"]
        assert (filing["reference"], filing["days_to_spare"], filing["criteria"]) == (ref, spare, criteria)
        assert filing["standing"] == "on time" and filing["draft_version"] == n


def test_a_report_is_filed_once(client, store):
    triaged(client, "ASR-8103")
    accepted(client, file_("ASR-8103"), FILING)
    for body in (FILING, {**FILING, "draft_version": 9}, {**FILING, "role": "safety officer"}):
        assert refused(client, store, file_("asr-8103"), body) == (
            "A report is filed once under AOR-2, and ASR-8103 was filed with the authority as AOF-8201 by Ilse Marrant on "
            "30 Nov 2026. Nothing was filed.")


def test_a_report_that_is_not_mandatory_or_cannot_be_told_is_not_filed(client, store):
    for rid, says in (("ASR-8101", "marked does not apply"), ("ASR-8106", "marked does not apply"),
                      ("ASR-8105", "marked cannot tell")):
        triaged(client, rid)  # a draft that marks the criterion as met changes nothing
        refused(client, store, file_(rid), FILING, "AOR-1", says)


def test_only_the_safety_manager_files_and_a_saved_triage_is_needed(client, store):
    refused(client, store, file_("ASR-8102"), FILING, "no saved safety report triage with version 1: none is saved")
    triaged(client, "ASR-8102")
    refused(client, store, file_("ASR-8102"), {**FILING, "role": "safety officer"},
            "Filing with the authority needs the safety manager under AOR-2; the role given is safety officer")
    refused(client, store, file_("ASR-8102"), {**FILING, "draft_version": 2}, "version 2")
    refused(client, store, file_("ASR-8102"), {**FILING, "role": "captain"}, "body.role", status=422)
    accepted(client, file_("ASR-8102"), {**FILING, "role": "Safety-Manager"})


def test_a_filing_after_the_third_day_is_recorded_as_late(client, store):
    store.data["en_safety_reports"]["ASR-8102"]["occurred"] = "2026-11-26T07:35"
    triaged(client, "ASR-8102")
    a = accepted(client, file_("ASR-8102"), FILING)
    assert a["authority_report"]["standing"] == "late" and a["authority_report"]["days_to_spare"] == -1
    assert "1 day after the last day to file, 29 Nov 2026: late, and recorded as late under AOR-3" in a["message"]
    assert "as AOF-8201, late: the last day was 29 Nov 2026." in rows(client, "/safety-reports/ASR-8102/triage")["SRT-3"]["sentence"]


def test_a_report_that_arrives_is_filed(client):
    rid = client.post("/admin/simulate/safety-report", headers=H).json()["item_id"]
    triaged(client, rid)
    assert accepted(client, file_(rid), FILING)["authority_report"]["days_to_spare"] == 3


# ------------------------------------------------------------------ the extension
def test_a_deferral_is_extended_on_its_last_day_by_the_most_the_rule_allows(client, store):
    reviewed(client, "ACF-303")
    before = state(store)
    a = accepted(client, extend("DFR-3121"), EXTENSION)
    assert (a["last_day_before"], a["last_day"], a["days_left"], a["status"]) == ("2026-11-30", "2026-12-05", 5, "open")
    assert a["extension"] == {"granted_on": "2026-11-30", "days": 5, "by": "Tobin Arkwell", "reference": "EXT-3121-1",
                              "reason": EXTENSION["reason"], "draft_version": 1}
    assert a["next_planned_check"] == {"id": "CHK-9102", "planned_on": "2026-12-06", "falls_by_the_last_day": False,
                                       "days_after_the_last_day": 1}
    assert "5 days, exactly the most DER-3 allows for category C" in a["message"]
    assert "CHK-9102, is on 6 Dec 2026, 1 day after that last day, so the defect cannot wait for the check" in a["message"]
    assert moved(before, store) == {"en_defects"}
    row = rows(client, "/aircraft/ACF-303/deferral-review")["DFR-3121"]
    assert row["standing"] == "within limit" and row["facts"]["last_day"] == "2026-12-05" and row["facts"]["days_left"] == 5
    assert "extended by 5 days under EXT-3121-1, granted by Tobin Arkwell on 30 Nov 2026, to 5 Dec 2026" in row["sentence"]
    refused(client, store, extend("DFR-3121"), {**EXTENSION, "days": 1},
            "A deferral is extended once under DER-1", "EXT-3121-1, granted by Tobin Arkwell on 30 Nov 2026")


def test_the_extensions_the_rules_forbid(client, store):
    for aid in ("ACF-301", "ACF-302", "ACF-303", "ACF-304", "ACF-305"):
        reviewed(client, aid)
    refused(client, store, extend("DFR-3121"), {**EXTENSION, "days": 6},
            "An extension of category C is at most 5 days under DER-3, and 6 days were asked for")
    refused(client, store, extend("DFR-3111"), {**EXTENSION, "days": 1},
            "DER-2, and DFR-3111 is overdue: its last day was 28 Nov 2026, 2 days ago")
    refused(client, store, extend("DFR-3131"), {**EXTENSION, "days": 1}, "no deferral category recorded")
    refused(client, store, extend("DFR-3141"), {**EXTENSION, "days": 1},
            "EXT-3141-1, recorded by the maintenance controller on 27 Nov 2026")
    refused(client, store, extend("DFR-3103"), {**EXTENSION, "days": 1}, "DFR-3103 is closed already")
    refused(client, store, extend("DFR-3121"), {**EXTENSION, "draft_version": 2}, "ACF-303 has no saved deferral review with version 2")
    refused(client, store, extend("DFR-3151"), EXTENSION, "ACF-306 has no saved deferral review with version 1: none is saved")


def test_the_most_days_of_each_category_and_the_check_that_falls_by_the_last_day(client, store):
    for aid in ("ACF-301", "ACF-302", "ACF-304"):
        reviewed(client, aid)
    a = accepted(client, extend("DFR-3112"), {**EXTENSION, "days": 1})
    assert a["last_day"] == "2026-12-09" and a["next_planned_check"]["falls_by_the_last_day"] is True
    assert "4 days before that last day" in a["message"] and "exactly" not in a["message"]
    refused(client, store, extend("DFR-3132"), {**EXTENSION, "days": 61}, "category D is at most 60 days")
    assert accepted(client, extend("DFR-3132"), {**EXTENSION, "days": 60})["last_day"] == "2027-05-17"
    assert accepted(client, extend("DFR-3101"), EXTENSION)["next_planned_check"] is None
    x = store.data["en_defects"]["DFR-3111"]
    x["deferred_on"] = "2026-11-27"  # category B, on its last day
    refused(client, store, extend("DFR-3111"), {**EXTENSION, "days": 2}, "category B is at most 1 day under DER-3")
    assert accepted(client, extend("DFR-3111"), {**EXTENSION, "days": 1})["last_day"] == "2026-12-01"


def test_a_check_on_the_last_day_itself_is_within_the_deferral(client, store):
    store.data["en_planned_checks"]["CHK-9102"]["planned_on"] = "2026-12-05"
    reviewed(client, "ACF-303")
    a = accepted(client, extend("DFR-3121"), EXTENSION)
    assert a["next_planned_check"]["falls_by_the_last_day"] is True and "that last day itself, which is within" in a["message"]


# ------------------------------------------------------------------ the closure
def test_a_defect_is_closed_and_its_part_leaves_stores(client, store):
    others = get(client, "/aircraft/ACF-302/deferral-review")
    before = state(store)
    a = accepted(client, close("DFR-3121"), CLOSURE)
    assert a["status"] == "closed" and a["closure"]["certifying_signature"] == "CE-0417"
    assert a["closure"]["parts_taken"] == [{"part_number": "33-2215", "description": "cargo hold light assembly",
                                            "quantity": 1, "left_in_stores": 0}]
    assert "on the last day of its deferral, 30 Nov 2026, signed CE-0417" in a["message"]
    assert "It releases no aircraft to service." in a["message"]
    assert moved(before, store) == {"en_defects", "en_stores"}
    assert on_hand(store, "33-2215") == 0
    assert "DFR-3121" not in rows(client, "/planned-checks/CHK-9102/work-package")
    review = get(client, "/aircraft/ACF-303/deferral-review")["added_by_the_system"]
    assert review["rows"] == [] and "Closed and not counted: DFR-3121." in review["headline"]
    listed = get(client, "/deferred-defects?aircraft_id=ACF-303")["items"][0]
    assert listed["status"] == "closed" and listed["closure"]["by"] == "Tobin Arkwell"
    assert get(client, "/aircraft/ACF-302/deferral-review") == others
    assert refused(client, store, close("DFR-3121"), CLOSURE) == (
        "A deferred defect is closed once under DER-4, and DFR-3121 was closed by Tobin Arkwell on 30 Nov 2026. Nothing "
        "was changed.")
    reviewed(client, "ACF-303")
    refused(client, store, extend("DFR-3121"), EXTENSION, "DFR-3121 was closed by Tobin Arkwell")


def test_the_closures_the_rules_forbid(client, store):
    refused(client, store, close("DFR-3111"), CLOSURE,
            "DER-5: weather radar display unit (part 34-4410), 1 needed and 0 in stores")
    refused(client, store, close("DFR-3131"), CLOSURE, "No job card is held for DFR-3131")
    assert refused(client, store, close("DFR-3103"), CLOSURE) == (
        "A deferred defect is closed once under DER-4, and DFR-3103 is closed already. Nothing was changed.")


def test_a_defect_not_yet_due_and_an_overdue_one_with_its_part_are_closed(client, store):
    a = accepted(client, close("DFR-3112"), CLOSURE)
    assert "8 days before the last day of its deferral, 8 Dec 2026" in a["message"] and a["days_left"] == 8
    next(p for p in store.data["en_stores"] if p["part_number"] == "34-4410")["on_hand"] = 1
    a = accepted(client, close("DFR-3111"), CLOSURE)
    assert "2 days after the last day of its deferral, 28 Nov 2026" in a["message"]
    a = accepted(client, close("DFR-3141"), CLOSURE)  # measured on its extended last day
    assert a["last_day"] == "2026-12-03" and on_hand(store, "30-6120") == 1


def test_one_part_is_not_taken_when_another_is_short(client, store):
    card = {"source": "DFR-3121", "zone": "100", "estimated_hours": 0.5, "tools": [],
            "parts": [{"part_number": "33-2215", "quantity": 1}, {"part_number": "99-0000", "quantity": 2}]}
    store.data["en_job_cards"] = [card]
    refused(client, store, close("DFR-3121"), CLOSURE, "a part stores do not list (part 99-0000), 2 needed and 0 in stores")


def test_a_signature_of_another_form_is_refused(client, store):
    for odd in ("", "CE-417", "CE-04170", "XX-0417", "Tobin Arkwell", "CE-\u0660\u0664\u0661\u0667", None, 417, True):
        refused(client, store, close("DFR-3121"), {**CLOSURE, "certifying_signature": odd}, "body.certifying_signature", status=422)
    assert accepted(client, close("DFR-3121"), {**CLOSURE, "certifying_signature": " CE-0417 "})[
        "closure"]["certifying_signature"] == "CE-0417"


# ------------------------------------------------------------------ odd input, and every date
def test_odd_ids_and_odd_fields_are_refused(client, store):
    reviewed(client, "ACF-303")
    for did in ("DFR-3199", "x", "ACF-303", "%20", "DFR-3121%00", "\u00e9"):
        refused(client, store, extend(did), EXTENSION, "No deferred defect with id", status=404)
        refused(client, store, close(did), CLOSURE, "No deferred defect with id", status=404)
        refused(client, store, file_(did), FILING, "No safety report with id", status=404)
    for days in (0, -1, True, 1.5, "five", None, [5], {}):
        refused(client, store, extend("DFR-3121"), {**EXTENSION, "days": days}, "body.days", status=422)
    refused(client, store, extend("DFR-3121"), {**EXTENSION, "days": 10 ** 40}, "DER-3")
    for blank in ("", " ", "\t", "\u00a0", "-"):
        refused(client, store, extend("DFR-3121"), {**EXTENSION, "reason": blank}, "body.reason", status=422)
        refused(client, store, close("DFR-3121"), {**CLOSURE, "rectification": blank}, "body.rectification", status=422)
    for path, body in ((extend("DFR-3121"), EXTENSION), (close("DFR-3121"), CLOSURE), (file_("ASR-8102"), FILING)):
        for field in body:
            refused(client, store, path, {k: v for k, v in body.items() if k != field}, f"body.{field}", status=422)
        refused(client, store, path, {**body, "amount": 1}, "amount", status=422)


def test_the_cases_hold_on_other_dates(client, store):
    some = {date(2026, 12, 31), date(2027, 1, 1), date(2027, 3, 31), date(2027, 4, 3), date(2028, 2, 29), date(2028, 4, 1)}
    for day in sorted(some | set(SOME_DAYS[::8]) | {EVERY_DAY[0], EVERY_DAY[-1]}):
        set_day(store, day)
        check_the_cases(client, store)


def check_the_cases(client, store):
    """Every planted case, allowed and refused, on the date the company stands on."""
    for rid in ("ASR-8101", "ASR-8102", "ASR-8103", "ASR-8104", "ASR-8105", "ASR-8106"):
        triaged(client, rid)
    for rid in ("ASR-8101", "ASR-8105", "ASR-8106"):
        refused(client, store, file_(rid), FILING, "AOR-1")
    spare = [accepted(client, file_(r), FILING)["authority_report"]["days_to_spare"] for r in ("ASR-8102", "ASR-8103", "ASR-8104")]
    assert spare == [0, 1, 2]
    for aid in ("ACF-301", "ACF-302", "ACF-303", "ACF-304", "ACF-305"):
        reviewed(client, aid)
    for did, days, says in (("DFR-3121", 6, "DER-3"), ("DFR-3111", 1, "2 days ago"), ("DFR-3131", 1, "no deferral category"),
                            ("DFR-3141", 1, "DER-1"), ("DFR-3103", 1, "closed already")):
        refused(client, store, extend(did), {**EXTENSION, "days": days}, says)
    got = accepted(client, extend("DFR-3121"), EXTENSION)
    assert got["days_left"] == 5 and got["next_planned_check"]["days_after_the_last_day"] == 1
    for did, says in (("DFR-3111", "0 in stores"), ("DFR-3131", "No job card"), ("DFR-3103", "closed already")):
        refused(client, store, close(did), CLOSURE, says)
    accepted(client, close("DFR-3121"), CLOSURE)
    assert accepted(client, close("DFR-3112"), CLOSURE)["days_left"] == 8

"""The changes of the master data hub: decide_match_pair and decide_code_list_version, on the cases DTMB-304, DTRL-604 and
DTRL-605 that SCENARIOS.md gives."""
import json

import pytest

import decided_records as R
from decided_records import get, mcp, refused, save, send, standings
from conftest import H, TODAY

STEWARD, OTHER = "EMP-3732", "EMP-3737"  # Arthek Bosustow, master data steward; Cubert Trewartha, data steward
MATCH, PAIRS = "/masterdata/match-reviews/DTMB-304/review", "/masterdata/match-reviews/DTMB-304/pairs/%s/decision"
LOOK = "for the steward, look at each unclear pair, then merge or keep each pair"
TAKE = "for the reference data owner, take or hold the new version from the changes listed"
WHY = "The boatyard confirmed it by phone."


def proposal(client, review="DTMB-304", **marks) -> int:
    return save(client, f"/masterdata/match-reviews/{review}/review", f"/masterdata/match-reviews/{review}/proposals", LOOK, **marks)


def change_list(client, review, **marks) -> int:
    return save(client, f"/masterdata/code-list-reviews/{review}/review", f"/masterdata/code-list-reviews/{review}/change-lists", TAKE, **marks)


def pair(**more) -> dict:
    return {"decided_by": STEWARD, "draft_version": 1, "decision": "merge", **more}


KEEP = {"decided_by": STEWARD, "draft_version": 1, "decision": "keep"}


# ------------------------------------------------------------------ decide_match_pair

def test_the_pairs_are_merged_and_kept_in_the_order_of_the_page(client, store):
    proposal(client)
    refused(client, PAIRS % "DTMP-8", pair(decided_by=OTHER, survivor_id="DTMR-15"), 409, "Cubert Trewartha (EMP-3737), data steward",
            "By DT-AU-51 it is held by the steward of the entity, Arthek Bosustow (EMP-3732)")
    status, said = send(client, PAIRS % "DTMP-8", pair(survivor_id="dtmr-15 ", note="Same yard."))
    assert status == 200 and said["review_status"] == "open, awaiting the steward"
    made = said["decision"]
    assert made == {"item": "DTMP-8", "decision": "merge", "decided_by": STEWARD, "decided_on": TODAY, "as": "steward of the entity",
                    "rule_ids": ["DT-AU-51"], "draft_version": 1, "reason": None, "note": "Same yard.", "score": 80,
                    "survivor_id": "DTMR-15", "merged_id": "DTMR-16", "filled": [{"field": "Phone", "value": "01632 960811"}],
                    "pairs_moved": ["DTMP-9"]}
    assert "Phone of DTMR-15 is filled from it. DTMP-9 now names DTMR-15 in its place." in said["message"]
    records = store.data["ma_records"]
    assert records["DTMR-15"]["fields"]["Phone"] == "01632 960811" and records["DTMR-16"]["merged_into"] == "DTMR-15"
    refused(client, PAIRS % "DTMP-8", KEEP, 409, "A decision is already recorded on DTMP-8 in DTMB-304, by Arthek Bosustow")
    # the pair that named the merged record names the survivor, and is as unclear as before
    review = get(client, MATCH)
    assert review["pair_decisions"] == [made]
    row = next(m for m in review["added_by_the_company"]["measures"] if m["item"] == "DTMP-9")
    assert row["title"] == "DTMR-15 and DTMR-17" and row["standing"] == "unclear" and "score 60 of 100" in row["sentence"]
    held = next(p for p in get(client, "/masterdata/match-pairs")["items"] if p["id"] == "DTMP-9")
    assert (held["first_id"], held["second_id"]) == ("DTMR-15", "DTMR-17")
    refused(client, PAIRS % "DTMP-9", pair(survivor_id="DTMR-15"), 409, "score 60 of 100", "To merge a pair marked unclear needs a reason (DT-MM-3, DT-AU-51)")
    refused(client, PAIRS % "DTMP-9", KEEP, 409, "To keep a pair marked unclear needs a reason")
    refused(client, PAIRS % "DTMP-9", pair(survivor_id="DTMR-16", reason=WHY), 409, "DTMR-16 is not a record of DTMP-9, whose records are DTMR-15 and DTMR-17")
    status, said = send(client, PAIRS % "DTMP-9", pair(survivor_id="DTMR-15", reason=WHY))
    assert status == 200 and said["decision"]["reason"] == WHY and said["decision"]["filled"] == [] and said["review_status"] != "decided"
    refused(client, PAIRS % "DTMP-10", pair(survivor_id="DTMR-18"), 409, "score 10 of 100", "To merge a pair marked keep proposed needs a reason")
    status, said = send(client, PAIRS % "DTMP-10", KEEP)
    assert status == 200 and "DTMR-18 and DTMR-19 are kept apart." in said["message"] and said["review_status"] == "decided"
    assert "merged_into" not in records["DTMR-18"] and "survivor_id" not in said["decision"]
    assert get(client, MATCH)["status"] == "decided"
    R.as_at_the_start(client, "masterdata")


def test_a_merge_into_the_second_record_leaves_the_other_pair_as_it_was(client, store):
    proposal(client)
    status, said = send(client, PAIRS % "DTMP-8", pair(survivor_id="DTMR-16"))
    assert status == 200 and said["decision"]["pairs_moved"] == said["decision"]["filled"] == []
    assert store.data["ma_match_pairs"]["DTMP-9"]["first_id"] == "DTMR-16"


@pytest.mark.parametrize("phone, score", [("01632 960999", 80), ("01632 960811", 100)])
def test_a_decision_with_the_proposal_needs_no_reason_and_one_against_it_does(client, store, phone, score):
    """80 is the limit itself: DTMP-8 scores exactly 80, and one point of doubt less proposes the same."""
    store.data["ma_records"]["DTMR-15"]["fields"]["Phone"] = phone
    proposal(client)
    refused(client, PAIRS % "DTMP-8", KEEP, 409, f"score {score} of 100", "To keep a pair marked merge proposed needs a reason")
    assert send(client, PAIRS % "DTMP-8", pair(survivor_id="DTMR-15"))[0] == 200


def test_one_step_under_the_limits_the_pair_changes_side(client, store):
    fields = store.data["ma_records"]["DTMR-16"]["fields"]
    fields["Postcode"] = "TR11 9ZZ"  # 70: one field under the 80 of a merge
    proposal(client)
    refused(client, PAIRS % "DTMP-8", pair(survivor_id="DTMR-15"), 409, "score 70 of 100", "marked unclear needs a reason")
    # DTMP-9 falls to 50, the least that is unclear; with no name it is under it
    refused(client, PAIRS % "DTMP-9", KEEP, 409, "score 50 of 100", "marked unclear needs a reason")
    fields["Name"] = "Another yard"
    proposal(client)
    assert send(client, PAIRS % "DTMP-9", {**KEEP, "draft_version": 2})[0] == 200


def test_a_pair_is_decided_on_a_saved_proposal_that_still_agrees(client, store):
    refused(client, PAIRS % "DTMP-8", pair(survivor_id="DTMR-15"), 409, "DTMB-304 has no saved match proposal with version 1. None is saved.")
    proposal(client, DTMP_8="unclear")
    refused(client, PAIRS % "DTMP-8", pair(survivor_id="DTMR-15"), 409, "Version 1 marks DTMP-8 unclear, and the records now show merge proposed")
    assert send(client, PAIRS % "DTMP-10", KEEP)[0] == 200  # another pair's row does not stand in the way
    refused(client, PAIRS % "DTMP-8", pair(survivor_id="DTMR-15", draft_version=2), 409, "The saved versions are 1.")
    proposal(client)
    store.data["ma_records"]["DTMR-16"]["fields"]["Email"] = "office@hocking.example"
    refused(client, PAIRS % "DTMP-8", pair(survivor_id="DTMR-15", draft_version=2), 409, "Version 2 marks DTMP-8 merge proposed, and the records now show keep proposed")


def test_a_pair_of_another_review_and_people_not_held_are_not_found(client):
    refused(client, PAIRS % "DTMP-1", KEEP, 404, "No candidate pair with id DTMP-1. DTMB-304 holds no candidate pair with that id.")
    refused(client, PAIRS % "DTMP-99", KEEP, 404, "DTMP-99")
    refused(client, "/masterdata/match-reviews/DTMB-999/pairs/DTMP-8/decision", KEEP, 404, "No match review with id DTMB-999")
    refused(client, PAIRS % "DTMP-8", {**KEEP, "decided_by": "EMP-9999"}, 404, "No employee with id EMP-9999")


def test_a_record_merged_on_one_review_is_not_decided_again_on_another(client, store):
    opened = client.post("/admin/simulate/match-review", headers=H).json()
    assert "DTMB-901" in json.dumps(opened)
    old, new = "/masterdata/match-reviews/DTMB-301/pairs/%s/decision", "/masterdata/match-reviews/DTMB-901/pairs/%s/decision"
    proposal(client, "DTMB-301")
    proposal(client, "DTMB-901")
    assert send(client, old % "DTMP-1", pair(survivor_id="DTMR-1"))[0] == 200
    refused(client, new % "DTMP-1-901", pair(survivor_id="DTMR-2"), 409, "DTMR-2 was merged into DTMR-1 on 30 Nov 2026, so DTMP-1-901 holds nothing to decide.")
    assert send(client, new % "DTMP-2-901", {**KEEP, "reason": WHY})[1]["review_status"] != "decided"
    assert send(client, new % "DTMP-3-901", KEEP)[1]["review_status"] == "decided"
    R.as_at_the_start(client, "masterdata")


def test_a_review_whose_last_open_pair_is_closed_on_another_is_decided(client, store):
    assert client.post("/admin/simulate/match-review", headers=H).status_code == 200
    old, new = "/masterdata/match-reviews/DTMB-301/pairs/%s/decision", "/masterdata/match-reviews/DTMB-901/pairs/%s/decision"
    proposal(client, "DTMB-301")
    proposal(client, "DTMB-901")
    assert send(client, new % "DTMP-2-901", {**KEEP, "reason": WHY})[0] == 200
    assert send(client, new % "DTMP-3-901", KEEP)[1]["review_status"] == "open, awaiting the steward"
    status, said = send(client, old % "DTMP-1", pair(survivor_id="DTMR-1"))
    assert status == 200 and said["review_status"] == "open, awaiting the steward"
    assert "DTMB-901 has nothing left to decide, so its status is decided." in said["message"]
    review = get(client, "/masterdata/match-reviews/DTMB-901/review")
    assert review["status"] == "decided" and [x["item"] for x in review["pair_decisions"]] == ["DTMP-2-901", "DTMP-3-901"]
    assert store.data["ma_match_reviews"]["DTMB-304"]["status"] == "open, awaiting the steward"
    R.as_at_the_start(client, "masterdata")


def test_a_pair_kept_before_a_merge_still_names_the_records_it_was_kept_on(client, store):
    proposal(client)
    assert send(client, PAIRS % "DTMP-9", {**KEEP, "reason": WHY})[0] == 200
    status, said = send(client, PAIRS % "DTMP-8", pair(survivor_id="DTMR-15"))
    assert status == 200 and said["decision"]["pairs_moved"] == []
    held = store.data["ma_match_pairs"]["DTMP-9"]
    assert (held["first_id"], held["second_id"]) == ("DTMR-16", "DTMR-17")


def test_a_merge_does_not_move_a_pair_of_another_review(client, store):
    other = {"id": "DTMP-90", "review_id": "DTMB-301", "first_id": "DTMR-16", "second_id": "DTMR-18"}
    store.data["ma_match_pairs"]["DTMP-90"] = dict(other)
    proposal(client)
    assert send(client, PAIRS % "DTMP-8", pair(survivor_id="DTMR-15"))[1]["decision"]["pairs_moved"] == ["DTMP-9"]
    assert store.data["ma_match_pairs"]["DTMP-90"] == other


def test_a_survivor_goes_with_a_merge_alone_and_odd_input_is_refused(client):
    proposal(client)
    path = PAIRS % "DTMP-8"
    for body in (pair(), *(pair(survivor_id=b) for b in R.BLANKS), {**KEEP, "survivor_id": "DTMR-15"}):
        refused(client, path, body, 422, "survivor_id: ", "Nothing was changed.")
    R.odd_input_is_refused(client, path, pair(survivor_id="DTMR-15"), ("survivor_id", "reason", "note"))
    refused(client, path, pair(survivor_id="DTMR-15", reason="short"), 422, "at least 10 characters")
    for blank in R.BLANKS:
        refused(client, PAIRS % "DTMP-9", pair(survivor_id="DTMR-16", reason=blank), 409, "needs a reason")
    status, said = send(client, path, {**KEEP, "draft_version": 1.0, "reason": "They only share a yard. \U0001f6a4", "survivor_id": "\u3164"})
    assert status == 200 and said["decision"]["reason"].endswith("\U0001f6a4")


# ------------------------------------------------------------------ decide_code_list_version

CODES = "/masterdata/code-list-reviews/%s/decision"


def take(who, *rows, **more) -> dict:
    return {"decided_by": who, "draft_version": 1, "decision": "take",
            **({"replacements": [{"retired_code": a, "new_code": b} for a, b in rows]} if rows else {}), **more}


def test_a_retired_code_in_use_needs_a_code_of_the_new_version(client, store):
    path = CODES % "DTRL-604"
    change_list(client, "DTRL-604")
    refused(client, path, take(OTHER), 409, 'OT Other is in v2 and not in v3. The internal code "other" maps to it: 310 rows of DTT-24 Topic hold "other".',
            "What OT becomes is decided before v3 is taken (DT-CL-4)")
    refused(client, path, take(OTHER, ("OT", "OT")), 409, "OT is not a code of v3, so OT cannot become it. The codes of v3 are BI, DL, RP and GQ.")
    refused(client, path, take(OTHER, ("BI", "GQ"), ("OT", "GQ")), 409, "BI is not a code that v3 retires: it retires OT.")
    refused(client, path, take(STEWARD, ("OT", "GQ")), 409, "By DT-AU-52 it is held by the reference data owner, Cubert Trewartha (EMP-3737)")
    was = standings(client, "/masterdata/code-list-reviews/DTRL-604/review")
    assert was == {"OT": "retired in use", "GQ": "added"}
    status, said = send(client, path, take(OTHER, (" ot", "gq")))
    assert status == 200 and "v3 of DTCL-4 is taken, and OT becomes GQ. v2 stays in use until v3 is loaded" in said["message"]
    made = said["decision"]
    assert made == {"decision": "take", "decided_by": OTHER, "decided_on": TODAY, "as": "reference data owner", "rule_ids": ["DT-AU-52"],
                    "draft_version": 1, "reason": None, "note": None, "version": "v3", "replacements": [{"retired_code": "OT", "new_code": "GQ"}]}
    review = get(client, "/masterdata/code-list-reviews/DTRL-604/review")
    assert review["decision"] == made and review["status"] == "decided" and review["added_by_the_company"]["standing_by_item"] == was
    held = next(x for x in get(client, "/masterdata/code-lists")["items"] if x["id"] == "DTCL-4")
    assert held["in_use"]["version"] == "v2" and held["new_version_decision"] == {
        "review_id": "DTRL-604", "version": "v3", "decision": "take", "decided_by": OTHER, "decided_on": TODAY,
        "replacements": [{"retired_code": "OT", "new_code": "GQ"}]}
    refused(client, path, take(OTHER, ("OT", "GQ")), 409, "A decision is already recorded on DTRL-604")
    R.as_at_the_start(client, "masterdata")


def test_a_version_that_only_adds_is_taken_with_nothing_to_replace(client):
    path = CODES % "DTRL-605"
    change_list(client, "DTRL-605")
    assert standings(client, "/masterdata/code-list-reviews/DTRL-605/review") == {"C": "added"}
    refused(client, path, take(OTHER), 409, "By DT-AU-52 it is held by the reference data owner, Arthek Bosustow (EMP-3732)")
    refused(client, path, take(STEWARD, ("N", "C")), 409, "N is not a code that v2 retires: it retires none.")
    status, said = send(client, path, take(STEWARD))
    assert status == 200 and said["decision"]["replacements"] == [] and "no code is replaced" in said["message"]


def test_a_version_held_may_be_taken_on_a_later_review_and_not_the_other_way(client):
    change_list(client, "DTRL-601")
    path, hold = CODES % "DTRL-601", {"decided_by": OTHER, "draft_version": 1, "decision": "hold"}
    refused(client, path, hold, 422, "to hold needs a reason", "Nothing was changed.")
    for blank in R.BLANKS:
        refused(client, path, {**hold, "reason": blank}, 422, "needs a reason")
    refused(client, path, {**hold, "reason": "Wait for the summer.", "replacements": [{"retired_code": "NA", "new_code": "CA"}]}, 422, "replacements: ")
    status, said = send(client, path, {**hold, "reason": "Wait for the summer."})
    assert status == 200 and "v4 of DTCL-1 is held, and v3 stays in use." in said["message"]
    for n in (901, 902):
        assert client.post("/admin/simulate/code-list-review", headers=H).status_code == 200
        change_list(client, f"DTRL-{n}")
    assert send(client, CODES % "DTRL-901", take(OTHER, ("NA", "CA")))[0] == 200
    refused(client, CODES % "DTRL-902", {**hold, "reason": "Wait for the summer."}, 409, "v4 of DTCL-1 was already taken on DTRL-901, on 30 Nov 2026.")
    R.as_at_the_start(client, "masterdata")


def test_a_version_taken_closes_the_other_reviews_of_it(client):
    def arrive() -> dict:
        return client.post("/admin/simulate/code-list-review", headers=H).json()

    def status(review: str) -> str:
        return get(client, f"/masterdata/code-list-reviews/{review}/review")["status"]

    waiting = "open, awaiting the reference data owner"
    for review in ("DTRL-601", "DTRL-602"):
        change_list(client, review)
    arrive()
    change_list(client, "DTRL-901")
    said = send(client, CODES % "DTRL-901", {"decided_by": OTHER, "draft_version": 1, "decision": "hold", "reason": "Wait for the summer."})[1]
    assert "nothing left to decide" not in said["message"] and status("DTRL-601") == waiting  # a version held is still to be taken
    assert "awaits the reference data owner" in json.dumps(arrive()) and status("DTRL-902") == waiting
    said = send(client, CODES % "DTRL-601", take(OTHER, ("NA", "CA")))[1]
    assert "DTRL-902 has nothing left to decide, so its status is decided." in said["message"] and "DTRL-901" not in said["message"]
    assert status("DTRL-902") == "decided" and status("DTRL-602") == waiting
    assert "decision" not in get(client, "/masterdata/code-list-reviews/DTRL-902/review")
    late = json.dumps(arrive())
    assert "v4 of DTCL-1 was already taken on DTRL-601, so it holds nothing to decide." in late and "awaits" not in late
    assert status("DTRL-903") == "decided"
    change_list(client, "DTRL-903")
    refused(client, CODES % "DTRL-903", take(OTHER, ("NA", "CA")), 409, "v4 of DTCL-1 was already taken on DTRL-601, on 30 Nov 2026.")
    R.as_at_the_start(client, "masterdata")
    assert "awaits the reference data owner" in json.dumps(arrive())


def test_a_version_is_decided_on_a_saved_list_that_still_agrees(client, store):
    path, right = CODES % "DTRL-604", take(OTHER, ("OT", "GQ"))
    refused(client, path, right, 409, "DTRL-604 has no saved code list change list with version 1. None is saved.")
    change_list(client, "DTRL-604", OT="retired")
    refused(client, path, right, 409, "Version 1 marks OT retired, and the records now show retired in use")
    change_list(client, "DTRL-604")
    del store.data["ma_code_uses"]["DTCU-8"]
    refused(client, path, {**right, "draft_version": 2}, 409, "Version 2 marks OT retired in use, and the records now show retired")
    change_list(client, "DTRL-604")
    assert send(client, path, take(OTHER, draft_version=3))[0] == 200  # not in use, so nothing has to replace it


def test_odd_input_on_a_code_list_is_refused(client):
    path, right = CODES % "DTRL-604", take(OTHER, ("OT", "GQ"))
    change_list(client, "DTRL-604")
    refused(client, CODES % "DTRL-999", right, 404, "No code list review with id DTRL-999")
    refused(client, path, {**right, "decided_by": "EMP-9999"}, 404, "EMP-9999")
    R.odd_input_is_refused(client, path, right, ("reason", "note"))
    row = right["replacements"][0]
    refused(client, path, {**right, "replacements": [row, {"retired_code": "ot ", "new_code": "BI"}]}, 422, "is given twice")
    for rows in ([{**row, "x": 1}], [{"retired_code": "OT"}], [[]], {"OT": "GQ"}, None,
                 *([{**row, f: bad}] for f in row for bad in (*R.BLANKS, R.HALF, 5, None))):
        refused(client, path, {**right, "replacements": rows}, 422, "body.replacements")


# ------------------------------------------------------------------ over MCP, on every date, and the agents' cases

def test_both_changes_answer_the_same_over_mcp(client):
    proposal(client)
    ids = {"match_review_id": "DTMB-304", "pair_id": "DTMP-8"}
    bad, said = mcp(client, "masterdata", "decide_match_pair", {**ids, **pair(decided_by=OTHER, survivor_id="DTMR-15")})
    assert bad and said.startswith("HTTP 409") and "Arthek Bosustow (EMP-3732)" in said
    bad, said = mcp(client, "masterdata", "decide_match_pair", {**ids, **pair(survivor_id="DTMR-15")})
    assert not bad and json.loads(said)["decision"] == get(client, MATCH)["pair_decisions"][0]
    change_list(client, "DTRL-604")
    bad, said = mcp(client, "masterdata", "decide_code_list_version", {"code_review_id": "DTRL-604", **take(OTHER)})
    assert bad and said.startswith("HTTP 409") and "310 rows" in said
    bad, said = mcp(client, "masterdata", "decide_code_list_version", {"code_review_id": "DTRL-604", **take(OTHER, ("OT", "GQ"))})
    assert not bad and json.loads(said)["decision"]["decision"] == "take"


@pytest.mark.parametrize("day", R.DAYS)
def test_the_cases_hold_on_every_date(day):
    with R.of_day(day) as client:
        assert standings(client, MATCH) == {"DTMP-8": "merge proposed", "DTMP-9": "unclear", "DTMP-10": "keep proposed"}
        proposal(client)
        assert send(client, PAIRS % "DTMP-8", pair(survivor_id="DTMR-15"))[1]["decision"]["decided_on"] == day
        refused(client, PAIRS % "DTMP-9", pair(survivor_id="DTMR-15"), 409, "score 60 of 100")
        assert send(client, PAIRS % "DTMP-9", pair(survivor_id="DTMR-15", reason=WHY))[0] == 200
        assert send(client, PAIRS % "DTMP-10", KEEP)[1]["review_status"] == "decided"
        for review in ("DTRL-604", "DTRL-605"):
            change_list(client, review)
        refused(client, CODES % "DTRL-604", take(OTHER), 409, "310 rows of DTT-24")
        assert send(client, CODES % "DTRL-604", take(OTHER, ("OT", "GQ")))[0] == 200
        assert send(client, CODES % "DTRL-605", take(STEWARD))[0] == 200


def test_no_case_of_an_agent_reads_the_planted_records(client):
    R.the_cases_do_not_read(client, {
        "ma_match_reviews": ["DTMB-304"], "ma_match_pairs": ["DTMP-8", "DTMP-9", "DTMP-10"], "ma_records": [f"DTMR-{n}" for n in range(15, 20)],
        "ma_code_reviews": ["DTRL-604", "DTRL-605"], "ma_code_lists": ["DTCL-4", "DTCL-5"], "ma_code_uses": ["DTCU-8"],
        "ma_internal_codes": [f"DTIC-{n}" for n in range(14, 21)]})

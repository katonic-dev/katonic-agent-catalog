"""The changes of the identity system: an approval or a refusal of an access request, the grant of its access, and the
decision on one holding of an access review. What every change must refuse is in test_decisions.py."""
import copy
import json
from datetime import date

import pytest
from fastapi.testclient import TestClient

from company_it.app import create_app
from company_it.seed import build_all
from company_it.seed_identity import memberships_of
from conftest import H, TODAY, make_env

REQUESTS, REVIEWS = "/identity/access-requests", "/identity/access-reviews"
REASON = "The work does not need it."
PLANTED = {"id_access_requests": [f"ARQ-{n}" for n in range(6008, 6013)], "id_access_reviews": ["UAR-6407"],
           "id_memberships_reviews": ["MBR-19050"]}
BLANKS = ["", " ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f"]
HALF = "A reason with half \ud800"
# a month end, 1 January, a weekend day, 29 February, the first days of April, and days spread to the end of 2028
DAYS = ["2026-12-25", "2027-01-01", "2027-01-31", "2027-02-28", "2027-04-01", "2027-04-02", "2027-06-19", "2027-10-12",
        "2028-01-01", "2028-02-29", "2028-04-03", "2028-07-09", "2028-10-31", "2028-12-31"]


def start(day: str = TODAY) -> dict:
    return build_all(date.fromisoformat(day))


def read(client, path: str) -> dict:
    r = client.get(path, headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def standing(client, path: str) -> dict:
    return read(client, path)["added_by_the_company"]["standing_by_item"]


def review_of(rid: str) -> str:
    return f"{REQUESTS}/{rid}/review" if rid.startswith("ARQ") else f"{REVIEWS}/{rid}/holdings"


def prepared(client, rid: str, **marks) -> int:
    """Save the preparation an agent saves, one row for each measure; `marks` sends another mark for an item."""
    rows = [{"item": f"{m['item']} {m['title']}", "what_the_records_show": m["sentence"], "source": m["source"],
             "mark": marks.get(m["item"].replace("-", "_"), m["standing"])}
            for m in read(client, review_of(rid))["added_by_the_company"]["measures"]]
    rows = [r for r in rows if r["mark"] != "left out"]
    proposal = ("for the identity administrator, every rule met" if rid.startswith("ARQ")
                else "for the business system owner, decide on the marked holdings")
    r = client.post(review_of(rid).rsplit("/", 1)[0] + "/preparations", headers=H, json={"rows": rows, "proposal": proposal})
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def send(client, path: str, body: dict) -> tuple:
    r = client.post(path, headers={**H, "Content-Type": "application/json"}, content=json.dumps(body))
    answer = r.json()
    assert answer["applied"] is (r.status_code == 200), r.text
    return r.status_code, answer if answer["applied"] else answer["detail"]


def approval(client, rid, by, role, decision="approve", **more):
    return send(client, f"{REQUESTS}/{rid}/approvals", {"decided_by": by, "approval_as": role, "decision": decision, **more})


def grant(client, rid, by, version=1, **more):
    return send(client, f"{REQUESTS}/{rid}/grant", {"decided_by": by, "draft_version": version, **more})


def holding(client, rid, account, by, decision, version=1, **more):
    return send(client, f"{REVIEWS}/{rid}/holdings/{account}/decision",
                {"decided_by": by, "draft_version": version, "decision": decision, **more})


def refused(store, end, call, *args, status=409, **kwargs) -> str:
    """The reason of a refusal, which ends with the closing sentence and leaves every record as it was."""
    before = copy.deepcopy(store.data)
    code, said = call(*args, **kwargs)
    assert code == status and said.endswith(end), (code, said)
    assert store.data == before
    return said


def reset_gives_the_start(client, store, day: str = TODAY) -> None:
    assert client.post("/admin/reset/identity", headers=H).status_code == 200
    assert store.data == start(day)


def through_mcp(client, name: str, arguments: dict) -> dict:
    call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}}
    return client.post("/identity/mcp", headers=H, json=call).json()["result"]


# ------------------------------------------------------------------ 1. an approval

def test_the_owner_approves_and_the_rule_is_met(client, store):
    assert standing(client, review_of("ARQ-6008"))["IT-AR-4"] == "missing"
    code, answer = approval(client, "ARQ-6008", "EMP-3018", "business system owner", note="For the cost study.")
    assert code == 200 and answer["kind"] == "change" and answer["access_request_id"] == "ARQ-6008"
    made = answer["decision"]
    assert made == {"decision": "approve", "decided_by": "EMP-3018", "decided_on": TODAY, "as": "business system owner",
                    "rule_ids": ["IT-AU-2"], "draft_version": None, "reason": None, "note": "For the cost study.",
                    "by": "EMP-3018", "at": TODAY + "T18:00"}
    assert "Every access rule is met. No access is granted" in answer["message"]
    review = read(client, review_of("ARQ-6008"))
    assert review["approvals"][-1] == made and review["status"] == "awaiting the approvals" and "decision" not in review
    assert set(review["added_by_the_company"]["standing_by_item"].values()) == {"met", "does not apply"}
    assert "approved on 30 Nov 2026 at 18:00" in review["added_by_the_company"]["measures"][3]["sentence"]
    assert "GRP-49" not in {m["group_id"] for m in memberships_of(store.data, "USR-3028")}
    reset_gives_the_start(client, store)


def test_the_it_manager_approves_a_privileged_group(client, store):
    assert standing(client, review_of("ARQ-6009"))["IT-AR-5"] == "missing"
    code, answer = approval(client, "ARQ-6009", "EMP-3018", "IT manager")
    assert code == 200 and standing(client, review_of("ARQ-6009"))["IT-AR-5"] == "met"
    reset_gives_the_start(client, store)


def test_a_refusal_ends_the_request_and_is_made_once(client, store):
    assert standing(client, review_of("ARQ-6012"))["IT-AR-3"] == "missing"
    code, answer = approval(client, "ARQ-6012", "EMP-3039", "line manager", "refuse", reason=REASON)
    assert code == 200 and answer["access_request"]["status"] == "refused" and "ARQ-6012 is refused" in answer["message"]
    review = read(client, review_of("ARQ-6012"))
    assert review["status"] == "refused" and review["decision"]["reason"] == REASON and review["approvals"] == []
    for call in ((approval, "ARQ-6012", "EMP-3039", "line manager"), (approval, "ARQ-6012", "EMP-3039", "line manager", "refuse")):
        said = refused(store, "Nothing was changed.", call[0], client, *call[1:], reason=REASON)
        assert "A decision is already recorded on ARQ-6012, by Saskia Brandreth (EMP-3039) on 30 Nov 2026: refuse." in said
    assert "A decision is already recorded on ARQ-6012" in refused(store, "Nothing was granted.", grant, client, "ARQ-6012", "EMP-3610")
    reset_gives_the_start(client, store)


@pytest.mark.parametrize("rid, by, role, words", [
    ("ARQ-6008", "EMP-3023", "business system owner", "it is held by the business system owner, Kit Sandercock (EMP-3018)."),
    ("ARQ-6011", "EMP-3018", "business system owner", "is the person ARQ-6011 is for, and nobody decides on their own request "
     "(IT-AU-1). The rules name no one in their place: the IT compliance lead, Rosenwyn Bolver (EMP-3613), settles who decides."),
    ("ARQ-6011", "EMP-3613", "business system owner", "it is held by the business system owner, Kit Sandercock (EMP-3018)."),
    ("ARQ-6001", "EMP-3002", "line manager", "The approval as line manager is already on ARQ-6001, by Maren Throssell (EMP-3002)"),
    ("ARQ-6001", "EMP-3018", "business system owner", "is a standard group, and IT-AU-2 asks for no approval as business system owner"),
    ("ARQ-6008", "EMP-3018", "IT manager", "it asks for the line manager and the business system owner."),
    ("ARQ-6009", "EMP-3603", "business system owner", "it asks for the line manager and the IT manager."),
    ("ARQ-6012", "EMP-3041", "line manager", "it is held by the line manager, Saskia Brandreth (EMP-3039)."),
    ("ARQ-6004", "EMP-3020", "line manager", "it is held by the line manager, Corin Vasselby (EMP-3001)."),
])
def test_an_approval_is_refused(client, store, rid, by, role, words):
    for decision in ("approve", "refuse"):
        assert words in refused(store, "Nothing was changed.", approval, client, rid, by, role, decision, reason=REASON)


def test_the_person_who_asked_for_another_does_not_approve(client, store):
    store.data["id_access_requests"]["ARQ-6012"]["asked_by"] = "EMP-3039"
    said = refused(store, "Nothing was changed.", approval, client, "ARQ-6012", "EMP-3039", "line manager")
    assert "Saskia Brandreth (EMP-3039) asked for ARQ-6012, and nobody decides on their own request (IT-AU-1)." in said


def test_one_person_with_both_roles_gives_one_approval_for_each_and_no_third(client, store):
    assert standing(client, review_of("ARQ-6006"))["IT-AR-4"] == "rules silent"
    assert approval(client, "ARQ-6006", "EMP-3018", "business system owner")[0] == 200
    assert standing(client, review_of("ARQ-6006"))["IT-AR-4"] == "met"
    for role in ("line manager", "business system owner"):
        assert f"The approval as {role} is already on" in refused(
            store, "Nothing was changed.", approval, client, "ARQ-6006", "EMP-3018", role)
    reset_gives_the_start(client, store)


def test_the_line_manager_may_approve_where_another_did_in_their_name(client, store):
    assert approval(client, "ARQ-6004", "EMP-3001", "line manager")[0] == 200
    now = standing(client, review_of("ARQ-6004"))
    assert (now["IT-AR-3"], now["IT-AR-6"]) == ("met", "not met")  # the approval of the person it is for stays on it


# ------------------------------------------------------------------ 2. a grant

def test_an_approved_request_is_granted_once_and_the_account_shows_the_group(client, store):
    assert prepared(client, "ARQ-6010") == 1
    code, answer = grant(client, "ARQ-6010", "EMP-3610", note="Told by mail.")
    assert code == 200 and answer["decision"]["decision"] == "grant" and answer["decision"]["as"] == "identity administrator"
    mid = answer["membership"]["id"]
    assert answer["decision"]["membership_id"] == mid and answer["decision"]["draft_version"] == 1
    assert mid not in {i for v in start().values() if isinstance(v, dict) for i in v}
    shown = [m for m in read(client, "/identity/accounts/USR-3013")["memberships"] if m["group_id"] == "GRP-50"]
    assert [m["id"] for m in shown] == [mid] and shown[0]["access_request_id"] == "ARQ-6010" and shown[0]["added_on"] == TODAY
    review = read(client, review_of("ARQ-6010"))
    assert review["status"] == "granted" and len(review["approvals"]) == 2
    ar2 = review["added_by_the_company"]["measures"][1]
    assert ar2["standing"] == "met" and f"holds GRP-50 File share: HR on USR-3013 through this request, {mid}," in ar2["sentence"]
    prepared(client, "ARQ-6010")
    for version in (1, 2):
        assert "A decision is already recorded on ARQ-6010, by Austol Coad (EMP-3610) on 30 Nov 2026: grant." in refused(
            store, "Nothing was granted.", grant, client, "ARQ-6010", "EMP-3610", version)
    refused(store, "Nothing was changed.", approval, client, "ARQ-6010", "EMP-3018", "business system owner", "refuse", reason=REASON)
    reset_gives_the_start(client, store)


def test_a_grant_is_refused(client, store):
    def no(rid, by, version=1):
        return refused(store, "Nothing was granted.", grant, client, rid, by, version)

    assert "ARQ-6010 has no saved access request preparation with version 1. None is saved." in no("ARQ-6010", "EMP-3610")
    prepared(client, "ARQ-6010")
    assert "with version 2. The saved versions are 1." in no("ARQ-6010", "EMP-3610", 2)
    for by in ("EMP-3603", "EMP-3018"):
        assert "it is held by the identity administrator, Austol Coad (EMP-3610)." in no("ARQ-6010", by)
    prepared(client, "ARQ-6009", IT_AR_5="does not apply")
    assert "Version 1 marks IT-AR-5 does not apply, and the records now show missing: GRP-63" in no("ARQ-6009", "EMP-3610")
    prepared(client, "ARQ-6009", IT_AR_5="left out")
    assert "Version 2 has no row on IT-AR-5" in no("ARQ-6009", "EMP-3610", 2)
    prepared(client, "ARQ-6005")
    assert "IT-AR-7 is not met on ARQ-6005: Caspar Nolloth (EMP-3022) holds GRP-42 ERP purchasing" in no("ARQ-6005", "EMP-3610")
    prepared(client, "ARQ-6006")
    assert "IT-AR-4 is silent on ARQ-6006: " in no("ARQ-6006", "EMP-3610")
    prepared(client, "ARQ-6012")
    assert "IT-AR-3 is missing on ARQ-6012: " in no("ARQ-6012", "EMP-3610")


def test_a_preparation_older_than_an_approval_does_not_carry_the_grant(client, store):
    prepared(client, "ARQ-6008")
    assert approval(client, "ARQ-6008", "EMP-3018", "business system owner")[0] == 200
    said = refused(store, "Nothing was granted.", grant, client, "ARQ-6008", "EMP-3610")
    assert "Version 1 marks IT-AR-4 missing, and the records now show met" in said
    assert prepared(client, "ARQ-6008") == 2 and grant(client, "ARQ-6008", "EMP-3610", 2)[0] == 200


@pytest.mark.parametrize("field", ["for", "asked_by"])
def test_the_it_manager_grants_what_is_the_administrators_own(client, store, field):
    request = store.data["id_access_requests"]["ARQ-6010"]
    request[field] = "EMP-3610"
    if field == "for":
        request["account_id"] = "USR-3610"
        request["approvals"][0]["by"] = "EMP-3603"  # the administrator's line manager
    prepared(client, "ARQ-6010")
    said = refused(store, "Nothing was granted.", grant, client, "ARQ-6010", "EMP-3610")
    assert "nobody decides on their own request (IT-AU-1). By IT-AU-3 the decision is held by the IT manager, Kit Sandercock" in said
    code, answer = grant(client, "ARQ-6010", "EMP-3018")
    assert code == 200 and answer["decision"]["as"] == "IT manager"


# ------------------------------------------------------------------ 3. a holding under review

def test_a_holding_marked_for_the_owner_is_removed(client, store):
    assert standing(client, review_of("UAR-6407")) == {"ADM-3603": "for the IT manager", "ADM-3604": "for the owner", "ADM-3606": "in order"}
    prepared(client, "UAR-6407")
    code, answer = holding(client, "UAR-6407", "ADM-3604", "EMP-3603", "remove")
    assert code == 200 and answer["account_id"] == "ADM-3604" and answer["decision"]["as"] == "business system owner"
    assert "ADM-3604 is taken out of GRP-63 Cloud administrators: MBR-19050 is removed." in answer["message"]
    assert "2 holdings of UAR-6407 wait for a decision: ADM-3603 and ADM-3606." in answer["message"]
    review = read(client, review_of("UAR-6407"))
    assert "ADM-3604" not in review["added_by_the_company"]["standing_by_item"]
    assert review["holding_decisions"] == [answer["decision"]] and review["status"] == "awaiting the business system owner"
    assert answer["decision"]["memberships"] == [start()["id_memberships_reviews"]["MBR-19050"]]
    assert [m["group_id"] for m in read(client, "/identity/accounts/ADM-3604")["memberships"]] == ["GRP-60"]
    said = refused(store, "Nothing was changed.", holding, client, "UAR-6407", "ADM-3604", "EMP-3603", "keep", reason=REASON)
    assert "A decision is already recorded on ADM-3604 in UAR-6407, by Hal Kernick (EMP-3603) on 30 Nov 2026: remove." in said
    assert holding(client, "UAR-6407", "ADM-3606", "EMP-3603", "keep")[0] == 200  # the same preparation still holds for the others
    code, answer = holding(client, "UAR-6407", "ADM-3603", "EMP-3018", "keep")
    assert code == 200 and "Every holding of UAR-6407 is decided." in answer["message"]
    reset_gives_the_start(client, store)


def test_a_holding_kept_changes_no_access(client, store):
    prepared(client, "UAR-6407")
    before = copy.deepcopy({k: v for k, v in store.data.items() if k.startswith("id_memberships")})
    for account, by, more in (("ADM-3606", "EMP-3603", {}), ("ADM-3603", "EMP-3018", {}), ("ADM-3604", "EMP-3603", {"reason": "It runs the cloud backups."})):
        code, answer = holding(client, "UAR-6407", account, by, "keep", **more)
        assert code == 200 and "No access is changed." in answer["message"], answer
        assert "A decision is already recorded" in refused(store, "Nothing was changed.", holding, client, "UAR-6407", account, by, "remove")
    assert {k: v for k, v in store.data.items() if k.startswith("id_memberships")} == before


def test_a_decision_on_a_holding_is_refused(client, store):
    def no(account, by, decision, version=1, rid="UAR-6407", status=409, **more):
        return refused(store, "Nothing was changed.", holding, client, rid, account, by, decision, version, status=status, **more)

    assert "UAR-6407 has no saved access review preparation with version 1." in no("ADM-3604", "EMP-3603", "remove")
    prepared(client, "UAR-6407")
    said = no("ADM-3603", "EMP-3603", "keep")
    assert ("Hal Kernick (EMP-3603) holds ADM-3603, the access under review, and nobody decides on their own request (IT-AU-1). By "
            "IT-AU-4 the decision is held by the IT manager, Kit Sandercock (EMP-3018).") in said
    assert "it is held by the business system owner, Hal Kernick (EMP-3603)." in no("ADM-3604", "EMP-3018", "remove")
    assert "it is held by the business system owner" in no("ADM-3606", "EMP-3606", "keep")
    said = no("ADM-3604", "EMP-3603", "keep")
    assert "To keep the access of ADM-3604 needs a reason, as it is marked for the owner's decision: Neither the role profile" in said
    for blank in BLANKS:
        assert "needs a reason" in no("ADM-3604", "EMP-3603", "keep", reason=blank)
    prepared(client, "UAR-6407", ADM_3604="in order", ADM_3606="left out")
    assert "Version 2 marks ADM-3604 in order, and the records now show for the owner" in no("ADM-3604", "EMP-3603", "remove", 2)
    assert "Version 2 has no row on ADM-3606" in no("ADM-3606", "EMP-3603", "keep", 2)
    for account in ("ADM-3018", "USR-9999", "x", "ADM-36"):
        assert "holds GRP-63 Cloud administrators, the group of UAR-6407" in no(account, "EMP-3603", "remove", status=404)


def test_exactly_90_days_needs_a_reason_to_keep_and_89_none(client, store):
    prepared(client, "UAR-6402")
    assert "needs a reason" in refused(store, "Nothing was changed.", holding, client, "UAR-6402", "ADM-3608", "EMP-3603", "keep")
    assert holding(client, "UAR-6402", "ADM-3616", "EMP-3603", "keep")[0] == 200
    assert holding(client, "UAR-6402", "ADM-3608", "EMP-3603", "keep", reason="Used at each quarter end.")[0] == 200


def test_the_compliance_lead_decides_with_a_reason_where_the_rules_are_silent(client, store):
    prepared(client, "UAR-6404")
    prepared(client, "UAR-6401")
    lead = "it is held by the IT compliance lead, Rosenwyn Bolver (EMP-3613)."
    assert lead in refused(store, "Nothing was changed.", holding, client, "UAR-6404", "SVA-403", "EMP-3014", "remove", reason=REASON)
    said = refused(store, "Nothing was changed.", holding, client, "UAR-6401", "ADM-3018", "EMP-3018", "keep", reason=REASON)
    assert "(IT-AU-1). By IT-AU-4 the decision is held by the IT compliance lead, Rosenwyn Bolver (EMP-3613)." in said
    for decision in ("keep", "remove"):
        assert "the access review rules are silent on it" in refused(
            store, "Nothing was changed.", holding, client, "UAR-6404", "SVA-403", "EMP-3613", decision)
    code, answer = holding(client, "UAR-6404", "SVA-403", "EMP-3613", "keep", reason="It sends the payroll's bank file.")
    assert code == 200 and answer["decision"]["as"] == "IT compliance lead"


# ------------------------------------------------------------------ all three

def test_a_request_goes_from_approval_to_grant_to_review_to_removal(client, store):
    assert approval(client, "ARQ-6009", "EMP-3018", "IT manager")[0] == 200
    assert grant(client, "ARQ-6009", "EMP-3610", prepared(client, "ARQ-6009"))[0] == 200
    holds = {m["item"]: m for m in read(client, review_of("UAR-6407"))["added_by_the_company"]["measures"]}
    assert holds["ADM-3605"]["standing"] == "in order" and "the approved access request ARQ-6009" in holds["ADM-3605"]["sentence"]
    code, answer = holding(client, "UAR-6407", "ADM-3605", "EMP-3603", "remove", prepared(client, "UAR-6407"))
    assert code == 200 and "ADM-3605" not in standing(client, review_of("UAR-6407"))
    assert read(client, review_of("ARQ-6009"))["status"] == "granted"
    reset_gives_the_start(client, store)


def test_each_change_over_mcp_does_what_it_does_over_http(app):
    def both(name, path, arguments, body, rid=None):
        with TestClient(create_app(make_env())) as other, TestClient(app) as client:
            if rid:
                prepared(client, rid), prepared(other, rid)
            over_http = send(other, path, body)
            said = through_mcp(client, name, {**arguments, **body})
            assert over_http[0] == 200 and not said.get("isError"), said
            assert json.loads(said["content"][0]["text"]) == over_http[1]
            again = through_mcp(client, name, {**arguments, **body})
            assert again["isError"] and again["content"][0]["text"].startswith("HTTP 409"), again

    both("record_access_approval", f"{REQUESTS}/ARQ-6008/approvals", {"access_request_id": "ARQ-6008"},
         {"decided_by": "EMP-3018", "approval_as": "business system owner", "decision": "approve"})
    both("grant_access_request", f"{REQUESTS}/ARQ-6010/grant", {"access_request_id": "ARQ-6010"},
         {"decided_by": "EMP-3610", "draft_version": 1}, "ARQ-6010")
    both("decide_access_holding", f"{REVIEWS}/UAR-6407/holdings/ADM-3604/decision",
         {"access_review_id": "UAR-6407", "account_id": "ADM-3604"},
         {"decided_by": "EMP-3603", "draft_version": 1, "decision": "remove"}, "UAR-6407")


def test_a_text_that_cannot_be_written_or_a_reason_that_says_nothing_is_refused(client, store):
    for field in ("reason", "note", "approval_as", "decision", "decided_by"):
        body = {"decided_by": "EMP-3039", "approval_as": "line manager", "decision": "approve", field: HALF}
        code, said = send(client, f"{REQUESTS}/ARQ-6012/approvals", body)
        assert code == 422 and f"body.{field}" in said, (field, said)
    assert grant(client, "ARQ-6010", "EMP-3610", note=HALF)[0] == 422
    assert holding(client, "UAR-6407", "ADM-3604", "EMP-3603", "keep", reason=HALF)[0] == 422
    for blank in [*BLANKS, "too short"]:
        code, said = approval(client, "ARQ-6012", "EMP-3039", "line manager", "refuse", reason=blank)
        assert code == 422 and "reason" in said and said.endswith("Nothing was changed."), said
    assert store.data == start()


def test_odd_ids_and_numbers_are_refused_and_change_nothing(app, store):
    with TestClient(app, raise_server_exceptions=False) as client:
        for version in (0, -1, 1.5, True, "1", float("nan"), float("inf"), None, 10 ** 30):
            assert grant(client, "ARQ-6010", "EMP-3610", version)[0] == (409 if version == 10 ** 30 else 422), version
        for rid in ("ARQ-9999", "ARQ-5101", "x", "%00", "ARQ-6010%20x"):
            assert grant(client, rid, "EMP-3610")[0] == approval(client, rid, "EMP-3018", "IT manager")[0] == 404, rid
        assert holding(client, "UAR-9999", "ADM-3604", "EMP-3603", "remove")[0] == 404
        assert send(client, f"{REQUESTS}/ARQ-6010/grant", {"decided_by": "EMP-3610", "draft_version": 1, "group_id": "GRP-61"})[0] == 422
    assert store.data == start()


def test_every_case_of_the_agents_reads_the_same_without_the_records_of_the_changes(client, store):
    from scenario_cases import CASES  # read from the agents' folders

    if not CASES:
        pytest.skip("the agents' folders are not next to this copy of the company's IT systems")
    paths = [review_of(i) for i in CASES if i in store.data["id_access_requests"] or i in store.data["id_access_reviews"]]
    paths += [f"/identity/{kind}/{i}/{what}" for kind, what, name in (("reset-requests", "review", "id_reset_requests"),)
              for i in CASES if i in store.data.get(name, {})]
    assert len(paths) >= 13
    there = [read(client, p) for p in paths]
    for name, ids in PLANTED.items():
        for i in ids:
            del store.data[name][i]
    assert [read(client, p) for p in paths] == there


@pytest.mark.parametrize("day", DAYS)
def test_the_cases_stand_on_every_date(day):
    with TestClient(create_app(make_env(COMPANY_TODAY=day))) as client:
        store = client.app.state.ctx.store
        changed, granted = "Nothing was changed.", "Nothing was granted."
        assert "own request" in refused(store, changed, approval, client, "ARQ-6011", "EMP-3018", "business system owner")
        assert "already on ARQ-6001" in refused(store, changed, approval, client, "ARQ-6001", "EMP-3002", "line manager")
        assert "Kit Sandercock (EMP-3018)" in refused(store, changed, approval, client, "ARQ-6008", "EMP-3023", "business system owner")
        for rid, by, role in (("ARQ-6008", "EMP-3018", "business system owner"), ("ARQ-6006", "EMP-3018", "business system owner")):
            code, answer = approval(client, rid, by, role)
            assert code == 200 and "Every access rule is met." in answer["message"], answer
        prepared(client, "ARQ-6009", IT_AR_5="does not apply")
        assert "marks IT-AR-5 does not apply" in refused(store, granted, grant, client, "ARQ-6009", "EMP-3610")
        code, answer = approval(client, "ARQ-6009", "EMP-3018", "IT manager")
        assert code == 200 and "Every access rule is met." in answer["message"], answer
        assert approval(client, "ARQ-6012", "EMP-3039", "line manager", "refuse", reason=REASON)[0] == 200
        prepared(client, "ARQ-6010"), prepared(client, "ARQ-6005"), prepared(client, "UAR-6407")
        assert "IT-AR-7 is not met" in refused(store, granted, grant, client, "ARQ-6005", "EMP-3610")
        assert grant(client, "ARQ-6010", "EMP-3610")[0] == 200
        assert "IT manager" in refused(store, changed, holding, client, "UAR-6407", "ADM-3603", "EMP-3603", "keep")
        assert "needs a reason" in refused(store, changed, holding, client, "UAR-6407", "ADM-3604", "EMP-3603", "keep")
        for account, by, decision in (("ADM-3604", "EMP-3603", "remove"), ("ADM-3603", "EMP-3018", "keep"), ("ADM-3606", "EMP-3603", "keep")):
            assert holding(client, "UAR-6407", account, by, decision)[0] == 200, account
        reset_gives_the_start(client, store, day)

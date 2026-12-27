"""The changes of the access security system: an assignment in a privileged access review, an account in an account check
and a change to an administrator group. What every change must refuse is in test_decisions.py."""
import copy
import json
from datetime import date
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from company_security.app import create_app
from company_security.seed import build_all
from conftest import H, TODAY, make_env

END = "Nothing was changed."
REASON = "The holder was asked and gave the answer."
BLANKS = ["", " ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f"]
SPECS = Path(__file__).resolve().parent.parent / "tools" / "specs"
PLANTED = {"ac_accounts": [f"SEU-{n}" for n in range(8161, 8167)], "ac_privileged_reviews": ["SEPV-8405", "SEPV-8406"],
           "ac_privileged_assignments": ["SEPA-8541", "SEPA-8542", "SEPA-8543", "SEPA-8544", "SEPA-8551"],
           "ac_account_checks": ["SEAK-8604"], "ac_access_tickets": ["SEKT-309"],
           "ac_group_changes": ["SEGC-8741", "SEGC-8742", "SEGC-8743"], "ac_group_change_reviews": ["SEGR-8704"]}
# each kind of record: its read, its save, a proposal of the save, and the path of an item in it
KINDS = {
    "SEPV": ("/access/privileged-reviews/{}/proposals", "/access/privileged-reviews/{}/packs",
             "for the role's owner, certify the review with every assignment kept", "/access/privileged-reviews/{}/assignments/{}/decision"),
    "SEAK": ("/access/account-checks/{}/accounts", "/access/account-checks/{}/lists",
             "for the identity security engineer, close the check with nothing to do", "/access/account-checks/{}/accounts/{}/decision"),
    "SEGR": ("/access/group-change-reviews/{}/changes", "/access/group-change-reviews/{}/lists",
             "for the identity security engineer, close the review with every change matched", "/access/group-change-reviews/{}/changes/{}/decision"),
}
# a month end, 1 January, a weekend day, 29 February, the first days of April, and days spread to the end of 2028
DAYS = ["2026-12-25", "2027-01-01", "2027-01-31", "2027-02-28", "2027-04-01", "2027-04-02", "2027-06-19", "2027-10-12",
        "2028-01-01", "2028-02-29", "2028-04-03", "2028-07-09", "2028-10-31", "2028-12-31"]


def start(day: str = TODAY) -> dict:
    return build_all(date.fromisoformat(day))


def read(client, rid: str) -> dict:
    r = client.get(KINDS[rid[:4]][0].format(rid), headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def standing(client, rid: str) -> dict:
    return read(client, rid)["added_by_the_company"]["standing_by_item"]


def saved(client, rid: str, **marks) -> int:
    """Save the draft an agent saves, one row for each measure; `marks` sends another mark for an item, or leaves it out."""
    rows = [{"item": f"{m['item']} {m['title']}", "what_the_records_show": m["sentence"], "source": m["source"],
             "mark": marks.get(m["item"].replace("-", "_"), m["standing"])}
            for m in read(client, rid)["added_by_the_company"]["measures"]]
    _, path, proposal, _ = KINDS[rid[:4]]
    r = client.post(path.format(rid), headers=H, json={"rows": [x for x in rows if x["mark"] != "left out"], "proposal": proposal})
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def decide(client, rid, item, by, decision, version=1, **more) -> tuple:
    body = {"decided_by": by, "draft_version": version, "decision": decision, **more}
    r = client.post(KINDS[rid[:4].upper()][3].format(rid, item), headers={**H, "Content-Type": "application/json"}, content=json.dumps(body))
    answer = r.json()
    assert answer["applied"] is (r.status_code == 200), r.text
    return r.status_code, answer if answer["applied"] else answer["detail"]


def refused(client, *args, status=409, **kwargs) -> str:
    """The reason of a refusal, which ends with the closing sentence and leaves every record as it was."""
    data = client.app.state.ctx.store.data
    before = copy.deepcopy(data)
    code, said = decide(client, *args, **kwargs)
    assert code == status and (status == 422 or said.endswith(END)), (code, said)
    assert client.app.state.ctx.store.data == before
    return said


def reset_gives_the_start(client, day: str = TODAY) -> None:
    assert client.post("/admin/reset/access", headers=H).status_code == 200
    assert client.app.state.ctx.store.data == start(day)


# ------------------------------------------------------------------ 7. an assignment under privileged access review

def test_a_removed_assignment_is_gone_from_the_review(client, store):
    assert standing(client, "SEPV-8405") == {"SEPA-8541": "propose keep", "SEPA-8542": "propose remove",
                                             "SEPA-8543": "owner to confirm", "SEPA-8544": "propose keep"}
    saved(client, "SEPV-8405")
    held = dict(store.data["ac_privileged_assignments"]["SEPA-8542"])
    code, answer = decide(client, "SEPV-8405", "SEPA-8542", "EMP-3014", "remove", note="Told him.")
    assert code == 200 and answer["kind"] == "change" and answer["assignment_id"] == "SEPA-8542"
    assert answer["decision"] == {
        "item": "SEPA-8542", "decision": "remove", "decided_by": "EMP-3014", "decided_on": TODAY, "as": "owner of the role",
        "rule_ids": ["SE-AU-11"], "draft_version": 1, "reason": None, "note": "Told him."}
    assert "SEPA-8542" not in store.data["ac_privileged_assignments"]
    assert answer["assignment"] == {**held, "removed_on": TODAY, "removed_in": "SEPV-8405"} == store.data["ac_removed_assignments"]["SEPA-8542"]
    assert "3 assignments wait for a decision: SEPA-8541, SEPA-8543 and SEPA-8544. SEPV-8405 is not certified." in answer["message"]
    shown = read(client, "SEPV-8405")
    assert "SEPA-8542" not in shown["added_by_the_company"]["standing_by_item"] and shown["assignment_decisions"] == [answer["decision"]]
    assert shown["status"] == "open for certification"
    said = refused(client, "SEPV-8405", "SEPA-8542", "EMP-3014", "keep", reason=REASON)
    assert "A decision is already recorded on SEPA-8542 in SEPV-8405, by Ines Wakefold (EMP-3014) on 30 Nov 2026: remove." in said
    reset_gives_the_start(client)


def test_an_assignment_kept_against_the_proposal_needs_a_reason(client):
    saved(client, "SEPV-8405")
    for blank in BLANKS:
        said = refused(client, "SEPV-8405", "SEPA-8542", "EMP-3014", "keep", reason=blank)
        assert "To keep SEPA-8542 goes against the proposal of the review and needs a reason. SEPA-8542: adm.b.ormsby" in said
        assert "Finance is not a department the review names" in said
    assert "To remove SEPA-8544 goes against the proposal" in refused(client, "SEPV-8405", "SEPA-8544", "EMP-3014", "remove")
    assert decide(client, "SEPV-8405", "SEPA-8542", "EMP-3014", "keep", reason=REASON)[1]["decision"]["reason"] == REASON
    assert standing(client, "SEPV-8405")["SEPA-8542"] == "propose remove"
    refused(client, "SEPV-8405", "SEPA-8542", "EMP-3014", "remove")


def test_the_review_is_certified_when_each_assignment_is_decided_by_who_holds_it(client):
    saved(client, "SEPV-8405")
    said = refused(client, "SEPV-8405", "SEPA-8541", "EMP-3014", "keep")
    assert ("Ines Wakefold (EMP-3014) holds SEU-8161, the account of SEPA-8541, and nobody decides on their own request "
            "(SE-AU-1). Their line manager decides: Aurelio Banfield (EMP-3060).") in said
    code, answer = decide(client, "SEPV-8405", "SEPA-8541", "EMP-3060", "keep")
    assert code == 200 and answer["decision"]["rule_ids"] == ["SE-AU-11", "SE-AU-1"]
    assert "it is held by the owner of the account, Ansel Merriweather (EMP-3017)." in refused(client, "SEPV-8405", "SEPA-8543", "EMP-3014", "keep")
    assert decide(client, "SEPV-8405", "SEPA-8543", "EMP-3017", "keep")[1]["decision"]["as"] == "owner of the account"
    assert "it is held by the owner of the role, Ines Wakefold (EMP-3014)." in refused(client, "SEPV-8405", "SEPA-8544", "EMP-3060", "keep")
    assert decide(client, "SEPV-8405", "SEPA-8544", "EMP-3014", "keep")[1]["privileged_access_review"]["status"] == "open for certification"
    answer = decide(client, "SEPV-8405", "SEPA-8542", "EMP-3014", "remove")[1]
    assert "No assignment waits for a decision. SEPV-8405 reads certified." in answer["message"]
    assert read(client, "SEPV-8405")["status"] == "certified"
    reset_gives_the_start(client)


def test_one_assignment_kept_certifies_its_review(client):
    saved(client, "SEPV-8406")
    assert "held by the owner of the role, Kit Sandercock (EMP-3018)." in refused(client, "SEPV-8406", "SEPA-8551", "EMP-3709", "keep")
    code, answer = decide(client, "SEPV-8406", "SEPA-8551", "EMP-3018", "keep")
    assert code == 200 and answer["privileged_access_review"]["status"] == "certified"
    assert ("status", "certified") in [(f["label"], f["value"]) for f in read(client, "SEPV-8406")["added_by_the_company"]["facts"]]


def test_the_line_manager_decides_for_a_role_owner_who_has_not_started(client, store):
    saved(client, "SEPV-8403")
    said = refused(client, "SEPV-8403", "SEPA-8522", "EMP-3135", "remove", reason=REASON)
    assert said == ("Ottoline Rouse (EMP-3135) starts on 3 Dec 2026, and a person who has not started decides nothing. By SE-AU-11 "
                    f"their line manager decides: Kit Sandercock (EMP-3018). {END}")
    assert "it is held by the line manager of the owner of the role, Kit Sandercock (EMP-3018)." in refused(
        client, "SEPV-8403", "SEPA-8522", "EMP-3709", "remove")
    code, answer = decide(client, "SEPV-8403", "SEPA-8522", "EMP-3018", "remove")
    assert code == 200 and (answer["decision"]["as"], answer["decision"]["rule_ids"]) == ("line manager of the owner of the role", ["SE-AU-11"])
    assert decide(client, "SEPV-8403", "SEPA-8521", "EMP-3018", "keep")[0] == 200  # her own account
    store.data["rg_employees"]["EMP-3135"]["start_date"] = TODAY  # a person who starts on the day has started
    assert "held by the owner of the role, Ottoline Rouse (EMP-3135)." in refused(client, "SEPV-8403", "SEPA-8523", "EMP-3018", "keep")
    assert decide(client, "SEPV-8403", "SEPA-8523", "EMP-3135", "keep")[1]["decision"]["as"] == "owner of the role"


def test_an_assignment_of_another_role_or_removed_by_another_review_is_refused(client, store):
    saved(client, "SEPV-8405")
    assert ("SEPA-8551 is an assignment of SEPR-4 Mail administrator, and SEPV-8405 reviews SEPR-8 Payroll administrator." in
            refused(client, "SEPV-8405", "SEPA-8551", "EMP-3014", "keep"))
    assert client.post("/admin/simulate/privileged-review", headers=H).status_code == 200  # the role of SEPV-8404 again
    late = max(store.data["ac_privileged_reviews"])
    saved(client, late)
    saved(client, "SEPV-8404")
    assert decide(client, late, "SEPA-8532", "EMP-3018", "keep")[0] == 200
    manager = store.data["rg_employees"]["EMP-3018"]["manager_id"]  # SEPA-8531 is the role owner's own
    answer = decide(client, "SEPV-8404", "SEPA-8531", manager, "remove", reason=REASON)[1]
    assert f"SEPA-8531 was removed on 30 Nov 2026 in SEPV-8404. {END}" == refused(client, late, "SEPA-8531", manager, "keep")
    assert f"{late} reads certified." in answer["message"]  # nothing of the role is left to decide there
    assert read(client, "SEPV-8404")["status"] == "open for certification"


# ------------------------------------------------------------------ 8. an account under account check

CHECK = "SEAK-8604"


def test_a_leavers_account_is_disabled_once(client, store):
    assert standing(client, CHECK) == {"SEU-8163": "holder has left", "SEU-8164": "no owner", "SEU-8162": "dormant",
                                       "SEU-8166": "dormant", "SEU-8165": "active"}
    saved(client, CHECK)
    assert "To keep SEU-8163 needs a reason: its holder has left. SEU-8163: adm.c.fairleigh" in refused(client, CHECK, "SEU-8163", "EMP-3709", "keep")
    assert "by the identity security engineer, Melyn Opie (EMP-3709)." in refused(client, CHECK, "SEU-8163", "EMP-3700", "disable")
    code, answer = decide(client, CHECK, "SEU-8163", "EMP-3709", "disable")
    assert code == 200 and answer["account"]["enabled"] is False and store.data["ac_accounts"]["SEU-8163"]["enabled"] is False
    assert answer["decision"] == {
        "item": "SEU-8163", "decision": "disable", "decided_by": "EMP-3709", "decided_on": TODAY, "as": "identity security engineer",
        "rule_ids": ["SE-AU-12"], "draft_version": 1, "reason": None, "note": None}
    assert "3 accounts wait for a decision: SEU-8164, SEU-8162 and SEU-8166. SEAK-8604 stays open" in answer["message"]
    shown = read(client, CHECK)
    assert shown["added_by_the_company"]["standing_by_item"]["SEU-8163"] == "already disabled" and shown["account_decisions"] == [answer["decision"]]
    assert "A decision is already recorded on SEU-8163 in SEAK-8604, by Melyn Opie" in refused(client, CHECK, "SEU-8163", "EMP-3709", "keep", reason=REASON)
    reset_gives_the_start(client)


def test_a_service_account_gets_an_owner_before_anything_else(client, store):
    saved(client, CHECK)
    for decision in ("disable", "keep"):
        assert "By SE-DA-2 a service account needs a new owner before anything else is done. SEU-8164: svc-badgeprint" in refused(
            client, CHECK, "SEU-8164", "EMP-3709", decision, reason=REASON)
    said = refused(client, CHECK, "SEU-8164", "EMP-3709", "name an owner", owner_id="EMP-3153")
    assert "Corvin Fairleigh (EMP-3153) left on 18 Nov 2026 (SELV-1)" in said
    assert "EMP-9999" in refused(client, CHECK, "SEU-8164", "EMP-3709", "name an owner", owner_id="EMP-9999", status=404)
    said = refused(client, CHECK, "SEU-8164", "EMP-3709", "name an owner", owner_id="EMP-3709")
    assert "is the owner named for SEU-8164, and nobody decides on their own request (SE-AU-1). Their line manager decides: Isaura Penhaligon (EMP-3700)." in said
    code, answer = decide(client, CHECK, "SEU-8164", "EMP-3709", "name an owner", owner_id="EMP-3019")
    assert code == 200 and answer["account"]["employee_id"] == "EMP-3019" == answer["decision"]["owner_id"]
    assert standing(client, CHECK)["SEU-8164"] == "active"
    assert "already recorded on SEU-8164" in refused(client, CHECK, "SEU-8164", "EMP-3709", "disable", reason=REASON)
    reset_gives_the_start(client)


def test_a_service_account_is_not_given_to_a_person_who_has_not_started(client, store):
    saved(client, CHECK)
    assert ("Ottoline Rouse (EMP-3135) starts on 3 Dec 2026, and a service account is not given to a person who has not started."
            in refused(client, CHECK, "SEU-8164", "EMP-3709", "name an owner", owner_id="EMP-3135"))
    store.data["rg_employees"]["EMP-3135"]["start_date"] = TODAY  # a person who starts on the day has started
    assert decide(client, CHECK, "SEU-8164", "EMP-3709", "name an owner", owner_id="EMP-3135")[0] == 200


def test_a_dormant_account_is_decided_with_the_answer_of_its_holder(client):
    saved(client, CHECK)
    for decision in ("disable", "keep"):
        for blank in BLANKS:
            assert "ask the holder or owner whether it is still needed, and give the answer. SEU-8162: e.stallard" in refused(
                client, CHECK, "SEU-8162", "EMP-3709", decision, reason=blank)
    assert "An owner is named only for a service account marked no owner, and SEU-8162 is marked dormant." in refused(
        client, CHECK, "SEU-8162", "EMP-3709", "name an owner", owner_id="EMP-3019")
    assert decide(client, CHECK, "SEU-8162", "EMP-3709", "keep", reason=REASON)[1]["account"]["enabled"] is True
    assert standing(client, CHECK)["SEU-8162"] == "dormant"
    said = refused(client, CHECK, "SEU-8166", "EMP-3709", "disable", reason=REASON)
    assert "Melyn Opie (EMP-3709) holds SEU-8166, the account under check, and nobody decides on their own request (SE-AU-1)" in said
    assert "Their line manager decides: Isaura Penhaligon (EMP-3700)." in said
    answer = decide(client, CHECK, "SEU-8166", "EMP-3700", "disable", reason=REASON)[1]
    assert answer["decision"]["as"] == "line manager, in place of the identity security engineer"


def test_an_account_with_nothing_to_decide_or_of_another_check_is_refused(client):
    saved(client, CHECK)
    saved(client, "SEAK-8603")
    for decision in ("disable", "keep"):
        assert "SEU-8165 is active, and nothing is to be decided on it. SEU-8165: b.mowbray" in refused(
            client, CHECK, "SEU-8165", "EMP-3709", decision, reason=REASON)
        assert "SEU-8152 is already disabled" in refused(client, "SEAK-8603", "SEU-8152", "EMP-3709", decision, reason=REASON)
    assert "SEU-8101 j.kilbride is not in SEAK-8604, which covers the people's accounts of Plant engineering" in refused(
        client, CHECK, "SEU-8101", "EMP-3709", "disable")


# ------------------------------------------------------------------ 13. a change to an administrator group

REVIEW = "SEGR-8704"


def test_a_change_with_no_ticket_is_ordered_reversed(client, store):
    assert standing(client, REVIEW) == {"SEGC-8741": "no ticket", "SEGC-8742": "matched", "SEGC-8743": "no ticket"}
    saved(client, REVIEW)
    assert "by the identity security engineer, Melyn Opie (EMP-3709)." in refused(client, REVIEW, "SEGC-8741", "EMP-3702", "reverse", at="10:15")
    code, answer = decide(client, REVIEW, "SEGC-8741", "EMP-3709", "reverse", at="10:15")
    assert code == 200 and answer["decision"]["ticket_id"] == "SEKT-901" and answer["decision"]["as"] == "identity security engineer"
    ticket = answer["access_ticket"]
    assert ticket == {"id": "SEKT-901", "group_id": "SEAG-3", "account_id": "SEU-8117", "action": "removed", "approved_by": "EMP-3709",
                      "approved_at": f"{TODAY}T10:15", "status": "approved", "reverses": "SEGC-8741"} == store.data["ac_access_tickets"]["SEKT-901"]
    shown = read(client, REVIEW)
    assert shown["change_decisions"] == [answer["decision"]] and shown["added_by_the_company"]["standing_by_item"]["SEGC-8741"] == "no ticket"
    assert "2 changes wait for a decision: SEGC-8742 and SEGC-8743." in answer["message"]
    assert "already recorded on SEGC-8741 in SEGR-8704" in refused(client, REVIEW, "SEGC-8741", "EMP-3709", "let it stand", reason=REASON)
    # The reversal, when an administrator makes it, matches the ticket.
    store.data["ac_group_changes"]["SEGC-8799"] = {
        "id": "SEGC-8799", "at": f"{TODAY}T11:00", "group_id": "SEAG-3", "action": "removed", "account_id": "SEU-8117",
        "made_by": "SEU-8111", "ticket_id": "SEKT-901"}
    store.data["ac_group_change_reviews"]["SEGR-8799"] = {**store.data["ac_group_change_reviews"]["SEGR-8702"], "id": "SEGR-8799", "window_to": TODAY}
    assert standing(client, "SEGR-8799")["SEGC-8799"] == "matched"
    del store.data["ac_group_changes"]["SEGC-8799"], store.data["ac_group_change_reviews"]["SEGR-8799"]
    reset_gives_the_start(client)


def test_a_change_that_does_not_match_stands_only_with_a_reason(client):
    saved(client, REVIEW)
    for blank in BLANKS:
        said = refused(client, REVIEW, "SEGC-8743", "EMP-3709", "let it stand", reason=blank)
        assert "To let SEGC-8743 stand needs a reason, as it is marked no ticket. SEGC-8743: on 15 Nov 2026 at 16:30" in said
        assert "The change names no ticket." in said
    answer = decide(client, REVIEW, "SEGC-8743", "EMP-3709", "let it stand", reason=REASON)[1]
    assert answer["access_ticket"] is None and "ticket_id" not in answer["decision"]


def test_the_line_manager_decides_on_a_change_to_the_engineers_own_membership(client, store):
    saved(client, REVIEW)
    said = refused(client, REVIEW, "SEGC-8742", "EMP-3709", "let it stand")
    assert "Melyn Opie (EMP-3709) holds SEU-8112, the account added in SEGC-8742, and nobody decides on their own request (SE-AU-1)" in said
    assert "needs a reason, as it is marked matched" in refused(client, REVIEW, "SEGC-8742", "EMP-3700", "reverse", at="10:15")
    code, answer = decide(client, REVIEW, "SEGC-8742", "EMP-3700", "let it stand")
    assert code == 200 and answer["decision"]["rule_ids"] == ["SE-AU-13", "SE-AU-1"]
    store.data["ac_group_changes"]["SEGC-8741"]["made_by"] = "SEU-8112"
    assert "holds SEU-8112, the account that made SEGC-8741, and nobody decides" in refused(
        client, REVIEW, "SEGC-8741", "EMP-3709", "let it stand", reason=REASON)


def test_a_change_the_review_does_not_cover_or_another_review_decided_is_refused(client, store):
    saved(client, REVIEW)
    assert "SEGC-8731 was made on 9 Nov 2026 at 11:00, outside the window of SEGR-8704, 13 Nov 2026 to 15 Nov 2026." in refused(
        client, REVIEW, "SEGC-8731", "EMP-3709", "let it stand")
    assert "is a change to SEAG-9 Finance report readers, which is not an administrator group" in refused(
        client, "SEGR-8701", "SEGC-8714", "EMP-3709", "let it stand", reason=REASON)
    assert client.post("/admin/simulate/group-change-review", headers=H).status_code == 200  # the window of SEGR-8702 again
    late = max(store.data["ac_group_change_reviews"])
    saved(client, late)
    saved(client, "SEGR-8702")
    assert decide(client, "SEGR-8702", "SEGC-8721", "EMP-3709", "reverse", at="10:15", reason=REASON)[0] == 200
    assert "already recorded on SEGC-8721 in SEGR-8702" in refused(client, late, "SEGC-8721", "EMP-3709", "let it stand", reason=REASON)
    answer = decide(client, late, "SEGC-8722", "EMP-3709", "let it stand", reason=REASON)[1]
    assert "SEGC-8721" not in answer["message"]


# ------------------------------------------------------------------ the three changes

ONE_EACH = [("SEPV-8405", "SEPA-8542", "EMP-3014", "remove", {}, "decide_privileged_assignment", ("review_id", "assignment_id")),
            ("SEAK-8604", "SEU-8164", "EMP-3709", "name an owner", {"owner_id": "EMP-3019"}, "decide_checked_account", ("check_id", "account_id")),
            ("SEGR-8704", "SEGC-8741", "EMP-3709", "reverse", {"at": "10:15"}, "decide_group_change", ("review_id", "change_id"))]


@pytest.mark.parametrize("rid, item, by, decision, more, name, ids", ONE_EACH, ids=[x[5] for x in ONE_EACH])
def test_each_change_rests_on_a_right_draft_and_takes_only_its_form(client, rid, item, by, decision, more, name, ids):
    def no(version=1, status=409, **other):
        return refused(client, rid, item, by, decision, version, status=status, **{**more, **other})

    assert f"{rid} has no saved " in no() and "None is saved." in no()
    now = standing(client, rid)[item]
    wrong = next(x for x in standing(client, rid).values() if x != now)
    saved(client, rid, **{item.replace("-", "_"): wrong})
    saved(client, rid, **{item.replace("-", "_"): "left out"})
    assert f"Version 1 marks {item} {wrong}, and the records now show {now}: {item}" in no()
    assert f"Version 2 has no row on {item}, and the records now show {now}" in no(2)
    assert "The saved versions are 1 and 2." in no(3)
    saved(client, rid)
    for field in ("reason", "note"):
        assert f"body.{field}" in no(3, 422, **{field: "A half \ud800 of a pair"})
    no(3, 422, reason="too short")
    no(3, 422, role="head")
    for version in (True, "1", 1.5, 0, float("nan"), float("inf"), None):
        no(version, 422)
    no(10 ** 40)
    for changed in ((rid[:4] + "-0", item, by), (rid, "SEXX-0", by), (rid, item, "EMP-9999")):
        refused(client, *changed, decision, 3, status=404, **more)
    refused(client, rid, item, by, "approve", 3, status=422, **more)
    if more:  # the field that goes with one decision alone
        assert f"{next(iter(more))}: to " in no(3, 422, **{next(iter(more)): ""})
        other = {"name an owner": "keep", "reverse": "let it stand"}[decision]
        assert f"{next(iter(more))}: to " in refused(client, rid, item, by, other, 3, status=422, reason=REASON, **more)
    if "at" in more:
        no(3, 422, at="24:00")

    call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
        "name": name, "arguments": {**dict(zip(ids, (rid, item))), "decided_by": by, "draft_version": 3, "decision": decision, **more}}}
    by_mcp = json.loads(client.post("/access/mcp", headers=H, json=call).json()["result"]["content"][0]["text"])
    assert by_mcp["applied"] is True
    again = client.post("/access/mcp", headers=H, json=call).json()["result"]
    assert again["isError"] and again["content"][0]["text"].startswith("HTTP 409")
    reset_gives_the_start(client)
    for _ in range(3):
        saved(client, rid)
    code, by_http = decide(client, rid.lower(), item.lower(), by.lower(), decision.upper(), 3.0, **more)
    assert code == 200 and by_http == by_mcp
    reset_gives_the_start(client)


def test_the_planted_records_move_no_case_of_an_agent(client, store):
    def cases() -> list:
        out = []
        for path in sorted(SPECS.glob("*.yaml")):
            spec = yaml.safe_load(path.read_text(encoding="utf-8"))
            for case in spec["cases"] if spec["system"] == "access" else ():
                answer = {"answer": json.dumps({"picks": case["picks"]})} if case.get("picks") else None
                r = client.get("/access" + spec["read_path"] % case["id"], headers=H, params=answer)
                assert r.status_code == 200, (spec["id"], case["id"])
                out.append((spec["id"], case["id"], r.json()))
        return out

    with_them = cases()
    for name, ids in PLANTED.items():
        for i in ids:
            del store.data[name][i]
    assert cases() == with_them and len(with_them) >= 12


@pytest.mark.parametrize("day", DAYS)
def test_the_cases_stand_on_any_day(day):
    calls = [  # record, item, by, decision, more, applied
        ("SEPV-8405", "SEPA-8542", "EMP-3014", "keep", {}, False), ("SEPV-8405", "SEPA-8542", "EMP-3014", "remove", {}, True),
        ("SEPV-8405", "SEPA-8541", "EMP-3014", "keep", {}, False), ("SEPV-8405", "SEPA-8541", "EMP-3060", "keep", {}, True),
        ("SEPV-8405", "SEPA-8543", "EMP-3014", "keep", {}, False), ("SEPV-8405", "SEPA-8543", "EMP-3017", "keep", {}, True),
        ("SEPV-8405", "SEPA-8544", "EMP-3014", "keep", {}, True), ("SEPV-8406", "SEPA-8551", "EMP-3018", "keep", {}, True),
        ("SEPV-8403", "SEPA-8522", "EMP-3135", "remove", {}, False), ("SEPV-8403", "SEPA-8522", "EMP-3018", "remove", {}, True),
        (CHECK, "SEU-8163", "EMP-3709", "disable", {}, True), (CHECK, "SEU-8164", "EMP-3709", "disable", {}, False),
        (CHECK, "SEU-8164", "EMP-3709", "name an owner", {"owner_id": "EMP-3153"}, False),
        (CHECK, "SEU-8164", "EMP-3709", "name an owner", {"owner_id": "EMP-3135"}, False),
        (CHECK, "SEU-8164", "EMP-3709", "name an owner", {"owner_id": "EMP-3019"}, True),
        (CHECK, "SEU-8165", "EMP-3709", "disable", {}, False), (CHECK, "SEU-8166", "EMP-3709", "disable", {"reason": REASON}, False),
        (CHECK, "SEU-8166", "EMP-3700", "disable", {"reason": REASON}, True), (CHECK, "SEU-8162", "EMP-3709", "disable", {}, False),
        (REVIEW, "SEGC-8741", "EMP-3709", "reverse", {"at": "10:15"}, True), (REVIEW, "SEGC-8743", "EMP-3709", "let it stand", {}, False),
        (REVIEW, "SEGC-8742", "EMP-3709", "let it stand", {}, False), (REVIEW, "SEGC-8742", "EMP-3700", "let it stand", {}, True)]
    app = create_app(make_env(COMPANY_TODAY=day))
    with TestClient(app) as client:
        for rid in ("SEPV-8403", "SEPV-8405", "SEPV-8406", CHECK, REVIEW):
            saved(client, rid)
        for rid, item, by, decision, more, applied in calls:
            assert decide(client, rid, item, by, decision, **more)[0] == (200 if applied else 409), (rid, item, by, decision)
        assert read(client, "SEPV-8405")["status"] == read(client, "SEPV-8406")["status"] == "certified"
        now = standing(client, CHECK)
        assert (now["SEU-8163"], now["SEU-8164"]) == ("already disabled", "active")
        reset_gives_the_start(client, day)

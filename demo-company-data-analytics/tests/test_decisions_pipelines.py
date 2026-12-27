"""The changes of the pipelines and data quality system, held to the cases of scenarios/pipelines-decisions.md: the decision on
a schema change, the sending of its notice, the decision on a proposed check and the closing of a quality incident."""
import copy
import json
from datetime import date, timedelta
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from company_data_analytics.app import create_app
from company_data_analytics.seed import build_all
from conftest import H, TODAY, make_env

START = date.fromisoformat(TODAY)
SPECS = [s for s in (yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(
    (Path(__file__).resolve().parents[1] / "tools" / "specs").glob("*.yaml"))) if s["system"] == "pipelines"]
KINDS = {"DTS": ("schema-changes", "impact-reports"), "DTCN": ("change-notices", "drafts"),
         "DTQ": ("column-profiles", "check-proposals"), "DTI": ("quality-incidents", "briefs")}
SETS = {"DTS": "pi_schema_changes", "DTCN": "pi_change_notices", "DTQ": "pi_profiles", "DTI": "pi_quality_incidents"}
PLANTED = [f"DTS-{n}" for n in range(608, 614)] + ["DTCN-704", "DTCN-705", "DTCN-706", "DTQ-505", "DTQ-506", "DTI-406", "DTI-407"]
SENT = {**H, "Content-Type": "application/json"}
HALF, BLANKS = "a\ud800", ("", " ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f")
WHY = "The support form has made it a needed field."
OWNER = [{"asset_id": "DTB-6", "owner_id": "EMP-3054"}]
DONE = {"what_was_done": "The late file was loaded again."}
DAYS = [START, date(2026, 12, 25), date(2026, 12, 31), date(2027, 1, 1), date(2027, 1, 2), date(2027, 1, 31), date(2027, 4, 1),
        date(2027, 4, 4), date(2027, 6, 30), date(2028, 1, 1), date(2028, 2, 28), date(2028, 2, 29), date(2028, 3, 1),
        date(2028, 4, 2), date(2028, 12, 31)]


def ahead(n, today=START):
    return (today + timedelta(days=n)).isoformat()


def approval(days=7, today=START, **more):
    return {"decision": "approve", "at": "14:00", "takes_effect_on": ahead(days, today), **more}


def path_of(ident, column=None):
    base = f"/pipelines/{KINDS[ident.split('-')[0]][0]}/{ident}"
    if column:
        return f"{base}/checks/{column}/decision"
    return base + {"DTS": "/decision", "DTCN": "/send", "DTI": "/close"}[ident.split("-")[0]]


def review(client, ident):
    got = client.get(f"/pipelines/{KINDS[ident.split('-')[0]][0]}/{ident}/review", headers=H)
    assert got.status_code == 200, got.text
    return got.json()


def standings(client, ident):
    return review(client, ident)["added_by_the_company"]["standing_by_item"]


def draft(client, ident, **marks):
    """Save the draft the agent would, with the present standings, or with another mark on an item, and give its version."""
    kind, drafts = KINDS[ident.split("-")[0]]
    spec = next(s for s in SPECS if s.get("drafts_path", "").startswith(f"/{kind}/"))
    rows = [{"item": f"{m['item']} {m['title']}", "what_the_records_show": m["sentence"], "source": m["source"],
             "mark": marks.get(m["item"], m["standing"])} for m in review(client, ident)["added_by_the_company"]["measures"]]
    got = client.post(f"/pipelines/{kind}/{ident}/{drafts}", headers=H, json={"rows": rows, "proposal": spec["otherwise"]})
    assert got.status_code == 200, got.text
    return got.json()["draft"]["version"]


def call(client, ident, who, column=None, **body):
    """The change on a record. A refusal gives its reason, ends that nothing was done and leaves the data as it was."""
    held = client.app.state.ctx.store
    before = copy.deepcopy(held.data)
    r = client.post(path_of(ident, column), headers=SENT, content=json.dumps({"decided_by": who, "draft_version": 1, **body}))
    said = r.json()
    assert said["applied"] is (r.status_code == 200), said
    if r.status_code == 200:
        assert said["kind"] == "change" and "simulated company" in said["message"], said
        return 200, said
    assert held.data == before
    if r.status_code != 422:
        ends = {"DTCN": "Nothing was sent.", "DTI": "Nothing was closed."}.get(ident.split("-")[0], "Nothing was changed.")
        assert said["detail"].endswith(" " + ends), said
    return r.status_code, said["detail"]


def refused(client, status, words, *args, **body):
    got, said = call(client, *args, **body)
    assert got == status and words in said, (args, body, got, said)


def done(client, *args, **body):
    got, said = call(client, *args, **body)
    assert got == 200, (args, body, said)
    return said


def put_back(client, store):
    assert client.post("/admin/reset/pipelines", headers=H).status_code == 200
    assert store.data == build_all(store.settings.company_today)


# ------------------------------------------------------------------ a schema change

def test_an_approved_change_opens_its_notice(client, store):
    draft(client, "DTS-608")
    refused(client, 409, "6 Dec 2026 is 6 days ahead, and a notice goes out 7 days or more before", "DTS-608", "EMP-3723", **approval(6))
    refused(client, 409, "30 Nov 2026 is 0 days ahead", "DTS-608", "EMP-3723", **approval(0))
    refused(client, 409, "29 Nov 2026 is 1 day ago", "DTS-608", "EMP-3723", **approval(-1))
    said = done(client, "DTS-608", "EMP-3723", **approval(7, note="Agreed at the weekly review."))
    assert said["decision"] == review(client, "DTS-608")["decision"] == {
        "decision": "approve", "decided_by": "EMP-3723", "decided_on": TODAY, "as": "data governance lead", "rule_ids": ["DT-AU-21"],
        "draft_version": 1, "reason": None, "note": "Agreed at the weekly review.", "at": "14:00", "takes_effect_on": "2026-12-07",
        "notice_id": "DTCN-791"}
    assert store.data["pi_change_notices"]["DTCN-791"] == said["change_notice"] == {
        "id": "DTCN-791", "schema_change_id": "DTS-608", "approved_by": "EMP-3723", "approved_at": f"{TODAY}T14:00",
        "takes_effect_on": "2026-12-07", "migration": None, "status": "drafting, awaiting the change owner"}
    listed = {c["id"]: c for c in client.get("/pipelines/schema-changes", headers=H).json()["items"]}
    assert listed["DTS-608"]["status"] == "approved, notice to be sent" and listed["DTS-608"]["decision"] == said["decision"]
    assert standings(client, "DTCN-791") == {"DTS-608": "change", "DTB-5": "must migrate", "Migration": "no migration"}
    assert client.get("/catalogue/tables/DTT-14", headers=H).json()["columns"] == build_all(START)["ca_tables"]["DTT-14"]["columns"]
    refused(client, 409, "already recorded on DTS-608, by Sidony Polwhele (EMP-3723) on 30 Nov 2026: approve.", "DTS-608", "EMP-3723", **approval())
    refused(client, 409, "already recorded on DTS-608", "DTS-608", "EMP-3723", decision="send back", reason="The day does not suit.")
    put_back(client, store)
    draft(client, "DTS-608")
    assert done(client, "DTS-608", "EMP-3723", **approval())["change_notice"]["id"] == "DTCN-791"


def test_an_asset_that_breaks_has_an_owner_named_before_the_approval(client):
    draft(client, "DTS-609")
    refused(client, 409, "DTB-6 Technician league table, a dashboard with no owner on file", "DTS-609", "EMP-3723", **approval())
    for asset, why in (("DTB-3", "it is not an asset that breaks with no owner on file"), ("DTB-99", "it is not an asset")):
        refused(client, 409, f"No owner is named for {asset} here: {why}", "DTS-609", "EMP-3723",
                **approval(owners=OWNER + [{"asset_id": asset, "owner_id": "EMP-3054"}]))
    refused(client, 409, "EMP-3131) starts on 7 Dec 2026", "DTS-609", "EMP-3723", **approval(owners=[{"asset_id": "DTB-6", "owner_id": "EMP-3131"}]))
    refused(client, 404, "No employee with id EMP-9999", "DTS-609", "EMP-3723", **approval(owners=[{"asset_id": "DTB-6", "owner_id": "EMP-9999"}]))
    refused(client, 422, "is given twice", "DTS-609", "EMP-3723", **approval(owners=OWNER + [{"asset_id": "dtb-6", "owner_id": "EMP-3050"}]))
    said = done(client, "DTS-609", "EMP-3723", **approval(owners=OWNER, migration="Read FixRate; the values are the same."))
    assert said["change_notice"]["owners"] == OWNER
    assert client.get("/reporting/dashboards/DTB-6", headers=H).json()["owner_id"] is None
    assert standings(client, "DTCN-791") == {"DTS-609": "change", "DTB-3": "must migrate", "DTB-6": "owner missing", "Migration": "migration on file"}
    draft(client, "DTCN-791")
    refused(client, 409, "an owner is named for it already", "DTCN-791", "EMP-3726", owners=OWNER)
    assert [t["owner_id"] for t in done(client, "DTCN-791", "EMP-3726")["decision"]["told"]] == ["EMP-3054", "EMP-3054"]


def test_nobody_approves_their_own_change_and_one_that_breaks_nothing_opens_no_notice(client, store):
    draft(client, "DTS-610")
    refused(client, 409, "would decide on their own request, and nobody does (DT-AU-1). It is decided by the line manager of the data "
            "governance lead, Ezra Penhallow (EMP-3720)", "DTS-610", "EMP-3723", **approval())
    refused(client, 409, "is before the company date", "DTS-610", "EMP-3720", **approval(-1))
    refused(client, 409, "No asset breaks with DTS-610", "DTS-610", "EMP-3720", **approval(migration="Read DepartmentId."))
    refused(client, 409, "No owner is named for DTB-11", "DTS-610", "EMP-3720", **approval(owners=[{"asset_id": "DTB-11", "owner_id": "EMP-3054"}]))
    said = done(client, "DTS-610", "EMP-3720", **approval(0))
    assert said["change_notice"] is None and said["decision"]["notice_id"] is None and said["decision"]["rule_ids"] == ["DT-AU-21", "DT-AU-1"]
    assert said["schema_change"]["status"] == "approved, no notice needed"
    assert store.data["pi_change_notices"] == build_all(START)["pi_change_notices"]


def test_a_change_is_sent_back_with_a_reason_and_no_field_of_a_notice(client):
    draft(client, "DTS-608")
    refused(client, 422, "to send back needs a reason", "DTS-608", "EMP-3723", decision="send back")
    for field, value in (("at", "14:00"), ("takes_effect_on", ahead(9)), ("migration", "Read it."), ("owners", OWNER)):
        refused(client, 422, f"{field} is left out", "DTS-608", "EMP-3723", decision="send back", reason=WHY, **{field: value})
    for field in ("at", "takes_effect_on"):
        refused(client, 422, f"to approve needs {field}", "DTS-608", "EMP-3723", **{k: v for k, v in approval().items() if k != field})
    said = done(client, "DTS-608", "EMP-3723", decision="send back", reason=WHY)
    assert said["change_notice"] is None and said["schema_change"]["status"] == "sent back to the person who proposed it"
    assert review(client, "DTS-608")["decision"]["reason"] == WHY
    refused(client, 409, "already recorded on DTS-608, by Sidony Polwhele (EMP-3723) on 30 Nov 2026: send back.", "DTS-608", "EMP-3723", **approval())


def test_who_decides_on_a_change_when_and_on_which_draft(client):
    refused(client, 409, "DTS-608 has no saved schema change impact report with version 1. None is saved.", "DTS-608", "EMP-3723", **approval())
    draft(client, "DTS-608", **{"DTB-5": "unaffected"})
    refused(client, 409, "Version 1 marks DTB-5 unaffected, and the records now show breaks", "DTS-608", "EMP-3723", **approval())
    draft(client, "DTS-608")
    refused(client, 409, "The saved versions are 1 and 2", "DTS-608", "EMP-3723", **approval(draft_version=3))
    refused(client, 409, "By DT-AU-21 it is held by the data governance lead, Sidony Polwhele", "DTS-608", "EMP-3724", **approval(draft_version=2))
    refused(client, 409, "was proposed on 30 Nov 2026 at 09:15", "DTS-608", "EMP-3723", **approval(draft_version=2, at="09:14"))
    refused(client, 409, "by Sidony Polwhele (EMP-3723) on 27 Nov 2026: approve. Its notice is DTCN-701.", "DTS-605", "EMP-3723", **approval())
    done(client, "DTS-608", "EMP-3723", **approval(draft_version=2, at="09:15"))


# ------------------------------------------------------------------ a change notice

def test_the_person_who_proposed_the_change_sends_its_notice_7_days_ahead(client, store):
    draft(client, "DTCN-704")
    refused(client, 409, "By DT-AU-22 it is held by the change owner, Melyn Chynoweth (EMP-3727)", "DTCN-704", "EMP-3723")
    refused(client, 409, "holds how a consumer migrates already", "DTCN-704", "EMP-3727", migration="Another way.")
    refused(client, 409, "is put back, not brought forward to 6 Dec 2026", "DTCN-704", "EMP-3727", takes_effect_on=ahead(6))
    refused(client, 409, "No owner is named for DTB-2 here", "DTCN-704", "EMP-3727", owners=[{"asset_id": "DTB-2", "owner_id": "EMP-3054"}])
    said = done(client, "DTCN-704", "EMP-3727", note="Told on the board too.")
    assert "Fergus Wainhouse (EMP-3033) for DTB-2" in said["message"] and "No message leaves" in said["message"]
    held = review(client, "DTCN-704")
    assert held["status"] == "sent" and held["decision"] == said["decision"] == {
        "decision": "send", "decided_by": "EMP-3727", "decided_on": TODAY, "as": "change owner", "rule_ids": ["DT-AU-22"],
        "draft_version": 1, "reason": None, "note": "Told on the board too.",
        "told": [{"asset_id": "DTB-2", "asset": "Stock cover", "owner_id": "EMP-3033"}]}
    assert "owners" not in held and review(client, "DTS-611")["status"] == "approved, notice sent"
    refused(client, 409, "already recorded on DTCN-704, by Melyn Chynoweth (EMP-3727) on 30 Nov 2026: send.", "DTCN-704", "EMP-3727")
    put_back(client, store)


def test_a_notice_with_no_way_to_migrate_waits_for_one(client):
    draft(client, "DTCN-705")
    for blank in ({}, *({"migration": b} for b in BLANKS)):
        refused(client, 409, "It is not sent until one is written (DT-CN-3)", "DTCN-705", "EMP-3724", **blank)
    said = done(client, "DTCN-705", "EMP-3724", migration="Read TargetAmount in place of Target.")
    assert [(t["asset_id"], t["owner_id"]) for t in said["decision"]["told"]] == [("DTB-5", "EMP-3350"), ("DTB-8", "EMP-3350")]
    held = review(client, "DTCN-705")["added_by_the_company"]
    assert held["standing_by_item"]["Migration"] == "migration on file"
    assert held["measures"][-1]["sentence"] == "As the change owner wrote it when the notice was sent: Read TargetAmount in place of Target."
    assert said["decision"]["migration"] == "Read TargetAmount in place of Target."


def test_a_way_to_migrate_on_file_before_the_sending_is_as_written_at_the_approval(client):
    was = review(client, "DTCN-704")["added_by_the_company"]["measures"][-1]
    assert was["sentence"] == "As written when the change was approved: Read CoverDate in place of Day; the values are the same."
    draft(client, "DTCN-704")
    assert "migration" not in done(client, "DTCN-704", "EMP-3727")["decision"]
    assert review(client, "DTCN-704")["added_by_the_company"]["measures"][-1] == was


def test_a_notice_sent_closes_the_other_notices_of_the_change(client, store):
    def arrive():
        return client.post("/admin/simulate/change-notice", headers=H).json()

    waiting, closed = "drafting, awaiting the change owner", "closed, the owners are told by DTCN-701"
    first, second = arrive()["item_id"], arrive()["item_id"]
    assert review(client, first)["status"] == review(client, second)["status"] == waiting
    draft(client, "DTCN-701")
    said = done(client, "DTCN-701", "EMP-3724")
    assert f"{first} and {second} are closed, for the owners are told of DTS-605 by DTCN-701." in said["message"]
    assert review(client, "DTCN-701")["status"] == "sent" and review(client, "DTCN-702")["status"] == waiting
    late = arrive()
    assert "The owners are told of it by DTCN-701, so it is not to be sent." in json.dumps(late) and "awaits" not in json.dumps(late)
    for ident in (first, second, late["item_id"]):
        held = review(client, ident)
        assert held["status"] == closed and "decision" not in held
        draft(client, ident)
        refused(client, 409, "The owners are told of DTS-605 already, by the notice DTCN-701, sent by Hollis Bodinnar", ident, "EMP-3724")
    put_back(client, store)
    assert "awaits the change owner" in json.dumps(arrive())


def test_a_notice_waits_for_an_owner_and_for_a_day_far_enough(client):
    draft(client, "DTCN-706")
    refused(client, 409, "An owner is named for DTB-6 first (DT-CN-2)", "DTCN-706", "EMP-3726")
    refused(client, 409, "6 Dec 2026 is 6 days ahead", "DTCN-706", "EMP-3726", owners=OWNER)
    refused(client, 404, "EMP-9999", "DTCN-706", "EMP-3726", owners=[{"asset_id": "DTB-6", "owner_id": "EMP-9999"}])
    said = done(client, "DTCN-706", "EMP-3726", owners=OWNER, takes_effect_on=ahead(7))
    assert said["change_notice"]["owners"] == OWNER and said["change_notice"]["takes_effect_on"] == ahead(7)
    facts = {f["label"]: f["value"] for f in review(client, "DTCN-706")["added_by_the_company"]["facts"]}
    assert facts["takes effect"] == "7 Dec 2026" and facts["status"] == "sent"


def test_a_notice_rests_on_a_saved_draft_and_the_owners_are_told_of_a_change_once(client):
    refused(client, 409, "DTCN-704 has no saved schema change notice with version 1", "DTCN-704", "EMP-3727")
    draft(client, "DTCN-704", **{"Migration": "no migration"})
    refused(client, 409, "Version 1 marks Migration no migration, and the records now show migration on file", "DTCN-704", "EMP-3727")
    copied = client.post("/admin/simulate/change-notice", headers=H).json()["item_id"]
    draft(client, copied)
    draft(client, "DTCN-701")
    done(client, copied, "EMP-3724")
    refused(client, 409, f"The owners are told of DTS-605 already, by the notice {copied}, sent by Hollis Bodinnar", "DTCN-701", "EMP-3724")


# ------------------------------------------------------------------ a proposed check

def test_an_approved_check_is_a_monitor_with_no_reading(client, store):
    draft(client, "DTQ-505")
    refused(client, 409, "By DT-AU-23 it is held by the data owner, Imogen Hartree (EMP-3043)", "DTQ-505", "EMP-3737", "CallbackId", decision="approve")
    said = done(client, "DTQ-505", "EMP-3043", "ContactPhone", decision="approve")
    monitor = {"id": "DTN-91", "table_id": "DTT-25", "pipeline_id": "DTP-5", "measure": "{} of ContactPhone values left empty",
               "limit_kind": "at most", "limit": 3.0, "unit": "%", "readings": [], "column": "ContactPhone"}
    assert said["monitor"] == monitor == client.get("/pipelines/monitors", headers=H).json()["items"][-1]
    assert said["decision"]["item"] == "ContactPhone" and said["decision"]["limit"] == 3.0 and said["decision"]["monitor_id"] == "DTN-91"
    assert review(client, "DTQ-505")["check_decisions"] == [said["decision"]] and standings(client, "DTQ-505")["ContactPhone"] == "already checked"
    for column in ("ContactPhone", "contactphone"):
        refused(client, 409, "already recorded on ContactPhone in DTQ-505, by Imogen Hartree", "DTQ-505", "EMP-3043", column, decision="approve")
    put_back(client, store)


def test_the_limit_of_a_check_is_changed(client):
    draft(client, "DTQ-505")
    phone = ("DTQ-505", "EMP-3043", "ContactPhone")
    refused(client, 409, "The limit proposed for ContactPhone is 3.0%, and 5.0% is looser", *phone, decision="change", limit=5.0)
    refused(client, 409, "3.1% is looser", *phone, decision="change", limit=3.1)
    refused(client, 409, "is below the 0.5 percent", *phone, decision="change", limit=0.4, reason=WHY)
    refused(client, 409, "with the decision change only", *phone, decision="approve", limit=2.0)
    for limit, words in ((2.05, "one decimal place at most"), (100.1, "limit"), (-0.1, "limit")):
        refused(client, 422, words, *phone, decision="change", limit=limit)
    refused(client, 422, "to change needs a limit", *phone, decision="change")
    refused(client, 422, "to decline needs a reason", *phone, decision="decline")
    assert done(client, *phone, decision="change", limit=2.0)["monitor"]["limit"] == 2.0


@pytest.mark.parametrize("limit, reason", [(3, {}), (0.5, {}), (5.0, {"reason": WHY})])
def test_a_limit_as_proposed_at_the_floor_or_looser_with_a_reason_is_taken(client, limit, reason):
    draft(client, "DTQ-505")
    assert done(client, "DTQ-505", "EMP-3043", "ContactPhone", decision="change", limit=limit, **reason)["monitor"]["limit"] == limit


def test_an_unsettled_history_needs_a_limit_and_a_reason(client):
    draft(client, "DTQ-505")
    day = ("DTQ-505", "EMP-3043", "RequestedDate")
    refused(client, 409, "the history is unsettled and no threshold is proposed (DT-QR-4)", *day, decision="approve")
    refused(client, 409, "A limit on it needs a reason", *day, decision="change", limit=4.0)
    refused(client, 422, "at least 10 characters", *day, decision="change", limit=4.0, reason="ok")
    assert done(client, *day, decision="change", limit=4.0, reason=WHY)["monitor"]["limit"] == 4.0


def test_the_profile_is_decided_once_every_check_is(client):
    draft(client, "DTQ-505")
    refused(client, 409, "is unique, which has no limit to change", "DTQ-505", "EMP-3043", "CallbackId", decision="change", limit=1)
    made = {c: done(client, "DTQ-505", "EMP-3043", c, **body) for c, body in (
        ("CallbackId", {"decision": "approve"}), ("ContactPhone", {"decision": "approve"}),
        ("RequestedDate", {"decision": "decline", "reason": WHY}), ("region", {"decision": "approve"}))}
    assert [m["column_profile_status"] for m in made.values()] == ["profiled, awaiting the data owner"] * 3 + ["decided"]
    assert made["RequestedDate"]["monitor"] is None and made["CallbackId"]["monitor"]["measure"] == "{} duplicate values of CallbackId"
    assert made["region"]["monitor"]["measure"] == "{} values of Region other than East, North, South and West"
    assert "at most 0 duplicate values of CallbackId" in json.dumps(review(client, "DTQ-505"))
    assert standings(client, "DTQ-505") == {"CallbackId": "already checked", "ContactPhone": "already checked",
                                            "RequestedDate": "unsettled", "Region": "already checked"}


def test_a_profile_whose_last_open_check_is_switched_on_from_another_is_decided(client, store):
    held = store.data["pi_profiles"]
    held["DTQ-590"] = {**copy.deepcopy(held["DTQ-505"]), "id": "DTQ-590"}
    was = held["DTQ-590"]["status"]
    draft(client, "DTQ-505")
    draft(client, "DTQ-590")
    others = [c for c, s in standings(client, "DTQ-590").items() if s in ("proposed", "unsettled") and c != "ContactPhone"]
    for c in others:
        done(client, "DTQ-590", "EMP-3043", c, decision="decline", reason=WHY)
    assert held["DTQ-590"]["status"] == was
    said = done(client, "DTQ-505", "EMP-3043", "ContactPhone", decision="approve")
    assert "DTQ-590 has nothing left to decide, so its status is decided." in said["message"]
    assert review(client, "DTQ-590")["status"] == "decided" and said["column_profile_status"] == was


def test_a_check_with_nothing_to_decide_or_no_draft_is_refused(client):
    refused(client, 409, "DTQ-506 has no saved check proposal with version 1", "DTQ-506", "EMP-3043", "CaseId", decision="approve")
    for ident in ("DTQ-505", "DTQ-506"):
        draft(client, ident)
    refused(client, 409, "13 days of history, fewer than the 14 a threshold needs", "DTQ-506", "EMP-3043", "CaseId", decision="approve")
    refused(client, 409, "is already checked by monitor DTN-5", "DTQ-506", "EMP-3043", "Phone", decision="approve")
    refused(client, 409, "is already checked by monitor DTN-5", "DTQ-506", "EMP-3043", "Phone", decision="decline", reason=WHY)
    refused(client, 409, "ContactName is not a critical column of DTQ-505: 12 queries read it", "DTQ-505", "EMP-3043", "ContactName", decision="approve")
    refused(client, 404, "No column with id Topics. DTQ-506 holds CaseId, Name, Phone and Topic.", "DTQ-506", "EMP-3043", "Topics", decision="approve")
    version = draft(client, "DTQ-505", Region="unsettled")
    refused(client, 409, "marks Region unsettled, and the records now show proposed", "DTQ-505", "EMP-3043", "Region", decision="approve", draft_version=version)
    done(client, "DTQ-505", "EMP-3043", "CallbackId", decision="approve", draft_version=version)  # its own row agrees


def test_a_profile_made_before_a_check_was_switched_on_is_refused_on_it(client):
    other = client.post("/admin/simulate/column-profile", headers=H).json()["item_id"]
    draft(client, other)
    draft(client, "DTQ-501")
    done(client, "DTQ-501", "EMP-3350", "NetAmount", decision="approve")
    refused(client, 409, "Version 1 marks NetAmount proposed, and the records now show already checked", other, "EMP-3350", "NetAmount", decision="approve")


# ------------------------------------------------------------------ a quality incident

def test_an_incident_is_closed_with_a_cause_once_the_latest_reading_is_within_the_limit(client, store):
    draft(client, "DTI-406")
    draft(client, "DTI-407")
    for blank in ({}, *({"cause": b} for b in BLANKS)):
        refused(client, 409, "the cause is not on file. The pipeline owner gives the cause", "DTI-406", "EMP-3727", **DONE, **blank)
    refused(client, 409, "By DT-AU-24 it is held by the pipeline owner, Melyn Chynoweth (EMP-3727)", "DTI-406", "EMP-3726", **DONE, cause="A late file.")
    refused(client, 409, "is 2.1% of Outcome values left empty, and the limit is at most 2.0%", "DTI-407", "EMP-3726", **DONE, cause="A late file.")
    for blank in BLANKS:
        refused(client, 422, "what_was_done", "DTI-406", "EMP-3727", what_was_done=blank, cause="A late file.")
    said = done(client, "DTI-406", "EMP-3727", **DONE, cause="A late file.")
    held = review(client, "DTI-406")
    assert held["status"] == "closed" and held["decision"] == said["decision"]
    assert (held["decision"]["cause"], held["decision"]["what_was_done"]) == ("A late file.", DONE["what_was_done"])
    refused(client, 409, "already recorded on DTI-406, by Melyn Chynoweth (EMP-3727) on 30 Nov 2026: close.", "DTI-406", "EMP-3727", **DONE, cause="Again.")
    put_back(client, store)


def test_the_reading_of_a_monitor_with_a_least_limit_and_the_scorecard_of_the_domain(client, store):
    refused(client, 409, "DTI-401 has no saved quality incident brief with version 1", "DTI-401", "EMP-3726", **DONE)
    draft(client, "DTI-401")
    refused(client, 409, "is 0 rows loaded, and the limit is at least 400 rows loaded", "DTI-401", "EMP-3726", **DONE, cause="A late file.")
    card = next(s for s in store.data["pi_scorecards"].values() if s["domain_id"] == "DTD-1")["id"]

    def counted():
        return "DTI-401" in client.get(f"/pipelines/quality-scorecards/{card}/review", headers=H).json()["added_by_the_company"]["standing_by_item"]
    assert counted()
    store.data["pi_monitors"]["DTN-1"]["readings"][-1]["value"] = 400
    refused(client, 409, "Version 1 marks DT-QI-1 found, and the records now show not found", "DTI-401", "EMP-3726", **DONE, cause="A late file.")
    done(client, "DTI-401", "EMP-3726", draft_version=draft(client, "DTI-401"), **DONE, cause="A late file.")
    assert not counted()


# ------------------------------------------------------------------ all four

RIGHT = {"DTS-608": ("EMP-3723", None, approval(migration="Read SalesChannel.")), "DTCN-705": ("EMP-3724", None, {"migration": "Read TargetAmount."}),
         "DTQ-505": ("EMP-3043", "ContactPhone", {"decision": "approve"}), "DTI-406": ("EMP-3727", None, {**DONE, "cause": "A late file."})}


@pytest.mark.parametrize("ident", RIGHT)
def test_odd_input_is_refused_and_changes_nothing(app, ident):
    who, column, body = RIGHT[ident]
    with TestClient(app, raise_server_exceptions=False) as client:
        draft(client, ident)
        texts = [f for f in ("migration", "cause", "what_was_done") if f in body] + ["note"] + (["reason"] if "decision" in body else [])
        odd = [(f, HALF) for f in texts] + [("draft_version", x) for x in (0, True, "1", 1.5, None, float("nan"), float("inf"))]
        odd += [("role", "data owner"), ("note", 5)]
        for field, value in odd:
            refused(client, 422, field, ident, who, column, **{**body, field: value})
        refused(client, 409, "no saved", ident, who, column, **{**body, "draft_version": 10 ** 30})
        refused(client, 404, "No employee with id EMP-9999", ident, "EMP-9999", column, **body)
        for bad in ("[]", "null", "{", "5"):
            assert client.post(path_of(ident, column), headers=SENT, content=bad).status_code == 422
        for lost in (f"{ident.split('-')[0]}-9999", "%00", "%F0%9F%98%80"):
            r = client.post(path_of(ident, column).replace(ident, lost), headers=H, json={"decided_by": who, "draft_version": 1, **body})
            assert r.status_code == 404 and r.json()["applied"] is False and "Nothing was " in r.json()["detail"]
        done(client, ident, who, column, **{**body, "draft_version": 1.0})


@pytest.mark.parametrize("ident", RIGHT)
def test_a_change_over_mcp_is_the_change_over_http(ident):
    who, column, body = RIGHT[ident]
    name, key = {"DTS": ("decide_schema_change", "schema_change_id"), "DTCN": ("send_change_notice", "notice_id"),
                 "DTQ": ("decide_check_proposal", "column_profile_id"), "DTI": ("close_quality_incident", "quality_incident_id")}[ident.split("-")[0]]
    http, mcp = (TestClient(create_app(make_env())) for _ in range(2))
    for client in (http, mcp):
        draft(client, ident)
    said = done(http, ident, who, column, **body)
    sent = {key: ident, **({"column": column} if column else {}), "decided_by": who, "draft_version": 1, **body}
    for expected in ("applied", "refused"):
        r = mcp.post("/pipelines/mcp", headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": sent}})
        text = r.json()["result"]["content"][0]["text"]
        if expected == "applied":
            assert json.loads(text) == said
        else:
            assert text.startswith("HTTP 409: ") and "already recorded" in text
    def without_times(client):
        return json.dumps({k: v for k, v in client.app.state.ctx.store.data[SETS[ident.split("-")[0]]][ident].items() if not k.endswith("_drafts")})
    assert without_times(http) == without_times(mcp)


def test_the_planted_records_move_no_case_of_an_agent(client, store):
    def cases():
        return {(s["id"], c["id"]): client.get(f"/pipelines{s['read_path'] % c['id']}", headers=H,
                                               params={"answer": json.dumps({"picks": c["picks"]})} if "picks" in c else None).json()
                for s in SPECS for c in s["cases"]}
    whole = cases()
    assert len(whole) > 20 and all("added_by_the_company" in x for x in whole.values())
    for ident in PLANTED:
        del store.data[SETS[ident.split("-")[0]]][ident]
    for ident in ("DTN-6", "DTN-7"):
        del store.data["pi_monitors"][ident]
    assert cases() == whole


@pytest.mark.parametrize("day", DAYS, ids=str)
def test_the_cases_stand_on_every_date(day):
    with TestClient(create_app(make_env(COMPANY_TODAY=day.isoformat()))) as client:
        for ident in PLANTED:
            if ident not in ("DTS-611", "DTS-612", "DTS-613"):
                draft(client, ident)
        refused(client, 409, "is 6 days ahead", "DTS-608", "EMP-3723", **approval(6, day))
        assert done(client, "DTS-608", "EMP-3723", **approval(7, day))["change_notice"]["id"] == "DTCN-791"
        refused(client, 409, "DTB-6 Technician league table", "DTS-609", "EMP-3723", **approval(7, day))
        done(client, "DTS-609", "EMP-3723", **approval(7, day, owners=OWNER))
        refused(client, 409, "DT-AU-1", "DTS-610", "EMP-3723", **approval(7, day))
        assert done(client, "DTS-610", "EMP-3720", **approval(7, day))["change_notice"] is None
        refused(client, 409, "Melyn Chynoweth", "DTCN-704", "EMP-3723")
        done(client, "DTCN-704", "EMP-3727")
        refused(client, 409, "DT-CN-3", "DTCN-705", "EMP-3724")
        done(client, "DTCN-705", "EMP-3724", migration="Read TargetAmount.")
        refused(client, 409, "DT-CN-2", "DTCN-706", "EMP-3726")
        refused(client, 409, "is 6 days ahead", "DTCN-706", "EMP-3726", owners=OWNER)
        done(client, "DTCN-706", "EMP-3726", owners=OWNER, takes_effect_on=ahead(7, day))
        for column, body in (("ContactPhone", {"decision": "change", "limit": 5.0}), ("RequestedDate", {"decision": "approve"})):
            refused(client, 409, "", "DTQ-505", "EMP-3043", column, **body)
        done(client, "DTQ-505", "EMP-3043", "ContactPhone", decision="change", limit=2.0)
        done(client, "DTQ-505", "EMP-3043", "RequestedDate", decision="change", limit=4.0, reason=WHY)
        refused(client, 409, "DT-QR-4", "DTQ-506", "EMP-3043", "CaseId", decision="approve")
        refused(client, 409, "DT-QR-1", "DTQ-506", "EMP-3043", "Phone", decision="approve")
        refused(client, 409, "DT-QI-2", "DTI-406", "EMP-3727", **DONE)
        done(client, "DTI-406", "EMP-3727", **DONE, cause="A late file.")
        refused(client, 409, "2.1%", "DTI-407", "EMP-3726", **DONE, cause="A late file.")


def test_a_schema_change_goes_from_proposed_to_sent(client, store):
    """The chain of two agents and two people: the impact report, the approval, the notice and the sending."""
    draft(client, "DTS-608")
    notice = done(client, "DTS-608", "EMP-3723", **approval())["decision"]["notice_id"]
    draft(client, notice)
    refused(client, 409, "It is not sent until one is written", notice, "EMP-3724")
    refused(client, 409, "is held by the change owner, Hollis Bodinnar (EMP-3724)", notice, "EMP-3723", migration="Read SalesChannel.")
    said = done(client, notice, "EMP-3724", migration="Read SalesChannel in place of Channel.")
    assert said["decision"]["told"] == [{"asset_id": "DTB-5", "asset": "Regional sales against target", "owner_id": "EMP-3350"}]
    assert review(client, "DTS-608")["status"] == "approved, notice sent" and review(client, notice)["status"] == "sent"
    put_back(client, store)

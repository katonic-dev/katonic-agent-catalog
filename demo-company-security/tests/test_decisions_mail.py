"""The changes of the mail protection system: the verdict confirmed on a reported email and the replies sent to its
reporters. What every change must refuse is in test_decisions.py."""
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

REPORTS, VERDICTS = "/mail/reported-emails", "/mail/confirmed-verdicts"
VERDICT_END, SEND_END = "Nothing was confirmed.", "Nothing was sent."
REASON = "The records do not settle it, and the sender was asked."
BLANKS = ["", " ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f"]
SPECS = Path(__file__).resolve().parent.parent / "tools" / "specs"
PLANTED = {"ml_reported_emails": [f"SERE-{n}" for n in range(6307, 6311)], "ml_messages": ["SEMG-6461", "SEMG-6462", "SEMG-6471", "SEMG-6481"],
           "ml_sending_domains": ["tarnwell-parking.example", "ferryrow-lunches.example"], "ml_confirmed_verdicts": ["SEVC-6505"],
           "ml_campaign_reports": ["SECR-6641", "SECR-6642", "SECR-6643"]}
# a month end, 1 January, a weekend day, 29 February, the first days of April, and days spread to the end of 2028
DAYS = ["2026-12-25", "2027-01-01", "2027-01-31", "2027-02-28", "2027-04-01", "2027-04-02", "2027-06-19", "2027-10-12",
        "2028-01-01", "2028-02-29", "2028-04-03", "2028-07-09", "2028-10-31", "2028-12-31"]


def picks(asks, asked, claims, claimed, pressure, pressed) -> list:
    return [{"item": "asks", "choice": asks, "quote": asked}, {"item": "claims", "choice": claims, "quote": claimed},
            {"item": "pressure", "choice": pressure, "quote": pressed}]


PARKING = picks("enter a password or sign in", "Sign in at the link below", "a department of the company", "Site services",
                "a deadline or a threat", "or your car will be towed")
PICKS = {
    "SERE-6307": PARKING, "SERE-6308": PARKING,
    "SERE-6309": picks("open an attachment", "Open the attached rota", "a department of the company", "Staffing team",
                       "no pressure", "confirm your holiday days"),
    "SERE-6310": picks("read or reply only", "No action is needed", "a supplier or customer", "Ferry Row Lunches",
                       "no pressure", "here is the menu for the week"),
    "SERE-6306": picks("open an attachment", "the seating plan for the supplier dinner is attached", "a supplier or customer",
                       "Brightmoor Events", "no pressure", "Have a look when you can"),
}


def start(day: str = TODAY) -> dict:
    return build_all(date.fromisoformat(day))


def read(client, path: str, **query) -> dict:
    r = client.get(path, headers=H, params=query)
    assert r.status_code == 200, r.text
    return r.json()


def review(client, rid: str) -> dict:
    return read(client, f"{REPORTS}/{rid}/review", answer=json.dumps({"picks": PICKS[rid]}))


def replies(client, vid: str) -> dict:
    return read(client, f"{VERDICTS}/{vid}/replies")


def standing(answer: dict) -> dict:
    return answer["added_by_the_company"]["standing_by_item"]


def saved(client, rid: str, **marks) -> int:
    """Save the draft an agent saves, one row for each measure; `marks` sends another mark for an item, or leaves it out."""
    mail = rid.startswith("SERE")
    measures = (review(client, rid) if mail else replies(client, rid))["added_by_the_company"]["measures"]
    rows = [{"item": f"{m['item']} {m['title']}", "what_the_records_show": m["sentence"], "source": m["source"],
             "mark": marks.get(m["item"].replace("-", "_"), m["standing"])} for m in measures]
    path = f"{REPORTS}/{rid}/triage-notes" if mail else f"{VERDICTS}/{rid}/reporter-replies"
    proposal = ("for the security analyst, the records do not settle a verdict: decide it by hand" if mail
                else "for the security analyst, send the replies as drafted")
    r = client.post(path, headers=H, json={"rows": [x for x in rows if x["mark"] != "left out"], "proposal": proposal})
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def post(client, path: str, body: dict) -> tuple:
    r = client.post(path, headers={**H, "Content-Type": "application/json"}, content=json.dumps(body))
    answer = r.json()
    assert answer["applied"] is (r.status_code == 200), r.text
    return r.status_code, answer if answer["applied"] else answer["detail"]


def confirm(client, rid, by, verdict, version=1, **more):
    body = {"decided_by": by, "draft_version": version, "picks": PICKS.get(rid, PARKING), "verdict": verdict, "at": "09:30"}
    return post(client, f"{REPORTS}/{rid}/verdict", {**body, **more})


def send(client, vid, by, version=1, **more):
    return post(client, f"{VERDICTS}/{vid}/reporter-replies/send", {"decided_by": by, "draft_version": version, **more})


def refused(store, end, call, *args, status=409, **kwargs) -> str:
    """The reason of a refusal, which ends with the closing sentence and leaves every record as it was."""
    before = copy.deepcopy(store.data)
    code, said = call(*args, **kwargs)
    assert code == status and said.endswith(end), (code, said)
    assert store.data == before
    return said


def reset_gives_the_start(client, store, day: str = TODAY) -> None:
    assert client.post("/admin/reset/mail", headers=H).status_code == 200
    assert store.data == start(day)


# ------------------------------------------------------------------ 5. the verdict

def test_a_verdict_closes_the_campaign_and_opens_its_replies(client, store):
    saved(client, "SERE-6307")
    code, answer = confirm(client, "SERE-6307", "EMP-3702", "phishing", note="Told the service desk.")
    assert code == 200 and answer["kind"] == "change" and answer["report_id"] == "SERE-6307"
    made = answer["decision"]
    assert made == {"decision": "phishing", "decided_by": "EMP-3702", "decided_on": TODAY, "as": "security analyst",
                    "rule_ids": ["SE-AU-51"], "draft_version": 1, "reason": None, "note": "Told the service desk.",
                    "draft_of": "SERE-6307", "confirmed_verdict_id": "SEVC-6991"}
    assert answer["confirmed_verdict"] == {
        "id": "SEVC-6991", "sender_address": "permits@tarnwell-parking.example", "subject": "Your parking permit ends",
        "verdict": "phishing", "confirmed_by": "EMP-3702", "confirmed_at": f"{TODAY}T09:30",
        "status": "verdict confirmed, replies to send"}
    assert [(x["id"], x["reported_by"], x["replied_on"]) for x in answer["campaign_reports"]] == [
        ("SECR-6991", "EMP-3042", None), ("SECR-6992", "EMP-3009", None)]
    held = store.data["ml_campaign_reports"]
    assert set(held["SECR-6991"]) == set(held["SECR-6601"])
    assert "2 reports of the campaign are closed: SERE-6307 and SERE-6308." in answer["message"]
    for rid in ("SERE-6307", "SERE-6308"):
        shown = review(client, rid)
        assert shown["status"] == "closed, verdict confirmed" and shown["decision"] == made
        assert standing(shown)["SE-PH-6"] == "phishing"
        assert read(client, f"{REPORTS}/{rid}/question")["decision"] == made
    assert standing(replies(client, "SEVC-6991")) == {"SECR-6991": "reply drafted", "SECR-6992": "reply drafted"}
    said = refused(store, VERDICT_END, confirm, client, "SERE-6308", "EMP-3703", "phishing")
    assert "A decision is already recorded on SERE-6308, by Mireille Tangye (EMP-3702) on 30 Nov 2026: phishing." in said
    refused(store, VERDICT_END, confirm, client, "SERE-6307", "EMP-3702", "safe", reason=REASON)
    reset_gives_the_start(client, store)


def test_a_report_that_comes_after_the_verdict_finds_the_campaign_decided(client, store):
    PICKS["SERE-6301"] = next(c["picks"] for c in yaml.safe_load(
        (SPECS / "reported-phishing-email-triage.yaml").read_text(encoding="utf-8"))["cases"] if c["id"] == "SERE-6301")
    saved(client, "SERE-6301")
    assert confirm(client, "SERE-6301", "EMP-3704", "phishing")[1]["decision"]["as"] == "senior security analyst"
    assert client.post("/admin/simulate/email-reported", headers=H).status_code == 200
    late = max(store.data["ml_reported_emails"])
    said = refused(store, VERDICT_END, confirm, client, late, "EMP-3702", "phishing")
    assert "has its verdict: SEVC-6991, phishing, confirmed by Annis Carlyon (EMP-3704) on 30 Nov 2026 at 09:30." in said


def test_an_exercise_is_a_simulation_and_nothing_else(client, store):
    saved(client, "SERE-6309")
    for more in ({}, {"reason": REASON}):
        said = refused(store, VERDICT_END, confirm, client, "SERE-6309", "EMP-3702", "phishing", **more)
        assert "By SE-PH-6 the verdict on SERE-6309 is simulation and no other: Simulation: SEMG-6471 carries the mark" in said
    code, answer = confirm(client, "SERE-6309", "EMP-3702", "simulation")
    assert code == 200 and "1 report of the campaign is closed: SERE-6309." in answer["message"]
    saved(client, "SERE-6307")
    said = refused(store, VERDICT_END, confirm, client, "SERE-6307", "EMP-3702", "simulation", reason=REASON)
    assert "only with the mark of a running phishing exercise, and SEMG-6461 carries none. Phishing: " in said


def test_a_verdict_that_differs_from_the_triage_needs_a_reason(client, store):
    saved(client, "SERE-6310")
    said = refused(store, VERDICT_END, confirm, client, "SERE-6310", "EMP-3711", "safe")
    assert said.startswith("Ebrel Lanxon (EMP-3711), security awareness officer, does not hold this decision. By SE-AU-51 it is held by ")
    for blank in BLANKS:
        said = refused(store, VERDICT_END, confirm, client, "SERE-6310", "EMP-3702", "spam", reason=blank)
        assert "The verdict spam differs from the triage and needs a reason. SE-PH-6: Safe: the email asks only to be read" in said
    assert confirm(client, "SERE-6310", "EMP-3702", "safe")[0] == 200
    reset_gives_the_start(client, store)
    saved(client, "SERE-6310")
    assert confirm(client, "SERE-6310", "EMP-3702", "spam", reason=REASON)[1]["decision"]["reason"] == REASON
    saved(client, "SERE-6306")  # the triage works out no verdict
    said = refused(store, VERDICT_END, confirm, client, "SERE-6306", "EMP-3702", "safe")
    assert "The verdict is not worked out" in said
    assert confirm(client, "SERE-6306", "EMP-3702", "safe", reason=REASON)[1]["confirmed_verdict"]["id"] == "SEVC-6992"


def test_an_analyst_who_reported_the_email_does_not_confirm_it(client, store):
    store.data["ml_reported_emails"]["SERE-6308"]["reported_by"] = "EMP-3702"
    saved(client, "SERE-6307")
    said = refused(store, VERDICT_END, confirm, client, "SERE-6307", "EMP-3702", "phishing")
    assert ("Mireille Tangye (EMP-3702) reported SERE-6308, and nobody decides on their own request (SE-AU-1). Their line "
            "manager decides: Corentin Hosking (EMP-3701).") in said
    before = copy.deepcopy(store.data)
    assert confirm(client, "SERE-6307", "EMP-3701", "phishing")[1]["decision"]["rule_ids"] == ["SE-AU-51", "SE-AU-1"]
    store.data = before
    assert confirm(client, "SERE-6307", "EMP-3703", "phishing")[1]["decision"]["rule_ids"] == ["SE-AU-51"]


def test_a_verdict_rests_on_a_note_that_agrees_with_the_picks(client, store):
    said = refused(store, VERDICT_END, confirm, client, "SERE-6307", "EMP-3702", "phishing")
    assert "SERE-6307 has no saved phishing triage note with version 1. None is saved." in said
    saved(client, "SERE-6307", SE_PH_6="safe")
    saved(client, "SERE-6307", SE_PH_5="left out")
    saved(client, "SERE-6307")
    assert "Version 1 marks SE-PH-6 safe, and the records now show phishing" in refused(
        store, VERDICT_END, confirm, client, "SERE-6307", "EMP-3702", "phishing")
    assert "Version 2 has no row on SE-PH-5" in refused(store, VERDICT_END, confirm, client, "SERE-6307", "EMP-3702", "phishing", 2)
    assert "The saved versions are 1, 2 and 3." in refused(store, VERDICT_END, confirm, client, "SERE-6307", "EMP-3702", "phishing", 4)
    other = [{**PARKING[0], "quote": "words the email does not hold"}, *PARKING[1:]]
    assert "Version 3 marks SE-PH-1 proposed, and the records now show check the words" in refused(
        store, VERDICT_END, confirm, client, "SERE-6307", "EMP-3702", "phishing", 3, picks=other)
    assert "Version 3 marks SE-PH-3 proposed, and the records now show not a choice" in refused(
        store, VERDICT_END, confirm, client, "SERE-6307", "EMP-3702", "phishing", 3, picks=PARKING[:2])
    assert confirm(client, "SERE-6307", "EMP-3702", "phishing", 3)[0] == 200


def test_a_note_written_from_other_picks_confirms_nothing(client, store):
    """An attachment and a sign-in are both risky, so the marks agree, and the note says what it was written from."""
    saved(client, "SERE-6307")
    other = [{**PARKING[0], "choice": "open an attachment"}, *PARKING[1:]]
    assert ("Version 1 does not rest on the picks sent: its row on SE-PH-1 does not name open an attachment, which the picks give."
            in refused(store, VERDICT_END, confirm, client, "SERE-6307", "EMP-3702", "phishing", picks=other))
    other = [*PARKING[:2], {**PARKING[2], "choice": "no pressure"}]
    assert "its row on SE-PH-3 does not name no pressure" in refused(
        store, VERDICT_END, confirm, client, "SERE-6307", "EMP-3702", "phishing", picks=other)
    assert confirm(client, "SERE-6307", "EMP-3702", "phishing")[0] == 200


def test_a_verdict_is_not_confirmed_before_the_last_report(client, store):
    store.data["ml_reported_emails"]["SERE-6308"]["reported_at"] = f"{TODAY}T09:05"
    saved(client, "SERE-6307")
    said = refused(store, VERDICT_END, confirm, client, "SERE-6307", "EMP-3702", "phishing", at="09:04")
    assert "SERE-6308 was reported on 30 Nov 2026 at 09:05, and its verdict cannot be confirmed before that, at 09:04." in said
    assert confirm(client, "SERE-6307", "EMP-3702", "phishing", at="09:05")[0] == 200


# ------------------------------------------------------------------ 6. the replies

def test_one_person_gets_one_reply_and_the_replies_are_sent_once(client, store):
    assert standing(replies(client, "SEVC-6505")) == {
        "SECR-6641": "reply drafted", "SECR-6642": "already replied", "SECR-6643": "one reply covers it"}
    saved(client, "SEVC-6505")
    said = refused(store, SEND_END, send, client, "SEVC-6505", "EMP-3703")
    assert "By SE-AU-52 it is held by the analyst who confirmed the verdict, Mireille Tangye (EMP-3702)." in said
    code, answer = send(client, "SEVC-6505", "EMP-3702", note="Sent.")
    assert code == 200 and answer["kind"] == "change" and answer["verdict_id"] == "SEVC-6505"
    assert answer["decision"] == {
        "decision": "send", "decided_by": "EMP-3702", "decided_on": TODAY, "as": "analyst who confirmed the verdict",
        "rule_ids": ["SE-AU-52"], "draft_version": 1, "reason": None, "note": "Sent.", "wording_id": "SERW-2",
        "replies": [{"to": "EMP-3037", "report_ids": ["SECR-6641", "SECR-6643"]}]}
    assert "1 reply in the approved wording SERW-2 is recorded as sent" in answer["message"]
    held = store.data["ml_campaign_reports"]
    assert [held[f"SECR-664{n}"]["replied_on"] for n in (1, 2, 3)] == [TODAY, "2026-11-29", TODAY]
    shown = replies(client, "SEVC-6505")
    assert set(standing(shown).values()) == {"already replied"} and shown["status"] == "replies sent"
    assert shown["decision"] == answer["decision"]
    saved(client, "SEVC-6505")
    for version in (1, 2):
        assert "A decision is already recorded on SEVC-6505, by Mireille Tangye (EMP-3702) on 30 Nov 2026: send." in refused(
            store, SEND_END, send, client, "SEVC-6505", "EMP-3702", version)
    reset_gives_the_start(client, store)


def test_a_verdict_with_no_approved_wording_sends_nothing(client, store):
    saved(client, "SEVC-6503")
    said = refused(store, SEND_END, send, client, "SEVC-6503", "EMP-3704")
    assert "By SE-RR-4 the analyst writes these replies by hand. SECR-6621: Toby Swaledale (EMP-3042) reported it" in said
    assert "The verdict malware has none of the approved reply wordings" in said


def test_nothing_is_sent_where_every_reporter_has_a_reply(client, store):
    assert client.post("/admin/simulate/verdict-confirmed", headers=H).status_code == 200  # over the reports of SEVC-6504
    saved(client, "SEVC-6504")
    saved(client, "SEVC-6901")
    assert send(client, "SEVC-6504", "EMP-3703")[0] == 200
    assert "Version 1 marks SECR-6631 reply drafted, and the records now show already replied" in refused(
        store, SEND_END, send, client, "SEVC-6901", "EMP-3703")
    saved(client, "SEVC-6901")
    assert "By SE-RR-3 there is no reply to send on SEVC-6901. SECR-6631: " in refused(
        store, SEND_END, send, client, "SEVC-6901", "EMP-3703", 2)


def test_the_replies_rest_on_a_set_that_agrees_with_the_reports(client, store):
    assert "SEVC-6505 has no saved reporter reply set with version 1." in refused(store, SEND_END, send, client, "SEVC-6505", "EMP-3702")
    saved(client, "SEVC-6505", SECR_6642="reply drafted")
    assert "Version 1 marks SECR-6642 reply drafted, and the records now show already replied" in refused(
        store, SEND_END, send, client, "SEVC-6505", "EMP-3702")
    saved(client, "SEVC-6505", SECR_6643="left out")
    assert "Version 2 has no row on SECR-6643" in refused(store, SEND_END, send, client, "SEVC-6505", "EMP-3702", 2)


# ------------------------------------------------------------------ both changes

def chain(client, day: str) -> None:
    """A reported email, its verdict, and the replies to the two people who reported the campaign."""
    assert standing(review(client, "SERE-6307"))["SE-PH-6"] == "phishing"
    code, answer = confirm(client, "SERE-6307", "EMP-3702", "phishing", saved(client, "SERE-6307"))
    assert code == 200, answer
    vid = answer["confirmed_verdict"]["id"]
    assert send(client, vid, "EMP-3703", saved(client, vid))[0] == 409
    code, answer = send(client, vid, "EMP-3702")
    assert code == 200 and answer["decision"]["wording_id"] == "SERW-1"
    assert answer["decision"]["replies"] == [{"to": "EMP-3042", "report_ids": ["SECR-6991"]}, {"to": "EMP-3009", "report_ids": ["SECR-6992"]}]
    shown = replies(client, vid)
    assert set(standing(shown).values()) == {"already replied"}
    assert all(r["replied_on"] == day for i, r in client.app.state.ctx.store.data["ml_campaign_reports"].items() if i > "SECR-6990")


def test_a_reported_email_runs_to_its_verdict_and_its_replies(client, store):
    chain(client, TODAY)
    assert store.data["ml_reported_emails"]["SERE-6308"]["decision"]["confirmed_verdict_id"] == "SEVC-6991"
    reset_gives_the_start(client, store)
    chain(client, TODAY)  # the numbers start again after a reset


def test_each_text_field_refuses_half_of_a_pair_and_a_short_reason(client, store):
    saved(client, "SERE-6310")
    saved(client, "SEVC-6505")
    for field in ("reason", "note"):
        assert f"body.{field}" in refused(store, "", confirm, client, "SERE-6310", "EMP-3702", "spam", status=422, **{field: "A half \ud800 of a pair"})
    half = [{**PARKING[0], "quote": "x\udfff"}, *PARKING[1:]]
    refused(store, "", confirm, client, "SERE-6310", "EMP-3702", "safe", status=422, picks=half)
    refused(store, "", send, client, "SEVC-6505", "EMP-3702", status=422, note="\ud800")
    refused(store, "", confirm, client, "SERE-6310", "EMP-3702", "spam", status=422, reason="too short")
    refused(store, "", confirm, client, "SERE-6310", "EMP-3702", "malware", status=422)
    refused(store, "", confirm, client, "SERE-6310", "EMP-3702", "safe", status=422, at="24:00")
    refused(store, "", confirm, client, "SERE-6310", "EMP-3702", "safe", status=422, picks=[*PARKING, PARKING[0]])
    for version in (True, "1", 1.5, 0, float("nan"), float("inf"), None):
        refused(store, "", confirm, client, "SERE-6310", "EMP-3702", "safe", version, status=422)
        refused(store, "", send, client, "SEVC-6505", "EMP-3702", version, status=422)
    refused(store, SEND_END, send, client, "SEVC-6505", "EMP-3702", 10 ** 40)
    refused(store, SEND_END, send, client, "SEVC-6599", "EMP-3702", status=404)
    refused(store, SEND_END, send, client, "SEVC-6505", "EMP-9999", status=404)
    refused(store, VERDICT_END, confirm, client, "SERE-6399", "EMP-3702", "safe", status=404)
    refused(store, VERDICT_END, confirm, client, "SERE-6310", "EMP-9999", "safe", status=404)
    assert confirm(client, "sere-6310", "emp-3702", "Safe", 1.0, picks=PICKS["SERE-6310"], note="caf\u00e9 \U0001f600")[1]["decision"]["note"] == "caf\u00e9 \U0001f600"


def test_the_changes_over_mcp_answer_as_over_http(client, store):
    def call(name, arguments):
        body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}}
        return client.post("/mail/mcp", headers=H, json=body).json()["result"]

    for rid, name, http, body in (
            ("SERE-6307", "confirm_email_verdict", lambda: confirm(client, "SERE-6307", "EMP-3702", "phishing"),
             {"report_id": "SERE-6307", "decided_by": "EMP-3702", "draft_version": 1, "picks": PARKING, "verdict": "phishing", "at": "09:30"}),
            ("SEVC-6505", "send_reporter_replies", lambda: send(client, "SEVC-6505", "EMP-3702"),
             {"verdict_id": "SEVC-6505", "decided_by": "EMP-3702", "draft_version": 1})):
        saved(client, rid)
        wrong = call(name, {**body, "decided_by": "EMP-3711"})
        assert wrong["isError"] and wrong["content"][0]["text"].startswith("HTTP 409")
        by_mcp = json.loads(call(name, body)["content"][0]["text"])
        assert by_mcp["applied"] is True
        reset_gives_the_start(client, store)
        saved(client, rid)
        code, by_http = http()
        assert code == 200 and by_http == by_mcp
        reset_gives_the_start(client, store)


def test_the_planted_records_move_no_case_of_an_agent(client, store):
    def cases() -> list:
        out = []
        for path in sorted(SPECS.glob("*.yaml")):
            spec = yaml.safe_load(path.read_text(encoding="utf-8"))
            for case in spec["cases"] if spec["system"] == "mail" else ():
                answer = {"answer": json.dumps({"picks": case["picks"]})} if case.get("picks") else None
                r = client.get("/mail" + spec["read_path"] % case["id"], headers=H, params=answer)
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
    app = create_app(make_env(COMPANY_TODAY=day))
    with TestClient(app) as client:
        store = app.state.ctx.store
        assert standing(review(client, "SERE-6307"))["SE-PH-4"] == "indicator found"
        for rid, verdict in (("SERE-6309", "simulation"), ("SERE-6310", "safe")):
            assert standing(review(client, rid))["SE-PH-6"] == verdict
            saved(client, rid)
            refused(store, VERDICT_END, confirm, client, rid, "EMP-3702", "phishing")
            refused(store, VERDICT_END, confirm, client, rid, "EMP-3711", verdict)
            assert confirm(client, rid, "EMP-3702", verdict)[0] == 200
        for vid, by, code in (("SEVC-6505", "EMP-3703", 409), ("SEVC-6505", "EMP-3702", 200), ("SEVC-6503", "EMP-3704", 409)):
            assert send(client, vid, by, saved(client, vid))[0] == code
        reset_gives_the_start(client, store, day)
        chain(client, day)
        reset_gives_the_start(client, store, day)

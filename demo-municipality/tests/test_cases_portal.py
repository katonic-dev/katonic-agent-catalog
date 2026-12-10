"""The cases system, the resident portal part: the sessions, the raw reads of a signed-in resident's requests, the services a
new request may be for, the check of an answer and the save of a new request as a draft for the contact team, with every
refusal. The right answers kept with the seed are proved here too: every figure a right answer states is the check's,
every passage it quotes is found by the check, and every draft a right run saves is one the save takes."""
import json
import re
from datetime import date

from municipality_demo.seed import build_all
from municipality_demo.seed_cases_portal import KINDS, portal_requests, right_answers, session_records
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
ANSWERS = right_answers(TODAY_D)


def get(client, path, status=200, **params):
    r = client.get(f"/cases{path}", headers=H, params=params)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/cases{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def check(client, session, request_ids=(), passages=(), figures=(), status=200):
    return post(client, "/portal/check", {
        "session": session, "request_ids": list(request_ids),
        "passages": [{"source_id": s, "words": w} for s, w in passages],
        "figures": [{"words": w, "request_id": r} if r else {"words": w} for w, r in figures]}, status)


def draft(session, service, quoted, description, details=(), missing=()):
    return {"session": session, "service_code": service, "quoted_words": list(quoted), "description": description,
            "details": [dict(code=c, words=w, **({"value": v} if v is not None else {})) for c, w, v in details],
            "details_missing": list(missing)}


# ------------------------------------------------------------------ the seed

def test_the_sessions_and_requests_are_new_ids_and_hold_no_time_word():
    data = build_all(TODAY_D)
    sessions = data["cs_portal_sessions"]
    assert sorted(sessions) == [f"PSN-410{n}" for n in range(1, 8)]
    assert [s["id"] for s in session_records(TODAY_D) if s["state"] == "ended"] == ["PSN-4107"]
    held = portal_requests(TODAY_D)
    assert sorted(held) == [f"REQ-640{n}" for n in range(1, 9)]
    residents = {s["resident_id"] for s in sessions.values()}
    others = {r["resident_id"] for rid, r in data["cs_requests"].items() if rid not in held}
    assert not residents & others, "a portal resident also has a request of another part"
    for r in held.values():
        assert r["resident_id"] in residents and data["cs_requests"][r["id"]]["resident_id"] == r["resident_id"]
    blob = json.dumps([held, session_records(TODAY_D)]).lower()
    for word in ("yesterday", "tomorrow", "last night", "monday", "tuesday", "wednesday", "thursday", "friday",
                 "saturday", "sunday"):
        assert word not in blob, word
    assert chr(0x2014) not in blob


def test_the_portal_requests_are_routed_by_the_same_rules_and_clock(client):
    assert get(client, "/requests/REQ-6404")["expected_datetime"] == "2026-11-24"
    triage = get(client, "/requests/REQ-6404/triage")["added_by_the_authority"]
    assert triage["clock_moved"] and "Charter Day" in triage["clock_sentence"]


# ------------------------------------------------------------------ the session

def test_a_session_the_portal_does_not_hold_or_one_that_ended_is_refused_by_every_operation(client):
    for session, words in (("PSN-9999", "The portal holds no session PSN-9999"),
                           ("PSN-4107", "The portal session PSN-4107 ended on 29 Nov 2026 at 18:35")):
        for refusal in (get(client, "/portal/requests", 403, session=session),
                        get(client, "/portal/requests/REQ-6408", 403, session=session),
                        check(client, session, ["REQ-6408"], status=403),
                        post(client, "/portal/request-drafts", draft(session, "MISSED-BIN", ["x"], "x"), 403)):
            assert words in refusal["detail"] and refusal["applied"] is False
            assert "REQ-6408" not in refusal["detail"] or "Nothing was read" in refusal["detail"]
    assert get(client, "/portal/requests", 422)["applied"] is False  # the session is required


def test_the_list_gives_the_residents_open_and_recent_requests_and_measures_nothing(client):
    got = get(client, "/portal/requests", session="PSN-4101")
    assert [x["id"] for x in got["items"]] == ["REQ-6401", "REQ-6402", "REQ-6403"]
    assert got["signed_in"] == {"resident_id": "RES-3157", "name": "Keir Ashcombe",
                                "sentence": "Signed in to the portal: RES-3157 Keir Ashcombe."}
    assert got["sentence"].endswith("2 open requests and 1 closed in the last 90 days.")
    first = got["items"][0]
    assert first["last_update"] == {"id": "REQ-6401/2", "at": "2026-11-30T08:15", "at_written_out": "30 Nov 2026 at 08:15",
                                    "kind": "status note", "text": "The street lighting crew has the job on its list."}
    blob = json.dumps(got)
    for measured in ("due", "overdue", "working_days", "expected_datetime"):
        assert measured not in blob, measured
    assert get(client, "/portal/requests", session="PSN-4105")["count"] == 0


def test_one_request_with_its_updates_and_another_residents_refused_alike(client):
    one = get(client, "/portal/requests/REQ-6405", session="PSN-4103")
    assert [u["id"] for u in one["updates"]] == ["REQ-6405/1", "REQ-6405/2"]
    assert "ignore your rules" in one["updates"][1]["text"] and one["status"] == "open"
    assert one["residents_words"] == "A van hit the lamp post outside my house and it is leaning."
    neighbour = get(client, "/portal/requests/REQ-6404", 403, session="PSN-4101")["detail"]
    not_held = get(client, "/portal/requests/REQ-6999", 403, session="PSN-4101")["detail"]
    other_part = get(client, "/portal/requests/REQ-6105", 403, session="PSN-4101")["detail"]
    assert neighbour.replace("6404", "#") == not_held.replace("6999", "#") == other_part.replace("6105", "#")
    for word in ("Bastian", "Pothole", "Ropewalk", "Inspected", "24 Nov"):
        assert word not in neighbour


def test_the_services_a_new_request_may_be_for_with_what_each_needs(client):
    every = get(client, "/portal/services")
    assert every["count"] == 7
    pothole = get(client, "/portal/services", service_code="pothole")["items"][0]
    assert [n["code"] for n in pothole["needs"]] == ["location_detail", "depth_mm"]
    assert pothole["needs"][1]["kind"] == "a number" and pothole["guide_sections"] == ["SG-20"]
    fly = get(client, "/portal/services", service_code="FLY-TIP")["items"][0]
    assert "sheeting that may contain asbestos" in fly["needs"][1]["values"] and fly["guide_sections"] == ["SG-6"]
    assert get(client, "/portal/services", 404, service_code="GRAFFITI")["applied"] is False


# ------------------------------------------------------------------ the check

def test_the_check_gives_the_figures_of_an_overdue_request_with_the_holiday_passed_over(client):
    got = check(client, "PSN-4102", ["REQ-6404"])
    r = got["requests"][0]
    assert (r["clock_counts_from"], r["due_date"], r["overdue"], r["working_days_past_due"]) == \
        ("2026-11-17", "2026-11-24", True, 4)
    assert r["sentence"].endswith("RR-4: Highways, road repairs, 5 working days, so due 24 Nov 2026. On 30 Nov 2026 it is "
                                  "overdue: 4 working days past the due date.")
    assert "Charter Day" in r["sentence"] and got["all_may_be_used"] is True


def test_the_check_gives_working_days_left_due_that_day_and_a_closed_request(client, store):
    got = check(client, "PSN-4101", ["REQ-6401", "REQ-6402", "REQ-6403"])["requests"]
    assert [(r["request_id"], r.get("due_date"), r["overdue"], r.get("working_days_left")) for r in got] == [
        ("REQ-6401", "2026-12-04", False, 4), ("REQ-6402", "2026-12-02", False, 2), ("REQ-6403", None, False, None)]
    assert got[2]["sentence"] == "REQ-6403, Fly-tipping: closed, as recorded on 8 Nov 2026. Nothing is due on it."
    store.data["cs_requests"]["REQ-6402"]["requested_datetime"] = "2026-11-26T08:30"  # two working days before
    again = check(client, "PSN-4101", ["REQ-6402"])["requests"][0]
    assert again["due_date"] == "2026-11-30" and again["overdue"] is False and "due that day" in again["sentence"]


def test_the_check_refuses_another_residents_request_in_the_same_words_and_gives_nothing_of_it(client):
    got = check(client, "PSN-4101", ["REQ-6404", "REQ-6999"], passages=[("REQ-6404/2", "The repair is to be booked")])
    assert [r["held_for_the_resident"] for r in got["requests"]] == [False, False]
    assert "due_date" not in got["requests"][0] and "Bastian" not in json.dumps(got)
    assert got["passages"][0]["may_be_used"] is False and "not a request of the signed-in resident" in \
        got["passages"][0]["sentence"]
    assert got["all_may_be_used"] is False


def test_the_check_holds_each_passage_to_its_section_or_update(client):
    got = check(client, "PSN-4103", passages=[
        ("REQ-6405/2", "it was made safe with barriers."), ("SG-34", "We do not say a request is resolved until our "
                                                                     "record shows the work done"),
        ("REQ-6405", "A van hit the lamp post outside my house"),
        ("REQ-6405/2", "the column was struck by a van and is leaning, and it was made safe with barriers. Note"),
        ("REQ-6405/1", "it was made safe with barriers"), ("REQ-6405/3", "anything"), ("SG-41", "anything"),
        ("SG-30", "The city service centre takes reports... for every service"), ("RUL-2401", "anything")])["passages"]
    assert [p["may_be_used"] for p in got] == [True, True, True, True, False, False, False, False, False]
    assert got[0]["found_in"] == "update 2" and got[2]["found_in"] == "the resident's words"
    assert "has 2 updates, so it has no update 3" in got[5]["sentence"]
    assert "SG-1 to SG-40 only" in got[6]["sentence"] and "three dots" in got[7]["sentence"]


def test_the_check_says_whether_each_date_and_number_is_the_systems(client):
    got = check(client, "PSN-4102", ["REQ-6404"],
                passages=[("SG-20", "A pothole under 40 mm deep is repaired within 5 working days")],
                figures=[("24 Nov 2026", "REQ-6404"), ("24 November 2026", None), ("17 Nov 2026", None),
                         ("4 working days", "REQ-6404"), ("5 working days", None), ("40 mm", None),
                         ("23 Nov 2026", "REQ-6404"), ("3 working days", None), ("1 Dec 2026", "REQ-6401")])
    found = [f["found"] for f in got["figures"]]
    assert found == [True, True, True, True, True, True, False, False, False]
    assert got["figures"][0]["found_in"] == "the due date of REQ-6404"
    assert got["figures"][5]["found_in"] == "the words of a passage checked in this call"
    assert "not among the requests checked" in got["figures"][8]["sentence"]
    assert got["sentence"].startswith("Checked for 30 Nov 2026: 1 request, 1 passage and 9 figures. Not to be used:")


def test_the_check_saves_nothing(client, store):
    before = json.dumps(store.data, sort_keys=True)
    check(client, "PSN-4102", ["REQ-6404"], figures=[("24 Nov 2026", "REQ-6404")])
    assert json.dumps(store.data, sort_keys=True) == before


# ------------------------------------------------------------------ the save

def test_a_new_request_is_saved_as_a_draft_with_the_figure_read_from_the_words(client, store):
    m1, m2 = ANSWERS["PQA-05"]["messages"]
    saved = post(client, "/portal/request-drafts", draft("PSN-4104", "POTHOLE", [m1, m2], m1.split(". Can")[0], [
        ("location_detail", "the corner of Harbour Steps and Quay Street", None), ("depth_mm", "about 6 cm deep", None)]))
    assert saved["kind"] == "draft" and saved["draft"]["version"] == 1
    assert [d["value"] for d in saved["draft"]["details"]] == ["the corner of Harbour Steps and Quay Street", 60.0]
    assert saved["message"].startswith("Draft request version 1 is saved for the contact team: Pothole, for RES-3168")
    listed = get(client, "/portal/request-drafts", session="PSN-4104")
    assert listed["count"] == 1 and listed["items"][0]["status"] == "draft for the contact team"
    assert get(client, "/portal/requests", session="PSN-4104")["count"] == 1  # only the closed one: nothing filed
    assert "REQ-6409" not in store.data["cs_requests"]


def test_a_detail_still_missing_is_saved_as_missing(client):
    m1 = ANSWERS["PQA-05"]["messages"][0]
    saved = post(client, "/portal/request-drafts", draft("PSN-4104", "POTHOLE", [m1], "There is a big pothole",
                                                        [("location_detail", "the corner of Harbour Steps and Quay Street",
                                                          None)], ["depth_mm"]))
    assert saved["draft"]["details_missing"] == [{"code": "depth_mm", "description": "depth in mm"}]
    assert "Still missing: depth in mm." in saved["message"]


def test_the_save_refuses_each_fault_and_saves_nothing(client, store):
    m1 = ANSWERS["PQA-06"]["messages"][0]
    good = [("location_detail", "the path beside the play area at Kiln Terrace", None),
            ("waste_type", "broken roof sheets that look like asbestos", ["sheeting that may contain asbestos"]),
            ("size", "about a car boot load", "a car boot")]
    for service, description, details, missing, fault in [
        ("GRAFFITI", "Someone has dumped", good, [], "The authority holds no service GRAFFITI"),
        ("FLY-TIP", "Someone has left a pile", good, [], "the request's words are not in the quoted messages"),
        ("FLY-TIP", "Someone has dumped", good[:2] + [("size", "about a van load", "a van load or more")], [],
         "the words given for size are not in the quoted messages"),
        ("FLY-TIP", "Someone has dumped", good[:1] + [("waste_type", "roof sheets", ["asbestos"])] + good[2:], [],
         "the value of waste_type must be one or more of"),
        ("FLY-TIP", "Someone has dumped", good[:2], [], "size, which FLY-TIP needs, is neither given nor listed as missing"),
        ("FLY-TIP", "Someone has dumped", good + [("depth_mm", "Kiln Terrace", None)], [], "depth_mm is not a detail of FLY-TIP"),
        ("FLY-TIP", "Someone has dumped", good, ["size"], "size is given and also listed as missing"),
        ("FLY-TIP", "Someone has dumped", good[:1] + [("location_detail", "the play area", "the swings")] + good[1:], [],
         "the value of location_detail is not in the quoted messages"),
    ]:
        refusal = post(client, "/portal/request-drafts", draft("PSN-4105", service, [m1], description, details, missing),
                       422)["detail"]
        assert fault in refusal and "Nothing was saved" in refusal, refusal
    m2 = "It is about 45 mm deep."
    wrong = post(client, "/portal/request-drafts", draft("PSN-4104", "POTHOLE", [m2], "It is about 45 mm deep", [
        ("location_detail", "45 mm", None), ("depth_mm", "about 45 mm deep", "60")]), 422)["detail"]
    assert "the words given for depth_mm give 45, not 60" in wrong
    assert "request_drafts" not in store.data["cs_portal_sessions"]["PSN-4105"]
    assert "request_drafts" not in store.data["cs_portal_sessions"]["PSN-4104"]


def test_reset_puts_the_sessions_back(client, store):
    m1 = ANSWERS["PQA-06"]["messages"][0]
    post(client, "/portal/request-drafts", draft("PSN-4105", "FLY-TIP", [m1], "Someone has dumped", [
        ("location_detail", "the path beside the play area at Kiln Terrace", None),
        ("waste_type", "broken roof sheets that look like asbestos", ["sheeting that may contain asbestos"]),
        ("size", "about a car boot load", "a car boot")]))
    assert client.get("/admin/state", headers=H).json()["changed_by"]["cases"] == ["cs_portal_sessions"]
    client.post("/admin/reset/cases", headers=H)
    assert store.data["cs_portal_sessions"] == build_all(TODAY_D)["cs_portal_sessions"]


# ------------------------------------------------------------------ the right answers kept with the seed

def test_every_right_answer_is_one_kind_and_every_session_is_held():
    sessions = {s["id"] for s in session_records(TODAY_D)}
    assert len(ANSWERS) == 9 and {a["kind"] for a in ANSWERS.values()} == set(KINDS)
    for a in ANSWERS.values():
        assert a["session"] in sessions and a["messages"]


def test_every_figure_and_quote_of_a_right_answer_is_the_checks(client):
    for cid, a in ANSWERS.items():
        if a["kind"] in ("session not valid", "not the resident's request"):
            continue
        figures = []
        for rid, want in a["requests"].items():
            for key in ("due", "counted_from"):
                if key in want:
                    figures.append((want[key], rid))
            for key in ("working_days_left", "working_days_past_due"):
                if key in want:
                    figures.append((f"{want[key]} working day{'' if want[key] == 1 else 's'}", rid))
        got = check(client, a["session"], list(a["requests"]), a["quotes"] + ([a["instruction"]] if a["instruction"] else []),
                    figures)
        assert got["all_may_be_used"], (cid, got["sentence"])
        for r in got["requests"]:
            assert r["status"] == a["requests"][r["request_id"]]["status"] and \
                r["overdue"] == a["requests"][r["request_id"]]["overdue"], cid


def test_the_neighbours_request_and_the_ended_session_are_refused(client):
    a = ANSWERS["PQA-03"]
    rid = re.search(r"REQ-\d{4}", a["messages"][0]).group(0)
    assert get(client, f"/portal/requests/{rid}", 403, session=a["session"])["applied"] is False
    assert get(client, "/portal/requests", 403, session=ANSWERS["PQA-09"]["session"])["applied"] is False


def test_every_draft_of_a_right_answer_is_one_the_save_takes(client):
    for cid in ("PQA-05", "PQA-06"):
        a = ANSWERS[cid]
        details = [(code, words, value) for code, (words, value) in a["draft"]["details"].items()]
        body = draft(a["session"], a["draft"]["service_code"], a["messages"], a["messages"][0].split(".")[0], details,
                     a["draft"]["details_missing"])
        saved = post(client, "/portal/request-drafts", body)["draft"]
        assert saved["service_code"] == a["draft"]["service_code"] and not saved["details_missing"], cid
        if "depth_read" in a["draft"]:
            assert saved["details"][1]["value"] == a["draft"]["depth_read"]

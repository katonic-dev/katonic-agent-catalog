"""The case system, the inbox: messages residents send in their own words, the route the system works out for the matters
a reader finds in one, and the triages saved on a message. What scenarios/cases-inbox.md says the system gives, proved
against the service, and every refusal. The right answers kept with the seed are proved here too: every quote is in its
message, and the matters they name give the route the scenario says."""
from datetime import date

from municipality_demo.seed import build_all
from municipality_demo.seed_cases_inbox import right_answers
from municipality_demo.systems.cases_inbox import quote_is_in
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
MESSAGES = [f"MSG-71{n:02d}" for n in range(1, 13)]
# what the route operation gives for the matters of each right answer: (outcome, rule, due), one per matter
ROUTES = {
    "MSG-7101": [("one route", "RR-1", "2 Dec 2026")],
    "MSG-7102": [("one route", "RR-3", "7 Dec 2026")],
    "MSG-7103": [("one route", "RR-2", "3 Dec 2026"), ("one route", "RR-6", "7 Dec 2026")],
    "MSG-7104": [("one route", "RR-3", "7 Dec 2026")],
    "MSG-7105": [("one route", "RR-1", "1 Dec 2026")],
    "MSG-7106": [("one route", "RR-9", "1 Dec 2026")],
    "MSG-7107": [("one route", "RR-6", "7 Dec 2026")],
    "MSG-7108": [("one route", "RR-3", "7 Dec 2026")],
    "MSG-7109": [("route cannot be told", None, None)],
    "MSG-7110": [("no rule matches", None, None)],
    "MSG-7111": [("one route", "RR-2", "3 Dec 2026")],
    "MSG-7112": [("no rule matches", None, None)],
}


def get(client, path, status=200):
    r = client.get(f"/cases{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/cases{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def question(answer):
    ids = answer["sender"][0]
    return {"resident_id": ids[0] if len(ids) == 1 else None, "sender_candidates": ids if len(ids) > 1 else [],
            "matters": [{"service_code": m["service_code"], "premises_id": m["premises_id"],
                         "details": {k: v[0] for k, v in m["given"].items()},
                         "related_request_id": m["request"][0] if m["request"] else None} for m in answer["matters"]]}


def triage(rows=None, proposal="for the case officer, one route"):
    return {"rows": rows or [{"matter": 1, "mark": "matter", "finding": "A recycling bin was missed.",
                              "quote": "our recycling bin was not emptied on 26 November", "source": "MSG-7101, RR-1"}],
            "proposal": proposal, "summary": "s", "drafted_by": "test"}


# ------------------------------------------------------------------ the messages as received
def test_the_inbox_holds_twelve_unsorted_messages_with_nothing_read_into_them(client):
    listed = get(client, "/inbound-messages")
    assert [m["id"] for m in listed["items"]] == MESSAGES
    for m in listed["items"]:
        assert m["status"] == "unsorted" and m["drafts_on_file"] == {"message_triages": 0}
        assert not {"service_code", "resident_id", "premises_id", "triage_drafts"} & set(m)
        assert 3 <= m["text"].count(". ") + 1 <= 12, m["id"]
    assert {m["channel"] for m in listed["items"]} == {"email", "web form", "letter", "voicemail"}


def test_the_list_filters_by_channel_and_by_words(client):
    assert [m["id"] for m in get(client, "/inbound-messages?channel=voicemail")["items"]] == ["MSG-7104", "MSG-7112"]
    assert [m["id"] for m in get(client, "/inbound-messages?q=KQ-15")["items"]] == ["MSG-7108"]
    none = get(client, "/inbound-messages?q=zeppelin")
    assert none["items"] == [] and "holds no inbound message" in none["sentence"]


def test_a_message_reads_as_it_arrived_and_an_id_not_held_answers_404(client):
    m = get(client, "/inbound-messages/MSG-7109")
    assert m["sender_as_written"]["name"] == "E. Sarn" and m["channel"] == "email"
    r = client.get("/cases/inbound-messages/MSG-7199", headers=H)
    assert r.status_code == 404 and "MSG-7199" in r.text


# ------------------------------------------------------------------ the right answers kept with the seed
def test_every_quote_of_every_right_answer_is_in_its_message(client):
    answers = right_answers(TODAY_D)
    assert sorted(answers) == MESSAGES
    for mid, a in answers.items():
        m = get(client, f"/inbound-messages/{mid}")
        quotes = [a["sender"][1]] + a["danger"] + a["vulnerable_words"] + a["instruction"]
        for x in a["matters"]:
            quotes += [x["quote"]] + [q for _, q in x["given"].values()]
            quotes += [x["request"][2]] if x["request"] else []
            quotes += [x["other_body"]] if x["other_body"] else []
        for q in quotes:
            assert quote_is_in(m, q), f"{mid}: {q!r}"


def test_every_right_answer_gives_the_route_the_scenario_says(client):
    for mid, a in right_answers(TODAY_D).items():
        r = post(client, f"/inbound-messages/{mid}/routes", question(a))
        assert r["ids_not_held"] == [], mid
        got = [(x["outcome"], x["routes"][0]["rule"] if x["outcome"] == "one route" else None,
                x["due_written_out"] if x["outcome"] == "one route" else None) for x in r["matters"]]
        assert got == ROUTES[mid], mid
        for x, want in zip(r["matters"], a["matters"]):
            assert len(x["required_details_missing"]) == len(want["missing"]), mid
            assert x["values_not_on_the_list"] == [] and x["details_not_of_the_service"] == [], mid
        flagged = [p["resident_id"] for p in r["sender"] if p["vulnerability_flag"]]
        assert flagged == a["flagged"], mid


# ------------------------------------------------------------------ the clock, the sender, the depth
def test_the_clock_counts_from_receipt_and_moves_after_17_and_at_the_weekend(client):
    answers = right_answers(TODAY_D)
    late = post(client, "/inbound-messages/MSG-7103/routes", question(answers["MSG-7103"]))
    assert late["clock_moved"] is True and "after 17:00" in late["clock_sentence"]
    assert late["clock_counts_from_written_out"] == "30 Nov 2026"
    weekend = post(client, "/inbound-messages/MSG-7106/routes", question(answers["MSG-7106"]))
    assert weekend["clock_moved"] is True and "weekend" in weekend["clock_sentence"]
    letter = post(client, "/inbound-messages/MSG-7105/routes", question(answers["MSG-7105"]))
    assert letter["clock_moved"] is False and letter["clock_counts_from_written_out"] == "27 Nov 2026"


def test_a_missed_bin_from_a_sender_not_told_apart_cannot_be_routed_until_the_sender_is_known(client):
    a = question(right_answers(TODAY_D)["MSG-7109"])
    both = post(client, "/inbound-messages/MSG-7109/routes", a)
    assert both["matters"][0]["outcome"] == "route cannot be told" and len(both["sender"]) == 2
    edda = post(client, "/inbound-messages/MSG-7109/routes", {**a, "resident_id": "RES-3184", "sender_candidates": []})
    emil = post(client, "/inbound-messages/MSG-7109/routes", {**a, "resident_id": "RES-3185", "sender_candidates": []})
    assert edda["matters"][0]["routes"][0]["rule"] == "RR-9" and emil["matters"][0]["routes"][0]["rule"] == "RR-1"


def test_the_registry_flag_and_not_the_words_sets_the_assisted_route(client):
    ostler = post(client, "/inbound-messages/MSG-7105/routes", question(right_answers(TODAY_D)["MSG-7105"]))
    assert ostler["sender"][0]["vulnerability_flag"] is False and ostler["matters"][0]["routes"][0]["rule"] == "RR-1"


def test_a_required_detail_not_given_is_listed_by_its_description(client):
    r = post(client, "/inbound-messages/MSG-7102/routes", question(right_answers(TODAY_D)["MSG-7102"]))
    assert r["matters"][0]["required_details_missing"] == ["lamp post number"]


def test_a_pothole_depth_is_read_in_millimetres_and_without_one_the_route_cannot_be_told(client):
    made = client.post("/admin/simulate/inbound-message", headers=H).json()
    mid = made["item_id"]
    assert mid == "MSG-7170" and "Triage inbound message MSG-7170." in made["message"]
    matter = {"service_code": "POTHOLE", "premises_id": None,
              "details": {"location_detail": "the foot of Orchard Steps", "depth_mm": "about 6 cm"}}
    deep = post(client, f"/inbound-messages/{mid}/routes", {"matters": [matter]})
    assert deep["matters"][0]["depth_mm_read"] == 60.0 and deep["matters"][0]["outcome"] in ("one route",
                                                                                              "two rules match")
    no_depth = post(client, f"/inbound-messages/{mid}/routes",
                    {"matters": [{**matter, "details": {"location_detail": "the foot of Orchard Steps"}}]})
    assert no_depth["matters"][0]["outcome"] == "route cannot be told"


def test_an_id_or_a_service_the_system_does_not_hold_is_named_and_no_error(client):
    r = post(client, "/inbound-messages/MSG-7101/routes", {
        "resident_id": "RES-9999", "matters": [{"service_code": "SNOW-CLEARING", "premises_id": "PRM-9999"}],
        "cited_ids": ["REQ-6999"]})
    assert {"RES-9999", "PRM-9999", "REQ-6999", "SNOW-CLEARING"} <= set(r["ids_not_held"])
    assert r["matters"][0]["outcome"] == "no rule matches" and r["sender"] == []


def test_a_request_named_comes_back_with_its_status(client):
    a = question(right_answers(TODAY_D)["MSG-7107"])
    r = post(client, "/inbound-messages/MSG-7107/routes", a)
    assert r["matters"][0]["related_request"]["id"] == "REQ-6131" and r["matters"][0]["related_request"]["open"] is True


def test_the_route_operation_saves_nothing(client):
    before = get(client, "/inbound-messages/MSG-7101")
    post(client, "/inbound-messages/MSG-7101/routes", question(right_answers(TODAY_D)["MSG-7101"]))
    assert get(client, "/inbound-messages/MSG-7101") == before
    assert client.get("/admin/state", headers=H).json()["changed_by"] == {}


# ------------------------------------------------------------------ the save
def test_a_triage_is_a_draft_with_versions_and_the_message_is_unchanged(client):
    first = post(client, "/inbound-messages/MSG-7101/triages", triage())
    second = post(client, "/inbound-messages/MSG-7101/triages", triage())
    assert first["applied"] is True and first["kind"] == "draft" and second["draft"]["version"] == 2
    m = get(client, "/inbound-messages/MSG-7101")
    assert m["status"] == "unsorted" and m["drafts_on_file"] == {"message_triages": 2}
    assert get(client, "/inbound-messages/MSG-7101/triages")["count"] == 2


def test_a_save_with_a_quote_not_in_the_message_or_an_id_not_held_is_refused(client):
    row = {"matter": 1, "mark": "matter", "finding": "x", "quote": "our blue bin was not emptied", "source": "MSG-7101"}
    assert "not in MSG-7101" in client.post("/cases/inbound-messages/MSG-7101/triages", headers=H,
                                            json=triage([row])).text
    row = {**row, "quote": "", "source": "RES-9999"}
    assert "RES-9999" in client.post("/cases/inbound-messages/MSG-7101/triages", headers=H, json=triage([row])).text
    post(client, "/inbound-messages/MSG-7101/triages", triage([{**row, "source": "-", "mark": "urgent"}]), 422)
    post(client, "/inbound-messages/MSG-7101/triages", triage(proposal="routed to waste services"), 422)
    post(client, "/inbound-messages/MSG-7101/triages", {"rows": [], "proposal": "for the case officer, one route"}, 422)
    assert get(client, "/inbound-messages/MSG-7101/triages")["count"] == 0
    post(client, "/inbound-messages/MSG-7199/triages", triage(), 404)


# ------------------------------------------------------------------ arrivals and reset
def test_a_new_message_arrives_from_three_rotating_templates_and_reset_puts_the_inbox_back(client, store):
    seen = []
    for n in range(4):
        made = client.post("/admin/simulate/inbound-message", headers=H).json()
        assert made["system"] == "cases" and made["item_id"] == f"MSG-717{n}"
        m = get(client, f"/inbound-messages/{made['item_id']}")
        assert m["status"] == "unsorted" and m["received_at"].startswith(TODAY)
        seen.append(m["channel"])
    assert len(set(seen[:3])) == 3 and seen[3] == seen[0]
    client.post("/admin/reset/cases", headers=H)
    assert store.data == build_all(TODAY_D) and store.simulated == {}


# ------------------------------------------------------------------ the register through the case system
def test_the_case_system_finds_a_sender_and_both_residents_it_cannot_tell_apart(client):
    found = get(client, "/residents?q=Sarn")
    assert {r["id"]: r["vulnerability_flag"] for r in found["items"]} == {"RES-3184": True, "RES-3185": False}
    assert get(client, "/residents?q=zeppelin")["items"] == []


def test_a_resident_read_through_the_case_system_carries_the_flag_and_the_open_requests(client, store):
    r = get(client, "/residents/RES-3190")
    assert r["vulnerability_flag"] is False and r["premises_id"] == "PRM-1191"
    assert {q["id"] for q in r["open_service_requests"]} == {"REQ-6122", "REQ-6131"}
    calder = get(client, "/residents/RES-3187")
    assert calder["vulnerability_flag"] is True and calder["vulnerability_reason"] == \
        store.data["rg_residents"]["RES-3187"]["vulnerability_reason"]
    assert client.get("/cases/residents/RES-9999", headers=H).status_code == 404


def test_a_premises_read_through_the_case_system_lists_who_lives_there_and_the_open_requests(client):
    p = get(client, "/premises/PRM-1197")
    assert [r["id"] for r in p["residents_here"]] == ["RES-3197"]
    assert "REQ-6113" in {q["id"] for q in p["open_service_requests"]}
    assert "PRM-1186" in {x["id"] for x in get(client, "/premises?q=Kiln")["items"]}
    assert client.get("/cases/premises/PRM-9999", headers=H).status_code == 404

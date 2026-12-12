"""Marketing, part 3: the content library, the editorial calendar, the briefs, the brief figures and the content drafts.
Every right answer of SCENARIOS.md: each planted brief with its points, the figures, the drafts and the refusals."""
import pytest

from conftest import H

P = "/marketing"


def get(client, path, status=200):
    r = client.get(P + path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def save(client, brief, text, status=200, **extra):
    r = client.post(P + f"/content-briefs/{brief}/drafts", headers=H, json={"text": text, **extra})
    assert r.status_code == status, r.text
    return r.json()


def test_the_library_holds_thirty_pieces_with_six_months_of_figures(client):
    lib = get(client, "/content-library")
    assert lib["count"] == 30
    items = {p["id"]: p for p in lib["items"]}
    assert [m["month"] for m in items["CLB-7602"]["monthly"]] == ["2026-05", "2026-06", "2026-07", "2026-08", "2026-09",
                                                                  "2026-10"]
    assert [m["month"] for m in items["CLB-7606"]["monthly"]] == ["2026-07", "2026-08", "2026-09", "2026-10"]
    assert items["CLB-7611"]["monthly"] == [] and items["CLB-7611"]["days_since_published"] == 12
    one = items["CLB-7601"]
    assert one["views_total"] == sum(m["views"] for m in one["monthly"])
    assert one["enquiries_per_1000_views"] == round(one["enquiries_total"] * 1000 / one["views_total"], 1)
    assert items["CLB-7604"]["claims_not_usable_today"] == [{"claim_id": "MCL-7206", "standing": "expired"}]
    assert items["CLB-7615"]["claims_not_usable_today"] == [{"claim_id": "MCL-7214", "standing": "withdrawn"}]
    assert [p["id"] for p in get(client, "/content-library?within_days=30")["items"]] == ["CLB-7611", "CLB-7625",
                                                                                         "CLB-7630"]
    assert [p["id"] for p in get(client, "/content-library?kind=case study")["items"]] == ["CLB-7607", "CLB-7608"]


def test_the_calendar_holds_two_slots_a_week_for_eight_weeks(client):
    cal = get(client, "/editorial-calendar")["items"]
    assert len(cal) == 16 and cal[0]["date"] == "2026-12-02" and cal[-1]["date"] == "2027-01-22"
    assert [s["week"] for s in cal] == [w for w in range(1, 9) for _ in (0, 1)]
    written = {s["brief_id"]: s["id"] for s in get(client, "/editorial-calendar?status=brief written")["items"]}
    assert written == {"CBF-7801": "ECS-7703", "CBF-7802": "ECS-7704", "CBF-7803": "ECS-7706", "CBF-7804": "ECS-7707",
                       "CBF-7805": "ECS-7709", "CBF-7806": "ECS-7712"}
    assert len(get(client, "/editorial-calendar?status=open")["items"]) == 6


STANDINGS = {"CBF-7801": ("ready", []), "CBF-7802": ("ready, with points", ["CNR-4"]),
             "CBF-7803": ("not to be written", ["CNR-3"]), "CBF-7804": ("back to its owner", ["CNR-5"]),
             "CBF-7805": ("back to its owner", ["CNR-7"]), "CBF-7806": ("back to its owner", ["CNR-6"])}


def test_each_brief_has_its_standing(client):
    items = {b["id"]: b for b in get(client, "/content-briefs")["items"]}
    assert {k: (v["brief_standing"], [p["rule"] for p in v["points"]]) for k, v in items.items()} == STANDINGS


@pytest.mark.parametrize("bid,words", [
    ("CBF-7802", ["MCL-7206 is asked for and is not usable today: expired. Expired on 31 Oct 2026, 30 days before the "
                  "company date."]),
    ("CBF-7803", ["PRD-1709 is not promoted"]),
    ("CBF-7804", ["CLB-7611, Why a quarter turn matters in a plant room, is a blog post on the same product published 18 "
                  "Nov 2026, 12 days before the company date."]),
    ("CBF-7805", ["The brief names no audience."]),
    ("CBF-7806", ["The sales system holds no reference for Hendra Cold Stores (ACC-1623); it may not be named (CNR-6)."]),
])
def test_each_planted_brief_says_why(client, bid, words):
    s = get(client, f"/content-briefs/{bid}")["added_by_the_company"]["sentence"]
    for w in words:
        assert w in s, w


def test_a_brief_gives_everything_it_bears_on(client):
    b = get(client, "/content-briefs/CBF-7801")
    assert b["product_messaging"]["id"] == "PMS-1701" and b["calendar_slot"]["id"] == "ECS-7703"
    assert [c["claim_id"] for c in b["claims_asked"] if c["usable_today"]] == ["MCL-7201", "MCL-7202", "MCL-7204"]
    assert [p["id"] for p in b["pieces_on_the_product"]] == ["CLB-7601", "CLB-7602", "CLB-7615", "CLB-7616"]
    assert b["pieces_in_the_last_30_days"] == [] and b["writer_named"] == "Lysander Moult (EMP-3471)"
    case = get(client, "/content-briefs/CBF-7806")
    assert case["customer_reference"]["reference_id"] is None
    assert "CBF-7899" in get(client, "/content-briefs/CBF-7899", 404)["detail"]


def test_the_brief_figures(client):
    f = get(client, "/content-briefs/CBF-7802/figures")
    assert (f["length_range"]["from"], f["length_range"]["to"]) == (250, 400)
    assert (f["days_to_due"], f["days_to_slot"]) == (9, 11)
    assert [c["claim_id"] for c in f["usable_claims"]] == ["MCL-7205", "MCL-7207", "MCL-7222"]
    assert [c["claim_id"] for c in f["asked_for_and_not_usable"]] == ["MCL-7206"]
    assert f["sentence"] == ("CBF-7802: A product sheet: 250 to 400 words. Due 9 Dec 2026, 9 days from the company date; "
                             "3 claims usable.")
    social = get(client, "/content-briefs/CBF-7803/figures")["length_range"]
    assert social["sentence"] == "A social post: up to 700 characters."


def test_a_draft_is_saved_with_the_text_check_beside_it(client):
    text = ("Refitting a school over the holidays? Tarnwell press-fit elbows are rated to 16 bar working pressure, and a "
            "joint is made in under 10 seconds. ") * 30 + "They are the best choice, guaranteed."
    r = save(client, "CBF-7801", text, drafted_by="EMP-3471", title="Press-fit for school refits")
    v = r["draft"]
    assert v["version"] == 1 and v["drafted_by"] == "EMP-3471"
    assert [b["word"] for b in v["text_check"]["barred_words"]] == ["guaranteed", "best"]
    assert v["length_against_range"]["within_range"] is True
    assert r["points"] == ["\"guaranteed\": a word the company does not use (BRW-3).",
                           "\"best\": a word the company does not use (BRW-3)."]
    listed = get(client, "/content-briefs/CBF-7801/drafts")
    assert listed["count"] == 1 and listed["items"][0]["text"] == text
    assert get(client, "/content-briefs/CBF-7801")["drafts_on_file"] == 1


def test_a_draft_names_the_expired_claim_the_customer_and_the_length(client):
    r = save(client, "CBF-7802", "The isolation valve has a service life of 25 years.")
    assert "MCL-7206 is stated (service life of 25 years) and is not usable today: expired." in r["points"]
    assert "10 words against 250 to 400 words: short." in r["points"]
    case = save(client, "CBF-7806", "Hendra Cold Stores fitted zinc plated brackets in its loading bay.")
    assert case["draft"]["customers_named"][0]["may_be_named"] is False
    assert "The sales system holds no reference for Hendra Cold Stores (ACC-1623); it may not be named (CNR-6)." in \
        case["points"]
    fine = save(client, "CBF-7806", "Corve Valley Housing had twelve blocks fitted.")
    assert fine["draft"]["customers_named"][0]["may_be_named"] is True


def test_a_draft_for_a_product_not_promoted_is_refused_and_nothing_is_saved(client):
    r = save(client, "CBF-7803", "The legacy valve fits older installations without an adaptor.", status=409)
    assert r["detail"] == "CBF-7803 is for PRD-1709, which is not promoted (CNR-3). Nothing was saved."
    assert get(client, "/content-briefs/CBF-7803/drafts")["count"] == 0
    bad = client.post(P + "/content-briefs/CBF-7801/drafts", headers=H, json={"text": "x", "publish": True})
    assert bad.status_code == 422
    assert "CBF-7899" in save(client, "CBF-7899", "x", status=404)["detail"]

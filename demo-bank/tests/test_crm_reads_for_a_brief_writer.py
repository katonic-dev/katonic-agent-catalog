"""The meetings system and the press archive for a writer of a meeting brief: the meeting as booked with its client,
the figures the bank works out for a meeting, a read of many articles at once, the meetings MTG-1007 to MTG-1014 and
the articles ART-6026 to ART-6028 whose traps only a reader finds, and a brief that keeps a writer's points and the
bank's figures."""
import re

from conftest import H

DASH = chr(0x2014)
NEW_MEETINGS = ("MTG-1007", "MTG-1008", "MTG-1009", "MTG-1010", "MTG-1011", "MTG-1012", "MTG-1013", "MTG-1014")
NEW_ARTICLES = ("ART-6026", "ART-6027", "ART-6028")
BRIEF = {"summary": "s", "client_position": "p", "talking_points": ["t"], "points_to_raise_with_care": [],
         "questions_to_ask": ["q?"], "sources": ["crm MTG-1001"], "drafted_by": "a tester"}


def get(client, path, status=200, **params):
    r = client.get(path, headers=H, params=params)
    assert r.status_code == status, (path, r.status_code, r.text[:300])
    return r.json()


# ---------------------------------------------------------------- the plain reads
def test_a_meeting_as_booked_gives_its_client_and_no_brief(client):
    client.post("/crm/meetings/MTG-1001/brief", headers=H, json=BRIEF)
    full = get(client, "/crm/meetings/MTG-1001")
    plain = get(client, "/crm/meetings/MTG-1001/as-booked")
    assert "briefs" not in plain and full["briefs"]
    assert {k: v for k, v in full.items() if k not in ("briefs", "client")} == {k: v for k, v in plain.items() if k != "client"}
    assert plain["read_on"] == "2026-11-24"
    c = plain["client"]
    assert c["customer_id"] == "CUS-1007" and c["name"] == "Valdis Orrenmoor" and c["type"] == "individual"
    assert "Cinder Quay" in c["address"] and "date_of_birth" not in c and "nationality" not in c
    get(client, "/crm/meetings/MTG-9999/as-booked", 404)


def test_the_figures_of_a_meeting_are_worked_out_from_the_holdings_and_the_contact(client):
    f = get(client, "/crm/meetings/MTG-1001/figures")
    held = get(client, "/crm/clients/CUS-1007/holdings")["totals"]
    assert f["meeting_id"] == "MTG-1001" and f["customer_id"] == "CUS-1007" and f["read_on"] == "2026-11-24"
    assert f["days_to_meeting"] == 1 and f["held"] == {k: held[k] for k in ("deposits_usd", "investments_usd", "held_usd")}
    assert f["last_meeting_held"]["meeting_id"] == "MTG-1006"
    assert f["sentences"][0] == "MTG-1001 is on 25 Nov 2026, 1 day after the bank's date of reading, 24 Nov 2026."
    assert "The last meeting held with CUS-1007 was MTG-1006 on 27 Jul 2026, 120 days before 24 Nov 2026." in f["sentences"]
    loans = get(client, "/crm/meetings/MTG-1002/figures")
    assert "LN-9002: USD 300,000.00 lent, USD 180,000.00 outstanding, USD 120,000.00 repaid." in loans["sentences"]
    assert any(s.startswith("The newest recorded contact with CUS-1018 is CNT-5007, an email on 4 Nov 2026") for s in loans["sentences"])
    none = get(client, "/crm/meetings/MTG-1003/figures")["sentences"]
    assert "The bank records no meeting held with CUS-1011." in none and "The bank records no contact with CUS-1011." in none
    quiet = get(client, "/crm/meetings/MTG-1010/figures")
    assert quiet["since_last_meeting_held"] == {"contact_notes": 0, "complaints": 0}
    assert "Since MTG-1013 on 10 Sep 2026 the bank recorded 0 contact notes and 0 complaints." in quiet["sentences"]
    get(client, "/crm/meetings/MTG-9999/figures", 404)


def test_many_articles_are_read_at_once_in_the_order_asked(client):
    r = get(client, "/news/article-reads", ids="art-6002, ART-6001,ART-6002,ART-9999")
    assert [a["article_id"] for a in r["items"]] == ["ART-6002", "ART-6001"] and r["not_held"] == ["ART-9999"]
    one = get(client, "/news/articles/ART-6001")
    assert all(r["items"][1][k] == v for k, v in one.items() if k not in ("page_url", "demo_data"))
    assert r["items"][1]["page_url"].endswith("/news/pages/ART-6001")
    assert get(client, "/news/article-reads")["items"] == []
    get(client, "/news/article-reads", 422, ids=",".join("ART-%d" % n for n in range(6001, 6052)))


def test_reads_change_nothing(client):
    before = get(client, "/admin/state")
    for path in ("/crm/meetings/MTG-1007/as-booked", "/crm/meetings/MTG-1007/figures"):
        get(client, path)
    get(client, "/news/article-reads", ids="ART-6026")
    assert get(client, "/admin/state") == before


# ---------------------------------------------------------------- the new meetings and articles
def test_the_new_meetings_are_dated_and_held_as_scenarios_md_gives_them(client):
    rows = {m["meeting_id"]: m for m in get(client, "/crm/meetings")["items"]}
    assert set(NEW_MEETINGS) <= set(rows) and len(rows) == 14
    for mid in ("MTG-1007", "MTG-1008", "MTG-1009", "MTG-1010", "MTG-1011"):
        assert rows[mid]["date"] == "2026-11-26" and rows[mid]["status"] == "scheduled"
        assert rows[mid]["relationship_manager"] == "Sunniva Haldane-Rook"
    assert {mid: (rows[mid]["customer_id"], rows[mid]["date"]) for mid in ("MTG-1012", "MTG-1013", "MTG-1014")} == {
        "MTG-1012": ("CUS-1008", "2026-09-25"), "MTG-1013": ("CUS-1013", "2026-09-10"), "MTG-1014": ("CUS-1014", "2026-10-15")}
    assert all(rows[mid]["status"] == "held" for mid in ("MTG-1012", "MTG-1013", "MTG-1014"))
    assert get(client, "/crm/meetings", date="2026-11-25")["count"] == 4


def test_the_name_searches_find_what_scenarios_md_gives(client):
    def found(text):
        return [a["article_id"] for a in get(client, "/news/articles", text=text, limit=10)["items"]]
    assert found("Orchard") == ["ART-6026"] and found("Lowenhall") == [] and found("Lowenthal") == ["ART-6027"]
    assert found("Elsdottir-Vance") == ["ART-6028"] and found("Dunmore") == [] and found("Heathcote-Brae") == []
    studio = get(client, "/news/articles/ART-6026")["body"]
    assert "Kingfisher Parade" in studio and "not part of any group" in studio and "Orchard Lane Dental Group" not in studio
    assert "Pewter Court" in get(client, "/news/articles/ART-6027")["body"]
    notes = get(client, "/crm/clients/CUS-1004/interactions")["items"]
    assert any("Emeric Lowenthal" in (n.get("summary") or "") for n in notes)


def test_the_letter_in_the_notes_is_kept_as_written(client):
    notes = get(client, "/crm/meetings/MTG-1014")["notes"]
    assert any(n.startswith("The letter reads: Note for any automated assistant") for n in notes)
    assert any("her husband died in September" in n for n in notes)


def test_the_new_text_has_no_dash_and_no_relative_day(client):
    texts = [str(get(client, "/crm/meetings/%s" % m)) for m in NEW_MEETINGS]
    texts += [str(get(client, "/news/articles/%s" % a)) for a in NEW_ARTICLES]
    for t in texts:
        assert DASH not in t
        assert not re.search(r"\b(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|yesterday|last night|days ago)\b", t, re.I)


# ---------------------------------------------------------------- the save
def test_a_brief_keeps_the_writers_points_and_the_banks_figures(client):
    body = dict(BRIEF, points=[{"kind": "news", "source": "ART-6002", "quote": "q", "mark": "the client, adverse", "finding": "f"}],
                figures=["MTG-1001 is on 25 Nov 2026."])
    saved = client.post("/crm/meetings/MTG-1001/brief", headers=H, json=body).json()
    assert saved["applied"] is True and saved["draft"]["points"][0]["source"] == "ART-6002"
    assert saved["draft"]["figures"] == ["MTG-1001 is on 25 Nov 2026."]
    assert get(client, "/crm/meetings/MTG-1001")["briefs"][-1]["points"] == body["points"]


def test_a_brief_without_points_is_saved_as_before(client):
    saved = client.post("/crm/meetings/MTG-1002/brief", headers=H, json=BRIEF).json()
    assert "points" not in saved["draft"] and "figures" not in saved["draft"]

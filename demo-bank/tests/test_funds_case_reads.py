"""The funds system's reads for a reader: a batch or a form as it arrived, the members found by name, the checks of a
case, and the draft of a check. The cases only a reader can answer, BAT-4004 to BAT-4007 and FRM-4003 to FRM-4005, are
held to their right answers in bank/seed_funds_text.py, and the earlier batches and forms keep theirs."""
from datetime import date

from bank.seed_funds_text import right_answers
from conftest import H, TODAY

WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
ANSWERS = right_answers(date.fromisoformat(TODAY))


def get(client, path, status=200, **params):
    r = client.get(path, headers=H, params=params or None)
    assert r.status_code == status, (path, r.status_code, r.text[:400])
    return r.json()


def post(client, path, body, status=200):
    r = client.post(path, headers=H, json=body)
    assert r.status_code == status, (path, r.status_code, r.text[:400])
    return r.json()


def rows_of(client, batch_id, held=(), failed=None):
    failed = failed or {}
    b = get(client, "/funds/cases/%s" % batch_id)
    out = []
    for r in b["rows"]:
        n = r["row_no"]
        if n in failed:
            out.append({"row_no": n, "outcome": "failed", "failed_rules": failed[n], "note": "Breaks a rule."})
        elif n in held:
            out.append({"row_no": n, "outcome": "held", "checks": ["note"], "note": "The covering note bears on this row."})
        else:
            out.append({"row_no": n, "outcome": "passed"})
    return out


# ---------------------------------------------------------------- the case as it arrived
def test_a_batch_comes_with_its_covering_note_and_no_check(client):
    b = get(client, "/funds/cases/BAT-4004")
    assert b["case_kind"] == "contribution batch" and b["employer"] == "Quillfeather Joinery" and b["status"] == "received"
    assert [r["member_id"] for r in b["rows"]] == ["MEM-5011", "MEM-5012", "MEM-5013", "MEM-5014", "MEM-5017"]
    assert b["note"]["note_id"] == "BNT-4004" and "Tobin Askerwell left Quillfeather Joinery on 30/09/2026." in b["note"]["text"]
    assert "failed_rules" not in str(b) and "employer_matches" not in str(b) and b["drafts"] == []
    assert get(client, "/funds/cases/BAT-4003")["posted"]["approved_by"] == "Tamsin Verrinder"


def test_a_form_comes_as_its_text_and_names_no_member(client):
    f = get(client, "/funds/cases/FRM-4003")
    assert f["case_kind"] == "transfer form" and "member_id" not in f and "Member id: MEM-501[1 or 7]" in f["text"]
    assert get(client, "/funds/forms/FRM-4003")["member_id"] == "MEM-5017"
    assert "Member id: MEM-5003" in get(client, "/funds/cases/FRM-4001")["text"]
    assert client.get("/funds/cases/FRM-9999", headers=H).status_code == 404
    assert "FRM-9999" in client.get("/funds/cases/FRM-9999", headers=H).text


def test_the_new_text_has_no_dash_no_weekday_and_no_relative_day(client):
    for cid in ("BAT-4001", "BAT-4002", "BAT-4004", "BAT-4005", "BAT-4006", "BAT-4007", "FRM-4003", "FRM-4004", "FRM-4005"):
        c = get(client, "/funds/cases/%s" % cid)
        text = c["note"]["text"] if cid.startswith("BAT") else c["text"]
        assert chr(0x2014) not in text and "yesterday" not in text.lower() and "last night" not in text.lower()
        assert not any(w in text for w in WEEKDAYS)
    assert get(client, "/funds/cases/BAT-4003")["note"] is None


# ---------------------------------------------------------------- members by name
def test_members_are_found_by_name_by_former_name_and_by_date_of_birth(client):
    both = get(client, "/funds/members", name="Ansel Quarrington")["items"]
    assert [m["member_id"] for m in both] == ["MEM-5011", "MEM-5017"]
    one = get(client, "/funds/members", name="quarrington", date_of_birth="1993-06-07")["items"]
    assert [m["member_id"] for m in one] == ["MEM-5017"]
    former = get(client, "/funds/members", name="Maren Fairlie")["items"]
    assert [(m["member_id"], m["matched_on"], m["name"]) for m in former] == [("MEM-5012", "former name", "Maren Oakhollow")]
    assert get(client, "/funds/members", name="Nobody Here")["count"] == 0
    assert client.get("/funds/members", headers=H).status_code == 422


# ---------------------------------------------------------------- the checks of a case
def test_the_checks_of_the_earlier_batches_keep_their_right_answers(client):
    clean = get(client, "/funds/cases/BAT-4001/checks")
    assert all(r["failed_rules"] == [] and r["employer_matches"] and not r["posted_before"] for r in clean["rows"])
    assert clean["control_total_agrees"] and clean["total_all_rows"] == 1959.1
    bad = get(client, "/funds/cases/BAT-4002/checks")
    assert {r["row_no"]: r["failed_rules"] for r in bad["rows"] if r["failed_rules"]} == {4: [1], 5: [3], 6: [2]}
    assert bad["members"]["MEM-5040"] is None and bad["rows"][3]["employer_matches"] is None


def test_the_checks_of_the_new_batches(client):
    for cid in ("BAT-4004", "BAT-4005", "BAT-4006", "BAT-4007"):
        assert all(r["failed_rules"] == [] for r in get(client, "/funds/cases/%s/checks" % cid)["rows"]), cid
    late = get(client, "/funds/cases/BAT-4005/checks")
    assert [r["posted_before"] for r in late["rows"]] == [["BAT-4003"], []] and late["period"] == "2026-09"
    odd = get(client, "/funds/cases/BAT-4007/checks")
    assert [r["employer_matches"] for r in odd["rows"]] == [True, False] and odd["rows"][1]["register_employer"] == "Harbourlight Services"
    assert odd["control_total_agrees"] is False and odd["control_total_difference"] == 120.0 and odd["total_all_rows"] == 605.0
    assert "they differ by USD 120.00" in odd["sentences"][-1]


def test_the_checks_of_a_form_read_the_members_the_funds_and_the_days(client):
    f = get(client, "/funds/cases/FRM-4003/checks", member_ids="MEM-5011,MEM-5017,MEM-5099", date_signed="04/11/2026")
    assert f["members"]["MEM-5011"]["date_of_birth"] == "1961-02-17" and f["members"]["MEM-5017"]["date_of_birth"] == "1993-06-07"
    assert f["members"]["MEM-5099"] is None and f["dates"]["days_signed_before_received"] == 14 and f["dates"]["within_90_days"]
    s = get(client, "/funds/cases/FRM-4005/checks", member_ids="MEM-5014", fund_ids="FND-3002, FND-3009, FND-3077")
    assert {k: v["status"] for k, v in s["funds"].items()} == {"FND-3002": "open", "FND-3009": "closed", "FND-3077": "not a fund of the scheme"}
    assert s["funds"]["FND-3009"]["closed_on"] == "2026-07-07" and s["members"]["MEM-5014"]["funds_held"] == ["FND-3002", "FND-3004"]
    assert get(client, "/funds/cases/FRM-4001/checks", date_signed="10/11/2026")["dates"]["days_signed_before_received"] == 2
    assert get(client, "/funds/cases/FRM-4001/checks", date_signed="1[0 or 6]/11/2026")["dates"] == {}
    assert "FND-3009" not in [x["fund_id"] for x in get(client, "/funds/funds")["items"]]


def test_the_right_answers_agree_with_the_checks(client):
    for cid, a in ANSWERS.items():
        if cid.startswith("BAT"):
            c = get(client, "/funds/cases/%s/checks" % cid)
            assert {r["row_no"]: r["failed_rules"] for r in c["rows"] if r["failed_rules"]} == a["failed"], cid
            assert c["control_total_agrees"] is a["control_total_agrees"], cid
            note = get(client, "/funds/cases/%s" % cid)["note"]
            for kind, rows, words in a["points"]:
                assert words in note["text"], (cid, words)
        else:
            text = get(client, "/funds/cases/%s" % cid)["text"]
            assert get(client, "/funds/forms/%s" % cid)["member_id"] == a["member"]
            for kind, words in a["points"]:
                assert words in text, (cid, words)


# ---------------------------------------------------------------- the draft of a check
def test_a_batch_check_is_a_draft_with_held_rows_and_totals(client, store):
    saved = post(client, "/funds/cases/BAT-4004/check", {"rows": rows_of(client, "BAT-4004", held=[3]), "proposal": "Post rows 1, 2, 4 and 5 once a person approves.",
                                                         "points": [{"kind": "member left", "point": "The note says the member left.", "rows": [3],
                                                                     "sources": ["BNT-4004"], "quotes": [{"source": "BNT-4004", "words": "Tobin Askerwell left Quillfeather Joinery on 30/09/2026."}]}],
                                                         "drafted_by": "Contribution and Transfer Processing (model-led)"})
    assert (saved["rows_passed"], saved["rows_failed"], saved["rows_held"]) == (4, 0, 1)
    assert saved["total_held"] == 396.0 and saved["total_passed"] == 1287.0 and saved["control_total_difference"] == 0.0
    assert saved["draft"]["version"] == 1 and get(client, "/funds/cases/BAT-4004")["drafts"][-1]["proposal"].startswith("Post rows")
    assert store.data["pension_batches"]["BAT-4004"]["status"] == "received"


def test_a_held_row_is_not_posted_when_a_person_posts(client, store):
    post(client, "/funds/cases/BAT-4004/check", {"rows": rows_of(client, "BAT-4004", held=[3]), "proposal": "Post four rows once a person approves."})
    done = post(client, "/funds/batches/BAT-4004/post", {"approved_by": "Officer A. Example"})
    assert done["posted"]["rows_posted"] == [1, 2, 4, 5] and "MEM-5013" in store.data["pension_holdings"]
    assert store.data["pension_holdings"]["MEM-5013"] == {"FND-3002": 3900.0}


def test_the_save_refuses_what_it_should(client):
    post(client, "/funds/cases/BAT-4003/check", {"rows": [{"row_no": 1, "outcome": "passed"}, {"row_no": 2, "outcome": "passed"}], "proposal": "x"}, 409)
    rows = rows_of(client, "BAT-4002")
    assert "breaks rule 1" in post(client, "/funds/cases/BAT-4002/check", {"rows": rows, "proposal": "x"}, 422)["detail"]
    rows = rows_of(client, "BAT-4004")[:4]
    post(client, "/funds/cases/BAT-4004/check", {"rows": rows, "proposal": "x"}, 422)
    rows = rows_of(client, "BAT-4004")
    rows[2] = {"row_no": 3, "outcome": "held"}
    assert "needs a note" in post(client, "/funds/cases/BAT-4004/check", {"rows": rows, "proposal": "x"}, 422)["detail"]
    bad_quote = {"kind": "other", "point": "x", "quotes": [{"source": "BNT-4004", "words": "Tobin Askerwell left on 31/09/2026"}]}
    assert "are not in BNT-4004" in post(client, "/funds/cases/BAT-4004/check", {"rows": rows_of(client, "BAT-4004"), "points": [bad_quote], "proposal": "x"}, 422)["detail"]
    post(client, "/funds/cases/FRM-4003/check", {"rows": [{"row_no": 1, "outcome": "passed"}], "proposal": "x"}, 422)
    post(client, "/funds/cases/FRM-4003/check", {"fields": [], "proposal": "x"}, 422)
    assert get(client, "/funds/cases/BAT-4004")["drafts"] == []


def test_a_form_check_is_a_draft_kept_beside_the_form(client):
    field = {"field": "member number", "form_value": "MEM-501[1 or 7]", "quote": "Member id: MEM-501[1 or 7]", "doubtful": ["[1 or 7]"],
             "result": "needs a person", "rule": "8", "note": "A person reads the number from the scan."}
    point = {"kind": "doubtful", "point": "The member id has a doubtful digit.", "sources": ["FRM-4003"],
             "quotes": [{"source": "FRM-4003", "words": "Member id: MEM-501[1 or 7]"}]}
    saved = post(client, "/funds/cases/FRM-4003/check", {"fields": [field], "points": [point], "proposal": "A person reads the member id from the scan."})
    assert saved["draft"]["version"] == 1 and saved["case_kind"] == "transfer form"
    assert get(client, "/funds/cases/FRM-4003")["drafts"][0]["fields"][0]["result"] == "needs a person"
    assert "drafts" not in get(client, "/funds/forms/FRM-4003") and "checks" not in get(client, "/funds/forms/FRM-4003")
    assert post(client, "/admin/reset/funds", {})["applied"] is True
    assert get(client, "/funds/cases/FRM-4003")["drafts"] == []

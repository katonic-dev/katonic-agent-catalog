"""The grants system, the monitoring part: a progress report read against its grant agreement. What
scenarios/grants-monitoring.md says the system gives, proved against the service, and every refusal."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/grants{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/grants{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def parts(client, report):
    return {p["part"]: p for p in get(client, f"/progress-reports/{report}")["added_by_the_authority"]["parts"]}


def test_a_report_in_line_gives_the_payments_and_every_milestone_and_line(client):
    p = parts(client, "GPR-8401")
    assert p["Payments"]["sentence"].startswith("2 instalments paid, USD 16,000.00 of USD 20,000.00")
    assert [p[m]["standing"] for m in ("M1 boardwalk route surveyed", "M2 boardwalk built", "M3 opening walk held")] == \
        ["met", "met", "not yet due"]
    assert {v["standing"] for k, v in p.items() if k.startswith("Budget line")} == {"on plan"}


def test_a_milestone_due_in_the_period_and_not_mentioned_is_not_reported(client):
    m2 = parts(client, "GPR-8402")["M2 planting done"]
    assert m2["standing"] == "not reported" and "within the period" in m2["sentence"]


def test_a_line_spent_over_what_was_agreed_is_off_plan_and_under_is_on_plan(client):
    p = parts(client, "GPR-8402")
    assert p["Budget line: site clearance"]["sentence"] == ("USD 4,200.00 spent of USD 3,500.00 agreed: USD 700.00 over the "
                                                            "line.")
    assert p["Budget line: site clearance"]["standing"] == "off plan"
    assert p["Budget line: planting"]["standing"] == "on plan"


def test_a_milestone_done_after_its_due_date_is_late_with_the_days(client):
    m1 = parts(client, "GPR-8403")["M1 tool bank fitted out"]
    assert m1["standing"] == "late" and m1["sentence"].endswith("12 days late.")


def test_a_milestone_done_after_the_report_was_received_is_records_disagree(client):
    m2 = parts(client, "GPR-8404")["M2 trail published"]
    assert m2["standing"] == "records disagree" and "Neither date is chosen" in m2["sentence"]


def test_a_report_not_held_answers_404(client):
    r = client.get("/grants/progress-reports/GPR-8499", headers=H)
    assert r.status_code == 404 and "GPR-8499" in r.text and "nothing was saved" in r.text


def test_a_save_is_a_draft_with_versions_and_the_report_is_unchanged(client):
    before = get(client, "/progress-reports/GPR-8401")
    body = {"rows": [{"part": "The grant", "what_the_records_show": "x", "source": "GAG-8301", "standing": "on file"}],
            "proposal": ("Proposal: for the grants officer, the report is in line with the agreement: the next payment can "
                         "be considered."),
            "summary": "s", "drafted_by": "test"}
    first = post(client, "/progress-reports/GPR-8401/drafts", body)
    second = post(client, "/progress-reports/GPR-8401/drafts", body)
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    assert second["draft"]["version"] == 2 and first["draft"]["proposal"] == body["proposal"][10:-1]
    after = get(client, "/progress-reports/GPR-8401")
    assert after["drafts_on_file"] == {"review drafts": 2}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_save_with_a_standing_or_proposal_off_the_list_is_refused(client):
    ok = "for the grants officer, the report is in line with the agreement: the next payment can be considered"
    row = {"part": "The grant", "what_the_records_show": "x", "source": "-", "standing": "paid"}
    post(client, "/progress-reports/GPR-8402/drafts", {"rows": [row], "proposal": ok}, 422)
    row["standing"] = "on file"
    post(client, "/progress-reports/GPR-8402/drafts", {"rows": [row], "proposal": "hold back the next payment"}, 422)
    post(client, "/progress-reports/GPR-8402/drafts", {"rows": [], "proposal": ok}, 422)
    post(client, "/progress-reports/GPR-8499/drafts", {"rows": [row], "proposal": ok}, 404)
    assert get(client, "/progress-reports/GPR-8402/drafts")["count"] == 0


# ---------------------------------------------------------------- the raw reads, the figures and quotes in a save
OK = "for the grants officer, the report is in line with the agreement: the next payment can be considered"


def test_the_report_as_received_lists_its_parts_and_gives_their_words_only_when_asked(client):
    plain = get(client, "/progress-reports/GPR-8413/file")
    assert [(p["part_id"], p["kind"]) for p in plain["parts"]] == [
        ("GPP-8413-1", "narrative"), ("GPP-8413-2", "spend table"), ("GPP-8413-3", "invoice"), ("GPP-8413-4", "invoice"),
        ("GPP-8413-5", "invoice"), ("GPP-8413-6", "attendance sheet")]
    assert "text" not in plain["parts"][0] and "agreement" not in plain
    assert (plain["agreement_id"], plain["recipient_id"], plain["received_on"]) == ("GAG-8313", "BUS-2168", "2026-11-21")
    full = client.get("/grants/progress-reports/GPR-8413/file", params={"with_text": "true", "with_agreement": "true"},
                      headers=H).json()
    assert "Total who completed the session: 31" in full["parts"][5]["text"]
    assert full["agreement"]["sections"][1]["section_id"] == "GAS-8313-2"
    assert full["agreement"] == {k: v for k, v in get(client, "/grant-agreements/GAG-8313").items() if k != "demo_data"}
    assert get(client, "/progress-report-parts/GPP-8413-6")["text"] == full["parts"][5]["text"]
    for path in ("/progress-report-parts/GPP-8413-9", "/progress-report-parts/GPP-8499-1", "/grant-agreements/GAG-8399",
                 "/progress-reports/GPR-8499/file"):
        assert client.get(f"/grants{path}", headers=H).status_code == 404


def test_the_agreement_gives_what_counts_as_done_the_allowance_and_the_schedule_in_words(client):
    g = get(client, "/grant-agreements/GAG-8311")
    words = {s["heading"]: s["text"] for s in g["sections"]}
    assert "It counts as done when 24 residents have each completed all four sessions" in words["Milestones"]
    assert "Up to USD 300.00 in all may be moved between budget lines without asking" in words["Budget"]
    assert "Instalment 3, USD 2,000.00, is paid when M2 and M3 are done." in words["Payments"]
    assert "The grant pays for nothing bought or done before the agreement begins." in words["Reports"]
    assert g["begins_on"] == "2026-06-03" and [m["id"] for m in g["milestones"]] == ["M1", "M2", "M3"]
    assert "counts_as_done" not in g["milestones"][0]


def test_the_payments_and_the_earlier_reports_are_listed(client):
    assert [p["amount_usd"] for p in get(client, "/grant-agreements/GAG-8311/payments")["items"]] == [4000.0, 2000.0]
    earlier = client.get("/grants/grant-agreements/GAG-8311/earlier-reports", params={"with_text": "true"}, headers=H).json()
    assert [e["id"] for e in earlier["items"]] == ["GPE-8382"]
    assert "four-session course in October for 24 residents" in earlier["items"][0]["text"]
    assert get(client, "/grant-agreements/GAG-8312/earlier-reports")["count"] == 0


def test_the_figures_give_dates_sums_moves_invoices_and_the_next_payment(client):
    f = post(client, "/progress-reports/GPR-8414/figures", {
        "milestones": [{"milestone": "M1", "reported": "done", "date": "10 August 2026"},
                       {"milestone": "M2", "reported": "done", "date": "25 Oct 2026"}],
        "lines": [{"line": "hall hire", "amount_usd": 600}, {"line": "coaching", "amount_usd": 2250},
                  {"line": "nets and balls", "amount_usd": 1700}],
        "stated_total_usd": 4300, "moves": [{"from_line": "hall hire", "to_line": "nets and balls", "amount_usd": 1800}],
        "invoices": [{"part_id": "GPP-8414-3", "dated": "1 June 2026", "amount_usd": 600}]})
    m = {x["milestone"]: x for x in f["milestones"]}
    assert (m["M1"]["days_before_due"], m["M2"]["days_after_due"], m["M3"]["reported"]) == (2, 4, "not mentioned")
    assert m["M3"]["due_within_period"] is False and m["M2"]["after_received"] is False
    nets = [x for x in f["lines"] if x["line"] == "nets and balls"][0]
    assert nets["over_the_line"] is True and nets["over_usd"] == 100.0
    assert (f["total"]["lines_sum_usd"], f["total"]["adds_up"], f["total"]["difference_usd"]) == (4550.0, False, 250.0)
    assert (f["moves"]["beyond_usd"], f["moves"]["within_allowance"]) == (1500.0, False)
    assert f["invoices"][0]["before_agreement"] is True and f["invoices"][0]["days_before_agreement"] == 12
    assert f["next_payment"]["instalment"] == 3 and f["next_payment"]["milestones"] == ["M3"]
    assert get(client, "/progress-reports/GPR-8414/drafts")["count"] == 0


def test_the_figures_refuse_what_is_not_the_reports_or_the_agreements(client):
    for body in ({"milestones": [{"milestone": "M9", "reported": "done", "date": "1 Oct 2026"}]},
                 {"milestones": [{"milestone": "M1", "reported": "done", "date": "early October"}]},
                 {"lines": [{"line": "fireworks", "amount_usd": 1}]},
                 {"moves": [{"from_line": "hall hire", "to_line": "fireworks", "amount_usd": 1}]},
                 {"invoices": [{"part_id": "GPP-8401-3", "dated": "1 Oct 2026", "amount_usd": 1}]}):
        assert "Nothing was saved" in post(client, "/progress-reports/GPR-8414/figures", body, 422)["detail"]
    post(client, "/progress-reports/GPR-8499/figures", {}, 404)


def test_a_save_holds_each_quote_to_its_part_or_section(client):
    row = {"part": "M2 repair skills course run", "what_the_records_show": "x", "source": "GPP-8411-1",
           "standing": "not as agreed",
           "quotes": [{"source": "GPP-8411-1", "words": "more than 50 people came through the door."},
                      {"source": "GAS-8311-2", "words": "24 residents have each completed all four sessions"}]}
    saved = post(client, "/progress-reports/GPR-8411/drafts", {"rows": [row], "proposal": OK})
    assert saved["draft"]["rows"][0]["quotes"][1]["source"] == "GAS-8311-2"
    plain = dict(row, quotes=[])
    assert "quotes" not in post(client, "/progress-reports/GPR-8411/drafts", {"rows": [plain], "proposal": OK})["draft"]["rows"][0]
    for bad, said in (({"source": "GPP-8411-1", "words": "more than 60 people"}, "the words given for GPP-8411-1"),
                      ({"source": "GPP-8412-1", "words": "We spent"}, "GPP-8412-1 is not a part of GPR-8411"),
                      ({"source": "GAS-8312-2", "words": "fruit trees"}, "or a section of GAG-8311")):
        r = post(client, "/progress-reports/GPR-8411/drafts", {"rows": [dict(row, quotes=[bad])], "proposal": OK}, 422)
        assert said in r["detail"] and "Nothing was saved" in r["detail"]
    assert get(client, "/progress-reports/GPR-8411/drafts")["count"] == 2

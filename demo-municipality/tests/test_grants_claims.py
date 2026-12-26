"""The grants system, the claims part: a recipient's claim for its next payment, read with the words of its papers and
its grant agreement, the sums and dates worked out, and the check saved as a draft. What scenarios/grants-claims.md says
the system gives, proved against the service, and every refusal."""
import re

from conftest import H

FULL = {"with_text": "true", "with_agreement": "true", "with_earlier": "true"}


def get(client, path, status=200, params=None):
    r = client.get(f"/grants{path}", headers=H, params=params)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/grants{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def figures(client, cid, lines, status=200):
    return post(client, f"/grant-claims/{cid}/figures", {"lines": lines}, status)


def paper(pid, role, dated, amount=None, **kw):
    return dict({"paper_id": pid, "role": role, "dated": dated, "amount_usd": amount}, **kw)


ROW = {"part": "The grant", "what_the_papers_show": "The grant on file.", "source": "GAG-8302", "standing": "on file"}
SUPPORTED = "for the grants officer, every cost claimed is supported: the payment can be considered"


# ---------------------------------------------------------------- the reads
def test_a_claim_is_read_as_received_with_its_lines_and_papers_and_no_words_unless_asked(client):
    c = get(client, "/grant-claims/GCL-8501/file")
    assert c["agreement_id"] == "GAG-8302" and c["recipient_name"] == "Kiln Quarter Residents' Association"
    assert c["instalment"] == 2 and c["payment_claimed_usd"] == 5000.0 and c["stated_total_usd"] == 5000.0
    assert [x["papers"] for x in c["lines"]] == [["GCP-8501-2", "GCP-8501-4"], ["GCP-8501-3", "GCP-8501-4"]]
    assert c["papers"][0]["kind"] == "claim form" and all("text" not in p for p in c["papers"])
    assert "agreement" not in c and "earlier" not in c and c["drafts_on_file"] == {"check drafts": 0}
    assert c["received_on"] == "2026-11-24" and c["demo_data"] is True


def test_the_full_read_gives_every_paper_the_agreement_with_its_cost_sections_and_the_claims_paid_before(client):
    c = get(client, "/grant-claims/GCL-8508/file", params=FULL)
    assert all(p["text"] for p in c["papers"])
    assert c["papers"][0]["text"].count("Line ") >= 2 and "Total of the costs claimed: USD 2,380.00" in c["papers"][0]["text"]
    heads = [s["heading"] for s in c["agreement"]["sections"]]
    assert heads[-3:] == ["Eligible costs", "Costs the grant does not pay for", "Claims"]
    claims = c["agreement"]["sections"][-1]["text"]
    assert "USD 1,000.00" in claims and "in writing before it was bought" in claims
    assert [e["id"] for e in c["earlier"]] == ["GCE-8484"] and c["earlier"][0]["status"] == "paid"


def test_a_paper_an_agreement_and_the_claims_paid_before_are_read_alone(client):
    p = get(client, "/grant-claim-papers/GCP-8504-3")
    assert p["claim_id"] == "GCL-8504" and "Red wine, 12 bottles: USD 180.00" in p["text"]
    g = get(client, "/grant-agreements/GAG-8301/sections")
    assert {s["section_id"] for s in g["sections"]} >= {"GAS-8301-6", "GAS-8301-7", "GAS-8301-8"}
    assert "Alcohol, at an event or otherwise" in next(s["text"] for s in g["sections"] if s["section_id"] == "GAS-8301-7")
    e = get(client, "/grant-agreements/GAG-8303/claims")
    assert [x["id"] for x in e["items"]] == ["GCE-8483"]
    refs = [r["reference"] for x in e["items"][0]["lines"] for r in x["papers"]]
    assert "HTS-1176" in refs
    none = get(client, "/grant-agreements/GAG-8316/claims")
    assert none["items"] == [] and "no claim already paid" in none["sentence"]


def test_an_id_the_system_does_not_hold_answers_404_with_the_id_and_nothing_saved(client):
    for path in ("/grant-claims/GCL-8599/file", "/grant-claims/GCL-8599/drafts", "/grant-claim-papers/GCP-8501-9",
                 "/grant-claim-papers/GCL-8501", "/grant-agreements/GAG-9999/sections", "/grant-agreements/GAG-9999/claims"):
        r = client.get(f"/grants{path}", headers=H)
        ident = re.search(r"G[A-Z]{2}-\d{4}(-\d)?", path).group(0)
        assert r.status_code == 404 and ident in r.text, (path, r.text)
    r = client.post("/grants/grant-claims/GCL-8599/figures", headers=H, json={"lines": []})
    assert r.status_code == 404 and "GCL-8599" in r.text and "nothing was saved" in r.text


# ---------------------------------------------------------------- the figures
def test_figures_of_a_plain_claim_cover_every_line_and_the_schedule(client):
    f = figures(client, "GCL-8501", [
        {"line": 1, "papers": [paper("GCP-8501-2", "invoice", "31 October 2026", 2600, supplier="Ironbridge Nurseries",
                                     reference="IN-3412"),
                               paper("GCP-8501-4", "payment", "3 Nov 2026", 2600)]},
        {"line": 2, "papers": [paper("GCP-8501-3", "invoice", "10 November 2026", 2400),
                               paper("GCP-8501-4", "payment", "14 Nov 2026", 2400)]}])
    assert [(x["covered"], x["issues"]) for x in f["lines"]] == [(True, []), (True, [])]
    assert f["lines"][0]["paid_usd"] == 2600.0 and f["shared_papers"] == []
    assert f["payment"]["is_next"] is True and f["form"]["adds_up"] is True
    assert f["budget"]["within_allowance"] is True and "nothing was saved" in f["sentence"]


def test_a_paper_dated_before_the_agreement_and_outside_the_period_is_counted_in_days(client):
    f = figures(client, "GCL-8509", [{"line": 1, "papers": [paper("GCP-8509-2", "invoice", "29 May 2026", 640)]}])
    codes = [i["code"] for i in f["lines"][0]["issues"]]
    assert codes == ["before agreement", "outside claim period"]
    assert "15 days before the agreement began on 13 Jun 2026" in f["lines"][0]["issues"][0]["sentence"]
    assert f["lines"][1]["sentence"].endswith("no paper that shows a cost is tied to it.")


def test_a_paper_used_in_a_claim_paid_before_is_found_by_reference_or_by_supplier_date_and_amount(client):
    by_ref = figures(client, "GCL-8506", [{"line": 1, "papers": [paper("GCP-8506-2", "receipt", "2 August 2026", 960,
                                                                        reference="HTS-1176")]}])
    assert by_ref["lines"][0]["used_before"] == [{"paper_id": "GCP-8506-2", "earlier_claim_id": "GCE-8483",
                                                  "earlier_paper_ref": "GCE-8483-1", "matched_on": "the same reference"}]
    by_rest = figures(client, "GCL-8506", [{"line": 1, "papers": [paper("GCP-8506-2", "receipt", "2 August 2026", 960,
                                                                         supplier="Harbour Tool Supply")]}])
    assert by_rest["lines"][0]["used_before"][0]["matched_on"] == "the same supplier, date and amount"
    other = figures(client, "GCL-8506", [{"line": 1, "papers": [paper("GCP-8506-2", "receipt", "3 August 2026", 960,
                                                                       supplier="Harbour Tool Supply")]}])
    assert other["lines"][0]["used_before"] == []


def test_a_paper_on_two_lines_tax_a_quote_and_a_timesheet(client):
    f = figures(client, "GCL-8505", [{"line": n, "papers": [paper("GCP-8505-2", "invoice", "2 November 2026", 900)]}
                                     for n in (1, 2)])
    assert f["shared_papers"][0]["over_usd"] == 900.0 and f["shared_papers"][0]["lines"] == [1, 2]
    assert "paper on another line" in [i["code"] for i in f["lines"][0]["issues"]]
    f = figures(client, "GCL-8507", [{"line": 1, "papers": [paper("GCP-8507-2", "quote", "11 November 2026", 1250)]},
                                     {"line": 2, "papers": [paper("GCP-8507-3", "receipt", "7 November 2026", 1000,
                                                                  tax_usd=130.43)]}])
    assert f["lines"][0]["costs_usd"] == 0.0 and [i["code"] for i in f["lines"][0]["issues"]] == ["papers short"]
    assert (f["lines"][1]["tax_claimed_usd"], f["lines"][1]["before_tax_usd"]) == (130.43, 869.57)
    f = figures(client, "GCL-8502", [{"line": 1, "papers": [paper("GCP-8502-2", "timesheet", "19 November 2026", 1000,
                                                                  hours=[10, 10, 10, 10], total_hours=40, rate_usd=25)]}])
    sheet = f["lines"][0]["timesheets"][0]
    assert sheet["adds_up"] is True and sheet["sentence"].endswith("the amount it states.")


def test_an_approval_before_the_purchase_and_a_budget_line_beyond_the_allowance(client):
    f = figures(client, "GCL-8510", [{"line": 2, "papers": [paper("GCP-8510-3", "invoice", "21 October 2026", 1120),
                                                            paper("GCP-8510-4", "approval", "11 October 2026")]}])
    assert f["lines"][1]["approval"]["before_purchase"] is True and f["lines"][1]["issues"] == []
    late = figures(client, "GCL-8510", [{"line": 2, "papers": [paper("GCP-8510-3", "invoice", "21 October 2026", 1120),
                                                               paper("GCP-8510-4", "approval", "22 October 2026")]}])
    assert [i["code"] for i in late["lines"][1]["issues"]] == ["approval after purchase"]
    f = figures(client, "GCL-8508", [])
    tools = next(b for b in f["budget"]["lines"] if b["line"] == "tools and benches")
    assert (tools["earlier_usd"], tools["this_claim_usd"], tools["over_usd"]) == (3800.0, 1180.0, 480.0)
    assert f["budget"]["beyond_allowance_usd"] == 180.0 and f["budget"]["within_allowance"] is False


def test_a_claim_for_the_wrong_instalment_and_a_total_that_is_not_its_lines(client):
    f = figures(client, "GCL-8511", [])
    assert (f["payment"]["claimed_instalment"], f["payment"]["next_instalment"], f["payment"]["is_next"]) == (3, 2, False)
    assert f["form"]["adds_up"] is False and f["form"]["difference_usd"] == -100.0
    assert f["form"]["sentence"].endswith("USD 100.00 apart.")


def test_figures_refuse_a_line_or_paper_not_the_claims_an_unreadable_date_and_a_cost_with_no_amount(client):
    for lines, said in [
        ([{"line": 9, "papers": []}], "line 9 is not a line of GCL-8501"),
        ([{"line": 1, "papers": [paper("GCP-8502-2", "invoice", "1 November 2026", 10)]}], "GCP-8502-2 is not a paper of"),
        ([{"line": 1, "papers": [paper("GCP-8501-2", "invoice", "soon", 10)]}], "is not a date the system can read"),
        ([{"line": 1, "papers": [paper("GCP-8501-2", "invoice", "31 October 2026")]}], "is given as invoice with no amount"),
    ]:
        r = client.post("/grants/grant-claims/GCL-8501/figures", headers=H, json={"lines": lines})
        assert r.status_code == 422 and said in r.text and "Nothing was saved." in r.text, r.text
    r = client.post("/grants/grant-claims/GCL-8501/figures", headers=H,
                    json={"lines": [{"line": 1, "papers": [paper("GCP-8501-2", "bill", "31 October 2026", 10)]}]})
    assert r.status_code == 422


# ---------------------------------------------------------------- the drafts
def test_a_check_is_saved_as_a_draft_with_versions_and_the_claim_is_unchanged(client):
    before = get(client, "/grant-claims/GCL-8501/file", params=FULL)
    body = {"rows": [dict(ROW, quotes=[{"source": "GCP-8501-2", "words": "Invoice IN-3412, dated 31 October 2026, for "
                                                                         "USD 2,600.00."}])],
            "questions": [], "proposal": SUPPORTED, "summary": "Every line supported.", "drafted_by": "a tester"}
    first = post(client, "/grant-claims/GCL-8501/drafts", body)
    second = post(client, "/grant-claims/GCL-8501/drafts", dict(body, questions=["Send the invoice."]))
    assert first["applied"] is True and first["kind"] == "draft" and second["draft"]["version"] == 2
    assert "No payment is made, withheld or recovered" in first["message"]
    saved = get(client, "/grant-claims/GCL-8501/drafts")
    assert [x["version"] for x in saved["items"]] == [1, 2] and saved["items"][1]["questions"] == ["Send the invoice."]
    after = get(client, "/grant-claims/GCL-8501/file", params=FULL)
    assert after["drafts_on_file"] == {"check drafts": 2}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == \
        {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_save_refuses_a_quote_not_in_its_paper_an_id_not_held_and_a_word_off_the_lists(client):
    base = {"rows": [ROW], "proposal": SUPPORTED, "drafted_by": "a tester"}
    for rows, said in [
        ([dict(ROW, quotes=[{"source": "GCP-8501-2", "words": "Invoice IN-3412 for USD 2,600.00"}])],
         "the words given for GCP-8501-2 are not in it"),
        ([dict(ROW, quotes=[{"source": "GCP-8502-2", "words": "Timesheet"}])], "GCP-8502-2 is not a paper of GCL-8501"),
        ([dict(ROW, source="GCP-8501-2; GCE-8483-1")], "GCE-8483-1 is not held for GCL-8501"),
        ([dict(ROW, source="GAG-8301")], "GAG-8301 is not held for GCL-8501"),
    ]:
        r = client.post("/grants/grant-claims/GCL-8501/drafts", headers=H, json=dict(base, rows=rows))
        assert r.status_code == 422 and said in r.text and "Nothing was saved." in r.text, r.text
    for bad in (dict(base, rows=[dict(ROW, standing="fine")]), dict(base, proposal="pay it"), dict(base, rows=[])):
        assert client.post("/grants/grant-claims/GCL-8501/drafts", headers=H, json=bad).status_code == 422
    held = dict(base, rows=[dict(ROW, source="GCP-8501-2; GAS-8302-6; GCL-8501")])
    assert post(client, "/grant-claims/GCL-8501/drafts", held)["applied"] is True
    earlier = dict(base, rows=[dict(ROW, source="GCP-8506-2; GCE-8483-1")])
    assert post(client, "/grant-claims/GCL-8506/drafts", earlier)["applied"] is True
    assert client.post("/grants/grant-claims/GCL-8599/drafts", headers=H, json=base).status_code == 404


# ---------------------------------------------------------------- the arrival
def test_a_grant_claim_arrives_from_gcl_8570_in_turn_from_three_templates(client):
    made = [client.post("/admin/simulate/grant-claim", headers=H).json() for _ in range(3)]
    ids = [m["item_id"] for m in made]
    assert ids == ["GCL-8570", "GCL-8571", "GCL-8572"]
    for m in made:
        assert m["system"] == "grants" and m["message"].endswith("Check grant claim %s." % m["item_id"])
        c = get(client, f"/grant-claims/{m['item_id']}/file", params=FULL)
        assert c["received_on"] == "2026-11-30" and all(re.match(r"GCP-857\d-\d$", p["paper_id"]) for p in c["papers"])
    kinds = [get(client, f"/grant-claims/{i}/file")["agreement_id"] for i in ids]
    assert kinds == ["GAG-8302", "GAG-8316", "GAG-8315"]
    client.post("/admin/reset/grants", headers=H)
    assert client.get("/grants/grant-claims/GCL-8570/file", headers=H).status_code == 404


def test_a_paper_given_twice_for_one_line_counts_once(client):
    one = paper("GCP-8501-2", "invoice", "2026-10-31", 1300)
    once = figures(client, "GCL-8501", [{"line": 1, "papers": [one]}])["lines"][0]
    twice = figures(client, "GCL-8501", [{"line": 1, "papers": [one, dict(one)]}])["lines"][0]
    assert once == twice and twice["costs_usd"] == 1300 and twice["covered"] is False
    both = figures(client, "GCL-8501", [{"line": 1, "papers": [one, {**one, "role": "payment"}]}])["lines"][0]
    assert both["paid_usd"] == 1300 and both["costs_usd"] == 1300


def test_a_paper_given_in_two_roles_that_show_a_cost_is_one_cost(client):
    one = paper("GCP-8501-2", "invoice", "2026-10-31", 1300)
    once = figures(client, "GCL-8501", [{"line": 1, "papers": [one]}])["lines"][0]
    for role in ("receipt", "timesheet", "other"):
        both = figures(client, "GCL-8501", [{"line": 1, "papers": [one, {**one, "role": role, "tax_usd": 100}]}])["lines"][0]
        assert both["costs_usd"] == once["costs_usd"] == 1300 and both["covered"] is False and len(both["papers"]) == 1
        assert both["tax_claimed_usd"] == 100
        other_way = figures(client, "GCL-8501", [{"line": 1, "papers": [{**one, "role": role, "tax_usd": 100}, one]}])["lines"][0]
        assert (other_way["costs_usd"], other_way["tax_claimed_usd"], other_way["covered"]) == (1300, 100, False)
    parted = figures(client, "GCL-8501", [{"line": 1, "papers": [one]}, {"line": 1, "papers": [{**one, "role": "receipt"}]}])
    assert parted["lines"][0]["costs_usd"] == 1300
    for role in ("invoice", "receipt"):
        r = client.post("/grants/grant-claims/GCL-8501/figures", headers=H, json={"lines": [
            {"line": 1, "papers": [one, {**one, "role": role, "amount_usd": 1200}]}]})
        assert r.status_code == 422 and "GCP-8501-2 is given for line 1 with two amounts, USD 1,300.00 and USD 1,200.00" in r.text

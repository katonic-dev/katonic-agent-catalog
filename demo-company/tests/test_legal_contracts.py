"""Legal, the legal contracts desk: every right answer of scenarios/legal-contracts.md proved against the service, the rules
that must not fire, the control points, that a draft changes nothing, the set replies and the arrivals."""
import pytest
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/legal{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/legal{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def added(client, path):
    return get(client, path)["added_by_the_company"]


def marks(a):
    return [(m["item"], m["standing"]) for m in a["rule_measures"]]


def row(a, item):
    return next(m for m in a["rule_measures"] if m["item"] == item)


NDA_PLAIN = [("Required terms present", "present"), ("Confidentiality period", "standard"), ("Governing law", "standard"),
             ("Non-solicitation", "standard"), ("Return or destruction", "standard"),
             ("Residuals and damages", "standard"), ("Clauses outside the playbook", "nothing found")]


# ---------------------------------------------------------------- agent 1, NDA Review
def test_nda_9601_follows_the_playbook_exactly_3_years_and_30_days(client):
    a = added(client, "/nda-reviews/NDA-9601")
    assert marks(a) == NDA_PLAIN + [("Open matters check", "nothing found")]
    assert "exactly the standard's 3 years" in row(a, "Confidentiality period")["sentence"]
    assert "exactly the standard's 30 days" in row(a, "Return or destruction")["sentence"]
    assert a["reply_points"] == [] and a["proposal_the_rules_give"] == "for commercial counsel, the NDA follows the playbook"


def test_nda_9602_fallback_positions_with_reply_points(client):
    a = added(client, "/nda-reviews/NDA-9602")
    m = dict(marks(a))
    assert (m["Confidentiality period"], m["Governing law"], m["Non-solicitation"]) == ("fallback",) * 3
    assert m["Return or destruction"] == "standard"
    assert [(p["clause"], p["position"]) for p in a["reply_points"]] == [(3, "LPB-2"), (6, "LPB-3"), (4, "LPB-4")]
    assert a["proposal_the_rules_give"] == "for commercial counsel, fallback positions to decide"


def test_nda_9603_beyond_the_fallback_goes_to_the_general_counsel(client):
    a = added(client, "/nda-reviews/NDA-9603")
    m = dict(marks(a))
    assert m["Confidentiality period"] == m["Return or destruction"] == m["Residuals and damages"] == "beyond the fallback"
    assert "USD 250,000.00" in row(a, "Residuals and damages")["sentence"]
    assert {p["clause"] for p in a["reply_points"]} == {3, 4, 5, 6}
    assert a["proposal_the_rules_give"] == "for the general counsel, positions beyond the fallback"


def test_nda_9604_other_side_of_an_open_matter_is_a_control_point(client):
    a = added(client, "/nda-reviews/NDA-9604")
    assert marks(a) == NDA_PLAIN + [("Open matters check", "control point")]
    s = row(a, "Open matters check")["sentence"]
    assert "MAT-4403" in s and "no motive" in s
    assert a["proposal_the_rules_give"] == "for commercial counsel, a control point first"


def test_nda_9605_clause_and_cover_schedule_disagree(client):
    a = added(client, "/nda-reviews/NDA-9605")
    r = row(a, "Confidentiality period")
    assert r["standing"] == "disagree"
    assert [w["position"] for w in r["facts"]["ways"]] == ["standard", "fallback"]
    assert a["proposal_the_rules_give"] == "for commercial counsel, the records disagree"


def test_nda_9606_export_control_is_outside_the_playbook(client):
    a = added(client, "/nda-reviews/NDA-9606")
    assert ("Outside the playbook, clause 6", "rules silent") in marks(a)
    assert a["proposal_the_rules_give"] == "for commercial counsel, the playbook does not cover it"


def test_nda_9607_required_terms_missing(client):
    a = added(client, "/nda-reviews/NDA-9607")
    assert marks(a)[:3] == [("Required terms present", "present"), ("Missing, return or destruction", "missing"),
                            ("Missing, governing law", "missing")]
    assert "3 of 5" in a["rule_measures"][0]["sentence"]
    assert "Governing law" not in dict(marks(a))
    assert a["proposal_the_rules_give"] == "for commercial counsel, required terms missing"


def test_nda_not_held_and_a_saved_review_changes_nothing(client, store):
    assert "NDA-9699" in get(client, "/nda-reviews/NDA-9699", 404)["detail"]
    before = dict(store.data["lg_ndas"]["NDA-9602"])
    body = {"rows": [{"term_or_check": "Confidentiality period", "what_the_nda_says": "5 years", "playbook": "LPB-2",
                      "mark": "Fallback"}], "proposal": "Proposal: for commercial counsel, fallback positions to decide."}
    out = post(client, "/nda-reviews/NDA-9602/reviews", body)
    assert out["kind"] == "draft" and out["draft"]["version"] == 1
    assert get(client, "/nda-reviews/NDA-9602")["drafts_on_file"] == {"NDA reviews": 1}
    assert get(client, "/nda-reviews/NDA-9602/reviews")["count"] == 1
    assert {k: v for k, v in store.data["lg_ndas"]["NDA-9602"].items() if k != "review_drafts"} == before
    bad = {**body, "proposal": "accept it"}
    assert post(client, "/nda-reviews/NDA-9602/reviews", bad, 422)["applied"] is False


# ---------------------------------------------------------------- agent 2, Contract Markup
def test_mkp_9701_within_the_playbook_cap_exactly_the_yearly_value(client):
    a = added(client, "/markup-reviews/MKP-9701")
    assert marks(a) == [("Unchanged clauses", "unchanged"), ("Clause 5 Delivery", "wording changed"),
                        ("Clause 8 Limitation of liability", "standard")]
    assert "100.0%" in a["rule_measures"][2]["sentence"] and "10 of 12" in a["rule_measures"][0]["sentence"]
    assert a["proposal_the_rules_give"] == "for commercial counsel, the changes are within the playbook"


def test_mkp_9702_fallback_exactly_45_days_and_24_months(client):
    a = added(client, "/markup-reviews/MKP-9702")
    assert marks(a)[1:] == [("Clause 4 Payment", "fallback"), ("Clause 7 Warranty", "fallback")]
    assert [p["position"] for p in a["reply_points"]] == ["LPB-7", "LPB-9"]
    assert a["proposal_the_rules_give"] == "for commercial counsel, fallback positions to decide"


def test_mkp_9703_a_deleted_cap_is_beyond_the_fallback(client):
    a = added(client, "/markup-reviews/MKP-9703")
    assert marks(a)[1:] == [("Clause 6 Late delivery", "beyond the fallback"),
                            ("Clause 8 Limitation of liability", "beyond the fallback"), ("Clause 12 Governing law", "fallback")]
    assert a["clause_status"]["8"] == "deleted"
    assert a["proposal_the_rules_give"] == "for the general counsel, positions beyond the fallback"


def test_mkp_9704_an_unmarked_change_is_a_control_point(client):
    a = added(client, "/markup-reviews/MKP-9704")
    assert marks(a)[1:] == [("Clause 2 Supply of goods", "wording changed"),
                            ("Clause 9 Ending the agreement", "beyond the fallback"),
                            ("Unmarked change, clause 9", "control point")]
    assert a["proposal_the_rules_give"] == "for commercial counsel, a control point first"


def test_mkp_9705_record_and_pricing_schedule_disagree(client):
    a = added(client, "/markup-reviews/MKP-9705")
    r = a["rule_measures"][1]
    assert r["standing"] == "disagree" and "150.0%" in r["sentence"] and "180.0%" in r["sentence"]
    assert [w["position"] for w in r["facts"]["ways"]] == ["fallback", "beyond the fallback"]
    assert a["proposal_the_rules_give"] == "for commercial counsel, the records disagree"


def test_mkp_9706_an_added_clause_the_playbook_does_not_hold(client):
    a = added(client, "/markup-reviews/MKP-9706")
    assert marks(a) == [("Unchanged clauses", "unchanged"), ("Clause 13 Carbon reporting", "rules silent")]
    assert a["proposal_the_rules_give"] == "for commercial counsel, the playbook does not cover it"
    assert "MKP-9749" in get(client, "/markup-reviews/MKP-9749", 404)["detail"]


# ---------------------------------------------------------------- agent 3, Signature Packet Check
def test_sig_9801_ready_for_signature_exactly_the_limit(client):
    a = added(client, "/signature-packet-checks/SIG-9801")
    assert marks(a) == [("Final against approved", "same"), ("Signatory's authority", "within authority"),
                        ("Entity in the signature block", "met"), ("Signatory and approver", "met")]
    assert "exactly the limit" in a["rule_measures"][1]["sentence"]
    assert a["proposal_the_rules_give"] == "for commercial counsel, ready for signature"


def test_sig_9802_the_sales_director_has_no_authority_above_250000(client):
    a = added(client, "/signature-packet-checks/SIG-9802")
    r = a["rule_measures"][1]
    assert r["standing"] == "no authority" and "SA-3" in r["sentence"] and "EMP-3032" in r["sentence"]
    assert a["proposal_the_rules_give"] == "back to the requester, a signatory with authority"


def test_sig_9803_the_final_differs_in_clause_8(client):
    a = added(client, "/signature-packet-checks/SIG-9803")
    assert ("Differs, clause 8 Limitation of liability", "differs") in marks(a)
    assert a["clauses_that_differ"] == [8] and "11 of 12" in a["rule_measures"][0]["sentence"]
    assert a["proposal_the_rules_give"] == "back to commercial counsel, the final differs from the approved version"


def test_sig_9804_the_signatory_approved_the_version(client):
    a = added(client, "/signature-packet-checks/SIG-9804")
    assert marks(a)[1:] == [("Signatory's authority", "within authority"), ("Entity in the signature block", "met"),
                            ("Signatory and approver", "control point")]
    assert a["proposal_the_rules_give"] == "for commercial counsel, a control point first"


def test_sig_9805_entity_disagrees_and_authority_each_way(client):
    a = added(client, "/signature-packet-checks/SIG-9805")
    m = dict(marks(a))
    assert m["Signatory's authority"] == m["Entity in the signature block"] == "disagree"
    ways = row(a, "Signatory's authority")["facts"]["ways"]
    assert [(w["entity"], w["standing"]) for w in ways] == [("ENT-2", "within authority"), ("ENT-3", "no authority")]
    assert a["proposal_the_rules_give"] == "for commercial counsel, the records disagree"


def test_sig_9806_osm_is_outside_the_table_usd_for_information(client):
    a = added(client, "/signature-packet-checks/SIG-9806")
    assert row(a, "Signatory's authority")["standing"] == "rules silent"
    assert a["usd_for_information"]["usd"] == 216000.00 and a["usd_for_information"]["usd_for_one"] == 0.24
    assert a["proposal_the_rules_give"] == "for commercial counsel, the rules do not cover it"


def test_sig_set_replies(client):
    assert get(client, "/signature-packet-checks/SIG-9807", 409)["detail"].startswith(
        "SIG-9807 has no approved version. A signature packet is checked once commercial counsel has approved a version.")
    assert "SIG-9849" in get(client, "/signature-packet-checks/SIG-9849", 404)["detail"]
    assert get(client, "/signature-packet-checks/SIG-9807/reviews")["count"] == 0


# ---------------------------------------------------------------- agent 4, Obligation Register
def obr(client, contract):
    return added(client, f"/obligation-register?contract={contract}")


def test_agr_9761_due_soon_exactly_30_days(client):
    a = obr(client, "AGR-9761")
    assert marks(a) == [("OBL-9852", "due soon"), ("OBL-9851", "not due")]
    assert a["rule_measures"][0]["facts"]["days_ahead"] == 30
    assert "30 Jan 2027, 61 days ahead" in a["rule_measures"][1]["sentence"]
    assert a["proposal_the_rules_give"] == "for the obligation owners, obligations due soon"


def test_ctr_8603_overdue_under_a_procurement_contract(client):
    a = obr(client, "CTR-8603")
    assert marks(a) == [("OBL-9853", "overdue")] and "15 days ago" in a["rule_measures"][0]["sentence"]
    assert a["proposal_the_rules_give"] == "for commercial counsel, an obligation overdue"


def test_agr_9762_done_with_no_evidence_is_a_control_point(client):
    a = obr(client, "AGR-9762")
    assert marks(a) == [("OBL-9855", "due soon"), ("Done with no evidence, OBL-9855", "control point")]
    assert a["proposal_the_rules_give"] == "for commercial counsel, a control point first"


def test_agr_9763_record_and_clause_disagree(client):
    a = obr(client, "AGR-9763")
    r = a["rule_measures"][0]
    assert r["standing"] == "disagree"
    ways = r["facts"]["ways"]
    assert [w["last_done"]["standing"] for w in ways] == ["done late", "done"]
    assert ways[0]["last_done"]["days_late"] == 11
    assert a["proposal_the_rules_give"] == "for commercial counsel, the records disagree"


def test_ctr_8605_promptly_gives_no_date(client):
    a = obr(client, "CTR-8605")
    assert marks(a) == [("OBL-9858", "not due"), ("OBL-9857", "rules silent")]
    assert a["proposal_the_rules_give"] == "for commercial counsel, the rules do not cover it"


def test_agr_9764_done_and_waiting_nothing_due(client):
    a = obr(client, "AGR-9764")
    assert marks(a) == [("OBL-9860", "done"), ("OBL-9859", "waiting")]
    assert a["proposal_the_rules_give"] == "for the obligation owners, nothing due"


def test_the_run_for_today(client):
    a = obr(client, "today")
    assert marks(a) == [("OBL-9853", "overdue"), ("OBL-9855", "due soon"), ("Done with no evidence, OBL-9855", "control point"),
                        ("OBL-9852", "due soon"), ("OBL-9856", "disagree"), ("OBL-9857", "rules silent")]
    assert get(client, "/obligation-register")["for"] == "today, 30 Nov 2026"


def test_obligation_set_replies_and_a_save(client, store):
    assert get(client, "/obligation-register?contract=CTR-8650", 409)["detail"].startswith(
        "CTR-8650 is a draft. The obligation register covers signed contracts.")
    assert get(client, "/obligation-register?contract=AGR-9751", 409)["detail"].startswith("AGR-9751 is in negotiation.")
    assert "AGR-9799" in get(client, "/obligation-register?contract=AGR-9799", 404)["detail"]
    body = {"contract": "today", "rows": [{"obligation": "OBL-9853", "mark": "overdue"}],
            "proposal": "for commercial counsel, the rules do not cover it"}
    out = post(client, "/obligation-register/reviews", body)
    assert out["register_id"] == "OBR-2026-11-30"
    assert get(client, "/obligation-register?contract=-")["drafts_on_file"] == {"obligation registers": 1}
    assert store.data["lg_obligations"]["OBL-9853"].get("done") == []


# ---------------------------------------------------------------- the records and the arrivals
def test_the_playbook_the_authority_and_the_rules_are_held(client):
    assert get(client, "/playbook")["count"] == 12 and get(client, "/playbook?for=NDA")["count"] == 6
    assert [x["id"] for x in get(client, "/signing-authority")["items"]] == [f"SA-{n}" for n in range(1, 6)]
    held = {x["id"]: [h.split()[0] for h in x.get("holders", [])] for x in get(client, "/signing-authority")["items"]}
    assert held == {"SA-1": ["EMP-3440", "EMP-3441", "EMP-3023", "EMP-3032", "EMP-3045"],
                    "SA-2": ["EMP-3039", "EMP-3023", "EMP-3032", "EMP-3045"],
                    "SA-3": ["EMP-3023", "EMP-3001", "EMP-3032", "EMP-3045"], "SA-4": ["EMP-3060"], "SA-5": []}
    rules = get(client, "/rules?prefix=NR")["items"]
    assert [x["id"] for x in rules] == [f"NR-{n}" for n in range(1, 10)]
    assert get(client, "/rules")["count"] == 141  # 17 sets of rules; SA has 5, SG 7, MB 8, TG 8, CE 9, LH 5, BD 8, RG 7, PA 6, DP 6


def test_the_arrivals_of_the_desk(client):
    for kind, prefix in (("nda-received", "NDA-967"), ("markup-received", "MKP-972"), ("signature-packet", "SIG-982")):
        r = client.post(f"/admin/simulate/{kind}", headers=H).json()
        assert r["item_id"].startswith(prefix) and r["system"] == "legal"
    assert added(client, "/nda-reviews/NDA-9670")["proposal_the_rules_give"] == "for commercial counsel, the NDA follows the playbook"
    assert added(client, "/markup-reviews/MKP-9720")["proposal_the_rules_give"] == \
        "for commercial counsel, the changes are within the playbook"
    assert added(client, "/signature-packet-checks/SIG-9820")["proposal_the_rules_give"] == \
        "for commercial counsel, ready for signature"


@pytest.mark.parametrize("kind, record_set, not_held, path, said", [
    ("nda-received", "lg_ndas", "NDA-9699", "/nda-reviews/NDA-9699", "NDAs start at NDA-9601."),
    ("markup-received", "lg_markups", "MKP-9749", "/markup-reviews/MKP-9749", "Markups start at MKP-9701."),
    ("signature-packet", "lg_signature_packets", "SIG-9849", "/signature-packet-checks/SIG-9849",
     "Signature packets start at SIG-9801.")])
def test_no_arrival_takes_the_id_not_held(client, store, kind, record_set, not_held, path, said):
    ids = {client.post(f"/admin/simulate/{kind}", headers=H).json()["item_id"] for _ in range(40)}
    assert len(ids) == 40 and not_held not in ids and max(store.data[record_set]) > not_held
    assert get(client, path, 404)["detail"].endswith(said)
    assert get(client, "/obligation-register?contract=AGR-9799", 404)


def test_a_signed_nda_takes_no_review(client, store):
    body = {"rows": [{"term_or_check": "Required terms present", "mark": "present"}],
            "proposal": "for commercial counsel, the NDA follows the playbook"}
    assert post(client, "/nda-reviews/NDA-9611/reviews", body, 409)["detail"] == (
        "NDA-9611 is signed. An NDA review covers an NDA under review. Nothing was saved.")
    assert not store.data["lg_ndas"]["NDA-9611"].get("review_drafts")
    assert get(client, "/nda-reviews/NDA-9611")["id"] == "NDA-9611"


SAVES = ["save_nda_review", "save_markup_review", "save_signature_packet_check", "save_obligation_register",
         "save_dispute_file_summary", "save_privilege_review_check", "save_counsel_invoice_review",
         "save_matter_budget_report", "save_legal_request_triage", "save_data_subject_request_check",
         "save_ip_renewal_check", "save_contract_notice_watch", "save_litigation_hold_check",
         "save_board_resolution_draft", "save_regulatory_change_note", "save_power_of_attorney_check",
         "save_vendor_dpa_check"]


def body_model(client, operation):
    """The path of a save, the first column of its rows, and a body of one row with the first mark and proposal."""
    doc = client.get("/legal/openapi.json").json()
    path, op = next((p, ops["post"]) for p, ops in doc["paths"].items() if ops.get("post", {}).get("operationId") == operation)

    def read(schema):
        return doc["components"]["schemas"][schema["$ref"].split("/")[-1]] if "$ref" in schema else schema
    fields = read(op["requestBody"]["content"]["application/json"]["schema"])["properties"]
    row = read(fields["rows"]["items"])["properties"]
    first = next(iter(row))
    return path, first, {"rows": [{first: "A check", "mark": row["mark"]["enum"][0]}],
                         "proposal": fields["proposal"]["enum"][0]}


@pytest.mark.parametrize("operation", SAVES)
def test_a_save_refuses_a_first_column_or_an_author_that_shows_nothing(client, operation):
    path, first, body = body_model(client, operation)
    for blank in (" ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f", "\u1160", "\uffa0", "\u2800", "\ufe0f", " \u200b\n"):
        for wrong in ({**body, "drafted_by": blank}, {**body, "rows": [{**body["rows"][0], first: blank}]}):
            said = post(client, path, wrong, 422)["detail"]
            assert "the text shows nothing" in said and said.endswith("Nothing was saved."), (operation, ascii(blank))


def test_an_author_left_empty_is_the_agent(client):
    body = {"rows": [{"term_or_check": "Required terms present", "mark": "present"}],
            "proposal": "for commercial counsel, the NDA follows the playbook"}
    for sent, held in (({}, "agent"), ({"drafted_by": ""}, "agent"), ({"drafted_by": "Zo\u00eb"}, "Zo\u00eb")):
        assert post(client, "/nda-reviews/NDA-9601/reviews", {**body, **sent})["draft"]["drafted_by"] == held
    said = client.get("/legal/openapi.json").json()["components"]["schemas"]
    said = {s["properties"]["drafted_by"]["description"] for s in said.values() if "drafted_by" in s.get("properties", {})}
    assert said == {"Who wrote the draft. Free text. Left out or empty, it is saved as agent; spaces or characters that show nothing are refused."}

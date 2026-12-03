"""Procurement group 4, Supplier Insurance and Certificate Check: every right answer of scenarios/procurement-checks.md
proved against the service, the rules that must not fire, a save that is a draft and changes nothing, and the records the
cases sit on."""
from datetime import date

from company_demo.seed import build_all
from conftest import H, TODAY

P = "/procurement/certificate-checks"


def get(client, path, status=200):
    r = client.get(path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def marks(read):
    return [(m["item"], m["standing"]) for m in read["added_by_the_company"]["rule_measures"]]


def sentence(read, kind):
    return next(m["sentence"] for m in read["added_by_the_company"]["rule_measures"] if m["item"] == kind)


def test_the_rules_ce_are_listed_with_the_other_procurement_rules(client):
    rules = get(client, "/procurement/rules?prefix=CE")["items"]
    assert [r["id"] for r in rules] == ["CE-1", "CE-2", "CE-3", "CE-4", "CE-5"]
    assert "Exactly 60 days ahead is expiring; 61 days ahead is not." in rules[2]["text"]


def test_the_certificates_belong_to_five_vendors_of_the_register_none_in_the_risk_register():
    d = build_all(date.fromisoformat(TODAY))
    vendors = {c["vendor_id"] for c in d["pc_supplier_certificates"].values()}
    assert vendors == {"VEN-510", "VEN-538", "VEN-530", "VEN-529", "VEN-531"} and vendors <= set(d["rg_vendors"])
    assert not vendors & {r["vendor_id"] for r in d["pc_risk_entries"].values()}
    assert {v["vendor_id"] for v in d["pc_vendor_supply_kinds"].values()} == vendors


def test_in_date_and_61_days_ahead_is_valid(client):
    r = get(client, P + "/VEN-510")
    assert marks(r) == [("public liability insurance", "valid"), ("quality management certificate", "valid"),
                        ("tax registration certificate", "valid")]
    assert "valid until 30 Jan 2027, 61 days ahead, one day past the 60-day window, in date (CE-3)" in sentence(r, "quality management certificate")
    assert r["added_by_the_company"]["proposal_the_rules_give"] == "for the supplier onboarding officer, every certificate in date"
    assert r["supply_kind"] == "goods delivered" and r["drafts_on_file"] == {"certificate_checks": 0}


def test_expired_expiring_missing_and_cannot_tell(client):
    expired = get(client, P + "/VEN-538")
    assert "valid until 20 Nov 2026, expired 10 days ago (CE-2)" in sentence(expired, "public liability insurance")
    expiring = get(client, P + "/VEN-530")
    assert [s for _, s in marks(expiring)] == ["valid", "expiring", "valid", "expiring"]
    assert "29 Jan 2027, 60 days ahead, exactly the 60 days of the window, within the 60 days, expiring (CE-3)" in \
        sentence(expiring, "employer's liability insurance")
    missing = get(client, P + "/VEN-529")
    assert marks(missing)[-1] == ("health and safety certificate", "missing")
    unknown = get(client, P + "/VEN-531")
    assert marks(unknown)[1] == ("employer's liability insurance", "cannot tell")
    assert "CRT-8445 of the same kind, valid until an earlier date, is not read (CE-4)" in sentence(unknown, "tax registration certificate")
    assert [x["added_by_the_company"]["proposal_the_rules_give"] for x in (expired, expiring, missing, unknown)] == [
        "for the supplier onboarding officer, expired certificates to renew",
        "for the supplier onboarding officer, certificates expiring soon",
        "for the supplier onboarding officer, missing certificates to obtain",
        "for the supplier onboarding officer, the records cannot tell"]


def test_a_vendor_not_held_answers_404_and_one_with_no_supply_kind_409(client):
    assert get(client, P + "/VEN-599", 404)["detail"].startswith("No vendor with id VEN-599.")
    assert "No supply kind is recorded for VEN-501" in get(client, P + "/VEN-501", 409)["detail"]


def test_a_save_is_a_draft_kept_in_versions_and_changes_no_certificate(client):
    before = get(client, P + "/VEN-538")
    body = {"rows": [{"certificate": "public liability insurance", "what_the_records_show": "expired", "rule": "CE-2",
                      "mark": "Expired"}], "proposal": "for the supplier onboarding officer, expired certificates to renew",
            "summary": "s", "drafted_by": "test"}
    for n in (1, 2):
        saved = client.post(P + "/VEN-538", headers=H, json=body).json()
        assert saved["applied"] is True and saved["check_id"] == "SCC-VEN-538" and saved["draft"]["version"] == n
    listed = get(client, P + "?vendor_id=VEN-538")
    assert [x["version"] for x in listed["items"]] == [1, 2] and listed["items"][-1]["rows"][0]["mark"] == "expired"
    assert get(client, P)["count"] == 2 and get(client, P + "?vendor_id=VEN-510")["items"] == []
    after = get(client, P + "/VEN-538")
    assert after["certificates"] == before["certificates"] and after["drafts_on_file"] == {"certificate_checks": 2}


def test_a_save_with_a_mark_not_in_the_list_is_refused(client):
    row = {"certificate": "x", "what_the_records_show": "y", "mark": "fine"}
    assert client.post(P + "/VEN-510", headers=H, json={"rows": [row], "proposal": "for the supplier onboarding officer, every certificate in date"}).status_code == 422
    assert client.post(P + "/VEN-599", headers=H, json={"rows": [dict(row, mark="valid")], "proposal": "for the supplier onboarding officer, every certificate in date"}).status_code == 404
    assert get(client, P)["items"] == []


def test_the_days_move_with_the_company_date(client):
    later = build_all(date(2027, 8, 17))
    assert later["pc_supplier_certificates"]["CRT-8411"]["valid_until"] == "2027-08-07"

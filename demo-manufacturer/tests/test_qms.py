"""The QMS: every right answer of scenarios/qms*.md proved against the service, the refusals, the limits and the arrivals."""
from datetime import date

import pytest

from conftest import H, client_on


def get(client, path, status=200):
    r = client.get(f"/qms{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/qms{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def worked(client, path):
    return get(client, path)["added_by_the_company"]


def marks(client, path):
    return {r["item"]: r["standing"] for r in worked(client, path)["check_rows"]}


# ---------------------------------------------------------------- Quality Non-Conformance Review

def ncr(client, nid):
    return marks(client, f"/non-conformances/{nid}/check")


def test_measurements_outside_with_a_rework_instruction_and_an_earlier_report(client):
    m = ncr(client, "NCR-8101")
    assert [m[f"measurement INS-8101-{n}"] for n in (1, 2, 3)] == ["outside", "outside", "within"]
    assert m["rework instruction"] == "on file" and m["earlier non-conformances"] == "counted"
    w = worked(client, "/non-conformances/NCR-8101/check")
    earlier = next(r for r in w["check_rows"] if r["item"] == "earlier non-conformances")
    assert earlier["facts"] == {"count": 1, "ids": ["NCR-8112", "NCR-8111"]}
    assert "NCR-8112, raised 29 Jul 2026, 121 days before: not counted" in earlier["sentence"]
    assert w["proposal_the_rules_give"] == "for the quality engineer, disposition to decide, rework instruction on file"


def test_each_proposal_and_the_limits(client):
    def proposal(nid):
        return worked(client, f"/non-conformances/{nid}/check")["proposal_the_rules_give"]
    assert proposal("NCR-8102") == "for the quality engineer, a critical characteristic: the review board decides"
    assert ncr(client, "NCR-8102")["rework instruction"] == "none on file"  # RWI-8403 is a draft
    assert proposal("NCR-8103") == "for the quality engineer, containment to record first"
    assert ncr(client, "NCR-8103")["containment"] == "missing"
    assert proposal("NCR-8104") == "for the quality engineer, no measurement outside the specification"
    edge = worked(client, "/non-conformances/NCR-8104/check")["check_rows"][0]
    assert edge["standing"] == "within" and "exactly on the limit, which is within" in edge["sentence"]
    assert proposal("NCR-8105") == "for the quality engineer, cannot tell from the records"
    assert ncr(client, "NCR-8105")["measurement INS-8105-1"] == "cannot tell"


def test_rules_specifications_and_a_report_not_held(client):
    assert [x["id"] for x in get(client, "/nc-rules")["items"]] == [f"NC-{n}" for n in range(1, 9)]
    assert get(client, "/specifications?item_id=ITM-2201")["count"] == 4
    assert get(client, "/non-conformances?status=closed")["count"] == 10
    assert get(client, "/non-conformances/NCR-8199/check", 404)["detail"] == (
        "No non-conformance report with id NCR-8199. The QMS holds no non-conformance report with that id. Nothing else "
        "was looked up and nothing was saved.")


def test_a_review_is_a_draft_that_sets_no_disposition(client):
    body = {"rows": [{"point": "containment", "what_the_records_show": "No containment is recorded on the report.",
                      "mark": "missing"}], "proposal": "for the quality engineer, containment to record first"}
    saved = post(client, "/non-conformances/NCR-8103/reviews", body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert get(client, "/non-conformances/NCR-8103")["status"] == "open"
    assert get(client, "/non-conformances/NCR-8103/reviews")["count"] == 1
    post(client, "/non-conformances/NCR-8103/reviews", {**body, "proposal": "scrap the lot"}, 422)


def test_a_report_that_arrives(client):
    made = client.post("/admin/simulate/non-conformance-raised", headers=H).json()
    assert made["item_id"] == "NCR-8170" and "NCR-8170" in made["message"]
    assert worked(client, "/non-conformances/NCR-8170/check")["proposal_the_rules_give"] == (
        "for the quality engineer, disposition to decide, rework instruction on file")


# ---------------------------------------------------------------- Supplier Corrective Action Follow-Up

def follow(client, sid):
    return worked(client, f"/suppliers/{sid}/check")


def test_each_supplier_and_its_requests(client):
    assert {r["item"]: r["standing"] for r in follow(client, "SUP-3101")["check_rows"]} == {
        "SCA-8501": "closed", "SCA-8502": "awaiting response"}  # SCA-8512, closed 120 days before, is not listed
    over = follow(client, "SUP-3102")["check_rows"][0]
    assert over["standing"] == "overdue" and over["facts"]["working_days_overdue"] == 4
    assert {r["item"]: r["standing"] for r in follow(client, "SUP-3103")["check_rows"]}["SCA-8505"] == "answered not verified"
    assert follow(client, "SUP-3104")["check_rows"][0]["standing"] == "cannot tell"
    due_today = next(r for r in follow(client, "SUP-3105")["check_rows"] if r["item"] == "SCA-8511")
    assert due_today["standing"] == "awaiting response" and "not yet overdue" in due_today["sentence"]
    assert [follow(client, s)["proposal_the_rules_give"] for s in ("SUP-3101", "SUP-3102", "SUP-3103", "SUP-3104", "SUP-3105")] == [
        "for the supplier quality engineer, nothing to follow up", "for the supplier quality engineer, chase the overdue responses",
        "for the supplier quality engineer, verify the answered requests",
        "for the supplier quality engineer, cannot tell: due dates missing",
        "for the supplier quality engineer, chase the overdue responses"]
    assert follow(client, "SUP-3106")["check_rows"] == []


def test_a_supplier_not_held_and_a_follow_up_that_sends_nothing(client):
    assert get(client, "/suppliers/SUP-3199/check", 404)["detail"].startswith("No supplier file with id SUP-3199.")
    assert [x["id"] for x in get(client, "/sc-rules")["items"]] == [f"SC-{n}" for n in range(1, 7)]
    before = get(client, "/corrective-actions")
    saved = post(client, "/suppliers/SUP-3102/follow-ups", {"rows": [{"point": "SCA-8503", "what_the_records_show": "overdue",
                                                                      "mark": "overdue"}],
                                                            "proposal": "for the supplier quality engineer, chase the overdue responses"})
    assert saved["draft"]["version"] == 1 and get(client, "/corrective-actions") == before


# ---------------------------------------------------------------- Warranty Claim Assessment

def claim(client, cid):
    return worked(client, f"/warranty-claims/{cid}/check")


def test_each_claim_and_its_proposal(client):
    assert [claim(client, c)["proposal_the_rules_give"] for c in ("WCL-9101", "WCL-9102", "WCL-9103", "WCL-9104", "WCL-9105")] == [
        "for the warranty administrator, in warranty, nothing else to look at", "for the warranty administrator, out of warranty",
        "for the warranty administrator, claim made late",
        "for the warranty administrator, in warranty, with a non-conformance on the build",
        "for the warranty administrator, cannot tell: commissioning not recorded"]
    assert marks(client, "/warranty-claims/WCL-9104/check") == {
        "warranty": "in warranty", "claim": "in time", "commissioning": "recorded", "non-conformances": "linked"}


def test_the_limits_of_the_warranty_and_the_claim(client):
    assert claim(client, "WCL-9104")["check_rows"][0]["facts"]["warranty_end"] == "2026-11-18"  # failed that day
    out = claim(client, "WCL-9102")["check_rows"][0]
    assert out["standing"] == "out of warranty" and out["facts"]["warranty_end"] == "2026-11-25"
    exact = claim(client, "WCL-9101")["check_rows"][1]
    assert exact["facts"]["days"] == 30 and exact["standing"] == "in time"
    assert claim(client, "WCL-9103")["check_rows"][1]["facts"]["days"] == 36
    assert claim(client, "WCL-9104")["check_rows"][3]["facts"]["ids"] == ["NCR-8112"]


def test_a_claim_not_held_and_an_assessment_that_decides_nothing(client):
    assert [x["id"] for x in get(client, "/wc-rules")["items"]] == [f"WC-{n}" for n in range(1, 6)]
    assert get(client, "/units")["count"] == 5
    assert get(client, "/warranty-claims/WCL-9199/check", 404)["detail"].startswith("No warranty claim with id WCL-9199.")
    body = {"rows": [{"point": "warranty", "what_the_records_show": "Ran to 25 Nov 2026.", "mark": "out of warranty"}],
            "proposal": "for the warranty administrator, out of warranty"}
    saved = post(client, "/warranty-claims/WCL-9102/assessments", body)
    assert saved["draft"]["version"] == 1 and get(client, "/warranty-claims/WCL-9102")["status"] == "open"
    post(client, "/warranty-claims/WCL-9102/assessments", {**body, "proposal": "reject the claim"}, 422)


def test_a_claim_that_arrives(client):
    made = client.post("/admin/simulate/warranty-claim-received", headers=H).json()
    assert made["item_id"] == "WCL-9170" and "WCL-9170" in made["message"]
    assert claim(client, "WCL-9170")["proposal_the_rules_give"] == "for the warranty administrator, in warranty, nothing else to look at"


# ---------------------------------------------------------------- Plant Procedures Q&A
def found(client, words):
    return [x["id"] for x in client.get("/qms/procedures", headers=H, params={"q": words}).json()["items"]]


def test_the_procedures_are_twenty_sections_searched_by_any_word(client):
    every = get(client, "/procedures")
    assert [x["id"] for x in every["items"]] == [f"PP-{n}" for n in range(1, 21)]
    assert found(client, "near miss") == ["PP-7", "PP-8"]
    assert found(client, "ear defenders") == ["PP-3"]
    assert found(client, "boots") == ["PP-3"]
    assert found(client, "permit") == ["PP-9"]
    assert found(client, "stop unsafe") == ["PP-4"]
    assert found(client, "batch") == ["PP-13"]
    assert found(client, "overtime pay") == ["PP-20"]


def test_what_the_procedures_say_and_where_they_are_silent_or_disagree(client):
    assert "14:00 to 22:00" in get(client, "/procedures/PP-2")["text"]
    assert "85 dB" in get(client, "/procedures/pp-3")["text"]
    assert "within 24 hours" in get(client, "/procedures/PP-7")["text"]
    assert "before the end of the shift in which it happened" in get(client, "/procedures/PP-8")["text"]
    assert found(client, "overtime") == [] and found(client, "hearing") == []
    r = client.get("/qms/procedures", headers=H, params={"q": "hearing"}).json()
    assert r["sentence"] == "Looked for: any of the words hearing. No section of the plant procedures matches."


def test_a_section_not_held(client):
    assert get(client, "/procedures/PP-40", 404)["detail"] == (
        "No procedure section with id PP-40. The plant procedures hold sections PP-1 to PP-20 only.")


# ---------------------------------------------------------------- Records that name what is not held, and other dates

def test_a_report_naming_a_specification_not_held_is_answered(client):
    w = worked(client, "/non-conformances/NCR-7831/check")
    assert {r["item"]: r["standing"] for r in w["check_rows"]} == {
        "measurement INS-7831-1": "cannot tell", "class": "cannot tell", "quantity": "recorded", "containment": "recorded",
        "rework instruction": "cannot tell", "earlier non-conformances": "cannot tell"}
    assert all("The QMS holds no specification SPC-8299" in r["sentence"] for r in w["check_rows"]
               if r["standing"] == "cannot tell")
    assert w["proposal_the_rules_give"] == "for the quality engineer, cannot tell from the records"
    assert "specification SPC-8299, which the QMS does not hold" in w["headline"] and w["specification"] is None


def test_no_corrective_action_request_comes_before_the_report_it_names(client):
    reports = {x["id"]: x for x in get(client, "/non-conformances")["items"]}
    for x in get(client, "/corrective-actions")["items"]:
        assert not x["ncr_id"] or reports[x["ncr_id"]]["raised_on"] <= x["raised_on"], x["id"]


@pytest.mark.parametrize("day", ["2028-03-05", "2028-03-06", "2028-03-12", "2028-02-29", "2027-06-15"])
def test_the_last_day_of_a_warranty_holds_on_other_dates(day):
    # the two years hold a 29 February; on 5 and 12 March 2028 it would be the warranty's last day itself
    with client_on(day) as c:
        out = claim(c, "WCL-9102")["check_rows"][0]
        assert out["standing"] == "out of warranty"
        gap = date.fromisoformat(out["facts"]["failed_on"]) - date.fromisoformat(out["facts"]["warranty_end"])
        assert gap.days == 1
        last = claim(c, "WCL-9104")["check_rows"][0]
        assert last["standing"] == "in warranty" and last["facts"]["failed_on"] == last["facts"]["warranty_end"]


def test_a_draft_of_spaces_is_refused_and_a_blank_author_is_the_agent(client):
    row = {"point": "containment", "what_the_records_show": "No containment is recorded on the report.", "mark": "missing"}
    body = {"rows": [row], "proposal": "for the quality engineer, containment to record first", "drafted_by": "  "}
    for field in ("point", "what_the_records_show"):
        post(client, "/non-conformances/NCR-8103/reviews", {**body, "rows": [{**row, field: " "}]}, 422)
    assert get(client, "/non-conformances/NCR-8103/reviews")["count"] == 0
    assert post(client, "/non-conformances/NCR-8103/reviews", body)["draft"]["drafted_by"] == "agent"
    named = post(client, "/non-conformances/NCR-8103/reviews", {**body, "drafted_by": " Halvard Penn "})
    assert named["draft"]["drafted_by"] == "Halvard Penn"

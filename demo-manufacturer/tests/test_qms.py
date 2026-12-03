"""The QMS: every right answer of scenarios/qms*.md proved against the service, the refusals, the limits and the arrivals."""
from conftest import H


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
    assert get(client, "/specifications?item_id=ITM-2201")["count"] == 2
    assert get(client, "/non-conformances?status=closed")["count"] == 3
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

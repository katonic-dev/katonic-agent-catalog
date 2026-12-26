"""The changes of the catalogue and property systems that rest on a rule, and a valid call of each. change_tables.py says what each
table holds and joins them for the tests of the whole service."""

from conftest import H

OPERATIONS = {"catalogue": {"record_listing_correction": "change"},
              "property": {"record_site_decision": "change", "issue_break_notice": "change"}}
CALLS = {
    "record_listing_correction": ("post", "/catalogue/listings/PC-6603/corrections",
                                  {"attribute": "net_quantity", "new_value": "350 ml", "draft_version": 1,
                                   "corrected_by": "I. Editor"}),
    "record_site_decision": ("post", "/property/site-proposals/SPR-4102/decision",
                             {"decision": "go_forward", "site_id": "CAN-4103", "draft_version": 1,
                              "findings_checked": [{"finding_number": 1, "what_was_found": "The enclosure takes no sales floor.",
                                                    "meets_the_rule": True}],
                              "decided_by": "N. Chair", "meeting_date": "2026-11-23"}),
    "issue_break_notice": ("post", "/property/leases/LS-2002/break-notice",
                           {"break_date": "2029-03-01", "delivery": "recorded_post", "draft_version": 1,
                            "approved_by": "O. Property"}),
}
PEOPLE = {"corrected_by", "decided_by", "approved_by"}
WORDS = {"new_value"}
DECIMALS = []
WHOLE = [("record_listing_correction", "draft_version"), ("record_site_decision", "draft_version"),
         ("record_site_decision", "findings_checked", 0, "finding_number"), ("issue_break_notice", "draft_version")]


def save(client, path, body):
    r = client.post(path, headers=H, json=body)
    assert r.status_code == 200, (path, r.text[:400])
    return r.json()["draft"]


def save_check(client, sku, attribute, **finding):
    """Save a data check with one finding, as the data check agent does, from what the service serves."""
    says = client.get(f"/catalogue/listings/{sku}", headers=H).json()["attributes"][attribute]
    right = client.get(f"/catalogue/specifications/{sku}", headers=H).json()[attribute]
    return save(client, "/catalogue/data-checks", {"findings": [
        {"sku": sku, "attribute": attribute, "kind": "does_not_match" if says else "missing", "listing_value": says,
         "specification_value": right, **finding}]})


def save_assessment(client, proposal_id, findings=(), **standings):
    """Save an assessment with the standing the measures give each site, unless standings gives another. findings is a list
    of (site, rule, kind of document, finding)."""
    p = client.get(f"/property/site-proposals/{proposal_id}", headers=H, params={"with_sites": "true"}).json()
    measured = client.get(f"/property/site-proposals/{proposal_id}/measures", headers=H).json()["sites"]
    docs = {(s["site_id"], doc["kind"]): doc for s in p["sites"] for doc in s["documents"]}
    rows = []
    for m in measured:
        i = m["site_id"]
        standing = ("breaks the rules" if m["rules_broken"] else "records missing" if m["rules_not_measured"]
                    else "to check" if any(f[0] == i for f in findings) else "meets the rules")
        rows.append({"site_id": i, "standing": standings.get(i.replace("-", "_"), standing),
                     "score": (m["score"] or {}).get("total")})
    return save(client, f"/property/site-proposals/{proposal_id}/assessment", {
        "sites": rows, "proposal": "check_first" if findings else "none_meets_rules", "assessment_text": "The assessment.",
        "findings": [{"site_id": i, "rule": rule, "mark": "bears on a rule", "finding": words, "evidence": [
            {"document_id": docs[i, kind]["document_id"], "quote": docs[i, kind]["paragraphs"][2 if kind == "letter" else 1]["text"]}]}
            for i, rule, kind, words in findings]})


def save_summary(client, lease_id, options=None):
    """Save a summary with the break options of the lease, unless others are given. The last day for the notice is read from
    get_lease, as the lease summary agent does."""
    x = client.get(f"/property/leases/{lease_id}", headers=H).json()
    if options is None:
        options = break_options(x)
    return save(client, f"/property/leases/{lease_id}/summary", {
        "term": {"start_date": x["term_start"], "end_date": x["term_end"], "clause": "2.1"},
        "rent": {"annual_rent": x["annual_rent"], "clause": "3.1"}, "break_options": options,
        "repair_duties": [{"party": "tenant", "duty": "what the lease says", "clause": "5.1"}]})


def break_options(lease) -> list:
    """The break options of a lease, from the dates and the clauses that get_lease gives."""
    rows = lease["added_by_the_company"]["key_dates"]
    last = next((r for r in rows if r["worked_out"]), None)
    if last is None:
        return []
    day = next(r for r in rows if r["what"].startswith("Break date"))
    who = next(k for k, v in {"either": "either party", "tenant": "the tenant", "landlord": "the landlord"}.items() if v in day["what"])
    (y, m), (yy, mm) = [map(int, r["date"].split("-")[:2]) for r in (last, day)]
    return [{"break_date": day["date"], "who_may_break": who, "notice_months": (yy - y) * 12 + mm - m, "notice_by": last["date"],
             "clause": day["clauses"][0]}]


LETTER = "The letter says the net sales area will be 255 square metres."


def first(client):
    """Save or change what the calls of this file rest on."""
    save_check(client, "PC-6603", "net_quantity")
    save_assessment(client, "SPR-4102", [("CAN-4103", "SL-4", "letter", LETTER)])
    save_summary(client, "LS-2002")

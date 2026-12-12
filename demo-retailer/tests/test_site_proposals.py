"""The new store site proposals of the property system: the proposals, the candidate sites with their documents, the site
rules, the measures of each site against each rule, and the save of a site assessment as a draft."""
from datetime import date

from conftest import H, TODAY
from retailer.seed_sites import build_sites_data

DATA = build_sites_data(date.fromisoformat(TODAY))


def get(client, path, **params):
    r = client.get(path, headers=H, params=params)
    assert r.status_code == 200, r.text
    return r.json()


def body(**change):
    b = {"findings": [], "instructions": [], "proposal": "put_forward", "proposal_site": "CAN-4101",
         "sites": [{"site_id": "CAN-4101", "standing": "meets the rules", "score": 73, "strength": "A.", "concern": "B."},
                   {"site_id": "CAN-4102", "standing": "breaks the rules", "score": 59, "strength": "C.", "concern": "D."}],
         "assessment_text": "CAN-4101 meets every site rule.", "summary": "CAN-4101 goes forward."}
    b.update(change)
    return b


def test_seven_proposals_fifteen_sites_and_seven_rules():
    assert sorted(DATA["site_proposals"]) == ["SPR-%d" % n for n in range(4101, 4108)]
    assert sorted(DATA["candidate_sites"]) == ["CAN-%d" % n for n in range(4101, 4116)]
    assert [r["rule"] for r in DATA["site_rules"]["rules"]] == ["SL-%d" % n for n in range(1, 8)]
    assert DATA["site_rules"]["version"] == "1.0"
    for pid, p in DATA["site_proposals"].items():
        for sid in p["site_ids"]:
            assert DATA["candidate_sites"][sid]["proposal_id"] == pid
    docs = [doc["document_id"] for s in DATA["candidate_sites"].values() for doc in s["documents"]]
    assert sorted(docs) == ["SDC-%d" % n for n in range(4101, 4132)]


def test_a_proposal_with_and_without_its_sites(client):
    plain = get(client, "/property/site-proposals/SPR-4102")
    assert plain["site_ids"] == ["CAN-4103", "CAN-4104"] and set(plain["sites"][0]) == {"site_id", "unit", "street", "town"}
    assert plain["assessments"] == [] and plain["retailer_date"] == TODAY
    whole = get(client, "/property/site-proposals/SPR-4102", with_sites="true")
    assert whole["sites"][0]["documents"][1]["document_id"] == "SDC-4106"
    assert get(client, "/property/candidate-sites/CAN-4103")["recorded"]["sales_floor_sqm"] == 310


def test_unknown_ids_are_refused_with_404(client):
    for path in ("/property/site-proposals/SPR-4199", "/property/site-proposals/SPR-4199/measures",
                 "/property/candidate-sites/CAN-4199"):
        r = client.get(path, headers=H)
        assert r.status_code == 404 and path.split("/")[3] in r.json()["detail"]


def test_the_measures_are_those_of_scenarios(client):
    want = {"CAN-4101": (73, []), "CAN-4102": (59, ["SL-2"]), "CAN-4103": (57, []), "CAN-4104": (44, ["SL-5"]),
            "CAN-4105": (86, []), "CAN-4106": (47, []), "CAN-4107": (57, []), "CAN-4108": (60, ["SL-1"]),
            "CAN-4109": (81, []), "CAN-4110": (56, []), "CAN-4111": (52, ["SL-6"]), "CAN-4112": (72, ["SL-3"]),
            "CAN-4113": (53, []), "CAN-4114": (None, []), "CAN-4115": (62, ["SL-1"])}
    got = {}
    for pid in DATA["site_proposals"]:
        m = get(client, "/property/site-proposals/%s/measures" % pid)
        assert m["proposal_id"] == pid and m["rules_version"] == "1.0"
        for s in m["sites"]:
            got[s["site_id"]] = ((s["score"] or {}).get("total"), s["rules_broken"])
            assert len(s["measures"]) == 7
    assert got == want
    out = [s for s in get(client, "/property/site-proposals/SPR-4107/measures")["sites"] if s["site_id"] == "CAN-4114"][0]
    assert out["rules_not_measured"] == ["SL-1", "SL-3", "SL-6"]


def test_the_answers_quote_their_documents():
    for a in DATA["site_answers"].values():
        for q in a["findings"] + a["instructions"]:
            doc = [x for s in DATA["candidate_sites"].values() for x in s["documents"] if x["document_id"] == q["document_id"]][0]
            assert q["quote"] in " ".join(p["text"] for p in doc["paragraphs"])


def test_a_saved_assessment_is_a_draft_with_versions(client):
    first = client.post("/property/site-proposals/SPR-4101/assessment", headers=H, json=body()).json()
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    assert first["status"] == "open"
    second = client.post("/property/site-proposals/SPR-4101/assessment", headers=H, json=body()).json()
    assert second["draft"]["version"] == 2
    assert len(get(client, "/property/site-proposals/SPR-4101")["assessments"]) == 2


def test_a_wrong_assessment_is_refused_with_422_and_a_sentence(client):
    cases = {
        "CAN-4105 is not a candidate site of SPR-4101": body(sites=body()["sites"] + [
            {"site_id": "CAN-4105", "standing": "meets the rules", "score": 86, "strength": "A.", "concern": "B."}]),
        "CAN-4102 has no row in sites": body(sites=body()["sites"][:1]),
        "CAN-4101 is given twice in sites": body(sites=body()["sites"] + body()["sites"][:1]),
        "quotes SDC-4103, which is not a document of that site": body(findings=[
            {"site_id": "CAN-4101", "rule": "SL-2", "mark": "bears on a rule",
             "evidence": [{"document_id": "SDC-4103", "quote": "Parking"}], "finding": "F."}]),
        "proposal_site CAN-4109 is not a candidate site": body(proposal_site="CAN-4109"),
    }
    for words, wrong in cases.items():
        r = client.post("/property/site-proposals/SPR-4101/assessment", headers=H, json=wrong)
        assert r.status_code == 422 and words in r.json()["detail"], (words, r.text[:300])
    assert client.post("/property/site-proposals/SPR-4101/assessment", headers=H,
                       json=body(proposal="offer_made")).status_code == 422
    assert get(client, "/property/site-proposals/SPR-4101")["assessments"] == []

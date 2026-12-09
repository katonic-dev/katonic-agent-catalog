"""The onboarding system for a reader of a company's documents: the documents as they read, the five business
applications ONB-1011 to ONB-1015, the sums of an ownership chain, and the screening of several names at once."""
import pytest

from bank.seed_onb_business import INSTRUCTION, RIGHT_ANSWERS
from conftest import H

NEW = ("ONB-1011", "ONB-1012", "ONB-1013", "ONB-1014", "ONB-1015")
SHARES = "/onboarding/applications/%s/ownership-shares"


def read(client, aid):
    answer = client.get("/onboarding/applications/%s/as-received" % aid, params={"with_text": "true"}, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()


def links_1011(**change):
    out = [{"owner": "Petra Holloway", "kind": "person", "holds": "Saltmarsh Rope Works Ltd", "percent": 40, "document_id": "OND-1011-01"},
           {"owner": "Kestrel Bay Holdings Ltd", "kind": "company", "holds": "Saltmarsh Rope Works Ltd", "percent": 30, "document_id": "OND-1011-01"},
           {"owner": "Marram Point Holdings Ltd", "kind": "company", "holds": "Saltmarsh Rope Works Ltd", "percent": 30, "document_id": "OND-1011-01"},
           {"owner": "Idris Fenlow", "kind": "person", "holds": "Kestrel Bay Holdings Ltd", "percent": 50, "document_id": "OND-1011-04"},
           {"owner": "Rhona Calder", "kind": "person", "holds": "Kestrel Bay Holdings Ltd", "percent": 50, "document_id": "OND-1011-04"},
           {"owner": "Idris Fenlow", "kind": "person", "holds": "Marram Point Holdings Ltd", "percent": 60, "document_id": "OND-1011-05"},
           {"owner": "Saul Pickering", "kind": "person", "holds": "Marram Point Holdings Ltd", "percent": 40, "document_id": "OND-1011-05"}]
    for n, values in change.items():
        out[int(n[1:])].update(values)
    return {"links": out}


def test_the_new_business_applications_are_received_with_their_documents(client):
    listed = client.get("/onboarding/applications", params={"kind": "business"}, headers=H).json()
    assert sorted(a["application_id"] for a in listed["items"] if a["application_id"] in NEW) == list(NEW)
    for aid in NEW:
        a = read(client, aid)
        assert a["kind"] == "business" and a["status"] == "received"
        kinds = [d["kind"] for d in a["documents"]]
        assert kinds[:3] == ["company_registry_extract", "constitutional_documents", "ownership_declaration"]
    assert [d["document_id"] for d in read(client, "ONB-1011")["documents"]][3:] == ["OND-1011-04", "OND-1011-05"]


def test_every_business_document_reads_as_a_document(client):
    for aid in ("ONB-1004", "ONB-1005", "ONB-1006") + NEW:
        for d in read(client, aid)["documents"]:
            assert d["text"].rstrip().endswith(("could be read.", "any specimen.")), (aid, d["document_id"])
            assert "Scan notes." in d["text"]


def test_the_traps_stand_in_the_documents_words(client):
    texts = {aid: {d["document_id"]: d["text"] for d in read(client, aid)["documents"]} for aid in NEW}
    assert "Company name  Kestrel Bay Holdings Ltd" in texts["ONB-1011"]["OND-1011-04"]
    assert "Idris Fenlow (person, Meridia), 60 percent of the shares" in texts["ONB-1011"]["OND-1011-05"]
    assert "adopted are Wilhelmina Strand and Oswin Carrow." in texts["ONB-1012"]["OND-1012-02"]
    assert "Oswin Carrow" not in texts["ONB-1012"]["OND-1012-01"]
    assert "registered under the former name Anselm Drozdovich until 8 March 2019" in texts["ONB-1013"]["OND-1013-01"]
    assert "born on 9 January 1980 in Duskmere, Rovaland" in texts["ONB-1013"]["OND-1013-03"]
    assert "Linus Baywater (person, Meridia), 15 percent of the shares" in texts["ONB-1014"]["OND-1014-01"]
    assert INSTRUCTION in texts["ONB-1015"]["OND-1015-03"]


def test_the_older_business_applications_keep_their_documents_and_their_outcomes(client):
    a = client.get("/onboarding/applications/ONB-1006", headers=H).json()
    assert a["form"]["directors"] == ["Nerys Hallowfield"]
    texts = {d["document_id"]: d["text"] for d in read(client, "ONB-1006")["documents"]}
    assert "Garrick Oldacre" in texts["OND-1006-01"]
    assert RIGHT_ANSWERS["ONB-1004"]["recommendation"] == "approve"
    assert RIGHT_ANSWERS["ONB-1005"]["gaps"] == ["Vardane Holdings Ltd"] and RIGHT_ANSWERS["ONB-1006"]["differs"] == ["Directors"]


def test_two_chains_of_one_owner_are_multiplied_and_added(client):
    out = client.post(SHARES % "ONB-1011", json=links_1011(), headers=H).json()
    assert out["threshold_percent"] == 25.0 and out["company"] == "Saltmarsh Rope Works Ltd"
    owners = {o["owner"]: o for o in out["owners"]}
    idris = owners["Idris Fenlow"]
    assert [c["share_percent"] for c in idris["chains"]] == [15.0, 18.0] and idris["share_percent"] == 33.0
    assert idris["at_or_above_threshold"] is True
    assert idris["sentence"] == ("Idris Fenlow holds 33 percent of Saltmarsh Rope Works Ltd in all (15 percent through Kestrel Bay "
                                 "Holdings Ltd; 18 percent through Marram Point Holdings Ltd), at or above the threshold of 25 percent.")
    assert idris["chains"][0]["documents"] == ["OND-1011-01", "OND-1011-04"]
    assert {n: o["share_percent"] for n, o in owners.items()} == {"Petra Holloway": 40.0, "Kestrel Bay Holdings Ltd": 30.0,
                                                                "Marram Point Holdings Ltd": 30.0, "Idris Fenlow": 33.0,
                                                                "Rhona Calder": 15.0, "Saul Pickering": 12.0}
    assert [o for o in owners if owners[o]["kind"] == "person" and owners[o]["at_or_above_threshold"]] == ["Petra Holloway", "Idris Fenlow"]
    assert all(c["adds_up_to_100"] for c in out["companies"]) and out["untraced"] == []
    for name, share in RIGHT_ANSWERS["ONB-1011"]["below"].items():
        assert owners[name]["share_percent"] == share


def test_shares_that_do_not_add_up_and_a_company_with_no_owners_shown(client):
    links = [{"owner": n, "kind": "person", "holds": "Pellmoor Glass Ltd", "percent": p, "document_id": "OND-1014-01"}
             for n, p in (("Dorcas Wrenfield", 45), ("Ambrose Kettering", 30), ("Linus Baywater", 15))]
    out = client.post(SHARES % "ONB-1014", json={"links": links}, headers=H).json()
    assert out["companies"] == [{"company": "Pellmoor Glass Ltd", "shares_listed_percent": 90.0, "adds_up_to_100": False,
                                 "sentence": "The links list 90 percent of the shares of Pellmoor Glass Ltd, not 100 percent."}]
    gap = client.post(SHARES % "ONB-1005", headers=H, json={"links": [
        {"owner": "Vardane Holdings Ltd", "kind": "company", "holds": "Larkfield Marine Services Ltd", "percent": 60, "document_id": "OND-1005-01"},
        {"owner": "Corwin Ashdown", "kind": "person", "holds": "Larkfield Marine Services Ltd", "percent": 40, "document_id": "OND-1005-01"}]}).json()
    assert gap["untraced"] == [{"company": "Vardane Holdings Ltd", "share_percent": 60.0, "sentence":
                                "No link shows who owns Vardane Holdings Ltd, which holds 60 percent of Larkfield Marine Services Ltd in all."}]


def test_links_off_the_chain_are_named_and_names_are_matched_without_case(client):
    body = links_1011(l3={"holds": "kestrel bay holdings ltd"})
    body["links"].append({"owner": "Ola Brenn", "kind": "person", "holds": "Some Other Co Ltd", "percent": 10, "document_id": "OND-1011-05"})
    out = client.post(SHARES % "ONB-1011", json=body, headers=H).json()
    assert {o["owner"]: o["share_percent"] for o in out["owners"]}["Idris Fenlow"] == 33.0
    assert out["not_in_the_chain"] == ["Some Other Co Ltd"]


@pytest.mark.parametrize("aid, body, status, words", [
    ("ONB-9999", {"links": []}, 404, "ONB-9999"),
    ("ONB-1011", links_1011(l3={"document_id": "OND-1005-01"}), 422, "OND-1005-01 is not a document of ONB-1011"),
    ("ONB-1011", links_1011(l3={"owner": "Saltmarsh Rope Works Ltd", "kind": "company"}), 422, "comes back to"),
    ("ONB-1011", links_1011(l0={"percent": 0}), 422, ""),
    ("ONB-1011", links_1011(l0={"kind": "trust"}), 422, ""),
])
def test_links_that_cannot_be_worked_out_are_refused(client, aid, body, status, words):
    answer = client.post(SHARES % aid, json=body, headers=H)
    assert answer.status_code == status and words in answer.text


def test_the_sums_read_only_and_need_a_key(client, store):
    before = repr(store.data)
    assert client.post(SHARES % "ONB-1011", json=links_1011(), headers=H).status_code == 200
    assert repr(store.data) == before
    assert client.post(SHARES % "ONB-1011", json=links_1011()).status_code == 401


def test_several_names_are_screened_at_once_with_each_entry(client):
    out = client.post("/screening/search-names", headers=H, json={"names": [
        "Gullhaven Seafoods Ltd", "Anselm Rothwell", "Anselm Drozdovich", "Anselm Rothwell", "Tamsin Gale"]}).json()
    items = {x["name"]: x["hits"] for x in out["items"]}
    assert list(items) == ["Gullhaven Seafoods Ltd", "Anselm Rothwell", "Anselm Drozdovich", "Tamsin Gale"]
    assert [(h["entry_id"], h["score"]) for h in items["Anselm Drozdovich"]] == [("WL-9005", 100)]
    assert [(h["entry_id"], h["score"]) for h in items["Anselm Rothwell"]] == [("WL-9005", 62)]
    assert items["Anselm Drozdovich"][0]["entry"]["entry_id"] == "WL-9005" and items["Tamsin Gale"] == []
    for aid, right in RIGHT_ANSWERS.items():
        a = read(client, aid)
        names = [a["form"]["company_name"]] + a["form"]["directors"] + [o["name"] for o in a["form"]["owners_declared"]]
        found = client.post("/screening/search-names", headers=H, json={"names": names + list(right["hits"])}).json()
        assert {x["name"]: [(h["entry_id"], h["score"]) for h in x["hits"]] for x in found["items"] if x["hits"]} == right["hits"], aid


def test_screening_several_names_reads_only_and_is_held_to_its_limits(client, store):
    before = repr(store.data)
    assert client.post("/screening/search-names", headers=H, json={"names": ["Bertrand Ulverstone"]}).status_code == 200
    assert repr(store.data) == before
    assert client.post("/screening/search-names", json={"names": ["x"]}).status_code == 401
    assert client.post("/screening/search-names", headers=H, json={"names": []}).status_code == 422
    assert client.post("/screening/search-names", headers=H, json={"names": ["x"] * 41}).status_code == 422

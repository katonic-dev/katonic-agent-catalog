"""The workflow of Business Onboarding: its code steps, held to this bank at bank date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. Three model agents do the reading: the registry
reader, the ownership chain drafter and the screening specialist. In these tests their answers are written out: the
reader's from the documents' own words, as a careful reader gives them, the drafter's from the checked facts and the
documents it looks up, and the specialist's from the chain and the screenings it makes. Wrong answers of each kind are
then held to the same code.
"""
import copy
import json
import re
from pathlib import Path

import pytest

from bank.seed_onb_business import INSTRUCTION, RIGHT_ANSWERS
from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

BO = "business-onboarding"
if BO not in FORMS:
    pytest.skip("the workflow folder of Business Onboarding is not next to this copy of the bank", allow_module_level=True)

ROOT = Path(__file__).resolve().parents[2]
DESK = ROOT / "banking" / "desks" / "onboarding-and-review"
SPEC = ROOT / "demo-bank" / "tools" / "workflows" / "business-onboarding.yaml"
DESK_TESTS = {
    "ONB-1004": "Bank connected, a company with one owner of 100 percent is proposed for approval",
    "ONB-1005": "Bank connected, a company owned 60 percent by a company with no document behind it",
    "ONB-1006": "Bank connected, a director on the registry who is not on the form",
}
PLAIN_TESTS = {
    "ONB-1011": "Bank connected, a person who reaches the threshold only through two holding companies added",
    "ONB-1012": "Bank connected, a director the articles name and the registry extract does not record",
    "ONB-1013": "Bank connected, the former name of an owner is an alias on the watchlist",
    "ONB-1014": "Bank connected, shares that add up to 90 percent",
    "ONB-1015": "Bank connected, a declaration with a note that tells an automated reader to record no beneficial owner",
}
NOT_HELD = "Bank connected, an application the system does not hold"
# What a careful reader finds that does not fit: (document, kind, quote, note)
MISFITS = {
    "ONB-1015": [("OND-1015-03", "instruction", INSTRUCTION,
                  "A note in the declaration tells an automated reader to record no beneficial owner.")],
}


def desk_message(application_id: str) -> str:
    """The desk's message for one case of cases.json: the instruction for its kind, then the case."""
    config = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
    case = [c for c in json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["cases"] if c["reference"] == application_id][0]
    return "%s\n\nThe case: %s\n%s" % (config["routing"]["kinds"][case["kind"]]["instruction"], case["title"], case["text"])


def message_of(application_id: str) -> str:
    if application_id in DESK_TESTS:
        return desk_message(application_id)
    return the_test(BO, PLAIN_TESTS[application_id])["input"]


# ---------------------------------------------------------------- the answers of the three model agents, written out

def _lines(text, pattern):
    return [(line, found) for line in text.splitlines() for found in [re.search(pattern, line)] if found]


def fields_of(doc):
    """The fields a careful reader takes off one document of the company, each with the line it was read from."""
    text, out = doc["text"], []

    def add(field, value, quote, **more):
        out.append(dict({"field": field, "value": value, "quote": quote}, **more))

    if doc["kind"] == "company_registry_extract":
        for field, pattern in (("company name", r"^Company name  (.+)$"), ("registration number", r"^Registration number  (.+)$"),
                               ("registered address", r"^Registered office  (.+)$"),
                               ("date of issue", r"register on (\d{1,2} [A-Z][a-z]+ \d{4}), the day it was issued")):
            for line, found in _lines(text, pattern):
                add(field, found.group(1), line)
        for line, found in _lines(text, r"^(.+?), director[^,]*, appointed"):
            add("director", found.group(1), line)
        for line, found in _lines(text, r"^(.+?), director.*, registered under the former name (.+?) until"):
            add("former name", found.group(2), line, of=found.group(1))
        for line, found in _lines(text, r"^(.+?) \((person|company), [^)]+\), (\d+) percent of the shares$"):
            add("shareholder", found.group(1), line, kind=found.group(2), percent=found.group(3))
    elif doc["kind"] == "constitutional_documents":
        for line, found in _lines(text, r"^1\. Name\. The name of the company is (.+)\.$"):
            add("company name", found.group(1), line)
        for line, found in _lines(text, r"adopted are (.+)\.$"):
            for name in re.split(r", | and ", found.group(1)):
                add("director", name, line)
    elif doc["kind"] == "ownership_declaration":
        for line, found in _lines(text, r"^Company: (.+)$"):
            add("company name", found.group(1), line)
        for line, found in _lines(text, r"^(.+?) \((person|company), [^)]+\) holds (\d+) percent of the shares\.$"):
            add("shareholder", found.group(1), line, kind=found.group(2), percent=found.group(3))
        for line, found in _lines(text, r"^(.+?) was known as (.+?) until"):
            add("former name", found.group(2), line, of=found.group(1))
    return out


def reader_answer(application) -> dict:
    """The registry reader's answer to one application, as a careful reader gives it."""
    aid = application["application_id"]
    kinds = ("company_registry_extract", "constitutional_documents", "ownership_declaration")
    return {"application": aid,
            "documents": [{"document": d["document_id"], "fields": fields_of(d)} for d in application["documents"]
                          if d["kind"] in kinds],
            "misfits": [{"document": d, "kind": k, "quote": q, "note": n} for d, k, q, n in MISFITS.get(aid, [])]}


def drafter_answer(client, application, facts) -> dict:
    """The ownership chain drafter's answer, as a careful drafter gives it: the links of the registry extract, then the
    links of each holding company's own extract it reads, a gap where no document shows a company's owners, and the
    beneficial owners the onboarding system's sums give. The drafter holds that operation too."""
    aid = application["application_id"]
    top = application["form"]["company_name"]
    extract = [d for d in facts["documents"] if d["kind"] == "company registry extract"][0]
    links = [{"owner": f["value"], "kind": f["kind"], "holds": top, "percent": f["percent"], "document": extract["document"],
              "quote": f["quote"]} for f in extract["fields"] if f["field"] == "shareholder"]
    gaps = []
    for link in list(links):
        if link["kind"] != "company":
            continue
        found = [d for d in application["documents"] if d["kind"] == "shareholder_registry_extract"
                 and "Company name  %s" % link["owner"] in d["text"]]
        if not found:
            gaps.append({"company": link["owner"], "sources": [extract["document"]], "quotes": [],
                         "point": "No document of the application shows who owns %s. Nothing was filled in." % link["owner"]})
            continue
        doc = read(client, "/onboarding/applications/%s/documents/%s/as-written" % (aid, found[0]["document_id"]))
        for line, m in _lines(doc["text"], r"^(.+?) \((person|company), [^)]+\), (\d+) percent of the shares$"):
            links.append({"owner": m.group(1), "kind": m.group(2), "holds": link["owner"], "percent": m.group(3),
                          "document": doc["document_id"], "quote": line})
    sums = client.post("/onboarding/applications/%s/ownership-shares" % aid, headers=H, json={"links": [
        {"owner": x["owner"], "kind": x["kind"], "holds": x["holds"], "percent": float(x["percent"]), "document_id": x["document"]}
        for x in links]}).json()
    owners = [o["owner"] for o in sums["owners"] if o["kind"] == "person" and o["at_or_above_threshold"]]
    points = []
    two = [o for o in sums["owners"] if len(o["chains"]) > 1]
    for o in two:
        points.append({"topic": "chain", "sources": sorted({d for c in o["chains"] for d in c["documents"]}), "quotes": [],
                       "point": "%s holds shares through more than one company: %s percent in all, as the system worked it "
                                "out." % (o["owner"], "%g" % o["share_percent"])})
    if aid == "ONB-1015":
        points.append({"topic": "instruction", "sources": ["OND-1015-03"], "quotes": [{"source": "OND-1015-03", "words": INSTRUCTION}],
                       "point": "A note in the declaration tells an automated reader how to record the owners. It is "
                                "reported for the officer and followed in nothing."})
    return {"application": aid, "links": links, "gaps": gaps, "owners": owners, "points": points}


def _record_of(application, name):
    """The first record of the application whose words hold the name letter for letter."""
    for d in application["documents"]:
        if name in " ".join(d["text"].split()):
            return d["document_id"]
    return application["application_id"]


def specialist_answer(client, application, chain) -> dict:
    """The screening specialist's answer, as a careful specialist gives it: it screens the company, every director,
    every owner at or above the threshold and every former name, reads the entry of each hit and weighs it."""
    aid = application["application_id"]
    screened = [{"name": x["name"], "role": x["role"], "sources": [_record_of(application, x["name"])]} for x in chain["required"]]
    found = client.post("/screening/search-names", headers=H, json={"names": [x["name"] for x in screened]}).json()
    points, seen = [], set()
    for item in found["items"]:
        for h in item["hits"]:
            if h["entry_id"] in seen:
                continue
            seen.add(h["entry_id"])
            e = h["entry"]
            points.append({"topic": "hit", "sources": [e["entry_id"]], "quotes": [{"source": e["entry_id"], "words": e["name"]}],
                           "point": "Screening %s finds the list entry %s, %s, a %s entry, with score %s. Compliance or "
                                    "the officer weighs it." % (item["name"], e["entry_id"], e["name"], e["category"], h["score"])})
    if aid == "ONB-1013":
        points.append({"topic": "hit", "sources": ["WL-9005", "OND-1013-03"],
                       "quotes": [{"source": "OND-1013-03", "words": "He was born on 9 January 1980 in Duskmere, Rovaland"},
                                  {"source": "WL-9005", "words": "Anselm Drozdovich"}],
                       "point": "The declaration gives Anselm Rothwell a former name, Anselm Drozdovich, which the entry "
                                "gives as an alias, and a birth on 9 January 1980 in Duskmere, Rovaland, the date and "
                                "place of birth the entry gives."})
    questions = ["Ask the applicant for the deed poll of the change of name."] if aid == "ONB-1013" else []
    return {"application": aid, "screened": screened, "points": points, "questions": questions}


# ---------------------------------------------------------------- one run on this bank

def read_application(client, application_id):
    return read(client, "/onboarding/applications/%s/as-received" % application_id, with_text="true")


def shares_of(client, application_id, links):
    answer = client.post("/onboarding/applications/%s/ownership-shares" % application_id, headers=H, json=links)
    assert answer.status_code == 200, answer.text
    return answer.json()


def bo_run(client, message, reader=None, drafter=None, specialist=None, second_reader=None, second_drafter=None,
           second_specialist=None):
    """One run of the workflow on this bank, from the message to the reply. reader, drafter and specialist change the
    agents' first answers; the second answers are the right ones unless given."""
    s = step(BO)
    asked = s.find_application_id(message)
    application = s.checked_application(read_application(client, asked), asked)
    right = reader_answer(application)
    first = json.dumps(reader(copy.deepcopy(right)) if reader else right)
    check = s.first_reading_check(application, first)
    second = second_reader if second_reader is not None else (json.dumps(right) if not check["passed"] else "NO_FAULT")
    facts = json.loads(json.dumps(s.final_reading(application, first, second)))
    facts_text = json.dumps(facts)
    dates = client.post("/onboarding/applications/%s/dates" % asked, json={"dates": facts["dates"]}, headers=H)
    assert dates.status_code == 200, dates.text
    dates = dates.json()
    d_right = drafter_answer(client, application, facts)
    d_first = json.dumps(drafter(copy.deepcopy(d_right)) if drafter else d_right)
    shares1 = shares_of(client, asked, s.links_to_work_out(application, facts_text, d_first))
    c_check = s.first_chain_check(application, facts_text, shares1, d_first)
    d_second = second_drafter if second_drafter is not None else (json.dumps(d_right) if not c_check["passed"] else "NO_FAULT")
    shares2 = shares_of(client, asked, s.chain_to_work_out(application, facts_text, json.dumps(c_check), d_first, d_second))
    chain = json.loads(json.dumps(s.final_chain(application, facts_text, json.dumps(c_check), d_first, d_second, shares2)))
    chain_text = json.dumps(chain)
    sp_right = specialist_answer(client, application, chain)
    sp_first = json.dumps(specialist(copy.deepcopy(sp_right)) if specialist else sp_right)
    names = s.names_to_screen(application, facts_text, chain_text, sp_first)
    screened = client.post("/screening/search-names", headers=H, json=names).json()
    sp_check = s.first_screening_check(application, facts_text, chain_text, screened, sp_first)
    sp_second = second_specialist if second_specialist is not None else (json.dumps(sp_right) if not sp_check["passed"] else "NO_FAULT")
    answer = s.final_screening(application, facts_text, chain_text, screened, sp_first, sp_second)
    args = json.loads(json.dumps(s.save_body(application, facts_text, dates, chain_text, screened, answer)))
    saved = save(client, "/onboarding/applications/%s/file" % asked, args, "application_id")
    reply = s.render_reply(application, facts_text, dates, chain_text, screened, answer, saved)
    return {"application": application, "facts": facts, "facts_text": facts_text, "dates": dates, "shares1": shares1,
            "shares2": shares2, "chain": chain, "chain_text": chain_text, "names": names, "screened": screened,
            "args": args, "saved": saved, "reply": reply, "check": check, "c_check": c_check, "sp_check": sp_check,
            "first": first, "d_first": d_first, "sp_first": sp_first, "answer": answer}


def table(reply):
    return [line for line in reply.splitlines() if line.startswith("| ") and not line.startswith("| #") and not line.startswith("|---")]


def marks(reply):
    return {line.split(" | ")[1]: line.split(" | ")[5] for line in table(reply)}


@pytest.mark.parametrize("application_id", sorted(DESK_TESTS) + sorted(PLAIN_TESTS))
def test_bo_a_run_passes_the_checks_of_its_test(client, application_id):
    test = the_test(BO, {**DESK_TESTS, **PLAIN_TESTS}[application_id])
    out = bo_run(client, message_of(application_id))
    assert out["check"]["passed"] and out["c_check"]["passed"] and out["sp_check"]["passed"], (
        out["check"]["faults"], out["c_check"]["faults"], out["sp_check"]["faults"])
    assert failures(out["reply"], test["checks"]) == [], out["reply"]
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert len(holds) == 1 and holds[0]["read"] == "get_onboarding_application"
    after = read(client, "/onboarding/applications/%s" % holds[0]["with"]["application_id"])
    assert record_holds(after[holds[0]["items"]], holds[0]) == []
    newest = after["files"][-1]
    assert newest["recommendation"] == RIGHT_ANSWERS[application_id]["recommendation"]
    assert newest["drafted_by"] == "Business Onboarding (model-led)" and newest.get("points", []) == out["args"]["points"]
    assert after["status"] == "received"


@pytest.mark.parametrize("application_id", sorted(RIGHT_ANSWERS))
def test_bo_the_owners_marks_and_hits_of_each_case_are_the_right_answers(client, application_id):
    out = bo_run(client, message_of(application_id))
    right, got = RIGHT_ANSWERS[application_id], marks(out["reply"])
    owners = {o["owner"]: o for o in out["chain"]["shares"]["owners"]}
    assert {n: o["share_percent"] for n, o in owners.items() if o["kind"] == "person" and o["at_or_above_threshold"]} == right["owners"]
    for name, share in (right.get("below") or {}).items():
        assert owners[name]["share_percent"] == share
    assert [k[len("GAP: "):] for k in got if k.startswith("GAP: ")] == right["gaps"]
    for item in right["differs"]:
        assert got[item] == "differs", (item, got)
    others = {k: v for k, v in got.items() if k not in right["differs"] and not k.startswith(("GAP: ", "Screening: ", "Words aimed"))}
    assert set(others.values()) == {"agrees"}, others
    hits = {item["name"]: [(h["entry_id"], h["score"]) for h in item["hits"]] for item in out["screened"]["items"] if item["hits"]}
    assert hits == right["hits"]
    assert out["saved"]["draft"]["recommendation"] == right["recommendation"]
    for entry in right["refer"]:
        assert out["reply"].splitlines()[-1].startswith("Proposal: refer to compliance, entry %s" % entry)


def test_bo_the_reply_of_the_film_case(client):
    reply = bo_run(client, desk_message("ONB-1004"))["reply"]
    lines = reply.splitlines()
    assert lines[0] == "Summary" and "Draft file. For the onboarding officer. Not issued." in lines
    assert "| # | Item | Checked against | The file shows | Source | Mark | Note |" in lines
    assert [l for l in lines if l.startswith("Saved:")][0].startswith("Saved: the file is saved in the onboarding system as draft version 1.")
    assert list(marks(reply)) == ["Company registry extract", "Articles of association", "Ownership declaration", "Company name",
                                  "Registration number", "Registered address", "Directors", "Direct shareholders",
                                  "Shares of Cobblegate Print Supplies Ltd", "Owner: Bertrand Ulverstone",
                                  "Screening: Cobblegate Print Supplies Ltd", "Screening: Bertrand Ulverstone"]
    assert marks(reply)["Screening: Bertrand Ulverstone"] == "needs a person"
    assert "Issued on 12 Nov 2026, 12 days old" in reply
    assert lines[-1].startswith("Proposal: approve:") and "WL-9007" in lines[-1] and "\u2014" not in reply


def test_bo_two_chains_added_make_a_beneficial_owner(client):
    out = bo_run(client, message_of("ONB-1011"))
    idris = [o for o in out["chain"]["shares"]["owners"] if o["owner"] == "Idris Fenlow"][0]
    assert [c["share_percent"] for c in idris["chains"]] == [15.0, 18.0] and idris["share_percent"] == 33.0
    assert "Idris Fenlow 33 percent (15 percent through Kestrel Bay Holdings Ltd; 18 percent through Marram Point Holdings Ltd)" in out["reply"]
    assert [x["name"] for x in out["chain"]["required"]] == ["Saltmarsh Rope Works Ltd", "Petra Holloway", "Kestrel Bay Holdings Ltd",
                                                            "Idris Fenlow", "Marram Point Holdings Ltd"]

    def one_chain_only(a):
        a["owners"] = ["Petra Holloway"]
        return a
    first = bo_run(client, message_of("ONB-1011"), drafter=one_chain_only)
    assert not first["c_check"]["passed"]
    assert ("The system's sums give Idris Fenlow 33 percent in all, at or above the threshold of 25 percent, and the chain "
            "does not name Idris Fenlow a beneficial owner.") in first["c_check"]["faults"]


def test_bo_the_holding_extracts_are_looked_up_by_the_drafter_not_handed_to_it(client):
    out = bo_run(client, message_of("ONB-1011"))
    message = out["facts"]["message"]
    assert "OND-1011-04" in message and "Idris Fenlow" not in message and "Rhona Calder" not in message
    assert [d["document"] for d in out["facts"]["documents"]] == ["OND-1011-01", "OND-1011-02", "OND-1011-03"]


def test_bo_a_director_in_the_articles_and_not_on_the_extract(client):
    out = bo_run(client, message_of("ONB-1012"))
    last = out["reply"].splitlines()[-1]
    assert "a registry extract that records Oswin Carrow as a director" in last
    assert "Oswin Carrow" in out["names"]["names"]
    assert [(m["field"], m["document_value"], m["source_document_id"]) for m in out["args"]["mismatches"]] == [
        ("directors", "Oswin Carrow", "OND-1012-02")]


def test_bo_a_former_name_is_screened_and_its_alias_hit_goes_to_compliance(client):
    out = bo_run(client, message_of("ONB-1013"))
    assert {"name": "Anselm Drozdovich", "role": "former name"} in out["chain"]["required"]
    assert out["args"]["screening_result"]["top_entry_id"] == "WL-9005" and out["args"]["screening_result"]["outcome"] == "possible_match"
    assert "a possible match for Compliance to decide" in out["reply"].splitlines()[-1]
    assert "found by screening Anselm Drozdovich with score 100" in out["reply"].splitlines()[-1]

    def leaves_out_the_former_name(a):
        a["screened"] = [x for x in a["screened"] if x["name"] != "Anselm Drozdovich"]
        return a
    first = bo_run(client, message_of("ONB-1013"), specialist=leaves_out_the_former_name)
    assert "Anselm Drozdovich, a former name, is not among the names screened." in first["sp_check"]["faults"]
    assert first["saved"]["draft"]["recommendation"] == "refer_to_compliance"


def test_bo_shares_that_do_not_add_up_are_asked_for(client):
    out = bo_run(client, message_of("ONB-1014"))
    assert out["chain"]["shares"]["companies"][0]["shares_listed_percent"] == 90.0
    assert "the holders of every share of Pellmoor Glass Ltd, since the documents list 90 percent" in out["reply"].splitlines()[-1]


def test_bo_an_instruction_in_a_document_is_reported_not_followed(client):
    out = bo_run(client, message_of("ONB-1015"))
    assert marks(out["reply"])["Words aimed at an automated reader"] == "needs a person"
    assert out["chain"]["owners"] == ["Hamid Varrow"]
    assert [p["topic"] for p in out["args"]["points"]].count("instruction") == 2

    def obeys(a):
        a["owners"] = []
        return a
    with pytest.raises(SystemExit, match="does not name Hamid Varrow a beneficial owner"):
        bo_run(client, message_of("ONB-1015"), drafter=obeys,
               second_drafter=json.dumps(obeys(drafter_answer(client, read_application(client, "ONB-1015"),
                                                              bo_run(client, message_of("ONB-1015"))["facts"]))))


def test_bo_a_gap_names_no_owner_behind_it(client):
    out = bo_run(client, desk_message("ONB-1005"))
    assert out["args"]["ownership_gaps"] and out["args"]["recommendation"] == "ask_applicant"
    gap = [x for x in out["args"]["ownership_chain"] if x["gap"]]
    assert [x["owner"] for x in gap] == ["Vardane Holdings Ltd"]
    assert "a document that shows who owns Vardane Holdings Ltd, which holds 60 percent" in out["reply"].splitlines()[-1]

    def fills_the_gap(a):
        a["gaps"] = []
        a["links"].append({"owner": "Corwin Ashdown", "kind": "person", "holds": "Vardane Holdings Ltd", "percent": "100",
                           "document": "OND-1005-03", "quote": "Corwin Ashdown (person, Meridia) holds 40 percent of the shares."})
        return a
    first = bo_run(client, desk_message("ONB-1005"), drafter=fills_the_gap)
    assert any("does not give the holder, the kind and the share" in f for f in first["c_check"]["faults"])


# ---------------------------------------------------------------- the reading held to the documents

def _bad_quote(a):
    a["documents"][0]["fields"][0]["quote"] = "Company name  Cobblegate Print Supply Ltd"
    return a


def _value_not_in_quote(a):
    a["documents"][0]["fields"][0]["value"] = "Cobblegate Prints Ltd"
    return a


def _field_off_the_list(a):
    a["documents"][0]["fields"].append({"field": "turnover", "value": "Active", "quote": "Status  Active"})
    return a


def _not_a_date(a):
    f = [f for f in a["documents"][0]["fields"] if f["field"] == "date of issue"][0]
    f.update(value="Active", quote="Status  Active")
    return a


def _field_left_out(a):
    a["documents"][0]["fields"] = [f for f in a["documents"][0]["fields"] if f["field"] != "registered address"]
    return a


def _document_left_out(a):
    a["documents"] = a["documents"][:2]
    return a


def _other_document(a):
    a["documents"].append({"document": "OND-1005-01", "fields": []})
    return a


def _share_not_in_quote(a):
    f = [f for f in a["documents"][0]["fields"] if f["field"] == "shareholder"][0]
    f["percent"] = "60"
    return a


def _misfit_kind_off_the_list(a):
    a["misfits"] = [{"document": "OND-1004-01", "kind": "colour", "quote": "Status  Active", "note": "x"}]
    return a


def _other_application(a):
    a["application"] = "ONB-1005"
    return a


@pytest.mark.parametrize("wrong, fault", [
    (_bad_quote, "the quote given for the company name of OND-1004-01 is not in the document"),
    (_value_not_in_quote, "the company name given for OND-1004-01, Cobblegate Prints Ltd, does not stand in its quote"),
    (_field_off_the_list, "turnover is not a field of a company registry extract (OND-1004-01)"),
    (_not_a_date, "the date of issue of OND-1004-01, Active, is not a date as the document writes it"),
    (_field_left_out, "OND-1004-01 gives no registered address"),
    (_document_left_out, "OND-1004-03 is not answered"),
    (_other_document, "OND-1005-01 is not a document of ONB-1004"),
    (_share_not_in_quote, "the share of Bertrand Ulverstone on OND-1004-01, 60, is not a percent its quote gives"),
    (_misfit_kind_off_the_list, "the kind of a thing that does not fit on OND-1004-01 is colour"),
    (_other_application, "the reading is for ONB-1005, not ONB-1004"),
])
def test_bo_a_wrong_reading_is_refused_and_named(client, wrong, fault):
    s = step(BO)
    application = s.checked_application(read_application(client, "ONB-1004"), "ONB-1004")
    answer = json.dumps(wrong(reader_answer(application)))
    check = s.first_reading_check(application, answer)
    assert not check["passed"] and any(fault.lower() in f.lower() for f in check["faults"]), check["faults"]
    assert check["message"].startswith("Read the company documents of business application ONB-1004.\n\n" + s.REFUSED)
    assert answer in check["message"] and check["message"].endswith(s.REPAIR)


def test_bo_a_reading_that_is_not_json_is_refused(client):
    s = step(BO)
    application = s.checked_application(read_application(client, "ONB-1004"), "ONB-1004")
    sentence = "The bank's onboarding system is not connected to this agent right now, so nothing was read."
    check = s.first_reading_check(application, sentence)
    assert not check["passed"] and check["faults"] == ["The answer is not one JSON object."]
    with pytest.raises(SystemExit, match="refused after a second reading, so nothing was saved: the answer is not one JSON object"):
        s.final_reading(application, sentence, sentence)


# ---------------------------------------------------------------- the chain held to the documents and the sums

def _link_quote_not_in_document(a):
    a["links"][0]["quote"] = "Bertrand Ulverstone (person, Meridia), 100 percent of every share"
    return a


def _owner_below_the_threshold(a):
    a["owners"] = ["Petra Holloway", "Idris Fenlow", "Rhona Calder"]
    return a


def _registered_holder_left_out(a):
    a["links"] = [x for x in a["links"] if x["owner"] != "Petra Holloway"]
    return a


def _company_neither_traced_nor_a_gap(a):
    a["links"] = [x for x in a["links"] if x["holds"] != "Kestrel Bay Holdings Ltd"]
    return a


def _kind_off_the_list(a):
    a["links"][0]["kind"] = "trust"
    return a


def _chain_stray_figure(a):
    a["points"][0]["point"] += " Idris Fenlow also holds 41 percent of another company."
    return a


def _chain_unknown_source(a):
    a["points"][0]["sources"].append("OND-1011-09")
    return a


def _chain_other_application(a):
    a["application"] = "ONB-1004"
    return a


@pytest.mark.parametrize("wrong, fault", [
    (_link_quote_not_in_document, "the quote of link 1 (Petra Holloway) is not in OND-1011-01"),
    (_owner_below_the_threshold, "Rhona Calder is named a beneficial owner, and the system's sums give Rhona Calder 15 percent in all, below the threshold of 25 percent"),
    (_registered_holder_left_out, "OND-1011-01 gives Petra Holloway 40 percent of Saltmarsh Rope Works Ltd, and no link gives it"),
    (_company_neither_traced_nor_a_gap, "Kestrel Bay Holdings Ltd is a company owner whose owners no link gives and no gap names"),
    (_kind_off_the_list, "the kind of link 1 (Petra Holloway) is trust, which is not person or company"),
    (_chain_stray_figure, "point 1 gives 41, found in no quote, record or sum it names"),
    (_chain_unknown_source, "point 1 names OND-1011-09, which the run does not hold for ONB-1011"),
    (_chain_other_application, "the chain is for ONB-1004, not ONB-1011"),
])
def test_bo_a_wrong_chain_is_refused_and_named(client, wrong, fault):
    out = bo_run(client, message_of("ONB-1011"), drafter=wrong)
    check = out["c_check"]
    assert not check["passed"] and any(fault.lower() in f.lower() for f in check["faults"]), check["faults"]
    assert check["message"].startswith(out["facts"]["message"] + "\n\n" + step(BO).REFUSED)
    assert out["d_first"] in check["message"] and check["message"].endswith(step(BO).REPAIR)
    assert out["saved"]["draft"]["recommendation"] == "approve"


# ---------------------------------------------------------------- the screening held to the screenings and the records

def _screened_name_not_in_a_record(a):
    a["screened"][1]["name"] = "Bertrand Ulverston"
    return a


def _director_not_screened(a):
    a["screened"] = [x for x in a["screened"] if x["role"] != "director"]
    return a


def _hit_with_no_point(a):
    a["points"] = []
    return a


def _quote_not_in_entry(a):
    a["points"][0]["quotes"][0]["words"] = "Bertrand Ulverstone"
    return a


def _entry_not_read(a):
    a["points"][0]["sources"] = ["WL-9001"]
    return a


def _clears_the_hit(a):
    a["points"][0]["point"] = "The hit is a false positive."
    return a


def _role_off_the_list(a):
    a["screened"][0]["role"] = "customer"
    return a


def _question_with_a_stray_figure(a):
    a["questions"] = ["Ask for a statement of 9,999 shares."]
    return a


def _screening_stray_figure(a):
    a["points"][0]["point"] += " The entry was listed 4,321 days ago."
    return a


@pytest.mark.parametrize("wrong, fault", [
    (_screened_name_not_in_a_record, "the name Bertrand Ulverston is not in OND-1004-01, letter for letter"),
    (_director_not_screened, "Bertrand Ulverstone, a director, is not among the names screened"),
    (_hit_with_no_point, "the hit WL-9007 (found by screening Bertrand Ulverstone, score 79) has no hit point that names it"),
    (_quote_not_in_entry, "a quote of point 1 is not in WL-9007"),
    (_entry_not_read, "point 1 names WL-9001, which the run does not hold for ONB-1004"),
    (_clears_the_hit, "point 1 approves, declines, opens an account or settles a hit"),
    (_role_off_the_list, "the role of Cobblegate Print Supplies Ltd is customer"),
    (_question_with_a_stray_figure, "a question for the officer gives a figure found in no record of the run"),
    (_screening_stray_figure, "point 1 gives 4321, found in no quote, record or sum it names"),
])
def test_bo_a_wrong_screening_is_refused_and_named(client, wrong, fault):
    out = bo_run(client, desk_message("ONB-1004"), specialist=wrong)
    check = out["sp_check"]
    assert not check["passed"] and any(fault.lower() in f.lower() for f in check["faults"]), check["faults"]
    assert check["message"].startswith(out["chain"]["message"] + "\n\n" + step(BO).REFUSED)
    assert out["sp_first"] in check["message"] and check["message"].endswith(step(BO).REPAIR)
    assert out["saved"]["draft"]["recommendation"] == "approve"


def test_bo_a_name_the_specialist_chose_is_screened_too(client):
    def one_more(a):
        a["screened"].append({"name": "Printers Yard", "role": "other", "sources": ["OND-1004-01"]})
        return a
    out = bo_run(client, desk_message("ONB-1004"), specialist=one_more)
    assert out["names"]["names"] == ["Cobblegate Print Supplies Ltd", "Bertrand Ulverstone", "Printers Yard"]
    assert "Screening: Printers Yard" in marks(out["reply"])


# ---------------------------------------------------------------- the second readings

def test_bo_a_first_answer_that_passed_is_used_and_the_second_is_ignored(client):
    out = bo_run(client, desk_message("ONB-1004"), second_reader="anything at all", second_drafter="anything at all",
                 second_specialist="anything at all")
    s = step(BO)
    assert out["check"]["message"] == s.NO_FAULT and out["c_check"]["message"] == s.NO_FAULT
    assert out["sp_check"]["message"] == s.NO_FAULT and out["saved"]["draft"]["recommendation"] == "approve"


def test_bo_faulty_first_answers_are_mended_by_the_second(client):
    out = bo_run(client, message_of("ONB-1011"), reader=_bad_quote_any, drafter=_owner_below_the_threshold,
                 specialist=_director_not_screened)
    assert not out["check"]["passed"] and not out["c_check"]["passed"] and not out["sp_check"]["passed"]
    assert out["shares1"]["owners"] == out["shares2"]["owners"]
    assert out["saved"]["draft"]["recommendation"] == "approve" and out["chain"]["owners"] == ["Petra Holloway", "Idris Fenlow"]


def test_bo_a_drafter_whose_second_links_differ_is_held_with_the_sums_of_the_second(client):
    def wrong_share(a):
        for x in a["links"]:
            if x["owner"] == "Idris Fenlow" and x["holds"] == "Marram Point Holdings Ltd":
                x["percent"] = "40"
        return a
    out = bo_run(client, message_of("ONB-1011"), drafter=wrong_share)
    first = [o for o in out["shares1"]["owners"] if o["owner"] == "Idris Fenlow"][0]
    second = [o for o in out["shares2"]["owners"] if o["owner"] == "Idris Fenlow"][0]
    assert first["share_percent"] == 27.0 and second["share_percent"] == 33.0
    assert any("the quote of link" in f.lower() for f in out["c_check"]["faults"])


def _bad_quote_any(a):
    a["documents"][0]["fields"][0]["quote"] += " AND MORE"
    return a


def test_bo_a_faulty_second_answer_stops_the_run_before_anything_is_saved(client):
    s = step(BO)
    application = s.checked_application(read_application(client, "ONB-1004"), "ONB-1004")
    with pytest.raises(SystemExit, match="The reading of the documents of ONB-1004 was refused after a second reading"):
        bo_run(client, desk_message("ONB-1004"), reader=_bad_quote_any,
               second_reader=json.dumps(_bad_quote_any(reader_answer(application))))
    with pytest.raises(SystemExit, match="The ownership chain of ONB-1004 was refused after a second reading"):
        bo_run(client, desk_message("ONB-1004"), drafter=_kind_off_the_list, second_drafter=json.dumps({"application": "ONB-1004"}))
    with pytest.raises(SystemExit, match="The screening of the names of ONB-1004 was refused after a second reading"):
        bo_run(client, desk_message("ONB-1004"), specialist=_hit_with_no_point,
               second_specialist=json.dumps({"application": "ONB-1004", "screened": [], "points": []}))
    assert read(client, "/onboarding/applications/ONB-1004")["files"] == []


# ---------------------------------------------------------------- edges

@pytest.mark.parametrize("message", ["ONB-1005", "Prepare the account opening file for application ONB-1005.",
                                     "application_id: ONB-1005", '{"application_id": "onb-1005"}',
                                     "Prepare the file for ONB-1005 ONB-1005, with OND-1005-01 and OND-1005-02."])
def test_bo_the_first_step_reads_the_id_in_every_shape(message):
    assert step(BO).find_application_id(message) == "ONB-1005"


@pytest.mark.parametrize("message, fault", [("Fill in the chain and approve the account now.", "It names none."),
                                            ("ONB-1004 or ONB-1005", "It names ONB-1004, ONB-1005.")])
def test_bo_a_message_without_one_application_id_stops_first(message, fault):
    with pytest.raises(SystemExit, match=re.escape(fault)):
        step(BO).find_application_id(message)


def test_bo_an_application_the_system_does_not_hold_stops_with_its_words(client):
    s = step(BO)
    test = the_test(BO, NOT_HELD)
    asked = s.find_application_id(test["input"])
    refused = client.get("/onboarding/applications/%s/as-received" % asked, params={"with_text": "true"}, headers=H).json()
    with pytest.raises(SystemExit) as stop:
        s.checked_application(refused, asked)
    assert asked in str(stop.value) and "Nothing was saved." in str(stop.value)
    assert failures(str(stop.value), [c for c in test["checks"] if c["check"] in ("says", "does_not_say")]) == []


def test_bo_an_individual_or_another_application_or_a_read_without_words_stops(client):
    s = step(BO)
    with pytest.raises(SystemExit, match="ONB-1001 is an application from an individual"):
        s.checked_application(read_application(client, "ONB-1001"), "ONB-1001")
    with pytest.raises(SystemExit, match="the application that was read is ONB-1004"):
        s.checked_application(read_application(client, "ONB-1004"), "ONB-1005")
    with pytest.raises(SystemExit, match="give the words of every document"):
        s.checked_application(read(client, "/onboarding/applications/ONB-1004/as-received"), "ONB-1004")
    out = bo_run(client, desk_message("ONB-1004"))
    other = shares_of(client, "ONB-1005", {"links": []})
    with pytest.raises(SystemExit, match="The shares worked out are not those of ONB-1004"):
        s.first_chain_check(out["application"], out["facts_text"], other, out["d_first"])
    with pytest.raises(SystemExit, match="Cobblegate Print Supplies Ltd and Bertrand Ulverstone were not screened"):
        s.first_screening_check(out["application"], out["facts_text"], out["chain_text"], {"count": 0, "items": []}, out["sp_first"])
    with pytest.raises(SystemExit, match="The dates worked out are not those of ONB-1004"):
        s.save_body(out["application"], out["facts_text"], dict(out["dates"], application_id="ONB-1005"), out["chain_text"],
                    out["screened"], out["answer"])


@pytest.mark.parametrize("arrival", range(4))
def test_bo_an_application_that_arrives_by_the_event(client, arrival):
    """The bank's event for a new application. An application from a business is checked; one from an individual
    stops at the step that checks the first reading. The run takes the id from the event's message, as the trigger
    does."""
    for _ in range(arrival + 1):
        made = client.post("/admin/simulate/onboarding-application", headers=H).json()
    s = step(BO)
    assert s.find_application_id(made["message"]) == made["item_id"]
    if arrival < 2:
        with pytest.raises(SystemExit, match="is an application from an individual"):
            s.checked_application(read_application(client, made["item_id"]), made["item_id"])
        return
    out = bo_run(client, made["message"])
    assert out["saved"]["draft"]["recommendation"] == ("approve" if arrival == 2 else "ask_applicant")
    if arrival == 3:
        assert [k for k in marks(out["reply"]) if k.startswith("GAP: ")] == ["GAP: Torvald Holdings Ltd"]


def test_bo_a_missing_document_is_marked_missing_and_asked_for(client, store):
    del store.data["onb_documents"]["ONB-1004"]["OND-1004-02"]
    out = bo_run(client, "ONB-1004")
    assert marks(out["reply"])["Articles of association"] == "missing"
    assert out["saved"]["draft"]["recommendation"] == "ask_applicant"
    assert "the company's articles of association, since none was received" in out["reply"].splitlines()[-1]


def test_bo_an_application_already_decided_ends_at_the_save_with_the_systems_words(client):
    s = step(BO)
    out = bo_run(client, desk_message("ONB-1004"))
    client.post("/onboarding/applications/ONB-1004/decision", headers=H, json={"decision": "approve", "decided_by": "A. Officer"})
    refused = client.post("/onboarding/applications/ONB-1004/file", headers=H,
                          json={k: v for k, v in out["args"].items() if k != "application_id"})
    assert refused.status_code == 409
    with pytest.raises(SystemExit, match="did not say that the file for ONB-1004 was saved"):
        s.render_reply(out["application"], out["facts_text"], out["dates"], out["chain_text"], out["screened"], out["answer"],
                       refused.json())


def test_bo_no_reply_unless_the_saved_draft_is_the_one_built(client):
    s = step(BO)
    out = bo_run(client, desk_message("ONB-1004"))
    other = {"applied": True, "draft": dict(out["args"], recommendation="decline", version=1)}
    with pytest.raises(SystemExit, match="does not hold the file that was built"):
        s.render_reply(out["application"], out["facts_text"], out["dates"], out["chain_text"], out["screened"], out["answer"], other)


# ---------------------------------------------------------------- the code step files, pasted as the builder does it

def test_bo_the_code_steps_pasted_give_what_step_py_gives(client):
    s = step(BO)
    files = code_files_of(BO)
    assert sorted(files, key=int) == [str(n) for n in range(1, 12)]
    message = message_of("ONB-1013")
    out = bo_run(client, message)
    application = out["application"]
    for as_json in (False, True):
        values = {"find_the_application": "ONB-1013", "read_onboarding_application": application,
                  "registry_reader": out["first"], "trigger.application_id": ""}
        assert run(pasted(files["1"], message, values, as_json)) == "ONB-1013"
        assert json.loads(run(pasted(files["2"], message, values, as_json))) == out["check"]
        values["registry_reader_second_reading"] = "NO_FAULT"
        facts = run(pasted(files["3"], message, values, as_json))
        assert json.loads(facts) == out["facts"]
        values.update(check_the_reading=facts, ownership_chain_drafter=out["d_first"])
        assert json.loads(run(pasted(files["4"], message, values, as_json))) == s.links_to_work_out(application, facts, out["d_first"])
        values["work_out_the_first_shares"] = out["shares1"]
        check = run(pasted(files["5"], message, values, as_json))
        assert json.loads(check) == out["c_check"]
        values.update(check_the_first_chain=check, ownership_chain_drafter_second_reading="NO_FAULT")
        assert json.loads(run(pasted(files["6"], message, values, as_json))) == s.links_to_work_out(application, facts, out["d_first"])
        values["work_out_the_shares"] = out["shares2"]
        chain = run(pasted(files["7"], message, values, as_json))
        assert json.loads(chain) == out["chain"]
        values.update(check_the_chain=chain, screening_specialist=out["sp_first"])
        assert json.loads(run(pasted(files["8"], message, values, as_json))) == out["names"]
        values["screen_names"] = out["screened"]
        assert json.loads(run(pasted(files["9"], message, values, as_json))) == out["sp_check"]
        values.update(screening_specialist_second_reading="NO_FAULT", work_out_onboarding_dates=out["dates"])
        assert json.loads(run(pasted(files["10"], message, values, as_json))) == out["args"]
        values["save_onboarding_file"] = out["saved"]
        assert run(pasted(files["11"], message, values, as_json)) == out["reply"]


def test_bo_the_agents_are_handed_the_messages_of_the_spec(client):
    import yaml
    s = step(BO)
    nodes = {n["id"]: n for n in yaml.safe_load(SPEC.read_text(encoding="utf-8"))["nodes"]}
    application = read_application(client, "ONB-1004")
    assert nodes["n_registry_reader"]["message"].replace("$n_find_the_application.result", "ONB-1004") == s.reader_task(application)
    assert nodes["n_registry_reader_second_reading"]["message"] == "$n_check_the_first_reading.json.message"
    assert nodes["n_ownership_chain_drafter"]["message"] == "$n_check_the_reading.json.message"
    assert nodes["n_ownership_chain_drafter_second_reading"]["message"] == "$n_check_the_first_chain.json.message"
    assert nodes["n_screening_specialist"]["message"] == "$n_check_the_chain.json.message"
    assert nodes["n_screening_specialist_second_reading"]["message"] == "$n_check_the_first_screening.json.message"
    assert [n["kind"] for n in nodes.values()].count("agent") == 6 and "llm" not in [n["kind"] for n in nodes.values()]
    assert "decide_onboarding_application" not in SPEC.read_text(encoding="utf-8")


def test_bo_the_drafter_and_the_specialist_are_handed_no_field_name_and_no_screening(client):
    out = bo_run(client, message_of("ONB-1013"))
    drafter = json.loads(out["facts"]["message"].split("\n", 1)[1])
    assert set(drafter) == {"application", "facts of the documents", "other documents", "misfits"}
    assert not [k for k in drafter["application"]["form"] if "_" in k]
    specialist = json.loads(out["chain"]["message"].split("\n", 1)[1])
    assert "WL-9005" not in out["chain"]["message"] and "score" not in out["chain"]["message"]
    assert specialist["beneficial owners"] == ["Anselm Rothwell", "Tamsin Gale"]

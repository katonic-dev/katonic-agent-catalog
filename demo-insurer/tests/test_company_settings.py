"""The insurer's name, country, currency, regulator and ombudsman come from one place: insurer/company.py.

The settings are read once, when the service starts, so another company is tried here in a process of its own."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from insurer.company import C, Company, load_company

ROOT = Path(__file__).resolve().parent.parent
OTHER = {"name": "Northgate General Insurance", "short_name": "Northgate", "country": "Arcady", "currency": "ARD",
         "regulator": "Arcady Insurance Commission", "ombudsman": "Arcady Insurance Ombudsman", "grouping": "lakh",
         "complaint_ack_working_days": 1, "complaint_final_days": 14, "complaint_final_days_vulnerable": 7,
         "cooling_off_days": 28, "loss_notice_days": 9}
SCAN = r"""
import json, re, sys
from datetime import date
from fastapi.testclient import TestClient
from insurer.app import create_app
from insurer.company import C
from insurer.seed import build_all

words = re.compile("USD|Thornmere|THORNMERE|thornmere-mutual|Meridia|MERIDIA|Arcady Insurance Authority")
found = {}
data = json.dumps(build_all(date(2026, 11, 26)), default=str)
if words.search(data):
    found["the starting data"] = sorted(set(words.findall(data)))
client = TestClient(create_app({"INSURER_API_KEY": "k", "INSURER_TODAY": "2026-11-26"}))
head = {"X-API-Key": "k"}
systems = sorted(set(re.findall(r"/([a-z]+)/openapi\.json", client.get("/").text)))
pages = ["/"] + [f"/{s}/openapi.json" for s in systems] + [f"/{s}/docs" for s in systems] + [
    "/claims/claims/CLM-4010", "/claims/letter-templates", "/policy/wordings/TMI-MOT-01", "/policy/policies/POL-2001",
    "/reinsurance/contracts/TRY-8651", "/conduct/publications", "/health/schemes", "/billing/accounts/BA-9105"]
for page in pages:
    answer = client.get(page, headers=head)
    if answer.status_code != 200:
        found[page] = answer.status_code
    elif words.search(answer.text):
        found[page] = sorted(set(words.findall(answer.text)))
by_thousands = sorted(set(re.findall(r"(?<![\d,.])\d{1,3},\d{3},\d{3}(?![\d,])|(?<![\d,.])\d{3},\d{3}(?![\d,])", data)))
rules = {"CH-1": "acknowledged in writing within 1 working days after the day it is received" in data,
         "CH-2": "final response is given within 14 days after the day the complaint is received" in data}
wording = client.get("/policy/wordings/TMI-MOT-01", headers=head).text
calc = client.post("/claims/claims/CLM-4001/settlement/calculate", headers=head, json={"excluded_lines": []}).json()
print(json.dumps({"found": found, "systems": len(systems), "name": C.name, "currency": calc["currency"],
                  "sentence": calc["working"][-1],
                  "by_thousands": by_thousands, "lakh": len(re.findall(C.currency + r" \d{1,2},\d{2},\d{3}", data)),
                  "ack": rules["CH-1"], "final": rules["CH-2"], "notice": "within 9 days of the date it happened" in wording,
                  "cooling_off": "within 28 days of the day the cooling-off notice" in data,
                  "old_clocks": sorted(set(re.findall(r"within (?:3 working days of the day it is received|30 days of the day "
                                                      r"(?:it is received|we receive)|14 days of the day (?:you|the cooling))", data)))}))
"""


def run(tmp_path, company):
    path = tmp_path / "company.json"
    path.write_text(json.dumps(company), encoding="utf-8")
    env = {**os.environ, "INSURER_COMPANY_FILE": str(path), "PYTHONPATH": str(ROOT)}
    done = subprocess.run([sys.executable, "-c", SCAN], cwd=ROOT, env=env, capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stderr[-2000:]
    return json.loads(done.stdout.strip().splitlines()[-1])


def test_with_no_file_the_insurer_is_the_one_the_right_answers_are_written_for():
    assert C == Company() and load_company({}) == Company()
    assert (C.name, C.short_name, C.country, C.currency) == ("Thornmere Mutual Insurance", "Thornmere", "Meridia", "USD")
    assert (C.regulator, C.ombudsman) == ("Meridia Insurance Authority", "Meridia Insurance Ombudsman")
    assert (C.name_upper, C.slug) == ("THORNMERE MUTUAL INSURANCE", "thornmere-mutual-insurance")
    assert (C.grouping, C.complaint_ack_working_days, C.complaint_final_days, C.complaint_final_days_vulnerable) == ("thousands", 3, 30, 15)
    assert (C.cooling_off_days, C.loss_notice_days) == (14, 30)


@pytest.mark.parametrize("amount, places, thousands, lakh", [
    (500, 0, "500", "500"), (1980, 2, "1,980.00", "1,980.00"), (150000, 2, "150,000.00", "1,50,000.00"),
    (2500000, 0, "2,500,000", "25,00,000"), (10000000, 2, "10,000,000.00", "1,00,00,000.00"), (-125000.5, 2, "-125,000.50", "-1,25,000.50"),
    (1234567, None, "1,234,567", "12,34,567"),
])
def test_an_amount_is_grouped_by_thousands_or_by_lakh(amount, places, thousands, lakh):
    assert Company().n(amount, places) == thousands
    assert Company(grouping="lakh").n(amount, places) == lakh
    assert Company(currency="INR", grouping="lakh").money(amount, places) == "INR " + lakh


def test_another_company_leaves_none_of_the_first_ones_words(tmp_path):
    seen = run(tmp_path, OTHER)
    assert seen["found"] == {} and seen["systems"] == 18
    assert (seen["name"], seen["currency"]) == ("Northgate General Insurance", "ARD")
    assert seen["sentence"].startswith("Amount payable: ARD 1,980.00.")
    assert seen["by_thousands"] == [] and seen["lakh"] > 50
    assert seen["ack"] and seen["final"]
    assert seen["notice"] and seen["cooling_off"] and seen["old_clocks"] == []


def test_a_file_may_change_one_field_and_keep_the_rest(tmp_path):
    path = tmp_path / "company.json"
    path.write_text(json.dumps({"currency": "INR"}), encoding="utf-8")
    company = load_company({"INSURER_COMPANY_FILE": str(path)})
    assert company.currency == "INR" and company.name == "Thornmere Mutual Insurance"


@pytest.mark.parametrize("text, says", [
    ("{not json", "cannot be read as JSON"),
    ('["USD"]', "one JSON object"),
    ('{"currency": "INR", "capital": "Delhi"}', "does not know: capital"),
    ('{"currency": ""}', "not empty. Wrong: currency"),
    ('{"currency": 356}', "not empty. Wrong: currency"),
    ('{"grouping": "myriad"}', "grouping is one of thousands, lakh"),
    ('{"cooling_off_days": "14"}', "whole number of 1 or more. Wrong: cooling_off_days"),
    ('{"loss_notice_days": 0}', "whole number of 1 or more. Wrong: loss_notice_days"),
    ('{"complaint_final_days": 10}', "cannot be more than complaint_final_days"),
    ('{"obligations": ["OBL-05"]}', "obligations is an object of ids"),
    ('{"obligations": {"OBL-05": {"owner": "someone"}}}', "obligations is an object of ids"),
    ('{"obligations": {"OBL-05": {"text": ""}}}', "obligations is an object of ids"),
    ('{"publications": {"PUB-7301": {"kind": "notice"}}}', "publications is an object of ids"),
])
def test_a_file_that_cannot_be_used_stops_the_start_with_the_reason(tmp_path, text, says):
    path = tmp_path / "company.json"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(RuntimeError) as err:
        load_company({"INSURER_COMPANY_FILE": str(path)})
    assert says in str(err.value)


def test_a_file_that_is_not_there_stops_the_start(tmp_path):
    with pytest.raises(RuntimeError) as err:
        load_company({"INSURER_COMPANY_FILE": str(tmp_path / "none.json")})
    assert "cannot be read as JSON" in str(err.value)


def test_the_settings_files_in_companies_can_all_be_used():
    files = sorted((ROOT / "companies").glob("*.json"))
    assert files
    for path in files:
        company = load_company({"INSURER_COMPANY_FILE": str(path)})
        assert company.name and company.currency and company.grouping in ("thousands", "lakh")


RESTATED = r"""
import json
from insurer.seed_conduct import OBLIGATIONS
print(json.dumps({k: OBLIGATIONS[k] for k in ("OBL-05", "OBL-06")}))
"""


def restated(tmp_path, rows):
    path = tmp_path / "company.json"
    path.write_text(json.dumps({"obligations": rows}), encoding="utf-8")
    env = {**os.environ, "INSURER_COMPANY_FILE": str(path), "PYTHONPATH": str(ROOT)}
    return subprocess.run([sys.executable, "-c", RESTATED], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)


def test_a_file_restates_a_row_of_the_obligations_register_and_keeps_its_owner(tmp_path):
    done = restated(tmp_path, {"OBL-05": {"text": "A complaint is resolved within 14 days.", "source": "Another rulebook, rule 2"}})
    assert done.returncode == 0, done.stderr[-1500:]
    rows = json.loads(done.stdout.strip().splitlines()[-1])
    assert rows["OBL-05"]["text"] == "A complaint is resolved within 14 days." and rows["OBL-05"]["source"] == "Another rulebook, rule 2"
    assert rows["OBL-05"]["heading"] == "Complaints: time limits" and rows["OBL-05"]["owner"]["name"] == "Winifred Stannard"
    assert rows["OBL-06"]["source"] == "Conduct Rulebook, rule 2.4"


def test_an_obligation_the_register_does_not_hold_stops_the_start(tmp_path):
    done = restated(tmp_path, {"OBL-99": {"text": "Nothing."}})
    assert done.returncode != 0 and "obligations names OBL-99, which the register does not hold" in done.stderr


PUBLISHED = r"""
import json, sys
from datetime import date
from insurer.seed_conduct import REGULATORS, build_publications
pubs = build_publications(date(2026, 11, 26))
print(json.dumps({"pubs": pubs, "regulators": [r["name"] for r in REGULATORS]}, default=str))
"""


def published(tmp_path, company=None, file=None):
    path = file or tmp_path / "company.json"
    if company is not None:
        path.write_text(json.dumps(company), encoding="utf-8")
    env = {**os.environ, "INSURER_COMPANY_FILE": str(path), "PYTHONPATH": str(ROOT)}
    return subprocess.run([sys.executable, "-c", PUBLISHED], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)


def test_a_file_restates_a_publication_and_keeps_its_kind_and_dates(tmp_path):
    done = published(tmp_path, {"data_protection_office": "Arcady Privacy Board", "publications": {
        "PUB-7301": {"reference": "AIC-2026-14", "text": "From {effective} the limit is 10 days. Published {published}."},
        "PUB-7291": {"note": "Paragraph 3 is OBL-03."}}})
    assert done.returncode == 0, done.stderr[-1500:]
    seen = json.loads(done.stdout.strip().splitlines()[-1])
    pub = seen["pubs"]["PUB-7301"]
    assert pub["reference"] == "AIC-2026-14" and pub["text"] == "From 1 Jan 2027 the limit is 10 days. Published 20 Nov 2026."
    assert (pub["kind"], pub["effective_from"], pub["title"]) == ("circular", "2027-01-01", "Complaints: time limit for the final response")
    assert seen["pubs"]["PUB-7291"]["noted_earlier"]["note"] == "Paragraph 3 is OBL-03."
    assert seen["pubs"]["PUB-7292"]["regulator"] == "Arcady Privacy Board" and seen["regulators"][1] == "Arcady Privacy Board"


@pytest.mark.parametrize("rows, says", [
    ({"PUB-9999": {"title": "Nothing"}}, "publications names PUB-9999, which the insurer does not hold"),
    ({"PUB-7301": {"note": "A note"}}, "gives a note for PUB-7301, which was not noted earlier"),
    ({"PUB-7301": {"text": "Pay by {payment_due}."}}, "the text of PUB-7301 writes {payment_due}, and PUB-7301 has no such date"),
])
def test_a_publication_that_cannot_be_restated_stops_the_start(tmp_path, rows, says):
    done = published(tmp_path, {"publications": rows})
    assert done.returncode != 0 and says in done.stderr


def test_the_indian_file_restates_every_publication_and_marks_each_as_simulated(tmp_path):
    done = published(tmp_path, file=ROOT / "companies" / "india.json")
    assert done.returncode == 0, done.stderr[-1500:]
    pubs = json.loads(done.stdout.strip().splitlines()[-1])["pubs"]
    assert len(pubs) == 15
    for pub in pubs.values():
        lines = pub["text"].splitlines()
        assert pub["reference"].startswith("SIM-") and lines[1].startswith("Simulated ") and "Not issued by" in lines[1]
        assert pub["reference"] in lines[2] and "{" not in pub["text"] and "MIA-" not in pub["text"] and "MDPO-" not in pub["text"]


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
         "regulator": "Arcady Insurance Commission", "ombudsman": "Arcady Insurance Ombudsman"}
SCAN = r"""
import json, re, sys
from datetime import date
from fastapi.testclient import TestClient
from insurer.app import create_app
from insurer.company import C
from insurer.seed import build_all

words = re.compile("USD|Thornmere|THORNMERE|thornmere-mutual|Meridia|MERIDIA")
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
calc = client.post("/claims/claims/CLM-4001/settlement/calculate", headers=head, json={"excluded_lines": []}).json()
print(json.dumps({"found": found, "systems": len(systems), "name": C.name, "currency": calc["currency"],
                  "sentence": calc["working"][-1]}))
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


def test_another_company_leaves_none_of_the_first_ones_words(tmp_path):
    seen = run(tmp_path, OTHER)
    assert seen["found"] == {} and seen["systems"] == 18
    assert (seen["name"], seen["currency"]) == ("Northgate General Insurance", "ARD")
    assert seen["sentence"].startswith("Amount payable: ARD 1,980.00.")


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

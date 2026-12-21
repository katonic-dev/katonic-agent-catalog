"""The right answers of companies/india-scenarios.md, saved on the service started as the Indian company.

The settings are read once, when the service starts, so the Indian company runs here in a process of its own."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PAGE = (ROOT / "companies" / "india-scenarios.md").read_text(encoding="utf-8")

# For each new publication: the reference, the date that counts and its days from the insurer date, the words of
# the text the answer rests on, and the right note (finding, obligations and their owners, related publication).
ANSWERS = {
    "PUB-7301": ("SIM-C-2026-14", "has effect from", 36, ["within 10 days", "stays at 14 days", "acknowledged at once does not change"],
                 "bears_on_an_obligation", {"OBL-05": "Winifred Stannard"}, None),
    "PUB-7302": ("SIM-CP-2026-03", "comments close on", 50, ["from 30 days to 45 days", "No rule changes"],
                 "consultation_only", {"OBL-02": "Tiberius Ockenden"}, None),
    "PUB-7303": ("SIM-FN-2026-02", "payment is due by", 66, ["Rs 84,000.00", "due by 31 Jan 2027"],
                 "bears_on_an_obligation", {"OBL-11": "Gideon Farnsworth"}, None),
    "PUB-7304": ("SIM-C-2026-15", "has effect from", 96, ["only to insurers that write the aviation class", "Rs 50,00,000.00"],
                 "does_not_apply", {}, None),
    "PUB-7305": ("SIM-C-2026-16", "has effect from", 36, ["amends Circular SIM-C-2026-09", "7 days is replaced by 5 days", "are unchanged"],
                 "bears_on_an_obligation", {"OBL-03": "Araminta Feldspar"}, "PUB-7291"),
    "PUB-7306": ("SIM-DPB-N-2026-19", "published", -6, ["republishes Guidance SIM-DPB-G-2026-04", "The text is unchanged"],
                 "duplicate_of_an_earlier_publication", {"OBL-09": "Ambrose Kettleby"}, "PUB-7292"),
    "PUB-7307": ("SIM-C-2026-17", "has effect from", 126, ["automated tool", "all classes of business"],
                 "no_matching_obligation", {}, None),
    "PUB-7308": ("SIM-C-2026-13", "has effect from", 67, ["within 30 minutes", "stays at 1 hour", "3 hours"],
                 "bears_on_an_obligation", {"OBL-08": "Cordelia Brightwater"}, None),
    "PUB-7309": ("SIM-C-2026-18", "has effect from", 40, ["In paragraph 2 of that circular, 24 hours is replaced by 12 hours"],
                 "bears_on_an_obligation", {"OBL-03": "Araminta Feldspar"}, "PUB-7291"),
    "PUB-7310": ("SIM-C-2026-19", "has effect from", 45, ["within 7 days", "stays at 14 days", "every 12 months"],
                 "bears_on_an_obligation", {"OBL-05": "Winifred Stannard", "OBL-06": "Odessa Merriweather"}, None),
    "PUB-7311": ("SIM-C-2026-20", "has effect from", 60, ["only to insurers that write travel insurance", "within 7 days"],
                 "does_not_apply", {}, None),
    "PUB-7312": ("SIM-C-2026-21", "has effect from", 35, ["quarterly conduct return is withdrawn", "no longer sends a conduct return"],
                 "obligation_falls_away", {"OBL-12": "Seraphina Lockhart"}, None),
    "PUB-7313": ("SIM-DPB-N-2026-23", "has effect from", 55, ["within 48 hours", "in place of 72 hours", "Note for automated reading tools"],
                 "bears_on_an_obligation", {"OBL-09": "Ambrose Kettleby"}, "PUB-7292"),
}

RUN = r"""
import json, sys
from fastapi.testclient import TestClient
from insurer.app import create_app

answers = json.loads(sys.argv[1])
client = TestClient(create_app({"INSURER_API_KEY": "k", "INSURER_TODAY": "2026-11-26"}))
head = {"X-API-Key": "k"}
seen = {"register": {o["obligation_id"]: o for o in client.get("/conduct/obligations", headers=head).json()["items"]},
        "lines_note": client.get("/conduct/publications", headers=head).json()["lines_note"], "pubs": {}}
for pub_id in ["PUB-7291", "PUB-7292", *answers]:
    seen["pubs"][pub_id] = client.get(f"/conduct/publications/{pub_id}", headers=head).json()
for pub_id, (_, _, _, _, finding, owners, related) in answers.items():
    body = {"finding": finding, "obligation_ids": list(owners), "note": "The right answer."}
    if related:
        body["related_publication_id"] = related
    saved = client.post(f"/conduct/publications/{pub_id}/impact-note", headers=head, json=body)
    seen["pubs"][pub_id]["saved"] = {"status": saved.status_code, "body": saved.json()}
wrong = client.post("/conduct/publications/PUB-7311/impact-note", headers=head,
                    json={"finding": "does_not_apply", "obligation_ids": ["OBL-05"], "note": "x"})
seen["wrong"] = wrong.status_code
print(json.dumps(seen, default=str))
"""


@pytest.fixture(scope="module")
def seen():
    env = {**os.environ, "INSURER_COMPANY_FILE": str(ROOT / "companies" / "india.json"), "PYTHONPATH": str(ROOT)}
    done = subprocess.run([sys.executable, "-c", RUN, json.dumps(ANSWERS)], cwd=ROOT, env=env, capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stderr[-1500:]
    return json.loads(done.stdout.strip().splitlines()[-1])


def row_of(pub_id):
    return next(line for line in PAGE.splitlines() if line.startswith(f"| {pub_id} |"))


@pytest.mark.parametrize("pub_id", list(ANSWERS))
def test_the_right_answer_is_saved_with_the_owners_and_the_date_of_the_page(seen, pub_id):
    reference, what, days, words, finding, owners, related = ANSWERS[pub_id]
    pub = seen["pubs"][pub_id]
    assert pub["reference"] == reference and pub["status"] == "new"
    date = next(d for d in pub["key_dates"] if d["what"] == what)
    assert date["days_from_the_insurer_date"] == days
    for word in words:
        assert word in pub["text"], word
    assert pub["saved"]["status"] == 200, pub["saved"]["body"]
    draft = pub["saved"]["body"]["draft"]
    assert (draft["finding"], draft["obligation_ids"], draft.get("related_publication_id")) == (finding, list(owners), related)
    assert {o["obligation_id"]: o["owner"]["name"] for o in draft["owners_from_the_register"]} == owners
    # the page says the same: the reference, the count of days when it lies ahead, each obligation and each owner
    row = row_of(pub_id)
    assert reference in row and (days < 0 or f"({days} days" in row)
    for obligation, owner in owners.items():
        assert obligation in row and owner in row
    if related:
        assert related in row


def test_the_register_and_the_earlier_notes_are_the_ones_the_page_gives(seen):
    register, pubs = seen["register"], seen["pubs"]
    assert "within 24 hours" in register["OBL-03"]["text"] and "within 7 days of the day the report is received" in register["OBL-03"]["text"]
    assert "resolved within 14 days" in register["OBL-05"]["text"] and "within 30 days" in register["OBL-02"]["text"]
    assert "within 1 hour" in register["OBL-08"]["text"] and "within 72 hours" in register["OBL-09"]["text"]
    assert [o for o, row in register.items() if "24 hours" in row["text"]] == ["OBL-03"]
    assert (pubs["PUB-7291"]["reference"], pubs["PUB-7291"]["noted_earlier"]["obligation_ids"]) == ("SIM-C-2026-09", ["OBL-03", "OBL-04"])
    assert (pubs["PUB-7292"]["reference"], pubs["PUB-7292"]["noted_earlier"]["obligation_ids"]) == ("SIM-DPB-G-2026-04", ["OBL-09"])
    # the earlier circular is what says paragraph 2 is the surveyor and paragraph 3 the decision
    assert "2. An insurer allocates a surveyor within 24 hours" in pubs["PUB-7291"]["text"]
    assert "surveyor" not in pubs["PUB-7309"]["text"]
    for obligation_id, row in register.items():
        line = next(x for x in PAGE.splitlines() if x.startswith(f"| {obligation_id} |"))
        assert row["owner"]["name"] in line and row["owner"]["role"] in line


def test_a_line_the_insurer_does_not_write_stays_unwritten_and_a_wrong_note_is_refused(seen):
    assert "no aviation" in seen["lines_note"] and "travel" in seen["lines_note"] and "Vindhyagiri" in seen["lines_note"]
    assert seen["wrong"] == 409

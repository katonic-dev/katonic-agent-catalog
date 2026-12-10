"""The raw reads of the parking system and its figures operation, at the authority date 2026-11-30."""
from datetime import date

import pytest

from conftest import H, TODAY
from municipality_demo.seed_parking_file import right_answers
from test_workflow_steps import one_authority, read

ANSWERS = right_answers(date.fromisoformat(TODAY))


@pytest.fixture(scope="module")
def client():
    return one_authority()


def test_the_appeal_as_written_gives_the_statement_and_each_attachment(client):
    a = read(client, "/parking/appeals/PAP-4207/as-written")
    assert [p["part"] for p in a["parts"]] == ["statement", "attachment 1"]
    assert "Vehicle PI 8812 MO" in a["parts"][1]["text"]
    assert read(client, "/parking/appeals/PAP-4201/as-written")["parts"][0]["part"] == "statement"
    missing = client.get("/parking/appeals/PAP-4299/as-written", headers=H)
    assert missing.status_code == 404 and "nothing was saved" in missing.text


def test_the_notes_and_the_photographs_of_a_notice(client):
    notes = read(client, "/parking/notices/PCN-4259/officer-notes")
    assert notes["id"] == "OFN-4259" and notes["paragraphs"][0].startswith("Observed from 14:24")
    photos = read(client, "/parking/notices/PCN-4259/photographs")
    assert photos["id"] == "PHR-4259" and photos["parts"][0]["text"].startswith("20 Nov 2026 14:12.")


def test_the_signage_permits_and_sessions_are_searched(client):
    signs = read(client, "/parking/signage?street=Bell Street")
    assert "SGN-4289" in [s["id"] for s in signs["signs_and_lines"]]
    permits = read(client, "/parking/permits?plate=PI 6143 QS")
    assert [p["id"] for p in permits["items"]] == ["PMT-4274"]
    sessions = read(client, "/parking/pay-by-phone-sessions?street=Chandler Street&day=2026-11-22")
    assert "PYS-4291" in [s["id"] for s in sessions["items"]]
    assert not any("PI 8812 MD" in " ".join(s["paragraphs"]) for s in sessions["items"])


def test_the_policy_and_the_texts_cited_are_read_by_id(client):
    policy = read(client, "/parking/appeal-policy")
    assert {"GR-1", "GR-6", "AP-1", "AP-2"} <= {s["id"] for s in policy["items"]}
    texts = client.post("/parking/appeal-texts", headers=H, json={"ids": ["PYS-4292", "GR-2", "PYS-4299"]}).json()
    assert [t["id"] for t in texts["items"]] == ["PYS-4292", "GR-2"] and texts["not_held"] == ["PYS-4299"]
    assert "Ended: 14:20" in " ".join(texts["items"][0]["paragraphs"])


@pytest.mark.parametrize("aid", sorted(ANSWERS))
def test_every_record_of_a_right_answer_is_held_and_worked_out(client, aid):
    a = ANSWERS[aid]
    records = [r for g in a["grounds"] for r, _, _ in g["records"]] + [r for r, _, _ in a["plates"]]
    records += [s[0] for c in a["conflicts"] for s in c]
    grounds = sorted({g["ground"] for g in a["grounds"]})
    figures = client.post("/parking/appeals/%s/figures" % aid, headers=H, json={"grounds": grounds, "records": records})
    assert figures.status_code == 200, figures.text
    figures = figures.json()
    assert figures["ids_not_held"] == [] and {r["id"] for r in figures["records"]} >= set(records)


def test_the_figures_of_the_traps(client):
    def fig(aid, records):
        answer = client.post("/parking/appeals/%s/figures" % aid, headers=H, json={"grounds": [], "records": records})
        return {r["id"]: r for r in answer.json()["records"]}
    near = fig("PAP-4207", ["PYS-4291"])["PYS-4291"]
    assert near["one_apart"] and not near["plate_same"] and near["covers_place_and_time"] and not near["covers"]
    late = fig("PAP-4209", ["PYS-4292"])["PYS-4292"]
    assert late["plate_same"] and late["minutes_end_to_notice"] == 11 and not late["within_grace"] and not late["covers"]
    sign = fig("PAP-4208", ["SGN-4289"])["SGN-4289"]
    assert sign["damaged_before"] and sign["days_damaged_before_notice"] == 2
    badge = fig("PAP-4210", ["PMT-4274"])["PMT-4274"]
    assert badge["plate_same"] and not badge["valid_on_the_day"] and not badge["covers"]
    stamps = fig("PAP-4209", ["PHR-4259"])["PHR-4259"]["stamps"]
    assert stamps[0]["stamp"] == "14:12" and stamps[0]["minutes_to_notice"] == 19


def test_the_save_refuses_a_quote_not_in_its_source_and_an_id_not_held(client):
    row = {"item": "GR-2 A valid permit or ticket", "what_the_records_show": "The session ended.", "source": "PAP-4209, PYS-4292",
           "mark": "not supported", "quote": "Ended: 14:20"}
    body = {"rows": [row], "proposal": "for the appeals officer, the records cannot settle a ground"}
    assert client.post("/parking/appeals/PAP-4209/recommendations", headers=H, json=body).status_code == 200
    bad = dict(row, quote="Ended: 14:40")
    answer = client.post("/parking/appeals/PAP-4209/recommendations", headers=H, json=dict(body, rows=[bad]))
    assert answer.status_code == 422 and "not in the appeal or a record it cites" in answer.text
    bad = dict(row, source="PYS-4299")
    answer = client.post("/parking/appeals/PAP-4209/recommendations", headers=H, json=dict(body, rows=[bad]))
    assert answer.status_code == 422 and "PYS-4299" in answer.text

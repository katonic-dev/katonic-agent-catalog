"""The licensing system, the business setup part: an enquiry from a resident who wants to open a business, read with the
resident's words, the premises as recorded with their history and the words of every rule; the premises and the business
setup guide; the figures of a plan (fees, usual times, earliest starts and the order); and the setup pack saved as a draft
for the business support officer, with every refusal. The right answers kept with the seed are proved here too: every
passage a right answer cites is in its section letter for letter, and every total it states is the figures operation's."""
import pytest

from municipality_demo.seed_licensing_setup import (BUILDING, CHANGE, INSPECTION, LICENCE, PROPOSALS, RIGHT_ANSWERS, SIGN,
                                                    SETUP_GUIDE, STEPS)
from conftest import H

ENQ = "/licensing/business-setup/enquiries"


def get(client, path, status=200, **params):
    r = client.get(path, headers=H, params=params)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(path, headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def ask_steps(eid):
    plan = RIGHT_ANSWERS[eid]["plan"]
    return [{"step": s, "kind": plan[s]["kind"], "after": plan[s]["after"]} for s in STEPS
            if s in plan and plan[s]["answer"] == "needed"]


def test_the_enquiry_reads_plain_and_with_its_texts(client):
    plain = get(client, f"{ENQ}/BSE-6101")
    assert plain["premises_id"] == "PRM-1181" and "rules" not in plain and plain["documents"][0]["document_id"] == "BSD-6101-1"
    full = get(client, f"{ENQ}/BSE-6101", with_texts="true")
    assert full["premises"]["history"][0]["id"] == "BSH-6101-1"
    assert {"ZR-8", "PG-9", "LR-1", "IS-5", "BSG-7"} <= set(full["rules"])
    assert get(client, f"{ENQ}/BSE-6105", with_texts="true")["premises"] is None


def test_an_enquiry_or_premises_not_held_is_a_404_that_writes_out_the_id(client):
    assert "BSE-6199" in get(client, f"{ENQ}/BSE-6199", 404)["detail"]
    assert "PRM-9999" in get(client, "/licensing/business-setup/premises/PRM-9999", 404)["detail"]


def test_the_premises_and_the_guide(client):
    prem = get(client, "/licensing/business-setup/premises/PRM-1193")
    assert prem["use_last_recorded"] == "food and drink" and [h["id"] for h in prem["history"]] == [
        "BSH-6106-1", "BSH-6106-2", "BSH-6106-3"]
    guide = get(client, "/licensing/business-setup/guide")
    assert [s["id"] for s in guide["items"]] == [s[0] for s in SETUP_GUIDE]


@pytest.mark.parametrize("eid", list(RIGHT_ANSWERS))
def test_every_passage_a_right_answer_cites_is_in_its_section_and_its_total_is_the_figures(client, eid):
    right = RIGHT_ANSWERS[eid]
    rules = get(client, f"{ENQ}/{eid}", with_texts="true")["rules"]
    for p in right["plan"].values():
        sec, words = p["section"]
        assert words in rules[sec], (sec, words)
    for sec, words in right["permits"].values():
        assert words in rules[sec], (sec, words)
    figures = post(client, f"{ENQ}/{eid}/figures", {"steps": ask_steps(eid)})
    assert figures["total_fee"] == right["total"] and right["proposal"] in PROPOSALS


def test_the_figures_of_the_restaurant_in_order(client):
    f = post(client, f"{ENQ}/BSE-6101/figures", {"steps": ask_steps("BSE-6101")})
    assert f["order"] == [CHANGE, SIGN, LICENCE, BUILDING, INSPECTION]
    by = {s["step"]: s for s in f["steps"]}
    assert by[CHANGE]["fee"] == "USD 450.00" and by[LICENCE]["fee"] == "USD 640.00" and by[SIGN]["fee"] == "USD 95.00"
    assert by[INSPECTION]["fee"] == "no fee" and by[INSPECTION]["earliest_start"] == by[BUILDING]["usual_end"]
    assert f["last_step_ends"] == "1 Mar 2027" and f["last_step_ends_iso"] == "2027-03-01"


@pytest.mark.parametrize("steps, said", [
    ([{"step": "licence", "kind": "food business licence"}] * 2, "twice"),
    ([{"step": "licence", "kind": "pub licence"}], "pub licence"),
    ([{"step": "building permit", "kind": "food business licence"}], "kind"),
    ([{"step": "licence", "kind": "food business licence", "after": ["licence"]}], "itself"),
    ([{"step": "licence", "kind": "food business licence", "after": ["building permit"]}], "building permit"),
    ([{"step": "licence", "kind": "food business licence", "after": ["change of use permit"]},
      {"step": "change of use permit", "after": ["licence"]}], "ring"),
])
def test_figures_refuse_a_plan_that_does_not_hold(client, steps, said):
    assert said in str(post(client, f"{ENQ}/BSE-6101/figures", {"steps": steps}, 422))


def test_a_pack_is_a_draft_that_changes_nothing_and_is_not_part_of_the_read(client):
    before = get(client, f"{ENQ}/BSE-6102")
    body = {"rows": [{"part": "Plan", "step": "licence", "what": "A food business licence is needed.", "source": "PG-9",
                      "mark": "needed", "quotes": [{"source": "PG-9", "words": "any business that prepares or sells food"}]}],
            "proposal": PROPOSALS[-1], "summary": "BSE-6102.", "questions_for_the_resident": [], "drafted_by": "a test"}
    saved = post(client, f"{ENQ}/BSE-6102/packs", body)
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert saved["draft"]["for"] == "Rhea Morland, business support officer"
    after = get(client, f"{ENQ}/BSE-6102")
    assert {k: v for k, v in after.items() if k != "packs_on_file"} == {k: v for k, v in before.items() if k != "packs_on_file"}
    assert get(client, f"{ENQ}/BSE-6102/packs")["count"] == 1


@pytest.mark.parametrize("change, said", [
    (lambda r: r.update(source="ZR-99"), "ZR-99"),
    (lambda r: r.update(quotes=[{"source": "PG-9", "words": "every business needs a licence"}]), "not in"),
    (lambda r: r.update(quotes=[{"source": "PG-9", "words": "any business ... food"}]), "three dots"),
    (lambda r: r.update(mark="granted"), "mark"),
])
def test_a_pack_refuses_an_unknown_id_a_quote_not_in_its_source_and_a_mark_off_the_list(client, change, said):
    row = {"part": "Plan", "step": "licence", "what": "x.", "source": "PG-9", "mark": "needed",
           "quotes": [{"source": "PG-9", "words": "any business that prepares or sells food"}]}
    change(row)
    body = {"rows": [row], "proposal": PROPOSALS[-1], "summary": "x.", "questions_for_the_resident": [], "drafted_by": "t"}
    r = client.post(f"{ENQ}/BSE-6102/packs", headers=H, json=body)
    assert r.status_code == 422 and said.lower() in r.text.lower(), r.text

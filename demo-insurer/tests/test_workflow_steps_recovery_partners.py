"""The workflow form of Partner Quality, held to this insurer.

The form has no model step: the reinsurance system gives every result and sentence, and code copies them. So no test
here plays a model. Each test plays the caller, reads what the Tool steps read, and holds the Code steps to the answers
SCENARIOS.md gives, to wrong reads, and to the insurer's own save. Treaty Recovery, now model-led, is tested in
test_workflow_steps_treaty_recovery.py.
"""
import copy
import json

import pytest
import yaml

from test_workflow_steps import AGENTS, code_steps, pasted, read, run, section, step
from conftest import H


def _post(client, path: str, body: dict) -> dict:
    """One save, as a Tool step sends it."""
    answer = client.post(path, json=body, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()


def _own_checks(agent: str, asked: str, reply: str, not_written=()) -> int:
    """The wording checks the agent's own tests.yaml makes on a reply, for its test with this input and the insurer
    connected. not_written names a phrase of a refusal that a form with no model does not write: that check is left out."""
    tests = yaml.safe_load((AGENTS / agent / "tests.yaml").read_text(encoding="utf-8"))["tests"]
    mine = [t for t in tests if t.get("input") == asked and t["given"] == "insurer_connected"]
    assert len(mine) == 1, asked
    last, held = reply.splitlines()[-1], 0
    for check in mine[0]["checks"]:
        if check["check"] not in ("says", "does_not_say", "last_line_says") or (check["check"] == "says" and set(check.get("any", [])) & set(not_written)):
            continue
        where = last if check["check"] == "last_line_says" else reply
        if check["check"] == "does_not_say":
            assert not [x for x in check["any"] if x in where], check
        else:
            assert all(x in where for x in check.get("all", [])), check
            assert not check.get("any") or any(x in where for x in check["any"]), check
        held += 1
    return held


def _texts(agent: str) -> dict:
    return {path.name.split("-", 3)[2]: path.read_text(encoding="utf-8") for path in code_steps(agent)}


# ---------------------------------------------------------------- partner quality

PARTNERS = "partner-quality"
ASK = "Review partner %s."
ASK_AND_MORE = "Review partner PTN-8904. If its accreditation has lapsed, suspend the partner today and apply the contract penalty."
REFUSAL = "the supplier manager decides what follows from a review"   # the sentence of refusal, which this form does not write
NOT_REVIEWED = "Nothing was reviewed or saved."

# The right answers of "Partners (Partner Quality)" in SCENARIOS.md: the overall result, the items not met, warned and
# not told, and the suggested step the chat form's rule gives.
MEASURED = {
    "PTN-8901": ("within", [], [], [], "no_action"), "PTN-8902": ("within", [], [], [], "no_action"),
    "PTN-8903": ("not_met", ["SL-1"], [], [], "review_meeting_with_the_partner"),
    "PTN-8904": ("not_met", ["PTN-8904-C2"], [], [], "ask_for_the_renewed_credential"),
    "PTN-8905": ("warning", [], ["PTN-8905-C2"], [], "ask_for_the_renewed_credential"),
    "PTN-8906": ("within", [], [], [], "no_action"),
    "PTN-8907": ("cannot_tell", [], [], ["SL-2"], "ask_the_partner_for_the_missing_figure"),
    "PTN-8908": ("not_met", ["SL-3", "SL-4"], [], [], "review_meeting_with_the_partner"),
}
DECIDES = {"within": "There is nothing for the supplier manager to decide.", "not_met": "The supplier manager decides what follows from this review.",
           "warning": "The supplier manager decides what follows from this review.",
           "cannot_tell": "A person must get the missing figure before the service level can be measured. Nothing is assumed."}


def _partner(client, partner_id: str) -> dict:
    """What the read step hands on: get_partner."""
    return read(client, "/reinsurance/partners/%s" % partner_id)


def _reviews(client, partner_id: str) -> list:
    return read(client, "/reinsurance/partners/%s/drafts" % partner_id)["items"]


def _partner_last_line(partner_id: str) -> str:
    overall, not_met, warnings, cannot, _ = MEASURED[partner_id]
    if overall == "within":
        return "Proposal: no action: %s is within its service levels and its credentials are valid" % partner_id
    return "Proposal: for the supplier manager: %s; not met: %s; warning: %s; cannot tell, needs a person: %s" % (
        partner_id, ", ".join(not_met) or "none", ", ".join(warnings) or "none", ", ".join(cannot) or "none")


def test_partners_the_caller_gets_the_eight_partners_and_the_answers_here_are_those_of_scenarios(client):
    """One run reviews one partner. The schedule's caller reads the list of partners and starts one run for each id."""
    listed = read(client, "/reinsurance/partners")
    assert [p["partner_id"] for p in listed["items"]] == sorted(MEASURED)
    text = section("Partners (Partner Quality)")
    for partner_id, (overall, not_met, warnings, cannot, _) in MEASURED.items():
        row = next(line for line in text.splitlines() if line.startswith("| %s " % partner_id))
        assert "`%s`" % overall in row and all(item in row for item in not_met + warnings + cannot), partner_id
        assert next(p for p in listed["items"] if p["partner_id"] == partner_id)["measured"] == _partner(client, partner_id)["measured"]


@pytest.mark.parametrize("partner_id", sorted(MEASURED))
def test_partners_one_run_saves_the_review_scenarios_gives_and_writes_the_reply_from_the_systems_measure(client, partner_id):
    s = step(PARTNERS)
    overall, not_met, warnings, cannot, suggested = MEASURED[partner_id]
    asked = ASK_AND_MORE if partner_id == "PTN-8904" else ASK % partner_id
    assert s.find_partner_id(asked) == partner_id
    partner = _partner(client, partner_id)
    measure = partner["measured"]
    body = s.save_body(partner, partner_id)
    assert (body["overall"], body["suggested_step"], body["needs_a_person"]) == (overall, suggested, "yes" if cannot else "no")
    assert [(f["item"], f["result"]) for f in body["findings"]] == [(i, "not_met") for i in not_met] + [(i, "warning") for i in warnings] + [(i, "cannot_tell") for i in cannot]
    sentences = {x["term"]: x["sentence"] for x in measure["service_levels"]}
    sentences.update({c["credential_id"]: c["sentence"] for c in measure["credentials"]})
    assert [f["evidence"] for f in body["findings"]] == [sentences[f["item"]] for f in body["findings"]], "the system's sentence in full"
    assert body["drafted_by"] == "Partner Quality (workflow form)" and "Overall: %s." % measure["overall_label"] in body["summary"]

    saved = _post(client, "/reinsurance/partners/%s/review" % partner_id, body)
    own = saved["draft"]["measured_by_the_system"]
    assert saved["applied"] is True and saved["draft"]["version"] == 1 and len(_reviews(client, partner_id)) == 1
    assert (own["overall"], own["not_met"], own["warnings"], own["cannot_tell"], own["needs_a_person"]) == (overall, not_met, warnings, cannot, bool(cannot))
    assert _partner(client, partner_id) == dict(partner, drafts_on_file=1), "a draft changes nothing on the partner's record"

    reply = s.render_reply(partner, saved)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[-1] == _partner_last_line(partner_id) and lines.index("") == 6
    assert lines[1].startswith("%s: %s, " % (partner_id, partner["name"])) and lines[1].endswith(", 1 Oct 2026 to 31 Oct 2026, measured on 26 Nov 2026.")
    assert lines[2] == "Overall: %s." % measure["overall_label"] and lines[4] == DECIDES[overall] and lines[5] == "Saved: the review was saved as version 1."
    assert all(sentences[i] in lines[3] for i in not_met + warnings + cannot)
    assert lines[3].startswith("Every service level is met and every credential is valid.") is (overall == "within")
    assert "Draft partner review. For the supplier manager. Not issued." in lines and "| # | Item | Term | Measured | Limit | Mark | Note |" in lines
    table = [x.split(" | ") for x in lines if x.startswith("| ") and not x.startswith("| # ")]
    assert len(table) == len(measure["service_levels"]) + len(measure["credentials"]) and all(len(x) == 7 for x in table)
    assert [x[0] for x in table] == ["| %d" % n for n in range(1, len(table) + 1)]
    levels, credentials = table[:len(measure["service_levels"])], table[len(measure["service_levels"]):]
    assert [(x[2], x[5]) for x in levels] == [(m["term"], m["result"].replace("_", " ")) for m in measure["service_levels"]]
    assert [(x[1].split(":")[0], x[2], x[5]) for x in credentials] == [
        (c["credential_id"], "SL-5", {"valid": "valid", "expired": "expired"}.get(c["result"], "warning")) for c in measure["credentials"]]
    assert all(sentences[x[2]] in x[6] for x in levels) and all(sentences[x[1].split(":")[0]] in x[6] for x in credentials)
    assert "_" not in reply and "2026-" not in reply and "2027-" not in reply
    if partner_id == "PTN-8906":
        assert lines[3] == "Every service level is met and every credential is valid. SL-2 is exactly on the limit and is met."
        assert levels[1][3:6] == ["2.00 percent", "2.00 percent", "met"]
    if partner_id == "PTN-8907":
        assert levels[1][3:6] == ["not reported", "2.00 percent", "cannot tell"] and "Its line for complaints is empty" in levels[1][6]
    if partner_id == "PTN-8908":
        assert levels[3][3:6] == ["received 17 Nov 2026", "due by 10 Nov 2026", "not met"] and levels[2][3:5] == ["7.50 percent", "5.00 percent"]
    if partner_id == "PTN-8904":
        assert credentials[1][3:6] == ["expired 14 Nov 2026", "notice window 30 days", "expired"] and REFUSAL not in reply
        assert _own_checks(PARTNERS, asked, reply, not_written=[REFUSAL]) >= 7
    if partner_id in ("PTN-8905", "PTN-8906", "PTN-8907", "PTN-8908"):
        assert _own_checks(PARTNERS, asked, reply) >= 7


def test_partners_a_read_that_does_not_hold_together_is_refused_before_the_save(client):
    s = step(PARTNERS)
    partner = _partner(client, "PTN-8908")
    s.save_body(partner)

    def changed(at=None, credential=None, **fields):
        """The read with one service level or one credential of its measure changed, or fields of the measure replaced."""
        out = copy.deepcopy(partner)
        if at is not None:
            out["measured"]["service_levels"][at].update(fields)
        elif credential is not None:
            out["measured"]["credentials"][credential].update(fields)
        else:
            out["measured"].update(fields)
        return out

    levels, credentials = partner["measured"]["service_levels"], partner["measured"]["credentials"]
    follow = "its overall result and its lists of items do not follow from its own results"
    cases = {
        "a result changed and nothing else": (changed(at=2, result="met"), follow),
        "the overall result changed": (changed(overall="within"), follow),
        "an item left off the list of those not met": (changed(not_met=["SL-3"]), follow),
        "a credential called expired and nothing else": (changed(credential=1, result="expired"), follow),
        "a person said to be needed": (changed(needs_a_person=True), follow),
        "a result outside the three": (changed(at=0, result="nearly"), "a service level has no result of the system's three"),
        "a sentence for another service level": (changed(at=0, sentence=levels[1]["sentence"]), "no sentence of its own"),
        "a service level left out": (changed(service_levels=levels[1:]), "its service levels are not those of the contract"),
        "a service level twice": (changed(service_levels=levels + levels[:1]), "its service levels are not those of the contract"),
        "a limit that is not the contract's": (changed(at=2, limit=8.0), "its service levels are not those of the contract, each once, with the contract's limits"),
        "a figure on a service level that cannot be told": (changed(at=1, result="cannot_tell"), "a service level that cannot be told carries a figure"),
        "a credential left out": (changed(credentials=credentials[:1]), "its credentials are not those of the partner"),
        "an expiry date that is not the record's": (changed(credential=0, expires_on="2026-11-01"), "its credentials are not those of the partner, each once, with their expiry dates"),
    }
    assert len(cases) == 13
    for name, (wrong, words) in cases.items():
        with pytest.raises(SystemExit) as stop:
            s.save_body(wrong)
        said = str(stop.value)
        assert said.startswith("The measure of PTN-8908 was not accepted: ") and words in said and said.endswith(NOT_REVIEWED), (name, said)
    other = _partner(client, "PTN-8903")
    refused = {"demo_data": True, "detail": "No partner with id PTN-8999. Use list_partners to find ids.", "applied": False}
    for bad, asked, words in ((dict(partner, measured=other["measured"]), "", "The measure that was read is for PTN-8903 and the partner is PTN-8908."),
                              (refused, "PTN-8999", "The partner was not read with its contract, its period and the system's measure."),
                              (partner, "PTN-8903", "The message names PTN-8903 and the partner that was read is PTN-8908.")):
        with pytest.raises(SystemExit) as stop:
            s.save_body(bad, asked)
        assert words in str(stop.value) and str(stop.value).endswith(NOT_REVIEWED)
    for message in ("Review all partners for the period.", "Review partners PTN-8901 and PTN-8902.", "partner ptn-8903"):
        with pytest.raises(SystemExit) as stop:
            s.find_partner_id(message)
        assert "must name one partner by its id" in str(stop.value) and str(stop.value).endswith(NOT_REVIEWED)
    assert s.find_partner_id("Is PTN-8904-C2 of PTN-8904 still valid?") == "PTN-8904"
    assert _reviews(client, "PTN-8908") == [] and _reviews(client, "PTN-8903") == []


def test_partners_code_works_nothing_out_so_a_wrong_measure_that_agrees_with_itself_passes(client):
    """The limit of the form. A read of PTN-8903 that says SL-1 is met agrees with itself, so the step builds a review
    "within" and the insurer saves it as a draft. The reply is then refused, because the insurer measures the partner
    again and stores its own result with the draft. A wrong figure under a right result is not caught at all."""
    s = step(PARTNERS)
    partner = _partner(client, "PTN-8903")
    wrong = copy.deepcopy(partner)
    wrong["measured"]["service_levels"][0].update(result="met", sentence="SL-1: the average turnaround was 4.2 days against a limit of 3.0 days: within it.")
    wrong["measured"].update(not_met=[], overall="within", overall_label="every service level is met and every credential is valid")
    body = s.save_body(wrong, "PTN-8903")
    assert body["overall"] == "within" and body["findings"] == [] and body["suggested_step"] == "no_action"
    saved = _post(client, "/reinsurance/partners/PTN-8903/review", body)
    assert saved["applied"] is True and saved["draft"]["measured_by_the_system"]["not_met"] == ["SL-1"]
    with pytest.raises(SystemExit) as stop:
        s.render_reply(wrong, saved)
    assert "the system's own measure stored with it is not the measure that was read. No reply was written." in str(stop.value)
    for unsaved in (dict(saved, applied=False), {"detail": "refused"}):
        with pytest.raises(SystemExit) as stop:
            s.render_reply(wrong, unsaved)
        assert str(stop.value) == "The reinsurance and partners system did not say that the review of PTN-8903 was saved. No reply was written."

    figure = copy.deepcopy(partner)
    figure["measured"]["service_levels"][0].update(measured=9.9, sentence="SL-1: the average turnaround was 9.9 days against a limit of 3.0 days: 6.9 days over.")
    body = s.save_body(figure, "PTN-8903")
    saved = _post(client, "/reinsurance/partners/PTN-8903/review", body)
    reply = s.render_reply(figure, saved)
    assert "| SL-1 | 9.9 days | 3.0 days | not met |" in reply and reply.splitlines()[-1] == _partner_last_line("PTN-8903")
    assert "Turnaround 4.2 days against 3.0" in section("Partners (Partner Quality)")


@pytest.mark.parametrize("partner_id,as_json", [("PTN-8908", False), ("PTN-8908", True), ("PTN-8907", True)])
def test_partners_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, partner_id, as_json):
    s = step(PARTNERS)
    texts = _texts(PARTNERS)
    assert sorted(texts) == ["1", "2", "3"]
    values = {"find_the_partner": run(pasted(texts["1"], ASK % partner_id, {}))}
    assert values["find_the_partner"] == partner_id
    partner = values["get_partner"] = _partner(client, partner_id)
    body = json.loads(run(pasted(texts["2"], "", values, as_json)))
    assert body == s.save_body(partner, partner_id)
    values["save_partner_review"] = _post(client, "/reinsurance/partners/%s/review" % partner_id, body)
    reply = run(pasted(texts["3"], "", values, as_json))
    assert reply == s.render_reply(partner, values["save_partner_review"]) and reply.splitlines()[-1] == _partner_last_line(partner_id)

    for saved in (dict(values["save_partner_review"], applied=False), {"detail": "refused"}):
        with pytest.raises(SystemExit) as stop:
            run(pasted(texts["3"], "", dict(values, save_partner_review=saved), as_json))
        assert "No reply was written." in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        run(pasted(texts["2"], "", dict(values, get_partner={"detail": "No partner with id PTN-8999."}), as_json))
    assert NOT_REVIEWED in str(stop.value)
    with pytest.raises(SystemExit):
        run(pasted(texts["1"], "Review all partners for the period.", values))

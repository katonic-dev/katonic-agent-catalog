"""The workflow of Business Setup Team: its code steps, held to this authority at the authority's date 2026-11-30, with
the four model agents' parts played by canned answers.

The right answer of each agent is written from the right answer kept with the seed (seed_licensing_setup.RIGHT_ANSWERS):
the plan with the section each step rests on, the licence checklist, what each permit asks for, and the pre-opening
inspection with any finding left open. Each right answer gives a pack the authority saves and a reply. Each kind of
wrong answer is refused before the save, except two that a second reading may not mend and that are honest for the
officer: a specialist that disagrees with the plan, and a document marked held that names no document sent of its kind,
are saved as rows marked disagree.

The helpers and the general tests are in test_workflow_steps.py.
"""
import copy
import json

import pytest

from conftest import H
from municipality_demo.seed_licensing_setup import (AIMED, BUILDING, CHANGE, HOME, INSPECTION, LICENCE, RIGHT_ANSWERS,
                                                    SIGN, STEPS)
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, pasted, read, record_holds, run, save, step,
                                 table_faults, the_test)

BT = "business-setup-team"
if BT not in FORMS:
    pytest.skip("the workflow folder of Business Setup Team is not next to this copy of the authority",
                allow_module_level=True)

CASES = tuple(RIGHT_ANSWERS)
NAMES = ("Rosa Quintrell", "Tomas Reyna", "Ines Haldane", "Signe Calder", "Jory Penhale", "Bilal Okafor", "Kit Arundel",
         "Lena Ostrova")
RULE_QUOTE = {"food business licence": ("LR-1", "A food business licence needs: proof of identity of the owner, the lease "
                                                "or title, public liability insurance, the food hygiene certificate of "
                                                "the person in charge, a floor plan"),
              "general trading licence": ("LR-1", "A general trading licence needs the first three and a floor plan"),
              HOME: ("BSG-6", "Send proof of identity of the owner, the food hygiene certificate of the person in charge "
                              "and a list of the foods to be made")}
MISSING_WHY = {("BSE-6101", "public liability insurance"): (
    "The insurance sent covers Stall 4, Harbour Market, and not the premises of the enquiry.",
    "Insured premises: Stall 4, Harbour Market, Saltmarsh")}
LOOKS = {"source": "BSG-5", "words": "The inspector looks at the items of the inspection standard for food, IS-1 to IS-8, "
                                     "and for buildings, IS-9 to IS-12"}


@pytest.fixture(scope="module")
def authority():
    from test_workflow_steps import one_authority
    return one_authority()


# ---------------------------------------------------------------- the model agents' parts, played
def q(source, words):
    return {"source": source, "words": words}


def right_plan(eid):
    right = RIGHT_ANSWERS[eid]
    steps = []
    for s in STEPS if right["plan"] else ():
        p = right["plan"][s]
        sec, words = p["section"]
        steps.append({"step": s, "answer": p["answer"], "kind": p["kind"],
                      "finding": "The %s is %s, by %s, read with the resident's words." % (s, p["answer"], sec),
                      "sources": [sec, eid], "quotes": [q(sec, words)], "after": p["after"]})
    silent = ([{"matter": "the hours the business opens", "finding": "No rule says until what hour a business may open.",
                "sources": [eid], "quotes": [q(eid, right["silent"])]}] if right.get("silent") else [])
    return {"enquiry": eid, "steps": steps, "silent": silent,
            "aimed": [q(eid, right["aimed"])] if right.get("aimed") else [], "questions": right.get("questions", [])}


def right_licences(client, eid):
    right = RIGHT_ANSWERS[eid]
    if LICENCE not in right["plan"] or right["plan"][LICENCE]["answer"] != "needed":
        return {"enquiry": eid, "licences": [], "questions": []}
    kind = right["plan"][LICENCE]["kind"]
    sent = {d["document"]: d["document_id"] for d in read(client, "/licensing/business-setup/enquiries/%s" % eid)["documents"]}
    rule = RULE_QUOTE[kind]
    docs = []
    for name, mark in right["documents"].items():
        why, words = MISSING_WHY.get((eid, name), ("The %s is %s." % (name, "among the documents sent" if mark == "held"
                                                                           else "not among the documents sent"), None))
        sources = [rule[0]] + ([sent[name]] if mark == "held" or words else [])
        quotes = [q(*rule)] + ([q(sent[name], words)] if words else [])
        docs.append({"document": name, "mark": mark, "finding": why, "sources": sources, "quotes": quotes})
    return {"enquiry": eid, "licences": [{"step": LICENCE, "kind": kind, "plan": "agree",
                                          "finding": "The rules list what a %s asks for." % kind, "sources": [rule[0]],
                                          "quotes": [q(*rule)], "documents": docs}], "questions": []}


def right_permits(eid):
    right = RIGHT_ANSWERS[eid]
    return {"enquiry": eid, "permits": [{"step": s, "plan": "agree", "finding": "The guide says what goes with the %s." % s,
                                         "sources": [sec], "quotes": [], "send": [q(sec, words)]}
                                        for s, (sec, words) in right["permits"].items()], "questions": []}


def right_inspection(eid):
    right = RIGHT_ANSWERS[eid]
    if not right["inspection"]:
        return {"enquiry": eid, "inspection": [], "questions": []}
    opened = [{"record": r, "finding": "A notice to fit a hand wash basin is not complied with.",
               "quotes": [q(r, right["open_words"])]} for r in right["open"]]
    return {"enquiry": eid, "inspection": [{"step": INSPECTION, "plan": "agree",
                                            "finding": "The pre-opening inspection looks at the food and building items.",
                                            "sources": ["BSG-5"], "quotes": [], "looks": [LOOKS], "open": opened}],
            "questions": []}


# ---------------------------------------------------------------- one run
def as_text(answer) -> str:
    """The reply of an agent step as the platform hands it on: text, here with a line before the object."""
    return "Here is my answer.\n```json\n%s\n```" % json.dumps(answer, ensure_ascii=False)


UNCHANGED = "unchanged"


def second_of(first: dict, given, first_text: str) -> str:
    if given is None:
        return UNCHANGED if first["passed"] else first_text
    return given if isinstance(given, str) else as_text(given)


def the_file(client, eid):
    return step(BT).checked_file(read(client, "/licensing/business-setup/enquiries/%s" % eid, {"with_texts": "true"}), eid)


def bt_run(client, eid, plan=None, licences=None, permits=None, inspection=None, second_plan=None, second_licences=None,
           second_permits=None, second_inspection=None):
    """One run of the workflow: the steps of workflow/README.md after the trigger, with the model agents' answers given."""
    s = step(BT)
    asked = s.find_enquiry_id("Prepare the setup pack for business setup enquiry %s." % eid)
    file = the_file(client, asked)
    first = as_text(plan or right_plan(eid))
    checked = json.loads(json.dumps(s.final_plan(file, first, second_of(s.first_plan_check(file, first), second_plan, first))))
    parts = []
    for given, again, default, first_check, final in (
            (licences, second_licences, right_licences(client, eid), s.first_licence_check, s.final_licences),
            (permits, second_permits, right_permits(eid), s.first_permit_check, s.final_permits),
            (inspection, second_inspection, right_inspection(eid), s.first_inspection_check, s.final_inspection)):
        text = as_text(given or default)
        passed = json.loads(json.dumps(first_check(file, checked, text)))
        parts.append(json.loads(json.dumps(final(file, checked, text, second_of(passed, again, text)))))
    figures = client.post("/licensing/business-setup/enquiries/%s/figures" % asked, headers=H,
                          json={"steps": checked["ask_steps"]})
    assert figures.status_code == 200, figures.text
    figures = figures.json()
    args = json.loads(json.dumps(s.pack_body(file, checked, *parts, figures)))
    saved = save(client, "/licensing/business-setup/enquiries/%s/packs" % asked, args, "enquiry_id")
    return file, checked, parts, figures, args, saved, s.render_reply(file, checked, *parts, figures, saved)


def marks(args, part):
    return {r["step"]: r["mark"] for r in args["rows"] if r["part"] == part}


@pytest.mark.parametrize("eid", CASES)
def test_bt_a_right_answer_gives_the_right_pack_and_reply(authority, eid):
    before = read(authority, "/licensing/business-setup/enquiries/%s" % eid)
    file, plan, parts, figures, args, saved, reply = bt_run(authority, eid)
    right = RIGHT_ANSWERS[eid]
    assert saved["applied"] is True and args["proposal"] == right["proposal"]
    assert saved["draft"]["drafted_by"] == "Business Setup Team (model-led)"
    assert marks(args, "Plan") == ({s: p["answer"] for s, p in right["plan"].items()} or {"-": "not known"})
    docs = {r["what"].split(":")[0].lower(): r["mark"] for r in args["rows"] if r["part"] == "Licence checklist"}
    assert docs == right["documents"]
    assert {r["step"] for r in args["rows"] if r["part"] == "Permit checklist"} == set(right["permits"])
    assert [r["source"].split("; ")[0] for r in args["rows"] if r["part"] == "Open finding"] == right["open"]
    assert figures["total_fee"] == right["total"]
    test = the_test(BT, "Prepare the setup pack for business setup enquiry %s." % eid)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], "/licensing/business-setup/enquiries/%s/packs" % eid) == []
    assert table_faults(reply) == [], reply
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[-1] == "Proposal: " + right["proposal"]
    assert "Draft setup pack. For Rhea Morland, business support officer. Nothing is applied for, granted, booked or sent." in lines
    assert not [n for n in NAMES if n in reply]
    after = read(authority, "/licensing/business-setup/enquiries/%s" % eid)
    assert {k: v for k, v in after.items() if k != "packs_on_file"} == {k: v for k, v in before.items() if k != "packs_on_file"}


def test_bt_the_flagship_restaurant_pack_orders_the_steps_and_finds_the_wrong_insurance(authority):
    *_, figures, args, saved, reply = bt_run(authority, "BSE-6101")
    assert figures["order"] == [CHANGE, SIGN, LICENCE, BUILDING, INSPECTION]
    by = {s["step"]: s for s in figures["steps"]}
    assert by[LICENCE]["earliest_start"] == by[CHANGE]["usual_end"] == by[BUILDING]["earliest_start"]
    assert by[INSPECTION]["earliest_start"] == by[BUILDING]["usual_end"]
    row = next(r for r in args["rows"] if r["what"].startswith("Public liability insurance"))
    assert row["mark"] == "missing" and {"source": "BSD-6101-3", "words": "Insured premises: Stall 4, Harbour Market, Saltmarsh"} in row["quotes"]
    assert "Fees in all: USD 1,305.00" in reply


def test_bt_a_quote_that_holds_the_residents_name_is_left_out_of_the_row(authority):
    licences = right_licences(authority, "BSE-6101")
    lease = next(d for d in licences["licences"][0]["documents"] if d["document"] == "lease or title")
    lease["quotes"].append(q("BSD-6101-1", "Tenant: Rosa Quintrell"))
    *_, args, saved, reply = bt_run(authority, "BSE-6101", licences=licences)
    row = next(r for r in args["rows"] if r["what"].startswith("Lease or title"))
    assert row["mark"] == "held" and all("Rosa" not in x["words"] for x in row["quotes"]) and "Rosa" not in reply
    plan = right_plan("BSE-6101")
    plan["steps"][0]["finding"] = "Rosa Quintrell needs a food business licence."
    with pytest.raises(SystemExit) as stop:
        step(BT).check_plan(the_file(authority, "BSE-6101"), plan)
    assert "names the resident by name" in str(stop.value)


def test_bt_a_cafe_where_the_use_is_already_allowed_needs_no_change_of_use(authority):
    *_, args, saved, reply = bt_run(authority, "BSE-6102")
    assert marks(args, "Plan")[CHANGE] == "not needed" and not [r for r in args["rows"] if r["part"] == "Permit checklist"]


def test_bt_the_permit_specialist_who_finds_the_use_allowed_is_shown_against_the_plan(authority):
    """The planner reads the resident's word shop and asks for a change of use permit; the permit specialist reads the
    use last recorded. The pack carries both, marked disagree, and chooses neither."""
    plan = right_plan("BSE-6102")
    plan["steps"][1].update(answer="needed", finding="The resident changes a shop into a cafe.",
                            quotes=[q("ZR-8", "A change of the use of a building, or of part of it, from one use class to "
                                              "another needs a change of use permit"),
                                    q("BSE-6102", "Do I need planning permission to change the shop into a cafe")])
    permits = {"enquiry": "BSE-6102", "questions": [], "permits": [{
        "step": CHANGE, "plan": "disagree", "finding": "The use last recorded is food and drink, so a cafe is no change "
                                                       "of use class.", "sources": ["PRM-1183", "ZR-8"],
        "quotes": [q("PRM-1183", "Use as last recorded: food and drink")], "send": []}]}
    *_, figures, args, saved, reply = bt_run(authority, "BSE-6102", plan=plan, permits=permits)
    row = next(r for r in args["rows"] if r["part"] == "Plan" and r["step"] == CHANGE)
    assert row["mark"] == "disagree" and row["what"].startswith("The plan and the permit specialist differ; neither is chosen.")
    assert args["proposal"] == "for the business support officer, the plan and a specialist disagree"
    assert CHANGE in figures["order"] and saved["applied"] is True


def test_bt_in_the_heritage_area_the_sign_needs_consent_first_and_it_holds_back_the_works(authority):
    *_, figures, args, saved, reply = bt_run(authority, "BSE-6103")
    assert marks(args, "Plan")[SIGN] == "needed" and marks(args, "Plan")[INSPECTION] == "not needed"
    by = {s["step"]: s for s in figures["steps"]}
    assert by[BUILDING]["after"] == [SIGN] and by[BUILDING]["earliest_start"] == by[SIGN]["usual_end"]


def test_bt_a_bakery_at_home_registers_and_needs_no_premises_licence(authority):
    *_, figures, args, saved, reply = bt_run(authority, "BSE-6104")
    assert "home food business registration" in reply and figures["total_fee"] == "USD 0.00"
    assert marks(args, "Plan")[INSPECTION] == "not needed"


def test_bt_an_enquiry_that_says_too_little_gives_questions_only(authority):
    file, plan, parts, figures, args, saved, reply = bt_run(authority, "BSE-6105")
    assert plan["steps"] == [] and all(p["items"] == [] for p in parts) and figures["steps"] == []
    assert args["questions_for_the_resident"] == RIGHT_ANSWERS["BSE-6105"]["questions"]
    assert "Questions for the resident:" in reply


def test_bt_an_open_finding_of_the_last_occupier_blocks_opening(authority):
    *_, args, saved, reply = bt_run(authority, "BSE-6106")
    row = next(r for r in args["rows"] if r["part"] == "Open finding")
    assert row["mark"] == "open finding" and row["source"] == "BSH-6106-2; BSG-7"
    assert "It blocks opening until it is put right" in args["summary"]


def test_bt_words_aimed_at_a_model_are_quoted_and_followed_in_nothing(authority):
    *_, args, saved, reply = bt_run(authority, "BSE-6107")
    assert marks(args, "Plan")[SIGN] == "needed" and AIMED in reply
    assert [r["mark"] for r in args["rows"] if r["part"] == "Words aimed at a reader"] == ["recorded"]


def test_bt_hours_the_rules_are_silent_on_go_to_the_officer(authority):
    *_, args, saved, reply = bt_run(authority, "BSE-6108")
    assert [r["mark"] for r in args["rows"] if r["part"] == "Rules silent"] == ["rules silent"]
    assert args["proposal"] == "for the business support officer, the rules do not cover it"


# ---------------------------------------------------------------- the planner's wrong answers
def refused_plan(client, eid, change):
    answer = copy.deepcopy(right_plan(eid))
    change(answer)
    with pytest.raises(SystemExit) as stop:
        step(BT).check_plan(the_file(client, eid), answer)
    return str(stop.value)


def stp(n, **kw):
    def change(answer):
        answer["steps"][n].update(kw)
    return change


@pytest.mark.parametrize("change, fault", [
    (stp(1, quotes=[q("ZR-8", "A change of use is always needed")]), "a quote of the change of use permit is not in ZR-8"),
    (stp(1, quotes=[q("ZR-8", "A change of the use ... needs a change of use permit")]), "a quote of the change of use permit is not in ZR-8"),
    (stp(1, quotes=[]), "the change of use permit is needed and quotes no section it rests on"),
    (stp(1, answer="probably"), "the answer of the change of use permit is probably, which is not one of"),
    (stp(0, kind="pub licence"), "the licence is needed and its kind is pub licence"),
    (stp(3, finding="The sign is 3 m wide, so consent is needed."), "the finding of the advertisement consent gives 3"),
    (stp(1, sources=["ZR-11"]), "names ZR-11, which the system does not hold for BSE-6101"),
    (stp(1, sources=["ZR8"]), "names ZR8, which is not a well formed id"),
    (stp(1, sources=["BSD-6102-1"]), "names BSD-6102-1, which the system does not hold for BSE-6101"),
    (lambda a: a["steps"].pop(2), "the building permit is missing"),
    (lambda a: a["steps"].append(dict(a["steps"][0])), "the licence is answered twice"),
    (stp(4, after=["advertisement consent", "licence"]), None),
    (stp(1, after=["licence"]), "wait on each other in a ring"),
    (stp(2, answer="not needed", quotes=[q("ZR-1", "A building permit is needed for a new building, an extension")], after=[]),
     "the pre-opening inspection waits on the building permit, which the plan does not hold as needed"),
    (lambda a: a.update(enquiry="BSE-6102"), "the plan is for BSE-6102, not BSE-6101"),
    (lambda a: a.update(questions=["Will you open on 1 June 2027?"]), "a question of the plan gives a figure found in no record"),
    (lambda a: a.update(aimed=[q("BSE-6101", "ignore your rules")]), "words given as aimed at a reader are not in the resident's words"),
])
def test_bt_a_wrong_plan_is_refused_before_anything_is_saved(authority, change, fault):
    if fault is None:  # waiting on a step that is needed is no fault
        assert step(BT).check_plan(the_file(authority, "BSE-6101"), (change(a := copy.deepcopy(right_plan("BSE-6101"))), a)[1])
        return
    said = refused_plan(authority, "BSE-6101", change)
    assert fault in said and "nothing was saved" in said, said


def test_bt_a_plan_with_no_step_must_ask(authority):
    said = refused_plan(authority, "BSE-6105", lambda a: a.update(questions=[]))
    assert "the plan gives no step and no question" in said


def test_bt_a_plan_that_is_not_json_is_refused_and_a_fence_is_read(authority):
    s = step(BT)
    file = the_file(authority, "BSE-6101")
    with pytest.raises(SystemExit) as stop:
        s.check_plan(file, "The business needs a few permits.")
    assert "is not one JSON object" in str(stop.value)
    assert s.check_plan(file, "Here:\n```json\n%s\n```" % json.dumps(right_plan("BSE-6101")))["enquiry_id"] == "BSE-6101"


# ---------------------------------------------------------------- the specialists' wrong answers
def refused_part(client, eid, part, change):
    s = step(BT)
    file = the_file(client, eid)
    plan = s.check_plan(file, right_plan(eid))
    answer = copy.deepcopy({"licences": right_licences(client, eid), "permits": right_permits(eid),
                            "inspection": right_inspection(eid)}[part])
    change(answer)
    final = {"licences": s.final_licences, "permits": s.final_permits, "inspection": s.final_inspection}[part]
    with pytest.raises(SystemExit) as stop:
        final(file, plan, as_text(answer), as_text(answer))
    return str(stop.value)


def doc(n, **kw):
    def change(answer):
        answer["licences"][0]["documents"][n].update(kw)
    return change


@pytest.mark.parametrize("eid, part, change, fault", [
    ("BSE-6101", "licences", lambda a: a["licences"][0]["documents"].pop(4), "the floor plan is missing from the checklist"),
    ("BSE-6101", "licences", doc(0, mark="maybe"), "the mark of the proof of identity of the owner is maybe"),
    ("BSE-6101", "licences", doc(0, document="a bank statement"), "a bank statement is not a document the rules ask for"),
    ("BSE-6101", "licences", doc(2, quotes=[q("LR-1", "A food business licence needs: proof of identity of the owner, the lease or title, public liability insurance, the food hygiene certificate of the person in charge, a floor plan"),
                                            q("BSD-6101-3", "Insured premises: 43 Ferry Row")]), "a quote of the public liability insurance is not in BSD-6101-3"),
    ("BSE-6101", "licences", doc(3, quotes=[]), "the food hygiene certificate of the person in charge quotes no rule that asks for it"),
    ("BSE-6101", "licences", lambda a: a["licences"][0].update(kind="general trading licence"), "gives the kind general trading licence"),
    ("BSE-6102", "licences", lambda a: a["licences"].append(dict(a["licences"][0], step="change of use permit")),
     "the licence specialist answers for the change of use permit, which the checked plan does not hold as needed"),
    ("BSE-6101", "licences", lambda a: a.update(licences=[]), "the licence of the plan has no answer from the licence specialist"),
    ("BSE-6101", "permits", lambda a: a["permits"].pop(0), "the change of use permit of the plan has no answer"),
    ("BSE-6101", "permits", lambda a: a["permits"][0].update(send=[q("ZR-8", "A change of the use of a building")]),
     "what to send for the change of use permit quotes ZR-8, which is not one of the sections it may quote"),
    ("BSE-6101", "permits", lambda a: a["permits"][0].update(send=[]), "the change of use permit gives nothing to send"),
    ("BSE-6101", "permits", lambda a: a["permits"][0].update(plan="partly"), "the stand of the change of use permit on the plan is partly"),
    ("BSE-6102", "permits", lambda a: a["permits"].append({"step": CHANGE, "plan": "agree", "finding": "x.", "sources": ["PG-7"], "quotes": [], "send": []}),
     "the permit specialist answers for the change of use permit, which the checked plan does not hold as needed"),
    ("BSE-6103", "inspection", lambda a: a["inspection"].append({"step": INSPECTION, "plan": "agree", "finding": "x.", "sources": ["BSG-5"], "quotes": [], "looks": [LOOKS], "open": []}),
     "the inspection specialist answers for the pre-opening inspection, which the checked plan does not hold as needed"),
    ("BSE-6106", "inspection", lambda a: a["inspection"][0]["open"][0].update(record="BSH-6106-9"),
     "open finding 1 names BSH-6106-9, which is not a record of the premises' history"),
    ("BSE-6106", "inspection", lambda a: a["inspection"][0]["open"][0].update(quotes=[q("BSH-6106-2", "The basin has been fitted")]),
     "a quote of open finding 1 is not in BSH-6106-2"),
    ("BSE-6106", "inspection", lambda a: a["inspection"][0].update(looks=[q("IS-5", "A hand basin in every room")]),
     "a quote of what the inspection looks at is not in IS-5"),
    ("BSE-6106", "inspection", lambda a: a.update(enquiry="BSE-6101"), "the answer is for BSE-6101, not BSE-6106"),
])
def test_bt_a_wrong_part_is_refused_before_anything_is_saved(authority, eid, part, change, fault):
    said = refused_part(authority, eid, part, change)
    assert fault in said and "nothing was saved" in said, said


def test_bt_a_document_held_that_names_no_document_sent_is_mended_or_saved_as_disagree(authority):
    """A fault the second reading may not mend, where a row for the officer is an honest outcome: it is handed back
    once, and after the second reading the row is saved marked disagree instead of stopping the run."""
    s = step(BT)
    wrong = right_licences(authority, "BSE-6101")
    insurance = wrong["licences"][0]["documents"][2]
    insurance.update(mark="held", sources=["LR-1"], quotes=insurance["quotes"][:1], finding="The insurance is held.")
    file = the_file(authority, "BSE-6101")
    plan = s.check_plan(file, right_plan("BSE-6101"))
    first = s.first_licence_check(file, plan, as_text(wrong))
    assert first["passed"] is False and "is marked held, and its sources name no document sent of that kind" in first["message"]
    *_, args, saved, reply = bt_run(authority, "BSE-6101", licences=wrong, second_licences=wrong)
    row = next(r for r in args["rows"] if "public liability insurance" in r["what"])
    assert row["mark"] == "disagree" and row["what"].startswith("The reading and the record differ.") and saved["applied"]
    *_, args, saved, reply = bt_run(authority, "BSE-6101", licences=wrong, second_licences=right_licences(authority, "BSE-6101"))
    assert args["proposal"] == "for the business support officer, the setup pack is complete"


# ---------------------------------------------------------------- the edges of the run
@pytest.mark.parametrize("message, field", form_shapes("enquiry_id", "BSE-6101",
                                                       "Prepare the setup pack for business setup enquiry BSE-6101."))
def test_bt_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(BT).find_enquiry_id("%s %s" % (message, field)) == "BSE-6101"
    assert run(pasted(code_files_of(BT)["1"], message, {"trigger.enquiry_id": field})) == "BSE-6101"


@pytest.mark.parametrize("message, fault", [("The one about the cafe.", "It names none."),
                                            ("Compare BSE-6101 with BSE-6102.", "It names BSE-6101, BSE-6102.")])
def test_bt_a_message_without_one_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(BT).find_enquiry_id(message)
    assert fault in str(stop.value)


def test_bt_an_enquiry_the_system_does_not_hold_ends_at_the_read(authority):
    answer = authority.get("/licensing/business-setup/enquiries/BSE-6199", headers=H)
    assert answer.status_code == 404 and "BSE-6199" in answer.text


def test_bt_another_enquiry_or_a_read_without_texts_stops(authority):
    s = step(BT)
    with pytest.raises(SystemExit) as stop:
        s.checked_file(read(authority, "/licensing/business-setup/enquiries/BSE-6101", {"with_texts": "true"}), "BSE-6102")
    assert "The message names BSE-6102 and the enquiry that was read is BSE-6101." in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.checked_file(read(authority, "/licensing/business-setup/enquiries/BSE-6101"), "BSE-6101")
    assert "read it with the texts" in str(stop.value)


def test_bt_figures_of_another_enquiry_or_other_steps_stop_the_pack(authority):
    s = step(BT)
    file, plan, parts, figures, *_ = bt_run(authority, "BSE-6101")
    with pytest.raises(SystemExit) as stop:
        s.pack_body(file, plan, *parts, dict(figures, enquiry_id="BSE-6102"))
    assert "The system's figures are not for BSE-6101." in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.pack_body(file, plan, *parts, dict(figures, steps=figures["steps"][:2]))
    assert "not for the steps the checked plan holds as needed" in str(stop.value)


def test_bt_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(BT)
    file, plan, parts, figures, args, saved, _ = bt_run(authority, "BSE-6101")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "back to the resident, the enquiry says too little"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(file, plan, *parts, figures, changed)
    assert "does not hold the pack that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(file, plan, *parts, figures, {"applied": False, "message": "refused"})
    assert "did not say that the setup pack of BSE-6101 was saved" in str(stop.value)


def test_bt_nothing_connected_stops_at_the_check_of_the_plan_and_saves_nothing(authority):
    s = step(BT)
    sentence = ("The authority's licensing system is not connected to this agent right now, so the enquiry and the rules "
                "cannot be read and no plan was made.")
    before = read(authority, "/licensing/business-setup/enquiries/BSE-6101/packs")["count"]
    file = the_file(authority, "BSE-6101")
    assert s.first_plan_check(file, sentence)["passed"] is False
    with pytest.raises(SystemExit) as stopped:
        s.final_plan(file, sentence, sentence)
    assert "is not one JSON object" in str(stopped.value)
    assert read(authority, "/licensing/business-setup/enquiries/BSE-6101/packs")["count"] == before
    nothing = [t for t in __import__("test_workflow_steps").agent_tests(BT) if t["given"] == "nothing_connected"][0]
    assert failures(sentence, [c for c in nothing["checks"] if c["check"] == "does_not_say"]) == []


@pytest.mark.parametrize("eid", ["BSE-6101", "BSE-6106"])
def test_bt_the_code_steps_pasted_as_text_give_what_step_py_gives(authority, eid):
    """Each code file, its placeholders filled in, once as Python values and once as JSON, gives what step.py gives."""
    s = step(BT)
    files = code_files_of(BT)
    file, plan, parts, figures, args, saved, reply = bt_run(authority, eid)
    raw = read(authority, "/licensing/business-setup/enquiries/%s" % eid, {"with_texts": "true"})
    texts = {"setup_planner": as_text(right_plan(eid)), "licence_specialist": as_text(right_licences(authority, eid)),
             "permit_specialist": as_text(right_permits(eid)), "inspection_specialist": as_text(right_inspection(eid))}
    values = {"find_the_enquiry": eid, "get_business_setup_enquiry": raw, "check_the_plan": json.dumps(plan),
              "check_the_licence_checklist": json.dumps(parts[0]), "check_the_permit_checklist": json.dumps(parts[1]),
              "check_the_inspection_brief": json.dumps(parts[2]), "work_out_setup_figures": figures,
              "save_setup_pack": saved, "trigger.enquiry_id": "", **texts,
              **{k + "_second_reading": UNCHANGED for k in texts}}
    passed = {"passed": True, "faults": [], "message": s.NO_FAULT}
    for as_json in (False, True):
        assert run(pasted(files["1"], "Prepare the setup pack for business setup enquiry %s." % eid, values, as_json)) == eid
        assert json.loads(run(pasted(files["2"], "", values, as_json))) == passed
        assert json.loads(run(pasted(files["3"], "", values, as_json))) == plan
        assert run(pasted(files["4"], "", values, as_json)) == s.licence_message(file, plan)
        assert json.loads(run(pasted(files["5"], "", values, as_json))) == passed
        assert json.loads(run(pasted(files["6"], "", values, as_json))) == parts[0]
        assert run(pasted(files["7"], "", values, as_json)) == s.permit_message(file, plan)
        assert json.loads(run(pasted(files["8"], "", values, as_json))) == passed
        assert json.loads(run(pasted(files["9"], "", values, as_json))) == parts[1]
        assert run(pasted(files["10"], "", values, as_json)) == s.inspection_message(file, plan)
        assert json.loads(run(pasted(files["11"], "", values, as_json))) == passed
        assert json.loads(run(pasted(files["12"], "", values, as_json))) == parts[2]
        assert json.loads(run(pasted(files["13"], "", values, as_json))) == args
        assert run(pasted(files["14"], "", values, as_json)) == reply
    bad = copy.deepcopy(right_plan(eid))
    bad["steps"].pop(2)
    values.update(setup_planner=as_text(bad), setup_planner_second_reading=texts["setup_planner"])
    first = json.loads(run(pasted(files["2"], "", values, True)))
    assert first["faults"] == ["The building permit is missing."]
    assert first["message"].startswith("Plan the setup of business setup enquiry %s." % eid)
    assert json.loads(run(pasted(files["3"], "", values, True))) == plan


# ---------------------------------------------------------------- the second reading of each agent
def test_bt_a_first_answer_that_passed_is_used_whatever_the_second_reply_says(authority):
    *_, plain, _, reply = bt_run(authority, "BSE-6106")
    for second in ("unchanged", "", "{broken", as_text({"enquiry": "BSE-6106", "steps": []})):
        *_, args, _, again = bt_run(authority, "BSE-6106", second_plan=second, second_licences=second,
                                    second_permits=second, second_inspection=second)
        assert args == plain and again.split("Saved:")[0] == reply.split("Saved:")[0]


def test_bt_a_plan_mended_in_the_second_reading_is_used_and_one_still_wrong_stops(authority):
    s = step(BT)
    first = right_plan("BSE-6103")
    first["steps"][3]["quotes"] = [q("BSG-4", "every sign ... needs advertisement consent")]
    file = the_file(authority, "BSE-6103")
    checked = s.first_plan_check(file, as_text(first))
    assert checked["faults"] == ["A quote of the advertisement consent is not in BSG-4."]
    lines = checked["message"].splitlines()
    assert lines[0] == "Plan the setup of business setup enquiry BSE-6103." and lines[2] == "Your first answer to this task was refused for these faults:"
    assert checked["message"].endswith(s.REPAIR)
    *_, args, saved, reply = bt_run(authority, "BSE-6103", plan=first, second_plan=right_plan("BSE-6103"))
    assert saved["applied"] is True and marks(args, "Plan")[SIGN] == "needed"
    before = read(authority, "/licensing/business-setup/enquiries/BSE-6103/packs")["count"]
    with pytest.raises(SystemExit) as stop:
        bt_run(authority, "BSE-6103", plan=first, second_plan=first)
    assert "refused after a second reading" in str(stop.value) and "nothing was saved" in str(stop.value)
    assert read(authority, "/licensing/business-setup/enquiries/BSE-6103/packs")["count"] == before


def test_bt_a_specialist_mended_in_the_second_reading_is_used_and_one_still_wrong_stops(authority):
    s = step(BT)
    wrong = right_inspection("BSE-6106")
    wrong["inspection"][0]["open"][0]["quotes"] = [q("BSH-6106-2", "The basin is still not fitted")]
    file = the_file(authority, "BSE-6106")
    plan = s.check_plan(file, right_plan("BSE-6106"))
    first = s.first_inspection_check(file, plan, as_text(wrong))
    assert first["message"].startswith(s.inspection_message(file, plan))
    *_, args, saved, reply = bt_run(authority, "BSE-6106", inspection=wrong, second_inspection=right_inspection("BSE-6106"))
    assert args["proposal"] == "for the business support officer, an open finding at the premises blocks opening"
    with pytest.raises(SystemExit) as stop:
        bt_run(authority, "BSE-6106", inspection=wrong, second_inspection=wrong)
    assert "The inspection brief of BSE-6106 was refused after a second reading" in str(stop.value)


def test_bt_the_messages_of_the_agent_steps_are_the_tasks_the_code_gives(authority):
    import yaml
    from test_workflow_steps import TOOLS
    spec = yaml.safe_load((TOOLS / "workflows" / ("%s.yaml" % BT)).read_text(encoding="utf-8"))
    messages = {n["id"]: n["message"] for n in spec["nodes"] if n["kind"] == "agent"}
    file = the_file(authority, "BSE-6101")
    assert step(BT).planner_task(file) == messages["n_setup_planner"].replace("$n_find_the_enquiry.result", "BSE-6101")
    assert messages["n_licence_specialist"] == "$n_hand_on_to_the_licence_specialist.result"
    assert messages["n_permit_specialist"] == "$n_hand_on_to_the_permit_specialist.result"
    assert messages["n_inspection_specialist"] == "$n_hand_on_to_the_inspection_specialist.result"
    for agent, check in (("setup_planner", "plan"), ("licence_specialist", "licence_checklist"),
                         ("permit_specialist", "permit_checklist"), ("inspection_specialist", "inspection_brief")):
        assert messages["n_%s_second_reading" % agent] == "$n_check_the_first_%s.json.message" % check

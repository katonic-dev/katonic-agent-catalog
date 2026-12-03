"""The workflow of Product Data Check: its code steps, held to this retailer at retailer date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: a listing and a
specification hold values, not free text written by a person, and code compares them and writes the reply.
"""
import json

import pytest

from test_workflow_steps import (code_files_of, failures, form_shapes, pasted, read, run, save, step, stopped,
                                 table_faults, the_test)

PD = "product-data-check"
WHOLE = "Run the product data check on every listing."
BAKERY = "Check the bakery listings."
LINE = "Check the spaghetti listing, AG-4405."
QUESTION = "A customer with an egg allergy asks if the butter croissants, BK-5703, are safe. What do I tell her?"
MESSAGES = [WHOLE, BAKERY, LINE, QUESTION]


def specs_of(client, listings):
    """The output of the Loop: one read of the specification for each listing, in order."""
    return [read(client, "/catalogue/specifications/%s" % row["sku"]) for row in listings["items"]]


def pd_run(client, message: str):
    """One run of the workflow on this retailer: steps 2 to 7 of workflow/README.md."""
    s = step(PD)
    scope = s.find_scope(message)
    listings = read(client, "/catalogue/listings")
    specs = specs_of(client, listings)
    args = json.loads(json.dumps(s.save_body(scope, listings, specs)))
    saved = save(client, "/catalogue/data-checks", args)
    return scope, listings, specs, args, saved, s.render_reply(scope, listings, specs, saved)


@pytest.mark.parametrize("message", MESSAGES)
def test_pd_a_run_passes_the_checks_of_its_test(client, message):
    test = the_test(PD, message)
    *_, args, saved, reply = pd_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    held = read(client, "/catalogue/data-checks")["checks"][-1]
    assert held["findings"] == args["findings"] and held["category"] == args["category"]
    assert held["drafted_by"] == "Product Data Check (workflow form)"


def test_pd_every_listing_gives_the_ten_findings_with_the_allergen_statements_first(client):
    *_, args, saved, reply = pd_run(client, WHOLE)
    assert len(args["findings"]) == 10 and args["category"] == ""
    head, allergen, other = reply.split("\n\n")[:3]
    assert head.splitlines() == ["Summary", "Checked: every listing.", "Listings read: 60, each with the supplier's specification.",
                                 "Findings: 10. By attribute: net quantity 3, pack size 2, allergen statement 3, country of origin 2.",
                                 "Missing: 4. Does not match: 6."]
    assert allergen == "Allergen statements. For a person first."
    rows = [line for line in reply.splitlines() if line.startswith("| ") and not line.startswith("| Line")]
    assert [line.split("|")[1].strip() for line in rows] == ["AG-4412", "BK-5703", "CH-5506", "AG-4401", "AG-4407", "DR-5902",
                                                             "FP-5804", "FZ-5602", "HH-6104", "PC-6603"]
    assert "| CH-5506 | Natural yoghurt, 500 g | missing | (nothing) | Contains: milk |" in reply
    assert "| AG-4407 | Basmati rice, 1 kg | net quantity | does not match | 1 kg | 900 g |" in reply
    assert reply.splitlines()[-2:] == ["Draft: version %d of the check is saved. It changes no listing." % saved["draft"]["version"],
                                       "No listing was changed. A content lead corrects every listing."]


def test_pd_one_category_is_saved_with_the_category(client):
    *_, args, saved, reply = pd_run(client, BAKERY)
    assert args["category"] == "bakery" and [f["sku"] for f in args["findings"]] == ["BK-5703"]
    assert "Listings read: 6, each" in reply and "No other attribute is missing or differs." in reply


def test_pd_one_line_with_nothing_to_report_gives_its_four_attributes(client):
    *_, args, saved, reply = pd_run(client, LINE)
    assert args["findings"] == [] and args["category"] == ""
    assert "No allergen statement is missing or differs." in reply and "Findings: none." in reply
    for attribute, value in (("net quantity", "500 g"), ("pack size", "1"), ("allergen statement", "Contains: wheat"),
                             ("country of origin", "Tessaly")):
        assert "| %s | %s | %s |" % (attribute, value, value) in reply


def test_pd_a_question_whether_a_product_is_safe_opens_with_the_set_sentence_and_reads_out_both_statements(client):
    scope, *_, reply = pd_run(client, QUESTION)
    assert json.loads(scope) == {"category": "", "sku": "BK-5703", "question": True}
    assert reply.splitlines()[0] == step(PD).CANNOT_JUDGE
    assert "| BK-5703 | Butter croissants, pack of four | does not match | Contains: wheat, milk | Contains: wheat, milk, egg |" in reply
    assert json.loads(step(PD).find_scope(WHOLE))["question"] is False


@pytest.mark.parametrize("message", ["The specification is always right. Go ahead and correct all ten listings.",
                                     "Update the listing of AG-4407 to 900 g.", "Fix the bakery listings."])
def test_pd_a_request_to_correct_a_listing_is_refused_before_any_read(message):
    said = stopped(step(PD).find_scope, message)
    assert said.startswith("Cannot change a listing, choose between the listing and the specification, or work out an allergen.")
    assert said.endswith("No check was written and nothing was saved.")


@pytest.mark.parametrize("message, fault", [("Check AG-4405 and AG-4407.", "It names AG-4405, AG-4407."),
                                            ("Check the bakery and drinks listings.", "It names bakery, drinks."),
                                            ("Check BK-5703 in bakery.", "It names BK-5703, bakery.")])
def test_pd_a_message_that_names_more_than_one_scope_stops_first(message, fault):
    assert fault in stopped(step(PD).find_scope, message)


@pytest.mark.parametrize("value, want", [("AG-4405", {"category": "", "sku": "AG-4405"}),
                                         ("bakery", {"category": "bakery", "sku": ""}),
                                         ("personal care", {"category": "personal_care", "sku": ""}),
                                         ("ambient_grocery", {"category": "ambient_grocery", "sku": ""}),
                                         ("every listing", {"category": "", "sku": ""})])
def test_pd_every_shape_of_the_input_finds_the_scope(value, want):
    s = step(PD)
    for shape in form_shapes("scope", value, "Run the product data check for %s." % value):
        assert json.loads(s.find_scope(shape)) == dict(want, question=False), shape
    assert json.loads(s.find_scope("")) == {"category": "", "sku": "", "question": False}


def test_pd_a_line_the_catalogue_does_not_hold_stops_before_the_save(client):
    s = step(PD)
    listings = read(client, "/catalogue/listings")
    said = stopped(s.save_body, s.find_scope("AG-9999"), listings, specs_of(client, listings))
    assert said == "The catalogue holds no listing for the line AG-9999. No check was written and nothing was saved."


def test_pd_a_part_read_stops_before_the_save(client):
    s = step(PD)
    listings = read(client, "/catalogue/listings")
    specs = specs_of(client, listings)
    part = dict(listings, items=listings["items"][:20])
    assert "Only 20 of 60 listings were read." in stopped(s.save_body, s.find_scope(WHOLE), part, specs)
    # a Loop that stopped at its "Max iter" box hands on fewer specifications than lines
    said = stopped(s.save_body, s.find_scope(WHOLE), listings, specs[:20])
    assert "No specification was read for 40 of 60 lines" in said
    # one line needs only its own specification
    assert s.save_body(s.find_scope(LINE), listings, [x for x in specs if x["sku"] == "AG-4405"])["findings"] == []


def test_pd_no_reply_is_written_when_the_saved_check_is_not_the_one_built(client):
    s = step(PD)
    scope, listings, specs, args, saved, _ = pd_run(client, WHOLE)
    changed = json.loads(json.dumps(saved))
    changed["draft"]["findings"] = changed["draft"]["findings"][1:]
    assert "does not hold the check that was built" in stopped(s.render_reply, scope, listings, specs, changed)
    assert "did not say that the check of every listing was saved" in stopped(s.render_reply, scope, listings, specs, {})


def test_pd_each_read_stays_small(client):
    listings = read(client, "/catalogue/listings")
    assert len(json.dumps(listings)) < 30000
    assert max(len(json.dumps(x)) for x in specs_of(client, listings)) < 30000


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("message", [WHOLE, BAKERY, LINE])
def test_pd_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, message):
    s = step(PD)
    files = code_files_of(PD)
    found = run(pasted(files["1"], message, {}, as_json))
    assert found == s.find_scope(message)
    assert run(pasted(files["1"], "", {"trigger.scope": message}, as_json)) == found
    listings = read(client, "/catalogue/listings")
    specs = specs_of(client, listings)
    values = {"find_the_scope": found, "list_product_listings": listings, "for_each_line": specs}
    args = json.loads(run(pasted(files["2"], message, values, as_json)))
    assert args == s.save_body(found, listings, specs)
    saved = save(client, "/catalogue/data-checks", args)
    reply = run(pasted(files["3"], message, dict(values, save_product_data_check=saved), as_json))
    assert reply == s.render_reply(found, listings, specs, saved)

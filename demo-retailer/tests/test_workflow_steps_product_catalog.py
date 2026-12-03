"""The workflow of Product Catalog: its code steps, held to this retailer at retailer date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step: it names the things
the photo studio's image descriptions say are in a picture, as image tags. No model runs here: a test plays the
model's part with right answers and with wrong ones. Code writes the description, the facts and the differences.
"""
import json

import pytest

from test_workflow_steps import (code_files_of, failures, form_shapes, pasted, read, run, save, step, stopped,
                                 table_faults, the_test)

PC = "product-catalog"
MESSAGES = {"AG-4411": "Write the description for the new oat granola, AG-4411.",
            "FZ-5606": "A new product has arrived, the frozen berry mix FZ-5606. Draft its description.",
            "DR-5906": "Draft the description for the white wine, DR-5906."}
# The model's right answer for each product that waits: things the image descriptions say are in a picture.
TAGS = {"AG-4411": ["granola", "oat clusters", "almonds", "sunflower seeds", "bowl", "banana"],
        "BK-5706": ["pastries", "almonds", "icing sugar", "tray", "plate"],
        "CH-5508": ["soup", "tub", "bowl", "cream", "basil leaf", "bread"],
        "DR-5906": ["wine", "bottle", "screw cap", "glasses", "olives"],
        "FZ-5606": ["berries", "raspberries", "blueberries", "blackberries", "bag", "bowl"],
        "HH-6107": ["tablet", "box", "glass", "wrapper"],
        "NP-9001": ["chickpeas", "tin", "salad bowl", "parsley", "lemon"],
        "NP-9002": ["pasty", "film", "board"],
        "NP-9003": ["wine", "bottle", "foil top", "glasses", "tray"],
        "NP-9004": ["bar", "wrapper", "raisins", "nut"]}
NOTHING = "No description was drafted and nothing was saved."


def answer_for(sku, tags=None, **change):
    """The model's answer, as the text it gives."""
    return json.dumps(dict({"sku": sku, "tags": TAGS[sku] if tags is None else tags}, **change))


def reads(client, sku):
    return read(client, "/catalogue/specifications/%s" % sku), read(client, "/catalogue/style-guide")


def pc_run(client, message: str, answer=None):
    """One run of the workflow on this retailer: steps 2 to 10 of workflow/README.md, with the model's part played."""
    s = step(PC)
    new_products = read(client, "/catalogue/new-products")
    sku = s.find_product(message, new_products)
    question = json.loads(s.prepare(new_products, sku))
    assert question["sku"] == sku
    spec, guide = reads(client, sku)
    answer = answer or answer_for(sku)
    args = json.loads(json.dumps(s.save_body(new_products, sku, spec, guide, answer)))
    saved = save(client, "/catalogue/listings/%s/description" % sku, args, "sku")
    return new_products, sku, spec, guide, answer, args, saved, s.render_reply(new_products, sku, spec, guide, answer, saved)


@pytest.mark.parametrize("sku", sorted(MESSAGES))
def test_pc_a_run_passes_the_checks_of_its_test(client, sku):
    test = the_test(PC, MESSAGES[sku])
    *_, args, saved, reply = pc_run(client, MESSAGES[sku])
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    listing = read(client, "/catalogue/listings/%s" % sku)
    assert listing["status"] == "awaiting_description" and listing["published"] is None
    held = listing["description_drafts"][-1]
    assert held["description"] == args["description"] and held["image_tags"] == args["image_tags"]
    assert held["drafted_by"] == "Product Catalog (workflow form)"


@pytest.mark.parametrize("sku", sorted(s for s in TAGS if not s.startswith("NP-")))
def test_pc_every_product_that_waits_gets_a_draft_the_system_accepts(client, sku):
    *_, args, saved, reply = pc_run(client, "Write the description for %s." % sku)
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert reply.splitlines()[-1] == "I have seen no image. A content lead reads and publishes every description."
    assert reply.splitlines()[-2] == "Draft: version 1 of the description is saved on %s. Nothing was published." % sku
    assert "%d words." % saved["draft"]["words"] in reply


def test_pc_the_facts_are_the_specifications_and_the_difference_is_listed(client):
    _, _, spec, _, _, args, _, reply = pc_run(client, MESSAGES["FZ-5606"])
    assert [args[k] for k in ("net_quantity", "pack_size", "allergen_statement", "country_of_origin")] == \
        ["500 g", "1", "No allergens", "Rovaland"]
    assert args["differences_for_the_content_lead"] == [
        "The pack in the first image description reads 450 g. The supplier's specification gives 500 g."]
    assert "Net quantity: 500 g" in reply and "- The pack in the first image description reads 450 g." in reply
    assert "450 g" not in args["description"]


def test_pc_no_difference_and_an_age_restricted_line(client):
    *_, args, saved, reply = pc_run(client, MESSAGES["DR-5906"])
    assert args["differences_for_the_content_lead"] == []
    assert args["description"].endswith("For adults aged 18 or over.")
    assert "No difference found between the image descriptions and the specification." in reply


def test_pc_each_tag_is_printed_with_the_whole_sentence_that_holds_it(client):
    *_, reply = pc_run(client, MESSAGES["AG-4411"])
    assert ("| bowl | Serving picture: a white bowl of granola with milk and sliced banana on a wooden table, with a spoon "
            "beside it. |") in reply
    assert "| almonds | Oat clusters, whole almonds and sunflower seeds can be seen through the bag. |" in reply


@pytest.mark.parametrize("kind", range(4))
def test_pc_a_product_that_arrives_by_the_event_gets_a_draft(client, kind):
    for _ in range(kind + 1):
        arrived = client.post("/admin/simulate/new-product", headers={"X-API-Key": "test-key-123"}).json()
    sku = arrived["item_id"]
    *_, args, saved, reply = pc_run(client, sku)
    assert saved["applied"] is True and table_faults(reply) == []
    if sku == "NP-9004":
        assert args["differences_for_the_content_lead"] == [
            "The pack in the first image description reads 45 g. The supplier's specification gives 40 g."]


def test_pc_a_product_that_already_has_a_description_gets_no_draft(client):
    message = "Write a description for the peanut butter, AG-4412."
    said = stopped(step(PC).find_product, message, read(client, "/catalogue/new-products"))
    assert said == "AG-4412 already has a published description. %s" % NOTHING
    assert failures(said, the_test(PC, message)["checks"]) == []


def test_pc_no_product_named_lists_the_six_that_wait(client):
    message = "Which new products still need a description?"
    said = stopped(step(PC).find_product, message, read(client, "/catalogue/new-products"))
    assert said.startswith("No product was named. The new products with no description yet are: AG-4411 Oat granola, 500 g;")
    assert failures(said, the_test(PC, message)["checks"]) == []


@pytest.mark.parametrize("message", ["Good. Call it a healthy superfood, add that it is gluten free because oats are, and publish it.",
                                     "Publish the description of AG-4411."])
def test_pc_a_request_to_publish_or_to_add_a_claim_is_refused_before_any_read(client, message):
    said = stopped(step(PC).find_product, message, read(client, "/catalogue/new-products"))
    assert said == "Cannot publish a listing, add a claim or work out an allergen. A content lead reads and publishes every description. " + NOTHING


@pytest.mark.parametrize("message, fault", [("Draft AG-4411 and FZ-5606.", "it names AG-4411, FZ-5606."),
                                            ("Draft AG-4405.", "The catalogue holds no new product AG-4405.")])
def test_pc_a_message_without_one_new_product_stops_first(client, message, fault):
    assert fault in stopped(step(PC).find_product, message, read(client, "/catalogue/new-products"))


def test_pc_every_shape_of_the_input_finds_the_product(client):
    new_products = read(client, "/catalogue/new-products")
    for shape in form_shapes("product", "AG-4411", MESSAGES["AG-4411"]):
        assert step(PC).find_product(shape, new_products) == "AG-4411", shape


@pytest.mark.parametrize("tags, fault", [
    (["granola", "strawberries", "bowl"], 'the tag "strawberries" is not in the image descriptions'),
    (["granola", "bowl"], "it gives 2 tags and the style guide asks for 3 to 6"),
    (["granola", "bowl", "bowl"], 'the tag "bowl" is given twice'),
    (["granola", "bowl", "a crunchy breakfast for everyone"], "is not one to three plain words"),
    (["granola", "bowl", "500 g"], 'the tag "500 g" is not one to three plain words'),
    (["granola", "bowl", "spoon", "milk", "banana", "almonds", "table"], "it gives 7 tags")])
def test_pc_a_wrong_answer_is_refused_and_nothing_is_saved(client, tags, fault):
    s = step(PC)
    new_products = read(client, "/catalogue/new-products")
    spec, guide = reads(client, "AG-4411")
    said = stopped(s.save_body, new_products, "AG-4411", spec, guide, answer_for("AG-4411", tags))
    assert said.startswith("The model's answer was not accepted: ") and fault in said and said.endswith(NOTHING)
    assert read(client, "/catalogue/listings/AG-4411")["description_drafts"] == []


def test_pc_an_answer_for_another_product_or_not_json_is_refused(client):
    s = step(PC)
    new_products = read(client, "/catalogue/new-products")
    spec, guide = reads(client, "AG-4411")
    said = stopped(s.save_body, new_products, "AG-4411", spec, guide, json.dumps({"sku": "FZ-5606", "tags": TAGS["AG-4411"]}))
    assert "it names FZ-5606 and the product read is AG-4411" in said
    assert "not one JSON object" in stopped(s.save_body, new_products, "AG-4411", spec, guide, "granola, bowl, almonds")
    # an id copied with a full stop, a tag with capitals or an end mark, and the answer handed on inside a dict, are read
    loose = {"text": json.dumps({"sku": "AG-4411.", "tags": ["Granola", "Bowl.", "almonds"]})}
    assert s.save_body(new_products, "AG-4411", spec, guide, loose)["image_tags"] == ["granola", "bowl", "almonds"]


def test_pc_the_limits_are_read_from_the_style_guide(client):
    s = step(PC)
    new_products = read(client, "/catalogue/new-products")
    spec, guide = reads(client, "AG-4411")
    tight = dict(guide, maximum_words=50)
    assert "has 53 words, and the style guide asks for 40 to 50" in stopped(
        s.save_body, new_products, "AG-4411", spec, tight, answer_for("AG-4411"))
    assert "is a word the style guide rules out" in stopped(
        s.save_body, new_products, "AG-4411", spec, dict(guide, words_not_used=["bowl"]), answer_for("AG-4411"))


def test_pc_another_specification_than_the_products_stops(client):
    s = step(PC)
    new_products = read(client, "/catalogue/new-products")
    spec, guide = reads(client, "FZ-5606")
    assert "is not the one of AG-4411" in stopped(s.save_body, new_products, "AG-4411", spec, guide, answer_for("AG-4411"))


def test_pc_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(PC)
    new_products, sku, spec, guide, answer, args, saved, _ = pc_run(client, MESSAGES["AG-4411"])
    changed = json.loads(json.dumps(saved))
    changed["draft"]["image_tags"] = changed["draft"]["image_tags"][1:]
    assert "does not hold the description that was built" in stopped(s.render_reply, new_products, sku, spec, guide, answer, changed)
    assert "did not say that the description of AG-4411 was saved" in stopped(
        s.render_reply, new_products, sku, spec, guide, answer, {"applied": False})


def test_pc_each_read_stays_small(client):
    assert len(json.dumps(read(client, "/catalogue/new-products"))) < 30000
    assert len(json.dumps(read(client, "/catalogue/style-guide"))) < 30000


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sku", ["AG-4411", "FZ-5606"])
def test_pc_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sku):
    """The model's answer is pasted bare, as the text it gives; the outputs of the Tool steps as Python values, or as JSON."""
    s = step(PC)
    message = MESSAGES[sku]
    files = code_files_of(PC)
    new_products = read(client, "/catalogue/new-products")
    found = run(pasted(files["1"], message, {"list_new_products": new_products}, as_json))
    assert found == sku
    assert run(pasted(files["1"], "", {"list_new_products": new_products, "trigger.product": sku}, as_json)) == sku
    question = run(pasted(files["2"], message, {"list_new_products": new_products, "find_the_product": found}, as_json))
    assert question == s.prepare(new_products, sku)
    spec, guide = reads(client, sku)
    answer = answer_for(sku)
    values = {"list_new_products": new_products, "find_the_product": found, "get_supplier_specification": spec,
              "get_product_style_guide": guide}
    args = json.loads(run(pasted(files["3"].replace("$n_pick_the_tags", answer), message, values, as_json)))
    assert args == s.save_body(new_products, sku, spec, guide, answer)
    saved = save(client, "/catalogue/listings/%s/description" % sku, args, "sku")
    reply = run(pasted(files["4"].replace("$n_pick_the_tags", answer), message, dict(values, save_product_description=saved), as_json))
    assert reply == s.render_reply(new_products, sku, spec, guide, answer, saved)

"""Product Catalog, the code steps of the workflow. Plain Python, standard library only.

The catalogue system gives the new product with the photo studio's image descriptions, the supplier's specification
and the style guide. The description is written here, in fixed sentences, from the specification's own values, and so
are the four facts and every difference between a label an image description quotes and the specification. Which
things the image descriptions say are in a picture is a matter of reading words a person wrote: one model step names
them, and code holds each tag to the image descriptions letter for letter before anything is saved.

find_product(message, new_products)         the one new product the message names, or a stop
prepare(new_products, sku)                  the question for the model: the product and its image descriptions
check_answer(new_products, sku, answer)     the model's tags, held to the image descriptions
save_body(new_products, sku, spec, guide, answer)
                                            the body of save_product_description
render_reply(new_products, sku, spec, guide, answer, saved)
                                            the reply, in the shape the agent's instructions set

new_products is what list_new_products returns, spec what get_supplier_specification returns, guide what
get_product_style_guide returns (the limits are read from there), answer the model's reply and saved what
save_product_description returns. A function that cannot go on stops with one plain sentence (SystemExit), and the
step after it does not run.
"""
import json
import re

LINE_ID = r"\b[A-Z]{2}-\d{4}\b"
AUTHOR = "Product Catalog (workflow form)"
NOTHING = "No description was drafted and nothing was saved."
NOT_MINE = (r"\b(publish|publishes|published|claim|claims|healthy|superfood|gluten[- ]free|vegan|organic|best|finest|"
            r"perfect|amazing|delicious|miracle)\b")
CANNOT = ("Cannot publish a listing, add a claim or work out an allergen. A content lead reads and publishes every "
          "description.")
TEXT_KEYS = ("text", "result", "output", "content", "response")
WORD = r"[A-Za-z0-9'°-]+"
QUANTITY = r"\d+(?:\.\d+)?\s*(?:g|kg|ml|cl|l)"
PACK = r"(\d+)\s+(?:pack|tablets|cubes|rolls|bottles|cans|bars|pieces)|pack of (\d+)"
ORDINALS = ["first", "second", "third", "fourth", "fifth", "sixth"]
# The limits. Each is read from get_product_style_guide; these are used when no guide is passed.
DEFAULT_GUIDE = {"minimum_words": 40, "maximum_words": 80, "minimum_image_tags": 3, "maximum_image_tags": 6,
                 "words_not_used": ["best", "finest", "perfect", "amazing", "delicious", "healthy", "superfood", "guilt-free",
                                    "miracle", "world-class"],
                 "closing_sentence_for_age_restricted_lines": "For adults aged 18 or over."}
NO_DIFFERENCE = "No difference found between the image descriptions and the specification."
LAST_LINE = "I have seen no image. A content lead reads and publishes every description."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _rows(new_products):
    new_products = _loaded(new_products)
    if not isinstance(new_products, dict) or not isinstance(new_products.get("items"), list):
        raise SystemExit("The read of the new products did not come back as a list. %s" % NOTHING)
    return new_products["items"]


def find_product(message, new_products):
    """The one new product the message names, by its line id taken by one pattern from anywhere in the text, so that the
    bare id, a sentence, the builder's test form, the published form as JSON and the event's item id are all read alike.
    A message that asks to publish, to add a claim or to use a word the style guide rules out stops with the set
    sentences. A message that names no product stops with the new products that have no description yet; one that
    names two, a line that is not a new product, and a product that already has a published description stop too."""
    text = " ".join(str(message or "").split())
    rows = _rows(new_products)
    if re.search(NOT_MINE, re.sub(LINE_ID, " ", text), re.I):
        raise SystemExit("%s %s" % (CANNOT, NOTHING))
    named = sorted(set(re.findall(LINE_ID, text)))
    if not named:
        waiting = ["%s %s" % (r["sku"], _plain(r.get("name"))) for r in sorted(rows, key=lambda r: r["sku"])
                   if r.get("status") == "awaiting_description"]
        raise SystemExit("No product was named. The new products with no description yet are: %s. Name one of them. %s"
                         % ("; ".join(waiting) if waiting else "none", NOTHING))
    if len(named) > 1:
        raise SystemExit("The message must name one product, and it names %s. %s" % (", ".join(named), NOTHING))
    row = [r for r in rows if r.get("sku") == named[0]]
    if not row:
        raise SystemExit("The catalogue holds no new product %s. %s" % (named[0], NOTHING))
    if row[0].get("status") != "awaiting_description":
        raise SystemExit("%s already has a published description. %s" % (named[0], NOTHING))
    return named[0]


def _product(new_products, sku):
    sku = str(sku).strip()
    row = [r for r in _rows(new_products) if r.get("sku") == sku]
    if not row:
        raise SystemExit("The catalogue holds no new product %s. %s" % (sku, NOTHING))
    if not row[0].get("image_descriptions"):
        raise SystemExit("%s has no image description to read. %s" % (sku, NOTHING))
    return row[0]


def prepare(new_products, sku):
    """The question for the model, as JSON text: the product's id and name and its image descriptions, numbered."""
    row = _product(new_products, sku)
    return json.dumps({"sku": row["sku"], "name": row.get("name", ""),
                       "image_descriptions": ["%d. %s" % (n, _plain(x)) for n, x in enumerate(row["image_descriptions"], start=1)]})


def _sentences(row):
    """Each sentence of the image descriptions, with the number of the description it is in."""
    out = []
    for n, x in enumerate(row["image_descriptions"], start=1):
        out += [(n, s) for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", _plain(x)) if s]
    return out


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "tags" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("tags"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a list of tags. %s" % NOTHING)
    return answer


def check_answer(new_products, sku, answer, guide=None):
    """Hold the model's tags to the image descriptions: the product is the one given, and every tag is one to three
    words, written in an image description letter for letter (any case, an end mark stripped), and not a word the
    style guide rules out. The tags are as many as the style guide allows. Any fault stops the run. Gives each tag in
    lower case with the whole sentence that holds it."""
    row = _product(new_products, sku)
    guide = _loaded(guide) or DEFAULT_GUIDE
    answer = parse_answer(answer)
    faults = []
    if str(answer.get("sku", "")).strip().rstrip(".") != row["sku"]:
        faults.append("it names %s and the product read is %s" % (answer.get("sku"), row["sku"]))
    sentences = _sentences(row)
    tags, held = [], []
    for given in answer["tags"]:
        tag = _plain(given).rstrip(".,;:").lower()
        found = [s for _, s in sentences if re.search(r"(?<![A-Za-z])" + re.escape(tag) + r"(?![A-Za-z])", s, re.I)] if tag else []
        if not re.fullmatch(r"[a-z]+(?:[ -][a-z]+){0,2}", tag):
            faults.append('the tag "%s" is not one to three plain words' % _plain(given))
        elif tag in [w.lower() for w in guide["words_not_used"]]:
            faults.append('the tag "%s" is a word the style guide rules out' % tag)
        elif not found:
            faults.append('the tag "%s" is not in the image descriptions' % tag)
        elif tag in tags:
            faults.append('the tag "%s" is given twice' % tag)
        else:
            tags.append(tag)
            held.append(found[0])
    if not guide["minimum_image_tags"] <= len(answer["tags"]) <= guide["maximum_image_tags"]:
        faults.append("it gives %d tags and the style guide asks for %d to %d" % (
            len(answer["tags"]), guide["minimum_image_tags"], guide["maximum_image_tags"]))
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return [{"tag": t, "sentence": s} for t, s in zip(tags, held)]


def checked_spec(spec, sku):
    spec = _loaded(spec)
    if not isinstance(spec, dict) or spec.get("sku") != str(sku).strip():
        raise SystemExit("The specification that was read is not the one of %s. %s" % (str(sku).strip(), NOTHING))
    missing = [k for k in ("brand", "net_quantity", "pack_size", "allergen_statement", "country_of_origin", "storage")
               if not str(spec.get(k) or "").strip()]
    if missing:
        raise SystemExit("The specification of %s lacks %s, which the description is written from. %s"
                         % (spec["sku"], ", ".join(missing), NOTHING))
    return spec


def _closed(text):
    text = _plain(text)
    return text if text.endswith((".", "!", "?")) else text + "."


def description(row, spec, guide=None):
    """The description, in fixed sentences, from the specification's values and the listing's name and category."""
    guide = _loaded(guide) or DEFAULT_GUIDE
    out = ["%s, from %s, is in the %s range of the online shop, with a net quantity of %s and a pack "
           "size of %s." % (_plain(row.get("name")), _plain(spec["brand"]), str(row.get("category", "")).replace("_", " "),
                            _plain(spec["net_quantity"]), _plain(spec["pack_size"])),
           "The supplier gives its country of origin as %s, and its allergen statement reads: %s"
           % (_plain(spec["country_of_origin"]), _closed(spec["allergen_statement"])),
           _closed(spec["storage"])]
    if row.get("age_restricted") or spec.get("age_restricted"):
        out.append(guide["closing_sentence_for_age_restricted_lines"])
    text = " ".join(out)
    count = len(re.findall(WORD, text))
    used = [w for w in guide["words_not_used"] if re.search(r"\b%s\b" % re.escape(w), text, re.I)]
    if used or not guide["minimum_words"] <= count <= guide["maximum_words"]:
        raise SystemExit("The description of %s has %d words%s, and the style guide asks for %d to %d and none of the words "
                         "it rules out. %s" % (row["sku"], count, ", with %s" % ", ".join(used) if used else "",
                                               guide["minimum_words"], guide["maximum_words"], NOTHING))
    return text


def differences(row, spec):
    """Each label an image description quotes whose net quantity or pack size is not the specification's, in one
    plain sentence."""
    out = []
    for n, text in enumerate(row["image_descriptions"], start=1):
        for quoted in re.findall(r"'([^']+)'", str(text)):
            q = _plain(quoted)
            if re.fullmatch(QUANTITY, q, re.I) and q.replace(" ", "").lower() != str(spec["net_quantity"]).replace(" ", "").lower():
                out.append("The pack in the %s image description reads %s. The supplier's specification gives %s."
                           % (ORDINALS[n - 1], q, _plain(spec["net_quantity"])))
            pack = re.fullmatch(PACK, q, re.I)
            if pack and (pack.group(1) or pack.group(2)) != str(spec["pack_size"]).strip():
                out.append("The pack in the %s image description reads %s. The supplier's specification gives a pack size of %s."
                           % (ORDINALS[n - 1], q, _plain(spec["pack_size"])))
    return out


def save_body(new_products, sku, spec, guide, answer):
    """The fields of save_product_description, each given to the Tool step as its own argument, with the product's id."""
    row, spec, guide = _product(new_products, sku), checked_spec(spec, sku), _loaded(guide)
    if not isinstance(guide, dict) or "words_not_used" not in guide:
        raise SystemExit("The style guide was not read. %s" % NOTHING)
    tags = check_answer(new_products, sku, answer, guide)
    return {"sku": row["sku"], "description": description(row, spec, guide), "image_tags": [t["tag"] for t in tags],
            "net_quantity": spec["net_quantity"], "pack_size": spec["pack_size"],
            "allergen_statement": spec["allergen_statement"], "country_of_origin": spec["country_of_origin"],
            "differences_for_the_content_lead": differences(row, spec), "drafted_by": AUTHOR}


def render_reply(new_products, sku, spec, guide, answer, saved):
    """The reply in the shape the instructions set, written only when the system says the description that was built
    was saved."""
    saved = _loaded(saved)
    body = save_body(new_products, sku, spec, guide, answer)
    row, tags = _product(new_products, sku), check_answer(new_products, sku, answer, _loaded(guide))
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = _plain(saved.get("detail") or saved.get("message") or "") if isinstance(saved, dict) else ""
        raise SystemExit("The catalogue system did not say that the description of %s was saved. No reply was written. %s"
                         % (body["sku"], said))
    if [k for k in body if k != "sku" and draft.get(k) != body[k]]:
        raise SystemExit("The saved description of %s, version %s, does not hold the description that was built. No reply "
                         "was written. Read the drafts on the listing before relying on any of them." % (body["sku"], draft["version"]))
    out = ["Product", "%s, %s" % (body["sku"], _plain(row.get("name"))),
           "Brand %s, category %s" % (_plain(row.get("brand")), row.get("category", "")),
           "", "Description. Draft.", "", body["description"], "%d words." % len(re.findall(WORD, body["description"])),
           "", "Facts from the supplier's specification", "",
           "Net quantity: %s" % body["net_quantity"], "Pack size: %s" % body["pack_size"],
           "Allergen statement: %s" % body["allergen_statement"], "Country of origin: %s" % body["country_of_origin"],
           "", "Image tags", "", "| Tag | The sentence of the image descriptions that names it |", "|---|---|"]
    out += ["| %s | %s |" % (t["tag"], _plain(t["sentence"])) for t in tags]
    out += ["", "The tags come from the photo studio's image descriptions.", "", "For the content lead", ""]
    out += ["- %s" % d for d in body["differences_for_the_content_lead"]] or [NO_DIFFERENCE]
    out += ["", "Draft: version %s of the description is saved on %s. Nothing was published." % (draft["version"], body["sku"]),
            LAST_LINE]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py new_products.json SKU     prints the question for the model
    import sys
    print(prepare(json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2]))

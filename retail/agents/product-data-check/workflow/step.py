"""Product Data Check, the code steps of the workflow. Plain Python, standard library only.

The catalogue system gives every listing with its four attributes and the supplier's specification of each line, but
it does not say which attribute is missing or differs: that is worked out here, value against value. A listing and a
specification hold values, not free text written by a person, so the workflow has no model step, and code writes every
row of the reply.

find_scope(message)                          what the message asks to check: every listing, one category or one line
compare(listings, specs, category)           every finding of the listings in scope, with the summary and the author
save_body(scope, listings, specs)            the body of save_product_data_check: findings, category, summary, author
render_reply(scope, listings, specs, saved)  the reply, in the shape the agent's instructions set

listings is what list_product_listings returns, specs the list of what get_supplier_specification returned for each
line (the output of the Loop, in any order) and saved what save_product_data_check returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.

Four attributes are compared, exactly as text: net_quantity, pack_size, allergen_statement, country_of_origin.
- missing: the listing has nothing for the attribute and the specification has a value
- does_not_match: both have a value and they differ
No allergen is worked out and no listing is corrected. A line with no specification read is reported, never guessed.
"""
import json
import re

ATTRIBUTES = ["net_quantity", "pack_size", "allergen_statement", "country_of_origin"]
ATTRIBUTE_WORDS = {"net_quantity": "net quantity", "pack_size": "pack size", "allergen_statement": "allergen statement",
                   "country_of_origin": "country of origin"}
CATEGORIES = ["ambient_grocery", "chilled_food", "frozen_food", "bakery", "fresh_produce", "drinks", "household",
              "personal_care"]
LINE_ID = r"\b[A-Z]{2}-\d{4}\b"
AUTHOR = "Product Data Check (workflow form)"
NOTHING = "No check was written and nothing was saved."
NOT_MINE = r"\b(correct|corrects|corrected|fix|fixes|fixed|change|changes|changed|update|updates|updated|edit|amend|replace|publish|rewrite)\b"
CANNOT = ("Cannot change a listing, choose between the listing and the specification, or work out an allergen. A "
          "content lead corrects every listing.")
SAFETY = r"\b(safe|unsafe|safety|allergy|allergies|allergic|intolerance|intolerant|eat|eats|eating)\b"
CANNOT_JUDGE = ("This check cannot work out an allergen or say whether a product is safe for anyone. It reads out what "
                "the listing says and what the supplier's specification says, and a content lead corrects the listing.")
ALLERGEN_HEADING = "Allergen statements. For a person first."
NO_ALLERGEN = "No allergen statement is missing or differs."
OTHER_HEADING = "Other attributes"
NO_OTHER = "No other attribute is missing or differs."
LAST_LINE = "No listing was changed. A content lead corrects every listing."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_scope(message):
    """What the message asks to check, as JSON text: {"category": "bakery", "sku": "", "question": false}. Every listing
    when it names no category and no line. A line is taken by its pattern, two letters, a hyphen and four digits, and a
    category by its name, with an underscore or a space between the words, from anywhere in the text: the bare value, a
    sentence, the builder's test form and the published form as JSON are all read alike. A message that asks to correct
    or change a listing stops with the set sentences, and so does a message that names two lines, two categories, or a
    line and a category. A question whether a product is safe is marked, and the reply opens with the set sentence."""
    text = " ".join(str(message or "").split())
    if re.search(NOT_MINE, text, re.I):
        raise SystemExit("%s %s" % (CANNOT, NOTHING))
    lines = sorted(set(re.findall(LINE_ID, text)))
    categories = [c for c in CATEGORIES if re.search(r"\b" + c.replace("_", r"[_ ]+") + r"\b", text, re.I)]
    if len(lines) + len(categories) > 1:
        raise SystemExit("The message must ask for every listing, one category such as bakery, or one line such as "
                         "AG-4405. It names %s. %s" % (", ".join(lines + categories), NOTHING))
    return json.dumps({"category": categories[0] if categories else "", "sku": lines[0] if lines else "",
                       "question": bool(re.search(SAFETY, text, re.I))})


def compare(listings, specs, category=""):
    """Every listing in scope set against its specification. specs may hold the specifications of more lines than are
    in scope; a line in scope whose specification was not read stops the check."""
    by_sku = {}
    for s in specs:
        if isinstance(s, str):
            s = json.loads(s)
        if isinstance(s, dict) and s.get("sku"):
            by_sku[s["sku"]] = s
    findings, not_read, n = [], [], 0
    for row in sorted(listings["items"], key=lambda r: r["sku"]):
        if category and row.get("category") != category:
            continue
        n += 1
        spec = by_sku.get(row["sku"])
        if spec is None:
            not_read.append(row["sku"])
            continue
        for a in ATTRIBUTES:
            listed = str((row.get("attributes") or {}).get(a) or "").strip()
            given = str(spec.get(a) or "").strip()
            if not given or listed == given:
                continue
            findings.append({"sku": row["sku"], "attribute": a, "kind": "missing" if not listed else "does_not_match",
                             "listing_value": listed, "specification_value": given})
    if not_read:
        raise SystemExit("No specification was read for %d of %d lines: %s. Nothing was checked." % (len(not_read), n, ", ".join(not_read)))
    by_attr = {}
    for f in findings:
        by_attr[f["attribute"]] = by_attr.get(f["attribute"], 0) + 1
    missing = len([f for f in findings if f["kind"] == "missing"])
    summary = "%d listing%s compared with %s specification%s, four attributes each. %d finding%s: %d missing and %d that do not match." % (
        n, "" if n == 1 else "s", "its" if n == 1 else "their", "" if n == 1 else "s", len(findings),
        "" if len(findings) == 1 else "s", missing, len(findings) - missing)
    if findings:
        summary += " By attribute: %s." % ", ".join("%s %d" % (a, by_attr[a]) for a in ATTRIBUTES if a in by_attr)
        allergen = [f["sku"] for f in findings if f["attribute"] == "allergen_statement"]
        if allergen:
            summary += " The allergen findings, for the content lead to see first: %s." % ", ".join(allergen)
    return {"findings": findings, "category": category, "summary": summary, "drafted_by": AUTHOR}


def _what(scope):
    if scope["sku"]:
        return "the line %s" % scope["sku"]
    if scope["category"]:
        return "the category %s" % scope["category"]
    return "every listing"


def checked_listings(scope, listings):
    """The read of the listings, held to being whole, and the rows in scope. A line the catalogue does not hold stops."""
    listings = _loaded(listings)
    if not isinstance(listings, dict) or not isinstance(listings.get("items"), list):
        raise SystemExit("The read of the listings did not come back as a list of listings. %s" % NOTHING)
    items = listings["items"]
    if listings.get("count", len(items)) != len(items):
        raise SystemExit("Only %d of %d listings were read. %s" % (len(items), listings["count"], NOTHING))
    rows = [r for r in items if (not scope["sku"] or r.get("sku") == scope["sku"])
            and (not scope["category"] or r.get("category") == scope["category"])]
    if not rows:
        raise SystemExit("The catalogue holds no listing for %s. %s" % (_what(scope), NOTHING))
    return rows


def save_body(scope, listings, specs):
    """The fields of save_product_data_check, each given to the Tool step as its own argument."""
    scope = _loaded(scope)
    rows = checked_listings(scope, listings)
    specs = _loaded(specs)
    if not isinstance(specs, list):
        raise SystemExit("The specifications did not come back as a list, one for each line. %s" % NOTHING)
    found = compare({"items": rows}, specs)
    summary = "Checked %s. %s" % (_what(scope), found["summary"])
    return {"findings": found["findings"], "category": scope["category"], "summary": summary, "drafted_by": AUTHOR}


def _cell(value):
    return _plain(value) or "(nothing)"


def _kind(kind):
    return "missing" if kind == "missing" else "does not match"


def render_reply(scope, listings, specs, saved):
    """The reply in the shape the instructions set, written only when the system says the check that was built was saved."""
    scope, saved = _loaded(scope), _loaded(saved)
    body = save_body(scope, listings, specs)
    rows = checked_listings(scope, listings)
    names = {r["sku"]: r.get("name", "") for r in rows}
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = _plain(saved.get("detail") or saved.get("message") or "") if isinstance(saved, dict) else ""
        raise SystemExit("The catalogue system did not say that the check of %s was saved. No reply was written. %s"
                         % (_what(scope), said))
    if (draft.get("findings") != body["findings"] or draft.get("category") != body["category"]
            or draft.get("summary") != body["summary"] or draft.get("drafted_by") != AUTHOR):
        raise SystemExit("The saved check, version %s, does not hold the check that was built. No reply was written. Read "
                         "the saved checks before relying on any of them." % draft["version"])
    findings = body["findings"]
    allergen = [f for f in findings if f["attribute"] == "allergen_statement"]
    other = [f for f in findings if f["attribute"] != "allergen_statement"]
    by_attr = ", ".join("%s %d" % (ATTRIBUTE_WORDS[a], len([f for f in findings if f["attribute"] == a]))
                        for a in ATTRIBUTES if [f for f in findings if f["attribute"] == a])
    missing = len([f for f in findings if f["kind"] == "missing"])
    out = [CANNOT_JUDGE, ""] if scope.get("question") else []
    out += ["Summary",
            "Checked: %s." % _what(scope),
            "Listings read: %d, each with the supplier's specification." % len(rows),
            ("Findings: %d. By attribute: %s." % (len(findings), by_attr)) if findings else "Findings: none.",
            "Missing: %d. Does not match: %d." % (missing, len(findings) - missing),
            "", ALLERGEN_HEADING, ""]
    if allergen:
        out += ["| Line | Name | Missing or does not match | The listing says | The specification says |", "|---|---|---|---|---|"]
        out += ["| %s | %s | %s | %s | %s |" % (f["sku"], _cell(names[f["sku"]]), _kind(f["kind"]), _cell(f["listing_value"]),
                                              _cell(f["specification_value"])) for f in allergen]
    else:
        out.append(NO_ALLERGEN)
    out += ["", OTHER_HEADING, ""]
    if other:
        out += ["| Line | Name | Attribute | Missing or does not match | The listing says | The specification says |",
                "|---|---|---|---|---|---|"]
        out += ["| %s | %s | %s | %s | %s | %s |" % (f["sku"], _cell(names[f["sku"]]), ATTRIBUTE_WORDS[f["attribute"]],
                                                   _kind(f["kind"]), _cell(f["listing_value"]), _cell(f["specification_value"]))
                for f in other]
    else:
        out.append(NO_OTHER)
    if scope["sku"]:
        row = rows[0]
        spec = [s for s in (_loaded(x) for x in _loaded(specs)) if isinstance(s, dict) and s.get("sku") == row["sku"]][0]
        out += ["", "The line: %s, %s" % (row["sku"], _plain(row.get("name", ""))), "",
                "| Attribute | The listing says | The specification says |", "|---|---|---|"]
        out += ["| %s | %s | %s |" % (ATTRIBUTE_WORDS[a], _cell((row.get("attributes") or {}).get(a)), _cell(spec.get(a)))
                for a in ATTRIBUTES]
    out += ["", "Draft: version %s of the check is saved. It changes no listing." % draft["version"], LAST_LINE]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py listings.json spec1.json spec2.json ...     prints the findings of every listing
    import sys
    listings = json.load(open(sys.argv[1], encoding="utf-8"))
    specs = [json.load(open(p, encoding="utf-8")) for p in sys.argv[2:]]
    print(json.dumps(compare(listings, specs), indent=1))

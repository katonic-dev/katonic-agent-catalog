"""A draft is kept only with words that can be read: every save of every system refuses a row whose required text is blank,
and keeps a draft with a blank author as the agent's. A blank is not only spaces: a zero-width space and a Hangul filler
show nothing either."""
import json

from conftest import ALL_SYSTEMS, H

BLANKS = ("   ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f")
IDS = {"referral_id": "REF-6101", "service": "orthopaedics", "encounter_id": "ENC-7101", "snapshot_date": "2026-11-30",
       "shift_id": "NSH-7401", "list_id": "THL-4101", "reconciliation_id": "MRC-5101", "notice_id": "RCL-7702",
       "incident_id": "INC-9101", "sample_id": "AUD-9201", "file_id": "CRD-9301", "complaint_id": "CMP-9401",
       "request_id": "PA-8101", "claim_id": "CLM-8201", "query_id": "CQ-8401", "bill_id": "BIL-8501"}
WEEKS = {"save_rota_gap_review": "2026-12-07", "save_outpatient_no_show_review": "2026-11-16"}


def example(schema, doc, name=""):
    """A body with a word in every field, from the save's own schema."""
    if "allOf" in schema:
        schema = schema["allOf"][0]
    if "$ref" in schema:
        schema = doc["components"]["schemas"][schema["$ref"].rsplit("/", 1)[1]]
    if "enum" in schema:
        return schema["enum"][0]
    if "properties" in schema:
        return {k: example(v, doc, k) for k, v in schema["properties"].items()}
    if schema.get("type") == "array":
        return [example(schema["items"], doc, name)]
    return "WLE-6301" if name in ("entry_id", "entry_and_patient") else "Words"


def saves(client):
    for system in ALL_SYSTEMS:
        doc = client.get(f"/{system}/openapi.json").json()
        for path, item in doc["paths"].items():
            op = item.get("post")
            if op and op["x-effect"] == "draft":
                yield f"/{system}{path}", op, doc


def required_texts(schema, doc, at=()):
    """The place of each text a body must hold, as the keys that lead to it."""
    if "$ref" in schema:
        schema = doc["components"]["schemas"][schema["$ref"].rsplit("/", 1)[1]]
    if schema.get("type") == "array":
        yield from required_texts(schema["items"], doc, (*at, 0))
    for k, v in schema.get("properties", {}).items():
        if v.get("type") == "string" and v.get("minLength") and k in schema.get("required", []):
            yield (*at, k)
        else:
            yield from required_texts(v, doc, (*at, k))


def test_every_save_refuses_blank_words_and_names_the_author(client):
    seen = 0
    for path, op, doc in saves(client):
        name = path.split("{")[1].split("}")[0]
        url = path.replace("{" + name + "}", WEEKS[op["operationId"]] if name == "week" else IDS.get(name, name))
        schema = op["requestBody"]["content"]["application/json"]["schema"]
        body = example(schema, doc)
        for blank in BLANKS:
            saved = client.post(url, headers=H, json={**body, "drafted_by": blank})
            assert saved.status_code == 200, (url, saved.text)
            assert saved.json()["draft"]["drafted_by"] == "agent", (url, blank)
        places = list(required_texts(schema, doc))
        assert places, url
        for place in places:
            for blank in BLANKS:
                sent = json.loads(json.dumps(body))
                part = sent
                for key in place[:-1]:
                    part = part[key]
                part[place[-1]] = blank
                refused = client.post(url, headers=H, json=sent)
                assert refused.status_code == 422, (url, place, blank)
                assert "the text is blank. Nothing was saved." in refused.json()["detail"], (url, place)
        seen += 1
    assert seen == 18

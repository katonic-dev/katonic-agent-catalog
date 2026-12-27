"""A draft is kept only with words that can be read: every save of every system refuses a row whose required text is blank,
and keeps a draft with a blank author as the agent's. A blank is not only spaces: a zero-width space and a Hangul filler
show nothing either. A text with a character that cannot be written is refused in every field."""
import copy
import json

from conftest import ALL_SYSTEMS, H

BLANKS = ("   ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f")
IDS = {"referral_id": "REF-6101", "service": "orthopaedics", "encounter_id": "ENC-7101", "snapshot_date": "2026-11-30",
       "shift_id": "NSH-7401", "list_id": "THL-4101", "reconciliation_id": "MRC-5101", "notice_id": "RCL-7702",
       "incident_id": "INC-9101", "sample_id": "AUD-9201", "file_id": "CRD-9301", "complaint_id": "CMP-9401",
       "request_id": "PA-8101", "claim_id": "CLM-8201", "query_id": "CQ-8401", "bill_id": "BIL-8501"}
WEEKS = {"save_rota_gap_review": "2026-12-07", "save_outpatient_no_show_review": "2026-11-16"}


KEPT = (  # names stored as sent, code point by code point
    "\u09b0\u200d\u09cd\u09af\u09be\u09ac",  # Bengali: RA, joiner, VIRAMA, YA
    "\u0cb0\u200d\u0ccd\u0caf\u0cbe\u0cae",  # Kannada: the same pattern
    "\u182a\u180b\u1820",  # Mongolian: a variation selector after a letter
    "\u182c\u1820\u180e\u1820",  # Mongolian: the vowel separator
    "\u0645\u0647\u200c\u0631\u062e",  # Persian: a non-joiner
    "\u0915\u094d\u200d\u0937", "\u0915\u094d\u200c\u0937",  # Devanagari: VIRAMA and a joiner, and a non-joiner
    "\u0dc1\u0dca\u200d\u0dbb\u0dd3",  # Sinhala
    "\u0d05\u0d28\u0d4d\u200d",  # Malayalam: a joiner at the end
    "\u0639\u0644\u064a\u200f \u062d\u0633\u0646",  # Arabic: a right-to-left mark inside
    "\u738b\u845b\U000e0100",  # CJK: a variation selector at the end
    "Ilka \U0001f469\u200d\u2695\ufe0f Warren", "Ilka \U0001f469\u200d\u2695\ufe0f",  # an emoji sequence, inside and at the end
    "Jos\u00e9 Mar\u00eda", "Jose\u0301 Mari\u0301a",  # NFC and NFD
    "O'Brien", "Ilka  Warren", "\u738b\u3000\u5c0f\u660e",
    "Il\u200bka\ufeff Wa\u2060rren", "Ilka\u00a0\tWarren",  # what is taken off at an end stays inside
    "\u200dIlka Warren\u200c", "\ufe0fIlka Warren\u180e", "\u3164Ilka Warren\u2800", "\u0301Ilka Warren\u0301", "\u200eIlka Warren\u200f")
ENDS = ("\u200b", "\ufeff", "\u2060", " ", "\t", "\n", "\u00a0", "\u3000", " \u200b \ufeff\u2060\u00a0\u200b", "\u2060 \ufeff\n")
NAMES = {**{name: name for name in KEPT},  # as sent -> as stored
         **{sent: "Ilka  Warren" for end in ENDS for sent in (end + "Ilka  Warren", "Ilka  Warren" + end, end + "Ilka  Warren" + end)},
         "\u200b \u0d05\u0d28\u0d4d\u200d\ufeff": "\u0d05\u0d28\u0d4d\u200d"}


def test_a_name_is_stored_as_sent_less_the_blanks_at_its_ends(client):
    body = {"rows": [{"what_the_letter_must_hold": "the balance", "what_the_record_shows": "USD 400.00", "mark": "recorded"}],
            "letter_text": "Dear Ms Morrow.", "proposal": "for the billing team leader to approve and send"}
    for sent, stored in NAMES.items():
        draft = client.post("/revenue/bills/BIL-8501/letters", headers=H, json={**body, "drafted_by": sent}).json()["draft"]
        assert ascii(draft["drafted_by"]) == ascii(stored), ascii(sent)
        b = client.post("/revenue/bills/BIL-8501/letters/send", headers=H, json={"sent_by": sent}).json()
        assert ascii(b["letter"]["sent_by"]) == ascii(stored), ascii(sent)
        assert f"recorded as sent by {stored}, from draft" in b["message"], ascii(sent)
        read = client.get(f"/revenue/letters/{b['letter']['id']}", headers=H).json()
        assert ascii(read["sent_by"]) == ascii(stored), ascii(sent)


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


def texts(schema, doc, at=()):
    """The place of each field of a body that is a text, a choice among words included."""
    for option in (schema, *schema.get("anyOf", []), *schema.get("allOf", [])):
        if "$ref" in option:
            yield from texts(doc["components"]["schemas"][option["$ref"].rsplit("/", 1)[1]], doc, at)
        elif option.get("type") == "array":
            yield from texts(option["items"], doc, (*at, 0))
        elif option.get("type") == "string":
            yield at
        for k, v in option.get("properties", {}).items():
            yield from texts(v, doc, (*at, k))


def test_every_save_refuses_a_text_that_cannot_be_written(client, store):
    held = copy.deepcopy(store.data)
    seen = 0
    for path, op, doc in saves(client):
        name = path.split("{")[1].split("}")[0]
        url = path.replace("{" + name + "}", WEEKS[op["operationId"]] if name == "week" else IDS.get(name, name))
        schema = op["requestBody"]["content"]["application/json"]["schema"]
        places = list(texts(schema, doc))
        assert ("drafted_by",) in places and any(0 in place for place in places), url
        for place in places:
            sent = json.loads(json.dumps(example(schema, doc)))
            part = sent
            for key in place[:-1]:
                part = part[key]
            part[place[-1]] = "ab\ud800"  # half of a surrogate pair, sent as its escape
            refused = client.post(url, headers={**H, "Content-Type": "application/json"}, content=json.dumps(sent))
            assert refused.status_code == 422, (url, place, refused.text)
            assert "holds a character that cannot be written. Nothing was saved." in refused.json()["detail"], (url, place)
        seen += 1
    assert seen == 18 and store.data == held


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
        for sent, stored in NAMES.items():
            saved = client.post(url, headers=H, json={**body, "drafted_by": sent})
            assert ascii(saved.json()["draft"]["drafted_by"]) == ascii(stored), (url, ascii(sent))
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

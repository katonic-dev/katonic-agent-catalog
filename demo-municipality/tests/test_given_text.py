"""What every body takes as a text and as a figure (systems/given_text.py), checked on every operation of the company."""
import types
import typing

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel, TypeAdapter, ValidationError

from municipality_demo.app import create_app
from municipality_demo.systems import (cases_member_enquiries, cases_ombudsman, licensing_due,
                                       licensing_visits)
from municipality_demo.systems.given_text import quoted_in, says_something, shows_nothing
from conftest import H, SYSTEMS, make_env

NOT_FIGURES = ["1e999", "-1e999", "Infinity", "NaN", "1e308", "-1e308"]
BLANK = ["", " ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f", " \u2060\u3000", "\ufe0f", "\u034f"]
# A quote's words, an id and a date are held to the records by the save itself, which names the record in its refusal.
HELD_TO_RECORDS = {"words", "quote", "source", "sources", "ground", "project", "callers_words", "description", "code", "session",
                   "service_code", "section_id", "resident_id", "premises_id", "tender_id", "objection_id",
                   "licence_id", "proposed_follow_up", "language"}


@pytest.fixture(scope="module")
def every():
    with TestClient(create_app(make_env()), raise_server_exceptions=False) as client:
        yield client


def models_in(kind):
    if isinstance(kind, type) and issubclass(kind, BaseModel):
        yield kind
        for f in kind.model_fields.values():
            yield from models_in(f.annotation)
    for arg in typing.get_args(kind):
        yield from models_in(arg)


def bodies(client):
    """Every body model of every operation, the models inside it included, by the operation's name."""
    out = {}
    for mount in client.app.routes:
        if getattr(mount, "path", "").strip("/") not in SYSTEMS:
            continue
        for route in mount.app.routes:
            body = getattr(route, "body_field", None)
            if body is not None:
                out[route.operation_id] = list(dict.fromkeys(models_in(body.field_info.annotation)))
    return out


def test_every_figure_of_every_body_is_a_number_the_systems_can_work_with(every):
    seen = 0
    for op, models in bodies(every).items():
        for model in models:
            for name, field in model.model_fields.items():
                adapter = TypeAdapter(typing.Annotated[field.annotation, field])
                if not any(k is float for k in leaves(field.annotation)):
                    continue
                seen += 1
                for text in NOT_FIGURES:
                    for value in (float(text), [float(text)], {"x": float(text)}):
                        try:
                            adapter.validate_python(value)
                        except ValidationError:
                            continue
                        pytest.fail(f"{op}: {model.__name__}.{name} takes {value}")
    assert seen >= 40


def leaves(kind):
    args = [a for a in typing.get_args(kind) if isinstance(a, type) or typing.get_args(a)
            or isinstance(a, types.GenericAlias)]
    if not args:
        yield kind
    for a in args:
        yield from leaves(a)


@pytest.mark.parametrize("path,body", [
    ("/licensing/building-permit-applications/BPA-5301/figures", '{"front_setback_m": %s}'),
    ("/licensing/building-permit-applications/BPA-5301/figures", '{"plot_area_sqm": 480, "footprint_sqm": %s}'),
    ("/licensing/licence-applications/LAP-5101/figures", '{"floor_areas": [{"by": "x", "floor_area_sqm": %s}]}'),
    ("/finance/bids/BBD-4501/figures", '{"lines": [], "stated_overall_usd": %s}'),
    ("/benefits/applications/HAA-7101/figures", '{"savings": [{"by": "x", "savings_usd": %s}]}'),
    ("/procurement/awards/AWD-9404/notice-figures", '{"values": [{"paper_id": "AWP-9404-1", "value_usd": %s}]}'),
])
@pytest.mark.parametrize("figure", ["Infinity", "1e999", "1e308", "NaN"])
def test_a_figure_that_is_no_number_is_refused_and_not_worked_out(every, path, body, figure):
    r = every.post(path, headers={**H, "content-type": "application/json"}, content=body % figure)
    assert r.status_code == 422 and r.json()["applied"] is False and "The request is not valid" in r.json()["detail"]
    assert every.post(path, headers={**H, "content-type": "application/json"}, content=body % "12.5").status_code == 200


def test_a_plot_too_small_to_measure_gives_no_coverage(every):
    r = every.post("/licensing/building-permit-applications/BPA-5301/figures", headers=H,
                   json={"plot_area_sqm": 1e-300, "footprint_sqm": 80})
    assert r.status_code == 200 and r.json()["coverage"]["coverage_percent"] is None


def test_every_save_needs_a_text_that_shows_something(every):
    saves = {op: models for op, models in bodies(every).items() if op.startswith("save_")}
    assert len(saves) >= 44
    checked = 0
    for op, models in saves.items():
        for model in models:
            for name, field in model.model_fields.items():
                if field.annotation is not str:
                    continue
                adapter = TypeAdapter(typing.Annotated[field.annotation, field])
                if name == "drafted_by":
                    assert [adapter.validate_python(b) for b in BLANK] == ["agent"] * len(BLANK), op
                    assert adapter.validate_python("Ines") == "Ines"
                if not field.is_required() or name in HELD_TO_RECORDS:
                    continue
                checked += 1
                assert adapter.validate_python("a line") == "a line"
                for b in BLANK:
                    with pytest.raises(ValidationError):
                        adapter.validate_python(b)
                        pytest.fail(f"{op}: {model.__name__}.{name} takes {b!r}")
    assert checked >= 90


def test_a_text_that_shows_nothing_and_a_quote_of_nothing():
    assert all(shows_nothing(b) for b in BLANK) and not shows_nothing("-") and not shows_nothing("\u200ba")
    assert quoted_in("the  rear exit.", "It was the rear exit") and not quoted_in("the front exit", "the rear exit")
    assert not any(quoted_in(q, "the rear exit.") for q in ("", "  ", ".", " , ; "))
    signs = ("-", "'", "/", "(", "$", "-'", "\u2014", "\u3164")
    assert not any(says_something(q) or quoted_in(q, f"a {q} b") for q in signs)
    assert says_something("7") and says_something("\u0627\u0644") and quoted_in("7", "at 7 Quay Street")


QUOTE_OF_NOTHING = [
    ("/licensing/licence-applications/LAP-5101/checks", "LAD-5101-1", {
        "rule": "LR-1", "what_the_application_shows": "x", "mark": "met"}, "for the licensing officer to decide, every rule met"),
    ("/licensing/building-permit-applications/BPA-5301/reviews", None, {
        "rule": "BR-1", "what_the_drawings_show": "x", "mark": "met"}, "for the building control officer to decide, every rule met"),
    ("/benefits/applications/HAA-7101/assessments", "HAE-7101-1", {
        "rule": "EL-1", "what_the_application_shows": "x", "mark": "met"}, "for the benefits officer, the rules are met"),
    ("/procurement/awards/AWD-9414/drafts", "AWP-9414-1", {
        "part": "CN-1 Title", "what_the_records_show": "x", "standing": "given"},
     "for the procurement officer, the notice is ready to check before it is published"),
]


@pytest.mark.parametrize("path,source,row,proposal", QUOTE_OF_NOTHING, ids=[q[0].split("/")[2] for q in QUOTE_OF_NOTHING])
@pytest.mark.parametrize("words", [".", "   ", " .;", "-", "'", "/"])
def test_a_quote_of_nothing_is_not_in_its_document(every, path, source, row, proposal, words):
    if source is None:
        sheets = every.app.state.ctx.store.data["lc_permit_applications"]["BPA-5301"]
        source = every.get("/licensing/building-permit-applications/BPA-5301/file", headers=H).json()["documents"][0][
            "document_id"] if sheets else ""
    r = every.post(path, headers=H, json={"rows": [{**row, "quotes": [{"source": source, "words": words}]}], "proposal": proposal})
    assert r.status_code == 422 and f"the words given for {source} are not in it" in r.text and "Nothing was saved" in r.text


@pytest.mark.parametrize("path,module,field,record_set", [
    ("/licensing/inspection-due/2027-02/drafts", licensing_due, "quote", None),
    ("/licensing/inspection-bookings/INB-5701/drafts", licensing_visits, "quote", None),
    ("/cases/ombudsman-enquiries/%s/drafts", cases_ombudsman, "quotes", "cs_ombudsman_enquiries"),
    ("/cases/member-enquiries/MEQ-8602/briefings", cases_member_enquiries, "quotes", None),
], ids=["due list", "brief", "ombudsman pack", "briefing"])
def test_an_optional_quote_of_signs_only_is_refused_and_an_empty_one_is_none(every, path, module, field, record_set):
    if record_set:
        path = path % next(iter(every.app.state.ctx.store.data[record_set]))
    row = {"part": "x", "what_the_records_show": "x", "standing": module.STANDINGS[0]}
    body = {"rows": [row], "proposal": module.PROPOSALS[0], "reply_paragraphs": [{"text": "x", "sources": "REQ-6124"}]}
    if module is not cases_member_enquiries:
        del body["reply_paragraphs"]
    for words, status in ((".", 422), (" ;", 422), ("-", 422), ("\u3164", 422), ("  ", 200), ("", 200)):
        given = {**row, field: [words] if field == "quotes" else words}
        r = every.post(path, headers=H, json={**body, "rows": [given]})
        assert r.status_code == status, (words, r.text)


def test_every_check_of_quoted_words_takes_a_quote_of_signs_for_none():
    """Every helper of the systems that holds a quote to a text, tried on a text that holds the sign itself."""
    import importlib
    import inspect
    import pkgutil

    from municipality_demo import systems
    text = "the rear - / ( \u2013 exit"
    record = {"title": text, "heading": text, "subject": text, "text": text, "complaint": text, "lines": [text], "body": [text],
              "paragraphs": [text], "parts": [{"text": text}]}
    seen = 0
    for found in pkgutil.iter_modules(systems.__path__):
        module = importlib.import_module(f"municipality_demo.systems.{found.name}")
        for name, held in inspect.getmembers(module, inspect.isfunction):
            takes = inspect.signature(held).parameters
            if held.__module__ != module.__name__ or list(takes)[1:] != ["quote"]:
                continue
            seen += 1
            kind = next(iter(takes.values())).annotation
            given = text if kind == "str" else [text] if kind == "list[str]" else record
            assert held(given, "the rear"), (module.__name__, name)
            for sign in ("-", "/", "(", "\u2013", "- /"):
                assert not held(given, sign), (module.__name__, name, sign)
    assert seen >= 20

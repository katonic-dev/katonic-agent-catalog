"""The service as a whole: sign-in, the simulated-data marks, the OpenAPI documents, reset and arrivals, and the rules
the data keeps: the same data on every start, every date built from the company date and Gregorian, no word that counts
time or names a day of the week, no identifier that could be a real one, no name the data does not hold, no id held
twice, and nothing that is not Arabic in what a model or a person reads.

A list of real names would publish them, so there is none here: the tests hold the schemes instead."""
import json
import re
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openapi_spec_validator import validate

from saudi_company import events
from saudi_company.app import create_app
from saudi_company.config import COMPANY_NAME, COMPANY_NAME_EN, SIMULATED_NOTICE
from saudi_company.connect import TEXT
from saudi_company.seed import build_all, parts
from saudi_company.seed_common import MONTHS
from saudi_company.systems import discovered
from conftest import ALL_SYSTEMS, H, TODAY, each, make_env, sample_read
from arabic_text import (ARABIC, REGISTER_NUMBER, TAX_NUMBER, identifier_faults, law_or_hijri_in, not_arabic,
                         record_time_words_in, strings, time_words_in, typing_faults, unknown_names_in)

TODAY_D = date.fromisoformat(TODAY)

ENGLISH_TIME_WORDS = ("yesterday", "last week", "last night", "days ago", "hours ago", "minutes ago", "this morning",
                      "this evening", "tonight", "tomorrow", "next week", "monday", "tuesday", "wednesday", "thursday",
                      "friday", "saturday", "sunday", "over the weekend", "earlier today")
MARKS = ("(قراءة فقط)", "(مسودة)", "(تغيير)")  # how the summary of a POST ends
LIBRARY = Path(__file__).resolve().parents[2] / "saudi" / "library"


def all_text(value) -> str:
    return json.dumps(value, ensure_ascii=False).lower()


def known_names() -> list:
    """The companies, factories and bodies the data names: the registry's, and the names a system alone holds as text
    (the issuers of invoices, the bidders), which its seed module lists in OUTSIDE_NAMES."""
    data = build_all(TODAY_D)
    held = [r["name"] for key in ("rg_entities", "rg_counterparties") for r in data[key].values()]
    return held + [name for module in parts().values() for name in getattr(module, "OUTSIDE_NAMES", ())]


def faults_in(text: str) -> list:
    """What no text of the company may hold, wherever it stands. Names are looked at in the data alone: a description has
    ordinary phrases such as لكل شركة رقمها."""
    return (not_arabic(text) + typing_faults(text) + time_words_in(text) + identifier_faults(text)
            + law_or_hijri_in(text))


def test_health_needs_no_key_and_gives_the_company_date(client):
    r = client.get("/health")
    body = r.json()
    assert r.status_code == 200 and body["company_date"] == TODAY and body["company"] == "مجموعة غيمران"
    assert r.headers["x-demo-data"] == "simulated" and client.get("/healthz").status_code == 200


def test_a_data_operation_needs_the_key_in_either_header(client):
    path, _, _ = sample_read(client, ALL_SYSTEMS[0])
    assert client.get(path).status_code == 401
    assert client.get(path, headers={"X-API-Key": "wrong"}).status_code == 401
    assert client.get(path, headers=H).status_code == 200
    assert client.get(path, headers={"Authorization": f"Bearer {H['X-API-Key']}"}).status_code == 200
    assert client.post("/admin/reset").status_code == 401


def test_with_sign_in_off_no_key_is_needed():
    c = TestClient(create_app(make_env(SAUDI_AUTH="off")))
    path, _, _ = sample_read(c, ALL_SYSTEMS[0])
    assert c.get(path).status_code == 200
    assert "sign-in is OFF" in c.get("/").text


@pytest.mark.parametrize("system", ALL_SYSTEMS)
def test_every_json_answer_says_the_data_is_simulated(client, system):
    path, ident, _ = sample_read(client, system)
    for asked in (path, path.replace(ident, "NOPE"), "/admin/state"):
        r = client.get(asked, headers=H)
        assert r.json()["demo_data"] is True and r.headers["x-demo-data"] == "simulated", asked


@pytest.mark.parametrize("system", ALL_SYSTEMS)
def test_each_system_has_a_valid_openapi_303_document_made_for_a_model(client, system):
    doc = client.get(f"/{system}/openapi.json").json()
    assert doc["openapi"] == "3.0.3"
    validate(doc)
    assert doc["paths"], f"{system} has no operation"
    for item in doc["paths"].values():
        for method, op in item.items():
            assert re.fullmatch(r"[a-z]+(_[a-z]+)+", op["operationId"])
            assert op["summary"] and len(op["description"]) > 60, op["operationId"]
            assert ARABIC.search(op["summary"]) and ARABIC.search(op["description"]), \
                f"{op['operationId']}: the summary and the description a model reads are written in Arabic"
            marks = [m for m in MARKS if op["summary"].endswith(m)]
            if method == "get":
                assert not marks and not op["summary"].endswith("."), op["operationId"]
            else:
                assert len(marks) == 1, f"{op['operationId']}: the summary of a POST ends in one of {MARKS}"


def test_operation_ids_are_unique_across_the_service(client):
    seen = []
    for system in ALL_SYSTEMS:
        doc = client.get(f"/{system}/openapi.json").json()
        seen += [op["operationId"] for item in doc["paths"].values() for op in item.values()]
    assert len(seen) == len(set(seen))


def test_no_operation_or_field_of_the_documents_holds_what_no_text_of_the_company_may(client):
    for system in ALL_SYSTEMS:
        for text in strings(client.get(f"/{system}/openapi.json").json()):
            assert not faults_in(text), f"{system}: {text!r}: {faults_in(text)}"


def test_the_same_date_gives_the_same_data():
    assert build_all(TODAY_D) == build_all(TODAY_D)


def dates_in(value) -> set:
    """Every date the data holds, as YYYY-MM-DD or written out as 27 نوفمبر 2026."""
    text = json.dumps(value, ensure_ascii=False)
    return set(re.findall(r"\d{4}-\d{2}-\d{2}", text)) | set(re.findall(rf"\d{{1,2}} (?:{'|'.join(MONTHS)}) \d{{4}}", text))


def test_another_date_moves_every_date_with_it():
    """Nothing in the data is typed as a fixed date: no date of the data for the company date is also in the data for
    two other dates in different years."""
    first = dates_in(build_all(TODAY_D))
    typed = first & dates_in(build_all(date(2027, 8, 17))) & dates_in(build_all(date(2028, 11, 20)))
    assert not typed, f"dates that do not move with the company date: {sorted(typed)[:5]}"


def test_no_text_in_the_data_counts_time_or_names_a_weekday():
    for text in strings(build_all(TODAY_D)):
        for word in ENGLISH_TIME_WORDS:
            assert not re.search(rf"\b{word}\b", text.lower()), (word, text)
        assert not record_time_words_in(text), (record_time_words_in(text), text)


def test_the_time_word_check_catches_what_it_is_for():
    for text in ("وصل الخطاب أمس.", "يُسلم غدًا إلى الموقع", "سنرد غدا", "استلمنا الفاتورة الأسبوع الماضي.", "ينعقد الاجتماع يوم الاثنين",
                 "الموعد للأحد", "والجمعة عطلة", "وقريبًا يصدر القرار", "المدير الآن في إجازة", "كما حدث بالأمس"):
        assert time_words_in(text), text
    for text in ("تعطل الجهاز قبل 3 أيام", "قُدم الطلب منذ 5 أشهر", "ركبه الفني قبل يومين", "أبلغنا قبل 18 يوما"):
        assert record_time_words_in(text) and not time_words_in(text), text
    for text in ("غداء عمل مع ضيوف", "المبلغ تقريبا 500 ريال", "ينتهي في اليوم الثلاثين", "في اليوم التالي للاستلام",
                 "الجمعة والسبت ليسا يومي عمل", "نرجو الرد في أقرب وقت", "قبل 27 نوفمبر 2026", "قبل بدء السفر", "بعد 30 يوما من التاريخ",
                 "هذا الشهري", "صلاحية مدير الإدارة لأحد البنود"):
        assert not record_time_words_in(text), (text, record_time_words_in(text))


def test_nothing_in_the_data_could_be_taken_for_a_real_identifier_or_name():
    known = known_names()
    for text in strings(build_all(TODAY_D)):
        assert not identifier_faults(text), (identifier_faults(text), text)
        assert not unknown_names_in(text, known), (unknown_names_in(text, known), text)
        assert not law_or_hijri_in(text), (law_or_hijri_in(text), text)


def test_every_tax_and_commercial_register_number_of_the_data_keeps_to_the_simulated_scheme():
    """Whatever record set holds them: a field named tax_number or commercial_register, and every run of 15 or 10 digits
    in a text. A case about a tax number with the wrong count of digits is the one exception: it begins as the scheme
    does and has another length."""
    def pairs(value, key=""):
        if isinstance(value, dict):
            for k, v in value.items():
                yield from pairs(v, k)
        elif isinstance(value, list):
            for v in value:
                yield from pairs(v, key)
        else:
            yield key, value

    seen = {"tax": set(), "register": set()}
    for key, value in pairs(build_all(TODAY_D)):
        text = str(value if value is not None else "")
        for run in re.findall(r"(?<!\d)\d{15}(?!\d)", text):
            assert TAX_NUMBER.fullmatch(run), run
            seen["tax"].add(run)
        for run in re.findall(r"(?<!\d)\d{10}(?!\d)", text):
            assert REGISTER_NUMBER.fullmatch(run), run
            seen["register"].add(run)
        if key.endswith("tax_number") and text:
            assert text.startswith("399900000"), text
        if key.endswith("commercial_register") and text:
            assert REGISTER_NUMBER.fullmatch(text), text
    assert len(seen["tax"]) >= 20 and len(seen["register"]) >= 20


def test_the_identifier_name_and_law_checks_catch_what_they_are_for():
    for text in ("الرقم الضريبي 300012345600003", "399900000001014", "السجل التجاري 1010123456", "الجوال 0551234567",
                 "055 123 4567", "+966551234567", "الهاتف 011 234 5678", "920012345", "SA4420000001234567891234",
                 "SA44 2000 0001 2345 6789 1234", "a.b@company.sa", "x@example.sa.net"):
        assert identifier_faults(text), text
    for text in ("الرقم الضريبي 399900000001013", "39990000000304", "9999000101", "1,250,000.00 ريال", "WS-20417", "GMP-201",
                 "a.b@example.com", "maintenance@hotel.example.sa.", "2026-11-30T10:20"):
        assert not identifier_faults(text), (text, identifier_faults(text))
    known = ["شركة سدفان للضواغط والتبريد", "غيمران التجارية"]
    assert unknown_names_in("ورد عرض من شركة الأفق", known) and unknown_names_in("خطاب من وزارة المالية", known)
    assert not unknown_names_in("باسم شركة سدفان وشركة غيمران، وفي مصنع المجموعة ومنشأة الطرف الثاني، وتتحمل الشركة النقل", known)
    for text in ("وفق المادة 12 من نظام العمل", "الصادر بالمرسوم الملكي", "15 رمضان", "1448 هـ", "1448هـ"):
        assert law_or_hijri_in(text), text
    for text in ("وفق المادة 12 من هذا العقد", "الرصيد صفر", "نظام العقود", "القاعدة GER-3 من اللائحة"):
        assert not law_or_hijri_in(text), text


# ---------------------------------------------------------------- nothing but Arabic

def returned_text(client) -> dict:
    """Every Arabic string the service can return, by where it comes from: the data, each OpenAPI document and MCP
    tool list, the pages, the notice, each system's name and line, the answers to an id it does not hold, to a name it
    does not know and to a missing key, and the message of each arrival."""
    found = {"data": json.dumps(build_all(TODAY_D), ensure_ascii=False), "notice": SIMULATED_NOTICE,
             "landing page": client.get("/").text, "connect page": client.get("/connect").text,
             "connect page words": json.dumps(TEXT["ar"], ensure_ascii=False),
             "without a key": client.get(sample_read(client, ALL_SYSTEMS[0])[0]).text}
    for module in discovered():
        system = module.KEY
        found[f"{system} name"] = module.TITLE + module.LINE
        found[f"{system} document"] = client.get(f"/{system}/openapi.json").content.decode("utf-8")
        found[f"{system} tools"] = client.post(f"/{system}/mcp", headers=H, json={
            "jsonrpc": "2.0", "id": 1, "method": "tools/list"}).content.decode("utf-8")
        path, ident, operation = sample_read(client, system)
        found[f"{system} not held"] = client.get(path.replace(ident, ident.split("-")[0] + "-999999"), headers=H).text
        found[f"{system} unknown name"] = client.get(path + ("&" if "?" in path else "?") + "no_such_name=1", headers=H).text
        found[f"{system} mcp refusal"] = client.post(f"/{system}/mcp?effects=read", headers=H, json={
            "jsonrpc": "2.0", "id": 1, "method": "tools/call",
            "params": {"name": operation, "arguments": {"no_such_name": 1}}}).content.decode("utf-8")
        doc = client.get(f"/{system}/openapi.json").json()
        for write in [op["operationId"] for item in doc["paths"].values() for op in item.values() if op["x-effect"] != "read"]:
            found[f"{system} {write} not on a read address"] = client.post(f"/{system}/mcp?effects=read", headers=H, json={
                "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": write, "arguments": {}}}).content.decode("utf-8")
    for kind in events.KINDS:
        found[f"arrival {kind}"] = client.post(f"/admin/simulate/{kind}", headers=H).text
    return found


def test_nothing_the_service_returns_holds_what_an_arabic_text_does_not(client):
    """No character of another script, no Persian letter, no Arabic-Indic digit, no tatweel, no ASCII comma next to an
    Arabic letter, no word that counts time, no identifier that could be real, anywhere the service answers. A
    system's records, rules and messages fall under this the moment the system is there."""
    faults = {where: faults_in(text) for where, text in returned_text(client).items()}
    faults = {where: found for where, found in faults.items() if found}
    assert not faults, faults


def test_no_rule_document_of_the_pack_holds_what_an_arabic_text_does_not():
    """The rule documents in saudi/library are written from the seeds, and a model reads them. The folder is looked at
    only when the test runs, so the rest of this file runs where the pack is not next to the company."""
    documents = sorted(LIBRARY.rglob("*.md")) if LIBRARY.is_dir() else []
    if not documents:
        pytest.skip("the pack has no rule document in saudi/library")
    faults = {}
    for path in documents:
        found = faults_in(path.read_text(encoding="utf-8"))
        if found:
            faults[path.relative_to(LIBRARY).as_posix()] = found
    assert not faults, faults


def test_the_arabic_check_catches_what_it_is_for():
    assert not_arabic("لم يحسم في 本次会议") == list("本次会议")
    assert not_arabic("ی") == ["ی"] and not_arabic("کتاب") == ["ک"] and not_arabic("회의") and not_arabic("договор")
    assert not_arabic("۱۲٣") == ["۱", "۲", "٣"]
    assert not not_arabic("المدير المالي خالد المزيداني (GME-1201)، بمبلغ 12,500 ريال؛ «أولًا»")
    for text in ("العقد, والملحق", "هل وصل الجهاز?", "أولا; ثانيا", "محـــاكاة"):
        assert typing_faults(text), text
    for text in ("العقد، والملحق؟", "12,500 ريال", "GPR-6101, GPR-6102", "read,draft"):
        assert not typing_faults(text), text


# ---------------------------------------------------------------- ids, pages, reset, arrivals

def test_ids_never_collide_across_record_sets():
    data = build_all(TODAY_D)
    seen: dict = {}
    for name, records in data.items():
        if not isinstance(records, dict):
            continue
        for key in records:
            if re.fullmatch(r"[A-Z]{2,4}-[0-9A-Z-]+", str(key)):
                assert key not in seen, f"{key} is in {seen.get(key)} and in {name}"
                seen[key] = name


def test_each_record_set_keeps_to_its_own_prefix():
    """A prefix is held by one record set, so an id says which set it is in."""
    owner: dict = {}
    for name, records in build_all(TODAY_D).items():
        for key in records if isinstance(records, dict) else []:
            prefix = str(key).split("-")[0]
            assert owner.setdefault(prefix, name) == name, f"{prefix} is used by {owner[prefix]} and {name}"


def test_the_landing_page_lists_every_system_and_shows_no_key(client):
    page = client.get("/").text
    assert f"{COMPANY_NAME} (محاكاة)" in page and f"{COMPANY_NAME_EN} (simulated)" in page
    assert "مجموعة غيمران (محاكاة)" in page and "Ghaymaran Group (simulated)" in page and 'lang="ar" dir="rtl"' in page
    assert SIMULATED_NOTICE in page
    assert all(f"{system}/openapi.json" in page for system in ALL_SYSTEMS) and H["X-API-Key"] not in page


def test_the_readme_lists_every_system_with_its_operations_and_every_record_prefix(client, store):
    page = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
    line = next(x for x in page.splitlines() if x.startswith("- أرقام السجلات"))
    for m in discovered():
        row = next((x for x in page.splitlines() if x.startswith(f"| {m.TITLE} | /{m.KEY} |")), "")
        paths = client.get(f"/{m.KEY}/openapi.json").json()["paths"]
        effects = [op["x-effect"] for item in paths.values() for op in item.values()]
        reads, drafts, changes = effects.count("read"), effects.count("draft"), effects.count("change")
        assert reads + drafts + changes == len(effects)
        said = f"{len(effects)}، وكلها قراءة" if reads == len(effects) else f"{len(effects)}: قراءة {reads}، مسودة {drafts}"
        said += f"، تغيير {changes}" if changes else ""
        assert row.endswith(f"| {said} |"), m.KEY
    prefixes = {str(ident).split("-")[0] for records in store.data.values() if isinstance(records, dict) for ident in records}
    assert prefixes == set(re.findall(r"[A-Z]{2,4}", line))
    assert all(f"{prefix}-" in page for prefix in prefixes)


def test_every_system_has_a_docs_page_that_loads_nothing_from_the_internet(client):
    for system in ALL_SYSTEMS:
        page = client.get(f"/{system}/docs").text
        assert "https://cdn" not in page and "unpkg" not in page, system


def test_an_unknown_system_cannot_be_put_back(client):
    assert client.post("/admin/reset/everything", headers=H).status_code == 404
    assert client.post("/admin/reset", headers=H).json()["applied"] is True


def test_every_kind_of_arrival_has_a_system_and_makes_one_new_record(client, store):
    if not events.KINDS:
        pytest.skip("no system of the company has an arrival: the registry has none")
    for kind in events.KINDS:
        assert events.SYSTEM_OF[kind] in ALL_SYSTEMS
        before = all_text(store.data)
        first = client.post(f"/admin/simulate/{kind}", headers=H).json()
        assert first["item_id"] and first["system"] == events.SYSTEM_OF[kind] and first["item_id"] in first["message"]
        assert ARABIC.search(first["message"]), "the message of an arrival is written in Arabic"
        assert all_text(store.data) != before
        assert client.get("/admin/state", headers=H).json()["changed_by"].keys() == {events.SYSTEM_OF[kind]}
        client.post(f"/admin/reset/{events.SYSTEM_OF[kind]}", headers=H)
        assert store.data == build_all(TODAY_D) and store.simulated == {}
    assert client.post("/admin/simulate/no-such-kind", headers=H).status_code == 404


@pytest.mark.parametrize("system", each([s for s in ALL_SYSTEMS if s != "registry"], "business system beside the registry"))
def test_every_business_system_saves_a_draft_and_has_an_arrival(client, system):
    """The registry only reads. Every other system of the company has a save that adds a draft and an arrival, so the
    tests that skip while the company has neither start to check with the first such system and cannot skip for good."""
    doc = client.get(f"/{system}/openapi.json").json()
    effects = [op["x-effect"] for item in doc["paths"].values() for op in item.values()]
    assert "draft" in effects, f"{system} has no operation that saves a draft"
    assert system in events.SYSTEM_OF.values(), f"{system} has no arrival"


def test_an_id_the_system_does_not_hold_answers_404_in_arabic_and_saves_nothing(client):
    paths = ["/registry/counterparties/GMP-299", "/registry/employees/GME-9999", "/registry/entities/GMC-9",
             "/legal/contracts/GLC-3199", "/finance/claims/GEX-5199/review", "/purchasing/requests/GPR-6199",
             "/tenders/booklets/GTB-4199/review", "/service/tickets/GST-7199/review"]
    for system in ALL_SYSTEMS:
        path, ident, _ = sample_read(client, system)
        paths.append(path.replace(ident, ident.split("-")[0] + "-999999"))
    for path in paths:
        r = client.get(path, headers=H)
        detail = r.json()["detail"]
        assert r.status_code == 404 and re.match("لا (?:يوجد|توجد) .+ برقم ", detail) and detail.endswith("ولم يجر حفظ أي شيء."), path
        assert client.get("/admin/changes", headers=H).json()["changed"] is False

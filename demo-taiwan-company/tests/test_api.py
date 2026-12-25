"""The service as a whole: sign-in, the simulated-data marks, the OpenAPI documents, reset and arrivals, and the rules
the data keeps: the same data on every start, every date built from the company date, no word that counts time or
names a day of the week, nothing real named, and no id held twice."""
import json
import re
from datetime import date

import pytest
from fastapi.testclient import TestClient
from openapi_spec_validator import validate

from taiwan_company import events
from taiwan_company.app import create_app
from taiwan_company.seed import build_all
from conftest import ALL_SYSTEMS, H, TODAY, make_env

TODAY_D = date.fromisoformat(TODAY)

# Words that count time from the day they are read or name a day of the week. An agent quotes what it reads, and such
# a word is untrue the next day. The Chinese words are matched anywhere; the English ones as whole words.
TIME_WORDS = ("yesterday", "last week", "last night", "days ago", "hours ago", "minutes ago", "this morning", "this evening",
              "tonight", "tomorrow", "next week", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
              "over the weekend", "earlier today")
TIME_WORDS_ZH = ("昨天", "昨日", "今天", "今日", "明天", "明日", "前天", "後天", "大前天", "上週", "下週", "本週", "這周",
                 "上個月", "下個月", "本月", "上月", "下月", "去年", "今年", "明年", "天前", "小時前", "分鐘前", "週末",
                 "禮拜", "今早", "今晨", "今晚", "昨晚", "剛才", "最近", "近日", "日前", "上星期", "下星期", "這週", "這禮拜", "前幾天", "這幾天")
WEEKDAY_ZH = r"(?:星期|週|周|禮拜)[一二三四五六日天]"

# Names of real companies, brands, bodies, places and laws that a Chinese record could slip into. Nothing real may be
# named: the company is simulated, and so is everything it deals with. The positions the agents check against are the
# company's own rules, not a law cited by name.
REAL_NAMES = ("台積電", "臺積電", "鴻海", "聯發科", "台塑", "臺塑", "中華電信", "台灣大哥大", "遠傳", "統一企業", "華碩",
              "宏碁", "廣達", "國泰", "富邦", "玉山", "中信", "長榮", "華航", "全家", "momo", "蝦皮", "LINE Pay",
              "台北", "臺北", "新北", "桃園", "台中", "臺中", "台南", "臺南", "高雄", "新竹", "基隆", "彰化",
              "財政部", "經濟部", "行政院", "立法院", "國稅局", "國稅", "最高法院", "高等法院", "地方法院檢察署",
              "中華民國", "民法", "公司法", "營業稅法", "統一發票使用辦法", "公文程式條例", "文書處理手冊", "勞基法",
              "勞動基準法", "政府採購法", "中華人民共和國", "人民政府", "國務院")
REAL_NAMES_EN = ("alibaba", "tencent", "huawei", "zte", "baidu", "haier", "byd", "lenovo", "xiaomi", "shanghai", "beijing",
                 "shenzhen", "sinopec", "petrochina")
LAW_CITED = r"《[^》]*(?:法|條例|辦法|規定|準則)》|第[一二三四五六七八九十百]+條第"


def all_text(value) -> str:
    return json.dumps(value, ensure_ascii=False).lower()


def test_health_needs_no_key_and_gives_the_company_date(client):
    r = client.get("/health")
    body = r.json()
    assert r.status_code == 200 and body["company_date"] == TODAY and body["company"] == "榕汐集團"
    assert r.headers["x-demo-data"] == "simulated" and client.get("/healthz").status_code == 200


def test_a_data_operation_needs_the_key_in_either_header(client):
    path = "/legal/contracts/RNC-3101"
    assert client.get(path).status_code == 401
    assert client.get(path, headers={"X-API-Key": "wrong"}).status_code == 401
    assert client.get(path, headers=H).status_code == 200
    assert client.get(path, headers={"Authorization": f"Bearer {H['X-API-Key']}"}).status_code == 200
    assert client.post("/admin/reset").status_code == 401


def test_with_sign_in_off_no_key_is_needed():
    c = TestClient(create_app(make_env(TAIWAN_AUTH="off")))
    assert c.get("/legal/contracts").status_code == 200
    assert "sign-in is OFF" in c.get("/").text


def test_every_json_answer_says_the_data_is_simulated(client):
    for path in ("/legal/contracts", "/legal/contracts/RNC-3101", "/legal/contracts/NOPE", "/admin/state"):
        r = client.get(path, headers=H)
        assert r.json()["demo_data"] is True and r.headers["x-demo-data"] == "simulated", path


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
            assert re.search(r"[\u4e00-\u9fff]", op["summary"]) and re.search(r"[\u4e00-\u9fff]", op["description"]), \
                f"{op['operationId']}: the summary and the description a model reads are written in Chinese"
            marks = [m for m in ("（草稿）", "（變更）", "（只讀）") if op["summary"].endswith(m)]
            if method == "get":
                assert not marks and not op["summary"].endswith(("。", ".")), op["operationId"]
            else:
                assert len(marks) == 1, f"{op['operationId']}: a POST ends in （草稿）, （變更） or （只讀）"


def test_operation_ids_are_unique_across_the_service(client):
    seen = []
    for system in ALL_SYSTEMS:
        doc = client.get(f"/{system}/openapi.json").json()
        seen += [op["operationId"] for item in doc["paths"].values() for op in item.values()]
    assert len(seen) == len(set(seen))


def test_no_operation_or_field_of_the_documents_names_a_real_name(client):
    for system in ALL_SYSTEMS:
        text = client.get(f"/{system}/openapi.json").content.decode("utf-8")
        found = [n for n in REAL_NAMES if n in text] + [n for n in REAL_NAMES_EN if re.search(rf"\b{n}\b", text.lower())]
        assert not found, f"{system}: {found}"


def test_the_same_date_gives_the_same_data():
    assert build_all(TODAY_D) == build_all(TODAY_D)


def dates_in(value) -> set:
    """Every date the data holds, as YYYY-MM-DD or written out as 2026年11月27日 or, in the 民國 years, 115年11月27日."""
    text = json.dumps(value, ensure_ascii=False)
    return set(re.findall(r"\d{4}-\d{2}-\d{2}", text)) | set(re.findall(r"\d{3,4}年\d{1,2}月\d{1,2}日", text))


def test_another_date_moves_every_date_with_it():
    """Nothing in the data is typed as a fixed date: no date of the data for the company date is also in the data for
    two other dates in different years."""
    first = dates_in(build_all(TODAY_D))
    typed = first & dates_in(build_all(date(2027, 8, 17))) & dates_in(build_all(date(2028, 11, 20)))
    assert not typed, f"dates that do not move with the company date: {sorted(typed)[:5]}"


def test_no_text_in_the_data_counts_time_or_names_a_weekday():
    blob = all_text(build_all(TODAY_D))
    for word in TIME_WORDS:
        assert not re.search(rf"\b{word}\b", blob), word
    for word in TIME_WORDS_ZH:
        assert word not in blob, word
    assert not re.search(WEEKDAY_ZH, blob), re.search(WEEKDAY_ZH, blob).group(0)


def test_the_time_word_check_catches_what_it_is_for():
    for text in ("對方於昨天來函。", "上週已收到發票。", "三天前簽收。", "星期一開會。", "週五交貨。"):
        assert any(w in text for w in TIME_WORDS_ZH) or re.search(WEEKDAY_ZH, text), text
    assert not re.search(WEEKDAY_ZH, "法務部主管陳怡蓁")


def test_nothing_real_is_named_in_the_data():
    blob = all_text(build_all(TODAY_D))
    found = [n for n in REAL_NAMES if n in blob] + [n for n in REAL_NAMES_EN if re.search(rf"\b{n}\b", blob)]
    assert not found, found
    assert not re.search(LAW_CITED, blob), re.search(LAW_CITED, blob).group(0)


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
    assert "榕汐集團（模擬）" in page and "Rongxi Group (simulated)" in page
    assert all(f"{system}/openapi.json" in page for system in ALL_SYSTEMS) and H["X-API-Key"] not in page


def test_every_system_has_a_docs_page_that_loads_nothing_from_the_internet(client):
    for system in ALL_SYSTEMS:
        page = client.get(f"/{system}/docs").text
        assert "https://cdn" not in page and "unpkg" not in page, system


def test_an_unknown_system_cannot_be_put_back(client):
    assert client.post("/admin/reset/everything", headers=H).status_code == 404
    assert client.post("/admin/reset", headers=H).json()["applied"] is True


def test_every_kind_of_arrival_has_a_system_and_makes_one_new_record(client, store):
    assert events.KINDS, "the company names at least one arrival"
    for kind in events.KINDS:
        assert events.SYSTEM_OF[kind] in ALL_SYSTEMS
        before = all_text(store.data)
        first = client.post(f"/admin/simulate/{kind}", headers=H).json()
        assert first["item_id"] and first["system"] == events.SYSTEM_OF[kind] and first["item_id"] in first["message"]
        assert re.search(r"[\u4e00-\u9fff]", first["message"]), "the message of an arrival is written in Chinese"
        assert all_text(store.data) != before
        assert client.get("/admin/state", headers=H).json()["changed_by"].keys() == {events.SYSTEM_OF[kind]}
        client.post(f"/admin/reset/{events.SYSTEM_OF[kind]}", headers=H)
        assert store.data == build_all(TODAY_D) and store.simulated == {}
    assert client.post("/admin/simulate/no-such-kind", headers=H).status_code == 404


@pytest.mark.parametrize("path, row, proposal", [
    ("/legal/contracts/RNC-3101/reviews", {"topic": "HYR-1", "mark": "標準立場"}, "交法務專員：各條款均為標準立場"),
    ("/finance/claims/FYD-5101/reviews", {"item": "第1行", "mark": "符合制度"}, "交財務專員：各項均符合費用報銷辦法"),
    ("/office/documents/WSD-4101/checks", {"check": "WSR-1", "mark": "符合規定"}, "交行政部文書專員：各項校核均符合公文處理規定"),
])
@pytest.mark.parametrize("field", ["summary", "drafted_by", "what_the_records_show"])
def test_a_save_with_half_an_emoji_is_refused_and_the_drafts_can_still_be_read(client, path, row, proposal, field):
    body = {"rows": [{**row, "what_the_records_show": "x"}], "proposal": proposal, "summary": "測試。"}
    (body["rows"][0] if field == "what_the_records_show" else body)[field] = "\ud83d"
    r = client.post(path, content=json.dumps(body), headers={**H, "Content-Type": "application/json"})
    assert r.status_code == 422 and r.json()["detail"].startswith("請求無效，未儲存任何內容。")
    assert client.get(path, headers=H).json()["count"] == 0


def test_an_id_the_system_does_not_hold_answers_404_in_chinese_and_saves_nothing(client):
    for path in ("/legal/contracts/RNC-3199", "/legal/contracts/RNC-3199/review", "/registry/counterparties/RNP-299",
                 "/registry/employees/RNE-9999"):
        r = client.get(path, headers=H)
        assert r.status_code == 404 and r.json()["detail"].startswith("沒有編號為 ") and "未儲存任何內容" in r.json()["detail"], path

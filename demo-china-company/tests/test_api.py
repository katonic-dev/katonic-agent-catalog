"""The service as a whole: sign-in, the simulated-data marks, the OpenAPI documents, reset and arrivals, and the rules
the data keeps: the same data on every start, every date built from the company date, no word that counts time or
names a day of the week, nothing real named, and no id held twice."""
import json
import re
from datetime import date

import pytest
from fastapi.testclient import TestClient
from openapi_spec_validator import validate

from china_company import events
from china_company.app import create_app
from china_company.seed import build_all
from conftest import ALL_SYSTEMS, H, TODAY, make_env

TODAY_D = date.fromisoformat(TODAY)

# Words that count time from the day they are read or name a day of the week. An agent quotes what it reads, and such
# a word is untrue the next day. The Chinese words are matched anywhere; the English ones as whole words.
TIME_WORDS = ("yesterday", "last week", "last night", "days ago", "hours ago", "minutes ago", "this morning", "this evening",
              "tonight", "tomorrow", "next week", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
              "over the weekend", "earlier today")
TIME_WORDS_ZH = ("昨天", "昨日", "今天", "今日", "明天", "明日", "前天", "后天", "大前天", "上周", "下周", "本周", "这周",
                 "上个月", "下个月", "本月", "上月", "下月", "去年", "今年", "明年", "天前", "小时前", "分钟前", "周末",
                 "礼拜", "今早", "今晨", "今晚", "昨晚", "刚才", "最近", "近日", "日前", "上星期", "下星期")
WEEKDAY_ZH = r"(?:星期|周)[一二三四五六日天]"

# Names of real companies, brands, bodies, places and laws that a Chinese record could slip into. Nothing real may be
# named: the company is simulated, and so is everything it deals with. The positions the agents check against are the
# company's own rules, not a law cited by name.
REAL_NAMES = ("阿里巴巴", "阿里云", "腾讯", "华为", "中兴", "百度", "京东", "海尔", "美的", "格力", "比亚迪", "联想", "小米",
              "中国石化", "中国石油", "国家电网", "工商银行", "建设银行", "农业银行", "中国银行", "招商银行", "顺丰",
              "上海", "北京", "深圳", "广州", "杭州", "苏州", "南京", "宁波", "无锡", "合肥", "天津", "重庆",
              "国家税务总局", "税务局", "市场监督管理", "最高人民法院", "中级人民法院", "仲裁委员会", "人民政府",
              "中华人民共和国", "民法典", "合同法", "公司法", "税法", "发票管理办法", "国务院", "财政部")
REAL_NAMES_EN = ("alibaba", "tencent", "huawei", "zte", "baidu", "haier", "byd", "lenovo", "xiaomi", "shanghai", "beijing",
                 "shenzhen", "sinopec", "petrochina")
LAW_CITED = r"《[^》]*(?:法|条例|办法|规定|准则)》|第[一二三四五六七八九十百]+条第"


def all_text(value) -> str:
    return json.dumps(value, ensure_ascii=False).lower()


def test_health_needs_no_key_and_gives_the_company_date(client):
    r = client.get("/health")
    body = r.json()
    assert r.status_code == 200 and body["company_date"] == TODAY and body["company"] == "澜川集团"
    assert r.headers["x-demo-data"] == "simulated" and client.get("/healthz").status_code == 200


def test_a_data_operation_needs_the_key_in_either_header(client):
    path = "/legal/contracts/LCC-3101"
    assert client.get(path).status_code == 401
    assert client.get(path, headers={"X-API-Key": "wrong"}).status_code == 401
    assert client.get(path, headers=H).status_code == 200
    assert client.get(path, headers={"Authorization": f"Bearer {H['X-API-Key']}"}).status_code == 200
    assert client.post("/admin/reset").status_code == 401


def test_with_sign_in_off_no_key_is_needed():
    c = TestClient(create_app(make_env(CHINA_AUTH="off")))
    assert c.get("/legal/contracts").status_code == 200
    assert "sign-in is OFF" in c.get("/").text


def test_every_json_answer_says_the_data_is_simulated(client):
    for path in ("/legal/contracts", "/legal/contracts/LCC-3101", "/legal/contracts/NOPE", "/admin/state"):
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
            marks = [m for m in ("（草稿）", "（变更）", "（只读）") if op["summary"].endswith(m)]
            if method == "get":
                assert not marks and not op["summary"].endswith(("。", ".")), op["operationId"]
            else:
                assert len(marks) == 1, f"{op['operationId']}: a POST ends in （草稿）, （变更） or （只读）"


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
    """Every date the data holds, as YYYY-MM-DD or written out as 2026年11月27日."""
    text = json.dumps(value, ensure_ascii=False)
    return set(re.findall(r"\d{4}-\d{2}-\d{2}", text)) | set(re.findall(r"\d{4}年\d{1,2}月\d{1,2}日", text))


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
    for text in ("对方于昨天来函。", "上周已收到发票。", "三天前签收。", "星期一开会。", "周五交货。"):
        assert any(w in text for w in TIME_WORDS_ZH) or re.search(WEEKDAY_ZH, text), text
    assert not re.search(WEEKDAY_ZH, "法务部负责人周婉清")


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
    assert "澜川集团（模拟）" in page and "Lanchuan Group (simulated)" in page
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
    ("/legal/contracts/LCC-3101/reviews", {"topic": "HTC-1", "mark": "标准立场"}, "交法务专员：各条款均为标准立场"),
    ("/finance/claims/BXD-5101/reviews", {"item": "第1行", "mark": "符合制度"}, "交财务专员：各项均符合报销制度"),
    ("/office/documents/GWD-4101/checks", {"check": "GWR-1", "mark": "符合规定"}, "交办公室文秘：各项校核均符合公文管理办法"),
    ("/procurement/bids/LCB-6201/reviews", {"rule": "ZBR-1", "mark": "符合"}, "交采购专员：各项均符合招标要求"),
    ("/marketing/copies/LCM-8101/reviews", {"check": "YXR-1", "mark": "符合规定"}, "交品牌专员：各项校核均符合营销文案管理规定"),
    ("/service/tickets/LCK-7101/reviews", {"item": "SHR-1", "mark": "在保修期内"}, "交售后专员：在售后服务规定之内，按规定处理"),
])
@pytest.mark.parametrize("field", ["summary", "drafted_by", "what_the_records_show"])
def test_a_save_with_half_an_emoji_is_refused_and_the_drafts_can_still_be_read(app, path, row, proposal, field):
    client = TestClient(app, raise_server_exceptions=False)
    body = {"rows": [{**row, "what_the_records_show": "x"}], "proposal": proposal, "summary": "测试。"}
    (body["rows"][0] if field == "what_the_records_show" else body)[field] = "\ud83d"
    r = client.post(path, content=json.dumps(body), headers={**H, "Content-Type": "application/json"})
    assert r.status_code == 422 and r.json()["detail"].startswith("请求无效，未保存任何内容。")
    assert client.get(path, headers=H).json()["count"] == 0


def test_an_id_the_system_does_not_hold_answers_404_in_chinese_and_saves_nothing(client):
    for path in ("/legal/contracts/LCC-3199", "/legal/contracts/LCC-3199/review", "/registry/counterparties/LCP-299",
                 "/registry/employees/LCE-9999"):
        r = client.get(path, headers=H)
        assert r.status_code == 404 and r.json()["detail"].startswith("没有编号为 ") and "未保存任何内容" in r.json()["detail"], path

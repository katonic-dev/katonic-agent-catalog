"""The service as a whole: sign-in, the simulated-data marks, the OpenAPI documents, reset and arrivals, and the rules
the data keeps: the same data on every start, every date built from the company date, no word that counts time or
names a day of the week, nothing real named, no id held twice, and nothing that is not Japanese in what a model or a
person reads."""
import json
import re
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openapi_spec_validator import validate

from japan_company import events
from japan_company.app import create_app
from japan_company.config import COMPANY_NAME, COMPANY_NAME_EN, SIMULATED_NOTICE
from japan_company.connect import TEXT
from japan_company.seed import build_all
from japan_company.systems import discovered
from conftest import ALL_SYSTEMS, H, TODAY, each, make_env, sample_read
from japanese_text import not_japanese

TODAY_D = date.fromisoformat(TODAY)

# Words that count time from the day they are read or name a day of the week. An agent quotes what it reads, and such
# a word is untrue the next day. The Japanese words are matched anywhere, so an ordinary word that holds one is caught
# too: 期日前 and 納入日前 hold 日前 (write 期日より前), 今年度 holds 今年 (write 2026年度). The numbered ones (3年前,
# 2時間前) are matched as a figure and the word, so 処分前, 2026年前半 and 12か月前払い are not. The English words are
# matched as whole words.
TIME_WORDS = ("yesterday", "last week", "last night", "days ago", "hours ago", "minutes ago", "this morning", "this evening",
              "tonight", "tomorrow", "next week", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
              "over the weekend", "earlier today")
TIME_WORDS_JA = ("本日", "今日", "昨日", "明日", "一昨日", "明後日", "おととい", "あさって", "きのう", "あした", "先日",
                 "先週", "今週", "来週", "再来週", "先月", "今月", "来月", "再来月", "今年", "昨年", "去年", "来年", "今朝",
                 "今晩", "今夜", "昨晩", "昨夜", "さっき", "先ほど", "先程", "最近", "近日", "このところ", "先般", "過日",
                 "週末", "日前")
RELATIVE_JA = r"[0-9０-９一二三四五六七八九十百数]+(?:分|時間|週間|か月|ヶ月|カ月|年)前(?![半期後払])"
WEEKDAY_JA = r"[月火水木金土日]曜|日[（(][月火水木金土日][）)]"

# Names of real companies, brands, banks, carriers, social networks, authorities, places and laws that a Japanese record
# could slip into. Nothing real may be named: the company is simulated, and so is everything it deals with. The
# positions the agents check against are the company's own rules, not a law cited by name. A name that is also an
# ordinary word or a family name is listed in a form that is not (日産自動車, not 日産, which is a day's output; 千葉県,
# not 千葉), and 会社法 is matched only where it is not the start of 会社法務部.
REAL_NAMES = ("トヨタ", "ソニー", "パナソニック", "日立製作所", "東芝", "三菱", "三井", "住友", "伊藤忠", "丸紅", "ソフトバンク",
              "楽天", "ユニクロ", "キヤノン", "富士通", "日本電気", "ダイキン", "任天堂", "セブン-イレブン", "ファミリーマート",
              "ローソン", "ホンダ", "本田技研", "日産自動車", "京セラ", "キーエンス", "ファナック", "オムロン", "村田製作所",
              "デンソー", "ブリヂストン", "資生堂", "サントリー", "アサヒビール", "キリンビール", "ヤマト運輸", "佐川急便",
              "西濃運輸", "日本郵便", "日本郵政", "ゆうパック", "ドコモ", "みずほ", "りそな", "ゆうちょ", "日本銀行",
              "日本航空", "全日空", "全日本空輸", "新幹線", "JR東日本", "JR東海", "JR西日本", "ツイッター", "フェイスブック",
              "インスタグラム", "ユーチューブ", "ティックトック", "ヤフー", "グーグル", "アマゾン", "メルカリ", "食べログ",
              "国税庁", "税務署", "金融庁", "経済産業省", "厚生労働省", "財務省", "法務省", "総務省", "国土交通省",
              "公正取引委員会", "消費者庁", "労働基準監督署", "最高裁判所",
              "民法", "商法", "下請法", "下請代金支払遅延等防止法", "独占禁止法", "個人情報保護法", "消費税法", "法人税法",
              "所得税法", "印紙税法", "電子帳簿保存法", "労働基準法", "製造物責任法", "消費者契約法", "特定商取引法",
              "景品表示法", "不正競争防止法", "著作権法", "特許法", "暴力団対策法", "暴力団排除条例",
              "東京", "大阪", "京都", "名古屋", "横浜", "札幌", "神戸市", "仙台市", "川崎市", "北九州", "さいたま市",
              "浜松", "新宿", "丸の内", "銀座", "博多", "北海道", "青森県", "岩手県", "宮城県", "秋田県", "山形県", "福島県",
              "茨城", "栃木県", "群馬", "埼玉", "千葉県", "神奈川", "新潟", "富山県", "石川県", "福井県", "山梨県",
              "長野県", "岐阜", "静岡県", "愛知県", "三重県", "滋賀県", "兵庫県", "奈良県", "和歌山", "鳥取県", "島根県",
              "岡山県", "広島", "山口県", "徳島県", "香川県", "愛媛", "高知県", "福岡", "佐賀県", "長崎県", "熊本県",
              "大分県", "宮崎県", "鹿児島", "沖縄", "関東", "関西", "東北地方", "九州", "四国", "北陸", "中部地方", "近畿",
              "東海地方", "首都圏")
REAL_NAME_PATTERNS = (r"会社法(?!務)",)
REAL_NAMES_EN = ("toyota", "sony", "panasonic", "hitachi", "toshiba", "mitsubishi", "mitsui", "sumitomo", "softbank",
                 "rakuten", "uniqlo", "canon", "fujitsu", "daikin", "nintendo", "honda", "nissan", "kyocera", "keyence",
                 "fanuc", "omron", "denso", "suntory", "docomo", "kddi", "mizuho", "tokyo", "osaka", "nagoya", "yokohama",
                 "kyoto", "kobe", "sapporo", "fukuoka", "google", "amazon", "yahoo", "twitter", "facebook", "instagram")
# A law cited by name and article: the name of a statute, an order or a notice, then 第…条. A contract's own 第12条 or
# 第12条第2項, and a rule of the company's own (経費精算規程第3条), are not caught.
LAW_CITED = r"(?:法|法律|条例|政令|省令|施行令|施行規則|通達|告示)(?:（[^）]*）)?第[0-9０-９一二三四五六七八九十百]+条"
# Kanji, hiragana, katakana with ー, and 々: a Japanese text holds some.
JAPANESE = r"[\u3005\u3040-\u30ff\u4e00-\u9fff]"
LIBRARY = Path(__file__).resolve().parents[2] / "japan" / "library"


def all_text(value) -> str:
    return json.dumps(value, ensure_ascii=False).lower()


def real_names_in(text: str) -> list:
    low = text.lower()
    return ([n for n in REAL_NAMES if n in text] + [p for p in REAL_NAME_PATTERNS if re.search(p, text)]
            + [n for n in REAL_NAMES_EN if re.search(rf"\b{n}\b", low)])


def time_words_in(text: str) -> list:
    return ([w for w in TIME_WORDS_JA if w in text] + re.findall(RELATIVE_JA, text)
            + [m.group(0) for m in re.finditer(WEEKDAY_JA, text)])


def test_health_needs_no_key_and_gives_the_company_date(client):
    r = client.get("/health")
    body = r.json()
    assert r.status_code == 200 and body["company_date"] == TODAY and body["company"] == "湊葉グループ"
    assert r.headers["x-demo-data"] == "simulated" and client.get("/healthz").status_code == 200


def test_a_data_operation_needs_the_key_in_either_header(client):
    path, _, _ = sample_read(client, ALL_SYSTEMS[0])
    assert client.get(path).status_code == 401
    assert client.get(path, headers={"X-API-Key": "wrong"}).status_code == 401
    assert client.get(path, headers=H).status_code == 200
    assert client.get(path, headers={"Authorization": f"Bearer {H['X-API-Key']}"}).status_code == 200
    assert client.post("/admin/reset").status_code == 401


def test_with_sign_in_off_no_key_is_needed():
    c = TestClient(create_app(make_env(JAPAN_AUTH="off")))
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
            assert re.search(JAPANESE, op["summary"]) and re.search(JAPANESE, op["description"]), \
                f"{op['operationId']}: the summary and the description a model reads are written in Japanese"
            marks = [m for m in ("（下書き）", "（変更）", "（読み取り）") if op["summary"].endswith(m)]
            if method == "get":
                assert not marks and not op["summary"].endswith(("。", ".")), op["operationId"]
            else:
                assert len(marks) == 1, f"{op['operationId']}: a POST ends in （下書き）, （変更） or （読み取り）"


def test_operation_ids_are_unique_across_the_service(client):
    seen = []
    for system in ALL_SYSTEMS:
        doc = client.get(f"/{system}/openapi.json").json()
        seen += [op["operationId"] for item in doc["paths"].values() for op in item.values()]
    assert len(seen) == len(set(seen))


def test_no_operation_or_field_of_the_documents_names_a_real_name(client):
    for system in ALL_SYSTEMS:
        text = client.get(f"/{system}/openapi.json").content.decode("utf-8")
        assert not real_names_in(text), f"{system}: {real_names_in(text)}"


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
    text = json.dumps(build_all(TODAY_D), ensure_ascii=False)
    for word in TIME_WORDS:
        assert not re.search(rf"\b{word}\b", text.lower()), word
    assert not time_words_in(text), time_words_in(text)


def test_the_time_word_check_catches_what_it_is_for():
    for text in ("先方より昨日書面が届いた。", "先週請求書を受領済み。", "3日前に受領した。", "月曜日に会議を行う。",
                 "金曜納品とする。", "11月27日（金）に納品する。", "5分前に受け付けた。", "1年前に納入した。",
                 "今年度の予算で賄う。", "期日前に支払う。"):
        assert time_words_in(text), text
    for text in ("営業部 主任 水野香織", "経理部 担当 金子", "起案日より前に発注した。", "処分前に確認する。",
                 "2026年前半に納入した。", "12か月前払いとする。", "2026年度の予算で賄う。", "期間（日）"):
        assert not time_words_in(text), text


def test_nothing_real_is_named_in_the_data():
    text = json.dumps(build_all(TODAY_D), ensure_ascii=False)
    assert not real_names_in(text), real_names_in(text)
    assert not re.search(LAW_CITED, text), re.search(LAW_CITED, text).group(0)


def test_the_real_name_and_law_checks_catch_what_they_are_for():
    for text in ("東京本社に送付する。", "下請法に基づき支払う。", "会社法の定めによる。", "Sony の製品", "千葉県の工場"):
        assert real_names_in(text), text
    for text in ("湊葉ホールディングス株式会社法務部", "千葉課長", "日産300台の能力", "シャープペンシル10本", "イオン交換樹脂"):
        assert not real_names_in(text), text
    for text in ("下請法第4条に基づく。", "会社法（平成17年法律第86号）第2条による。", "同法施行規則第3条"):
        assert re.search(LAW_CITED, text), text
    for text in ("本契約第12条第2項による。", "経費精算規程第3条のとおり。", "支払の方法は第5条のとおりとする。", "定額法で償却する。"):
        assert not re.search(LAW_CITED, text), text


# ---------------------------------------------------------------- nothing but Japanese

def returned_text(client) -> dict:
    """Every Japanese string the service can return, by where it comes from: the data, each OpenAPI document and MCP
    tool list, the pages, the notice, each system's name and line, the answers to an id it does not hold, to a name it
    does not know and to a missing key, and the message of each arrival."""
    found = {"data": json.dumps(build_all(TODAY_D), ensure_ascii=False), "notice": SIMULATED_NOTICE,
             "landing page": client.get("/").text, "connect page": client.get("/connect").text,
             "connect page words": json.dumps(TEXT["ja"], ensure_ascii=False),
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


def test_nothing_the_service_returns_holds_a_character_japanese_does_not_use(client):
    """No Simplified-only Chinese character, no Hangul, and no kanji that cp932 cannot write, anywhere the service
    answers; and nowhere a real name or a word that counts time. A system's records, rules and messages fall under
    this the moment the system is there."""
    faults = {where: not_japanese(text) + real_names_in(text) + time_words_in(text)
              for where, text in returned_text(client).items()}
    faults = {where: found for where, found in faults.items() if found}
    assert not faults, faults


def test_no_rule_document_of_the_pack_holds_a_character_japanese_does_not_use():
    """The rule documents in japan/library are written from the seeds, and a model reads them. The folder is looked at
    only when the test runs, so the rest of this file runs where the pack is not next to the company."""
    documents = sorted(LIBRARY.rglob("*.md")) if LIBRARY.is_dir() else []
    if not documents:
        pytest.skip("the pack has no rule document in japan/library")
    faults = {}
    for path in documents:
        text = path.read_text(encoding="utf-8")
        found = not_japanese(text) + real_names_in(text) + time_words_in(text)
        if found:
            faults[path.relative_to(LIBRARY).as_posix()] = found
    assert not faults, faults


def test_the_japanese_check_catches_what_it_is_for():
    assert not_japanese("本次会议では未決定") == ["议"]
    assert not_japanese("회의") and not_japanese("𠀋")
    assert not not_japanese("今回の会議では未決定。経理部長 古川雅則（MNE-1201）、1,280,000円（税込）")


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
    assert f"{COMPANY_NAME}（架空）" in page and f"{COMPANY_NAME_EN} (simulated)" in page
    assert "湊葉グループ（架空）" in page and "Minatoba Group (simulated)" in page and "湊葉（みなとば）グループ" in page
    assert all(f"{system}/openapi.json" in page for system in ALL_SYSTEMS) and H["X-API-Key"] not in page


def test_the_readme_lists_every_system_with_its_operations_and_every_record_prefix(client, store):
    page = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
    line = next(x for x in page.splitlines() if x.startswith("- 記録番号は"))
    for m in discovered():
        row = next((x for x in page.splitlines() if x.startswith(f"| {m.TITLE} | /{m.KEY} |")), "")
        paths = client.get(f"/{m.KEY}/openapi.json").json()["paths"]
        effects = [op["x-effect"] for item in paths.values() for op in item.values()]
        reads, drafts, changes = effects.count("read"), effects.count("draft"), effects.count("change")
        assert reads + drafts + changes == len(effects)
        said = f"{len(effects)}件：読み取り{reads}件、下書き{drafts}件、変更{changes}件" if drafts else f"{reads}件、すべて読み取り"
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
        assert re.search(JAPANESE, first["message"]), "the message of an arrival is written in Japanese"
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


def test_an_id_the_system_does_not_hold_answers_404_in_japanese_and_saves_nothing(client):
    paths = ["/registry/counterparties/MNP-299", "/registry/employees/MNE-9999", "/registry/entities/MNG-9"]
    for system in ALL_SYSTEMS:
        path, ident, _ = sample_read(client, system)
        paths.append(path.replace(ident, ident.split("-")[0] + "-999999"))
    for path in paths:
        r = client.get(path, headers=H)
        detail = r.json()["detail"]
        assert r.status_code == 404 and "という番号の" in detail and detail.endswith("何も保存していません。"), path
        assert client.get("/admin/changes", headers=H).json()["changed"] is False

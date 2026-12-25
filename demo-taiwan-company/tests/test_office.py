"""The office system (行政部): the document rules and standard phrases, the register of documents issued, the drafts
as submitted, the check read with every rule measured, the read of named records and the save of a draft check. Also
the rules as library documents and the sample documents of Official Document Check, each held to the records."""
import importlib.util
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from taiwan_company.app import create_app
from conftest import H, make_env

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT.parent / "taiwan" / "agents" / "official-document-check"

CASES = {
    "WSD-4101": ["符合規定", "符合規定", "符合規定", "不適用", "符合規定", "符合規定", "符合規定"],
    "WSD-4102": ["缺少必備要素", "符合規定", "符合規定", "符合規定", "符合規定", "不符合規定", "符合規定"],
    "WSD-4103": ["符合規定", "符合規定", "符合規定", "不符合規定", "不符合規定", "符合規定", "符合規定"],
    "WSD-4104": ["符合規定", "符合規定", "符合規定", "不適用", "不適用", "符合規定", "符合規定"],
    "WSD-4105": ["符合規定", "符合規定", "符合規定", "不適用", "不適用", "符合規定", "說明與署名日期不一致"],
    "WSD-4106": ["符合規定", "不符合規定", "符合規定", "不適用", "不適用", "符合規定", "符合規定"],
    "WSD-4107": ["符合規定", "符合規定", "符合規定", "不適用", "不適用", "決行層級不足", "符合規定"],
    "WSD-4108": ["符合規定", "符合規定", "符合規定", "不適用", "不適用", "符合規定", "符合規定"],
}


def check(client, ident):
    r = client.get(f"/office/documents/{ident}/check", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def good_body():
    return {"rows": [{"check": "WSR-1 必備要素", "what_the_records_show": "齊全。", "source": "WSD-4101 全文", "mark": "符合規定"}],
            "proposal": "交行政部文書專員：各項校核均符合公文處理規定", "summary": "測試。", "corrected": "校核稿。", "drafted_by": "測試"}


def test_the_rules_hold_eight_items_and_ten_phrases(client):
    r = client.get("/office/document-rules", headers=H).json()
    assert [x["id"] for x in r["items"]] == [f"WSR-{n}" for n in range(1, 9)]
    assert [x["id"] for x in r["items"] if x["measured"]] == [f"WSR-{n}" for n in range(1, 8)]
    assert [p["id"] for p in r["phrases"]] == [f"WSY-{n}" for n in range(1, 11)]


@pytest.mark.parametrize("ident", sorted(CASES))
def test_each_draft_is_checked_rule_by_rule(client, ident):
    worked = check(client, ident)["added_by_the_company"]
    assert [m["check"] for m in worked["check_measures"]] == [f"WSR-{n}" for n in range(1, 8)]
    assert [m["standing"] for m in worked["check_measures"]] == CASES[ident]
    assert worked["standing_by_check"] == {m["check"]: m["standing"] for m in worked["check_measures"]}
    kind = check(client, ident)["kind"]
    assert worked["phrases_for_this_kind"] and all(kind in p["kinds"] for p in worked["phrases_for_this_kind"])


@pytest.mark.parametrize("day", ["2027-01-01", "2027-01-02", "2027-01-05", "2027-01-20", "2027-02-28", "2027-03-01",
                                 "2028-01-04", "2028-02-29"])
def test_the_register_and_the_drafts_keep_one_year_around_the_first_of_january(day):
    """WSR-2: the serial numbers run per department and year. When a department's draft is dated in a new year, so are
    the entries the register holds before it, and each draft keeps its standing and its duplicate."""
    with TestClient(create_app(make_env(TAIWAN_TODAY=day))) as c:
        issued = c.get("/office/issued-documents", headers=H).json()["items"]
        for ident, standings in CASES.items():
            read = check(c, ident)
            worked = read["added_by_the_company"]
            assert [m["standing"] for m in worked["check_measures"]] == standings, ident
            assert [x["id"] for x in worked["duplicate_numbers"]] == (["WSF-307"] if ident == "WSD-4106" else [])
            entries = [x for x in issued if x["department_id"] == read["department_id"]]
            assert entries and all(x["dated"] <= read["dated"] and x["dated"][:4] == read["dated"][:4] for x in entries)


@pytest.mark.parametrize("day, own, before, season", [
    ("2026-11-30", "第四季", "第三季", "冬季"), ("2027-01-10", "第一季", "第四季", "冬季"),
    ("2027-04-15", "第二季", "第四季", "春季"), ("2027-07-15", "第三季", "第一季", "夏季"),
    ("2027-10-20", "第四季", "第二季", "秋季")])
def test_the_quarter_and_the_season_a_document_names_follow_its_dates(day, own, before, season):
    with TestClient(create_app(make_env(TAIWAN_TODAY=day))) as c:
        report = c.get("/office/documents/WSD-4107", headers=H).json()
        assert report["title"] == f"報告{own}客戶收款情形，請鑒核。"
        assert own in report["paragraphs"][0] and f"截至報告日，{own}應收貨款" in report["paragraphs"][1]
        issued = {x["id"]: x for x in c.get("/office/issued-documents", headers=H).json()["items"]}
        assert issued["WSF-308"]["title"] == f"報告{before}客戶收款情形，請鑒核。"
        notice = c.get("/office/documents/WSD-4108", headers=H).json()
        assert notice["title"] == f"公告本集團{season}上下班時間調整事項，請查照。"
        assert f"起調整{season}上下班時間。" in notice["paragraphs"][0]


@pytest.mark.parametrize("day, held, entry", [
    ("2026-11-30", ("年終", "年底"), ("年終", "歲末")), ("2026-12-25", ("第一季", "第一季底"), ("年終", "歲末")),
    ("2027-01-20", ("第一季", "第一季底"), ("第一季", "第一季")), ("2027-05-10", ("第二季", "第二季底"), ("第二季", "第二季")),
    ("2027-07-03", ("第三季", "第三季底"), ("第二季", "第二季")), ("2028-10-20", ("年終", "年底"), ("年終", "歲末"))])
def test_the_period_that_closes_follows_the_dates_of_the_document(day, held, entry):
    """No text speaks of the year's end in another quarter than the fourth."""
    with TestClient(create_app(make_env(TAIWAN_TODAY=day))) as c:
        notice = c.get("/office/documents/WSD-4101", headers=H).json()
        assert notice["title"] == f"公告本集團{held[0]}工安檢查實施事項，請各部門及各子公司配合辦理。"
        assert notice["paragraphs"][0].endswith(f"確保{held[0]}生產及營運平穩，本集團訂於{held[1]}前辦理{held[0]}工安檢查。")
        minutes = c.get("/office/documents/WSD-4105", headers=H).json()
        assert minutes["paragraphs"][2].startswith(f"三、主軸生產線於{held[1]}前分兩批停線檢修")
        issued = {x["id"]: x["title"] for x in c.get("/office/issued-documents", headers=H).json()["items"]}
        assert issued["WSF-304"] == f"公告本集團{entry[0]}結帳作業事項，請查照辦理。"
        assert issued["WSF-309"] == f"公告本集團{entry[1]}安全維護工作事項，請查照辦理。"


def test_a_value_exactly_on_a_limit_falls_one_way_and_the_sentence_says_which(client):
    m = {x["check"]: x for x in check(client, "WSD-4104")["added_by_the_company"]["check_measures"]}
    assert "共50字，恰為上限50字，符合規定。" in m["WSR-3"]["sentence"]
    assert m["WSR-7"]["sentence"] == "發文日期為115年11月29日，公文稿面登記的辦理期限為115年12月6日，相距7日，恰為下限7日，符合規定。"


def test_minutes_dated_before_the_meeting_are_listed_and_neither_date_is_chosen(client):
    worked = check(client, "WSD-4105")["added_by_the_company"]
    gwr7 = worked["check_measures"][6]
    assert "系統不判斷哪一處為準。" in gwr7["sentence"]
    assert worked["records_that_may_disagree"] == [{
        "check": "WSR-7", "records": ["WSD-4105 說明", "WSD-4105 署名"], "sentence": gwr7["sentence"] + "系統不閱讀說明的文字。"}]
    for ident in sorted(set(CASES) - {"WSD-4105"}):
        assert check(client, ident)["added_by_the_company"]["records_that_may_disagree"] == []


def test_only_a_number_the_register_holds_is_a_control_point(client):
    worked = check(client, "WSD-4106")["added_by_the_company"]
    assert [x["id"] for x in worked["duplicate_numbers"]] == ["WSF-307"]
    assert worked["control_sentence"].endswith("此為控制點，不指向任何人的過錯。")
    for ident in sorted(set(CASES) - {"WSD-4106"}):
        assert check(client, ident)["added_by_the_company"]["duplicate_numbers"] == []


def test_the_signing_level_comes_from_the_register_of_staff(client):
    m = check(client, "WSD-4107")["added_by_the_company"]["check_measures"][5]
    assert m["facts"] == {"signatory": "RNE-1202", "level": "承辦人員", "required": "部門主管"}
    m = check(client, "WSD-4103")["added_by_the_company"]["check_measures"][5]
    assert m["facts"]["level"] == "部門主管"


def test_the_check_read_is_the_draft_as_submitted_with_the_checks_beside_it(client):
    whole = check(client, "WSD-4101")
    received = client.get("/office/documents/WSD-4101", headers=H).json()
    assert {k: v for k, v in whole.items() if k != "added_by_the_company"} == received
    assert "check_drafts" not in received and received["drafts_on_file"] == {"document_checks": 0}


def test_the_read_of_named_records_gives_each_as_held_and_lists_what_it_does_not_hold(client):
    r = client.get("/office/records/read", params={"ids": "WSD-4101，WSF-307、WSR-2, WSY-1 RNE-1000, RND-6, RNB-1, WSD-4199"},
                   headers=H).json()
    assert [(i["id"], i["record"]) for i in r["items"]] == [
        ("WSD-4101", "公文草稿"), ("WSF-307", "發文登記"), ("WSR-2", "公文處理規定條目"), ("WSY-1", "公文用語"),
        ("RNE-1000", "員工"), ("RND-6", "部門"), ("RNB-1", "法人主體")]
    assert r["not_held"] == ["WSD-4199"]
    assert "check_drafts" not in r["items"][0]["held"]


def test_a_check_is_saved_as_a_draft_and_changes_nothing_else(client):
    before = client.get("/office/documents/WSD-4101", headers=H).json()
    r = client.post("/office/documents/WSD-4101/checks", json=good_body(), headers=H)
    assert r.status_code == 200 and r.json()["kind"] == "draft" and r.json()["draft"]["version"] == 1
    assert client.post("/office/documents/WSD-4101/checks", json=good_body(), headers=H).json()["draft"]["version"] == 2
    listed = client.get("/office/documents/WSD-4101/checks", headers=H).json()
    assert listed["count"] == 2 and listed["items"][0]["corrected"] == "校核稿。"
    after = client.get("/office/documents/WSD-4101", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("change", [
    {"proposal": "可以決行"},
    {"rows": []},
    {"rows": [{"check": "WSR-1", "what_the_records_show": "x", "source": "-", "mark": "通過"}]},
    {"findings": [{"record": "WSD-4101", "quote": "x", "mark": "重要", "finding": "x"}]},
])
def test_a_save_off_the_list_is_refused_and_nothing_is_saved(client, change):
    r = client.post("/office/documents/WSD-4101/checks", json={**good_body(), **change}, headers=H)
    assert r.status_code == 422 and r.json()["detail"].startswith("請求無效，未儲存任何內容。")
    assert client.get("/office/documents/WSD-4101/checks", headers=H).json()["count"] == 0


def test_a_draft_the_system_does_not_hold_answers_404(client):
    for path in ("/office/documents/WSD-4199", "/office/documents/WSD-4199/check"):
        r = client.get(path, headers=H)
        assert r.status_code == 404 and "WSD-4199" in r.json()["detail"] and "未儲存任何內容" in r.json()["detail"]
    assert client.post("/office/documents/WSD-4199/checks", json=good_body(), headers=H).status_code == 404


def test_an_arriving_draft_is_a_copy_of_the_clean_notice_under_a_new_id(client):
    made = client.post("/admin/simulate/document-submitted", headers=H).json()
    assert made["item_id"] == "WSD-4170" and made["system"] == "office"
    assert [m["standing"] for m in check(client, "WSD-4170")["added_by_the_company"]["check_measures"]] == CASES["WSD-4101"]


def maker():
    spec = importlib.util.spec_from_file_location("make_document_rules", ROOT / "tools" / "make_document_rules.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.skipif(not AGENT.is_dir(), reason="the taiwan pack is not next to this copy of the company")
def test_the_rule_documents_are_what_the_script_writes():
    module = maker()
    for path, text in module.wanted().items():
        assert path.is_file() and path.read_text(encoding="utf-8") == text, f"run: python tools/make_document_rules.py ({path.name})"
    assert sorted(p.name for p in module.OUT.glob("*.md")) == sorted(p.name for p in module.wanted())


@pytest.mark.parametrize("sample", sorted(AGENT.glob("sample-data/WSD-*.txt")), ids=lambda p: p.name)
def test_a_sample_draft_holds_what_the_system_gives(client, sample):
    text = sample.read_text(encoding="utf-8")
    read = check(client, sample.name[:8])
    worked = read["added_by_the_company"]
    assert text.splitlines()[0].startswith("模擬資料：")
    for paragraph in read["paragraphs"]:
        assert paragraph in text
    for m in worked["check_measures"]:
        assert m["sentence"] in text, m["check"]
    assert worked["control_sentence"] in text


def test_a_subject_without_its_closing_phrase_or_over_the_limit_does_not_meet_the_rule(client, store):
    draft = store.data["of_documents"]["WSD-4107"]
    draft["title"] = "報告第四季客戶收款情形。"
    m = check(client, "WSD-4107")["added_by_the_company"]["check_measures"][2]
    assert m["standing"] == "不符合規定" and "未以「請鑒核」結尾" in m["sentence"]
    draft["title"] = "報告" + "第四季客戶收款情形" * 6 + "，請鑒核。"
    m = check(client, "WSD-4107")["added_by_the_company"]["check_measures"][2]
    assert m["standing"] == "不符合規定" and "超過上限50字" in m["sentence"]


def test_a_number_in_another_form_or_of_another_year_does_not_meet_the_rule(client, store):
    draft = store.data["of_documents"]["WSD-4101"]
    draft["number"] = "榕汐行〔2026〕23號"
    m = check(client, "WSD-4101")["added_by_the_company"]["check_measures"][1]
    assert m["standing"] == "不符合規定" and "不符合「代字字第" in m["sentence"]
    draft["number"] = "榕汐行字第1140000023號"
    m = check(client, "WSD-4101")["added_by_the_company"]["check_measures"][1]
    assert m["standing"] == "不符合規定" and "發文年度為114年，而發文日期為115年11月29日" in m["sentence"]


def test_spaces_in_a_save_are_read_as_an_empty_value(client):
    r = client.post("/office/documents/WSD-4101/checks", json={**good_body(), "drafted_by": "  "}, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["drafted_by"] == "agent"
    for blank in ("  ", "\u3000"):
        for field in ("check", "what_the_records_show"):
            body = good_body()
            body["rows"][0][field] = blank
            r = client.post("/office/documents/WSD-4101/checks", json=body, headers=H)
            assert r.status_code == 422 and r.json()["detail"].startswith("請求無效，未儲存任何內容。"), field
        finding = {"record": "WSD-4101", "quote": blank, "mark": "無需提示", "finding": "x"}
        assert client.post("/office/documents/WSD-4101/checks", json={**good_body(), "findings": [finding]},
                           headers=H).status_code == 422
    assert client.get("/office/documents/WSD-4101/checks", headers=H).json()["count"] == 1


def test_the_descriptions_name_the_issuer_as_the_rules_do(client):
    paths = client.get("/office/openapi.json").json()["paths"]
    for path in ("/documents", "/documents/{document_id}"):
        text = paths[path]["get"]["description"]
        assert "發文單位署名、發文日期" in text and "署名署名" not in text, path

"""The office system (综合办公室): the document rules and standard phrases, the register of documents issued, the drafts
as submitted, the check read with every rule measured, the read of named records and the save of a draft check. Also
the rules as library documents and the sample documents of Official Document Check, each held to the records."""
import importlib.util
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from china_company.app import create_app
from conftest import H, make_env

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT.parent / "china" / "agents" / "official-document-check"

CASES = {
    "GWD-4101": ["符合规定", "符合规定", "符合规定", "不适用", "符合规定", "符合规定", "符合规定"],
    "GWD-4102": ["缺少必备要素", "符合规定", "符合规定", "符合规定", "符合规定", "不符合规定", "符合规定"],
    "GWD-4103": ["符合规定", "符合规定", "符合规定", "不符合规定", "不符合规定", "符合规定", "符合规定"],
    "GWD-4104": ["符合规定", "符合规定", "符合规定", "不适用", "不适用", "符合规定", "符合规定"],
    "GWD-4105": ["符合规定", "符合规定", "符合规定", "不适用", "不适用", "符合规定", "正文与落款日期不一致"],
    "GWD-4106": ["符合规定", "不符合规定", "符合规定", "不适用", "不适用", "符合规定", "符合规定"],
    "GWD-4107": ["符合规定", "符合规定", "符合规定", "不适用", "不适用", "签发层级不足", "符合规定"],
    "GWD-4108": ["符合规定", "符合规定", "符合规定", "不适用", "不适用", "符合规定", "符合规定"],
}


def check(client, ident):
    r = client.get(f"/office/documents/{ident}/check", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def good_body():
    return {"rows": [{"check": "GWR-1 必备要素", "what_the_records_show": "齐全。", "source": "GWD-4101 全文", "mark": "符合规定"}],
            "proposal": "交办公室文秘：各项校核均符合公文管理办法", "summary": "测试。", "corrected": "校核稿。", "drafted_by": "测试"}


def test_the_rules_hold_eight_items_and_ten_phrases(client):
    r = client.get("/office/document-rules", headers=H).json()
    assert [x["id"] for x in r["items"]] == [f"GWR-{n}" for n in range(1, 9)]
    assert [x["id"] for x in r["items"] if x["measured"]] == [f"GWR-{n}" for n in range(1, 8)]
    assert [p["id"] for p in r["phrases"]] == [f"GWY-{n}" for n in range(1, 11)]


@pytest.mark.parametrize("ident", sorted(CASES))
def test_each_draft_is_checked_rule_by_rule(client, ident):
    worked = check(client, ident)["added_by_the_company"]
    assert [m["check"] for m in worked["check_measures"]] == [f"GWR-{n}" for n in range(1, 8)]
    assert [m["standing"] for m in worked["check_measures"]] == CASES[ident]
    assert worked["standing_by_check"] == {m["check"]: m["standing"] for m in worked["check_measures"]}
    kind = check(client, ident)["kind"]
    assert worked["phrases_for_this_kind"] and all(kind in p["kinds"] for p in worked["phrases_for_this_kind"])


def test_a_value_exactly_on_a_limit_falls_one_way_and_the_sentence_says_which(client):
    m = {x["check"]: x for x in check(client, "GWD-4104")["added_by_the_company"]["check_measures"]}
    assert "共40字，恰为上限40字，符合规定。" in m["GWR-3"]["sentence"]
    assert m["GWR-7"]["sentence"] == "成文日期为2026年11月29日，发文稿纸登记的办理期限为2026年12月6日，相距7日，恰为下限7日，符合规定。"


def test_minutes_dated_before_the_meeting_are_listed_and_neither_date_is_chosen(client):
    worked = check(client, "GWD-4105")["added_by_the_company"]
    gwr7 = worked["check_measures"][6]
    assert "系统不判断哪一处为准。" in gwr7["sentence"]
    assert worked["records_that_may_disagree"] == [{
        "check": "GWR-7", "records": ["GWD-4105 正文", "GWD-4105 落款"], "sentence": gwr7["sentence"] + "系统不阅读正文的文字。"}]
    for ident in sorted(set(CASES) - {"GWD-4105"}):
        assert check(client, ident)["added_by_the_company"]["records_that_may_disagree"] == []


def test_only_a_number_the_register_holds_is_a_control_point(client):
    worked = check(client, "GWD-4106")["added_by_the_company"]
    assert [x["id"] for x in worked["duplicate_numbers"]] == ["GWF-307"]
    assert worked["control_sentence"].endswith("此为控制点，不指向任何人的过错。")
    for ident in sorted(set(CASES) - {"GWD-4106"}):
        assert check(client, ident)["added_by_the_company"]["duplicate_numbers"] == []


def test_the_signing_level_comes_from_the_register_of_staff(client):
    m = check(client, "GWD-4107")["added_by_the_company"]["check_measures"][5]
    assert m["facts"] == {"signatory": "LCE-1202", "level": "一般工作人员", "required": "部门负责人"}
    m = check(client, "GWD-4103")["added_by_the_company"]["check_measures"][5]
    assert m["facts"]["level"] == "部门负责人"


def test_the_check_read_is_the_draft_as_submitted_with_the_checks_beside_it(client):
    whole = check(client, "GWD-4101")
    received = client.get("/office/documents/GWD-4101", headers=H).json()
    assert {k: v for k, v in whole.items() if k != "added_by_the_company"} == received
    assert "check_drafts" not in received and received["drafts_on_file"] == {"document_checks": 0}


def test_the_read_of_named_records_gives_each_as_held_and_lists_what_it_does_not_hold(client):
    r = client.get("/office/records/read", params={"ids": "GWD-4101，GWF-307、GWR-2, GWY-1 LCE-1000, LCD-6, LCG-1, GWD-4199"},
                   headers=H).json()
    assert [(i["id"], i["record"]) for i in r["items"]] == [
        ("GWD-4101", "公文草稿"), ("GWF-307", "发文登记"), ("GWR-2", "公文管理办法条目"), ("GWY-1", "规范用语"),
        ("LCE-1000", "员工"), ("LCD-6", "部门"), ("LCG-1", "法人主体")]
    assert r["not_held"] == ["GWD-4199"]
    assert "check_drafts" not in r["items"][0]["held"]


def test_a_check_is_saved_as_a_draft_and_changes_nothing_else(client):
    before = client.get("/office/documents/GWD-4101", headers=H).json()
    r = client.post("/office/documents/GWD-4101/checks", json=good_body(), headers=H)
    assert r.status_code == 200 and r.json()["kind"] == "draft" and r.json()["draft"]["version"] == 1
    assert client.post("/office/documents/GWD-4101/checks", json=good_body(), headers=H).json()["draft"]["version"] == 2
    listed = client.get("/office/documents/GWD-4101/checks", headers=H).json()
    assert listed["count"] == 2 and listed["items"][0]["corrected"] == "校核稿。"
    after = client.get("/office/documents/GWD-4101", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("change", [
    {"proposal": "可以签发"},
    {"rows": []},
    {"rows": [{"check": "GWR-1", "what_the_records_show": "x", "source": "-", "mark": "通过"}]},
    {"findings": [{"record": "GWD-4101", "quote": "x", "mark": "重要", "finding": "x"}]},
])
def test_a_save_off_the_list_is_refused_and_nothing_is_saved(client, change):
    r = client.post("/office/documents/GWD-4101/checks", json={**good_body(), **change}, headers=H)
    assert r.status_code == 422 and r.json()["detail"].startswith("请求无效，未保存任何内容。")
    assert client.get("/office/documents/GWD-4101/checks", headers=H).json()["count"] == 0


def test_a_draft_the_system_does_not_hold_answers_404(client):
    for path in ("/office/documents/GWD-4199", "/office/documents/GWD-4199/check"):
        r = client.get(path, headers=H)
        assert r.status_code == 404 and "GWD-4199" in r.json()["detail"] and "未保存任何内容" in r.json()["detail"]
    assert client.post("/office/documents/GWD-4199/checks", json=good_body(), headers=H).status_code == 404


def test_an_arriving_draft_is_a_copy_of_the_clean_notice_under_a_new_id(client):
    made = client.post("/admin/simulate/document-submitted", headers=H).json()
    assert made["item_id"] == "GWD-4170" and made["system"] == "office"
    assert [m["standing"] for m in check(client, "GWD-4170")["added_by_the_company"]["check_measures"]] == CASES["GWD-4101"]


def maker():
    spec = importlib.util.spec_from_file_location("make_document_rules", ROOT / "tools" / "make_document_rules.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.skipif(not AGENT.is_dir(), reason="the china pack is not next to this copy of the company")
def test_the_rule_documents_are_what_the_script_writes():
    module = maker()
    for path, text in module.wanted().items():
        assert path.is_file() and path.read_text(encoding="utf-8") == text, f"run: python tools/make_document_rules.py ({path.name})"
    assert sorted(p.name for p in module.OUT.glob("*.md")) == sorted(p.name for p in module.wanted())


@pytest.mark.parametrize("sample", sorted(AGENT.glob("sample-data/GWD-*.txt")), ids=lambda p: p.name)
def test_a_sample_draft_holds_what_the_system_gives(client, sample):
    text = sample.read_text(encoding="utf-8")
    read = check(client, sample.name[:8])
    worked = read["added_by_the_company"]
    assert text.splitlines()[0].startswith("模拟数据：")
    for paragraph in read["paragraphs"]:
        assert paragraph in text
    for m in worked["check_measures"]:
        assert m["sentence"] in text, m["check"]
    assert worked["control_sentence"] in text


def test_spaces_in_a_save_are_read_as_an_empty_value(client):
    r = client.post("/office/documents/GWD-4101/checks", json={**good_body(), "drafted_by": "  "}, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["drafted_by"] == "agent"
    for blank in ("  ", "\u3000", "\u200b"):
        for field in ("check", "what_the_records_show"):
            body = good_body()
            body["rows"][0][field] = blank
            r = client.post("/office/documents/GWD-4101/checks", json=body, headers=H)
            assert r.status_code == 422 and r.json()["detail"].startswith("请求无效，未保存任何内容。"), field
        for field in ("record", "quote", "finding"):
            finding = {"record": "GWD-4101", "quote": "x", "mark": "无需提示", "finding": "x", field: blank}
            assert client.post("/office/documents/GWD-4101/checks", json={**good_body(), "findings": [finding]},
                               headers=H).status_code == 422, field
    assert client.get("/office/documents/GWD-4101/checks", headers=H).json()["count"] == 1


@pytest.mark.parametrize("day", ["2027-01-01", "2027-01-02", "2027-01-05", "2027-01-20", "2027-02-28", "2027-03-01",
                                 "2028-01-04", "2028-02-29"])
def test_the_register_and_the_drafts_keep_one_year_around_the_first_of_january(day):
    """GWR-2: the sequence numbers run per department and year. When a department's draft is dated in a new year, so are
    the entries the register holds before it, and each draft keeps its standing and its duplicate."""
    with TestClient(create_app(make_env(CHINA_TODAY=day))) as c:
        issued = c.get("/office/issued-documents", headers=H).json()["items"]
        for ident, standings in CASES.items():
            read = check(c, ident)
            worked = read["added_by_the_company"]
            assert [m["standing"] for m in worked["check_measures"]] == standings, ident
            assert [x["id"] for x in worked["duplicate_numbers"]] == (["GWF-307"] if ident == "GWD-4106" else [])
            entries = [x for x in issued if x["department_id"] == read["department_id"]]
            assert entries and all(x["dated"] <= read["dated"] and x["dated"][:4] == read["dated"][:4] for x in entries)


@pytest.mark.parametrize("day, own, before, season", [
    ("2026-11-30", "第四季度", "第三季度", "冬季"), ("2027-01-10", "第一季度", "第四季度", "冬季"),
    ("2027-04-15", "第二季度", "第四季度", "春季"), ("2027-07-15", "第三季度", "第一季度", "夏季"),
    ("2027-10-20", "第四季度", "第二季度", "秋季")])
def test_the_quarter_and_the_season_a_document_names_follow_its_dates(day, own, before, season):
    with TestClient(create_app(make_env(CHINA_TODAY=day))) as c:
        report = c.get("/office/documents/GWD-4107", headers=H).json()
        assert report["title"] == f"澜川国际贸易有限公司销售部关于{own}客户回款情况的报告"
        assert own in report["paragraphs"][0] and f"截至报告日，{own}应收货款" in report["paragraphs"][1]
        issued = {x["id"]: x for x in c.get("/office/issued-documents", headers=H).json()["items"]}
        assert issued["GWF-308"]["title"] == f"澜川国际贸易有限公司销售部关于{before}客户回款情况的报告"
        notice = c.get("/office/documents/GWD-4108", headers=H).json()
        assert notice["title"] == f"澜川集团有限公司关于调整{season}作息时间的通知"
        assert f"起调整{season}作息时间。" in notice["paragraphs"][0]

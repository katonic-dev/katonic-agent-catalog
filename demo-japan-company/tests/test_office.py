"""The office system (総務・文書): the document rules and standard wordings, the register of documents issued, the drafts
as submitted, the check read with every rule measured, the read of named records and the save of a draft check. Also
the rules as library documents and the sample documents of the business document check, each held to the records."""
import importlib.util
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from japan_company.app import create_app
from conftest import H, make_env

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT.parent / "japan" / "agents" / "business-document-check"

M, B, L, R, D, NA = "適合", "不適合", "項目不足", "職位不足", "日付の不一致", "対象外"
CASES = {
    "BSA-4101": [M, M, M, M, M, M, M],
    "BSA-4102": [L, M, M, B, M, L, M],
    "BSA-4103": [M, M, B, B, M, M, M],
    "BSA-4104": [M, M, M, M, M, M, M],
    "BSA-4105": [M, NA, NA, M, M, M, D],
    "BSA-4106": [M, B, M, M, M, M, M],
    "BSA-4107": [M, M, M, M, M, R, M],
    "BSA-4108": [M, M, M, M, M, M, M],
    "BSA-4109": [L, NA, NA, M, M, M, B],
}


def check(client, ident):
    r = client.get(f"/office/documents/{ident}/check", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def measures(client, ident):
    return {m["check"]: m for m in check(client, ident)["added_by_the_company"]["check_measures"]}


def good_body():
    return {"rows": [{"check": "BSK-1 構成項目", "what_the_records_show": "そろっています。", "source": "BSA-4101 全体",
                      "mark": "適合"}],
            "proposal": "総務担当へ回付：各項目は文書作成規程に適合しています", "summary": "テストです。",
            "corrected": "チェック済み案です。", "drafted_by": "テスト"}


def test_the_rules_hold_eight_items_and_ten_wordings(client):
    r = client.get("/office/document-rules", headers=H).json()
    assert [x["id"] for x in r["items"]] == [f"BSK-{n}" for n in range(1, 9)]
    assert [x["id"] for x in r["items"] if x["measured"]] == [f"BSK-{n}" for n in range(1, 8)]
    assert [p["id"] for p in r["phrases"]] == [f"HYG-{n}" for n in range(1, 11)]


@pytest.mark.parametrize("ident", sorted(CASES))
def test_each_draft_is_checked_rule_by_rule(client, ident):
    read = check(client, ident)
    worked = read["added_by_the_company"]
    assert [m["check"] for m in worked["check_measures"]] == [f"BSK-{n}" for n in range(1, 8)]
    assert [m["standing"] for m in worked["check_measures"]] == CASES[ident]
    assert worked["standing_by_check"] == {m["check"]: m["standing"] for m in worked["check_measures"]}
    assert worked["phrases_for_this_kind"] and all(read["kind"] in p["kinds"] for p in worked["phrases_for_this_kind"])


@pytest.mark.parametrize("day", ["2027-04-01", "2027-04-02", "2027-04-03", "2027-04-05", "2027-04-09", "2027-04-12", "2027-04-20",
                                 "2027-05-10", "2028-04-05"])
def test_the_register_and_the_drafts_keep_one_fiscal_year_around_the_first_of_april(day):
    """BSK-2: the numbers run per department and fiscal year. When a department's drafts are dated in a new fiscal year,
    so are the entries the register holds before them, and each draft keeps its standing and its duplicate."""
    c = TestClient(create_app(make_env(JAPAN_TODAY=day)))
    for ident, standings in CASES.items():
        worked = check(c, ident)["added_by_the_company"]
        assert [m["standing"] for m in worked["check_measures"]] == standings, ident
        assert [x["id"] for x in worked["duplicate_numbers"]] == (["HSB-307"] if ident == "BSA-4106" else [])
    by_department = {}
    for x in c.get("/office/issued-documents", headers=H).json()["items"]:
        assert x["dated"] < day
        by_department.setdefault(x["department_id"], set()).add(x["number"].split("-")[0])
    assert all(len(years) == 1 for years in by_department.values()), by_department


def test_the_number_and_the_greeting_follow_the_company_date(client):
    read = check(client, "BSA-4101")
    assert read["number"] == "総発第2026-024号" and read["dated_as_written"] == "2026年11月29日"
    assert read["greeting"] == "晩秋の候"
    assert check(client, "BSA-4103")["greeting"] == "新緑の候"
    assert check(client, "BSA-4109")["dated_as_written"] == "令和8年11月29日"


def test_a_value_exactly_on_a_limit_falls_one_way_and_the_sentence_says_which(client):
    m = measures(client, "BSA-4104")
    assert "は30文字で、上限の30文字ちょうどのため適合します" in m["BSK-5"]["sentence"]
    assert ("回答の期限2026年12月6日は、日付2026年11月29日の7日後で、下限の7日後ちょうどのため適合します。"
            in m["BSK-7"]["sentence"])
    assert "下限の課長ちょうどのため適合します。" in m["BSK-6"]["sentence"]


def test_what_is_missing_and_what_is_written_against_the_rules_is_named(client):
    m = measures(client, "BSA-4102")
    assert "社内文書に必要な項目のうち、発信者および以上がありません。" in m["BSK-1"]["sentence"]
    assert "頭語「拝啓」および時候の挨拶「晩秋の候」が書かれています" in m["BSK-4"]["sentence"]
    m = measures(client, "BSA-4103")
    assert "（「御中」を除いた形は「株式会社柊浦パッケージ 購買部長 堤様」です）" in m["BSK-3"]["sentence"]
    assert "頭語「拝啓」に対応する結語は「敬具」ですが、「草々」と書かれています。" in m["BSK-4"]["sentence"]
    assert "時候の挨拶「新緑の候」は、日付の月（11月）の挨拶（晩秋の候および向寒の候）" in m["BSK-4"]["sentence"]
    m = measures(client, "BSA-4109")
    assert "出席者、宿題事項1の担当および宿題事項1の期限がありません" in m["BSK-1"]["sentence"]
    assert "日付が「令和8年11月29日」と元号で書かれています。" in m["BSK-7"]["sentence"]


def test_minutes_dated_before_the_meeting_are_listed_and_neither_date_is_chosen(client):
    worked = check(client, "BSA-4105")["added_by_the_company"]
    bsk7 = worked["check_measures"][6]
    assert bsk7["standing"] == "日付の不一致" and "どちらが正しいかは判断していません。" in bsk7["sentence"]
    assert "作成日は2026年11月27日" in bsk7["sentence"] and "開催日（本文にも記載）は2026年11月29日" in bsk7["sentence"]
    assert worked["records_that_may_disagree"] == [{
        "check": "BSK-7", "records": ["BSA-4105 本文", "BSA-4105 作成日"],
        "sentence": bsk7["sentence"] + "システムは本文の文言を読んでいません。"}]
    for ident in sorted(set(CASES) - {"BSA-4105"}):
        assert check(client, ident)["added_by_the_company"]["records_that_may_disagree"] == []


def test_only_a_number_the_register_holds_is_a_control_line(client):
    worked = check(client, "BSA-4106")["added_by_the_company"]
    assert [x["id"] for x in worked["duplicate_numbers"]] == ["HSB-307"]
    assert worked["control_sentence"].startswith("HSB-307：文書発信簿に文書番号法発第2026-007号が登録済みです")
    assert worked["control_sentence"].endswith("統制上の確認事項であり、特定の個人の責任を示すものではありません。")
    for ident in sorted(set(CASES) - {"BSA-4106"}):
        assert check(client, ident)["added_by_the_company"]["duplicate_numbers"] == []


def test_the_rank_of_the_sender_comes_from_the_registry(client):
    m = measures(client, "BSA-4107")["BSK-6"]
    assert m["facts"] == {"person": "MNE-1903", "rank": "一般", "required": "部長"}
    assert m["sentence"].endswith("職位不足です。統制上の確認事項であり、特定の個人の責任を示すものではありません。")
    assert measures(client, "BSA-4103")["BSK-6"]["facts"]["rank"] == "部長"
    assert measures(client, "BSA-4105")["BSK-6"]["facts"] == {"person": "MNE-1702", "rank": "課長", "required": "課長"}


def test_the_check_read_is_the_draft_as_submitted_with_the_checks_beside_it(client):
    whole = check(client, "BSA-4101")
    received = client.get("/office/documents/BSA-4101", headers=H).json()
    assert {k: v for k, v in whole.items() if k != "added_by_the_company"} == received
    assert "check_drafts" not in received and received["drafts_on_file"] == {"document_checks": 0}
    assert whole["added_by_the_company"]["prepared_by"] == "宮下恵（MNE-1302、総務部 総務課長）"


def test_the_lists_filter_by_kind_and_department(client):
    counted = {kind: client.get("/office/documents", params={"kind": kind}, headers=H).json()["count"]
               for kind in ("社外文書", "社内文書", "議事録")}
    assert counted == {"社外文書": 4, "社内文書": 3, "議事録": 2}
    page = (ROOT / "scenarios" / "office.md").read_text(encoding="utf-8")
    row = next(line for line in page.splitlines() if line.startswith("| チェック待ちの文書案 |"))
    assert all(f"{kind}{n}件" in row for kind, n in counted.items()), row
    assert client.get("/office/documents", params={"department_id": "MND-10"}, headers=H).json()["count"] == 3
    issued = client.get("/office/issued-documents", params={"department_id": "MND-2"}, headers=H).json()
    assert [x["id"] for x in issued["items"]] == ["HSB-307", "HSB-309"]


def test_the_read_of_named_records_gives_each_as_held_and_lists_what_it_does_not_hold(client):
    r = client.get("/office/records/read", params={"ids": "BSA-4101，HSB-307、BSK-2, HYG-1 MNE-1301, MND-4, MNG-1, BSA-4199"},
                   headers=H).json()
    assert [(i["id"], i["record"]) for i in r["items"]] == [
        ("BSA-4101", "文書案"), ("HSB-307", "文書発信簿"), ("BSK-2", "文書作成規程"), ("HYG-1", "標準表現"),
        ("MNE-1301", "社員"), ("MND-4", "部署"), ("MNG-1", "グループ会社")]
    assert r["not_held"] == ["BSA-4199"] and "登録のない番号：BSA-4199" in r["sentence"]
    assert "check_drafts" not in r["items"][0]["held"]
    too_many = ", ".join(f"BSA-{n}" for n in range(4000, 4041))
    assert client.get("/office/records/read", params={"ids": too_many}, headers=H).status_code == 422


def test_a_check_is_saved_as_a_draft_and_changes_nothing_else(client):
    before = client.get("/office/documents/BSA-4101", headers=H).json()
    r = client.post("/office/documents/BSA-4101/checks", json=good_body(), headers=H)
    assert r.status_code == 200 and r.json()["kind"] == "draft" and r.json()["draft"]["version"] == 1
    assert "文書番号の付与、押印、発信はしていません" in r.json()["message"]
    assert client.post("/office/documents/BSA-4101/checks", json=good_body(), headers=H).json()["draft"]["version"] == 2
    listed = client.get("/office/documents/BSA-4101/checks", headers=H).json()
    assert listed["count"] == 2 and listed["items"][0]["corrected"] == "チェック済み案です。"
    after = client.get("/office/documents/BSA-4101", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_proposal_written_with_its_head_is_read_as_the_proposal(client):
    body = {**good_body(), "proposal": "提案：" + good_body()["proposal"]}
    r = client.post("/office/documents/BSA-4101/checks", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["proposal"] == good_body()["proposal"]


@pytest.mark.parametrize("change", [
    {"proposal": "発信してよい"},
    {"rows": []},
    {"rows": [{"check": "BSK-1", "what_the_records_show": "x", "source": "-", "mark": "合格"}]},
    {"findings": [{"record": "BSA-4101", "quote": "x", "mark": "重要", "finding": "x"}]},
])
def test_a_save_off_the_list_is_refused_and_nothing_is_saved(client, change):
    r = client.post("/office/documents/BSA-4101/checks", json={**good_body(), **change}, headers=H)
    assert r.status_code == 422 and r.json()["detail"].startswith("リクエストに誤りがあります。何も保存していません。")
    assert client.get("/office/documents/BSA-4101/checks", headers=H).json()["count"] == 0


def test_a_draft_the_system_does_not_hold_answers_404(client):
    for path in ("/office/documents/BSA-4199", "/office/documents/BSA-4199/check", "/office/documents/BSA-4199/checks"):
        r = client.get(path, headers=H)
        assert r.status_code == 404
        assert r.json()["detail"] == ("BSA-4199 という番号の文書案はありません。総務・文書システムにこの文書案は登録されて"
                                      "いません。ほかの記録は読み取っておらず、何も保存していません。")
    assert client.post("/office/documents/BSA-4199/checks", json=good_body(), headers=H).status_code == 404


def test_an_arriving_draft_is_a_copy_of_the_clean_letter_under_a_new_id(client):
    made = client.post("/admin/simulate/document-submitted", headers=H).json()
    assert made["item_id"] == "BSA-4170" and made["system"] == "office"
    assert [m["standing"] for m in check(client, "BSA-4170")["added_by_the_company"]["check_measures"]] == CASES["BSA-4101"]


# ---------------------------------------------------------------- the rules as documents, the sample drafts

def maker():
    spec = importlib.util.spec_from_file_location("make_document_rules", ROOT / "tools" / "make_document_rules.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_rule_documents_are_what_the_script_writes():
    if not AGENT.is_dir():
        pytest.skip("the agent folders of the japan pack are not next to this copy of the company")
    module = maker()
    for path, text in module.wanted().items():
        assert path.is_file() and path.read_text(encoding="utf-8") == text, f"run: python tools/make_document_rules.py ({path.name})"
    assert sorted(p.name for p in module.OUT.glob("*.md")) == sorted(p.name for p in module.wanted())


@pytest.mark.parametrize("sample", sorted(AGENT.glob("sample-data/BSA-*.txt")), ids=lambda p: p.name)
def test_a_sample_draft_holds_what_the_system_gives(client, sample):
    text = sample.read_text(encoding="utf-8")
    read = check(client, sample.name[:8])
    worked = read["added_by_the_company"]
    assert text.splitlines()[0].startswith("模擬データ")
    for paragraph in read["paragraphs"]:
        assert paragraph in text
    for m in worked["check_measures"]:
        assert m["sentence"] in text, m["check"]
    assert worked["control_sentence"] in text


def test_there_is_a_clean_sample_and_one_with_parts_missing():
    if not AGENT.is_dir():
        pytest.skip("the agent folders of the japan pack are not next to this copy of the company")
    assert sorted(p.name for p in AGENT.glob("sample-data/*.txt")) == ["BSA-4101-complete.txt", "BSA-4102-incomplete.txt"]

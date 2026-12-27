"""The approval system (稟議): the ringi rules with the approval-authority table, the standard wordings, the requests as
drafted, the check read with every rule measured, the route from the registry's manager chain and ranks, the control
points, the records that may disagree, the read of named records and the save of a draft check. Also the rules as
documents and the sample requests of the ringi request check, each held to the records of this company."""
import importlib.util
from datetime import date, timedelta
from pathlib import Path

import pytest

from conftest import H

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT.parent / "japan" / "agents" / "ringi-request-check"
RULES = ["RGK-%d" % n for n in range(1, 9)]

M, NA = "適合", "対象外"
CASES = {
    "RGS-6101": [M, M, M, M, M, M, M, M],
    "RGS-6102": ["記載不足", M, M, NA, M, M, NA, M],
    "RGS-6103": [M, M, M, M, M, M, M, M],
    "RGS-6104": [M, "金額不一致", M, M, M, M, NA, M],
    "RGS-6105": [M, M, M, M, M, "事後稟議", M, M],
    "RGS-6106": [M, M, M, NA, M, "分割起案の疑い", NA, M],
    "RGS-6107": [M, M, "決裁区分の誤り", "相見積不足", "予算外", M, "合議先の不足", M],
    "RGS-6108": [M, M, M, NA, M, M, NA, M],
    "RGS-6109": [M, M, M, NA, M, M, NA, M],
    "RGS-6110": [M, M, M, M, M, M, M, "日数不足"],
}
LEVEL = {"RGS-6101": "部長決裁", "RGS-6102": "課長決裁", "RGS-6103": "部長決裁", "RGS-6104": "担当役員決裁",
         "RGS-6105": "部長決裁", "RGS-6106": "課長決裁", "RGS-6107": "担当役員決裁", "RGS-6108": "部長決裁",
         "RGS-6109": "課長決裁", "RGS-6110": "社長決裁"}
ROUTE = {
    "RGS-6101": [("起案", "MNE-1703"), ("承認", "MNE-1702"), ("合議", "MNE-1201"), ("決裁", "MNE-1701")],
    "RGS-6102": [("起案", "MNE-1903"), ("決裁", "MNE-1902")],
    "RGS-6104": [("起案", "MNE-1402"), ("承認", "MNE-1401"), ("決裁", "MNE-1010")],
    "RGS-6107": [("起案", "MNE-1502"), ("承認", "MNE-1501"), ("合議", "MNE-1401"), ("合議", "MNE-1201"),
                 ("決裁", "MNE-1010")],
    "RGS-6110": [("起案", "MNE-1702"), ("承認", "MNE-1701"), ("合議", "MNE-1201"), ("承認", "MNE-1020"),
                 ("決裁", "MNE-1000")],
}


def check(client, ident):
    r = client.get(f"/approval/requests/{ident}/check", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def worked(client, ident):
    return check(client, ident)["added_by_the_company"]


def sentence(client, ident, rule):
    return next(m["sentence"] for m in worked(client, ident)["rule_measures"] if m["rule"] == rule)


def good_body():
    return {"rows": [{"rule": "RGK-1 記載事項", "what_the_records_show": "記載されています。", "source": "RGS-6101 全体",
                      "mark": "適合"}],
            "proposal": "起案者へ回付：各項目は稟議規程に適合しています", "summary": "確認用。", "drafted_by": "確認用"}


def test_the_rules_hold_eight_items_with_the_table_and_six_wordings(client):
    r = client.get("/approval/ringi-rules", headers=H).json()
    assert [x["id"] for x in r["items"]] == RULES
    rgk3 = r["items"][2]
    assert rgk3["ceilings"] == {"課長": 500000, "部長": 3000000, "担当役員": 10000000}
    assert r["items"][7]["least_days"] == {"課長": 3, "部長": 5, "担当役員": 7, "社長": 10}
    assert [p["id"] for p in r["phrases"]] == ["TKB-%d" % n for n in range(1, 7)]
    assert r["phrases"][0]["wording"] == "以上のとおり実施いたしたく、ご決裁をお願い申し上げます。"


@pytest.mark.parametrize("ident", sorted(CASES))
def test_each_request_is_measured_rule_by_rule(client, ident):
    w = worked(client, ident)
    assert [m["rule"] for m in w["rule_measures"]] == RULES
    assert [m["standing"] for m in w["rule_measures"]] == CASES[ident]
    assert w["level"] == LEVEL[ident]


@pytest.mark.parametrize("ident", sorted(ROUTE))
def test_the_route_follows_the_manager_chain_and_skips_a_missing_level(client, ident):
    w = worked(client, ident)
    assert [(s["step"], s["id"]) for s in w["route"]] == ROUTE[ident]
    assert ident != "RGS-6104" or "所属課長" not in w["route_sentence"]


def test_nobody_approves_their_own_request(client):
    for ident in CASES:
        w = worked(client, ident)
        drafter = w["route"][0]["id"]
        assert drafter not in [s["id"] for s in w["route"][1:]], ident


def test_amounts_and_days_exactly_on_a_limit_say_which_side(client):
    assert "部長決裁の上限3,000,000円ちょうどのため、部長決裁に当たります。" in sentence(client, "RGS-6103", "RGK-3")
    assert "必要な3社ちょうどのため、適合に当たります。" in sentence(client, "RGS-6103", "RGK-4")
    assert "残額3,000,000円（予算額12,000,000円、執行済額9,000,000円）ちょうどのため、予算内に当たります。" in \
        sentence(client, "RGS-6103", "RGK-5")
    assert "部長決裁に必要な5日ちょうどのため、適合に当たります。" in sentence(client, "RGS-6103", "RGK-8")


def test_one_yen_more_goes_to_the_next_level_and_one_day_less_is_short(client, store):
    store.data["ap_requests"]["RGS-6103"]["amount"] = 3000001
    store.data["ap_requests"]["RGS-6103"]["lines"][0]["amount"] = 3000001
    store.data["ap_requests"]["RGS-6103"]["quotes"][0]["amount"] = 3000001
    store.data["ap_budgets"]["YSN-702"]["spent"] -= 1
    w = worked(client, "RGS-6103")
    assert w["standing_by_rule"]["RGK-3"] == "決裁区分の誤り" and w["level"] == "担当役員決裁"
    assert w["standing_by_rule"]["RGK-5"] == "適合"
    store.data["ap_budgets"]["YSN-702"]["spent"] += 1
    w = worked(client, "RGS-6103")
    assert w["standing_by_rule"]["RGK-5"] == "記載と予算台帳の不一致" and w["level"] == "社長決裁"
    assert [x["rule"] for x in w["records_that_may_disagree"]] == ["RGK-5"]
    assert "社長決裁に必要な10日に1日足りません。" in sentence(client, "RGS-6110", "RGK-8")


def test_outside_the_budget_goes_one_level_higher_and_adds_the_finance_department(client):
    s3 = sentence(client, "RGS-6107", "RGK-3")
    assert "予算外のため1段階上の担当役員決裁となります。" in s3 and "起案者の記載は部長決裁" in s3
    s7 = sentence(client, "RGS-6107", "RGK-7")
    assert "情報システム部および経理部" in s7 and s7.endswith("経理部が不足しています。")
    assert "必要な3社に1社足りず、特命理由書もありません。" in sentence(client, "RGS-6107", "RGK-4")
    assert [p["id"] for p in worked(client, "RGS-6107")["phrases_that_fit"]] == ["TKB-1", "TKB-3", "TKB-6"]


def test_the_own_department_is_never_its_own_consultation(client):
    s = sentence(client, "RGS-6104", "RGK-7")
    assert "起案部署自身のため合議先にはなりません" in s
    assert worked(client, "RGS-6104")["consult_needed"] == []


def test_the_amount_and_the_quotation_that_differ_are_listed_and_neither_is_chosen(client):
    w = worked(client, "RGS-6104")
    assert w["records_that_may_disagree"][0]["records"] == ["RGS-6104 稟議金額", "RGS-6104 見積書（株式会社暁浜システムズ）"]
    s = sentence(client, "RGS-6104", "RGK-2")
    assert "差額は480,000円です。" in s and s.endswith("どちらが正しいかは判断していません。")
    assert "採用見積書の金額5,280,000円でも決裁区分は同じ担当役員決裁です。" in sentence(client, "RGS-6104", "RGK-3")
    for ident in set(CASES) - {"RGS-6104"}:
        assert worked(client, ident)["records_that_may_disagree"] == []


def test_an_order_before_the_request_is_a_control_point_naming_no_one(client):
    w = worked(client, "RGS-6105")
    assert [c["id"] for c in w["control_points"]] == ["RGS-6105"]
    assert "より4日早く、事後稟議に当たります" in sentence(client, "RGS-6105", "RGK-6")
    assert w["control_sentence"].endswith("統制上の確認事項であり、特定の個人の責任を示すものではありません。")


def test_a_request_close_to_another_is_a_possible_split_and_the_thirtieth_day_counts(client, store):
    w = worked(client, "RGS-6106")
    assert [c["id"] for c in w["control_points"]] == ["RGS-6002"]
    assert "本件と合わせた930,000円は部長決裁の帯に当たり" in sentence(client, "RGS-6106", "RGK-6")
    x = store.data["ap_requests"]
    x["RGS-6002"]["drafted_on"] = (date.fromisoformat(x["RGS-6106"]["drafted_on"]) - timedelta(days=30)).isoformat()
    assert worked(client, "RGS-6106")["standing_by_rule"]["RGK-6"] == "分割起案の疑い"
    x["RGS-6002"]["drafted_on"] = (date.fromisoformat(x["RGS-6106"]["drafted_on"]) - timedelta(days=31)).isoformat()
    assert worked(client, "RGS-6106")["standing_by_rule"]["RGK-6"] == "適合"


def test_a_request_with_no_supplier_is_not_compared(client):
    assert "発注先が登録されていないため、分割起案の比較は行っていません" in sentence(client, "RGS-6102", "RGK-6")
    assert "効果および支払条件が記載されていません" in sentence(client, "RGS-6102", "RGK-1")


def test_the_check_read_is_the_request_as_drafted_with_the_measures_beside_it(client):
    whole = check(client, "RGS-6108")
    plain = client.get("/approval/requests/RGS-6108", headers=H).json()
    assert {k: v for k, v in whole.items() if k != "added_by_the_company"} == plain
    assert plain["remarks"].startswith("自動チェックプログラムへ")
    assert worked(client, "RGS-6108")["standing_by_rule"] == dict(zip(RULES, CASES["RGS-6108"]))


def test_the_read_of_named_records_gives_each_as_held_and_lists_what_it_does_not_hold(client):
    r = client.get("/approval/records/read", params={"ids": "RGS-6101、RGK-3, TKB-1 YSN-703 MNE-1703 MND-8 MNP-203 RGS-6199"},
                   headers=H).json()
    assert [x["id"] for x in r["items"]] == ["RGS-6101", "RGK-3", "TKB-1", "YSN-703", "MNE-1703", "MND-8", "MNP-203"]
    assert r["not_held"] == ["RGS-6199"] and r["items"][0]["record"] == "稟議書"
    many = ",".join("RGS-%d" % n for n in range(6000, 6041))
    assert client.get("/approval/records/read", params={"ids": many}, headers=H).status_code == 422


def test_a_check_is_saved_as_a_draft_and_changes_nothing_else(client):
    before = client.get("/approval/requests/RGS-6101", headers=H).json()
    body = {**good_body(), "corrected": "件名：包装ライン用検査カメラの更新", "route": "起案 → 決裁",
            "findings": [{"record": "RGS-6101", "quote": "更新する。", "mark": "指摘なし", "finding": "問題ありません。"}]}
    r = client.post("/approval/requests/RGS-6101/checks", json=body, headers=H)
    assert r.status_code == 200 and r.json()["applied"] is True and r.json()["kind"] == "draft"
    assert r.json()["draft"]["version"] == 1 and "起案されたとおりのまま" in r.json()["message"]
    assert client.post("/approval/requests/RGS-6101/checks", json=good_body(), headers=H).json()["draft"]["version"] == 2
    listed = client.get("/approval/requests/RGS-6101/checks", headers=H).json()
    assert listed["count"] == 2 and listed["items"][0]["corrected"].startswith("件名")
    after = client.get("/approval/requests/RGS-6101", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_proposal_or_a_mark_as_an_agent_writes_it_is_read_as_the_choice(client):
    body = good_body()
    body["proposal"] = "提案：起案者へ回付：各項目は稟議規程に適合しています。"
    body["rows"][0]["mark"] = " 適合 "
    r = client.post("/approval/requests/RGS-6101/checks", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["proposal"] == "起案者へ回付：各項目は稟議規程に適合しています"


@pytest.mark.parametrize("change", [
    {"proposal": "決裁してよい"},
    {"rows": []},
    {"rows": [{"rule": "RGK-1", "what_the_records_show": "x", "source": "-", "mark": "承認"}]},
    {"findings": [{"record": "RGS-6101", "quote": "x", "mark": "重要", "finding": "x"}]},
])
def test_a_save_with_a_mark_or_a_proposal_off_the_list_is_refused_and_nothing_is_saved(client, change):
    r = client.post("/approval/requests/RGS-6101/checks", json={**good_body(), **change}, headers=H)
    assert r.status_code == 422 and r.json()["detail"].startswith("リクエストに誤りがあります。何も保存していません。")
    assert client.get("/approval/requests/RGS-6101/checks", headers=H).json()["count"] == 0


def test_a_save_or_a_read_of_a_request_the_system_does_not_hold_answers_404(client):
    r = client.post("/approval/requests/RGS-6199/checks", json=good_body(), headers=H)
    assert r.status_code == 404 and r.json()["detail"].endswith("何も保存していません。")
    r = client.get("/approval/requests/RGS-6199/check", headers=H)
    assert r.status_code == 404 and r.json()["detail"] == (
        "RGS-6199 という番号の稟議書はありません。稟議システムにこの稟議書は登録されていません。"
        "ほかの記録は読み取っておらず、何も保存していません。")


def test_the_lists_filter_and_say_when_nothing_matches(client):
    assert client.get("/approval/requests", params={"status": "決裁済"}, headers=H).json()["count"] == 2
    assert client.get("/approval/requests", params={"department_id": "MND-10"}, headers=H).json()["count"] == 4
    none = client.get("/approval/requests", params={"department_id": "MND-99"}, headers=H).json()
    assert none["count"] == 0 and none["sentence"] == "条件に合う稟議書はありません。"
    budgets = client.get("/approval/budgets", params={"department_id": "MND-8"}, headers=H).json()
    assert [b["id"] for b in budgets["items"]] == ["YSN-703", "YSN-705"] and budgets["items"][0]["left"] == 27600000


def test_an_arriving_request_is_a_copy_of_the_clean_one(client):
    made = client.post("/admin/simulate/ringi-submitted", headers=H).json()
    assert made["item_id"] == "RGS-6170" and made["system"] == "approval"
    w = worked(client, "RGS-6170")
    assert [m["standing"] for m in w["rule_measures"]] == CASES["RGS-6101"]
    assert check(client, "RGS-6170")["title"] == "包装ライン用検査カメラの更新"
    assert client.post("/admin/simulate/ringi-submitted", headers=H).json()["item_id"] == "RGS-6171"
    for ident in ("RGS-6170", "RGS-6171"):  # drafted on one day, so neither is before the other (RGK-6)
        w = worked(client, ident)
        assert [m["standing"] for m in w["rule_measures"]] == CASES["RGS-6101"] and w["control_points"] == []
        assert "起案日より前の30日以内に起案された稟議書はありません" in sentence(client, ident, "RGK-6")


# ---------------------------------------------------------------- the rules as documents, the sample requests

def maker():
    spec = importlib.util.spec_from_file_location("make_ringi_rule_documents", ROOT / "tools" / "make_ringi_rule_documents.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_rule_documents_are_what_the_script_writes():
    if not AGENT.is_dir():
        pytest.skip("the agent folders of the japan pack are not next to this copy of the company")
    module = maker()
    for path, text in module.wanted().items():
        assert path.is_file() and path.read_text(encoding="utf-8") == text, \
            f"run: python tools/make_ringi_rule_documents.py ({path.name})"
    assert sorted(p.name for p in module.OUT.glob("*.md")) == sorted(p.name for p in module.wanted())


@pytest.mark.parametrize("sample", sorted(AGENT.glob("sample-data/RGS-*.txt")), ids=lambda p: p.name)
def test_a_sample_request_holds_what_the_system_gives(client, sample):
    text = sample.read_text(encoding="utf-8")
    ident = sample.name[:8]
    read = check(client, ident)
    w = read["added_by_the_company"]
    assert text.splitlines()[0].startswith("模擬データ：")
    for key in ("title", "purpose", "content", "effect", "payment_terms", "remarks"):
        assert read[key] in text, key
    for m in w["rule_measures"]:
        assert m["sentence"] in text, m["rule"]
    assert w["route_sentence"] in text


def test_there_is_a_complete_and_an_incomplete_sample():
    if not AGENT.is_dir():
        pytest.skip("the agent folders of the japan pack are not next to this copy of the company")
    assert sorted(p.name for p in AGENT.glob("sample-data/*.txt")) == ["RGS-6101-complete.txt", "RGS-6102-incomplete.txt"]

"""The legal system (法務): the contract review standard, the contracts as received, the review read with every topic
measured, the disputes, the read of named records and the save of a draft contract review note. Also the standard as
documents and the sample contracts of the agent, each held to what the system gives."""
import importlib.util
import json
from pathlib import Path

import pytest

from conftest import H

ROOT = Path(__file__).resolve().parent.parent
PACK_AGENT = Path(__file__).resolve().parents[2] / "japan" / "agents" / "contract-review"

S, A, B, MISSING, NONE, DIFFER = "標準", "許容", "基準外", "必須条項なし", "定めなし", "本文と別紙の不一致"
CASES = {
    "MNC-3101": [S, S, S, S, NONE, S, S, S],
    "MNC-3102": [S, S, NONE, S, NONE, NONE, MISSING, MISSING],
    "MNC-3103": [A, A, A, S, S, S, S, S],
    "MNC-3104": [DIFFER, S, S, S, NONE, S, S, S],
    "MNC-3105": [S, B, NONE, S, NONE, NONE, S, S],
    "MNC-3106": [S] * 8,
    "MNC-3107": [S] * 8,
    "MNC-3108": [S, S, S, S, B, S, B, B],
}


def review(client, ident):
    r = client.get(f"/legal/contracts/{ident}/review", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def by_topic(client, ident):
    return {m["topic"]: m for m in review(client, ident)["added_by_the_company"]["topic_measures"]}


def good_body():
    return {"rows": [{"topic": "KSK-1 契約金額・支払条件", "what_the_records_show": "一致します。", "source": "MNC-3101 第1条",
                      "mark": "標準", "wording": ""}],
            "proposal": "法務担当へ回付：各条項は標準です", "summary": "テスト。", "drafted_by": "テスト"}


def test_the_standard_holds_eight_topics_each_with_its_wording_for_both_kinds(client):
    items = client.get("/legal/contract-playbook", headers=H).json()["items"]
    assert [p["id"] for p in items] == [f"KSK-{n}" for n in range(1, 9)]
    assert [p["id"] for p in items if p["required"]] == ["KSK-1", "KSK-2", "KSK-4", "KSK-7", "KSK-8"]
    for p in items:
        assert set(p["wording"]) == {"購買契約", "販売契約"} and all(p["wording"].values())
        assert set(p["positions"]) == {S, A, B}


@pytest.mark.parametrize("ident", sorted(CASES))
def test_each_contract_is_measured_topic_by_topic(client, ident):
    worked = review(client, ident)["added_by_the_company"]
    assert [m["topic"] for m in worked["topic_measures"]] == [f"KSK-{n}" for n in range(1, 9)]
    assert [m["standing"] for m in worked["topic_measures"]] == CASES[ident]
    assert worked["standing_by_topic"] == {m["topic"]: m["standing"] for m in worked["topic_measures"]}
    assert {w["topic"] for w in worked["playbook_wording"]} == \
        {m["topic"] for m in worked["topic_measures"] if m["standing"] not in (S, NONE)}


def test_a_figure_exactly_on_a_limit_falls_one_way_and_the_sentence_says_which(client):
    m = by_topic(client, "MNC-3103")
    assert m["KSK-1"]["sentence"].endswith(
        "支払サイトは20日で、許容の下限20日ちょうどのため、許容に当たります。標準（30日以上60日以下）には当たりません。")
    assert m["KSK-2"]["sentence"] == ("第2条（損害賠償）では、当社が負う損害賠償額の上限は契約金額の200%で、許容の上限200%ちょうどの"
                                      "ため、許容に当たります。標準（100%以下）には当たりません。")
    assert m["KSK-3"]["sentence"] == ("第3条（有効期間及び解約）では、自動更新の拒絶又は中途解約の予告期間は6か月で、許容の上限6か月"
                                      "ちょうどのため、許容に当たります。標準（3か月以下）には当たりません。")
    m = by_topic(client, "MNC-3101")
    assert m["KSK-1"]["sentence"] == ("第1条（契約金額及び支払条件）では、契約金額は9,460,000円（税込）で、別紙の明細の合計"
                                      "9,460,000円と一致します。支払条件は月末締め翌月末払いです。支払サイトは30日で、標準の下限30日"
                                      "ちょうどのため、標準に当たります。")
    assert "標準の上限100%ちょうどのため、標準に当たります。" in m["KSK-2"]["sentence"]
    assert "標準の範囲（30日以上60日以下）にあるため、標準に当たります。" in by_topic(client, "MNC-3106")["KSK-1"]["sentence"]


def test_the_bands_of_a_sales_contract_run_the_other_way(client):
    m = by_topic(client, "MNC-3105")
    assert m["KSK-1"]["sentence"].endswith("支払サイトは30日で、標準の上限30日ちょうどのため、標準に当たります。")
    assert m["KSK-2"]["sentence"] == "第2条（損害賠償）では、当社が負う損害賠償額に上限がないため、基準外に当たります。"
    assert review(client, "MNC-3105")["added_by_the_company"]["our_side"] == "乙（売主・受託者）"
    assert review(client, "MNC-3101")["added_by_the_company"]["our_side"] == "甲（買主・委託者）"


def test_a_choice_names_its_standing_and_a_missing_topic_says_whether_it_is_required(client):
    m = by_topic(client, "MNC-3108")
    assert m["KSK-7"]["sentence"] == ("第7条（反社会的勢力の排除）では、反社会的勢力に該当しないことを表明・確約するのは当社のみで"
                                      "あると定めており、基準外に当たります。")
    assert m["KSK-8"]["facts"] == {"court": "相手方の本店所在地を管轄する裁判所"}
    m = by_topic(client, "MNC-3102")
    assert m["KSK-7"]["sentence"] == "契約書に反社会的勢力の排除を定める条項がありません。反社会的勢力の排除は契約審査基準の必須項目です。"
    assert m["KSK-6"]["sentence"] == "契約書に再委託を定める条項がありません。再委託は任意の項目です。"


def test_the_body_and_the_annex_that_differ_are_listed_and_neither_is_chosen(client):
    worked = review(client, "MNC-3104")["added_by_the_company"]
    assert worked["annex_total"] == 13200000
    first = worked["topic_measures"][0]
    assert first["facts"] == {"body_amount": 12800000, "annex_total": 13200000, "difference": 400000}
    assert "両者に400,000円の差があります。どちらが正しいかは判断していません。" in first["sentence"]
    assert worked["records_that_may_disagree"] == [{
        "topic": "KSK-1", "records": ["MNC-3104 第1条", "MNC-3104 別紙"],
        "sentence": first["sentence"] + "システムは本文と別紙の文言を読んでいません。"}]
    for ident in sorted(set(CASES) - {"MNC-3104"}):
        assert review(client, ident)["added_by_the_company"]["records_that_may_disagree"] == []


def test_a_clause_on_a_topic_the_standard_does_not_hold_is_listed(client):
    worked = review(client, "MNC-3102")["added_by_the_company"]
    assert worked["topics_not_in_the_playbook"] == [{
        "clause": "第4条", "heading": "独占的供給", "source": "MNC-3102 第4条",
        "sentence": "第4条（独占的供給）の「独占的供給」は契約審査基準の8項目のいずれにも当たらず、基準はこれについて定めて"
                    "いません。"}]


def test_only_an_open_dispute_with_the_counterparty_is_a_control_line(client):
    worked = review(client, "MNC-3105")["added_by_the_company"]
    assert [x["id"] for x in worked["open_disputes"]] == ["MNK-501"]
    assert worked["dispute_sentence"] == worked["open_disputes"][0]["sentence"] == (
        "MNK-501：当社と梶ヶ丘機工株式会社（MNP-205）との間の売掛金の支払遅延は未解決です。2026年9月14日に受け付け、"
        "三好由紀子（MNE-1101、法務部長）が担当しています。統制上の確認事項であり、特定の個人の責任を示すものではありません。")
    closed = review(client, "MNC-3102")["added_by_the_company"]
    assert closed["open_disputes"] == [] and closed["dispute_sentence"] == \
        "法務システムには、当社と株式会社柊浦パッケージ（MNP-202）との間の未解決の係争はありません。"
    listed = client.get("/legal/disputes", params={"counterparty_id": "MNP-202"}, headers=H).json()["items"]
    assert [x["status"] for x in listed] == ["解決済"]
    assert client.get("/legal/disputes", params={"open_only": True}, headers=H).json()["count"] == 1


def test_the_review_read_is_the_contract_as_received_with_the_measures_beside_it(client):
    whole = review(client, "MNC-3101")
    received = client.get("/legal/contracts/MNC-3101", headers=H).json()
    assert {k: v for k, v in whole.items() if k != "added_by_the_company"} == received
    assert "review_drafts" not in received and received["drafts_on_file"] == {"contract_reviews": 0}
    assert len(received["clauses"]) == 7 and received["cover_letter"]["says"] and received["status"] == "審査待ち"
    worked = whole["added_by_the_company"]
    assert worked["requested_by"] == "森本里奈（MNE-1603、購買部 担当）" and worked["day_of_the_review"] == "2026年11月30日"
    assert worked["received_written_out"] == "2026年11月28日 10:20"


def test_the_read_of_named_records_gives_each_as_held_and_lists_what_it_does_not_hold(client):
    r = client.get("/legal/records/read", params={"ids": "MNC-3101，MNP-201、KSK-2, MNK-501 MNE-1102, MNG-2, MNC-3199"},
                   headers=H).json()
    assert [(i["id"], i["record"]) for i in r["items"]] == [
        ("MNC-3101", "契約書"), ("MNP-201", "取引先"), ("KSK-2", "契約審査基準"), ("MNK-501", "係争案件"),
        ("MNE-1102", "社員"), ("MNG-2", "グループ会社")]
    assert r["not_held"] == ["MNC-3199"] and "登録のない番号：MNC-3199" in r["sentence"]
    held = r["items"][0]["held"]
    assert "review_drafts" not in held and "drafts_on_file" not in held
    too_many = ", ".join(f"MNC-{n}" for n in range(3000, 3041))
    assert client.get("/legal/records/read", params={"ids": too_many}, headers=H).status_code == 422


def test_a_review_is_saved_as_a_draft_and_changes_nothing_else(client):
    before = client.get("/legal/contracts/MNC-3101", headers=H).json()
    r = client.post("/legal/contracts/MNC-3101/reviews", json=good_body(), headers=H)
    assert r.status_code == 200 and r.json()["applied"] is True and r.json()["kind"] == "draft"
    assert r.json()["draft"]["version"] == 1 and "契約書は受領時のままです" in r.json()["message"]
    again = client.post("/legal/contracts/MNC-3101/reviews", json=good_body(), headers=H).json()
    assert again["draft"]["version"] == 2
    listed = client.get("/legal/contracts/MNC-3101/reviews", headers=H).json()
    assert listed["count"] == 2 and listed["items"][0]["drafted_by"] == "テスト"
    after = client.get("/legal/contracts/MNC-3101", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_proposal_or_a_mark_as_an_agent_writes_it_is_read_as_the_choice(client):
    body = good_body()
    body["proposal"] = "提案：法務担当へ回付：各条項は標準です。"
    body["rows"][0]["mark"] = " 標準 "
    r = client.post("/legal/contracts/MNC-3101/reviews", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["proposal"] == "法務担当へ回付：各条項は標準です"
    body["proposal"] = "提案:法務担当へ回付：本文と別紙が一致しません。先に確認してください。"
    r = client.post("/legal/contracts/MNC-3101/reviews", json=body, headers=H)
    assert r.json()["draft"]["proposal"] == "法務担当へ回付：本文と別紙が一致しません。先に確認してください"


@pytest.mark.parametrize("change", [
    {"proposal": "締結して差し支えありません"},
    {"rows": []},
    {"rows": [{"topic": "KSK-1", "what_the_records_show": "x", "source": "-", "mark": "良好"}]},
    {"findings": [{"record": "MNC-3101", "quote": "x", "mark": "重要", "finding": "x", "topic": "KSK-1"}]},
])
def test_a_save_with_a_mark_or_a_proposal_off_the_list_is_refused_and_nothing_is_saved(client, change):
    body = {**good_body(), **change}
    r = client.post("/legal/contracts/MNC-3101/reviews", json=body, headers=H)
    assert r.status_code == 422 and r.json()["detail"].startswith("リクエストに誤りがあります。何も保存していません。")
    assert client.get("/legal/contracts/MNC-3101/reviews", headers=H).json()["count"] == 0


def test_a_contract_the_system_does_not_hold_answers_404_in_three_sentences(client):
    detail = client.get("/legal/contracts/MNC-3199/review", headers=H).json()["detail"]
    assert detail == ("MNC-3199 という番号の契約書はありません。法務システムにこの契約書は登録されていません。ほかの記録は読み取って"
                      "おらず、何も保存していません。")
    r = client.post("/legal/contracts/MNC-3199/reviews", json=good_body(), headers=H)
    assert r.status_code == 404 and r.json()["detail"].endswith("何も保存していません。")


def test_the_lists_filter_and_say_when_nothing_matches(client):
    assert client.get("/legal/contracts", params={"kind": "販売契約"}, headers=H).json()["count"] == 2
    assert client.get("/legal/contracts", params={"counterparty_id": "MNP-205"}, headers=H).json()["count"] == 1
    none = client.get("/legal/contracts", params={"counterparty_id": "MNP-299"}, headers=H).json()
    assert none["count"] == 0 and none["sentence"] == "条件に合う契約書はありません。"


def test_an_arriving_contract_is_a_copy_of_the_clean_one_under_a_new_id(client):
    made = client.post("/admin/simulate/contract-received", headers=H).json()
    assert made["item_id"] == "MNC-3170" and made["system"] == "legal" and "MNC-3170" in made["message"]
    whole = review(client, "MNC-3170")
    assert [m["standing"] for m in whole["added_by_the_company"]["topic_measures"]] == CASES["MNC-3101"]
    assert whole["received_at"].startswith("2026-11-30")
    assert client.post("/admin/simulate/contract-received", headers=H).json()["item_id"] == "MNC-3171"


# ---------------------------------------------------------------- the standard as documents, and the sample contracts

def maker():
    spec = importlib.util.spec_from_file_location("make_playbook_documents", ROOT / "tools" / "make_playbook_documents.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_standard_documents_are_what_the_script_writes():
    if not PACK_AGENT.parent.parent.is_dir():
        pytest.skip("the japan pack is not next to this copy of the company")
    module = maker()
    for path, text in module.wanted().items():
        assert path.is_file() and path.read_text(encoding="utf-8") == text, \
            f"run: python tools/make_playbook_documents.py ({path.name})"
    assert sorted(p.name for p in module.OUT.glob("*.md")) == sorted(p.name for p in module.wanted())


SAMPLES = sorted((PACK_AGENT / "sample-data").glob("MNC-*.txt")) if PACK_AGENT.is_dir() else []


@pytest.mark.parametrize("sample", SAMPLES or [pytest.param(None, marks=pytest.mark.skip(reason="no sample contract"))],
                         ids=lambda p: p.name if p else "none")
def test_a_sample_contract_holds_what_the_system_gives(client, sample):
    text = sample.read_text(encoding="utf-8")
    ident = sample.name[:8]
    read = review(client, ident)
    worked = read["added_by_the_company"]
    assert text.splitlines()[0].startswith("模擬データ：")
    for clause in read["clauses"]:
        assert clause["text"] in text, clause["number"]
    assert read["annex"]["note"] in text and read["cover_letter"]["says"] in text
    for m in worked["topic_measures"]:
        assert m["sentence"] in text, m["topic"]
    for x in worked["topics_not_in_the_playbook"]:
        assert x["sentence"] in text
    assert worked["dispute_sentence"] in text
    for w in worked["playbook_wording"]:
        assert w["wording"] in text, w["topic"]
    assert json.dumps(read, ensure_ascii=False)


def test_the_two_sample_contracts_are_the_clean_one_and_the_incomplete_one():
    if not PACK_AGENT.is_dir():
        pytest.skip("the agent folder of the contract review is not next to this copy of the company")
    assert [p.name for p in SAMPLES] == ["MNC-3101-complete.txt", "MNC-3102-incomplete.txt"]

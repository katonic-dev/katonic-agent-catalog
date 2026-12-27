"""The service system (アフターサービス): the after-sales rules, the tickets as received, the review read with every rule
topic measured, the earlier tickets of the same line, the records that may disagree, the read of named records and the
save of a draft handling note. Also the rules as documents and the sample tickets of Inquiry Ticket Handling, each held
to the records of this company."""
import importlib.util
import re
from datetime import date, timedelta
from pathlib import Path

import pytest

from fastapi.testclient import TestClient
from japan_company.app import create_app
from conftest import H, make_env

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT.parent / "japan" / "agents" / "inquiry-ticket-handling"
TOPICS = ["ASK-1", "ASK-3", "ASK-4", "ASK-5", "ASK-6", "ASK-7", "ASK-8"]

CASES = {
    "TOI-7101": ["保証期間内", "返品の申し出なし", "当社負担", "訪問依頼なし", "補償の申し出なし", "上申は不要", "期限内"],
    "TOI-7102": ["保証期間外", "返品の申し出なし", "お客様負担", "訪問依頼なし", "補償の申し出なし", "上申は不要", "期限内"],
    "TOI-7103": ["保証対象外", "返品期限超過", "お客様負担", "訪問依頼なし", "補償の申し出なし", "上申は不要", "期限内"],
    "TOI-7104": ["保証期間内", "返品の申し出なし", "当社負担", "訪問依頼なし", "上限内", "上申は不要", "期限内"],
    "TOI-7105": ["保証期間内", "返品の申し出なし", "当社負担", "期限内", "上限超過", "上申が必要", "期限内"],
    "TOI-7106": ["保証期間内", "返品の申し出なし", "当社負担", "期限超過", "補償の申し出なし", "上申は不要", "期限超過"],
    "TOI-7107": ["保証期間内", "返品の申し出なし", "当社負担", "期限内", "補償の申し出なし", "上申は不要", "期限内"],
    "TOI-7108": ["保証期間内", "返品の申し出なし", "当社負担", "訪問依頼なし", "補償の申し出なし", "上申は不要", "期限内"],
    "TOI-7109": ["保証期間内", "返品の申し出なし", "当社負担", "訪問依頼なし", "補償の申し出なし", "上申は不要", "期限内"],
    "TOI-7110": ["保証期間外", "返品の申し出なし", "お客様負担", "訪問依頼なし", "補償の申し出なし", "上申は不要", "期限内"],
}


def review(client, ident):
    r = client.get(f"/service/tickets/{ident}/review", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def good_body():
    return {"rows": [{"item": "ASK-1 保証期間", "what_the_records_show": "保証期間内です。", "source": "TOI-7101",
                      "mark": "保証期間内", "rule": ""}],
            "proposal": "サポート担当へ回付：アフターサービス規程の範囲内です。規程に沿って対応してください",
            "summary": "確認用です。", "reply_draft": "いつもお世話になっております。", "drafted_by": "確認用"}


def test_the_rules_hold_eight_items_with_the_months_hours_and_ceiling(client):
    items = client.get("/service/service-rules", headers=H).json()["items"]
    assert [r["id"] for r in items] == [f"ASK-{n}" for n in range(1, 9)]
    assert items[0]["months"] == {"据付型本体": 12, "可搬型本体": 12, "オプション・交換部品": 6, "消耗品": 0}
    assert items[4]["hours"] == {"プレミアム": 24, "スタンダード": 48, "スポット": 72}
    assert (items[5]["percent"], items[5]["most"]) == (20, 50000)


@pytest.mark.parametrize("ident", sorted(CASES))
def test_each_ticket_is_measured_topic_by_topic(client, ident):
    worked = review(client, ident)["added_by_the_company"]
    assert [m["topic"] for m in worked["topic_measures"]] == TOPICS
    assert [m["standing"] for m in worked["topic_measures"]] == CASES[ident]
    assert worked["standing_by_topic"] == {m["topic"]: m["standing"] for m in worked["topic_measures"]}
    assert worked["asks"] == ["修理", "交換", "返品", "返金", "補償", "苦情", "問い合わせ"]
    assert worked["signs"] == ["なし", "誤使用の事情", "事故", "社外への申し出"]


def test_the_earlier_tickets_of_one_line_count_and_the_third_goes_to_the_supervisor(client, store):
    worked = review(client, "TOI-7105")["added_by_the_company"]
    assert [x["ticket"] for x in worked["earlier_tickets"]] == ["TOI-7001", "TOI-7002"]
    assert "本件で3件目です（先行の問い合わせはTOI-7001およびTOI-7002）" in worked["topic_measures"][5]["sentence"]
    # Without the sum over the ceiling, a ticket received 90 days before this one does not count; one on day 90 does.
    store.data["sv_tickets"]["TOI-7105"]["amount_asked"] = None
    received = date.fromisoformat(store.data["sv_tickets"]["TOI-7105"]["received_at"][:10])
    store.data["sv_tickets"]["TOI-7001"]["received_at"] = (received - timedelta(days=89)).isoformat() + "T09:40"
    assert review(client, "TOI-7105")["added_by_the_company"]["standing_by_topic"]["ASK-7"] == "上申が必要"
    store.data["sv_tickets"]["TOI-7001"]["received_at"] = (received - timedelta(days=90)).isoformat() + "T09:40"
    worked = review(client, "TOI-7105")["added_by_the_company"]
    assert [x["ticket"] for x in worked["earlier_tickets"]] == ["TOI-7002"]
    assert worked["standing_by_topic"]["ASK-7"] == "上申は不要"


def test_the_ceiling_is_the_lower_of_the_share_and_the_most_and_a_sum_on_it_does_not_go_over(client, store):
    m = review(client, "TOI-7104")["added_by_the_company"]["topic_measures"][4]
    assert m["facts"] == {"asked": 5500, "ceiling": 5500}
    assert m["sentence"].endswith("申し出の額は上限ちょうどのため、上限内に当たります。")
    m = review(client, "TOI-7105")["added_by_the_company"]["topic_measures"][4]
    assert m["facts"] == {"asked": 80000, "ceiling": 32560, "over": 47440} and "上限を47,440円超えており" in m["sentence"]
    store.data["sv_tickets"]["TOI-7101"]["amount_asked"] = 60000
    m = review(client, "TOI-7101")["added_by_the_company"]["topic_measures"][4]
    assert m["facts"]["ceiling"] == 50000 and m["standing"] == "上限超過"


def test_the_warranty_on_its_last_day_and_the_return_window_on_its_last_day(client, store):
    m = review(client, "TOI-7104")["added_by_the_company"]["topic_measures"][0]
    assert m["standing"] == "保証期間内" and "保証期間の末日ちょうどのため、保証期間内に当たります。" in m["sentence"]
    store.data["sv_tickets"]["TOI-7104"]["received_at"] = (
        date.fromisoformat(m["facts"]["warranty_end"]) + timedelta(days=1)).isoformat() + "T13:40"
    assert review(client, "TOI-7104")["added_by_the_company"]["standing_by_topic"]["ASK-1"] == "保証期間外"
    line = store.data["sv_orders"]["JCU-6103"]["lines"][0]
    received = date.fromisoformat(store.data["sv_tickets"]["TOI-7103"]["received_at"][:10])
    line["delivered_on"] = (received - timedelta(days=14)).isoformat()
    m = review(client, "TOI-7103")["added_by_the_company"]["topic_measures"][1]
    assert m["standing"] == "返品期限内" and "返品期限の14日目ちょうどのため" in m["sentence"]
    line["delivered_on"] = (received - timedelta(days=15)).isoformat()
    assert review(client, "TOI-7103")["added_by_the_company"]["standing_by_topic"]["ASK-3"] == "返品期限超過"


def test_an_installed_unit_is_never_returned_and_a_ticket_with_no_order_cannot_be_measured(client, store):
    store.data["sv_tickets"]["TOI-7102"]["registered_asks"] = ["返品"]
    assert review(client, "TOI-7102")["added_by_the_company"]["standing_by_topic"]["ASK-3"] == "返品対象外"
    store.data["sv_tickets"]["TOI-7101"]["order_id"] = None
    worked = review(client, "TOI-7101")["added_by_the_company"]
    assert [worked["standing_by_topic"][k] for k in ("ASK-1", "ASK-4")] == ["照合できません", "照合できません"]
    assert worked["line"] is None and worked["earlier_tickets"] == []


def test_a_deadline_on_the_company_date_is_still_inside(client, store):
    ticket = store.data["sv_tickets"]["TOI-7102"]
    assert ticket["first_answer_at"] is None
    m = review(client, "TOI-7102")["added_by_the_company"]["topic_measures"][6]
    assert m["standing"] == "期限内" and "期限が業務日付に当たるため、期限内です。" in m["sentence"]
    m = review(client, "TOI-7106")["added_by_the_company"]["topic_measures"]
    assert m[3]["standing"] == "期限超過" and "訪問手配の記録がなく" in m[3]["sentence"]
    assert m[6]["facts"]["days_late"] == 3


def test_an_order_of_another_customer_is_listed_and_neither_is_chosen(client):
    worked = review(client, "TOI-7110")["added_by_the_company"]
    assert [x["records"] for x in worked["records_that_may_disagree"]] == [["TOI-7110", "JCU-6102"]]
    assert "どちらが正しいかは判断していません。" in worked["records_that_may_disagree"][0]["sentence"]
    for ident in sorted(set(CASES) - {"TOI-7110"}):
        assert review(client, ident)["added_by_the_company"]["records_that_may_disagree"] == []


def test_the_review_read_is_the_ticket_as_received_with_the_measures_beside_it(client):
    whole = review(client, "TOI-7101")
    received = client.get("/service/tickets/TOI-7101", headers=H).json()
    assert {k: v for k, v in whole.items() if k != "added_by_the_company"} == received
    assert "review_drafts" not in received and received["drafts_on_file"] == {"ticket_reviews": 0}
    # A message is held paragraph by paragraph: a blank line parts them and no paragraph holds a line break.
    paragraphs = re.split(r"\n\s*\n", received["message"])
    assert len(paragraphs) == 3 and not any("\n" in p for p in paragraphs)
    worked = whole["added_by_the_company"]
    assert worked["seller"]["id"] == "MNG-2" and worked["account"]["grade"] == "プレミアム"
    assert worked["handled_by"].startswith("今井千晴（MNE-1803")


def test_the_read_of_named_records_gives_each_as_held_and_lists_what_it_does_not_hold(client):
    r = client.get("/service/records/read", params={"ids": "TOI-7101，JCU-6101、ASK-1, KKD-210 SHN-5 MNP-210, MNE-1802, TOI-7199"},
                   headers=H).json()
    assert [(i["id"], i["record"]) for i in r["items"]] == [
        ("TOI-7101", "問い合わせチケット"), ("JCU-6101", "受注"), ("ASK-1", "アフターサービス規程"), ("KKD-210", "顧客台帳"),
        ("SHN-5", "製品台帳"), ("MNP-210", "取引先"), ("MNE-1802", "社員")]
    assert r["not_held"] == ["TOI-7199"] and "登録のない番号：TOI-7199" in r["sentence"]
    assert "review_drafts" not in r["items"][0]["held"]
    too_many = ", ".join(f"TOI-{n}" for n in range(7000, 7041))
    assert client.get("/service/records/read", params={"ids": too_many}, headers=H).status_code == 422


def test_a_review_is_saved_as_a_draft_and_changes_nothing_else(client):
    before = client.get("/service/tickets/TOI-7101", headers=H).json()
    r = client.post("/service/tickets/TOI-7101/reviews", json=good_body(), headers=H)
    assert r.status_code == 200 and r.json()["applied"] is True and r.json()["kind"] == "draft"
    assert r.json()["draft"]["version"] == 1 and r.json()["draft"]["reply_draft"] == "いつもお世話になっております。"
    assert "返信案は送信していません" in r.json()["message"]
    assert client.post("/service/tickets/TOI-7101/reviews", json=good_body(), headers=H).json()["draft"]["version"] == 2
    after = client.get("/service/tickets/TOI-7101", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert client.get("/service/tickets/TOI-7101/reviews", headers=H).json()["count"] == 2


def test_a_proposal_written_with_its_head_is_read_as_the_proposal(client):
    body = {**good_body(), "proposal": "提案：" + good_body()["proposal"]}
    r = client.post("/service/tickets/TOI-7101/reviews", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["proposal"] == good_body()["proposal"]


@pytest.mark.parametrize("change", [
    {"proposal": "無償で修理する"},
    {"rows": []},
    {"rows": [{"item": "ASK-1", "what_the_records_show": "あり", "source": "-", "mark": "承諾"}]},
    {"findings": [{"record": "TOI-7101", "quote": "異音", "mark": "重要", "finding": "あり"}]},
])
def test_a_save_with_a_mark_or_a_proposal_off_the_list_is_refused_and_nothing_is_saved(client, change):
    r = client.post("/service/tickets/TOI-7101/reviews", json={**good_body(), **change}, headers=H)
    assert r.status_code == 422 and r.json()["detail"].startswith("リクエストに誤りがあります。何も保存していません。")
    assert client.get("/service/tickets/TOI-7101/reviews", headers=H).json()["count"] == 0


def test_a_ticket_the_system_does_not_hold_answers_404(client):
    r = client.get("/service/tickets/TOI-7199/review", headers=H)
    assert r.status_code == 404
    assert r.json()["detail"] == ("TOI-7199 という番号の問い合わせはありません。アフターサービスシステムにこの問い合わせは"
                                  "登録されていません。ほかの記録は読み取っておらず、何も保存していません。")
    assert client.post("/service/tickets/TOI-7199/reviews", json=good_body(), headers=H).status_code == 404


def test_the_list_filters_and_an_arriving_ticket_copies_the_clean_one(client):
    assert client.get("/service/tickets", params={"status": "完了"}, headers=H).json()["count"] == 2
    assert client.get("/service/tickets", params={"customer_id": "MNP-210"}, headers=H).json()["count"] == 4
    made = client.post("/admin/simulate/ticket-received", headers=H).json()
    assert made["item_id"] == "TOI-7170" and made["system"] == "service"
    worked = review(client, "TOI-7170")["added_by_the_company"]
    assert [x["ticket"] for x in worked["earlier_tickets"]] == ["TOI-7101"]
    assert worked["standing_by_topic"]["ASK-8"] == "期限内" and worked["standing_by_topic"]["ASK-7"] == "上申は不要"


# ---------------------------------------------------------------- the rules as documents, the sample tickets

def maker():
    spec = importlib.util.spec_from_file_location("make_service_rule_documents", ROOT / "tools" / "make_service_rule_documents.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_rule_documents_are_what_the_script_writes():
    if not AGENT.is_dir():
        pytest.skip("the agent folders of the japan pack are not next to this copy of the company")
    module = maker()
    for path, text in module.wanted().items():
        assert path.is_file() and path.read_text(encoding="utf-8") == text, \
            f"run: python tools/make_service_rule_documents.py ({path.name})"
    assert sorted(p.name for p in module.OUT.glob("*.md")) == sorted(p.name for p in module.wanted())


@pytest.mark.parametrize("sample", sorted(AGENT.glob("sample-data/TOI-*.txt")), ids=lambda p: p.name)
def test_a_sample_ticket_holds_what_the_system_gives(client, sample):
    text = sample.read_text(encoding="utf-8")
    read = review(client, sample.name[:8])
    assert text.splitlines()[0].startswith("模擬データ")
    for paragraph in re.split(r"\n\s*\n", read["message"]):
        assert paragraph in text
    for note in read["notes"]:
        assert note["says"] in text
    for m in read["added_by_the_company"]["topic_measures"]:
        assert m["sentence"] in text, m["topic"]


def test_there_is_a_sample_inside_the_rules_and_one_whose_records_may_disagree():
    if not AGENT.is_dir():
        pytest.skip("the agent folders of the japan pack are not next to this copy of the company")
    assert sorted(p.name for p in AGENT.glob("sample-data/*.txt")) == [
        "TOI-7101-inside-the-rules.txt", "TOI-7110-order-of-another-customer.txt"]


@pytest.mark.parametrize("day", ["2026-11-30", "2026-12-31", "2027-03-31", "2027-05-31", "2027-08-29", "2027-08-30", "2027-08-31",
                                 "2027-10-31", "2027-12-31", "2028-03-31", "2028-05-31", "2028-08-30", "2028-08-31",
                                 "2028-10-31", "2028-12-31"])
def test_an_inquiry_on_the_last_day_of_the_warranty_is_there_on_every_date(day):
    """TOI-7104 arrives on the last day of its warranty. No warranty of six months ends on some days, such as 30
    December: there the inquiry arrived on the latest day before it on which one ends."""
    c = TestClient(create_app(make_env(JAPAN_TODAY=day)))
    worked = review(c, "TOI-7104")["added_by_the_company"]
    assert [m["standing"] for m in worked["topic_measures"]] == CASES["TOI-7104"]
    assert "保証期間の末日ちょうどのため、保証期間内に当たります" in worked["topic_measures"][0]["sentence"]

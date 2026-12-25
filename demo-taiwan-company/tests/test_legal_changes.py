"""What the legal department does after a review: the reply as a draft, its sending, and the release for the seal. Each
planted case, allowed and refused, by the procedure HYC-1 to HYC-4."""
import copy

import pytest

from change_helpers import BLANKS, company_on, held, made, refused, word_problems
from conftest import H
from taiwan_company.seal_records import SEALS, seal_entry

HEAD, CLERK, GENERAL, BUYER = "RNE-1001", "RNE-1002", "RNE-1000", "RNE-1102"
ACCEPT, BOOK, OWN, ASK = "接受", "依標準措辭回覆", "另提文字", "請對方確認"
CASES = ["RNC-3101", "RNC-3102", "RNC-3103", "RNC-3104", "RNC-3105", "RNC-3106"]
OPEN = {"RNC-3101": [], "RNC-3102": ["HYR-6", "HYR-7", "第五條"], "RNC-3103": ["HYR-2", "HYR-3"], "RNC-3104": ["HYR-1"],
        "RNC-3105": ["HYR-4"], "RNC-3106": []}
DAYS = ["2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-04-03", "2027-08-15", "2027-12-31", "2028-01-01",
        "2028-02-29", "2028-04-01", "2028-04-04", "2028-09-30", "2028-12-31"]


@pytest.fixture()
def company():
    with company_on("2026-11-30") as pair:
        yield pair


def at(ident, tail):
    return f"/legal/contracts/{ident}/{tail}"


def read(client, ident, tail="progress"):
    r = client.get(at(ident, tail), headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def reviewed(client, ident, *marks):
    body = {"rows": [{"topic": "HYR-1", "what_the_records_show": "一致。", "mark": "標準立場"}],
            "proposal": "交法務專員：各條款均為標準立場",
            "findings": [{"record": ident, "quote": "原文", "mark": m, "finding": "說明"} for m in marks]}
    return made(client, at(ident, "reviews"), body)["draft"]["version"]


def reply(*lines, review=1, **more):
    return {"review_version": review, "cover": "敬復如下。",
            "lines": [dict(zip(("point", "stance", "wording"), line)) for line in lines], **more}


def replied(client, ident, *lines, **more):
    return made(client, at(ident, "replies"), reply(*lines, **more))["draft"]


def send(client, ident, version, by):
    return made(client, at(ident, "replies/send"), {"reply_version": version, "sent_by": by})


def sent(client, ident, by, *lines, **more):
    """A review, a reply with these lines and its sending."""
    reviewed(client, ident)
    version = replied(client, ident, *lines, **more)["version"]
    send(client, ident, version, by)
    return version


def release(by, version=1, note=""):
    return {"reply_version": version, "approved_by": by, "note": note}


# ------------------------------------------------------------ the reads

def test_the_procedure_is_read_as_a_set_and_by_id(company):
    client, store = company
    items = client.get("/legal/contract-procedures", headers=H).json()["items"]
    assert [p["id"] for p in items] == ["HYC-1", "HYC-2", "HYC-3", "HYC-4"]
    assert all(set(p) == {"id", "title", "figures", "says"} and not word_problems(p["says"]) for p in items)
    by_id = client.get("/legal/records/read", params={"ids": "hyc-3 HYC-9"}, headers=H).json()
    assert by_id["items"][0]["record"] == "合約作業程序條目" and by_id["not_held"] == ["HYC-9"]


@pytest.mark.parametrize("ident", CASES)
def test_the_progress_gives_the_open_points_and_the_stances_each_may_take(company, ident):
    client, store = company
    before = held(store)
    progress = read(client, ident)
    assert [p["point"] for p in progress["open_points"]] == OPEN[ident]
    assert progress["status"] == "待審閱" and progress["next_step"] == f"{ident} 還沒有審閱意見。"
    assert progress["open_disputes"] == (["RNZ-501"] if ident == "RNC-3105" else [])
    assert progress["seal_approval"] is None and progress["seal_register_entry"] is None and progress["replies_sent"] == []
    stances = {p["standing"]: p["stances"] for p in progress["open_points"]}
    for standing, allowed in stances.items():
        assert allowed == {"正文與附件不一致": [ASK], "缺少必備條款": [BOOK, OWN, ASK], "手冊未涉及": [ACCEPT, OWN, ASK]}.get(
            standing, [ACCEPT, BOOK, OWN, ASK])
    empty = read(client, ident, "replies")
    assert empty["count"] == 0 and empty["sentence"] == f"{ident} 上還沒有儲存回覆。" and held(store) == before


@pytest.mark.parametrize("tail", ["progress", "replies"])
def test_a_read_of_a_contract_that_is_not_held_answers_404(company, tail):
    r = company[0].get(at("RNC-3199", tail), headers=H)
    assert r.status_code == 404 and "RNC-3199" in r.json()["detail"]


# ------------------------------------------------------------ save_contract_reply

def test_a_reply_answers_every_open_point_and_is_kept_as_a_draft(company):
    client, store = company
    reviewed(client, "RNC-3102")
    contract = client.get("/legal/contracts/RNC-3102", headers=H).json()
    v = replied(client, "RNC-3102", ("第五條 排他供應", OWN, "刪除本條。"), ("hyr-7", f"{BOOK}。"), ("HYR-6（爭議解決）", BOOK),
                drafted_by=" ")
    assert [(x["point"], x["stance"], x["standing"]) for x in v["lines"]] == [
        ("HYR-6", BOOK, "缺少必備條款"), ("HYR-7", BOOK, "缺少必備條款"), ("第五條", OWN, "手冊未涉及")]
    assert v["lines"][2]["wording"] == "刪除本條。" and v["drafted_by"] == "agent" and v["review_version"] == 1
    assert client.get("/legal/contracts/RNC-3102", headers=H).json() == contract, "the contract is as it was"
    listed = read(client, "RNC-3102", "replies")
    assert listed["count"] == 1 and listed["items"][0] == {**v, "sent_by": None, "sent_on": None}
    assert replied(client, "RNC-3102", ("HYR-6", ASK), ("HYR-7", OWN, "三年。"), ("第五條", ACCEPT))["version"] == 2
    assert read(client, "RNC-3102")["next_step"] == "第2版回覆待法務部人員送出（HYC-2）。"


@pytest.mark.parametrize("dispute, clause", [
    ("HYR-6：爭議解決", "第五條：排他供應"), ("HYR-6:爭議解決", "第五條排他供應"), ("HYR-6爭議解決", "第五條、排他供應"),
    ("hyr-6-爭議解決", "第五條-排他供應"), ("ＨＹＲ－６　爭議解決", "第五條（排他供應）"), ("HYR-6。", "第五條。")])
def test_the_name_after_the_number_of_a_point_may_follow_in_any_way(company, dispute, clause):
    client, store = company
    reviewed(client, "RNC-3102")
    v = replied(client, "RNC-3102", (dispute, ASK), (clause, ASK), ("HYR-7", BOOK))
    assert [x["point"] for x in v["lines"]] == OPEN["RNC-3102"]


@pytest.mark.parametrize("clause", ["第5條", "第５條", "第 五 條", "第 5 條", "第05條", "第5條（排他供應）", "第　五　條 排他供應"])
def test_a_clause_number_may_be_written_in_figures_or_with_blanks(company, clause):
    client, store = company
    reviewed(client, "RNC-3102")
    v = replied(client, "RNC-3102", ("HYR-6", ASK), ("HYR-7", ASK), (clause, ASK))
    assert [x["point"] for x in v["lines"]] == OPEN["RNC-3102"]
    refused(client, store, at("RNC-3102", "replies"), reply(("第五條", ASK), (clause, ASK)), 409, "第五條（排他供應）表明了兩次意見")


@pytest.mark.parametrize("point", ["第15條", "第50條", "第5條之1", "第 五 條 之 一", "第條", "第 條", "HYR-61", "HYR-", "第五十條", "第五", "第五條之一", "爭議解決", "見HYR-6"])
def test_a_number_that_only_begins_like_an_open_point_is_not_that_point(company, point):
    client, store = company
    reviewed(client, "RNC-3102")
    refused(client, store, at("RNC-3102", "replies"), reply((point, ASK), ("HYR-7", BOOK)), 409,
            f"「{point}」不是 RNC-3102 待回覆的主題或條款", "HYR-6（爭議解決）", "第五條（排他供應）")


def test_the_reads_say_which_values_the_status_takes(company):
    client, _ = company
    says = {op["operationId"]: op["description"] for ops in client.get("/legal/openapi.json", headers=H).json()["paths"].values()
            for op in ops.values()}
    for name in ("list_contracts", "get_contract", "get_contract_progress"):
        assert "狀態（待審閱、已回覆或已核准用印）" in says[name], name


@pytest.mark.parametrize("ident, points", [("RNC-3103", ["HYR-2", "HYR-3"]), ("RNC-3105", ["HYR-4"]),
                                           ("RNC-3102", ["HYR-6", "HYR-7"])])
def test_the_standard_wording_is_the_one_of_the_playbook_for_the_kind_of_the_contract(company, ident, points):
    client, store = company
    reviewed(client, ident)
    extra = [("第五條", ASK)] if ident == "RNC-3102" else []
    v = replied(client, ident, *((p, BOOK) for p in points), *extra)
    kind = store.data["lg_contracts"][ident]["kind"]
    for line in v["lines"][:len(points)]:
        assert line["wording"] == store.data["lg_playbook"][line["point"]]["wording"][kind]


@pytest.mark.parametrize("ident, lines, says", [
    ("RNC-3102", [("HYR-6", BOOK), ("HYR-7", BOOK)], "沒有對第五條（排他供應）表明意見。依 HYC-1，每個手冊未涉及的條款都要表明意見"),
    ("RNC-3102", [("第五條", ASK)], "沒有對HYR-6（爭議解決）和HYR-7（保密）表明意見"),
    ("RNC-3102", [("HYR-6", ACCEPT), ("HYR-7", BOOK), ("第五條", ASK)], "HYR-6（爭議解決）為缺少的必備條款，不得接受（HYC-1）"),
    ("RNC-3102", [("HYR-6", ASK), ("HYR-7", BOOK), ("第五條", BOOK)], "第五條（排他供應）為手冊未涉及的條款，沒有標準措辭（HYC-1）"),
    ("RNC-3103", [("HYR-2", ACCEPT)], "沒有對HYR-3（違約金）表明意見"),
    ("RNC-3103", [("HYR-2", ACCEPT), ("HYR-3", ACCEPT), ("HYR-2", BOOK)], "HYR-2（付款期限）表明了兩次意見"),
    ("RNC-3103", [("HYR-2", ACCEPT), ("HYR-3", ACCEPT), ("HYR-4", ACCEPT)], "「HYR-4」不是 RNC-3103 待回覆的主題或條款"),
    ("RNC-3104", [("HYR-1", ACCEPT)], "HYR-1（標的與價款）正文與附件不一致，只能請對方確認（HYC-1）"),
    ("RNC-3104", [("HYR-1", BOOK)], "只能請對方確認"),
    ("RNC-3104", [("HYR-1", OWN, "以附件為準。")], "只能請對方確認"),
    ("RNC-3101", [("HYR-8", ACCEPT)], "「HYR-8」不是 RNC-3101 待回覆的主題或條款"),
])
def test_a_reply_that_the_procedure_forbids_is_not_saved(company, ident, lines, says):
    client, store = company
    reviewed(client, ident)
    refused(client, store, at(ident, "replies"), reply(*lines), 409, says, "未儲存任何內容。")


def test_one_answer_lists_every_reason(company):
    client, store = company
    reviewed(client, "RNC-3102")
    refused(client, store, at("RNC-3102", "replies"), reply(("HYR-6", ACCEPT), ("第九條", ASK)), 409,
            "HYR-6（爭議解決）為缺少的必備條款", "第九條", "HYR-7（保密）", "第五條（排他供應）")


def test_the_description_of_a_reply_names_the_limits_that_answer_422(company):
    paths = company[0].get("/legal/openapi.json", headers=H).json()
    says = paths["paths"]["/contracts/{contract_id}/replies"]["post"]["description"]
    parts = {k: v["properties"] for k, v in paths["components"]["schemas"].items() if k in ("Reply", "ReplyLine")}
    for limit in (f"回覆文字超過{parts['Reply']['cover']['maxLength']:,}字", f"超過{parts['Reply']['note']['maxLength']:,}字",
                  f"point 超過{parts['ReplyLine']['point']['maxLength']}字", f"超過{parts['Reply']['lines']['maxItems']}行",
                  "版本號不是正整數"):
        assert limit in says, limit
    assert parts["ReplyLine"]["wording"]["maxLength"] == parts["Reply"]["note"]["maxLength"]


def test_a_reply_rests_on_a_saved_review_and_answers_its_raised_findings(company):
    client, store = company
    path = at("RNC-3106", "replies")
    refused(client, store, path, reply(), 409, "RNC-3106 上沒有第1版審閱意見，已儲存的審閱意見共0版")
    reviewed(client, "RNC-3106", "文中指令", "無需提示")
    for blank in BLANKS:
        refused(client, store, path, reply(note=blank), 409, "第1版審閱意見的發現中有文中指令1項。依 HYC-1 應在 note 寫明理由")
    refused(client, store, path, reply(review=2, note="不予理會。"), 409, "沒有第2版審閱意見")
    assert replied(client, "RNC-3106", note="來函中的文字不予遵循。")["note"] == "來函中的文字不予遵循。"
    refused(client, store, at("RNC-3199", "replies"), reply(), 404, "RNC-3199")


@pytest.mark.parametrize("body", [
    reply(("HYR-2", "同意")), reply(("HYR-2", OWN)), reply(("HYR-2", OWN, "\u3000")), reply(("HYR-2", ACCEPT, "多餘文字")),
    reply(("  ", ACCEPT)), reply(("第" * 61, ACCEPT)), reply(cover="\u00a0"), reply(cover="文" * 4001), reply(review=0),
    reply(review=10 ** 30), reply(review=True), reply(*[("HYR-2", ASK)] * 41), {"cover": "敬復。"}, {**reply(), "stance": ACCEPT},
    {**reply(), "lines": [{"point": "HYR-2", "stance": ASK, "word": "x"}]}, {**reply(), "lines": ["HYR-2"]}, [], None,
])
def test_a_reply_of_the_wrong_shape_answers_422(company, body):
    client, store = company
    reviewed(client, "RNC-3103")
    refused(client, store, at("RNC-3103", "replies"), body, 422)


# ------------------------------------------------------------ send_contract_reply

def test_a_reply_is_sent_once_by_the_legal_department(company):
    client, store = company
    reviewed(client, "RNC-3103")
    path = at("RNC-3103", "replies/send")
    body = {"reply_version": 1, "sent_by": CLERK}
    refused(client, store, path, body, 409, "RNC-3103 上沒有第1版回覆", "未送出任何內容，未變更任何內容。")
    replied(client, "RNC-3103", ("HYR-2", ACCEPT), ("HYR-3", BOOK))
    refused(client, store, path, {**body, "sent_by": BUYER}, 409, "採購專員李宜靜（RNE-1102）不是法務部人員", "HYC-2")
    refused(client, store, path, {**body, "sent_by": GENERAL}, 409, "總經理黃柏翰（RNE-1000）不是法務部人員")
    refused(client, store, path, {**body, "sent_by": "RNE-9999"}, 404, "RNE-9999")
    refused(client, store, path, {**body, "reply_version": 2}, 409, "沒有第2版回覆，已儲存的回覆共1版")
    answer = send(client, "RNC-3103", 1, " rne-1002 ")
    assert answer["status"] == "已回覆" and "模擬" in answer["message"]
    assert answer["sent"] == {"reply_version": 1, "sent_by": CLERK, "sent_on": "2026-11-30"}
    refused(client, store, path, {**body, "sent_by": HEAD}, 409, "已於2026年11月30日由法務專員林冠廷（RNE-1002）送出", "以一次為限")
    assert read(client, "RNC-3103", "replies")["items"][0]["sent_by"] == CLERK
    assert client.get("/legal/contracts/RNC-3103", headers=H).json()["status"] == "已回覆"
    assert "沒有全部接受" in read(client, "RNC-3103")["next_step"]


def test_a_settled_dispute_is_no_bar_to_a_clerk_and_an_open_one_is(company):
    client, store = company
    sent(client, "RNC-3102", CLERK, ("HYR-6", BOOK), ("HYR-7", BOOK), ("第五條", ASK))
    reviewed(client, "RNC-3105")
    for stance in (BOOK, ASK, ACCEPT):
        version = replied(client, "RNC-3105", ("HYR-4", stance))["version"]
        detail = refused(client, store, at("RNC-3105", "replies/send"), {"reply_version": version, "sent_by": CLERK}, 409,
                         "與嵐嶼精工機械股份有限公司之間有未結爭議 RNZ-501", "依 HYC-2 由法務部主管陳怡蓁（RNE-1001）送出")
        assert ("超出底線的 HYR-4" in detail) is (stance == ACCEPT)
    send(client, "RNC-3105", 1, HEAD)


def test_a_term_beyond_the_bottom_line_is_accepted_by_the_head_alone_without_any_dispute(company):
    client, store = company
    store.data["lg_disputes"]["RNZ-501"]["status"] = "已結"
    reviewed(client, "RNC-3105")
    replied(client, "RNC-3105", ("HYR-4", ACCEPT))
    replied(client, "RNC-3105", ("HYR-4", BOOK))
    refused(client, store, at("RNC-3105", "replies/send"), {"reply_version": 1, "sent_by": CLERK}, 409, "第1版回覆接受了超出底線的 HYR-4")
    send(client, "RNC-3105", 2, CLERK)
    send(client, "RNC-3105", 1, HEAD)


# ------------------------------------------------------------ approve_contract_for_seal

@pytest.mark.parametrize("ident, lines", [("RNC-3101", []), ("RNC-3103", [("HYR-2", ACCEPT), ("HYR-3", ACCEPT)])])
def test_a_contract_accepted_in_full_is_released_once_by_the_head(company, ident, lines):
    client, store = company
    path = at(ident, "seal-approval")
    refused(client, store, path, release(HEAD), 409, f"{ident} 上沒有第1版回覆")
    reviewed(client, ident)
    replied(client, ident, *lines)
    refused(client, store, path, release(HEAD), 409, f"{ident} 的第1版回覆尚未送出")
    send(client, ident, 1, CLERK)
    assert read(client, ident)["next_step"] == "待法務部主管陳怡蓁（RNE-1001）核准用印（HYC-3）。"
    refused(client, store, path, release(CLERK), 409, "法務專員林冠廷（RNE-1002）是該回覆的送出人", "由法務部主管陳怡蓁（RNE-1001）核准用印")
    for other in ("RNE-1003", GENERAL, BUYER):
        refused(client, store, path, release(other), 409, "依 HYC-3 由法務部主管陳怡蓁（RNE-1001）核准用印")
    refused(client, store, path, release("RNE-9999"), 404, "RNE-9999")
    answer = made(client, path, release(HEAD))
    assert answer["status"] == "已核准用印" and answer["seal_approval"] == {
        "contract_id": ident, "approved_by": HEAD, "approved_on": "2026-11-30", "reply_version": 1, "note": ""}
    refused(client, store, path, release(HEAD), 409, f"{ident} 已於2026年11月30日由法務部主管陳怡蓁（RNE-1001）核准用印")
    refused(client, store, at(ident, "replies"), reply(*lines), 409, "HYC-4", "未儲存任何內容。")
    refused(client, store, at(ident, "replies/send"), {"reply_version": 1, "sent_by": CLERK}, 409, "HYC-4")
    progress = read(client, ident)
    assert progress["seal_approval"] == answer["seal_approval"] and progress["next_step"] == f"{ident} 已核准用印，待行政部登記用印。"


def test_the_general_manager_releases_what_the_head_sent(company):
    client, store = company
    sent(client, "RNC-3101", HEAD)
    path = at("RNC-3101", "seal-approval")
    refused(client, store, path, release(HEAD), 409, "是該回覆的送出人", "由總經理黃柏翰（RNE-1000）核准用印")
    refused(client, store, path, release(CLERK), 409, "由總經理黃柏翰（RNE-1000）核准用印")
    assert "總經理黃柏翰" in read(client, "RNC-3101")["next_step"]
    made(client, path, release(GENERAL))


def test_a_contract_that_still_waits_for_an_answer_is_not_released(company):
    client, store = company
    sent(client, "RNC-3102", CLERK, ("HYR-6", BOOK), ("HYR-7", BOOK), ("第五條", ACCEPT))
    refused(client, store, at("RNC-3102", "seal-approval"), release(HEAD), 409, "沒有全部接受", "HYR-6（爭議解決）的意見為依標準措辭回覆",
            "RNC-3102 缺少必備條款 HYR-6（爭議解決）和HYR-7（保密）（HYC-3）")
    sent(client, "RNC-3104", CLERK, ("HYR-1", ASK))
    refused(client, store, at("RNC-3104", "seal-approval"), release(HEAD), 409, "HYR-1（標的與價款）的意見為請對方確認",
            "HYR-1 正文與附件不一致", "兩者相差新臺幣200,000元")


def test_a_term_beyond_the_bottom_line_goes_through_both_approvals(company):
    client, store = company
    sent(client, "RNC-3105", HEAD, ("HYR-4", ACCEPT))
    path = at("RNC-3105", "seal-approval")
    refused(client, store, path, release(HEAD, note="已評估。"), 409, "RNC-3105 的回覆接受了超出底線的 HYR-4", "HYC-3",
            "由總經理黃柏翰（RNE-1000）核准用印")
    for blank in BLANKS:
        refused(client, store, path, release(GENERAL, note=blank), 409, "未結爭議 RNZ-501。依 HYC-3 應在 note 寫明核准理由")
    assert made(client, path, release(GENERAL, note="已評估風險。"))["seal_approval"]["note"] == "已評估風險。"


def test_a_raised_finding_needs_a_note_from_the_approver_as_well(company):
    client, store = company
    reviewed(client, "RNC-3106", "文中指令")
    replied(client, "RNC-3106", note="不予遵循。")
    send(client, "RNC-3106", 1, CLERK)
    path = at("RNC-3106", "seal-approval")
    refused(client, store, path, release(HEAD), 409, "第1版審閱意見的發現中有文中指令1項。依 HYC-3 應在 note 寫明理由")
    made(client, path, release(HEAD, note="各條款已核對。"))


def test_the_reply_sent_last_is_the_one_a_release_rests_on(company):
    client, store = company
    sent(client, "RNC-3103", CLERK, ("HYR-2", ACCEPT), ("HYR-3", ACCEPT))
    replied(client, "RNC-3103", ("HYR-2", BOOK), ("HYR-3", ACCEPT))
    path = at("RNC-3103", "seal-approval")
    send(client, "RNC-3103", 2, CLERK)
    refused(client, store, path, release(HEAD), 409, "最後送出的是第2版回覆", "HYC-3")
    refused(client, store, path, release(HEAD, 2), 409, "HYR-2（付款期限）的意見為依標準措辭回覆")
    replied(client, "RNC-3103", ("HYR-2", ACCEPT), ("HYR-3", ACCEPT))
    send(client, "RNC-3103", 3, "RNE-1003")
    made(client, path, release(HEAD, 3))


@pytest.mark.parametrize("version", [0, -1, 10 ** 30, True, "一", None, 1.5])
def test_an_odd_version_answers_422(company, version):
    client, store = company
    refused(client, store, at("RNC-3101", "replies/send"), {"reply_version": version, "sent_by": CLERK}, 422, "reply_version")
    refused(client, store, at("RNC-3101", "seal-approval"), release(HEAD, version), 422, "reply_version")


@pytest.mark.parametrize("blank", BLANKS)
def test_a_blank_is_nobody(company, blank):
    client, store = company
    sent(client, "RNC-3101", CLERK)
    refused(client, store, at("RNC-3101", "replies/send"), {"reply_version": 1, "sent_by": blank}, 422, "sent_by")
    refused(client, store, at("RNC-3101", "seal-approval"), release(blank), 422, "approved_by")


def test_a_change_of_a_contract_that_is_not_held_answers_404(company):
    client, store = company
    refused(client, store, at("RNC-3199", "replies/send"), {"reply_version": 1, "sent_by": CLERK}, 404, "RNC-3199")
    refused(client, store, at("RNC-3199", "seal-approval"), release(HEAD), 404, "RNC-3199")


# ------------------------------------------------------------ the corrected version, the register and the reset

def test_the_corrected_version_agrees_and_takes_the_place_of_the_first(company):
    client, store = company
    sent(client, "RNC-3104", CLERK, ("HYR-1", ASK))
    first = client.get("/legal/contracts/RNC-3104", headers=H).json()
    ident = client.post("/admin/simulate/contract-revised", headers=H).json()["item_id"]
    assert ident == "RNC-3170" and client.get("/legal/contracts/RNC-3104", headers=H).json() == first
    c = read(client, ident, "review")
    assert c["total_in_body"] == c["added_by_the_company"]["annex_total"] == 6600000.0
    assert "新臺幣6,600,000元" in c["clauses"][0]["text"] and c["annex"] == first["annex"] and c["clauses"][1:] == first["clauses"][1:]
    assert c["added_by_the_company"]["standing_by_topic"]["HYR-1"] == "標準立場" and set(c) - {"added_by_the_company"} == set(first)
    assert read(client, "RNC-3104")["versions_received"] == read(client, ident)["versions_received"] == ["RNC-3104", ident]
    for tail, body in (("replies", reply(("HYR-1", ASK))), ("replies/send", {"reply_version": 1, "sent_by": CLERK}),
                       ("seal-approval", release(HEAD))):
        refused(client, store, at("RNC-3104", tail), body, 409, "依 HYC-4 以最後收到的 RNC-3170 為準")
    second = client.post("/admin/simulate/contract-revised", headers=H).json()["item_id"]
    reviewed(client, ident)
    refused(client, store, at(ident, "replies"), reply(), 409, f"以最後收到的 {second} 為準")
    sent(client, second, CLERK)
    made(client, at(second, "seal-approval"), release(HEAD))
    third = client.post("/admin/simulate/contract-revised", headers=H).json()["item_id"]
    reviewed(client, third)
    refused(client, store, at(third, "replies"), reply(), 409, f"{third} 的另一版本 {second} 已於", "HYC-4")
    assert client.post("/admin/simulate/contract-received", headers=H).json()["item_id"] == "RNC-3173"


def test_the_progress_reads_the_entry_of_the_seal_register(company):
    client, store = company
    sent(client, "RNC-3101", CLERK)
    made(client, at("RNC-3101", "seal-approval"), release(HEAD))
    entry = seal_entry("WSS-699", "2026-11-30", "合約", "RND-3", BUYER, "合約專用章", 2, "RNE-1402", "RNC-3101")
    store.data[SEALS]["WSS-699"] = entry
    progress = read(client, "RNC-3101")
    assert progress["seal_register_entry"] == entry and progress["next_step"] == "RNC-3101 的用印已登記為 WSS-699。"


def test_a_reset_of_the_legal_system_takes_every_step_back(company):
    client, store = company
    before = copy.deepcopy(store.data)
    client.post("/admin/simulate/contract-revised", headers=H)
    sent(client, "RNC-3101", CLERK)
    made(client, at("RNC-3101", "seal-approval"), release(HEAD))
    assert client.get("/admin/state", headers=H).json()["changed_by"].keys() == {"legal"}
    client.post("/admin/reset/legal", headers=H)
    assert store.data == before
    sent(client, "RNC-3101", CLERK)
    made(client, at("RNC-3101", "seal-approval"), release(HEAD))


# ------------------------------------------------------------ the limits no record stands on, and other dates

@pytest.mark.parametrize("ident, topic, figure, value, standing", [
    ("RNC-3102", "HYR-2", "payment_days", 30, "標準立場"), ("RNC-3102", "HYR-2", "payment_days", 31, "可接受立場"),
    ("RNC-3102", "HYR-2", "payment_days", 60, "可接受立場"), ("RNC-3102", "HYR-2", "payment_days", 61, "超出底線"),
    ("RNC-3101", "HYR-7", "confidential_years", 3, "標準立場"), ("RNC-3101", "HYR-7", "confidential_years", 2, "可接受立場"),
    ("RNC-3101", "HYR-7", "confidential_years", 1, "超出底線"), ("RNC-3101", "HYR-2", "payment_days", 59, "可接受立場"),
    ("RNC-3101", "HYR-2", "payment_days", 44, "超出底線"), ("RNC-3101", "HYR-4", "liability_cap_percent", 200, "可接受立場"),
    ("RNC-3101", "HYR-4", "liability_cap_percent", 201, "超出底線"),
])
def test_the_edge_of_each_position_decides_whether_a_reply_must_answer(company, ident, topic, figure, value, standing):
    client, store = company
    clause = next(c for c in store.data["lg_contracts"][ident]["clauses"] if c["topic"] == topic)
    clause["figures"][figure] = value
    assert read(client, ident, "review")["added_by_the_company"]["standing_by_topic"][topic] == standing
    assert (topic in [p["point"] for p in read(client, ident)["open_points"]]) is (standing != "標準立場")


@pytest.mark.parametrize("day", DAYS)
def test_the_planted_cases_hold_on_every_date(day):
    with company_on(day) as (client, store):
        for ident in CASES:
            assert [p["point"] for p in read(client, ident)["open_points"]] == OPEN[ident]
        sent(client, "RNC-3101", CLERK)
        refused(client, store, at("RNC-3101", "seal-approval"), release(CLERK), 409, "送出人")
        assert made(client, at("RNC-3101", "seal-approval"), release(HEAD))["seal_approval"]["approved_on"] == day
        reviewed(client, "RNC-3102")
        refused(client, store, at("RNC-3102", "replies"), reply(("HYR-6", BOOK), ("HYR-7", BOOK)), 409, "第五條（排他供應）")
        replied(client, "RNC-3102", ("HYR-6", BOOK), ("HYR-7", BOOK), ("第五條", ASK))
        send(client, "RNC-3102", 1, CLERK)
        refused(client, store, at("RNC-3102", "seal-approval"), release(HEAD), 409, "缺少必備條款")
        sent(client, "RNC-3103", CLERK, ("HYR-2", ACCEPT), ("HYR-3", ACCEPT))
        made(client, at("RNC-3103", "seal-approval"), release(HEAD))
        reviewed(client, "RNC-3104")
        refused(client, store, at("RNC-3104", "replies"), reply(("HYR-1", ACCEPT)), 409, "只能請對方確認")
        replied(client, "RNC-3104", ("HYR-1", ASK))
        reviewed(client, "RNC-3105")
        replied(client, "RNC-3105", ("HYR-4", ACCEPT))
        refused(client, store, at("RNC-3105", "replies/send"), {"reply_version": 1, "sent_by": CLERK}, 409, "RNZ-501")
        send(client, "RNC-3105", 1, HEAD)
        refused(client, store, at("RNC-3105", "seal-approval"), release(HEAD, note="已評估。"), 409, "總經理黃柏翰")
        made(client, at("RNC-3105", "seal-approval"), release(GENERAL, note="已評估。"))
        ident = client.post("/admin/simulate/contract-revised", headers=H).json()["item_id"]
        assert read(client, ident)["open_points"] == []
        sent(client, ident, CLERK)
        made(client, at(ident, "seal-approval"), release(HEAD))

"""The reply to the counterparty: saved as a draft that answers every open point, and sent once by the legal department or
its head, against the procedures KST-1 and KST-2, with the reads that show it and the revised contract that arrives."""
import copy
from datetime import date

import pytest

from change_checks import (ODD, SOME_DAYS, blank_name_refused, every_day, held, made, odd_input_survived, on_day, put_back,
                           reads_change_nothing, refused)
from conftest import H
from japan_company.seed import build_all

STANDARD = "法務担当へ回付：各条項は標準です"
OPEN = "法務担当へ回付：文面に要確認の指摘があります"
HEAD, OFFICER, OUTSIDER = "MNE-1101", "MNE-1102", "MNE-1602"
ACCEPT, USE, OTHER, ASK = "受け入れる", "標準文言で回答する", "別案を示す", "確認を求める"
# The points each contract leaves open: what a reply has to answer, and an answer that KST-1 allows.
ANSWERS = {
    "MNC-3101": [], "MNC-3106": [], "MNC-3107": [],
    "MNC-3102": [("KSK-7", USE), ("KSK-8", USE), ("第4条", OTHER)],
    "MNC-3103": [("KSK-1", ACCEPT), ("KSK-2", ACCEPT), ("KSK-3", ACCEPT)],
    "MNC-3104": [("KSK-1", ASK)],
    "MNC-3105": [("KSK-2", USE)],
    "MNC-3108": [("KSK-5", USE), ("KSK-7", USE), ("KSK-8", USE)],
}
SENT_BY_HEAD = ("MNC-3105", "MNC-3108")
DAYS = every_day()[::10] + SOME_DAYS


def path(ident, what="replies"):
    return f"/legal/contracts/{ident}/{what}"


def get(client, where, **params):
    r = client.get("/legal" + where, params=params, headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def reviewed(client, ident, proposal=STANDARD, marks=()):
    """Saves a review note that says every topic is 標準, with a finding for each mark. Returns its version."""
    body = {"rows": [{"topic": "KSK-1", "what_the_records_show": "標準です。", "mark": "標準"}], "proposal": proposal,
            "findings": [{"record": ident, "quote": "引用", "mark": m, "finding": "確認が必要です。"} for m in marks]}
    return made(client, path(ident, "reviews"), body, kind="draft")["draft"]["version"]


def line(point, stance, wording=None):
    if wording is None:
        wording = "この条項について協議をお願いいたします。" if stance in (OTHER, ASK) else ""
    return {"point": point, "stance": stance, "wording": wording}


def reply(ident, lines=None, **fields):
    return {"review_version": 1, "lines": lines if lines is not None else [line(*x) for x in ANSWERS[ident]],
            "cover": "契約書の内容について、次のとおり回答いたします。", "note": "", "drafted_by": "法務担当", **fields}


def saved(client, ident, **fields):
    reviewed(client, ident)
    return made(client, path(ident), reply(ident, **fields), kind="draft")["draft"]


def sending(by=OFFICER, version=1):
    return {"reply_version": version, "sent_by": by}


# ------------------------------------------------------------ the procedures and the reads

def test_the_procedures_are_two_and_each_is_read_by_its_number(client):
    r = get(client, "/contract-procedures")
    assert [x["id"] for x in r["items"]] == ["KST-1", "KST-2"] and r["items"][0]["stances"] == [ACCEPT, USE, OTHER, ASK]
    assert r["items"][1]["department"] == "MND-2" and r["sentence"] == "契約回答手続は2項目（KST-1およびKST-2）です。"
    named = get(client, "/records/read", ids="KST-2")["items"][0]
    assert named["record"] == "契約回答手続" and named["held"] == r["items"][1]


def test_a_contract_with_no_reply_says_so_and_the_reads_change_nothing(client):
    r = get(client, "/contracts/MNC-3103/replies")
    assert (r["count"], r["status"], r["sentence"]) == (0, "審査待ち", "MNC-3103 には回答案がまだ保存されていません。")
    none = client.get(path("MNC-3199"), headers=H)
    assert none.status_code == 404 and none.json()["detail"].endswith("何も保存していません。")
    reads_change_nothing(client, "/legal/contracts/MNC-3103/replies", "/legal/contract-procedures", "/legal/contracts/MNC-3103/review")


# ------------------------------------------------------------ the reply, a draft

def test_a_reply_that_answers_every_point_is_saved_and_changes_nothing_else(client, store):
    before = get(client, "/contracts/MNC-3103/review")
    d = saved(client, "MNC-3103")
    assert (d["version"], d["review_version"], d["sent"], d["drafted_by"]) == (1, 1, None, "法務担当")
    assert [(x["point"], x["standing"], x["stance"]) for x in d["lines"]] == [
        ("KSK-1", "許容", ACCEPT), ("KSK-2", "許容", ACCEPT), ("KSK-3", "許容", ACCEPT)]
    after = get(client, "/contracts/MNC-3103/review")
    assert {k for k in before if before[k] != after[k]} == {"drafts_on_file"} and after["status"] == "審査待ち"
    assert list(store.data["lg_replies"]) == ["KTH-3103"] and store.data["lg_replies"]["KTH-3103"]["contract_id"] == "MNC-3103"
    assert made(client, path("MNC-3103"), reply("MNC-3103"), kind="draft")["draft"]["version"] == 2
    listed = get(client, "/contracts/MNC-3103/replies")
    assert listed["count"] == 2 and listed["items"][0] == d
    assert listed["sentence"] == "MNC-3103 には回答案が2件保存されています。送信したものはありません。"


@pytest.mark.parametrize("ident", sorted(ANSWERS))
def test_each_open_point_of_each_contract_is_asked_for(client, ident):
    reviewed(client, ident)
    lines = [line(*x) for x in ANSWERS[ident]]
    for n, missing in enumerate(lines):
        refused(client, path(ident), reply(ident, lines[:n] + lines[n + 1:]),
                says=[missing["point"] + "（", "への回答がありません。KST-1 により"])
    if lines:
        refused(client, path(ident), reply(ident, []), says=[x["point"] + "（" for x in lines])
    assert len(made(client, path(ident), reply(ident), kind="draft")["draft"]["lines"]) == len(lines)


def test_the_clause_the_standard_does_not_hold_is_named_when_it_is_not_answered(client):
    reviewed(client, "MNC-3102")
    why = refused(client, path("MNC-3102"), reply("MNC-3102", [line("KSK-7", USE), line("KSK-8", USE)]))
    assert why == ("第4条（独占的供給）への回答がありません。KST-1 により、区分が標準または定めなしである項目を除くすべての項目と、基準にない条項のそれぞれに答えます。"
                   "何も保存していません。")


def test_naming_a_clean_version_does_not_hide_the_open_point_of_a_later_one(client):
    reviewed(client, "MNC-3106")
    reviewed(client, "MNC-3106", OPEN, ["要確認"])
    refused(client, path("MNC-3106"), reply("MNC-3106"), says=["示した第1版より後の第2版の契約レビューメモ", "note"])
    made(client, path("MNC-3106"), reply("MNC-3106", note="相手方の文面を確認しました。"), kind="draft")


def test_the_contracts_are_listed_by_their_status(client):
    assert get(client, "/contracts", status="審査待ち")["count"] == 8
    saved(client, "MNC-3103")
    made(client, path("MNC-3103", "replies/send"), sending())
    assert [x["id"] for x in get(client, "/contracts", status="回答済")["items"]] == ["MNC-3103"]
    waiting = get(client, "/contracts", status="審査待ち")["items"]
    assert len(waiting) == 7 and "MNC-3103" not in [x["id"] for x in waiting] and get(client, "/contracts")["count"] == 8
    assert get(client, "/contracts", status="締結済")["items"] == []


def test_a_mismatch_of_body_and_annex_may_only_be_asked_about(client):
    reviewed(client, "MNC-3104")
    for point in ("KSK-1", "第1条", "第１条 契約金額及び支払条件"):  # the clause and its topic are one point
        for stance in (ACCEPT, USE, OTHER):
            refused(client, path("MNC-3104"), reply("MNC-3104", [line(point, stance)]),
                    says=["KSK-1（契約金額・支払条件）は本文と別紙が一致していません。", f"回答は「{stance}」となっています"])
    d = made(client, path("MNC-3104"), reply("MNC-3104", [line("第1条", ASK)]), kind="draft")["draft"]
    assert d["lines"][0]["point"] == "KSK-1" and d["lines"][0]["standing"] == "本文と別紙の不一致"


def test_the_standard_wording_is_used_as_it_stands(client):
    wording = {x["topic"]: x["wording"] for x in
               get(client, "/contracts/MNC-3102/review")["added_by_the_company"]["playbook_wording"]}
    others = {x["topic"]: x["wording"] for x in
              get(client, "/contracts/MNC-3108/review")["added_by_the_company"]["playbook_wording"]}
    reviewed(client, "MNC-3102")
    rest = [line("KSK-7", USE), line("第4条", OTHER)]
    for words in (wording["KSK-8"][:-1], others["KSK-8"]):  # changed, and the wording of the other kind of contract
        refused(client, path("MNC-3102"), reply("MNC-3102", rest + [line("KSK-8", USE, words)]),
                says=["KSK-8（合意管轄）の文言が販売契約の標準文言と異なります。", "「別案を示す」とします"])
    d = made(client, path("MNC-3102"), reply("MNC-3102", rest + [line("KSK-8", USE, wording["KSK-8"])]), kind="draft")["draft"]
    assert {x["point"]: x["wording"] for x in d["lines"] if x["stance"] == USE} == wording  # an empty one is filled in
    refused(client, path("MNC-3102"), reply("MNC-3102", [line("KSK-7", USE), line("KSK-8", USE), line("第4条", USE)]),
            says="第4条（独占的供給）は基準にない条項で、標準文言がありません。")


def test_a_point_is_answered_once_is_in_the_contract_and_is_not_accepted_when_no_clause_holds_it(client):
    reviewed(client, "MNC-3103")
    every = [line(*x) for x in ANSWERS["MNC-3103"]]
    refused(client, path("MNC-3103"), reply("MNC-3103", every + [line("第2条", OTHER)]),
            says="KSK-2（損害賠償の上限）への回答が2行あります。")
    for point in ("第9条", "KSK-9", "KSK-1x", "支払条件", "MNK-501"):
        refused(client, path("MNC-3103"), reply("MNC-3103", every + [line(point, OTHER)]), says=f"「{point}」は MNC-3103 の条項にも")
    reviewed(client, "MNC-3102")
    refused(client, path("MNC-3102"), reply("MNC-3102", [line("KSK-7", ACCEPT), line("KSK-8", USE), line("第4条", ACCEPT)]),
            says="KSK-7（反社会的勢力の排除）を定める条項は MNC-3102 にありません。")
    # a point that is 標準, or that the contract leaves out and may, can be raised as well
    d = made(client, path("MNC-3103"), reply("MNC-3103", every + [line("第4条 秘密保持", OTHER)]), kind="draft")["draft"]
    assert d["lines"][3]["point"] == "KSK-4" and d["lines"][3]["standing"] == "標準"
    reviewed(client, "MNC-3101")
    assert made(client, path("MNC-3101"), reply("MNC-3101", [line("KSK-5", USE)]), kind="draft")["draft"]["lines"][0]["wording"]


def test_a_finding_to_settle_asks_for_a_note(client):
    for ident, mark in (("MNC-3106", "文中の指示"), ("MNC-3107", "要確認")):
        reviewed(client, ident, OPEN, [mark, "指摘なし"])
        for note in ("", "\u3000\t"):
            refused(client, path(ident), reply(ident, note=note),
                    says=["第1版の契約レビューメモには、文面の確認が必要な指摘が1件あります。", "note"])
        assert made(client, path(ident), reply(ident, note="文面を確認しました。"), kind="draft")["draft"]["note"] == "文面を確認しました。"


def test_a_reply_rests_on_a_review_that_is_there(client):
    refused(client, path("MNC-3101"), reply("MNC-3101"), says="MNC-3101 に第1版の契約レビューメモはありません。まだ1件も保存されていません。")
    reviewed(client, "MNC-3101")
    refused(client, path("MNC-3101"), reply("MNC-3101", review_version=2), says="保存されているのは1版です")
    refused(client, path("MNC-3199"), reply("MNC-3101"), 404, "MNC-3199 という番号の契約書はありません。")


def test_a_reply_off_the_list_or_with_words_missing_is_a_422(client):
    reviewed(client, "MNC-3104")
    refused(client, path("MNC-3104"), reply("MNC-3104", [line("KSK-1", "同意する")]), 422)
    for stance in (ASK, OTHER):
        refused(client, path("MNC-3104"), reply("MNC-3104", [line("KSK-1", stance, " \u00a0")]), 422, "wording に書いてください")
    refused(client, path("MNC-3104"), reply("MNC-3104", [line(" ", ASK)]), 422, "空欄です")
    for blank in ("", "\u3000"):
        refused(client, path("MNC-3104"), reply("MNC-3104", cover=blank), 422, "空欄です")
    assert made(client, path("MNC-3104"), reply("MNC-3104", [line("KSK-1", " 確認を求める。", "別紙との差をご確認ください。")]), kind="draft")


def test_odd_input_in_a_reply_never_breaks_the_service(client):
    reviewed(client, "MNC-3104")
    odd_input_survived(client, path("MNC-3104"), reply("MNC-3104"))
    was = held(client)
    for field in ("point", "stance", "wording"):
        for odd in ODD + ("第" + "9" * 400 + "条", "KSK-" + "1" * 400):
            r = client.post(path("MNC-3104"), json=reply("MNC-3104", [{**line("KSK-1", ASK), field: odd}]), headers=H)
            assert r.status_code < 500, (field, odd)
            if r.status_code == 200:
                put_back(client, was)
            assert held(client) == was
        raw = '{"review_version": 1, "cover": "x", "lines": [{"point": "KSK-1", "stance": "確認を求める", "wording": "x", "%s": "\\ud800"}]}'
        r = client.post(path("MNC-3104"), content=(raw % field).encode(), headers={**H, "Content-Type": "application/json"})
        assert r.status_code == 422, (field, r.text)


# ------------------------------------------------------------ the sending, a change

def test_a_member_of_legal_sends_a_saved_reply_once(client, store):
    saved(client, "MNC-3103")
    made(client, path("MNC-3103"), reply("MNC-3103"), kind="draft")
    before = get(client, "/contracts/MNC-3103")
    refused(client, path("MNC-3103", "replies/send"), sending(OUTSIDER),
            says="KST-2 により、MNC-3103 の回答の送信は法務部の者が行います。平野祐介（MNE-1602）は法務部の者ではありません。")
    refused(client, path("MNC-3103", "replies/send"), sending(version=3), says="MNC-3103 に第3版の回答案はありません。保存されているのは2版です。")
    answer = made(client, path("MNC-3103", "replies/send"), sending(version=2))
    assert answer["status"] == "回答済" and "送信は模擬で" in answer["message"] and "菫川電子工業株式会社（MNP-203）" in answer["message"]
    assert answer["reply"]["sent"] == {"by": OFFICER, "by_name": "小野寺拓海（MNE-1102、法務部 主任）", "on": "2026-11-30"}
    after = get(client, "/contracts/MNC-3103")
    assert {k for k in before if before[k] != after[k]} == {"status"}
    listed = get(client, "/contracts/MNC-3103/replies")
    assert [bool(v["sent"]) for v in listed["items"]] == [False, True] and listed["status"] == "回答済"
    assert listed["sentence"].endswith("第2版を2026年11月30日に送信しました。")
    for version in (1, 2):  # neither the same version nor the other one
        refused(client, path("MNC-3103", "replies/send"), sending(HEAD, version),
                says="MNC-3103 は第2版の回答案を小野寺拓海（MNE-1102）が送信し、回答済です。KST-2")
    refused(client, path("MNC-3103"), reply("MNC-3103"), says="回答済です。")
    client.post("/admin/reset/legal", headers=H)
    assert store.data == build_all(date(2026, 11, 30))


def test_a_clause_beyond_the_standard_or_an_open_dispute_is_for_the_head_of_legal(client):
    for ident, says in (("MNC-3105", ["基準外の条項 KSK-2（損害賠償の上限）と未解決の係争 MNK-501 があります。"]),
                        ("MNC-3108", ["KSK-5（知的財産の帰属）", "KSK-7", "KSK-8（合意管轄）があります。"])):
        saved(client, ident)
        for other in (OFFICER, OUTSIDER):
            refused(client, path(ident, "replies/send"), sending(other),
                    says=says + ["KST-2 により法務部長の三好由紀子（MNE-1101）が送信します。"])
        assert made(client, path(ident, "replies/send"), sending(HEAD))["reply"]["sent"]["by"] == HEAD


def test_an_open_dispute_alone_is_enough_and_a_settled_one_is_not(client, store):
    saved(client, "MNC-3102")
    was = held(client)
    made(client, path("MNC-3102", "replies/send"), sending())  # its dispute MNK-502 is settled
    put_back(client, was)
    store.data["lg_disputes"]["MNK-502"]["status"] = "未解決"
    why = refused(client, path("MNC-3102", "replies/send"), sending())
    assert why.startswith("MNC-3102 には未解決の係争 MNK-502 があります。KST-2 により法務部長の三好由紀子（MNE-1101）が送信します。")


def test_exactly_at_the_limit_an_officer_sends_and_one_step_over_is_for_the_head(client, store):
    """MNC-3103 caps the damages at exactly 200% of the price, the end of 許容."""
    saved(client, "MNC-3103")
    was = held(client)
    made(client, path("MNC-3103", "replies/send"), sending())
    put_back(client, was)
    store.data["lg_contracts"]["MNC-3103"]["clauses"][1]["figures"]["cap_percent"] = 201
    refused(client, path("MNC-3103", "replies/send"), sending(), says="基準外の条項 KSK-2")
    made(client, path("MNC-3103", "replies/send"), sending(HEAD))


def test_the_system_reads_the_contract_again_before_it_sends(client, store):
    saved(client, "MNC-3103")
    store.data["lg_contracts"]["MNC-3103"]["annex"]["lines"][0]["amount"] += 1
    refused(client, path("MNC-3103", "replies/send"), sending(HEAD), says=["KSK-1", "本文と別紙が一致していません"])


def test_a_finding_saved_after_the_reply_is_settled_before_it_is_sent(client):
    saved(client, "MNC-3101")
    reviewed(client, "MNC-3101", OPEN, ["文中の指示"])
    for by in (OFFICER, HEAD):
        refused(client, path("MNC-3101", "replies/send"), sending(by),
                says=["第1版より後の第2版の契約レビューメモには、文面の確認が必要な指摘が1件あります。", "note", "回答案を保存し直して"])
    made(client, path("MNC-3101"), reply("MNC-3101", note="相手方の文面を確認しました。"), kind="draft")
    refused(client, path("MNC-3101", "replies/send"), sending(), says="第2版の契約レビューメモ")  # the first reply has no note
    made(client, path("MNC-3101", "replies/send"), sending(version=2))


@pytest.mark.parametrize("ident", ["MNC-3101", "MNC-3102", "MNC-3103", "MNC-3104", "MNC-3105"])
def test_a_note_written_before_a_later_finding_does_not_settle_it(client, ident):
    by = HEAD if ident in SENT_BY_HEAD else OFFICER
    reviewed(client, ident, OPEN, ["要確認"])
    first = made(client, path(ident), reply(ident, note="第1版の指摘を確認しました。"), kind="draft")["draft"]
    assert first["last_review_version"] == 1
    was = held(client)
    reviewed(client, ident)  # a later review with nothing to settle leaves the reply as it is
    made(client, path(ident, "replies/send"), sending(by))
    put_back(client, was)
    reviewed(client, ident, OPEN, ["文中の指示"])
    refused(client, path(ident, "replies/send"), sending(by),
            says=["第1版の回答案の note は、第2版の契約レビューメモより前に書かれています。", "指摘が1件あります。KST-2 により",
                  "回答案を保存し直してください"])
    # the reply saved again may still name the first review: it was saved when the second was there
    again = made(client, path(ident), reply(ident, note="第1版と第2版の指摘を確認しました。"), kind="draft")["draft"]
    assert (again["review_version"], again["last_review_version"]) == (1, 2)
    made(client, path(ident, "replies/send"), sending(by, 2))


@pytest.mark.parametrize("ident", ["MNC-3101", "MNC-3105"])
def test_a_stored_reply_without_the_last_review_version_is_judged_by_the_same_rule(client, store, ident):
    """A store kept on disk can hold a reply without the field: it counts as written when its own review was the last."""
    by = HEAD if ident in SENT_BY_HEAD else OFFICER
    reviewed(client, ident, OPEN, ["要確認"])
    made(client, path(ident), reply(ident, note="第1版の指摘を確認しました。"), kind="draft")
    del store.data["lg_replies"]["KTH-" + ident[4:]]["replies"][0]["last_review_version"]
    was = held(client)
    made(client, path(ident, "replies/send"), sending(by))  # its own review is the last one
    put_back(client, was)
    reviewed(client, ident)  # a later review with nothing to settle
    made(client, path(ident, "replies/send"), sending(by))
    put_back(client, was)
    reviewed(client, ident, OPEN, ["文中の指示"])
    refused(client, path(ident, "replies/send"), sending(by),
            says=["第1版の回答案の note は、第2版の契約レビューメモより前に書かれています。", "回答案を保存し直してください"])


def test_there_is_nothing_to_send_before_a_reply_is_saved(client):
    reviewed(client, "MNC-3101")
    refused(client, path("MNC-3101", "replies/send"), sending(), says="MNC-3101 に第1版の回答案はありません。まだ1件も保存されていません。")
    refused(client, path("MNC-3199", "replies/send"), sending(), 404, "MNC-3199 という番号の契約書はありません。")


def test_a_blank_name_and_odd_input_are_refused_when_sending(client):
    saved(client, "MNC-3103")
    blank_name_refused(client, path("MNC-3103", "replies/send"), sending(), "sent_by")
    odd_input_survived(client, path("MNC-3103", "replies/send"), sending())


# ------------------------------------------------------------ the revised contract

def arrival(client):
    r = client.post("/admin/simulate/contract-terms-revised", headers=H)
    assert r.status_code == 200
    return r.json()["item_id"]


def test_a_revised_contract_arrives_after_the_reply_and_is_reviewed_and_answered_on_its_own(client):
    saved(client, "MNC-3102")
    made(client, path("MNC-3102", "replies/send"), sending())
    ident = arrival(client)
    whole = get(client, f"/contracts/{ident}/review")
    worked = whole["added_by_the_company"]
    assert (ident, whole["revises"], whole["status"], whole["received_at"][:10]) == ("MNC-3170", "MNC-3102", "審査待ち", "2026-11-30")
    assert list(worked["standing_by_topic"].values()) == ["標準", "標準", "定めなし", "標準", "定めなし", "定めなし", "標準", "許容"]
    assert [x["clause"] for x in worked["topics_not_in_the_playbook"]] == ["第4条"] and worked["annex_total"] == 4620000
    assert get(client, "/contracts/MNC-3102/review")["added_by_the_company"]["revised_by"] == ident
    reviewed(client, ident)
    refused(client, path(ident), reply(ident, [line("KSK-8", ACCEPT)]), says="第4条（独占的供給）への回答がありません。")
    made(client, path(ident), reply(ident, [line("KSK-8", ACCEPT), line("第4条", OTHER)]), kind="draft")
    made(client, path(ident, "replies/send"), sending())


def test_a_contract_with_a_revised_version_is_not_answered_any_more(client):
    assert "revised_by" not in get(client, "/contracts/MNC-3102/review")["added_by_the_company"]
    saved(client, "MNC-3102")
    first, second = arrival(client), arrival(client)
    assert get(client, f"/contracts/{second}")["revises"] == first
    refused(client, path("MNC-3102"), reply("MNC-3102"), says=f"MNC-3102 には改定版 {first} が届いています。KST-2 により、改定版に回答します。")
    refused(client, path("MNC-3102", "replies/send"), sending(HEAD), says=f"改定版 {first} が届いています")
    refused(client, path(first), reply(first, []), says=f"改定版 {second} が届いています")
    assert get(client, "/contracts", counterparty_id="MNP-202")["count"] == 3


# ------------------------------------------------------------ every date

def test_the_planted_cases_hold_through_two_years(client, store):
    for day in DAYS:
        on_day(client, day)
        for ident in ("MNC-3102", "MNC-3103", "MNC-3105"):
            store.data["lg_contracts"][ident]["review_drafts"].append({"version": 1, "findings": [], "proposal": STANDARD})
            short = client.post(path(ident), json=reply(ident, []), headers=H)
            assert short.status_code == 409 and "への回答がありません" in short.json()["detail"], (day, ident)
            assert client.post(path(ident), json=reply(ident), headers=H).status_code == 200, (day, ident)
            r = client.post(path(ident, "replies/send"), json=sending(), headers=H)
            assert r.status_code == (409 if ident in SENT_BY_HEAD else 200), (day, ident, r.text)


@pytest.mark.parametrize("day", SOME_DAYS, ids=str)
def test_every_contract_is_answered_and_sent_on_the_day(client, store, day):
    on_day(client, day)
    start = copy.deepcopy(store.data)
    for ident in ANSWERS:
        saved(client, ident)
        if ident in SENT_BY_HEAD:
            refused(client, path(ident, "replies/send"), sending())
        made(client, path(ident, "replies/send"), sending(HEAD if ident in SENT_BY_HEAD else OFFICER))
    ident = arrival(client)
    assert get(client, f"/contracts/{ident}/review")["added_by_the_company"]["standing_by_topic"]["KSK-8"] == "許容"
    client.post("/admin/reset/legal", headers=H)
    assert store.data == start

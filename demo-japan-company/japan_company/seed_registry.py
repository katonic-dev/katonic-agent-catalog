"""Seed of the registry system: the group's entities (グループ会社), departments (部署), the staff the records name
(社員) and the counterparties (取引先) the company buys from and sells to.

湊葉グループ has about 1,500 staff. The register holds the people the records of the systems name, not every member of
staff, and only the departments a record names. Every system reads the register and none changes it. A date is built
from the company date, so every date moves with it.

Each employee carries a 職位区分 (rank), one of four, highest first: 役員, 部長, 課長, 一般. A system reads the rank from
here and never from a title. The helpers at the end are what the systems import: employee_of, named, counterparty_of,
entity_of, department_of, and for the rules that name an approver by level, rank_of, managers_of and approver_at.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

SYSTEM = "registry"

RANKS = ("一般", "課長", "部長", "役員")  # 職位区分, from the lowest
PRESIDENT = "MNE-1000"  # 代表取締役社長 of the holding company; 社長 in a rule of the group is this person
# A level an approver is named by in the group's rules, and the rank of the person who approves at that level.
LEVELS = {"課長": "課長", "部長": "部長", "担当役員": "役員", "社長": "役員"}

# entity id, name, reading, English name, what it does
ENTITIES = [
    ("MNG-1", "湊葉ホールディングス株式会社", "みなとばホールディングス", "Minatoba Holdings Co., Ltd.",
     "グループの持株会社。グループの経営管理、法務、経理、総務、情報システム、人事を担う"),
    ("MNG-2", "湊葉精機株式会社", "みなとばせいき", "Minatoba Seiki Co., Ltd.",
     "グループの製造会社。包装機械と搬送装置を製造し、「ソヨハ」ブランドの業務用空調機器を製造・販売する"),
    ("MNG-3", "湊葉商事株式会社", "みなとばしょうじ", "Minatoba Shoji Co., Ltd.",
     "グループの商社。工業用資材と包装資材の仕入・販売を行う"),
]

# department id, name, entity, head
DEPARTMENTS = [
    ("MND-1", "役員室", "MNG-1", "MNE-1000"),
    ("MND-2", "法務部", "MNG-1", "MNE-1101"),
    ("MND-3", "経理部", "MNG-1", "MNE-1201"),
    ("MND-4", "総務部", "MNG-1", "MNE-1301"),
    ("MND-5", "情報システム部", "MNG-1", "MNE-1401"),
    ("MND-6", "人事部", "MNG-1", "MNE-1501"),
    ("MND-7", "購買部", "MNG-2", "MNE-1601"),
    ("MND-8", "製造部", "MNG-2", "MNE-1701"),
    ("MND-9", "カスタマーサポート部", "MNG-2", "MNE-1801"),
    ("MND-10", "営業部", "MNG-3", "MNE-1901"),
]

# employee id, name, reading, title, department, manager, rank, days since joining (counted back from the company date)
EMPLOYEES = [
    ("MNE-1000", "鷲尾誠一郎", "わしお せいいちろう", "代表取締役社長", "MND-1", None, "役員", 9125),
    ("MNE-1010", "柏木俊彦", "かしわぎ としひこ", "常務取締役（管理部門担当）", "MND-1", "MNE-1000", "役員", 7300),
    ("MNE-1020", "瀬川昌弘", "せがわ まさひろ", "取締役（事業部門担当）", "MND-1", "MNE-1000", "役員", 6570),
    ("MNE-1101", "三好由紀子", "みよし ゆきこ", "法務部長", "MND-2", "MNE-1010", "部長", 5110),
    ("MNE-1102", "小野寺拓海", "おのでら たくみ", "法務部 主任", "MND-2", "MNE-1101", "一般", 2190),
    ("MNE-1103", "根岸彩花", "ねぎし あやか", "法務部 担当", "MND-2", "MNE-1101", "一般", 640),
    ("MNE-1201", "古川雅則", "ふるかわ まさのり", "経理部長", "MND-3", "MNE-1010", "部長", 6205),
    ("MNE-1202", "梶原直子", "かじわら なおこ", "経理部 経理課長", "MND-3", "MNE-1201", "課長", 4380),
    ("MNE-1203", "村瀬健太", "むらせ けんた", "経理部 担当", "MND-3", "MNE-1202", "一般", 1095),
    ("MNE-1301", "長尾和彦", "ながお かずひこ", "総務部長", "MND-4", "MNE-1010", "部長", 5840),
    ("MNE-1302", "宮下恵", "みやした めぐみ", "総務部 総務課長", "MND-4", "MNE-1301", "課長", 3650),
    ("MNE-1303", "相沢美咲", "あいざわ みさき", "総務部 担当", "MND-4", "MNE-1302", "一般", 1460),
    ("MNE-1401", "樋口浩二", "ひぐち こうじ", "情報システム部長", "MND-5", "MNE-1010", "部長", 4745),
    ("MNE-1402", "篠原大輔", "しのはら だいすけ", "情報システム部 主任", "MND-5", "MNE-1401", "一般", 2555),
    ("MNE-1501", "岩崎智子", "いわさき ともこ", "人事部長", "MND-6", "MNE-1010", "部長", 5475),
    ("MNE-1502", "川端翔太", "かわばた しょうた", "人事部 担当", "MND-6", "MNE-1501", "一般", 820),
    ("MNE-1601", "大西正樹", "おおにし まさき", "購買部長", "MND-7", "MNE-1020", "部長", 6935),
    ("MNE-1602", "平野祐介", "ひらの ゆうすけ", "購買部 購買課長", "MND-7", "MNE-1601", "課長", 4015),
    ("MNE-1603", "森本里奈", "もりもと りな", "購買部 担当", "MND-7", "MNE-1602", "一般", 1280),
    ("MNE-1701", "北村剛", "きたむら つよし", "製造部長", "MND-8", "MNE-1020", "部長", 7665),
    ("MNE-1702", "浜田修", "はまだ おさむ", "製造部 生産技術課長", "MND-8", "MNE-1701", "課長", 4900),
    ("MNE-1703", "野口亮", "のぐち りょう", "製造部 主任", "MND-8", "MNE-1702", "一般", 2010),
    ("MNE-1801", "永井真由美", "ながい まゆみ", "カスタマーサポート部長", "MND-9", "MNE-1020", "部長", 4560),
    ("MNE-1802", "矢野達也", "やの たつや", "カスタマーサポート部 サポート課長", "MND-9", "MNE-1801", "課長", 3285),
    ("MNE-1803", "今井千晴", "いまい ちはる", "カスタマーサポート部 担当", "MND-9", "MNE-1802", "一般", 1150),
    ("MNE-1804", "竹内陽菜", "たけうち ひな", "カスタマーサポート部 担当（受付）", "MND-9", "MNE-1802", "一般", 395),
    ("MNE-1805", "桑原慎吾", "くわばら しんご", "カスタマーサポート部 主任（サービスエンジニア）", "MND-9", "MNE-1802",
     "一般", 2920),
    ("MNE-1901", "土屋英樹", "つちや ひでき", "営業部長", "MND-10", "MNE-1020", "部長", 6020),
    ("MNE-1902", "荒木聡", "あらき さとし", "営業部 営業一課長", "MND-10", "MNE-1901", "課長", 3830),
    ("MNE-1903", "関口優斗", "せきぐち ゆうと", "営業部 担当", "MND-10", "MNE-1902", "一般", 610),
    ("MNE-1904", "水野香織", "みずの かおり", "営業部 主任", "MND-10", "MNE-1902", "一般", 1825),
]

# counterparty id, name, reading, role, what the group deals in with it, days since the first deal (counted back)
COUNTERPARTIES = [
    ("MNP-201", "楡坂精工株式会社", "にれざかせいこう", "仕入先", "包装機械用の精密加工部品", 2190),
    ("MNP-202", "株式会社柊浦パッケージ", "ひいらぎうらパッケージ", "得意先", "包装資材（ストレッチフィルム）の購入", 1240),
    ("MNP-203", "菫川電子工業株式会社", "すみれがわでんしこうぎょう", "仕入先", "制御基板、検査カメラ", 1650),
    ("MNP-204", "株式会社槙浜ロジテック", "まきはまロジテック", "仕入先", "倉庫ラック、物流設備", 455),
    ("MNP-205", "梶ヶ丘機工株式会社", "かじがおかきこう", "得意先", "包装機械の購入", 1580),
    ("MNP-206", "株式会社露ヶ原ケミカル", "つゆがはらケミカル", "仕入先", "樹脂原料", 1330),
    ("MNP-207", "凪沢オフィスサプライ株式会社", "なぎさわオフィスサプライ", "仕入先", "事務用品、什器、応接家具", 2555),
    ("MNP-208", "株式会社暁浜システムズ", "あかつきはまシステムズ", "仕入先", "サーバー、業務システムの保守", 990),
    ("MNP-209", "霞瀬空調サービス株式会社", "かすみせくうちょうサービス", "仕入先", "空調設備の工事・保守", 1425),
    ("MNP-210", "株式会社茜浦ホテルズ", "あかねうらホテルズ", "得意先", "ソヨハ製品の購入（ホテル）", 730),
    ("MNP-211", "雫原フーズ株式会社", "しずくはらフーズ", "得意先", "ソヨハ製品の購入（食品工場）", 1095),
    ("MNP-212", "株式会社楓ヶ谷ランドリー", "かえでがやランドリー", "得意先", "ソヨハ製品の購入（クリーニング工場）", 380),
]


def build(today: date) -> dict:
    return {
        "rg_entities": {e: {"id": e, "name": n, "reading": r, "name_en": en, "what_it_does": w}
                        for e, n, r, en, w in ENTITIES},
        "rg_departments": {d: {"id": d, "name": n, "entity_id": e, "head_id": h} for d, n, e, h in DEPARTMENTS},
        "rg_employees": {e: {"id": e, "name": n, "reading": r, "title": t, "department_id": dep, "manager_id": m,
                             "rank": rank, "joined_on": d_ago(today, days)}
                         for e, n, r, t, dep, m, rank, days in EMPLOYEES},
        "rg_counterparties": {c: {"id": c, "name": n, "reading": r, "role": role, "deals_in": deals,
                                  "first_deal_on": d_ago(today, days)}
                              for c, n, r, role, deals, days in COUNTERPARTIES},
    }


def counts(d: dict) -> dict:
    return {"取引先": len(d.get("rg_counterparties", {}))}


# ---------------------------------------------------------------- what the systems import

def employee_of(d: dict, ident) -> dict | None:
    return d.get("rg_employees", {}).get(str(ident or "").strip().upper())


def named(d: dict, ident) -> str:
    """An employee as a record names them: 小野寺拓海（MNE-1102、法務部 主任）."""
    e = employee_of(d, ident)
    return f"{e['name']}（{e['id']}、{e['title']}）" if e else str(ident)


def counterparty_of(d: dict, ident) -> dict | None:
    return d.get("rg_counterparties", {}).get(str(ident or "").strip().upper())


def entity_of(d: dict, ident) -> dict | None:
    return d.get("rg_entities", {}).get(str(ident or "").strip().upper())


def department_of(d: dict, ident) -> dict | None:
    return d.get("rg_departments", {}).get(str(ident or "").strip().upper())


def rank_of(d: dict, ident) -> str | None:
    """The 職位区分 of an employee: 役員, 部長, 課長 or 一般."""
    e = employee_of(d, ident)
    return e["rank"] if e else None


def managers_of(d: dict, ident) -> list:
    """The people above an employee, nearest first: the manager, the manager's manager, and so on."""
    out, seen = [], {str(ident or "").strip().upper()}
    person = employee_of(d, ident)
    while person and person.get("manager_id") and person["manager_id"] not in seen:
        seen.add(person["manager_id"])
        person = employee_of(d, person["manager_id"])
        if person:
            out.append(person)
    return out


def approver_at(d: dict, ident, level: str) -> dict | None:
    """Who approves for this employee at a level the rules name: 課長, 部長, 担当役員 or 社長.

    The first person above the employee whose rank is that of the level (担当役員: an officer who is not the
    president; 社長: the president). The employee is never their own approver: one who is already at or above the
    level finds no one of it above them, so the approval goes higher. Where no one above holds the level (法務部,
    情報システム部 and 人事部 have no 課長), the first person above of a higher rank approves in its place, as the rules
    provide (上位の職位者が代わって承認する); for 担当役員 that is the president.
    """
    if employee_of(d, ident) is None:
        return None
    if level == "社長":
        return employee_of(d, PRESIDENT)
    wanted = LEVELS[level]
    above = managers_of(d, ident)
    for person in above:
        if person["rank"] == wanted and not (level == "担当役員" and person["id"] == PRESIDENT):
            return person
    for person in above:
        if RANKS.index(person["rank"]) > RANKS.index(wanted):
            return person
    return employee_of(d, PRESIDENT)

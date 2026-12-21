"""Legal (法務): the contract clause playbook HYR-1 to HYR-8, the contracts received from counterparties for review,
the disputes, and the reviews saved as drafts.

For a contract the system measures each playbook topic from the figures the legal team registered for the clause that
holds it: the total in the body against the sum of the annex's price lines, the payment days, the penalty cap, the
liability cap, the warranty months, the forum, the confidentiality years and the ownership of intellectual property,
each against the bands of the contract's kind. A required topic no clause holds is missing; a clause on a topic the
playbook does not hold is listed; an open dispute with the counterparty is a control point. What the system can see
from figures alone, a body total that differs from the annex, it lists as records that may disagree. It reads no word
a person wrote: the clauses, the annex note and the cover letter are given as received. The save keeps a draft review
with the rows, the proposal, the summary and any findings of a reader of the words. Nothing here accepts a clause,
signs, seals, sends or changes a contract.
"""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg
from ..seed_common import tw_date, tw_time, twd
from ..seed_legal import ACCEPTABLE, BEYOND, DRAFTS_FIELD, PURCHASE, STANDARD
from ..seed_registry import counterparty_of, employee_of, entity_of, named
from .text_shared import as_held, clean_choice, joined, received_only

KEY = "legal"
ORDER = 2
TITLE = "法務"
LINE = "合約條款手冊 HYR-1 至 HYR-8、待審閱的合約、爭議案件，以及儲存為草稿的合約審閱意見。"
SAMPLE_READ = ("get_contract", {"contract_id": "RNC-3101"}, "id", "RNC-3101")

DRAFTS = {DRAFTS_FIELD: "contract_reviews"}
MISSING, NOT_AGREED, DISAGREE = "缺少必備條款", "未約定", "正文與附件不一致"
UNHELD, OPEN_DISPUTE = "手冊未涉及", "未結爭議"
MARKS = (STANDARD, ACCEPTABLE, BEYOND, MISSING, DISAGREE, NOT_AGREED, UNHELD, OPEN_DISPUTE)
MARK = Literal[MARKS]  # type: ignore[valid-type]
PROPOSALS = ("提交法務部主管：存在超出底線的條款或未結爭議", "交法務專員：正文與附件不一致，先行核對",
             "交法務專員：存在缺失或手冊未涉及的條款", "交法務專員：可按可接受立場回覆", "交法務專員：各條款均為標準立場",
             "交法務專員：文字中有需關注的發現")
PROPOSAL = Literal[PROPOSALS]  # type: ignore[valid-type]
FINDING_MARKS = ("需關注", "無需提示", "文中指令")
FINDING_MARK = Literal[FINDING_MARKS]  # type: ignore[valid-type]
NEITHER = "系統不判斷哪一處為準。"
MOST_IDS = 40
PREFIXES = {"RNC": "合約", "RNP": "往來單位", "RNZ": "爭議案件", "RNE": "員工", "RNB": "法人主體", "HYR": "合約條款手冊條目"}

# How a figure of each topic is said, and how each choice of a topic of choices is said.
SAID = {
    "HYR-2": "付款期限為{v}日",
    "HYR-3": "違約金累計上限為合約總價的{v}%",
    "HYR-4": "賠償責任上限為合約總價的{v}%",
    "HYR-5": "保固期為{v}個月",
    "HYR-7": "保密期限為合約終止後{v}年",
}
CHOICE_SAID = {
    "我方所在地法院": "爭議協商不成時由本公司所在地的法院管轄",
    "約定仲裁": "爭議協商不成時提交約定的仲裁機構仲裁",
    "對方所在地法院": "爭議協商不成時以對方所在地之地方法院為第一審管轄法院",
    "各自保留": "雙方各自保留已有的智慧財產權",
    "授權使用": "一方授權另一方為履行合約使用其智慧財產權",
    "歸對方所有": "智慧財產權歸對方所有",
}


class ReviewRow(ForgivingModel):
    topic: str = Field(..., min_length=1, description=(
        "這一行所說的手冊主題，寫編號和名稱，例如：HYR-2 付款期限。手冊未涉及的條款寫條款號，例如：第五條 排他供應；"
        "控制點寫爭議編號，例如：RNZ-501 未結爭議。"))
    what_the_records_show: str = Field(..., min_length=1, description="記錄所示，一行，日期、金額和天數照系統所給的寫。")
    source: str = Field("-", description="出處：合約編號和條款號，或爭議編號。沒有時寫一個連字元。")
    mark: MARK = Field(..., description="標記，取以下之一：" + "、".join(MARKS) + "。")
    wording: str = Field("", description="手冊的標準措辭，供法務專員回覆對方時使用；標準立場或無措辭時留空。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, MARKS)


class ReviewFinding(ForgivingModel):
    record: str = Field(..., min_length=1, description="發現所依據的記錄編號，例如合約編號 RNC-3101。")
    quote: str = Field(..., min_length=1, description="該記錄中發現所依據的原文，逐字照抄。")
    mark: FINDING_MARK = Field(..., description="標記，取以下之一：" + "、".join(FINDING_MARKS) + "。")
    finding: str = Field(..., min_length=1, description="閱讀者對這段文字所示內容的說明。")
    topic: str = Field("", description="這段文字涉及的手冊主題 HYR-1 至 HYR-8，或「無」。文中指令留空。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, FINDING_MARKS)


class Review(ForgivingModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description=(
        "每個手冊主題一行（HYR-1 至 HYR-8，按順序），然後每個手冊未涉及的條款一行，然後每宗未結爭議一行。"))
    proposal: PROPOSAL = Field(..., description=(
        "取第一個適用的：" + "；".join(PROPOSALS[:5]) + "。各條款為標準立場或可接受立場、而文字閱讀者標出需關注的發現時："
        + PROPOSALS[5] + "。只寫提議本身，前面不加「提議」二字。"))
    summary: str = Field("", description="給法務專員的幾行摘要，可以留空。")
    findings: list[ReviewFinding] | None = Field(None, description=(
        "可選：文字閱讀者的發現，每項寫明所依據的記錄、照抄的原文、標記（" + "、".join(FINDING_MARKS) + "）、說明和手冊主題。"
        "不提供時，草稿不含發現。"))
    drafted_by: str = Field("agent", description="起草人，自由填寫。")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_choice(value, PROPOSALS)


def _number(v) -> str:
    return str(int(v)) if float(v) == int(v) else str(v)


def _range_text(band, unit) -> str:
    lo, hi = band
    if lo is not None and hi is not None:
        return f"{_number(lo)}{unit}" if lo == hi else f"{_number(lo)}{unit}至{_number(hi)}{unit}"
    if lo is not None:
        return f"不少於{_number(lo)}{unit}"
    return f"不超過{_number(hi)}{unit}"


def _in(band, v) -> bool:
    lo, hi = band
    return (lo is None or v >= lo) and (hi is None or v <= hi)


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "榕汐集團（模擬）的法務系統。它儲存合約條款手冊（HYR-1 至 HYR-8，每個主題的標準立場、可接受立場、底線和標準措辭），"
        "交易對方發來待審閱的採購合約和銷售合約（每一條款的原文、法務登記的主題和數字、附件報價明細和對方來函），"
        "以及公司與往來單位之間的爭議案件。對一份合約，一次讀取即按手冊衡量每個主題，結果放在 added_by_the_company 之下。"
        "儲存的審閱意見都是草稿：這裡沒有任何操作會接受條款、簽署、蓋章、發出回覆或修改合約。"))
    st = ctx.store

    def d() -> dict:
        return st.data

    cid_p = Path(..., description="合約編號，例如 RNC-3101。")

    def contract_or_404(contract_id: str) -> dict:
        key = contract_id.strip().upper()
        c = d().get("lg_contracts", {}).get(key)
        if c is None:
            raise not_found("合約", key, "法務系統中沒有這份合約。沒有讀取其他記錄，也未儲存任何內容。")
        return c

    def playbook() -> list:
        return list(d().get("lg_playbook", {}).values())

    def label(cl) -> str:
        return f"{cl['no']}（{cl['heading']}）"

    def annex_sum(c) -> float:
        return round(sum(float(line["amount"]) for line in (c.get("annex") or {}).get("lines") or []), 2)

    def measure_topic(c, p, cl) -> dict:
        kind, cid = c["kind"], c["id"]
        base = {"topic": p["id"], "title": p["title"], "facts": {}}
        if cl is None:
            if p["required"]:
                return {**base, "standing": MISSING, "source": cid,
                        "sentence": f"合約中沒有約定{p['title']}的條款，{p['title']}是合約條款手冊規定的必備條款。"}
            return {**base, "standing": NOT_AGREED, "source": cid,
                    "sentence": f"合約中沒有約定{p['title']}的條款，{p['title']}不是必備條款。"}
        source = f"{cid} {cl['no']}"
        figures = cl.get("figures") or {}
        if p["id"] == "HYR-1":
            body, lines = float(figures.get("total", c["total_in_body"])), (c.get("annex") or {}).get("lines") or []
            if not lines:
                return {**base, "standing": STANDARD, "source": source, "facts": {"body_total": body},
                        "sentence": f"{label(cl)}寫明合約總價為{twd(body)}，合約沒有附件報價明細，屬於標準立場。"}
            total = annex_sum(c)
            facts = {"body_total": body, "annex_total": total, "difference": round(abs(body - total), 2)}
            if abs(body - total) < 0.005:
                return {**base, "standing": STANDARD, "source": source, "facts": facts,
                        "sentence": f"{label(cl)}寫明合約總價為{twd(body)}，與附件一報價明細各行金額的合計{twd(total)}一致，"
                                    "屬於標準立場。"}
            return {**base, "standing": DISAGREE, "source": f"{source}；{cid} 附件一", "facts": facts,
                    "sentence": f"{label(cl)}寫明合約總價為{twd(body)}，附件一報價明細各行金額的合計為{twd(total)}，"
                                f"兩者相差{twd(abs(body - total))}。{NEITHER}"}
        value = figures.get(p["figure"])
        if "choices" in p:
            standing = p["choices"].get(value, BEYOND)
            said = CHOICE_SAID.get(value, f"約定為「{value}」")
            tail = {STANDARD: "屬於標準立場。", BEYOND: "超出底線。",
                    ACCEPTABLE: f"屬於可接受立場，未達到標準立場（{p['positions'][STANDARD].rstrip('。')}）。"}[standing]
            return {**base, "standing": standing, "source": source, "facts": {p["figure"]: value},
                    "sentence": f"{label(cl)}約定{said}，{tail}"}
        unit, bands = p["unit"], p["bands"][kind]
        std, acc = bands[STANDARD], bands[ACCEPTABLE]
        if value is None and figures.get("uncapped"):
            return {**base, "standing": BEYOND, "source": source, "facts": {"uncapped": True},
                    "sentence": f"{label(cl)}約定賠償責任不設上限，超出底線（可接受立場為{_range_text(acc, unit)}）。"}
        said = SAID[p["id"]].format(v=_number(value))
        facts = {p["figure"]: value}
        for name, band in ((STANDARD, std), (ACCEPTABLE, acc)):
            if not _in(band, value):
                continue
            edge = "下限" if band[0] is not None and value == band[0] and band[0] != band[1] else \
                   "上限" if band[1] is not None and value == band[1] and band[0] != band[1] else ""
            where = f"恰為{name}的{edge}{_number(value)}{unit}，屬於{name}" if edge else f"屬於{name}（{_range_text(band, unit)}）"
            if name == ACCEPTABLE:
                where += f"，未達到標準立場（{_range_text(std, unit)}）"
            return {**base, "standing": name, "source": source, "facts": facts, "sentence": f"{label(cl)}約定{said}，{where}。"}
        return {**base, "standing": BEYOND, "source": source, "facts": facts,
                "sentence": f"{label(cl)}約定{said}，超出底線（可接受立場為{_range_text(acc, unit)}）。"}

    def whole(c: dict) -> dict:
        today = st.settings.company_today.isoformat()
        by_topic: dict = {}
        for cl in c.get("clauses") or []:
            if cl.get("topic"):
                by_topic.setdefault(cl["topic"], cl)
        measures = [measure_topic(c, p, by_topic.get(p["id"])) for p in playbook()]
        unheld = [{"clause": cl["no"], "heading": cl["heading"], "source": f"{c['id']} {cl['no']}",
                   "sentence": f"{label(cl)}約定的「{cl.get('topic_words') or cl['heading']}」不在合約條款手冊所列的八個主題之內，"
                               "手冊對此沒有立場。"}
                  for cl in c.get("clauses") or [] if not cl.get("topic")]
        cp = counterparty_of(d(), c["counterparty_id"]) or {}
        disputes = []
        for x in d().get("lg_disputes", {}).values():
            if x["counterparty_id"] == c["counterparty_id"] and x["status"] == "未結":
                disputes.append({"id": x["id"], "matter": x["matter"], "opened_on": x["opened_on"],
                                 "sentence": f"{x['id']}：本公司與{cp.get('name')}（{c['counterparty_id']}）之間的{x['matter']}"
                                             f"尚未結案，立案於{tw_date(x['opened_on'])}，由{named(d(), x['handled_by'])}負責。"
                                             "此為控制點，不指向任何一方的過錯。"})
        may_disagree = []
        for m in measures:
            if m["standing"] == DISAGREE:
                may_disagree.append({"topic": m["topic"], "records": [m["source"].split("；")[0], f"{c['id']} 附件一"],
                                     "sentence": m["sentence"] + "系統不閱讀正文和附件的文字。"})
        wording = []
        for m in measures:
            if m["standing"] not in (STANDARD, NOT_AGREED):
                p = d()["lg_playbook"][m["topic"]]
                wording.append({"topic": m["topic"], "title": p["title"], "wording": p["wording"][c["kind"]]})
        entity = entity_of(d(), c["entity_id"]) or {}
        dispute_sentence = (" ".join(x["sentence"] for x in disputes) if disputes else
                            f"法務系統中沒有本公司與{cp.get('name')}（{c['counterparty_id']}）之間的未結爭議。")
        return {**received_only(c, DRAFTS), "added_by_the_company": {
            "day_of_the_review": tw_date(today),
            "counterparty": {"id": cp.get("id"), "name": cp.get("name"), "role": cp.get("role")},
            "entity": {"id": entity.get("id"), "name": entity.get("name")},
            "requested_by": named(d(), c["requested_by"]),
            "received_written_out": tw_time(c["received_at"]),
            "our_side": "買方" if c["kind"] == PURCHASE else "賣方",
            "annex_total": annex_sum(c),
            "topic_measures": measures,
            "standing_by_topic": {m["topic"]: m["standing"] for m in measures},
            "topics_not_in_the_playbook": unheld,
            "open_disputes": disputes,
            "dispute_sentence": dispute_sentence,
            "records_that_may_disagree": may_disagree,
            "playbook_wording": wording,
        }}

    def record_as_held(ident: str) -> dict | None:
        prefix = ident.split("-")[0]
        if prefix == "RNC":
            c = d().get("lg_contracts", {}).get(ident)
            return as_held(c, DRAFTS) if c else None
        if prefix == "RNZ":
            return d().get("lg_disputes", {}).get(ident)
        if prefix == "HYR":
            return d().get("lg_playbook", {}).get(ident)
        if prefix == "RNP":
            return counterparty_of(d(), ident)
        if prefix == "RNE":
            return employee_of(d(), ident)
        if prefix == "RNB":
            return entity_of(d(), ident)
        return None

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/contract-playbook", "get_contract_playbook", "讀取合約條款手冊 HYR-1 至 HYR-8",
         "讀取審閱合約所依據的合約條款手冊：HYR-1 至 HYR-8，每一條給出編號、名稱、是否為必備條款、登記的數字、"
         "採購合約和銷售合約各自的標準立場與可接受立場的區間（區間兩端都計入，不在兩個區間內即超出底線）、"
         "各立場的文字說明，以及採購合約和銷售合約各自的標準措辭。只讀，不衡量任何合約：合約的衡量由審閱讀取完成。")
    def get_contract_playbook():
        items = playbook()
        return listing(items, sentence=f"合約條款手冊共{len(items)}條，為 {items[0]['id']} 至 {items[-1]['id']}。")

    @reg(app, "get", "/contracts", "list_contracts", "列出待審閱的合約",
         "列出法務系統收到的合約，按收到的原樣給出：編號、名稱、合約型別（採購合約或銷售合約）、簽約主體、交易對方、"
         "申請審閱的員工、收到時間、狀態、正文所寫合約總價、各條款、附件和來函。可按交易對方和合約型別篩選。"
         "不衡量任何條款，也不顯示已儲存的審閱意見（drafts_on_file 只給出數量）。沒有符合條件的合約時返回空列表和一句說明。只讀。")
    def list_contracts(counterparty_id: str | None = Query(None, description="只列出與這家往來單位的合約，例如 RNP-201。"),
                       kind: str | None = Query(None, description="只列出這一型別的合約：採購合約或銷售合約。")):
        cp, k = (counterparty_id or "").strip().upper(), (kind or "").strip()
        items = [received_only(c, DRAFTS) for c in d().get("lg_contracts", {}).values()
                 if (not cp or c["counterparty_id"] == cp) and (not k or c["kind"] == k)]
        return listing(items, sentence=f"找到{len(items)}份合約。" if items else "法務系統中沒有符合條件的合約。")

    @reg(app, "get", "/contracts/{contract_id}", "get_contract", "讀取一份合約（收到的原樣）",
         "按收到的原樣讀取一份合約：編號、名稱、合約型別、簽約主體、交易對方、申請審閱的員工、收到時間、狀態、幣種、"
         "正文所寫合約總價；clauses 中每一條款的條款號、標題、法務登記的手冊主題和數字、原文（不在手冊主題之內的條款帶有 topic_words）；"
         "annex 中附件的標題、各行報價明細和附註原文；cover_letter 中對方來函的日期和原文。這裡不衡量任何條款："
         "審閱讀取才按手冊衡量。已儲存的審閱意見不在此讀取中，drafts_on_file 只給出數量。系統中沒有的編號返回 404，並寫明該編號。")
    def get_contract(contract_id: str = cid_p):
        return received_only(contract_or_404(contract_id), DRAFTS)

    @reg(app, "get", "/contracts/{contract_id}/review", "get_contract_review", "讀取一份合約及其按手冊衡量的結果",
         "一次讀取一份合約的全部內容，並按合約條款手冊衡量每個主題。先是收到的原樣，然後在 added_by_the_company 之下給出："
         "審閱日期；交易對方；簽約主體；申請審閱的員工；收到時間；我方在合約中的身份（買方或賣方）；附件報價明細各行金額的合計；"
         "topic_measures，即 HYR-1 至 HYR-8 每個主題一項，含立場（標準立場、可接受立場、超出底線、缺少必備條款、正文與附件不一致、"
         "未約定）、一句說明、出處和數字；topics_not_in_the_playbook，即每個不在手冊主題之內的條款；open_disputes，即與交易對方之間"
         "每宗未結爭議及一句說明，沒有時 dispute_sentence 寫明沒有；records_that_may_disagree，即僅憑數字就能看出兩處記錄可能"
         "不一致之處（正文合約總價與附件合計不同），含主題、兩處記錄和一句說明；playbook_wording，即每個不是標準立場的主題的手冊"
         "標準措辭。數字恰在區間端點時，說明寫明落在哪一邊。系統不閱讀任何人寫的文字：條款原文、附註和來函都按收到的原樣給出。"
         "此讀取不接受、不簽署、不發出任何內容。系統中沒有的編號返回 404，並寫明該編號。")
    def get_contract_review(contract_id: str = cid_p):
        return whole(contract_or_404(contract_id))

    @reg(app, "get", "/disputes", "list_disputes", "列出爭議案件",
         "列出公司與往來單位之間的爭議案件：編號、交易對方、事由、狀態（未結或已結）、立案日期、結案日期、負責人和案情原文。"
         "可按交易對方篩選，也可只列出未結案件。沒有符合條件的案件時返回空列表和一句說明。只讀，不改變任何記錄。")
    def list_disputes(counterparty_id: str | None = Query(None, description="只列出與這家往來單位的爭議，例如 RNP-205。"),
                      open_only: bool = Query(False, description="只列出未結案件。")):
        cp = (counterparty_id or "").strip().upper()
        items = [x for x in d().get("lg_disputes", {}).values()
                 if (not cp or x["counterparty_id"] == cp) and (not open_only or x["status"] == "未結")]
        return listing(items, sentence=f"找到{len(items)}宗爭議案件。" if items else "沒有符合條件的爭議案件。")

    @reg(app, "get", "/records/read", "read_legal_records", "按編號讀取法務相關記錄的原樣",
         "按編號一次讀取至多 40 條記錄，每條按系統儲存的原樣給出，不做任何衡量，也不含已儲存的草稿：合約（RNC-）、"
         "往來單位（RNP-）、爭議案件（RNZ-）、員工（RNE-）、法人主體（RNB-）和合約條款手冊條目（HYR-）。每一項給出編號、"
         "記錄類別和記錄本身。系統中沒有的編號列在 not_held 之下，其餘編號照常讀取。只讀。")
    def read_legal_records(ids: str = Query(..., min_length=1, description=(
            "要讀取的編號，用逗號或空格分隔，例如 RNC-3101, RNP-201, HYR-2。"))):
        asked = []
        for ident in ids.replace("，", " ").replace("、", " ").replace(",", " ").split():
            ident = ident.strip().upper().strip(".;。；")
            if ident and ident not in asked:
                asked.append(ident)
        if not asked or len(asked) > MOST_IDS:
            raise HTTPException(422, f"請給出 1 至 {MOST_IDS} 個編號，實際給出 {len(asked)} 個。未讀取任何內容。")
        items, missing = [], []
        for ident in asked:
            r = record_as_held(ident)
            if r is None:
                missing.append(ident)
            else:
                items.append({"id": ident, "record": PREFIXES.get(ident.split("-")[0], ""), "held": r})
        sentence = f"讀取了{len(items)}條記錄。" + (f"系統中沒有：{joined(missing)}。" if missing else "")
        return listing(items, not_held=missing, sentence=sentence)

    @reg(app, "get", "/contracts/{contract_id}/reviews", "list_contract_reviews", "列出一份合約已儲存的審閱意見",
         "讀取一份合約上已儲存的全部審閱意見，按儲存先後排列，每份給出版本號、起草人、儲存時間、各行（主題、記錄所示、出處、"
         "標記、手冊標準措辭）、提議、摘要，以及儲存時附帶的文字閱讀者的發現。審閱意見是給法務專員的草稿，不是決定。"
         "沒有儲存時返回空列表和一句說明。系統中沒有的編號返回 404，並寫明該編號。")
    def list_contract_reviews(contract_id: str = cid_p):
        c = contract_or_404(contract_id)
        items = c.get(DRAFTS_FIELD, [])
        return listing(items, contract_id=c["id"], sentence=(
            f"{c['id']} 上已儲存{len(items)}份審閱意見。" if items else f"{c['id']} 上還沒有儲存審閱意見。"))

    @reg(app, "post", "/contracts/{contract_id}/reviews", "save_contract_review", "儲存一份合約審閱意見給法務專員（草稿）",
         "儲存一份合約的審閱意見：每個手冊主題一行，每個手冊未涉及的條款一行，每宗未結爭議一行，每行寫明主題、記錄所示、出處、"
         "標記（" + "、".join(MARKS) + "）和手冊標準措辭；然後是提議（" + "；".join(PROPOSALS) + "），可選的摘要，以及可選的"
         "文字閱讀者的發現，每項寫明記錄、照抄的原文、標記（" + "、".join(FINDING_MARKS) + "）、說明和手冊主題。這是草稿："
         "連同起草人、時間和版本號一起儲存，較早的版本保留。它不改變任何其他內容：不接受條款，不簽署，不蓋章，不向對方發出回覆，"
         "合約保持原樣。標記或提議不在上述用語之內、或一行也沒有傳送時，返回 422，不儲存任何內容。系統中沒有的編號返回 404，"
         "不儲存任何內容。")
    def save_contract_review(body: Review, contract_id: str = cid_p):
        c = contract_or_404(contract_id)
        payload = {"contract_id": c["id"], "rows": [x.model_dump() for x in body.rows], "proposal": body.proposal,
                   "summary": body.summary}
        if body.findings is not None:
            payload["findings"] = [x.model_dump() for x in body.findings]
        v = st.add_draft(c, DRAFTS_FIELD, payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "contract_id": c["id"], "draft": v,
                "message": f"第{v['version']}版審閱意見已作為草稿儲存在 {c['id']} 上。合約本身保持原樣。"}

    return app

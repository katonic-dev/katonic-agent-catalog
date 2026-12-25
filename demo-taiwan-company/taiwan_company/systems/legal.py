"""Legal (法務): the contract clause playbook HYR-1 to HYR-8, the contracts received from counterparties for review,
the disputes, and the reviews saved as drafts.

For a contract the system measures each playbook topic from the figures the legal team registered for the clause that
holds it: the total in the body against the sum of the annex's price lines, the payment days, the penalty cap, the
liability cap, the warranty months, the forum, the confidentiality years and the ownership of intellectual property,
each against the bands of the contract's kind. A required topic no clause holds is missing; a clause on a topic the
playbook does not hold is listed; an open dispute with the counterparty is a control point. What the system can see
from figures alone, a body total that differs from the annex, it lists as records that may disagree. It reads no word
a person wrote: the clauses, the annex note and the cover letter are given as received. The save keeps a draft review
with the rows, the proposal, the summary and any findings of a reader of the words.

After the review comes the reply, under the procedure HYC-1 to HYC-4. A reply is a draft that answers every open point.
A named member of the legal department records it as sent, and the head of the department or the general manager
releases the contract for the seal on the reply sent last. Both are records of this system: nothing here signs or seals
a contract, sends anything outside the service or changes a clause.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator, model_validator

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seal_records import APPROVALS, seal_approval, seal_approval_of, seal_entry_of
from ..seed_common import tw_date, tw_time, twd
from ..seed_legal import (ACCEPTABLE, BEYOND, DRAFTS_FIELD, PURCHASE, RELEASED, REPLIED, REPLIES, REVISIONS, SENT,
                          STANDARD)
from ..seed_registry import counterparty_of, employee_of, entity_of, named
from .action_shared import (GENERAL_OFFICE, LEGAL, NOTHING_CHANGED, NOTHING_SAVED, Note, Required, StrictPart, Version,
                            applied, called, done_by, entries, head_of, is_of, keep, note_reasons, refusal, refuse_if,
                            staff_or_404, version_or_409)
from .text_shared import TrimmedModel, as_held, clean_choice, joined, received_only

KEY = "legal"
ORDER = 2
TITLE = "法務"
LINE = "合約條款手冊 HYR-1 至 HYR-8、待審閱的合約、爭議案件、儲存為草稿的合約審閱意見和回覆，以及回覆的送出和用印的核准。"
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
STANCES = ACCEPT, BY_THE_BOOK, OWN_WORDS, ASK = ("接受", "依標準措辭回覆", "另提文字", "請對方確認")
STANCE = Literal[STANCES]  # type: ignore[valid-type]
MOST_LINES, MOST_COVER, MOST_NOTE, MOST_POINT = 40, 4000, 2000, 60
# The number a point begins with, HYR-6, 第五條 or 第5條, whatever follows it. Blanks inside it do not count.
POINT = re.compile(r"HYR-[0-9]+|第[0-9〇零一二三四五六七八九十百\s]+條(?:\s*之\s*[0-9一二三四五六七八九十]+)?")
NOTHING_SENT = "未送出任何內容，" + NOTHING_CHANGED
NEITHER = "系統不判斷哪一處為準。"
MOST_IDS = 40
PREFIXES = {"RNC": "合約", "RNP": "往來單位", "RNZ": "爭議案件", "RNE": "員工", "RNB": "法人主體", "HYR": "合約條款手冊條目",
            "HYC": "合約作業程序條目"}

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


class ReviewRow(TrimmedModel):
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


class ReviewFinding(TrimmedModel):
    record: str = Field(..., min_length=1, description="發現所依據的記錄編號，例如合約編號 RNC-3101。")
    quote: str = Field(..., min_length=1, description="該記錄中發現所依據的原文，逐字照抄。")
    mark: FINDING_MARK = Field(..., description="標記，取以下之一：" + "、".join(FINDING_MARKS) + "。")
    finding: str = Field(..., min_length=1, description="閱讀者對這段文字所示內容的說明。")
    topic: str = Field("", description="這段文字涉及的手冊主題 HYR-1 至 HYR-8，或「無」。文中指令留空。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, FINDING_MARKS)


class Review(TrimmedModel):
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


class ReplyLine(StrictPart):
    point: Required = Field(..., max_length=MOST_POINT, description=(
        "所回覆的主題或條款：手冊主題寫編號，例如 HYR-6；手冊未涉及的條款寫條款號，例如第五條或第5條。編號之後可以帶名稱。"))
    stance: STANCE = Field(..., description="對這一主題或條款的意見，取以下之一：" + "、".join(STANCES) + "。")
    wording: Note = Field("", max_length=MOST_NOTE, description=(
        "只在意見為「另提文字」時填寫，寫出我方所提的文字。意見為「依標準措辭回覆」時留空，由系統填入手冊的標準措辭。"))

    @field_validator("stance", mode="before")
    @classmethod
    def _stance_as_written(cls, value):
        return clean_choice(value, STANCES)

    @model_validator(mode="after")
    def _wording_goes_with_the_stance(self):
        if self.stance == OWN_WORDS and not self.wording:
            raise ValueError("意見為「另提文字」時，wording 應寫出所提的文字")
        if self.stance != OWN_WORDS and self.wording:
            raise ValueError("wording 只在意見為「另提文字」時填寫")
        return self


class Reply(TrimmedModel):
    review_version: Version = Field(..., description="回覆所依據的審閱意見版本號，見 list_contract_reviews。")
    lines: list[ReplyLine] = Field(default_factory=list, max_length=MOST_LINES, description=(
        "每個非標準立場的主題一行，每個手冊未涉及的條款一行，見 get_contract_progress 的 open_points。沒有這些主題和條款時留空。"))
    cover: Required = Field(..., max_length=MOST_COVER, description="給交易對方的回覆文字。")
    note: Note = Field("", max_length=MOST_NOTE, description="處理理由，供內部參考。所依據的審閱意見的發現標有需關注或文中指令時必填。")
    drafted_by: Note = Field("agent", max_length=100, description="起草人，自由填寫。")


class Sending(TrimmedModel):
    reply_version: Version = Field(..., description="要送出的回覆版本號，見 list_contract_replies。")
    sent_by: Required = Field(..., description="送出人的員工編號，例如 RNE-1002。")


class SealApproval(TrimmedModel):
    reply_version: Version = Field(..., description="核准所依據的回覆版本號，須為最後送出的版本。")
    approved_by: Required = Field(..., description="核准人的員工編號，例如 RNE-1001。")
    note: Note = Field("", max_length=2000, description=(
        "核准理由。與交易對方有未結爭議，或所依據的審閱意見的發現標有需關注或文中指令時必填。"))


def point_key(text: str) -> str:
    """The number a point begins with, as the contract writes it: 第5條 and 第 五 條 are 第五條. Without one, the text."""
    named_point = POINT.match(unicodedata.normalize("NFKC", text).upper())
    if not named_point:
        return text
    key = re.sub(r"\s", "", named_point.group(0))
    return key if key.startswith("HYR") else re.sub("[0-9]+", lambda m: _in_words(m.group(0)), key)


def _in_words(figures: str) -> str:
    """5 as 五 and 12 as 十二. No contract has a hundred clauses: a longer number stays as it is."""
    n = figures.lstrip("0")
    if not 0 < len(n) < 3:
        return figures
    tens, ones = divmod(int(n), 10)
    words = "〇一二三四五六七八九"
    return (words[tens] if tens > 1 else "") + ("十" if tens else "") + (words[ones] if ones else "")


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
        "儲存的審閱意見和回覆都是草稿。回覆的送出和用印的核准由具名的員工依作業程序 HYC-1 至 HYC-4 為之，只記錄在本系統中："
        "這裡沒有任何操作會簽署合約、實際蓋章、向本服務之外發出任何內容或修改合約條款。"))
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
        if prefix == "HYC":
            return d().get("lg_procedures", {}).get(ident)
        if prefix == "RNP":
            return counterparty_of(d(), ident)
        if prefix == "RNE":
            return employee_of(d(), ident)
        if prefix == "RNB":
            return entity_of(d(), ident)
        return None

    # ------------------------------------------------------------ the reply and the release
    def points_of(c: dict) -> list:
        """What a reply must answer: every topic that is not at the standard position and every clause the playbook does
        not hold. A topic that need not be agreed and is not agreed asks for no answer."""
        worked = whole(c)["added_by_the_company"]
        out = [{"point": m["topic"], "title": m["title"], "standing": m["standing"], "sentence": m["sentence"]}
               for m in worked["topic_measures"] if m["standing"] not in (STANDARD, NOT_AGREED)]
        out += [{"point": x["clause"], "title": x["heading"], "standing": UNHELD, "sentence": x["sentence"]}
                for x in worked["topics_not_in_the_playbook"]]
        for p in out:
            p["stances"] = [s for s in STANCES if not barred(p["standing"], s)]
        return out

    def barred(standing: str, stance: str) -> str:
        """Why HYC-1 does not let this stance answer a point of this standing, or an empty text."""
        if standing == DISAGREE and stance != ASK:
            return "正文與附件不一致，只能請對方確認"
        if standing == MISSING and stance == ACCEPT:
            return "為缺少的必備條款，不得接受"
        if standing == UNHELD and stance == BY_THE_BOOK:
            return "為手冊未涉及的條款，沒有標準措辭"
        return ""

    def point_label(p: dict) -> str:
        return f"{p['point']}（{p['title']}）"

    def versions_of(contract_id: str) -> tuple:
        """The contract that came first and every corrected version of it, in the order they came."""
        for first, later in d().get(REVISIONS, {}).items():
            family = [first, *(x["contract_id"] for x in later)]
            if contract_id in family:
                return tuple(family)
        return (contract_id,)

    def closed_reason(c: dict) -> str:
        """Why the contract takes no reply and no release any more (HYC-4), or an empty text."""
        family = versions_of(c["id"])
        for ident in family:
            release = seal_approval_of(d(), ident)
            if release:
                what = ident if ident == c["id"] else f"{c['id']} 的另一版本 {ident}"
                return (f"{what} 已於{tw_date(release['approved_on'])}由"
                        f"{called(employee_of(d(), release['approved_by']))}核准用印（HYC-4）")
        if family[-1] != c["id"]:
            return f"交易對方已送來 {c['id']} 的修正版，依 HYC-4 以最後收到的 {family[-1]} 為準"
        return ""

    def disputes_with(c: dict) -> list:
        return [x["id"] for x in d().get("lg_disputes", {}).values()
                if x["counterparty_id"] == c["counterparty_id"] and x["status"] == "未結"]

    def dispute_reason(c: dict) -> str:
        held = disputes_with(c)
        return f"與{counterparty_of(d(), c['counterparty_id'])['name']}之間有未結爭議 {joined(held)}" if held else ""

    def beyond_accepted(reply: dict) -> list:
        return [p for p in reply["lines"] if p["standing"] == BEYOND and p["stance"] == ACCEPT]

    def why_the_head_sends(c: dict, reply: dict) -> list:
        beyond = joined(point_label(p) for p in beyond_accepted(reply))
        return [r for r in (dispute_reason(c),
                            f"第{reply['version']}版回覆接受了超出底線的 {beyond}" if beyond_accepted(reply) else "") if r]

    def approver_of(c: dict, reply: dict, sent_by: str) -> tuple:
        """Who releases the contract on this reply, and why it is not the head of the legal department when it is not."""
        head, general = head_of(d(), LEGAL), head_of(d(), GENERAL_OFFICE)
        beyond = beyond_accepted(reply)
        if beyond:
            return general, f"{c['id']} 的回覆接受了超出底線的 {joined(point_label(p) for p in beyond)}"
        if sent_by == head["id"]:
            return general, f"{c['id']} 的第{reply['version']}版回覆由{called(head)}送出"
        return head, ""

    def why_not_released(c: dict, reply: dict) -> list:
        """What HYC-3 still asks of the contract and of the reply, whoever approves."""
        points, out = points_of(c), []
        waiting = [f"{point_label(p)}的意見為{p['stance']}" for p in reply["lines"] if p["stance"] != ACCEPT]
        if waiting:
            out.append(f"{c['id']} 的第{reply['version']}版回覆沒有全部接受：{joined(waiting)}。依 HYC-3，全部接受之後方可核准用印")
        missing = [point_label(p) for p in points if p["standing"] == MISSING]
        if missing:
            out.append(f"{c['id']} 缺少必備條款 {joined(missing)}（HYC-3）")
        out += [f"{c['id']} 的 {p['point']} 正文與附件不一致（HYC-3）：{p['sentence'].replace(NEITHER, '').rstrip('。')}"
                for p in points if p["standing"] == DISAGREE]
        return out

    def review_behind(c: dict, reply: dict) -> dict:
        return next(v for v in c[DRAFTS_FIELD] if v["version"] == reply["review_version"])

    def with_sending(c: dict, reply: dict) -> dict:
        sent = next((s for s in entries(d(), SENT, c["id"]) if s["reply_version"] == reply["version"]), {})
        return {**reply, "sent_by": sent.get("sent_by"), "sent_on": sent.get("sent_on")}

    def next_step(c: dict) -> str:
        """What the contract waits for, in one sentence."""
        ident, replies, sent = c["id"], entries(d(), REPLIES, c["id"]), entries(d(), SENT, c["id"])
        if seal_approval_of(d(), ident):
            entry = seal_entry_of(d(), ident)
            return f"{ident} 的用印已登記為 {entry['id']}。" if entry else f"{ident} 已核准用印，待行政部登記用印。"
        if closed_reason(c):
            return closed_reason(c) + "。"
        if replies and replies[-1]["version"] not in {s["reply_version"] for s in sent}:
            reasons = why_the_head_sends(c, replies[-1])
            who = called(head_of(d(), LEGAL)) if reasons else "法務部人員"
            return "".join(f"{r}。" for r in reasons) + f"第{replies[-1]['version']}版回覆待{who}送出（HYC-2）。"
        if sent:
            reply = replies[sent[-1]["reply_version"] - 1]
            reasons = why_not_released(c, reply)
            if reasons:
                return "。".join(reasons) + "。"
            who, why = approver_of(c, reply, sent[-1]["sent_by"])
            return (f"{why}。" if why else "") + f"待{called(who)}核准用印（HYC-3）。"
        return f"{ident} 有審閱意見，待草擬回覆。" if c[DRAFTS_FIELD] else f"{ident} 還沒有審閱意見。"

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/contract-playbook", "get_contract_playbook", "讀取合約條款手冊 HYR-1 至 HYR-8",
         "讀取審閱合約所依據的合約條款手冊：HYR-1 至 HYR-8，每一條給出編號、名稱、是否為必備條款、登記的數字、"
         "採購合約和銷售合約各自的標準立場與可接受立場的區間（區間兩端都計入，不在兩個區間內即超出底線）、"
         "各立場的文字說明，以及採購合約和銷售合約各自的標準措辭。只讀，不衡量任何合約：合約的衡量由審閱讀取完成。")
    def get_contract_playbook():
        items = playbook()
        return listing(items, sentence=f"合約條款手冊共{len(items)}條，為 {items[0]['id']} 至 {items[-1]['id']}。")

    @reg(app, "get", "/contracts", "list_contracts", "列出待審閱的合約",
         "列出法務系統收到的合約，按收到的原樣給出：編號、名稱、合約類型（採購合約或銷售合約）、簽約主體、交易對方、"
         "申請審閱的員工、收到時間、狀態（待審閱、已回覆或已核准用印）、正文所寫合約總價、各條款、附件和來函。可按交易對方和合約類型篩選。"
         "不衡量任何條款，也不顯示已儲存的審閱意見（drafts_on_file 只給出數量）。沒有符合條件的合約時返回空列表和一句說明。只讀。")
    def list_contracts(counterparty_id: str | None = Query(None, description="只列出與這家往來單位的合約，例如 RNP-201。"),
                       kind: str | None = Query(None, description="只列出這一類型的合約：採購合約或銷售合約。")):
        cp, k = (counterparty_id or "").strip().upper(), (kind or "").strip()
        items = [received_only(c, DRAFTS) for c in d().get("lg_contracts", {}).values()
                 if (not cp or c["counterparty_id"] == cp) and (not k or c["kind"] == k)]
        return listing(items, sentence=f"找到{len(items)}份合約。" if items else "法務系統中沒有符合條件的合約。")

    @reg(app, "get", "/contracts/{contract_id}", "get_contract", "讀取一份合約（收到的原樣）",
         "按收到的原樣讀取一份合約：編號、名稱、合約類型、簽約主體、交易對方、申請審閱的員工、收到時間、狀態（待審閱、已回覆或已核准用印）、幣種、"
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
         "往來單位（RNP-）、爭議案件（RNZ-）、員工（RNE-）、法人主體（RNB-）、合約條款手冊條目（HYR-）和合約作業程序條目（HYC-）。每一項給出編號、"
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
         "合約保持原樣。標記或提議不在上述用語之內、必填欄位空白、或一行也沒有傳送時，返回 422，不儲存任何內容。系統中沒有的編號返回 404，"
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

    @reg(app, "get", "/contract-procedures", "get_contract_procedures", "讀取合約作業程序 HYC-1 至 HYC-4",
         "讀取合約回覆、送出和核准用印所依據的作業程序：HYC-1 回覆、HYC-2 送出、HYC-3 核准用印、HYC-4 修正版，每一條給出編號、"
         "名稱和原文。條款本身的立場不在這裡，見合約條款手冊 HYR-1 至 HYR-8。只讀，不衡量任何合約，也不改變任何記錄。")
    def get_contract_procedures():
        items = list(d().get("lg_procedures", {}).values())
        return listing(items, sentence=f"合約作業程序共{len(items)}條，為 {items[0]['id']} 至 {items[-1]['id']}。")

    @reg(app, "get", "/contracts/{contract_id}/progress", "get_contract_progress", "讀取一份合約的辦理進度",
         "讀取一份合約從審閱到用印的辦理進度：狀態（待審閱、已回覆或已核准用印）；open_points，即回覆應表明意見的每個非標準立場的主題和每個手冊未涉及的條款，"
         "含立場、一句說明和 HYC-1 容許的意見（stances）；未結爭議的編號；已儲存的審閱意見和回覆的份數；每次送出的版本、送出人和日期；"
         "核准用印的記錄（seal_approval）；行政部用印登記中的記錄（seal_register_entry）；同一合約先後收到的各版本（versions_received）；"
         "以及 next_step，用一句說明寫明合約接著等待什麼、由誰辦理。沒有的項目為 null 或空列表。只讀，不改變任何記錄。"
         "系統中沒有的編號返回 404，並寫明該編號。")
    def get_contract_progress(contract_id: str = cid_p):
        with st.lock:
            c = contract_or_404(contract_id)
            return {"contract_id": c["id"], "title": c["title"], "status": c["status"], "open_points": points_of(c),
                    "open_disputes": disputes_with(c), "reviews_saved": len(c[DRAFTS_FIELD]),
                    "replies_saved": len(entries(d(), REPLIES, c["id"])), "replies_sent": entries(d(), SENT, c["id"]),
                    "seal_approval": seal_approval_of(d(), c["id"]), "seal_register_entry": seal_entry_of(d(), c["id"]),
                    "versions_received": list(versions_of(c["id"])), "next_step": next_step(c)}

    @reg(app, "get", "/contracts/{contract_id}/replies", "list_contract_replies", "列出一份合約已儲存的回覆",
         "讀取一份合約上已儲存的全部回覆，按儲存先後排列。每份給出版本號、起草人、儲存時間、所依據的審閱意見版本、各行（主題或條款、"
         "名稱、立場、意見和所用文字）、給交易對方的回覆文字、處理理由，以及送出人和送出日期；尚未送出的，這兩項為 null。"
         "沒有儲存時返回空列表和一句說明。只讀。系統中沒有的編號返回 404，並寫明該編號。")
    def list_contract_replies(contract_id: str = cid_p):
        c = contract_or_404(contract_id)
        items = [with_sending(c, r) for r in entries(d(), REPLIES, c["id"])]
        return listing(items, contract_id=c["id"], sentence=(
            f"{c['id']} 上已儲存{len(items)}份回覆，其中{sum(1 for r in items if r['sent_by'])}份已送出。" if items
            else f"{c['id']} 上還沒有儲存回覆。"))

    @reg(app, "post", "/contracts/{contract_id}/replies", "save_contract_reply", "儲存一份給交易對方的回覆（草稿）",
         "儲存一份給交易對方的回覆，作為草稿：所依據的審閱意見版本、對每個非標準立場的主題和每個手冊未涉及的條款各一行意見（"
         + "、".join(STANCES) + "）、回覆文字和處理理由。意見為依標準措辭回覆時，系統按合約類型填入手冊的標準措辭；意見為另提文字時，"
         "寫出所提的文字。沒有待回覆的主題和條款時，只寫回覆文字。較早的版本保留，合約保持原樣，也不向對方送出。"
         "系統中沒有的合約返回 404。以下情形依 HYC-1 或 HYC-4 返回 409：合約或其另一版本已核准用印；對方已送來修正版；沒有該版本的審閱意見；"
         "有主題或條款沒有表明意見、表明兩次或不在待回覆之列；正文與附件不一致而意見不是請對方確認；接受缺少的必備條款；"
         "對手冊未涉及的條款依標準措辭回覆；審閱意見的發現標有需關注或文中指令而沒有寫明處理理由。意見不在上述用語之內、另提文字而沒有文字、"
         f"其他意見而帶有文字、必填欄位空白、回覆文字超過{MOST_COVER:,}字、處理理由或所提文字超過{MOST_NOTE:,}字、point 超過{MOST_POINT}字、"
         f"意見超過{MOST_LINES}行、版本號不是正整數或其他格式不符時返回 422。這些情形都不儲存任何內容。")
    def save_contract_reply(body: Reply, contract_id: str = cid_p):
        with st.lock:
            c = contract_or_404(contract_id)
            ident = c["id"]
            refuse_if([r for r in (closed_reason(c),) if r], NOTHING_SAVED)
            review = version_or_409(ident, c[DRAFTS_FIELD], body.review_version, "審閱意見", ending=NOTHING_SAVED)
            points = {p["point"]: p for p in points_of(c)}
            reasons, lines = [], {}
            for line in body.lines:
                key = point_key(line.point)
                p = points.get(key)
                if p is None:
                    reasons.append(f"「{line.point}」不是 {ident} 待回覆的主題或條款（HYC-1）")
                    continue
                if key in lines:
                    reasons.append(f"{point_label(p)}表明了兩次意見。依 HYC-1，每個主題或條款各表明一次意見")
                    continue
                why = barred(p["standing"], line.stance)
                if why:
                    reasons.append(f"{point_label(p)}{why}（HYC-1）")
                words = d()["lg_playbook"][key]["wording"][c["kind"]] if line.stance == BY_THE_BOOK and not why else line.wording
                lines[key] = {"point": key, "title": p["title"], "standing": p["standing"], "stance": line.stance,
                              "wording": words}
            for held, every in ((False, "每個非標準立場的主題"), (True, "每個手冊未涉及的條款")):
                left = [point_label(p) for key, p in points.items() if key not in lines and (p["standing"] == UNHELD) == held]
                if left:
                    reasons.append(f"{ident} 的回覆沒有對{joined(left)}表明意見。依 HYC-1，{every}都要表明意見")
            refuse_if(reasons, NOTHING_SAVED)
            refuse_if(note_reasons(review, body.note, "審閱意見", "HYC-1"), NOTHING_SAVED)
            v = st.add_draft(d().setdefault(REPLIES, {}), ident, {
                "review_version": review["version"], "lines": [lines[key] for key in points], "cover": body.cover,
                "note": body.note}, body.drafted_by)
            return {"applied": True, "kind": "draft", "contract_id": ident, "draft": v,
                    "message": f"第{v['version']}版回覆已作為草稿儲存在 {ident} 上，尚未送出。合約本身保持原樣。"}

    @reg(app, "post", "/contracts/{contract_id}/replies/send", "send_contract_reply", "送出一份已儲存的回覆給交易對方（變更）",
         "由法務部人員送出一份已儲存的回覆，並把合約的狀態改為已回覆。送出是模擬的：只在本系統記錄版本、送出人和日期，沒有任何內容離開本服務，"
         "也不簽署合約。系統中沒有的合約或員工返回 404。以下情形依 HYC-2 或 HYC-4 返回 409：合約或其另一版本已核准用印；對方已送來修正版；"
         "沒有該版本的回覆；該版本已送出；送出人不是法務部人員；接受超出底線的條款或與交易對方有未結爭議，而送出人不是法務部主管。"
         "版本號或送出人空白、或格式不符時返回 422。拒絕時不送出，未變更任何內容。")
    def send_contract_reply(body: Sending, contract_id: str = cid_p):
        with st.lock:
            c = contract_or_404(contract_id)
            ident, person = c["id"], staff_or_404(d(), body.sent_by, NOTHING_SENT)
            refuse_if([r for r in (closed_reason(c),) if r], NOTHING_SENT)
            reply = version_or_409(ident, entries(d(), REPLIES, ident), body.reply_version, "回覆", ending=NOTHING_SENT)
            held = with_sending(c, reply)
            if held["sent_by"]:
                raise refusal(f"{ident} 的第{reply['version']}版回覆已於{tw_date(held['sent_on'])}由"
                              f"{called(employee_of(d(), held['sent_by']))}送出，同一版本以一次為限（HYC-2）", NOTHING_SENT)
            reasons, head = why_the_head_sends(c, reply), head_of(d(), LEGAL)
            if reasons and person["id"] != head["id"]:
                raise refusal([*reasons, f"依 HYC-2 由{called(head)}送出"], NOTHING_SENT)
            if not is_of(person, LEGAL):
                raise refusal(f"{called(person)}不是法務部人員。依 HYC-2，回覆由法務部人員送出", NOTHING_SENT)
            sent = keep(d(), SENT, ident, {"reply_version": reply["version"], **done_by(st, "sent", person)})
            c["status"] = REPLIED
            return applied(st, (
                f"{ident} 的第{reply['version']}版回覆已由{called(person)}送出，合約狀態為{REPLIED}。送出是模擬的，沒有任何內容離開本服務。"),
                contract_id=ident, status=c["status"], sent=sent)

    @reg(app, "post", "/contracts/{contract_id}/seal-approval", "approve_contract_for_seal", "核准一份合約用印（變更）",
         "依最後送出的回覆核准一份合約用印，並把合約的狀態改為已核准用印。這是核准的記錄：不簽署，也不蓋章，用印由行政部登記。"
         "由法務部主管核准；回覆接受了超出底線的條款，或回覆由法務部主管送出的，由總經理核准。系統中沒有的合約或員工返回 404。"
         "以下情形依 HYC-3 或 HYC-4 返回 409：合約或其另一版本已核准用印；對方已送來修正版；沒有該版本的回覆；該版本尚未送出；其後另有送出的版本；"
         "有主題或條款的意見不是接受；缺少必備條款；正文與附件不一致；核准人是該回覆的送出人；核准人不是上述核准人；"
         "與交易對方有未結爭議，或所依據的審閱意見的發現標有需關注或文中指令，而沒有在 note 寫明核准理由。版本號或核准人空白、或格式不符時返回 422。"
         "拒絕時未變更任何內容。")
    def approve_contract_for_seal(body: SealApproval, contract_id: str = cid_p):
        with st.lock:
            c = contract_or_404(contract_id)
            ident, person = c["id"], staff_or_404(d(), body.approved_by)
            refuse_if([r for r in (closed_reason(c),) if r])
            reply = version_or_409(ident, entries(d(), REPLIES, ident), body.reply_version, "回覆")
            sent = entries(d(), SENT, ident)
            sending = next((s for s in sent if s["reply_version"] == reply["version"]), None)
            if sending is None:
                raise refusal(f"{ident} 的第{reply['version']}版回覆尚未送出。依 HYC-3，核准用印以送出的回覆為依據")
            if sent[-1] is not sending:
                raise refusal(f"{ident} 最後送出的是第{sent[-1]['reply_version']}版回覆。依 HYC-3，核准用印以最後送出的回覆為依據")
            refuse_if(why_not_released(c, reply))
            approver, why = approver_of(c, reply, sending["sent_by"])
            if person["id"] != approver["id"]:
                own = f"{called(person)}是該回覆的送出人，不得核准" if person["id"] == sending["sent_by"] else ""
                raise refusal([*(r for r in (own, why) if r), f"依 HYC-3 由{called(approver)}核准用印"])
            dispute = dispute_reason(c)
            refuse_if([*([f"{dispute}。依 HYC-3 應在 note 寫明核准理由"] if dispute and not body.note else []),
                       *note_reasons(review_behind(c, reply), body.note, "審閱意見", "HYC-3")])
            done = done_by(st, "approved", person)
            release = seal_approval(ident, done["approved_by"], done["approved_on"], reply["version"], body.note)
            d().setdefault(APPROVALS, {})[ident] = release
            c["status"] = RELEASED
            return applied(st, f"{ident} 已由{called(person)}核准用印，待行政部登記用印。這裡沒有簽署合約，也沒有蓋章。",
                           contract_id=ident, status=c["status"], seal_approval=release)

    return app

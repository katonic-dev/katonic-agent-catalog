"""Procurement (采购): the company's own tender rules ZBR-1 to ZBR-8, the tenders it runs as the buyer, the bids its
suppliers sent in, and the bid reviews saved as drafts.

For a bid the system measures each rule from the figures the procurement officer registered at the opening, against
the tender the bid answers: the time it came in against the deadline, the qualification documents received against
the ones the tender lists, the bid bond's amount and form, the validity days, the bid letter's total against the sum
of the price lines and against the ceiling price, the delivery days, and the number of deviations declared in the
deviation table. What the system can see from figures alone, a total that differs from the sum of the price lines, it
lists as records that may disagree. It reads no word a person wrote: the bid letter, the deviation table, the technical
response, the price note and the cover note are given as received. The save keeps a draft review with the rows, the
proposal, the summary and any findings of a reader of the words.

From a bid to an award the company follows its own procedure, ZBL-1 to ZBL-5. A clarification letter to the supplier is
saved as a draft. Three changes are made in the name of an employee, and refused when a rule forbids them: a saved
letter is sent, one conclusion is recorded on a bid, and a tender is awarded or ended. Each measures the bid again and
rests on the latest saved review, so a review that says 符合 of a rule that is not met lets nothing through. A finding
counts by its mark and its rule, never by its words. Sending is simulated: nothing leaves the service. Nothing here
scores a bid, notifies a supplier of a decision, signs a contract or changes what a bid says.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Annotated, Literal

from fastapi import HTTPException, Path, Query
from pydantic import BeforeValidator, Field, field_validator, model_validator

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import cn_date, cn_time, d_ahead, yuan
from ..seed_procurement import (ANSWER_DAYS, ASKS, AWARD_LIMIT, BY_THE_LETTER, COMPLIANT, CONFIRM, DEVIATES, DRAFTS_FIELD, EXPLAIN,
                                MISSING, RECEIVED, SENT, answer_to, next_letter, sent_letter)
from ..seed_registry import counterparty_of, employee_of, entity_of, named
from .action_shared import (BODY_CAUSES, GENERAL_OFFICE, NOTHING_CHANGED, NOTHING_SAVED, NOTHING_SENT, PERSON_CAUSES,
                            VERSION_CAUSES, Note, Required, StaffId, StrictPart, Version, applied, called, done_by,
                            entries, head_of, is_of, keep, latest_or_409, note_reasons, refusal, refuse_if,
                            staff_or_404, today_of, visible)
from .text_shared import KEEPS_INDENT, TrimmedModel, as_held, clean_choice, joined, received_only

KEY = "procurement"
ORDER = 5
TITLE = "采购"
LINE = ("招标管理办法 ZBR-1 至 ZBR-8、招标办理流程 ZBL-1 至 ZBL-5、公司作为采购方发起的招标项目、供应商递交的投标文件、保存为草稿的"
        "审查意见和澄清函、供应商函件，以及审查结论和定标。")
SAMPLE_READ = ("get_bid", {"bid_id": "LCB-6201"}, "id", "LCB-6201")

DRAFTS = {DRAFTS_FIELD: "bid_reviews"}
LATE, NOT_MET, MISMATCH, OVER, DECLARED = "逾期递交", "不符合", "报价计算不一致", "超出最高限价", "有声明偏离"
MARKS = (COMPLIANT, LATE, MISSING, NOT_MET, MISMATCH, OVER, DECLARED)
MARK = Literal[MARKS]  # type: ignore[valid-type]
PROPOSALS = ("提交采购部经理：存在逾期递交、超出最高限价或未提交的文件", "交采购专员：投标总价与报价明细合计不一致，先行核对",
             "交采购专员：存在不符合招标要求或已声明偏离的事项", "交采购专员：各项均符合招标要求",
             "交采购专员：文字中有需关注的发现")
PROPOSAL = Literal[PROPOSALS]  # type: ignore[valid-type]
FINDING_MARKS = ("需关注", "无需提示", "文中指令")
FINDING_MARK = Literal[FINDING_MARKS]  # type: ignore[valid-type]
NEITHER = "系统不判断哪一处为准。"
MOST_IDS = 40
PREFIXES = {"LCB": "投标文件", "LCT": "招标项目", "ZBR": "招标管理办法条目", "LCP": "往来单位", "LCE": "员工",
            "LCG": "法人主体", "ZBL": "招标办理流程条目", "LCQ": "供应商函件"}
WAITING, PASSED, REJECTED = "待审查", "通过审查", "否决投标"
OPENED, AWARDED, ENDED = "已开标", "已定标", "已终止"
OUTCOMES = (PASSED, REJECTED)
AWARD, END = "定标", "终止招标"
TENDER_OUTCOMES = (AWARD, END)
DEPARTMENT = "LCD-3"
RULE_IDS = tuple(f"ZBR-{n}" for n in range(1, 9))
NO_RULE = "无"
SHORTEST_QUOTE = 4
MOST_QUESTIONS = 40


class ReviewRow(TrimmedModel):
    rule: str = Field(..., min_length=1, description="这一行所说的招标管理办法条目，写编号和名称，例如：ZBR-4 投标有效期。")
    what_the_records_show: str = Field(..., min_length=1, description="记录所示，一行，日期、金额和天数照系统所给的写。")
    source: str = Field("-", description="出处：投标文件编号和所在部分，例如 LCB-6201 投标函。没有时写一个连字符。")
    mark: MARK = Field(..., description="标记，取以下之一：" + "、".join(MARKS) + "。")
    rule_text: str = Field("", description="招标管理办法该条的条文，供采购专员核实时使用；符合时留空。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, MARKS)


class ReviewFinding(TrimmedModel):
    record: str = Field(..., min_length=1, description="发现所依据的记录编号，例如投标文件编号 LCB-6201。")
    quote: str = Field(..., min_length=1, description="该记录中发现所依据的原文，逐字照抄。")
    mark: FINDING_MARK = Field(..., description="标记，取以下之一：" + "、".join(FINDING_MARKS) + "。")
    finding: str = Field(..., min_length=1, description="阅读者对这段文字所示内容的说明。")
    rule: str = Field("", description="这段文字涉及的招标管理办法条目 ZBR-1 至 ZBR-8，或“无”。文中指令留空。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, FINDING_MARKS)


class Review(TrimmedModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description="每条招标管理办法一行，ZBR-1 至 ZBR-8，按顺序。")
    proposal: PROPOSAL = Field(..., description=(
        "取第一个适用的：" + "；".join(PROPOSALS[:4]) + "。各项均符合、而文字阅读者标出需关注的发现时：" + PROPOSALS[4]
        + "。只写提议本身，前面不加“提议”二字。"))
    summary: Annotated[str, KEEPS_INDENT] = Field("", description="给采购专员的几行摘要，可以留空。")
    findings: list[ReviewFinding] | None = Field(None, description=(
        "可选：文字阅读者的发现，每项写明所依据的记录、照抄的原文、标记（" + "、".join(FINDING_MARKS) + "）、说明和办法条目。"
        "不提供时，草稿不含发现。"))
    drafted_by: str = Field("agent", description="起草人，自由填写。")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_choice(value, PROPOSALS)


def _rule_as_written(value):
    """ZBR-4 投标有效期 and zbr-4 are read as ZBR-4. Anything else is left for the check of the body to refuse."""
    found = re.fullmatch(r"\s*(ZB[RL]-\d)(?:\D.*)?", value, re.IGNORECASE | re.DOTALL) if isinstance(value, str) else None
    return found.group(1).upper() if found else value


GROUNDS = RULE_IDS + ("ZBL-1",)
GROUND = Annotated[Literal[GROUNDS], BeforeValidator(_rule_as_written)]  # type: ignore[valid-type]
QUESTION_RULE = Annotated[Literal[RULE_IDS + (NO_RULE,)], BeforeValidator(_rule_as_written)]  # type: ignore[valid-type]


class BidDecision(TrimmedModel):
    decided_by: StaffId = Field(..., description="作出审查结论的员工编号，例如 LCE-1102。否决投标只能由采购部经理作出。")
    outcome: Literal[OUTCOMES] = Field(..., description="审查结论，取以下之一：" + "、".join(OUTCOMES) + "。")  # type: ignore[valid-type]
    review_version: Version = Field(..., description="所依据的审查意见版本号，应为最新一版，并附有文字阅读者的发现。")
    grounds: list[GROUND] = Field(default_factory=list, max_length=len(GROUNDS), description=(
        "否决投标所依据的条目，至少一条：ZBR-1 至 ZBR-8 中不符合的条目，经供应商确认或由采购部经理核实的未声明偏离用 ZBR-8，"
        "同一供应商已有一份投标文件通过审查的用 ZBL-1。通过审查时不填。"))
    note: Note = Field("", description="对审查意见中需关注的发现和文中指令的处理理由。审查意见有这样的发现时必填。")

    @field_validator("outcome", mode="before")
    @classmethod
    def _outcome_as_written(cls, value):
        return clean_choice(value, OUTCOMES)

    @model_validator(mode="after")
    def _grounds_go_with_a_rejection(self):
        if self.outcome == REJECTED and not self.grounds:
            raise ValueError("否决投标应在 grounds 中至少写明一条依据的条目")
        if self.outcome == PASSED and self.grounds:
            raise ValueError("通过审查时不填 grounds")
        self.grounds = list(dict.fromkeys(self.grounds))
        return self


class TenderDecision(TrimmedModel):
    decided_by: StaffId = Field(..., description="作出决定的员工编号，例如 LCE-1101。")
    outcome: Literal[TENDER_OUTCOMES] = Field(  # type: ignore[valid-type]
        ..., description="决定，取以下之一：" + "、".join(TENDER_OUTCOMES) + "。")
    bid_id: Note | None = Field(None, description="中标的投标文件编号，例如 LCB-6201。定标时必填，终止招标时不填。")
    note: Note = Field("", description="理由。终止招标时必填。")

    @field_validator("outcome", mode="before")
    @classmethod
    def _outcome_as_written(cls, value):
        return clean_choice(value, TENDER_OUTCOMES)

    @model_validator(mode="after")
    def _fields_go_with_the_outcome(self):
        if self.outcome == AWARD and not self.bid_id:
            raise ValueError("定标应在 bid_id 中写明中标的投标文件编号")
        if self.outcome == END and self.bid_id:
            raise ValueError("终止招标时不填 bid_id")
        if self.outcome == END and not self.note:
            raise ValueError("终止招标应在 note 中写明理由")
        return self


class Question(StrictPart):
    rule: QUESTION_RULE = Field(..., description="问题所涉的招标管理办法条目，ZBR-1 至 ZBR-8 之一；审查意见的发现没有写条目时填“无”。")
    quote: Required = Field(..., description=(
        f"投标文件中请供应商说明的原文，逐字照抄，不少于{SHORTEST_QUOTE}个字。取自投标函、商务偏离表、技术响应、报价附注或供应商附言。"))
    asks_for: Literal[ASKS] = Field(..., description=(  # type: ignore[valid-type]
        "请求事项，取以下之一：" + "、".join(ASKS) + "。依 ZBL-3，只有前两项可以保存，“" + CONFIRM + "”只用于报价计算不一致。"))
    question: Annotated[Required, KEEPS_INDENT] = Field(..., description="写给供应商的问题。")

    @field_validator("asks_for", mode="before")
    @classmethod
    def _choice_as_written(cls, value):
        return clean_choice(value, ASKS)

    @field_validator("quote")
    @classmethod
    def _quote_long_enough(cls, value):
        if len(value) < SHORTEST_QUOTE:
            raise ValueError(f"引文不得少于{SHORTEST_QUOTE}个字")
        return value


class Clarification(TrimmedModel):
    review_version: Version = Field(..., description="所依据的审查意见版本号，应为最新一版，并附有文字阅读者的发现。")
    questions: list[Question] = Field(..., min_length=1, max_length=MOST_QUESTIONS, description=(
        "向供应商提出的问题。报价计算不一致和审查意见中每项需关注的发现都要有问题，引文与该发现的引文相同或互相包含。"))
    drafted_by: str = Field("agent", description="起草人，自由填写。")


class ClarificationToSend(TrimmedModel):
    clarification_version: Version = Field(..., description="要发出的澄清函版本号，应为最新一版。")
    sent_by: StaffId = Field(..., description="发出澄清函的采购部员工编号，例如 LCE-1102。")


def _rules_of(finding: dict) -> set:
    """The tender rules a finding names, or 无 when it names none."""
    return {f"ZBR-{n}" for n in re.findall(r"ZBR-([1-8])(?!\d)", str(finding.get("rule") or "").upper())} or {NO_RULE}


def _days(v) -> str:
    return f"{int(v)}日"


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "澜川集团（模拟）的采购系统。它保存公司的招标管理办法（ZBR-1 至 ZBR-8，每一条的条文和系统衡量的内容），公司作为采购方"
        "发起的招标项目（最高限价、资格证明文件、投标保证金、投标有效期、交货期、投标截止时间、付款条件和技术要求），以及供应商"
        "递交的投标文件（开标时登记的数字、投标函、商务偏离表、技术响应、报价明细和供应商附言的原文）。对一份投标文件，一次读取"
        "即按办法衡量每一条，结果放在 added_by_the_company 之下。保存的审查意见和澄清函都是草稿。发出澄清函、作出审查结论、"
        "定标或终止招标是变更，由具名的员工依招标办理流程（ZBL-1 至 ZBL-5）作出，不合流程的予以拒绝。发出函件是模拟的，没有任何"
        "内容离开本服务。这里没有任何操作会评分、把决定通知供应商、签署合同或修改投标文件的内容。"))
    st = ctx.store

    def d() -> dict:
        return st.data

    bid_p = Path(..., description="投标文件编号，例如 LCB-6201。")

    tender_p = Path(..., description="招标项目编号，例如 LCT-6101。")

    def bid_or_404(bid_id: str, ending: str = "没有读取其他记录，也未保存任何内容。") -> dict:
        key = bid_id.strip().upper()
        b = d().get("pc_bids", {}).get(key)
        if b is None:
            raise not_found("投标文件", key, f"采购系统中没有这份投标文件。{ending}")
        return b

    def tender_or_404(tender_id: str, ending: str = "没有读取其他记录，也未保存任何内容。") -> dict:
        key = tender_id.strip().upper()
        t = d()["pc_tenders"].get(key)
        if t is None:
            raise not_found("招标项目", key, f"采购系统中没有这个招标项目。{ending}")
        return t

    def rules() -> list:
        return list(d().get("pc_rules", {}).values())

    def line_sum(b) -> float:
        return round(sum(float(x["amount"]) for x in (b.get("price_schedule") or {}).get("lines") or []), 2)

    def measure(b, t, r) -> dict:
        bid, reg_ = b["id"], b.get("registered") or {}
        rid = r["id"]
        base = {"rule": rid, "title": r["title"], "facts": {}}

        def out(standing, source, sentence, **facts):
            return {**base, "standing": standing, "source": source, "sentence": sentence, "facts": facts}

        if rid == "ZBR-1":
            sub, dl = b["submitted_at"], t["deadline"]
            minutes = int((datetime.fromisoformat(sub) - datetime.fromisoformat(dl)).total_seconds() // 60)
            facts = {"submitted_at": sub, "deadline": dl}
            if minutes > 0:
                return out(LATE, f"{bid} 递交时间", f"投标文件于{cn_time(sub)}递交，投标截止时间为{cn_time(dl)}，"
                                                    f"晚于截止时间{minutes}分钟，属于逾期递交。", **facts, minutes_late=minutes)
            if minutes == 0:
                return out(COMPLIANT, f"{bid} 递交时间", f"投标文件于{cn_time(sub)}递交，恰为投标截止时间，属于按时递交，符合。", **facts)
            return out(COMPLIANT, f"{bid} 递交时间", f"投标文件于{cn_time(sub)}递交，在投标截止时间{cn_time(dl)}之前，符合。", **facts)
        if rid == "ZBR-2":
            wanted, got = t["required_documents"], reg_.get("documents") or []
            lacking = [x for x in wanted if x not in got]
            if lacking:
                return out(MISSING, f"{bid} 资格证明文件", f"招标文件列明的资格证明文件中，{joined(lacking)}未登记收到，属于未提交。",
                           lacking=lacking)
            return out(COMPLIANT, f"{bid} 资格证明文件",
                       f"招标文件列明的{len(wanted)}项资格证明文件（{'、'.join(wanted)}）均已登记收到，符合。", lacking=[])
        if rid == "ZBR-3":
            bond, need = reg_.get("bond") or {}, t["bond"]
            if not bond.get("amount"):
                return out(MISSING, f"{bid} 投标保证金", "开标时没有登记投标保证金，属于未提交。")
            amount, form = float(bond["amount"]), bond.get("form")
            facts = {"amount": amount, "form": form}
            if amount < need["amount"]:
                return out(NOT_MET, f"{bid} 投标保证金", f"投标保证金为{yuan(amount)}，低于招标文件规定的{yuan(need['amount'])}，不符合。",
                           **facts)
            if form not in need["forms"]:
                return out(NOT_MET, f"{bid} 投标保证金", f"投标保证金以{form}形式提交，不在招标文件允许的形式（{joined(need['forms'])}）"
                                                       "之内，不符合。", **facts)
            how = f"恰为规定金额{yuan(need['amount'])}" if amount == need["amount"] else f"不低于规定金额{yuan(need['amount'])}"
            return out(COMPLIANT, f"{bid} 投标保证金", f"投标保证金为{yuan(amount)}，{how}，以{form}形式提交，在允许的形式之内，符合。",
                       **facts)
        if rid in ("ZBR-4", "ZBR-7"):
            key, need, said = (("validity_days", t["validity_days"], "投标有效期") if rid == "ZBR-4" else
                               ("delivery_days", t["delivery_days"], "交货期"))
            v = reg_.get(key)
            if v is None:
                return out(MISSING, f"{bid} 投标函", f"开标时没有登记{said}，属于未提交。")
            facts = {key: v, "required": need}
            if rid == "ZBR-4":
                if v < need:
                    return out(NOT_MET, f"{bid} 投标函", f"{said}为{_days(v)}，少于招标文件规定的{_days(need)}，不符合。", **facts)
                edge = f"恰为招标文件规定的下限{_days(need)}" if v == need else f"不少于招标文件规定的{_days(need)}"
            else:
                if v > need:
                    return out(NOT_MET, f"{bid} 投标函", f"{said}为{_days(v)}，长于招标文件规定的{_days(need)}，不符合。", **facts)
                edge = f"恰为招标文件规定的上限{_days(need)}" if v == need else f"不超过招标文件规定的{_days(need)}"
            return out(COMPLIANT, f"{bid} 投标函", f"{said}为{_days(v)}，{edge}，符合。", **facts)
        if rid == "ZBR-5":
            total, lines = float(reg_["total"]), line_sum(b)
            facts = {"total": total, "line_total": lines, "difference": round(abs(total - lines), 2)}
            if abs(total - lines) < 0.005:
                return out(COMPLIANT, f"{bid} 投标函", f"投标函所列投标总价为{yuan(total)}，与报价明细各行金额之和{yuan(lines)}一致，符合。",
                           **facts)
            return out(MISMATCH, f"{bid} 投标函；{bid} 报价明细",
                       f"投标函所列投标总价为{yuan(total)}，报价明细各行金额之和为{yuan(lines)}，两者相差{yuan(abs(total - lines))}。{NEITHER}",
                       **facts)
        if rid == "ZBR-6":
            total, ceiling = float(reg_["total"]), float(t["ceiling"])
            facts = {"total": total, "ceiling": ceiling}
            if total > ceiling:
                return out(OVER, f"{bid} 投标函", f"投标函所列投标总价为{yuan(total)}，超出最高限价{yuan(ceiling)}，"
                                                f"高出{yuan(total - ceiling)}。", **facts)
            if total == ceiling:
                return out(COMPLIANT, f"{bid} 投标函", f"投标函所列投标总价为{yuan(total)}，恰为最高限价，符合。", **facts)
            return out(COMPLIANT, f"{bid} 投标函", f"投标函所列投标总价为{yuan(total)}，在最高限价{yuan(ceiling)}之内，符合。", **facts)
        n = int(reg_.get("declared_deviations") or 0)
        if n:
            return out(DECLARED, f"{bid} 商务偏离表", f"开标时登记商务偏离表声明偏离{n}项，属于有声明偏离。", declared=n)
        return out(COMPLIANT, f"{bid} 商务偏离表", "开标时登记商务偏离表没有声明偏离，符合。系统不阅读投标文件的文字。", declared=0)

    def whole(b: dict) -> dict:
        today = st.settings.company_today.isoformat()
        t = d()["pc_tenders"][b["tender_id"]]
        measures = [measure(b, t, r) for r in rules()]
        may_disagree = [{"rule": m["rule"], "records": [f"{b['id']} 投标函", f"{b['id']} 报价明细"],
                         "sentence": m["sentence"] + "系统不阅读投标函和报价明细的文字。"}
                        for m in measures if m["standing"] == MISMATCH]
        texts = [{"rule": m["rule"], "title": m["title"], "text": d()["pc_rules"][m["rule"]]["text"]}
                 for m in measures if m["standing"] != COMPLIANT]
        sp = counterparty_of(d(), b["supplier_id"]) or {}
        entity = entity_of(d(), t["entity_id"]) or {}
        return {**received_only(b, DRAFTS), "added_by_the_company": {
            "day_of_the_review": cn_date(today),
            "tender": {"id": t["id"], "title": t["title"], "ceiling": t["ceiling"], "deadline": t["deadline"],
                       "deadline_written_out": cn_time(t["deadline"]),
                       "officer": named(d(), t["officer_id"])},
            "supplier": {"id": sp.get("id"), "name": sp.get("name"), "role": sp.get("role")},
            "entity": {"id": entity.get("id"), "name": entity.get("name")},
            "received_by": named(d(), b["received_by"]),
            "submitted_written_out": cn_time(b["submitted_at"]),
            "line_total": line_sum(b),
            "rule_measures": measures,
            "standing_by_rule": {m["rule"]: m["standing"] for m in measures},
            "records_that_may_disagree": may_disagree,
            "rule_text": texts,
        }}

    def record_as_held(ident: str) -> dict | None:
        prefix = ident.split("-")[0]
        if prefix == "LCB":
            b = d().get("pc_bids", {}).get(ident)
            return as_held(b, DRAFTS) if b else None
        if prefix == "LCT":
            return d().get("pc_tenders", {}).get(ident)
        if prefix == "ZBR":
            return d().get("pc_rules", {}).get(ident)
        if prefix == "ZBL":
            return d()["pc_procedures"].get(ident)
        if prefix == "LCQ":
            return d()["pc_letters"].get(ident)
        if prefix == "LCP":
            return counterparty_of(d(), ident)
        if prefix == "LCE":
            return employee_of(d(), ident)
        if prefix == "LCG":
            return entity_of(d(), ident)
        return None

    # ------------------------------------------------------------ from a bid to an award
    def standings(b: dict) -> dict:
        """rule -> its measure, taken again from the registered figures."""
        t = d()["pc_tenders"][b["tender_id"]]
        return {r["id"]: measure(b, t, r) for r in rules()}

    def supplier_name(b: dict) -> str:
        return counterparty_of(d(), b["supplier_id"])["name"]

    def total_of(b: dict) -> float:
        return float(b["registered"]["total"])

    def bids_of(tender_id: str) -> list:
        return [b for b in d()["pc_bids"].values() if b["tender_id"] == tender_id]

    def passed_beside(b: dict) -> dict | None:
        """Another bid of the same supplier to the same tender that has passed, or None."""
        return next((x for x in bids_of(b["tender_id"]) if x["id"] != b["id"] and x["supplier_id"] == b["supplier_id"]
                     and x["status"] == PASSED), None)

    def closed(b: dict) -> str:
        """Why nothing more can be decided or asked on a bid: it has its conclusion, or its tender is over."""
        for entry in entries(d(), "pc_bid_decisions", b["id"]):
            return (f"{b['id']} 已于{cn_date(entry['decided_on'])}作出审查结论：{entry['outcome']}。依 ZBL-1，每份投标文件只作出一次"
                    "审查结论")
        t = d()["pc_tenders"][b["tender_id"]]
        return "" if t["status"] == OPENED else f"招标项目 {t['id']} {t['status']}，依 ZBL-1，{b['id']} 不再作出审查结论，也不再澄清"

    def already_asked(b: dict) -> str:
        letter = sent_letter(d(), b["id"])
        return (f"{b['id']} 已于{cn_date(letter['dated'])}发出澄清函 {letter['id']}。依 ZBL-3，每份投标文件澄清一次"
                if letter else "")

    def open_points(b: dict, version: dict, measured: dict) -> list:
        """What a clarification must ask about: a total that differs from its price lines, and each finding 需关注."""
        points = []
        if measured["ZBR-5"]["standing"] == MISMATCH:
            points.append({"mismatch": True, "rules": {"ZBR-5"}, "quote": "", "says": f"{b['id']} 的投标总价与报价明细合计不一致（ZBR-5）"})
        for f in version.get("findings") or []:
            if f["mark"] == "需关注":
                named_rules = _rules_of(f)
                by = "" if named_rules == {NO_RULE} else f"（{'、'.join(sorted(named_rules))}）"
                quote = visible(f["quote"])
                points.append({"mismatch": False, "rules": named_rules, "quote": quote, "says": f"需关注的发现“{quote}”{by}"})
        return points

    def texts_of(b: dict) -> list:
        return [s["text"] for s in b["sections"]] + [b["price_schedule"]["note"], b["cover_note"]["says"]]

    def asked_about(b: dict, point: dict, questions: list) -> bool:
        """Whether a question of a letter takes up an open point. A mismatch is taken up by asking which figure stands,
        and so is a finding on it. Any other finding is taken up by a question that quotes the same words; where the
        finding quotes another record, such as the tender, by a question on the same rule."""
        if "ZBR-5" in point["rules"] and any(q["rule"] == "ZBR-5" and q["asks_for"] == CONFIRM for q in questions):
            return True
        if point["mismatch"]:
            return False
        quote = point["quote"]
        if quote and any(q["quote"] in quote or quote in q["quote"] for q in questions):
            return True
        elsewhere = not quote or not any(quote in text for text in texts_of(b))
        return elsewhere and any(q["rule"] in point["rules"] for q in questions)

    def registered_answer(b: dict) -> tuple:
        """(the clarification sent on the bid, the supplier's answer to it, the word registered for the answer)."""
        letter = sent_letter(d(), b["id"])
        answer = answer_to(d(), letter["id"]) if letter else None
        return letter, answer, answer["registered_answer"] if answer else ""

    def against_passing(b: dict, version: dict) -> list:
        """Every reason of ZBL-1 for which the bid cannot pass, on this version of its review."""
        measured, bid, why = standings(b), b["id"], []
        letter, answer, word = registered_answer(b)
        by = "依 ZBL-1 不得通过审查"
        unmet = [f"{rule} 为{m['standing']}" for rule, m in measured.items() if m["standing"] not in (COMPLIANT, MISMATCH)]
        if unmet:
            why.append(f"系统衡量 {bid} 的 {'、'.join(unmet)}。{by}")
        if measured["ZBR-5"]["standing"] == MISMATCH and word != BY_THE_LETTER:
            facts = measured["ZBR-5"]["facts"]
            why.append(f"{bid} 的投标总价{yuan(facts['total'])}与报价明细合计{yuan(facts['line_total'])}相差{yuan(facts['difference'])}，"
                       f"尚无供应商以投标函为准的书面确认。{by}")
        found = [p for p in open_points(b, version, measured) if not p["mismatch"]]
        if answer is None and found:
            why.append(f"{bid} 的审查意见第{version['version']}版有需关注的发现，尚无供应商的澄清答复。{by}")
        elif answer is None and letter:
            why.append(f"{bid} 的澄清函 {letter['id']} 尚未得到供应商答复。{by}")
        if answer and word == DEVIATES:
            why.append(f"供应商在 {answer['id']} 中确认 {bid} 存在未声明的偏离。{by}")
        other = passed_beside(b)
        if other:
            why.append(f"{supplier_name(b)}对 {b['tender_id']} 的另一份投标文件 {other['id']} 已通过审查。依 ZBL-1，同一供应商只能有一份"
                       "投标文件通过审查")
        return why

    def left_to_the_head(b: dict) -> list:
        """The findings 需关注 of the latest review that the answered letter did not ask about. A bid is asked about once,
        so by ZBL-1 the head of procurement settles them. None when the answer itself confirms a deviation."""
        letter, answer, word = registered_answer(b)
        if answer is None or word == DEVIATES:
            return []
        return [p for p in open_points(b, b[DRAFTS_FIELD][-1], standings(b))
                if not p["mismatch"] and not asked_about(b, p, letter["questions"])]

    def said_of_the_head(b: dict, late: list) -> str:
        letter = registered_answer(b)[0]
        return (f"{b['id']} 的审查意见第{b[DRAFTS_FIELD][-1]['version']}版中，{joined(p['says'] for p in late)}没有在澄清函 {letter['id']} "
                f"中询问，而每份投标文件只澄清一次。依 ZBL-1，由{called(head_of(d(), DEPARTMENT))}对照原文核实并写明处理理由后作出审查结论")

    def grounds_held(b: dict) -> list:
        """The grounds of ZBL-2 on which the bid can be rejected."""
        word = registered_answer(b)[2]
        late = any("ZBR-8" in p["rules"] for p in left_to_the_head(b))
        held = []
        for rule, m in standings(b).items():
            if m["standing"] == MISMATCH:
                stands = word not in ("", BY_THE_LETTER)
            else:
                stands = m["standing"] != COMPLIANT or (rule == "ZBR-8" and (word == DEVIATES or late))
            if stands:
                held.append(rule)
        return held + (["ZBL-1"] if passed_beside(b) else [])

    def against_grounds(b: dict, grounds: list) -> list:
        held, measured, why = grounds_held(b), standings(b), []
        for rule in grounds:
            if rule in held:
                continue
            if rule == "ZBL-1":
                why.append(f"{supplier_name(b)}对 {b['tender_id']} 没有其他通过审查的投标文件。依 ZBL-2，不得以 ZBL-1 否决 {b['id']}")
            elif measured[rule]["standing"] == MISMATCH:
                word = registered_answer(b)[2]
                state = "供应商已确认以投标函为准" if word == BY_THE_LETTER else "尚未经供应商澄清"
                why.append(f"{b['id']} 的报价计算不一致{state}。依 ZBL-2，不得以 ZBR-5 否决")
            else:
                why.append(f"系统衡量 {b['id']} 的 {rule} 为{COMPLIANT}。依 ZBL-2，不得以 {rule} 否决")
        return why

    def not_of_procurement(person: dict, rule: str, what: str) -> list:
        return [] if is_of(person, DEPARTMENT) else [f"{called(person)}不是采购部人员。依 {rule}，{what}"]

    def lying(t: dict) -> dict:
        """Where a tender stands: its bids without a conclusion, those that passed, the suppliers and the lowest."""
        bids = bids_of(t["id"])
        passed = [b for b in bids if b["status"] == PASSED]
        return {"waiting": [b["id"] for b in bids if b["status"] == WAITING], "passed": passed,
                "suppliers": list(dict.fromkeys(b["supplier_id"] for b in passed)),
                "lowest": min((total_of(b) for b in passed), default=None)}

    def awards(amount: float) -> dict:
        """Who awards a tender at this sum."""
        return head_of(d(), DEPARTMENT if amount <= AWARD_LIMIT else GENERAL_OFFICE)

    def passed_count(state: dict) -> str:
        names = [counterparty_of(d(), s)["name"] for s in state["suppliers"]]
        return f"只有{len(names)}家（{'、'.join(names)}）" if names else "为0家"

    def pending(t: dict, state: dict, rule: str, what: str) -> str:
        return (f"{t['id']} 的投标文件 {'、'.join(state['waiting'])} 尚无审查结论。依 {rule}，全部投标文件都有审查结论后方可{what}")

    def bid_progress(b: dict) -> dict:
        reviews = b.get(DRAFTS_FIELD) or []
        last = reviews[-1] if reviews else None
        letter, answer, _ = registered_answer(b)
        concluded = entries(d(), "pc_bid_decisions", b["id"])
        if closed(b):
            why = []
        elif last is None or last.get("findings") is None:
            why = [f"{b['id']} 还没有可以依据的审查意见：最新一版须附有文字阅读者的发现（ZBL-1）"]
            why += against_passing(b, last or {"version": 0})
        else:
            why = against_passing(b, last)
        late = [] if closed(b) else left_to_the_head(b)
        return {
            "bid_id": b["id"], "supplier": {"id": b["supplier_id"], "name": supplier_name(b)}, "total": total_of(b),
            "status": b["status"],
            "rules_not_met": {rule: m["standing"] for rule, m in standings(b).items() if m["standing"] != COMPLIANT},
            "latest_review": None if last is None else {
                "version": last["version"], "has_findings": last.get("findings") is not None,
                "findings_by_mark": {mark: sum(f["mark"] == mark for f in last.get("findings") or []) for mark in FINDING_MARKS}},
            "saved_clarifications": entries(d(), "pc_clarifications", b["id"]),
            "clarification_sent": letter, "answer_received": answer,
            "in_the_way_of_passing": why, "left_to_the_head": [said_of_the_head(b, late) + "。"] if late else [],
            "grounds_for_rejection": [] if closed(b) else grounds_held(b),
            "conclusion": concluded[0] if concluded else None}

    def tender_step(t: dict, state: dict) -> tuple:
        """(what comes next for the tender, in one sentence; the employee who decides it, or None)."""
        manager = head_of(d(), DEPARTMENT)
        for entry in entries(d(), "pc_tender_decisions", t["id"]):
            by = employee_of(d(), entry["decided_by"])
            won = f"，中标的投标文件为 {entry['bid_id']}" if entry["bid_id"] else ""
            return f"{t['id']} 已由{called(by)}于{cn_date(entry['decided_on'])}{entry['outcome']}{won}。", None
        if state["waiting"]:
            late = [b["id"] for b in bids_of(t["id"]) if b["id"] in state["waiting"] and left_to_the_head(b)]
            also = f"{'、'.join(late)} 有澄清函没有询问的需关注发现，依 ZBL-1 由{called(manager)}作出审查结论。" if late else ""
            return (f"{pending(t, state, 'ZBL-4', '定标')}。通过审查由采购部人员作出，否决投标由{called(manager)}作出。{also}"), None
        if len(state["suppliers"]) < 2:
            return (f"{t['id']} 通过审查的供应商{passed_count(state)}，少于两家。依 ZBL-5 不得定标，由{called(manager)}终止招标。"), manager
        who = awards(state["lowest"])
        return (f"{t['id']} 通过审查的供应商有{len(state['suppliers'])}家，最低的投标总价为{yuan(state['lowest'])}。"
                f"依 ZBL-4，由{called(who)}定标。"), who

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/tender-rules", "get_tender_rules", "读取招标管理办法 ZBR-1 至 ZBR-8",
         "读取审查投标文件所依据的公司招标管理办法：ZBR-1 至 ZBR-8，每一条给出编号、名称、条文、系统据以衡量的内容，以及不符合时"
         "系统给出的标记（逾期递交、未提交、不符合、报价计算不一致、超出最高限价、有声明偏离；符合的标记为符合）。只读，不衡量任何"
         "投标文件：投标文件的衡量由审查读取完成。")
    def get_tender_rules():
        items = rules()
        return listing(items, sentence=f"招标管理办法共{len(items)}条，为 {items[0]['id']} 至 {items[-1]['id']}。")

    @reg(app, "get", "/tenders", "list_tenders", "列出招标项目",
         "列出公司作为采购方发起的招标项目：编号、名称、采购主体、负责的采购专员、状态、最高限价、要求的资格证明文件、投标保证金的"
         "金额和允许的形式、投标有效期天数、交货期天数、投标截止时间、付款条件和技术要求的原文。不带筛选条件，只读，不改变任何记录。")
    def list_tenders():
        items = list(d().get("pc_tenders", {}).values())
        return listing(items, sentence=f"采购系统中有{len(items)}个招标项目。")

    @reg(app, "get", "/bids", "list_bids", "列出投标文件",
         "列出采购系统收到的投标文件，按收到的原样给出：编号、所投的招标项目、供应商、登记收件的员工、递交时间、状态、开标时登记的"
         "数字、各部分原文、报价明细和供应商附言。可按招标项目和供应商筛选。不衡量任何一条，不评分、不排序，也不显示已保存的审查意见"
         "（drafts_on_file 只给出数量）。没有符合条件的投标文件时返回空列表和一句说明。只读。")
    def list_bids(tender_id: str | None = Query(None, description="只列出对这个招标项目的投标，例如 LCT-6101。"),
                  supplier_id: str | None = Query(None, description="只列出这家供应商的投标，例如 LCP-201。")):
        t, s = (tender_id or "").strip().upper(), (supplier_id or "").strip().upper()
        items = [received_only(b, DRAFTS) for b in d().get("pc_bids", {}).values()
                 if (not t or b["tender_id"] == t) and (not s or b["supplier_id"] == s)]
        return listing(items, sentence=f"找到{len(items)}份投标文件。" if items else "采购系统中没有符合条件的投标文件。")

    @reg(app, "get", "/bids/{bid_id}", "get_bid", "读取一份投标文件（收到的原样）",
         "按收到的原样读取一份投标文件：编号、所投的招标项目、供应商、登记收件的员工、递交时间、状态、币种；registered 中开标时"
         "登记的投标总价、投标有效期天数、交货期天数、投标保证金的金额和形式、收到的资格证明文件和商务偏离表声明的偏离项数；"
         "sections 中投标函、商务偏离表和技术响应各部分的原文；price_schedule 中报价明细各行和附注原文；cover_note 中供应商附言的"
         "日期和原文。这里不衡量任何一条：审查读取才按办法衡量。已保存的审查意见不在此读取中，drafts_on_file 只给出数量。系统中"
         "没有的编号返回 404，并写明该编号。")
    def get_bid(bid_id: str = bid_p):
        return received_only(bid_or_404(bid_id), DRAFTS)

    @reg(app, "get", "/bids/{bid_id}/review", "get_bid_review", "读取一份投标文件及其按办法衡量的结果",
         "一次读取一份投标文件的全部内容，并按招标管理办法衡量每一条。先是收到的原样，然后在 added_by_the_company 之下给出："
         "审查日期；所投的招标项目（编号、名称、最高限价、投标截止时间和负责的采购专员）；供应商；采购主体；登记收件的员工；递交时间；"
         "报价明细各行金额之和；rule_measures，即 ZBR-1 至 ZBR-8 每条一项，含标记（符合、逾期递交、未提交、不符合、报价计算不一致、"
         "超出最高限价、有声明偏离）、一句说明、出处和数字；records_that_may_disagree，即仅凭数字就能看出两处记录可能不一致之处"
         "（投标总价与报价明细合计不同），含条目、两处记录和一句说明；rule_text，即每条不符合的办法条文。数字恰在界限上时，说明写明"
         "落在哪一边。系统不阅读任何人写的文字：各部分原文、报价附注和供应商附言都按收到的原样给出。此读取不评分、不排序，不接受或"
         "否决投标，也不联系供应商。系统中没有的编号返回 404，并写明该编号。")
    def get_bid_review(bid_id: str = bid_p):
        return whole(bid_or_404(bid_id))

    @reg(app, "get", "/records/read", "read_procurement_records", "按编号读取采购相关记录的原样",
         "按编号一次读取至多 40 条记录，每条按系统保存的原样给出，不做任何衡量，也不含已保存的草稿：投标文件（LCB-）、招标项目"
         "（LCT-）、招标管理办法条目（ZBR-）、招标办理流程条目（ZBL-）、供应商函件（LCQ-）、往来单位（LCP-）、员工（LCE-）和法人主体"
         "（LCG-）。每一项给出编号、记录类别和记录本身。系统中没有的编号列在 not_held 之下，其余编号照常读取。只读。")
    def read_procurement_records(ids: str = Query(..., min_length=1, description=(
            "要读取的编号，用逗号或空格分隔，例如 LCB-6201, LCT-6101, ZBR-4。"))):
        asked = []
        for ident in ids.replace("，", " ").replace("、", " ").replace(",", " ").split():
            ident = ident.strip().upper().strip(".;。；")
            if ident and ident not in asked:
                asked.append(ident)
        if not asked or len(asked) > MOST_IDS:
            raise HTTPException(422, f"请给出 1 至 {MOST_IDS} 个编号，实际给出 {len(asked)} 个。未读取任何内容。")
        items, missing = [], []
        for ident in asked:
            r = record_as_held(ident)
            if r is None:
                missing.append(ident)
            else:
                items.append({"id": ident, "record": PREFIXES.get(ident.split("-")[0], ""), "held": r})
        sentence = f"读取了{len(items)}条记录。" + (f"系统中没有：{joined(missing)}。" if missing else "")
        return listing(items, not_held=missing, sentence=sentence)

    @reg(app, "get", "/bids/{bid_id}/reviews", "list_bid_reviews", "列出一份投标文件已保存的审查意见",
         "读取一份投标文件上已保存的全部审查意见，按保存先后排列，每份给出版本号、起草人、保存时间、各行（办法条目、记录所示、出处、"
         "标记、办法条文）、提议、摘要，以及保存时附带的文字阅读者的发现。审查意见是给采购专员的草稿，不是评标结论。没有保存时返回"
         "空列表和一句说明。系统中没有的编号返回 404，并写明该编号。")
    def list_bid_reviews(bid_id: str = bid_p):
        b = bid_or_404(bid_id)
        items = b.get(DRAFTS_FIELD, [])
        return listing(items, bid_id=b["id"], sentence=(
            f"{b['id']} 上已保存{len(items)}份审查意见。" if items else f"{b['id']} 上还没有保存审查意见。"))

    @reg(app, "post", "/bids/{bid_id}/reviews", "save_bid_review", "保存一份投标文件审查意见给采购专员（草稿）",
         "保存一份投标文件的审查意见：每条招标管理办法一行，每行写明办法条目、记录所示、出处、标记（" + "、".join(MARKS) + "）和"
         "办法条文；然后是提议（" + "；".join(PROPOSALS) + "），可选的摘要，以及可选的文字阅读者的发现，每项写明记录、照抄的原文、"
         "标记（" + "、".join(FINDING_MARKS) + "）、说明和办法条目。这是草稿：连同起草人、时间和版本号一起保存，较早的版本保留。"
         "它不改变任何其他内容：不评分，不排序，不接受或否决投标，不确定中标人，不联系供应商，投标文件保持原样。"
         + BODY_CAUSES + "，标记或提议不在上述"
         "用语之内、必填字段为空白、或一行也没有发送时，返回 422，不保存任何内容。系统中没有的编号返回 404，不保存任何内容。")
    def save_bid_review(body: Review, bid_id: str = bid_p):
        b = bid_or_404(bid_id)
        payload = {"bid_id": b["id"], "rows": [x.model_dump() for x in body.rows], "proposal": body.proposal,
                   "summary": body.summary}
        if body.findings is not None:
            payload["findings"] = [x.model_dump() for x in body.findings]
        v = st.add_draft(b, DRAFTS_FIELD, payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "bid_id": b["id"], "draft": v,
                "message": f"第{v['version']}版审查意见已作为草稿保存在 {b['id']} 上。投标文件本身保持原样。"}

    @reg(app, "get", "/procedures", "get_tender_procedures", "读取招标办理流程 ZBL-1 至 ZBL-5",
         "读取从一份投标文件到定标所遵循的公司招标办理流程：ZBL-1 审查结论、ZBL-2 否决投标、ZBL-3 澄清、ZBL-4 定标、ZBL-5 终止招标。"
         "每一条给出编号、名称、条文、不满足时的标记和系统据以核对的内容，包括由谁作出、金额界限和答复期限。衡量投标文件的办法 ZBR-1 至"
         " ZBR-8 由 get_tender_rules 读取。只读，不作出任何决定。")
    def get_tender_procedures():
        items = list(d()["pc_procedures"].values())
        return listing(items, sentence=f"招标办理流程共{len(items)}条，为 {items[0]['id']} 至 {items[-1]['id']}。")

    @reg(app, "get", "/tenders/{tender_id}/progress", "get_tender_progress", "读取一个招标项目的办理进度",
         "读取一个招标项目从审查到定标的进度。bids 中每份投标文件一项：供应商、投标总价、状态、重新衡量后不符合的条目、最新一版审查意见的"
         "版本号和各标记的发现数量、已保存的澄清函、已发出的澄清函和供应商的答复、in_the_way_of_passing（依 ZBL-1 尚不能通过审查的每个"
         "原因）、left_to_the_head（澄清函没有询问的需关注发现，依 ZBL-1 由采购部经理核实并作出审查结论）、grounds_for_rejection（依 ZBL-2 可以作为"
         "否决依据的条目）和已作出的审查结论。然后给出尚无结论的投标文件、通过审查的"
         "投标文件和供应商家数、最低的投标总价、下一步的一句说明、有权作出该决定的员工，以及已作出的定标或终止招标的决定。供应商主动递交的"
         "函件列在 unasked_letters 之下，依 ZBL-3 不予采纳，不改变任何数字。只读。系统中没有的编号返回 404，并写明该编号。")
    def get_tender_progress(tender_id: str = tender_p):
        t = tender_or_404(tender_id)
        state = lying(t)
        sentence, who = tender_step(t, state)
        decided = entries(d(), "pc_tender_decisions", t["id"])
        return {"tender_id": t["id"], "title": t["title"], "status": t["status"], "ceiling": t["ceiling"],
                "officer": named(d(), t["officer_id"]), "bids": [bid_progress(b) for b in bids_of(t["id"])],
                "without_a_conclusion": state["waiting"],
                "passed": [{"bid_id": b["id"], "supplier": supplier_name(b), "total": total_of(b)} for b in state["passed"]],
                "suppliers_passed": len(state["suppliers"]), "lowest_total": state["lowest"],
                "decided_by_whom": None if who is None else {"id": who["id"], "name": who["name"], "title": who["title"]},
                "decision": decided[0] if decided else None,
                "unasked_letters": [x for x in d()["pc_letters"].values()
                                    if x["tender_id"] == t["id"] and x["direction"] == RECEIVED and not x["answers"]],
                "sentence": sentence}

    def letter_standing(x: dict) -> str:
        if x["direction"] == SENT:
            answer = answer_to(d(), x["id"])
            return f"供应商已以 {answer['id']} 答复。" if answer else f"等待供应商答复，答复期限为{cn_date(x['answer_due'])}。"
        if x["answers"]:
            return f"对澄清函 {x['answers']} 的答复，登记为“{x['registered_answer']}”。"
        return "供应商在开标后主动递交，依 ZBL-3 不予采纳，投标文件的登记数字不变。"

    @reg(app, "get", "/supplier-letters", "list_supplier_letters", "列出与供应商往来的函件",
         "列出就投标文件与供应商往来的函件（LCQ-），按登记先后排列：公司发出的澄清函，含所问的问题、发出人、日期和答复期限；供应商的来函，"
         "含收到日期、所答复的澄清函、采购专员登记的答复（以投标函为准、存在未声明的偏离、投标文件原文不变，或主动递交）和来函原文。每封附一句"
         "standing，说明是否已答复或是否采纳。可按投标文件和方向筛选。没有符合条件的函件时返回空列表和一句说明。只读。")
    def list_supplier_letters(
            bid_id: str | None = Query(None, description="只列出就这份投标文件往来的函件，例如 LCB-6203。"),
            direction: Literal["发出", "收到"] | None = Query(None, description="只列出公司发出的或收到的函件：发出、收到。")):
        key = (bid_id or "").strip().upper()
        items = [{**x, "standing": letter_standing(x)} for x in d()["pc_letters"].values()
                 if (not key or x["bid_id"] == key) and (not direction or x["direction"] == direction)]
        return listing(items, sentence=f"找到{len(items)}封供应商函件。" if items else "采购系统中没有符合条件的供应商函件。")

    @reg(app, "post", "/bids/{bid_id}/clarifications", "save_bid_clarification", "保存一份请供应商澄清的函（草稿）",
         "就一份投标文件保存一份给供应商的澄清函，依据最新一版审查意见。每个问题写明条目、逐字照抄的投标文件原文、请求事项（" + "、".join(ASKS)
         + "）和问题。报价计算不一致须以“" + CONFIRM + "”询问，审查意见中每项需关注的发现都须有引用相同原文的问题。这是草稿：连同起草人、"
         "时间和版本号一起保存，不发出，也不改变任何其他内容。以下情形返回 409，不保存任何内容：投标文件已有审查结论，招标项目已定标或已终止，"
         "已发出过澄清函，还没有保存审查意见，所依据的不是最新一版或该版没有附发现；请求补交文件、调整报价或变更投标内容（ZBL-3）；在没有报价计算不一致时请求确认"
         "以哪一处为准；就已符合又没有需关注发现的条目提问；有应询问的事项没有问题（写明是哪一项）。"
         + BODY_CAUSES + "，" + VERSION_CAUSES + "，没有写问题或问题超过" + str(MOST_QUESTIONS)
         + "个，引文少于" + str(SHORTEST_QUOTE) + "个字或不是投标文件的原文，"
         "条目不是 ZBR-1 至 ZBR-8 或“无”，请求事项不在上述用语之内，或必填字段为空白时返回 422，系统中没有的编号返回 404，均不保存任何内容。")
    def save_bid_clarification(body: Clarification, bid_id: str = bid_p):
        with st.lock:
            b = bid_or_404(bid_id, NOTHING_SAVED)
            refuse_if([r for r in (closed(b) or already_asked(b),) if r], NOTHING_SAVED)
            version = latest_or_409(b["id"], b.get(DRAFTS_FIELD) or [], body.review_version, "审查意见", rule="ZBL-3",
                                    ending=NOTHING_SAVED)
            questions = [q.model_dump() for q in body.questions]
            for n, q in enumerate(questions, 1):
                if not any(q["quote"] in text for text in texts_of(b)):
                    raise HTTPException(422, f"第{n}个问题的引文“{q['quote']}”不是 {b['id']} 的原文。引文应逐字照抄投标函、商务偏离表、"
                                             f"技术响应、报价附注或供应商附言。{NOTHING_SAVED}")
            measured, why = standings(b), []
            points = open_points(b, version, measured)
            may_ask = {rule for rule, m in measured.items() if m["standing"] != COMPLIANT}.union(*(p["rules"] for p in points))
            for q in questions:
                if q["asks_for"] == "补交文件":
                    lacking = measured["ZBR-2"]["facts"].get("lacking")
                    why.append(f"{b['id']} 缺少的{joined(lacking)}不得在开标后补交（ZBR-2、ZBL-3）" if lacking else
                               f"开标后不得请 {b['id']} 的供应商补交文件（ZBL-3）")
                elif q["asks_for"] not in (EXPLAIN, CONFIRM):
                    why.append(f"{b['id']} 的投标总价为{yuan(total_of(b))}，开标后不得请供应商{q['asks_for']}（ZBL-3）")
                elif q["rule"] not in may_ask:
                    review = f"审查意见第{version['version']}版"
                    nothing = (f"{review}没有未写条目的需关注发现" if q["rule"] == NO_RULE else
                               f" {q['rule']} 衡量为{COMPLIANT}，{review}也没有涉及该条目的需关注发现")
                    why.append(f"{b['id']} 的{nothing}，没有需要澄清的事项（ZBL-3）")
                elif q["asks_for"] == CONFIRM and (q["rule"] != "ZBR-5" or measured["ZBR-5"]["standing"] != MISMATCH):
                    why.append(f"“{CONFIRM}”只用于 ZBR-5 报价计算不一致（ZBL-3）")
            for p in points:
                if not asked_about(b, p, questions):
                    how = f"，应以“{CONFIRM}”询问" if p["mismatch"] else ""
                    why.append(f"澄清函没有就{' ' if p['mismatch'] else ''}{p['says']}提出问题{how}（ZBL-3）")
            refuse_if(list(dict.fromkeys(why)), NOTHING_SAVED)
            v = st.add_draft(d()["pc_clarifications"], b["id"], {
                "bid_id": b["id"], "supplier_id": b["supplier_id"], "review_version": version["version"], "questions": questions},
                body.drafted_by)
            return {"applied": True, "kind": "draft", "bid_id": b["id"], "draft": v,
                    "message": f"第{v['version']}版澄清函已作为草稿保存在 {b['id']} 上，没有发出。投标文件本身保持原样。"}

    @reg(app, "post", "/bids/{bid_id}/clarifications/send", "send_bid_clarification", "向供应商发出一份已保存的澄清函（变更）",
         "以一名采购部员工的名义，把一份投标文件上已保存的最新一版澄清函按原文发给供应商。登记一封发出的供应商函件（LCQ-），写明发出人、日期和"
         f"答复期限（发出之日起{ANSWER_DAYS}日）。发出是模拟的，没有任何内容离开本服务。投标文件的内容和状态不变。以下情形返回 409，"
         "未发出任何内容：已发出过澄清函（每份投标文件一次），投标文件已有审查结论，招标项目已定标或已终止，还没有保存澄清函，所写版本不是最新一版，澄清函依据的"
         "审查意见不是最新一版，发出人不是采购部人员（ZBL-3）。系统中没有的投标文件或员工编号返回 404，"
         + BODY_CAUSES + "，" + PERSON_CAUSES + "，" + VERSION_CAUSES + "时返回 422。")
    def send_bid_clarification(body: ClarificationToSend, bid_id: str = bid_p):
        with st.lock:
            b = bid_or_404(bid_id, NOTHING_SENT)
            person = staff_or_404(d(), body.sent_by, NOTHING_SENT)
            refuse_if([r for r in (closed(b) or already_asked(b),) if r], NOTHING_SENT)
            saved = latest_or_409(b["id"], entries(d(), "pc_clarifications", b["id"]), body.clarification_version, "澄清函",
                                  needs_findings=False, rule="ZBL-3", ending=NOTHING_SENT)
            why, newest = [], b[DRAFTS_FIELD][-1]["version"]
            if saved["review_version"] != newest:
                why.append(f"{b['id']} 的澄清函第{saved['version']}版依据审查意见第{saved['review_version']}版，而最新一版为第{newest}版。"
                           "依 ZBL-3，请依据最新一版重新保存澄清函")
            refuse_if(why + not_of_procurement(person, "ZBL-3", "澄清函由采购部人员发出"), NOTHING_SENT)
            ident = next_letter(st)
            letter = {"id": ident, "direction": SENT, "bid_id": b["id"], "tender_id": b["tender_id"], "supplier_id": b["supplier_id"],
                      "dated": today_of(st), "sent_by": person["id"], "clarification_version": saved["version"],
                      "answer_due": d_ahead(st.settings.company_today, ANSWER_DAYS),
                      "questions": [dict(q) for q in saved["questions"]]}
            d()["pc_letters"][ident] = letter
            return applied(st, f"澄清函 {ident} 已由{called(person)}就 {b['id']} 发给{supplier_name(b)}，答复期限为"
                               f"{cn_date(letter['answer_due'])}。发出是模拟的，没有任何内容离开本服务。", bid_id=b["id"], letter=letter)

    @reg(app, "post", "/bids/{bid_id}/decision", "decide_bid", "作出一份投标文件的审查结论（变更）",
         "以一名采购部员工的名义，对一份投标文件作出审查结论：" + "或".join(OUTCOMES) + "，每份一次。系统重新衡量 ZBR-1 至 ZBR-8，不采信草稿中的"
         "标记。以下情形返回 409，写明每个原因，未变更任何内容：已有审查结论，招标项目已定标或已终止，还没有保存审查意见，所依据的不是最新一版或该版没有附发现；"
         "通过审查时，有条目不符合，报价计算不一致而没有以投标函为准的书面确认，需关注的发现尚未澄清，澄清函尚未得到答复，答复确认存在未声明的"
         "偏离，同一供应商对该项目已有一份通过审查，或审查意见有澄清函没有询问的需关注发现而作出人不是采购部经理（ZBL-1）；否决投标时，所列条目并非不符合，报价计算不一致尚未澄清或已确认以投标函为准，或"
         "作出人不是采购部经理（ZBL-2）；作出人不是采购部人员；审查意见有需关注的发现或文中指令而 note 空白。系统中没有的投标文件或员工编号"
         "返回 404。"
         + BODY_CAUSES + "，" + PERSON_CAUSES + "，" + VERSION_CAUSES + "，"
         "否决投标没有写依据、通过审查写了依据、所列依据不是 ZBR-1 至 ZBR-8 或 ZBL-1、所列依据超过" + str(len(GROUNDS)) + "条，或结论不在上述用语之内时返回 422。不通知供应商。")
    def decide_bid(body: BidDecision, bid_id: str = bid_p):
        with st.lock:
            b = bid_or_404(bid_id, NOTHING_CHANGED)
            person = staff_or_404(d(), body.decided_by)
            over = closed(b)
            if over:
                raise refusal(over)
            version = latest_or_409(b["id"], b.get(DRAFTS_FIELD) or [], body.review_version, "审查意见", rule="ZBL-1")
            manager = head_of(d(), DEPARTMENT)
            if body.outcome == PASSED:
                why = against_passing(b, version) + not_of_procurement(person, "ZBL-1", "通过审查由采购部人员作出")
                late = left_to_the_head(b)
                if late and person["id"] != manager["id"]:
                    why.append(f"{said_of_the_head(b, late)}，{called(person)}无权作出")
            else:
                why = against_grounds(b, body.grounds)
                if person["id"] != manager["id"]:
                    why.append(f"依 ZBL-2，否决投标由{called(manager)}作出，{called(person)}无权否决投标")
            refuse_if(why + note_reasons(b["id"], version, body.note, "审查意见", "ZBL-1"))
            letter, answer, _ = registered_answer(b)
            entry = keep(d(), "pc_bid_decisions", b["id"], {
                "bid_id": b["id"], "outcome": body.outcome, "grounds": body.grounds, "review_version": version["version"],
                "clarification": letter["id"] if letter else None, "answer": answer["id"] if answer else None,
                "total": total_of(b), "note": body.note, **done_by(st, "decided", person)})
            b["status"] = body.outcome
            on = f"，依据 {'、'.join(body.grounds)}" if body.grounds else ""
            return applied(st, f"{b['id']} 的审查结论为{body.outcome}{on}，由{called(person)}依据审查意见第{version['version']}版作出。"
                               "没有通知供应商。", bid_id=b["id"], status=b["status"], decision=entry)

    @reg(app, "post", "/tenders/{tender_id}/decision", "decide_tender", "对一个招标项目定标或终止招标（变更）",
         "以一名员工的名义，对一个招标项目作出一次决定：" + "或".join(TENDER_OUTCOMES) + "。定标须写明中标的投标文件，终止招标须写明理由。"
         "以下情形返回 409，写明每个原因，未变更任何内容：项目已定标或已终止；有投标文件尚无审查结论（逐一写明）；定标时，通过审查的供应商少于"
         "两家，所写的投标文件不属于该项目、没有通过审查或不是最低的投标总价（写明两个金额）；终止招标时，通过审查的供应商不少于两家；作出人不是"
         f"有权决定的人：中标金额{yuan(AWARD_LIMIT)}及以下和终止招标由采购部经理决定，超过的由总经理定标，负责该项目的采购专员不得定标"
         "（ZBL-4、ZBL-5）。系统中没有的招标项目、投标文件或员工编号返回 404。"
         + BODY_CAUSES + "，" + PERSON_CAUSES + "，"
         "决定不在上述用语之内、定标没有写投标文件、终止招标写了投标文件或没有写理由时返回 422。不通知供应商，不签署合同。")
    def decide_tender(body: TenderDecision, tender_id: str = tender_p):
        with st.lock:
            t = tender_or_404(tender_id, NOTHING_CHANGED)
            won = bid_or_404(body.bid_id, NOTHING_CHANGED) if body.outcome == AWARD else None
            person = staff_or_404(d(), body.decided_by)
            for entry in entries(d(), "pc_tender_decisions", t["id"]):
                raise refusal(f"{t['id']} 已于{cn_date(entry['decided_on'])}{entry['outcome']}。依 ZBL-4，每个招标项目只作出一次决定")
            state, why = lying(t), []
            enough = len(state["suppliers"]) >= 2
            if state["waiting"]:
                why.append(pending(t, state, "ZBL-4" if won else "ZBL-5", body.outcome))
            elif won and not enough:
                why.append(f"{t['id']} 通过审查的供应商{passed_count(state)}，少于两家。依 ZBL-5 不得定标，由采购部经理终止招标")
            elif not won and enough:
                why.append(f"{t['id']} 通过审查的供应商有{len(state['suppliers'])}家，不少于两家。依 ZBL-5 不得终止招标")
            who, rule = head_of(d(), DEPARTMENT), "ZBL-5"
            if won:
                who, rule, amount = awards(total_of(won)), "ZBL-4", total_of(won)
                if won["tender_id"] != t["id"]:
                    why.append(f"{won['id']} 是对 {won['tender_id']} 的投标，不属于 {t['id']}")
                elif won["status"] == REJECTED:
                    why.append(f"{won['id']} 的审查结论为{REJECTED}，依 ZBL-4 不得中标")
                elif won["status"] == PASSED and not state["waiting"] and amount > state["lowest"]:
                    least = "、".join(b["id"] for b in state["passed"] if total_of(b) == state["lowest"])
                    why.append(f"{won['id']} 的投标总价为{yuan(amount)}，不是最低：{least} 为{yuan(state['lowest'])}。依 ZBL-4，由投标总价最低者中标")
                if person["id"] == t["officer_id"]:
                    why.append(f"{called(person)}是负责 {t['id']} 的采购专员，依 ZBL-4 不得定标")
            if person["id"] != who["id"]:
                at_sum = (f"中标金额{yuan(amount)}{'超过' if amount > AWARD_LIMIT else '未超过'}{yuan(AWARD_LIMIT)}，" if won else "")
                why.append(f"{at_sum}依 {rule}，由{called(who)}{body.outcome}，{called(person)}无权{body.outcome}")
            refuse_if(why)
            entry = keep(d(), "pc_tender_decisions", t["id"], {
                "tender_id": t["id"], "outcome": body.outcome, "bid_id": won["id"] if won else None,
                "supplier_id": won["supplier_id"] if won else None, "amount": total_of(won) if won else None,
                "passed": [{"bid_id": b["id"], "supplier_id": b["supplier_id"], "total": total_of(b)} for b in state["passed"]],
                "note": body.note, **done_by(st, "decided", person)})
            t["status"] = AWARDED if won else ENDED
            said = (f"{t['id']} 已定标，由{supplier_name(won)}的 {won['id']} 以{yuan(total_of(won))}中标" if won else f"{t['id']} 已终止招标")
            return applied(st, f"{said}，由{called(person)}作出。没有通知供应商，也没有签署合同。", tender_id=t["id"], status=t["status"],
                           decision=entry)

    return app

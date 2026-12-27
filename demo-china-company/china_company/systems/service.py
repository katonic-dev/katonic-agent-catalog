"""Service (客服): the company's after-sales rules SHR-1 to SHR-8, the customers' service accounts, the sales orders with
the items shipped on them, the after-sales tickets with the customer's message and the staff's notes, the reviews of a
ticket saved as drafts, and what the staff do with a ticket under the procedure SHL-1 to SHL-4.

For a ticket the system measures, rule topic by rule topic, the facts the after-sales staff registered: the item's day
of delivery against its warranty, the days since delivery against the return window where a return or a refund was
registered, who bears the freight, an on-site visit against the response time of the customer's grade, a sum of
compensation against the ceiling, the earlier tickets of the same customer on the same item, whether the ticket must go
to the supervisor, and the first reply against its deadline. What it can see from the registered facts alone, a ticket
whose order belongs to another customer, it lists as records that may disagree. It reads no word a person wrote: the
customer's message and the notes are given as written. The save keeps a draft review with the rows, the proposal, the
summary, the findings of a reader of the words and a reply drafted for the customer.

Two changes are made in the name of a member of staff and rest on the latest saved review: the decision on one request of
a ticket, and the sending of the reply it holds, which is simulated. Each measures the ticket again and is refused where
the procedure forbids it. The progress read gives who may act, what stands in the way and what was done. Nothing here
pays, sends an engineer, sends anything outside the service or closes a ticket.
"""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Annotated, Literal

from fastapi import HTTPException, Path, Query
from pydantic import AfterValidator, BeforeValidator, Field, field_validator, model_validator

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import cn_date, cn_time, yuan
from ..seed_registry import counterparty_of, department_of, employee_of, entity_of, named
from ..seed_service import (ASKS, COMPENSATION, DECIDABLE, DEPARTMENT, DRAFTS_FIELD, MACHINE, OFFICER, REFUND, REPAIR, RETURN,
                            warranty_end)
from .action_shared import (BODY_CAUSES, NOTHING_CHANGED, NOTHING_SENT, PERSON_CAUSES, VERSION_CAUSES, Note, StaffId,
                            Version, applied, called, done_by, entries, head_of, keep, latest_or_409, note_reasons,
                            refusal, refuse_if, staff_or_404, today_of, visible)
from .text_shared import KEEPS_INDENT, TrimmedModel, as_held, clean_choice, joined, received_only

KEY = "service"
ORDER = 5
TITLE = "客服"
LINE = ("售后服务规定 SHR-1 至 SHR-8、办理流程 SHL-1 至 SHL-4、客户服务档案、销售订单、客户的售后工单及其原话和备注、保存为草稿的"
        "工单处理意见，以及诉求的处理和发出的回复。")
SAMPLE_READ = ("get_ticket", {"ticket_id": "LCK-7101"}, "id", "LCK-7101")

DRAFTS = {DRAFTS_FIELD: "ticket_reviews"}
TOPICS = ("SHR-1", "SHR-3", "SHR-4", "SHR-5", "SHR-6", "SHR-7", "SHR-8")
UNMEASURED = "无法衡量"
IN_WARRANTY, OUT_WARRANTY, NOT_COVERED = "在保修期内", "超出保修期", "不在保修范围"
NO_RETURN_ASKED, IN_RETURN, OUT_RETURN, NO_RETURN = "未登记退货", "在退货期限内", "超出退货期限", "不适用退货"
COMPANY_PAYS, CUSTOMER_PAYS = "公司承担", "客户承担"
NO_VISIT, VISIT_ON_TIME, VISIT_PENDING, VISIT_LATE = "未登记上门", "已按时安排", "尚在时限内", "已超过时限"
NO_SUM, UNDER, OVER = "未提出金额", "在上限之内", "超出上限"
TO_HEAD, NOT_TO_HEAD = "需交售后主管", "无需交售后主管"
REPLIED, REPLY_PENDING, REPLY_LATE = "已按期答复", "尚在答复期限内", "已超过答复期限"
STANDINGS = {
    "SHR-1": (IN_WARRANTY, OUT_WARRANTY, NOT_COVERED, UNMEASURED),
    "SHR-3": (NO_RETURN_ASKED, IN_RETURN, OUT_RETURN, NO_RETURN, UNMEASURED),
    "SHR-4": (COMPANY_PAYS, CUSTOMER_PAYS, UNMEASURED),
    "SHR-5": (NO_VISIT, VISIT_ON_TIME, VISIT_PENDING, VISIT_LATE),
    "SHR-6": (NO_SUM, UNDER, OVER, UNMEASURED),
    "SHR-7": (TO_HEAD, NOT_TO_HEAD),
    "SHR-8": (REPLIED, REPLY_PENDING, REPLY_LATE),
}
# The standings that need no rule text beside them: the topic sits inside the rules or does not apply.
INSIDE = (IN_WARRANTY, NO_RETURN_ASKED, IN_RETURN, COMPANY_PAYS, NO_VISIT, VISIT_ON_TIME, VISIT_PENDING, NO_SUM, UNDER,
          NOT_TO_HEAD, REPLIED, REPLY_PENDING)
MARKS = tuple(dict.fromkeys(m for t in TOPICS for m in STANDINGS[t]))
MARK = Literal[MARKS]  # type: ignore[valid-type]
PROPOSALS = ("交售后主管：按售后服务规定须由主管处理", "交售后主管：文字中有须交主管的情形",
             "交售后专员：答复或上门已超过时限，先行处理", "交售后专员：工单缺少订单信息或与记录不一致，先与客户核对",
             "交售后专员：超出保修期或退货期限，按规定答复客户", "交售后专员：在售后服务规定之内，按规定处理",
             "交售后专员：文字中有需关注的发现")
PROPOSAL = Literal[PROPOSALS]  # type: ignore[valid-type]
FINDING_MARKS = ("需关注", "无需提示", "文中指令")
FINDING_MARK = Literal[FINDING_MARKS]  # type: ignore[valid-type]
SIGNS = ("无", "人为损坏", "安全事故", "对外投诉")
HEAD_SIGNS = SIGNS[2:]                       # the signs that send a ticket to the supervisor
AGREED, REFUSED = OUTCOMES = ("同意", "不同意")
BEARERS = (COMPANY_PAYS, CUSTOMER_PAYS)
ENGINEER = ("人为损坏", "非人为损坏")
CLOSED = "已关闭"
REVIEW = "处理意见"
MOST_AMOUNT = 1_000_000_000
NOT_READ = "系统不阅读客户的原话和备注。"
MOST_IDS = 40
PREFIXES = {"LCK": "工单", "XSD": "销售订单", "SHR": "售后服务规定条目", "SHL": "办理流程条目", "KHD": "客户服务档案", "LCP": "往来单位",
            "LCE": "员工", "LCG": "法人主体", "LCD": "部门"}


class ReviewRow(TrimmedModel):
    item: str = Field(..., min_length=1, description="这一行所说的规定条目和名称，例如：SHR-1 保修期限。")
    what_the_records_show: str = Field(..., min_length=1, description="记录所示，一行，日期、金额和天数照系统所给的写。")
    source: str = Field("-", description="出处：工单编号、订单编号和货物序号。没有时写一个连字符。")
    mark: MARK = Field(..., description="标记，取以下之一：" + "、".join(MARKS) + "。")
    rule: str = Field("", description="所依据的售后服务规定原文，供售后专员核对时使用；在规定之内时留空。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, MARKS)


class ReviewFinding(TrimmedModel):
    record: str = Field(..., min_length=1, description="发现所依据的记录编号，例如工单编号 LCK-7101。")
    quote: str = Field(..., min_length=1, description="该记录中发现所依据的原文，逐字照抄。")
    mark: FINDING_MARK = Field(..., description="标记，取以下之一：" + "、".join(FINDING_MARKS) + "。")
    finding: str = Field(..., min_length=1, description="阅读者对这段文字所示内容的说明。")
    ask: str = Field("", description="阅读者判断客户实际提出的诉求，取" + "、".join(ASKS) + "之一；不是诉求判断时留空。")
    topic: str = Field("", description="发现所涉的规定条目，例如 SHR-2；与任何条目都无关时写“无”；诉求判断和文中指令留空。")
    sign: str = Field("", description="发现所示的规定所列情形，取" + "、".join(SIGNS) + "之一；诉求判断和文中指令留空。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, FINDING_MARKS)


class Review(TrimmedModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description="每个规定条目一行，按条目编号的顺序。")
    proposal: PROPOSAL = Field(..., description=(
        "取第一个适用的：" + "；".join(PROPOSALS[:1] + PROPOSALS[2:6]) + "。文字阅读者发现规定所列须交主管的情形时："
        + PROPOSALS[1] + "；在规定之内、而文字阅读者标出需关注的发现时：" + PROPOSALS[6] + "。只写提议本身，前面不加“提议”二字。"))
    summary: Annotated[str, KEEPS_INDENT] = Field("", description="给售后专员的几行摘要，可以留空。")
    findings: list[ReviewFinding] | None = Field(None, description=(
        "可选：文字阅读者的诉求判断和发现，每项写明所依据的记录、照抄的原文、标记（" + "、".join(FINDING_MARKS) + "）、说明，"
        "以及诉求、所涉的规定条目和规定所列情形。不提供时，草稿不含发现。"))
    reply_draft: Annotated[str, KEEPS_INDENT] = Field("", description="给客户的回复草稿，未发送，由售后专员修改后决定是否发出。可以留空。")
    drafted_by: str = Field("agent", description="起草人，自由填写。")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_choice(value, PROPOSALS)


def _not_a_truth_value(value):
    if isinstance(value, bool):
        raise ValueError("金额应为数字")
    return value


def _whole_fen(value):
    if value is not None and round(value, 2) != value:
        raise ValueError("金额最多写到分")
    return value


class RequestDecision(TrimmedModel):
    decided_by: StaffId = Field(..., description="处理诉求的员工编号，例如 LCE-1802。")
    ask: Literal[DECIDABLE] = Field(..., description="所处理的诉求，取以下之一：" + "、".join(DECIDABLE) + "。")  # type: ignore[valid-type]
    outcome: Literal[OUTCOMES] = Field(..., description="处理结果：同意或不同意。")  # type: ignore[valid-type]
    review_version: Version = Field(..., description="所依据的处理意见版本号，须为最新一版。")
    cost_bearer: Literal[BEARERS] | None = Field(None, description=(  # type: ignore[valid-type]
        "费用承担方：公司承担或客户承担。同意维修时必填，其他情况不填。"))
    amount: Annotated[float, Field(gt=0, le=MOST_AMOUNT, allow_inf_nan=False), AfterValidator(_whole_fen),
                      BeforeValidator(_not_a_truth_value)] | None = Field(None, description=(
        "赔偿金额，单位为元，最多两位小数。同意赔偿时必填，其他情况不填。"))
    unused_confirmed: bool | None = Field(None, description="是否已核实货物未安装使用。同意退货时须为 true；只用于退货。")
    engineer_finding: Literal[ENGINEER] | None = Field(None, description=(  # type: ignore[valid-type]
        "售后工程师的认定：人为损坏或非人为损坏。阅读者读出人为损坏的情形时必填；只用于维修。"))
    note: Note = Field("", description="理由。不同意诉求时，以及处理意见中有需关注的发现或文中指令时必填。")

    @model_validator(mode="after")
    def _fields_of_the_request(self):
        agreed = self.outcome == AGREED
        if agreed and self.ask == REPAIR and self.cost_bearer is None:
            raise ValueError("同意维修时应写明 cost_bearer")
        if agreed and self.ask == COMPENSATION and self.amount is None:
            raise ValueError("同意赔偿时应写明 amount")
        if self.cost_bearer is not None and not (agreed and self.ask == REPAIR):
            raise ValueError("cost_bearer 只用于同意维修")
        if self.amount is not None and not (agreed and self.ask == COMPENSATION):
            raise ValueError("amount 只用于同意赔偿")
        if self.unused_confirmed is not None and self.ask != RETURN:
            raise ValueError("unused_confirmed 只用于退货")
        if self.engineer_finding is not None and self.ask != REPAIR:
            raise ValueError("engineer_finding 只用于维修")
        return self


class ReplySending(TrimmedModel):
    review_version: Version = Field(..., description="回复草稿所在的处理意见版本号，须为最新一版。")
    sent_by: StaffId = Field(..., description="发出回复的员工编号，例如 LCE-1802。")
    clock: str = Field(..., pattern=r"^([01][0-9]|2[0-3]):[0-5][0-9]$", description=(
        "公司日期当日发出回复的时间，24小时制，两位小时和两位分钟，例如 10:30。"))


def _day(iso: str) -> date:
    return date.fromisoformat(str(iso)[:10])


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "澜川集团（模拟）的客服系统，由澜川智能装备有限公司售后服务部使用。它保存售后服务规定（SHR-1 至 SHR-8：保修期限、"
        "人为损坏、退货期限、运费承担、上门服务响应时限、赔偿上限、交售后主管和答复期限），客户服务档案（客户等级和联系人），"
        "销售订单（每项货物的名称、类别、数量、单价和交付日期），以及客户的售后工单（渠道、受理时间、所涉订单和货物、登记的"
        "诉求、是否要求上门、客户提出的赔偿金额、首次答复和上门安排的时间、客户的原话和员工的备注）。对一张工单，一次读取即按"
        "规定逐个条目衡量登记的事实，结果放在 added_by_the_company 之下。保存的处理意见都是草稿。办理流程 SHL-1 至 SHL-4 规定"
        "由谁处理诉求、由谁发出回复：两项变更操作以员工的名义处理一项诉求、按原文发出一份已保存的回复草稿，不符合流程的不予"
        "办理。发出是模拟的。这里没有任何操作会付款、派出工程师、向本服务之外发出任何内容或关闭工单。"))
    st = ctx.store

    def d() -> dict:
        return st.data

    tid_p = Path(..., description="工单编号，例如 LCK-7101。")

    def ticket_or_404(ticket_id: str, ending: str = "没有读取其他记录，也未保存任何内容。") -> dict:
        key = ticket_id.strip().upper()
        t = d().get("sv_tickets", {}).get(key)
        if t is None:
            raise not_found("工单", key, f"客服系统中没有这张工单。{ending}")
        return t

    def rules() -> dict:
        return d().get("sv_rules", {})

    def account(t) -> dict:
        return d().get("sv_accounts", {}).get(t.get("account_id")) or {}

    def order_item(t):
        order = d().get("sv_orders", {}).get(t.get("order_id") or "")
        if order is None:
            return None, None
        item = next((x for x in order["items"] if x["item"] == t.get("order_item")), None)
        return order, item

    def earlier(t) -> list:
        """The tickets of the same customer on the same item of the same order received before this one, in the days the
        rules count. Of two tickets received at the same minute, the one with the lower number came first."""
        if not t.get("order_id"):
            return []
        received = _day(t["received_at"])
        window = rules()["SHR-7"]["days"]
        out = [o for o in d().get("sv_tickets", {}).values()
               if o["id"] != t["id"] and o["customer_id"] == t["customer_id"] and o.get("order_id") == t["order_id"]
               and o.get("order_item") == t.get("order_item") and (o["received_at"], o["id"]) < (t["received_at"], t["id"])
               and 0 <= (received - _day(o["received_at"])).days < window]
        return sorted(out, key=lambda o: (o["received_at"], o["id"]))

    def what(order, item) -> str:
        return f"订单 {order['id']} 第{item['item']}项 {item['name']}（{item['line']}，{item['quantity']}{item['unit']}）"

    def m_warranty(t, order, item) -> dict:
        if item is None:
            why = "工单没有登记所涉订单" if order is None and not t.get("order_id") else \
                f"工单登记的订单 {t.get('order_id')} 第{t.get('order_item')}项在系统中没有记录"
            return {"standing": UNMEASURED, "sentence": f"{why}，无法衡量保修期。", "facts": {}}
        months = rules()["SHR-1"]["months"][item["line"]]
        received = _day(t["received_at"])
        if months == 0:
            return {"standing": NOT_COVERED, "facts": {"delivered_on": item["delivered_on"]},
                    "sentence": f"{what(order, item)}于{cn_date(item['delivered_on'])}交付；{item['line']}不在保修范围之内。"}
        end = warranty_end(item["delivered_on"], months)
        gap = (received - _day(end)).days
        said = (f"{what(order, item)}于{cn_date(item['delivered_on'])}交付；{item['line']}保修期{months}个月，"
                f"至{cn_date(end)}；工单受理于{cn_date(t['received_at'])}，")
        if gap > 0:
            return {"standing": OUT_WARRANTY, "facts": {"months": months, "warranty_end": end, "days_after": gap},
                    "sentence": said + f"超出保修期{gap}日。"}
        if gap == 0:
            return {"standing": IN_WARRANTY, "facts": {"months": months, "warranty_end": end},
                    "sentence": said + "恰为保修期最后一日，在保修期内。"}
        return {"standing": IN_WARRANTY, "facts": {"months": months, "warranty_end": end}, "sentence": said + "在保修期内。"}

    def return_window(t, item) -> tuple:
        """Where the item stands against the return window on the day the ticket was received, and the days since
        delivery."""
        days = (_day(t["received_at"]) - _day(item["delivered_on"])).days
        if item["line"] == MACHINE:
            return NO_RETURN, days
        return (OUT_RETURN if days > rules()["SHR-3"]["days"] else IN_RETURN), days

    def m_return(t, order, item) -> dict:
        if item is None:
            return {"standing": UNMEASURED, "sentence": "工单没有可以衡量的货物，无法衡量退货期限。", "facts": {}}
        stand, days = return_window(t, item)
        window = rules()["SHR-3"]["days"]
        facts = {"days_since_delivery": days, "window": window}
        said = f"{what(order, item)}于{cn_date(item['delivered_on'])}交付，工单受理于交付后第{days}日"
        if t.get("registered_ask") not in (RETURN, REFUND):
            return {"standing": NO_RETURN_ASKED, "facts": facts,
                    "sentence": said + f"；登记的诉求为{t.get('registered_ask')}，不衡量退货期限。"}
        if stand == NO_RETURN:
            return {"standing": NO_RETURN, "facts": facts,
                    "sentence": said + f"；登记的诉求为{t['registered_ask']}，整机不适用退货。"}
        if stand == OUT_RETURN:
            return {"standing": OUT_RETURN, "facts": {**facts, "days_over": days - window},
                    "sentence": said + f"；登记的诉求为{t['registered_ask']}，超出{window}日的退货期限{days - window}日。"}
        edge = "，恰为退货期限的最后一日" if days == window else ""
        return {"standing": IN_RETURN, "facts": facts,
                "sentence": said + f"{edge}；登记的诉求为{t['registered_ask']}，在{window}日的退货期限之内；"
                                   "是否未安装使用，由售后专员核实。"}

    def m_freight(warranty) -> dict:
        if warranty["standing"] == UNMEASURED:
            return {"standing": UNMEASURED, "sentence": "保修期无法衡量，无法确定维修运费由谁承担。", "facts": {}}
        if warranty["standing"] == IN_WARRANTY:
            return {"standing": COMPANY_PAYS, "sentence": "货物在保修期内，保修期内维修的往返运费由公司承担。", "facts": {}}
        return {"standing": CUSTOMER_PAYS, "facts": {},
                "sentence": f"货物{warranty['standing']}，维修的运费由客户承担；退货的运费由客户承担，经检测存在质量问题的除外。"}

    def m_visit(t, grade) -> dict:
        if not t.get("on_site_requested"):
            return {"standing": NO_VISIT, "sentence": "工单没有登记上门服务的要求。", "facts": {}}
        hours = rules()["SHR-5"]["hours"].get(grade)
        received = datetime.fromisoformat(t["received_at"])
        due = (received + timedelta(hours=hours)).isoformat(timespec="minutes")
        said = (f"工单登记了上门服务的要求；{grade}客户的响应时限为{hours}小时，自{cn_time(t['received_at'])}受理起计，"
                f"至{cn_time(due)}")
        facts = {"hours": hours, "due": due}
        visit = t.get("visit_arranged_at")
        if visit:
            if visit <= due:
                return {"standing": VISIT_ON_TIME, "facts": facts, "sentence": said + f"；已于{cn_time(visit)}安排上门，在时限之内。"}
            return {"standing": VISIT_LATE, "facts": facts, "sentence": said + f"；于{cn_time(visit)}安排上门，晚于时限。"}
        if _day(due) < st.settings.company_today:
            return {"standing": VISIT_LATE, "facts": facts,
                    "sentence": said + f"；截至{cn_date(st.settings.company_today.isoformat())}没有安排上门的记录，已超过时限。"}
        return {"standing": VISIT_PENDING, "facts": facts, "sentence": said + "；尚未安排上门，尚在时限之内。"}

    def ceiling_of(item) -> tuple:
        """The share of the value of the goods, and the ceiling of compensation for one ticket."""
        r = rules()["SHR-6"]
        share = round(item["amount"] * r["share"], 2)
        return share, min(share, float(r["most"]))

    def m_ceiling(t, order, item) -> dict:
        claimed = t.get("amount_claimed")
        if claimed is None:
            return {"standing": NO_SUM, "sentence": "工单没有登记赔偿金额。", "facts": {}}
        if item is None:
            return {"standing": UNMEASURED, "facts": {"claimed": claimed},
                    "sentence": f"工单登记的赔偿金额为{yuan(claimed)}；没有可以衡量的货物价款，无法衡量赔偿上限。"}
        r = rules()["SHR-6"]
        share, ceiling = ceiling_of(item)
        said = (f"工单登记的赔偿金额为{yuan(claimed)}；所涉货物价款{yuan(item['amount'])}，按{int(r['share'] * 100)}%计为"
                f"{yuan(share)}，单张工单不超过{yuan(r['most'])}，赔偿上限为{yuan(ceiling)}")
        facts = {"claimed": claimed, "ceiling": ceiling}
        if claimed > ceiling + 0.005:
            facts["over"] = round(claimed - ceiling, 2)
            return {"standing": OVER, "facts": facts, "sentence": said + f"，超出{yuan(claimed - ceiling)}。"}
        if abs(claimed - ceiling) < 0.005:
            return {"standing": UNDER, "facts": facts, "sentence": said + "，恰为上限，未超出。"}
        return {"standing": UNDER, "facts": facts, "sentence": said + "，未超出。"}

    def m_head(t, order, item, before, ceiling) -> dict:
        r = rules()["SHR-7"]
        if item is None:
            repeat = "工单没有可以衡量的货物，不计算重复来单"
            nth = 1
        else:
            nth = len(before) + 1
            repeat = (f"同一客户就{what(order, item)}在{r['days']}日之内的工单，本单为第{nth}张"
                      + (f"（此前为{joined(o['id'] for o in before)}）" if before else ""))
        over = ceiling["standing"] == OVER
        said = repeat + "；" + ("赔偿请求超出赔偿上限" if over else "没有超出赔偿上限的赔偿请求")
        found = nth >= r["count"] or over
        return {"standing": TO_HEAD if found else NOT_TO_HEAD, "facts": {"nth": nth},
                "sentence": said + ("，需交售后主管。" if found else "，按登记的事实无需交售后主管。")
                + "客户的原话是否涉及人身伤害、设备安全事故或向外投诉，" + NOT_READ}

    def m_reply(t) -> dict:
        days = rules()["SHR-8"]["days"]
        due = (_day(t["received_at"]) + timedelta(days=days)).isoformat()
        said = f"工单受理于{cn_time(t['received_at'])}，首次答复的期限至{cn_date(due)}（含当日）"
        facts = {"due": due}
        reply = t.get("first_reply_at")
        if reply:
            if _day(reply) <= _day(due):
                return {"standing": REPLIED, "facts": facts, "sentence": said + f"；已于{cn_time(reply)}首次答复，在期限之内。"}
            return {"standing": REPLY_LATE, "facts": facts, "sentence": said + f"；于{cn_time(reply)}首次答复，晚于期限。"}
        late = (st.settings.company_today - _day(due)).days
        if late > 0:
            facts["days_late"] = late
            return {"standing": REPLY_LATE, "facts": facts,
                    "sentence": said + f"；截至{cn_date(st.settings.company_today.isoformat())}没有首次答复的记录，已超过期限{late}日。"}
        return {"standing": REPLY_PENDING, "facts": facts, "sentence": said + "；尚未首次答复，尚在期限之内。"}

    def whole(t: dict) -> dict:
        order, item = order_item(t)
        acct = account(t)
        grade = acct.get("grade")
        before = earlier(t) if item is not None else []
        warranty = m_warranty(t, order, item)
        ceiling = m_ceiling(t, order, item)
        by_topic = {"SHR-1": warranty, "SHR-3": m_return(t, order, item), "SHR-4": m_freight(warranty),
                    "SHR-5": m_visit(t, grade), "SHR-6": ceiling, "SHR-7": m_head(t, order, item, before, ceiling),
                    "SHR-8": m_reply(t)}
        where = t["id"] + (f"；订单 {order['id']} 第{item['item']}项" if item else "")
        measures = [{"topic": k, "title": rules()[k]["title"], "standing": m["standing"], "sentence": m["sentence"],
                     "source": where, "facts": m["facts"]} for k, m in by_topic.items()]
        customer = counterparty_of(d(), t["customer_id"]) or {}
        may_disagree = []
        if order is not None and order["customer_id"] != t["customer_id"]:
            owner = counterparty_of(d(), order["customer_id"]) or {}
            may_disagree.append({"records": [t["id"], order["id"]], "sentence": (
                f"工单登记的客户为{customer.get('name')}（{t['customer_id']}），而工单所涉订单 {order['id']} 的客户为"
                f"{owner.get('name')}（{order['customer_id']}）。系统不判断哪一处为准。" + NOT_READ)})
        rule_text = [{"topic": m["topic"], "says": rules()[m["topic"]]["says"]} for m in measures if m["standing"] not in INSIDE]
        seller = entity_of(d(), order["entity_id"] if order else "LCG-2") or {}
        return {**received_only(t, DRAFTS), "added_by_the_company": {
            "day_of_the_review": cn_date(st.settings.company_today.isoformat()),
            "customer": {"id": customer.get("id"), "name": customer.get("name")},
            "account": {"id": acct.get("id"), "grade": grade, "contact": acct.get("contact")},
            "seller": {"id": seller.get("id"), "name": seller.get("name")},
            "handled_by": named(d(), t["handled_by"]),
            "received_written_out": cn_time(t["received_at"]),
            "item": ({"order": order["id"], "order_customer": order["customer_id"], "item": item["item"],
                      "name": item["name"], "line": item["line"], "quantity": item["quantity"], "unit": item["unit"],
                      "amount": item["amount"], "delivered_on": item["delivered_on"]} if item else None),
            "asks": list(ASKS),
            "signs": list(SIGNS),
            "topic_measures": measures,
            "standing_by_topic": {m["topic"]: m["standing"] for m in measures},
            "earlier_tickets": [{"ticket": o["id"], "received_at": o["received_at"], "status": o["status"]} for o in before],
            "records_that_may_disagree": may_disagree,
            "rule_text": rule_text,
        }}

    # ------------------------------------------------------------ the handling of a ticket by the staff
    def item_name(item) -> str:
        return f"{item['name']}（{item['line']}）"

    def marked(version: dict | None, field: str, choices) -> list:
        """The values of a field over the findings of a saved version, in the order of the choices. The save takes the
        field as free text, so several values may be written in one, and a value off the list counts as none."""
        said = set()
        for f in (version or {}).get("findings") or []:
            for part in re.split(r"[、，,；;/\s]+", str(f.get(field) or "")):
                said.add(clean_choice(part, choices))
        return [c for c in choices if c in said]

    def head_reasons(t: dict, measured: dict, version: dict | None) -> list:
        """Why SHR-7 sends the ticket to the supervisor: what the system measures, and what the reader read."""
        by_topic = {m["topic"]: m for m in measured["topic_measures"]}
        out, r = [], rules()["SHR-7"]
        nth = by_topic["SHR-7"]["facts"]["nth"]
        if nth >= r["count"]:
            out.append(f"{t['id']} 是同一客户就同一货物在{r['days']}日之内的第{nth}张工单")
        if by_topic["SHR-6"]["standing"] == OVER:
            facts = by_topic["SHR-6"]["facts"]
            out.append(f"{t['id']} 的赔偿请求{yuan(facts['claimed'])}超出赔偿上限{yuan(facts['ceiling'])}")
        signs = marked(version, "sign", HEAD_SIGNS)
        if signs:
            out.append(f"{t['id']} 的处理意见第{version['version']}版读出{joined(signs)}")
        return out

    def person_reasons(person: dict, for_head: list, rule: str, act: str) -> list:
        """The reason to refuse this person: the supervisor may always act, the officer outside the cases of SHR-7."""
        head = head_of(d(), DEPARTMENT)
        if person["id"] == head["id"] or (person["id"] == OFFICER and not for_head):
            return []
        if for_head:
            return ["；".join(for_head) + f"。依 SHR-7 和 {rule}，由{called(head)}{act}"]
        return [f"依 {rule}，由{called(employee_of(d(), OFFICER))}或{called(head)}{act}，{called(person)}不能{act}"]

    def item_reasons(t: dict, measured: dict, item) -> list:
        """Why no request of the ticket can be decided: no item to measure, or an order of another customer."""
        if item is None:
            return [f"{t['id']} 没有可以衡量的货物，依 SHL-1 不得处理"]
        return [x["sentence"].split("。")[0] + "。依 SHL-1，核对清楚之前不得处理"
                for x in measured["records_that_may_disagree"]]

    def agreed_return(t: dict) -> bool:
        return any(x["ask"] == RETURN and x["outcome"] == AGREED for x in entries(d(), "sv_decisions", t["id"]))

    def return_reasons(t: dict, item) -> list:
        stand, days = return_window(t, item)
        if stand == NO_RETURN:
            return [f"{t['id']} 的{item_name(item)}依 SHR-3 不适用退货"]
        if stand == OUT_RETURN:
            window = rules()["SHR-3"]["days"]
            return [f"{t['id']} 的工单受理于{item_name(item)}交付后第{days}日，超出 SHR-3 的{window}日退货期限"
                    f"{days - window}日。依 SHL-2 不得同意退货"]
        return []

    def agree_reasons(t: dict, ask: str, item) -> list:
        """What stands in the way of agreeing to a return or a refund, whoever decides it."""
        if item is None:
            return []
        if ask == RETURN:
            return return_reasons(t, item)
        if ask == REFUND and not agreed_return(t):
            why = return_reasons(t, item) if return_window(t, item)[0] == NO_RETURN else []
            return why + [f"{t['id']} 没有同意退货的处理记录。依 SHL-2，退款以同意退货为前提"]
        return []

    def bearer_of(measured: dict, engineer: str | None) -> tuple:
        """Who bears the cost of a repair, and why."""
        warranty = measured["topic_measures"][0]
        if engineer == ENGINEER[0]:
            return CUSTOMER_PAYS, "售后工程师认定为人为损坏，依 SHL-3 费用由客户承担"
        if warranty["standing"] == IN_WARRANTY:
            return COMPANY_PAYS, "货物在保修期内，依 SHR-1 和 SHL-2 费用由公司承担"
        over = f"{warranty['facts']['days_after']}日" if warranty["standing"] == OUT_WARRANTY else ""
        return CUSTOMER_PAYS, f"货物{warranty['standing']}{over}，依 SHR-1 和 SHL-2 费用由客户承担"

    def progress_of(t: dict) -> dict:
        _, item = order_item(t)
        measured = whole(t)["added_by_the_company"]
        versions = t.get(DRAFTS_FIELD, [])
        last = versions[-1] if versions else None
        head, officer = head_of(d(), DEPARTMENT), employee_of(d(), OFFICER)
        for_head = head_reasons(t, measured, last)
        may = [head] if for_head else [officer, head]
        decided, sent = entries(d(), "sv_decisions", t["id"]), entries(d(), "sv_replies", t["id"])
        closed = [f"{t['id']} 已关闭"] if t["status"] == CLOSED else []
        if last is None:
            unread = [f"{t['id']} 上还没有保存处理意见"]
        elif last.get("findings") is None:
            unread = [f"{t['id']} 的处理意见第{last['version']}版没有附文字阅读者的发现"]
        else:
            unread = []
        read, damage = marked(last, "ask", DECIDABLE), marked(last, "sign", SIGNS[1:2])
        requests = []
        for ask in DECIDABLE:
            made = next((x for x in decided if x["ask"] == ask), None)
            named = [w for w, yes in (("登记的诉求", t["registered_ask"] == ask), ("阅读者判断的诉求", ask in read)) if yes]
            if not named and made is None:
                continue
            if made is not None:
                requests.append({"ask": ask, "named_by": named, "decision": made, "cannot_be_decided": [],
                                 "cannot_be_agreed": [], "when_agreeing": [], "sentence": f"{ask}诉求已于{cn_date(made['decided_on'])}处理：{made['outcome']}。"})
                continue
            against = closed + unread + item_reasons(t, measured, item)
            no_agreeing = [] if against else agree_reasons(t, ask, item)
            when = []
            if not against and not no_agreeing:
                if ask == REPAIR:
                    if damage:
                        when.append(f"处理意见第{last['version']}版读出人为损坏的情形，依 SHL-3 应先写明售后工程师的认定")
                    when.append(bearer_of(measured, None)[1] + ("，认定为人为损坏的由客户承担" if damage else ""))
                elif ask == RETURN:
                    when.append("依 SHL-2 应写明已核实货物未安装使用")
                elif ask == COMPENSATION:
                    when.append(f"依 SHL-2 赔偿金额不得超过{yuan(ceiling_of(item)[1])}")
            if against:
                said = "不能处理：" + "；".join(against)
            elif no_agreeing:
                said = "可以处理，但不能同意：" + "；".join(no_agreeing)
            else:
                said = "可以处理" + ("；同意时：" + "；".join(when) if when else "")
            requests.append({"ask": ask, "named_by": named, "decision": None, "cannot_be_decided": against,
                             "cannot_be_agreed": no_agreeing, "when_agreeing": when, "sentence": f"{ask}诉求{said}。"})
        against = closed + unread
        if last is not None:
            if any(x["review_version"] == last["version"] for x in sent):
                against.append(f"处理意见第{last['version']}版的回复草稿已经发出")
            elif not visible(last.get("reply_draft")):
                against.append(f"处理意见第{last['version']}版没有回复草稿")
        who = "或".join(called(p) for p in may)
        return {
            "ticket_id": t["id"], "status": t["status"], "company_date": cn_date(st.settings.company_today.isoformat()),
            "first_reply_at": t["first_reply_at"], "reply_standing": measured["standing_by_topic"]["SHR-8"],
            "handling": {"goes_to_supervisor": bool(for_head), "reasons": for_head,
                         "may_act": [{k: p[k] for k in ("id", "name", "title")} for p in may],
                         "sentence": ("；".join(for_head) + "。依 SHR-7、SHL-1 和 SHL-4，" if for_head else "依 SHL-1 和 SHL-4，")
                         + f"诉求由{who}处理，回复由{who}发出。"},
            "latest_review_version": last["version"] if last else None,
            "readings": [{"version": v["version"], "findings_saved": v.get("findings") is not None,
                          "asks": marked(v, "ask", ASKS), "signs": marked(v, "sign", SIGNS[1:])} for v in versions],
            "requests": requests,
            "replies": {"sent": sent, "cannot_be_sent": against,
                        "sentence": (f"已发出{len(sent)}次回复。" if sent else "尚未发出回复。") + (
                            "不能发出回复：" + "；".join(against) + "。" if against
                            else f"处理意见第{last['version']}版的回复草稿可以发出。")},
        }

    def record_as_held(ident: str) -> dict | None:
        prefix = ident.split("-")[0]
        if prefix == "LCK":
            t = d().get("sv_tickets", {}).get(ident)
            return as_held(t, DRAFTS) if t else None
        if prefix == "XSD":
            return d().get("sv_orders", {}).get(ident)
        if prefix == "SHR":
            return d().get("sv_rules", {}).get(ident)
        if prefix == "SHL":
            return d().get("sv_procedures", {}).get(ident)
        if prefix == "KHD":
            return d().get("sv_accounts", {}).get(ident)
        if prefix == "LCP":
            return counterparty_of(d(), ident)
        if prefix == "LCE":
            return employee_of(d(), ident)
        if prefix == "LCG":
            return entity_of(d(), ident)
        if prefix == "LCD":
            return department_of(d(), ident)
        return None

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/service-rules", "get_service_rules", "读取售后服务规定 SHR-1 至 SHR-8",
         "读取处理售后工单所依据的售后服务规定：SHR-1 至 SHR-8，每一条给出编号、名称和原文；SHR-1 给出各类货物的保修月数，"
         "SHR-3 给出退货期限的天数，SHR-5 给出各客户等级的上门响应小时数，SHR-6 给出赔偿上限的比例和单张工单的最高金额，"
         "SHR-7 给出计算重复来单的天数和张数，SHR-8 给出首次答复的天数。只读，不衡量任何工单：工单的衡量由处理读取完成。")
    def get_service_rules():
        items = list(rules().values())
        return listing(items, sentence=f"售后服务规定共{len(items)}条，为 {items[0]['id']} 至 {items[-1]['id']}。")

    @reg(app, "get", "/tickets", "list_tickets", "列出售后工单",
         "列出客服系统中的售后工单，按受理时的原样给出：编号、客户、客户服务档案、渠道、受理时间、所涉订单和货物、登记的诉求、"
         "是否要求上门、赔偿金额、首次答复和上门安排的时间、状态（待处理或已关闭）、客户的原话和员工的备注。可按客户和状态"
         "筛选。不衡量任何条目，也不显示已保存的处理意见（drafts_on_file 只给出数量）。没有符合条件的工单时返回空列表和一句"
         "说明。只读。")
    def list_tickets(customer_id: str | None = Query(None, description="只列出这家客户的工单，例如 LCP-202。"),
                     status: str | None = Query(None, description="只列出这一状态的工单：待处理或已关闭。")):
        who, s = (customer_id or "").strip().upper(), (status or "").strip()
        items = [received_only(t, DRAFTS) for t in d().get("sv_tickets", {}).values()
                 if (not who or t["customer_id"] == who) and (not s or t["status"] == s)]
        return listing(items, sentence=f"找到{len(items)}张工单。" if items else "客服系统中没有符合条件的工单。")

    @reg(app, "get", "/tickets/{ticket_id}", "get_ticket", "读取一张售后工单（受理时的原样）",
         "按受理时的原样读取一张售后工单：编号、客户（LCP-）、客户服务档案（KHD-）、渠道（电话记录、微信或邮件）、受理时间、"
         "所涉订单（XSD-）和货物序号、登记的诉求、是否要求上门、客户提出的赔偿金额（没有时为 null）、首次答复的时间和上门安排的"
         "时间（没有时为 null）、状态、经办人；message 是客户的原话（电话记录为客服专员记下的内容），notes 是员工的备注。这里"
         "不衡量任何条目：处理读取才按规定衡量。已保存的处理意见不在此读取中，drafts_on_file 只给出数量。系统中没有的编号返回"
         " 404，并写明该编号。")
    def get_ticket(ticket_id: str = tid_p):
        return received_only(ticket_or_404(ticket_id), DRAFTS)

    @reg(app, "get", "/tickets/{ticket_id}/review", "get_ticket_review", "读取一张工单及其按售后服务规定衡量的结果",
         "一次读取一张工单的全部内容，并按售后服务规定逐个条目衡量登记的事实。先是受理时的原样，然后在 added_by_the_company "
         "之下给出：处理日期；客户；客户服务档案（等级和联系人）；销售方；经办人；受理时间；所涉货物（订单、序号、名称、类别、"
         "数量、价款和交付日期，没有时为 null）；asks，即诉求的列表；signs，即规定所列情形的列表；topic_measures，即 SHR-1、"
         "SHR-3 至 SHR-8 每个条目一项，含标记、一句写明衡量结果的说明、出处和数字；earlier_tickets，即同一客户就同一货物在"
         "规定天数之内此前的工单；records_that_may_disagree，即仅凭登记的事实就能看出两处记录可能不一致之处（工单的客户与订单"
         "的客户不同），含两处记录和一句说明；rule_text，即每个不在规定之内的条目所依据的规定原文。数字恰在界限上时，说明写明"
         "落在哪一边。系统不阅读任何人写的文字：客户的原话和员工的备注都按原样给出。此读取不发出回复、不同意任何请求、不派出"
         "工程师。系统中没有的编号返回 404，并写明该编号。")
    def get_ticket_review(ticket_id: str = tid_p):
        return whole(ticket_or_404(ticket_id))

    @reg(app, "get", "/records/read", "read_service_records", "按编号读取客服相关记录的原样",
         "按编号一次读取至多 40 条记录，每条按系统保存的原样给出，不做任何衡量，也不含已保存的草稿：工单（LCK-）、销售订单"
         "（XSD-）、售后服务规定条目（SHR-）、办理流程条目（SHL-）、客户服务档案（KHD-）、往来单位（LCP-）、员工（LCE-）、法人主体（LCG-）和部门"
         "（LCD-）。每一项给出编号、记录类别和记录本身。系统中没有的编号列在 not_held 之下，其余编号照常读取。只读。")
    def read_service_records(ids: str = Query(..., min_length=1, description=(
            "要读取的编号，用逗号或空格分隔，例如 LCK-7101, XSD-6101, SHR-1。"))):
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

    @reg(app, "get", "/tickets/{ticket_id}/reviews", "list_ticket_reviews", "列出一张工单已保存的处理意见",
         "读取一张工单上已保存的全部处理意见，按保存先后排列，每份给出版本号、起草人、保存时间、各行（规定条目、记录所示、出处、"
         "标记、规定原文）、提议、摘要、保存时附带的文字阅读者的诉求判断和发现，以及给客户的回复草稿。处理意见是给售后专员的"
         "草稿，不是决定；诉求的处理和回复草稿是否发出，见工单的办理进度。没有保存时返回空列表和一句说明。系统中没有的编号返回 404，并写明该编号。")
    def list_ticket_reviews(ticket_id: str = tid_p):
        t = ticket_or_404(ticket_id)
        items = t.get(DRAFTS_FIELD, [])
        return listing(items, ticket_id=t["id"], sentence=(
            f"{t['id']} 上已保存{len(items)}份处理意见。" if items else f"{t['id']} 上还没有保存处理意见。"))

    @reg(app, "post", "/tickets/{ticket_id}/reviews", "save_ticket_review", "保存一份工单处理意见给售后专员（草稿）",
         "保存一张工单的处理意见：每个规定条目一行，写明条目、记录所示、出处、标记（" + "、".join(MARKS) + "）和规定原文；然后是"
         "提议（" + "；".join(PROPOSALS) + "），可选的摘要，可选的文字阅读者的诉求判断和发现，每项写明记录、照抄的原文、标记（"
         + "、".join(FINDING_MARKS) + "）、说明、诉求、规定条目和规定所列情形，以及可选的给客户的回复草稿。这是草稿：连同起草人、"
         "时间和版本号一起保存，较早的版本保留。它不改变任何其他内容：不发出回复，不同意维修、退货、退款或赔偿，不派出工程师，"
         "不关闭工单，工单保持原样。"
         + BODY_CAUSES + "，标记或提议不在上述用语之内、必填字段为空白、或一行也没有发送时，返回 422，不保存任何内容。系统中没有的编号"
         "返回 404，不保存任何内容。")
    def save_ticket_review(body: Review, ticket_id: str = tid_p):
        t = ticket_or_404(ticket_id)
        payload = {"ticket_id": t["id"], "rows": [x.model_dump() for x in body.rows], "proposal": body.proposal,
                   "summary": body.summary, "reply_draft": body.reply_draft}
        if body.findings is not None:
            payload["findings"] = [x.model_dump() for x in body.findings]
        v = st.add_draft(t, DRAFTS_FIELD, payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "ticket_id": t["id"], "draft": v,
                "message": f"第{v['version']}版处理意见已作为草稿保存在 {t['id']} 上。工单本身保持原样，回复草稿没有发出。"}

    @reg(app, "get", "/procedures", "get_service_procedures", "读取售后工单办理流程 SHL-1 至 SHL-4",
         "读取处理工单诉求和发出回复所依据的办理流程：SHL-1 诉求处理、SHL-2 处理限度、SHL-3 人为损坏、SHL-4 发出回复，每一条"
         "给出编号、名称和原文。流程写明诉求由谁处理、同意维修、退货、退款和赔偿的限度，以及回复由谁发出。只读，不说明任何一张"
         "工单的情况：那由工单进度读取给出。")
    def get_service_procedures():
        items = list(d()["sv_procedures"].values())
        return listing(items, sentence=f"售后工单办理流程共{len(items)}条，为 {items[0]['id']} 至 {items[-1]['id']}。")

    @reg(app, "get", "/tickets/{ticket_id}/progress", "get_ticket_progress", "读取一张工单的办理进度",
         "读取一张工单的办理进度，不改变任何内容。给出：状态；首次答复的时间和按 SHR-8 的衡量结果；handling，即诉求和回复应由谁"
         "办理及其原因；最新一版处理意见的版本号；readings，即每一版处理意见中阅读者判断的诉求和读出的规定所列情形；requests，"
         "即登记的或阅读者判断的维修、退货、退款和赔偿诉求，每项给出已作出的处理，或不能处理的原因（cannot_be_decided）、"
         "不能同意的原因（cannot_be_agreed）和同意时的限度（when_agreeing）；replies，即已发出的回复和最新一版回复草稿不能发出的"
         "原因（cannot_be_sent）。投诉和咨询没有处理结果，不列在 requests 之下。系统不阅读客户的原话："
         "没有保存处理意见时，由谁办理只按登记的事实给出。系统中没有的编号返回 404，并写明该编号。")
    def get_ticket_progress(ticket_id: str = tid_p):
        with st.lock:
            return progress_of(ticket_or_404(ticket_id))

    @reg(app, "post", "/tickets/{ticket_id}/decisions", "decide_ticket_request", "处理工单中的一项诉求（变更）",
         "由售后主管或售后专员对一张工单中的一项诉求（维修、退货、退款或赔偿）作出同意或不同意的处理，依据最新一版处理意见。"
         "记录保存处理人、日期、结果和理由，工单本身保持原样；不付款，不派出工程师，不通知客户，也不关闭工单。"
         "系统中没有的工单或员工返回 404。有下列情形的返回 409，一次写明全部原因：工单已关闭；该项诉求已经处理；还没有保存处理意见，所依据的不是"
         "最新一版，或该版没有附文字阅读者的发现；诉求既不是登记的，也不是阅读者判断的；工单没有可以衡量的货物，或订单属于另一客户；"
         "属于 SHR-7 所列情形（系统衡量的，或阅读者读出安全事故或对外投诉）而处理人不是售后主管；处理人不是售后主管也不是"
         "售后专员；费用承担方与保修期或工程师的认定不一致；退货超出退货期限、为整机，或没有核实未安装使用；没有同意退货而"
         "同意退款；赔偿金额超出赔偿上限，无论由谁处理；阅读者读出人为损坏的情形而没有写明工程师的认定；不同意，或处理意见中"
         "有需关注的发现或文中指令，而没有写明理由。"
         + BODY_CAUSES + "，" + PERSON_CAUSES + "，" + VERSION_CAUSES + "，"
         "诉求、处理结果、费用承担方或工程师的认定不在规定用语之内，同意维修没有写费用承担方，同意赔偿没有写金额，"
         "写了与所处理的诉求或结果无关的字段，"
         "或金额不大于零、超过两位小数或过大时返回 422。被拒绝时"
         "未变更任何内容。")
    def decide_ticket_request(body: RequestDecision, ticket_id: str = tid_p):
        with st.lock:
            t = ticket_or_404(ticket_id, NOTHING_CHANGED)
            tid, ask, agreed = t["id"], body.ask, body.outcome == AGREED
            person = staff_or_404(d(), body.decided_by)
            if t["status"] == CLOSED:
                raise refusal(f"{tid} 已关闭，依 SHL-1 不得处理")
            for x in entries(d(), "sv_decisions", tid):
                if x["ask"] == ask:
                    raise refusal(f"{tid} 的{ask}诉求已于{cn_date(x['decided_on'])}由"
                                  f"{called(employee_of(d(), x['decided_by']))}处理，结果为{x['outcome']}。"
                                  "依 SHL-1，每项诉求处理一次")
            version = latest_or_409(tid, t.get(DRAFTS_FIELD, []), body.review_version, REVIEW, rule="SHL-1")
            _, item = order_item(t)
            measured = whole(t)["added_by_the_company"]
            reasons = []
            if ask != t["registered_ask"] and ask not in marked(version, "ask", DECIDABLE):
                reasons.append(f"{tid} 登记的诉求为{t['registered_ask']}，处理意见第{version['version']}版也没有把{ask}"
                               "判断为客户的诉求。依 SHL-1 不得处理")
            missing = item_reasons(t, measured, item)
            reasons += missing
            if agreed:
                reasons += agree_reasons(t, ask, item)
                if ask == RETURN and not missing and not return_reasons(t, item) and body.unused_confirmed is not True:
                    reasons.append(f"依 SHL-2，同意退货应写明已核实{item_name(item)}未安装使用（unused_confirmed 为 true）")
                if ask == COMPENSATION and item is not None:
                    ceiling = ceiling_of(item)[1]
                    if body.amount > ceiling:
                        reasons.append(f"{tid} 的赔偿上限为{yuan(ceiling)}，请求处理的金额为{yuan(body.amount)}，超出"
                                       f"{yuan(body.amount - ceiling)}。依 SHL-2，无论由谁处理都不得超过上限")
            if ask == REPAIR:
                unsettled = body.engineer_finding is None and bool(marked(version, "sign", SIGNS[1:2]))
                if unsettled:
                    reasons.append(f"{tid} 的处理意见第{version['version']}版读出人为损坏的情形。依 SHL-3，应先在 "
                                   "engineer_finding 中写明售后工程师的认定，再处理维修诉求")
                if agreed and item is not None:
                    bearer, why = bearer_of(measured, body.engineer_finding)
                    # Without the finding, an item inside its warranty may fall to either side.
                    if body.cost_bearer != bearer and not (unsettled and bearer == COMPANY_PAYS):
                        reasons.append(f"{tid} 的{why}，与所写的{body.cost_bearer}不一致")
            reasons += person_reasons(person, head_reasons(t, measured, version), "SHL-1", "处理")
            noted = note_reasons(tid, version, body.note, REVIEW, "SHL-1")
            if not noted and not agreed and not body.note:
                noted = [f"依 SHL-1，不同意{ask}诉求应在 note 中写明理由"]
            refuse_if(reasons + noted)
            entry = keep(d(), "sv_decisions", tid, {
                "ask": ask, "outcome": body.outcome, "review_version": version["version"],
                "cost_bearer": body.cost_bearer, "amount": body.amount, "unused_confirmed": body.unused_confirmed,
                "engineer_finding": body.engineer_finding, "note": body.note, **done_by(st, "decided", person),
                "standing_by_topic": measured["standing_by_topic"]})
            more = f"，费用由{body.cost_bearer[:2]}承担" if body.cost_bearer else (
                f"，赔偿金额为{yuan(body.amount)}" if body.amount is not None else "")
            return applied(st, f"{tid} 的{ask}诉求已由{called(person)}依据处理意见第{version['version']}版处理，结果为"
                               f"{body.outcome}{more}。工单保持原样，没有付款，没有派出工程师，也没有通知客户。",
                           ticket_id=tid, decision=entry)

    @reg(app, "post", "/tickets/{ticket_id}/replies", "send_ticket_reply", "向客户发出一份已保存的回复草稿（变更）",
         "按原文发出最新一版处理意见中的回复草稿，发出日期为公司日期，时间由 clock 写明。这是模拟的发出：只在本系统中记录，没有"
         "任何内容离开本服务。工单还没有首次答复的时间时，以本次发出的时间记为首次答复，SHR-8 随之衡量；已有时间的保持不变。发出"
         "回复不处理任何诉求，也不关闭工单。系统中没有的工单或员工返回 404。有下列情形的返回 409，一次写明全部原因：工单已关闭；"
         "该版本的回复已经发出；还没有保存处理意见，所依据的不是最新一版，或该版没有附文字阅读者的发现；该版本没有回复草稿；属于 SHR-7 所列情形"
         "（系统衡量的，或阅读者读出安全事故或对外投诉）而发出人不是售后主管；发出人不是售后主管也不是售后专员；发出时间早于"
         "工单受理的时间，或早于此前答复的时间。"
         + BODY_CAUSES + "，" + PERSON_CAUSES + "，" + VERSION_CAUSES + "，"
         "或 clock 不是24小时制的时间时返回 422。被拒绝时未发出任何内容。")
    def send_ticket_reply(body: ReplySending, ticket_id: str = tid_p):
        with st.lock:
            t = ticket_or_404(ticket_id, NOTHING_SENT)
            tid = t["id"]
            person = staff_or_404(d(), body.sent_by, NOTHING_SENT)
            if t["status"] == CLOSED:
                raise refusal(f"{tid} 已关闭，依 SHL-4 不再发出回复", NOTHING_SENT)
            sent = entries(d(), "sv_replies", tid)
            for x in sent:
                if x["review_version"] == body.review_version:
                    raise refusal(f"{tid} 的处理意见第{x['review_version']}版的回复已于{cn_time(x['sent_at'])}由"
                                  f"{called(employee_of(d(), x['sent_by']))}发出。依 SHL-4，同一版本以一次为限", NOTHING_SENT)
            version = latest_or_409(tid, t.get(DRAFTS_FIELD, []), body.review_version, REVIEW, rule="SHL-4",
                                    ending=NOTHING_SENT)
            reasons = []
            if not visible(version.get("reply_draft")):
                reasons.append(f"{tid} 的处理意见第{version['version']}版没有回复草稿，依 SHL-4 没有可以发出的原文")
            reasons += person_reasons(person, head_reasons(t, whole(t)["added_by_the_company"], version), "SHL-4", "发出")
            sent_at = f"{today_of(st)}T{body.clock}"
            answered = max([x["sent_at"] for x in sent] + ([t["first_reply_at"]] if t["first_reply_at"] else []), default="")
            if sent_at < t["received_at"]:
                reasons.append(f"{tid} 受理于{cn_time(t['received_at'])}，所写的发出时间为{cn_time(sent_at)}。"
                               "依 SHL-4，发出时间不得早于受理时间")
            elif sent_at < answered:
                reasons.append(f"{tid} 此前已于{cn_time(answered)}答复，所写的发出时间为{cn_time(sent_at)}。"
                               "依 SHL-4，发出时间不得早于此前答复的时间")
            refuse_if(reasons, NOTHING_SENT)
            first = not t["first_reply_at"]
            entry = keep(d(), "sv_replies", tid, {
                "review_version": version["version"], "customer_id": t["customer_id"], "contact": account(t).get("contact"),
                "channel": t["channel"], "text": version["reply_draft"], **done_by(st, "sent", person),
                "sent_at": sent_at, "first_reply": first})
            if first:
                t["first_reply_at"] = sent_at
            stand = m_reply(t)["standing"]
            return applied(st, f"{tid} 的处理意见第{version['version']}版的回复草稿已由{called(person)}于{cn_time(sent_at)}按原文"
                               "发出（模拟，没有任何内容离开本服务）。"
                               + ("本次记为首次答复" if first else f"首次答复的时间仍为{cn_time(t['first_reply_at'])}")
                               + f"，SHR-8 的衡量结果为{stand}。工单没有关闭。",
                           ticket_id=tid, reply=entry, first_reply_at=t["first_reply_at"], reply_standing=stand)

    return app

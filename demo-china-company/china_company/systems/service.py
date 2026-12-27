"""Service (客服): the company's after-sales rules SHR-1 to SHR-8, the customers' service accounts, the sales orders with
the items shipped on them, the after-sales tickets with the customer's message and the staff's notes, and the reviews of
a ticket saved as drafts.

For a ticket the system measures, rule topic by rule topic, the facts the after-sales staff registered: the item's day
of delivery against its warranty, the days since delivery against the return window where a return or a refund was
registered, who bears the freight, an on-site visit against the response time of the customer's grade, a sum of
compensation against the ceiling, the earlier tickets of the same customer on the same item, whether the ticket must go
to the supervisor, and the first reply against its deadline. What it can see from the registered facts alone, a ticket
whose order belongs to another customer, it lists as records that may disagree. It reads no word a person wrote: the
customer's message and the notes are given as written. The save keeps a draft review with the rows, the proposal, the
summary, the findings of a reader of the words and a reply drafted for the customer. Nothing here sends a reply, grants
a repair, a return, a refund or compensation, sends an engineer or closes a ticket.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import cn_date, cn_time, yuan
from ..seed_registry import counterparty_of, department_of, employee_of, entity_of, named
from ..seed_service import ASKS, DRAFTS_FIELD, MACHINE, REFUND, RETURN, warranty_end
from .text_shared import TrimmedModel, as_held, clean_choice, joined, received_only

KEY = "service"
ORDER = 5
TITLE = "客服"
LINE = "售后服务规定 SHR-1 至 SHR-8、客户服务档案、销售订单、客户的售后工单及其原话和备注，以及保存为草稿的工单处理意见。"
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
NOT_READ = "系统不阅读客户的原话和备注。"
MOST_IDS = 40
PREFIXES = {"LCK": "工单", "XSD": "销售订单", "SHR": "售后服务规定条目", "KHD": "客户服务档案", "LCP": "往来单位",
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
    summary: str = Field("", description="给售后专员的几行摘要，可以留空。")
    findings: list[ReviewFinding] | None = Field(None, description=(
        "可选：文字阅读者的诉求判断和发现，每项写明所依据的记录、照抄的原文、标记（" + "、".join(FINDING_MARKS) + "）、说明，"
        "以及诉求、所涉的规定条目和规定所列情形。不提供时，草稿不含发现。"))
    reply_draft: str = Field("", description="给客户的回复草稿，未发送，由售后专员修改后决定是否发出。可以留空。")
    drafted_by: str = Field("agent", description="起草人，自由填写。")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_choice(value, PROPOSALS)


def _day(iso: str) -> date:
    return date.fromisoformat(str(iso)[:10])


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "澜川集团（模拟）的客服系统，由澜川智能装备有限公司售后服务部使用。它保存售后服务规定（SHR-1 至 SHR-8：保修期限、"
        "人为损坏、退货期限、运费承担、上门服务响应时限、赔偿上限、交售后主管和答复期限），客户服务档案（客户等级和联系人），"
        "销售订单（每项货物的名称、类别、数量、单价和交付日期），以及客户的售后工单（渠道、受理时间、所涉订单和货物、登记的"
        "诉求、是否要求上门、客户提出的赔偿金额、首次答复和上门安排的时间、客户的原话和员工的备注）。对一张工单，一次读取即按"
        "规定逐个条目衡量登记的事实，结果放在 added_by_the_company 之下。保存的处理意见都是草稿：这里没有任何操作会发出回复、"
        "同意维修、退货、退款或赔偿、派出工程师或关闭工单。"))
    st = ctx.store

    def d() -> dict:
        return st.data

    tid_p = Path(..., description="工单编号，例如 LCK-7101。")

    def ticket_or_404(ticket_id: str) -> dict:
        key = ticket_id.strip().upper()
        t = d().get("sv_tickets", {}).get(key)
        if t is None:
            raise not_found("工单", key, "客服系统中没有这张工单。没有读取其他记录，也未保存任何内容。")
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

    def m_return(t, order, item) -> dict:
        if item is None:
            return {"standing": UNMEASURED, "sentence": "工单没有可以衡量的货物，无法衡量退货期限。", "facts": {}}
        days = (_day(t["received_at"]) - _day(item["delivered_on"])).days
        window = rules()["SHR-3"]["days"]
        facts = {"days_since_delivery": days, "window": window}
        said = f"{what(order, item)}于{cn_date(item['delivered_on'])}交付，工单受理于交付后第{days}日"
        if t.get("registered_ask") not in (RETURN, REFUND):
            return {"standing": NO_RETURN_ASKED, "facts": facts,
                    "sentence": said + f"；登记的诉求为{t.get('registered_ask')}，不衡量退货期限。"}
        if item["line"] == MACHINE:
            return {"standing": NO_RETURN, "facts": facts,
                    "sentence": said + f"；登记的诉求为{t['registered_ask']}，整机不适用退货。"}
        if days > window:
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

    def m_ceiling(t, order, item) -> dict:
        claimed = t.get("amount_claimed")
        if claimed is None:
            return {"standing": NO_SUM, "sentence": "工单没有登记赔偿金额。", "facts": {}}
        if item is None:
            return {"standing": UNMEASURED, "facts": {"claimed": claimed},
                    "sentence": f"工单登记的赔偿金额为{yuan(claimed)}；没有可以衡量的货物价款，无法衡量赔偿上限。"}
        r = rules()["SHR-6"]
        share = round(item["amount"] * r["share"], 2)
        ceiling = min(share, float(r["most"]))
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

    def record_as_held(ident: str) -> dict | None:
        prefix = ident.split("-")[0]
        if prefix == "LCK":
            t = d().get("sv_tickets", {}).get(ident)
            return as_held(t, DRAFTS) if t else None
        if prefix == "XSD":
            return d().get("sv_orders", {}).get(ident)
        if prefix == "SHR":
            return d().get("sv_rules", {}).get(ident)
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
         "（XSD-）、售后服务规定条目（SHR-）、客户服务档案（KHD-）、往来单位（LCP-）、员工（LCE-）、法人主体（LCG-）和部门"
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
         "草稿，不是决定，回复草稿也没有发出。没有保存时返回空列表和一句说明。系统中没有的编号返回 404，并写明该编号。")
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
         "不关闭工单，工单保持原样。标记或提议不在上述用语之内、必填字段为空白、或一行也没有发送时，返回 422，不保存任何内容。系统中没有的编号"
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

    return app

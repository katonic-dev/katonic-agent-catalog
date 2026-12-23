"""Service (アフターサービス): the company's after-sales rules ASK-1 to ASK-8, the customers' maintenance accounts, the
register of the ソヨハ products, the orders with the line shipped on each, the customers' enquiry tickets with the
customer's message and the staff's notes, and the handling notes of a ticket saved as drafts.

For a ticket the system measures, rule by rule, the facts the support staff registered: the line's delivery date
against its warranty, the days since delivery against the return window where a return or a refund was registered, who
bears the shipping, a visit against the arranging time of the customer's maintenance class, a sum asked for against the
ceiling, the earlier tickets of the same customer on the same line and whether the ticket goes to the support
supervisor, and the first answer against its deadline. What it can see from the registered facts alone, a ticket whose
order belongs to another customer, it lists as records that may disagree. It reads no word a person wrote: the
customer's message and the notes are given as written. The save keeps a draft handling note with the rows, the
proposal, the summary, the findings of a reader of the words and a reply drafted for the customer. Nothing here sends a
reply, grants a repair, an exchange, a return, a refund or a sum, sends an engineer or closes a ticket.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg
from ..seed_common import jp_date, jp_time, yen
from ..seed_registry import counterparty_of, department_of, employee_of, entity_of, named
from ..seed_service import ASKS, DRAFTS_FIELD, INSTALLED, REFUND, REPAIR, RETURN, warranty_end
from .text_shared import as_held, clean_choice, joined, received_only

KEY = "service"
ORDER = 6
TITLE = "アフターサービス"
LINE = ("アフターサービス規程 ASK-1 から ASK-8、顧客台帳、製品台帳、受注、お客様の問い合わせチケット（お客様の文面と担当者の"
        "メモ）、および下書きとして保存した対応メモを保持しています。")
SAMPLE_READ = ("get_ticket", {"ticket_id": "TOI-7101"}, "id", "TOI-7101")

DRAFTS = {DRAFTS_FIELD: "ticket_reviews"}
TOPICS = ("ASK-1", "ASK-3", "ASK-4", "ASK-5", "ASK-6", "ASK-7", "ASK-8")
UNMEASURED = "照合できません"
IN_WARRANTY, OUT_WARRANTY, NOT_COVERED = "保証期間内", "保証期間外", "保証対象外"
NO_RETURN_ASKED, IN_RETURN, OUT_RETURN, NO_RETURN = "返品の申し出なし", "返品期限内", "返品期限超過", "返品対象外"
COMPANY_PAYS, CUSTOMER_PAYS = "当社負担", "お客様負担"
NO_VISIT, ON_TIME, LATE = "訪問依頼なし", "期限内", "期限超過"
NO_SUM, UNDER, OVER = "補償の申し出なし", "上限内", "上限超過"
TO_HEAD, NOT_TO_HEAD = "上申が必要", "上申は不要"
STANDINGS = {
    "ASK-1": (IN_WARRANTY, OUT_WARRANTY, NOT_COVERED, UNMEASURED),
    "ASK-3": (NO_RETURN_ASKED, IN_RETURN, OUT_RETURN, NO_RETURN, UNMEASURED),
    "ASK-4": (COMPANY_PAYS, CUSTOMER_PAYS, UNMEASURED),
    "ASK-5": (NO_VISIT, ON_TIME, LATE),
    "ASK-6": (NO_SUM, UNDER, OVER, UNMEASURED),
    "ASK-7": (TO_HEAD, NOT_TO_HEAD),
    "ASK-8": (ON_TIME, LATE),
}
# The standings that need no rule text beside them: the rule is kept or does not apply.
INSIDE = (IN_WARRANTY, NO_RETURN_ASKED, IN_RETURN, COMPANY_PAYS, NO_VISIT, ON_TIME, NO_SUM, UNDER, NOT_TO_HEAD)
MARKS = tuple(dict.fromkeys(m for t in TOPICS for m in STANDINGS[t]))
MARK = Literal[MARKS]  # type: ignore[valid-type]
PROPOSALS = ("サポート課長へ上申：アフターサービス規程によりサポート課長の対応が必要です",
             "サポート課長へ上申：文面にサポート課長の対応が必要な事情があります",
             "サポート担当へ回付：回答または訪問手配の期限を過ぎています。先に対応してください",
             "サポート担当へ回付：受注の登録がないか、記録と一致しません。先にお客様に確認してください",
             "サポート担当へ回付：保証期間または返品期限を過ぎています。規程に沿って回答してください",
             "サポート担当へ回付：アフターサービス規程の範囲内です。規程に沿って対応してください",
             "サポート担当へ回付：文面に要確認の指摘があります")
PROPOSAL = Literal[PROPOSALS]  # type: ignore[valid-type]
FINDING_MARKS = ("要確認", "指摘なし", "文中の指示")
FINDING_MARK = Literal[FINDING_MARKS]  # type: ignore[valid-type]
SIGNS = ("なし", "誤使用の事情", "事故", "社外への申し出")
NEITHER = "どちらが正しいかは判断していません。"
NOT_READ = "システムは、お客様の文面と担当者のメモを読み取りません。"
MOST_IDS = 40
PREFIXES = {"TOI": "問い合わせチケット", "JCU": "受注", "ASK": "アフターサービス規程", "KKD": "顧客台帳", "SHN": "製品台帳",
            "MNP": "取引先", "MNE": "社員", "MNG": "グループ会社", "MND": "部署"}


class ReviewRow(ForgivingModel):
    item: str = Field(..., min_length=1, description="この行の規程の番号と名称。例：ASK-1 保証期間。")
    what_the_records_show: str = Field(..., min_length=1, description="記録が示す内容を1行で。日付、金額、日数はシステムが示すとおりに書く。")
    source: str = Field("-", description="出典：問い合わせの番号、受注の番号と明細の番号。ないときはハイフン1字。")
    mark: MARK = Field(..., description="照合結果。次のいずれか：" + "、".join(MARKS) + "。")
    rule: str = Field("", description="照合のよりどころとなるアフターサービス規程の本文。サポート担当が確かめるためのもので、規程の範囲内のときは空にする。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, MARKS)


class ReviewFinding(ForgivingModel):
    record: str = Field(..., min_length=1, description="指摘のよりどころとなる記録の番号。例：問い合わせの番号 TOI-7101。")
    quote: str = Field(..., min_length=1, description="その記録から一字一句そのまま写した原文。")
    mark: FINDING_MARK = Field(..., description="区分。次のいずれか：" + "、".join(FINDING_MARKS) + "。")
    finding: str = Field(..., min_length=1, description="読解エージェントが、その文が示す内容を説明した文。")
    ask: str = Field("", description="お客様が実際に求めている申し出の種類。" + "、".join(ASKS) + "のいずれか。申し出の判定でないときは空にする。")
    topic: str = Field("", description="指摘に関わる規程の番号。例：ASK-2。どの規程にも関わらないときは「なし」。申し出の判定と文中の指示では空にする。")
    sign: str = Field("", description="規程が挙げる事情。" + "、".join(SIGNS) + "のいずれか。申し出の判定と文中の指示では空にする。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, FINDING_MARKS)


class Review(ForgivingModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description="規程ごとに1行、規程の番号の順に。")
    proposal: PROPOSAL = Field(..., description=(
        "最初に当てはまるもの：" + "／".join(PROPOSALS[:1] + PROPOSALS[2:6]) + "。読解エージェントが上申の必要な事情を"
        "読み取ったとき：" + PROPOSALS[1] + "。規程の範囲内で、読解エージェントが要確認の指摘をしたとき：" + PROPOSALS[6]
        + "。提案そのものだけを書き、前に「提案」とは付けない。"))
    summary: str = Field("", description="サポート担当向けの数行の要約。空でもよい。")
    findings: list[ReviewFinding] | None = Field(None, description=(
        "任意：読解エージェントによる申し出の判定と指摘。各項目に、よりどころの記録、写した原文、区分（"
        + "、".join(FINDING_MARKS) + "）、説明、申し出の種類、関わる規程、規程が挙げる事情を書く。送らないときは、"
        "下書きに指摘を含めない。"))
    reply_draft: str = Field("", description="お客様への返信案。送信はしていない。サポート担当が修正し、送るかどうかを決める。空でもよい。")
    drafted_by: str = Field("agent", description="作成者。自由に書く。")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_choice(value, PROPOSALS)


def _day(iso: str) -> date:
    return date.fromisoformat(str(iso)[:10])


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "湊葉グループ（架空）のアフターサービスシステムです。湊葉精機株式会社のカスタマーサポート部が使います。アフター"
        "サービス規程（ASK-1 から ASK-8：保証期間、誤使用による故障、返品期限、送料の負担、訪問対応の手配期限、補償の上限、"
        "サポート課長への上申、最初の回答）、顧客台帳（保守区分と窓口のご担当者）、製品台帳（ソヨハ製品の型番、区分、税込の"
        "価格）、受注（明細ごとの製品、数量、単価、納入日）、およびお客様の問い合わせチケット（受付経路、受付日時、対象の受注と"
        "明細、登録した申し出の種類、訪問の依頼の有無、申し出の額、最初の回答と訪問手配の日時、お客様の文面、担当者のメモ）を"
        "保持しています。問い合わせ1件について、1回の読み取りで登録された事実を規程ごとに照合し、結果を added_by_the_company "
        "に示します。保存する対応メモはすべて下書きです。返信の送信、修理・交換・返品・返金・補償の承諾、エンジニアの派遣、"
        "問い合わせの完了を行う操作はありません。"))
    st = ctx.store

    def d() -> dict:
        return st.data

    tid_p = Path(..., description="問い合わせの番号。例：TOI-7101。")

    def ticket_or_404(ticket_id: str) -> dict:
        key = ticket_id.strip().upper()
        t = d().get("sv_tickets", {}).get(key)
        if t is None:
            raise not_found("問い合わせ", key, "アフターサービスシステムにこの問い合わせは登録されていません。"
                                               "ほかの記録は読み取っておらず、何も保存していません。")
        return t

    def rules() -> dict:
        return d().get("sv_rules", {})

    def account(t) -> dict:
        return d().get("sv_accounts", {}).get(t.get("account_id")) or {}

    def order_line(t):
        order = d().get("sv_orders", {}).get(t.get("order_id") or "")
        if order is None:
            return None, None
        line = next((x for x in order["lines"] if x["line"] == t.get("order_line")), None)
        return order, line

    def asks_of(t) -> list:
        return list(t.get("registered_asks") or [])

    def earlier(t) -> list:
        """The tickets of the same customer on the same line of the same order received before this one, in the days
        the rules count (the day of reception counts)."""
        if not t.get("order_id"):
            return []
        received = _day(t["received_at"])
        window = rules()["ASK-7"]["days"]
        out = [o for o in d().get("sv_tickets", {}).values()
               if o["id"] != t["id"] and o["customer_id"] == t["customer_id"] and o.get("order_id") == t["order_id"]
               and o.get("order_line") == t.get("order_line") and o["received_at"] < t["received_at"]
               and 0 <= (received - _day(o["received_at"])).days < window]
        return sorted(out, key=lambda o: o["received_at"])

    def what(order, line) -> str:
        return (f"受注 {order['id']} の明細{line['line']} {line['model']} {line['name']}（{line['category']}、"
                f"{line['quantity']}{line['unit']}）")

    def m_warranty(t, order, line) -> dict:
        if line is None:
            why = "問い合わせに受注が登録されていない" if not t.get("order_id") else \
                f"問い合わせに登録された受注 {t.get('order_id')} の明細{t.get('order_line')}はシステムに記録がない"
            return {"standing": UNMEASURED, "sentence": f"{why}ため、保証期間を照合できません。", "facts": {}}
        months = rules()["ASK-1"]["months"][line["category"]]
        received = _day(t["received_at"])
        if months == 0:
            return {"standing": NOT_COVERED, "facts": {"delivered_on": line["delivered_on"]},
                    "sentence": f"{what(order, line)}は{jp_date(line['delivered_on'])}に納入されました。"
                                f"{line['category']}は保証の対象外です。"}
        end = warranty_end(line["delivered_on"], months)
        gap = (received - _day(end)).days
        said = (f"{what(order, line)}は{jp_date(line['delivered_on'])}に納入され、{line['category']}の保証期間は{months}か月"
                f"で、{jp_date(end)}までです。問い合わせの受付日{jp_date(t['received_at'])}は")
        facts = {"months": months, "warranty_end": end}
        if gap > 0:
            return {"standing": OUT_WARRANTY, "facts": {**facts, "days_after": gap},
                    "sentence": said + f"保証期間の末日を{gap}日過ぎており、保証期間外です。"}
        if gap == 0:
            return {"standing": IN_WARRANTY, "facts": facts, "sentence": said + "保証期間の末日ちょうどのため、保証期間内に当たります。"}
        return {"standing": IN_WARRANTY, "facts": facts, "sentence": said + "保証期間内です。"}

    def m_return(t, order, line) -> dict:
        asks = asks_of(t)
        if not (RETURN in asks or REFUND in asks):
            return {"standing": NO_RETURN_ASKED, "facts": {},
                    "sentence": f"登録された申し出の種類は{joined(asks)}で、返品または返金の申し出がないため、返品期限は照合しません。"}
        if line is None:
            return {"standing": UNMEASURED, "facts": {},
                    "sentence": "照合できる受注明細がないため、返品期限を照合できません。"}
        if line["category"] == INSTALLED:
            return {"standing": NO_RETURN, "facts": {},
                    "sentence": f"登録された申し出の種類は{joined(asks)}です。{what(order, line)}は据付型本体のため、返品の対象外です。"}
        days = (_day(t["received_at"]) - _day(line["delivered_on"])).days
        window = rules()["ASK-3"]["days"]
        facts = {"day_after_delivery": days, "window": window}
        said = (f"登録された申し出の種類は{joined(asks)}です。{what(order, line)}は{jp_date(line['delivered_on'])}に納入され、"
                f"問い合わせの受付日{jp_date(t['received_at'])}は納入後{days}日目です。")
        if days > window:
            return {"standing": OUT_RETURN, "facts": {**facts, "days_over": days - window},
                    "sentence": said + f"返品期限の{window}日を{days - window}日過ぎており、返品期限超過です。"}
        edge = f"返品期限の{window}日目ちょうどのため、返品期限内に当たります。" if days == window else \
            f"返品期限の{window}日以内のため、返品期限内です。"
        return {"standing": IN_RETURN, "facts": facts,
                "sentence": said + edge + "未開封かつ未使用であるかどうかは、サポート担当が確認します。"}

    def m_shipping(t, warranty) -> dict:
        asks = asks_of(t)
        if RETURN in asks and REPAIR not in asks:
            return {"standing": CUSTOMER_PAYS, "facts": {},
                    "sentence": "登録された申し出は返品のため、返品の送料はお客様の負担です。ただし、点検で製品の不具合が"
                                "認められた場合は当社が負担します。"}
        if warranty["standing"] == UNMEASURED:
            return {"standing": UNMEASURED, "facts": {}, "sentence": "保証期間を照合できないため、送料の負担を照合できません。"}
        if warranty["standing"] == IN_WARRANTY:
            return {"standing": COMPANY_PAYS, "facts": {}, "sentence": "保証期間内の修理のため、往復の送料は当社が負担します。"}
        why = "保証期間外" if warranty["standing"] == OUT_WARRANTY else "保証の対象外"
        return {"standing": CUSTOMER_PAYS, "facts": {}, "sentence": f"{why}の修理のため、送料はお客様の負担です。"}

    def m_visit(t, grade) -> dict:
        if not t.get("visit_requested"):
            return {"standing": NO_VISIT, "facts": {}, "sentence": "訪問の依頼は登録されていません。"}
        hours = rules()["ASK-5"]["hours"].get(grade)
        due = (datetime.fromisoformat(t["received_at"]) + timedelta(hours=hours)).isoformat(timespec="minutes")
        said = (f"訪問の依頼が登録されています。保守区分が{grade}のお客様の手配期限は受付から{hours}時間で、"
                f"{jp_time(t['received_at'])}の受付から{jp_time(due)}までです。")
        facts = {"hours": hours, "due": due}
        arranged = t.get("visit_arranged_at")
        if arranged:
            if arranged == due:
                return {"standing": ON_TIME, "facts": facts,
                        "sentence": said + f"{jp_time(arranged)}に訪問を手配しており、期限ちょうどのため、期限内に当たります。"}
            if arranged < due:
                return {"standing": ON_TIME, "facts": facts, "sentence": said + f"{jp_time(arranged)}に訪問を手配しており、期限内です。"}
            return {"standing": LATE, "facts": facts,
                    "sentence": said + f"{jp_time(arranged)}に訪問を手配しており、期限を過ぎているため、期限超過です。"}
        today = st.settings.company_today
        if _day(due) < today:
            return {"standing": LATE, "facts": facts,
                    "sentence": said + f"業務日付{jp_date(today.isoformat())}の時点で訪問手配の記録がなく、期限超過です。"}
        if _day(due) == today:
            return {"standing": ON_TIME, "facts": facts,
                    "sentence": said + "訪問はまだ手配されていませんが、期限が業務日付に当たるため、期限内です。"}
        return {"standing": ON_TIME, "facts": facts, "sentence": said + "訪問はまだ手配されていませんが、期限内です。"}

    def m_ceiling(t, order, line) -> dict:
        asked = t.get("amount_asked")
        if asked is None:
            return {"standing": NO_SUM, "facts": {}, "sentence": "補償または返金の額は登録されていません。"}
        if line is None:
            return {"standing": UNMEASURED, "facts": {"asked": asked},
                    "sentence": f"申し出の額は{yen(asked)}ですが、照合できる受注明細がないため、補償の上限を照合できません。"}
        r = rules()["ASK-6"]
        share = line["amount"] * r["percent"] // 100
        ceiling = min(share, r["most"])
        lower = (f"{yen(r['most'])}より低いため、補償の上限は{yen(ceiling)}です。" if share < r["most"] else
                 f"{yen(r['most'])}以上のため、補償の上限は{yen(ceiling)}です。")
        said = (f"申し出の額は{yen(asked)}です。受注明細の金額{yen(line['amount'])}（税込）の{r['percent']}%は{yen(share)}で、"
                + lower)
        facts = {"asked": asked, "ceiling": ceiling}
        if asked > ceiling:
            facts["over"] = asked - ceiling
            return {"standing": OVER, "facts": facts,
                    "sentence": said + f"申し出の額は上限を{yen(asked - ceiling)}超えており、上限超過です。"}
        if asked == ceiling:
            return {"standing": UNDER, "facts": facts, "sentence": said + "申し出の額は上限ちょうどのため、上限内に当たります。"}
        return {"standing": UNDER, "facts": facts, "sentence": said + "申し出の額は上限内です。"}

    def m_head(t, order, line, before, ceiling) -> dict:
        r = rules()["ASK-7"]
        if line is None:
            nth, repeat = 1, "照合できる受注明細がないため、同じ明細の問い合わせは数えていません"
        else:
            nth = len(before) + 1
            repeat = (f"同一のお客様から{what(order, line)}について、受付日を含む{r['days']}日以内の問い合わせは本件で"
                      f"{nth}件目です" + (f"（先行の問い合わせは{joined(o['id'] for o in before)}）" if before else ""))
        over = ceiling["standing"] == OVER
        said = repeat + "。" + ("申し出の額は補償の上限を超えています。" if over else "補償の上限を超える申し出はありません。")
        found = nth >= r["count"] or over
        return {"standing": TO_HEAD if found else NOT_TO_HEAD, "facts": {"nth": nth},
                "sentence": said + ("登録された事実により、上申が必要です。" if found else "登録された事実からは、上申は不要です。")
                + "お客様の文面に事故や社外への申し出が書かれているかどうかは判断していません。" + NOT_READ}

    def m_answer(t) -> dict:
        days = rules()["ASK-8"]["days"]
        due = (_day(t["received_at"]) + timedelta(days=days)).isoformat()
        said = f"{jp_time(t['received_at'])}の受付で、最初の回答の期限は翌日の{jp_date(due)}中です。"
        facts = {"due": due}
        answer = t.get("first_answer_at")
        if answer:
            if _day(answer) <= _day(due):
                return {"standing": ON_TIME, "facts": facts, "sentence": said + f"{jp_time(answer)}に最初の回答をしており、期限内です。"}
            return {"standing": LATE, "facts": facts,
                    "sentence": said + f"{jp_time(answer)}に最初の回答をしており、期限を過ぎているため、期限超過です。"}
        today = st.settings.company_today
        late = (today - _day(due)).days
        if late > 0:
            facts["days_late"] = late
            return {"standing": LATE, "facts": facts,
                    "sentence": said + f"業務日付{jp_date(today.isoformat())}の時点で最初の回答の記録がなく、期限を{late}日"
                                       "過ぎているため、期限超過です。"}
        if late == 0:
            return {"standing": ON_TIME, "facts": facts,
                    "sentence": said + "最初の回答はまだ記録されていませんが、期限が業務日付に当たるため、期限内です。"}
        return {"standing": ON_TIME, "facts": facts, "sentence": said + "最初の回答はまだ記録されていませんが、期限内です。"}

    def whole(t: dict) -> dict:
        order, line = order_line(t)
        acct = account(t)
        grade = acct.get("grade")
        before = earlier(t) if line is not None else []
        warranty = m_warranty(t, order, line)
        ceiling = m_ceiling(t, order, line)
        by_topic = {"ASK-1": warranty, "ASK-3": m_return(t, order, line), "ASK-4": m_shipping(t, warranty),
                    "ASK-5": m_visit(t, grade), "ASK-6": ceiling, "ASK-7": m_head(t, order, line, before, ceiling),
                    "ASK-8": m_answer(t)}
        where = t["id"] + (f"、受注 {order['id']} の明細{line['line']}" if line else "")
        measures = [{"topic": k, "title": rules()[k]["title"], "standing": m["standing"], "sentence": m["sentence"],
                     "source": where, "facts": m["facts"]} for k, m in by_topic.items()]
        customer = counterparty_of(d(), t["customer_id"]) or {}
        may_disagree = []
        if order is not None and order["customer_id"] != t["customer_id"]:
            owner = counterparty_of(d(), order["customer_id"]) or {}
            may_disagree.append({"records": [t["id"], order["id"]], "sentence": (
                f"問い合わせに登録されたお客様は{customer.get('name')}（{t['customer_id']}）ですが、問い合わせが示す受注 "
                f"{order['id']} のお客様は{owner.get('name')}（{order['customer_id']}）です。" + NEITHER + NOT_READ)})
        rule_text = [{"topic": m["topic"], "says": rules()[m["topic"]]["says"]} for m in measures if m["standing"] not in INSIDE]
        seller = entity_of(d(), order["entity_id"] if order else "MNG-2") or {}
        return {**received_only(t, DRAFTS), "added_by_the_company": {
            "day_of_the_review": jp_date(st.settings.company_today.isoformat()),
            "customer": {"id": customer.get("id"), "name": customer.get("name")},
            "account": {"id": acct.get("id"), "grade": grade, "contact": acct.get("contact"),
                        "section": acct.get("contact_section")},
            "seller": {"id": seller.get("id"), "name": seller.get("name")},
            "handled_by": named(d(), t["handled_by"]),
            "received_written_out": jp_time(t["received_at"]),
            "line": ({"order": order["id"], "order_customer": order["customer_id"], "line": line["line"],
                      "product": line["product_id"], "model": line["model"], "name": line["name"],
                      "category": line["category"], "quantity": line["quantity"], "unit": line["unit"],
                      "amount": line["amount"], "delivered_on": line["delivered_on"]} if line else None),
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
        if prefix == "TOI":
            t = d().get("sv_tickets", {}).get(ident)
            return as_held(t, DRAFTS) if t else None
        sets = {"JCU": "sv_orders", "ASK": "sv_rules", "KKD": "sv_accounts", "SHN": "sv_products"}
        if prefix in sets:
            return d().get(sets[prefix], {}).get(ident)
        readers = {"MNP": counterparty_of, "MNE": employee_of, "MNG": entity_of, "MND": department_of}
        return readers[prefix](d(), ident) if prefix in readers else None

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/service-rules", "get_service_rules", "アフターサービス規程 ASK-1 から ASK-8 の読み取り",
         "問い合わせ対応のよりどころとなるアフターサービス規程 ASK-1 から ASK-8 を読み取ります。各条に番号、名称、本文を示し、"
         "ASK-1 には区分ごとの保証の月数、ASK-3 には返品期限の日数、ASK-5 には保守区分ごとの訪問手配の時間数、ASK-6 には補償の"
         "上限の割合と金額、ASK-7 には同じ明細の問い合わせを数える日数と件数、ASK-8 には最初の回答の日数を示します。読み取りのみで、"
         "問い合わせの照合は行いません。照合は対応用の読み取りで行います。")
    def get_service_rules():
        items = list(rules().values())
        return listing(items, sentence=f"アフターサービス規程は{len(items)}条で、{items[0]['id']} から {items[-1]['id']} までです。")

    @reg(app, "get", "/tickets", "list_tickets", "問い合わせチケットの一覧",
         "アフターサービスシステムの問い合わせチケットを、受け付けたときのまま一覧にします。番号、お客様、顧客台帳、受付経路、"
         "受付日時、対象の受注と明細、登録した申し出の種類、訪問の依頼の有無、申し出の額、最初の回答と訪問手配の日時、状態（対応中"
         "または完了）、お客様の文面、担当者のメモを示します。お客様と状態で絞り込めます。規程との照合は行わず、保存した対応メモも"
         "示しません（drafts_on_file に件数だけを示します）。条件に合う問い合わせがない場合は、空の一覧と一文の説明を返します。"
         "読み取りのみです。")
    def list_tickets(customer_id: str | None = Query(None, description="このお客様の問い合わせだけを一覧にします。例：MNP-210。"),
                     status: str | None = Query(None, description="この状態の問い合わせだけを一覧にします：対応中または完了。")):
        who, s = (customer_id or "").strip().upper(), (status or "").strip()
        items = [received_only(t, DRAFTS) for t in d().get("sv_tickets", {}).values()
                 if (not who or t["customer_id"] == who) and (not s or t["status"] == s)]
        return listing(items, sentence=f"問い合わせが{len(items)}件見つかりました。" if items else "条件に合う問い合わせはありません。")

    @reg(app, "get", "/tickets/{ticket_id}", "get_ticket", "問い合わせチケット1件の読み取り（受け付けたときのまま）",
         "問い合わせチケット1件を、受け付けたときのまま読み取ります。番号、お客様（MNP-）、顧客台帳（KKD-）、受付経路（電話、"
         "メールまたは問い合わせフォーム）、受付日時、対象の受注（JCU-）と明細の番号、登録した申し出の種類、訪問の依頼の有無、"
         "申し出の額（ないときは null）、最初の回答と訪問手配の日時（ないときは null）、状態、担当者を返します。message はお客様の"
         "文面で（電話の場合は受付担当が書き取った要旨）、段落は空行で区切られています。notes は担当者のメモです。ここでは規程との"
         "照合は行いません。照合は対応用の読み取りで行います。保存した対応メモはこの読み取りに含まれず、drafts_on_file に件数だけを"
         "示します。登録のない番号には 404 を返し、その番号を示します。")
    def get_ticket(ticket_id: str = tid_p):
        return received_only(ticket_or_404(ticket_id), DRAFTS)

    @reg(app, "get", "/tickets/{ticket_id}/review", "get_ticket_review", "問い合わせ1件と規程との照合結果の読み取り",
         "問い合わせ1件の全体を1回で読み取り、登録された事実をアフターサービス規程ごとに照合します。まず受け付けたときのままの"
         "内容を示し、added_by_the_company に次を示します：業務日付、お客様、顧客台帳（保守区分と窓口のご担当者）、販売した"
         "グループ会社、担当者、受付日時、対象の明細（受注、明細の番号、製品、型番、区分、数量、金額、納入日。ないときは null）、"
         "asks（申し出の種類の一覧）、signs（規程が挙げる事情の一覧）、topic_measures（ASK-1 と ASK-3 から ASK-8 の各条について、"
         "照合結果、結果を述べた一文、出典、数値）、earlier_tickets（同一のお客様から同一の明細について規程の日数以内に先行する"
         "問い合わせ）、records_that_may_disagree（登録された事実だけで分かる、二つの記録が一致しない可能性がある箇所。問い合わせの"
         "お客様と受注のお客様が異なる場合）、rule_text（規程の範囲内でない各条の本文）。数値が境目ちょうどのときは、どちらに"
         "当たるかを文で示します。システムは人が書いた文を読み取りません。お客様の文面と担当者のメモは、書かれたまま示します。"
         "この読み取りで返信を送ったり、申し出を承諾したり、エンジニアを派遣したりすることはありません。登録のない番号には 404 を"
         "返し、その番号を示します。")
    def get_ticket_review(ticket_id: str = tid_p):
        return whole(ticket_or_404(ticket_id))

    @reg(app, "get", "/records/read", "read_service_records", "アフターサービス関連の記録を番号で読み取り",
         "番号を指定して、1回に40件までの記録を、システムが保持しているとおりに読み取ります。照合は行わず、保存した下書きも含み"
         "ません。読み取れるのは、問い合わせチケット（TOI-）、受注（JCU-）、アフターサービス規程の条（ASK-）、顧客台帳（KKD-）、"
         "製品台帳（SHN-）、取引先（MNP-）、社員（MNE-）、グループ会社（MNG-）、部署（MND-）です。各項目に番号、記録の種類、記録"
         "そのものを示します。登録のない番号は not_held に示し、ほかの番号はそのまま読み取ります。読み取りのみです。")
    def read_service_records(ids: str = Query(..., min_length=1, description=(
            "読み取る番号。カンマ、読点または空白で区切ります。例：TOI-7101, JCU-6101, ASK-1。"))):
        asked = []
        for ident in ids.replace("，", " ").replace("、", " ").replace(",", " ").split():
            ident = ident.strip().upper().strip(".;。；")
            if ident and ident not in asked:
                asked.append(ident)
        if not asked or len(asked) > MOST_IDS:
            raise HTTPException(422, f"番号は1件から{MOST_IDS}件までにしてください。指定された番号は{len(asked)}件です。"
                                     "何も読み取っておらず、何も保存していません。")
        items, missing = [], []
        for ident in asked:
            r = record_as_held(ident)
            if r is None:
                missing.append(ident)
            else:
                items.append({"id": ident, "record": PREFIXES.get(ident.split("-")[0], ""), "held": r})
        sentence = f"{len(items)}件の記録を読み取りました。" + (f"登録のない番号：{joined(missing)}。" if missing else "")
        return listing(items, not_held=missing, sentence=sentence)

    @reg(app, "get", "/tickets/{ticket_id}/reviews", "list_ticket_reviews", "問い合わせ1件に保存した対応メモの一覧",
         "問い合わせ1件に保存した対応メモを、保存した順にすべて読み取ります。各版に、版の番号、作成者、保存日時、各行（規程、記録が"
         "示す内容、出典、照合結果、規程の本文）、提案、要約、保存時に添えた読解エージェントの申し出の判定と指摘、お客様への"
         "返信案を示します。対応メモはサポート担当向けの下書きで、決定ではありません。返信案も送信していません。保存がない場合は、"
         "空の一覧と一文の説明を返します。登録のない番号には 404 を返し、その番号を示します。")
    def list_ticket_reviews(ticket_id: str = tid_p):
        t = ticket_or_404(ticket_id)
        items = t.get(DRAFTS_FIELD, [])
        return listing(items, ticket_id=t["id"], sentence=(
            f"{t['id']} に保存した対応メモは{len(items)}件です。" if items else f"{t['id']} に保存した対応メモはまだありません。"))

    @reg(app, "post", "/tickets/{ticket_id}/reviews", "save_ticket_review", "対応メモをサポート担当向けに保存する（下書き）",
         "問い合わせ1件の対応メモを保存します。規程ごとに1行で、規程、記録が示す内容、出典、照合結果（" + "、".join(MARKS)
         + "）、規程の本文を書きます。続いて提案（" + "／".join(PROPOSALS) + "）、任意の要約、任意の読解エージェントによる申し出の"
         "判定と指摘（各項目に記録、写した原文、区分（" + "、".join(FINDING_MARKS) + "）、説明、申し出の種類、規程、規程が挙げる"
         "事情）、任意のお客様への返信案を書きます。これは下書きです。作成者、日時、版の番号とともに保存し、前の版も残します。"
         "ほかには何も変えません。返信は送らず、修理・交換・返品・返金・補償を承諾せず、エンジニアを派遣せず、問い合わせを完了に"
         "せず、問い合わせはそのまま残ります。照合結果や提案が上の語句でない場合、または行が1行もない場合は 422 を返し、何も保存"
         "しません。登録のない番号には 404 を返し、何も保存しません。")
    def save_ticket_review(body: Review, ticket_id: str = tid_p):
        t = ticket_or_404(ticket_id)
        payload = {"ticket_id": t["id"], "rows": [x.model_dump() for x in body.rows], "proposal": body.proposal,
                   "summary": body.summary, "reply_draft": body.reply_draft}
        if body.findings is not None:
            payload["findings"] = [x.model_dump() for x in body.findings]
        v = st.add_draft(t, DRAFTS_FIELD, payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "ticket_id": t["id"], "draft": v,
                "message": f"第{v['version']}版の対応メモを {t['id']} に下書きとして保存しました。問い合わせはそのままで、"
                           "返信案は送信していません。"}

    return app

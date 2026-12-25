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
proposal, the summary, the findings of a reader of the words and a reply drafted for the customer.

Four changes are made in the name of a member of staff, under the procedures AST-1 to AST-5: a remedy is decided, a
saved reply is sent, an engineer's visit is arranged and a ticket is closed. Each measures the ticket again and refuses
what a procedure forbids: a saved note that says the ticket is inside the rules proves nothing. Of a saved note the
changes read only the choices it holds, its proposal and the sign and the mark of a finding, never its words. Nothing
leaves the service: a reply that is sent is a record, and no repair, visit or payment is carried out.
"""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Annotated, Literal

from fastapi import HTTPException, Path, Query
from pydantic import AfterValidator, Field, field_validator, model_validator

from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg
from ..seed_common import jp_date, jp_time, yen
from ..seed_registry import counterparty_of, department_of, employee_of, entity_of, named
from ..seed_service import (AFTERNOON, ANSWERS, ASKS, CLOSED, COMPENSATION, DECIDED_ASKS, DECLINE, DRAFTS_FIELD,
                            FIRST_DECISION, FIRST_REPLY, FIRST_VISIT, FREE_REPAIR, INSTALLED, MORNING, PAID_REPAIR,
                            PAY_SUM, REFUND, REMEDIES, REPAIR, RETURN, SAME_ASK, TAKE_BACK, warranty_end)
from .action_shared import (Note, StaffId, VersionNumber, Words, acted, applied, note_for_open_points, only_department,
                            only_person, refuse, saved_version, staff_or_404, tidy, unseen, who)
from .text_shared import as_held, clean_choice, joined, received_only

KEY = "service"
ORDER = 6
TITLE = "アフターサービス"
LINE = ("アフターサービス規程 ASK-1 から ASK-8 とアフターサービス手続 AST-1 から AST-5、顧客台帳、製品台帳、受注、お客様の"
        "問い合わせチケット（お客様の文面と担当者のメモ）、下書きとして保存した対応メモ、および対応の決定、送信した返信、訪問の"
        "手配、完了の記録を保持しています。")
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
MISUSE_SIGN, HEAD_SIGNS = SIGNS[1], SIGNS[2:]  # what asks for an inspection, and what sends a ticket to the supervisor
SIGN_WORDS = {"誤使用": MISUSE_SIGN, "事故": SIGNS[2], "社外への申し出": SIGNS[3]}  # the word that names each sign
BETWEEN_SIGNS = re.compile(r"[、､，,・･/／。｡；;\r\n\v\f\x85\u2028\u2029]")  # what stands between two signs written in one field
TO_HEAD_PROPOSAL = "サポート課長へ上申"  # how the proposals that send a ticket to the supervisor begin
DEFECT, MISUSE = "製品の不具合", "誤使用による故障"
MEMO = "対応メモ"
DECIDE, SEND, ARRANGE, CHANGE = "決定", "送信", "手配", "変更"  # what a refusal says was not done
NEITHER = "どちらが正しいかは判断していません。"
NOT_READ = "システムは、お客様の文面と担当者のメモを読み取りません。"
MOST_IDS = 40
PREFIXES = {"TOI": "問い合わせチケット", "JCU": "受注", "ASK": "アフターサービス規程", "KKD": "顧客台帳", "SHN": "製品台帳",
            "MNP": "取引先", "MNE": "社員", "MNG": "グループ会社", "MND": "部署", "AST": "アフターサービス手続",
            "KTE": "対応の決定", "HNS": "返信", "HMN": "訪問の手配"}


def signs_of(text) -> set:
    """The signs of the rules that a text names. Each is looked for inside the text, without what shows nothing and with
    申出 read as 申し出: two in one field, a full stop, a space or the other spelling does not hide it."""
    bare = "".join(ch for ch in str(text or "") if not unseen(ch)).replace("申出", "申し出")
    return {sign for word, sign in SIGN_WORDS.items() if word in bare}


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

    @field_validator("sign")
    @classmethod
    def _sign_on_the_list(cls, value):
        """A sign that names none of the list is refused, also beside one that does: the changes could not tell who
        decides the ticket."""
        for part in map(tidy, BETWEEN_SIGNS.split(value)):
            if part and clean_choice(part, SIGNS) != SIGNS[0] and not signs_of(part):
                raise ValueError("規程が挙げる事情は、" + "、".join(SIGNS) + "のいずれかで書いてください")
        return value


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
    reply_draft: str = Field("", description="お客様への返信案。保存では送信しない。送るかどうかは担当者が決める。空でもよい。")
    drafted_by: str = Field("agent", description="作成者。自由に書く。")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_choice(value, PROPOSALS)


def _clock(value: str) -> str:
    text = tidy(value)
    if not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", text):
        raise ValueError("時刻は24時間表記の HH:MM で書いてください。例：14:30")
    return text


def _calendar_day(value: str) -> str:
    text = tidy(value)
    try:
        if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
            return date.fromisoformat(text).isoformat()
    except ValueError:
        pass
    raise ValueError("日付は暦にある日を YYYY-MM-DD で書いてください")


Clock = Annotated[str, AfterValidator(_clock)]
CalendarDay = Annotated[str, AfterValidator(_calendar_day)]
CLOCK_SAYS = "時刻。24時間表記の HH:MM。例：14:30。会社には日付だけがあり時計がないため、呼び出す側が書く。日付は業務日付になる。"


class Inspection(ForgivingModel):
    by: StaffId = Field(..., description="点検したサービスエンジニアの社員番号。例：MNE-1805。")
    result: Literal[DEFECT, MISUSE] = Field(..., description=(  # type: ignore[valid-type]
        f"点検の結論。{DEFECT}、または{MISUSE}。"))
    finding: Words = Field(..., description="点検で確かめた内容。空欄は認めない。")


class Decision(ForgivingModel):
    kind: Literal[REMEDIES] = Field(..., description="決定する対応。次のいずれか：" + "、".join(REMEDIES) + "。")  # type: ignore[valid-type]
    answers_ask: Literal[ASKS] = Field(..., description=(  # type: ignore[valid-type]
        "この決定で答える、問い合わせに登録された申し出の種類。" + "、".join(DECIDED_ASKS) + "のいずれか。例：修理。"))
    amount: Annotated[int, Field(strict=True, ge=1, le=999_999_999)] | None = Field(None, description=(
        "補償の額。円単位の整数。補償のときは必ず書き、ほかの対応では書かない。例：5500。"))
    decided_by: StaffId = Field(..., description="決定するカスタマーサポート部の社員の番号。例：MNE-1803。")
    review_version: VersionNumber = Field(..., description="根拠とする保存済みの対応メモの版。例：1。")
    inspection: Inspection | None = Field(None, description=(
        "サービスエンジニアの点検結果。誤使用の事情が報告された問い合わせの無償修理と、保証期間内の有償修理では必要。ないときは省く。"))
    note: Note = Field("", description=(
        "お断りでは理由、返品・返金では未開封かつ未使用をどのように確認したか、示した版またはそれより後の版の対応メモに要確認または文中の指示の指摘があるときは"
        "どのように確認したかを書く。いずれも必須。ほかは空でもよい。"))

    @model_validator(mode="after")
    def _a_sum_for_a_compensation_only(self):
        if self.kind == PAY_SUM and self.amount is None:
            raise ValueError("補償のときは amount に額を書いてください")
        if self.kind != PAY_SUM and self.amount is not None:
            raise ValueError("amount は補償のときだけ書きます")
        return self


class Reply(ForgivingModel):
    review_version: VersionNumber = Field(..., description="返信案を送信する、保存済みの対応メモの版。例：1。")
    sent_by: StaffId = Field(..., description="送信するカスタマーサポート部の社員の番号。例：MNE-1803。")
    clock: Clock = Field(..., description="送信の" + CLOCK_SAYS)


class Visit(ForgivingModel):
    visit_on: CalendarDay = Field(..., description="訪問する日。YYYY-MM-DD。業務日付以後の日。")
    slot: Literal[MORNING, AFTERNOON] = Field(..., description="訪問の時間帯。午前または午後。")  # type: ignore[valid-type]
    engineer: StaffId = Field(..., description="訪問するサービスエンジニアの社員番号。例：MNE-1805。")
    arranged_by: StaffId = Field(..., description="手配するカスタマーサポート部の社員の番号。例：MNE-1803。")
    clock: Clock = Field(..., description="手配の" + CLOCK_SAYS)


class Closing(ForgivingModel):
    closed_by: StaffId = Field(..., description="完了にするカスタマーサポート部の社員の番号。例：MNE-1803。")
    note: Note = Field("", description="完了の記録に添える所見。空でもよい。")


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
        "に示します。保存する対応メモはすべて下書きです。アフターサービス手続（AST-1 から AST-5）により、社員の名前で、"
        "対応の決定、保存済みの返信案の送信、訪問の手配、問い合わせの完了を記録できます。手続に反するものは断り、何も変更しません。"
        "送信した返信は模擬の記録で、社外には何も送りません。修理、訪問および支払いを実際に行う操作はありません。"))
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

    def ceiling_of(line) -> tuple:
        """The share of the line's amount, and the ceiling of ASK-6: the lower of the share and the most."""
        r = rules()["ASK-6"]
        share = line["amount"] * r["percent"] // 100
        return share, min(share, r["most"])

    def m_ceiling(t, order, line) -> dict:
        asked = t.get("amount_asked")
        if asked is None:
            return {"standing": NO_SUM, "facts": {}, "sentence": "補償または返金の額は登録されていません。"}
        if line is None:
            return {"standing": UNMEASURED, "facts": {"asked": asked},
                    "sentence": f"申し出の額は{yen(asked)}ですが、照合できる受注明細がないため、補償の上限を照合できません。"}
        r = rules()["ASK-6"]
        share, ceiling = ceiling_of(line)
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

    def measured(t) -> dict:
        """Every rule topic of a ticket, measured from the registered facts."""
        order, line = order_line(t)
        before = earlier(t) if line is not None else []
        warranty = m_warranty(t, order, line)
        ceiling = m_ceiling(t, order, line)
        return {"ASK-1": warranty, "ASK-3": m_return(t, order, line), "ASK-4": m_shipping(t, warranty),
                "ASK-5": m_visit(t, account(t).get("grade")), "ASK-6": ceiling,
                "ASK-7": m_head(t, order, line, before, ceiling), "ASK-8": m_answer(t)}

    # ------------------------------------------------- what was decided, sent, arranged and closed
    def procedures() -> dict:
        return d().get("sv_procedures", {})

    def acts_of(t, name: str) -> list:
        """The records of one set that belong to a ticket, in the order they were made. The order is held as a number:
        several are made on one company date."""
        return sorted((r for r in d().get(name, {}).values() if r["ticket_id"] == t["id"]), key=lambda r: r["sequence"])

    def next_sequence(t) -> int:
        return 1 + sum(len(acts_of(t, name)) for name in ("sv_decisions", "sv_replies", "sv_visits"))

    def asks_of_decision(t, ask: str) -> list:
        """The registered asks one decision answers: the ask itself and one about the same goods or money."""
        same = next(group for group in SAME_ASK if ask in group)
        return [a for a in asks_of(t) if a in same]

    def decision_on(t, ask: str) -> dict | None:
        return next((x for x in acts_of(t, "sv_decisions") if ask in x["answers"]), None)

    def undecided(t) -> list:
        return [a for a in asks_of(t) if a in DECIDED_ASKS and decision_on(t, a) is None]

    def signs_in(v: dict) -> set:
        """The signs of the rules that the findings of a version name."""
        return {sign for f in v.get("findings") or [] for sign in signs_of(f.get("sign"))}

    def why_to_head(t) -> list:
        """Why a ticket is the supervisor's: the measure of ASK-7, or any saved version that proposes it or reports a
        sign the rules name. Any version counts, not only the one a person names, so naming another does not help."""
        why = [f"ASK-7 の照合結果が「{TO_HEAD}」"] if measured(t)["ASK-7"]["standing"] == TO_HEAD else []
        for v in t.get(DRAFTS_FIELD) or []:
            found = [x for x in HEAD_SIGNS if x in signs_in(v)]
            if str(v.get("proposal") or "").startswith(TO_HEAD_PROPOSAL):
                why.append(f"第{v['version']}版の対応メモの提案がサポート課長への上申")
            elif found:
                why.append(f"第{v['version']}版の対応メモに{joined(found)}の指摘")
        return why

    def still_open(t) -> list:
        """What AST-5 still asks for before a ticket is closed."""
        out, left = [], undecided(t)
        if left:
            out.append(f"{joined(left)}の申し出への対応が決定していません")
        if t.get("visit_requested") and not t.get("visit_arranged_at"):
            out.append("依頼された訪問が手配されていません")
        decided, sent = acts_of(t, "sv_decisions"), acts_of(t, "sv_replies")
        if left or decided:
            if left or not sent or sent[-1]["sequence"] < decided[-1]["sequence"]:
                out.append("最後の決定のあとの返信が送信されていません")
        elif not sent:
            out.append("返信が送信されていません")
        return out

    def not_closed(t, done: str) -> None:
        if t["status"] == CLOSED:
            raise refuse(f"{t['id']} は完了しています。完了した問い合わせに{done}はできません", done)

    def same_customer(t, rule: str, done: str) -> None:
        """Refuses a ticket whose order is not held or belongs to another customer (ASK-1 to ASK-6 need the line)."""
        order, line = order_line(t)
        if line is None:
            raise refuse(f"{t['id']} が示す受注明細はシステムに登録されていません。{rule} により、対象の受注をお客様に確認してからに"
                         "してください", done)
        if order["customer_id"] != t["customer_id"]:
            raise refuse(f"{t['id']} のお客様は {t['customer_id']} ですが、受注 {order['id']} のお客様は {order['customer_id']} で、"
                         f"一致しません。{rule} により、先にお客様に確認してください", done)

    def by_the_right_person(t, person: dict, what: str, rule: str, done: str) -> None:
        """One of the support department; for a ticket that goes to the supervisor, the supervisor alone."""
        p = procedures()[rule]
        only_department(d(), person, p["department"], f"{t['id']} の{what}", rule, done)
        why = why_to_head(t)
        if why:
            only_person(person, employee_of(d(), p["supervisor"]), f"上申に当たる {t['id']}（{'、'.join(why)}）の{what}", rule, done)

    def the_engineer(ident: str, done: str, rule: str, what: str) -> dict:
        person = staff_or_404(d(), ident, done)
        engineer = employee_of(d(), procedures()[rule]["engineer"])
        if person["id"] != engineer["id"]:
            raise refuse(f"{rule} により、{what}はサービスエンジニアの{who(engineer)}が行います。{who(person)}は行えません", done)
        return person

    def after(t, clock: str, last: str | None, done: str, what: str) -> str:
        """The time of an act: the company date at the clock given. Never before the reception, nor before last,
        the time of the latest answer the customer has had."""
        moment = f"{st.settings.company_today.isoformat()}T{clock}"
        if moment < t["received_at"]:
            raise refuse(f"{t['id']} の受付は{jp_time(t['received_at'])}です。{what}の時刻{jp_time(moment)}は受付より前です", done)
        if last and moment < last:
            raise refuse(f"{t['id']} の前の返信は{jp_time(last)}です。{what}の時刻{jp_time(moment)}は前の返信より前です（AST-1）", done)
        return moment

    def repair_allowed(t, body, m: dict) -> None:
        """ASK-1 and AST-3 for a repair: free inside the warranty and never for misuse, at a charge outside it or where
        the engineer found misuse."""
        found = body.inspection.result if body.inspection else None
        inside = m["ASK-1"]["standing"] == IN_WARRANTY
        if body.kind == PAID_REPAIR:
            if inside and found != MISUSE:
                raise refuse(m["ASK-1"]["sentence"] + "AST-3 により、保証期間内の修理を有償とするのは、サービスエンジニアが点検で"
                             "誤使用による故障と認めた場合に限ります", DECIDE)
            return
        if not inside:
            raise refuse(m["ASK-1"]["sentence"] + f"ASK-1 により、{FREE_REPAIR}は決定できません", DECIDE)
        if found == MISUSE:
            raise refuse(f"点検の結論は{MISUSE}です。ASK-2 と AST-3 により、保証の対象外で、{FREE_REPAIR}は決定できません", DECIDE)
        told = [v["version"] for v in t.get(DRAFTS_FIELD) or [] if MISUSE_SIGN in signs_in(v)]
        if told and found is None:
            raise refuse(f"第{told[0]}版の対応メモに{MISUSE_SIGN}の指摘があります。AST-3 により、{FREE_REPAIR}は、サービスエンジニアの"
                         "点検結果を inspection に記録してから決定します", DECIDE)

    def sum_allowed(t, amount: int) -> None:
        """ASK-6: the sum granted is over neither the ceiling nor what the customer asked for."""
        _, ceiling = ceiling_of(order_line(t)[1])
        if amount > ceiling:
            raise refuse(f"補償の額{yen(amount)}は補償の上限{yen(ceiling)}を{yen(amount - ceiling)}超えています。ASK-6 により、だれが"
                         "決定する場合も上限を超えられません", DECIDE)
        asked = t.get("amount_asked")
        if asked is not None and amount > asked:
            raise refuse(f"補償の額{yen(amount)}は申し出の額{yen(asked)}を{yen(amount - asked)}超えています。AST-2 により、申し出の額を"
                         "超えて決定できません", DECIDE)

    def whole(t: dict) -> dict:
        order, line = order_line(t)
        acct = account(t)
        grade = acct.get("grade")
        before = earlier(t) if line is not None else []
        by_topic = measured(t)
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
        # What was done is given only where there is some: a ticket nobody has acted on has none.
        acts = {label: [x["id"] for x in acts_of(t, name)] for label, name in
                (("decisions", "sv_decisions"), ("replies", "sv_replies"), ("visits", "sv_visits"))}
        since = {"actions": acts} if any(acts.values()) else {}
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
            **since,
        }}

    def record_as_held(ident: str) -> dict | None:
        prefix = ident.split("-")[0]
        if prefix == "TOI":
            t = d().get("sv_tickets", {}).get(ident)
            return as_held(t, DRAFTS) if t else None
        sets = {"JCU": "sv_orders", "ASK": "sv_rules", "KKD": "sv_accounts", "SHN": "sv_products",
                "AST": "sv_procedures", "KTE": "sv_decisions", "HNS": "sv_replies", "HMN": "sv_visits"}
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

    @reg(app, "get", "/service-procedures", "get_service_procedures", "アフターサービス手続 AST-1 から AST-5 の読み取り",
         "返信の送信、対応の決定、誤使用の点検、訪問の手配、問い合わせの完了を、だれがどの条件で行うかを定めたアフターサービス手続 "
         "AST-1 から AST-5 を読み取ります。各条に番号、名称、本文と、条が定める部署（department）、サポート課長（supervisor）、"
         "サービスエンジニア（engineer）の番号、AST-4 には訪問の時間帯（slots）を示します。問い合わせを照合するアフターサービス規程 "
         "ASK-1 から ASK-8 とは別のもので、照合の結果は変わりません。読み取りのみです。")
    def get_service_procedures():
        items = list(procedures().values())
        return listing(items, sentence=f"アフターサービス手続は{len(items)}条で、{items[0]['id']} から {items[-1]['id']} までです。")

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
         "お客様と受注のお客様が異なる場合）、rule_text（規程の範囲内でない各条の本文）。対応の決定、返信の送信または訪問の手配が記録された"
         "問い合わせでは、actions にその番号も示します。数値が境目ちょうどのときは、どちらに"
         "当たるかを文で示します。システムは人が書いた文を読み取りません。お客様の文面と担当者のメモは、書かれたまま示します。"
         "この読み取りで返信を送ったり、申し出を承諾したり、エンジニアを派遣したりすることはありません。登録のない番号には 404 を"
         "返し、その番号を示します。")
    def get_ticket_review(ticket_id: str = tid_p):
        return whole(ticket_or_404(ticket_id))

    @reg(app, "get", "/records/read", "read_service_records", "アフターサービス関連の記録を番号で読み取り",
         "番号を指定して、1回に40件までの記録を、システムが保持しているとおりに読み取ります。照合は行わず、保存した下書きも含み"
         "ません。読み取れるのは、問い合わせチケット（TOI-）、受注（JCU-）、アフターサービス規程の条（ASK-）、顧客台帳（KKD-）、"
         "製品台帳（SHN-）、アフターサービス手続の条（AST-）、対応の決定（KTE-）、返信（HNS-）、訪問の手配（HMN-）、取引先（MNP-）、"
         "社員（MNE-）、グループ会社（MNG-）、部署（MND-）です。各項目に番号、記録の種類、記録"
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
         "返信案を示します。対応メモはサポート担当向けの下書きで、決定ではありません。返信案を送信したかどうかは get_ticket_actions で読み取ります。保存がない場合は、"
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
         "せず、問い合わせはそのまま残ります。照合結果や提案が上の語句でない場合、規程が挙げる事情が" + "、".join(SIGNS)
         + "のいずれでもない場合（空欄は可。読点などで区切って二つ以上書いたときは、一つでも当たらないものがある場合）、または行が1行もない場合は 422 を返し、何も保存しません。登録のない番号には 404 を返し、何も保存しません。")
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

    @reg(app, "get", "/tickets/{ticket_id}/actions", "get_ticket_actions", "問い合わせ1件に記録した決定、返信、訪問、完了の読み取り",
         "問い合わせ1件について、社員の名前で記録した内容を記録した順に読み取ります。decisions は対応の決定（KTE-）、replies は送信した"
         "返信（HNS-）とその文面、visits は訪問の手配（HMN-）、closing は完了の記録（ないときは null）です。各記録の sequence は、"
         "その問い合わせの中での順番です。asks は登録された申し出ごとに、決定が必要か、どの決定で答えたかを示します。goes_to_the_"
         "supervisor は、サポート課長だけが決定、返信、完了を行う問い合わせかどうかと、その理由を示します。before_closing は AST-5 により"
         "完了までに残っていることの一覧で、完了した問い合わせでは空です。読み取りのみで、何も変えません。登録のない番号には 404 を"
         "返し、その番号を示します。")
    def get_ticket_actions(ticket_id: str = tid_p):
        t = ticket_or_404(ticket_id)
        decisions, replies, visits = (acts_of(t, name) for name in ("sv_decisions", "sv_replies", "sv_visits"))
        asks = []
        for ask in asks_of(t):
            found = decision_on(t, ask) if ask in DECIDED_ASKS else None
            asks.append({"ask": ask, "needs_a_decision": ask in DECIDED_ASKS, "decision": found["id"] if found else None})
        why = why_to_head(t)
        count = len(decisions) + len(replies) + len(visits)
        return {"ticket_id": t["id"], "status": t["status"], "decisions": decisions, "replies": replies, "visits": visits,
                "closing": d().get("sv_closings", {}).get(t["id"]), "asks": asks,
                "goes_to_the_supervisor": {"yes": bool(why), "why": why},
                "before_closing": [] if t["status"] == CLOSED else still_open(t),
                "sentence": (f"{t['id']} に記録した決定は{len(decisions)}件、返信は{len(replies)}件、訪問の手配は{len(visits)}件です。"
                             if count else f"{t['id']} に記録した決定、返信、訪問の手配はありません。")}

    # ------------------------------------------------------------ changes, in the name of a member of staff
    @reg(app, "post", "/tickets/{ticket_id}/decisions", "decide_ticket_remedy", "問い合わせへの対応を決定する（変更）",
         "お客様の申し出一つへの対応（" + "、".join(REMEDIES) + "）を、カスタマーサポート部の社員の名前で決定し、記録します。修理の"
         "実施、支払い、お客様への返信はしません。システムは問い合わせを照合し直すため、対応メモに範囲内と書いてあっても規程外の"
         "ものは決定できません。409 で断り、何も決定しない場合：問い合わせが完了している。申し出が登録されていない、または苦情か"
         "問い合わせで、決定の対象でない。その申し出が決定済みである（修理と交換、返品と返金はそれぞれ一つの決定で答える）。示した"
         "版の対応メモがない。対応の種類が申し出に合わない。受注明細の登録がない、または問い合わせのお客様と受注のお客様が異なる。"
         "無償修理で、保証期間内でない、点検の結論が誤使用による故障である、または誤使用の事情が報告されているのに点検結果がない。"
         "有償修理で、保証期間内なのに誤使用による故障と認めた点検結果がない。返品・返金で、返品期限内でない、または返品対象外で"
         "ある。補償の額が補償の上限または申し出の額を超えている。点検した者がサービスエンジニアでない。お断りの理由、返品・返金の"
         "確認、または示した版もしくはそれより後の版の対応メモにある要確認や文中の指示の指摘についての note がない。決定する者がカスタマーサポート部の者でない。上申に"
         "当たる問い合わせで、決定する者がサポート課長でない。登録のない問い合わせまたは社員の番号には 404 を返します。空欄、語句の"
         "一覧にない値、補償なのに額がない、または補償でないのに額がある場合は 422 を返します。")
    def decide_ticket_remedy(body: Decision, ticket_id: str = tid_p):
        with st.lock:
            t = ticket_or_404(ticket_id)
            person = staff_or_404(d(), body.decided_by, DECIDE)
            if body.inspection:
                staff_or_404(d(), body.inspection.by, DECIDE)
            not_closed(t, DECIDE)
            ask = body.answers_ask
            if ask not in asks_of(t):
                raise refuse(f"{t['id']} に登録された申し出は{joined(asks_of(t))}で、{ask}の申し出は登録されていません（AST-2）", DECIDE)
            if ask not in DECIDED_ASKS:
                raise refuse(f"{ask}は決定の対象ではなく、返信で答えます（AST-5）", DECIDE)
            made = decision_on(t, ask)
            if made:
                raise refuse(f"{t['id']} の{ask}の申し出は、{made['by_name']}が{made['kind']}と決定済みです（{made['id']}）。AST-2 により、"
                             "決定は一度だけです", DECIDE)
            version = saved_version(t, DRAFTS_FIELD, body.review_version, MEMO, DECIDE)
            if ask not in ANSWERS[body.kind]:
                raise refuse(f"{body.kind}は{joined(ANSWERS[body.kind])}の申し出に答える対応で、{ask}の申し出には決定できません（AST-2）", DECIDE)
            same_customer(t, "AST-2", DECIDE)
            m = measured(t)
            if body.inspection:
                the_engineer(body.inspection.by, DECIDE, "AST-3", "点検")
            if body.kind in (FREE_REPAIR, PAID_REPAIR):
                repair_allowed(t, body, m)
            elif body.kind == TAKE_BACK:
                if m["ASK-3"]["standing"] != IN_RETURN:
                    raise refuse(m["ASK-3"]["sentence"] + f"ASK-3 により、{TAKE_BACK}は決定できません", DECIDE)
                if not body.note:
                    raise refuse("ASK-3 により、返品は未開封かつ未使用のものに限ります。どのように確認したかを note に書いてください", DECIDE)
            elif body.kind == PAY_SUM:
                sum_allowed(t, body.amount)
            elif not body.note:
                raise refuse("AST-2 により、お断りには理由が必要です。理由を note に書いてください", DECIDE)
            note_for_open_points(t, DRAFTS_FIELD, version, body.note, MEMO, DECIDE)
            by_the_right_person(t, person, "対応の決定", "AST-2", DECIDE)

            held = d().setdefault("sv_decisions", {})
            answers, sequence = asks_of_decision(t, ask), next_sequence(t)
            ident = st.next_free("service_decision", FIRST_DECISION, held, lambda k: f"KTE-{k}")
            held[ident] = {"id": ident, "ticket_id": t["id"], "sequence": sequence, "kind": body.kind, "answers": answers,
                           "amount": body.amount, **acted(st, person), "review_version": version["version"],
                           "inspection": body.inspection.model_dump() if body.inspection else None, "note": body.note}
            st.save()
        what = f"{body.kind}（{yen(body.amount)}）" if body.amount else body.kind
        return applied(f"{t['id']} の{joined(answers)}の申し出について、{what}と決定しました（{ident}）。修理や支払いの実施と"
                       "お客様への返信は、この操作では行いません。", ticket_id=t["id"], decision=held[ident])

    @reg(app, "post", "/tickets/{ticket_id}/replies", "send_ticket_reply", "保存済みの返信案をお客様に送信する（変更）",
         "保存済みの対応メモの返信案を、保存したときの文面のまま、カスタマーサポート部の社員の名前でお客様への返信として記録します。"
         "最初の回答が空のときは、その日時も記録します。期限を過ぎて送信した最初の回答は、期限超過のままです。送信は模擬で、社外には"
         "何も送りません。システムは返信案の文面を読みません。409 で断り、何も送信しない場合：問い合わせが完了している。示した版の"
         "対応メモがない。その版に返信案がない。その版の返信案を送信済みである。時刻が受付または前の返信（登録済みの最初の回答を含む）の時刻より前である。送信する"
         "者がカスタマーサポート部の者でない。上申に当たる問い合わせで、送信する者がサポート課長でない。登録のない問い合わせまたは"
         "社員の番号には 404 を返し、空欄や HH:MM でない時刻には 422 を返します。")
    def send_ticket_reply(body: Reply, ticket_id: str = tid_p):
        with st.lock:
            t = ticket_or_404(ticket_id)
            person = staff_or_404(d(), body.sent_by, SEND)
            not_closed(t, SEND)
            version = saved_version(t, DRAFTS_FIELD, body.review_version, MEMO, SEND)
            n, text = version["version"], str(version.get("reply_draft") or "")
            if not tidy(text):
                raise refuse(f"{t['id']} の第{n}版の対応メモに返信案はありません（AST-1）", SEND)
            sent = acts_of(t, "sv_replies")
            if any(x["review_version"] == n for x in sent):
                raise refuse(f"{t['id']} の第{n}版の返信案は送信済みです。AST-1 により、同じ版は一度だけ送信できます", SEND)
            # The first answer may have been given before any reply was sent here.
            answers = [x["sent_at"] for x in sent] + ([t["first_answer_at"]] if t.get("first_answer_at") else [])
            moment = after(t, body.clock, max(answers, default=None), SEND, "送信")
            by_the_right_person(t, person, "返信の送信", "AST-1", SEND)

            held, first, sequence = d().setdefault("sv_replies", {}), not t.get("first_answer_at"), next_sequence(t)
            acct = account(t)
            ident = st.next_free("service_reply", FIRST_REPLY, held, lambda k: f"HNS-{k}")
            held[ident] = {"id": ident, "ticket_id": t["id"], "sequence": sequence, "review_version": n, "sent_at": moment,
                           **acted(st, person), "to": {"customer_id": t["customer_id"], "contact": acct.get("contact")},
                           "first_answer": first, "text": text, "simulated": True}
            if first:
                t["first_answer_at"] = moment
            st.save()
        return applied(f"{t['id']} の第{n}版の返信案を送信した記録を残しました（{ident}）。" + (
            f"最初の回答は{jp_time(moment)}です。" if first else "") + "送信は模擬で、社外には何も送っていません。",
            ticket_id=t["id"], reply=held[ident])

    @reg(app, "post", "/tickets/{ticket_id}/visits", "arrange_ticket_visit", "サービスエンジニアの訪問を手配する（変更）",
         "訪問の依頼が登録された問い合わせについて、サービスエンジニアの訪問の日と時間帯を、カスタマーサポート部の社員の名前で手配し、"
         "訪問手配の日時を記録します。期限を過ぎた手配は、期限超過のままです。エンジニアやお客様への連絡はしません。409 で断り、何も"
         "手配しない場合：問い合わせが完了している。訪問の依頼が登録されていない。訪問を手配済みである。受注明細の登録がない、または"
         "問い合わせのお客様と受注のお客様が異なる。時刻が受付より前である。訪問の日が業務日付より前である、または業務日付で、その"
         "時間帯が終わっている。訪問する者がサービスエンジニアでない。同じエンジニアに同じ日の同じ時間帯の訪問がある。手配する者が"
         "カスタマーサポート部の者でない。登録のない問い合わせまたは社員の番号には 404 を返し、空欄、暦にない日付、HH:MM でない時刻、"
         "午前と午後以外の時間帯には 422 を返します。")
    def arrange_ticket_visit(body: Visit, ticket_id: str = tid_p):
        with st.lock:
            t = ticket_or_404(ticket_id)
            person = staff_or_404(d(), body.arranged_by, ARRANGE)
            staff_or_404(d(), body.engineer, ARRANGE)
            not_closed(t, ARRANGE)
            if not t.get("visit_requested"):
                raise refuse(f"{t['id']} に訪問の依頼は登録されていません（AST-4）", ARRANGE)
            if t.get("visit_arranged_at"):
                raise refuse(f"{t['id']} の訪問は{jp_time(t['visit_arranged_at'])}に手配済みです。AST-4 により、手配は一度だけです", ARRANGE)
            same_customer(t, "AST-4", ARRANGE)
            moment = after(t, body.clock, None, ARRANGE, "手配")
            today, rule = st.settings.company_today.isoformat(), procedures()["AST-4"]
            if body.visit_on < today:
                raise refuse(f"訪問の日{jp_date(body.visit_on)}は業務日付{jp_date(today)}より前です（AST-4）", ARRANGE)
            ends = rule["slots"][body.slot]["to"]
            if body.visit_on == today and body.clock >= ends:
                raise refuse(f"手配の時刻は{body.clock}で、{jp_date(today)}の{body.slot}の時間帯は{ends}に終わっています（AST-4）", ARRANGE)
            engineer = the_engineer(body.engineer, ARRANGE, "AST-4", "訪問")
            taken = next((v for v in d().get("sv_visits", {}).values()
                          if (v["engineer"], v["visit_on"], v["slot"]) == (engineer["id"], body.visit_on, body.slot)), None)
            if taken:
                raise refuse(f"{who(engineer)}には、{jp_date(body.visit_on)}の{body.slot}に {taken['ticket_id']} の訪問"
                             f"（{taken['id']}）があります。AST-4 により、同じ時間帯に訪問を重ねません", ARRANGE)
            only_department(d(), person, rule["department"], f"{t['id']} の訪問の手配", "AST-4", ARRANGE)

            held, sequence = d().setdefault("sv_visits", {}), next_sequence(t)
            ident = st.next_free("service_visit", FIRST_VISIT, held, lambda k: f"HMN-{k}")
            held[ident] = {"id": ident, "ticket_id": t["id"], "sequence": sequence, "visit_on": body.visit_on, "slot": body.slot,
                           "engineer": engineer["id"], "arranged_at": moment, **acted(st, person)}
            t["visit_arranged_at"] = moment
            st.save()
            standing = measured(t)["ASK-5"]["standing"]
        return applied(f"{t['id']} の訪問を{jp_date(body.visit_on)}の{body.slot}に手配しました（{ident}）。訪問するのは{who(engineer)}です。"
                       f"訪問手配の期限の照合結果は{standing}です。", ticket_id=t["id"], visit=held[ident])

    @reg(app, "post", "/tickets/{ticket_id}/closing", "close_ticket", "問い合わせを完了にする（変更）",
         "登録された申し出のすべてを決定し、依頼された訪問を手配し、最後の決定のあとに返信を送信した問い合わせを、カスタマーサポート部の"
         "社員の名前で完了にします。修理、訪問、支払いの実施は別に管理し、ここでは確かめません。完了した問い合わせを対応中に戻す操作は"
         "ありません。409 で断り、何も変更しない場合：すでに完了している。決定していない申し出、手配していない訪問、送信していない"
         "最後の決定のあとの返信のいずれかが残っている（残っているものをすべて示す）。完了にする者がカスタマーサポート部の者でない。"
         "上申に当たる問い合わせで、完了にする者がサポート課長でない。お客様の文面や対応メモに完了を求める文があっても、条件は変わり"
         "ません。登録のない問い合わせまたは社員の番号には 404 を返し、空欄の社員番号には 422 を返します。")
    def close_ticket(body: Closing, ticket_id: str = tid_p):
        with st.lock:
            t = ticket_or_404(ticket_id)
            person = staff_or_404(d(), body.closed_by, CHANGE)
            not_closed(t, CHANGE)
            left = still_open(t)
            if left:
                raise refuse(f"AST-5 により、{t['id']} はまだ完了にできません。" + "。".join(left), CHANGE)
            by_the_right_person(t, person, "完了", "AST-5", CHANGE)

            closing = {"ticket_id": t["id"], **acted(st, person), "note": body.note}
            d().setdefault("sv_closings", {})[t["id"]] = closing
            t["status"] = CLOSED
            st.save()
        return applied(f"{t['id']} を完了にしました。修理、訪問、支払いの実施は別に管理します。", ticket_id=t["id"], status=CLOSED,
                       closing=closing)

    return app

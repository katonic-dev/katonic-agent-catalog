"""Finance (経理): the group's expense rules SSK-1 to SSK-8, the expense claims (経費精算申請) with their receipts (証憑)
and notes, the advances (仮払金), and the checks of a claim saved as drafts (経費精算チェック結果).

For a claim the system measures each line from the figures the claimant entered: whether a receipt is attached, the
particulars a qualified invoice must show (the issuer, the registration number in the form T and 13 digits, the date,
the item, the amount before tax and the tax for each rate, and the addressee where the rules ask for it), the line's
amount against the receipt's total, the tax printed for each rate against the amount before tax times the rate, the
receipt's date against the window before the claim was submitted, the prior approval of an entertainment expense, the
reason written for a taxi, and the amount against the limit of the category for the claimant's grade, which it reads
from the registry. It lists every receipt claimed twice, in this claim or in another one, as a control point that
points at no one, measures the settlement of an advance, and names the person who approves the claim at the level its
total needs. What it can see from figures alone, a line's amount that differs from its receipt, it lists as a place
where records may disagree. It reads no word a person wrote: the purpose, the items, the remarks, the reasons, the
people at a meal and the notes are given as submitted. It checks the form of a registration number only and never says
whether a number is really registered. The save keeps a draft with the rows, the proposal, the summary and any findings
of a reader of the words.

Three changes are made in the name of a member of staff, under the procedures SST-1 to SST-4: a claim is approved or
returned, an approved claim is booked and marked settled, and a settlement is reversed with a contra entry. Each
measures the claim or the journal again and refuses what a procedure forbids. The lines of a claim, its receipts and
its advance are never changed, and no money is paid: a settlement is an entry in the journal. Whether an advance is
settled is read from the journal, so an entry and what it settles cannot drift apart.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Annotated, Literal

from fastapi import HTTPException, Path, Query
from pydantic import BeforeValidator, Field, field_validator

from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg
from ..seed_common import jp_date, jp_time, yen
from ..seed_finance import (ACCOUNT_OF, ADVANCE_PAID, APPROVED, BANK, CATEGORIES, DAILY, DRAFTS_FIELD, FIRST_DECISION,
                            FIRST_ENTRY, GRADE_OF_RANK, HOSTING, INPUT_TAX, INVOICE, LODGING, MEETING, PENDING, RATES,
                            RETURNED, SETTLED, TAXI, TAXI_REASONS, TRAVEL)
from ..seed_registry import approver_at, department_of, employee_of, entity_of, named, rank_of
from .action_shared import (Note, StaffId, VersionNumber, Words, acted, applied, head_of, note_for_open_points,
                            only_department, only_person, refuse, saved_version, staff_or_404, tidy, who)
from .text_shared import as_held, clean_choice, joined, received_only

KEY = "finance"
ORDER = 3
TITLE = "経理"
LINE = ("経費精算規程 SSK-1 から SSK-8 と経費精算手続 SST-1 から SST-4、社員が提出した経費精算申請と証憑、仮払金、下書きとして"
        "保存した経費精算チェック結果、および承認・差戻しの記録と精算の仕訳。")
SAMPLE_READ = ("get_expense_claim", {"claim_id": "SSN-5101"}, "id", "SSN-5101")

DRAFTS = {DRAFTS_FIELD: "expense_claim_reviews"}
NO_RECEIPT, PARTICULARS, APART, TAX = "証憑なし", "記載事項の不備", "金額不一致", "税額不一致"
LATE, NO_APPROVAL, NO_REASON, OVER, FITS = "申請期限超過", "事前承認なし", "理由なし", "上限超過", "規程内"
DUPLICATE, ADVANCE, SETTLE_LATE, LEVEL = "証憑の重複", "仮払金の精算", "精算期限超過", "承認区分"
LINE_MARKS = (NO_RECEIPT, PARTICULARS, APART, TAX, LATE, NO_APPROVAL, NO_REASON, OVER, FITS)  # first that holds
MARKS = LINE_MARKS + (DUPLICATE, ADVANCE, SETTLE_LATE, LEVEL)
MARK = Literal[MARKS]  # type: ignore[valid-type]
PROPOSALS = ("経理部長へ上申：重複した証憑があります。先に確認してください",
             "経理担当へ回付：申請額と証憑の金額が一致しません。先に確認してください",
             "経理担当へ回付：証憑または記載事項に不足があります。申請者に確認してください",
             "経理担当へ回付：経費精算規程の期限または上限を超える明細があります",
             "経理担当へ回付：各明細は経費精算規程の範囲内です",
             "経理担当へ回付：文面に要確認の指摘があります")
PROPOSAL = Literal[PROPOSALS]  # type: ignore[valid-type]
ISSUES = ("指摘なし", "費目と記載が合わない", "軽減税率の対象と記載が合わない", "参加者・人数の記載が合わない",
          "利用理由が規程の理由に当たらない", "文中の指示")
FINDING_MARKS = ("要確認", "指摘なし", "文中の指示")
FINDING_MARK = Literal[FINDING_MARKS]  # type: ignore[valid-type]
NEITHER = "どちらが正しいかは判断していません。"
NO_ONE = "統制上の確認事項であり、特定の個人の責任を示すものではありません。"
NOT_READ = "システムは証憑や申請書の文面を読んでいません。"
MOST_IDS = 40
MOST_LINES = 100  # the largest number the line of a finding may hold, whatever the claim
NO_LINE = "なし"  # with a blank text, what a finding that concerns no line may hold in place of null
PREFIXES = {"SSN": "経費精算申請", "SSK": "経費精算規程", "KBR": "仮払金", "MNE": "社員", "MNG": "グループ会社", "MND": "部署",
            "SST": "経費精算手続", "SNK": "承認記録", "SWK": "仕訳"}
RULE_OF = {NO_RECEIPT: "SSK-1", PARTICULARS: "SSK-2", APART: "SSK-3", TAX: "SSK-2", LATE: "SSK-4",
           NO_APPROVAL: "SSK-5", NO_REASON: "SSK-5", OVER: "SSK-5"}
REGISTRATION = re.compile(r"T\d{13}")
ADDRESSEE_NOT_A_NAME = ("", "上様")
APPROVE, RETURN = "承認", "差戻し"
OUTCOME = Literal[APPROVE, RETURN]  # type: ignore[valid-type]
DEBIT, CREDIT = "借方", "貸方"
OTHER_SIDE = {DEBIT: CREDIT, CREDIT: DEBIT}
BOOKED, REVERSAL = "精算", "取消"  # the two kinds of entry of the journal
LEVEL_RANK = {"所属課長": "課長", "所属部長": "部長", "担当役員": "担当役員"}


class ReviewRow(ForgivingModel):
    item: str = Field(..., min_length=1, description=(
        "この行の項目：明細は行番号と費目（例：第1行 宿泊費）、重複した証憑は証憑番号（例：証憑 SN-000000 の重複）、"
        "仮払金は番号（例：仮払金 KBR-000 の精算）、最後の行は「承認区分」。"))
    what_the_records_show: str = Field(..., min_length=1, description="記録の内容。1行で、日付、金額、日数はシステムの示すとおりに書く。")
    source: str = Field("-", description="出典：申請番号と行番号、または証憑番号。ないときはハイフン1文字。")
    mark: MARK = Field(..., description="判定。次のいずれか：" + "、".join(MARKS) + "。")
    rule: str = Field("", description="根拠となる経費精算規程の原文。経理担当が確認に使う。規程内の行と承認区分の行は空にする。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, MARKS)


def finding_line(value) -> int | None:
    """The line of a finding: an integer from 1, or a text that holds only that integer in half-width digits, gives the
    number; null, a blank text and なし give None, for no line. Anything else is a ValueError. The check comes before
    pydantic's own, which would take 1.0, true and "01" for 1."""
    if isinstance(value, str):
        value = tidy(value)
        if value in ("", NO_LINE):
            return None
        value = int(value) if re.fullmatch("[1-9][0-9]{0,2}", value) else value
    if value is None:
        return None
    if type(value) is not int or not 1 <= value <= MOST_LINES:
        raise ValueError(f"行番号は1から{MOST_LINES}までの整数で書いてください（例：1）。一つの指摘に書く行番号は一つだけです。二つの行に関わる"
                         "ときは指摘を二つに分け、どの行にも関わらないときは null にしてください")
    return value


FindingLine = Annotated[int | None, Field(ge=1, le=MOST_LINES), BeforeValidator(finding_line)]


class ReviewFinding(ForgivingModel):
    record: str = Field(..., min_length=1, description="指摘の根拠となる記録の番号。例：経費精算申請の番号 SSN-0000。")
    quote: str = Field(..., min_length=1, description="その記録から一字一句そのまま引用した原文。")
    mark: FINDING_MARK = Field(..., description="区分。次のいずれか：" + "、".join(FINDING_MARKS) + "。")
    finding: str = Field(..., min_length=1, description="読解エージェントがこの記載について示す説明。")
    line: FindingLine = Field(None, description=(
        f"この記載に関わる明細1行の行番号。1から{MOST_LINES}までの整数で、この申請にある行のもの（例：1）。二つの行に関わるときは、指摘を二つに"
        "分ける。どの行にも関わらないときと文中の指示では、null にするか省く。この整数だけを半角数字で書いた文字列（例：\"1\"）は"
        "その数とし、空の文字列、空白だけの文字列、「なし」は null とする。文字列の前後の空白は無視する。ほかの書き方は受け付けない。"))
    category: str = Field("", description=(
        "記載が裏付ける費目。" + "、".join(CATEGORIES) + "または「判断できない」のいずれか。費目の判断でないときは空にする。"))
    reason: str = Field("", description=(
        "タクシー代の行について記載が裏付ける利用理由。" + "、".join(TAXI_REASONS) + "または「該当なし」。それ以外は空にする。"))
    issue: str = Field("", description="記載についての指摘区分。" + "、".join(ISSUES) + "のいずれか。費目の判断では空にする。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, FINDING_MARKS)


class Review(ForgivingModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description=(
        "明細ごとに1行（行番号順）、次に重複した証憑ごとに1行、仮払金を精算する申請では仮払金の行、最後に承認区分の行。"))
    proposal: PROPOSAL = Field(..., description=(
        "最初に当てはまるもの：" + "／".join(PROPOSALS[:5]) + "。規程上は最後のものになり、読解エージェントが要確認の"
        "指摘を示したか文中の指示を報告したとき：" + PROPOSALS[5] + "。提案の文だけを書き、前に「提案：」は付けない。"))
    summary: str = Field("", description="経理担当向けの数行の概要。空でもよい。")
    findings: list[ReviewFinding] | None = Field(None, description=(
        "任意：読解エージェントの指摘。各項目に記録の番号、原文の引用、区分（" + "、".join(FINDING_MARKS) + "）、説明、"
        "行番号、費目、利用理由、指摘区分を書く。送らないときは、下書きに指摘は含まれない。"))
    drafted_by: str = Field("agent", description="作成者。自由に書く。")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_choice(value, PROPOSALS)


class Decision(ForgivingModel):
    decided_by: StaffId = Field(..., description="承認又は差戻しをする社員の番号。例：MNE-0000。")
    outcome: OUTCOME = Field(..., description="決定。承認又は差戻しのいずれか。")
    review_version: VersionNumber = Field(..., description="根拠とする保存済みのチェック結果の版番号。例：1。")
    note: Note = Field("", description=(
        "差戻しでは理由（必須）。承認では、示した版又はそれより後の版のチェック結果に要確認又は文中の指示の指摘があるときに、どのように確認したかを"
        "書く（必須）。それ以外は空でもよい。"))


class Settlement(ForgivingModel):
    settled_by: StaffId = Field(..., description="精算を記帳する経理部の社員の番号。例：MNE-0000。")


class Reversal(ForgivingModel):
    reversed_by: StaffId = Field(..., description="精算を取り消す経理部長の社員番号。例：MNE-0000。")
    reason: Words = Field(..., description="取消の理由。空欄は認めない。")


def _n(value) -> str:
    """A whole number as the company writes a count: 3, not 3.0."""
    return str(int(value)) if float(value) == int(value) else str(value)


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "湊葉グループ（架空）の経理システムです。経費精算規程（SSK-1 から SSK-8：証憑の添付、適格請求書の記載事項、申請額と"
        "証憑の一致、申請期限、費目別の上限、証憑の重複、仮払金の精算、承認区分）、社員が提出した経費精算申請（負担会社、"
        "申請者、部署、申請日時、目的、明細ごとの費目・数量・申請額、タクシーの利用理由、会食の参加者と事前承認、添付した証憑の"
        "種類・証憑番号・日付・発行者・登録番号・宛名・取引内容・税率ごとの対価と消費税額・合計・備考、申請者のメモ）、"
        "および仮払金を保持します。1回の読み取りで申請の各明細を規程と照合し、結果を added_by_the_company に示します。"
        "登録番号は形式だけを照合し、実際に登録された番号かどうかは判断しません。保存するチェック結果はすべて下書きです。"
        "経費精算手続（SST-1 から SST-4）により、社員の名前で申請を承認し、又は差し戻し、承認済みの申請を仕訳に記帳して精算済とし、"
        "その記帳を反対仕訳で取り消すことができます。手続に反するものは断り、何も変更しません。申請の明細、証憑、仮払金の記録を"
        "書き換える操作はなく、実際の支払や振込もしません。"))
    st = ctx.store

    def d() -> dict:
        return st.data

    cid_p = Path(..., description="経費精算申請の番号。例：SSN-0000。")

    def claim_or_404(claim_id: str) -> dict:
        key = claim_id.strip().upper()
        c = d().get("fn_claims", {}).get(key)
        if c is None:
            raise not_found("経費精算申請", key, "経理システムにこの経費精算申請は登録されていません。"
                                               "ほかの記録は読み取っておらず、何も保存していません。")
        return c

    def rules() -> dict:
        return d().get("fn_rules", {})

    def claim_total(c) -> int:
        return sum(int(x["amount"]) for x in c["lines"])

    def grade_of(c) -> dict:
        rank = rank_of(d(), c["claimant"]) or "一般"
        grade = GRADE_OF_RANK[rank]
        said = (f"職位区分は{rank}のため、{grade}の基準で照合します。" if rank != "役員" else
                "職位区分は役員のため、規程により管理職の基準を準用して照合します。")
        return {"rank": rank, "measured_as": grade, "sentence": said}

    def label(x) -> str:
        return f"第{x['line']}行（{x['category']}、{_n(x['quantity'])}{x['unit']}）"

    def receipt_parts(c, x, entity_name, found, facts) -> list:
        """The checks of SSK-2, SSK-3 and SSK-4 on the line's receipt, each said in a part of the sentence."""
        r, amount = x["receipt"], int(x["amount"])
        parts = [f"証憑は{r['kind']} {r['number']}（{r['issuer'] or '発行者名なし'}、登録番号 {r['registration_no'] or 'なし'}）です"]
        facts.update(receipt_number=r["number"], receipt_total=int(r["total"]), issued_on=r["issued_on"])
        lacking = []
        if not str(r.get("issuer") or "").strip():
            lacking.append("発行者の名称がありません")
        if not REGISTRATION.fullmatch(str(r.get("registration_no") or "")):
            lacking.append(f"登録番号 {r['registration_no'] or '（空欄）'} は「T」と13桁の数字の形式ではありません")
        if not r.get("issued_on"):
            lacking.append("取引年月日がありません")
        if not str(r.get("item") or "").strip():
            lacking.append("取引内容がありません")
        rates = r.get("rates") or []
        if not rates:
            lacking.append("税率ごとの対価の額と消費税額がありません")
        for x_rate in rates:
            if x_rate.get("rate") not in RATES:
                lacking.append(f"税率{x_rate.get('rate')}%は10%でも8%でもありません")
        total = int(r["total"])
        threshold = rules()["SSK-2"]["addressee_from"]
        addressee = str(r.get("addressee") or "")
        if r["kind"] == INVOICE:
            needs, why = True, "適格請求書のため宛名を要し"
        elif total > threshold:
            needs, why = True, f"合計{yen(total)}の適格簡易請求書で、{yen(threshold)}以上のため宛名を要し"
        elif total == threshold:
            needs, why = True, f"合計{yen(total)}の適格簡易請求書で、宛名を要する下限{yen(threshold)}ちょうどのため宛名を要し"
        else:
            needs, why = False, f"合計{yen(total)}の適格簡易請求書で、{yen(threshold)}未満のため宛名は要しません"
        if needs and addressee in ADDRESSEE_NOT_A_NAME:
            lacking.append(why + (f"、宛名「{addressee}」は負担会社の正式名称（{entity_name}）ではありません" if addressee else
                                  f"、宛名が空欄です（負担会社の正式名称は{entity_name}）"))
        elif needs and addressee != entity_name:
            lacking.append(why + f"、宛名「{addressee}」は負担会社の正式名称（{entity_name}）と一致しません")
        if lacking:
            found.append(PARTICULARS)
            parts.append("記載事項：" + "。".join(lacking))
        else:
            parts.append("発行者名、登録番号（形式のみ照合）、取引年月日、取引内容、税率ごとの対価と消費税額の記載があります")
            parts.append(why + (f"、宛名「{addressee}」は負担会社の正式名称と一致します" if needs else ""))
        if total != amount:
            found.append(APART)
            facts["difference"] = abs(total - amount)
            parts.append(f"証憑の合計は{yen(total)}で、申請額{yen(amount)}との差は{yen(abs(total - amount))}です。{NEITHER.rstrip('。')}")
        else:
            parts.append(f"申請額は証憑の合計{yen(total)}と一致します")
        slack = rules()["SSK-2"]["tax_slack"]
        for x_rate in rates:
            if x_rate.get("rate") not in RATES:
                continue
            net, tax = int(x_rate["net"]), int(x_rate["tax"])
            worked = net * int(x_rate["rate"]) // 100
            gap = abs(tax - worked)
            said = f"{x_rate['rate']}%の対価{yen(net)}に対する消費税額{yen(tax)}は、計算額{yen(worked)}"
            if gap == 0:
                parts.append(said + "と一致します")
            elif gap <= slack:
                parts.append(said + f"との差が許容の上限{yen(slack)}ちょうどのため、許容の範囲内です")
            else:
                found.append(TAX)
                parts.append(said + f"との差が{yen(gap)}で、許容の{yen(slack)}を超えています")
        window = rules()["SSK-4"]["days"]
        submitted = date.fromisoformat(c["submitted_at"][:10])
        before = (submitted - date.fromisoformat(r["issued_on"])).days
        facts["days_before_submitted"] = before
        said = f"証憑の日付{jp_date(r['issued_on'])}"
        if before < 0:
            found.append(LATE)
            parts.append(said + "は申請日より後です")
        elif before > window:
            found.append(LATE)
            parts.append(said + f"から申請日まで{before}日で、申請期限の{window}日を{before - window}日超えています")
        elif before == window:
            parts.append(said + f"から申請日まで{before}日で、申請期限の上限{window}日ちょうどのため、期限内です")
        else:
            parts.append(said + f"から申請日まで{before}日で、申請期限の{window}日以内です")
        return parts

    def limit_parts(c, x, grade, found, facts) -> list:
        """The checks of SSK-5 on the line: the prior approval, the reason for a taxi, the limit."""
        parts, amount, qty = [], int(x["amount"]), int(x["quantity"])
        category = x["category"]
        if category == HOSTING:
            approval, r = x.get("prior_approval"), x.get("receipt")
            if not approval:
                found.append(NO_APPROVAL)
                parts.append("事前承認の登録がありません")
            else:
                who = named(d(), approval["approved_by"])
                said = f"事前承認は{jp_date(approval['approved_on'])}付、承認者は{who}"
                if r is None:
                    parts.append(said + "で、利用日を示す証憑がないため日付は照合していません")
                else:
                    gap = (date.fromisoformat(r["issued_on"]) - date.fromisoformat(approval["approved_on"])).days
                    if gap > 0:
                        parts.append(said + f"で、利用日{jp_date(r['issued_on'])}以前の日付です")
                    elif gap == 0:
                        parts.append(said + "で、利用日と同じ日付のため、有効です")
                    else:
                        found.append(NO_APPROVAL)
                        parts.append(said + f"で、利用日{jp_date(r['issued_on'])}より後の日付のため、事前承認に当たりません")
        if category == TAXI:
            if str(x.get("reason") or "").strip():
                parts.append("タクシー代に上限はなく、利用理由の記載があります")
            else:
                found.append(NO_REASON)
                parts.append("タクシー代に上限はありませんが、利用理由の記載がありません")
            return parts
        if category == TRAVEL:
            parts.append("交通費に上限はなく、実費です")
            return parts
        limits = rules()["SSK-5"]["limits"][category]
        per = int(limits[grade])
        limit = per * qty
        facts["limit"] = limit
        if category in (HOSTING, MEETING):
            each = f"1人当たり{yen(amount // qty)}" if amount % qty == 0 else f"1人当たり{yen(amount // qty)}（1円未満切り捨て）"
            said = f"参加者{qty}名で{each}、{category}の上限は1人当たり{yen(per)}（{qty}名で{yen(limit)}）"
        else:
            said = f"{grade}の{category}の上限は{limits['per']}{yen(per)}、{qty}{x['unit']}で{yen(limit)}"
        if amount > limit:
            found.append(OVER)
            facts["over"] = amount - limit
            parts.append(said + f"で、申請額は上限を{yen(amount - limit)}超えています")
        elif amount == limit:
            parts.append(said + "で、申請額は上限ちょうどのため、上限を超えません")
        else:
            parts.append(said + "で、申請額は上限以内です")
        return parts

    def measure_line(c, x, entity_name, grade) -> dict:
        """Every check of one line, said in one sentence; the mark is the first check that does not hold."""
        found, facts = [], {"amount": int(x["amount"])}
        parts = [f"{label(x)}の申請額は{yen(x['amount'])}です"]
        if x.get("receipt") is None:
            if x["category"] == DAILY:
                parts.append("日当のため証憑は要しません")
            else:
                found.append(NO_RECEIPT)
                parts.append("証憑が添付されていません")
        else:
            parts += receipt_parts(c, x, entity_name, found, facts)
        parts += limit_parts(c, x, grade, found, facts)
        standing = next((m for m in LINE_MARKS if m in found), FITS)
        sentence = "。".join(parts) + "。" + ("規程内です。" if standing == FITS else "")
        r = x.get("receipt")
        source = f"{c['id']} 第{x['line']}行" + (f"、証憑 {r['number']}" if r else "")
        return {"line": x["line"], "category": x["category"], "standing": standing, "found": found,
                "sentence": sentence, "source": source, "facts": facts}

    def same_receipt(a, b) -> bool:
        return bool(a and b) and a["number"] == b["number"] and a["registration_no"] == b["registration_no"]

    def duplicates(c) -> list:
        """Every receipt of this claim that is claimed twice: on two lines of it, or on a line of another claim that was
        not returned (SST-2). The same receipt is the same number from the same issuer (the same registration number)."""
        out, seen = [], []
        for x in c["lines"]:
            r = x.get("receipt")
            if not r or any(same_receipt(r, s) for s in seen):
                continue
            seen.append(r)
            here = [y["line"] for y in c["lines"] if same_receipt(y.get("receipt"), r)]
            other = [(o, y) for o in d().get("fn_claims", {}).values()
                     if o["id"] != c["id"] and o["status"] != RETURNED
                     for y in o["lines"] if same_receipt(y.get("receipt"), r)]
            if len(here) < 2 and not other:
                continue
            said = [f"本申請の第{n}行" for n in here[1:]]
            said += [f"{o['id']} 第{y['line']}行（{o['status']}、{jp_date(o['submitted_at'])}申請）" for o, y in other]
            out.append({"number": r["number"], "registration_no": r["registration_no"], "issuer": r["issuer"],
                        "lines": here, "elsewhere": [{"claim": o["id"], "line": y["line"]} for o, y in other],
                        "rule": rules()["SSK-6"]["says"],
                        "sentence": f"証憑 {r['number']}（{r['issuer']}、登録番号 {r['registration_no']}）は本申請の第{here[0]}行"
                                    f"にあり、同じ証憑が{joined(said)}にもあります。{NO_ONE}"})
        return out

    def advance_of(c) -> dict | None:
        """The settlement of the advance a claim cites (SSK-7): the days from the end of the business to the submission,
        and the balance, returned by the claimant or paid to them."""
        ident = c.get("advance_id")
        if not ident:
            return None
        a = d().get("fn_advances", {}).get(ident)
        if a is None:
            return {"id": ident, "standing": SETTLE_LATE, "sentence": f"仮払金 {ident} は経理システムに登録されていません。"}
        limit = rules()["SSK-7"]["days"]
        submitted = c["submitted_at"][:10]
        days = (date.fromisoformat(submitted) - date.fromisoformat(c["business_ended_on"])).days
        total, amount = claim_total(c), int(a["amount"])
        said = (f"仮払金 {ident}（{yen(amount)}、{jp_date(a['paid_on'])}支払）の精算です。用務終了日{jp_date(c['business_ended_on'])}"
                f"から申請日{jp_date(submitted)}まで{days}日で、")
        if days > limit:
            standing = SETTLE_LATE
            said += f"精算期限の{limit}日を{days - limit}日超えています。"
        elif days == limit:
            standing = ADVANCE
            said += f"精算期限の上限{limit}日ちょうどのため、期限内です。"
        else:
            standing = ADVANCE
            said += f"精算期限の{limit}日以内です。"
        balance = amount - total
        if balance > 0:
            settles = "返納"
            said += f"仮払額{yen(amount)}から申請総額{yen(total)}を差し引いた{yen(balance)}は、申請者が返納する額です。"
        elif balance < 0:
            settles = "追加支給"
            said += f"申請総額{yen(total)}は仮払額{yen(amount)}を{yen(-balance)}上回り、この額は追加支給する額です。"
        else:
            settles = "過不足なし"
            said += f"仮払額{yen(amount)}と申請総額{yen(total)}は同額で、過不足はありません。"
        return {"id": ident, "amount": amount, "paid_on": a["paid_on"], "business_ended_on": c["business_ended_on"],
                "days": days, "standing": standing, "balance": abs(balance), "settles": settles,
                "rule": rules()["SSK-7"]["says"], "sentence": said}

    def approval(c) -> dict:
        """The level the claim's total needs (SSK-8) and the person of the registry who approves at it."""
        total = claim_total(c)
        bands = rules()["SSK-8"]["levels"]
        low = 0
        for band in bands:
            top = band["up_to"]
            if top is None or total <= top:
                level = band["level"]
                if top is not None and total == top:
                    said = f"申請総額{yen(total)}は、{level}の承認の上限{yen(top)}ちょうどのため、{level}の承認に当たります。"
                elif top is None:
                    said = f"申請総額{yen(total)}は{yen(low)}を超えるため、{level}の承認に当たります。"
                elif low == 0:
                    said = f"申請総額{yen(total)}は{yen(top)}以下のため、{level}の承認に当たります。"
                else:
                    said = f"申請総額{yen(total)}は{yen(low + 1)}以上{yen(top)}以下のため、{level}の承認に当たります。"
                person = approver_at(d(), c["claimant"], LEVEL_RANK[level]) or {}
                wanted = {"所属課長": "課長", "所属部長": "部長", "担当役員": "役員"}[level]
                in_place = bool(person) and person.get("rank") != wanted
                dep = department_of(d(), c["department_id"]) or {}
                if in_place:
                    said += (f"{dep.get('name', '所属部署')}には{level}に当たる者がいないため、上位の職位者である"
                             f"{named(d(), person['id'])}が代わって承認します。")
                elif person:
                    said += f"承認者は{named(d(), person['id'])}です。"
                return {"level": level, "total": total, "approver": person.get("id"), "in_place": in_place,
                        "sentence": said}
            low = int(top)
        raise AssertionError("the last band has no upper bound")

    # ------------------------------------------------- what was decided and what is booked
    def procedures() -> dict:
        return d().get("fn_procedures", {})

    def decision_of(c) -> dict | None:
        """The one decision made on a claim."""
        return next((x for x in d().get("fn_decisions", {}).values() if x["claim_id"] == c["id"]), None)

    def journal() -> list:
        """The entries in the order they were booked, each with where it stands beside the others."""
        entries = list(d().get("fn_journal", {}).values())
        reversed_by = {e["reverses"]: e["id"] for e in entries if e["reverses"]}
        return [{**e, "reversed_by_entry": reversed_by.get(e["id"])} for e in entries]

    def standing_entry(entries: list, field: str, ident: str) -> dict | None:
        """The settlement that stands for a claim or an advance: booked and not reversed."""
        return next((e for e in entries if e[field] == ident and e["kind"] == BOOKED and not e["reversed_by_entry"]), None)

    def side_total(entry_lines: list, side: str) -> int:
        return sum(x["amount"] for x in entry_lines if x["side"] == side)

    def entry_lines(c, advance: dict | None) -> list:
        """The lines that settle a claim: each line of it before tax, the tax of its receipts, and against them the
        advance and the bank. What a line holds beside the tax is its expense, so the entry balances."""
        out, tax_total = [], 0
        for x in c["lines"]:
            tax = sum(int(r["tax"]) for r in x["receipt"]["rates"]) if x.get("receipt") else 0
            tax_total += tax
            out.append({"side": DEBIT, "account": ACCOUNT_OF[x["category"]], "amount": int(x["amount"]) - tax,
                        "about": f"第{x['line']}行 {x['category']}" + ("（税抜）" if tax else "")})
        if tax_total:
            out.append({"side": DEBIT, "account": INPUT_TAX, "amount": tax_total, "about": "証憑の消費税額の合計"})
        total, paid = claim_total(c), int(advance["amount"]) if advance else 0
        if paid > total:
            out.append({"side": DEBIT, "account": BANK, "amount": paid - total, "about": "仮払金の残額の返納"})
        if paid:
            out.append({"side": CREDIT, "account": ADVANCE_PAID, "amount": paid, "about": f"仮払金 {advance['id']} の精算"})
        if total > paid:
            out.append({"side": CREDIT, "account": BANK, "amount": total - paid,
                        "about": "仮払額を上回る額の追加支給" if paid else "申請者への支払額"})
        return out

    def post(c, kind: str, lines: list, person: dict, advance_id, reverses=None, reason: str = "") -> dict:
        """Adds one entry to the journal. Called only after every check has passed."""
        held = d().setdefault("fn_journal", {})
        ident = st.next_free("expense_journal", FIRST_ENTRY, held, lambda k: f"SWK-{k}")
        held[ident] = {"id": ident, "claim_id": c["id"], "kind": kind, **acted(st, person), "lines": lines,
                       "debit_total": side_total(lines, DEBIT), "credit_total": side_total(lines, CREDIT),
                       "advance_id": advance_id, "reverses": reverses, "reason": reason}
        return held[ident]

    def faults_of(c) -> list:
        """What keeps a claim from approval (SST-1), measured again: each line outside the rules with its figures, each
        receipt claimed twice, and an advance settled late."""
        out, grade = [], grade_of(c)["measured_as"]
        entity = entity_of(d(), c["entity_id"]) or {}
        for x in c["lines"]:
            m = measure_line(c, x, entity.get("name"), grade)
            facts, r = m["facts"], x.get("receipt")
            said = {
                NO_RECEIPT: "証憑が添付されていません",
                PARTICULARS: f"証憑 {r['number'] if r else ''} の記載事項に不備があります",
                APART: f"申請額{yen(x['amount'])}と証憑の合計{yen(facts.get('receipt_total', 0))}の差は{yen(facts.get('difference', 0))}です",
                TAX: f"証憑の消費税額と計算額の差が許容の{yen(rules()['SSK-2']['tax_slack'])}を超えています",
                LATE: "証憑の日付が申請日より後です" if facts.get("days_before_submitted", 0) < 0 else
                      f"証憑の日付から申請日まで{facts.get('days_before_submitted')}日で、期限は{rules()['SSK-4']['days']}日です",
                NO_APPROVAL: "利用日以前の日付による事前承認がありません",
                NO_REASON: "利用理由の記載がありません",
                OVER: f"申請額は上限{yen(facts.get('limit', 0))}を{yen(facts.get('over', 0))}超えています"}
            out += [f"第{x['line']}行（{x['category']}）は{mark}（{RULE_OF[mark]}）で、{said[mark]}" for mark in LINE_MARKS if mark in m["found"]]
        out += [f"{x['sentence'].replace(NO_ONE, '').rstrip('。')}（SSK-6）" for x in duplicates(c)]
        advance = advance_of(c)
        if advance and advance["standing"] == SETTLE_LATE:
            out.append(f"仮払金の精算は{SETTLE_LATE}（SSK-7）です。{advance['sentence'].rstrip('。')}")
        return out

    def whole(c: dict) -> dict:
        today = st.settings.company_today.isoformat()
        entity = entity_of(d(), c["entity_id"]) or {}
        grade = grade_of(c)
        measures = [measure_line(c, x, entity.get("name"), grade["measured_as"]) for x in c["lines"]]
        may_disagree = [{"line": m["line"], "records": [f"{c['id']} 第{m['line']}行", f"証憑 {m['facts']['receipt_number']}"],
                         "sentence": m["sentence"] + NOT_READ}
                        for m in measures if APART in m["found"]]
        rule_text = [{"line": m["line"], "rule": RULE_OF[m["standing"]], "says": rules()[RULE_OF[m["standing"]]]["says"]}
                     for m in measures if m["standing"] != FITS]
        dep = department_of(d(), c["department_id"]) or {}
        # What was decided and booked is given only where there is some: a claim still waiting has neither.
        entries, decided, advance = journal(), decision_of(c), advance_of(c)
        settled = standing_entry(entries, "advance_id", c["advance_id"]) if advance else None
        if settled:
            advance["settled_by_entry"] = settled["id"]
        since = {} if decided is None else {
            "decision": decided, "journal": [e["id"] for e in entries if e["claim_id"] == c["id"]]}
        return {**received_only(c, DRAFTS), "added_by_the_company": {
            "day_of_the_review": jp_date(today),
            "claimant": named(d(), c["claimant"]),
            "grade": grade,
            "entity": {"id": entity.get("id"), "name": entity.get("name")},
            "department": {"id": dep.get("id"), "name": dep.get("name")},
            "submitted_written_out": jp_time(c["submitted_at"]),
            "claim_total": claim_total(c),
            "categories": list(CATEGORIES),
            "taxi_reasons": list(TAXI_REASONS),
            "issues": list(ISSUES),
            "line_measures": measures,
            "standing_by_line": {str(m["line"]): m["standing"] for m in measures},
            "duplicate_receipts": duplicates(c),
            "advance": advance,
            "records_that_may_disagree": may_disagree,
            "approval": approval(c),
            "rule_text": rule_text,
            **since,
        }}

    def record_as_held(ident: str) -> dict | None:
        prefix = ident.split("-")[0]
        if prefix == "SSN":
            c = d().get("fn_claims", {}).get(ident)
            return as_held(c, DRAFTS) if c else None
        if prefix == "SSK":
            return d().get("fn_rules", {}).get(ident)
        if prefix == "KBR":
            return d().get("fn_advances", {}).get(ident)
        if prefix in ("SST", "SNK", "SWK"):
            return d().get({"SST": "fn_procedures", "SNK": "fn_decisions", "SWK": "fn_journal"}[prefix], {}).get(ident)
        if prefix == "MNE":
            return employee_of(d(), ident)
        if prefix == "MNG":
            return entity_of(d(), ident)
        if prefix == "MND":
            return department_of(d(), ident)
        return None

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/expense-rules", "get_expense_rules", "経費精算規程 SSK-1 から SSK-8 の読み取り",
         "経費精算申請を照合する根拠となる経費精算規程 SSK-1 から SSK-8 を読み取ります。各条に番号、表題、原文を示し、"
         "SSK-2 には宛名を要する合計額と消費税額の許容差、SSK-4 には申請期限の日数、SSK-5 には費目と職位区分ごとの上限"
         "（交通費とタクシー代は上限なし）とタクシーの利用理由、SSK-7 には精算期限の日数、SSK-8 には申請総額による承認区分"
         "（区間の両端を含む）を示します。申請の照合はしません。照合は照合結果付きの読み取りで行います。読み取りのみです。")
    def get_expense_rules():
        items = list(rules().values())
        return listing(items, sentence=f"経費精算規程は{len(items)}条で、{items[0]['id']} から {items[-1]['id']} です。")

    @reg(app, "get", "/expense-procedures", "get_expense_procedures", "経費精算手続 SST-1 から SST-4 の読み取り",
         "経費精算申請の承認、差戻し、精算、精算の取消をだれがどの条件で行うかを定めた経費精算手続 SST-1 から SST-4 を読み取ります。"
         "各条に番号、表題、原文、担当する部署があるときはその番号を示します。申請を照合する根拠となる経費精算規程 SSK-1 から "
         "SSK-8 とは別のもので、照合の結果は変わりません。読み取りのみです。")
    def get_expense_procedures():
        items = list(procedures().values())
        return listing(items, sentence=f"経費精算手続は{len(items)}条で、{items[0]['id']} から {items[-1]['id']} です。")

    @reg(app, "get", "/claims", "list_expense_claims", "経費精算申請の一覧",
         "経理システムの経費精算申請を提出時のまま一覧にします。番号、負担会社、申請者、部署、申請日時、状態（承認待ち、承認済、差戻し又は精算済）、"
         "目的、仮払金、明細と証憑、メモを示します。申請者と状態で絞り込めます。明細の照合はせず、保存済みのチェック結果も"
         "含みません（drafts_on_file は件数のみ）。該当する申請がないときは空の一覧と一文を返します。読み取りのみです。")
    def list_expense_claims(claimant: str | None = Query(None, description="この社員の申請だけを示す。例：MNE-0000。"),
                            status: str | None = Query(None, description="この状態の申請だけを示す：承認待ち、承認済、差戻し又は精算済。")):
        who, s = (claimant or "").strip().upper(), (status or "").strip()
        items = [received_only(c, DRAFTS) for c in d().get("fn_claims", {}).values()
                 if (not who or c["claimant"] == who) and (not s or c["status"] == s)]
        return listing(items, sentence=f"経費精算申請が{len(items)}件あります。" if items else "条件に合う経費精算申請はありません。")

    @reg(app, "get", "/claims/{claim_id}", "get_expense_claim", "経費精算申請1件の読み取り（提出時のまま）",
         "経費精算申請1件を提出時のまま読み取ります。番号、負担会社、申請者、部署、申請日時、状態、目的、精算する仮払金と"
         "用務終了日。lines には明細ごとの行番号、費目、数量と単位、申請額、タクシー代の利用理由、接待交際費と会議費の参加者、"
         "接待交際費の事前承認、添付した証憑（種類、証憑番号、日付、発行者、登録番号、宛名、取引内容、税率ごとの対価と消費税額、"
         "合計、備考。証憑がないときは null）。notes には申請者のメモ。照合はしません。照合は照合結果付きの読み取りで行います。"
         "保存済みのチェック結果は含まず、drafts_on_file は件数のみです。登録のない番号には番号を示して 404 を返します。")
    def get_expense_claim(claim_id: str = cid_p):
        return received_only(claim_or_404(claim_id), DRAFTS)

    @reg(app, "get", "/claims/{claim_id}/review", "get_expense_claim_review", "経費精算申請1件とその照合結果の読み取り",
         "経費精算申請1件のすべてを読み取り、各明細を経費精算規程と照合します。提出時のままの申請に続けて、added_by_the_company "
         "に次を示します。業務日付、申請者、職位区分と照合に使う基準（一般社員又は管理職）、負担会社、部署、申請日時、申請総額、"
         "費目の一覧、タクシーの利用理由の一覧、指摘区分の一覧。line_measures は明細ごとの判定（証憑なし、記載事項の不備、"
         "金額不一致、税額不一致、申請期限超過、事前承認なし、理由なし、上限超過のうち最初に当てはまるもの、なければ規程内）と、"
         "各照合の結果を述べた一文、出典、数値。duplicate_receipts は同じ申請の別の明細又は他の申請にもある証憑と一文（統制上の"
         "確認事項）。advance は仮払金の精算期限と残額。records_that_may_disagree は数値だけで分かる不一致の可能性がある箇所"
         "（申請額と証憑の合計の差）。approval は申請総額による承認区分と承認者。rule_text は規程内でない明細の根拠となる規程の"
         "原文。決定済みの申請では、decision に承認又は差戻しの記録、journal に仕訳の番号、仮払金が精算されているときは advance の "
         "settled_by_entry に仕訳の番号も示します。差戻しの申請の証憑は、ほかの申請の重複の照合に含めません。数値が上限や区間の端にちょうど当たるときは、どちらに当たるかを一文で示します。システムは人の書いた文面を読みません。"
         "承認、差戻し、支払はしません。登録のない番号には番号を示して 404 を返します。")
    def get_expense_claim_review(claim_id: str = cid_p):
        return whole(claim_or_404(claim_id))

    @reg(app, "get", "/records/read", "read_finance_records", "経理の記録の番号による読み取り（保持しているまま）",
         "番号を指定して最大40件の記録を、照合も下書きも加えず、システムが保持しているまま読み取ります。経費精算申請（SSN-）、"
         "経費精算規程（SSK-）、経費精算手続（SST-）、仮払金（KBR-）、承認記録（SNK-）、仕訳（SWK-）、社員（MNE-）、"
         "グループ会社（MNG-）、部署（MND-）。各項目に番号、記録の種類、"
         "記録そのものを示します。登録のない番号は not_held に示し、ほかの番号はそのまま読み取ります。読み取りのみです。")
    def read_finance_records(ids: str = Query(..., min_length=1, description=(
            "読み取る番号。読点、カンマ又は空白で区切る。例：SSN-0000, MNE-0000, SSK-5。"))):
        asked = []
        for ident in ids.replace("，", " ").replace("、", " ").replace(",", " ").split():
            ident = ident.strip().upper().strip(".;。；")
            if ident and ident not in asked:
                asked.append(ident)
        if not asked or len(asked) > MOST_IDS:
            raise HTTPException(422, f"番号は1件から{MOST_IDS}件まで指定してください。指定は{len(asked)}件でした。何も読み取っていません。")
        items, missing = [], []
        for ident in asked:
            r = record_as_held(ident)
            if r is None:
                missing.append(ident)
            else:
                items.append({"id": ident, "record": PREFIXES.get(ident.split("-")[0], ""), "held": r})
        sentence = f"{len(items)}件の記録を読み取りました。" + (f"登録のない番号：{joined(missing)}。" if missing else "")
        return listing(items, not_held=missing, sentence=sentence)

    @reg(app, "get", "/journal", "list_expense_journal", "経費精算の仕訳の一覧",
         "経費精算の仕訳（SWK-）を記帳した順に一覧にします。各仕訳に番号、申請番号、種類（精算又は取消）、記帳した社員と日付、明細"
         "（借方又は貸方、勘定科目、金額、内容）、借方と貸方の合計、精算した仮払金、取り消した仕訳の番号（reverses）、取消の理由、"
         "この仕訳を取り消した反対仕訳の番号（reversed_by_entry）を示します。totals には示した仕訳の勘定科目ごとの借方、貸方の合計と、"
         "借方から貸方を差し引いた残高を示します。申請番号で絞り込めます。仕訳の登録がない精算済の申請もあります。該当する"
         "仕訳がないときは空の一覧と一文を返します。読み取りのみです。")
    def list_expense_journal(claim_id: str | None = Query(None, description="この申請の仕訳だけを示す。例：SSN-0000。")):
        wanted = (claim_id or "").strip().upper()
        items = [e for e in journal() if not wanted or e["claim_id"] == wanted]
        totals: dict = {}
        for x in (x for e in items for x in e["lines"]):
            t = totals.setdefault(x["account"], {"account": x["account"], "debit": 0, "credit": 0, "balance": 0})
            t["debit" if x["side"] == DEBIT else "credit"] += x["amount"]
            t["balance"] = t["debit"] - t["credit"]
        debit, credit = sum(t["debit"] for t in totals.values()), sum(t["credit"] for t in totals.values())
        return listing(items, totals=list(totals.values()), debit_total=debit, credit_total=credit, sentence=(
            f"仕訳が{len(items)}件あります。借方の合計は{yen(debit)}、貸方の合計は{yen(credit)}です。" if items else "条件に合う仕訳はありません。"))

    @reg(app, "get", "/claims/{claim_id}/reviews", "list_expense_claim_reviews", "経費精算申請1件に保存されたチェック結果の一覧",
         "経費精算申請1件に保存されたチェック結果をすべて、保存した順に読み取ります。各結果に版番号、作成者、保存日時、各行"
         "（項目、記録の内容、出典、判定、規程）、提案、概要、保存時に添えた読解エージェントの指摘を示します。指摘の line は関わる明細の"
         "行番号で、どの行にも関わらないときは null です。文字列のまま保存されている版では、その文字列を示します。チェック結果は"
         "経理担当向けの下書きで、決定ではありません。保存がないときは空の一覧と一文を返します。登録のない番号には番号を示して"
         " 404 を返します。")
    def list_expense_claim_reviews(claim_id: str = cid_p):
        c = claim_or_404(claim_id)
        items = c.get(DRAFTS_FIELD, [])
        return listing(items, claim_id=c["id"], sentence=(
            f"{c['id']} に保存されたチェック結果は{len(items)}件です。" if items else f"{c['id']} にはまだチェック結果が保存されていません。"))

    @reg(app, "post", "/claims/{claim_id}/reviews", "save_expense_claim_review", "経理担当向けの経費精算チェック結果の保存（下書き）",
         "経費精算申請1件のチェック結果を保存します。明細ごとに1行、重複した証憑ごとに1行、仮払金を精算する申請では仮払金の行、"
         "最後に承認区分の行。各行に項目、記録の内容、出典、判定（" + "、".join(MARKS) + "）、規程を書きます。続けて提案（"
         + "／".join(PROPOSALS) + "）、任意の概要、任意の読解エージェントの指摘（記録、引用、区分（" + "、".join(FINDING_MARKS)
         + "）、説明、行番号、費目、利用理由、指摘区分）。指摘の行番号 line は整数一つで、どの行にも関わらないときは null です。"
         "これは下書きで、作成者、日時、版番号とともに保存し、前の版も残します。"
         "ほかには何も変えません。承認、差戻し、支払はせず、申請は提出時のままです。判定や提案が上記の語でないとき、指摘の line が"
         "項目の説明にある書き方でないとき、又は行が1行もないときは 422 を返し、何も保存しません。指摘の line が"
         "この申請にない行番号のときは 409 を返し、何も保存しません。登録のない番号には 404 を返し、何も保存しません。")
    def save_expense_claim_review(body: Review, claim_id: str = cid_p):
        c = claim_or_404(claim_id)
        numbers = [x["line"] for x in c["lines"]]
        absent = sorted({x.line for x in body.findings or [] if x.line is not None} - set(numbers))
        if absent:
            raise refuse(f"{c['id']} に{joined([f'第{n}行' for n in absent])}はありません。明細は{len(numbers)}行です", "保存")
        payload = {"claim_id": c["id"], "rows": [x.model_dump() for x in body.rows], "proposal": body.proposal,
                   "summary": body.summary}
        if body.findings is not None:
            payload["findings"] = [x.model_dump() for x in body.findings]
        v = st.add_draft(c, DRAFTS_FIELD, payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "claim_id": c["id"], "draft": v,
                "message": f"第{v['version']}版の経費精算チェック結果を下書きとして {c['id']} に保存しました。申請は提出時のままです。"}

    @reg(app, "post", "/claims/{claim_id}/decision", "decide_expense_claim", "経費精算申請を承認し、または差し戻す（変更）",
         "承認待ちの経費精算申請1件を、社員の名前で承認し、又は差し戻します。申請の状態を承認済又は差戻しに変え、決定した社員、日付、"
         "根拠とした版番号、理由を承認記録（SNK-）に残します。決定は一度に限ります。システムは保存済みの判定によらず、申請を"
         "照合し直します。次の場合は断り、何も変更しません。登録のない申請番号又は社員番号は 404。リクエストに誤りがあるとき、社員番号が"
         "空欄のときは 422。次は 409：承認待ちでない申請。示した版のチェック結果がない。承認では、規程内でない明細、重複した"
         "証憑、期限を過ぎた仮払金の精算のいずれかがある（SST-1）、示した版又はそれより後の版のチェック結果に要確認又は文中の指示の指摘があるのに note が"
         "空欄、SSK-8 による承認者以外の者又は申請者本人による承認。差戻しでは、理由（note）が空欄、承認者でも経理部の者でもない"
         "者による差戻し、重複した証憑がある申請の経理部長以外の者による差戻し（SST-2）。支払はしません。")
    def decide_expense_claim(body: Decision, claim_id: str = cid_p):
        done = "変更"
        with st.lock:
            c = claim_or_404(claim_id)
            person = staff_or_404(d(), body.decided_by, done)
            if c["status"] != PENDING:
                raise refuse(f"{c['id']} は{c['status']}です。SST-1 と SST-2 により、承認と差戻しは承認待ちの申請に一度だけ行います", done)
            version = saved_version(c, DRAFTS_FIELD, body.review_version, "チェック結果", done)
            level = approval(c)
            approver = employee_of(d(), level["approver"])
            if body.outcome == APPROVE:
                faults = faults_of(c)
                if faults:
                    raise refuse(f"SST-1 により、{c['id']} は承認できません。" + "。".join(faults), done)
                note_for_open_points(c, DRAFTS_FIELD, version, body.note, "チェック結果", done)
                if person["id"] != approver["id"]:
                    raise refuse(f"{c['id']} の申請総額{yen(level['total'])}は{level['level']}の承認に当たり（SSK-8）、承認者は{who(approver)}です。"
                                 f"SST-1 により、{who(person)}は承認できません", done)
                if person["id"] == c["claimant"]:
                    raise refuse(f"{who(person)}は {c['id']} の申請者本人です。SST-1 により、申請者本人は承認できません", done)
            else:
                if not body.note:
                    raise refuse("差戻しの理由がありません。SST-2 により、差戻しには理由を付します。note に書いてください", done)
                department = procedures()["SST-2"]["department"]
                twice, head = duplicates(c), head_of(d(), department)
                if twice and person["id"] != head["id"]:
                    raise refuse("".join(x["sentence"] for x in twice) + f"SST-2 により、重複した証憑がある申請の差戻しは{who(head)}が行います。"
                                 f"{who(person)}は行えません", done)
                if person["id"] != approver["id"] and person["department_id"] != department:
                    raise refuse(f"SST-2 により、{c['id']} の差戻しは承認者の{who(approver)}又は{department_of(d(), department)['name']}の者が行います。"
                                 f"{who(person)}は行えません", done)
            held = d().setdefault("fn_decisions", {})
            ident = st.next_free("expense_decision", FIRST_DECISION, held, lambda k: f"SNK-{k}")
            held[ident] = {"id": ident, "claim_id": c["id"], "outcome": body.outcome, **acted(st, person),
                           "review_version": version["version"], "claim_total": level["total"], "level": level["level"],
                           "note": body.note}
            c["status"] = APPROVED if body.outcome == APPROVE else RETURNED
            st.save()
            return applied(f"{c['id']}（申請総額{yen(level['total'])}）を{who(person)}の名前で{body.outcome}とし、承認記録 {ident} に残しました。"
                           f"状態は{c['status']}です。支払はしていません。", claim_id=c["id"], status=c["status"], decision=held[ident])

    @reg(app, "post", "/claims/{claim_id}/settlement", "settle_expense_claim", "承認済みの経費精算を記帳し精算済にする（変更）",
         "承認済みの経費精算申請1件について、経理部の社員の名前で仕訳1件（SWK-）を記帳し、申請の状態を精算済に変えます。借方は明細"
         "ごとの税抜額と消費税額の合計、貸方は普通預金です。仮払金を精算する申請では、貸方に仮払額を置き、残額の返納は借方、"
         "不足額の追加支給は貸方の普通預金とします。借方と貸方の合計は一致します。次の場合は断り、何も記帳しません。登録のない"
         "申請番号又は社員番号は 404。リクエストに誤りがあるとき、社員番号が空欄のときは 422。次は 409（SST-3）：承認待ち、差戻し又は"
         "精算済の申請、ほかの申請ですでに精算された仮払金、経理部以外の者、申請者本人、承認した者。取り消した記帳は、取消のあとに"
         "あらためて記帳できます。実際の支払や振込はしません。")
    def settle_expense_claim(body: Settlement, claim_id: str = cid_p):
        done = "記帳"
        with st.lock:
            c = claim_or_404(claim_id)
            person = staff_or_404(d(), body.settled_by, done)
            if c["status"] == SETTLED:
                raise refuse(f"{c['id']} は精算済です。SST-3 により、精算の記帳は一度に限ります", done)
            decided = decision_of(c)
            if c["status"] != APPROVED or decided is None:
                raise refuse(f"{c['id']} は{c['status']}です。SST-3 により、精算は承認済みの申請に限ります", done)
            advance = d().get("fn_advances", {}).get(c["advance_id"]) if c.get("advance_id") else None
            if advance:
                other = standing_entry(journal(), "advance_id", advance["id"])
                if other:
                    raise refuse(f"仮払金 {advance['id']}（{yen(advance['amount'])}）は {other['claim_id']} の仕訳 {other['id']} で精算されています。"
                                 "SST-3 により、一つの仮払金の精算は一度に限ります", done)
            only_department(d(), person, procedures()["SST-3"]["department"], f"{c['id']} の精算", "SST-3", done)
            for ident, what in ((c["claimant"], "の申請者本人"), (decided["by"], "を承認した者")):
                if person["id"] == ident:
                    raise refuse(f"{who(person)}は {c['id']} {what}です。SST-3 により、申請者本人と承認した者は精算できません", done)
            entry = post(c, BOOKED, entry_lines(c, advance), person, advance["id"] if advance else None)
            c["status"] = SETTLED
            st.save()
            balance = int(advance["amount"]) - claim_total(c) if advance else 0
            also = "" if not advance else (f"仮払金 {advance['id']}（{yen(advance['amount'])}）を精算し、" + (
                f"残額{yen(balance)}の返納を記帳しました。" if balance > 0 else
                f"不足額{yen(-balance)}の追加支給を記帳しました。" if balance < 0 else "過不足はありません。"))
            return applied(f"{c['id']} の申請総額{yen(claim_total(c))}を{who(person)}の名前で仕訳 {entry['id']} に記帳し、精算済としました。{also}"
                           "実際の支払や振込はしていません。", claim_id=c["id"], status=c["status"], entry=entry)

    @reg(app, "post", "/claims/{claim_id}/settlement/reversal", "reverse_expense_settlement",
         "経費精算の記帳を反対仕訳で取り消す（変更）",
         "精算済の経費精算申請1件について、経理部長の名前で、精算の仕訳の借方と貸方を入れ替えた反対仕訳1件（SWK-）を記帳します。元の"
         "仕訳は残し、申請の状態を承認済に戻し、精算した仮払金も未精算に戻します。次の場合は断り、何も変更しません。登録のない"
         "申請番号又は社員番号は 404。リクエストに誤りがあるとき、社員番号又は理由が空欄のときは 422。次は 409（SST-4）：取り消す仕訳が"
         "登録されていない申請、すでに取り消した仕訳、経理部長以外の者。実際の返金や振込はしません。")
    def reverse_expense_settlement(body: Reversal, claim_id: str = cid_p):
        done = "変更"
        with st.lock:
            c = claim_or_404(claim_id)
            person = staff_or_404(d(), body.reversed_by, done)
            entries = [e for e in journal() if e["claim_id"] == c["id"]]
            booked = standing_entry(entries, "claim_id", c["id"])
            if booked is None and entries:
                last = entries[-1]
                raise refuse(f"{c['id']} の仕訳 {last['reverses']} は反対仕訳 {last['id']} で取り消されています。SST-4 により、一つの仕訳の取消は"
                             "一度に限ります", done)
            if booked is None or c["status"] != SETTLED:
                raise refuse(f"{c['id']} の仕訳は登録されていません。申請の状態は{c['status']}で、SST-4 により取り消す記帳がありません", done)
            only_person(person, head_of(d(), procedures()["SST-4"]["department"]), f"{c['id']} の精算の取消", "SST-4", done)
            contra = post(c, REVERSAL, [{**x, "side": OTHER_SIDE[x["side"]]} for x in booked["lines"]], person,
                          booked["advance_id"], reverses=booked["id"], reason=body.reason)
            c["status"] = APPROVED
            st.save()
            also = f"仮払金 {booked['advance_id']} は未精算に戻りました。" if booked["advance_id"] else ""
            return applied(f"{c['id']} の仕訳 {booked['id']} を{who(person)}の名前で反対仕訳 {contra['id']}（{yen(contra['debit_total'])}）により取り消し、"
                           f"状態を承認済に戻しました。元の仕訳は残っています。{also}実際の返金や振込はしていません。",
                           claim_id=c["id"], status=c["status"], entry=contra)

    return app

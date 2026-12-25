"""Finance (財務): the company's expense rules FYR-1 to FYR-7, the procedure rules FYC-1 to FYC-7, the expense claims
(報銷單) with their invoices and notes, the reviews of a claim saved as drafts, and the vouchers (傳票) of booked claims.

For a claim the system measures each line from the figures the claimant typed in: whether an invoice is attached, the
line's amount against the invoice's total, the invoice's buyer against the name of the entity that bears the cost, the
invoice's date against the window before the claim was submitted, and the amount against the limit of the category for
the claimant's grade. It lists every invoice number claimed twice, in this claim or in another one, as a control point
that points at no one, and gives the approval level the claim's total needs. What it can see from figures alone, a
line's amount that differs from its invoice, it lists as records that may disagree. It reads no word a person wrote:
the purpose, the item each invoice names, the remarks and the notes are given as submitted. The save keeps a draft
review with the rows, the proposal, the summary and any findings of a reader of the words.

Four changes are made in the name of an employee and follow the procedure rules: a claim is approved or returned, a
returned claim is submitted again with corrections, an approved claim is booked with a voucher, and a voucher is
reversed. An approval names a saved review and does not trust it: the claim is measured again. Nothing here pays anyone.
"""

from __future__ import annotations

import copy
import re
import unicodedata
from datetime import date
from typing import Annotated, Literal

from fastapi import HTTPException, Path, Query
from pydantic import AfterValidator, BeforeValidator, Field, field_validator, model_validator

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import tw_date, tw_time, twd
from ..seed_finance import CATEGORIES, DRAFTS_FIELD, ENTITY_TAX, tax_parts
from ..seed_registry import department_of, employee_of, entity_of, named
from .action_shared import (FINANCE, GENERAL_OFFICE, NOTHING_CHANGED, Day, Note, Required, StrictPart, Version, applied, called,
                            done_by, entries, head_of, is_of, keep, manager_of, note_reasons, refusal, refuse_if, staff_or_404,
                            today_of, version_or_409, visible)
from .text_shared import TrimmedModel, as_held, clean_choice, joined, received_only

KEY = "finance"
ORDER = 3
TITLE = "財務"
LINE = "公司費用報銷辦法 FYR-1 至 FYR-7、報銷作業程序 FYC-1 至 FYC-7、員工提交的報銷單及所附發票和附註、儲存為草稿的報銷審核意見，以及報銷傳票。"
SAMPLE_READ = ("get_expense_claim", {"claim_id": "FYD-5101"}, "id", "FYD-5101")

DRAFTS = {DRAFTS_FIELD: "expense_claim_reviews"}
NO_INVOICE, APART, BUYER, OUTSIDE, OVER, FITS = "缺少發票", "金額不一致", "買受人不符", "不在報銷期限內", "超出限額", "符合制度"
DUPLICATE, LEVEL = "重複發票", "核決層級"
LINE_MARKS = (NO_INVOICE, APART, BUYER, OUTSIDE, OVER, FITS)   # a line's mark is the first of these that holds
MARKS = LINE_MARKS + (DUPLICATE, LEVEL)
MARK = Literal[MARKS]  # type: ignore[valid-type]
PROPOSALS = ("交財務部經理：存在重複的發票號碼，先行核對", "交財務專員：報銷金額與發票金額不一致，先行核對",
             "交財務專員：單據不全或買受人不符，先與報銷人核對", "交財務專員：存在超出費用報銷辦法之處",
             "交財務專員：各項均符合費用報銷辦法", "交財務專員：文字中有需關注的發現")
PROPOSAL = Literal[PROPOSALS]  # type: ignore[valid-type]
FINDING_MARKS = ("需關注", "無需提示", "文中指令")
FINDING_MARK = Literal[FINDING_MARKS]  # type: ignore[valid-type]
NEITHER = "系統不判斷哪一處為準。"
NO_ONE = "此為控制點，不指向任何人。"
MOST_IDS = 40
PREFIXES = {"FYD": "報銷單", "FYR": "費用報銷辦法條目", "FYC": "報銷作業程序條目", "FYP": "傳票", "RNE": "員工",
            "RNB": "法人主體", "RND": "部門"}
RULE_OF = {NO_INVOICE: "FYR-1", APART: "FYR-2", BUYER: "FYR-3", OUTSIDE: "FYR-4", OVER: "FYR-5"}
DIGITS = str.maketrans("〇零一二三四五六七八九壹貳參肆伍陸柒捌玖拾", "00123456789123456789十")
# A line number written in words, as in 第一行 or 第二、三行. The 一 of 那一行 or 第一次 is no line number.
LINE_IN_WORDS = re.compile(r"(?<![^第行號、,;:。./()和或及與至到~–—\-\s])[〇零一二三四五六七八九十壹貳參肆伍陸柒捌玖拾]+(?=$|[行、,;:。./()和或及與至到~–—\-\s])")
IN_BRACKETS = re.compile(r"\([^()]*\)")
TO = r"(?:\s*[至到~]\s*|[–—-])"   # between the two ends of a quantity; the dash of 1 - 2晚 has blanks and only parts them
# A count in brackets that is no line number, as in （3人） or （2張）. Outside brackets such a figure is a line number.
COUNT_IN_BRACKETS = re.compile(rf"(?<![0-9.第])(?:[0-9]+{TO})?[0-9]+(?:\.[0-9]+)?\s*(?:人次?|[位名張間件份趟房]|小時|分鐘|公里)(?![^\W\d])")
# Figures that are no line number: a record id, a date, an amount and a quantity, as in 2026-11-02, 11 月 3 日, 新臺幣500,
# 1,800, 1.5萬元, 1-3晚 or 2 晚.
RECORD_ID = re.compile("(?:FY|RN)[A-Z]-[0-9]+")
DATE = (rf"[0-9]{{4}}([-/.])[0-9]{{1,2}}(?:\1[0-9]{{1,2}})?(?![0-9])(?:{TO}(?:[0-9]{{1,2}}\1)?[0-9]{{1,2}}(?![0-9]|\s*行))?"
        r"|[0-9]{3}([-/.])[0-9]{1,2}\2[0-9]{1,2}(?![0-9])"
        r"|[0-9]{1,2}\s*月\s*[0-9]{1,2}(?:\s*[、,至到~–—-]\s*[0-9]{1,2})*\s*[日號]")
CURRENCY = r"(?:新?[臺台]幣|日幣|人民幣|美[金元]|(?:NT|US)?\$|NTD?|TWD|USD)"
SUM = rf"[0-9]+(?:,[0-9]{{3}}(?![0-9]))*(?:\.[0-9]+)?(?:{TO}[0-9]+(?:,[0-9]{{3}})*(?![0-9,]|\s*行))?"
THOUSANDS = r"(?<![0-9])[0-9]{1,3}(?:,[0-9]{3})+(?:\.[0-9]+)?(?!/?[0-9]|\s*行)"
AMOUNT = rf"{CURRENCY}{SUM}|{CURRENCY}\s+{SUM}\s*[百千萬億]*\s*[元圓]整?(?![^\W\d])|{THOUSANDS}"
COUNTED = (r"(?<![0-9])(?:[0-9]+(?:\.[0-9]+)?\s*[百千萬億]+\s*[元圓]整?"
           rf"|(?:[0-9]+{TO}(?![0-9]{{4}}\s*年|[0-9]+\s*月\s*[0-9]))?[0-9]+\s*(?:[元圓]整?|美元|個月|[晚夜次個月日年天]))")
QUANTITY = rf"(?<![0-9])(?:{DATE})|{AMOUNT}|{COUNTED}(?![^\W\d])"
# A doubtful figure: text follows the unit at once, so that the unit may open a word, as in 2 晚住宿 or 1 次數不符; or a blank
# stands between a currency and a figure that has neither a thousands comma nor 元 after it, as in 美金 2 交通費. No list of
# words settles it. It is a line number, which at worst refuses an approval, unless it stands right after a line named as
# 第1行, as in 第1行，2 晚住宿.
DOUBTFUL = rf"{COUNTED}|{CURRENCY}\s+{SUM}"
NO_LINE_OR_DOUBTFUL = re.compile(rf"{QUANTITY}|(?P<doubtful>{DOUBTFUL})")
NAMED_LINE = re.compile(r"第\s*[0-9]+(?:\s*[、,;和或及與至到~–—-]\s*[0-9]+)*(?:行|\s+行(?!\w))")
LINE_RANGE = re.compile(r"(?<![0-9])([0-9]+)(?:\s*行)?\)?\s*[至到~–—-]\s*(?=\(?(?:第\s*)?([0-9]+))")
WAITING, RETURNED, APPROVED, BOOKED = "待審核", "已退回", "已核准", "已報銷"   # the status of a claim
APPROVE, RETURN = OUTCOMES = ("核准", "退回")
DEBIT, CREDIT = "借方", "貸方"
FIRST_VOUCHER = 7001
MOST_MONEY, MOST_UNITS, MOST_LINES, MOST_TEXT = 10_000_000, 366, 100, 2000


class ReviewRow(TrimmedModel):
    item: str = Field(..., min_length=1, description=(
        "這一行所說的內容：明細寫行號和類別，例如：第1行 住宿費；重複的發票號碼寫號碼，例如：發票號碼 SM00500101 重複；"
        "最後一行寫：核決層級。"))
    what_the_records_show: str = Field(..., min_length=1, description="記錄所示，一行，日期、金額和天數照系統所給的寫。")
    source: str = Field("-", description="出處：報銷單編號和行號，或發票號碼。沒有時寫一個連字元。")
    mark: MARK = Field(..., description="標記，取以下之一：" + "、".join(MARKS) + "。")
    rule: str = Field("", description="所依據的費用報銷辦法原文，供財務專員核對時使用；符合制度或無對應條目時留空。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, MARKS)


class ReviewFinding(TrimmedModel):
    record: str = Field(..., min_length=1, description="發現所依據的記錄編號，例如報銷單編號 FYD-5101。")
    quote: str = Field(..., min_length=1, description="該記錄中發現所依據的原文，逐字照抄。")
    mark: FINDING_MARK = Field(..., description="標記，取以下之一：" + "、".join(FINDING_MARKS) + "。")
    finding: str = Field(..., min_length=1, description="閱讀者對這段文字所示內容的說明。")
    line: str = Field("", description="這段文字涉及的明細行號，例如 1；與任何一行都無關時寫「無」。文中指令留空。")
    category: str = Field("", description=(
        "閱讀者判斷文字所支持的費用類別，取" + "、".join(CATEGORIES) + "或「無法判斷」之一；不是對某一行的判斷時留空。"))

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, FINDING_MARKS)


class Review(TrimmedModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description=(
        "每行明細一行（按行號），然後每個重複的發票號碼一行，最後一行為核決層級。"))
    proposal: PROPOSAL = Field(..., description=(
        "取第一個適用的：" + "；".join(PROPOSALS[:5]) + "。各項均符合費用報銷辦法、而文字閱讀者標出需關注的發現時："
        + PROPOSALS[5] + "。只寫提議本身，前面不加「提議」二字。"))
    summary: str = Field("", description="給財務專員的幾行摘要，可以留空。")
    findings: list[ReviewFinding] | None = Field(None, description=(
        "可選：文字閱讀者的發現，每項寫明所依據的記錄、照抄的原文、標記（" + "、".join(FINDING_MARKS) + "）、說明、"
        "涉及的行號和所判斷的費用類別。不提供時，草稿不含發現。"))
    drafted_by: str = Field("agent", description="起草人，自由填寫。")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_choice(value, PROPOSALS)


def _not_a_truth_value(value):
    if isinstance(value, bool):
        raise ValueError("應為整數")
    return value


def _tax_no(text: str) -> str:
    if not re.fullmatch("[0-9]{8}", text):
        raise ValueError("統一編號應為八位數字")
    return text


Money = Annotated[int, Field(ge=1, le=MOST_MONEY), BeforeValidator(_not_a_truth_value)]   # whole 新臺幣 dollars
Quantity = Annotated[int, Field(ge=1, le=MOST_UNITS), BeforeValidator(_not_a_truth_value)]
LineNumber = Annotated[int, Field(ge=1, le=MOST_LINES), BeforeValidator(_not_a_truth_value)]
TaxNumber = Annotated[Required, AfterValidator(_tax_no)]


class ClaimDecision(TrimmedModel):
    decided_by: Required = Field(..., description="作出決定的員工編號，例如 RNE-1101。")
    outcome: Literal[OUTCOMES] = Field(..., description="決定，取以下之一：核准、退回。")  # type: ignore[valid-type]
    review_version: Version = Field(..., description="所依據的審核意見版本號，例如 1。由 list_expense_claim_reviews 讀取。")
    note: Note = Field("", max_length=MOST_TEXT, description=(
        "理由。退回時必填；核准時，所依據的審核意見有需關注或文中指令的發現的，必填。"))

    @field_validator("outcome", mode="before")
    @classmethod
    def _outcome_as_written(cls, value):
        return clean_choice(value, OUTCOMES)


class InvoiceSent(StrictPart):
    number: Required = Field(..., description="發票號碼：兩個大寫英文字母加八位數字，例如 SM00510202。")
    issued_on: Day = Field(..., description="開立日期，寫作 YYYY-MM-DD。")
    seller: Required = Field(..., max_length=200, description="賣方名稱。")
    seller_tax_no: TaxNumber = Field(..., description="賣方統一編號，八位數字。")
    buyer: Required = Field(..., max_length=200, description="發票上的買受人名稱。")
    buyer_tax_no: TaxNumber = Field(..., description="買受人統一編號，八位數字。")
    item: Required = Field(..., max_length=200, description="品名。")
    total: Money = Field(..., description="總計（含5%營業稅），新臺幣整數元。銷售額和營業稅由系統算出。")
    remark: Note = Field("", max_length=MOST_TEXT, description="備註，可以留空。")

    @field_validator("number")
    @classmethod
    def _an_invoice_number(cls, value):
        if not re.fullmatch("[A-Z]{2}[0-9]{8}", value):
            raise ValueError("發票號碼應為兩個大寫英文字母加八位數字")
        return value


class LineCorrection(StrictPart):
    line: LineNumber = Field(..., description="要更正的明細行號，例如 2。")
    category: Literal[CATEGORIES] | None = Field(  # type: ignore[valid-type]
        None, description="更正後的費用類別：" + "、".join(CATEGORIES) + "。不更正時不寫。")
    quantity: Quantity | None = Field(None, description="更正後的數量，以該類別的單位計（晚、次或月）。不更正時不寫。")
    amount: Money | None = Field(None, description="更正後的報銷金額，新臺幣整數元。不更正時不寫。")
    invoice: InvoiceSent | None = Field(None, description="補附或更換的發票，整張寫出。不更正時不寫。")

    @field_validator("category", mode="before")
    @classmethod
    def _category_as_written(cls, value):
        return clean_choice(value, CATEGORIES)

    @model_validator(mode="after")
    def _something_is_corrected(self):
        if all(x is None for x in (self.category, self.quantity, self.amount, self.invoice)):
            raise ValueError("每一項更正至少寫明類別、數量、報銷金額或發票之一")
        return self


class ClaimSubmission(TrimmedModel):
    submitted_by: Required = Field(..., description="重新提交的員工編號，應為報銷人，例如 RNE-1202。")
    corrections: list[LineCorrection] = Field(..., min_length=1, max_length=MOST_LINES, description=(
        "補件的內容，每行明細至多一項，寫明行號和要更正的內容。"))
    note: Note = Field("", max_length=MOST_TEXT, description="報銷人的說明，列入報銷單的附註，可以留空。")

    @field_validator("corrections")
    @classmethod
    def _each_line_once(cls, value):
        if len({x.line for x in value}) < len(value):
            raise ValueError("同一行號只能寫一次")
        return value


class VoucherPosting(TrimmedModel):
    posted_by: Required = Field(..., description="入帳的財務部員工編號，例如 RNE-1302。")


class VoucherReversal(TrimmedModel):
    reversed_by: Required = Field(..., description="沖銷的員工編號，應為財務部經理，例如 RNE-1301。")
    reason: Required = Field(..., max_length=MOST_TEXT, description="沖銷的理由，寫入沖銷傳票。")


def line_numbers(text: str) -> set:
    """The line numbers a finding names, in figures or in words: 1, 第1行, 第一行, 第二、三行, 第一或第二行, and every line of
    the range 1-3. What stands in brackets is read unless a line is named as 第1行 outside them. A doubtful figure counts as
    a line number unless it stands right after a line named as 第1行 (DOUBTFUL)."""
    # A full-width comma parts two figures, as in 1，200元; only the plain one is a thousands comma, as in 1,200元.
    text = unicodedata.normalize("NFKC", re.sub("[，﹐]", ", ", text))
    text = RECORD_ID.sub(" ", LINE_IN_WORDS.sub(lambda m: _in_figures(m.group(0)), text))
    outside = IN_BRACKETS.sub(" ", text)
    found = _line_numbers(outside)
    if not NAMED_LINE.search(outside):
        found |= _line_numbers(IN_BRACKETS.sub(lambda m: COUNT_IN_BRACKETS.sub(" ", m.group(0)), text))
    return found


def _line_numbers(text: str) -> set:
    text = _without_quantities(text)
    found = {n.lstrip("0") for n in re.findall("[0-9]+", text)}
    for first, last in LINE_RANGE.findall(text):
        ends = [int(n.lstrip("0")[:4] or "0") for n in (first, last)]   # four figures are past every line of a claim
        found |= {str(n) for n in range(ends[0], min(ends[1], MOST_LINES) + 1)}
    return found


def _without_quantities(text: str) -> str:
    out, end, right_after = [], 0, False   # right_after: only quantities, blanks, commas or colons since 第1行
    for m in NO_LINE_OR_DOUBTFUL.finditer(text):
        before = text[end:m.start()]
        named = [x.end() for x in NAMED_LINE.finditer(before)]
        right_after = (right_after or bool(named)) and not before[named[-1] if named else 0:].strip(" ,:\t\r\n")
        # A meal or a date is what a line is about, also right after 第1行: 第1行，2 晚餐 or 第1行，2 日期不符.
        is_line = m["doubtful"] and (not right_after or text[m.end():m.end() + 1] in tuple("餐期"))
        out += [before, re.sub(THOUSANDS, " ", m.group(0)) if is_line else " "]
        end = m.end()
    return "".join(out) + text[end:]


def _in_figures(words: str) -> str:
    tens, ten, ones = words.translate(DIGITS).partition("十")
    return (tens or "1") + (ones or "0") if ten else tens


def _number(v) -> str:
    return str(int(v)) if float(v) == int(v) else str(v)


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "榕汐集團（模擬）的財務系統。它儲存公司費用報銷辦法（FYR-1 至 FYR-7：發票齊全、金額一致、買受人名稱、報銷期限、按類別和"
        "職級的費用標準、發票不重複報銷和核決層級），員工提交的報銷單（費用歸屬公司、報銷人、職級、提交時間、報銷事由、每行明細的"
        "類別、數量和金額、所附發票的號碼、開立日期、賣方、買受人、品名、銷售額、營業稅、總計和備註，以及報銷人的附註）。"
        "對一份報銷單，一次讀取即按制度衡量每一行，結果放在 added_by_the_company 之下。儲存的審核意見都是草稿。"
        "報銷單依報銷作業程序（FYC-1 至 FYC-7）辦理：核准或退回、補件後重新提交、開立傳票入帳和沖銷傳票，都是以一名員工的名義"
        "作出的變更，制度不許可時拒絕，並寫明理由。這裡沒有任何操作會付款或刪除記錄。"))
    st = ctx.store

    def d() -> dict:
        return st.data

    cid_p = Path(..., description="報銷單編號，例如 FYD-5101。")

    def claim_or_404(claim_id: str) -> dict:
        key = claim_id.strip().upper()
        c = d().get("fn_claims", {}).get(key)
        if c is None:
            raise not_found("報銷單", key, "財務系統中沒有這份報銷單。沒有讀取其他記錄，也未儲存任何內容。")
        return c

    def rules() -> dict:
        return d().get("fn_rules", {})

    def claim_total(c) -> float:
        return round(sum(float(x["amount"]) for x in c["lines"]), 2)

    def label(c, x) -> str:
        return f"第{x['line']}行（{x['category']}，{_number(x['quantity'])}{x['unit']}）"

    def measure_line(c, x, entity_name) -> dict:
        """Every check of one line, said in one sentence; the mark is the first check that does not hold."""
        inv, amount = x.get("invoice"), float(x["amount"])
        submitted = date.fromisoformat(c["submitted_at"][:10])
        found, parts, facts = [], [f"{label(c, x)}報銷金額{twd(amount)}"], {"amount": amount}
        if inv is None:
            found.append(NO_INVOICE)
            parts.append("沒有所附發票")
        else:
            total = float(inv["total"])
            facts.update(invoice_total=total, invoice_number=inv["number"])
            if abs(total - amount) >= 0.005:
                found.append(APART)
                facts["difference"] = round(abs(total - amount), 2)
                parts.append(f"所附發票 {inv['number']} 的總計為{twd(total)}，兩者相差{twd(abs(total - amount))}，{NEITHER.rstrip('。')}")
            else:
                parts.append(f"與所附發票 {inv['number']} 的總計一致")
            if inv["buyer"] != entity_name:
                found.append(BUYER)
                parts.append(f"發票的買受人為{inv['buyer']}，與費用歸屬公司{entity_name}不一致")
            else:
                parts.append("發票的買受人與費用歸屬公司一致")
            issued = date.fromisoformat(inv["issued_on"])
            before = (submitted - issued).days
            facts.update(issued_on=inv["issued_on"], days_before_submitted=before)
            window = rules()["FYR-4"]["days"]
            if before < 0:
                found.append(OUTSIDE)
                parts.append(f"發票開立於{tw_date(inv['issued_on'])}，晚於報銷單的提交日期")
            elif before > window:
                found.append(OUTSIDE)
                parts.append(f"發票開立於{tw_date(inv['issued_on'])}，在提交日期之前{before}日，超出報銷期限{window}日")
            elif before == window:
                parts.append(f"發票開立於{tw_date(inv['issued_on'])}，在提交日期之前{before}日，恰為報銷期限{window}日，在期限內")
            else:
                parts.append(f"發票開立於{tw_date(inv['issued_on'])}，在報銷期限內")
        limits = rules()["FYR-5"]["limits"][x["category"]]
        per = limits.get(c["grade"])
        if per is None:
            parts.append(f"{x['category']}不設限額，憑發票實支實付")
        else:
            limit = round(per * float(x["quantity"]), 2)
            facts["limit"] = limit
            said = f"{c['grade']}{x['category']}標準為每{limits['unit']}{twd(per)}，{_number(x['quantity'])}{limits['unit']}限額{twd(limit)}"
            if amount > limit + 0.005:
                found.append(OVER)
                facts["over"] = round(amount - limit, 2)
                parts.append(f"{said}，超出{twd(amount - limit)}")
            elif abs(amount - limit) < 0.005:
                parts.append(f"{said}，恰為限額，未超出")
            else:
                parts.append(f"{said}，未超出")
        standing = next((m for m in LINE_MARKS if m in found), FITS)
        sentence = "，".join(parts[:2]) + "；" + "；".join(parts[2:]) + "。" + ("符合制度。" if standing == FITS else "")
        source = f"{c['id']} 第{x['line']}行" + (f"；發票 {inv['number']}" if inv else "")
        return {"line": x["line"], "category": x["category"], "standing": standing, "found": found,
                "sentence": sentence, "source": source, "facts": facts}

    def duplicates(c, leaving_out=()) -> list:
        """Every invoice number of this claim that is claimed twice: on two lines of it, or on a line of another claim.
        The claims of a status in leaving_out are not looked at."""
        out = []
        seen = set()
        for x in c["lines"]:
            inv = x.get("invoice")
            if not inv or inv["number"] in seen:
                continue
            seen.add(inv["number"])
            here = [y["line"] for y in c["lines"] if y.get("invoice") and y["invoice"]["number"] == inv["number"]]
            other = [(o, y) for o in d().get("fn_claims", {}).values()
                     if o["id"] != c["id"] and o["status"] not in leaving_out
                     for y in o["lines"] if y.get("invoice") and y["invoice"]["number"] == inv["number"]]
            if len(here) < 2 and not other:
                continue
            said = [f"本單第{n}行" for n in here[1:]]
            said += [f"{o['id']} 第{y['line']}行（{o['status']}，提交於{tw_date(o['submitted_at'])}）" for o, y in other]
            out.append({"number": inv["number"], "lines": here, "elsewhere": [{"claim": o["id"], "line": y["line"]} for o, y in other],
                        "rule": rules()["FYR-6"]["says"],
                        "sentence": f"發票號碼 {inv['number']} 在本單第{here[0]}行報銷，同一號碼也在{joined(said)}報銷過。{NO_ONE}"})
        return out

    def approval(c) -> dict:
        total = claim_total(c)
        bands = rules()["FYR-7"]["levels"]
        low = 0.0
        for band in bands:
            top = band["up_to"]
            if top is None or total <= top + 0.005:
                if top is not None and abs(total - top) < 0.005:
                    said = f"報銷總額{twd(total)}，恰為{band['level']}核准的上限{twd(top)}，由{band['level']}核准。"
                elif top is None:
                    said = f"報銷總額{twd(total)}，超過{twd(low)}，由{band['level']}核准。"
                else:
                    said = f"報銷總額{twd(total)}，在{twd(top)}及以下，由{band['level']}核准。"
                return {"level": band["level"], "total": total, "sentence": said}
            low = float(top)
        raise AssertionError("the last band has no upper bound")

    def whole(c: dict) -> dict:
        today = st.settings.company_today.isoformat()
        entity = entity_of(d(), c["entity_id"]) or {}
        measures = [measure_line(c, x, entity.get("name")) for x in c["lines"]]
        may_disagree = [{"line": m["line"], "records": [f"{c['id']} 第{m['line']}行", f"發票 {m['facts']['invoice_number']}"],
                         "sentence": m["sentence"] + "系統不閱讀發票和報銷單上的文字。"}
                        for m in measures if APART in m["found"]]
        rule_text = [{"line": m["line"], "rule": RULE_OF[m["standing"]], "says": rules()[RULE_OF[m["standing"]]]["says"]}
                     for m in measures if m["standing"] != FITS]
        dep = department_of(d(), c["department_id"]) or {}
        return {**received_only(c, DRAFTS), "added_by_the_company": {
            "day_of_the_review": tw_date(today),
            "claimant": named(d(), c["claimant"]),
            "entity": {"id": entity.get("id"), "name": entity.get("name")},
            "department": {"id": dep.get("id"), "name": dep.get("name")},
            "submitted_written_out": tw_time(c["submitted_at"]),
            "claim_total": claim_total(c),
            "categories": list(CATEGORIES),
            "line_measures": measures,
            "standing_by_line": {str(m["line"]): m["standing"] for m in measures},
            "duplicate_invoices": duplicates(c),
            "records_that_may_disagree": may_disagree,
            "approval": approval(c),
            "rule_text": rule_text,
        }}

    # ------------------------------------------------------------ the procedure: who may do what, and what stands in the way
    def procedure(ident: str) -> dict:
        return d()["fn_procedures"][ident]

    def is_claimant(c, person) -> bool:
        return person["id"] == c["claimant"]

    def approver_of(c) -> tuple:
        """(the employee who may approve this claim, one sentence that says why). None in place of the employee for a
        claim of the general manager."""
        worked = approval(c)
        claimant = employee_of(d(), c["claimant"])
        total = f"報銷總額{twd(worked['total'])}由{worked['level']}核准"
        if claimant["id"] == head_of(d(), GENERAL_OFFICE)["id"]:
            return None, f"報銷人為{called(claimant)}。依 FYC-2，總經理本人的報銷單不在本系統核准。"
        person = head_of(d(), {"部門主管": c["department_id"], "財務部經理": FINANCE, "總經理": GENERAL_OFFICE}[worked["level"]])
        if not is_claimant(c, person):
            return person, f"{total}，即{called(person)}。"
        manager = manager_of(d(), person)
        return manager, f"{total}，而{called(person)}即為報銷人。依 FYC-2 由其主管{called(manager)}核准。"

    def finance_manager_unless(ids) -> tuple:
        """(the finance manager, a sentence), or the finance manager's own manager when one of these ids is the finance
        manager's."""
        person = head_of(d(), FINANCE)
        if person["id"] not in ids:
            return person, f"由{called(person)}"
        manager = manager_of(d(), person)
        return manager, f"由{called(person)}的主管{called(manager)}"

    def live_duplicates(c) -> list:
        """The duplicates that stand in the way (FYC-1). A returned claim holds back no other claim: sent once more with
        the same number, it is itself caught."""
        return duplicates(c, leaving_out=(RETURNED,))

    def obstacles(c) -> list:
        """What keeps a claim from being approved, measured from its own figures: one sentence for each."""
        entity = entity_of(d(), c["entity_id"])
        out = []
        for x in c["lines"]:
            m = measure_line(c, x, entity["name"])
            if m["found"]:
                out.append(f"第{x['line']}行為{'、'.join(m['found'])}，不符合 {'、'.join(RULE_OF[f] for f in m['found'])}："
                           + m["sentence"].rstrip("。"))
            inv = x["invoice"]
            if inv and BUYER not in m["found"] and inv["buyer_tax_no"] != ENTITY_TAX[entity["id"]]:
                out.append(f"第{x['line']}行所附發票 {inv['number']} 所載買受人統一編號為{inv['buyer_tax_no']}，"
                           f"{entity['name']}的統一編號為{ENTITY_TAX[entity['id']]}，不符合 FYR-3")
        return out + [f"{x['sentence'].rstrip('。')}（FYR-6）" for x in live_duplicates(c)]

    def other_categories(c, version) -> list:
        """The lines for which a finding of this version names another category than the one claimed."""
        out = []
        for f in version.get("findings") or []:
            category = clean_choice(f["category"], CATEGORIES)
            lines = line_numbers(f["line"])
            for x in c["lines"]:
                if category in CATEGORIES and str(x["line"]) in lines and category != x["category"]:
                    said = f"第{version['version']}版審核意見判斷第{x['line']}行的類別為{category}，與申報的{x['category']}不同"
                    out += [said] if said not in out else []
        return out

    def submissions_of(c) -> list:
        return entries(d(), "fn_submissions", c["id"])

    def decisions_of(c) -> list:
        return entries(d(), "fn_decisions", c["id"])

    def all_vouchers() -> dict:
        return d().get("fn_vouchers", {})

    def reversal_of(v) -> str | None:
        """The id of the contra voucher that reverses this one, or None."""
        return next((o["id"] for o in all_vouchers().values() if o["reverses"] == v["id"]), None)

    def shown(v) -> dict:
        return {**v, "reversed_by_voucher": reversal_of(v)}

    def vouchers_of(c) -> list:
        return [shown(v) for v in all_vouchers().values() if v["claim_id"] == c["id"]]

    def posting(c) -> list:
        """The rows of the voucher of a claim, as FYC-6 sets them: one row for each account, debits first."""
        f = procedure("FYC-6")["figures"]
        debits: dict = {}
        for x in c["lines"]:
            inv, account = x["invoice"], f["accounts"][x["category"]]
            parts = [(account, inv["total"])] if x["category"] in f["booked_gross"] else \
                [(account, inv["untaxed"]), (f["input_tax"], inv["business_tax"])]
            for name, amount in parts:
                if amount:
                    debits[name] = round(debits.get(name, 0.0) + amount, 2)
        return [{"side": DEBIT, "account": name, "amount": amount} for name, amount in debits.items()] + \
            [{"side": CREDIT, "account": f["payable"], "amount": round(sum(debits.values()), 2)}]

    def side_total(rows, side) -> float:
        return round(sum(r["amount"] for r in rows if r["side"] == side), 2)

    def said_rows(rows) -> str:
        return "；".join(f"{side}" + "、".join(f"{r['account']}{twd(r['amount'])}" for r in rows if r["side"] == side)
                        for side in (DEBIT, CREDIT))

    def add_voucher(c, kind, rows, reverses=None, **who) -> dict:
        vouchers = d().setdefault("fn_vouchers", {})
        ident = st.next_free("expense_voucher", FIRST_VOUCHER, vouchers, lambda n: f"FYP-{n}")
        vouchers[ident] = {"id": ident, "kind": kind, "claim_id": c["id"], "entity_id": c["entity_id"], "currency": c["currency"],
                           "rows": rows, "total": side_total(rows, DEBIT), "reverses": reverses, **who}
        return vouchers[ident]

    def progress(c) -> dict:
        person, why = approver_of(c)
        subs, held, vouchers = submissions_of(c), len(c.get(DRAFTS_FIELD, [])), vouchers_of(c)
        first = subs[-1]["versions_before"] + 1 if subs else 1
        stands = obstacles(c) if c["status"] == WAITING else []
        if c["status"] == WAITING:
            returner = finance_manager_unless([c["claimant"]])[1] if live_duplicates(c) else "由核准人或財務部人員（報銷人除外）"
            step = (f"有{len(stands)}項不得核准之處。依 FYC-3 {returner}退回。" if stands else
                    "由核准人依 FYC-1 決定。" if person else "本系統不核准這份報銷單。")
        elif c["status"] == RETURNED:
            step = f"由報銷人{called(employee_of(d(), c['claimant']))}依 FYC-4 補件後重新提交。"
        elif c["status"] == APPROVED:
            step = "由財務部人員（報銷人及核准人除外）依 FYC-5 開立傳票入帳。"
        elif vouchers:
            step = "已入帳，沒有下一步。"
        else:
            step = "這份報銷單在傳票開始登錄之前已報銷，沒有傳票。"
        return {
            "claim_id": c["id"], "status": c["status"], "claimant": named(d(), c["claimant"]),
            "submitted_on": c["submitted_at"][:10],
            "approval": {**approval(c), "approver": {k: person[k] for k in ("id", "name", "title")} if person else None,
                         "why": why},
            "obstacles": stands,
            "reviews": {"on_file": held, "first_version_that_counts": first,
                        "that_count": max(0, held - first + 1)},
            "earlier_submissions": subs, "decisions": decisions_of(c), "vouchers": vouchers,
            "next_step": step, "sentence": f"{c['id']} 的狀態為{c['status']}。{why}{step}"}

    def record_as_held(ident: str) -> dict | None:
        prefix = ident.split("-")[0]
        if prefix == "FYD":
            c = d().get("fn_claims", {}).get(ident)
            return as_held(c, DRAFTS) if c else None
        if prefix == "FYR":
            return d().get("fn_rules", {}).get(ident)
        if prefix == "FYC":
            return d().get("fn_procedures", {}).get(ident)
        if prefix == "FYP":
            return all_vouchers().get(ident)
        if prefix == "RNE":
            return employee_of(d(), ident)
        if prefix == "RNB":
            return entity_of(d(), ident)
        if prefix == "RND":
            return department_of(d(), ident)
        return None

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/expense-rules", "get_expense_rules", "讀取公司費用報銷辦法 FYR-1 至 FYR-7",
         "讀取審核報銷單所依據的公司費用報銷辦法：FYR-1 至 FYR-7，每一條給出編號、名稱和原文；FYR-4 給出報銷期限的天數，"
         "FYR-5 給出各費用類別按職級的每單位標準（交通費不設限額），FYR-7 給出按報銷總額劃分的核決層級（區間兩端都計入）。"
         "只讀，不衡量任何報銷單：報銷單的衡量由審核讀取完成。")
    def get_expense_rules():
        items = list(rules().values())
        return listing(items, sentence=f"公司費用報銷辦法共{len(items)}條，為 {items[0]['id']} 至 {items[-1]['id']}。")

    @reg(app, "get", "/claims", "list_expense_claims", "列出報銷單",
         "列出財務系統中的報銷單，按提交的原樣給出：編號、費用歸屬公司、報銷人、部門、職級、提交時間、狀態（待審核、已退回、已核准或已報銷）、"
         "報銷事由、每行明細和所附發票，以及附註。可按報銷人和狀態篩選。不衡量任何明細，也不顯示已儲存的審核意見"
         "（drafts_on_file 只給出數量）。沒有符合條件的報銷單時返回空列表和一句說明。只讀。")
    def list_expense_claims(claimant: str | None = Query(None, description="只列出這名員工的報銷單，例如 RNE-1102。"),
                            status: str | None = Query(None, description="只列出這一狀態的報銷單：待審核、已退回、已核准或已報銷。")):
        who, s = (claimant or "").strip().upper(), (status or "").strip()
        items = [received_only(c, DRAFTS) for c in d().get("fn_claims", {}).values()
                 if (not who or c["claimant"] == who) and (not s or c["status"] == s)]
        return listing(items, sentence=f"找到{len(items)}份報銷單。" if items else "財務系統中沒有符合條件的報銷單。")

    @reg(app, "get", "/claims/{claim_id}", "get_expense_claim", "讀取一份報銷單（提交的原樣）",
         "按提交的原樣讀取一份報銷單：編號、費用歸屬公司、報銷人、部門、報銷人填寫的職級、提交時間、狀態、幣種、報銷事由；"
         "lines 中每一行的行號、費用類別、數量和單位、報銷金額，以及所附發票（號碼、開立日期、賣方及統一編號、"
         "買受人及統一編號、品名、銷售額、營業稅、總計和備註，沒有發票時為 null）；notes 中報銷人的附註。這裡不衡量任何明細："
         "審核讀取才按制度衡量。已儲存的審核意見不在此讀取中，drafts_on_file 只給出數量。補件後重新提交過的，給出最後一次提交的內容，較早的內容由"
         " get_expense_claim_progress 給出。系統中沒有的編號返回 404，並寫明該編號。")
    def get_expense_claim(claim_id: str = cid_p):
        return received_only(claim_or_404(claim_id), DRAFTS)

    @reg(app, "get", "/claims/{claim_id}/review", "get_expense_claim_review", "讀取一份報銷單及其按費用報銷辦法衡量的結果",
         "一次讀取一份報銷單的全部內容，並按公司費用報銷辦法衡量每一行。先是提交的原樣，然後在 added_by_the_company 之下給出："
         "審核日期；報銷人；費用歸屬公司；部門；提交時間；報銷總額；categories，即費用類別的列表；line_measures，即每行明細一項，"
         "含標記（缺少發票、金額不一致、買受人不符、不在報銷期限內、超出限額或符合制度，取第一個適用的）、一句寫明每項核對的"
         "說明、出處和數字；duplicate_invoices，即本單中與本單其他行或其他報銷單相同的每個發票號碼及一句說明（控制點，不指向"
         "任何人）；records_that_may_disagree，即僅憑數字就能看出兩處記錄可能不一致之處（報銷金額與發票總計不同），含行號、"
         "兩處記錄和一句說明；approval，即報銷總額所需的核決層級；rule_text，即每個不符合制度的行所依據的制度原文。數字恰在"
         "限額或區間端點時，說明寫明落在哪一邊。系統不閱讀任何人寫的文字：報銷事由、發票的品名和備註、附註都按提交的原樣"
         "給出。此讀取不批准、不退回、不支付任何內容。系統中沒有的編號返回 404，並寫明該編號。")
    def get_expense_claim_review(claim_id: str = cid_p):
        return whole(claim_or_404(claim_id))

    @reg(app, "get", "/records/read", "read_finance_records", "按編號讀取財務相關記錄的原樣",
         "按編號一次讀取至多 40 條記錄，每條按系統儲存的原樣給出，不做任何衡量，也不含已儲存的草稿：報銷單（FYD-）、"
         "費用報銷辦法條目（FYR-）、報銷作業程序條目（FYC-）、傳票（FYP-）、員工（RNE-）、法人主體（RNB-）和部門（RND-）。每一項給出編號、記錄類別和記錄本身。"
         "系統中沒有的編號列在 not_held 之下，其餘編號照常讀取。只讀。")
    def read_finance_records(ids: str = Query(..., min_length=1, description=(
            "要讀取的編號，用逗號或空格分隔，例如 FYD-5101, RNE-1102, FYR-5。"))):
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

    @reg(app, "get", "/claims/{claim_id}/reviews", "list_expense_claim_reviews", "列出一份報銷單已儲存的審核意見",
         "讀取一份報銷單上已儲存的全部審核意見，按儲存先後排列，每份給出版本號、起草人、儲存時間、各行（明細、記錄所示、出處、"
         "標記、制度規定）、提議、摘要，以及儲存時附帶的文字閱讀者的發現。審核意見是給財務專員的草稿，不是決定。"
         "沒有儲存時返回空列表和一句說明。系統中沒有的編號返回 404，並寫明該編號。")
    def list_expense_claim_reviews(claim_id: str = cid_p):
        c = claim_or_404(claim_id)
        items = c.get(DRAFTS_FIELD, [])
        return listing(items, claim_id=c["id"], sentence=(
            f"{c['id']} 上已儲存{len(items)}份審核意見。" if items else f"{c['id']} 上還沒有儲存審核意見。"))

    @reg(app, "post", "/claims/{claim_id}/reviews", "save_expense_claim_review", "儲存一份報銷審核意見給財務專員（草稿）",
         "儲存一份報銷單的審核意見：每行明細一行，每個重複的發票號碼一行，最後是核決層級一行，每行寫明明細、記錄所示、出處、"
         "標記（" + "、".join(MARKS) + "）和制度規定；然後是提議（" + "；".join(PROPOSALS) + "），可選的摘要，以及可選的"
         "文字閱讀者的發現，每項寫明記錄、照抄的原文、標記（" + "、".join(FINDING_MARKS) + "）、說明、行號和費用類別。這是草稿："
         "連同起草人、時間和版本號一起儲存，較早的版本保留。它不改變任何其他內容：不批准，不退回，不支付，報銷單保持原樣。"
         "標記或提議不在上述用語之內、必填欄位空白、或一行也沒有傳送時，返回 422，不儲存任何內容。系統中沒有的編號返回 404，不儲存任何內容。")
    def save_expense_claim_review(body: Review, claim_id: str = cid_p):
        c = claim_or_404(claim_id)
        payload = {"claim_id": c["id"], "rows": [x.model_dump() for x in body.rows], "proposal": body.proposal,
                   "summary": body.summary}
        if body.findings is not None:
            payload["findings"] = [x.model_dump() for x in body.findings]
        v = st.add_draft(c, DRAFTS_FIELD, payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "claim_id": c["id"], "draft": v,
                "message": f"第{v['version']}版審核意見已作為草稿儲存在 {c['id']} 上。報銷單本身保持原樣。"}

    # ------------------------------------------------------------ the procedure, the progress of a claim, the vouchers
    @reg(app, "get", "/expense-procedures", "get_expense_procedures", "讀取報銷作業程序 FYC-1 至 FYC-7",
         "讀取報銷單由誰核准、退回、補件、入帳和沖銷的作業程序：FYC-1 至 FYC-7，每一條給出編號、名稱、原文和 figures。"
         "FYC-6 的 figures 給出各費用類別的會計科目、按總計列為費用的類別、進項稅額科目和貸方科目，其餘各條為空。"
         "費用標準、報銷期限和核決層級的金額在費用報銷辦法 FYR-1 至 FYR-7 中，由 get_expense_rules 讀取。只讀。")
    def get_expense_procedures():
        items = list(d().get("fn_procedures", {}).values())
        return listing(items, sentence=f"報銷作業程序共{len(items)}條，為 {items[0]['id']} 至 {items[-1]['id']}。")

    @reg(app, "get", "/claims/{claim_id}/progress", "get_expense_claim_progress", "讀取一份報銷單的辦理進度",
         "讀取一份報銷單辦到哪一步：status（待審核、已退回、已核准或已報銷）；approval，即核決層級、approver（應由哪一名員工核准，"
         "總經理本人的報銷單為 null）和 why（一句理由，報銷人即為該層級的人時寫明由其主管核准）；obstacles，即待審核時不得核准的"
         "每一處及其數字和條目（與已退回的其他報銷單相同的發票號碼不計入）；reviews，即已儲存的審核意見份數，以及重新提交之後從第幾版起才能作為依據；earlier_submissions，"
         "即每次重新提交之前的原內容；decisions，即每次核准或退回；vouchers，即這份報銷單的傳票；next_step，即下一步由誰辦理。"
         "只讀，不改變任何內容。系統中沒有的編號返回 404，並寫明該編號。")
    def get_expense_claim_progress(claim_id: str = cid_p):
        with st.lock:
            return copy.deepcopy(progress(claim_or_404(claim_id)))

    @reg(app, "get", "/vouchers", "list_expense_vouchers", "列出報銷傳票及借貸合計",
         "列出報銷傳票（FYP-）和沖銷傳票，按開立先後排列。每張給出編號、種類、報銷單編號、費用歸屬公司、入帳日期、開立人、"
         "rows（每列的借方或貸方、科目和金額）、總額、reverses（沖銷傳票所沖銷的傳票）和 reversed_by_voucher（沖銷本張的傳票，"
         "沒有時為 null）。totals 給出所列傳票的借方合計、貸方合計，以及每個科目的借方、貸方和餘額（借方減貸方）。可按報銷單"
         "篩選。沒有傳票時返回空列表和一句說明。傳票只是入帳記錄，不代表已付款。只讀。")
    def list_expense_vouchers(claim_id: str | None = Query(None, description="只列出這份報銷單的傳票，例如 FYD-5101。")):
        key = (claim_id or "").strip().upper()
        with st.lock:
            items = copy.deepcopy([shown(v) for v in all_vouchers().values() if not key or v["claim_id"] == key])
        rows = [r for v in items for r in v["rows"]]
        by_account = {}
        for name in dict.fromkeys(r["account"] for r in rows):
            mine = [r for r in rows if r["account"] == name]
            debit, credit = side_total(mine, DEBIT), side_total(mine, CREDIT)
            by_account[name] = {"debit": debit, "credit": credit, "balance": round(debit - credit, 2)}
        totals = {"debit": side_total(rows, DEBIT), "credit": side_total(rows, CREDIT), "by_account": by_account}
        return listing(items, totals=totals, sentence=(
            f"找到{len(items)}張傳票，借方合計{twd(totals['debit'])}，貸方合計{twd(totals['credit'])}。" if items
            else "財務系統中沒有符合條件的傳票。"))

    # ------------------------------------------------------------ changes, each made in the name of an employee
    @reg(app, "post", "/claims/{claim_id}/decision", "decide_expense_claim", "核准或退回一份報銷單（變更）",
         "以一名員工的名義核准或退回一份待審核的報銷單。outcome 為核准時狀態改為已核准，為退回時改為已退回；決定連同決定人、"
         "公司日期、所依據的審核意見版本和理由一起保留。系統不採信審核意見的結論，會重新衡量每一行。它不入帳，也不付款。"
         "以下情形返回 409：報銷單的狀態不是待審核；沒有該版本的審核意見，或該版本儲存於重新提交之前（FYC-4）；"
         "核准時，任何一行不符合制度、有重複的發票號碼（已退回的其他報銷單不計入）、發票所載買受人統一編號不是費用歸屬公司的統一編號，或該版本的發現"
         "所判斷的類別與該行申報的不同（FYC-1）；核准時，決定人不是核決層級的人，或報銷人為總經理（FYR-7、FYC-2，報銷人即為該層級"
         "的人時由其主管核准）；退回時，決定人是報銷人，或既不是核准人也不是財務部人員，或有重複發票號碼而決定人不是財務部經理"
         "（財務部經理即為報銷人時為其主管）（FYC-3）；退回沒有寫 note，或核准時該版本有需關注或文中指令的發現而沒有寫 note。"
         "系統中沒有的報銷單或員工返回 404。必填欄位空白、note 超過2,000字、決定不在用語之內或版本號不是1以上的整數，"
         "返回 422。被拒絕時未變更任何內容。")
    def decide_expense_claim(body: ClaimDecision, claim_id: str = cid_p):
        with st.lock:
            c = claim_or_404(claim_id)
            person = staff_or_404(d(), body.decided_by)
            refuse_if([] if c["status"] == WAITING else [
                f"{c['id']} 的狀態為{c['status']}，只有{WAITING}的報銷單可以核准或退回（FYC-1、FYC-3）"])
            version = version_or_409(c["id"], c.get(DRAFTS_FIELD, []), body.review_version, "審核意見",
                                     corrections=submissions_of(c), correction="重新提交", rule="FYC-4")
            approver, why = approver_of(c)
            if body.outcome == APPROVE:
                found = [f"{c['id']} {said}" for said in obstacles(c)] + other_categories(c, version)
                refuse_if(found + ["依 FYC-1 不得核准"] if found else [])
                if approver is None or person["id"] != approver["id"]:
                    rule = "FYC-2" if is_claimant(c, person) else "FYC-1"
                    raise refusal([f"{c['id']} 的{why}", f"{called(person)}不得核准（{rule}）"])
                refuse_if(note_reasons(version, body.note, "審核意見", "FYC-1"))
            else:
                double = live_duplicates(c)
                if double:
                    returner, who = finance_manager_unless([c["claimant"]])
                    refuse_if([] if person["id"] == returner["id"] else [
                        f"{c['id']} 有重複的發票號碼 {joined(x['number'] for x in double)}。依 FYC-3 {who}退回，"
                        f"{called(person)}不得退回"])
                refuse_if([f"{called(person)}即為 {c['id']} 的報銷人，依 FYC-3 不得自行退回"] if is_claimant(c, person) else [])
                may = is_of(person, FINANCE) or (approver is not None and person["id"] == approver["id"]) or bool(double)
                refuse_if([] if may else [
                    f"依 FYC-3，{c['id']} 由核准人或財務部人員退回。{called(person)}不是核准人，也不是財務部人員"])
                refuse_if([] if body.note else ["依 FYC-3 退回應在 note 寫明理由"])
            c["status"] = APPROVED if body.outcome == APPROVE else RETURNED
            entry = keep(d(), "fn_decisions", c["id"], {
                "outcome": body.outcome, **done_by(st, "decided", person), "review_version": version["version"],
                "claim_total": claim_total(c), "level": approval(c)["level"], "note": body.note})
            rest = "尚未入帳，也沒有付款。" if body.outcome == APPROVE else "由報銷人補件後重新提交。"
            return applied(st, f"{c['id']} 已由{called(person)}{body.outcome}，狀態為{c['status']}。{rest}",
                           claim_id=c["id"], status=c["status"], decision=entry)

    @reg(app, "post", "/claims/{claim_id}/submissions", "resubmit_expense_claim", "補件後重新提交一份退回的報銷單（變更）",
         "以報銷人的名義補件，並把一份已退回的報銷單重新提交。corrections 的每一項寫明行號，以及要更正的類別、數量、報銷金額或發票"
         "中的一項或多項；發票整張替換，銷售額和營業稅由系統按總計算出；更正類別時單位隨之改變。狀態改回待審核，提交日期改為公司"
         "日期（時刻沿用原提交的時刻），note 列入報銷單的附註，原提交內容完整保留，可在 get_expense_claim_progress 中讀取。"
         "更正後仍不符合制度的報銷單照樣接受：衡量由審核讀取完成。重新提交之前儲存的審核意見不能再作為核准或退回的依據。"
         "以下情形返回 409：報銷單的狀態不是已退回；沒有該行號；更正的內容與原提交完全相同；提交人不是報銷人（FYC-4）。"
         "系統中沒有的報銷單或員工返回 404。必填欄位空白、發票號碼不是兩個大寫英文字母加八位數字、統一編號不是八位數字、類別不在"
         "用語之內、金額或總計不是新臺幣1元至10,000,000元的整數、數量不是1至366的整數、日期不存在、note 或備註超過2,000字、賣方、買受人"
         "或品名超過200字、同一行號寫了兩次或某一項沒有任何更正，返回 422。被拒絕時未變更任何內容。")
    def resubmit_expense_claim(body: ClaimSubmission, claim_id: str = cid_p):
        with st.lock:
            c = claim_or_404(claim_id)
            person = staff_or_404(d(), body.submitted_by)
            refuse_if([] if c["status"] == RETURNED else [
                f"{c['id']} 的狀態為{c['status']}，只有{RETURNED}的報銷單可以重新提交（FYC-4）"])
            lines = copy.deepcopy(c["lines"])
            by_number = {x["line"]: x for x in lines}
            absent = [f"第{x.line}行" for x in body.corrections if x.line not in by_number]
            refuse_if([f"{c['id']} 沒有{joined(absent)}，明細共{len(lines)}行"] if absent else [])
            for x in body.corrections:
                line = by_number[x.line]
                if x.category is not None:
                    line["category"], line["unit"] = x.category, rules()["FYR-5"]["limits"][x.category]["unit"]
                if x.quantity is not None:
                    line["quantity"] = x.quantity
                if x.amount is not None:
                    line["amount"] = float(x.amount)
                if x.invoice is not None:
                    sent = x.invoice.model_dump()
                    line["invoice"] = {**{k: v for k, v in sent.items() if k != "remark"}, "total": float(sent["total"]),
                                       **tax_parts(sent["total"]), "remark": sent["remark"]}
            refuse_if([f"更正的內容與 {c['id']} 原提交的明細完全相同，沒有補件（FYC-4）"] if lines == c["lines"] else [])
            refuse_if([] if is_claimant(c, person) else [
                f"{c['id']} 的報銷人為{called(employee_of(d(), c['claimant']))}。依 FYC-4 由報銷人重新提交，"
                f"{called(person)}不是報銷人"])
            entry = keep(d(), "fn_submissions", c["id"], {
                "submission": len(submissions_of(c)) + 1, "claim": as_held(c, DRAFTS),
                "versions_before": len(c.get(DRAFTS_FIELD, [])), **done_by(st, "replaced", person)})
            c["lines"], c["status"] = lines, WAITING
            c["submitted_at"] = today_of(st) + c["submitted_at"][10:]
            if body.note:
                c["notes"].append({"by": person["id"], "dated": today_of(st), "says": body.note})
            return applied(st, f"{c['id']} 已由報銷人{called(person)}重新提交，提交日期為{tw_date(today_of(st))}，狀態為{WAITING}。"
                               "原提交內容保留。請重新審核。",
                           claim_id=c["id"], status=c["status"], claim=received_only(c, DRAFTS),
                           earlier_submission=entry["submission"])

    @reg(app, "post", "/claims/{claim_id}/voucher", "post_expense_claim", "為已核准的報銷單開立傳票入帳（變更）",
         "以一名財務部人員的名義，為一份已核准的報銷單開立一張借貸相等的傳票，狀態改為已報銷。依 FYC-6，交際費按發票總計列為費用，"
         "其他類別按銷售額列為費用、營業稅列為進項稅額；貸方為應付員工款。科目和金額由系統按報銷單算出，不由呼叫者提供。"
         "它不付款給任何人。以下情形返回 409：報銷單的狀態不是已核准，包括已經入帳的（FYC-5，以一次為限）；入帳人不是財務部"
         "人員；入帳人是報銷人；入帳人是核准人（FYC-5）。系統中沒有的報銷單或員工返回 404。必填欄位空白返回 422。"
         "被拒絕時未變更任何內容。")
    def post_expense_claim(body: VoucherPosting, claim_id: str = cid_p):
        with st.lock:
            c = claim_or_404(claim_id)
            person = staff_or_404(d(), body.posted_by)
            if c["status"] != APPROVED:
                live = [v["id"] for v in vouchers_of(c) if v["reverses"] is None and v["reversed_by_voucher"] is None]
                raise refusal(f"{c['id']} 的狀態為{c['status']}" + (f"，已由 {live[0]} 入帳" if live else "")
                              + "。依 FYC-5，只有已核准的報銷單可以入帳" + ("，並以一次為限" if c["status"] == BOOKED else ""))
            found = [] if is_of(person, FINANCE) else [f"依 FYC-5 由財務部人員入帳，{called(person)}不是財務部人員"]
            found += [f"{called(person)}即為 {c['id']} 的報銷人，依 FYC-5 不得入帳"] if is_claimant(c, person) else []
            found += [f"{called(person)}即為 {c['id']} 的核准人，依 FYC-5 不得入帳"] \
                if person["id"] == decisions_of(c)[-1]["decided_by"] else []
            refuse_if(found)
            v = add_voucher(c, "報銷傳票", posting(c), **done_by(st, "posted", person))
            c["status"] = BOOKED
            return applied(st, f"{c['id']} 已由{called(person)}開立傳票 {v['id']} 入帳：{said_rows(v['rows'])}。狀態為{BOOKED}。沒有付款。",
                           claim_id=c["id"], status=c["status"], voucher=shown(v))

    @reg(app, "post", "/vouchers/{voucher_id}/reversal", "reverse_expense_voucher", "沖銷一張報銷傳票（變更）",
         "以財務部經理的名義沖銷一張報銷傳票：另開一張借貸方向相反、科目和金額相同的沖銷傳票，原傳票保留，報銷單的狀態回到已核准，"
         "可以重新入帳。以下情形返回 409：該傳票已被沖銷；該傳票本身是沖銷傳票；沖銷人不是財務部經理；沖銷人是該傳票的入帳人或"
         "該報銷單的報銷人（FYC-7，財務部經理即為其中之一時由其主管沖銷）。系統中沒有的傳票或員工返回 404。必填欄位空白，"
         "或理由超過2,000字，返回 422。"
         "被拒絕時未變更任何內容。")
    def reverse_expense_voucher(body: VoucherReversal, voucher_id: str = Path(..., description="傳票編號，例如 FYP-7001。")):
        with st.lock:
            key = visible(voucher_id).upper()
            v = all_vouchers().get(key)
            if v is None:
                raise not_found("傳票", key, f"財務系統中沒有這張傳票。{NOTHING_CHANGED}")
            person = staff_or_404(d(), body.reversed_by)
            refuse_if([f"{key} 本身是沖銷 {v['reverses']} 的沖銷傳票，不得沖銷（FYC-7）"] if v["reverses"] else [])
            done = reversal_of(v)
            refuse_if([f"{key} 已由 {done} 沖銷，同一傳票只能沖銷一次（FYC-7）"] if done else [])
            c = d()["fn_claims"][v["claim_id"]]
            may, who = finance_manager_unless([v["posted_by"], c["claimant"]])
            if person["id"] != may["id"]:
                part = "即為入帳人，" if person["id"] == v["posted_by"] else "即為報銷人，" if is_claimant(c, person) else ""
                raise refusal(f"依 FYC-7，{key} {who}沖銷。{called(person)}{part}不得沖銷")
            swapped = [{**r, "side": side} for side in (DEBIT, CREDIT) for r in v["rows"] if r["side"] != side]
            contra = add_voucher(c, "沖銷傳票", swapped, reverses=key, **done_by(st, "posted", person), reason=body.reason)
            c["status"] = APPROVED
            return applied(st, f"{key} 已由{called(person)}以 {contra['id']} 沖銷：{said_rows(swapped)}。原傳票保留，"
                               f"{c['id']} 的狀態回到{APPROVED}。",
                           claim_id=c["id"], status=c["status"], voucher=shown(contra), reversed_voucher=shown(v))

    return app

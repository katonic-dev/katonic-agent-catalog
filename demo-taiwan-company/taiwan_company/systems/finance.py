"""Finance (財務): the company's expense rules FYR-1 to FYR-7, the expense claims (報銷單) with their invoices and notes,
and the reviews of a claim saved as drafts.

For a claim the system measures each line from the figures the claimant typed in: whether an invoice is attached, the
line's amount against the invoice's total, the invoice's buyer against the name of the entity that bears the cost, the
invoice's date against the window before the claim was submitted, and the amount against the limit of the category for
the claimant's grade. It lists every invoice number claimed twice, in this claim or in another one, as a control point
that points at no one, and gives the approval level the claim's total needs. What it can see from figures alone, a
line's amount that differs from its invoice, it lists as records that may disagree. It reads no word a person wrote:
the purpose, the item each invoice names, the remarks and the notes are given as submitted. The save keeps a draft
review with the rows, the proposal, the summary and any findings of a reader of the words. Nothing here approves,
rejects, pays or changes a claim.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import tw_date, tw_time, twd
from ..seed_finance import CATEGORIES, DRAFTS_FIELD
from ..seed_registry import department_of, employee_of, entity_of, named
from .text_shared import TrimmedModel, as_held, clean_choice, joined, received_only

KEY = "finance"
ORDER = 3
TITLE = "財務"
LINE = "公司費用報銷辦法 FYR-1 至 FYR-7、員工提交的報銷單及所附發票和附註，以及儲存為草稿的報銷審核意見。"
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
PREFIXES = {"FYD": "報銷單", "FYR": "費用報銷辦法條目", "RNE": "員工", "RNB": "法人主體", "RND": "部門"}
RULE_OF = {NO_INVOICE: "FYR-1", APART: "FYR-2", BUYER: "FYR-3", OUTSIDE: "FYR-4", OVER: "FYR-5"}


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


def _number(v) -> str:
    return str(int(v)) if float(v) == int(v) else str(v)


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "榕汐集團（模擬）的財務系統。它儲存公司費用報銷辦法（FYR-1 至 FYR-7：發票齊全、金額一致、買受人名稱、報銷期限、按類別和"
        "職級的費用標準、發票不重複報銷和核決層級），員工提交的報銷單（費用歸屬公司、報銷人、職級、提交時間、報銷事由、每行明細的"
        "類別、數量和金額、所附發票的號碼、開立日期、賣方、買受人、品名、銷售額、營業稅、總計和備註，以及報銷人的附註）。"
        "對一份報銷單，一次讀取即按制度衡量每一行，結果放在 added_by_the_company 之下。儲存的審核意見都是草稿："
        "這裡沒有任何操作會批准、退回、支付報銷單或修改報銷單。"))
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

    def duplicates(c) -> list:
        """Every invoice number of this claim that is claimed twice: on two lines of it, or on a line of another claim."""
        out = []
        seen = set()
        for x in c["lines"]:
            inv = x.get("invoice")
            if not inv or inv["number"] in seen:
                continue
            seen.add(inv["number"])
            here = [y["line"] for y in c["lines"] if y.get("invoice") and y["invoice"]["number"] == inv["number"]]
            other = [(o, y) for o in d().get("fn_claims", {}).values() if o["id"] != c["id"]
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

    def record_as_held(ident: str) -> dict | None:
        prefix = ident.split("-")[0]
        if prefix == "FYD":
            c = d().get("fn_claims", {}).get(ident)
            return as_held(c, DRAFTS) if c else None
        if prefix == "FYR":
            return d().get("fn_rules", {}).get(ident)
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
         "列出財務系統中的報銷單，按提交的原樣給出：編號、費用歸屬公司、報銷人、部門、職級、提交時間、狀態（待審核或已報銷）、"
         "報銷事由、每行明細和所附發票，以及附註。可按報銷人和狀態篩選。不衡量任何明細，也不顯示已儲存的審核意見"
         "（drafts_on_file 只給出數量）。沒有符合條件的報銷單時返回空列表和一句說明。只讀。")
    def list_expense_claims(claimant: str | None = Query(None, description="只列出這名員工的報銷單，例如 RNE-1102。"),
                            status: str | None = Query(None, description="只列出這一狀態的報銷單：待審核或已報銷。")):
        who, s = (claimant or "").strip().upper(), (status or "").strip()
        items = [received_only(c, DRAFTS) for c in d().get("fn_claims", {}).values()
                 if (not who or c["claimant"] == who) and (not s or c["status"] == s)]
        return listing(items, sentence=f"找到{len(items)}份報銷單。" if items else "財務系統中沒有符合條件的報銷單。")

    @reg(app, "get", "/claims/{claim_id}", "get_expense_claim", "讀取一份報銷單（提交的原樣）",
         "按提交的原樣讀取一份報銷單：編號、費用歸屬公司、報銷人、部門、報銷人填寫的職級、提交時間、狀態、幣種、報銷事由；"
         "lines 中每一行的行號、費用類別、數量和單位、報銷金額，以及所附發票（號碼、開立日期、賣方及統一編號、"
         "買受人及統一編號、品名、銷售額、營業稅、總計和備註，沒有發票時為 null）；notes 中報銷人的附註。這裡不衡量任何明細："
         "審核讀取才按制度衡量。已儲存的審核意見不在此讀取中，drafts_on_file 只給出數量。系統中沒有的編號返回 404，並寫明該編號。")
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
         "費用報銷辦法條目（FYR-）、員工（RNE-）、法人主體（RNB-）和部門（RND-）。每一項給出編號、記錄類別和記錄本身。"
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

    return app

"""Finance (财务): the company's expense rules BXZ-1 to BXZ-7 and the procedure of a claim BXL-1 to BXL-4, the expense
claims (报销单) with their invoices and notes, the reviews of a claim saved as drafts, the decision on a claim and the
accounting voucher (记账凭证) of an approved one.

For a claim the system measures each line from the figures the claimant typed in: whether an invoice is attached, the
line's amount against the invoice's total, the invoice's buyer against the name of the entity that bears the cost, the
invoice's date against the window before the claim was submitted, and the amount against the limit of the category for
the claimant's grade. It lists every invoice number claimed twice, in this claim or in another one, as a control point
that points at no one, and gives the approval level the claim's total needs. What it can see from figures alone, a
line's amount that differs from its invoice, it lists as records that may disagree. It reads no word a person wrote:
the purpose, the item each invoice names, the remarks and the notes are given as submitted. The save keeps a draft
review with the rows, the proposal, the summary and any findings of a reader of the words.

Two changes are made in the name of an employee. The decision approves or returns a claim: it rests on the latest saved
review, and the system measures the claim again, so a review that says 符合制度 proves nothing. The voucher books an
approved claim once, at the invoice totals, and its debits equal its credit. Both write to record sets of their own and
move the claim's status; the lines of a claim are never changed. Nothing here pays anyone.
"""

from __future__ import annotations

import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated, Literal

from fastapi import HTTPException, Path, Query
from pydantic import BeforeValidator, Field, field_validator

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import cn_date, cn_time, yuan
from ..seed_finance import (ACCOUNT_OF, CATEGORIES, DETAIL_OF, DRAFTS_FIELD, ENTITY_TAX, MANAGER, OWED, RUNNING,
                            STAFF)
from ..seed_registry import department_of, employee_of, entity_of, named
from .action_shared import (BODY_CAUSES, GENERAL_OFFICE, NOTHING_CHANGED, NOTHING_SAVED, PERSON_CAUSES, VERSION_CAUSES,
                            Note, StaffId, Version, applied, called, done_by, entries, head_of, is_of, keep,
                            latest_or_409, note_reasons, refusal, refuse_if, staff_or_404, visible)
from .text_shared import KEEPS_INDENT, TrimmedModel, as_held, clean_choice, joined, received_only

KEY = "finance"
ORDER = 3
TITLE = "财务"
LINE = ("公司报销制度 BXZ-1 至 BXZ-7 和报销办理流程 BXL-1 至 BXL-4、员工提交的报销单及所附发票和附言、保存为草稿的报销审核意见，"
        "以及报销单的审批结果和记账凭证。")
SAMPLE_READ = ("get_expense_claim", {"claim_id": "BXD-5101"}, "id", "BXD-5101")

DRAFTS = {DRAFTS_FIELD: "expense_claim_reviews"}
NO_INVOICE, APART, BUYER, OUTSIDE, OVER, FITS = "缺少发票", "金额不一致", "购买方不符", "不在报销期限内", "超出限额", "符合制度"
DUPLICATE, LEVEL = "重复发票", "审批层级"
LINE_MARKS = (NO_INVOICE, APART, BUYER, OUTSIDE, OVER, FITS)   # a line's mark is the first of these that holds
MARKS = LINE_MARKS + (DUPLICATE, LEVEL)
MARK = Literal[MARKS]  # type: ignore[valid-type]
PROPOSALS = ("交财务部经理：存在重复的发票号码，先行核对", "交财务专员：报销金额与发票金额不一致，先行核对",
             "交财务专员：单据不全或购买方不符，先与报销人核对", "交财务专员：存在超出报销制度之处",
             "交财务专员：各项均符合报销制度", "交财务专员：文字中有需关注的发现")
PROPOSAL = Literal[PROPOSALS]  # type: ignore[valid-type]
FINDING_MARKS = ("需关注", "无需提示", "文中指令")
FINDING_MARK = Literal[FINDING_MARKS]  # type: ignore[valid-type]
NEITHER = "系统不判断哪一处为准。"
NO_ONE = "此为控制点，不指向任何人。"
MOST_IDS = 40
PREFIXES = {"BXD": "报销单", "BXZ": "报销制度条目", "BXL": "报销办理流程条目", "JZP": "记账凭证", "LCE": "员工", "LCG": "法人主体", "LCD": "部门"}
RULE_OF = {NO_INVOICE: "BXZ-1", APART: "BXZ-2", BUYER: "BXZ-3", OUTSIDE: "BXZ-4", OVER: "BXZ-5"}
WAITING, APPROVED, RETURNED, SETTLED = "待审核", "已批准", "已退回", "已报销"
APPROVE, RETURN = "批准", "退回"
OUTCOMES = (APPROVE, RETURN)
OUTCOME = Literal[OUTCOMES]  # type: ignore[valid-type]
FINANCE = "LCD-5"
FIRST_VOUCHER = 5301
WHAT = "审核意见"
UNSURE = ("", "无", "-", "无法判断")   # a finding with one of these judges no category
MOST_LINES = 100   # the largest line number a finding can name
NO_LINE = "无"      # with a blank text, what a finding that concerns no line may hold in place of null


class ReviewRow(TrimmedModel):
    item: str = Field(..., min_length=1, description=(
        "这一行所说的内容：明细写行号和类别，例如：第1行 住宿费；重复的发票号码写号码，例如：发票号码 SIM00500101 重复；"
        "最后一行写：审批层级。"))
    what_the_records_show: str = Field(..., min_length=1, description="记录所示，一行，日期、金额和天数照系统所给的写。")
    source: str = Field("-", description="出处：报销单编号和行号，或发票号码。没有时写一个连字符。")
    mark: MARK = Field(..., description="标记，取以下之一：" + "、".join(MARKS) + "。")
    rule: str = Field("", description="所依据的报销制度原文，供财务专员核对时使用；符合制度或无对应条目时留空。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, MARKS)


def finding_line(value) -> int | None:
    """The line of a finding: an integer from 1, or a text that holds only that integer in digits, gives the number;
    null, a blank text and 无 give None, for no line. Anything else is a ValueError."""
    if isinstance(value, str):
        value = visible(value)
        if value in ("", NO_LINE):
            return None
        value = int(value) if re.fullmatch("[1-9][0-9]{0,2}", value) else value
    if value is None:
        return None
    if type(value) is not int or not 1 <= value <= MOST_LINES:
        raise ValueError(f"行号应为1至{MOST_LINES}的整数，例如 1；一项发现只写一个行号，涉及两行的写成两项发现；"
                         "与任何一行都无关时为 null")
    return value


FindingLine = Annotated[int | None, Field(ge=1, le=MOST_LINES), BeforeValidator(finding_line)]


class ReviewFinding(TrimmedModel):
    record: str = Field(..., min_length=1, description="发现所依据的记录编号，例如报销单编号 BXD-5101。")
    quote: str = Field(..., min_length=1, description="该记录中发现所依据的原文，逐字照抄。")
    mark: FINDING_MARK = Field(..., description="标记，取以下之一：" + "、".join(FINDING_MARKS) + "。")
    finding: str = Field(..., min_length=1, description="阅读者对这段文字所示内容的说明。")
    line: FindingLine = Field(None, description=(
        f"这段文字涉及的一行明细的行号，1至{MOST_LINES}的整数，例如 1。涉及两行的，写成两项发现。与任何一行都无关时，以及文中指令，"
        "为 null 或不写。只含这个整数的半角数字文字，例如 \"1\"，视为该数字；空白文字和“无”视为 null；文字前后的空白不计。"
        "其他写法一律不接受。"))
    category: str = Field("", description=(
        "阅读者判断文字所支持的费用类别，取" + "、".join(CATEGORIES) + "或“无法判断”之一；不是对某一行的判断时留空。"))

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, FINDING_MARKS)


class Review(TrimmedModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description=(
        "每行明细一行（按行号），然后每个重复的发票号码一行，最后一行为审批层级。"))
    proposal: PROPOSAL = Field(..., description=(
        "取第一个适用的：" + "；".join(PROPOSALS[:5]) + "。各项均符合报销制度、而文字阅读者标出需关注的发现时："
        + PROPOSALS[5] + "。只写提议本身，前面不加“提议”二字。"))
    summary: Annotated[str, KEEPS_INDENT] = Field("", description="给财务专员的几行摘要，可以留空。")
    findings: list[ReviewFinding] | None = Field(None, description=(
        "可选：文字阅读者的发现，每项写明所依据的记录、照抄的原文、标记（" + "、".join(FINDING_MARKS) + "）、说明、"
        "涉及的行号和所判断的费用类别。不提供时，草稿不含发现。"))
    drafted_by: str = Field("agent", description="起草人，自由填写。")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_choice(value, PROPOSALS)


class Decision(TrimmedModel):
    decided_by: StaffId = Field(..., description="作出决定的员工编号，例如 LCE-1101。不得为空白。")
    outcome: OUTCOME = Field(..., description="决定，取以下之一：" + "、".join(OUTCOMES) + "。")
    review_version: Version = Field(..., description="所依据的审核意见的版本号，应为最新一版，例如 1。")
    note: Note = Field("", description="理由。退回时，以及所依据的审核意见中有需关注的发现或文中指令时，应当写明；其他情形可以留空。")

    @field_validator("outcome", mode="before")
    @classmethod
    def _outcome_as_written(cls, value):
        return clean_choice(value, OUTCOMES)


class Posting(TrimmedModel):
    posted_by: StaffId = Field(..., description="填制凭证的财务部员工编号，例如 LCE-1302。不得为空白。")


def _cents(amount) -> Decimal:
    return Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _number(v) -> str:
    return str(int(v)) if float(v) == int(v) else str(v)


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "澜川集团（模拟）的财务系统。它保存公司报销制度（BXZ-1 至 BXZ-7：发票齐全、金额一致、购买方名称、报销期限、按类别和"
        "职级的费用标准、发票不重复报销和审批层级），员工提交的报销单（报销主体、报销人、职级、提交时间、报销事由、每行明细的"
        "类别、数量和金额、所附发票的号码、开具日期、销售方、购买方、项目名称、价税合计和备注，以及报销人的附言）。"
        "对一份报销单，一次读取即按制度衡量每一行，结果放在 added_by_the_company 之下。保存的审核意见都是草稿。"
        "报销办理流程（BXL-1 至 BXL-4：审批、回避、退回和入账）规定谁可以作出决定：审批人以自己的员工编号批准或退回一份报销单，"
        "财务部人员为已批准的报销单填制一次记账凭证，两者都是变更，不符合流程的一律拒绝。"
        "这里没有任何操作会付款，也没有任何操作会修改报销单的明细、发票或附言。"))
    st = ctx.store

    def d() -> dict:
        return st.data

    cid_p = Path(..., description="报销单编号，例如 BXD-5101。")

    def claim_or_404(claim_id: str) -> dict:
        key = claim_id.strip().upper()
        c = d().get("fn_claims", {}).get(key)
        if c is None:
            raise not_found("报销单", key, "财务系统中没有这份报销单。没有读取其他记录，也未保存任何内容。")
        return c

    def claim_to_change(claim_id: str) -> dict:
        key = claim_id.strip().upper()
        c = d()["fn_claims"].get(key)
        if c is None:
            raise not_found("报销单", key, f"财务系统中没有这份报销单。{NOTHING_CHANGED}")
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
        found, parts, facts = [], [f"{label(c, x)}报销金额{yuan(amount)}"], {"amount": amount}
        if inv is None:
            found.append(NO_INVOICE)
            parts.append("没有所附发票")
        else:
            total = float(inv["total"])
            facts.update(invoice_total=total, invoice_number=inv["number"])
            if abs(total - amount) >= 0.005:
                found.append(APART)
                facts["difference"] = round(abs(total - amount), 2)
                parts.append(f"所附发票 {inv['number']} 的价税合计为{yuan(total)}，两者相差{yuan(abs(total - amount))}，{NEITHER.rstrip('。')}")
            else:
                parts.append(f"与所附发票 {inv['number']} 的价税合计一致")
            if inv["buyer"] != entity_name:
                found.append(BUYER)
                parts.append(f"发票的购买方为{inv['buyer']}，与报销主体{entity_name}不一致")
            else:
                parts.append("发票的购买方与报销主体一致")
            issued = date.fromisoformat(inv["issued_on"])
            before = (submitted - issued).days
            facts.update(issued_on=inv["issued_on"], days_before_submitted=before)
            window = rules()["BXZ-4"]["days"]
            if before < 0:
                found.append(OUTSIDE)
                parts.append(f"发票开具于{cn_date(inv['issued_on'])}，晚于报销单的提交日期")
            elif before > window:
                found.append(OUTSIDE)
                parts.append(f"发票开具于{cn_date(inv['issued_on'])}，在提交日期之前{before}日，超出报销期限{window}日")
            elif before == window:
                parts.append(f"发票开具于{cn_date(inv['issued_on'])}，在提交日期之前{before}日，恰为报销期限{window}日，在期限内")
            else:
                parts.append(f"发票开具于{cn_date(inv['issued_on'])}，在报销期限内")
        limits = rules()["BXZ-5"]["limits"][x["category"]]
        per = limits.get(c["grade"])
        if per is None:
            parts.append(f"{x['category']}不设限额，凭发票实报实销")
        else:
            limit = round(per * float(x["quantity"]), 2)
            facts["limit"] = limit
            said = f"{c['grade']}{x['category']}标准为每{limits['unit']}{yuan(per)}，{_number(x['quantity'])}{limits['unit']}限额{yuan(limit)}"
            if amount > limit + 0.005:
                found.append(OVER)
                facts["over"] = round(amount - limit, 2)
                parts.append(f"{said}，超出{yuan(amount - limit)}")
            elif abs(amount - limit) < 0.005:
                parts.append(f"{said}，恰为限额，未超出")
            else:
                parts.append(f"{said}，未超出")
        standing = next((m for m in LINE_MARKS if m in found), FITS)
        sentence = "，".join(parts[:2]) + "；" + "；".join(parts[2:]) + "。" + ("符合制度。" if standing == FITS else "")
        source = f"{c['id']} 第{x['line']}行" + (f"；发票 {inv['number']}" if inv else "")
        return {"line": x["line"], "category": x["category"], "standing": standing, "found": found,
                "sentence": sentence, "source": source, "facts": facts}

    def duplicates(c) -> list:
        """Every invoice number of this claim that is claimed twice: on two lines of it, or on a line of another claim.
        A claim that was returned does not count (BXL-3)."""
        out = []
        seen = set()
        for x in c["lines"]:
            inv = x.get("invoice")
            if not inv or inv["number"] in seen:
                continue
            seen.add(inv["number"])
            here = [y["line"] for y in c["lines"] if y.get("invoice") and y["invoice"]["number"] == inv["number"]]
            other = [(o, y) for o in d().get("fn_claims", {}).values() if o["id"] != c["id"] and o["status"] != RETURNED
                     for y in o["lines"] if y.get("invoice") and y["invoice"]["number"] == inv["number"]]
            if len(here) < 2 and not other:
                continue
            said = [f"{o['id']} 第{y['line']}行（{o['status']}，提交于{cn_date(o['submitted_at'])}）" for o, y in other]
            how = "报销过" if all(o["status"] == "已报销" for o, _ in other) else "提交报销"
            sentence = (f"在本单{joined(f'第{n}行' for n in here)}重复提交" if len(here) > 1 else f"在本单第{here[0]}行报销")
            sentence += f"，同一号码也在{joined(said)}{how}" if other else ""
            out.append({"number": inv["number"], "lines": here, "elsewhere": [{"claim": o["id"], "line": y["line"]} for o, y in other],
                        "rule": rules()["BXZ-6"]["says"],
                        "sentence": f"发票号码 {inv['number']} {sentence}。{NO_ONE}"})
        return out

    def approval(c) -> dict:
        total = claim_total(c)
        bands = rules()["BXZ-7"]["levels"]
        low = 0.0
        for band in bands:
            top = band["up_to"]
            if top is None or total <= top + 0.005:
                if top is not None and abs(total - top) < 0.005:
                    said = f"报销总额{yuan(total)}，恰为{band['level']}审批的上限{yuan(top)}，由{band['level']}审批。"
                elif top is None:
                    said = f"报销总额{yuan(total)}，超过{yuan(low)}，由{band['level']}审批。"
                else:
                    said = f"报销总额{yuan(total)}，在{yuan(top)}及以下，由{band['level']}审批。"
                return {"level": band["level"], "total": total, "sentence": said}
            low = float(top)
        raise AssertionError("the last band has no upper bound")

    def whole(c: dict) -> dict:
        today = st.settings.company_today.isoformat()
        entity = entity_of(d(), c["entity_id"]) or {}
        measures = [measure_line(c, x, entity.get("name")) for x in c["lines"]]
        may_disagree = [{"line": m["line"], "records": [f"{c['id']} 第{m['line']}行", f"发票 {m['facts']['invoice_number']}"],
                         "sentence": m["sentence"] + "系统不阅读发票和报销单上的文字。"}
                        for m in measures if APART in m["found"]]
        rule_text = [{"line": m["line"], "rule": RULE_OF[m["standing"]], "says": rules()[RULE_OF[m["standing"]]]["says"]}
                     for m in measures if m["standing"] != FITS]
        dep = department_of(d(), c["department_id"]) or {}
        return {**received_only(c, DRAFTS), "added_by_the_company": {
            "day_of_the_review": cn_date(today),
            "claimant": named(d(), c["claimant"]),
            "entity": {"id": entity.get("id"), "name": entity.get("name")},
            "department": {"id": dep.get("id"), "name": dep.get("name")},
            "submitted_written_out": cn_time(c["submitted_at"]),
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
        if prefix == "BXD":
            c = d().get("fn_claims", {}).get(ident)
            return as_held(c, DRAFTS) if c else None
        if prefix == "BXZ":
            return d().get("fn_rules", {}).get(ident)
        if prefix == "BXL":
            return d().get("fn_procedures", {}).get(ident)
        if prefix == "JZP":
            return d().get("fn_vouchers", {}).get(ident)
        if prefix == "LCE":
            return employee_of(d(), ident)
        if prefix == "LCG":
            return entity_of(d(), ident)
        if prefix == "LCD":
            return department_of(d(), ident)
        return None

    # ------------------------------------------------------------ who decides, and what stands in the way

    def approver(c) -> tuple:
        """(the employee who approves this claim, or None, and the sentence that says why)."""
        level = approval(c)
        head = head_of(d(), {"部门负责人": c["department_id"], "财务部经理": FINANCE, "总经理": GENERAL_OFFICE}[level["level"]])
        claimant = employee_of(d(), c["claimant"])
        base = f"{c['id']} 的{level['sentence'].rstrip('。')}（BXZ-7）"
        if claimant["id"] == head_of(d(), GENERAL_OFFICE)["id"]:
            return None, f"{base}，而报销人{called(claimant)}为总经理。依 BXL-2，总经理本人的报销单不在本系统审批"
        if head["id"] != claimant["id"]:
            return head, f"{base}，即{called(head)}"
        above = employee_of(d(), claimant["manager_id"])
        return above, f"{base}，而{called(head)}即为报销人。依 BXL-2，由其上级{called(above)}审批"

    def registered_grade(person: dict) -> str:
        heads = {dep["head_id"] for dep in d()["rg_departments"].values()}
        return MANAGER if person["id"] in heads else STAFF

    def line_reasons(c) -> list:
        """Each line that does not meet the rules, with every check it fails, the figure and the rule."""
        out, entity = [], entity_of(d(), c["entity_id"])
        for x in c["lines"]:
            m = measure_line(c, x, entity["name"])
            facts, said = m["facts"], []
            for mark in m["found"]:
                figure = {APART: lambda: f"，相差{yuan(facts['difference'])}",
                          BUYER: lambda: f"，发票的购买方为{x['invoice']['buyer']}",
                          OUTSIDE: lambda: (f"，发票在提交日期之前{facts['days_before_submitted']}日开具"
                                            if facts["days_before_submitted"] >= 0 else "，发票的开具日期晚于提交日期"),
                          OVER: lambda: f"，限额{yuan(facts['limit'])}，超出{yuan(facts['over'])}"}.get(mark, lambda: "")()
                said.append(f"{mark}{figure}（{RULE_OF[mark]}）")
            if said:
                out.append(f"第{x['line']}行{x['category']}{yuan(x['amount'])}不符合制度：{'；'.join(said)}")
        return out

    def duplicate_reasons(c) -> list:
        return [x["sentence"].replace(NO_ONE, "").rstrip("。") + "（BXZ-6）" for x in duplicates(c)]

    def category_reasons(c, version) -> list:
        """The findings whose category is not the one claimed on the line they name. A finding that concerns no line is
        held against every line: it is a reason when no line claims that category. The version has passed
        unusable_lines."""
        claimed, out = {x["line"]: x["category"] for x in c["lines"]}, []
        for f in version.get("findings") or []:
            category = clean_choice(f.get("category") or "", CATEGORIES)
            if category in UNSURE:
                continue
            line = finding_line(f.get("line"))
            if line is None and category not in claimed.values():
                out.append(f"审核意见第{version['version']}版判断的费用类别为{category}，而没有任何一行申报为这一类别")
            elif line is not None and claimed[line] != category:
                out.append(f"第{line}行申报为{claimed[line]}，审核意见第{version['version']}版判断为{category}")
        return list(dict.fromkeys(out))

    def unusable_lines(c, version) -> list:
        """The findings of this version whose line is neither a line of the claim nor empty, one sentence for each. The
        save keeps none; a version held in the data can carry another text there."""
        out = []
        for n, f in enumerate(version.get("findings") or [], start=1):
            said = str(f.get("line"))
            said = f"为“{said[:40]}{'…' if len(said) > 40 else ''}”，"
            try:
                wrong = "" if finding_line(f.get("line")) in (None, *(x["line"] for x in c["lines"])) else (
                    f"行号{said}不是这份报销单的行号")
            except ValueError:
                wrong = f" line {said}应为这份报销单的一个行号，只写数字，例如 1；与任何一行都无关时为 null"
            if wrong:
                out.append(f"{c['id']} 的{WHAT}第{version['version']}版第{n}项发现的{wrong}")
        return out + [f"依 BXL-1，这一版不能作为依据。请重新保存{WHAT}"] if out else []

    def grade_reasons(c) -> list:
        person = employee_of(d(), c["claimant"])
        held = registered_grade(person)
        return [] if held == c["grade"] else [f"报销人{called(person)}填写的职级为{c['grade']}，登记的职级为{held}"]

    def content_reasons(c, version) -> list:
        """What keeps a claim from being approved, whoever would approve it (BXL-1)."""
        found = line_reasons(c) + duplicate_reasons(c) + (category_reasons(c, version) if version else []) + grade_reasons(c)
        if found:
            found[0] = f"{c['id']}：{found[0]}"
            found[-1] += "。依 BXL-1 不得批准"
        return found

    def approve_reasons(c, person, version, note) -> list:
        who, why = approver(c)
        reasons = content_reasons(c, version)
        if who is None or person["id"] != who["id"]:
            own = f"{called(person)}为报销人，依 BXL-2 不得审批本人的报销单" if person["id"] == c["claimant"] else ""
            reasons += [why] + ([own] if own else [f"{called(person)}不是审批人"])
        return reasons + note_reasons(c["id"], version, note, WHAT, "BXL-1")

    def returners(c) -> tuple:
        """(whether this employee may return the claim, as a function, and the sentence that says who may)."""
        head = head_of(d(), FINANCE)
        if duplicates(c):
            if head["id"] == c["claimant"]:
                head = employee_of(d(), head["manager_id"])
            return (lambda p: p["id"] == head["id"]), f"{c['id']} 有重复的发票号码，依 BXL-3 由{called(head)}退回"
        who = approver(c)[0]
        said = f"审批人{called(who)}或财务部人员" if who else "财务部人员"
        return (lambda p: p["id"] != c["claimant"] and (is_of(p, FINANCE) or (who is not None and p["id"] == who["id"])),
                f"{c['id']} 依 BXL-3 由{said}退回")

    def return_reasons(c, person, note) -> list:
        may, said = returners(c)
        reasons = []
        if person["id"] == c["claimant"]:
            reasons.append(f"{called(person)}为报销人，依 BXL-2 不得退回本人的报销单")
        elif not may(person):
            reasons.append(f"{said}，{called(person)}不得退回")
        if not note:
            reasons.append("依 BXL-3，退回应在 note 中写明理由")
        return reasons

    def decision_of(c) -> dict | None:
        held = entries(d(), "fn_decisions", c["id"])
        return held[-1] if held else None

    def voucher_of(c) -> dict | None:
        return next((v for v in d()["fn_vouchers"].values() if v["claim_id"] == c["id"]), None)

    def tax_reasons(c) -> list:
        """The invoices whose buyer's tax number is not that of the entity that bears the cost (BXL-4)."""
        want = ENTITY_TAX.get(c["entity_id"])
        return [f"第{x['line']}行所附发票 {x['invoice']['number']} 的购买方纳税人识别号为{x['invoice']['buyer_tax_no']}，"
                f"报销主体{entity_of(d(), c['entity_id'])['name']}的识别号为{want}。依 BXL-4 不得入账"
                for x in c["lines"] if x.get("invoice") and x["invoice"]["buyer_tax_no"] != want]

    def not_for_a_voucher(c) -> str:
        """Why the status of a claim keeps it out of the vouchers, or nothing when it can be booked."""
        held = voucher_of(c)
        if held:
            return f"{c['id']} 已于{cn_date(held['posted_on'])}填制记账凭证 {held['id']}。依 BXL-4，每份报销单以一次为限"
        if c["status"] == SETTLED:
            return f"{c['id']} 的状态为{SETTLED}，本系统中没有它的记账凭证：它的结清不在本系统凭证的范围之内。依 BXL-4，只有已批准的报销单可以入账"
        if c["status"] != APPROVED:
            return f"{c['id']} 的状态为{c['status']}。依 BXL-4，只有已批准的报销单可以入账"
        return ""

    def voucher_lines(c) -> list:
        """The two sides of the voucher: the invoice totals by account and detail, then the claimant's credit."""
        account, sums = ACCOUNT_OF.get(c["department_id"], RUNNING), {}
        for x in c["lines"]:
            detail = DETAIL_OF.get(x["category"], x["category"])
            sums[detail] = sums.get(detail, Decimal(0)) + _cents(x["invoice"]["total"])
        out = [{"side": "借", "account": account, "detail": detail, "amount": float(v)} for detail, v in sums.items()]
        return out + [{"side": "贷", "account": OWED, "detail": employee_of(d(), c["claimant"])["name"],
                       "amount": float(sum(sums.values()))}]

    def side_total(vouchers, side: str) -> float:
        return float(sum((_cents(e["amount"]) for v in vouchers for e in v["entries"] if e["side"] == side), Decimal(0)))

    def progress(c) -> dict:
        """Who decides and why, what was decided, and what stands in the way. Nothing here changes the data."""
        who, why = approver(c)
        versions, decision, voucher = c.get(DRAFTS_FIELD, []), decision_of(c), voucher_of(c)
        last = versions[-1] if versions else None
        waiting = c["status"] == WAITING
        in_the_way, note = [], []
        if waiting:
            note = note_reasons(c["id"], last, "", WHAT, "BXL-1") if last else []
            unusable = unusable_lines(c, last) if last else []
            in_the_way = content_reasons(c, None if unusable else last) + unusable
            if last is None:
                in_the_way.append(f"{c['id']} 上还没有保存{WHAT}")
            elif last.get("findings") is None:
                in_the_way.append(f"{c['id']} 的{WHAT}第{last['version']}版没有附文字阅读者的发现")
        booking = []
        if voucher is None:
            booking = [r for r in [not_for_a_voucher(c)] if r] + ([] if c["status"] in (SETTLED, RETURNED) else tax_reasons(c))
        links = d()["fn_corrections"]
        said = {WAITING: f"{why}。状态为{WAITING}。",
                APPROVED: f"{c['id']} 已批准，待财务部人员填制记账凭证。",
                RETURNED: f"{c['id']} 已退回，补正后作为新的报销单提交。",
                SETTLED: (f"{c['id']} 已报销，记账凭证为 {voucher['id']}。" if voucher else
                          f"{c['id']} 已报销，它的结清不在本系统凭证的范围之内，因此没有记账凭证。")}[c["status"]]
        return {
            "claim_id": c["id"], "status": c["status"], "claimant": named(d(), c["claimant"]),
            "claim_total": claim_total(c), "approval_level": approval(c)["level"],
            "approver": {"id": who["id"], "name": who["name"], "title": who["title"]} if who else None,
            "why_this_approver": why + "。",
            "who_may_return": returners(c)[1] + "。" if waiting else "",
            "grade_on_the_claim": c["grade"], "grade_registered": registered_grade(employee_of(d(), c["claimant"])),
            "reviews_saved": len(versions), "latest_review_version": last["version"] if last else None,
            "stands_in_the_way_of_approval": [r + "。" for r in in_the_way],
            "note_needed": note[0] + "。" if note else "",
            "decision": decision, "voucher": voucher,
            "stands_in_the_way_of_booking": [r + "。" for r in booking],
            "corrects": (links.get(c["id"]) or {}).get("corrects"),
            "corrected_by": [k for k, v in links.items() if v["corrects"] == c["id"]],
            "sentence": said,
        }

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/expense-rules", "get_expense_rules", "读取公司报销制度 BXZ-1 至 BXZ-7",
         "读取审核报销单所依据的公司报销制度：BXZ-1 至 BXZ-7，每一条给出编号、名称和原文；BXZ-4 给出报销期限的天数，"
         "BXZ-5 给出各费用类别按职级的每单位标准（交通费不设限额），BXZ-7 给出按报销总额划分的审批层级（区间两端都计入）。"
         "只读，不衡量任何报销单：报销单的衡量由审核读取完成。")
    def get_expense_rules():
        items = list(rules().values())
        return listing(items, sentence=f"公司报销制度共{len(items)}条，为 {items[0]['id']} 至 {items[-1]['id']}。")

    @reg(app, "get", "/claims", "list_expense_claims", "列出报销单",
         "列出财务系统中的报销单，按提交的原样给出：编号、报销主体、报销人、部门、职级、提交时间、状态（待审核、已批准、已退回或已报销）、"
         "报销事由、每行明细和所附发票，以及附言。可按报销人和状态筛选。不衡量任何明细，也不显示已保存的审核意见"
         "（drafts_on_file 只给出数量）。没有符合条件的报销单时返回空列表和一句说明。只读。")
    def list_expense_claims(claimant: str | None = Query(None, description="只列出这名员工的报销单，例如 LCE-1102。"),
                            status: str | None = Query(None, description="只列出这一状态的报销单：待审核、已批准、已退回或已报销。")):
        who, s = (claimant or "").strip().upper(), (status or "").strip()
        items = [received_only(c, DRAFTS) for c in d().get("fn_claims", {}).values()
                 if (not who or c["claimant"] == who) and (not s or c["status"] == s)]
        return listing(items, sentence=f"找到{len(items)}份报销单。" if items else "财务系统中没有符合条件的报销单。")

    @reg(app, "get", "/claims/{claim_id}", "get_expense_claim", "读取一份报销单（提交的原样）",
         "按提交的原样读取一份报销单：编号、报销主体、报销人、部门、报销人填写的职级、提交时间、状态、币种、报销事由；"
         "lines 中每一行的行号、费用类别、数量和单位、报销金额，以及所附发票（号码、开具日期、销售方及纳税人识别号、"
         "购买方及纳税人识别号、项目名称、价税合计和备注，没有发票时为 null）；notes 中报销人的附言。这里不衡量任何明细："
         "审核读取才按制度衡量。已保存的审核意见不在此读取中，drafts_on_file 只给出数量。系统中没有的编号返回 404，并写明该编号。")
    def get_expense_claim(claim_id: str = cid_p):
        return received_only(claim_or_404(claim_id), DRAFTS)

    @reg(app, "get", "/claims/{claim_id}/review", "get_expense_claim_review", "读取一份报销单及其按报销制度衡量的结果",
         "一次读取一份报销单的全部内容，并按公司报销制度衡量每一行。先是提交的原样，然后在 added_by_the_company 之下给出："
         "审核日期；报销人；报销主体；部门；提交时间；报销总额；categories，即费用类别的列表；line_measures，即每行明细一项，"
         "含标记（缺少发票、金额不一致、购买方不符、不在报销期限内、超出限额或符合制度，取第一个适用的）、一句写明每项核对的"
         "说明、出处和数字；duplicate_invoices，即本单中与本单其他行或其他报销单（已退回的除外）相同的每个发票号码及一句说明（控制点，不指向"
         "任何人）；records_that_may_disagree，即仅凭数字就能看出两处记录可能不一致之处（报销金额与发票价税合计不同），含行号、"
         "两处记录和一句说明；approval，即报销总额所需的审批层级；rule_text，即每个不符合制度的行所依据的制度原文。数字恰在"
         "限额或区间端点时，说明写明落在哪一边。系统不阅读任何人写的文字：报销事由、发票的项目名称和备注、附言都按提交的原样"
         "给出。此读取不批准、不退回、不支付任何内容。系统中没有的编号返回 404，并写明该编号。")
    def get_expense_claim_review(claim_id: str = cid_p):
        return whole(claim_or_404(claim_id))

    @reg(app, "get", "/records/read", "read_finance_records", "按编号读取财务相关记录的原样",
         "按编号一次读取至多 40 条记录，每条按系统保存的原样给出，不做任何衡量，也不含已保存的草稿：报销单（BXD-）、"
         "报销制度条目（BXZ-）、报销办理流程条目（BXL-）、记账凭证（JZP-）、员工（LCE-）、法人主体（LCG-）和部门（LCD-）。每一项给出编号、记录类别和记录本身。"
         "系统中没有的编号列在 not_held 之下，其余编号照常读取。只读。")
    def read_finance_records(ids: str = Query(..., min_length=1, description=(
            "要读取的编号，用逗号或空格分隔，例如 BXD-5101, LCE-1102, BXZ-5。"))):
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

    @reg(app, "get", "/claims/{claim_id}/reviews", "list_expense_claim_reviews", "列出一份报销单已保存的审核意见",
         "读取一份报销单上已保存的全部审核意见，按保存先后排列，每份给出版本号、起草人、保存时间、各行（明细、记录所示、出处、"
         "标记、制度规定）、提议、摘要，以及保存时附带的文字阅读者的发现（line 为所涉的行号，"
         "与任何一行都无关时为 null）。审核意见是给财务专员的草稿，不是决定。"
         "没有保存时返回空列表和一句说明。系统中没有的编号返回 404，并写明该编号。")
    def list_expense_claim_reviews(claim_id: str = cid_p):
        c = claim_or_404(claim_id)
        items = c.get(DRAFTS_FIELD, [])
        return listing(items, claim_id=c["id"], sentence=(
            f"{c['id']} 上已保存{len(items)}份审核意见。" if items else f"{c['id']} 上还没有保存审核意见。"))

    @reg(app, "post", "/claims/{claim_id}/reviews", "save_expense_claim_review", "保存一份报销审核意见给财务专员（草稿）",
         "保存一份报销单的审核意见：每行明细一行，每个重复的发票号码一行，最后是审批层级一行，每行写明明细、记录所示、出处、"
         "标记（" + "、".join(MARKS) + "）和制度规定；然后是提议（" + "；".join(PROPOSALS) + "），可选的摘要，以及可选的"
         "文字阅读者的发现，每项写明记录、照抄的原文、标记（" + "、".join(FINDING_MARKS) + "）、说明、行号和费用类别；"
         "行号 line 为一个整数，与任何一行都无关时为 null。这是草稿："
         "连同起草人、时间和版本号一起保存，较早的版本保留。它不改变任何其他内容：不批准，不退回，不支付，报销单保持原样。"
         + BODY_CAUSES + "，标记或提议不在上述用语之内、必填字段为空白、发现的 line 既不是行号也不是空值、或一行也没有发送时，返回 422，"
         "不保存任何内容。发现的 line 不是这份报销单的行号时返回 409，不保存任何内容。系统中没有的编号返回 404，不保存任何内容。")
    def save_expense_claim_review(body: Review, claim_id: str = cid_p):
        c = claim_or_404(claim_id)
        numbers = [x["line"] for x in c["lines"]]
        absent = [f"第{n}行" for n in sorted({x.line for x in body.findings or [] if x.line is not None} - set(numbers))]
        refuse_if([f"{c['id']} 没有{joined(absent)}，明细共{len(numbers)}行"] if absent else [], NOTHING_SAVED)
        payload = {"claim_id": c["id"], "rows": [x.model_dump() for x in body.rows], "proposal": body.proposal,
                   "summary": body.summary}
        if body.findings is not None:
            payload["findings"] = [x.model_dump() for x in body.findings]
        v = st.add_draft(c, DRAFTS_FIELD, payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "claim_id": c["id"], "draft": v,
                "message": f"第{v['version']}版审核意见已作为草稿保存在 {c['id']} 上。报销单本身保持原样。"}

    @reg(app, "get", "/procedures", "get_expense_procedures", "读取报销办理流程 BXL-1 至 BXL-4",
         "读取报销单从审核到入账的办理流程：BXL-1 审批、BXL-2 回避、BXL-3 退回和 BXL-4 入账，每一条给出编号、名称和原文。"
         "批准、退回和填制记账凭证都依据这些条目，不符合的一律拒绝。费用标准、报销期限和审批层级在报销制度 BXZ-1 至 BXZ-7 中，"
         "由报销制度读取给出。只读，不衡量任何报销单。")
    def get_expense_procedures():
        items = list(d()["fn_procedures"].values())
        return listing(items, sentence=f"报销办理流程共{len(items)}条，为 {items[0]['id']} 至 {items[-1]['id']}。")

    @reg(app, "get", "/claims/{claim_id}/progress", "get_expense_claim_progress", "读取一份报销单的办理进度",
         "读取一份报销单办理到哪一步：status，即状态；approver 和 why_this_approver，即应由谁审批及原因；who_may_return，即待审核时"
         "由谁退回；报销单所填职级和登记的职级；已保存的审核意见份数和最新版本号；stands_in_the_way_of_approval，即待审核时不能"
         "批准的每一项原因，按最新一版审核意见和重新衡量的结果给出，"
         "该版某项发现的 line 不能使用时，也在此写明；note_needed，即审批人是否应写明处理理由；decision，即已作出的"
         "决定，含决定人、日期、所依据的版本和理由；voucher，即记账凭证；stands_in_the_way_of_booking，即不能入账的原因；"
         "corrects 和 corrected_by，即本单所补正的报销单和补正本单的报销单。没有的项目为 null 或空列表。只读，不作出任何决定。"
         "系统中没有的编号返回 404，并写明该编号。")
    def get_expense_claim_progress(claim_id: str = cid_p):
        return progress(claim_or_404(claim_id))

    @reg(app, "get", "/vouchers", "list_expense_vouchers", "列出报销单的记账凭证",
         "列出财务部为已批准的报销单填制的记账凭证，按填制先后排列：凭证编号（JZP-）、报销单编号、报销主体、填制人、填制日期、"
         "每一笔分录的借贷方向、会计科目、明细和金额，以及借方合计和贷方合计。可按报销单编号筛选。debit_total 和 credit_total "
         "给出所列凭证的借方总额和贷方总额，两者应当相等。没有符合条件的凭证时返回空列表和一句说明。只读，不付款。")
    def list_expense_vouchers(claim_id: str | None = Query(None, description="只列出这份报销单的记账凭证，例如 BXD-5101。")):
        key = (claim_id or "").strip().upper()
        items = [v for v in d()["fn_vouchers"].values() if not key or v["claim_id"] == key]
        debit, credit = side_total(items, "借"), side_total(items, "贷")
        return listing(items, debit_total=debit, credit_total=credit, sentence=(
            f"找到{len(items)}张记账凭证，借方合计{yuan(debit)}，贷方合计{yuan(credit)}。" if items
            else "财务系统中没有符合条件的记账凭证。"))

    @reg(app, "post", "/claims/{claim_id}/decision", "decide_expense_claim", "批准或退回一份报销单（变更）",
         "以一名员工的名义对一份待审核的报销单作出一次决定：批准或退回。状态相应变为已批准或已退回，决定人、日期、所依据的审核意见"
         "版本和理由一并保存，用办理进度读取。系统重新衡量报销单，不采信审核意见中的标记。它不付款，不修改明细，不通知任何人。"
         "以下情形返回 409，未变更任何内容，并写明每一项原因：报销单不是待审核；还没有保存审核意见，所依据的不是最新一版，或该版没有附文字阅读者的"
         "发现，或该版某项发现的 line 既不是报销单的行号，也不是 null、空白或“无”（须重新保存审核意见）；"
         "批准时，有一行不符合制度、有重复的发票号码、审核意见判断的类别与申报不同、所填职级与登记不一致，或决定人不是 BXZ-7 和 "
         "BXL-2 所定的审批人；退回时，决定人不是审批人或财务部人员，有重复发票号码而不是财务部经理（BXL-3），或决定人即为报销人；"
         "退回没有写明理由，或审核意见有需关注的发现或文中指令而没有写明处理理由。报销单或员工编号不存在时返回 404，未变更任何内容。"
         + BODY_CAUSES + "，" + PERSON_CAUSES + "，" + VERSION_CAUSES + "，或决定不在上述用语之内时返回 422。")
    def decide_expense_claim(body: Decision, claim_id: str = cid_p):
        with st.lock:
            c = claim_to_change(claim_id)
            person = staff_or_404(d(), body.decided_by)
            if c["status"] != WAITING:
                made = decision_of(c)
                raise refusal(f"{c['id']} 的状态为{c['status']}" + (
                    f"，已由{named(d(), made['decided_by'])}于{cn_date(made['decided_on'])}{made['outcome']}" if made else "")
                    + "。依 BXL-1，只对待审核的报销单作出决定")
            version = latest_or_409(c["id"], c.get(DRAFTS_FIELD, []), body.review_version, WHAT, rule="BXL-1")
            refuse_if(unusable_lines(c, version))
            approving = body.outcome == APPROVE
            refuse_if(approve_reasons(c, person, version, body.note) if approving else return_reasons(c, person, body.note))
            entry = keep(d(), "fn_decisions", c["id"], {
                "claim_id": c["id"], "outcome": body.outcome, **done_by(st, "decided", person),
                "review_version": version["version"], "claim_total": claim_total(c), "level": approval(c)["level"],
                "note": body.note})
            c["status"] = APPROVED if approving else RETURNED
            after = "尚未入账，也未付款" if approving else "报销单的内容保持原样，补正后作为新的报销单提交"
            return applied(st, f"{c['id']}（{yuan(claim_total(c))}）已由{called(person)}{body.outcome}，状态为{c['status']}。{after}。",
                           claim_id=c["id"], status=c["status"], decision=entry)

    @reg(app, "post", "/claims/{claim_id}/voucher", "post_expense_voucher", "为已批准的报销单填制记账凭证（变更）",
         "以一名财务部员工的名义为一份已批准的报销单填制一张记账凭证，状态变为已报销。借方按部门记入销售费用、制造费用或管理费用，"
         "住宿费和交通费合并记入差旅费明细，其他类别各记一笔；贷方记入其他应付款，明细为报销人；借贷相等，按发票的价税合计入账，"
         "不拆分税额（BXL-4）。日期为公司日期。它不付款。以下情形返回 409，未变更任何内容：报销单不是已批准；已经填制过凭证；填制人"
         "不是财务部人员，或即为报销人或审批人；有发票的购买方纳税人识别号不是报销主体的识别号。报销单或员工编号不存在时返回 404，"
         "未变更任何内容。"
         + BODY_CAUSES + "，" + PERSON_CAUSES + "时返回 422。")
    def post_expense_voucher(body: Posting, claim_id: str = cid_p):
        with st.lock:
            c = claim_to_change(claim_id)
            person = staff_or_404(d(), body.posted_by)
            refuse_if([r for r in [not_for_a_voucher(c)] if r])
            reasons = []
            if not is_of(person, FINANCE):
                reasons.append(f"{called(person)}不是财务部人员，依 BXL-4 不得填制记账凭证")
            if person["id"] == c["claimant"]:
                reasons.append(f"{called(person)}为 {c['id']} 的报销人，依 BXL-4 不得填制记账凭证")
            if person["id"] == decision_of(c)["decided_by"]:
                reasons.append(f"{called(person)}为 {c['id']} 的审批人，依 BXL-4 不得填制记账凭证")
            refuse_if(reasons + tax_reasons(c))
            lines = voucher_lines(c)
            held = d()["fn_vouchers"]
            ident = st.next_free("expense_voucher", FIRST_VOUCHER, held, lambda k: f"JZP-{k}")
            entity = entity_of(d(), c["entity_id"])
            voucher = {"id": ident, "claim_id": c["id"], "entity_id": entity["id"], "entity": entity["name"],
                       **done_by(st, "posted", person), "currency": c["currency"], "entries": lines}
            voucher.update(debit_total=side_total([voucher], "借"), credit_total=side_total([voucher], "贷"))
            held[ident] = voucher
            c["status"] = SETTLED
            return applied(st, f"{c['id']} 已由{called(person)}填制记账凭证 {ident}，借方合计{yuan(voucher['debit_total'])}，"
                               f"贷方合计{yuan(voucher['credit_total'])}，状态为{SETTLED}。未付款。",
                           claim_id=c["id"], status=c["status"], voucher=voucher)

    return app

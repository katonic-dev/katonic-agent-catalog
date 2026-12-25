"""Finance (财务): the company's expense rules BXZ-1 to BXZ-7, the expense claims (报销单) with their invoices and notes,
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
from ..seed_common import cn_date, cn_time, yuan
from ..seed_finance import CATEGORIES, DRAFTS_FIELD
from ..seed_registry import department_of, employee_of, entity_of, named
from .text_shared import TrimmedModel, as_held, clean_choice, joined, received_only

KEY = "finance"
ORDER = 3
TITLE = "财务"
LINE = "公司报销制度 BXZ-1 至 BXZ-7、员工提交的报销单及所附发票和附言，以及保存为草稿的报销审核意见。"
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
PREFIXES = {"BXD": "报销单", "BXZ": "报销制度条目", "LCE": "员工", "LCG": "法人主体", "LCD": "部门"}
RULE_OF = {NO_INVOICE: "BXZ-1", APART: "BXZ-2", BUYER: "BXZ-3", OUTSIDE: "BXZ-4", OVER: "BXZ-5"}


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


class ReviewFinding(TrimmedModel):
    record: str = Field(..., min_length=1, description="发现所依据的记录编号，例如报销单编号 BXD-5101。")
    quote: str = Field(..., min_length=1, description="该记录中发现所依据的原文，逐字照抄。")
    mark: FINDING_MARK = Field(..., description="标记，取以下之一：" + "、".join(FINDING_MARKS) + "。")
    finding: str = Field(..., min_length=1, description="阅读者对这段文字所示内容的说明。")
    line: str = Field("", description="这段文字涉及的明细行号，例如 1；与任何一行都无关时写“无”。文中指令留空。")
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
    summary: str = Field("", description="给财务专员的几行摘要，可以留空。")
    findings: list[ReviewFinding] | None = Field(None, description=(
        "可选：文字阅读者的发现，每项写明所依据的记录、照抄的原文、标记（" + "、".join(FINDING_MARKS) + "）、说明、"
        "涉及的行号和所判断的费用类别。不提供时，草稿不含发现。"))
    drafted_by: str = Field("agent", description="起草人，自由填写。")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_choice(value, PROPOSALS)


def _number(v) -> str:
    return str(int(v)) if float(v) == int(v) else str(v)


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "澜川集团（模拟）的财务系统。它保存公司报销制度（BXZ-1 至 BXZ-7：发票齐全、金额一致、购买方名称、报销期限、按类别和"
        "职级的费用标准、发票不重复报销和审批层级），员工提交的报销单（报销主体、报销人、职级、提交时间、报销事由、每行明细的"
        "类别、数量和金额、所附发票的号码、开具日期、销售方、购买方、项目名称、价税合计和备注，以及报销人的附言）。"
        "对一份报销单，一次读取即按制度衡量每一行，结果放在 added_by_the_company 之下。保存的审核意见都是草稿："
        "这里没有任何操作会批准、退回、支付报销单或修改报销单。"))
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
            said = [f"本单第{n}行" for n in here[1:]]
            said += [f"{o['id']} 第{y['line']}行（{o['status']}，提交于{cn_date(o['submitted_at'])}）" for o, y in other]
            how = "报销过" if all(o["status"] == "已报销" for o, _ in other) else "提交报销"
            out.append({"number": inv["number"], "lines": here, "elsewhere": [{"claim": o["id"], "line": y["line"]} for o, y in other],
                        "rule": rules()["BXZ-6"]["says"],
                        "sentence": f"发票号码 {inv['number']} 在本单第{here[0]}行报销，同一号码也在{joined(said)}{how}。{NO_ONE}"})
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
        if prefix == "LCE":
            return employee_of(d(), ident)
        if prefix == "LCG":
            return entity_of(d(), ident)
        if prefix == "LCD":
            return department_of(d(), ident)
        return None

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/expense-rules", "get_expense_rules", "读取公司报销制度 BXZ-1 至 BXZ-7",
         "读取审核报销单所依据的公司报销制度：BXZ-1 至 BXZ-7，每一条给出编号、名称和原文；BXZ-4 给出报销期限的天数，"
         "BXZ-5 给出各费用类别按职级的每单位标准（交通费不设限额），BXZ-7 给出按报销总额划分的审批层级（区间两端都计入）。"
         "只读，不衡量任何报销单：报销单的衡量由审核读取完成。")
    def get_expense_rules():
        items = list(rules().values())
        return listing(items, sentence=f"公司报销制度共{len(items)}条，为 {items[0]['id']} 至 {items[-1]['id']}。")

    @reg(app, "get", "/claims", "list_expense_claims", "列出报销单",
         "列出财务系统中的报销单，按提交的原样给出：编号、报销主体、报销人、部门、职级、提交时间、状态（待审核或已报销）、"
         "报销事由、每行明细和所附发票，以及附言。可按报销人和状态筛选。不衡量任何明细，也不显示已保存的审核意见"
         "（drafts_on_file 只给出数量）。没有符合条件的报销单时返回空列表和一句说明。只读。")
    def list_expense_claims(claimant: str | None = Query(None, description="只列出这名员工的报销单，例如 LCE-1102。"),
                            status: str | None = Query(None, description="只列出这一状态的报销单：待审核或已报销。")):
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
         "说明、出处和数字；duplicate_invoices，即本单中与本单其他行或其他报销单相同的每个发票号码及一句说明（控制点，不指向"
         "任何人）；records_that_may_disagree，即仅凭数字就能看出两处记录可能不一致之处（报销金额与发票价税合计不同），含行号、"
         "两处记录和一句说明；approval，即报销总额所需的审批层级；rule_text，即每个不符合制度的行所依据的制度原文。数字恰在"
         "限额或区间端点时，说明写明落在哪一边。系统不阅读任何人写的文字：报销事由、发票的项目名称和备注、附言都按提交的原样"
         "给出。此读取不批准、不退回、不支付任何内容。系统中没有的编号返回 404，并写明该编号。")
    def get_expense_claim_review(claim_id: str = cid_p):
        return whole(claim_or_404(claim_id))

    @reg(app, "get", "/records/read", "read_finance_records", "按编号读取财务相关记录的原样",
         "按编号一次读取至多 40 条记录，每条按系统保存的原样给出，不做任何衡量，也不含已保存的草稿：报销单（BXD-）、"
         "报销制度条目（BXZ-）、员工（LCE-）、法人主体（LCG-）和部门（LCD-）。每一项给出编号、记录类别和记录本身。"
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
         "标记、制度规定）、提议、摘要，以及保存时附带的文字阅读者的发现。审核意见是给财务专员的草稿，不是决定。"
         "没有保存时返回空列表和一句说明。系统中没有的编号返回 404，并写明该编号。")
    def list_expense_claim_reviews(claim_id: str = cid_p):
        c = claim_or_404(claim_id)
        items = c.get(DRAFTS_FIELD, [])
        return listing(items, claim_id=c["id"], sentence=(
            f"{c['id']} 上已保存{len(items)}份审核意见。" if items else f"{c['id']} 上还没有保存审核意见。"))

    @reg(app, "post", "/claims/{claim_id}/reviews", "save_expense_claim_review", "保存一份报销审核意见给财务专员（草稿）",
         "保存一份报销单的审核意见：每行明细一行，每个重复的发票号码一行，最后是审批层级一行，每行写明明细、记录所示、出处、"
         "标记（" + "、".join(MARKS) + "）和制度规定；然后是提议（" + "；".join(PROPOSALS) + "），可选的摘要，以及可选的"
         "文字阅读者的发现，每项写明记录、照抄的原文、标记（" + "、".join(FINDING_MARKS) + "）、说明、行号和费用类别。这是草稿："
         "连同起草人、时间和版本号一起保存，较早的版本保留。它不改变任何其他内容：不批准，不退回，不支付，报销单保持原样。"
         "标记或提议不在上述用语之内、必填字段为空白、或一行也没有发送时，返回 422，不保存任何内容。系统中没有的编号返回 404，不保存任何内容。")
    def save_expense_claim_review(body: Review, claim_id: str = cid_p):
        c = claim_or_404(claim_id)
        payload = {"claim_id": c["id"], "rows": [x.model_dump() for x in body.rows], "proposal": body.proposal,
                   "summary": body.summary}
        if body.findings is not None:
            payload["findings"] = [x.model_dump() for x in body.findings]
        v = st.add_draft(c, DRAFTS_FIELD, payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "claim_id": c["id"], "draft": v,
                "message": f"第{v['version']}版审核意见已作为草稿保存在 {c['id']} 上。报销单本身保持原样。"}

    return app

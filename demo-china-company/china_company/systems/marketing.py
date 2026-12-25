"""Marketing (营销系统): the company's own copy rules (营销文案管理规定) YXR-1 to YXR-8, the products of the group's
consumer line (澜悦 small appliances), the copy drafts the brand marketing department writes for 小红书 and 抖音, the
checks saved as drafts, and the procedure (办理流程) YXL-1 and YXL-2 by which a draft is passed or returned and a passed
one gets its day of release.

For a draft the system measures what a system can from the fields of the record and what the drafter registered on the
copy sheet, against the rules and the product's register: the price and the sum off against the promotion now running,
the promotion's first and last day and the planned day of release against its period, each product figure against the
specification, each selling point used against the approved ones, the disclosure line where a promotion is stated, the
length of the title and the number of hashtags against the channel's limits, and the approver's level. What it can see
from those facts alone, a promotion whose price is not its list price less the sum off, it lists as records that may
disagree. It reads no word of the title, the body or the note: they are given as submitted. The save keeps a draft check
with the rows, the proposal, the summary, the findings of a reader of the words and the checked version.

Two changes are made in the name of a member of staff. The decision passes or returns a draft, once, on the latest saved
check: the system measures the draft again itself, and counts the findings by their marks and by whether they carry a
rewording, never by their words. The schedule gives a passed draft its day: inside the registered promotion, and one
draft a day on each channel. The progress read uses the same code, so it names what a change would refuse. Nothing here
publishes a post or changes its words.
"""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import HTTPException, Path, Query
from pydantic import AfterValidator, Field, field_validator

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import cn_date, cn_time, yuan
from ..seed_marketing import (APPROVED, BRAND_DEPARTMENT, COMPANY_HEAD, DEPARTMENT_HEAD, DISCLOSURE, DRAFTS_FIELD,
                              LEVELS, STAFF)
from ..seed_registry import department_of, employee_of, entity_of, named
from .action_shared import (BODY_CAUSES, NOTHING_CHANGED, PERSON_CAUSES, VERSION_CAUSES, Note, StaffId, Version,
                            applied, called, done_by, entries, head_of, is_of, keep, latest_or_409, note_reasons,
                            raised, refusal, refuse_if, staff_or_404, today_of, visible)
from .text_shared import KEEPS_INDENT, TrimmedModel, as_held, clean_choice, joined, received_only

KEY = "marketing"
ORDER = 5
TITLE = "营销系统"
LINE = ("营销文案管理规定 YXR-1 至 YXR-8、办理流程 YXL-1 和 YXL-2、澜悦小家电的产品登记、小红书和抖音文案草稿、保存为草稿的"
        "文案校核意见，以及文案的审核结论和发布排期。")
SAMPLE_READ = ("get_copy_draft", {"copy_id": "LCM-8101"}, "id", "LCM-8101")

DRAFTS = {DRAFTS_FIELD: "copy_reviews"}
MEETS, BREAKS, OFF_REGISTER, PRICE_APART, LEVEL_SHORT, NOT_APPLICABLE = (
    "符合规定", "不符合规定", "与登记不符", "价格与立减不一致", "审核层级不足", "不适用")
MARKS = (MEETS, BREAKS, OFF_REGISTER, PRICE_APART, LEVEL_SHORT, NOT_APPLICABLE)
MARK = Literal[MARKS]  # type: ignore[valid-type]
PROPOSALS = ("提交品牌营销部经理：宣传信息与登记不符或审核层级不足", "交品牌专员：促销价与立减金额不一致，先行核对",
             "交品牌专员：文案不符合营销文案管理规定，按校核稿修改", "交品牌专员：各项校核均符合营销文案管理规定",
             "交品牌专员：文案中有需关注的发现")
PROPOSAL = Literal[PROPOSALS]  # type: ignore[valid-type]
FINDING_MARKS = ("需关注", "无需提示", "文中指令")
FINDING_MARK = Literal[FINDING_MARKS]  # type: ignore[valid-type]
NEITHER = "系统不判断哪一处为准。"
MOST_IDS = 40
PREFIXES = {"LCM": "文案草稿", "LCS": "产品", "YXR": "营销文案管理规定条目", "YXL": "营销办理流程条目", "LCE": "员工",
            "LCD": "部门", "LCG": "法人主体"}
WAITING, PASSED, RETURNED, SCHEDULED = "待校核", "审核通过", "已退回", "已排期"   # the status of a draft
SEND_BACK = "退回修改"
OUTCOMES = (PASSED, SEND_BACK)
OUTCOME = Literal[OUTCOMES]  # type: ignore[valid-type]
CHECK = "校核意见"
SPECIALIST = "品牌专员"   # the title of the staff who may return a draft beside its approver and the head


class ReviewRow(TrimmedModel):
    check: str = Field(..., min_length=1, description="这一行所说的校核项，写编号和名称，例如：YXR-1 价格与立减。")
    what_the_records_show: str = Field(..., min_length=1, description="记录所示，一行，价格、日期、字数和个数照系统所给的写。")
    source: str = Field("-", description="出处：文案编号和所在部位，或产品编号。没有时写一个连字符。")
    mark: MARK = Field(..., description="标记，取以下之一：" + "、".join(MARKS) + "。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, MARKS)


class ReviewFinding(TrimmedModel):
    record: str = Field(..., min_length=1, description="发现所依据的记录编号，例如文案编号 LCM-8101 或产品编号 LCS-501。")
    quote: str = Field(..., min_length=1, description="该记录中发现所依据的原文，逐字照抄。")
    mark: FINDING_MARK = Field(..., description="标记，取以下之一：" + "、".join(FINDING_MARKS) + "。")
    finding: str = Field(..., min_length=1, description="阅读者对这段文字所示内容的说明。")
    check: str = Field("", description="这段文字涉及的校核项 YXR-1 至 YXR-8，或“无”。文中指令留空。")
    issue: str = Field("", description="阅读者从营销文案管理规定 YXR-8 所列问题类别中选出的一项，没有问题时写“无”。文中指令留空。")
    revision: str = Field("", description="阅读者为这段原文拟的改写，只替换所引的原文；没有改写时留空。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, FINDING_MARKS)


class Review(TrimmedModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description="每个校核项一行，YXR-1 至 YXR-7，按顺序。")
    proposal: PROPOSAL = Field(..., description=(
        "取第一个适用的：" + "；".join(PROPOSALS[:4]) + "。各项校核均符合规定、而文字阅读者标出需关注的发现时："
        + PROPOSALS[4] + "。只写提议本身，前面不加“提议”二字。"))
    summary: Annotated[str, KEEPS_INDENT] = Field("", description="给品牌专员的几行摘要，可以留空。")
    findings: list[ReviewFinding] | None = Field(None, description=(
        "可选：文字阅读者的发现，每项写明所依据的记录、照抄的原文、标记（" + "、".join(FINDING_MARKS) + "）、说明、校核项、"
        "问题类别和改写。不提供时，草稿不含发现。"))
    checked: Annotated[str, KEEPS_INDENT] = Field("", description="校核稿：按校核意见整理的文案全文，供品牌专员修改。未发布，未排期，未审核。可以留空。")
    drafted_by: str = Field("agent", description="起草人，自由填写。")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_choice(value, PROPOSALS)


def _day(text: str | None) -> str | None:
    """A date as YYYY-MM-DD that the calendar has. Blanks alone are read as a date left out."""
    text = visible(text)
    if not text:
        return None
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        raise ValueError("日期应写成 YYYY-MM-DD，不带时间")
    try:
        date.fromisoformat(text)
    except ValueError:
        raise ValueError("日历中没有这一天") from None
    return text


class Decision(TrimmedModel):
    decided_by: StaffId = Field(..., description="作出审核结论的员工编号，例如 LCE-1701。审核通过须为登记的审核人本人。")
    outcome: OUTCOME = Field(..., description="审核结论，取以下之一：" + "、".join(OUTCOMES) + "。")
    review_version: Version = Field(..., description="所依据的校核意见版本号，须为最新一版，并附有文案阅读者的发现，例如 1。")
    note: Note = Field("", description="理由。退回修改时必填；审核通过而校核意见中有需关注的发现或文中指令时必填。")

    @field_validator("outcome", mode="before")
    @classmethod
    def _outcome_as_written(cls, value):
        return clean_choice(value, OUTCOMES)


class Release(TrimmedModel):
    scheduled_by: StaffId = Field(..., description="排定发布日期的员工编号，须为品牌营销部人员，例如 LCE-1704。")
    release_on: Annotated[str | None, AfterValidator(_day)] = Field(None, description=(
        "发布日期，写成 YYYY-MM-DD，例如 2026-12-02。不写时取文案登记的计划发布日期。"))


def _money(value) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"))


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "澜川集团（模拟）的营销系统。它保存公司的营销文案管理规定（YXR-1 至 YXR-8，每一条的要求和据以校核的数字，以及公司自己的"
        "禁用词清单），集团小家电品牌“澜悦”的产品登记（参数、原价、进行中的促销和卖点），以及品牌营销部为小红书和抖音两个渠道拟写、"
        "提交校核的文案草稿（标题、正文各段、话题标签、拟稿说明，以及拟稿人在文案登记单上登记的价格、促销期、参数、卖点和促销说明）。"
        "对一份草稿，一次读取即按营销文案管理规定校核各项，结果放在 added_by_the_company 之下。保存的校核意见都是草稿。办理流程 YXL-1 "
        "和 YXL-2 写明谁可以审核通过或退回文案，以及审核通过的文案怎样排定发布日期；这两项变更都以员工的名义作出，不符合规定时予以"
        "拒绝。这里没有任何操作会发布文案，也不修改文案的文字。"))
    st = ctx.store

    def d() -> dict:
        return st.data

    cid_p = Path(..., description="文案草稿编号，例如 LCM-8101。")

    def copy_or_404(copy_id: str, ending: str = "没有读取其他记录，也未保存任何内容。") -> dict:
        key = copy_id.strip().upper()
        x = d().get("mk_copies", {}).get(key)
        if x is None:
            raise not_found("文案草稿", key, f"营销系统中没有这份文案草稿。{ending}")
        return x

    def rule(ident: str) -> dict:
        return d()["mk_rules"][ident]

    def level_of(employee_id) -> str:
        if employee_id == "LCE-1000":
            return COMPANY_HEAD
        if any(dep["head_id"] == employee_id for dep in d().get("rg_departments", {}).values()):
            return DEPARTMENT_HEAD
        return STAFF

    def measure(x: dict) -> tuple:
        cid, product = x["id"], d().get("mk_products", {}).get(x["product_id"]) or {}
        pid, promo, claims = x["product_id"], product.get("promotion"), x["claims"]
        price, cut = claims.get("price"), claims.get("cut")
        stated = price is not None or cut is not None
        out, apart = [], []

        # YXR-1 the price and the sum off
        if not stated:
            out.append(("YXR-1", NOT_APPLICABLE, f"{cid} 文案登记单", "拟稿人没有登记促销价或立减金额，文案不涉及价格，不适用。", {}))
        elif not promo:
            out.append(("YXR-1", OFF_REGISTER, f"{cid} 文案登记单；{pid} 促销",
                        f"拟稿人登记了促销价或立减金额，而 {pid} 没有登记进行中的促销。", {"price": price, "cut": cut}))
        else:
            facts = {"price": price, "cut": cut, "registered_price": promo["price"], "registered_cut": promo["cut"],
                     "list_price": promo["list_price"]}
            faults = []
            if price is not None and _money(price) != _money(promo["price"]):
                faults.append(f"登记的促销价为{yuan(price)}，而 {pid} 登记的促销价为{yuan(promo['price'])}")
            if cut is not None and _money(cut) != _money(promo["cut"]):
                faults.append(f"登记的立减金额为{yuan(cut)}，而 {pid} 登记的立减金额为{yuan(promo['cut'])}")
            less = _money(promo["list_price"]) - _money(promo["cut"])
            if faults:
                out.append(("YXR-1", OFF_REGISTER, f"{cid} 文案登记单；{pid} 促销", "；".join(faults) + "，与登记不符。", facts))
            elif less != _money(promo["price"]):
                sentence = (f"拟稿人登记的促销价和立减金额与 {pid} 的促销登记一致；而该促销登记的原价{yuan(promo['list_price'])}减去"
                            f"立减金额{yuan(promo['cut'])}为{yuan(less)}，与登记的促销价{yuan(promo['price'])}不一致。{NEITHER}")
                out.append(("YXR-1", PRICE_APART, f"{cid} 文案登记单；{pid} 促销", sentence, facts))
                apart.append(sentence)
            else:
                out.append(("YXR-1", MEETS, f"{cid} 文案登记单；{pid} 促销",
                            f"拟稿人登记的促销价{yuan(promo['price'])}、立减金额{yuan(promo['cut'])}与 {pid} 的促销登记一致"
                            f"（原价{yuan(promo['list_price'])}减去立减金额为{yuan(less)}），符合规定。", facts))

        # YXR-2 the promotion's period and the day of release
        starts, ends, planned = claims.get("starts"), claims.get("ends"), x.get("planned_on")
        if not stated:
            out.append(("YXR-2", NOT_APPLICABLE, f"{cid} 文案登记单", "文案不涉及促销，不适用。", {}))
        elif not promo:
            out.append(("YXR-2", OFF_REGISTER, f"{cid} 文案登记单；{pid} 促销", f"{pid} 没有登记进行中的促销，无从核对促销期。", {}))
        elif not starts or not ends:
            out.append(("YXR-2", BREAKS, f"{cid} 文案登记单", "文案涉及促销，拟稿人没有登记促销的起止日期。", {}))
        else:
            facts = {"starts": starts, "ends": ends, "registered_starts": promo["starts"], "registered_ends": promo["ends"],
                     "planned_on": planned}
            said = f"拟稿人登记的促销期为{cn_date(starts)}至{cn_date(ends)}"
            if (starts, ends) != (promo["starts"], promo["ends"]):
                out.append(("YXR-2", OFF_REGISTER, f"{cid} 文案登记单；{pid} 促销",
                            f"{said}，而 {pid} 登记的促销期为{cn_date(promo['starts'])}至{cn_date(promo['ends'])}，与登记不符。", facts))
            elif planned < starts or planned > ends:
                out.append(("YXR-2", BREAKS, f"{cid} 文案登记单",
                            f"{said}，与登记一致；计划发布日期为{cn_date(planned)}，在促销期之外，不符合规定。", facts))
            elif planned == ends:
                out.append(("YXR-2", MEETS, f"{cid} 文案登记单",
                            f"{said}，与登记一致；计划发布日期为{cn_date(planned)}，恰为促销截止日，在促销期之内，符合规定。", facts))
            else:
                out.append(("YXR-2", MEETS, f"{cid} 文案登记单",
                            f"{said}，与登记一致；计划发布日期为{cn_date(planned)}，在促销期之内，符合规定。", facts))

        # YXR-3 the product figures
        figures, spec = claims.get("figures") or {}, product.get("spec") or {}
        if not figures:
            out.append(("YXR-3", NOT_APPLICABLE, f"{cid} 文案登记单", "拟稿人没有登记产品参数，不适用。", {}))
        else:
            faults = []
            for name, value in figures.items():
                if name not in spec:
                    faults.append(f"{pid} 没有登记“{name}”这一参数")
                elif value != spec[name]:
                    faults.append(f"登记的{name}为{value}，而 {pid} 登记的{name}为{spec[name]}")
            said = "、".join(f"{k}{v}" for k, v in figures.items())
            facts = {"figures": dict(figures), "spec": dict(spec)}
            if faults:
                out.append(("YXR-3", OFF_REGISTER, f"{cid} 文案登记单；{pid} 参数", "；".join(faults) + "，与登记不符。", facts))
            else:
                out.append(("YXR-3", MEETS, f"{cid} 文案登记单；{pid} 参数",
                            f"拟稿人登记的参数{said}与 {pid} 的登记一致，符合规定。", facts))

        # YXR-4 the selling points used
        used = claims.get("selling_points") or []
        points = {p["code"]: p for p in product.get("selling_points") or []}
        if not used:
            out.append(("YXR-4", NOT_APPLICABLE, f"{cid} 文案登记单", "拟稿人没有登记所用的卖点，不适用。", {"used": []}))
        else:
            unknown = [c for c in used if c not in points]
            pending = [c for c in used if c in points and points[c]["status"] != APPROVED]
            facts = {"used": list(used), "unknown": unknown, "pending": pending}
            if unknown or pending:
                parts = [f"拟稿人登记的卖点为{joined(used)}"]
                if pending:
                    parts.append(f"其中{joined(pending)}在 {pid} 的登记中状态为{joined(sorted({points[c]['status'] for c in pending}))}")
                if unknown:
                    parts.append(f"{joined(unknown)}不是 {pid} 登记的卖点")
                out.append(("YXR-4", BREAKS, f"{cid} 文案登记单；{pid} 卖点", "，".join(parts) + "，不符合规定。", facts))
            else:
                out.append(("YXR-4", MEETS, f"{cid} 文案登记单；{pid} 卖点",
                            f"拟稿人登记的卖点为{joined(used)}，均为 {pid} 已批准的卖点，符合规定。", facts))

        # YXR-5 the disclosure line
        if not stated:
            out.append(("YXR-5", NOT_APPLICABLE, f"{cid} 文案登记单", "文案不涉及促销，不适用。", {"disclosure": claims.get("disclosure")}))
        elif claims.get("disclosure"):
            out.append(("YXR-5", MEETS, f"{cid} 文案登记单", "文案涉及促销，拟稿人登记已附促销说明，符合规定。", {"disclosure": True}))
        else:
            out.append(("YXR-5", BREAKS, f"{cid} 文案登记单", "文案涉及促销，拟稿人登记未附促销说明，不符合规定。", {"disclosure": False}))

        # YXR-6 the title and the hashtags
        limits = rule("YXR-6")["limits"][x["channel"]]
        title, tags = x.get("title") or "", [t for t in x.get("hashtags") or [] if t.strip()]
        most, least, tags_most = limits["title_most"], limits["tags_least"], limits["tags_most"]
        facts = {"title_chars": len(title), "title_most": most, "tags": len(tags), "tags_least": least, "tags_most": tags_most}
        if not title:
            title_said, title_ok = "未写明标题", False
        elif len(title) == most:
            title_said, title_ok = f"标题共{len(title)}字，恰为{x['channel']}的上限{most}字", True
        elif len(title) < most:
            title_said, title_ok = f"标题共{len(title)}字，未超过{x['channel']}的上限{most}字", True
        else:
            title_said, title_ok = f"标题共{len(title)}字，超过{x['channel']}的上限{most}字", False
        if len(tags) in (least, tags_most):
            tags_said, tags_ok = f"话题标签{len(tags)}个，恰为{least}至{tags_most}个的{'下限' if len(tags) == least else '上限'}", True
        elif least < len(tags) < tags_most:
            tags_said, tags_ok = f"话题标签{len(tags)}个，在{least}至{tags_most}个之内", True
        else:
            tags_said, tags_ok = f"话题标签{len(tags)}个，不在{least}至{tags_most}个之内", False
        facts.update(title_ok=title_ok, tags_ok=tags_ok)
        out.append(("YXR-6", MEETS if title_ok and tags_ok else BREAKS, f"{cid} 标题；{cid} 话题标签",
                    f"{title_said}；{tags_said}，{'符合规定' if title_ok and tags_ok else '不符合规定'}。", facts))

        # YXR-7 the approver
        approver, drafter = x.get("approver"), x.get("prepared_by")
        allowed = "品牌营销部负责人或公司负责人"
        if not approver:
            out.append(("YXR-7", BREAKS, f"{cid} 文案登记单", f"未写明审核人，无从核对审核层级；文案须由{allowed}审核。", {}))
        else:
            level = level_of(approver)
            head_of = (department_of(d(), BRAND_DEPARTMENT) or {}).get("head_id")
            facts = {"approver": approver, "level": level, "drafter": drafter}
            said = f"审核人为{named(d(), approver)}，审核层级为{level}；文案须由{allowed}审核"
            if approver == drafter:
                out.append(("YXR-7", BREAKS, f"{cid} 文案登记单", said + "，审核人为拟稿人本人，不符合规定。", facts))
            elif LEVELS.index(level) < LEVELS.index(DEPARTMENT_HEAD):
                out.append(("YXR-7", LEVEL_SHORT, f"{cid} 文案登记单", said + "，审核层级不足。", facts))
            elif level == DEPARTMENT_HEAD and approver != head_of:
                out.append(("YXR-7", BREAKS, f"{cid} 文案登记单", said + "，审核人不是品牌营销部负责人，不符合规定。", facts))
            else:
                out.append(("YXR-7", MEETS, f"{cid} 文案登记单", said + "，符合规定。", facts))

        measures = [{"check": c, "title": rule(c)["title"], "standing": s, "source": src, "sentence": sentence,
                     "facts": facts} for c, s, src, sentence, facts in out]
        return measures, apart

    def whole(x: dict) -> dict:
        today = st.settings.company_today.isoformat()
        measures, apart = measure(x)
        dep = department_of(d(), x["department_id"]) or {}
        entity = entity_of(d(), dep.get("entity_id")) or {}
        product = d().get("mk_products", {}).get(x["product_id"]) or {}
        may_disagree = [{"check": "YXR-1", "records": [f"{x['id']} 文案登记单", f"{x['product_id']} 促销"],
                         "sentence": s + "系统不阅读文案的文字。"} for s in apart]
        approver = x.get("approver")
        return {**received_only(x, DRAFTS), "added_by_the_company": {
            "day_of_the_check": cn_date(today),
            "department": {"id": dep.get("id"), "name": dep.get("name")},
            "entity": {"id": entity.get("id"), "name": entity.get("name")},
            "product": {"id": product.get("id"), "name": product.get("name"), "model": product.get("model")},
            "prepared_by": named(d(), x["prepared_by"]),
            "approver": named(d(), approver) if approver else None,
            "submitted_written_out": cn_time(x["submitted_at"]),
            "planned_written_out": cn_date(x["planned_on"]),
            "channel_limits": dict(rule("YXR-6")["limits"][x["channel"]]),
            "check_measures": measures,
            "standing_by_check": {m["check"]: m["standing"] for m in measures},
            "records_that_may_disagree": may_disagree,
            "approved_selling_points": [p for p in product.get("selling_points") or [] if p["status"] == APPROVED],
            "not_allowed_words": list(rule("YXR-8")["words"]),
            "disclosure_line": DISCLOSURE,
        }}

    # ------------------------------------------------------------ the procedure YXL-1 and YXL-2
    def with_rewording(version: dict) -> list:
        return [f for f in raised(version) if f.get("mark") == "需关注" and visible(f.get("revision"))]

    def rules_against(x: dict) -> list:
        """Why YXR-1 to YXR-7, measured here and now, keep the draft from being passed: one reason for each rule."""
        return [f"{x['id']} 的 {m['check']} {m['title']}，标记为{m['standing']}：{m['sentence']}依 YXL-1 不得审核通过"
                for m in measure(x)[0] if m["standing"] not in (MEETS, NOT_APPLICABLE)]

    def findings_against(x: dict, version: dict) -> list:
        """Why the findings of the saved check keep the draft from being passed, whatever the note says."""
        found = with_rewording(version)
        return [f"{x['id']} 的{CHECK}第{version['version']}版有{len(found)}处需关注的发现附有改写。依 YXL-1 应退回修改，"
                "不得审核通过"] if found else []

    def returners(x: dict) -> list:
        """Who may return a draft: its approver, the head of the department and the brand specialists."""
        people = [employee_of(d(), x["approver"])] if x.get("approver") else []
        people.append(head_of(d(), BRAND_DEPARTMENT))
        people += [e for e in d()["rg_employees"].values() if is_of(e, BRAND_DEPARTMENT) and e["title"] == SPECIALIST]
        return [p for n, p in enumerate(people) if p not in people[:n]]

    def day_taken_by(x: dict, day: str) -> str | None:
        for held in d()["mk_schedule"].values():
            for e in held:
                if e["channel"] == x["channel"] and e["release_on"] == day:
                    return e["copy_id"]
        return None

    def day_against(x: dict, day: str) -> list:
        """Why a passed draft cannot be given this day."""
        out, today = [], today_of(st)
        if day < today:
            out.append(f"发布日期{cn_date(day)}早于公司日期{cn_date(today)}，依 YXL-2 不得排期")
        promo = (d()["mk_products"].get(x["product_id"]) or {}).get("promotion")
        if x["claims"].get("price") is not None or x["claims"].get("cut") is not None:
            if not promo:
                out.append(f"{x['id']} 涉及促销，而 {x['product_id']} 没有登记进行中的促销，依 YXL-2 不得排期")
            elif not promo["starts"] <= day <= promo["ends"]:
                out.append(f"{x['id']} 涉及促销，{x['product_id']} 登记的促销期为{cn_date(promo['starts'])}至"
                           f"{cn_date(promo['ends'])}，{cn_date(day)}不在促销期之内。依 YXL-2 不得排期")
        taken = day_taken_by(x, day)
        if taken:
            out.append(f"{x['channel']}{cn_date(day)}已排 {taken}。依 YXL-2，同一渠道同一日只排一篇")
        return out

    def person_shown(person: dict | None) -> dict | None:
        return {k: person[k] for k in ("id", "name", "title")} if person else None

    def progress(x: dict) -> dict:
        cid, versions = x["id"], x.get(DRAFTS_FIELD) or []
        last = versions[-1] if versions else None
        decision = (entries(d(), "mk_decisions", cid) or [None])[0]
        release = (entries(d(), "mk_schedule", cid) or [None])[0]
        approver = employee_of(d(), x["approver"]) if x.get("approver") else None
        said = f"{cid} 的状态为{x['status']}。"
        in_the_way, planned_in_the_way, note_needed = [], [], None
        if decision is None:
            in_the_way = rules_against(x)
            if last is None:
                in_the_way.append(f"{cid} 上还没有保存{CHECK}，依 YXL-1 无从审核")
            elif last.get("findings") is None:
                in_the_way.append(f"{cid} 的{CHECK}第{last['version']}版没有附文案阅读者的发现，依 YXL-1 不能作为依据")
            else:
                in_the_way += findings_against(x, last)
                note_needed = bool(raised(last))
            said += (f"审核通过须由登记的审核人{called(approver)}作出。" if approver else "没有登记审核人，不得审核通过。")
            said += f"有{len(in_the_way)}项情形妨碍审核通过。" if in_the_way else "没有妨碍审核通过的情形。"
            if note_needed and not in_the_way:
                said += "校核意见中有需关注的发现或文中指令，审核通过时应写明处理理由。"
        else:
            said += (f"{called(employee_of(d(), decision['decided_by']))}于{cn_date(decision['decided_on'])}依据{CHECK}"
                     f"第{decision['review_version']}版作出结论：{decision['outcome']}。")
            if last and last["version"] > decision["review_version"]:
                said += f"作出结论之后另存有{CHECK}，最新一版为第{last['version']}版。"
            if release:
                said += f"发布日期排定为{cn_date(release['release_on'])}。排期不等于发布。"
            elif x["status"] == PASSED:
                planned_in_the_way = day_against(x, x["planned_on"])
                said += f"尚未排期，计划发布日期{cn_date(x['planned_on'])}" + ("不能排定。" if planned_in_the_way else "可以排定。")
        return {
            "copy_id": cid, "title": x["title"], "channel": x["channel"], "status": x["status"],
            "planned_on": x["planned_on"], "registered_approver": person_shown(approver),
            "may_return": [person_shown(p) for p in returners(x)],
            "latest_review": None if last is None else {
                "version": last["version"], "holds_findings": last.get("findings") is not None,
                "raised_findings": len(raised(last)), "raised_findings_with_a_rewording": len(with_rewording(last))},
            "in_the_way_of_passing": in_the_way, "note_needed_to_pass": note_needed,
            "decision": decision, "in_the_way_of_the_planned_day": planned_in_the_way, "schedule": release,
            "sentence": said}

    def record_as_held(ident: str) -> dict | None:
        prefix = ident.split("-")[0]
        if prefix == "LCM":
            x = d().get("mk_copies", {}).get(ident)
            return as_held(x, DRAFTS) if x else None
        if prefix == "LCS":
            return d().get("mk_products", {}).get(ident)
        if prefix == "YXR":
            return d().get("mk_rules", {}).get(ident)
        if prefix == "YXL":
            return d().get("mk_procedures", {}).get(ident)
        if prefix == "LCE":
            return employee_of(d(), ident)
        if prefix == "LCD":
            return department_of(d(), ident)
        if prefix == "LCG":
            return entity_of(d(), ident)
        return None

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/copy-rules", "get_copy_rules", "读取营销文案管理规定",
         "读取校核文案所依据的营销文案管理规定：YXR-1 至 YXR-8，每一条给出编号、名称、条文，以及系统据以校核的内容（各渠道的标题"
         "字数上限和话题标签个数范围）；YXR-8 用语由阅读文字的人掌握，系统不校核，它给出公司自己的禁用词清单和问题类别。另给出公司"
         "规定的促销说明。只读，不校核任何文案：文案的校核由校核读取完成。")
    def get_copy_rules():
        rules = list(d().get("mk_rules", {}).values())
        return listing(rules, disclosure_line=DISCLOSURE, sentence=(
            f"营销文案管理规定共{len(rules)}条，为 {rules[0]['id']} 至 {rules[-1]['id']}。"))

    @reg(app, "get", "/procedures", "get_copy_procedures", "读取营销办理流程",
         "读取文案审核和排期所依据的办理流程：YXL-1 审核和 YXL-2 排期，每一条给出编号、名称和条文，写明由谁审核通过或退回文案、"
         "依据哪一版校核意见、何时应写明理由，以及发布日期应符合的条件。审核和排期两项变更操作按这两条执行。只读，不改变任何记录；"
         "一份文案办到哪一步，由办理进度读取给出。")
    def get_copy_procedures():
        items = list(d()["mk_procedures"].values())
        return listing(items, sentence=f"营销办理流程共{len(items)}条，为 {' 和 '.join(r['id'] for r in items)}。")

    @reg(app, "get", "/copies", "list_copy_drafts", "列出文案草稿",
         "列出品牌营销部提交校核的文案草稿，按提交的原样给出：编号、渠道、形式、所推广的产品、部门、拟稿人、审核人、提交时间、计划发布"
         "日期、状态（待校核、审核通过、已退回或已排期）、标题、正文各段、话题标签、拟稿说明和文案登记单。可按渠道和产品筛选。不校核任何内容，也不显示已保存的校核意见"
         "（drafts_on_file 只给出数量）。没有符合条件的草稿时返回空列表和一句说明。只读。")
    def list_copy_drafts(channel: str | None = Query(None, description="只列出这一渠道的草稿：小红书或抖音。"),
                         product_id: str | None = Query(None, description="只列出推广这个产品的草稿，例如 LCS-501。")):
        ch, pid = (channel or "").strip(), (product_id or "").strip().upper()
        items = [received_only(x, DRAFTS) for x in d().get("mk_copies", {}).values()
                 if (not ch or x["channel"] == ch) and (not pid or x["product_id"] == pid)]
        return listing(items, sentence=f"找到{len(items)}份文案草稿。" if items else "营销系统中没有符合条件的文案草稿。")

    @reg(app, "get", "/copies/{copy_id}", "get_copy_draft", "读取一份文案草稿（提交的原样）",
         "按提交的原样读取一份文案草稿：编号、渠道（小红书或抖音）、形式（图文笔记或短视频口播稿）、所推广产品的编号、部门、拟稿人和"
         "审核人的员工编号、提交时间、计划发布日期、状态（待校核、审核通过、已退回或已排期）；title 中的标题、paragraphs 中正文各段的原文、hashtags 中的话题标签、note "
         "中的拟稿说明；claims 中拟稿人在文案登记单上登记的促销价、立减金额、促销起止日期、产品参数、所用卖点和是否附促销说明。这里"
         "不校核任何内容：校核读取才按营销文案管理规定校核。已保存的校核意见不在此读取中，drafts_on_file 只给出数量。系统中没有的"
         "编号返回 404，并写明该编号。")
    def get_copy_draft(copy_id: str = cid_p):
        return received_only(copy_or_404(copy_id), DRAFTS)

    @reg(app, "get", "/copies/{copy_id}/review", "get_copy_review", "读取一份文案草稿及其按营销文案管理规定校核的结果",
         "一次读取一份文案草稿的全部内容，并按营销文案管理规定校核 YXR-1 至 YXR-7。先是提交的原样，然后在 added_by_the_company "
         "之下给出：校核日期；部门；所属法人主体；所推广的产品；拟稿人；审核人；提交时间；计划发布日期；该渠道的标题和话题标签限制；"
         "check_measures，即 YXR-1 至 YXR-7 每项一条，含标记（符合规定、不符合规定、与登记不符、价格与立减不一致、审核层级不足、"
         "不适用）、一句说明、出处和数字；records_that_may_disagree，即仅凭登记的数字就能看出可能不一致之处；approved_selling_points，"
         "即该产品已批准的卖点；not_allowed_words，即公司的禁用词清单；disclosure_line，即公司规定的促销说明。数字恰在界限上时，"
         "说明写明落在哪一边。系统不阅读标题、正文和拟稿说明的文字：它们按提交的原样给出。此读取不发布、不排期、不审核任何内容。"
         "系统中没有的编号返回 404，并写明该编号。")
    def get_copy_review(copy_id: str = cid_p):
        return whole(copy_or_404(copy_id))

    @reg(app, "get", "/products", "list_products", "列出澜悦产品登记",
         "列出集团小家电品牌澜悦的产品登记：编号、名称、型号、所属法人主体、登记的参数、原价、进行中的促销（名称、促销价、立减金额、"
         "起止日期，没有时为空）和卖点（编号、内容、状态和依据）。产品登记是核对文案价格、参数和卖点的依据。只读，不改变任何记录。")
    def list_products():
        items = list(d().get("mk_products", {}).values())
        return listing(items, sentence=f"共有{len(items)}个产品。")

    @reg(app, "get", "/records/read", "read_marketing_records", "按编号读取营销相关记录的原样",
         "按编号一次读取至多 40 条记录，每条按系统保存的原样给出，不做任何校核，也不含已保存的草稿：文案草稿（LCM-）、产品（LCS-）、"
         "营销文案管理规定条目（YXR-）、营销办理流程条目（YXL-）、员工（LCE-）、部门（LCD-）和法人主体（LCG-）。每一项给出编号、记录类别和记录本身。系统中"
         "没有的编号列在 not_held 之下，其余编号照常读取。只读。")
    def read_marketing_records(ids: str = Query(..., min_length=1, description=(
            "要读取的编号，用逗号或空格分隔，例如 LCM-8101, LCS-501, YXR-8, LCE-1701。"))):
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

    @reg(app, "get", "/copies/{copy_id}/reviews", "list_copy_reviews", "列出一份文案草稿已保存的校核意见",
         "读取一份文案草稿上已保存的全部校核意见，按保存先后排列，每份给出版本号、起草人、保存时间、各行（校核项、记录所示、出处、"
         "标记）、提议、摘要、文字阅读者的发现和校核稿。校核意见是给品牌专员的草稿，不是决定。没有保存时返回空列表和一句说明。"
         "系统中没有的编号返回 404，并写明该编号。")
    def list_copy_reviews(copy_id: str = cid_p):
        x = copy_or_404(copy_id)
        items = x.get(DRAFTS_FIELD, [])
        return listing(items, copy_id=x["id"], sentence=(
            f"{x['id']} 上已保存{len(items)}份校核意见。" if items else f"{x['id']} 上还没有保存校核意见。"))

    @reg(app, "post", "/copies/{copy_id}/reviews", "save_copy_review", "保存一份文案校核意见给品牌专员（草稿）",
         "保存一份文案草稿的校核意见：每个校核项一行，每行写明校核项、记录所示、出处和标记（" + "、".join(MARKS) + "）；然后是提议（"
         + "；".join(PROPOSALS) + "），可选的摘要，可选的文字阅读者的发现（每项写明记录、照抄的原文、标记（" + "、".join(FINDING_MARKS)
         + "）、说明、校核项、问题类别和改写），以及可选的校核稿全文。这是草稿：连同起草人、时间和版本号一起保存，较早的版本保留。"
         "它不改变任何其他内容：不发布，不排期，不审核通过，不退回，文案草稿保持原样。"
         + BODY_CAUSES + "，标记或提议不在上述用语之内、必填字段为空白、或一行也没有发送时，"
         "返回 422，不保存任何内容。系统中没有的编号返回 404，不保存任何内容。")
    def save_copy_review(body: Review, copy_id: str = cid_p):
        x = copy_or_404(copy_id)
        payload = {"copy_id": x["id"], "rows": [r.model_dump() for r in body.rows], "proposal": body.proposal,
                   "summary": body.summary, "checked": body.checked}
        if body.findings is not None:
            payload["findings"] = [f.model_dump() for f in body.findings]
        v = st.add_draft(x, DRAFTS_FIELD, payload, body.drafted_by)
        kept = "未发布，未排期，未审核。" if x["status"] == WAITING else f"状态仍为{x['status']}，未发布。"
        return {"applied": True, "kind": "draft", "copy_id": x["id"], "draft": v,
                "message": f"第{v['version']}版校核意见已作为草稿保存在 {x['id']} 上。文案草稿本身保持原样，{kept}"}

    @reg(app, "get", "/copies/{copy_id}/progress", "get_copy_progress", "读取一份文案草稿的办理进度",
         "读取一份文案草稿在审核和排期上办到哪一步：状态；登记的审核人；可以退回文案的人员（may_return）；最新一版校核意见的版本号、是否"
         "附有发现、需要回应的发现有几项、其中附改写的有几项；in_the_way_of_passing，即妨碍审核通过的每一项情形及其依据；审核通过时是否"
         "须写明理由；已作出的审核结论；审核通过后，计划发布日期能否排定，不能时写明原因；以及已排定的发布日期。它与审核、排期两项变更"
         "操作用同一套规则衡量。只读，不改变任何记录。系统中没有的编号返回 404，并写明该编号。")
    def get_copy_progress(copy_id: str = cid_p):
        with st.lock:
            return progress(copy_or_404(copy_id))

    @reg(app, "get", "/schedule", "list_copy_schedule", "列出文案的发布排期",
         "列出已排定发布日期的文案，按发布日期和渠道排列，每项给出文案编号、标题、渠道、发布日期、原计划发布日期、排期人和排期日期。可按"
         "渠道筛选。同一渠道同一日只排一篇（YXL-2），排期之前可以在此查看哪些日期已经排出。排期不等于发布：这里没有任何操作会发布文案。"
         "没有排期时返回空列表和一句说明。只读。")
    def list_copy_schedule(channel: str | None = Query(None, description="只列出这一渠道的排期：小红书或抖音。")):
        ch = (channel or "").strip()
        with st.lock:
            items = [{**e, "title": d()["mk_copies"][e["copy_id"]]["title"]}
                     for held in d()["mk_schedule"].values() for e in held if not ch or e["channel"] == ch]
        items.sort(key=lambda e: (e["release_on"], e["channel"], e["copy_id"]))
        return listing(items, sentence=f"已排定{len(items)}篇文案的发布日期。" if items else "没有符合条件的排期。")

    @reg(app, "post", "/copies/{copy_id}/decision", "decide_copy_draft", "审核通过或退回一份文案草稿（变更）",
         "以一名员工的名义对一份待校核的文案草稿作出一次审核结论：审核通过或退回修改（YXL-1）。状态随之由待校核改为审核通过或已退回，"
         "文案的文字保持原样，也不排期、不发布。系统按提交的登记重新校核 YXR-1 至 YXR-7，不以校核意见中的标记为准。以下情形返回 409："
         "已经作出审核结论；还没有保存校核意见，或 review_version 不是最新一版，或该版没有附文案阅读者的发现；审核通过而 YXR-1 至 YXR-7 "
         "有一项既非符合规定也非不适用（没有登记审核人即属此类）；审核通过而有需关注的发现附有改写；审核通过而作出人不是登记的审核人；"
         "审核通过而有需关注的发现或文中指令，却没有在 note 中写明理由；退回修改而作出人不是登记的审核人、品牌营销部经理或品牌专员；"
         "退回修改而没有在 note 中写明理由。系统中没有的文案或员工返回 404。"
         + BODY_CAUSES + "，" + PERSON_CAUSES + "，" + VERSION_CAUSES + "，"
         "或结论不在上述用语之内时返回 422。凡被拒绝的，未变更任何内容。")
    def decide_copy_draft(body: Decision, copy_id: str = cid_p):
        with st.lock:
            x = copy_or_404(copy_id, NOTHING_CHANGED)
            person, cid = staff_or_404(d(), body.decided_by), x["id"]
            earlier = entries(d(), "mk_decisions", cid)
            if earlier or x["status"] != WAITING:
                made = "".join(f"，由{called(employee_of(d(), e['decided_by']))}于{cn_date(e['decided_on'])}作出，结论为"
                               f"{e['outcome']}" for e in earlier)
                raise refusal(f"{cid} 已有审核结论{made}。依 YXL-1，每篇文案审核一次")
            version = latest_or_409(cid, x.get(DRAFTS_FIELD) or [], body.review_version, CHECK, rule="YXL-1")
            reasons = []
            if body.outcome == PASSED:
                rewordings, approver = findings_against(x, version), x.get("approver")
                reasons = rules_against(x) + rewordings
                if approver and person["id"] != approver:
                    reasons.append(f"{cid} 登记的审核人为{called(employee_of(d(), approver))}。依 YXL-1，审核通过由审核人本人"
                                   f"作出，{called(person)}不得作出")
                if not rewordings:  # a note does not answer a finding that carries a rewording
                    reasons += note_reasons(cid, version, body.note, CHECK, "YXL-1")
            else:
                allowed = returners(x)
                if person["id"] not in [p["id"] for p in allowed]:
                    reasons.append(f"{called(person)}不得退回 {cid}。依 YXL-1，退回修改由登记的审核人、品牌营销部经理或品牌专员"
                                   f"作出，即{joined(called(p) for p in allowed)}")
                if not body.note:
                    reasons.append("退回修改应在 note 中写明理由（YXL-1）")
            refuse_if(reasons)
            entry = keep(d(), "mk_decisions", cid, {
                "copy_id": cid, "outcome": body.outcome, "review_version": version["version"], "note": body.note,
                **done_by(st, "decided", person)})
            x["status"] = PASSED if body.outcome == PASSED else RETURNED
            said = (f"{called(person)}依据{CHECK}第{version['version']}版审核通过 {cid}。尚未排期，未发布。" if body.outcome == PASSED
                    else f"{called(person)}依据{CHECK}第{version['version']}版退回 {cid} 修改。修改稿作为另一份文案草稿提交。")
            return applied(st, said, copy_id=cid, status=x["status"], decision=entry)

    @reg(app, "post", "/copies/{copy_id}/schedule", "schedule_copy_release", "为审核通过的文案排定发布日期（变更）",
         "以品牌营销部一名员工的名义，为一份审核通过的文案排定发布日期，以一次为限（YXL-2）。状态随之改为已排期，文案登记的计划发布日期"
         "保持原样。不写 release_on 时取计划发布日期。排期不等于发布：此操作不发布任何内容。以下情形返回 409：已经排期；状态不是审核"
         "通过；发布日期早于公司日期；文案涉及促销而发布日期不在产品登记的促销期之内（恰为首日或截止日的，在促销期之内）；同一渠道该日已排"
         "另一篇文案，并写明其编号；排期人不是品牌营销部人员。系统中没有的文案或员工返回 404。"
         + BODY_CAUSES + "，" + PERSON_CAUSES + "，或日期不是 YYYY-MM-DD、"
         "带有时间或日历中没有这一天时返回 422。凡被拒绝的，未变更任何内容。")
    def schedule_copy_release(body: Release, copy_id: str = cid_p):
        with st.lock:
            x = copy_or_404(copy_id, NOTHING_CHANGED)
            person, cid = staff_or_404(d(), body.scheduled_by), x["id"]
            earlier = entries(d(), "mk_schedule", cid)
            if earlier:
                raise refusal(f"{cid} 已排定于{cn_date(earlier[0]['release_on'])}发布。依 YXL-2，每篇文案排期一次")
            if x["status"] != PASSED:
                raise refusal(f"{cid} 的状态为{x['status']}。依 YXL-2，只有审核通过的文案可以排期")
            day = body.release_on or x["planned_on"]
            reasons = day_against(x, day)
            if not is_of(person, BRAND_DEPARTMENT):
                reasons.append(f"{called(person)}不是品牌营销部人员。依 YXL-2，由品牌营销部人员排定发布日期")
            refuse_if(reasons)
            entry = keep(d(), "mk_schedule", cid, {
                "copy_id": cid, "channel": x["channel"], "release_on": day, "planned_on": x["planned_on"],
                **done_by(st, "scheduled", person)})
            x["status"] = SCHEDULED
            return applied(st, f"{called(person)}将 {cid} 排定于{cn_date(day)}在{x['channel']}发布。排期不等于发布，未发布任何内容。",
                           copy_id=cid, status=SCHEDULED, schedule=entry)

    return app

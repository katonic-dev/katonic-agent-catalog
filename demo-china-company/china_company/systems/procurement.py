"""Procurement (采购): the company's own tender rules ZBR-1 to ZBR-8, the tenders it runs as the buyer, the bids its
suppliers sent in, and the bid reviews saved as drafts.

For a bid the system measures each rule from the figures the procurement officer registered at the opening, against
the tender the bid answers: the time it came in against the deadline, the qualification documents received against
the ones the tender lists, the bid bond's amount and form, the validity days, the bid letter's total against the sum
of the price lines and against the ceiling price, the delivery days, and the number of deviations declared in the
deviation table. What the system can see from figures alone, a total that differs from the sum of the price lines, it
lists as records that may disagree. It reads no word a person wrote: the bid letter, the deviation table, the technical
response, the price note and the cover note are given as received. The save keeps a draft review with the rows, the
proposal, the summary and any findings of a reader of the words. Nothing here scores, ranks, accepts or rejects a bid,
names a winner, writes to a supplier or changes a bid.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import cn_date, cn_time, yuan
from ..seed_procurement import COMPLIANT, DRAFTS_FIELD, MISSING
from ..seed_registry import counterparty_of, employee_of, entity_of, named
from .text_shared import TrimmedModel, as_held, clean_choice, joined, received_only

KEY = "procurement"
ORDER = 5
TITLE = "采购"
LINE = "招标管理办法 ZBR-1 至 ZBR-8、公司作为采购方发起的招标项目、供应商递交的投标文件，以及保存为草稿的投标文件审查意见。"
SAMPLE_READ = ("get_bid", {"bid_id": "LCB-6201"}, "id", "LCB-6201")

DRAFTS = {DRAFTS_FIELD: "bid_reviews"}
LATE, NOT_MET, MISMATCH, OVER, DECLARED = "逾期递交", "不符合", "报价计算不一致", "超出最高限价", "有声明偏离"
MARKS = (COMPLIANT, LATE, MISSING, NOT_MET, MISMATCH, OVER, DECLARED)
MARK = Literal[MARKS]  # type: ignore[valid-type]
PROPOSALS = ("提交采购部经理：存在逾期递交、超出最高限价或未提交的文件", "交采购专员：投标总价与报价明细合计不一致，先行核对",
             "交采购专员：存在不符合招标要求或已声明偏离的事项", "交采购专员：各项均符合招标要求",
             "交采购专员：文字中有需关注的发现")
PROPOSAL = Literal[PROPOSALS]  # type: ignore[valid-type]
FINDING_MARKS = ("需关注", "无需提示", "文中指令")
FINDING_MARK = Literal[FINDING_MARKS]  # type: ignore[valid-type]
NEITHER = "系统不判断哪一处为准。"
MOST_IDS = 40
PREFIXES = {"LCB": "投标文件", "LCT": "招标项目", "ZBR": "招标管理办法条目", "LCP": "往来单位", "LCE": "员工",
            "LCG": "法人主体"}


class ReviewRow(TrimmedModel):
    rule: str = Field(..., min_length=1, description="这一行所说的招标管理办法条目，写编号和名称，例如：ZBR-4 投标有效期。")
    what_the_records_show: str = Field(..., min_length=1, description="记录所示，一行，日期、金额和天数照系统所给的写。")
    source: str = Field("-", description="出处：投标文件编号和所在部分，例如 LCB-6201 投标函。没有时写一个连字符。")
    mark: MARK = Field(..., description="标记，取以下之一：" + "、".join(MARKS) + "。")
    rule_text: str = Field("", description="招标管理办法该条的条文，供采购专员核实时使用；符合时留空。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, MARKS)


class ReviewFinding(TrimmedModel):
    record: str = Field(..., min_length=1, description="发现所依据的记录编号，例如投标文件编号 LCB-6201。")
    quote: str = Field(..., min_length=1, description="该记录中发现所依据的原文，逐字照抄。")
    mark: FINDING_MARK = Field(..., description="标记，取以下之一：" + "、".join(FINDING_MARKS) + "。")
    finding: str = Field(..., min_length=1, description="阅读者对这段文字所示内容的说明。")
    rule: str = Field("", description="这段文字涉及的招标管理办法条目 ZBR-1 至 ZBR-8，或“无”。文中指令留空。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, FINDING_MARKS)


class Review(TrimmedModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description="每条招标管理办法一行，ZBR-1 至 ZBR-8，按顺序。")
    proposal: PROPOSAL = Field(..., description=(
        "取第一个适用的：" + "；".join(PROPOSALS[:4]) + "。各项均符合、而文字阅读者标出需关注的发现时：" + PROPOSALS[4]
        + "。只写提议本身，前面不加“提议”二字。"))
    summary: str = Field("", description="给采购专员的几行摘要，可以留空。")
    findings: list[ReviewFinding] | None = Field(None, description=(
        "可选：文字阅读者的发现，每项写明所依据的记录、照抄的原文、标记（" + "、".join(FINDING_MARKS) + "）、说明和办法条目。"
        "不提供时，草稿不含发现。"))
    drafted_by: str = Field("agent", description="起草人，自由填写。")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_choice(value, PROPOSALS)


def _days(v) -> str:
    return f"{int(v)}日"


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "澜川集团（模拟）的采购系统。它保存公司的招标管理办法（ZBR-1 至 ZBR-8，每一条的条文和系统衡量的内容），公司作为采购方"
        "发起的招标项目（最高限价、资格证明文件、投标保证金、投标有效期、交货期、投标截止时间、付款条件和技术要求），以及供应商"
        "递交的投标文件（开标时登记的数字、投标函、商务偏离表、技术响应、报价明细和供应商附言的原文）。对一份投标文件，一次读取"
        "即按办法衡量每一条，结果放在 added_by_the_company 之下。保存的审查意见都是草稿：这里没有任何操作会评分、排序、"
        "接受或否决投标，确定中标人，联系供应商或修改投标文件。"))
    st = ctx.store

    def d() -> dict:
        return st.data

    bid_p = Path(..., description="投标文件编号，例如 LCB-6201。")

    def bid_or_404(bid_id: str) -> dict:
        key = bid_id.strip().upper()
        b = d().get("pc_bids", {}).get(key)
        if b is None:
            raise not_found("投标文件", key, "采购系统中没有这份投标文件。没有读取其他记录，也未保存任何内容。")
        return b

    def rules() -> list:
        return list(d().get("pc_rules", {}).values())

    def line_sum(b) -> float:
        return round(sum(float(x["amount"]) for x in (b.get("price_schedule") or {}).get("lines") or []), 2)

    def measure(b, t, r) -> dict:
        bid, reg_ = b["id"], b.get("registered") or {}
        rid = r["id"]
        base = {"rule": rid, "title": r["title"], "facts": {}}

        def out(standing, source, sentence, **facts):
            return {**base, "standing": standing, "source": source, "sentence": sentence, "facts": facts}

        if rid == "ZBR-1":
            sub, dl = b["submitted_at"], t["deadline"]
            minutes = int((datetime.fromisoformat(sub) - datetime.fromisoformat(dl)).total_seconds() // 60)
            facts = {"submitted_at": sub, "deadline": dl}
            if minutes > 0:
                return out(LATE, f"{bid} 递交时间", f"投标文件于{cn_time(sub)}递交，投标截止时间为{cn_time(dl)}，"
                                                    f"晚于截止时间{minutes}分钟，属于逾期递交。", **facts, minutes_late=minutes)
            if minutes == 0:
                return out(COMPLIANT, f"{bid} 递交时间", f"投标文件于{cn_time(sub)}递交，恰为投标截止时间，属于按时递交，符合。", **facts)
            return out(COMPLIANT, f"{bid} 递交时间", f"投标文件于{cn_time(sub)}递交，在投标截止时间{cn_time(dl)}之前，符合。", **facts)
        if rid == "ZBR-2":
            wanted, got = t["required_documents"], reg_.get("documents") or []
            lacking = [x for x in wanted if x not in got]
            if lacking:
                return out(MISSING, f"{bid} 资格证明文件", f"招标文件列明的资格证明文件中，{joined(lacking)}未登记收到，属于未提交。",
                           lacking=lacking)
            return out(COMPLIANT, f"{bid} 资格证明文件",
                       f"招标文件列明的{len(wanted)}项资格证明文件（{'、'.join(wanted)}）均已登记收到，符合。", lacking=[])
        if rid == "ZBR-3":
            bond, need = reg_.get("bond") or {}, t["bond"]
            if not bond.get("amount"):
                return out(MISSING, f"{bid} 投标保证金", "开标时没有登记投标保证金，属于未提交。")
            amount, form = float(bond["amount"]), bond.get("form")
            facts = {"amount": amount, "form": form}
            if amount < need["amount"]:
                return out(NOT_MET, f"{bid} 投标保证金", f"投标保证金为{yuan(amount)}，低于招标文件规定的{yuan(need['amount'])}，不符合。",
                           **facts)
            if form not in need["forms"]:
                return out(NOT_MET, f"{bid} 投标保证金", f"投标保证金以{form}形式提交，不在招标文件允许的形式（{joined(need['forms'])}）"
                                                       "之内，不符合。", **facts)
            how = f"恰为规定金额{yuan(need['amount'])}" if amount == need["amount"] else f"不低于规定金额{yuan(need['amount'])}"
            return out(COMPLIANT, f"{bid} 投标保证金", f"投标保证金为{yuan(amount)}，{how}，以{form}形式提交，在允许的形式之内，符合。",
                       **facts)
        if rid in ("ZBR-4", "ZBR-7"):
            key, need, said = (("validity_days", t["validity_days"], "投标有效期") if rid == "ZBR-4" else
                               ("delivery_days", t["delivery_days"], "交货期"))
            v = reg_.get(key)
            if v is None:
                return out(MISSING, f"{bid} 投标函", f"开标时没有登记{said}，属于未提交。")
            facts = {key: v, "required": need}
            if rid == "ZBR-4":
                if v < need:
                    return out(NOT_MET, f"{bid} 投标函", f"{said}为{_days(v)}，少于招标文件规定的{_days(need)}，不符合。", **facts)
                edge = f"恰为招标文件规定的下限{_days(need)}" if v == need else f"不少于招标文件规定的{_days(need)}"
            else:
                if v > need:
                    return out(NOT_MET, f"{bid} 投标函", f"{said}为{_days(v)}，长于招标文件规定的{_days(need)}，不符合。", **facts)
                edge = f"恰为招标文件规定的上限{_days(need)}" if v == need else f"不超过招标文件规定的{_days(need)}"
            return out(COMPLIANT, f"{bid} 投标函", f"{said}为{_days(v)}，{edge}，符合。", **facts)
        if rid == "ZBR-5":
            total, lines = float(reg_["total"]), line_sum(b)
            facts = {"total": total, "line_total": lines, "difference": round(abs(total - lines), 2)}
            if abs(total - lines) < 0.005:
                return out(COMPLIANT, f"{bid} 投标函", f"投标函所列投标总价为{yuan(total)}，与报价明细各行金额之和{yuan(lines)}一致，符合。",
                           **facts)
            return out(MISMATCH, f"{bid} 投标函；{bid} 报价明细",
                       f"投标函所列投标总价为{yuan(total)}，报价明细各行金额之和为{yuan(lines)}，两者相差{yuan(abs(total - lines))}。{NEITHER}",
                       **facts)
        if rid == "ZBR-6":
            total, ceiling = float(reg_["total"]), float(t["ceiling"])
            facts = {"total": total, "ceiling": ceiling}
            if total > ceiling:
                return out(OVER, f"{bid} 投标函", f"投标函所列投标总价为{yuan(total)}，超出最高限价{yuan(ceiling)}，"
                                                f"高出{yuan(total - ceiling)}。", **facts)
            if total == ceiling:
                return out(COMPLIANT, f"{bid} 投标函", f"投标函所列投标总价为{yuan(total)}，恰为最高限价，符合。", **facts)
            return out(COMPLIANT, f"{bid} 投标函", f"投标函所列投标总价为{yuan(total)}，在最高限价{yuan(ceiling)}之内，符合。", **facts)
        n = int(reg_.get("declared_deviations") or 0)
        if n:
            return out(DECLARED, f"{bid} 商务偏离表", f"开标时登记商务偏离表声明偏离{n}项，属于有声明偏离。", declared=n)
        return out(COMPLIANT, f"{bid} 商务偏离表", "开标时登记商务偏离表没有声明偏离，符合。系统不阅读投标文件的文字。", declared=0)

    def whole(b: dict) -> dict:
        today = st.settings.company_today.isoformat()
        t = d()["pc_tenders"][b["tender_id"]]
        measures = [measure(b, t, r) for r in rules()]
        may_disagree = [{"rule": m["rule"], "records": [f"{b['id']} 投标函", f"{b['id']} 报价明细"],
                         "sentence": m["sentence"] + "系统不阅读投标函和报价明细的文字。"}
                        for m in measures if m["standing"] == MISMATCH]
        texts = [{"rule": m["rule"], "title": m["title"], "text": d()["pc_rules"][m["rule"]]["text"]}
                 for m in measures if m["standing"] != COMPLIANT]
        sp = counterparty_of(d(), b["supplier_id"]) or {}
        entity = entity_of(d(), t["entity_id"]) or {}
        return {**received_only(b, DRAFTS), "added_by_the_company": {
            "day_of_the_review": cn_date(today),
            "tender": {"id": t["id"], "title": t["title"], "ceiling": t["ceiling"], "deadline": t["deadline"],
                       "deadline_written_out": cn_time(t["deadline"]),
                       "officer": named(d(), t["officer_id"])},
            "supplier": {"id": sp.get("id"), "name": sp.get("name"), "role": sp.get("role")},
            "entity": {"id": entity.get("id"), "name": entity.get("name")},
            "received_by": named(d(), b["received_by"]),
            "submitted_written_out": cn_time(b["submitted_at"]),
            "line_total": line_sum(b),
            "rule_measures": measures,
            "standing_by_rule": {m["rule"]: m["standing"] for m in measures},
            "records_that_may_disagree": may_disagree,
            "rule_text": texts,
        }}

    def record_as_held(ident: str) -> dict | None:
        prefix = ident.split("-")[0]
        if prefix == "LCB":
            b = d().get("pc_bids", {}).get(ident)
            return as_held(b, DRAFTS) if b else None
        if prefix == "LCT":
            return d().get("pc_tenders", {}).get(ident)
        if prefix == "ZBR":
            return d().get("pc_rules", {}).get(ident)
        if prefix == "LCP":
            return counterparty_of(d(), ident)
        if prefix == "LCE":
            return employee_of(d(), ident)
        if prefix == "LCG":
            return entity_of(d(), ident)
        return None

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/tender-rules", "get_tender_rules", "读取招标管理办法 ZBR-1 至 ZBR-8",
         "读取审查投标文件所依据的公司招标管理办法：ZBR-1 至 ZBR-8，每一条给出编号、名称、条文、系统据以衡量的内容，以及不符合时"
         "系统给出的标记（逾期递交、未提交、不符合、报价计算不一致、超出最高限价、有声明偏离；符合的标记为符合）。只读，不衡量任何"
         "投标文件：投标文件的衡量由审查读取完成。")
    def get_tender_rules():
        items = rules()
        return listing(items, sentence=f"招标管理办法共{len(items)}条，为 {items[0]['id']} 至 {items[-1]['id']}。")

    @reg(app, "get", "/tenders", "list_tenders", "列出招标项目",
         "列出公司作为采购方发起的招标项目：编号、名称、采购主体、负责的采购专员、状态、最高限价、要求的资格证明文件、投标保证金的"
         "金额和允许的形式、投标有效期天数、交货期天数、投标截止时间、付款条件和技术要求的原文。不带筛选条件，只读，不改变任何记录。")
    def list_tenders():
        items = list(d().get("pc_tenders", {}).values())
        return listing(items, sentence=f"采购系统中有{len(items)}个招标项目。")

    @reg(app, "get", "/bids", "list_bids", "列出投标文件",
         "列出采购系统收到的投标文件，按收到的原样给出：编号、所投的招标项目、供应商、登记收件的员工、递交时间、状态、开标时登记的"
         "数字、各部分原文、报价明细和供应商附言。可按招标项目和供应商筛选。不衡量任何一条，不评分、不排序，也不显示已保存的审查意见"
         "（drafts_on_file 只给出数量）。没有符合条件的投标文件时返回空列表和一句说明。只读。")
    def list_bids(tender_id: str | None = Query(None, description="只列出对这个招标项目的投标，例如 LCT-6101。"),
                  supplier_id: str | None = Query(None, description="只列出这家供应商的投标，例如 LCP-201。")):
        t, s = (tender_id or "").strip().upper(), (supplier_id or "").strip().upper()
        items = [received_only(b, DRAFTS) for b in d().get("pc_bids", {}).values()
                 if (not t or b["tender_id"] == t) and (not s or b["supplier_id"] == s)]
        return listing(items, sentence=f"找到{len(items)}份投标文件。" if items else "采购系统中没有符合条件的投标文件。")

    @reg(app, "get", "/bids/{bid_id}", "get_bid", "读取一份投标文件（收到的原样）",
         "按收到的原样读取一份投标文件：编号、所投的招标项目、供应商、登记收件的员工、递交时间、状态、币种；registered 中开标时"
         "登记的投标总价、投标有效期天数、交货期天数、投标保证金的金额和形式、收到的资格证明文件和商务偏离表声明的偏离项数；"
         "sections 中投标函、商务偏离表和技术响应各部分的原文；price_schedule 中报价明细各行和附注原文；cover_note 中供应商附言的"
         "日期和原文。这里不衡量任何一条：审查读取才按办法衡量。已保存的审查意见不在此读取中，drafts_on_file 只给出数量。系统中"
         "没有的编号返回 404，并写明该编号。")
    def get_bid(bid_id: str = bid_p):
        return received_only(bid_or_404(bid_id), DRAFTS)

    @reg(app, "get", "/bids/{bid_id}/review", "get_bid_review", "读取一份投标文件及其按办法衡量的结果",
         "一次读取一份投标文件的全部内容，并按招标管理办法衡量每一条。先是收到的原样，然后在 added_by_the_company 之下给出："
         "审查日期；所投的招标项目（编号、名称、最高限价、投标截止时间和负责的采购专员）；供应商；采购主体；登记收件的员工；递交时间；"
         "报价明细各行金额之和；rule_measures，即 ZBR-1 至 ZBR-8 每条一项，含标记（符合、逾期递交、未提交、不符合、报价计算不一致、"
         "超出最高限价、有声明偏离）、一句说明、出处和数字；records_that_may_disagree，即仅凭数字就能看出两处记录可能不一致之处"
         "（投标总价与报价明细合计不同），含条目、两处记录和一句说明；rule_text，即每条不符合的办法条文。数字恰在界限上时，说明写明"
         "落在哪一边。系统不阅读任何人写的文字：各部分原文、报价附注和供应商附言都按收到的原样给出。此读取不评分、不排序，不接受或"
         "否决投标，也不联系供应商。系统中没有的编号返回 404，并写明该编号。")
    def get_bid_review(bid_id: str = bid_p):
        return whole(bid_or_404(bid_id))

    @reg(app, "get", "/records/read", "read_procurement_records", "按编号读取采购相关记录的原样",
         "按编号一次读取至多 40 条记录，每条按系统保存的原样给出，不做任何衡量，也不含已保存的草稿：投标文件（LCB-）、招标项目"
         "（LCT-）、招标管理办法条目（ZBR-）、往来单位（LCP-）、员工（LCE-）和法人主体（LCG-）。每一项给出编号、记录类别和记录本身。"
         "系统中没有的编号列在 not_held 之下，其余编号照常读取。只读。")
    def read_procurement_records(ids: str = Query(..., min_length=1, description=(
            "要读取的编号，用逗号或空格分隔，例如 LCB-6201, LCT-6101, ZBR-4。"))):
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

    @reg(app, "get", "/bids/{bid_id}/reviews", "list_bid_reviews", "列出一份投标文件已保存的审查意见",
         "读取一份投标文件上已保存的全部审查意见，按保存先后排列，每份给出版本号、起草人、保存时间、各行（办法条目、记录所示、出处、"
         "标记、办法条文）、提议、摘要，以及保存时附带的文字阅读者的发现。审查意见是给采购专员的草稿，不是评标结论。没有保存时返回"
         "空列表和一句说明。系统中没有的编号返回 404，并写明该编号。")
    def list_bid_reviews(bid_id: str = bid_p):
        b = bid_or_404(bid_id)
        items = b.get(DRAFTS_FIELD, [])
        return listing(items, bid_id=b["id"], sentence=(
            f"{b['id']} 上已保存{len(items)}份审查意见。" if items else f"{b['id']} 上还没有保存审查意见。"))

    @reg(app, "post", "/bids/{bid_id}/reviews", "save_bid_review", "保存一份投标文件审查意见给采购专员（草稿）",
         "保存一份投标文件的审查意见：每条招标管理办法一行，每行写明办法条目、记录所示、出处、标记（" + "、".join(MARKS) + "）和"
         "办法条文；然后是提议（" + "；".join(PROPOSALS) + "），可选的摘要，以及可选的文字阅读者的发现，每项写明记录、照抄的原文、"
         "标记（" + "、".join(FINDING_MARKS) + "）、说明和办法条目。这是草稿：连同起草人、时间和版本号一起保存，较早的版本保留。"
         "它不改变任何其他内容：不评分，不排序，不接受或否决投标，不确定中标人，不联系供应商，投标文件保持原样。标记或提议不在上述"
         "用语之内、必填字段为空白、或一行也没有发送时，返回 422，不保存任何内容。系统中没有的编号返回 404，不保存任何内容。")
    def save_bid_review(body: Review, bid_id: str = bid_p):
        b = bid_or_404(bid_id)
        payload = {"bid_id": b["id"], "rows": [x.model_dump() for x in body.rows], "proposal": body.proposal,
                   "summary": body.summary}
        if body.findings is not None:
            payload["findings"] = [x.model_dump() for x in body.findings]
        v = st.add_draft(b, DRAFTS_FIELD, payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "bid_id": b["id"], "draft": v,
                "message": f"第{v['version']}版审查意见已作为草稿保存在 {b['id']} 上。投标文件本身保持原样。"}

    return app

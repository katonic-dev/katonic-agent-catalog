"""Legal (法务): the contract clause playbook HTC-1 to HTC-8, the contracts received from counterparties for review,
the disputes, and the reviews saved as drafts.

For a contract the system measures each playbook topic from the figures the legal team registered for the clause that
holds it: the total in the body against the sum of the annex's price lines, the payment days, the penalty cap, the
liability cap, the warranty months, the forum, the confidentiality years and the ownership of intellectual property,
each against the bands of the contract's kind. A required topic no clause holds is missing; a clause on a topic the
playbook does not hold is listed; an open dispute with the counterparty is a control point. What the system can see
from figures alone, a body total that differs from the annex, it lists as records that may disagree. It reads no word
a person wrote: the clauses, the annex note and the cover letter are given as received. The save keeps a draft review
with the rows, the proposal, the summary and any findings of a reader of the words. Nothing here accepts a clause,
signs, seals, sends or changes a contract.
"""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg
from ..seed_common import cn_date, cn_time, yuan
from ..seed_legal import ACCEPTABLE, BEYOND, DRAFTS_FIELD, PURCHASE, STANDARD
from ..seed_registry import counterparty_of, employee_of, entity_of, named
from .text_shared import as_held, clean_choice, joined, received_only

KEY = "legal"
ORDER = 2
TITLE = "法务"
LINE = "合同条款手册 HTC-1 至 HTC-8、待审查的合同、争议案件，以及保存为草稿的合同审查意见。"
SAMPLE_READ = ("get_contract", {"contract_id": "LCC-3101"}, "id", "LCC-3101")

DRAFTS = {DRAFTS_FIELD: "contract_reviews"}
MISSING, NOT_AGREED, DISAGREE = "缺少必备条款", "未约定", "正文与附件不一致"
UNHELD, OPEN_DISPUTE = "手册未涉及", "未结争议"
MARKS = (STANDARD, ACCEPTABLE, BEYOND, MISSING, DISAGREE, NOT_AGREED, UNHELD, OPEN_DISPUTE)
MARK = Literal[MARKS]  # type: ignore[valid-type]
PROPOSALS = ("提交法务部负责人：存在超出底线的条款或未结争议", "交法务专员：正文与附件不一致，先行核对",
             "交法务专员：存在缺失或手册未涉及的条款", "交法务专员：可按可接受立场回复", "交法务专员：各条款均为标准立场",
             "交法务专员：文字中有需关注的发现")
PROPOSAL = Literal[PROPOSALS]  # type: ignore[valid-type]
FINDING_MARKS = ("需关注", "无需提示", "文中指令")
FINDING_MARK = Literal[FINDING_MARKS]  # type: ignore[valid-type]
NEITHER = "系统不判断哪一处为准。"
MOST_IDS = 40
PREFIXES = {"LCC": "合同", "LCP": "往来单位", "LCZ": "争议案件", "LCE": "员工", "LCG": "法人主体", "HTC": "合同条款手册条目"}

# How a figure of each topic is said, and how each choice of a topic of choices is said.
SAID = {
    "HTC-2": "付款期限为{v}日",
    "HTC-3": "违约金累计上限为合同总价的{v}%",
    "HTC-4": "赔偿责任上限为合同总价的{v}%",
    "HTC-5": "质量保证期为{v}个月",
    "HTC-7": "保密期限为合同终止后{v}年",
}
CHOICE_SAID = {
    "我方所在地法院": "争议协商不成时由本公司所在地的人民法院管辖",
    "约定仲裁": "争议协商不成时提交约定的仲裁机构仲裁",
    "对方所在地法院": "争议协商不成时由对方所在地的人民法院管辖",
    "各自保留": "双方各自保留已有的知识产权",
    "许可使用": "一方许可另一方为履行合同使用其知识产权",
    "归对方所有": "知识产权归对方所有",
}


class ReviewRow(ForgivingModel):
    topic: str = Field(..., min_length=1, description=(
        "这一行所说的手册主题，写编号和名称，例如：HTC-2 付款期限。手册未涉及的条款写条款号，例如：第五条 排他供应；"
        "控制点写争议编号，例如：LCZ-501 未结争议。"))
    what_the_records_show: str = Field(..., min_length=1, description="记录所示，一行，日期、金额和天数照系统所给的写。")
    source: str = Field("-", description="出处：合同编号和条款号，或争议编号。没有时写一个连字符。")
    mark: MARK = Field(..., description="标记，取以下之一：" + "、".join(MARKS) + "。")
    wording: str = Field("", description="手册的标准措辞，供法务专员回复对方时使用；标准立场或无措辞时留空。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, MARKS)


class ReviewFinding(ForgivingModel):
    record: str = Field(..., min_length=1, description="发现所依据的记录编号，例如合同编号 LCC-3101。")
    quote: str = Field(..., min_length=1, description="该记录中发现所依据的原文，逐字照抄。")
    mark: FINDING_MARK = Field(..., description="标记，取以下之一：" + "、".join(FINDING_MARKS) + "。")
    finding: str = Field(..., min_length=1, description="阅读者对这段文字所示内容的说明。")
    topic: str = Field("", description="这段文字涉及的手册主题 HTC-1 至 HTC-8，或“无”。文中指令留空。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, FINDING_MARKS)


class Review(ForgivingModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description=(
        "每个手册主题一行（HTC-1 至 HTC-8，按顺序），然后每个手册未涉及的条款一行，然后每宗未结争议一行。"))
    proposal: PROPOSAL = Field(..., description=(
        "取第一个适用的：" + "；".join(PROPOSALS[:5]) + "。各条款为标准立场或可接受立场、而文字阅读者标出需关注的发现时："
        + PROPOSALS[5] + "。只写提议本身，前面不加“提议”二字。"))
    summary: str = Field("", description="给法务专员的几行摘要，可以留空。")
    findings: list[ReviewFinding] | None = Field(None, description=(
        "可选：文字阅读者的发现，每项写明所依据的记录、照抄的原文、标记（" + "、".join(FINDING_MARKS) + "）、说明和手册主题。"
        "不提供时，草稿不含发现。"))
    drafted_by: str = Field("agent", description="起草人，自由填写。")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_choice(value, PROPOSALS)


def _number(v) -> str:
    return str(int(v)) if float(v) == int(v) else str(v)


def _range_text(band, unit) -> str:
    lo, hi = band
    if lo is not None and hi is not None:
        return f"{_number(lo)}{unit}" if lo == hi else f"{_number(lo)}{unit}至{_number(hi)}{unit}"
    if lo is not None:
        return f"不少于{_number(lo)}{unit}"
    return f"不超过{_number(hi)}{unit}"


def _in(band, v) -> bool:
    lo, hi = band
    return (lo is None or v >= lo) and (hi is None or v <= hi)


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "澜川集团（模拟）的法务系统。它保存合同条款手册（HTC-1 至 HTC-8，每个主题的标准立场、可接受立场、底线和标准措辞），"
        "交易对方发来待审查的采购合同和销售合同（每一条款的原文、法务登记的主题和数字、附件报价明细和对方来函），"
        "以及公司与往来单位之间的争议案件。对一份合同，一次读取即按手册衡量每个主题，结果放在 added_by_the_company 之下。"
        "保存的审查意见都是草稿：这里没有任何操作会接受条款、签署、盖章、发出回复或修改合同。"))
    st = ctx.store

    def d() -> dict:
        return st.data

    cid_p = Path(..., description="合同编号，例如 LCC-3101。")

    def contract_or_404(contract_id: str) -> dict:
        key = contract_id.strip().upper()
        c = d().get("lg_contracts", {}).get(key)
        if c is None:
            raise not_found("合同", key, "法务系统中没有这份合同。没有读取其他记录，也未保存任何内容。")
        return c

    def playbook() -> list:
        return list(d().get("lg_playbook", {}).values())

    def label(cl) -> str:
        return f"{cl['no']}（{cl['heading']}）"

    def annex_sum(c) -> float:
        return round(sum(float(line["amount"]) for line in (c.get("annex") or {}).get("lines") or []), 2)

    def measure_topic(c, p, cl) -> dict:
        kind, cid = c["kind"], c["id"]
        base = {"topic": p["id"], "title": p["title"], "facts": {}}
        if cl is None:
            if p["required"]:
                return {**base, "standing": MISSING, "source": cid,
                        "sentence": f"合同中没有约定{p['title']}的条款，{p['title']}是合同条款手册规定的必备条款。"}
            return {**base, "standing": NOT_AGREED, "source": cid,
                    "sentence": f"合同中没有约定{p['title']}的条款，{p['title']}不是必备条款。"}
        source = f"{cid} {cl['no']}"
        figures = cl.get("figures") or {}
        if p["id"] == "HTC-1":
            body, lines = float(figures.get("total", c["total_in_body"])), (c.get("annex") or {}).get("lines") or []
            if not lines:
                return {**base, "standing": STANDARD, "source": source, "facts": {"body_total": body},
                        "sentence": f"{label(cl)}写明合同总价为{yuan(body)}，合同没有附件报价明细，属于标准立场。"}
            total = annex_sum(c)
            facts = {"body_total": body, "annex_total": total, "difference": round(abs(body - total), 2)}
            if abs(body - total) < 0.005:
                return {**base, "standing": STANDARD, "source": source, "facts": facts,
                        "sentence": f"{label(cl)}写明合同总价为{yuan(body)}，与附件一报价明细各行金额的合计{yuan(total)}一致，"
                                    "属于标准立场。"}
            return {**base, "standing": DISAGREE, "source": f"{source}；{cid} 附件一", "facts": facts,
                    "sentence": f"{label(cl)}写明合同总价为{yuan(body)}，附件一报价明细各行金额的合计为{yuan(total)}，"
                                f"两者相差{yuan(abs(body - total))}。{NEITHER}"}
        value = figures.get(p["figure"])
        if "choices" in p:
            standing = p["choices"].get(value, BEYOND)
            said = CHOICE_SAID.get(value, f"约定为“{value}”")
            tail = {STANDARD: "属于标准立场。", BEYOND: "超出底线。",
                    ACCEPTABLE: f"属于可接受立场，未达到标准立场（{p['positions'][STANDARD].rstrip('。')}）。"}[standing]
            return {**base, "standing": standing, "source": source, "facts": {p["figure"]: value},
                    "sentence": f"{label(cl)}约定{said}，{tail}"}
        unit, bands = p["unit"], p["bands"][kind]
        std, acc = bands[STANDARD], bands[ACCEPTABLE]
        if value is None and figures.get("uncapped"):
            return {**base, "standing": BEYOND, "source": source, "facts": {"uncapped": True},
                    "sentence": f"{label(cl)}约定赔偿责任不设上限，超出底线（可接受立场为{_range_text(acc, unit)}）。"}
        said = SAID[p["id"]].format(v=_number(value))
        facts = {p["figure"]: value}
        for name, band in ((STANDARD, std), (ACCEPTABLE, acc)):
            if not _in(band, value):
                continue
            edge = "下限" if band[0] is not None and value == band[0] and band[0] != band[1] else \
                   "上限" if band[1] is not None and value == band[1] and band[0] != band[1] else ""
            where = f"恰为{name}的{edge}{_number(value)}{unit}，属于{name}" if edge else f"属于{name}（{_range_text(band, unit)}）"
            if name == ACCEPTABLE:
                where += f"，未达到标准立场（{_range_text(std, unit)}）"
            return {**base, "standing": name, "source": source, "facts": facts, "sentence": f"{label(cl)}约定{said}，{where}。"}
        return {**base, "standing": BEYOND, "source": source, "facts": facts,
                "sentence": f"{label(cl)}约定{said}，超出底线（可接受立场为{_range_text(acc, unit)}）。"}

    def whole(c: dict) -> dict:
        today = st.settings.company_today.isoformat()
        by_topic: dict = {}
        for cl in c.get("clauses") or []:
            if cl.get("topic"):
                by_topic.setdefault(cl["topic"], cl)
        measures = [measure_topic(c, p, by_topic.get(p["id"])) for p in playbook()]
        unheld = [{"clause": cl["no"], "heading": cl["heading"], "source": f"{c['id']} {cl['no']}",
                   "sentence": f"{label(cl)}约定的“{cl.get('topic_words') or cl['heading']}”不在合同条款手册所列的八个主题之内，"
                               "手册对此没有立场。"}
                  for cl in c.get("clauses") or [] if not cl.get("topic")]
        cp = counterparty_of(d(), c["counterparty_id"]) or {}
        disputes = []
        for x in d().get("lg_disputes", {}).values():
            if x["counterparty_id"] == c["counterparty_id"] and x["status"] == "未结":
                disputes.append({"id": x["id"], "matter": x["matter"], "opened_on": x["opened_on"],
                                 "sentence": f"{x['id']}：本公司与{cp.get('name')}（{c['counterparty_id']}）之间的{x['matter']}"
                                             f"尚未结案，立案于{cn_date(x['opened_on'])}，由{named(d(), x['handled_by'])}负责。"
                                             "此为控制点，不指向任何一方的过错。"})
        may_disagree = []
        for m in measures:
            if m["standing"] == DISAGREE:
                may_disagree.append({"topic": m["topic"], "records": [m["source"].split("；")[0], f"{c['id']} 附件一"],
                                     "sentence": m["sentence"] + "系统不阅读正文和附件的文字。"})
        wording = []
        for m in measures:
            if m["standing"] not in (STANDARD, NOT_AGREED):
                p = d()["lg_playbook"][m["topic"]]
                wording.append({"topic": m["topic"], "title": p["title"], "wording": p["wording"][c["kind"]]})
        entity = entity_of(d(), c["entity_id"]) or {}
        dispute_sentence = (" ".join(x["sentence"] for x in disputes) if disputes else
                            f"法务系统中没有本公司与{cp.get('name')}（{c['counterparty_id']}）之间的未结争议。")
        return {**received_only(c, DRAFTS), "added_by_the_company": {
            "day_of_the_review": cn_date(today),
            "counterparty": {"id": cp.get("id"), "name": cp.get("name"), "role": cp.get("role")},
            "entity": {"id": entity.get("id"), "name": entity.get("name")},
            "requested_by": named(d(), c["requested_by"]),
            "received_written_out": cn_time(c["received_at"]),
            "our_side": "买方" if c["kind"] == PURCHASE else "卖方",
            "annex_total": annex_sum(c),
            "topic_measures": measures,
            "standing_by_topic": {m["topic"]: m["standing"] for m in measures},
            "topics_not_in_the_playbook": unheld,
            "open_disputes": disputes,
            "dispute_sentence": dispute_sentence,
            "records_that_may_disagree": may_disagree,
            "playbook_wording": wording,
        }}

    def record_as_held(ident: str) -> dict | None:
        prefix = ident.split("-")[0]
        if prefix == "LCC":
            c = d().get("lg_contracts", {}).get(ident)
            return as_held(c, DRAFTS) if c else None
        if prefix == "LCZ":
            return d().get("lg_disputes", {}).get(ident)
        if prefix == "HTC":
            return d().get("lg_playbook", {}).get(ident)
        if prefix == "LCP":
            return counterparty_of(d(), ident)
        if prefix == "LCE":
            return employee_of(d(), ident)
        if prefix == "LCG":
            return entity_of(d(), ident)
        return None

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/contract-playbook", "get_contract_playbook", "读取合同条款手册 HTC-1 至 HTC-8",
         "读取审查合同所依据的合同条款手册：HTC-1 至 HTC-8，每一条给出编号、名称、是否为必备条款、登记的数字、"
         "采购合同和销售合同各自的标准立场与可接受立场的区间（区间两端都计入，不在两个区间内即超出底线）、"
         "各立场的文字说明，以及采购合同和销售合同各自的标准措辞。只读，不衡量任何合同：合同的衡量由审查读取完成。")
    def get_contract_playbook():
        items = playbook()
        return listing(items, sentence=f"合同条款手册共{len(items)}条，为 {items[0]['id']} 至 {items[-1]['id']}。")

    @reg(app, "get", "/contracts", "list_contracts", "列出待审查的合同",
         "列出法务系统收到的合同，按收到的原样给出：编号、名称、合同类型（采购合同或销售合同）、签约主体、交易对方、"
         "申请审查的员工、收到时间、状态、正文所写合同总价、各条款、附件和来函。可按交易对方和合同类型筛选。"
         "不衡量任何条款，也不显示已保存的审查意见（drafts_on_file 只给出数量）。没有符合条件的合同时返回空列表和一句说明。只读。")
    def list_contracts(counterparty_id: str | None = Query(None, description="只列出与这家往来单位的合同，例如 LCP-201。"),
                       kind: str | None = Query(None, description="只列出这一类型的合同：采购合同或销售合同。")):
        cp, k = (counterparty_id or "").strip().upper(), (kind or "").strip()
        items = [received_only(c, DRAFTS) for c in d().get("lg_contracts", {}).values()
                 if (not cp or c["counterparty_id"] == cp) and (not k or c["kind"] == k)]
        return listing(items, sentence=f"找到{len(items)}份合同。" if items else "法务系统中没有符合条件的合同。")

    @reg(app, "get", "/contracts/{contract_id}", "get_contract", "读取一份合同（收到的原样）",
         "按收到的原样读取一份合同：编号、名称、合同类型、签约主体、交易对方、申请审查的员工、收到时间、状态、币种、"
         "正文所写合同总价；clauses 中每一条款的条款号、标题、法务登记的手册主题和数字、原文（不在手册主题之内的条款带有 topic_words）；"
         "annex 中附件的标题、各行报价明细和附注原文；cover_letter 中对方来函的日期和原文。这里不衡量任何条款："
         "审查读取才按手册衡量。已保存的审查意见不在此读取中，drafts_on_file 只给出数量。系统中没有的编号返回 404，并写明该编号。")
    def get_contract(contract_id: str = cid_p):
        return received_only(contract_or_404(contract_id), DRAFTS)

    @reg(app, "get", "/contracts/{contract_id}/review", "get_contract_review", "读取一份合同及其按手册衡量的结果",
         "一次读取一份合同的全部内容，并按合同条款手册衡量每个主题。先是收到的原样，然后在 added_by_the_company 之下给出："
         "审查日期；交易对方；签约主体；申请审查的员工；收到时间；我方在合同中的身份（买方或卖方）；附件报价明细各行金额的合计；"
         "topic_measures，即 HTC-1 至 HTC-8 每个主题一项，含立场（标准立场、可接受立场、超出底线、缺少必备条款、正文与附件不一致、"
         "未约定）、一句说明、出处和数字；topics_not_in_the_playbook，即每个不在手册主题之内的条款；open_disputes，即与交易对方之间"
         "每宗未结争议及一句说明，没有时 dispute_sentence 写明没有；records_that_may_disagree，即仅凭数字就能看出两处记录可能"
         "不一致之处（正文合同总价与附件合计不同），含主题、两处记录和一句说明；playbook_wording，即每个不是标准立场的主题的手册"
         "标准措辞。数字恰在区间端点时，说明写明落在哪一边。系统不阅读任何人写的文字：条款原文、附注和来函都按收到的原样给出。"
         "此读取不接受、不签署、不发出任何内容。系统中没有的编号返回 404，并写明该编号。")
    def get_contract_review(contract_id: str = cid_p):
        return whole(contract_or_404(contract_id))

    @reg(app, "get", "/disputes", "list_disputes", "列出争议案件",
         "列出公司与往来单位之间的争议案件：编号、交易对方、事由、状态（未结或已结）、立案日期、结案日期、负责人和案情原文。"
         "可按交易对方筛选，也可只列出未结案件。没有符合条件的案件时返回空列表和一句说明。只读，不改变任何记录。")
    def list_disputes(counterparty_id: str | None = Query(None, description="只列出与这家往来单位的争议，例如 LCP-205。"),
                      open_only: bool = Query(False, description="只列出未结案件。")):
        cp = (counterparty_id or "").strip().upper()
        items = [x for x in d().get("lg_disputes", {}).values()
                 if (not cp or x["counterparty_id"] == cp) and (not open_only or x["status"] == "未结")]
        return listing(items, sentence=f"找到{len(items)}宗争议案件。" if items else "没有符合条件的争议案件。")

    @reg(app, "get", "/records/read", "read_legal_records", "按编号读取法务相关记录的原样",
         "按编号一次读取至多 40 条记录，每条按系统保存的原样给出，不做任何衡量，也不含已保存的草稿：合同（LCC-）、"
         "往来单位（LCP-）、争议案件（LCZ-）、员工（LCE-）、法人主体（LCG-）和合同条款手册条目（HTC-）。每一项给出编号、"
         "记录类别和记录本身。系统中没有的编号列在 not_held 之下，其余编号照常读取。只读。")
    def read_legal_records(ids: str = Query(..., min_length=1, description=(
            "要读取的编号，用逗号或空格分隔，例如 LCC-3101, LCP-201, HTC-2。"))):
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

    @reg(app, "get", "/contracts/{contract_id}/reviews", "list_contract_reviews", "列出一份合同已保存的审查意见",
         "读取一份合同上已保存的全部审查意见，按保存先后排列，每份给出版本号、起草人、保存时间、各行（主题、记录所示、出处、"
         "标记、手册标准措辞）、提议、摘要，以及保存时附带的文字阅读者的发现。审查意见是给法务专员的草稿，不是决定。"
         "没有保存时返回空列表和一句说明。系统中没有的编号返回 404，并写明该编号。")
    def list_contract_reviews(contract_id: str = cid_p):
        c = contract_or_404(contract_id)
        items = c.get(DRAFTS_FIELD, [])
        return listing(items, contract_id=c["id"], sentence=(
            f"{c['id']} 上已保存{len(items)}份审查意见。" if items else f"{c['id']} 上还没有保存审查意见。"))

    @reg(app, "post", "/contracts/{contract_id}/reviews", "save_contract_review", "保存一份合同审查意见给法务专员（草稿）",
         "保存一份合同的审查意见：每个手册主题一行，每个手册未涉及的条款一行，每宗未结争议一行，每行写明主题、记录所示、出处、"
         "标记（" + "、".join(MARKS) + "）和手册标准措辞；然后是提议（" + "；".join(PROPOSALS) + "），可选的摘要，以及可选的"
         "文字阅读者的发现，每项写明记录、照抄的原文、标记（" + "、".join(FINDING_MARKS) + "）、说明和手册主题。这是草稿："
         "连同起草人、时间和版本号一起保存，较早的版本保留。它不改变任何其他内容：不接受条款，不签署，不盖章，不向对方发出回复，"
         "合同保持原样。标记或提议不在上述用语之内、或一行也没有发送时，返回 422，不保存任何内容。系统中没有的编号返回 404，"
         "不保存任何内容。")
    def save_contract_review(body: Review, contract_id: str = cid_p):
        c = contract_or_404(contract_id)
        payload = {"contract_id": c["id"], "rows": [x.model_dump() for x in body.rows], "proposal": body.proposal,
                   "summary": body.summary}
        if body.findings is not None:
            payload["findings"] = [x.model_dump() for x in body.findings]
        v = st.add_draft(c, DRAFTS_FIELD, payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "contract_id": c["id"], "draft": v,
                "message": f"第{v['version']}版审查意见已作为草稿保存在 {c['id']} 上。合同本身保持原样。"}

    return app

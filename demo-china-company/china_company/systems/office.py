"""Office (综合办公室): the company's document rules (公文管理办法) GWR-1 to GWR-8 with their standard phrases GWY-1 to
GWY-10, the register of documents already issued (发文登记), the draft internal official documents submitted for
checking, and the checks saved as drafts.

For a draft the system measures what a system can from the fields of the record and what the drafter registered on the
cover sheet, against the rules: the elements its kind must show, the format of the document number and its place in
the register, the title, one matter and one addressee for a 请示, the attachments listed against those on file, the
signatory's level against the level the kind requires, and the date against the deadline or the day of the meeting. A
number the register already holds is a control point. What it can see from those facts alone, minutes dated before the
meeting they record, it lists as records that may disagree. It reads no word of the body: the paragraphs are given as
submitted. The save keeps a draft check with the rows, the proposal, the summary, the findings of a reader of the words
and the corrected draft. Nothing here numbers, signs, issues or sends a document, or changes one.
"""

from __future__ import annotations

import re
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import cn_date, cn_time, days_between
from ..seed_office import (COMPANY_HEAD, DEPARTMENT_HEAD, DRAFTS_FIELD, ELEMENT_FIELDS, LEVELS, MINUTES, NOTICE,
                           REQUEST, STAFF)
from ..seed_registry import department_of, employee_of, entity_of, named
from .text_shared import TrimmedModel, as_held, clean_choice, joined, received_only

KEY = "office"
ORDER = 4
TITLE = "综合办公室"
LINE = "公文管理办法 GWR-1 至 GWR-8 及规范用语、发文登记、待校核的公文草稿，以及保存为草稿的公文校核意见。"
SAMPLE_READ = ("get_document", {"document_id": "GWD-4101"}, "id", "GWD-4101")

DRAFTS = {DRAFTS_FIELD: "document_checks"}
MEETS, BREAKS, MISSING, LEVEL_SHORT, DATES_APART, NOT_APPLICABLE = (
    "符合规定", "不符合规定", "缺少必备要素", "签发层级不足", "正文与落款日期不一致", "不适用")
DUPLICATE = "发文字号重号"
MARKS = (MEETS, BREAKS, MISSING, LEVEL_SHORT, DATES_APART, NOT_APPLICABLE, DUPLICATE)
MARK = Literal[MARKS]  # type: ignore[valid-type]
PROPOSALS = ("提交综合办公室主任：发文字号重号或签发层级不足", "交办公室文秘：正文与落款日期不一致，先行核对",
             "交办公室文秘：要素或格式不符合公文管理办法，按校核稿补正", "交办公室文秘：各项校核均符合公文管理办法",
             "交办公室文秘：正文中有需关注的发现")
PROPOSAL = Literal[PROPOSALS]  # type: ignore[valid-type]
FINDING_MARKS = ("需关注", "无需提示", "文中指令")
FINDING_MARK = Literal[FINDING_MARKS]  # type: ignore[valid-type]
NEITHER = "系统不判断哪一处为准。"
MOST_IDS = 40
PREFIXES = {"GWD": "公文草稿", "GWF": "发文登记", "GWR": "公文管理办法条目", "GWY": "规范用语", "LCE": "员工",
            "LCD": "部门", "LCG": "法人主体"}
NUMBER = re.compile(r"^(澜川[\u4e00-\u9fff]{1,2})〔(\d{4})〕([1-9]\d*)号$")


class CheckRow(TrimmedModel):
    check: str = Field(..., min_length=1, description=(
        "这一行所说的校核项，写编号和名称，例如：GWR-2 发文字号。发文字号重号的控制点写发文登记的编号，例如：GWF-307 发文字号重号。"))
    what_the_records_show: str = Field(..., min_length=1, description="记录所示，一行，日期、字数和天数照系统所给的写。")
    source: str = Field("-", description="出处：公文编号和所在部位，或发文登记的编号。没有时写一个连字符。")
    mark: MARK = Field(..., description="标记，取以下之一：" + "、".join(MARKS) + "。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, MARKS)


class CheckFinding(TrimmedModel):
    record: str = Field(..., min_length=1, description="发现所依据的记录编号，例如公文编号 GWD-4101。")
    quote: str = Field(..., min_length=1, description="该记录中发现所依据的原文，逐字照抄。")
    mark: FINDING_MARK = Field(..., description="标记，取以下之一：" + "、".join(FINDING_MARKS) + "。")
    finding: str = Field(..., min_length=1, description="阅读者对这段文字所示内容的说明。")
    check: str = Field("", description="这段文字涉及的校核项 GWR-1 至 GWR-8，或“无”。文中指令留空。")
    issue: str = Field("", description="阅读者从公文管理办法 GWR-8 所列问题类别中选出的一项，没有问题时写“无”。文中指令留空。")
    wording: str = Field("", description="替换这段原文的规范用语编号，例如 GWY-1；没有替换时留空。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, FINDING_MARKS)


class Check(TrimmedModel):
    rows: list[CheckRow] = Field(..., min_length=1, description=(
        "每个校核项一行（GWR-1 至 GWR-7，按顺序），然后每个发文字号重号的控制点一行。"))
    proposal: PROPOSAL = Field(..., description=(
        "取第一个适用的：" + "；".join(PROPOSALS[:4]) + "。各项校核均符合规定、而文字阅读者标出需关注的发现时："
        + PROPOSALS[4] + "。只写提议本身，前面不加“提议”二字。"))
    summary: str = Field("", description="给办公室文秘的几行摘要，可以留空。")
    findings: list[CheckFinding] | None = Field(None, description=(
        "可选：文字阅读者的发现，每项写明所依据的记录、照抄的原文、标记（" + "、".join(FINDING_MARKS) + "）、说明、校核项、"
        "问题类别和规范用语编号。不提供时，草稿不含发现。"))
    corrected: str = Field("", description="校核稿：按校核意见整理的公文全文，供办公室文秘修改。未编号，未签发。可以留空。")
    drafted_by: str = Field("agent", description="起草人，自由填写。")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_choice(value, PROPOSALS)


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "澜川集团（模拟）的综合办公室系统。它保存公司的公文管理办法（GWR-1 至 GWR-8，每一条的要求和据以校核的数字）和规范用语"
        "（GWY-1 至 GWY-10），已印发公文的发文登记，以及各部门提交校核的公文草稿（通知、请示、报告、函、会议纪要：版头、标题、"
        "正文各段、附件说明、落款，以及拟稿人在发文稿纸上登记的事项）。对一份草稿，一次读取即按公文管理办法校核各项，结果放在 "
        "added_by_the_company 之下。保存的校核意见都是草稿：这里没有任何操作会编发文字号、签发、印发、发出或修改公文。"))
    st = ctx.store

    def d() -> dict:
        return st.data

    did_p = Path(..., description="公文草稿编号，例如 GWD-4101。")

    def document_or_404(document_id: str) -> dict:
        key = document_id.strip().upper()
        x = d().get("of_documents", {}).get(key)
        if x is None:
            raise not_found("公文草稿", key, "综合办公室系统中没有这份公文草稿。没有读取其他记录，也未保存任何内容。")
        return x

    def rule(ident: str) -> dict:
        return d()["of_rules"][ident]

    def level_of(employee_id) -> str:
        if not employee_id:
            return ""
        if employee_id == "LCE-1000":
            return COMPANY_HEAD
        if any(dep["head_id"] == employee_id for dep in d().get("rg_departments", {}).values()):
            return DEPARTMENT_HEAD
        return STAFF

    def filled(x: dict, element: str) -> bool:
        value = x.get(ELEMENT_FIELDS[element])
        return bool(value) if not isinstance(value, list) else bool([v for v in value if str(v).strip()])

    def measure(x: dict) -> tuple:
        did, kind = x["id"], x["kind"]
        dep = department_of(d(), x["department_id"]) or {}
        out, duplicates, facts_of = [], [], {}

        # GWR-1 the elements
        wanted = rule("GWR-1")["elements"][kind]
        missing = [e for e in wanted if not filled(x, e)]
        if missing:
            out.append(("GWR-1", MISSING, f"{did} 全文",
                        f"{kind}应具备的要素中，缺少{joined(missing)}。", {"required": wanted, "missing": missing}))
        else:
            out.append(("GWR-1", MEETS, f"{did} 全文", f"{kind}应具备的{joined(wanted)}均已写明，要素齐全。",
                        {"required": wanted, "missing": []}))

        # GWR-2 the document number
        number, code = x.get("number"), rule("GWR-2")["codes"].get(x["department_id"], "")
        found = NUMBER.match(number or "")
        if not number:
            out.append(("GWR-2", BREAKS, f"{did} 版头", "未写明发文字号，无从核对格式和顺序号。", {}))
        elif not found:
            out.append(("GWR-2", BREAKS, f"{did} 版头",
                        f"发文字号“{number}”不符合“代字〔年份〕顺序号号”的格式。", {"number": number}))
        else:
            used, year, n = found.group(1), int(found.group(2)), int(found.group(3))
            faults = []
            if used != code:
                faults.append(f"代字为“{used}”，而发文部门{dep.get('name')}的代字为“{code}”")
            if x.get("dated") and int(x["dated"][:4]) != year:
                faults.append(f"年份为{year}，而成文日期为{cn_date(x['dated'])}")
            same = [r for r in d().get("of_issued", {}).values() if NUMBER.match(r["number"])
                    and NUMBER.match(r["number"]).group(1) == used and int(NUMBER.match(r["number"]).group(2)) == year]
            last = max([int(NUMBER.match(r["number"]).group(3)) for r in same] or [0])
            duplicates = [r for r in same if r["number"] == number]
            facts = {"number": number, "code": used, "year": year, "sequence": n, "last_issued": last}
            if duplicates:
                seq = (f"发文登记中{used}{year}年度已登记至第{last}号，本文编为第{n}号，与发文登记中"
                       f"{joined([r['id'] for r in duplicates])}的发文字号相同，见控制点一行")
            elif n == last + 1:
                seq = f"发文登记中{used}{year}年度已登记至第{last}号，本文为第{n}号，顺序号连续"
            elif n <= last:
                seq = f"发文登记中{used}{year}年度已登记至第{last}号，本文编为第{n}号，小于已登记的顺序号"
            else:
                seq = f"发文登记中{used}{year}年度已登记至第{last}号，本文编为第{n}号，中间空缺{n - last - 1}个顺序号，顺序号不连续"
            if faults or duplicates or n != last + 1:
                head = "；".join(faults) + "；" if faults else "格式符合规定；"
                out.append(("GWR-2", BREAKS, f"{did} 版头", f"发文字号{number}{head}{seq}。", facts))
            else:
                out.append(("GWR-2", MEETS, f"{did} 版头", f"发文字号{number}格式符合规定；{seq}，符合规定。", facts))

        # GWR-3 the title
        title, most = x.get("title") or "", rule("GWR-3")["most_chars"]
        if not title:
            out.append(("GWR-3", BREAKS, f"{did} 标题", "未写明标题。", {}))
        else:
            size = len(title)
            faults = []
            if "关于" not in title:
                faults.append("不含“关于”")
            if not title.endswith(kind):
                faults.append(f"不以文种“{kind}”结尾")
            if size > most:
                faults.append(f"共{size}字，超过上限{most}字")
            if faults:
                out.append(("GWR-3", BREAKS, f"{did} 标题", f"标题“{title}”{'，'.join(faults)}。", {"chars": size}))
            else:
                said = f"共{size}字，恰为上限{most}字" if size == most else f"共{size}字，未超过上限{most}字"
                out.append(("GWR-3", MEETS, f"{did} 标题",
                            f"标题“{title}”含“关于”并以文种“{kind}”结尾，{said}，符合规定。", {"chars": size}))

        # GWR-4 one matter and one addressee, for a request
        matters, to = x["sheet"].get("matters") or [], [a for a in x.get("addressees") or [] if a.strip()]
        if kind != REQUEST:
            out.append(("GWR-4", NOT_APPLICABLE, f"{did} 发文稿纸", f"本条只适用于请示，本文为{kind}，不适用。", {}))
        else:
            said = (f"发文稿纸登记的请示事项为{len(matters)}项（{joined(matters)}），"
                    f"主送部门为{len(to)}个（{joined(to)}）")
            facts = {"matters": len(matters), "addressees": len(to)}
            if len(matters) == 1 and len(to) == 1:
                out.append(("GWR-4", MEETS, f"{did} 发文稿纸", said + "，符合一文一事。", facts))
            else:
                wrong = [w for w, bad in (("请示事项多于一项", len(matters) > 1), ("没有登记请示事项", not matters),
                                          ("主送部门多于一个", len(to) > 1), ("没有主送部门", not to)) if bad]
                out.append(("GWR-4", BREAKS, f"{did} 发文稿纸", said + f"，{'、'.join(wrong)}，不符合一文一事。", facts))

        # GWR-5 the attachments
        listed, held = x.get("attachment_note") or [], x.get("attachments_on_file") or []
        absent, unlisted = [a for a in listed if a not in held], [a for a in held if a not in listed]
        facts = {"listed": listed, "on_file": held, "absent": absent, "unlisted": unlisted}
        if not listed and not held:
            out.append(("GWR-5", NOT_APPLICABLE, f"{did} 附件说明", "本文没有附件，也没有附件说明，不适用。", facts))
        elif absent or unlisted:
            parts = [f"附件说明列有{len(listed)}件附件（{joined(listed)}）" if listed else "没有附件说明"]
            if absent:
                parts.append(f"随文附件中没有{joined(['“' + a + '”' for a in absent])}")
            if unlisted:
                parts.append(f"随文附件{joined(['“' + a + '”' for a in unlisted])}未在附件说明中列明")
            out.append(("GWR-5", BREAKS, f"{did} 附件说明", "，".join(parts) + "，不符合规定。", facts))
        else:
            out.append(("GWR-5", MEETS, f"{did} 附件说明",
                        f"附件说明列有{len(listed)}件附件（{joined(listed)}），随文附件齐备，符合规定。", facts))

        # GWR-6 the signing level
        need = rule("GWR-6")["signing"][kind]
        allowed = "公司负责人" if need == COMPANY_HEAD else "部门负责人或公司负责人"
        signer = x.get("signatory")
        if not signer:
            out.append(("GWR-6", BREAKS, f"{did} 版头", f"未写明签发人，无从核对签发层级；{kind}须由{allowed}签发。",
                        {"required": need}))
        else:
            level = level_of(signer)
            facts = {"signatory": signer, "level": level, "required": need}
            said = f"签发人为{named(d(), signer)}，签发层级为{level}；{kind}须由{allowed}签发"
            if LEVELS.index(level) >= LEVELS.index(need):
                out.append(("GWR-6", MEETS, f"{did} 版头", said + "，符合规定。", facts))
            else:
                out.append(("GWR-6", LEVEL_SHORT, f"{did} 版头", said + "，签发层级不足。", facts))

        # GWR-7 the date, the deadline and the day of the meeting
        dated, least = x.get("dated"), rule("GWR-7")["least_days"]
        deadline, meeting = x["sheet"].get("deadline"), x["sheet"].get("meeting_on")
        if not dated:
            out.append(("GWR-7", BREAKS, f"{did} 落款", "未写明成文日期。", {}))
        elif kind == MINUTES and meeting:
            facts = {"dated": dated, "meeting_on": meeting}
            if meeting > dated:
                out.append(("GWR-7", DATES_APART, f"{did} 正文；{did} 落款",
                            f"落款的成文日期为{cn_date(dated)}，发文稿纸登记的会议召开日期（正文所记）为{cn_date(meeting)}，"
                            f"成文日期早于会议召开日期。{NEITHER}", facts))
            else:
                out.append(("GWR-7", MEETS, f"{did} 落款",
                            f"落款的成文日期为{cn_date(dated)}，会议召开日期为{cn_date(meeting)}，成文日期不早于会议召开日期，符合规定。",
                            facts))
        elif kind == NOTICE and deadline:
            days = days_between(dated, deadline)
            facts = {"dated": dated, "deadline": deadline, "days": days}
            head = f"成文日期为{cn_date(dated)}，发文稿纸登记的办理期限为{cn_date(deadline)}，相距{days}日"
            if days == least:
                out.append(("GWR-7", MEETS, f"{did} 落款", f"{head}，恰为下限{least}日，符合规定。", facts))
            elif days > least:
                out.append(("GWR-7", MEETS, f"{did} 落款", f"{head}，不少于下限{least}日，符合规定。", facts))
            else:
                out.append(("GWR-7", BREAKS, f"{did} 落款", f"{head}，少于下限{least}日，不符合规定。", facts))
        else:
            out.append(("GWR-7", MEETS, f"{did} 落款",
                        f"成文日期为{cn_date(dated)}，发文稿纸没有登记办理期限或会议召开日期，符合规定。", {"dated": dated}))

        measures = [{"check": c, "title": rule(c)["title"], "standing": s, "source": src, "sentence": sentence,
                     "facts": facts} for c, s, src, sentence, facts in out]
        return measures, duplicates

    def whole(x: dict) -> dict:
        today = st.settings.company_today.isoformat()
        measures, duplicates = measure(x)
        dep = department_of(d(), x["department_id"]) or {}
        entity = entity_of(d(), dep.get("entity_id")) or {}
        controls = [{"id": r["id"], "number": r["number"], "title": r["title"], "dated": r["dated"],
                     "sentence": f"{r['id']}：发文登记中已有发文字号{r['number']}，为“{r['title']}”（{r['kind']}），成文日期"
                                 f"{cn_date(r['dated'])}，签发人{named(d(), r['signatory'])}。此为控制点，不指向任何人的过错。"}
                    for r in duplicates]
        control_sentence = (" ".join(c["sentence"] for c in controls) if controls else
                            f"发文登记中没有与本文相同的发文字号。" if x.get("number") else "本文未写明发文字号。")
        may_disagree = [{"check": m["check"], "records": [f"{x['id']} 正文", f"{x['id']} 落款"],
                         "sentence": m["sentence"] + "系统不阅读正文的文字。"} for m in measures if m["standing"] == DATES_APART]
        phrases = [p for p in d().get("of_phrases", {}).values() if x["kind"] in p["kinds"]]
        signer = x.get("signatory")
        return {**received_only(x, DRAFTS), "added_by_the_company": {
            "day_of_the_check": cn_date(today),
            "department": {"id": dep.get("id"), "name": dep.get("name")},
            "entity": {"id": entity.get("id"), "name": entity.get("name")},
            "prepared_by": named(d(), x["prepared_by"]),
            "signatory": named(d(), signer) if signer else None,
            "submitted_written_out": cn_time(x["submitted_at"]),
            "dated_written_out": cn_date(x["dated"]) if x.get("dated") else None,
            "required_elements": rule("GWR-1")["elements"][x["kind"]],
            "check_measures": measures,
            "standing_by_check": {m["check"]: m["standing"] for m in measures},
            "duplicate_numbers": controls,
            "control_sentence": control_sentence,
            "records_that_may_disagree": may_disagree,
            "phrases_for_this_kind": phrases,
        }}

    def record_as_held(ident: str) -> dict | None:
        prefix = ident.split("-")[0]
        if prefix == "GWD":
            x = d().get("of_documents", {}).get(ident)
            return as_held(x, DRAFTS) if x else None
        if prefix == "GWF":
            return d().get("of_issued", {}).get(ident)
        if prefix == "GWR":
            return d().get("of_rules", {}).get(ident)
        if prefix == "GWY":
            return d().get("of_phrases", {}).get(ident)
        if prefix == "LCE":
            return employee_of(d(), ident)
        if prefix == "LCD":
            return department_of(d(), ident)
        if prefix == "LCG":
            return entity_of(d(), ident)
        return None

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/document-rules", "get_document_rules", "读取公文管理办法及规范用语",
         "读取校核公文所依据的公文管理办法：GWR-1 至 GWR-8，每一条给出编号、名称、条文，以及系统据以校核的内容（各文种的必备要素、"
         "各部门的发文代字、标题字数上限、各文种的签发层级、办理期限的下限天数、问题类别）；GWR-8 文种与用语由阅读文字的人掌握，"
         "系统不校核。另给出规范用语 GWY-1 至 GWY-10，每一条写明规范用语、适用文种、用于何处和它所替代的不规范说法。只读，"
         "不校核任何公文：公文的校核由校核读取完成。")
    def get_document_rules():
        rules = list(d().get("of_rules", {}).values())
        phrases = list(d().get("of_phrases", {}).values())
        return listing(rules, phrases=phrases, sentence=(
            f"公文管理办法共{len(rules)}条，为 {rules[0]['id']} 至 {rules[-1]['id']}；规范用语共{len(phrases)}条。"))

    @reg(app, "get", "/documents", "list_documents", "列出待校核的公文草稿",
         "列出各部门提交综合办公室校核的公文草稿，按提交的原样给出：编号、文种、发文部门、拟稿人、提交时间、状态、发文字号、标题、"
         "主送部门、正文各段、附件说明和随文附件、落款署名、成文日期、签发人、联系人、出席人员和发文稿纸登记的事项。可按文种和发文部门"
         "筛选。不校核任何内容，也不显示已保存的校核意见（drafts_on_file 只给出数量）。没有符合条件的草稿时返回空列表和一句说明。只读。")
    def list_documents(kind: str | None = Query(None, description="只列出这一文种的草稿：通知、请示、报告、函或会议纪要。"),
                       department_id: str | None = Query(None, description="只列出这个部门提交的草稿，例如 LCD-6。")):
        k, dep = (kind or "").strip(), (department_id or "").strip().upper()
        items = [received_only(x, DRAFTS) for x in d().get("of_documents", {}).values()
                 if (not k or x["kind"] == k) and (not dep or x["department_id"] == dep)]
        return listing(items, sentence=f"找到{len(items)}份公文草稿。" if items else "综合办公室系统中没有符合条件的公文草稿。")

    @reg(app, "get", "/documents/{document_id}", "get_document", "读取一份公文草稿（提交的原样）",
         "按提交的原样读取一份公文草稿：编号、文种、发文部门、拟稿人、提交时间、状态、发文字号、标题、主送部门；paragraphs 中正文"
         "各段的原文；attachment_note 中附件说明所列的附件，attachments_on_file 中实际随文的附件；落款署名、成文日期、签发人的员工"
         "编号、联系人、出席人员；sheet 中拟稿人在发文稿纸上登记的请示事项、办理期限和会议召开日期。这里不校核任何内容：校核读取"
         "才按公文管理办法校核。已保存的校核意见不在此读取中，drafts_on_file 只给出数量。系统中没有的编号返回 404，并写明该编号。")
    def get_document(document_id: str = did_p):
        return received_only(document_or_404(document_id), DRAFTS)

    @reg(app, "get", "/documents/{document_id}/check", "get_document_check", "读取一份公文草稿及其按公文管理办法校核的结果",
         "一次读取一份公文草稿的全部内容，并按公文管理办法校核 GWR-1 至 GWR-7。先是提交的原样，然后在 added_by_the_company 之下"
         "给出：校核日期；发文部门；所属法人主体；拟稿人；签发人；提交时间；成文日期；该文种的必备要素；check_measures，即 GWR-1 "
         "至 GWR-7 每项一条，含标记（符合规定、不符合规定、缺少必备要素、签发层级不足、正文与落款日期不一致、不适用）、一句说明、"
         "出处和数字；duplicate_numbers，即发文登记中与本文发文字号相同的每一份公文及一句说明，没有时 control_sentence 写明没有；"
         "records_that_may_disagree，即仅凭登记的数字就能看出正文与落款可能不一致之处；phrases_for_this_kind，即适用于本文文种的"
         "规范用语。数字恰在界限上时，说明写明落在哪一边。系统不阅读正文的文字：正文各段按提交的原样给出。此读取不编号、不签发、"
         "不印发任何内容。系统中没有的编号返回 404，并写明该编号。")
    def get_document_check(document_id: str = did_p):
        return whole(document_or_404(document_id))

    @reg(app, "get", "/issued-documents", "list_issued_documents", "列出发文登记",
         "列出已印发公文的发文登记：编号、发文字号、文种、标题、发文部门、成文日期和签发人。可按发文部门筛选。发文登记是核对"
         "顺序号和重号的依据。没有符合条件的登记时返回空列表和一句说明。只读，不改变任何记录。")
    def list_issued_documents(department_id: str | None = Query(None, description="只列出这个部门的发文，例如 LCD-2。")):
        dep = (department_id or "").strip().upper()
        items = [r for r in d().get("of_issued", {}).values() if not dep or r["department_id"] == dep]
        return listing(items, sentence=f"找到{len(items)}条发文登记。" if items else "没有符合条件的发文登记。")

    @reg(app, "get", "/records/read", "read_office_records", "按编号读取综合办公室相关记录的原样",
         "按编号一次读取至多 40 条记录，每条按系统保存的原样给出，不做任何校核，也不含已保存的草稿：公文草稿（GWD-）、发文登记"
         "（GWF-）、公文管理办法条目（GWR-）、规范用语（GWY-）、员工（LCE-）、部门（LCD-）和法人主体（LCG-）。每一项给出编号、"
         "记录类别和记录本身。系统中没有的编号列在 not_held 之下，其余编号照常读取。只读。")
    def read_office_records(ids: str = Query(..., min_length=1, description=(
            "要读取的编号，用逗号或空格分隔，例如 GWD-4101, GWF-307, GWY-1, LCE-1000。"))):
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

    @reg(app, "get", "/documents/{document_id}/checks", "list_document_checks", "列出一份公文草稿已保存的校核意见",
         "读取一份公文草稿上已保存的全部校核意见，按保存先后排列，每份给出版本号、起草人、保存时间、各行（校核项、记录所示、出处、"
         "标记）、提议、摘要、文字阅读者的发现和校核稿。校核意见是给办公室文秘的草稿，不是决定。没有保存时返回空列表和一句说明。"
         "系统中没有的编号返回 404，并写明该编号。")
    def list_document_checks(document_id: str = did_p):
        x = document_or_404(document_id)
        items = x.get(DRAFTS_FIELD, [])
        return listing(items, document_id=x["id"], sentence=(
            f"{x['id']} 上已保存{len(items)}份校核意见。" if items else f"{x['id']} 上还没有保存校核意见。"))

    @reg(app, "post", "/documents/{document_id}/checks", "save_document_check", "保存一份公文校核意见给办公室文秘（草稿）",
         "保存一份公文草稿的校核意见：每个校核项一行，每个发文字号重号的控制点一行，每行写明校核项、记录所示、出处和标记（"
         + "、".join(MARKS) + "）；然后是提议（" + "；".join(PROPOSALS) + "），可选的摘要，可选的文字阅读者的发现（每项写明记录、"
         "照抄的原文、标记（" + "、".join(FINDING_MARKS) + "）、说明、校核项、问题类别和规范用语编号），以及可选的校核稿全文。"
         "这是草稿：连同起草人、时间和版本号一起保存，较早的版本保留。它不改变任何其他内容：不编发文字号，不签发，不印发，"
         "不发出，公文草稿保持原样。标记或提议不在上述用语之内、必填字段为空白、或一行也没有发送时，返回 422，不保存任何内容。系统中没有的"
         "编号返回 404，不保存任何内容。")
    def save_document_check(body: Check, document_id: str = did_p):
        x = document_or_404(document_id)
        payload = {"document_id": x["id"], "rows": [r.model_dump() for r in body.rows], "proposal": body.proposal,
                   "summary": body.summary, "corrected": body.corrected}
        if body.findings is not None:
            payload["findings"] = [f.model_dump() for f in body.findings]
        v = st.add_draft(x, DRAFTS_FIELD, payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "document_id": x["id"], "draft": v,
                "message": f"第{v['version']}版校核意见已作为草稿保存在 {x['id']} 上。公文草稿本身保持原样，未编号，未签发，未印发。"}

    return app

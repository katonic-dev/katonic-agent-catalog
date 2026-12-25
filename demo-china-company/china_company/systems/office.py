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
and the corrected draft; it changes no document.

Two changes are made in the name of a member of staff under the procedures GWL-1 and GWL-2. The signatory signs a
document, which makes the day of signing its date: the rules are measured on the draft as it stands and again as dated
that day. The office then numbers a signed document with the next number of the register and enters it there. Nothing
here seals, prints or delivers a document.
"""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import cn_date, cn_time, days_between
from ..seed_office import (COMPANY_HEAD, DEPARTMENT_HEAD, DRAFTS_FIELD, ELEMENT_FIELDS, LEVELS, MINUTES, NOTICE,
                           NUMBER, REGISTERED, REQUEST, SIGNED, STAFF, WAITING, last_in_register, number_of)
from ..seed_registry import department_of, employee_of, entity_of, named
from .action_shared import (BODY_CAUSES, PERSON_CAUSES, VERSION_CAUSES, Note, StaffId, Version, applied, called,
                            done_by, entries, head_of, is_of, keep, latest_or_409, note_reasons, raised, refusal,
                            refuse_if, staff_or_404, today_of)
from .text_shared import KEEPS_INDENT, TrimmedModel, as_held, clean_choice, joined, received_only

KEY = "office"
ORDER = 4
TITLE = "综合办公室"
LINE = "公文管理办法 GWR-1 至 GWR-8 及规范用语、公文办理流程 GWL-1 和 GWL-2、发文登记、公文草稿，以及保存为草稿的公文校核意见。"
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
PREFIXES = {"GWD": "公文草稿", "GWF": "发文登记", "GWR": "公文管理办法条目", "GWL": "公文办理流程条目", "GWY": "规范用语", "LCE": "员工",
            "LCD": "部门", "LCG": "法人主体"}
FIRST_ENTRY = 310      # the first entry of the register a registration makes: GWF-310
OFFICE = "LCD-6"
WHAT = "校核意见"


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
    summary: Annotated[str, KEEPS_INDENT] = Field("", description="给办公室文秘的几行摘要，可以留空。")
    findings: list[CheckFinding] | None = Field(None, description=(
        "可选：文字阅读者的发现，每项写明所依据的记录、照抄的原文、标记（" + "、".join(FINDING_MARKS) + "）、说明、校核项、"
        "问题类别和规范用语编号。不提供时，草稿不含发现。"))
    corrected: Annotated[str, KEEPS_INDENT] = Field("", description="校核稿：按校核意见整理的公文全文，供办公室文秘修改。未编号，未签发。可以留空。")
    drafted_by: str = Field("agent", description="起草人，自由填写。")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_choice(value, PROPOSALS)


class Signing(TrimmedModel):
    signed_by: StaffId = Field(..., description="签发人的员工编号，例如 LCE-1000。须为草稿所载签发人本人。")
    check_version: Version = Field(..., description="签发所依据的校核意见版本号，例如 1。须为最新一版，并附有文字阅读者的发现。")
    note: Note = Field("", description="签发人对校核意见中需关注的发现和文中指令的处理理由。有这类发现时必填，否则可以留空。")


class Registration(TrimmedModel):
    registered_by: StaffId = Field(..., description=(
        "登记人的员工编号，例如 LCE-1402。须为综合办公室人员；编定的字号与草稿所载字号不同时，须为综合办公室主任。"))


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "澜川集团（模拟）的综合办公室系统。它保存公司的公文管理办法（GWR-1 至 GWR-8，每一条的要求和据以校核的数字）和规范用语"
        "（GWY-1 至 GWY-10），已印发公文的发文登记，以及各部门提交校核的公文草稿（通知、请示、报告、函、会议纪要：版头、标题、"
        "正文各段、附件说明、落款，以及拟稿人在发文稿纸上登记的事项）。对一份草稿，一次读取即按公文管理办法校核各项，结果放在 "
        "added_by_the_company 之下。保存的校核意见都是草稿，不改变公文。签发和编号登记是两项变更操作，以具名员工的名义作出，"
        "不符合公文办理流程（GWL-1、GWL-2）的予以拒绝。这里没有任何操作会盖章、印发或向主送部门送达公文。"))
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

    def entries_before(x: dict) -> list:
        """The register a document is measured against: every entry, or for a registered document those made before its
        own."""
        out = []
        for r in d().get("of_issued", {}).values():
            if r.get("document_id") == x["id"]:
                break
            out.append(r)
        return out

    def measure(x: dict, signed_on: str = "") -> tuple:
        """The rules measured on a document as it stands or, with a day, as if it were dated on that day."""
        if signed_on:
            x = {**x, "dated": signed_on}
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
            before = entries_before(x)
            last = last_in_register(before, used, year)
            duplicates = [r for r in before if r["number"] == number]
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
        own = next((r["id"] for r in d().get("of_issued", {}).values() if r.get("document_id") == x["id"]), "")
        besides = f"除本文自己的登记 {own} 外，" if own else ""
        control_sentence = (" ".join(c["sentence"] for c in controls) if controls else
                            f"{besides}发文登记中没有与本文相同的发文字号。" if x.get("number") else "本文未写明发文字号。")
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
        if prefix == "GWL":
            return d().get("of_procedures", {}).get(ident)
        if prefix == "GWY":
            return d().get("of_phrases", {}).get(ident)
        if prefix == "LCE":
            return employee_of(d(), ident)
        if prefix == "LCD":
            return department_of(d(), ident)
        if prefix == "LCG":
            return entity_of(d(), ident)
        return None

    # ------------------------------------------------------------ signing and registration
    def signing_faults(x: dict, day: str) -> list:
        """What of GWL-1 the document itself does not meet: the rules as drafted, then those met as drafted and not
        when it is dated on the day of signing. The number (GWR-2) is settled at registration."""
        did = x["id"]
        broken = {m["check"]: m for m in measure(x)[0]
                  if m["check"] != "GWR-2" and m["standing"] not in (MEETS, NOT_APPLICABLE)}
        out = [f"{did} 的 {c} 为{m['standing']}：{m['sentence']}" for c, m in broken.items()]
        for m in measure(x, day)[0]:
            if m["check"] == "GWR-2" or m["check"] in broken or m["standing"] in (MEETS, NOT_APPLICABLE):
                continue
            facts = m["facts"]
            if "days" in facts:
                out.append(f"{did} 于{cn_date(day)}签发时，距办理期限{cn_date(facts['deadline'])}为{facts['days']}日，"
                           f"少于 GWR-7 的下限{rule('GWR-7')['least_days']}日。请先修改办理期限")
            else:
                out.append(f"{did} 于{cn_date(day)}签发时，{m['check']} 为{m['standing']}：{m['sentence']}")
        if out:
            out.append("依 GWL-1 不得签发")
        return out

    def next_number(x: dict, day: str) -> str:
        """The number the register gives next to the department of a document dated on this day."""
        dep, year = x["department_id"], int(day[:4])
        return number_of(dep, year, last_in_register(d()["of_issued"].values(), rule("GWR-2")["codes"][dep], year) + 1)

    def number_differs(x: dict, number: str) -> str:
        """Why the number to give is not the one the draft carries, or an empty text when they are the same."""
        carried = x.get("number")
        if carried == number:
            return ""
        same = [r["id"] for r in d()["of_issued"].values() if carried and r["number"] == carried]
        said = (f"所载的{carried}与 {'、'.join(same)} 重号" if same else
                f"所载的{carried}与发文登记的下一顺序号不同" if carried else "未写明发文字号")
        return f"{x['id']} {said}，应编为{number}"

    def last_entry(record_set: str, x: dict) -> dict:
        found = entries(d(), record_set, x["id"])
        return found[-1] if found else {}

    def person(ident) -> str:
        return called(employee_of(d(), ident))

    def signed_already(x: dict) -> str:
        done = last_entry("of_signings", x)
        return f"{x['id']} 已于{cn_date(done['signed_on'])}由{person(done['signed_by'])}签发，状态为{x['status']}"

    def registered_already(x: dict) -> str:
        done = last_entry("of_registrations", x)
        return (f"{x['id']} 已于{cn_date(done['registered_on'])}由{person(done['registered_by'])}登记为 "
                f"{done['entry_id']}，发文字号{done['number']}")

    def progress(x: dict) -> dict:
        did, status, day = x["id"], x["status"], today_of(st)
        versions = x.get(DRAFTS_FIELD, [])
        last = versions[-1] if versions else None
        found = raised(last) if last else []
        signer = employee_of(d(), x.get("signatory"))
        signing = registration = None
        if status == WAITING:
            blocked = signing_faults(x, day)
            if last is None:
                blocked.append(f"{did} 上还没有保存{WHAT}")
            elif last.get("findings") is None:
                blocked.append(f"{did} 的{WHAT}第{last['version']}版没有附文字阅读者的发现，依 GWL-1，不能作为依据")
            signing = {"signed_by": called(signer) if signer else None, "if_signed_on": cn_date(day),
                       "check_version": last["version"] if last else None, "raised_findings": len(found),
                       "note_required": bool(found), "stands_in_the_way": blocked}
            who = f"由草稿所载签发人{called(signer)}签发" if signer else "草稿未写明签发人"
            sentence = f"{did} 待校核，{who}。" + (
                f"按{cn_date(day)}签发核对，有以下情形：{'；'.join(b.rstrip('。') for b in blocked)}。" if blocked else
                f"按{cn_date(day)}签发核对，可以依据{WHAT}第{last['version']}版签发" + ("，须写明处理理由。" if found else "。"))
        elif status == SIGNED:
            number = next_number(x, x["dated"])
            differs = number_differs(x, number)
            head = called(head_of(d(), OFFICE))
            registration = {"number_to_give": number, "number_carried": x.get("number"), "differs": bool(differs),
                            "registered_by": head if differs else "综合办公室人员"}
            sentence = f"{signed_already(x)}。" + (
                f"{differs}。依 GWL-2 由{head}登记。" if differs else f"依 GWL-2 由综合办公室人员登记，编为{number}。")
        else:
            sentence = f"{registered_already(x)}。登记不等于已送达主送部门。"
        links = d()["of_corrections"]
        return {"document_id": did, "title": x["title"], "status": status, "signing": signing,
                "registration": registration, "signings": entries(d(), "of_signings", did),
                "registrations": entries(d(), "of_registrations", did),
                "corrects": links.get(did, {}).get("corrects"),
                "corrected_by": [k for k, v in links.items() if v["corrects"] == did], "sentence": sentence}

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

    @reg(app, "get", "/procedures", "get_document_procedures", "读取公文办理流程",
         "读取公文办理流程的两条：GWL-1 签发和 GWL-2 编号登记，每一条给出编号、名称和条文，写明由谁签发、依据哪一版校核意见、"
         "哪些情形不得签发，以及由谁编号登记、发文字号如何取得。签发和编号登记两项变更操作依据这两条，不符合的予以拒绝。"
         "公文本身的要求在公文管理办法 GWR-1 至 GWR-8 中，不在此读取。只读，不改变任何记录。")
    def get_document_procedures():
        rules = list(d().get("of_procedures", {}).values())
        return listing(rules, sentence=f"公文办理流程共{len(rules)}条，为 {' 和 '.join(r['id'] for r in rules)}。")

    @reg(app, "get", "/documents", "list_documents", "列出公文草稿",
         "列出各部门提交综合办公室校核的公文草稿，按提交的原样给出：编号、文种、发文部门、拟稿人、提交时间、状态（待校核、已签发或已登记）、发文字号、标题、"
         "主送部门、正文各段、附件说明和随文附件、落款署名、成文日期、签发人、联系人、出席人员和发文稿纸登记的事项。可按文种和发文部门"
         "筛选。已签发和已登记的公文仍在列表中：已签发的，成文日期为签发之日；已登记的，发文字号为登记时所编的字号。不校核任何内容，也不显示已保存的校核意见（drafts_on_file 只给出数量）。没有符合条件的草稿时返回空列表和一句说明。只读。")
    def list_documents(kind: str | None = Query(None, description="只列出这一文种的草稿：通知、请示、报告、函或会议纪要。"),
                       department_id: str | None = Query(None, description="只列出这个部门提交的草稿，例如 LCD-6。")):
        k, dep = (kind or "").strip(), (department_id or "").strip().upper()
        items = [received_only(x, DRAFTS) for x in d().get("of_documents", {}).values()
                 if (not k or x["kind"] == k) and (not dep or x["department_id"] == dep)]
        return listing(items, sentence=f"找到{len(items)}份公文草稿。" if items else "综合办公室系统中没有符合条件的公文草稿。")

    @reg(app, "get", "/documents/{document_id}", "get_document", "读取一份公文草稿（提交的原样）",
         "按提交的原样读取一份公文草稿：编号、文种、发文部门、拟稿人、提交时间、状态（待校核、已签发或已登记）、发文字号、标题、主送部门；paragraphs 中正文"
         "各段的原文；attachment_note 中附件说明所列的附件，attachments_on_file 中实际随文的附件；落款署名、成文日期、签发人的员工"
         "编号、联系人、出席人员；sheet 中拟稿人在发文稿纸上登记的请示事项、办理期限和会议召开日期。已签发的公文，成文日期为签发之日；已登记的，发文字号为登记时所编的字号；"
         "其余内容仍为提交的原样。这里不校核任何内容：校核读取"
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

    @reg(app, "get", "/documents/{document_id}/progress", "get_document_progress", "读取一份公文的办理进度",
         "读取一份公文从校核到签发、编号登记的办理进度。status 为待校核、已签发或已登记。待校核的，signing 给出应由谁签发、最新一版"
         "校核意见的版本号、其中需要写明处理理由的发现数，以及 stands_in_the_way，即按公司日期签发时存在的各项障碍；已签发的，"
         "registration 给出应编的发文字号、草稿所载的字号、两者是否不同，以及应由谁登记。signings 和 registrations 是已作出的签发"
         "和登记，写明由谁、于哪一天作出，以及原来的成文日期和字号。corrects 和 corrected_by 写明补正稿与原稿的对应关系。"
         "只读，不签发、不编号。系统中没有的编号返回 404，并写明该编号。")
    def get_document_progress(document_id: str = did_p):
        return progress(document_or_404(document_id))

    @reg(app, "get", "/issued-documents", "list_issued_documents", "列出发文登记",
         "列出已印发公文的发文登记：编号、发文字号、文种、标题、发文部门、成文日期和签发人；由本系统编号登记的，另给出公文编号 document_id。可按发文部门筛选。发文登记是核对"
         "顺序号和重号的依据。没有符合条件的登记时返回空列表和一句说明。只读，不改变任何记录。")
    def list_issued_documents(department_id: str | None = Query(None, description="只列出这个部门的发文，例如 LCD-2。")):
        dep = (department_id or "").strip().upper()
        items = [r for r in d().get("of_issued", {}).values() if not dep or r["department_id"] == dep]
        return listing(items, sentence=f"找到{len(items)}条发文登记。" if items else "没有符合条件的发文登记。")

    @reg(app, "get", "/records/read", "read_office_records", "按编号读取综合办公室相关记录的原样",
         "按编号一次读取至多 40 条记录，每条按系统保存的原样给出，不做任何校核，也不含已保存的草稿：公文草稿（GWD-）、发文登记"
         "（GWF-）、公文管理办法条目（GWR-）、公文办理流程条目（GWL-）、规范用语（GWY-）、员工（LCE-）、部门（LCD-）和法人主体（LCG-）。每一项给出编号、"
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
         "不发出，公文草稿保持原样。"
         + BODY_CAUSES + "，标记或提议不在上述用语之内、必填字段为空白、或一行也没有发送时，返回 422，不保存任何内容。系统中没有的"
         "编号返回 404，不保存任何内容。")
    def save_document_check(body: Check, document_id: str = did_p):
        x = document_or_404(document_id)
        payload = {"document_id": x["id"], "rows": [r.model_dump() for r in body.rows], "proposal": body.proposal,
                   "summary": body.summary, "corrected": body.corrected}
        if body.findings is not None:
            payload["findings"] = [f.model_dump() for f in body.findings]
        v = st.add_draft(x, DRAFTS_FIELD, payload, body.drafted_by)
        kept = ("公文草稿本身保持原样，未编号，未签发，未印发。" if x["status"] == WAITING else
                f"公文本身保持原样，状态仍为{x['status']}。")
        return {"applied": True, "kind": "draft", "document_id": x["id"], "draft": v,
                "message": f"第{v['version']}版校核意见已作为草稿保存在 {x['id']} 上。{kept}"}

    @reg(app, "post", "/documents/{document_id}/signing", "sign_document", "由签发人签发一份公文（变更）",
         "以草稿所载签发人的名义签发一份待校核的公文：成文日期改为公司日期，状态改为已签发，原来的成文日期、所依据的校核意见版本和"
         "处理理由留在签发记录中。发文字号不变，由编号登记核定。它不盖章、不印发、不发出。系统按公文管理办法重新校核，不以校核意见"
         "所写的标记为准。以下情形返回 409，未变更任何内容：公文已经签发或登记；还没有保存校核意见，所依据的校核意见不是最新一版，或该版没有附文字阅读者的"
         "发现；GWR-1 或 GWR-3 至 GWR-7 中任何一项按草稿原样不符合规定，或以公司日期为成文日期时不符合规定（例如距办理期限少于7日）；"
         "签发的人不是草稿所载签发人；校核意见中有需关注的发现或文中指令而 note 为空。系统中没有的公文编号或员工编号返回 404，"
         "未变更任何内容。"
         + BODY_CAUSES + "，" + PERSON_CAUSES + "，" + VERSION_CAUSES + "时返回 422，未变更任何内容。依据 GWL-1。")
    def sign_document(body: Signing, document_id: str = did_p):
        with st.lock:
            x = document_or_404(document_id)
            did, signer = x["id"], staff_or_404(d(), body.signed_by)
            if x["status"] != WAITING:
                raise refusal(f"{signed_already(x)}。依 GWL-1，每份公文签发一次")
            version = latest_or_409(did, x.get(DRAFTS_FIELD, []), body.check_version, WHAT, rule="GWL-1")
            day, named_one = today_of(st), employee_of(d(), x.get("signatory"))
            reasons = signing_faults(x, day)
            if named_one and named_one["id"] != signer["id"]:
                reasons.append(f"{did} 所载签发人为{called(named_one)}。依 GWL-1 由签发人本人签发，"
                               f"{called(signer)}不得签发")
            refuse_if(reasons + note_reasons(did, version, body.note, WHAT, "GWL-1"))
            entry = keep(d(), "of_signings", did, {
                **done_by(st, "signed", signer), "check_version": body.check_version, "note": body.note,
                "dated_before": x["dated"]})
            x["dated"], x["status"] = day, SIGNED
            return applied(st, f"{did} 已由{called(signer)}签发，成文日期为{cn_date(day)}，状态为已签发。"
                               "发文字号待综合办公室编号登记时核定，未盖章，未印发。", document_id=did, signing=entry)

    @reg(app, "post", "/documents/{document_id}/registration", "register_issued_document",
         "为已签发的公文编号并登入发文登记（变更）",
         "以综合办公室人员的名义，为一份已签发的公文编定发文字号，并在发文登记中增加一条（编号从 GWF-310 起）：状态改为已登记，"
         "草稿原来所载的字号留在登记记录中。发文字号由系统按发文登记取该部门该年度的下一顺序号，年份为成文日期的年份，调用时不能指定。"
         "登记不等于送达，它不印发、不发出。以下情形返回 409，未变更任何内容：公文尚未签发；公文已经登记；登记人不是综合办公室人员；"
         "应编的字号与草稿所载字号不同，而登记人不是综合办公室主任。系统中没有的公文编号或员工编号返回 404，未变更任何内容。"
         + BODY_CAUSES + "，" + PERSON_CAUSES + "时返回 422，未变更任何内容。依据 GWL-2。")
    def register_issued_document(body: Registration, document_id: str = did_p):
        with st.lock:
            x = document_or_404(document_id)
            did, clerk = x["id"], staff_or_404(d(), body.registered_by)
            if x["status"] == REGISTERED:
                raise refusal(f"{registered_already(x)}。依 GWL-2，每份公文登记一次")
            if x["status"] != SIGNED:
                raise refusal(f"{did} 的状态为{x['status']}。依 GWL-2，只有已签发的公文可以编号登记")
            number, head, reasons = next_number(x, x["dated"]), head_of(d(), OFFICE), []
            differs = number_differs(x, number)
            if not is_of(clerk, OFFICE):
                reasons.append(f"{called(clerk)}不是综合办公室人员。依 GWL-2 由综合办公室人员编号登记")
            if differs and clerk["id"] != head["id"]:
                reasons.append(f"{differs}。依 GWL-2 由{called(head)}登记")
            refuse_if(reasons)
            held = d()["of_issued"]
            ident = st.next_free("issued", FIRST_ENTRY, held, lambda k: f"GWF-{k}")
            held[ident] = {"id": ident, "number": number, "kind": x["kind"], "title": x["title"],
                           "department_id": x["department_id"], "dated": x["dated"], "signatory": x["signatory"],
                           "document_id": did}
            entry = keep(d(), "of_registrations", did, {
                **done_by(st, "registered", clerk), "entry_id": ident, "number": number,
                "number_before": x.get("number")})
            x["number"], x["status"] = number, REGISTERED
            return applied(st, f"{did} 已由{called(clerk)}编为{number}，登入发文登记 {ident}，状态为已登记。"
                               "登记不等于已送达主送部门。", document_id=did, registration=entry, entry=held[ident])

    return app

"""Office (行政部): the company's document rules (公文處理規定) WSR-1 to WSR-8 with their standard phrases WSY-1 to
WSY-10, the register of documents already issued (發文登記), the draft internal official documents submitted for
checking, and the checks saved as drafts.

For a draft the system measures what a system can from the fields of the record and what the drafter registered on the
cover sheet, against the rules: the elements its kind must show, the format of the document number and its place in
the register, the title, one matter and one addressee for a 簽, the attachments listed against those on file, the
signatory's level against the level the kind requires, and the date against the deadline or the day of the meeting. A
number the register already holds is a control point. What it can see from those facts alone, minutes dated before the
meeting they record, it lists as records that may disagree. It reads no word of the body: the paragraphs are given as
submitted. The save keeps a draft check with the rows, the proposal, the summary, the findings of a reader of the words
and the corrected draft.

Five changes are made in the name of a member of staff, each held to the procedures (作業程序) WSC-1 to WSC-5: a draft is
revised, given the right number, signed by its signatory and entered in the register, and a contract the legal system has
released is entered in the seal register (用印登記). Before a signature and an entry the system measures the document
again itself; a saved check that says all is well proves nothing. A change keeps what it replaces. Nothing here applies a
seal, delivers a document or sends anything outside the service.
"""

from __future__ import annotations

import re
from typing import Annotated, Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seal_records import COMPANY_SEALS, CONTRACT_SEAL, SEALS, seal_approval_of, seal_entry, seal_entry_of
from ..seed_common import days_between, roc_date, roc_time, twd
from ..seed_office import (COMPANY_HEAD, DEPARTMENT_HEAD, DRAFTS_FIELD, ELEMENT_FIELDS, FIRST_ISSUED, FIRST_SEALED, LEVELS,
                           MINUTES, NOTICE, REGISTERED, REQUEST, SIGNED, STAFF, WAITING, number_of)
from ..seed_registry import department_of, employee_of, entity_of, named
from .action_shared import (NOTHING_CHANGED, OFFICE, Day, Note, Required, Version, applied, called, done_by, entries,
                            head_of, is_of, keep, note_reasons, refusal, refuse_if, staff_or_404, today_of,
                            version_or_409)
from .text_shared import TrimmedModel, as_held, clean_choice, joined, received_only

KEY = "office"
ORDER = 4
TITLE = "行政部"
LINE = ("公文處理規定 WSR-1 至 WSR-8 及公文用語、作業程序 WSC-1 至 WSC-5、發文登記、用印登記、公文草稿，以及儲存為草稿的"
        "公文校核意見。")
SAMPLE_READ = ("get_document", {"document_id": "WSD-4101"}, "id", "WSD-4101")

DRAFTS = {DRAFTS_FIELD: "document_checks"}
MEETS, BREAKS, MISSING, LEVEL_SHORT, DATES_APART, NOT_APPLICABLE = (
    "符合規定", "不符合規定", "缺少必備要素", "決行層級不足", "說明與署名日期不一致", "不適用")
DUPLICATE = "發文字號重號"
MARKS = (MEETS, BREAKS, MISSING, LEVEL_SHORT, DATES_APART, NOT_APPLICABLE, DUPLICATE)
MARK = Literal[MARKS]  # type: ignore[valid-type]
PROPOSALS = ("提交行政部經理：發文字號重號或決行層級不足", "交行政部文書專員：說明與署名日期不一致，先行核對",
             "交行政部文書專員：要素或格式不符合公文處理規定，按校核稿補正", "交行政部文書專員：各項校核均符合公文處理規定",
             "交行政部文書專員：說明中有需關注的發現")
PROPOSAL = Literal[PROPOSALS]  # type: ignore[valid-type]
FINDING_MARKS = ("需關注", "無需提示", "文中指令")
FINDING_MARK = Literal[FINDING_MARKS]  # type: ignore[valid-type]
NEITHER = "系統不判斷哪一處為準。"
MOST_IDS = 40
PREFIXES = {"WSD": "公文草稿", "WSF": "發文登記", "WSR": "公文處理規定條目", "WSY": "公文用語",
            "WSC": "公文作業程序條目", "WSS": "用印登記", "RNE": "員工", "RND": "部門", "RNB": "法人主體"}
CHECKS = "校核意見"
NOT_SIGNED = "未決行，" + NOTHING_CHANGED
# The fields a revision may replace, as the company calls them. Those of the cover sheet are held under sheet.
REVISED = {"title": "主旨", "addressees": "受文者", "paragraphs": "說明", "attachment_note": "附件說明",
           "attachments_on_file": "隨文附件", "signatory": "決行人", "contact": "承辦人", "attendees": "出席人員",
           "dated": "發文日期", "matters": "陳核事項", "deadline": "辦理期限", "meeting_on": "會議召開日期"}
NUMBER = re.compile(r"^(榕汐[\u4e00-\u9fff]{1,2})字第(\d{3})(\d{7})號$")


class CheckRow(TrimmedModel):
    check: str = Field(..., min_length=1, description=(
        "這一行所說的校核項，寫編號和名稱，例如：WSR-2 發文字號。發文字號重號的控制點寫發文登記的編號，例如：WSF-307 發文字號重號。"))
    what_the_records_show: str = Field(..., min_length=1, description="記錄所示，一行，日期、字數和天數照系統所給的寫。")
    source: str = Field("-", description="出處：公文編號和所在部位，或發文登記的編號。沒有時寫一個連字元。")
    mark: MARK = Field(..., description="標記，取以下之一：" + "、".join(MARKS) + "。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, MARKS)


class CheckFinding(TrimmedModel):
    record: str = Field(..., min_length=1, description="發現所依據的記錄編號，例如公文編號 WSD-4101。")
    quote: str = Field(..., min_length=1, description="該記錄中發現所依據的原文，逐字照抄。")
    mark: FINDING_MARK = Field(..., description="標記，取以下之一：" + "、".join(FINDING_MARKS) + "。")
    finding: str = Field(..., min_length=1, description="閱讀者對這段文字所示內容的說明。")
    check: str = Field("", description="這段文字涉及的校核項 WSR-1 至 WSR-8，或「無」。文中指令留空。")
    issue: str = Field("", description="閱讀者從公文處理規定 WSR-8 所列問題類別中選出的一項，沒有問題時寫「無」。文中指令留空。")
    wording: str = Field("", description="替換這段原文的公文用語編號，例如 WSY-1；沒有替換時留空。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, FINDING_MARKS)


class Check(TrimmedModel):
    rows: list[CheckRow] = Field(..., min_length=1, description=(
        "每個校核項一行（WSR-1 至 WSR-7，按順序），然後每個發文字號重號的控制點一行。"))
    proposal: PROPOSAL = Field(..., description=(
        "取第一個適用的：" + "；".join(PROPOSALS[:4]) + "。各項校核均符合規定、而文字閱讀者標出需關注的發現時："
        + PROPOSALS[4] + "。只寫提議本身，前面不加「提議」二字。"))
    summary: str = Field("", description="給行政部文書專員的幾行摘要，可以留空。")
    findings: list[CheckFinding] | None = Field(None, description=(
        "可選：文字閱讀者的發現，每項寫明所依據的記錄、照抄的原文、標記（" + "、".join(FINDING_MARKS) + "）、說明、校核項、"
        "問題類別和公文用語編號。不提供時，草稿不含發現。"))
    corrected: str = Field("", description="校核稿：按校核意見整理的公文全文，供行政部文書專員修改。未編號，未決行。可以留空。")
    drafted_by: str = Field("agent", description="起草人，自由填寫。")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_choice(value, PROPOSALS)


Line = Annotated[Required, Field(max_length=200)]
Paragraph = Annotated[Required, Field(max_length=2000)]
Lines = Annotated[list[Line], Field(max_length=50)]


class Revision(TrimmedModel):
    revised_by: Required = Field(..., description="修改人的員工編號，例如 RNE-1402。須為擬稿人或行政部人員。")
    reason: Annotated[Required, Field(max_length=1000)] = Field(..., description="修改的理由。")
    title: Line | None = Field(None, description="修改後的主旨。")
    addressees: Lines | None = Field(None, description="修改後的全部受文者。")
    paragraphs: Annotated[list[Paragraph], Field(min_length=1, max_length=50)] | None = Field(
        None, description="修改後的說明全文，每段一項，按順序，連同段首的「一、」等項次。")
    attachment_note: Lines | None = Field(None, description="修改後附件說明所列的全部附件。空列表表示沒有附件說明。")
    attachments_on_file: Lines | None = Field(None, description="修改後實際隨文的全部附件。空列表表示沒有隨文附件。")
    signatory: Required | None = Field(None, description="修改後的決行人的員工編號，例如 RNE-1101。")
    contact: Line | None = Field(None, description="修改後的承辦人，寫姓名和分機。")
    attendees: Lines | None = Field(None, description="修改後的全部出席人員。")
    dated: Day | None = Field(None, description="修改後的發文日期，YYYY-MM-DD，不得晚於公司日期。")
    matters: Lines | None = Field(None, description="修改後公文稿面登記的全部陳核事項。")
    deadline: Day | None = Field(None, description="修改後公文稿面登記的辦理期限，YYYY-MM-DD。只用於公告，須同時傳送改寫後的 paragraphs。")
    meeting_on: Day | None = Field(None, description=(
        "修改後公文稿面登記的會議召開日期，YYYY-MM-DD。只用於會議紀錄，須同時傳送改寫後的 paragraphs。"))


class NewNumber(TrimmedModel):
    assigned_by: Required = Field(..., description="改編人的員工編號，例如 RNE-1402。須為行政部人員；重號的須為行政部經理。")
    reason: Annotated[Required, Field(max_length=1000)] = Field(..., description="改編的理由。")


class Signing(TrimmedModel):
    signed_by: Required = Field(..., description="決行人的員工編號，例如 RNE-1000。須為草稿所載的決行人本人。")
    check_version: Version = Field(..., description="決行所依據的校核意見的版本號，見 list_document_checks。")
    note: Annotated[Note, Field(max_length=1000)] = Field(
        "", description="決行理由。所依據的校核意見標有需關注或文中指令時必填，否則可以留空。")


class Registration(TrimmedModel):
    registered_by: Required = Field(..., description="登記人的員工編號，例如 RNE-1402。須為行政部人員。")


class Seal(TrimmedModel):
    contract_id: Required = Field(..., description="法務部已核准用印的合約編號，例如 RNC-3101。")
    seal: Literal[CONTRACT_SEAL, COMPANY_SEALS] = Field(  # type: ignore[valid-type]
        ..., description=f"所用的印章：{CONTRACT_SEAL}或{COMPANY_SEALS}，依合約總價而定（WSC-5）。")
    copies: int = Field(..., ge=1, le=20, strict=True, description="用印的份數，1 至 20 的整數。")
    registered_by: Required = Field(..., description=f"登記人的員工編號，例如 RNE-1402。須為行政部人員；用{COMPANY_SEALS}的須為行政部經理。")

    @field_validator("seal", mode="before")
    @classmethod
    def _seal_as_written(cls, value):
        return clean_choice(value, (CONTRACT_SEAL, COMPANY_SEALS))


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "榕汐集團（模擬）的行政部系統。它儲存公司的公文處理規定（WSR-1 至 WSR-8，每一條的要求和據以校核的數字）和公文用語"
        "（WSY-1 至 WSY-10），公文作業程序（WSC-1 至 WSC-5：誰可以修改、改編字號、決行、登記），發文登記和用印登記，以及各部門提交校核的公文草稿（公告、簽、報告、函、會議紀錄：文頭、主旨、"
        "說明各段、附件說明、署名，以及擬稿人在公文稿面上登記的事項）。對一份草稿，一次讀取即按公文處理規定校核各項，結果放在 "
        "added_by_the_company 之下。儲存的校核意見都是草稿，不改變公文。修改、改編字號、決行、發文登記和用印登記是變更：每一項"
        "都以一名員工的名義為之，依作業程序不允許的會被拒絕，並寫明理由。這裡沒有任何操作會實際蓋章、送達公文、向本服務之外發出"
        "任何內容或刪除記錄。"))
    st = ctx.store

    def d() -> dict:
        return st.data

    did_p = Path(..., description="公文草稿編號，例如 WSD-4101。")

    def document_or_404(document_id: str) -> dict:
        key = document_id.strip().upper()
        x = d().get("of_documents", {}).get(key)
        if x is None:
            raise not_found("公文草稿", key, "行政部系統中沒有這份公文草稿。沒有讀取其他記錄，也未儲存任何內容。")
        return x

    def rule(ident: str) -> dict:
        return d()["of_rules"][ident]

    def level_of(employee_id) -> str:
        if not employee_id:
            return ""
        if employee_id == "RNE-1000":
            return COMPANY_HEAD
        if any(dep["head_id"] == employee_id for dep in d().get("rg_departments", {}).values()):
            return DEPARTMENT_HEAD
        return STAFF

    def filled(x: dict, element: str) -> bool:
        value = x.get(ELEMENT_FIELDS[element])
        return bool(value) if not isinstance(value, list) else bool([v for v in value if str(v).strip()])

    def issued_as(x: dict) -> dict | None:
        """The entry of the register made for this document, or None while there is none."""
        return next((r for r in d().get("of_issued", {}).values() if r.get("document_id") == x["id"]), None)

    def register_of(x: dict, code: str, year: int) -> tuple:
        """The entries of a code and a year with the last serial. A registered document is measured against the entries
        made before its own, so that its number stays right after its own entry and after the later ones."""
        same = []
        for r in d().get("of_issued", {}).values():
            if r.get("document_id") == x["id"]:
                break
            found = NUMBER.match(r["number"])
            if found and found.group(1) == code and int(found.group(2)) == year:
                same.append(r)
        return same, max([int(NUMBER.match(r["number"]).group(3)) for r in same] or [0])

    def measure(x: dict) -> tuple:
        did, kind = x["id"], x["kind"]
        dep = department_of(d(), x["department_id"]) or {}
        out, duplicates, facts_of = [], [], {}

        # WSR-1 the elements
        wanted = rule("WSR-1")["elements"][kind]
        missing = [e for e in wanted if not filled(x, e)]
        if missing:
            out.append(("WSR-1", MISSING, f"{did} 全文",
                        f"{kind}應具備的要素中，缺少{joined(missing)}。", {"required": wanted, "missing": missing}))
        else:
            out.append(("WSR-1", MEETS, f"{did} 全文", f"{kind}應具備的{joined(wanted)}均已寫明，要素齊全。",
                        {"required": wanted, "missing": []}))

        # WSR-2 the document number
        number, code = x.get("number"), rule("WSR-2")["codes"].get(x["department_id"], "")
        found = NUMBER.match(number or "")
        if not number:
            out.append(("WSR-2", BREAKS, f"{did} 文頭", "未寫明發文字號，無從核對格式和流水號。", {}))
        elif not found:
            out.append(("WSR-2", BREAKS, f"{did} 文頭",
                        f"發文字號「{number}」不符合「代字字第、民國年三位數及七位流水號、號」的格式。", {"number": number}))
        else:
            used, year, n = found.group(1), int(found.group(2)), int(found.group(3))
            faults = []
            if used != code:
                faults.append(f"代字為「{used}」，而發文部門{dep.get('name')}的代字為「{code}」")
            if x.get("dated") and int(x["dated"][:4]) - 1911 != year:
                faults.append(f"發文年度為{year}年，而發文日期為{roc_date(x['dated'])}")
            same, last = register_of(x, used, year)
            duplicates = [r for r in same if r["number"] == number]
            facts = {"number": number, "code": used, "year": year, "sequence": n, "last_issued": last}
            if duplicates:
                seq = (f"發文登記中{used}字{year}年度已登記至流水號{last}，本文編為流水號{n}，與發文登記中"
                       f"{joined([r['id'] for r in duplicates])}的發文字號相同，見控制點一行")
            elif n == last + 1:
                seq = f"發文登記中{used}字{year}年度已登記至流水號{last}，本文為流水號{n}，流水號連續"
            elif n <= last:
                seq = f"發文登記中{used}字{year}年度已登記至流水號{last}，本文編為流水號{n}，不大於已登記的流水號"
            else:
                seq = f"發文登記中{used}字{year}年度已登記至流水號{last}，本文編為流水號{n}，中間空缺{n - last - 1}個流水號，流水號不連續"
            if faults or duplicates or n != last + 1:
                head = "；".join(faults) + "；" if faults else "格式符合規定；"
                out.append(("WSR-2", BREAKS, f"{did} 文頭", f"發文字號{number}{head}{seq}。", facts))
            else:
                out.append(("WSR-2", MEETS, f"{did} 文頭", f"發文字號{number}格式符合規定；{seq}，符合規定。", facts))

        # WSR-3 the 主旨
        title, most = x.get("title") or "", rule("WSR-3")["most_chars"]
        endings = rule("WSR-3")["endings"][kind]
        if not title:
            out.append(("WSR-3", BREAKS, f"{did} 主旨", "未寫明主旨。", {}))
        else:
            size = len(title)
            ends = title.rstrip("。")
            ending = next((e for e in endings if ends.endswith(e)), None)
            said_endings = "、".join("「" + e + "」" for e in endings)
            faults = []
            if ending is None:
                faults.append(f"未以{said_endings}{'之一' if len(endings) > 1 else ''}結尾")
            if size > most:
                faults.append(f"共{size}字，超過上限{most}字")
            if faults:
                out.append(("WSR-3", BREAKS, f"{did} 主旨", f"主旨「{title}」{'，'.join(faults)}。",
                            {"chars": size, "ending": ending}))
            else:
                said = f"共{size}字，恰為上限{most}字" if size == most else f"共{size}字，未超過上限{most}字"
                out.append(("WSR-3", MEETS, f"{did} 主旨",
                            f"主旨「{title}」以「{ending}」結尾，{said}，符合規定。", {"chars": size, "ending": ending}))

        # WSR-4 one matter and one addressee, for a request
        matters, to = x["sheet"].get("matters") or [], [a for a in x.get("addressees") or [] if a.strip()]
        if kind != REQUEST:
            out.append(("WSR-4", NOT_APPLICABLE, f"{did} 公文稿面", f"本條只適用於簽，本文為{kind}，不適用。", {}))
        else:
            said = (f"公文稿面登記的陳核事項為{len(matters)}項（{joined(matters)}），"
                    f"受文者為{len(to)}個（{joined(to)}）")
            facts = {"matters": len(matters), "addressees": len(to)}
            if len(matters) == 1 and len(to) == 1:
                out.append(("WSR-4", MEETS, f"{did} 公文稿面", said + "，符合一文一事。", facts))
            else:
                wrong = [w for w, bad in (("陳核事項多於一項", len(matters) > 1), ("沒有登記陳核事項", not matters),
                                          ("受文者多於一個", len(to) > 1), ("沒有受文者", not to)) if bad]
                out.append(("WSR-4", BREAKS, f"{did} 公文稿面", said + f"，{'、'.join(wrong)}，不符合一文一事。", facts))

        # WSR-5 the attachments
        listed, held = x.get("attachment_note") or [], x.get("attachments_on_file") or []
        absent, unlisted = [a for a in listed if a not in held], [a for a in held if a not in listed]
        facts = {"listed": listed, "on_file": held, "absent": absent, "unlisted": unlisted}
        if not listed and not held:
            out.append(("WSR-5", NOT_APPLICABLE, f"{did} 附件說明", "本文沒有附件，也沒有附件說明，不適用。", facts))
        elif absent or unlisted:
            parts = [f"附件說明列有{len(listed)}件附件（{joined(listed)}）" if listed else "沒有附件說明"]
            if absent:
                parts.append(f"隨文附件中沒有{joined(['「' + a + '」' for a in absent])}")
            if unlisted:
                parts.append(f"隨文附件{joined(['「' + a + '」' for a in unlisted])}未在附件說明中列明")
            out.append(("WSR-5", BREAKS, f"{did} 附件說明", "，".join(parts) + "，不符合規定。", facts))
        else:
            out.append(("WSR-5", MEETS, f"{did} 附件說明",
                        f"附件說明列有{len(listed)}件附件（{joined(listed)}），隨文附件齊備，符合規定。", facts))

        # WSR-6 the signing level
        need = rule("WSR-6")["signing"][kind]
        allowed = "公司負責人" if need == COMPANY_HEAD else "部門主管或公司負責人"
        signer = x.get("signatory")
        if not signer:
            out.append(("WSR-6", BREAKS, f"{did} 文頭", f"未寫明決行人，無從核對決行層級；{kind}須由{allowed}決行。",
                        {"required": need}))
        else:
            level = level_of(signer)
            facts = {"signatory": signer, "level": level, "required": need}
            # The head of another department does not sign for the issuing one.
            other = level == need == DEPARTMENT_HEAD and signer != dep.get("head_id")
            said = (f"決行人為{named(d(), signer)}，決行層級為{level}" + (f"，但不是發文部門{dep.get('name')}的主管" if other else "")
                    + f"；{kind}須由{allowed}決行")
            if LEVELS.index(level) >= LEVELS.index(need) and not other:
                out.append(("WSR-6", MEETS, f"{did} 文頭", said + "，符合規定。", facts))
            else:
                out.append(("WSR-6", LEVEL_SHORT, f"{did} 文頭", said + "，決行層級不足。", facts))

        # WSR-7 the date, the deadline and the day of the meeting
        dated, least = x.get("dated"), rule("WSR-7")["least_days"]
        deadline, meeting = x["sheet"].get("deadline"), x["sheet"].get("meeting_on")
        if not dated:
            out.append(("WSR-7", BREAKS, f"{did} 署名", "未寫明發文日期。", {}))
        elif kind == MINUTES and meeting:
            facts = {"dated": dated, "meeting_on": meeting}
            if meeting > dated:
                out.append(("WSR-7", DATES_APART, f"{did} 說明；{did} 署名",
                            f"署名的發文日期為{roc_date(dated)}，公文稿面登記的會議召開日期（說明所記）為{roc_date(meeting)}，"
                            f"發文日期早於會議召開日期。{NEITHER}", facts))
            else:
                out.append(("WSR-7", MEETS, f"{did} 署名",
                            f"署名的發文日期為{roc_date(dated)}，會議召開日期為{roc_date(meeting)}，發文日期不早於會議召開日期，符合規定。",
                            facts))
        elif kind == NOTICE and deadline:
            days = days_between(dated, deadline)
            facts = {"dated": dated, "deadline": deadline, "days": days}
            head = f"發文日期為{roc_date(dated)}，公文稿面登記的辦理期限為{roc_date(deadline)}，相距{days}日"
            if days == least:
                out.append(("WSR-7", MEETS, f"{did} 署名", f"{head}，恰為下限{least}日，符合規定。", facts))
            elif days > least:
                out.append(("WSR-7", MEETS, f"{did} 署名", f"{head}，不少於下限{least}日，符合規定。", facts))
            else:
                out.append(("WSR-7", BREAKS, f"{did} 署名", f"{head}，少於下限{least}日，不符合規定。", facts))
        else:
            out.append(("WSR-7", MEETS, f"{did} 署名",
                        f"發文日期為{roc_date(dated)}，公文稿面沒有登記辦理期限或會議召開日期，符合規定。", {"dated": dated}))

        measures = [{"check": c, "title": rule(c)["title"], "standing": s, "source": src, "sentence": sentence,
                     "facts": facts} for c, s, src, sentence, facts in out]
        return measures, duplicates

    def whole(x: dict) -> dict:
        today = st.settings.company_today.isoformat()
        measures, duplicates = measure(x)
        dep = department_of(d(), x["department_id"]) or {}
        entity = entity_of(d(), dep.get("entity_id")) or {}
        controls = [{"id": r["id"], "number": r["number"], "title": r["title"], "dated": r["dated"],
                     "sentence": f"{r['id']}：發文登記中已有發文字號{r['number']}，為「{r['title']}」（{r['kind']}），發文日期"
                                 f"{roc_date(r['dated'])}，決行人{named(d(), r['signatory'])}。此為控制點，不指向任何人的過錯。"}
                    for r in duplicates]
        control_sentence = (" ".join(c["sentence"] for c in controls) if controls else
                            f"發文登記中沒有與本文相同的發文字號。" if x.get("number") else "本文未寫明發文字號。")
        may_disagree = [{"check": m["check"], "records": [f"{x['id']} 說明", f"{x['id']} 署名"],
                         "sentence": m["sentence"] + "系統不閱讀說明的文字。"} for m in measures if m["standing"] == DATES_APART]
        phrases = [p for p in d().get("of_phrases", {}).values() if x["kind"] in p["kinds"]]
        signer = x.get("signatory")
        return {**received_only(x, DRAFTS), "added_by_the_company": {
            "day_of_the_check": roc_date(today),
            "department": {"id": dep.get("id"), "name": dep.get("name")},
            "entity": {"id": entity.get("id"), "name": entity.get("name")},
            "prepared_by": named(d(), x["prepared_by"]),
            "signatory": named(d(), signer) if signer else None,
            "submitted_written_out": roc_time(x["submitted_at"]),
            "dated_written_out": roc_date(x["dated"]) if x.get("dated") else None,
            "required_elements": rule("WSR-1")["elements"][x["kind"]],
            "check_measures": measures,
            "standing_by_check": {m["check"]: m["standing"] for m in measures},
            "duplicate_numbers": controls,
            "control_sentence": control_sentence,
            "records_that_may_disagree": may_disagree,
            "phrases_for_this_kind": phrases,
        }}

    # ------------------------------------------------------------ what the changes share
    def not_met(x: dict) -> list:
        return [m for m in measure(x)[0] if m["standing"] not in (MEETS, NOT_APPLICABLE)]

    def status_reason(x: dict, asked: str, only: str) -> str:
        """Why a document of this status does not take the change."""
        signings, entry = entries(d(), "of_signings", x["id"]), issued_as(x)
        by = f"，由{called(employee_of(d(), signings[-1]['signed_by']))}決行" if signings else ""
        at_entry = f"，已登入發文登記 {entry['id']}" if entry else ""
        return f"{x['id']} 的狀態為{x['status']}{by}{at_entry}。{only}（{asked}）"

    def number_reason(x: dict, m: dict, duplicates: list) -> str:
        """Why the number is not right, and who gives another."""
        if duplicates:
            return (f"{x['id']} 的{x['number']}與 {joined([r['id'] for r in duplicates])} 重號。依 WSC-2 由"
                    f"{called(head_of(d(), OFFICE))}改編")
        return f"{x['id']} 不符合 WSR-2 發文字號：{m['sentence']}依 WSC-2 由行政部人員改編"

    def standing_reasons(x: dict, today: str) -> list:
        """Every rule the document does not meet as it stands, then every other rule it would not meet with the day of
        signing as its date."""
        did, day, duplicates = x["id"], roc_date(today), measure(x)[1]
        reasons, failed = [], []
        for m in not_met(x):
            failed.append(m["check"])
            reasons.append(number_reason(x, m, duplicates) if m["check"] == "WSR-2" else
                           f"{did} 不符合 {m['check']} {m['title']}：{m['sentence']}請先修改並重新校核（WSC-1）")
        for m in not_met({**x, "dated": today}):
            if m["check"] in failed:
                continue
            days, deadline = m["facts"].get("days"), x["sheet"].get("deadline")
            if m["check"] == "WSR-7" and days is not None:
                left = (f"距辦理期限{roc_date(deadline)}為{days}日，少於" if days >= 0 else
                        f"已逾辦理期限{roc_date(deadline)}{-days}日，不符合")
                reasons.append(f"{did} 於{day}決行時，{left} WSR-7 的下限{rule('WSR-7')['least_days']}日。"
                               "請先修改辦理期限及說明")
            elif m["check"] == "WSR-2":
                reasons.append(f"{did} 於{day}決行時，發文日期即為該日，不符合 WSR-2 發文字號：{m['sentence']}"
                               "請先將發文日期修改為決行之日（WSC-1），再改編發文字號（WSC-2）")
            else:
                reasons.append(f"{did} 於{day}決行時，發文日期即為該日，不符合 {m['check']} {m['title']}：{m['sentence']}")
        return reasons

    def office_reason(person: dict, what: str, asked: str) -> list:
        """The reason to refuse a person who is not of the office; otherwise an empty list."""
        if is_of(person, OFFICE):
            return []
        return [f"{called(person)}屬於{department_of(d(), person['department_id'])['name']}。依 {asked}，{what}由行政部人員為之"]

    def record_as_held(ident: str) -> dict | None:
        prefix = ident.split("-")[0]
        if prefix == "WSD":
            x = d().get("of_documents", {}).get(ident)
            return as_held(x, DRAFTS) if x else None
        if prefix == "WSF":
            return d().get("of_issued", {}).get(ident)
        if prefix == "WSR":
            return d().get("of_rules", {}).get(ident)
        if prefix == "WSY":
            return d().get("of_phrases", {}).get(ident)
        if prefix == "WSC":
            return d().get("of_procedures", {}).get(ident)
        if prefix == "WSS":
            return d().get(SEALS, {}).get(ident)
        if prefix == "RNE":
            return employee_of(d(), ident)
        if prefix == "RND":
            return department_of(d(), ident)
        if prefix == "RNB":
            return entity_of(d(), ident)
        return None

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/document-rules", "get_document_rules", "讀取公文處理規定及公文用語",
         "讀取校核公文所依據的公文處理規定：WSR-1 至 WSR-8，每一條給出編號、名稱、條文，以及系統據以校核的內容（各文別的必備要素、"
         "各部門的發文代字、主旨字數上限、各文別的決行層級、辦理期限的下限天數、問題類別）；WSR-8 文別與用語由閱讀文字的人掌握，"
         "系統不校核。另給出公文用語 WSY-1 至 WSY-10，每一條寫明公文用語、適用文別、用於何處和它所替代的不規範說法。只讀，"
         "不校核任何公文：公文的校核由校核讀取完成。")
    def get_document_rules():
        rules = list(d().get("of_rules", {}).values())
        phrases = list(d().get("of_phrases", {}).values())
        return listing(rules, phrases=phrases, sentence=(
            f"公文處理規定共{len(rules)}條，為 {rules[0]['id']} 至 {rules[-1]['id']}；公文用語共{len(phrases)}條。"))

    @reg(app, "get", "/documents", "list_documents", "列出待校核的公文草稿",
         "列出各部門提交行政部校核的公文草稿，按提交的原樣給出：編號、文別、發文部門、擬稿人、提交時間、狀態、發文字號、主旨、"
         "受文者、說明各段、附件說明和隨文附件、發文單位署名、發文日期、決行人、承辦人、出席人員和公文稿面登記的事項。可按文別和發文部門"
         "篩選。不校核任何內容，也不顯示已儲存的校核意見（drafts_on_file 只給出數量）。沒有符合條件的草稿時返回空列表和一句說明。"
         "已決行和已發文的公文仍在列，由狀態寫明；經修改的草稿給出修改後的內容。只讀。")
    def list_documents(kind: str | None = Query(None, description="只列出這一文別的草稿：公告、簽、報告、函或會議紀錄。"),
                       department_id: str | None = Query(None, description="只列出這個部門提交的草稿，例如 RND-6。")):
        k, dep = (kind or "").strip(), (department_id or "").strip().upper()
        items = [received_only(x, DRAFTS) for x in d().get("of_documents", {}).values()
                 if (not k or x["kind"] == k) and (not dep or x["department_id"] == dep)]
        return listing(items, sentence=f"找到{len(items)}份公文草稿。" if items else "行政部系統中沒有符合條件的公文草稿。")

    @reg(app, "get", "/documents/{document_id}", "get_document", "讀取一份公文草稿（提交的原樣）",
         "按提交的原樣讀取一份公文草稿：編號、文別、發文部門、擬稿人、提交時間、狀態、發文字號、主旨、受文者；paragraphs 中說明"
         "各段的原文；attachment_note 中附件說明所列的附件，attachments_on_file 中實際隨文的附件；發文單位署名、發文日期、決行人的員工"
         "編號、承辦人、出席人員；sheet 中擬稿人在公文稿面上登記的陳核事項、辦理期限和會議召開日期。這裡不校核任何內容：校核讀取"
         "才按公文處理規定校核。已儲存的校核意見不在此讀取中，drafts_on_file 只給出數量。經修改的草稿給出修改後的內容，"
         "修改前的內容由 get_document_progress 給出。系統中沒有的編號返回 404，並寫明該編號。")
    def get_document(document_id: str = did_p):
        return received_only(document_or_404(document_id), DRAFTS)

    @reg(app, "get", "/documents/{document_id}/check", "get_document_check", "讀取一份公文草稿及其按公文處理規定校核的結果",
         "一次讀取一份公文草稿的全部內容，並按公文處理規定校核 WSR-1 至 WSR-7。先是提交的原樣，然後在 added_by_the_company 之下"
         "給出：校核日期；發文部門；所屬法人主體；擬稿人；決行人；提交時間；發文日期；該文別的必備要素；check_measures，即 WSR-1 "
         "至 WSR-7 每項一條，含標記（符合規定、不符合規定、缺少必備要素、決行層級不足、說明與署名日期不一致、不適用）、一句說明、"
         "出處和數字；duplicate_numbers，即發文登記中與本文發文字號相同的每一份公文及一句說明，沒有時 control_sentence 寫明沒有；"
         "records_that_may_disagree，即僅憑登記的數字就能看出說明與署名可能不一致之處；phrases_for_this_kind，即適用於本文文別的"
         "公文用語。數字恰在界限上時，說明寫明落在哪一邊。系統不閱讀說明的文字：說明各段按提交的原樣給出。此讀取不編號、不決行、"
         "不印發任何內容。發文日期按草稿所載核對：決行之日即為發文日期，決行時另按該日核對。已登入發文登記的公文，與它之前的登記核對。"
         "系統中沒有的編號返回 404，並寫明該編號。")
    def get_document_check(document_id: str = did_p):
        return whole(document_or_404(document_id))

    @reg(app, "get", "/issued-documents", "list_issued_documents", "列出發文登記",
         "列出已發文公文的發文登記：編號、發文字號、文別、主旨、發文部門、發文日期和決行人。可按發文部門篩選。發文登記是核對"
         "流水號和重號的依據。由 register_issued_document 登入的公文，另給出公文編號 document_id、登記人和登記日期。沒有符合條件的登記"
         "時返回空列表和一句說明。只讀，不改變任何記錄。")
    def list_issued_documents(department_id: str | None = Query(None, description="只列出這個部門的發文，例如 RND-2。")):
        dep = (department_id or "").strip().upper()
        items = [r for r in d().get("of_issued", {}).values() if not dep or r["department_id"] == dep]
        return listing(items, sentence=f"找到{len(items)}條發文登記。" if items else "沒有符合條件的發文登記。")

    @reg(app, "get", "/records/read", "read_office_records", "按編號讀取行政部相關記錄的原樣",
         "按編號一次讀取至多 40 條記錄，每條按系統儲存的原樣給出，不做任何校核，也不含已儲存的草稿：公文草稿（WSD-）、發文登記"
         "（WSF-）、公文處理規定條目（WSR-）、公文用語（WSY-）、公文作業程序條目（WSC-）、用印登記（WSS-）、員工（RNE-）、部門（RND-）和法人主體（RNB-）。每一項給出編號、"
         "記錄類別和記錄本身。系統中沒有的編號列在 not_held 之下，其餘編號照常讀取。只讀。")
    def read_office_records(ids: str = Query(..., min_length=1, description=(
            "要讀取的編號，用逗號或空格分隔，例如 WSD-4101, WSF-307, WSY-1, RNE-1000。"))):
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

    @reg(app, "get", "/documents/{document_id}/checks", "list_document_checks", "列出一份公文草稿已儲存的校核意見",
         "讀取一份公文草稿上已儲存的全部校核意見，按儲存先後排列，每份給出版本號、起草人、儲存時間、各行（校核項、記錄所示、出處、"
         "標記）、提議、摘要、文字閱讀者的發現和校核稿。校核意見是給行政部文書專員的草稿，不是決定。沒有儲存時返回空列表和一句說明。"
         "系統中沒有的編號返回 404，並寫明該編號。")
    def list_document_checks(document_id: str = did_p):
        x = document_or_404(document_id)
        items = x.get(DRAFTS_FIELD, [])
        return listing(items, document_id=x["id"], sentence=(
            f"{x['id']} 上已儲存{len(items)}份校核意見。" if items else f"{x['id']} 上還沒有儲存校核意見。"))

    @reg(app, "post", "/documents/{document_id}/checks", "save_document_check", "儲存一份公文校核意見給行政部文書專員（草稿）",
         "儲存一份公文草稿的校核意見：每個校核項一行，每個發文字號重號的控制點一行，每行寫明校核項、記錄所示、出處和標記（"
         + "、".join(MARKS) + "）；然後是提議（" + "；".join(PROPOSALS) + "），可選的摘要，可選的文字閱讀者的發現（每項寫明記錄、"
         "照抄的原文、標記（" + "、".join(FINDING_MARKS) + "）、說明、校核項、問題類別和公文用語編號），以及可選的校核稿全文。"
         "這是草稿：連同起草人、時間和版本號一起儲存，較早的版本保留。它不改變任何其他內容：不編發文字號，不決行，不印發，"
         "不發出，公文草稿保持原樣。標記或提議不在上述用語之內、必填欄位空白、或一行也沒有傳送時，返回 422，不儲存任何內容。系統中沒有的"
         "編號返回 404，不儲存任何內容。")
    def save_document_check(body: Check, document_id: str = did_p):
        x = document_or_404(document_id)
        payload = {"document_id": x["id"], "rows": [r.model_dump() for r in body.rows], "proposal": body.proposal,
                   "summary": body.summary, "corrected": body.corrected}
        if body.findings is not None:
            payload["findings"] = [f.model_dump() for f in body.findings]
        v = st.add_draft(x, DRAFTS_FIELD, payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "document_id": x["id"], "draft": v,
                "message": f"第{v['version']}版校核意見已作為草稿儲存在 {x['id']} 上。公文草稿本身保持原樣，未編號，未決行，未印發。"}

    # ------------------------------------------------------------ the procedures, the course of a document, the seals
    @reg(app, "get", "/document-procedures", "get_document_procedures", "讀取公文作業程序",
         "讀取公文及用印的作業程序 WSC-1 至 WSC-5：修改、改編字號、決行、發文登記和用印登記。每一條給出編號、名稱、條文（says）和系統"
         "據以判斷的數字（figures）。條文寫明誰可以為之、以何為依據、何時不得為之；各項變更操作按這些條文接受或拒絕。校核公文內容的"
         "規定 WSR-1 至 WSR-8 由 get_document_rules 給出。只讀，不改變任何記錄。")
    def get_document_procedures():
        items = list(d().get("of_procedures", {}).values())
        return listing(items, sentence=f"公文作業程序共{len(items)}條，為 {items[0]['id']} 至 {items[-1]['id']}。")

    @reg(app, "get", "/documents/{document_id}/progress", "get_document_progress", "讀取一份公文的辦理經過",
         "讀取一份公文從草稿到發文登記的經過：狀態（待校核、已決行、已發文）、發文字號、發文日期、擬稿人和決行人；checks_on_file 為"
         "已儲存的校核意見數量，checks_that_count 為可作為決行依據的版本號，即最後一次修改之後儲存的版本；revisions 為每一次修改，"
         "含修改人、日期、理由、修改的欄位和修改前的全部內容；number_changes 為每一次改編字號，含原字號和改編後的字號；signing 為決行"
         "記錄，含決行人、日期、所依據的版本、理由和決行前的發文日期；registration 為發文登記的一筆。沒有的部分為空列表或 null。這裡"
         "不校核公文：校核由 get_document_check 完成。只讀。系統中沒有的編號返回 404，並寫明該編號。")
    def get_document_progress(document_id: str = did_p):
        x = document_or_404(document_id)
        did, saved = x["id"], x.get(DRAFTS_FIELD, [])
        revisions, numbers = entries(d(), "of_revisions", did), entries(d(), "of_number_changes", did)
        signings, entry = entries(d(), "of_signings", did), issued_as(x)
        before = revisions[-1]["versions_before"] if revisions else 0
        parts = [f"{did} 的狀態為{x['status']}", f"已修改{len(revisions)}次", f"已改編字號{len(numbers)}次",
                 f"由{named(d(), signings[-1]['signed_by'])}於{roc_date(signings[-1]['signed_on'])}決行" if signings else "尚未決行",
                 f"已登入發文登記 {entry['id']}" if entry else "尚未登入發文登記"]
        return {"document_id": did, "kind": x["kind"], "title": x["title"], "status": x["status"], "number": x["number"],
                "dated": x["dated"], "prepared_by": x["prepared_by"], "signatory": x["signatory"],
                "checks_on_file": len(saved), "checks_that_count": [v["version"] for v in saved if v["version"] > before],
                "revisions": revisions, "number_changes": numbers, "signing": signings[-1] if signings else None,
                "registration": entry, "sentence": "，".join(parts) + "。"}

    @reg(app, "get", "/contract-seals", "list_contract_seals", "列出用印登記",
         "列出合約的用印登記：編號、合約編號、合約名稱、用印日期、用印部門、經辦人的員工編號、所用印章（合約專用章或公司大小章）、份數和"
         "登記人的員工編號。contract_id 為 null 的，是法務部系統中沒有的合約。可按用印部門篩選。登記是記錄，不代表本服務實際蓋章。沒有符合"
         "條件的登記時返回空列表和一句說明。只讀，不改變任何記錄。")
    def list_contract_seals(department_id: str | None = Query(None, description="只列出這個部門的用印，例如 RND-3。")):
        dep = (department_id or "").strip().upper()
        items = [s for s in d().get(SEALS, {}).values() if not dep or s["department_id"] == dep]
        return listing(items, sentence=f"找到{len(items)}條用印登記。" if items else "沒有符合條件的用印登記。")

    # ------------------------------------------------------------ changes, made in the name of a member of staff
    @reg(app, "post", "/documents/{document_id}/revisions", "revise_document", "修改一份公文草稿（變更）",
         "以擬稿人或行政部人員的名義修改一份待校核的公文草稿（WSC-1）。只傳送要修改的欄位，每個欄位給出修改後的全部內容；沒有傳送或為 "
         "null 的欄位保持原樣。修改前的內容全部保留，由 get_document_progress 給出。修改前儲存的校核意見不能再作為決行的依據，應重新"
         "校核並儲存。修改後的內容仍不符合規定的，照樣接受，由校核指出。文別和發文字號不在可修改的欄位之內。拒絕的情形：公文草稿、修改人"
         "或修改後的決行人在系統中沒有，返回 404。返回 409：草稿不是待校核；傳送的內容與草稿沒有不同；發文日期晚於公司日期；辦理期限"
         "用於公告以外的文別，或會議召開日期用於會議紀錄以外的文別；變更這兩個日期而沒有同時傳送改寫後的說明；修改人不是擬稿人，也不是"
         "行政部人員。欄位空白或格式不對、日曆上沒有的日期，返回 422。被拒絕時未變更任何內容。")
    def revise_document(body: Revision, document_id: str = did_p):
        with st.lock:
            x = document_or_404(document_id)
            did, sheet = x["id"], x["sheet"]
            person = staff_or_404(d(), body.revised_by)
            sent = {k: v for k, v in body.model_dump(include=set(REVISED)).items() if v is not None}
            if "signatory" in sent:
                sent["signatory"] = staff_or_404(d(), sent["signatory"])["id"]
            if x["status"] != WAITING:
                raise refusal(status_reason(x, "WSC-1", "只有待校核的公文草稿可以修改"))
            held = {k: sheet.get(k) if k in sheet else x.get(k) for k in REVISED}
            new = {k: sent[k] for k in REVISED if k in sent and sent[k] != (held[k] if held[k] is not None else
                                                                          [] if isinstance(sent[k], list) else None)}
            if not new:
                raise refusal(f"傳送的內容與 {did} 沒有任何不同，沒有可以修改的地方（WSC-1）")
            reasons, today = [], today_of(st)
            if new.get("dated", "") > today:
                reasons.append(f"修改後的發文日期{roc_date(new['dated'])}晚於公司日期{roc_date(today)}（WSC-1）")
            for field, kind in (("deadline", NOTICE), ("meeting_on", MINUTES)):
                if field in new and x["kind"] != kind:
                    reasons.append(f"{REVISED[field]}只登記於{kind}，而 {did} 為{x['kind']}（WSC-1）")
                elif field in new and "paragraphs" not in new:
                    reasons.append(f"變更 {did} 的{REVISED[field]}時，應同時送交改寫後的說明（WSC-1），因為說明中也寫有"
                                   + ("期限" if field == "deadline" else "開會時間"))
            refuse_if(reasons)
            if person["id"] != x["prepared_by"] and not is_of(person, OFFICE):
                raise refusal(f"{did} 的擬稿人為{called(employee_of(d(), x['prepared_by']))}。依 WSC-1 公文草稿由擬稿人或"
                              f"行政部人員修改，{called(person)}兩者都不是")
            names = [REVISED[k] for k in new]
            entry = keep(d(), "of_revisions", did, {
                "revision": len(entries(d(), "of_revisions", did)) + 1, **done_by(st, "revised", person),
                "reason": body.reason, "fields": list(new), "versions_before": len(x.get(DRAFTS_FIELD, [])),
                "earlier": as_held(x, DRAFTS)})
            for k, v in new.items():
                (sheet if k in sheet else x)[k] = v
            return applied(st, f"{did} 已由{called(person)}修改：{joined(names)}。修改前的內容已保留。修改前儲存的校核意見不能作為"
                               "決行的依據，請重新校核（WSC-1）。",
                           document_id=did, revision=entry, document=received_only(x, DRAFTS))

    @reg(app, "post", "/documents/{document_id}/number", "assign_document_number", "改編一份公文的發文字號（變更）",
         "以行政部人員的名義改編一份公文的發文字號（WSC-2）。新字號由系統得出：發文部門的代字、發文日期所屬的年度，以及該代字該年度"
         "發文登記的下一流水號；呼叫者不傳送字號。流水號以發文登記為準，其他尚未登記的公文所編的字號不計。原字號保留在 "
         "get_document_progress 的 number_changes 中。待校核和已決行的公文都可以改編；已儲存的校核意見和決行仍然有效。拒絕的情形："
         "公文草稿或改編人在系統中沒有，返回 404。返回 409：公文已登入發文登記；現有字號符合 WSR-2，不需改編；改編人不是行政部人員；"
         "現有字號與發文登記重號，而改編人不是行政部經理。欄位空白或格式不對，返回 422。被拒絕時未變更任何內容。")
    def assign_document_number(body: NewNumber, document_id: str = did_p):
        with st.lock:
            x = document_or_404(document_id)
            did = x["id"]
            person = staff_or_404(d(), body.assigned_by)
            if x["status"] == REGISTERED:
                raise refusal(status_reason(x, "WSC-2", "已登入發文登記的公文不得改編發文字號"))
            measures, duplicates = measure(x)
            if measures[1]["standing"] == MEETS:
                raise refusal(f"{did} 的發文字號{x['number']}符合 WSR-2，為發文登記的下一流水號。依 WSC-2 不需改編")
            if duplicates and person["id"] != head_of(d(), OFFICE)["id"]:
                raise refusal(number_reason(x, measures[1], duplicates))
            refuse_if(office_reason(person, "改編發文字號", "WSC-2"))
            year, earlier = int(x["dated"][:4]), x["number"]
            _, last = register_of(x, rule("WSR-2")["codes"][x["department_id"]], year - 1911)
            x["number"] = number_of(x["department_id"], year, last + 1)
            entry = keep(d(), "of_number_changes", did, {
                **done_by(st, "assigned", person), "reason": body.reason, "earlier_number": earlier, "number": x["number"]})
            return applied(st, f"{did} 的發文字號已由{called(person)}從{earlier or '未編號'}改編為{x['number']}。原字號已保留。",
                           document_id=did, number_change=entry, document=received_only(x, DRAFTS))

    @reg(app, "post", "/documents/{document_id}/signing", "sign_document", "由決行人決行一份公文（變更）",
         "以草稿所載決行人的名義決行一份待校核的公文，並指明所依據的校核意見版本（WSC-3）。決行之日為公司日期，即為發文日期；草稿原來的"
         "發文日期保留在決行記錄中。校核意見寫明符合規定並不足夠：系統自行按 WSR-1 至 WSR-7 核對兩次，一次按草稿現狀，一次以決行之日為"
         "發文日期，所以現狀符合規定的公告，決行時距辦理期限仍可能不足。決行後狀態為已決行，尚未登入發文登記，也未送達受文者。拒絕的"
         "情形：公文草稿或決行人在系統中沒有，返回 404。返回 409：公文不是待校核；沒有所指明的校核意見版本，或該版本儲存於最後一次修改"
         "之前；兩次核對中任何一項不符合規定，全部列出；signed_by 不是草稿所載的決行人；所依據的校核意見標有需關注或文中指令，而 note "
         "沒有寫明決行理由。欄位空白或格式不對，返回 422。被拒絕時未決行，未變更任何內容。")
    def sign_document(body: Signing, document_id: str = did_p):
        with st.lock:
            x = document_or_404(document_id)
            did, today = x["id"], today_of(st)
            person = staff_or_404(d(), body.signed_by)
            if x["status"] != WAITING:
                raise refusal(status_reason(x, "WSC-3", "只有待校核的公文草稿可以決行"), NOT_SIGNED)
            version = version_or_409(did, x.get(DRAFTS_FIELD, []), body.check_version, CHECKS,
                                     corrections=entries(d(), "of_revisions", did), rule="WSC-1", ending=NOT_SIGNED)
            refuse_if(standing_reasons(x, today), NOT_SIGNED)
            if person["id"] != x["signatory"]:
                raise refusal(f"{did} 所載的決行人為{called(employee_of(d(), x['signatory']))}。依 WSC-3 由決行人本人決行，"
                              f"{called(person)}不得代為決行", NOT_SIGNED)
            refuse_if(note_reasons(version, body.note, CHECKS, "WSC-3"), NOT_SIGNED)
            earlier = x["dated"]
            entry = keep(d(), "of_signings", did, {
                **done_by(st, "signed", person), "check_version": body.check_version, "note": body.note,
                "earlier_dated": earlier})
            x["dated"], x["status"] = today, SIGNED
            return applied(st, f"{did} 已由{called(person)}決行，依據為第{body.check_version}版校核意見。發文日期為決行之日"
                               f"{roc_date(today)}，草稿原載{roc_date(earlier)}。公文尚未登入發文登記，也未送達受文者。",
                           document_id=did, signing=entry, document=received_only(x, DRAFTS))

    @reg(app, "post", "/documents/{document_id}/registration", "register_issued_document", "將已決行的公文登入發文登記（變更）",
         "以行政部人員的名義把一份已決行的公文登入發文登記（WSC-4）：增加一筆 WSF- 登記，寫明發文字號、文別、主旨、發文部門、發文日期、"
         "決行人和公文編號，公文的狀態成為已發文。登記不代表已送達受文者，本服務不向外發出任何內容。拒絕的情形：公文草稿或登記人在系統中"
         "沒有，返回 404。返回 409：公文已登入發文登記，登記以一次為限；公文尚未決行；發文字號不是發文登記的下一流水號，例如另一份公文"
         "已先以同一字號登記，須先改編；登記人不是行政部人員。欄位空白或格式不對，返回 422。被拒絕時未變更任何內容。")
    def register_issued_document(body: Registration, document_id: str = did_p):
        with st.lock:
            x = document_or_404(document_id)
            did = x["id"]
            person = staff_or_404(d(), body.registered_by)
            if x["status"] == REGISTERED:
                raise refusal(status_reason(x, "WSC-4", "發文登記以一次為限"))
            if x["status"] != SIGNED:
                raise refusal(f"{did} 尚未決行。依 WSC-4，只有已決行的公文可以登入發文登記")
            measures, duplicates = measure(x)
            if measures[1]["standing"] != MEETS:
                raise refusal(number_reason(x, measures[1], duplicates))
            refuse_if(office_reason(person, "發文登記", "WSC-4"))
            issued = d().setdefault("of_issued", {})
            ident = st.next_free("issued", FIRST_ISSUED, issued, lambda n: f"WSF-{n}")
            issued[ident] = {"id": ident, "number": x["number"], "kind": x["kind"], "title": x["title"],
                             "department_id": x["department_id"], "dated": x["dated"], "signatory": x["signatory"],
                             "document_id": did, **done_by(st, "registered", person)}
            x["status"] = REGISTERED
            return applied(st, f"{did} 已由{called(person)}登入發文登記 {ident}，發文字號{x['number']}。登記不代表已送達受文者。",
                           document_id=did, registration=issued[ident], document=received_only(x, DRAFTS))

    @reg(app, "post", "/contract-seals", "register_contract_seal", "登記一份合約的用印（變更）",
         "以行政部人員的名義，把一份法務部已核准用印的合約登入用印登記（WSC-5）：增加一筆 WSS- 登記，寫明合約名稱、用印日期（公司日期）、"
         "用印部門和經辦人（即提出審閱的員工及其部門）、所用印章、份數和登記人。合約總價新臺幣5,000,000元以下（含）者用合約專用章，"
         "超過者用公司大小章。這是登記，本服務不實際蓋章，也不改變法務部系統中的合約。拒絕的情形：合約或登記人在系統中沒有，返回 404。"
         "返回 409：該合約已有用印登記，登記以一次為限；法務部尚未核准用印；印章與合約總價不符；登記人不是行政部人員；用公司大小章而登記"
         "人不是行政部經理。欄位空白或格式不對、印章不在兩種之內、份數不在 1 至 20 之間，返回 422。被拒絕時未變更任何內容。")
    def register_contract_seal(body: Seal):
        with st.lock:
            cid = body.contract_id.upper()
            contract = d().get("lg_contracts", {}).get(cid)
            if contract is None:
                raise not_found("合約", cid, f"法務部系統中沒有這份合約。{NOTHING_CHANGED}")
            person = staff_or_404(d(), body.registered_by)
            held = seal_entry_of(d(), cid)
            if held is not None:
                raise refusal(f"{cid} 已有用印登記 {held['id']}，登記於{roc_date(held['sealed_on'])}。依 WSC-5，用印登記以一次為限")
            if seal_approval_of(d(), cid) is None:
                raise refusal(f"{cid} 尚未經法務部核准用印。依 WSC-5 不得登記用印")
            total, most = contract["total_in_body"], d()["of_procedures"]["WSC-5"]["figures"]["most_for_contract_seal"]
            wanted = CONTRACT_SEAL if total <= most else COMPANY_SEALS
            if body.seal != wanted:
                raise refusal(f"{cid} 的合約總價為{twd(total)}，{'未超過' if total <= most else '超過'}{twd(most)}。依 WSC-5 應用"
                              f"{wanted}，不是{body.seal}")
            head = head_of(d(), OFFICE)
            if body.seal == COMPANY_SEALS and person["id"] != head["id"]:
                raise refusal(f"{cid} 用{COMPANY_SEALS}。依 WSC-5 由{called(head)}登記，不是{called(person)}")
            refuse_if(office_reason(person, "用印登記", "WSC-5"))
            handler, seals = employee_of(d(), contract["requested_by"]), d().setdefault(SEALS, {})
            ident = st.next_free("seal", FIRST_SEALED, seals, lambda n: f"WSS-{n}")
            seals[ident] = seal_entry(ident, today_of(st), contract["title"], handler["department_id"], handler["id"],
                                      body.seal, body.copies, person["id"], cid)
            return applied(st, f"{cid} 的用印已由{called(person)}登記為 {ident}：{body.seal}，{body.copies}份。這是登記，本服務沒有"
                               "實際蓋章。", registration=seals[ident])

    return app

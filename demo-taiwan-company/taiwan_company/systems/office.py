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
and the corrected draft. Nothing here numbers, signs, issues or sends a document, or changes one.
"""

from __future__ import annotations

import re
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import roc_date, roc_time, days_between
from ..seed_office import (COMPANY_HEAD, DEPARTMENT_HEAD, DRAFTS_FIELD, ELEMENT_FIELDS, LEVELS, MINUTES, NOTICE,
                           REQUEST, STAFF)
from ..seed_registry import department_of, employee_of, entity_of, named
from .text_shared import TrimmedModel, as_held, clean_choice, joined, received_only

KEY = "office"
ORDER = 4
TITLE = "行政部"
LINE = "公文處理規定 WSR-1 至 WSR-8 及公文用語、發文登記、待校核的公文草稿，以及儲存為草稿的公文校核意見。"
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
PREFIXES = {"WSD": "公文草稿", "WSF": "發文登記", "WSR": "公文處理規定條目", "WSY": "公文用語", "RNE": "員工",
            "RND": "部門", "RNB": "法人主體"}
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


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "榕汐集團（模擬）的行政部系統。它儲存公司的公文處理規定（WSR-1 至 WSR-8，每一條的要求和據以校核的數字）和公文用語"
        "（WSY-1 至 WSY-10），已發文公文的發文登記，以及各部門提交校核的公文草稿（公告、簽、報告、函、會議紀錄：文頭、主旨、"
        "說明各段、附件說明、署名，以及擬稿人在公文稿面上登記的事項）。對一份草稿，一次讀取即按公文處理規定校核各項，結果放在 "
        "added_by_the_company 之下。儲存的校核意見都是草稿：這裡沒有任何操作會編發文字號、決行、印發、發出或修改公文。"))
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
            same = [r for r in d().get("of_issued", {}).values() if NUMBER.match(r["number"])
                    and NUMBER.match(r["number"]).group(1) == used and int(NUMBER.match(r["number"]).group(2)) == year]
            last = max([int(NUMBER.match(r["number"]).group(3)) for r in same] or [0])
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
            said = f"決行人為{named(d(), signer)}，決行層級為{level}；{kind}須由{allowed}決行"
            if LEVELS.index(level) >= LEVELS.index(need):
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
         "篩選。不校核任何內容，也不顯示已儲存的校核意見（drafts_on_file 只給出數量）。沒有符合條件的草稿時返回空列表和一句說明。只讀。")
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
         "才按公文處理規定校核。已儲存的校核意見不在此讀取中，drafts_on_file 只給出數量。系統中沒有的編號返回 404，並寫明該編號。")
    def get_document(document_id: str = did_p):
        return received_only(document_or_404(document_id), DRAFTS)

    @reg(app, "get", "/documents/{document_id}/check", "get_document_check", "讀取一份公文草稿及其按公文處理規定校核的結果",
         "一次讀取一份公文草稿的全部內容，並按公文處理規定校核 WSR-1 至 WSR-7。先是提交的原樣，然後在 added_by_the_company 之下"
         "給出：校核日期；發文部門；所屬法人主體；擬稿人；決行人；提交時間；發文日期；該文別的必備要素；check_measures，即 WSR-1 "
         "至 WSR-7 每項一條，含標記（符合規定、不符合規定、缺少必備要素、決行層級不足、說明與署名日期不一致、不適用）、一句說明、"
         "出處和數字；duplicate_numbers，即發文登記中與本文發文字號相同的每一份公文及一句說明，沒有時 control_sentence 寫明沒有；"
         "records_that_may_disagree，即僅憑登記的數字就能看出說明與署名可能不一致之處；phrases_for_this_kind，即適用於本文文別的"
         "公文用語。數字恰在界限上時，說明寫明落在哪一邊。系統不閱讀說明的文字：說明各段按提交的原樣給出。此讀取不編號、不決行、"
         "不印發任何內容。系統中沒有的編號返回 404，並寫明該編號。")
    def get_document_check(document_id: str = did_p):
        return whole(document_or_404(document_id))

    @reg(app, "get", "/issued-documents", "list_issued_documents", "列出發文登記",
         "列出已發文公文的發文登記：編號、發文字號、文別、主旨、發文部門、發文日期和決行人。可按發文部門篩選。發文登記是核對"
         "流水號和重號的依據。沒有符合條件的登記時返回空列表和一句說明。只讀，不改變任何記錄。")
    def list_issued_documents(department_id: str | None = Query(None, description="只列出這個部門的發文，例如 RND-2。")):
        dep = (department_id or "").strip().upper()
        items = [r for r in d().get("of_issued", {}).values() if not dep or r["department_id"] == dep]
        return listing(items, sentence=f"找到{len(items)}條發文登記。" if items else "沒有符合條件的發文登記。")

    @reg(app, "get", "/records/read", "read_office_records", "按編號讀取行政部相關記錄的原樣",
         "按編號一次讀取至多 40 條記錄，每條按系統儲存的原樣給出，不做任何校核，也不含已儲存的草稿：公文草稿（WSD-）、發文登記"
         "（WSF-）、公文處理規定條目（WSR-）、公文用語（WSY-）、員工（RNE-）、部門（RND-）和法人主體（RNB-）。每一項給出編號、"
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

    return app

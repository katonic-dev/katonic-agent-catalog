"""Office (総務・文書): the company's document rules (文書作成規程) BSK-1 to BSK-8 with the standard wordings (標準表現)
HYG-1 to HYG-10, the register of documents issued (文書発信簿), the draft business documents submitted for checking, the
checks saved as drafts, and the procedures (文書管理手続) BST-1 and BST-2.

For a draft the system measures what a system can from the fields of the record and what the drafter registered on the
cover sheet (起案票), against the rules: the parts its kind must show and the attachments, the form of the document
number and its place in the register, the honorific against the kind of addressee registered, the opening and closing
words and the seasonal greeting against the month of the date, the length of the subject and the number of matters, the
rank of the sender (or of the confirmer of minutes) from the registry, and the date as written, the reply deadline, the
day the minutes were written and the due dates of action items. A number the register already holds is a control
line of its own, and so is a sender below the rank. What it can see from those facts alone, minutes dated before the
meeting they record, it lists as records that may disagree. It reads no word of the body: the paragraphs are given as
submitted. The save keeps a draft check with the rows, the proposal, the summary, the findings of a reader of the words
and the checked draft.

Two changes are made in the name of a member of staff: a draft with a wrong or a duplicate number is given the next
number of the register, and a draft that meets every rule is entered in the register. Each measures the draft again and
takes no word of a saved check for it. Of a draft only its number and its status change, and the number replaced is
kept. A draft in the register is measured against the entries made before its own, so an entry never makes the draft it
belongs to a duplicate. Nothing here seals, signs or sends a document or rewrites its text, and an entry in the register
says that a number is taken, not that the document has gone out.
"""

from __future__ import annotations

import re
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg
from ..seed_common import days_between, era_date, fiscal_year, jp_date, jp_time
from ..seed_office import (ANY_MONTH, DRAFTS_FIELD, FIRST_NUMBER_CHANGE, FIRST_REGISTERED, GREETINGS, HONORIFICS, INSIDE,
                           MINUTES, NO_GREETING, OUTSIDE, PAIRS, REGISTERED, number_of)
from ..seed_registry import RANKS, department_of, employee_of, entity_of, named, rank_of
from .action_shared import (Note, StaffId, VersionNumber, Words, acted, applied, head_of, note_for_open_points,
                            only_department, refuse, saved_version, staff_or_404, who)
from .text_shared import as_held, clean_choice, joined, received_only

KEY = "office"
ORDER = 5
TITLE = "総務・文書"
LINE = ("文書作成規程 BSK-1 から BSK-8 と標準表現、文書管理手続 BST-1 と BST-2、文書発信簿、文書案、および下書きとして保存した"
        "文書チェック結果を管理しています。")
SAMPLE_READ = ("get_document", {"document_id": "BSA-4101"}, "id", "BSA-4101")

DRAFTS = {DRAFTS_FIELD: "document_checks"}
MEETS, BREAKS, MISSING, RANK_SHORT, DATES_APART, NOT_APPLICABLE = (
    "適合", "不適合", "項目不足", "職位不足", "日付の不一致", "対象外")
DUPLICATE = "文書番号の重複"
MARKS = (MEETS, BREAKS, MISSING, RANK_SHORT, DATES_APART, NOT_APPLICABLE, DUPLICATE)
MARK = Literal[MARKS]  # type: ignore[valid-type]
PROPOSALS = ("総務部長へ上申：文書番号の重複または発信者の職位不足があります",
             "総務担当へ回付：議事録の作成日と会議の開催日が整合しません。先に確認してください",
             "総務担当へ回付：項目または書式が文書作成規程に適合していません。チェック済み案に沿って修正してください",
             "総務担当へ回付：各項目は文書作成規程に適合しています",
             "総務担当へ回付：文面に要確認の指摘があります")
PROPOSAL = Literal[PROPOSALS]  # type: ignore[valid-type]
FINDING_MARKS = ("要確認", "指摘なし", "文中の指示")
FINDING_MARK = Literal[FINDING_MARKS]  # type: ignore[valid-type]
NEITHER = "どちらが正しいかは判断していません。"
CONTROL = "統制上の確認事項であり、特定の個人の責任を示すものではありません。"
SEE_CONTROL_ROW = "（統制上の確認事項の行を参照）"
MOST_IDS = 40
PREFIXES = {"BSA": "文書案", "HSB": "文書発信簿", "BSK": "文書作成規程", "HYG": "標準表現", "MNE": "社員", "MND": "部署",
            "MNG": "グループ会社", "BST": "文書管理手続", "BNH": "文書番号の付し直しの記録"}
NUMBER = re.compile(r"^(.)発第(\d{4})-(\d{3})号$")
TITLED = re.compile(r"(?:部長|課長|社長|次長|係長|主任|取締役|専務|常務|所長|支店長|担当)様")


class CheckRow(ForgivingModel):
    check: str = Field(..., min_length=1, description=(
        "この行の確認項目。番号と名称を書きます。例：BSK-2 文書番号。文書番号の重複の行は文書発信簿の番号を書きます。"
        "例：HSB-307 文書番号の重複。"))
    what_the_records_show: str = Field(..., min_length=1, description="記録の内容を1行で。日付、文字数、日数はシステムの示すとおりに書きます。")
    source: str = Field("-", description="出典：文書案の番号と箇所、または文書発信簿の番号。ない場合はハイフン1文字。")
    mark: MARK = Field(..., description="判定。次のいずれか：" + "、".join(MARKS) + "。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, MARKS)


class CheckFinding(ForgivingModel):
    record: str = Field(..., min_length=1, description="指摘の根拠とした記録の番号。例：文書案 BSA-4101。")
    quote: str = Field(..., min_length=1, description="その記録から一字一句そのまま引用した文言。")
    mark: FINDING_MARK = Field(..., description="区分。次のいずれか：" + "、".join(FINDING_MARKS) + "。")
    finding: str = Field(..., min_length=1, description="読解エージェントが、その文言から読み取ったことの説明。")
    rule: str = Field("", description="その文言に関わる文書作成規程の項目 BSK-1 から BSK-8、または「なし」。文中の指示では空欄。")
    issue: str = Field("", description="文書作成規程 BSK-8 の指摘区分から一つ。指摘のない場合は「指摘なし」。文中の指示では空欄。")
    wording: str = Field("", description="その文言を言い換える標準表現の番号。例：HYG-8。言い換えない場合は空欄。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, FINDING_MARKS)


class Check(ForgivingModel):
    rows: list[CheckRow] = Field(..., min_length=1, description=(
        "確認項目ごとに1行（BSK-1 から BSK-7 の順）、続いて文書番号の重複ごとに統制上の確認事項の行を1行。"))
    proposal: PROPOSAL = Field(..., description=(
        "次のうち最初に当てはまるもの：" + "；".join(PROPOSALS[:4]) + "。各項目が適合し、読解エージェントが要確認の指摘をした"
        "場合：" + PROPOSALS[4] + "。提案の文言だけを書き、前に「提案」とは書きません。"))
    summary: str = Field("", description="総務担当向けの数行の概要。空欄でも構いません。")
    findings: list[CheckFinding] | None = Field(None, description=(
        "任意：読解エージェントの指摘。各指摘に、根拠の記録、そのままの引用、区分（" + "、".join(FINDING_MARKS) + "）、説明、"
        "確認項目、指摘区分、標準表現の番号を書きます。ない場合、下書きに指摘は含まれません。"))
    corrected: str = Field("", description=(
        "チェック済み案：チェック結果に沿って整えた文書の全文で、総務担当が修正に使います。文書番号の付与、押印はしていません。"
        "空欄でも構いません。"))
    drafted_by: str = Field("agent", description="作成者。自由記入。")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_choice(value, PROPOSALS)


class Numbering(ForgivingModel):
    assigned_by: StaffId = Field(..., description="番号を付し直す総務部の社員の番号。例：MNE-0000。")
    reason: Words = Field(..., description="付し直す理由。空欄は認めません。")


class Registration(ForgivingModel):
    registered_by: StaffId = Field(..., description="登録する総務部の社員の番号。例：MNE-0000。")
    check_version: VersionNumber = Field(..., description="根拠とする保存済みの文書チェック結果の版番号。例：1。")
    note: Note = Field("", description=(
        "示した版またはそれより後の版の文書チェック結果に要確認または文中の指示の指摘があるときに、どのように確認したかを書きます（必須）。それ以外は空欄でも"
        "構いません。"))


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "湊葉グループ（架空）の総務・文書システムです。グループの文書作成規程（BSK-1 から BSK-8。各項目の定めと、照合に使う"
        "数値や一覧）と標準表現（HYG-1 から HYG-10）、発信済み文書の文書発信簿、各部署が総務部のチェックに提出した文書案（社外"
        "文書、社内文書、議事録。文書番号、日付、宛名、発信者、件名、頭語、時候の挨拶、本文の各段落、結語、記と以上、添付"
        "資料、および起案者が起案票に登録した事項）を保管しています。文書案1件について、1回の読み取りで文書作成規程の各項目を"
        "照合し、その結果を added_by_the_company に示します。保存するチェック結果はすべて下書きです。文書管理手続（BST-1 と "
        "BST-2）により、総務部の社員の名前で、誤りまたは重複のある文書番号を付し直し、規程に適合した文書案を文書発信簿に登録"
        "することができます。手続に反するものは断り、何も変更しません。文面を書き換える操作、押印、署名、発信はありません。"))
    st = ctx.store

    def d() -> dict:
        return st.data

    did_p = Path(..., description="文書案の番号。例：BSA-4101。")

    def document_or_404(document_id: str) -> dict:
        key = document_id.strip().upper()
        x = d().get("of_documents", {}).get(key)
        if x is None:
            raise not_found("文書案", key, "総務・文書システムにこの文書案は登録されていません。ほかの記録は読み取っておらず、"
                                       "何も保存していません。")
        return x

    def rule(ident: str) -> dict:
        return d()["of_rules"][ident]

    def procedure(ident: str) -> dict:
        return d()["of_procedures"][ident]

    def entry_of(x: dict) -> dict | None:
        """The entry of the register made for this draft."""
        return next((r for r in d().get("of_issued", {}).values() if r.get("document_id") == x["id"]), None)

    def entries_before(x: dict, mark: str, year: int) -> list:
        """The entries of one department mark and fiscal year with their running numbers, in the order they were made.
        For a draft already in the register, only those made before its own."""
        out = []
        for r in d().get("of_issued", {}).values():
            if r.get("document_id") == x["id"]:
                break
            held_number = NUMBER.match(r["number"])
            if held_number and held_number.group(1) == mark and int(held_number.group(2)) == year:
                out.append((int(held_number.group(3)), r))
        return out

    def meeting_of(x: dict) -> dict:
        return (x.get("sheet") or {}).get("meeting") or {}

    def filled(x: dict, part: str) -> bool:
        m = meeting_of(x)
        value = {
            "文書番号": x.get("number"), "日付": x.get("dated_as_written"),
            "宛名": (x.get("addressee") or {}).get("text"),
            "発信者": x.get("sender") and x.get("sender_line"), "作成者": x.get("sender"),
            "件名": x.get("subject"), "会議名": x.get("subject"), "頭語": x.get("opening"),
            "時候の挨拶": x.get("greeting"), "本文": x.get("paragraphs"), "結語": x.get("closing"),
            "以上": x.get("ends_with_ijou"), "日時": m.get("held_on") and m.get("time"), "場所": m.get("place"),
            "出席者": m.get("attendees"), "議題": m.get("agenda"), "決定事項": m.get("decisions"),
            "宿題事項": m.get("actions"),
        }.get(part)
        if isinstance(value, list):
            return bool([v for v in value if str(v).strip()])
        return bool(value)

    def required(x: dict) -> list:
        wanted = list(rule("BSK-1")["parts"][x["kind"]])
        if x["kind"] == OUTSIDE and x.get("opening") == NO_GREETING:
            wanted.remove("時候の挨拶")
        return wanted

    def measure(x: dict) -> tuple:
        did, kind = x["id"], x["kind"]
        dep = department_of(d(), x["department_id"]) or {}
        sheet, m = x.get("sheet") or {}, meeting_of(x)
        dated = x.get("dated")
        out, duplicates = [], []

        # BSK-1 the parts and the attachments
        wanted = required(x)
        missing = [p for p in wanted if not filled(x, p)]
        if kind == MINUTES:
            for n, a in enumerate(m.get("actions") or [], start=1):
                missing += [f"宿題事項{n}の{w}" for w, v in (("担当", a.get("owner")), ("期限", a.get("due"))) if not v]
        if x.get("items") and not x.get("ends_with_ijou") and "以上" not in missing:
            missing.append("「記」を結ぶ「以上」")
        listed, held = x.get("attachments_listed") or [], x.get("attachments_on_file") or []
        absent, unlisted = [a for a in listed if a not in held], [a for a in held if a not in listed]
        facts = {"required": wanted, "missing": missing, "listed": listed, "on_file": held, "absent": absent,
                 "unlisted": unlisted}
        said = []
        if missing:
            said.append(f"{kind}に必要な項目のうち、{joined(missing)}がありません")
        else:
            said.append(f"{kind}に必要な{joined(wanted)}がそろっています")
            if x.get("items"):
                said.append("「記」は「以上」で結ばれています")
        if absent:
            said.append(f"添付資料の一覧にある{joined(['「' + a + '」' for a in absent])}が保管されていません")
        if unlisted:
            said.append(f"保管されている添付資料{joined(['「' + a + '」' for a in unlisted])}が一覧にありません")
        if not absent and not unlisted:
            said.append(f"添付資料は一覧の{len(listed)}件（{joined(listed)}）がすべて保管されています" if listed
                        else "添付資料はありません")
        out.append(("BSK-1", MISSING if missing or absent or unlisted else MEETS, f"{did} 全体", "。".join(said) + "。", facts))

        # BSK-2 the document number
        number, code = x.get("number"), rule("BSK-2")["codes"].get(x["department_id"], "")
        found = NUMBER.match(number or "")
        if kind == MINUTES:
            if number:
                out.append(("BSK-2", BREAKS, f"{did} 文書番号", f"議事録には文書番号を付さないが、「{number}」と書かれています。",
                            {"number": number}))
            else:
                out.append(("BSK-2", NOT_APPLICABLE, f"{did} 文書番号", "議事録には文書番号を付さないため、対象外です。", {}))
        elif not number:
            out.append(("BSK-2", BREAKS, f"{did} 文書番号", "文書番号が書かれていないため、形式と連番を照合できません。", {}))
        elif not found:
            out.append(("BSK-2", BREAKS, f"{did} 文書番号",
                        f"文書番号「{number}」は、部署記号、発第、年度、ハイフン、3桁の連番、号の形式に合いません。", {"number": number}))
        else:
            used, year, n = found.group(1), int(found.group(2)), int(found.group(3))
            faults = []
            if used != code:
                faults.append(f"部署記号が「{used}」ですが、{dep.get('name')}の部署記号は「{code}」です")
            if dated and fiscal_year(dated) != year:
                faults.append(f"年度が{year}ですが、日付{jp_date(dated)}の属する年度は{fiscal_year(dated)}年度です")
            same = entries_before(x, used, year)
            last = max([k for k, _ in same] or [0])
            duplicates = [r for _, r in same if r["number"] == number]
            facts = {"number": number, "mark": used, "year": year, "running": n, "last_issued": last}
            head = f"文書発信簿に登録された部署記号「{used}」の{year}年度分は{last:03d}号までで"
            if entry_of(x):
                head = f"本書の登録より前に{head}"
            if duplicates:
                seq = f"{head}、本書の{n:03d}号は{joined([r['id'] for r in duplicates])}と同じ番号です{SEE_CONTROL_ROW}"
            elif n == last + 1:
                seq = f"{head}、本書は{n:03d}号で、連番に欠番も重複もありません"
            elif n <= last:
                seq = f"{head}、本書の{n:03d}号は登録済みの番号より前の番号です"
            else:
                seq = f"{head}、本書は{n:03d}号で、{n - last - 1}件の欠番があります"
            if faults or duplicates or n != last + 1:
                lead = "。".join(faults) + "。" if faults else "形式は規程どおりです。"
                out.append(("BSK-2", BREAKS, f"{did} 文書番号", f"文書番号{number}について。{lead}{seq}。", facts))
            else:
                out.append(("BSK-2", MEETS, f"{did} 文書番号", f"文書番号{number}は形式が規程どおりです。{seq}。", facts))

        # BSK-3 the addressee and the honorific
        addressee = x.get("addressee") or {}
        text = addressee.get("text") or ""
        if kind == MINUTES:
            out.append(("BSK-3", NOT_APPLICABLE, f"{did} 宛名", "議事録には宛名を書かないため、対象外です。", {}))
        elif not text:
            out.append(("BSK-3", BREAKS, f"{did} 宛名", "宛名が書かれていないため、敬称を照合できません。", {}))
        else:
            kind_of, given = addressee.get("kind"), addressee.get("honorific")
            want = rule("BSK-3")["honorifics"].get(kind_of)
            faults = []
            if want is None:
                faults.append(f"宛先の区分「{kind_of}」は規程にありません")
            else:
                if given != want:
                    faults.append(f"起案票の敬称は「{given}」と登録されています")
                if not text.endswith(want):
                    faults.append(f"宛名が敬称「{want}」で終わっていません")
            if "御中" in text and "様" in text:
                faults.append("「御中」と「様」が併用されています（「御中」を除いた形は「%s」です）"
                              % " ".join(text.replace("御中", " ").split()))
            if "各位様" in text:
                faults.append("「各位」に「様」が付いています")
            titled = TITLED.search(text)
            if titled:
                faults.append(f"役職名のあとに「様」が付いています（「{titled.group(0)}」）")
            head = f"宛名「{text}」の宛先の区分は{kind_of}で、規程の敬称は「{want}」です" if want else f"宛名は「{text}」です"
            facts = {"text": text, "kind": kind_of, "honorific": given, "wanted": want}
            if faults:
                out.append(("BSK-3", BREAKS, f"{did} 宛名", head + "。" + "。".join(faults) + "。", facts))
            else:
                out.append(("BSK-3", MEETS, f"{did} 宛名", head + "。敬称は規程どおりで、併用もありません。", facts))

        # BSK-4 the opening and closing words and the seasonal greeting
        opening, greeting, closing = x.get("opening"), x.get("greeting"), x.get("closing")
        present = [f"{name}「{value}」" for name, value in (("頭語", opening), ("時候の挨拶", greeting), ("結語", closing))
                   if value]
        if kind != OUTSIDE:
            if present:
                out.append(("BSK-4", BREAKS, f"{did} 前文",
                            f"{kind}には頭語、結語および時候の挨拶を書きませんが、{joined(present)}が書かれています。",
                            {"present": present}))
            else:
                out.append(("BSK-4", MEETS, f"{did} 前文", f"{kind}で、頭語、結語および時候の挨拶はいずれも書かれていません。",
                            {"present": []}))
        else:
            faults, said = [], []
            pairs = rule("BSK-4")["pairs"]
            if not opening or not closing:
                faults.append(f"{'頭語' if not opening else '結語'}が書かれていないため、頭語と結語の組み合わせを照合できません")
            elif opening not in pairs:
                faults.append(f"頭語「{opening}」は規程の組み合わせにありません")
            elif pairs[opening] != closing:
                faults.append(f"頭語「{opening}」に対応する結語は「{pairs[opening]}」ですが、「{closing}」と書かれています")
            else:
                said.append(f"頭語「{opening}」と結語「{closing}」は対応しています")
            month = int(str(dated)[5:7]) if dated else 0
            allowed = rule("BSK-4")["greetings"].get(str(month), [])
            if opening == NO_GREETING:
                if greeting:
                    faults.append(f"前略を用いる場合は時候の挨拶を書きませんが、「{greeting}」と書かれています")
                else:
                    said.append("前略のため、時候の挨拶はありません")
            elif not greeting:
                said.append("時候の挨拶は書かれていません（BSK-1 の行を参照）")
            elif greeting == rule("BSK-4")["any_month"]:
                said.append(f"時候の挨拶「{greeting}」は、どの月にも用いることができます")
            elif greeting in allowed:
                said.append(f"時候の挨拶「{greeting}」は、日付の月（{month}月）の挨拶に当たります")
            else:
                faults.append(f"時候の挨拶「{greeting}」は、日付の月（{month}月）の挨拶（{joined(allowed)}）にも、"
                              f"どの月にも用いることができる「{ANY_MONTH}」にも当たりません")
            facts = {"opening": opening, "greeting": greeting, "closing": closing, "month": month}
            out.append(("BSK-4", BREAKS if faults else MEETS, f"{did} 前文・末文", "。".join(said + faults) + "。", facts))

        # BSK-5 the subject and one matter to a document
        subject, most = x.get("subject") or "", rule("BSK-5")["most_chars"]
        if not subject:
            out.append(("BSK-5", BREAKS, f"{did} 件名", "件名が書かれていないため、文字数を照合できません。", {}))
        else:
            size, faults, said = len(subject), [], []
            if size > most:
                faults.append(f"件名「{subject}」は{size}文字で、上限の{most}文字を超えています")
            elif size == most:
                said.append(f"件名「{subject}」は{size}文字で、上限の{most}文字ちょうどのため適合します")
            else:
                said.append(f"件名「{subject}」は{size}文字で、上限の{most}文字以内です")
            matters = sheet.get("matters")
            if kind == MINUTES:
                said.append("議事録のため、用件の数は照合の対象外です")
            elif matters == 1:
                said.append("起案票に登録された用件の数は1件で、一件一文書に当たります")
            else:
                faults.append(f"起案票に登録された用件の数は{matters or 0}件で、一件一文書に当たりません")
            out.append(("BSK-5", BREAKS if faults else MEETS, f"{did} 件名", "。".join(said + faults) + "。",
                        {"chars": size, "matters": matters}))

        # BSK-6 the rank of the sender, or of the confirmer of minutes
        need = rule("BSK-6")["least_rank"][kind]
        role = "確認者" if kind == MINUTES else "発信者"
        person = x.get("confirmer") if kind == MINUTES else x.get("sender")
        if not person:
            out.append(("BSK-6", MISSING, f"{did} {role}", f"{role}が登録されていないため、職位を照合できません。",
                        {"required": need}))
        else:
            rank = rank_of(d(), person)
            facts = {"person": person, "rank": rank, "required": need}
            said = f"{role}は{named(d(), person)}で、職位区分は{rank}です。{kind}の{role}は{need}以上と定められています"
            if rank not in RANKS:
                out.append(("BSK-6", BREAKS, f"{did} {role}", f"{role}{person}は組織・取引先システムに登録されていません。",
                            facts))
            elif RANKS.index(rank) > RANKS.index(need):
                out.append(("BSK-6", MEETS, f"{did} {role}", said + "。適合します。", facts))
            elif rank == need:
                out.append(("BSK-6", MEETS, f"{did} {role}", said + f"。下限の{need}ちょうどのため適合します。", facts))
            else:
                out.append(("BSK-6", RANK_SHORT, f"{did} {role}",
                            said + f"。{rank}は{need}に届かないため、職位不足です。{CONTROL}", facts))

        # BSK-7 the date, the reply deadline, the day the minutes were written and the due dates
        written, least = x.get("dated_as_written"), rule("BSK-7")["least_reply_days"]
        faults, said, apart = [], [], ""
        try:
            with_era = era_date(dated) if dated else ""
        except ValueError:
            with_era = ""
        if not written:
            faults.append("日付が書かれていません")
        elif not dated:
            faults.append(f"日付は「{written}」と書かれていますが、起案票に日付が登録されていません")
        elif written == jp_date(dated):
            said.append(f"日付は「{written}」と西暦で書かれ、起案票に登録された日付と一致しています")
        elif written == with_era:
            faults.append(f"日付が「{written}」と元号で書かれています。規程は西暦で書くと定めており、起案票に登録された日付は"
                          f"{jp_date(dated)}です")
        elif "/" in written:
            faults.append(f"日付が「{written}」とスラッシュで書かれています。起案票に登録された日付は{jp_date(dated)}です")
        else:
            faults.append(f"日付は「{written}」と書かれていますが、起案票に登録された日付は{jp_date(dated)}です")
        facts = {"dated": dated, "written": written}
        if kind != MINUTES:
            reply = sheet.get("reply_by")
            if reply and dated:
                days = days_between(dated, reply)
                facts.update(reply_by=reply, days=days)
                head = f"回答の期限{jp_date(reply)}は、日付{jp_date(dated)}の{days}日後で"
                if days == least:
                    said.append(f"{head}、下限の{least}日後ちょうどのため適合します")
                elif days > least:
                    said.append(f"{head}、下限の{least}日以上後です")
                else:
                    faults.append(f"{head}、下限の{least}日に足りません")
            else:
                said.append("回答の期限は設けられていません")
        else:
            held_on, most_days = m.get("held_on"), rule("BSK-7")["most_minutes_days"]
            facts.update(held_on=held_on)
            if held_on and dated:
                if dated < held_on:
                    apart = (f"議事録の作成日は{jp_date(dated)}、起案票に登録された会議の開催日（本文にも記載）は"
                             f"{jp_date(held_on)}で、作成日が開催日より前になっています。{NEITHER}")
                else:
                    days = days_between(held_on, dated)
                    facts.update(days=days)
                    head = f"会議の開催日{jp_date(held_on)}から作成日{jp_date(dated)}までは{days}日で"
                    if days == most_days:
                        said.append(f"{head}、上限の{most_days}日ちょうどのため適合します")
                    elif days < most_days:
                        said.append(f"{head}、{most_days}日以内です")
                    else:
                        faults.append(f"{head}、{most_days}日を超えています")
                for n, a in enumerate(m.get("actions") or [], start=1):
                    if a.get("due") and a["due"] < held_on:
                        faults.append(f"宿題事項{n}の期限{jp_date(a['due'])}が、会議の開催日より前です")
        rest = "。".join(said + faults) + "。" if said or faults else ""
        standing = DATES_APART if apart else BREAKS if faults else MEETS
        source = f"{did} 本文、{did} 作成日" if apart else f"{did} 日付"
        out.append(("BSK-7", standing, source, apart + rest, facts))

        measures = [{"check": c, "title": rule(c)["title"], "standing": s, "source": src, "sentence": sentence,
                     "facts": facts} for c, s, src, sentence, facts in out]
        return measures, duplicates

    def whole(x: dict) -> dict:
        today = st.settings.company_today.isoformat()
        measures, duplicates = measure(x)
        dep = department_of(d(), x["department_id"]) or {}
        entity = entity_of(d(), dep.get("entity_id")) or {}
        controls, entry = [], entry_of(x)
        for r in duplicates:
            owner = department_of(d(), r["department_id"]) or {}
            controls.append({"id": r["id"], "number": r["number"], "subject": r["subject"], "dated": r["dated"],
                             "sentence": f"{r['id']}：文書発信簿に文書番号{r['number']}が登録済みです（{r['kind']}、件名"
                                         f"「{r['subject']}」、日付{jp_date(r['dated'])}、{owner.get('name')}）。{CONTROL}"})
        if controls:
            control_sentence = " ".join(c["sentence"] for c in controls)
        elif x["kind"] == MINUTES:
            control_sentence = "議事録には文書番号を付さないため、文書発信簿との照合はありません。"
        elif entry:
            control_sentence = f"本書は {entry['id']} として文書発信簿に登録されています。ほかに同じ文書番号はありません。"
        elif x.get("number"):
            control_sentence = "文書発信簿に本書と同じ文書番号はありません。"
        else:
            control_sentence = "本書には文書番号がありません。"
        may_disagree = [{"check": m["check"], "records": [f"{x['id']} 本文", f"{x['id']} 作成日"],
                         "sentence": m["sentence"] + "システムは本文の文言を読んでいません。"}
                        for m in measures if m["standing"] == DATES_APART]
        phrases = [p for p in d().get("of_phrases", {}).values() if x["kind"] in p["kinds"]]
        sender, confirmer = x.get("sender"), x.get("confirmer")
        # What was done with the number is given only where there is some.
        replaced = [r for r in d().get("of_number_changes", {}).values() if r["document_id"] == x["id"]]
        since = {**({"number_changes": replaced} if replaced else {}), **({"registration": entry} if entry else {})}
        return {**received_only(x, DRAFTS), "added_by_the_company": {
            "day_of_the_check": jp_date(today),
            "department": {"id": dep.get("id"), "name": dep.get("name")},
            "entity": {"id": entity.get("id"), "name": entity.get("name")},
            "prepared_by": named(d(), x["prepared_by"]),
            "sender": named(d(), sender) if sender else None,
            "confirmer": named(d(), confirmer) if confirmer else None,
            "submitted_written_out": jp_time(x["submitted_at"]),
            "dated_written_out": jp_date(x["dated"]) if x.get("dated") else None,
            "required_parts": required(x),
            "check_measures": measures,
            "standing_by_check": {m["check"]: m["standing"] for m in measures},
            "duplicate_numbers": controls,
            "control_sentence": control_sentence,
            "records_that_may_disagree": may_disagree,
            "phrases_for_this_kind": phrases,
            **since,
        }}

    def record_as_held(ident: str) -> dict | None:
        prefix = ident.split("-")[0]
        if prefix == "BSA":
            x = d().get("of_documents", {}).get(ident)
            return as_held(x, DRAFTS) if x else None
        if prefix == "HSB":
            return d().get("of_issued", {}).get(ident)
        if prefix == "BSK":
            return d().get("of_rules", {}).get(ident)
        if prefix == "BST":
            return d().get("of_procedures", {}).get(ident)
        if prefix == "BNH":
            return d().get("of_number_changes", {}).get(ident)
        if prefix == "HYG":
            return d().get("of_phrases", {}).get(ident)
        if prefix == "MNE":
            return employee_of(d(), ident)
        if prefix == "MND":
            return department_of(d(), ident)
        if prefix == "MNG":
            return entity_of(d(), ident)
        return None

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/document-rules", "get_document_rules", "文書作成規程と標準表現の読み取り",
         "文書案のチェックに使う文書作成規程を読み取ります。BSK-1 から BSK-8 の各項目について、番号、名称、条文、およびシステム"
         "が照合に使う内容（文書の種類ごとの構成項目、部署記号、宛先の区分ごとの敬称、頭語と結語の組み合わせ、月ごとの時候の"
         "挨拶、件名の文字数の上限、文書の種類ごとの発信者の職位、回答の期限と議事録の作成日の日数、指摘区分）を返します。"
         "BSK-8 文書の種類と表現は文面を読む人が扱い、システムは照合しません。あわせて標準表現 HYG-1 から HYG-10 を返し、"
         "それぞれに誤りの種類、対象とする文書の種類、言い換え前と言い換え後の表現の組を示します。読み取りのみで、文書案の照合は"
         "行いません。照合は照合結果の読み取りで行います。")
    def get_document_rules():
        rules = list(d().get("of_rules", {}).values())
        phrases = list(d().get("of_phrases", {}).values())
        return listing(rules, phrases=phrases, sentence=(
            f"文書作成規程は{len(rules)}項目（{rules[0]['id']} から {rules[-1]['id']}）、標準表現は{len(phrases)}項目です。"))

    @reg(app, "get", "/document-procedures", "get_document_procedures", "文書管理手続 BST-1 と BST-2 の読み取り",
         "文書番号の付し直しと文書発信簿への登録を、だれがどの条件で行うかを定めた文書管理手続 BST-1 と BST-2 を読み取ります。各項目"
         "に番号、名称、条文、担当する部署の番号を示します。文書案を照合する根拠となる文書作成規程 BSK-1 から BSK-8 とは別のもので、"
         "照合の結果は変わりません。読み取りのみです。")
    def get_document_procedures():
        items = list(d().get("of_procedures", {}).values())
        return listing(items, sentence=f"文書管理手続は{len(items)}項目（{joined([r['id'] for r in items])}）です。")

    @reg(app, "get", "/documents", "list_documents", "文書案の一覧",
         "各部署が総務部のチェックに提出した文書案を、提出されたままの形で一覧にします。番号、種類、部署、起案者、提出日時、"
         "状態（チェック待ちまたは登録済）、文書番号、書かれた日付と登録された日付、宛名、発信者、確認者、件名、頭語、時候の挨拶、本文の各段落、結語、記の"
         "各項と以上の有無、添付資料の一覧と保管分、起案票の登録事項を示します。文書の種類、部署、状態で絞り込めます。照合は行わず、"
         "保存済みのチェック結果も含みません（drafts_on_file に件数だけを示します）。条件に合う文書案がない場合は、空の一覧と"
         "一文の説明を返します。読み取りのみです。")
    def list_documents(kind: str | None = Query(None, description="この種類の文書案だけを一覧にします。社外文書、社内文書または議事録。"),
                       department_id: str | None = Query(None, description="この部署が提出した文書案だけを一覧にします。例：MND-4。"),
                       status: str | None = Query(None, description="この状態の文書案だけを一覧にします。チェック待ちまたは登録済。")):
        k, dep, s = (kind or "").strip(), (department_id or "").strip().upper(), (status or "").strip()
        items = [received_only(x, DRAFTS) for x in d().get("of_documents", {}).values()
                 if (not k or x["kind"] == k) and (not dep or x["department_id"] == dep) and (not s or x["status"] == s)]
        return listing(items, sentence=f"文書案が{len(items)}件見つかりました。" if items else "総務・文書システムに条件に合う文書案はありません。")

    @reg(app, "get", "/documents/{document_id}", "get_document", "文書案1件の読み取り（提出時のまま）",
         "文書案1件を提出時のままで読み取ります。番号、種類、部署、起案者、提出日時、状態、文書番号、dated_as_written に書かれた"
         "日付、dated に起案票に登録された日付、addressee に宛名の文言と宛先の区分と敬称、発信者と確認者の社員番号、"
         "sender_line に発信者の表記、件名、頭語、時候の挨拶、paragraphs に本文の各段落の原文、結語、items に記の各項、"
         "ends_with_ijou に以上の有無、添付資料の一覧と保管分、sheet に起案票の登録事項（用件の数、回答の期限、議事録では会議の"
         "日時、場所、出席者、議題、決定事項、宿題事項）を返します。照合は行いません。保存済みのチェック結果は含まず、"
         "drafts_on_file に件数だけを示します。登録のない番号には 404 を返し、その番号を示します。")
    def get_document(document_id: str = did_p):
        return received_only(document_or_404(document_id), DRAFTS)

    @reg(app, "get", "/documents/{document_id}/check", "get_document_check", "文書案1件と文書作成規程による照合結果の読み取り",
         "文書案1件の全体を1回で読み取り、文書作成規程 BSK-1 から BSK-7 で照合します。まず提出時のままの文書案を返し、"
         "added_by_the_company に次を示します：チェックの日付、部署、グループ会社、起案者、発信者、確認者、提出日時、日付、"
         "その種類に必要な構成項目、check_measures（BSK-1 から BSK-7 の各項目について、判定（適合、不適合、項目不足、職位不足、"
         "日付の不一致、対象外）、一文の説明、出典、数値）、duplicate_numbers（文書発信簿で本書と同じ文書番号を持つ文書と一文の"
         "説明。ない場合は control_sentence にその旨）、records_that_may_disagree（登録された日付だけから分かる、記録どうしが"
         "一致しない可能性がある箇所）、phrases_for_this_kind（本書の種類に使う標準表現）。番号を付し直した文書案では "
         "number_changes に前の番号と新しい番号、担当者、理由を、文書発信簿に登録した文書案では registration にその登録を示します。数値がちょうど上限または下限に"
         "当たる場合は、どちら側になるかを説明に書きます。システムは本文の文言を読みません。本文の各段落は提出時のまま返します。"
         "文書番号の付与、押印、発信は行いません。登録のない番号には 404 を返し、その番号を示します。")
    def get_document_check(document_id: str = did_p):
        return whole(document_or_404(document_id))

    @reg(app, "get", "/issued-documents", "list_issued_documents", "文書発信簿の一覧",
         "文書発信簿を一覧にします。番号、文書番号、種類、部署、件名、日付を示します。文書案から登録したものには、文書案の番号"
         "（document_id）、登録した社員と日付、根拠とした文書チェック結果の版番号、確認の内容も示します。部署で絞り込めます。"
         "文書発信簿は、文書番号の連番と重複を照合するときの根拠です。条件に合う登録がない場合は、空の一覧と一文の説明を返し"
         "ます。読み取りのみで、記録は変更しません。")
    def list_issued_documents(department_id: str | None = Query(None, description="この部署の登録だけを一覧にします。例：MND-2。")):
        dep = (department_id or "").strip().upper()
        items = [r for r in d().get("of_issued", {}).values() if not dep or r["department_id"] == dep]
        return listing(items, sentence=f"文書発信簿の登録が{len(items)}件見つかりました。" if items else "条件に合う文書発信簿の登録はありません。")

    @reg(app, "get", "/records/read", "read_office_records", "総務に関わる記録の番号による読み取り（保管のまま）",
         "番号を指定して、最大40件の記録を1回で読み取ります。各記録はシステムが保管しているままを返し、照合は行わず、保存済みの"
         "下書きも含みません。対象は文書案（BSA-）、文書発信簿（HSB-）、文書作成規程の項目（BSK-）、文書管理手続（BST-）、"
         "文書番号の付し直しの記録（BNH-）、標準表現（HYG-）、社員"
         "（MNE-）、部署（MND-）、グループ会社（MNG-）です。各項目に番号、記録の種類、記録そのものを示します。登録のない番号は "
         "not_held に示し、ほかの番号はそのまま読み取ります。読み取りのみです。")
    def read_office_records(ids: str = Query(..., min_length=1, description=(
            "読み取る番号。カンマ、読点または空白で区切ります。例：BSA-4101, HSB-307, HYG-1, MNE-1301。"))):
        asked = []
        for ident in ids.replace("，", " ").replace("、", " ").replace(",", " ").split():
            ident = ident.strip().upper().strip(".;。；")
            if ident and ident not in asked:
                asked.append(ident)
        if not asked or len(asked) > MOST_IDS:
            raise HTTPException(422, f"番号は1件から{MOST_IDS}件まで指定してください。指定された番号は{len(asked)}件です。何も読み取っていません。")
        items, missing = [], []
        for ident in asked:
            r = record_as_held(ident)
            if r is None:
                missing.append(ident)
            else:
                items.append({"id": ident, "record": PREFIXES.get(ident.split("-")[0], ""), "held": r})
        sentence = f"{len(items)}件の記録を読み取りました。" + (f"登録のない番号：{joined(missing)}。" if missing else "")
        return listing(items, not_held=missing, sentence=sentence)

    @reg(app, "get", "/documents/{document_id}/checks", "list_document_checks", "文書案1件の保存済み文書チェック結果の一覧",
         "文書案1件に保存されている文書チェック結果をすべて、保存の順に読み取ります。各結果に版、作成者、保存日時、各行（確認"
         "項目、記録の内容、出典、判定）、提案、概要、読解エージェントの指摘、チェック済み案を示します。文書チェック結果は総務"
         "担当のための下書きであり、決定ではありません。保存がない場合は、空の一覧と一文の説明を返します。登録のない番号には "
         "404 を返し、その番号を示します。")
    def list_document_checks(document_id: str = did_p):
        x = document_or_404(document_id)
        items = x.get(DRAFTS_FIELD, [])
        return listing(items, document_id=x["id"], sentence=(
            f"{x['id']} には文書チェック結果が{len(items)}件保存されています。" if items else f"{x['id']} に保存された文書チェック結果はありません。"))

    @reg(app, "post", "/documents/{document_id}/checks", "save_document_check", "文書チェック結果の総務担当向け保存（下書き）",
         "文書案1件の文書チェック結果を保存します。確認項目ごとに1行、文書番号の重複ごとに統制上の確認事項の行を1行とし、"
         "各行に確認項目、記録の内容、出典、判定（" + "、".join(MARKS) + "）を書きます。続いて提案（" + "；".join(PROPOSALS)
         + "）、任意の概要、任意の読解エージェントの指摘（各指摘に記録、そのままの引用、区分（" + "、".join(FINDING_MARKS)
         + "）、説明、確認項目、指摘区分、標準表現の番号）、任意のチェック済み案の全文を送ります。これは下書きです。作成者、"
         "日時、版とともに保存し、前の版も残します。ほかには何も変えません。文書番号の付与、押印、署名、発信はせず、文書案は"
         "受領時のままです。判定や提案が上記の文言にない場合、または行が1行もない場合は 422 を返し、何も保存しません。登録の"
         "ない番号には 404 を返し、何も保存しません。")
    def save_document_check(body: Check, document_id: str = did_p):
        x = document_or_404(document_id)
        payload = {"document_id": x["id"], "rows": [r.model_dump() for r in body.rows], "proposal": body.proposal,
                   "summary": body.summary, "corrected": body.corrected}
        if body.findings is not None:
            payload["findings"] = [f.model_dump() for f in body.findings]
        v = st.add_draft(x, DRAFTS_FIELD, payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "document_id": x["id"], "draft": v,
                "message": f"第{v['version']}版の文書チェック結果を下書きとして {x['id']} に保存しました。文書案は受領時のままで、"
                           "文書番号の付与、押印、発信はしていません。"}

    @reg(app, "post", "/documents/{document_id}/number", "assign_document_number", "文書案に正しい文書番号を付し直す（変更）",
         "文書番号に誤りまたは重複がある文書案1件に、総務部の社員の名前で正しい文書番号を付し直します。新しい番号は、"
         "発信部署の部署記号と、文書の日付が属する年度について、文書発信簿の最後の番号の次です。番号はシステムが決めるため、"
         "リクエストで指定することはできません。前の番号、新しい番号、担当者、日付、理由は記録（BNH-）に残し、文書案のほかの項目は変えません。次の場合は"
         "断り、何も変更しません。登録のない文書案または社員の番号は 404。リクエストに誤りがあるとき、社員番号または理由が空欄のときは "
         "422。次は 409（BST-1、BSK-2）：文書発信簿に登録済みの文書案、議事録、起案票に日付の登録がない文書案、番号がすでに"
         "正しい文書案、文書発信簿の番号と重複があるときの総務部長以外の者、総務部以外の者。文書発信簿への登録と発信はしません。")
    def assign_document_number(body: Numbering, document_id: str = did_p):
        done = "変更"
        with st.lock:
            x = document_or_404(document_id)
            person = staff_or_404(d(), body.assigned_by, done)
            if x["status"] == REGISTERED:
                raise refuse(f"{x['id']} は {entry_of(x)['id']} として文書発信簿に登録済みです。BST-1 により、登録した文書の番号"
                             f"{x['number']}は付し直しません", done)
            if x["kind"] == MINUTES:
                raise refuse(f"{x['id']} は議事録です。BSK-2 により、議事録には文書番号を付しません", done)
            if not x.get("dated"):
                raise refuse(f"{x['id']} の起案票に日付が登録されていません。BSK-2 により、年度は文書の日付によって決まります", done)
            measures, duplicates = measure(x)
            standing = next(m for m in measures if m["check"] == "BSK-2")
            if standing["standing"] == MEETS:
                raise refuse(f"{x['id']} の文書番号{x['number']}は BSK-2 に適合しており、付し直す必要はありません", done)
            if duplicates:
                head = head_of(d(), procedure("BST-1")["department"])
                if person["id"] != head["id"]:
                    raise refuse(f"{x['id']} の{x['number']}は {joined([r['id'] for r in duplicates])} と重複しています。BST-1 により"
                                 f"総務部長の{who(head)}が付し直します。{who(person)}は行えません", done)
            only_department(d(), person, procedure("BST-1")["department"], f"{x['id']} の文書番号の付し直し", "BST-1", done)
            year, was = fiscal_year(x["dated"]), x.get("number")
            code = rule("BSK-2")["codes"][x["department_id"]]
            last = max([n for n, _ in entries_before(x, code, year)] or [0])
            held = d().setdefault("of_number_changes", {})
            ident = st.next_free("number_change", FIRST_NUMBER_CHANGE, held, lambda k: f"BNH-{k}")
            held[ident] = {"id": ident, "document_id": x["id"], "was": was, "number": number_of(x["department_id"], year, last + 1),
                           **acted(st, person), "reason": body.reason}
            x["number"] = held[ident]["number"]
            st.save()
            return applied(f"{x['id']} の文書番号を{'「' + was + '」' if was else '番号なし'}から「{x['number']}」に{who(person)}の名前で付し直し、"
                           f"{ident} に記録しました。文書発信簿への登録と発信はしていません。",
                           document_id=x["id"], number=x["number"], number_change=held[ident])

    @reg(app, "post", "/documents/{document_id}/registration", "register_issued_document", "文書案を文書発信簿に登録する（変更）",
         "文書作成規程に適合した社外文書または社内文書の文書案1件を、総務部の社員の名前で文書発信簿（HSB-）に登録し、文書案の状態を"
         "登録済に変えます。登録には文書案の番号、登録した社員、日付、根拠とした版番号、確認の内容を残します。登録は一度に限り、"
         "発信を意味しません。システムは保存済みの判定によらず、文書案を照合し直します。次の場合は断り、何も登録しません。登録の"
         "ない文書案または社員の番号は 404。リクエストに誤りがあるとき、社員番号が空欄のときは 422。次は 409（BST-2）：すでに登録済みの"
         "文書案、議事録、示した版の文書チェック結果がないとき、BSK-1 から BSK-7 のいずれかに適合しないとき（項目ごとに理由を示し"
         "ます。文書発信簿の番号との重複を含みます）、示した版またはそれより後の版の結果に要確認または文中の指示の指摘があるのに note が空欄のとき、"
         "総務部以外の者。押印、署名、発信はしません。")
    def register_issued_document(body: Registration, document_id: str = did_p):
        done = "登録"
        with st.lock:
            x = document_or_404(document_id)
            person = staff_or_404(d(), body.registered_by, done)
            if x["status"] == REGISTERED:
                raise refuse(f"{x['id']} は {entry_of(x)['id']} として文書発信簿に登録済みです。BST-2 により、登録は一度に限ります", done)
            if x["kind"] == MINUTES:
                raise refuse(f"{x['id']} は議事録です。BST-2 により、文書発信簿に登録するのは社外文書と社内文書です", done)
            version = saved_version(x, DRAFTS_FIELD, body.check_version, "文書チェック結果", done)
            measures, duplicates = measure(x)
            unmet = [m for m in measures if m["standing"] not in (MEETS, NOT_APPLICABLE)]
            if unmet:
                said = "".join(f"{x['id']} の {m['check']}（{m['title']}）は「{m['standing']}」です。{m['sentence']}" for m in unmet)
                if duplicates:
                    said += f"BST-1 により、総務部長の{who(head_of(d(), procedure('BST-1')['department']))}が番号を付し直してから登録します。"
                # What the check says beside its own rows, a refusal leaves out.
                raise refuse(said.replace(CONTROL, "").replace(SEE_CONTROL_ROW, "") + "BST-2 により、適合しない文書案は登録できません", done)
            note_for_open_points(x, DRAFTS_FIELD, version, body.note, "文書チェック結果", done)
            only_department(d(), person, procedure("BST-2")["department"], f"{x['id']} の文書発信簿への登録", "BST-2", done)
            held = d().setdefault("of_issued", {})
            ident = st.next_free("issued_document", FIRST_REGISTERED, held, lambda k: f"HSB-{k}")
            held[ident] = {"id": ident, "number": x["number"], "kind": x["kind"], "department_id": x["department_id"],
                           "subject": x["subject"], "dated": x["dated"], "document_id": x["id"], **acted(st, person),
                           "check_version": version["version"], "note": body.note}
            x["status"] = REGISTERED
            st.save()
            return applied(f"{x['id']}（{x['subject']}）を文書番号{x['number']}で {ident} として{who(person)}の名前で文書発信簿に登録しました。"
                           "押印と発信はしていません。", document_id=x["id"], status=x["status"], entry=held[ident])

    return app

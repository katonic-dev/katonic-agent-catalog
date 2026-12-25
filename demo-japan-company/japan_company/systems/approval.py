"""Approval (稟議): the group's ringi rules (稟議規程) RGK-1 to RGK-8 with the approval-authority table, the standard
wordings (定型文) TKB-1 to TKB-6, the ringi requests the departments draft, the budget table the system holds as its own
copy, and the checks saved as drafts.

For a request the system measures what a system can from the fields of the record, the budget table and the registry,
against the rules: the seven items filled in and the attachments on file, the amount against the breakdown and the
adopted quotation, the approval level the table gives (one level higher outside the budget) against the level the
drafter wrote, the number of quotations, the amount against what is left on the budget line, an order placed before the
request was drafted and other requests of the same department to the same supplier on the same line within 30 days,
the consultations the kind needs, and the days from drafting to the day the decision is wanted. It gives the approval
route the rules give, each person named from the registry's manager chain and rank. An order before the request and a
possible split are control points. Where two records disagree it lists both and believes neither. It reads no word a
person wrote: the purpose, the content, the effect, the payment terms, the remarks and the notes are given as drafted.
The save keeps a draft check with the rows, the proposal, the summary, the findings of a reader of the words, the
checked draft and the route.

Three changes, each made in the name of a member of staff and held to the procedure (稟議手続) RGT-1 to RGT-4: the head
of the department confirms a control point, the drafter submits the request, and each person of the route records their
step in its order. Each measures again and takes no word of a saved check for it. The decision commits the amount on the
budget line, so what is left for a request counts the sums committed for the others and never its own. No operation here
orders anything, pays or changes the budget table, and none rewrites a request.
"""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg
from ..seed_approval import (ALLOWED_TO_GO, CEILINGS, CIRCULATING, COMPETITIVE_FROM, CONSULTED, DECIDED, DRAFTING,
                             DRAFTS_FIELD, ITEMS, LEAST_DAYS, LEAST_QUOTES, LEVELS, NEEDS_REASON, ORDER_KINDS, OUTCOMES,
                             OUTSIDE, OUTSIDE_BUDGET_CONSULTED, REJECTED, RETURNED, SENT_BACK, SPLIT_DAYS, WITHIN)
from ..seed_common import days_between, jp_date, yen
from ..seed_registry import (LEVELS as RANK_OF_LEVEL, PRESIDENT, RANKS, approver_at, counterparty_of, department_of,
                             employee_of, entity_of, managers_of, named)
from .action_shared import (Note, StaffId, VersionNumber, Words, acted, applied, note_for_open_points, nothing,
                            only_person, refuse, saved_version, staff_or_404, who)
from .text_shared import as_held, clean_choice, joined, received_only

KEY = "approval"
ORDER = 4
TITLE = "稟議"
LINE = "稟議規程 RGK-1 から RGK-8（決裁権限表を含む）と定型文、各部署が起案した稟議書、予算台帳、下書きとして保存した稟議書チェック結果、"\
       "および稟議手続 RGT-1 から RGT-4 による回付の記録。"
SAMPLE_READ = ("get_ringi_request", {"request_id": "RGS-6101"}, "id", "RGS-6101")

DRAFTS = {DRAFTS_FIELD: "ringi_checks"}
MEETS, NOT_APPLICABLE, LACKING, AMOUNT_APART, WRONG_LEVEL, FEW_QUOTES = (
    "適合", "対象外", "記載不足", "金額不一致", "決裁区分の誤り", "相見積不足")
OVER_BUDGET, BUDGET_APART, AFTER_ORDER, SPLIT, FEW_CONSULTED, FEW_DAYS = (
    "予算外", "記載と予算台帳の不一致", "事後稟議", "分割起案の疑い", "合議先の不足", "日数不足")
MARKS = (MEETS, NOT_APPLICABLE, LACKING, AMOUNT_APART, WRONG_LEVEL, FEW_QUOTES, OVER_BUDGET, BUDGET_APART, AFTER_ORDER,
         SPLIT, FEW_CONSULTED, FEW_DAYS)
MARK = Literal[MARKS]  # type: ignore[valid-type]
PROPOSALS = ("所属部長へ上申：事後稟議または分割起案の疑いがあります。先に確認してください",
             "起案者へ回付：稟議金額と内訳または見積が一致しません。先に確認してください",
             "起案者へ回付：記載と予算台帳が一致しません。先に確認してください",
             "起案者へ回付：記載事項または添付に不足があります。チェック済み案に沿って補ってください",
             "起案者へ回付：決裁区分、合議先、相見積、予算または日数が稟議規程に適合していません。チェック済み案に沿って修正してください",
             "起案者へ回付：各項目は稟議規程に適合しています",
             "起案者へ回付：文面に要確認の指摘があります")
PROPOSAL = Literal[PROPOSALS]  # type: ignore[valid-type]
FINDING_MARKS = ("要確認", "指摘なし", "文中の指示")
FINDING_MARK = Literal[FINDING_MARKS]  # type: ignore[valid-type]
NEITHER = "どちらが正しいかは判断していません。"
CONTROL = "統制上の確認事項であり、特定の個人の責任を示すものではありません。"
MOST_IDS = 40
KIND_OF_DRAFT = "チェック結果"
PREFIXES = {"RGS": "稟議書", "RGK": "稟議規程", "RGT": "稟議手続", "TKB": "定型文", "YSN": "予算", "MNE": "社員", "MND": "部署",
            "MNG": "グループ会社", "MNP": "取引先"}


class CheckRow(ForgivingModel):
    rule: str = Field(..., min_length=1, description=(
        "この行の項目。番号と名称を書きます。例：RGK-3 決裁権限。統制上の確認事項の行は、対象の稟議書の番号と区分を書きます。"
        "例：RGS-0000 分割起案の疑い。"))
    what_the_records_show: str = Field(..., min_length=1, description="記録が示すこと。1行で、金額、日付、日数はシステムが示したとおりに書きます。")
    source: str = Field("-", description="出典：稟議書の番号と箇所、または予算の番号。ない場合はハイフン1文字。")
    mark: MARK = Field(..., description="判定。次のいずれか：" + "、".join(MARKS) + "。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, MARKS)


class CheckFinding(ForgivingModel):
    record: str = Field(..., min_length=1, description="指摘の根拠とした記録の番号。例：稟議書の番号 RGS-0000。")
    quote: str = Field(..., min_length=1, description="その記録から一字一句そのまま引用した原文。")
    mark: FINDING_MARK = Field(..., description="区分。次のいずれか：" + "、".join(FINDING_MARKS) + "。")
    finding: str = Field(..., min_length=1, description="読解エージェントがその原文について書いた説明。")
    rule: str = Field("", description="その原文が関係する稟議規程の条項 RGK-1 から RGK-8、または「なし」。文中の指示は空欄。")
    issue: str = Field("", description="稟議規程の指摘区分から選んだもの。指摘がない場合は「指摘なし」。文中の指示は空欄。")
    wording: str = Field("", description="この原文と置き換える定型文の番号。例：TKB-1。置き換えない場合は空欄。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, FINDING_MARKS)


class Check(ForgivingModel):
    rows: list[CheckRow] = Field(..., min_length=1, description=(
        "稟議規程の各条項に1行（RGK-1 から RGK-8 の順）、続いて統制上の確認事項ごとに1行。"))
    proposal: PROPOSAL = Field(..., description=(
        "最初に当てはまるもの：" + "；".join(PROPOSALS[:6]) + "。すべて適合で、読解エージェントが要確認の指摘を挙げた場合："
        + PROPOSALS[6] + "。提案そのものだけを書き、前に「提案：」を付けません。"))
    summary: str = Field("", description="起案者に向けた数行の要約。空欄でもかまいません。")
    findings: list[CheckFinding] | None = Field(None, description=(
        "任意：読解エージェントの指摘。根拠の記録、引用した原文、区分（" + "、".join(FINDING_MARKS) + "）、説明、条項、"
        "指摘区分、定型文の番号を書きます。送らない場合、下書きに指摘は含まれません。"))
    corrected: str = Field("", description="チェック済み案：起案された稟議書に定型文の置き換えと【】の印を加えた全文。空欄でもかまいません。")
    route: str = Field("", description="稟議規程による決裁ルート。1行。空欄でもかまいません。")
    drafted_by: str = Field("agent", description="作成者。自由に書きます。")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_choice(value, PROPOSALS)


class Submission(ForgivingModel):
    submitted_by: StaffId = Field(..., description="申請する社員の番号。起案者本人に限ります。例：MNE-1703。")
    check_version: VersionNumber = Field(..., description="根拠とする保存済みのチェック結果の版。例：1。")
    note: Note = Field("", description=(
        "示した版またはそれより後の版のチェック結果に、区分が要確認または文中の指示の指摘がある場合に、どのように確認したかを書きます。ない場合は空欄でかまいません。"))


class Confirmation(ForgivingModel):
    confirmed_by: StaffId = Field(..., description="確認する所属部長の社員番号。例：MNE-1701。")
    check_version: VersionNumber = Field(..., description="根拠とする保存済みのチェック結果の版。例：1。")
    outcome: Literal[ALLOWED_TO_GO, SENT_BACK] = Field(..., description=(  # type: ignore[valid-type]
        f"確認の結果。{ALLOWED_TO_GO}、または{SENT_BACK}。"))
    reason: Words = Field(..., description="その結果とした理由。必ず書きます。")


class Step(ForgivingModel):
    person: StaffId = Field(..., description="この段階を記録する社員の番号。決裁ルートの次の段階の者に限ります。例：MNE-1702。")
    outcome: Literal["承認", "同意", "決裁", "差戻し", "否決"] = Field(..., description=(
        "結果。承認の段階は承認または差戻し、合議の段階は同意または差戻し、決裁の段階は決裁、差戻しまたは否決。"))
    note: Note = Field("", description="理由または所見。差戻しと否決では必ず書きます。ほかは空欄でかまいません。")


def level_of_amount(amount: int) -> str:
    """The level of the approval-authority table for an amount without tax: each ceiling belongs to its own level."""
    for level in LEVELS[:-1]:
        if amount <= CEILINGS[level]:
            return level
    return LEVELS[-1]


def band_text(level: str) -> str:
    low = 1 if level == LEVELS[0] else CEILINGS[LEVELS[LEVELS.index(level) - 1]] + 1
    if level == LEVELS[0]:
        return f"{yen(CEILINGS[level])}以下"
    if level == LEVELS[-1]:
        return f"{yen(CEILINGS[LEVELS[-2]])}超"
    return f"{yen(low)}から{yen(CEILINGS[level])}まで"


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "湊葉グループ（架空）の稟議システムです。グループ共通の稟議規程（RGK-1 から RGK-8。各条の条文と、システムが照合に"
        "使う金額、件数、日数。RGK-3 に決裁権限表を含みます）、稟議書の定型文（TKB-1 から TKB-6）、各部署が起案した稟議書"
        "（件名、目的、内容、稟議金額と内訳、効果、支払条件、発注先、見積書、予算科目、発注日、決裁希望日、起案者が記載した"
        "決裁区分と合議先、添付資料、備考）、および予算台帳を保存しています。稟議書1件について、1回の読み取りで稟議規程の"
        "各条を照合し、結果と決裁ルートを added_by_the_company の下に示します。保存するチェック結果はすべて下書きです。"
        "稟議手続（RGT-1 から RGT-4）に従い、社員の名前で行う変更が三つあります：所属部長による統制上の確認、起案者による"
        "申請、決裁ルートの各段階の記録です。決裁を記録すると、稟議金額を予算科目に引き当てます。ここには発注や支払いをする"
        "操作も、稟議書や予算台帳を書き換える操作もありません。"))
    st = ctx.store

    def d() -> dict:
        return st.data

    rid_p = Path(..., description="稟議書の番号。例：RGS-6101。")

    def request_or_404(request_id: str) -> dict:
        key = request_id.strip().upper()
        x = d().get("ap_requests", {}).get(key)
        if x is None:
            raise not_found("稟議書", key, "稟議システムにこの稟議書は登録されていません。ほかの記録は読み取っておらず、何も保存していません。")
        return x

    def rule(ident: str) -> dict:
        return d()["ap_rules"][ident]

    def dep_name(ident) -> str:
        return (department_of(d(), ident) or {}).get("name") or str(ident)

    def filled(x: dict, item: str) -> bool:
        value = x.get(ITEMS[item])
        if isinstance(value, list):
            return bool([v for v in value if str(v).strip()])
        return value not in (None, "", 0)

    def budget_of(x: dict) -> dict:
        b = d().get("ap_budgets", {}).get(x.get("budget_id") or "")
        if not b:
            return {}
        others = committed_on(b["id"], but=x["id"])
        return {**b, "committed": others, "left": b["budget"] - b["spent"] - others}

    def committed_on(budget_id: str, but: str = "") -> int:
        """The sum committed on a budget line by the requests decided here (RGT-4), one request left out."""
        return sum(c["amount"] for rid, c in d().get("ap_commitments", {}).items()
                   if c["budget_id"] == budget_id and rid != but)

    def budget_parts(b: dict) -> str:
        """What the figure left on a line is worked out from. The sums committed are named where there are any."""
        return f"予算額{yen(b['budget'])}、執行済額{yen(b['spent'])}" + (
            f"、ほかの稟議書の引当額{yen(b['committed'])}" if b["committed"] else "")

    def table_level(x: dict) -> tuple:
        """The level the table gives for the amount, and the level once a request outside the budget goes one higher."""
        base = level_of_amount(int(x["amount"]))
        b = budget_of(x)
        outside = bool(b) and int(x["amount"]) > b["left"]
        level = LEVELS[min(LEVELS.index(base) + 1, len(LEVELS) - 1)] if outside else base
        return base, level, outside

    def consult_needed(x: dict, outside: bool) -> list:
        needed = list(CONSULTED.get(x["kind"], []))
        if outside and OUTSIDE_BUDGET_CONSULTED not in needed:
            needed.append(OUTSIDE_BUDGET_CONSULTED)
        return [dep for dep in needed if dep != x["department_id"]]

    def exact_above(person: str, level: str) -> dict | None:
        """The first person above the drafter whose rank is that of the level; None where the chain holds no one."""
        for p in managers_of(d(), person):
            if p["rank"] == RANK_OF_LEVEL[level] and not (level == "担当役員" and p["id"] == PRESIDENT):
                return p
        return None

    def route_of(x: dict, level: str, consult: list) -> list:
        """The route the rules give: the drafter, the levels below the deciding one that the drafter is under, the
        consultations, the officer where the decision is the president's, and the person who decides."""
        drafter = x["drafted_by"]
        rank = RANKS.index(employee_of(d(), drafter)["rank"])
        top = LEVELS.index(level)
        steps = [{"step": "起案", "role": "起案者", "id": drafter, "who": named(d(), drafter)}]

        def approve(lv):
            if LEVELS.index(lv) < top and RANKS.index(RANK_OF_LEVEL[lv]) > rank:
                p = exact_above(drafter, lv)
                if p:
                    steps.append({"step": "承認", "role": "所属" + lv if lv in ("課長", "部長") else lv, "id": p["id"],
                                  "who": named(d(), p["id"])})

        approve("課長")
        approve("部長")
        for dep in consult:
            head = (department_of(d(), dep) or {}).get("head_id")
            steps.append({"step": "合議", "role": dep_name(dep), "id": head, "who": named(d(), head)})
        approve("担当役員")
        decider = approver_at(d(), drafter, level)
        wanted = RANK_OF_LEVEL[level]
        stand_in = decider["rank"] != wanted or (level == "担当役員" and decider["id"] == PRESIDENT)
        steps.append({"step": "決裁", "role": f"{level}決裁" + ("（上位の職位者が代わって決裁）" if stand_in else ""),
                      "id": decider["id"], "who": named(d(), decider["id"])})
        return steps

    def route_sentence(steps: list) -> str:
        return " → ".join(s["step"] + " " + s["who"] if s["step"] == "起案" else f"{s['step']}（{s['role']}）{s['who']}"
                          for s in steps)

    def others_in_window(x: dict) -> list:
        """Other requests of the same department to the same supplier on the same budget line, drafted within the 30
        days before the day this one was drafted (RGK-6). One drafted on the same day is not before it."""
        if not x.get("supplier_id"):
            return []
        out = []
        for y in d().get("ap_requests", {}).values():
            if y["id"] == x["id"] or y["department_id"] != x["department_id"] or y.get("supplier_id") != x["supplier_id"] \
                    or y.get("budget_id") != x.get("budget_id"):
                continue
            if 1 <= days_between(y["drafted_on"], x["drafted_on"]) <= SPLIT_DAYS:
                out.append(y)
        return sorted(out, key=lambda y: (y["drafted_on"], y["id"]))

    def measure(x: dict) -> tuple:
        rid, amount = x["id"], int(x["amount"])
        out, controls, disagree = [], [], []
        is_order = x["kind"] in ORDER_KINDS
        quotes = x.get("quotes") or []
        base, level, outside = table_level(x)
        b = budget_of(x)

        # RGK-1 the seven items, the quotation and the attachments on file
        empty = [i for i in ITEMS if not filled(x, i)]
        listed, held = x.get("attachments_listed") or [], x.get("attachments_on_file") or []
        absent = [a for a in listed if a not in held]
        faults = []
        if empty:
            faults.append(f"記載事項のうち、{joined(empty)}が記載されていません")
        if is_order and not quotes:
            faults.append(f"物品の購入または発注を伴う稟議（{x['kind']}）ですが、見積書が添付されていません")
        if absent:
            faults.append(f"添付資料として記載された{joined(['「' + a + '」' for a in absent])}が保管されていません")
        facts = {"empty": empty, "quotes": len(quotes), "no_quote": is_order and not quotes, "listed": listed, "absent": absent}
        if faults:
            out.append(("RGK-1", LACKING, f"{rid} 全体", "。".join(faults) + "。", facts))
        else:
            said = f"記載事項7項目（{joined(list(ITEMS))}）はすべて記載されています。"
            said += f"見積書は{len(quotes)}通添付されています。" if is_order else ""
            said += f"添付資料として記載された{len(listed)}点はすべて保管されています。"
            out.append(("RGK-1", MEETS, f"{rid} 全体", said, facts))

        # RGK-2 the amount, the breakdown and the adopted quotation
        lines = x.get("lines") or []
        line_total = sum(int(ln["amount"]) for ln in lines)
        adopted = [q for q in quotes if q.get("adopted")]
        facts = {"amount": amount, "line_total": line_total,
                 "adopted": [{"supplier": q["supplier"], "amount": q["amount"]} for q in adopted]}
        parts, apart = [], []
        if line_total == amount:
            parts.append(f"稟議金額{yen(amount)}（税抜）は内訳の合計{yen(line_total)}と一致します")
        else:
            parts.append(f"稟議金額{yen(amount)}（税抜）は内訳の合計{yen(line_total)}と一致せず、差額は{yen(abs(amount - line_total))}です")
            apart.append(f"{rid} 内訳")
        for q in adopted:
            if int(q["amount"]) == amount:
                parts.append(f"採用見積書（{q['supplier']}）の金額{yen(q['amount'])}とも一致します")
            else:
                parts.append(f"採用見積書（{q['supplier']}）の金額は{yen(q['amount'])}で、稟議金額との差額は"
                             f"{yen(abs(amount - int(q['amount'])))}です")
                apart.append(f"{rid} 見積書（{q['supplier']}）")
        if not adopted:
            parts.append("採用見積書がないため、見積書の金額とは照合していません")
        said = "。".join(parts) + "。"
        if apart:
            said += NEITHER
            out.append(("RGK-2", AMOUNT_APART, f"{rid} 金額", said, facts))
            disagree.append({"rule": "RGK-2", "records": [f"{rid} 稟議金額"] + apart, "sentence": said})
        else:
            out.append(("RGK-2", MEETS, f"{rid} 金額", said, facts))

        # RGK-3 the approval level and the route
        consult = consult_needed(x, outside)
        steps = route_of(x, level, consult)
        written = str(x.get("level_said") or "")
        if amount == CEILINGS.get(base):
            said = f"稟議金額{yen(amount)}は{base}決裁の上限{yen(CEILINGS[base])}ちょうどのため、{base}決裁に当たります。"
        else:
            said = f"稟議金額{yen(amount)}は決裁権限表の{band_text(base)}の帯に当たり、{base}決裁です。"
        for q in adopted:
            if int(q["amount"]) != amount:
                other = level_of_amount(int(q["amount"]))
                said += (f"採用見積書の金額{yen(q['amount'])}でも決裁区分は同じ{other}決裁です。" if other == base else
                         f"採用見積書の金額{yen(q['amount'])}では{other}決裁となり、決裁区分が異なります。")
        if outside:
            said += (f"予算外のため1段階上の{level}決裁となります。" if level != base else "予算外ですが、社長決裁はそのまま社長決裁です。")
        facts = {"amount": amount, "level_by_amount": base, "level": level, "level_said": written, "outside_budget": outside}
        if written == f"{level}決裁":
            said += f"起案者の記載は{written}で、決裁権限表による区分と一致します。"
            out.append(("RGK-3", MEETS, f"{rid} 決裁区分", said, facts))
        else:
            said += f"起案者の記載は{written or '記載なし'}で、決裁権限表による区分（{level}決裁）と異なります。"
            out.append(("RGK-3", WRONG_LEVEL, f"{rid} 決裁区分", said, facts))

        # RGK-4 quotations from three suppliers, or a sole-source statement
        suppliers = []
        for q in quotes:
            if q["supplier"] not in suppliers:
                suppliers.append(q["supplier"])
        facts = {"quotes": len(suppliers), "sole_source": bool(x.get("sole_source_reason_on_file"))}
        if not is_order:
            out.append(("RGK-4", NOT_APPLICABLE, f"{rid} 見積書", f"稟議の種別（{x['kind']}）は物品の購入または発注を伴わないため、対象外です。", facts))
        elif amount < COMPETITIVE_FROM:
            out.append(("RGK-4", NOT_APPLICABLE, f"{rid} 見積書",
                        f"稟議金額{yen(amount)}は相見積が必要となる{yen(COMPETITIVE_FROM)}未満のため、対象外です。", facts))
        else:
            head = (f"稟議金額{yen(amount)}は{yen(COMPETITIVE_FROM)}ちょうどのため、相見積が必要です。" if amount == COMPETITIVE_FROM
                    else f"稟議金額{yen(amount)}は{yen(COMPETITIVE_FROM)}以上のため、相見積が必要です。")
            n = len(suppliers)
            if n == LEAST_QUOTES:
                out.append(("RGK-4", MEETS, f"{rid} 見積書", head + f"見積書は{n}社分で、必要な{LEAST_QUOTES}社ちょうどのため、適合に当たります。", facts))
            elif n > LEAST_QUOTES:
                out.append(("RGK-4", MEETS, f"{rid} 見積書", head + f"見積書は{n}社分で、必要な{LEAST_QUOTES}社以上のため、適合です。", facts))
            elif facts["sole_source"]:
                out.append(("RGK-4", MEETS, f"{rid} 見積書", head + f"見積書は{n}社分ですが、特命理由書が添付されているため、適合です。", facts))
            else:
                out.append(("RGK-4", FEW_QUOTES, f"{rid} 見積書",
                            head + f"見積書は{n}社分で、必要な{LEAST_QUOTES}社に{LEAST_QUOTES - n}社足りず、特命理由書もありません。", facts))

        # RGK-5 the budget line
        said_budget = str(x.get("budget_said") or "")
        if not b:
            out.append(("RGK-5", LACKING, f"{rid} 予算", "予算科目が記載されていないか、予算台帳にない番号です。", {"budget_id": x.get("budget_id")}))
        else:
            standing = OUTSIDE if outside else WITHIN
            where = f"予算科目 {b['id']}（{dep_name(b['department_id'])} {b['item']}、{b['fiscal_year']}）"
            money = f"の残額{yen(b['left'])}（{budget_parts(b)}）"
            if amount == b["left"]:
                said = f"稟議金額{yen(amount)}は、{where}{money}ちょうどのため、予算内に当たります。"
            elif outside:
                said = f"稟議金額{yen(amount)}は、{where}{money}を{yen(amount - b['left'])}超えるため、予算外です。"
            else:
                said = f"稟議金額{yen(amount)}は、{where}{money}以内のため、予算内です。"
            facts = {"budget_id": b["id"], "left": b["left"], "standing": standing, "said": said_budget}
            if said_budget != standing:
                said += f"起案者の記載は{said_budget or '記載なし'}で、予算台帳による区分（{standing}）と異なります。{NEITHER}"
                out.append(("RGK-5", BUDGET_APART, f"{rid} 予算", said, facts))
                disagree.append({"rule": "RGK-5", "records": [f"{rid} 予算区分", b["id"]], "sentence": said})
            else:
                said += f"起案者の記載も{said_budget}です。"
                out.append(("RGK-5", OVER_BUDGET if outside else MEETS, f"{rid} 予算", said, facts))

        # RGK-6 an order before the request, and a possible split
        drafted, ordered = x["drafted_on"], x.get("ordered_on")
        parts, standing = [], MEETS
        if ordered and ordered < drafted:
            n = days_between(ordered, drafted)
            parts.append(f"発注日{jp_date(ordered)}は起案日{jp_date(drafted)}より{n}日早く、事後稟議に当たります")
            standing = AFTER_ORDER
            controls.append({"id": rid, "kind": AFTER_ORDER, "sentence": (
                f"{rid}：発注日{jp_date(ordered)}が起案日{jp_date(drafted)}より前に登録されています。{CONTROL}")})
        elif ordered:
            parts.append(f"発注日{jp_date(ordered)}は起案日{jp_date(drafted)}より前ではないため、事後稟議には当たりません")
        elif x.get("order_planned_on"):
            parts.append(f"発注予定日{jp_date(x['order_planned_on'])}は起案日{jp_date(drafted)}より後のため、事後稟議には当たりません")
        else:
            parts.append("発注日も発注予定日も登録されていません")
        if not x.get("supplier_id"):
            parts.append("発注先が登録されていないため、分割起案の比較は行っていません")
        else:
            others = others_in_window(x)
            if not others:
                parts.append(f"同じ部署、同じ発注先、同じ予算科目で、起案日より前の{SPLIT_DAYS}日以内に起案された稟議書はありません")
            else:
                total = amount + sum(int(y["amount"]) for y in others)
                joint = level_of_amount(total)
                names = joined([f"{y['id']}（{jp_date(y['drafted_on'])}起案、{yen(y['amount'])}、{y['status']}）" for y in others])
                if LEVELS.index(joint) > LEVELS.index(base):
                    parts.append(f"同じ部署、同じ発注先、同じ予算科目で、起案日より前の{SPLIT_DAYS}日以内に{names}が起案されており、"
                                 f"本件と合わせた{yen(total)}は{joint}決裁の帯に当たり、本件単独の{base}決裁より上位となるため、分割起案の疑いがあります")
                    standing = standing if standing == AFTER_ORDER else SPLIT
                    for y in others:
                        gap = days_between(y["drafted_on"], drafted)
                        controls.append({"id": y["id"], "kind": SPLIT, "sentence": (
                            f"{y['id']}：{dep_name(y['department_id'])}が同じ発注先、同じ予算科目で、本件の起案日より{gap}日早い"
                            f"{jp_date(y['drafted_on'])}に起案した「{y['title']}」（{yen(y['amount'])}、{y['status']}）です。"
                            f"本件と合わせると{yen(total)}で{joint}決裁の帯に当たります。{CONTROL}")})
                else:
                    parts.append(f"同じ部署、同じ発注先、同じ予算科目で、起案日より前の{SPLIT_DAYS}日以内に{names}が起案されていますが、"
                                 f"本件と合わせた{yen(total)}も本件単独と同じ{base}決裁の帯のため、分割起案の疑いには当たりません")
        out.append(("RGK-6", standing, f"{rid} 発注日", "。".join(parts) + "。",
                    {"drafted_on": drafted, "ordered_on": ordered, "controls": [c["id"] for c in controls]}))

        # RGK-7 consultations
        written = list(x.get("consult_said") or [])
        missing = [dep for dep in consult if dep not in written]
        base_need = [dep for dep in CONSULTED.get(x["kind"], [])]
        facts = {"needed": consult, "written": written, "missing": missing}
        wrote = (f"起案者の記載した合議先は{joined([dep_name(dep) for dep in written])}です。" if written
                 else "起案者は合議先を記載していません。")
        if not consult:
            why = (f"稟議の種別（{x['kind']}）が求める合議先は{dep_name(base_need[0])}ですが、起案部署自身のため合議先にはなりません。"
                   if base_need and x["department_id"] in base_need else f"稟議の種別（{x['kind']}）は合議を要しません。")
            out.append(("RGK-7", NOT_APPLICABLE, f"{rid} 合議先", why + "必要な合議先はなく、対象外です。" + wrote, facts))
        else:
            need = f"稟議の種別（{x['kind']}）" + ("と予算外であることから" if outside else "から") + \
                   f"必要な合議先は{joined([dep_name(dep) for dep in consult])}です。"
            if missing:
                out.append(("RGK-7", FEW_CONSULTED, f"{rid} 合議先",
                            need + wrote + f"{joined([dep_name(dep) for dep in missing])}が不足しています。", facts))
            else:
                out.append(("RGK-7", MEETS, f"{rid} 合議先", need + wrote + "不足はありません。", facts))

        # RGK-8 days from drafting to the day the decision is wanted
        wanted, least = x.get("wanted_by"), LEAST_DAYS[level]
        if not wanted:
            out.append(("RGK-8", LACKING, f"{rid} 決裁希望日", "決裁希望日が記載されていません。", {"least": least}))
        else:
            n = days_between(drafted, wanted)
            head = f"起案日{jp_date(drafted)}から決裁希望日{jp_date(wanted)}まで{n}日で、"
            facts = {"days": n, "least": least, "level": level}
            if n == least:
                out.append(("RGK-8", MEETS, f"{rid} 決裁希望日", head + f"{level}決裁に必要な{least}日ちょうどのため、適合に当たります。", facts))
            elif n > least:
                out.append(("RGK-8", MEETS, f"{rid} 決裁希望日", head + f"{level}決裁に必要な{least}日以上をおいているため、適合です。", facts))
            else:
                out.append(("RGK-8", FEW_DAYS, f"{rid} 決裁希望日", head + f"{level}決裁に必要な{least}日に{least - n}日足りません。", facts))

        measures = [{"rule": r, "title": rule(r)["title"], "standing": s, "source": src, "sentence": sentence, "facts": f}
                    for r, s, src, sentence, f in out]
        return measures, controls, disagree, steps, level, consult, empty

    def phrases_that_fit(x: dict, measures: list) -> list:
        """The standard wordings a checked draft of this request may use: a wording that states a fact the records do not
        hold (within the budget when it is outside, three quotations when there are fewer, a sole-source statement that is
        not on file) is left out."""
        by = {m["rule"]: m for m in measures}
        budget = by["RGK-5"]["facts"].get("standing")
        quotes = by["RGK-4"]["facts"].get("quotes", 0)
        fits = {"TKB-1": True, "TKB-2": budget == WITHIN, "TKB-3": budget == OUTSIDE, "TKB-4": quotes >= LEAST_QUOTES,
                "TKB-5": bool(x.get("sole_source_reason_on_file")), "TKB-6": True}
        return [{"id": p["id"], "wording": p["wording"], "use": p["use"]}
                for p in d().get("ap_phrases", {}).values() if fits.get(p["id"])]

    def whole(x: dict) -> dict:
        today = st.settings.company_today.isoformat()
        measures, controls, disagree, steps, level, consult, empty = measure(x)
        dep = department_of(d(), x["department_id"]) or {}
        entity = entity_of(d(), x["entity_id"]) or {}
        supplier = counterparty_of(d(), x.get("supplier_id")) if x.get("supplier_id") else None
        b = budget_of(x)
        control_sentence = " ".join(c["sentence"] for c in controls) if controls else "統制上の確認事項はありません。"
        return {**received_only(x, DRAFTS), "added_by_the_company": {
            "day_of_the_check": jp_date(today),
            "department": {"id": dep.get("id"), "name": dep.get("name")},
            "entity": {"id": entity.get("id"), "name": entity.get("name")},
            "drafter": named(d(), x["drafted_by"]),
            "supplier": {"id": supplier["id"], "name": supplier["name"]} if supplier else None,
            "budget": {"id": b["id"], "fiscal_year": b["fiscal_year"], "department_id": b["department_id"],
                       "item": b["item"], "budget": yen(b["budget"]), "spent": yen(b["spent"]),
                       **({"committed": yen(b["committed"])} if b["committed"] else {}), "left": yen(b["left"])}
            if b else None,
            "drafted_written_out": jp_date(x["drafted_on"]),
            "wanted_written_out": jp_date(x["wanted_by"]) if x.get("wanted_by") else None,
            "ordered_written_out": jp_date(x["ordered_on"]) if x.get("ordered_on") else None,
            "planned_written_out": jp_date(x["order_planned_on"]) if x.get("order_planned_on") else None,
            "amount_written_out": yen(x["amount"]) + "（税抜）",
            "lines_written_out": [f"{ln['item']} {ln['quantity']}{ln['unit']} × {yen(ln['unit_price'])} = {yen(ln['amount'])}"
                                  for ln in x.get("lines") or []],
            "quotes_written_out": [f"{q['supplier']} {yen(q['amount'])}" + ("（採用）" if q.get("adopted") else "")
                                   for q in x.get("quotes") or []],
            "consult_written_out": [dep_name(c) for c in x.get("consult_said") or []],
            "empty_items": empty,
            "rule_measures": measures,
            "standing_by_rule": {m["rule"]: m["standing"] for m in measures},
            "level": f"{level}決裁",
            "consult_needed": [{"id": c, "name": dep_name(c)} for c in consult],
            "route": steps,
            "route_sentence": route_sentence(steps),
            "control_points": controls,
            "control_sentence": control_sentence,
            "records_that_may_disagree": disagree,
            "phrases_that_fit": phrases_that_fit(x, measures),
        }}

    def record_as_held(ident: str) -> dict | None:
        prefix = ident.split("-")[0]
        if prefix == "RGS":
            x = d().get("ap_requests", {}).get(ident)
            return as_held(x, DRAFTS) if x else None
        if prefix == "RGK":
            return d().get("ap_rules", {}).get(ident)
        if prefix == "RGT":
            return d().get("ap_procedures", {}).get(ident)
        if prefix == "TKB":
            return d().get("ap_phrases", {}).get(ident)
        if prefix == "YSN":
            return d().get("ap_budgets", {}).get(ident)
        if prefix == "MNE":
            return employee_of(d(), ident)
        if prefix == "MND":
            return department_of(d(), ident)
        if prefix == "MNG":
            return entity_of(d(), ident)
        if prefix == "MNP":
            return counterparty_of(d(), ident)
        return None

    # ------------------------------------------------------------ what the three changes share
    def request_for_change(request_id: str, done: str) -> dict:
        key = request_id.strip().upper()
        x = d().get("ap_requests", {}).get(key)
        if x is None:
            raise not_found("稟議書", key, "稟議システムにこの稟議書は登録されていません。" + nothing(done))
        return x

    def only_in_state(x: dict, status: str, what: str, rule_id: str, done: str) -> None:
        if x["status"] != status:
            raise refuse(f"{x['id']} の状態は{x['status']}です。{rule_id} により、{what}できるのは{status}の稟議書だけです", done)

    def confirmer_of(x: dict) -> dict:
        """Who confirms a control point (RGT-2): the head of the department, or the person above a head who drafted it."""
        head = employee_of(d(), department_of(d(), x["department_id"])["head_id"])
        return head if head["id"] != x["drafted_by"] else approver_at(d(), head["id"], "担当役員")

    def control_kinds(controls: list) -> str:
        return joined(dict.fromkeys(c["kind"] for c in controls))

    def joint_level(x: dict, outside: bool) -> tuple:
        """The sum with the requests a possible split names, the level it falls in, and those requests."""
        others = others_in_window(x)
        total = int(x["amount"]) + sum(int(y["amount"]) for y in others)
        at = LEVELS.index(level_of_amount(total)) + (1 if outside else 0)
        return total, LEVELS[min(at, len(LEVELS) - 1)], others

    def rules_not_met(measures: list) -> list:
        """The rules that keep a request from being submitted (RGT-1). Outside the budget and written so is no fault when
        the level and the consultations fit it. RGK-6 is left to the confirmation of the control point (RGT-2)."""
        fits = {m["rule"] for m in measures if m["standing"] in (MEETS, NOT_APPLICABLE)}
        return [m for m in measures if m["rule"] not in fits and m["rule"] != "RGK-6" and not (
            m["rule"] == "RGK-5" and m["standing"] == OVER_BUDGET and {"RGK-3", "RGK-7"} <= fits)]

    def stage_name(s: dict) -> str:
        return f"{s['step']}（{s['role']}）"

    def person_of(s: dict) -> str:
        return who(employee_of(d(), s["id"]))

    def next_stage(c: dict) -> dict | None:
        """The step of the route that is to be recorded next; none once the circulation has ended."""
        at = len(c["steps"]) + 1  # the first step of a route is the drafter's own: the submission
        ended = d()["ap_requests"][c["request_id"]]["status"] != CIRCULATING
        return None if ended or at >= len(c["route"]) else c["route"][at]

    def progress(x: dict) -> dict:
        rid = x["id"]
        c = d().get("ap_circulations", {}).get(rid)
        out = {"request_id": rid, "title": x["title"], "status": x["status"],
               "control_confirmation": d().get("ap_confirmations", {}).get(rid),
               "commitment": d().get("ap_commitments", {}).get(rid)}
        if c is None:
            return {**out, "circulation": None, "route": [], "next": None,
                    "sentence": f"{rid} の状態は{x['status']}で、回付の記録はありません。"}
        taken = {s["stage"]: s for s in c["steps"]}
        route = [{"stage": n, "step": s["step"], "role": s["role"], "id": s["id"], "who": s["who"],
                  "recorded": {"outcome": "申請", "on": c["submitted"]["on"], "note": c["note"]} if n == 0 else
                  {k: taken[n][k] for k in ("outcome", "on", "note")} if n in taken else None}
                 for n, s in enumerate(c["route"])]
        after = next_stage(c)
        if after:
            said = f"次の段階は{stage_name(after)}の{person_of(after)}です。"
        else:
            last = c["steps"][-1]
            said = f"{stage_name(c['route'][last['stage']])}の{person_of(c['route'][last['stage']])}が{last['outcome']}を記録し、回付は終わっています。"
        return {**out, "circulation": {k: c[k] for k in ("submitted", "check_version", "note", "level", "level_basis",
                                                         "budget_standing")},
                "route": route, "next": {"step": after["step"], "role": after["role"], "id": after["id"], "who": after["who"],
                                         "outcomes": OUTCOMES[after["step"]]} if after else None,
                "sentence": f"{rid} の状態は{x['status']}、決裁区分は{c['level']}（{c['level_basis']}）です。" + said}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/ringi-rules", "get_ringi_rules", "稟議規程と定型文の読み取り",
         "稟議書のチェックの根拠となる稟議規程を読み取ります。RGK-1 から RGK-8 の各条について、番号、名称、条文、およびシステムが"
         "照合に使う内容（記載事項7項目、決裁権限表の上限額、相見積が必要となる金額と社数、分割起案を比較する日数、種別ごとの"
         "合議先、決裁区分ごとの必要日数）を返します。あわせて、チェック済み案で起案者の文言と置き換えてよい定型文 TKB-1 から "
         "TKB-6 を、用途と置き換える表現の例とともに返します。読み取りのみで、稟議書のチェックは行いません。チェックは照合結果の"
         "読み取りで行います。")
    def get_ringi_rules():
        rules = list(d().get("ap_rules", {}).values())
        phrases = list(d().get("ap_phrases", {}).values())
        return listing(rules, phrases=phrases, sentence=(
            f"稟議規程は{len(rules)}条（{rules[0]['id']} から {rules[-1]['id']}）、定型文は{len(phrases)}件です。"))

    @reg(app, "get", "/requests", "list_ringi_requests", "稟議書の一覧",
         "各部署が起案した稟議書を、起案されたとおりに一覧にします。番号、起案者、部署、起案日、状態（起案中、回付中、決裁済、差戻しまたは否決）、"
         "種別、件名、稟議金額などを示します。状態と部署で絞り込めます。照合は行わず、保存済みのチェック結果も示しません"
         "（drafts_on_file に件数だけを示します）。条件に合う稟議書がない場合は、空の一覧と一文の説明を返します。読み取りのみです。")
    def list_ringi_requests(status: str | None = Query(None, description="この状態の稟議書だけを一覧にします。起案中、回付中、決裁済、差戻しまたは否決。"),
                            department_id: str | None = Query(None, description="この部署が起案した稟議書だけを一覧にします。例：MND-8。")):
        s, dep = (status or "").strip(), (department_id or "").strip().upper()
        items = [received_only(x, DRAFTS) for x in d().get("ap_requests", {}).values()
                 if (not s or x["status"] == s) and (not dep or x["department_id"] == dep)]
        return listing(items, sentence=f"稟議書が{len(items)}件見つかりました。" if items else "条件に合う稟議書はありません。")

    @reg(app, "get", "/requests/{request_id}", "get_ringi_request", "稟議書の読み取り（起案されたとおり）",
         "稟議書1件を起案されたとおりに読み取ります。番号、費用を負担するグループ会社、起案者、部署、起案日、状態、起案者が選んだ"
         "種別、件名、目的、内容、稟議金額（税抜）と内訳、効果、支払条件、発注先、見積書（見積先、金額、採用の有無、備考）、"
         "特命理由書の有無、予算科目と起案者が記載した予算区分、発注日または発注予定日、決裁希望日、起案者が記載した決裁区分と"
         "合議先、添付資料として記載したものと保管されているもの、備考を返します。ここでは照合を行いません。保存済みのチェック"
         "結果はこの読み取りに含まれず、drafts_on_file に件数だけを示します。登録のない番号には 404 を返し、その番号を示します。")
    def get_ringi_request(request_id: str = rid_p):
        return received_only(request_or_404(request_id), DRAFTS)

    @reg(app, "get", "/requests/{request_id}/check", "get_ringi_check", "稟議書と稟議規程による照合結果の読み取り",
         "稟議書1件の全体を読み取り、稟議規程 RGK-1 から RGK-8 で照合します。起案されたとおりの内容に続き、added_by_the_company "
         "の下に次を示します：チェックの日付、部署、グループ会社、起案者、発注先、予算科目と残額（ほかの稟議書の引当額があるときは committed に"
         "示し、残額から差し引きます）、日付と金額の書き表し、"
         "rule_measures（RGK-1 から RGK-8 の各条に1件。判定（適合、対象外、記載不足、金額不一致、決裁区分の誤り、相見積不足、"
         "予算外、記載と予算台帳の不一致、事後稟議、分割起案の疑い、合議先の不足、日数不足）、一文の説明、出典、数値）、"
         "決裁権限表による決裁区分、必要な合議先、route（稟議規程による決裁ルート。各段階の者は社員台帳の上長と職位区分から"
         "求めます。この稟議書だけを照合したルートで、合算額による決裁区分などにより、回付中のルートとは異なることがあります。回付中の"
         "ルートは get_ringi_progress で読み取ります）、control_points（事後稟議と分割起案の疑い。統制上の確認事項）、records_that_may_disagree（数値だけから"
         "わかる、記録どうしが一致しない可能性がある箇所）、phrases_that_fit（この稟議書のチェック済み案に使える定型文）。数値が"
         "ちょうど境目にあるときは、説明がどちら側に当たるかを書きます。システムは人が書いた文言を読みません。この読み取りは"
         "申請、承認、決裁を行いません。登録のない番号には 404 を返し、その番号を示します。")
    def get_ringi_check(request_id: str = rid_p):
        return whole(request_or_404(request_id))

    @reg(app, "get", "/budgets", "list_budgets", "予算台帳の一覧",
         "稟議システムが保持する予算台帳を一覧にします。各項目に番号（YSN-）、年度、部署、予算科目、予算額、執行済額を示します。"
         "残額は予算額から執行済額を差し引いた額で、予算内か予算外かの照合に使います。決裁を記録した稟議書の引当額がある予算科目"
         "では、その合計を committed に示し、残額からも差し引きます。部署で絞り込めます。条件に合う予算がない場合は、空の一覧と"
         "一文の説明を返します。読み取りのみで、予算の確保や執行は行いません。")
    def list_budgets(department_id: str | None = Query(None, description="この部署の予算だけを一覧にします。例：MND-10。")):
        dep = (department_id or "").strip().upper()
        items = []
        for b in d().get("ap_budgets", {}).values():
            if not dep or b["department_id"] == dep:
                committed = committed_on(b["id"])
                items.append({**b, **({"committed": committed} if committed else {}),
                              "left": b["budget"] - b["spent"] - committed})
        return listing(items, sentence=f"予算が{len(items)}件見つかりました。" if items else "条件に合う予算はありません。")

    @reg(app, "get", "/records/read", "read_approval_records", "稟議に関係する記録の番号による読み取り",
         "番号を指定して、記録を最大40件まとめて読み取ります。各記録はシステムが保存しているとおりに返し、照合は行わず、保存済み"
         "の下書きも含みません。対象は稟議書（RGS-）、稟議規程（RGK-）、稟議手続（RGT-）、定型文（TKB-）、予算（YSN-）、社員（MNE-）、部署（MND-）、"
         "グループ会社（MNG-）、取引先（MNP-）です。各項目に番号、記録の種類、記録そのものを示します。登録のない番号は not_held "
         "に挙げ、ほかの番号はそのまま読み取ります。読み取りのみです。")
    def read_approval_records(ids: str = Query(..., min_length=1, description=(
            "読み取る番号。カンマ、読点または空白で区切ります。例：RGS-6101, RGK-3, TKB-1, YSN-703, MNE-1703。"))):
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
        sentence = f"記録を{len(items)}件読み取りました。" + (f"登録のない番号：{joined(missing)}。" if missing else "")
        return listing(items, not_held=missing, sentence=sentence)

    @reg(app, "get", "/requests/{request_id}/checks", "list_ringi_checks", "稟議書に保存されたチェック結果の一覧",
         "稟議書1件に保存されたチェック結果を、保存した順にすべて読み取ります。各結果に版、作成者、保存日時、各行（項目、記録が"
         "示すこと、出典、判定）、提案、要約、読解エージェントの指摘、チェック済み案、決裁ルートを示します。チェック結果は起案者"
         "に向けた下書きであり、決定ではありません。保存がない場合は空の一覧と一文の説明を返します。登録のない番号には 404 を"
         "返し、その番号を示します。")
    def list_ringi_checks(request_id: str = rid_p):
        x = request_or_404(request_id)
        items = x.get(DRAFTS_FIELD, [])
        return listing(items, request_id=x["id"], sentence=(
            f"{x['id']} には稟議書チェック結果が{len(items)}件保存されています。" if items else f"{x['id']} にはまだチェック結果が保存されていません。"))

    @reg(app, "post", "/requests/{request_id}/checks", "save_ringi_check", "稟議書チェック結果を起案者に向けて保存（下書き）",
         "稟議書1件のチェック結果を保存します。稟議規程の各条に1行、統制上の確認事項ごとに1行で、各行に項目、記録が示すこと、"
         "出典、判定（" + "、".join(MARKS) + "）を書きます。続いて提案（" + "；".join(PROPOSALS) + "）、任意の要約、任意の"
         "読解エージェントの指摘（根拠の記録、引用した原文、区分（" + "、".join(FINDING_MARKS) + "）、説明、条項、指摘区分、"
         "定型文の番号）、任意のチェック済み案の全文、任意の決裁ルートを書きます。これは下書きです。作成者、日時、版とともに"
         "保存し、前の版も残します。ほかには何も変えません：稟議書を申請、承認、決裁、否決、差戻しせず、発注も予算の引当も"
         "せず、稟議書は起案されたとおりのままです。判定や提案が上記の語句にない場合、または行が1件もない場合は 422 を返し、"
         "何も保存しません。登録のない番号には 404 を返し、何も保存しません。")
    def save_ringi_check(body: Check, request_id: str = rid_p):
        x = request_or_404(request_id)
        payload = {"request_id": x["id"], "rows": [r.model_dump() for r in body.rows], "proposal": body.proposal,
                   "summary": body.summary, "corrected": body.corrected, "route": body.route}
        if body.findings is not None:
            payload["findings"] = [f.model_dump() for f in body.findings]
        v = st.add_draft(x, DRAFTS_FIELD, payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "request_id": x["id"], "draft": v,
                "message": f"第{v['version']}版の稟議書チェック結果を、{x['id']} に下書きとして保存しました。稟議書は起案されたとおりのままで、"
                           "申請、承認、決裁はしていません。"}

    @reg(app, "get", "/ringi-procedures", "get_ringi_procedures", "稟議手続の読み取り",
         "申請から決裁までの稟議手続 RGT-1 から RGT-4 を読み取ります。申請できる者と条件（RGT-1）、事後稟議または分割起案の疑いの"
         "確認（RGT-2）、決裁ルートの各段階で記録できる結果（RGT-3）、決裁の時点の予算の引当（RGT-4）について、番号、名称、条文を"
         "返します。申請、統制上の確認、段階の記録の三つの操作は、この手続に合わないものを断ります。稟議書の記載や金額の基準は"
         "稟議規程（RGK-）にあり、この読み取りには含みません。読み取りのみです。")
    def get_ringi_procedures():
        rules = list(d().get("ap_procedures", {}).values())
        return listing(rules, sentence=f"稟議手続は{len(rules)}条（{rules[0]['id']} から {rules[-1]['id']}）です。")

    @reg(app, "get", "/requests/{request_id}/progress", "get_ringi_progress", "稟議書の回付状況の読み取り",
         "稟議書1件の回付状況を読み取ります。状態、申請した者と日付、根拠としたチェック結果の版、決裁区分とその根拠とした金額、"
         "申請のときに定めた決裁ルートの各段階と記録された結果、次の段階の者とその段階で記録できる結果、所属部長による統制上の"
         "確認、予算の引当を示します。申請されていない稟議書は、状態と一文の説明を返し、決裁ルートは空です（申請前のルートは"
         "照合結果の読み取りで確かめます）。読み取りのみです。登録のない番号には 404 を返し、その番号を示します。")
    def get_ringi_progress(request_id: str = rid_p):
        return progress(request_or_404(request_id))

    @reg(app, "get", "/budgets/commitments", "list_budget_commitments", "予算科目ごとの引当の一覧",
         "予算科目ごとに、このシステムで決裁を記録した稟議書の引当額を一覧にします。各項目に予算の番号、部署、予算科目、予算額、"
         "執行済額、引当額の合計、残額（予算額から執行済額と引当額の合計を差し引いた額）、および引当の明細（稟議書の番号、件名、"
         "金額、決裁した者、日付）を示します。予算の番号で絞り込めます。引当がない予算科目も、引当額0円として示します。条件に合う"
         "予算がない場合は、空の一覧と一文の説明を返します。読み取りのみです。")
    def list_budget_commitments(budget_id: str | None = Query(None, description="この予算だけを一覧にします。例：YSN-703。")):
        key = (budget_id or "").strip().upper()
        items = []
        for b in d().get("ap_budgets", {}).values():
            if key and b["id"] != key:
                continue
            rows = [{**c, "title": d()["ap_requests"][c["request_id"]]["title"]}
                    for c in d().get("ap_commitments", {}).values() if c["budget_id"] == b["id"]]
            committed = committed_on(b["id"])
            items.append({**b, "department": dep_name(b["department_id"]), "committed": committed,
                          "left": b["budget"] - b["spent"] - committed, "commitments": rows})
        n, total = sum(len(i["commitments"]) for i in items), sum(i["committed"] for i in items)
        return listing(items, committed_total=total, sentence=(
            "条件に合う予算はありません。" if not items else
            f"予算{len(items)}件に、稟議書{n}件、合計{yen(total)}の引当があります。" if n else
            f"予算{len(items)}件に、引当の記録はありません。"))

    @reg(app, "post", "/requests/{request_id}/control-confirmation", "confirm_ringi_control_point",
         "事後稟議または分割起案の疑いを所属部長が確認する（変更）",
         "事後稟議または分割起案の疑いがある起案中の稟議書1件について、所属部長の確認を理由とともに記録します（RGT-2）。結果が"
         "「申請を認める」であれば、ほかの条に適合している稟議書を起案者が申請できます。「差戻し」であれば稟議書の状態を差戻しにします。稟議規程による"
         "判定は変わりません。分割起案の疑いを確認した稟議書は、合算額による決裁区分で回付されます。次の場合は 409 を返し、何も"
         "記録しません：稟議書が起案中でない、すでに確認が記録されている、チェック結果のその版がない、統制上の確認事項がない、"
         "確認する者が起案部署の所属部長でない（所属部長が起案者の場合は、その上位の職位者でない）。登録のない稟議書または"
         "社員の番号には 404、社員番号または理由が空欄のとき、結果が上記の語でないとき、版が1以上の整数でないときは 422 を返し、"
         "何も記録しません。")
    def confirm_ringi_control_point(body: Confirmation, request_id: str = rid_p):
        with st.lock:
            x = request_for_change(request_id, "記録")
            rid, person = x["id"], staff_or_404(d(), body.confirmed_by, "記録")
            only_in_state(x, DRAFTING, "確認を記録", "RGT-2", "記録")
            earlier = d()["ap_confirmations"].get(rid)
            if earlier:
                raise refuse(f"{rid} の統制上の確認は、{earlier['by_name']}が{jp_date(earlier['on'])}に「{earlier['outcome']}」として"
                             "すでに記録しています。RGT-2 により、確認は稟議書1件につき一度です", "記録")
            saved_version(x, DRAFTS_FIELD, body.check_version, KIND_OF_DRAFT, "記録")
            controls = measure(x)[1]
            if not controls:
                raise refuse(f"{rid} に統制上の確認事項はありません", "記録")
            only_person(person, confirmer_of(x), f"{rid} の統制上の確認", "RGT-2", "記録")
            record = {"request_id": rid, **acted(st, person), "outcome": body.outcome, "reason": body.reason,
                      "check_version": body.check_version, "control_points": [{"id": c["id"], "kind": c["kind"]} for c in controls]}
            said = f"{rid} の統制上の確認（{control_kinds(controls)}）を、{who(person)}の「{body.outcome}」として記録しました。"
            if body.outcome == SENT_BACK:
                x["status"] = RETURNED
                said += "稟議書の状態は差戻しです。"
            else:
                said += f"稟議規程による判定は変わりません。ほかの条に適合していれば、起案者の{who(employee_of(d(), x['drafted_by']))}が申請できます。"
                if any(c["kind"] == SPLIT for c in controls):
                    total, level, _ = joint_level(x, table_level(x)[2])
                    said += f"申請されたときは、合算額{yen(total)}による{level}決裁で回付します。"
            d()["ap_confirmations"][rid] = record
            st.save()
            return applied(said, request_id=rid, status=x["status"], confirmation=dict(record))

    @reg(app, "post", "/requests/{request_id}/submission", "submit_ringi_request", "稟議書を決裁ルートに回付する（変更）",
         "起案中の稟議書1件を、起案者本人の名前で申請し、決裁ルートに回付します（RGT-1、RGT-2）。システムが稟議規程で照合し直し、"
         "決裁区分と決裁ルートを定めて保存し、状態を回付中にします。分割起案の疑いを所属部長が確認した稟議書は、合算額による"
         "決裁区分で回付します。次の場合は 409 を返し、何も変更しません：稟議書が起案中でない、チェック結果のその版がない、稟議規程に"
         "適合しない条がある（条の番号と数値を示します。起案者がそのとおり記載した予算外は、決裁権限と合議に適合していれば"
         "申請できます）、事後稟議または分割起案の疑いについて所属部長の確認が記録されていない、申請する者が起案者でない、"
         "示した版またはそれより後の版のチェック結果に要確認または文中の指示の指摘があるのに note が空欄である。登録のない稟議書または社員の番号には 404、"
         "社員番号が空欄のとき、版が1以上の整数でないときは 422 を返し、何も変更しません。承認、決裁、予算の引当はしません。")
    def submit_ringi_request(body: Submission, request_id: str = rid_p):
        with st.lock:
            x = request_for_change(request_id, "変更")
            rid, person = x["id"], staff_or_404(d(), body.submitted_by, "変更")
            only_in_state(x, DRAFTING, "申請", "RGT-1", "変更")
            version = saved_version(x, DRAFTS_FIELD, body.check_version, KIND_OF_DRAFT, "変更")
            measures, controls, _, steps, level, consult, _ = measure(x)
            faults = rules_not_met(measures)
            if faults:
                raise refuse(f"{rid} は、稟議規程の次の条に適合していません："
                             + "、".join(f"{f['rule']}（{f['standing']}）" for f in faults) + "。"
                             + "".join(f["sentence"] for f in faults) + "RGT-1 により申請できません", "変更")
            if controls and rid not in d()["ap_confirmations"]:
                sentence = next(m["sentence"] for m in measures if m["rule"] == "RGK-6")
                raise refuse(f"{rid} には統制上の確認事項（{control_kinds(controls)}）があります。{sentence}RGT-2 により、"
                             f"{who(confirmer_of(x))}が申請を認める確認を記録するまで申請できません", "変更")
            only_person(person, employee_of(d(), x["drafted_by"]), f"{rid} の申請", "RGT-1", "変更")
            note_for_open_points(x, DRAFTS_FIELD, version, body.note, KIND_OF_DRAFT, "変更")
            outside = table_level(x)[2]
            basis = f"稟議金額{yen(x['amount'])}"
            if any(c["kind"] == SPLIT for c in controls):
                total, level, others = joint_level(x, outside)
                basis = f"{joined([y['id'] for y in others])} との合算額{yen(total)}"
                steps = route_of(x, level, consult)
            if outside:
                basis += "、予算外のため1段階上" if level_of_amount(int(x["amount"])) != LEVELS[-1] else "、予算外"
            c = {"request_id": rid, "submitted": acted(st, person), "check_version": body.check_version, "note": body.note,
                 "level": f"{level}決裁", "level_basis": basis, "budget_id": x.get("budget_id"),
                 "budget_standing": OUTSIDE if outside else WITHIN, "route": [dict(s) for s in steps], "steps": []}
            d()["ap_circulations"][rid] = c
            x["status"] = CIRCULATING
            st.save()
            after = next_stage(c)
            return applied(f"{rid} を{c['level']}（{basis}）の決裁ルートに回付しました。次の段階は{stage_name(after)}の{person_of(after)}です。",
                           **{k: v for k, v in progress(x).items() if k != "sentence"})

    @reg(app, "post", "/requests/{request_id}/steps", "record_ringi_step", "決裁ルートの一段階を記録する（変更）",
         "回付中の稟議書1件について、決裁ルートの次の段階を、その段階の者の名前で記録します（RGT-3）。結果は、承認の段階では承認"
         "または差戻し、合議の段階では同意または差戻し、決裁の段階では決裁、差戻しまたは否決です。決裁を記録すると、状態を決裁済に"
         "し、決裁した者と日付を稟議書に残し、稟議金額を予算科目に引き当てます（RGT-4）。差戻しまたは否決を記録すると、その状態に"
         "して回付を終えます。次の場合は 409 を返し、何も記録しません：稟議書が回付中でない、記録する者が次の段階の者でない（次の"
         "段階の者を示します）、結果がその段階で記録できるものでない、差戻しまたは否決なのに note が空欄である、予算内として回付した"
         "稟議書の決裁で、ほかの稟議書の引当額を差し引いた残額が稟議金額に足りない。登録のない稟議書または社員の番号には 404、"
         "社員番号が空欄のとき、結果が上記の語でないときは 422 を返し、何も記録しません。発注と支払いはしません。")
    def record_ringi_step(body: Step, request_id: str = rid_p):
        with st.lock:
            x = request_for_change(request_id, "記録")
            rid, person = x["id"], staff_or_404(d(), body.person, "記録")
            only_in_state(x, CIRCULATING, "段階を記録", "RGT-3", "記録")
            c = d()["ap_circulations"][rid]
            stage = next_stage(c)
            at = len(c["steps"]) + 1
            if person["id"] != stage["id"]:
                place = next((n for n, s in enumerate(c["route"]) if n and s["id"] == person["id"]), None)
                if place is None:
                    why = f"{who(person)}はこの段階を記録できません"
                elif place < at:
                    why = f"{who(person)}は{stage_name(c['route'][place])}をすでに記録しています"
                else:
                    why = f"{who(person)}はまだ{OUTCOMES[c['route'][place]['step']][0]}できません"
                raise refuse(f"{rid} の次の段階は{stage_name(stage)}の{person_of(stage)}です。{why}。RGT-3 により、"
                             "各段階の者が決裁ルートの順に一度だけ記録します", "記録")
            allowed = OUTCOMES[stage["step"]]
            if body.outcome not in allowed:
                raise refuse(f"{rid} の次の段階は{stage_name(stage)}で、記録できる結果は{joined(allowed)}です。RGT-3 により、"
                             f"この段階で{body.outcome}は記録できません", "記録")
            if body.outcome in NEEDS_REASON and not body.note:
                raise refuse(f"RGT-3 により、{body.outcome}には理由が必要です。{rid} の{body.outcome}の理由を note に書いてください", "記録")
            amount, b = int(x["amount"]), budget_of(x)
            if body.outcome == "決裁" and c["budget_standing"] == WITHIN and amount > b["left"]:
                raise refuse(f"予算科目 {b['id']} の残額は{yen(b['left'])}（{budget_parts(b)}）で、{rid} の稟議金額{yen(amount)}に"
                             f"{yen(amount - b['left'])}足りません。RGT-4 により決裁できません", "記録")
            done_by = acted(st, person)
            c["steps"].append({"stage": at, "step": stage["step"], "role": stage["role"], **done_by, "outcome": body.outcome,
                               "note": body.note})
            said = f"{rid} の{stage_name(stage)}に、{who(person)}の{body.outcome}を記録しました。"
            if body.outcome == "決裁":
                x["status"], x["decided_on"], x["decided_by"] = DECIDED, done_by["on"], person["id"]
                d()["ap_commitments"][rid] = {"request_id": rid, "budget_id": b["id"], "amount": amount, **done_by}
                said += (f"状態は決裁済です。{yen(amount)}を予算科目 {b['id']} に引き当て、残額は{yen(b['left'] - amount)}です。"
                         "発注と支払いはしていません。")
            elif body.outcome in NEEDS_REASON:
                x["status"] = RETURNED if body.outcome == SENT_BACK else REJECTED
                said += f"状態は{x['status']}で、回付は終わりました。"
            else:
                after = next_stage(c)
                said += f"次の段階は{stage_name(after)}の{person_of(after)}です。"
            st.save()
            return applied(said, **{k: v for k, v in progress(x).items() if k != "sentence"})

    return app

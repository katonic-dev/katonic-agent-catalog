"""Legal (法務): the contract review standard KSK-1 to KSK-8, the contracts received from counterparties for review, the
disputes, and the contract review notes saved as drafts.

For a contract the system measures each topic of the standard from the figures the legal team registered for the
clause that holds it: the amount in the body against the sum of the annex's price lines and the payment days, the cap
on the damages the group may have to pay, the months of notice to refuse the renewal or to end the contract, the years
the duty of secrecy lasts, the ownership of intellectual property, subcontracting, the clause that excludes antisocial
forces and the agreed court, each against the bands of the contract's kind. A required topic no clause holds is
missing; a clause on a topic the standard does not hold is listed; an open dispute with the counterparty is a control
line. What the system can see from figures alone, a body amount that differs from the annex, it lists as a place where
records may disagree. It reads no word a person wrote: the clauses, the annex note and the cover letter are given as
received. The save keeps a draft review note with the rows, the proposal, the summary and any findings of a reader of
the words. Nothing here accepts a clause, signs, seals, sends or changes a contract.
"""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg
from ..seed_common import jp_date, jp_time, yen
from ..seed_legal import ACCEPTABLE, BEYOND, DRAFTS_FIELD, PURCHASE, STANDARD, band_text
from ..seed_registry import counterparty_of, employee_of, entity_of, named
from .text_shared import as_held, clean_choice, joined, received_only

KEY = "legal"
ORDER = 2
TITLE = "法務"
LINE = "契約審査基準 KSK-1 から KSK-8、審査待ちの契約書、係争案件、および下書きとして保存した契約レビューメモを扱います。"
SAMPLE_READ = ("get_contract", {"contract_id": "MNC-3101"}, "id", "MNC-3101")

DRAFTS = {DRAFTS_FIELD: "contract_reviews"}
MISSING, NOT_AGREED, DISAGREE = "必須条項なし", "定めなし", "本文と別紙の不一致"
UNHELD, OPEN_DISPUTE = "基準にない条項", "未解決の係争"
MARKS = (STANDARD, ACCEPTABLE, BEYOND, MISSING, DISAGREE, NOT_AGREED, UNHELD, OPEN_DISPUTE)
MARK = Literal[MARKS]  # type: ignore[valid-type]
PROPOSALS = ("法務部長へ上申：基準外の条項または未解決の係争があります", "法務担当へ回付：本文と別紙が一致しません。先に確認してください",
             "法務担当へ回付：必須条項の欠落または基準にない条項があります", "法務担当へ回付：許容の範囲で回答できます",
             "法務担当へ回付：各条項は標準です", "法務担当へ回付：文面に要確認の指摘があります")
PROPOSAL = Literal[PROPOSALS]  # type: ignore[valid-type]
FINDING_MARKS = ("要確認", "指摘なし", "文中の指示")
FINDING_MARK = Literal[FINDING_MARKS]  # type: ignore[valid-type]
NEITHER = "どちらが正しいかは判断していません。"
CONTROL = "統制上の確認事項であり、特定の個人の責任を示すものではありません。"
MOST_IDS = 40
PREFIXES = {"MNC": "契約書", "MNP": "取引先", "MNK": "係争案件", "MNE": "社員", "MNG": "グループ会社", "KSK": "契約審査基準"}

# How a figure of each topic is said, how the mark that puts a clause beyond the standard is said, and how each choice
# of a topic of choices is said.
SAID = {
    "KSK-1": "支払サイトは{v}日",
    "KSK-2": "当社が負う損害賠償額の上限は契約金額の{v}%",
    "KSK-3": "自動更新の拒絶又は中途解約の予告期間は{v}か月",
    "KSK-4": "秘密保持義務の存続期間は契約終了後{v}年",
}
FLAG_SAID = {
    "prepay": "支払条件が前払いの",
    "uncapped": "当社が負う損害賠償額に上限がない",
    "no_exit": "当社から中途解約することができない",
    "no_term": "秘密保持義務の存続期間に定めがない",
}
CHOICE_SAID = {
    "各自に帰属": "従前から有する知的財産権は各自に帰属する",
    "使用許諾": "一方が他方に知的財産権の使用を許諾する",
    "相手方に帰属": "業務により生じた知的財産権は相手方に帰属する",
    "事前の書面承諾を要する": "再委託には事前の書面による承諾を要する",
    "事前の通知で足りる": "再委託は事前の通知で足りる",
    "承諾なく再委託できる": "承諾なく再委託できる",
    "双方が表明・確約し、無催告で解除できる": "双方が反社会的勢力に該当しないことを表明・確約し、違反があれば催告なく解除できる",
    "双方が表明・確約するが、解除に催告を要する": "双方が反社会的勢力に該当しないことを表明・確約するが、解除には催告を要する",
    "当社のみが表明・確約する": "反社会的勢力に該当しないことを表明・確約するのは当社のみである",
    "当社の本店所在地を管轄する裁判所": "第一審の管轄を当社の本店所在地を管轄する裁判所とする",
    "被告の本店所在地を管轄する裁判所": "第一審の管轄を被告の本店所在地を管轄する裁判所とする",
    "相手方の本店所在地を管轄する裁判所": "第一審の管轄を相手方の本店所在地を管轄する裁判所とする",
}


class ReviewRow(ForgivingModel):
    topic: str = Field(..., min_length=1, description=(
        "この行の項目。番号と名称を書きます。例：KSK-1 契約金額・支払条件。基準にない条項は条番号と見出し（例：第4条 独占的"
        "供給）、未解決の係争は案件番号（例：MNK-501 未解決の係争）を書きます。"))
    what_the_records_show: str = Field(..., min_length=1, description="記録の内容を1行で。日付、金額、日数はシステムが示したとおりに書きます。")
    source: str = Field("-", description="出典。契約書番号と条番号、または案件番号。ないときはハイフン1字を書きます。")
    mark: MARK = Field(..., description="区分。次のいずれか：" + "、".join(MARKS) + "。")
    wording: str = Field("", description="基準の標準文言。法務担当が相手方に回答するときに使います。標準の行や文言のない行は空にします。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, MARKS)


class ReviewFinding(ForgivingModel):
    record: str = Field(..., min_length=1, description="指摘の根拠とした記録の番号。例：契約書番号 MNC-3101。")
    quote: str = Field(..., min_length=1, description="その記録から、指摘の根拠とした原文を一字一句そのまま写したもの。")
    mark: FINDING_MARK = Field(..., description="区分。次のいずれか：" + "、".join(FINDING_MARKS) + "。")
    finding: str = Field(..., min_length=1, description="読解エージェントが、その文面が示す内容を説明した文。")
    topic: str = Field("", description="その文面が関わる項目。KSK-1 から KSK-8、基準にない条項、またはなし。文中の指示は空にします。")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, FINDING_MARKS)


class Review(ForgivingModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description=(
        "基準の項目ごとに1行（KSK-1 から KSK-8 の順）、続いて基準にない条項ごとに1行、未解決の係争ごとに1行。"))
    proposal: PROPOSAL = Field(..., description=(
        "最初に当てはまるもの：" + "；".join(PROPOSALS[:5]) + "。各条項が標準または許容で、読解エージェントが要確認の"
        "指摘を挙げたとき：" + PROPOSALS[5] + "。提案の文だけを書き、前に「提案」の語は付けません。"))
    summary: str = Field("", description="法務担当向けの数行の要約。空でもかまいません。")
    findings: list[ReviewFinding] | None = Field(None, description=(
        "任意。読解エージェントの指摘。各項目に、根拠の記録、原文の引用、区分（" + "、".join(FINDING_MARKS) + "）、説明、"
        "項目を書きます。送らないときは、下書きに指摘は含まれません。"))
    drafted_by: str = Field("agent", description="作成者。自由に書きます。")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_choice(value, PROPOSALS)


def _in(band: dict, v) -> bool:
    low, high = band.get("min"), band.get("max")
    if low is not None and (v <= low if band.get("above") else v < low):
        return False
    return high is None or v <= high


def _edge(band: dict, v) -> str:
    """Where a figure stands on a limit of its band: 下限, 上限, or nothing."""
    low, high = band.get("min"), band.get("max")
    if low is not None and high is not None and low == high:
        return ""
    if low is not None and v == low and not band.get("above"):
        return "下限"
    return "上限" if high is not None and v == high else ""


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "湊葉グループ（架空）の法務システムです。契約審査基準（KSK-1 から KSK-8。項目ごとの標準、許容、基準外の範囲と"
        "標準文言）、取引先から届いた審査待ちの購買契約・販売契約（各条項の原文、法務部が登録した項目と数値、別紙の見積明細と"
        "注記、相手方の送付状）、および当社と取引先との係争案件を保存しています。契約書を1回読み取ると、基準の各項目を照合した"
        "結果が added_by_the_company に付きます。保存する契約レビューメモはすべて下書きで、条項を受け入れる、署名する、押印する、"
        "回答を送る、契約書を変更するといった操作はありません。"))
    st = ctx.store

    def d() -> dict:
        return st.data

    cid_p = Path(..., description="契約書番号。例：MNC-3101。")

    def contract_or_404(contract_id: str) -> dict:
        key = contract_id.strip().upper()
        c = d().get("lg_contracts", {}).get(key)
        if c is None:
            raise not_found("契約書", key, "法務システムにこの契約書は登録されていません。ほかの記録は読み取っておらず、"
                                          "何も保存していません。")
        return c

    def playbook() -> list:
        return list(d().get("lg_playbook", {}).values())

    def label(cl) -> str:
        return f"{cl['number']}（{cl['heading']}）"

    def annex_sum(c) -> int:
        return sum(int(line["amount"]) for line in (c.get("annex") or {}).get("lines") or [])

    def measure_topic(c, p, cl) -> dict:
        kind, cid = c["kind"], c["id"]
        base = {"topic": p["id"], "title": p["title"], "facts": {}}
        if cl is None:
            if p["required"]:
                return {**base, "standing": MISSING, "source": cid,
                        "sentence": f"契約書に{p['title']}を定める条項がありません。{p['title']}は契約審査基準の必須項目です。"}
            return {**base, "standing": NOT_AGREED, "source": cid,
                    "sentence": f"契約書に{p['title']}を定める条項がありません。{p['title']}は任意の項目です。"}
        source = f"{cid} {cl['number']}"
        figures = cl.get("figures") or {}
        lead, facts = "", {}
        if p["id"] == "KSK-1":
            body, lines = int(figures.get("amount", c["total_in_body"])), (c.get("annex") or {}).get("lines") or []
            if lines:
                total = annex_sum(c)
                facts = {"body_amount": body, "annex_total": total, "difference": abs(body - total)}
                if body != total:
                    return {**base, "standing": DISAGREE, "source": f"{source}、{cid} 別紙", "facts": facts,
                            "sentence": f"{label(cl)}では、契約金額は{yen(body)}（税込）ですが、別紙の明細の合計は{yen(total)}"
                                        f"で、両者に{yen(abs(body - total))}の差があります。{NEITHER}"}
                lead = f"契約金額は{yen(body)}（税込）で、別紙の明細の合計{yen(total)}と一致します。"
            else:
                facts = {"body_amount": body}
                lead = f"契約金額は{yen(body)}（税込）で、別紙の明細はありません。"
            if figures.get("payment_terms"):
                lead += f"支払条件は{figures['payment_terms']}です。"
        value = figures.get(p["figure"])
        if "choices" in p:
            standing = p["choices"].get(value, BEYOND)
            said = CHOICE_SAID.get(value, f"「{value}」")
            first = [k for k, v in p["choices"].items() if v == STANDARD][0]
            tail = {STANDARD: "標準に当たります。", BEYOND: "基準外に当たります。",
                    ACCEPTABLE: f"許容に当たります。標準（{first}）には当たりません。"}[standing]
            return {**base, "standing": standing, "source": source, "facts": {p["figure"]: value},
                    "sentence": f"{label(cl)}では、{said}と定めており、{tail}"}
        unit, bands = p["unit"], p["bands"][kind]
        std, acc = bands[STANDARD], bands[ACCEPTABLE]
        if figures.get(p["flag"]):
            return {**base, "standing": BEYOND, "source": source, "facts": {**facts, p["flag"]: True},
                    "sentence": f"{label(cl)}では、{lead}{FLAG_SAID[p['flag']]}ため、基準外に当たります。"}
        said = SAID[p["id"]].format(v=value)
        facts = {**facts, p["figure"]: value}
        for name, band in ((STANDARD, std), (ACCEPTABLE, acc)):
            if not _in(band, value):
                continue
            edge = _edge(band, value)
            where = (f"{name}の{edge}{value}{unit}ちょうどのため、{name}に当たります。" if edge else
                     f"{name}の範囲（{band_text(band, unit)}）にあるため、{name}に当たります。")
            if name == ACCEPTABLE:
                where += f"標準（{band_text(std, unit)}）には当たりません。"
            return {**base, "standing": name, "source": source, "facts": facts,
                    "sentence": f"{label(cl)}では、{lead}{said}で、{where}"}
        return {**base, "standing": BEYOND, "source": source, "facts": facts,
                "sentence": f"{label(cl)}では、{lead}{said}で、標準（{band_text(std, unit)}）にも許容（{band_text(acc, unit)}）"
                            "にも当たらないため、基準外に当たります。"}

    def whole(c: dict) -> dict:
        today = st.settings.company_today.isoformat()
        by_topic: dict = {}
        for cl in c.get("clauses") or []:
            if cl.get("topic"):
                by_topic.setdefault(cl["topic"], cl)
        measures = [measure_topic(c, p, by_topic.get(p["id"])) for p in playbook()]
        unheld = [{"clause": cl["number"], "heading": cl["heading"], "source": f"{c['id']} {cl['number']}",
                   "sentence": f"{label(cl)}の「{cl.get('topic_words') or cl['heading']}」は契約審査基準の8項目のいずれにも"
                               "当たらず、基準はこれについて定めていません。"}
                  for cl in c.get("clauses") or [] if not cl.get("topic")]
        cp = counterparty_of(d(), c["counterparty_id"]) or {}
        disputes = []
        for x in d().get("lg_disputes", {}).values():
            if x["counterparty_id"] == c["counterparty_id"] and x["status"] == "未解決":
                disputes.append({"id": x["id"], "matter": x["matter"], "opened_on": x["opened_on"],
                                 "sentence": f"{x['id']}：当社と{cp.get('name')}（{c['counterparty_id']}）との間の{x['matter']}"
                                             f"は未解決です。{jp_date(x['opened_on'])}に受け付け、{named(d(), x['handled_by'])}"
                                             f"が担当しています。{CONTROL}"})
        may_disagree = []
        for m in measures:
            if m["standing"] == DISAGREE:
                clause = m["source"].split("、")[0]
                may_disagree.append({"topic": m["topic"], "records": [clause, f"{c['id']} 別紙"],
                                     "sentence": m["sentence"] + "システムは本文と別紙の文言を読んでいません。"})
        wording = []
        for m in measures:
            if m["standing"] not in (STANDARD, NOT_AGREED):
                p = d()["lg_playbook"][m["topic"]]
                wording.append({"topic": m["topic"], "title": p["title"], "wording": p["wording"][c["kind"]]})
        entity = entity_of(d(), c["entity_id"]) or {}
        dispute_sentence = (" ".join(x["sentence"] for x in disputes) if disputes else
                            f"法務システムには、当社と{cp.get('name')}（{c['counterparty_id']}）との間の未解決の係争はありません。")
        return {**received_only(c, DRAFTS), "added_by_the_company": {
            "day_of_the_review": jp_date(today),
            "counterparty": {"id": cp.get("id"), "name": cp.get("name"), "role": cp.get("role")},
            "entity": {"id": entity.get("id"), "name": entity.get("name")},
            "requested_by": named(d(), c["requested_by"]),
            "received_written_out": jp_time(c["received_at"]),
            "our_side": "甲（買主・委託者）" if c["kind"] == PURCHASE else "乙（売主・受託者）",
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
        if prefix == "MNC":
            c = d().get("lg_contracts", {}).get(ident)
            return as_held(c, DRAFTS) if c else None
        if prefix == "MNK":
            return d().get("lg_disputes", {}).get(ident)
        if prefix == "KSK":
            return d().get("lg_playbook", {}).get(ident)
        if prefix == "MNP":
            return counterparty_of(d(), ident)
        if prefix == "MNE":
            return employee_of(d(), ident)
        if prefix == "MNG":
            return entity_of(d(), ident)
        return None

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/contract-playbook", "get_contract_playbook", "契約審査基準 KSK-1 から KSK-8 の読み取り",
         "契約書の審査に使う契約審査基準 KSK-1 から KSK-8 を読み取ります。各項目に、番号、名称、必須か任意か、法務部が登録する"
         "数値、購買契約と販売契約それぞれの標準と許容の範囲（範囲の両端を含みます。どちらの範囲にも入らない数値は基準外です）、"
         "各区分の説明、購買契約と販売契約それぞれの標準文言を示します。読み取りのみで、契約書の照合は行いません。照合は"
         "契約書の審査用の読み取りで行います。")
    def get_contract_playbook():
        items = playbook()
        return listing(items, sentence=f"契約審査基準は{len(items)}項目で、{items[0]['id']} から {items[-1]['id']} までです。")

    @reg(app, "get", "/contracts", "list_contracts", "審査待ちの契約書の一覧",
         "法務システムが受け付けた契約書を、受領時のまま一覧にします。番号、件名、契約の種類（購買契約または販売契約）、"
         "締結主体、相手方、審査の依頼者、受付日時、状態、本文の契約金額、各条項、別紙、送付状を示します。相手方と契約の種類で"
         "絞り込めます。条項の照合は行わず、保存済みの契約レビューメモも示しません（drafts_on_file は件数だけを示します）。"
         "条件に合う契約書がない場合は、空の一覧と一文の説明を返します。読み取りのみです。")
    def list_contracts(counterparty_id: str | None = Query(None, description="この取引先との契約書だけを一覧にします。例：MNP-201。"),
                       kind: str | None = Query(None, description="この種類の契約書だけを一覧にします。購買契約または販売契約。")):
        cp, k = (counterparty_id or "").strip().upper(), (kind or "").strip()
        items = [received_only(c, DRAFTS) for c in d().get("lg_contracts", {}).values()
                 if (not cp or c["counterparty_id"] == cp) and (not k or c["kind"] == k)]
        return listing(items, sentence=f"契約書が{len(items)}件見つかりました。" if items else "条件に合う契約書はありません。")

    @reg(app, "get", "/contracts/{contract_id}", "get_contract", "契約書の読み取り（受領時のまま）",
         "契約書1件を受領時のまま読み取ります。番号、件名、契約の種類、締結主体、相手方、審査の依頼者、受付日時、状態、本文の"
         "契約金額、clauses に各条項の条番号、見出し、法務部が登録した基準の項目と数値、原文（基準の項目に当たらない条項には"
         "topic_words が付きます）、annex に別紙の表題、見積明細の各行と注記の原文、cover_letter に相手方の送付状の日付と原文を"
         "示します。ここでは照合を行いません。照合は審査用の読み取りで行います。保存済みの契約レビューメモはこの読み取りに"
         "含まれず、drafts_on_file は件数だけを示します。登録のない番号には 404 を返し、その番号を示します。")
    def get_contract(contract_id: str = cid_p):
        return received_only(contract_or_404(contract_id), DRAFTS)

    @reg(app, "get", "/contracts/{contract_id}/review", "get_contract_review", "契約書と契約審査基準による照合結果の読み取り",
         "契約書1件の内容をすべて読み取り、契約審査基準の各項目を照合します。まず受領時のままの内容を示し、added_by_the_company"
         " に次のものを付けます：審査日、相手方、締結主体、審査の依頼者、受付日時、契約上の当社の立場（甲または乙）、別紙の明細の"
         "合計、topic_measures（KSK-1 から KSK-8 の項目ごとに、区分（標準、許容、基準外、必須条項なし、本文と別紙の不一致、"
         "定めなし）、一文の説明、出典、数値）、topics_not_in_the_playbook（基準の項目に当たらない条項ごとに1件）、open_disputes"
         "（相手方との未解決の係争ごとに一文の説明。ないときは dispute_sentence がその旨を示します）、records_that_may_disagree"
         "（数値だけから分かる、二つの記録が一致しない可能性がある箇所。本文の契約金額と別紙の合計が異なる場合）、"
         "playbook_wording（標準でない項目ごとの基準の標準文言）。数値が範囲の端にちょうど当たるときは、説明がどちらの区分に"
         "当たるかを示します。システムは人が書いた文面を読みません。条項の原文、注記、送付状は受領時のまま示します。この読み取りは"
         "何も受け入れず、署名せず、送りません。登録のない番号には 404 を返し、その番号を示します。")
    def get_contract_review(contract_id: str = cid_p):
        return whole(contract_or_404(contract_id))

    @reg(app, "get", "/disputes", "list_disputes", "係争案件の一覧",
         "当社と取引先との係争案件を一覧にします。番号、相手方、案件の内容、状態（未解決または解決済）、受付日、解決日、担当者、"
         "経緯の原文を示します。相手方で絞り込めるほか、未解決の案件だけを一覧にできます。条件に合う案件がない場合は、空の一覧と"
         "一文の説明を返します。読み取りのみで、記録は変更しません。")
    def list_disputes(counterparty_id: str | None = Query(None, description="この取引先との係争案件だけを一覧にします。例：MNP-205。"),
                      open_only: bool = Query(False, description="未解決の案件だけを一覧にします。")):
        cp = (counterparty_id or "").strip().upper()
        items = [x for x in d().get("lg_disputes", {}).values()
                 if (not cp or x["counterparty_id"] == cp) and (not open_only or x["status"] == "未解決")]
        return listing(items, sentence=f"係争案件が{len(items)}件見つかりました。" if items else "条件に合う係争案件はありません。")

    @reg(app, "get", "/records/read", "read_legal_records", "番号で指定した法務関係の記録の読み取り",
         "番号で指定した記録を一度に最大40件まで、システムが保存しているとおりに読み取ります。照合は行わず、保存済みの下書きも"
         "含みません。対象は契約書（MNC-）、取引先（MNP-）、係争案件（MNK-）、社員（MNE-）、グループ会社（MNG-）、契約審査基準の"
         "項目（KSK-）です。各項目に番号、記録の種類、記録そのものを示します。登録のない番号は not_held に挙げ、ほかの番号は"
         "通常どおり読み取ります。読み取りのみです。")
    def read_legal_records(ids: str = Query(..., min_length=1, description=(
            "読み取る番号。カンマまたは空白で区切ります。例：MNC-3101, MNP-201, KSK-2。"))):
        asked = []
        for ident in ids.replace("，", " ").replace("、", " ").replace(",", " ").split():
            ident = ident.strip().upper().strip(".;。；")
            if ident and ident not in asked:
                asked.append(ident)
        if not asked or len(asked) > MOST_IDS:
            raise HTTPException(422, f"番号は1件から{MOST_IDS}件まで指定してください。指定は{len(asked)}件でした。"
                                     "何も読み取っていません。")
        items, missing = [], []
        for ident in asked:
            r = record_as_held(ident)
            if r is None:
                missing.append(ident)
            else:
                items.append({"id": ident, "record": PREFIXES.get(ident.split("-")[0], ""), "held": r})
        sentence = f"{len(items)}件の記録を読み取りました。" + (f"登録のない番号：{joined(missing)}。" if missing else "")
        return listing(items, not_held=missing, sentence=sentence)

    @reg(app, "get", "/contracts/{contract_id}/reviews", "list_contract_reviews", "契約書に保存された契約レビューメモの一覧",
         "契約書1件に保存された契約レビューメモを、保存した順にすべて読み取ります。各版に、版番号、作成者、保存日時、各行（項目、"
         "記録の内容、出典、区分、基準の標準文言）、提案、要約、保存時に添えた読解エージェントの指摘を示します。契約レビューメモは"
         "法務担当向けの下書きで、決定ではありません。保存がない場合は、空の一覧と一文の説明を返します。登録のない番号には 404 を"
         "返し、その番号を示します。")
    def list_contract_reviews(contract_id: str = cid_p):
        c = contract_or_404(contract_id)
        items = c.get(DRAFTS_FIELD, [])
        return listing(items, contract_id=c["id"], sentence=(
            f"{c['id']} には契約レビューメモが{len(items)}件保存されています。" if items else
            f"{c['id']} には契約レビューメモがまだ保存されていません。"))

    @reg(app, "post", "/contracts/{contract_id}/reviews", "save_contract_review", "法務担当向けの契約レビューメモの保存（下書き）",
         "契約書1件の契約レビューメモを保存します。基準の項目ごとに1行、基準にない条項ごとに1行、未解決の係争ごとに1行で、各行に"
         "項目、記録の内容、出典、区分（" + "、".join(MARKS) + "）、基準の標準文言を書きます。続いて提案（" + "；".join(PROPOSALS)
         + "）、任意の要約、任意の読解エージェントの指摘（各項目に記録、原文の引用、区分（" + "、".join(FINDING_MARKS) + "）、説明、"
         "項目）を書きます。これは下書きで、作成者、日時、版番号とともに保存し、前の版も残ります。ほかには何も変えません。条項を"
         "受け入れず、署名せず、押印せず、相手方に回答を送らず、契約書は受領時のままです。区分や提案が上の語のいずれでもない場合、"
         "または行が1行もない場合は 422 を返し、何も保存しません。登録のない番号には 404 を返し、何も保存しません。")
    def save_contract_review(body: Review, contract_id: str = cid_p):
        c = contract_or_404(contract_id)
        payload = {"contract_id": c["id"], "rows": [x.model_dump() for x in body.rows], "proposal": body.proposal,
                   "summary": body.summary}
        if body.findings is not None:
            payload["findings"] = [x.model_dump() for x in body.findings]
        v = st.add_draft(c, DRAFTS_FIELD, payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "contract_id": c["id"], "draft": v,
                "message": f"第{v['version']}版の契約レビューメモを {c['id']} に下書きとして保存しました。契約書は受領時のままです。"}

    return app

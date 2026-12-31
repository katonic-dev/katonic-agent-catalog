"""Legal (نظام العقود): the contract review standard GCS-1 to GCS-8, the contracts received from the other party for
review, the disputes, and the contract review notes saved as drafts.

For a contract the system measures each topic of the standard from the figures the legal team registered for the clause
that holds it: the amount in the body against the sum of the price annex and the days to pay, the weekly penalty and
its ceiling, the bank guarantee, the ceiling on the group's liability, the months of warranty, the notice the group
needs to end the contract, the years the duty of secrecy lasts, and the language and courts, each against the bands of
the contract's kind. A required topic no clause holds is missing; a clause on a topic the standard does not hold is
listed; an open dispute with the other party is a control line. What the system can see from figures alone, a body
amount that differs from the annex, it lists as a place where records may disagree. It reads no word a person wrote:
the clauses, the annex note and the covering letter are given as received, so an amount in words that differs from its
figures is not noticed here. The save keeps a draft review note with the rows, the proposal, the summary and any
findings of a reader of the words. Nothing here accepts a clause, signs, sends or changes a contract.
"""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg
from ..seed_common import ar_date, ar_time, counted, riyals
from ..seed_legal import (ACCEPTABLE, ARBITRATION, BEYOND, CLOSING_SENTENCE, COURTS, DRAFTS_FIELD, ELSEWHERE, OPEN,
                          PURCHASE, STANDARD, STANDARD_NAME, band_text)
from ..seed_registry import counterparty_of, employee_of, entity_of, named
from .text_shared import as_held, clean_choice, joined, received_only

KEY = "legal"
ORDER = 2
TITLE = "العقود"
WHERE = "نظام العقود"
LINE = "معيار مراجعة العقود، والعقود الواردة للمراجعة، والنزاعات، ومذكرات مراجعة العقود المحفوظة كمسودات."
SAMPLE_READ = ("get_contract", {"contract_id": "GLC-3101"}, "id", "GLC-3101")

DRAFTS = {DRAFTS_FIELD: "contract_reviews"}
MISSING, NO_TEXT, DISAGREE = "بند إلزامي غير موجود", "لا يوجد نص", "اختلاف بين العقد والملحق"
UNHELD, OPEN_DISPUTE = "بند غير وارد في المعيار", "نزاع مفتوح"
MARKS = (STANDARD, ACCEPTABLE, BEYOND, MISSING, DISAGREE, NO_TEXT, UNHELD, OPEN_DISPUTE)
MARK = Literal[MARKS]  # type: ignore[valid-type]
PROPOSALS = ("رفع إلى مدير الإدارة القانونية: يوجد بند خارج المعيار أو نزاع مفتوح",
             "إحالة إلى أخصائي العقود: قيمة العقد لا تطابق ملحق الأسعار ويلزم التحقق منها",
             "إحالة إلى أخصائي العقود: ينقص العقد بند إلزامي أو فيه بند غير وارد في المعيار",
             "إحالة إلى أخصائي العقود: يمكن الرد ضمن الحدود المقبولة",
             "إحالة إلى أخصائي العقود: بنود العقد قياسية",
             "إحالة إلى أخصائي العقود: في نص العقد ملاحظات تستلزم التحقق")
PROPOSAL = Literal[PROPOSALS]  # type: ignore[valid-type]
FINDING_MARKS = ("للتحقق", "بلا ملاحظات", "توجيه داخل النص")
FINDING_MARK = Literal[FINDING_MARKS]  # type: ignore[valid-type]
NEITHER = "ولا يحدد النظام أيهما الصحيح."
CONTROL = "هذه نقطة رقابية، ولا تنسب خطأ إلى أحد."
MOST_IDS = 40
PREFIXES = {"GLC": "عقد", "GMP": "جهة متعاملة", "GLD": "نزاع", "GME": "موظف", "GMC": "شركة من المجموعة",
            "GCS": "بند من معيار مراجعة العقود"}

# How the figure of each topic is said (GCS-2 has two, the rate and its ceiling), how the mark that puts a clause beyond
# the standard is said, and how each choice of GCS-8 is said.
SAID = {
    "GCS-1": "مدة السداد {v} من استلام الفاتورة",
    "GCS-3": "الضمان البنكي لحسن التنفيذ {v} من قيمة العقد",
    "GCS-4": "الحد الأعلى لمسؤولية شركتنا {v} من قيمة العقد",
    "GCS-5": "مدة ضمان المنتج والأعمال {v}",
    "GCS-6": "مدة الإشعار لإنهاء العقد {v}",
    "GCS-7": "يبقى الالتزام بالسرية {v} بعد انتهاء العقد",
}
FLAG_SAID = {
    "prepay": "يشترط العقد دفع القيمة كاملة مقدمًا",
    "no_cap": "لا حد أعلى لغرامة التأخير",
    "unlimited": "لا حد أعلى لمسؤولية شركتنا",
    "no_exit": "لا يحق لشركتنا إنهاء العقد",
    "no_term": "لم تُحدد مدة للالتزام بالسرية",
}
CHOICE_SAID = {
    COURTS: "النص العربي معتمد، والاختصاص لمحاكم مدينة المقر الرئيس لشركتنا",
    ARBITRATION: "النص العربي معتمد، والتحكيم داخل المملكة",
    ELSEWHERE: "تُعتمد لغة أخرى أو يُعقد الاختصاص لجهة خارج المملكة",
}
OF_THE_BAND = {STANDARD: "القياسي", ACCEPTABLE: "المقبول"}


class ReviewRow(ForgivingModel):
    topic: str = Field(..., min_length=1, description=(
        "بند المعيار في هذا الصف، بالرقم والعنوان، مثل: GCS-1 قيمة العقد وشروط الدفع. وللبند غير الوارد في المعيار يُكتب رقمه "
        "وعنوانه في العقد، مثل: البند 5 حصرية التوريد. وللنزاع المفتوح يُكتب رقمه، مثل: GLD-501 نزاع مفتوح."))
    what_the_records_show: str = Field(..., min_length=1, description=(
        "ما تبينه السجلات في سطر واحد. تُكتب التواريخ والمبالغ والمدد كما وردت من النظام."))
    source: str = Field("-", description="المصدر: رقم العقد ورقم البند، مثل: GLC-3101 البند 1، أو رقم النزاع. وعند عدم وجوده تُكتب شرطة واحدة.")
    mark: MARK = Field(..., description="التصنيف. إحدى القيم الآتية: " + "، ".join(MARKS) + ".")
    wording: str = Field("", description=(
        "الصياغة القياسية من المعيار، ليستعين بها أخصائي العقود في رده على الطرف الآخر. وتبقى فارغة في الصف القياسي وفي الصف الذي "
        "لا صياغة له."))

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, MARKS)


class ReviewFinding(ForgivingModel):
    record: str = Field(..., min_length=1, description="رقم السجل الذي وردت فيه العبارة، مثل: GLC-3101.")
    quote: str = Field(..., min_length=1, description="العبارة منقولة من السجل كما وردت حرفيًا.")
    mark: FINDING_MARK = Field(..., description="علامة الملاحظة. إحدى القيم الآتية: " + "، ".join(FINDING_MARKS) + ".")
    finding: str = Field(..., min_length=1, description="ما تفيده العبارة بكلمات الوكيل القارئ.")
    topic: str = Field("", description=(
        "البند الذي تتعلق به العبارة: من GCS-1 إلى GCS-8، أو «بند غير وارد في المعيار»، أو «خارج البنود». ويبقى فارغًا مع «توجيه "
        "داخل النص»."))

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, FINDING_MARKS)


class Review(ForgivingModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description=(
        "صف لكل بند من بنود المعيار بالترتيب من GCS-1 إلى GCS-8، ثم صف لكل بند غير وارد في المعيار، ثم صف لكل نزاع مفتوح."))
    proposal: PROPOSAL = Field(..., description=(
        "أول ما ينطبق مما يأتي: " + "؛ ".join(PROPOSALS[:5]) + ". وإذا كانت البنود كلها قياسية أو مقبولة وفي النص ما يستلزم "
        "التحقق أو توجيه داخل النص: " + PROPOSALS[5] + ". تُكتب جملة الاقتراح وحدها دون كلمة «الاقتراح» قبلها."))
    summary: str = Field("", description="ملخص من بضعة أسطر لأخصائي العقود. ويجوز أن يبقى فارغًا.")
    findings: list[ReviewFinding] | None = Field(None, description=(
        "اختياري. ملاحظات الوكيل القارئ على النص. لكل ملاحظة السجل والعبارة المنقولة والعلامة (" + "، ".join(FINDING_MARKS)
        + ") والشرح والبند. وإذا لم تُرسل فلا تتضمن المسودة ملاحظات."))
    drafted_by: str = Field("agent", description="من أعد المسودة. نص حر.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_choice(value, PROPOSALS)


def _in(band: dict, v) -> bool:
    low, high = band.get("min"), band.get("max")
    if low is not None and (v <= low if band.get("above") else v < low):
        return False
    return high is None or (v < high if band.get("below") else v <= high)


def _edge(band: dict, v) -> str:
    """Where a figure stands on a limit of its band: الأدنى, الأعلى, or nothing."""
    if v == band.get("min") and not band.get("above"):
        return "الأدنى"
    return "الأعلى" if v == band.get("max") and not band.get("below") else ""


def _said(v, unit: str) -> str:
    return f"{v:g}%" if unit == "%" else counted(v, unit)


def _side(bands: dict, unit: str, v) -> tuple:
    """The standing of one figure and the words that say on which side of a limit it stands."""
    for standing in (STANDARD, ACCEPTABLE):
        band = bands[standing]
        if not _in(band, v):
            continue
        edge, of = _edge(band, v), OF_THE_BAND[standing]
        where = (f"وهذا يساوي الحد {edge} للنطاق {of} تمامًا" if edge else
                 f"وهذا ضمن النطاق {of} ({band_text(band, unit)})")
        return standing, f"{where}، فالتصنيف: {standing}."
    return BEYOND, (f"وهذا خارج النطاق القياسي ({band_text(bands[STANDARD], unit)}) والنطاق المقبول "
                    f"({band_text(bands[ACCEPTABLE], unit)})، فالتصنيف: {BEYOND}.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        f"نظام العقود في مجموعة غيمران (محاكاة). يضم «{STANDARD_NAME}» ببنوده الثمانية من GCS-1 إلى GCS-8 (النطاق القياسي "
        "والنطاق المقبول والصياغة القياسية لكل بند)، وعقود الشراء والبيع الواردة من الطرف الآخر للمراجعة (نص كل بند، وما "
        "سجلته الإدارة القانونية له من أرقام، وملحق الأسعار، وخطاب الإرسال)، والنزاعات بين المجموعة والجهات المتعاملة. وعند "
        "قراءة العقد للمراجعة يضيف النظام في added_by_the_company نتيجة قياس كل بند من بنود المعيار. وكل مذكرة مراجعة تُحفظ هي "
        "مسودة. ولا توجد في النظام عملية تقبل بندًا أو توقع عقدًا أو ترسل ردًا أو تغيّر نص العقد."))
    st = ctx.store

    def d() -> dict:
        return st.data

    cid_p = Path(..., description="رقم العقد، مثل GLC-3101.")

    def contract_or_404(contract_id: str) -> dict:
        key = contract_id.strip().upper()
        c = d().get("lg_contracts", {}).get(key)
        if c is None:
            raise not_found("عقد", key, "العقد", WHERE)
        return c

    def playbook() -> list:
        return list(d().get("lg_playbook", {}).values())

    def label(cl) -> str:
        return f"{cl['number']} ({cl['heading']})"

    def annex_sum(c) -> int:
        return sum(int(line["amount"]) for line in (c.get("annex") or {}).get("lines") or [])

    def why_required(c, p) -> str:
        """Why a topic that depends on the value is required in this contract, or nothing where it is not."""
        limit, value = p.get("required_from"), c["total_in_body"]
        if not limit or c["kind"] != PURCHASE or value < limit:
            return ""
        if value == limit:
            return (f"لأن قيمة عقد الشراء تساوي {riyals(limit)} تمامًا، وهو الحد الذي يصبح عنده الضمان إلزاميًا")
        return f"لأن قيمة عقد الشراء {riyals(value)} تبلغ {riyals(limit)} فأكثر"

    def measure_topic(c, p, cl) -> dict:
        cid = c["id"]
        base = {"topic": p["id"], "title": p["title"], "facts": {}}
        why = why_required(c, p)
        if cl is None:
            if p["required"] or why:
                return {**base, "standing": MISSING, "source": cid, "sentence": (
                    f"لا يوجد في العقد بند عن {p['title']}، وهو بند إلزامي في معيار مراجعة العقود" + (f"، {why}" if why else "") + ".")}
            return {**base, "standing": NO_TEXT, "source": cid,
                    "sentence": f"لا يوجد في العقد بند عن {p['title']}، وهو بند اختياري."}
        source, figures = f"{cid} {cl['number']}", cl.get("figures") or {}
        opening, facts = f"{label(cl)}: ", {}
        if p["id"] == "GCS-1":
            body, total = int(figures.get("amount", c["total_in_body"])), annex_sum(c)
            facts = {"body_amount": body, "annex_total": total, "difference": abs(body - total)}
            if body != total:
                return {**base, "standing": DISAGREE, "source": f"{source}، {cid} {c['annex']['title']}", "facts": facts,
                        "sentence": f"{opening}قيمة العقد في هذا البند {riyals(body)}، ومجموع ملحق الأسعار {riyals(total)}، "
                                    f"والفرق {riyals(abs(body - total))}. {NEITHER}"}
            opening += f"قيمة العقد {riyals(body)} شاملة ضريبة القيمة المضافة، وتطابق مجموع ملحق الأسعار. "
        if "choices" in p:
            value = figures.get(p["choice"])
            standing = p["choices"].get(value, BEYOND)
            return {**base, "standing": standing, "source": source, "facts": {p["choice"]: value},
                    "sentence": f"{opening}{CHOICE_SAID.get(value, value)}، فالتصنيف: {standing}."}
        if p["flag"] and figures.get(p["flag"]):
            return {**base, "standing": BEYOND, "source": source, "facts": {**facts, p["flag"]: True},
                    "sentence": f"{opening}{FLAG_SAID[p['flag']]}، فالتصنيف: {BEYOND}."}
        parts = []
        for f in p["figures"]:
            v = figures[f["figure"]]
            facts[f["figure"]] = v
            parts.append((f, v, *_side(p["bands"][f["figure"]][c["kind"]], f["unit"], v)))
        if len(parts) == 1:
            f, v, standing, side = parts[0]
            text = f"{SAID[p['id']].format(v=_said(v, f['unit']))}، {side}"
        else:
            standing = max((x[2] for x in parts), key=(STANDARD, ACCEPTABLE, BEYOND).index)
            rate, cap = parts[0][1], parts[1][1]
            text = f"غرامة التأخير {rate:g}% أسبوعيًا بحد أعلى {cap:g}% من قيمة العقد. " + " ".join(
                f"{f['name']} {_said(v, f['unit'])}، {side}" for f, v, _, side in parts)
            text += f" والتصنيف الأقل بينهما: {standing}."
        if why:
            text += f" وهذا البند إلزامي {why}."
        return {**base, "standing": standing, "source": source, "facts": facts, "sentence": opening + text}

    def whole(c: dict) -> dict:
        by_topic: dict = {}
        for cl in c.get("clauses") or []:
            if cl.get("topic"):
                by_topic.setdefault(cl["topic"], cl)
        measures = [measure_topic(c, p, by_topic.get(p["id"])) for p in playbook()]
        unheld = [{"clause": cl["number"], "heading": cl["heading"], "source": f"{c['id']} {cl['number']}",
                   "sentence": f"{label(cl)} لا يندرج تحت أي من البنود الثمانية في معيار مراجعة العقود."}
                  for cl in c.get("clauses") or [] if not cl.get("topic")]
        cp = counterparty_of(d(), c["counterparty_id"]) or {}
        other = f"{cp.get('name')} ({c['counterparty_id']})"
        disputes = [{"id": x["id"], "matter": x["matter"], "opened_on": x["opened_on"],
                     "sentence": f"{x['id']}: نزاع مفتوح بين المجموعة و{other} بشأن {x['matter']}، فُتح في "
                                 f"{ar_date(x['opened_on'])}، والمتابعة لدى {named(d(), x['handled_by'])}. {CONTROL}"}
                    for x in d().get("lg_disputes", {}).values()
                    if x["counterparty_id"] == c["counterparty_id"] and x["status"] == OPEN]
        may_disagree = [{"topic": m["topic"], "records": m["source"].split("، "),
                         "sentence": m["sentence"] + " ولم يقرأ النظام نص العقد ولا نص الملحق."}
                        for m in measures if m["standing"] == DISAGREE]
        wording = [{"topic": m["topic"], "title": m["title"], "wording": d()["lg_playbook"][m["topic"]]["wording"][c["kind"]]}
                   for m in measures if m["standing"] not in (STANDARD, NO_TEXT)]
        entity = entity_of(d(), c["entity_id"]) or {}
        return {**received_only(c, DRAFTS), "added_by_the_company": {
            "day_of_the_review": ar_date(st.settings.company_today.isoformat()),
            "counterparty": {"id": cp.get("id"), "name": cp.get("name"), "role": cp.get("role")},
            "entity": {"id": entity.get("id"), "name": entity.get("name")},
            "requested_by": named(d(), c["requested_by"]),
            "received_written_out": ar_time(c["received_at"]),
            "our_side": "الطرف الأول (المشتري)" if c["kind"] == PURCHASE else "الطرف الثاني (البائع)",
            "annex_total": annex_sum(c),
            "topic_measures": measures,
            "standing_by_topic": {m["topic"]: m["standing"] for m in measures},
            "topics_not_in_the_playbook": unheld,
            "open_disputes": disputes,
            "dispute_sentence": (" ".join(x["sentence"] for x in disputes) if disputes else
                                 f"لا يوجد في نظام العقود نزاع مفتوح مع {other}."),
            "records_that_may_disagree": may_disagree,
            "playbook_wording": wording,
        }}

    def record_as_held(ident: str) -> dict | None:
        prefix = ident.split("-")[0]
        if prefix == "GLC":
            c = d().get("lg_contracts", {}).get(ident)
            return as_held(c, DRAFTS) if c else None
        if prefix == "GLD":
            return d().get("lg_disputes", {}).get(ident)
        if prefix == "GCS":
            return d().get("lg_playbook", {}).get(ident)
        reader = {"GMP": counterparty_of, "GME": employee_of, "GMC": entity_of}.get(prefix)
        return reader(d(), ident) if reader else None

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/contract-playbook", "get_contract_playbook", "قراءة معيار مراجعة العقود من GCS-1 إلى GCS-8",
         f"تقرأ «{STANDARD_NAME}» الذي تُراجع العقود وفقه. لكل بند رقمه وعنوانه وهل هو إلزامي أو اختياري، ونصه، والأرقام التي "
         "تسجلها الإدارة القانونية له، والنطاق القياسي والنطاق المقبول في عقد الشراء وفي عقد البيع (ويدخل طرفا النطاق فيه ما لم "
         "يرد above أو below، وما لا يقع في أي من النطاقين خارج المعيار)، والصياغة القياسية لكل من النوعين. ولا تقيس هذه العملية "
         "أي عقد، فالقياس في قراءة العقد للمراجعة. للقراءة فقط، ولا تغيّر أي سجل.")
    def get_contract_playbook():
        items = playbook()
        return listing(items, title=STANDARD_NAME, closing_sentence=CLOSING_SENTENCE,
                       sentence=f"عدد بنود المعيار {len(items)}، من {items[0]['id']} إلى {items[-1]['id']}.")

    @reg(app, "get", "/contracts", "list_contracts", "قائمة العقود الواردة للمراجعة",
         "تعرض العقود الواردة كما وصلت. لكل عقد رقمه (GLC-) وعنوانه ونوعه (عقد شراء أو عقد بيع) وشركة المجموعة الموقعة والجهة "
         "المتعاملة ومن طلب المراجعة ووقت الورود والحالة وقيمة العقد في نصه وبنوده وملحق الأسعار وخطاب الإرسال. يمكن التصفية "
         "بالجهة المتعاملة وبنوع العقد وبالحالة. ولا تقيس هذه العملية البنود ولا تعرض المذكرات المحفوظة، ويذكر drafts_on_file "
         "عددها فقط. وإذا لم يوجد عقد مطابق عادت قائمة فارغة وجملة توضح ذلك. للقراءة فقط، ولا تغيّر أي سجل.")
    def list_contracts(
            counterparty_id: str | None = Query(None, description="رقم الجهة المتعاملة لعرض عقودها وحدها، مثل GMP-201."),
            kind: str | None = Query(None, description="نوع العقد لعرض عقود هذا النوع وحدها: عقد شراء أو عقد بيع."),
            status: str | None = Query(None, description="الحالة لعرض العقود التي هي عليها وحدها: بانتظار المراجعة.")):
        cp, k, s = (counterparty_id or "").strip().upper(), " ".join((kind or "").split()), " ".join((status or "").split())
        items = [received_only(c, DRAFTS) for c in d().get("lg_contracts", {}).values()
                 if (not cp or c["counterparty_id"] == cp) and (not k or c["kind"] == k) and (not s or c["status"] == s)]
        return listing(items, sentence=f"عدد العقود في القائمة {len(items)}." if items else "لا يوجد عقد مطابق.")

    @reg(app, "get", "/contracts/{contract_id}", "get_contract", "قراءة عقد كما ورد",
         "تقرأ عقدًا واحدًا كما ورد: الرقم والعنوان والنوع وشركة المجموعة الموقعة والجهة المتعاملة ومن طلب المراجعة ووقت الورود "
         "والحالة وقيمة العقد في نصه، وفي clauses رقم كل بند وعنوانه وبند المعيار المسجل له وأرقامه ونصه، وفي annex سطور ملحق "
         "الأسعار وملاحظته، وفي cover_letter تاريخ خطاب الإرسال ونصه. ولا تقيس هذه العملية البنود، فالقياس في قراءة العقد "
         "للمراجعة. ويذكر drafts_on_file عدد المذكرات المحفوظة فقط. وإذا كان الرقم غير مسجل عاد الرد 404 مع ذكر الرقم. للقراءة "
         "فقط، ولا تغيّر أي سجل.")
    def get_contract(contract_id: str = cid_p):
        return received_only(contract_or_404(contract_id), DRAFTS)

    @reg(app, "get", "/contracts/{contract_id}/review", "get_contract_review", "قراءة عقد للمراجعة مع قياس بنوده وفق المعيار",
         "تقرأ عقدًا واحدًا كاملًا كما ورد، وتقيس كل بند من بنود المعيار من الأرقام المسجلة له. ويضيف النظام في "
         "added_by_the_company: تاريخ المراجعة، والجهة المتعاملة، وشركة المجموعة، ومن طلب المراجعة، ووقت الورود، وصفة شركتنا في "
         "العقد (الطرف الأول أو الطرف الثاني)، ومجموع ملحق الأسعار، وtopic_measures (لكل بند من GCS-1 إلى GCS-8 تصنيفه وجملة "
         "توضحه ومصدره وأرقامه)، وtopics_not_in_the_playbook (بنود العقد التي لا تندرج تحت المعيار)، وopen_disputes (النزاعات "
         "المفتوحة مع الجهة، وتذكر dispute_sentence عدم وجودها)، وrecords_that_may_disagree (اختلاف قيمة العقد عن مجموع الملحق)، "
         "وplaybook_wording (الصياغة القياسية لكل بند ليس قياسيًا). وإذا وقع الرقم عند حد النطاق تمامًا ذكرت الجملة أي تصنيف "
         "يأخذ. ولا يقرأ النظام النص الذي كتبه الأشخاص، بل يعرضه كما ورد. ولا تقبل هذه القراءة بندًا ولا توقع عقدًا ولا ترسل "
         "شيئًا. وإذا كان الرقم غير مسجل عاد الرد 404 مع ذكر الرقم.")
    def get_contract_review(contract_id: str = cid_p):
        return whole(contract_or_404(contract_id))

    @reg(app, "get", "/disputes", "list_disputes", "قائمة النزاعات",
         "تعرض النزاعات بين المجموعة والجهات المتعاملة. لكل نزاع رقمه (GLD-) والجهة وموضوعه وحالته (مفتوح أو مغلق) وتاريخ فتحه "
         "وتاريخ إغلاقه ومن يتابعه ونص ما جرى. يمكن التصفية بالجهة، ويمكن عرض النزاعات المفتوحة وحدها. وإذا لم يوجد نزاع مطابق "
         "عادت قائمة فارغة وجملة توضح ذلك. للقراءة فقط، ولا تغيّر أي سجل.")
    def list_disputes(
            counterparty_id: str | None = Query(None, description="رقم الجهة المتعاملة لعرض نزاعاتها وحدها، مثل GMP-205."),
            open_only: bool = Query(False, description="لعرض النزاعات المفتوحة وحدها.")):
        cp = (counterparty_id or "").strip().upper()
        items = [x for x in d().get("lg_disputes", {}).values()
                 if (not cp or x["counterparty_id"] == cp) and (not open_only or x["status"] == OPEN)]
        return listing(items, sentence=f"عدد النزاعات في القائمة {len(items)}." if items else "لا يوجد نزاع مطابق.")

    @reg(app, "get", "/records/read", "read_legal_records", "قراءة سجلات العقود بأرقامها",
         f"تقرأ حتى {MOST_IDS} سجلًا دفعة واحدة بأرقامها كما هي محفوظة، دون قياس ودون المسودات المحفوظة. الأرقام المقبولة: العقود "
         "(GLC-)، والجهات المتعاملة (GMP-)، والنزاعات (GLD-)، والموظفون (GME-)، وشركات المجموعة (GMC-)، وبنود المعيار (GCS-). لكل "
         "سجل رقمه ونوعه ومحتواه. والرقم غير المسجل يُذكر في not_held، وتُقرأ بقية الأرقام كالمعتاد. للقراءة فقط، ولا تغيّر أي "
         "سجل.")
    def read_legal_records(ids: str = Query(..., min_length=1, description=(
            "الأرقام المطلوب قراءتها، تفصل بينها فاصلة أو مسافة، مثل: GLC-3101, GMP-201, GCS-2."))):
        asked = []
        for ident in ids.replace("،", " ").replace(",", " ").split():
            ident = ident.strip().upper().strip(".;؛")
            if ident and ident not in asked:
                asked.append(ident)
        if not asked or len(asked) > MOST_IDS:
            raise HTTPException(422, f"يُقبل من رقم واحد إلى {MOST_IDS} رقمًا، وعدد الأرقام في الطلب {len(asked)}. لم تجر قراءة أي "
                                     "سجل.")
        items, missing = [], []
        for ident in asked:
            r = record_as_held(ident)
            if r is None:
                missing.append(ident)
            else:
                items.append({"id": ident, "record": PREFIXES.get(ident.split("-")[0], ""), "held": r})
        sentence = f"عدد السجلات المقروءة {len(items)}." + (f" أرقام غير مسجلة: {joined(missing)}." if missing else "")
        return listing(items, not_held=missing, sentence=sentence)

    @reg(app, "get", "/contracts/{contract_id}/reviews", "list_contract_reviews", "قائمة مذكرات المراجعة المحفوظة لعقد",
         "تعرض مذكرات المراجعة المحفوظة لعقد واحد بترتيب حفظها. لكل نسخة رقمها ومن أعدها ووقت حفظها وصفوفها (البند، وما تبينه "
         "السجلات، والمصدر، والتصنيف، والصياغة القياسية) والاقتراح والملخص وملاحظات الوكيل القارئ إن أُرسلت. والمذكرة مسودة "
         "لأخصائي العقود وليست قرارًا. وإذا لم تُحفظ مذكرة عادت قائمة فارغة وجملة توضح ذلك. وإذا كان الرقم غير مسجل عاد الرد 404 "
         "مع ذكر الرقم. للقراءة فقط، ولا تغيّر أي سجل.")
    def list_contract_reviews(contract_id: str = cid_p):
        c = contract_or_404(contract_id)
        items = c.get(DRAFTS_FIELD, [])
        return listing(items, contract_id=c["id"], sentence=(
            f"عدد مذكرات المراجعة المحفوظة للعقد {c['id']}: {len(items)}." if items else
            f"لا توجد مذكرة مراجعة محفوظة للعقد {c['id']}."))

    @reg(app, "post", "/contracts/{contract_id}/reviews", "save_contract_review",
         "حفظ مذكرة مراجعة العقد لأخصائي العقود (مسودة)",
         "تحفظ مذكرة مراجعة لعقد واحد: صف لكل بند من بنود المعيار، ثم صف لكل بند غير وارد فيه، ثم صف لكل نزاع مفتوح. وفي كل صف "
         "البند وما تبينه السجلات والمصدر والتصنيف (" + "، ".join(MARKS) + ") والصياغة القياسية. ثم الاقتراح ("
         + "؛ ".join(PROPOSALS) + ")، وملخص اختياري، وملاحظات اختيارية للوكيل القارئ (السجل والعبارة المنقولة والعلامة: "
         + "، ".join(FINDING_MARKS) + "، والشرح والبند). تُحفظ المذكرة مسودةً مع من أعدها ووقت الحفظ ورقم النسخة، وتبقى النسخ "
         "السابقة. ولا يتغير شيء آخر: لا يُقبل بند ولا يُوقع عقد ولا يُرسل رد إلى الطرف الآخر، ويبقى العقد كما ورد. وإذا لم يكن "
         "التصنيف أو الاقتراح من القيم المذكورة، أو لم يُرسل أي صف، عاد الرد 422 ولم يُحفظ شيء. وإذا كان الرقم غير مسجل عاد الرد "
         "404 ولم يُحفظ شيء.")
    def save_contract_review(body: Review, contract_id: str = cid_p):
        c = contract_or_404(contract_id)
        payload = {"contract_id": c["id"], "rows": [x.model_dump() for x in body.rows], "proposal": body.proposal,
                   "summary": body.summary}
        if body.findings is not None:
            payload["findings"] = [x.model_dump() for x in body.findings]
        v = st.add_draft(c, DRAFTS_FIELD, payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "contract_id": c["id"], "draft": v,
                "message": f"حُفظت النسخة {v['version']} من مذكرة مراجعة العقد {c['id']} مسودةً. وبقي العقد كما ورد، ولم يُرسل شيء."}

    return app

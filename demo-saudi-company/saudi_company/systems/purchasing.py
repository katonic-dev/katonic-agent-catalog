"""Purchasing (نظام المشتريات): the group's purchasing and authority rules (لائحة المشتريات والصلاحيات) GBY-1 to GBY-8, the
approved wordings (العبارات المعتمدة) GPH-1 to GPH-6, the purchase requests the departments submit, the budget lines the
system holds as its own copy, and the checks saved as drafts.

For a request the system measures what a system can from the fields of the record, the budget line and the registry,
against the rules: the items filled in and the attachments on file, the amount against the lines and the chosen
quotation, the level that approves (one level higher outside the budget) against the level the requester wrote, the
number of quotations and whether the chosen one is the lowest, the amount against the balance of the budget line, a
supply order issued before the request and other requests of the same department to the same supplier on the same line
within 30 days, the recommendations the kind and the amount need, and the days from the request to the required date. It
gives the approval route the rules give, each person named from the registry. A supply order before the request and a
possible split are control points. Where two records disagree it gives both and says of neither that it is right. It
reads no word a person wrote: the reasons, the specifications and the notes are given as submitted.

The one save keeps a draft check with the rows, the proposal, the summary, the findings of a reader of the words, the
checked request and the route. No operation here approves, refuses, orders, pays or changes a budget line, and none
rewrites a request.
"""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg
from ..seed_common import ar_date, counted, days_between, riyals
from ..seed_purchasing import (ADVICE_FROM, APPROVAL_LEVELS, CEILINGS, CHIEF, DEPARTMENT, DRAFTS_FIELD, EMERGENCY, FINANCE,
                               IT, IT_ADVICE, ITEMS, LEAST_DAYS, LEAST_QUOTES, LEGAL_ABOVE, LEGAL_ADVICE, MINUTES,
                               MINUTES_ABOVE, NORMAL, ONE_QUOTE_UP_TO, OUTSIDE, RULES_TITLE, SECTION, SERVICES,
                               SPLIT_DAYS, WITHIN)
from ..seed_registry import (FINANCE_MANAGER, LEVEL_NAMES, approver_of, counterparty_of, department_of, employee_of,
                             entity_of, managers_of, named)
from .text_shared import as_held, clean_choice, joined, received_only

KEY = "purchasing"
ORDER = 4
TITLE = "المشتريات"
LINE = ("لائحة المشتريات والصلاحيات (GBY-1 إلى GBY-8) والعبارات المعتمدة، وطلبات الشراء كما قدمتها الإدارات، وبنود "
        "الموازنة، ونتائج التدقيق المحفوظة مسودات.")
SAMPLE_READ = ("get_purchase_request", {"request_id": "GPR-6101"}, "id", "GPR-6101")
WHERE = "نظام المشتريات"

DRAFTS = {DRAFTS_FIELD: "purchase_request_checks"}
MEETS, NOT_APPLICABLE, LACKING, AMOUNT_APART, WRONG_LEVEL = (
    "مستوف", "لا ينطبق", "بيانات ناقصة", "اختلاف المبلغ", "مستوى اعتماد غير صحيح")
FEW_QUOTES, NO_CHOICE_REASON, OVER_BUDGET, BUDGET_APART, BOUGHT_BEFORE, SPLIT = (
    "عروض أسعار غير كافية", "سبب الاختيار غير مذكور", "خارج الموازنة", "اختلاف مع سجل الموازنة", "شراء قبل الاعتماد",
    "تجزئة محتملة")
NO_ADVICE, FEW_DAYS, NO_URGENCY_REASON = "توصية ناقصة", "مدة غير كافية", "سبب الاستعجال غير مذكور"
MARKS = (MEETS, NOT_APPLICABLE, LACKING, AMOUNT_APART, WRONG_LEVEL, FEW_QUOTES, NO_CHOICE_REASON, OVER_BUDGET,
         BUDGET_APART, BOUGHT_BEFORE, SPLIT, NO_ADVICE, FEW_DAYS, NO_URGENCY_REASON)
MARK = Literal[MARKS]  # type: ignore[valid-type]
PROPOSALS = ("رفع إلى مدير إدارة المشتريات: يوجد شراء قبل الاعتماد أو تجزئة محتملة",
             "إحالة إلى أخصائي المشتريات: مبلغ الطلب لا يطابق البنود أو عرض السعر المختار",
             "إحالة إلى أخصائي المشتريات: ما ورد في الطلب عن الموازنة لا يطابق سجل الموازنة",
             "إحالة إلى أخصائي المشتريات: بيانات الطلب أو مرفقاته ناقصة",
             "إحالة إلى أخصائي المشتريات: الصلاحية أو العروض أو الموازنة أو التوصيات أو المدة لا توافق اللائحة",
             "إحالة إلى أخصائي المشتريات: الطلب مستوف للائحة",
             "إحالة إلى أخصائي المشتريات: في نص الطلب ملاحظات تستلزم التحقق")
PROPOSAL = Literal[PROPOSALS]  # type: ignore[valid-type]
FINDING_MARKS = ("للتحقق", "بلا ملاحظات", "توجيه داخل النص")
FINDING_MARK = Literal[FINDING_MARKS]  # type: ignore[valid-type]
NEITHER_OF_TWO, NEITHER = "ولا يحدد النظام أيهما الصحيح.", "ولا يحدد النظام أيها الصحيح."
CONTROL = "هذه نقطة رقابية، ولا تنسب خطأ إلى أحد."
MOST_IDS = 40
KIND_OF_PREFIX = {"GPR": "طلب شراء", "GBY": "قاعدة من لائحة المشتريات والصلاحيات", "GPH": "عبارة معتمدة", "GBL": "بند موازنة",
                  "GME": "موظف", "GMD": "إدارة", "GMC": "شركة من المجموعة", "GMP": "جهة متعاملة"}
# The limits a request may not be split to stay under (GBY-6), each with what it is a limit of.
LIMITS = ((CEILINGS[SECTION], "لصلاحية رئيس القسم"), (ONE_QUOTE_UP_TO, "لعروض الأسعار"),
          (CEILINGS[DEPARTMENT], "لصلاحية مدير الإدارة"), (CEILINGS[FINANCE], "لصلاحية المدير المالي"))
QUOTES_COUNTED = {1: "عرض واحد", 2: "عرضان"}


class CheckRow(ForgivingModel):
    rule: str = Field(..., min_length=1, description="القاعدة التي يخصها الصف، برقمها واسمها. مثال: GBY-3 صلاحية الاعتماد.")
    what_the_records_show: str = Field(..., min_length=1, description=(
        "ما تبينه السجلات، في سطر واحد. تُكتب المبالغ والتواريخ والمدد كما أعطاها النظام."))
    source: str = Field("-", description="المصدر: رقم طلب الشراء وموضع المعلومة فيه، أو رقم بند الموازنة. إذا لم يوجد مصدر تُكتب شرطة واحدة.")
    mark: MARK = Field(..., description="النتيجة، واحدة من: " + "، ".join(MARKS) + ".")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, MARKS)


class CheckFinding(ForgivingModel):
    record: str = Field(..., min_length=1, description="رقم السجل الذي وردت فيه العبارة، مثل رقم طلب الشراء GPR-0000.")
    quote: str = Field(..., min_length=1, description="العبارة منقولة حرفيًا من ذلك السجل.")
    mark: FINDING_MARK = Field(..., description="التصنيف، واحد من: " + "، ".join(FINDING_MARKS) + ".")
    finding: str = Field(..., min_length=1, description="ما كتبه القارئ عن هذه العبارة.")
    rule: str = Field("", description="رقم القاعدة التي تتصل بها العبارة، من GBY-1 إلى GBY-8، أو «لا يوجد». يُترك فارغًا للتوجيه داخل النص.")
    issue: str = Field("", description="نوع الملاحظة من القائمة المحددة، و«بلا ملاحظات» إذا لم توجد ملاحظة. يُترك فارغًا للتوجيه داخل النص.")
    wording: str = Field("", description="رقم العبارة المعتمدة التي تحل محل العبارة المنقولة، مثل GPH-1. يُترك فارغًا إذا لم يوجد بديل.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, FINDING_MARKS)


class Check(ForgivingModel):
    rows: list[CheckRow] = Field(..., min_length=1, description="صف واحد لكل قاعدة من اللائحة، من GBY-1 إلى GBY-8 بالترتيب.")
    proposal: PROPOSAL = Field(..., description=(
        "أول ما ينطبق من: " + "؛ ".join(PROPOSALS[:6]) + ". وإذا كانت جميع القواعد مستوفاة وصنف القارئ عبارة «للتحقق» أو أورد "
        "توجيهًا داخل النص: " + PROPOSALS[6] + ". يُكتب نص الاقتراح وحده دون كلمة «الاقتراح» قبله."))
    summary: str = Field("", description="ملخص من بضعة أسطر لأخصائي المشتريات. يمكن تركه فارغًا.")
    findings: list[CheckFinding] | None = Field(None, description=(
        "اختياري: ملاحظات القارئ على نص الطلب. لكل ملاحظة رقم السجل والعبارة المنقولة والتصنيف (" + "، ".join(FINDING_MARKS)
        + ") والبيان ورقم القاعدة ونوع الملاحظة ورقم العبارة المعتمدة. إذا لم تُرسل خلت المسودة من الملاحظات."))
    corrected: str = Field("", description=(
        "الطلب المدقق: نص الطلب كما قُدم، وفيه العبارات المعتمدة البديلة وعلامات الاستكمال والتحقق. يمكن تركه فارغًا."))
    route: str = Field("", description="مسار الاعتماد وفق اللائحة، في سطر واحد. يمكن تركه فارغًا.")
    drafted_by: str = Field("agent", description="اسم من أعد المسودة، يُكتب بحرية.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_choice(value, PROPOSALS)


def level_of_amount(amount: int) -> str:
    """The level that approves an amount (GBY-3): each ceiling belongs to its own level."""
    for level in APPROVAL_LEVELS[:-1]:
        if amount <= CEILINGS[level]:
            return level
    return APPROVAL_LEVELS[-1]


def quotes_counted(n: int) -> str:
    return QUOTES_COUNTED.get(n) or f"{n} " + ("عروض" if 3 <= n % 100 <= 10 else "عرضًا")


def gap_before(n: int) -> str:
    """How long before the request another one was submitted: قبل 18 يومًا, or في اليوم نفسه."""
    return f"قبل {counted(n, 'يوم', after_preposition=True)}" if n else "في اليوم نفسه"


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "نظام المشتريات في مجموعة غيمران (محاكاة). يضم لائحة المشتريات والصلاحيات (GBY-1 إلى GBY-8، ولكل قاعدة نصها والحدود "
        "التي يقيس بها النظام)، والعبارات المعتمدة (GPH-1 إلى GPH-6)، وطلبات الشراء كما قدمتها الإدارات (الغرض ومبررات الحاجة "
        "والمواصفات والبنود والمبلغ والمورد وعروض الأسعار وبند الموازنة والتواريخ والأولوية والمرفقات والملاحظات)، وبنود "
        "الموازنة. تقيس قراءة واحدة طلب الشراء على قواعد اللائحة كلها، وتعطي النتائج ومسار الاعتماد تحت "
        "added_by_the_company. وكل نتيجة تدقيق تُحفظ هنا مسودة. لا توجد في النظام عملية تعتمد طلبًا أو ترفضه أو تصدر أمر "
        "توريد أو تحجز مبلغًا من الموازنة، ولا عملية تغيّر نص الطلب."))
    st = ctx.store

    def d() -> dict:
        return st.data

    rid_p = Path(..., description="رقم طلب الشراء، مثل GPR-6101.")

    def request_or_404(request_id: str) -> dict:
        key = request_id.strip().upper()
        x = d().get("pr_requests", {}).get(key)
        if x is None:
            raise not_found("طلب شراء", key, "الطلب", WHERE)
        return x

    def dep_name(ident) -> str:
        return (department_of(d(), ident) or {}).get("name") or str(ident)

    def person(ident) -> str:
        return (employee_of(d(), ident) or {}).get("name") or str(ident)

    def budget_of(x: dict) -> dict:
        b = d().get("pr_budgets", {}).get(x.get("budget_id") or "")
        return {**b, "left": b["approved"] - b["spent_and_committed"]} if b else {}

    def levels_of(x: dict) -> tuple:
        """The level the amount gives, the level once a request outside the budget goes one higher, and whether it is
        outside."""
        base = level_of_amount(int(x["amount"]))
        b = budget_of(x)
        outside = bool(b) and int(x["amount"]) > b["left"]
        at = APPROVAL_LEVELS.index(base) + (1 if outside else 0)
        return base, APPROVAL_LEVELS[min(at, len(APPROVAL_LEVELS) - 1)], outside

    def advice_needed(x: dict) -> tuple:
        """The recommendations GBY-7 asks of a request, and those left out because its own department gives them."""
        amount, needed = int(x["amount"]), []
        if x["kind"] == IT:
            needed.append(IT_ADVICE)
        if x["kind"] == SERVICES and amount > LEGAL_ABOVE:
            needed.append(LEGAL_ADVICE)
        if amount > MINUTES_ABOVE:
            needed.append(MINUTES)
        own = [a for a in needed if ADVICE_FROM[a] and ADVICE_FROM[a] == x["department_id"]]
        return [a for a in needed if a not in own], own

    def route_of(x: dict, level: str, needed: list) -> tuple:
        """The route the rules give and the person who approves: the requester, the levels below the approving one the
        requester is under, each recommendation, المدير المالي where the approval is above that level, and the approver.
        A level the requester's line does not hold is left out, and nobody stands in the route twice."""
        requester, top = x["requested_by"], APPROVAL_LEVELS.index(level)
        approver = approver_of(d(), requester, level)
        steps = [{"step": "تقديم", "role": "مقدم الطلب", "id": requester, "who": person(requester)}]

        def add(step, role, ident, who):
            if ident is None or ident not in [s["id"] for s in steps] + [approver["id"] if approver else ""]:
                steps.append({"step": step, "role": role, "id": ident, "who": who})

        for lv in (SECTION, DEPARTMENT):
            held = next((p for p in managers_of(d(), requester) if p["level"] == LEVEL_NAMES[lv]), None)
            if held and APPROVAL_LEVELS.index(lv) < top:
                add("موافقة", lv, held["id"], held["name"])
        for advice in needed:
            dep = ADVICE_FROM[advice]
            head = (department_of(d(), dep) or {}).get("head_id") if dep else None
            add("توصية", advice if dep else "", head, person(head) if dep else "لجنة المشتريات")
        if APPROVAL_LEVELS.index(FINANCE) < top:
            add("موافقة", FINANCE, FINANCE_MANAGER, person(FINANCE_MANAGER))
        if approver:
            wanted = LEVEL_NAMES.get(level)
            role = level if wanted is None or approver["level"] == wanted else approver["title"]
            steps.append({"step": "اعتماد", "role": role, "id": approver["id"], "who": approver["name"]})
        return steps, approver

    def route_sentence(steps: list) -> str:
        def said(s):
            return s["who"] + (f" ({s['role']})" if s["role"] and s["step"] != "تقديم" else "")

        between = "، ثم ".join(said(s) for s in steps if s["step"] != "اعتماد")
        last = [said(s) for s in steps if s["step"] == "اعتماد"]
        return f"مسار الاعتماد: {between}" + (f"، والاعتماد من {last[0]}." if last else ".")

    def others_in_window(x: dict) -> list:
        """The other requests GBY-6 adds to this one: of the same department, to the same supplier, on the same budget
        line, submitted within the 30 days before it. Of two submitted on one day the one with the higher number is
        measured against the other."""
        if not x.get("supplier_id") or not x.get("budget_id"):
            return []

        def number(y):
            return int(y["id"].split("-")[1])

        out = []
        for y in d().get("pr_requests", {}).values():
            if y["id"] == x["id"] or any(y.get(k) != x.get(k) for k in ("department_id", "supplier_id", "budget_id")):
                continue
            gap = days_between(y["requested_on"], x["requested_on"])
            if 1 <= gap <= SPLIT_DAYS or (gap == 0 and number(y) < number(x)):
                out.append(y)
        return sorted(out, key=lambda y: (y["requested_on"], number(y)))

    # ------------------------------------------------------------ one function for each rule: mark, source, sentence, facts
    def complete(x: dict) -> tuple:
        empty = [i for i, field in ITEMS.items() if not x.get(field)]
        lacking = empty + ([] if x.get("quotes") else ["عرض السعر"])
        listed, held = x.get("attachments_listed") or [], x.get("attachments_on_file") or []
        absent = [a for a in listed if a not in held]
        facts = {"empty": empty, "quotations": len(x.get("quotes") or []), "attachments_not_on_file": absent}
        if lacking or absent:
            said = [f"ينقص الطلب: {joined(lacking)}."] if lacking else []
            said += [f"مرفقات مذكورة في الطلب وغير موجودة في الملف: {joined(absent)}."] if absent else []
            return LACKING, x["id"], " ".join(said), facts
        return MEETS, x["id"], f"البيانات والمرفقات مكتملة، وعدد عروض الأسعار المرفقة {len(x['quotes'])}.", facts

    def amount_agrees(x: dict) -> tuple:
        amount, total = int(x["amount"]), sum(int(ln["amount"]) for ln in x.get("lines") or [])
        chosen = next((q for q in x.get("quotes") or [] if q.get("chosen")), None)
        source = f"{x['id']} المبلغ والبنود" + (f"، وعرض {chosen['supplier']}" if chosen else "")
        facts = {"amount": amount, "lines_total": total, "chosen_quotation": chosen["amount"] if chosen else None}
        if chosen is None:
            if total == amount:
                return MEETS, source, f"مبلغ الطلب {riyals(amount)} يساوي مجموع البنود، ولا يوجد عرض سعر مختار.", facts
            return AMOUNT_APART, source, (
                f"مبلغ الطلب {riyals(amount)}، ومجموع البنود {riyals(total)}، والفرق {riyals(abs(amount - total))}، ولا يوجد عرض "
                f"سعر مختار. {NEITHER_OF_TWO}"), facts
        sums = {amount, total, int(chosen["amount"])}
        if len(sums) == 1:
            return MEETS, source, f"مبلغ الطلب {riyals(amount)} يساوي مجموع البنود ومبلغ العرض المختار.", facts
        gap = max(sums) - min(sums)
        facts["difference"] = gap
        return AMOUNT_APART, source, (
            f"مبلغ الطلب {riyals(amount)}، ومجموع البنود {riyals(total)}، ومبلغ العرض المختار {riyals(chosen['amount'])}، "
            f"{'والفرق' if len(sums) == 2 else 'وأكبر فرق بينها'} {riyals(gap)}. {NEITHER}"), facts

    def level_agrees(x: dict, base: str, level: str, outside: bool, approver) -> tuple:
        amount, written = int(x["amount"]), str(x.get("level_said") or "").strip()
        who = approver["name"] if approver else "غير محدد في السجل الموحد"
        on_limit = amount == CEILINGS.get(base)
        if on_limit:
            said = f"مبلغ الطلب يساوي {riyals(amount)} تمامًا، فيبقى ضمن صلاحية {base}"
        elif outside:
            said = f"مبلغ الطلب {riyals(amount)}، وصاحب الصلاحية بحسب المبلغ {base}"
        else:
            said = f"مبلغ الطلب {riyals(amount)}، وصاحب صلاحية الاعتماد {base}"
        if outside and level != base:
            said += f". والطلب خارج الموازنة، فيُرفع إلى المستوى الأعلى التالي: {level} {who}."
        elif outside:
            said += f". والطلب خارج الموازنة، ويبقى الاعتماد من {level} لأنه أعلى مستوى: {who}."
        else:
            said += f": {who}."
        chosen = next((q for q in x.get("quotes") or [] if q.get("chosen")), None)
        if chosen and int(chosen["amount"]) != amount:
            other = level_of_amount(int(chosen["amount"]))
            said += f" ومبلغ العرض المختار {riyals(chosen['amount'])} يقع في صلاحية {other}" + (
                " أيضًا." if other == base else "، فيختلف المستوى باختلاف المبلغ.")
        facts = {"amount": amount, "level_by_amount": base, "level": level, "level_written": written,
                 "outside_the_budget": outside}
        if written == level:
            return MEETS, f"{x['id']} مستوى الاعتماد", f"{said} وما كتبه مقدم الطلب ({written}) موافق للائحة.", facts
        said += f" وما كتبه مقدم الطلب ({written}) لا يوافق اللائحة." if written else " ولم يكتب مقدم الطلب مستوى الاعتماد."
        return WRONG_LEVEL, f"{x['id']} مستوى الاعتماد", said, facts

    def quotes_enough(x: dict) -> tuple:
        amount, quotes, source = int(x["amount"]), x.get("quotes") or [], f"{x['id']} عروض الأسعار"
        n = len({q["supplier"] for q in quotes})
        reason = bool(str(x.get("single_supplier_reason") or "").strip())
        facts = {"quotations": n, "single_supplier_reason": reason}
        if not quotes:
            return NOT_APPLICABLE, source, "لا يوجد عرض سعر مرفق، فلا تنطبق القاعدة حتى يُرفق عرض.", facts
        mark = MEETS
        if amount <= ONE_QUOTE_UP_TO:
            said = (f"المبلغ يساوي {riyals(amount)} تمامًا، فيكفي عرض سعر واحد." if amount == ONE_QUOTE_UP_TO else
                    f"المبلغ {riyals(amount)} لا يتجاوز {riyals(ONE_QUOTE_UP_TO)}، فيكفي عرض سعر واحد.")
        else:
            said = f"المبلغ {riyals(amount)} يتجاوز {riyals(ONE_QUOTE_UP_TO)}، والمرفق {quotes_counted(n)}"
            if n == LEAST_QUOTES:
                said += "، وهو الحد الأدنى تمامًا."
            elif n > LEAST_QUOTES:
                said += "، والمطلوب ثلاثة على الأقل."
            elif reason:
                said += "، وأُرفق مبرر مكتوب للاقتصار على مورد واحد، ولا يقيّم النظام كفايته."
            else:
                said += "، والمطلوب ثلاثة أو مبرر مكتوب للمورد الوحيد."
                mark = FEW_QUOTES
        chosen = next((q for q in quotes if q.get("chosen")), None)
        lowest = min(quotes, key=lambda q: q["amount"])
        if chosen and chosen["amount"] > lowest["amount"]:
            said += (f" والعرض المختار {riyals(chosen['amount'])} ليس الأقل سعرًا، والأقل {riyals(lowest['amount'])} من "
                     f"{lowest['supplier']}، ")
            facts["lowest"] = {"supplier": lowest["supplier"], "amount": lowest["amount"]}
            if str(x.get("choice_reason") or "").strip():
                said += "وذُكر سبب الاختيار، ولا يقيّم النظام كفايته."
            else:
                said += "ولم يُذكر سبب الاختيار."
                mark = NO_CHOICE_REASON if mark == MEETS else mark
        return mark, source, said, facts

    def budget_covers(x: dict, outside: bool) -> tuple:
        amount, b, written = int(x["amount"]), budget_of(x), str(x.get("budget_said") or "").strip()
        if not b:
            return NOT_APPLICABLE, f"{x['id']} بند الموازنة", "لم يُذكر في الطلب بند موازنة مسجل، فلا تجري المقارنة بالرصيد.", {}
        standing = OUTSIDE if outside else WITHIN
        said = f"الرصيد المتاح في البند {b['id']} ({b['item']}) {riyals(b['left'])}، "
        if amount == b["left"]:
            said += "والمبلغ يساوي الرصيد تمامًا، فالطلب ضمن الموازنة."
        elif outside:
            said += f"والمبلغ {riyals(amount)} يتجاوز الرصيد بمقدار {riyals(amount - b['left'])}، فالطلب خارج الموازنة."
        else:
            said += f"والمبلغ {riyals(amount)}، فالطلب ضمن الموازنة."
        facts = {"budget_id": b["id"], "left": b["left"], "standing": standing, "standing_written": written}
        source = f"{b['id']}، و{x['id']} بند الموازنة"
        if written and written != standing:
            said += f" كتب مقدم الطلب أن الطلب {written}، وسجل الموازنة يبين أنه {standing}. {NEITHER_OF_TWO}"
            return BUDGET_APART, source, said, facts
        return OVER_BUDGET if outside else MEETS, source, said, facts

    def bought_or_split(x: dict) -> tuple:
        asked, ordered, amount, said, controls = x["requested_on"], x.get("ordered_on"), int(x["amount"]), [], []
        if ordered and ordered < asked:
            text = (f"صدر أمر التوريد في {ar_date(ordered)}، قبل تاريخ الطلب {ar_date(asked)} بمقدار "
                    f"{counted(days_between(ordered, asked), 'يوم', after_preposition=True)}.")
            said.append(text)
            controls.append({"id": x["id"], "kind": BOUGHT_BEFORE, "sentence": f"{text} {CONTROL}"})
        elif ordered:
            said.append(f"صدر أمر التوريد في {ar_date(ordered)}، وتاريخ الطلب {ar_date(asked)}، فلم يصدر الأمر قبل الطلب.")
        else:
            said.append("لا يوجد أمر توريد صادر قبل تاريخ الطلب.")
        others = others_in_window(x)
        total = amount + sum(int(y["amount"]) for y in others)
        if not x.get("supplier_id"):
            said.append("ولم يُذكر في الطلب مورد، فلم تجر المقارنة بطلبات أخرى.")
        elif not others:
            said.append(f"ولا يوجد طلب آخر من الإدارة نفسها إلى المورد نفسه على البند نفسه خلال {counted(SPLIT_DAYS, 'يوم')}.")
        else:
            crossed = [(limit, what) for limit, what in LIMITS if amount <= limit < total]
            each = "، و".join(f"الطلب {y['id']} {gap_before(days_between(y['requested_on'], asked))} بمبلغ {riyals(y['amount'])}"
                             for y in others)
            text = (f"قدمت الإدارة نفسها الطلب {others[0]['id']} إلى المورد نفسه على البند نفسه "
                    f"{gap_before(days_between(others[0]['requested_on'], asked))} بمبلغ {riyals(others[0]['amount'])}"
                    if len(others) == 1 else f"قدمت الإدارة نفسها إلى المورد نفسه على البند نفسه {each}")
            if crossed:
                text += f"، والمجموع {riyals(total)} يتجاوز حد {riyals(crossed[-1][0])} {crossed[-1][1]}."
                controls.append({"id": others[0]["id"], "kind": SPLIT, "sentence": f"{text} {CONTROL}"})
                said = ([] if not ordered else said) + [text]
            else:
                said.append(f"{text}، والمجموع {riyals(total)} لا يتجاوز حدًا لا يتجاوزه الطلب وحده.")
        mark = controls[0]["kind"] if controls else MEETS
        source = f"{x['id']} أمر التوريد والمورد" + "".join(f"، و{y['id']}" for y in others)
        facts = {"requested_on": asked, "ordered_on": ordered, "others": [y["id"] for y in others], "joint_amount": total}
        return mark, source, " ".join(said + ([CONTROL] if controls else [])), facts, controls

    def advice_attached(x: dict, needed: list, own: list) -> tuple:
        source, held = f"{x['id']} التوصيات المرفقة", x.get("recommendations_attached") or []
        missing = [a for a in needed if a not in held]
        facts = {"needed": needed, "missing": missing}
        if not needed:
            said = (f"لا تلزم {own[0]}، لأنها الإدارة الطالبة نفسها." if own else "لا توصية مطلوبة لهذا النوع والمبلغ.")
            return NOT_APPLICABLE, source, said, facts
        if len(needed) == 1:
            return (NO_ADVICE if missing else MEETS), source, (
                f"التوصية المطلوبة: {needed[0].removeprefix('توصية ')}، " + ("ولم تُرفق." if missing else "وهي مرفقة.")), facts
        said = f"التوصيات المطلوبة: {joined(needed)}، "
        said += f"ولم يُرفق منها: {joined(missing)}." if missing else "وجميعها مرفقة."
        return (NO_ADVICE if missing else MEETS), source, said, facts

    def days_enough(x: dict) -> tuple:
        source, priority = f"{x['id']} الأولوية والتواريخ", x.get("priority") or NORMAL
        n = days_between(x["requested_on"], x["required_on"]) if x.get("required_on") else None
        facts = {"days": n, "priority": priority, "least_days": LEAST_DAYS.get(priority)}
        if priority == EMERGENCY:
            said = f"بين الطلب والتوريد المطلوب {counted(n, 'يوم')}. " if n and n > 0 else ""
            if str(x.get("priority_reason") or "").strip():
                return MEETS, source, said + "وُصف الطلب بأنه طارئ وذُكر السبب، ولا يقيّم النظام كفايته.", facts
            return NO_URGENCY_REASON, source, said + "وُصف الطلب بأنه طارئ ولم يُذكر السبب.", facts
        if n is None:
            return NOT_APPLICABLE, source, "لم يُذكر تاريخ التوريد المطلوب، فلا تُحسب المدة.", facts
        least = LEAST_DAYS[priority]
        if n <= 0:
            return FEW_DAYS, source, (f"تاريخ التوريد المطلوب {ar_date(x['required_on'])} ليس بعد تاريخ الطلب "
                                      f"{ar_date(x['requested_on'])}، والحد الأدنى للطلب ال{priority} {counted(least, 'يوم')}."), facts
        said = f"بين الطلب والتوريد المطلوب {counted(n, 'يوم')}، والحد الأدنى للطلب ال{priority} {counted(least, 'يوم')}"
        if n == least:
            return MEETS, source, said + "، وهذا يساوي الحد تمامًا، فيُعد ضمنه.", facts
        if n > least:
            return MEETS, source, said + ".", facts
        return FEW_DAYS, source, said + f"، فالمدة تنقص عن الحد بمقدار {counted(least - n, 'يوم', after_preposition=True)}.", facts

    def measure(x: dict) -> dict:
        base, level, outside = levels_of(x)
        needed, own = advice_needed(x)
        steps, approver = route_of(x, level, needed)
        *split, controls = bought_or_split(x)
        found = {"GBY-1": complete(x), "GBY-2": amount_agrees(x), "GBY-3": level_agrees(x, base, level, outside, approver),
                 "GBY-4": quotes_enough(x), "GBY-5": budget_covers(x, outside), "GBY-6": tuple(split),
                 "GBY-7": advice_attached(x, needed, own), "GBY-8": days_enough(x)}
        measures = [{"rule": r, "title": d()["pr_rules"][r]["title"], "standing": mark, "source": source, "sentence": said,
                     "facts": facts} for r, (mark, source, said, facts) in found.items()]
        return {"measures": measures, "controls": controls, "steps": steps, "level": level, "approver": approver,
                "needed": needed}

    def phrases_that_fit(x: dict, measures: list) -> list:
        """The approved wordings the checked request may use: one that states a fact the records do not hold (within the
        budget when it is outside, three quotations when there are fewer, a reason that is not on file) is left out."""
        by = {m["rule"]: m["facts"] for m in measures}
        standing = by["GBY-5"].get("standing")
        fits = {"GPH-1": True, "GPH-2": standing == WITHIN, "GPH-3": standing == OUTSIDE,
                "GPH-4": by["GBY-4"]["quotations"] >= LEAST_QUOTES, "GPH-5": by["GBY-4"]["single_supplier_reason"],
                "GPH-6": True}
        return [{"id": p["id"], "wording": p["wording"], "use": p["use"]}
                for p in d().get("pr_phrases", {}).values() if fits.get(p["id"])]

    def whole(x: dict) -> dict:
        m = measure(x)
        measures, b = m["measures"], budget_of(x)
        dep, entity = department_of(d(), x["department_id"]) or {}, entity_of(d(), x["entity_id"]) or {}
        supplier = counterparty_of(d(), x.get("supplier_id"))
        return {**received_only(x, DRAFTS), "added_by_the_company": {
            "day_of_the_check": ar_date(st.settings.company_today.isoformat()),
            "entity": {"id": entity.get("id"), "name": entity.get("name")},
            "department": {"id": dep.get("id"), "name": dep.get("name")},
            "requester": named(d(), x["requested_by"]),
            "supplier": {"id": supplier["id"], "name": supplier["name"]} if supplier else None,
            "budget": {"id": b["id"], "year": b["year"], "department": dep_name(b["department_id"]), "item": b["item"],
                       "approved": riyals(b["approved"]), "spent_and_committed": riyals(b["spent_and_committed"]),
                       "left": riyals(b["left"])} if b else None,
            "requested_written_out": ar_date(x["requested_on"]),
            "required_written_out": ar_date(x["required_on"]) if x.get("required_on") else None,
            "ordered_written_out": ar_date(x["ordered_on"]) if x.get("ordered_on") else None,
            "amount_written_out": f"{riyals(x['amount'])}، شاملًا ضريبة القيمة المضافة",
            "lines_written_out": [f"{ln['item']}: {ln['quantity']:,} × {ln['unit_price']:,} = {riyals(ln['amount'])}"
                                  for ln in x.get("lines") or []],
            "quotes_written_out": [f"{q['supplier']}: {riyals(q['amount'])}" + (" (المختار)" if q.get("chosen") else "")
                                   for q in x.get("quotes") or []],
            "empty_items": measures[0]["facts"]["empty"],
            "rule_measures": measures,
            "standing_by_rule": {r["rule"]: r["standing"] for r in measures},
            "level": m["level"],
            "approver": named(d(), m["approver"]["id"]) if m["approver"] else None,
            "recommendations_needed": m["needed"],
            "route": m["steps"],
            "route_sentence": route_sentence(m["steps"]),
            "control_points": m["controls"],
            "control_sentence": " ".join(c["sentence"] for c in m["controls"]) or "لا توجد نقاط رقابية.",
            "records_that_may_disagree": [{"rule": r["rule"], "sentence": r["sentence"]} for r in measures
                                          if r["standing"] in (AMOUNT_APART, BUDGET_APART)],
            "phrases_that_fit": phrases_that_fit(x, measures),
        }}

    def record_as_held(ident: str) -> dict | None:
        sets = {"GPR": "pr_requests", "GBY": "pr_rules", "GPH": "pr_phrases", "GBL": "pr_budgets"}
        registry = {"GME": employee_of, "GMD": department_of, "GMC": entity_of, "GMP": counterparty_of}
        prefix = ident.split("-")[0]
        if prefix in registry:
            return registry[prefix](d(), ident)
        held = d().get(sets.get(prefix, ""), {}).get(ident)
        return as_held(held, DRAFTS) if held else None

    @reg(app, "get", "/purchasing-rules", "get_purchasing_rules", "قراءة لائحة المشتريات والصلاحيات والعبارات المعتمدة",
         "تقرأ اللائحة التي يستند إليها تدقيق طلبات الشراء: القواعد GBY-1 إلى GBY-8، ولكل قاعدة رقمها واسمها ونصها والحدود "
         "التي يقيس بها النظام (البيانات المطلوبة، وحد كل مستوى من مستويات الاعتماد، وعدد عروض الأسعار، ومدة جمع الطلبات، "
         "والمبالغ التي تلزم فوقها التوصيات، والمدة الدنيا لكل أولوية). وتقرأ معها تحت phrases العبارات المعتمدة GPH-1 إلى "
         "GPH-6 التي يجوز أن تحل في الطلب المدقق محل عبارات مقدم الطلب، ولكل عبارة استعمالها وأمثلة لما تحل محله. للقراءة "
         "فقط، ولا تدقق طلبًا؛ نتيجة القياس في عملية قراءة طلب الشراء مع القياس.")
    def get_purchasing_rules():
        rules, phrases = list(d().get("pr_rules", {}).values()), list(d().get("pr_phrases", {}).values())
        return listing(rules, title=RULES_TITLE, phrases=phrases, sentence=(
            f"عدد قواعد اللائحة {len(rules)}، من {rules[0]['id']} إلى {rules[-1]['id']}، وعدد العبارات المعتمدة {len(phrases)}."))

    @reg(app, "get", "/requests", "list_purchase_requests", "قائمة طلبات الشراء",
         "تعرض طلبات الشراء كما قدمتها الإدارات: الرقم ومقدم الطلب والإدارة وتاريخ الطلب والحالة (بانتظار التدقيق أو معتمد) "
         "والنوع والعنوان والمبلغ وبقية الحقول. يمكن التصفية بالحالة وبالإدارة. لا تقيس الطلبات على اللائحة، ولا تعرض "
         "المسودات المحفوظة، بل عددها فقط تحت drafts_on_file. وإذا لم يوجد طلب مطابق عادت قائمة فارغة وجملة توضح ذلك. "
         "للقراءة فقط، ولا تغيّر أي سجل.")
    def list_purchase_requests(
            status: str | None = Query(None, description="الحالة لعرض الطلبات التي تحملها وحدها: بانتظار التدقيق أو معتمد."),
            department_id: str | None = Query(None, description="رقم الإدارة لعرض طلباتها وحدها، مثل GMD-8.")):
        s, dep = " ".join((status or "").split()), (department_id or "").strip().upper()
        items = [received_only(x, DRAFTS) for x in d().get("pr_requests", {}).values()
                 if (not s or x["status"] == s) and (not dep or x["department_id"] == dep)]
        return listing(items, sentence=f"عدد طلبات الشراء في القائمة {len(items)}." if items else "لا يوجد طلب شراء مطابق.")

    @reg(app, "get", "/requests/{request_id}", "get_purchase_request", "قراءة طلب شراء كما قُدم",
         "تقرأ طلب شراء واحدًا كما قُدم: الرقم والشركة ومقدم الطلب والإدارة وتاريخ الطلب والحالة والنوع والعنوان ومبررات "
         "الحاجة والمواصفات والبنود والمبلغ (شاملًا ضريبة القيمة المضافة) والمورد وعروض الأسعار (المورد والمبلغ والمختار "
         "منها والملاحظة) ومبرر المورد الوحيد وسبب اختيار العرض وبند الموازنة وما كتبه مقدم الطلب عنها وتاريخ أمر التوريد إن "
         "صدر وتاريخ التوريد المطلوب ومكان التسليم والأولوية وسببها ومستوى الاعتماد الذي كتبه مقدم الطلب والتوصيات "
         "والمرفقات والملاحظات. لا تقيس الطلب على اللائحة، وتعطي عدد المسودات فقط تحت drafts_on_file. وإذا كان الرقم غير "
         "مسجل عاد الرد 404 مع ذكر الرقم. للقراءة فقط، ولا تغيّر أي سجل.")
    def get_purchase_request(request_id: str = rid_p):
        return received_only(request_or_404(request_id), DRAFTS)

    @reg(app, "get", "/requests/{request_id}/check", "get_purchase_request_check", "قراءة طلب شراء مع قياسه على اللائحة",
         "تقرأ طلب شراء واحدًا كما قُدم، وتعطي تحت added_by_the_company ما قاسه النظام على القواعد GBY-1 إلى GBY-8: "
         "rule_measures وفيه لكل قاعدة النتيجة (" + "، ".join(MARKS) + ") وجملة بالأرقام والمصدر، ومستوى الاعتماد وصاحبه، "
         "والتوصيات المطلوبة، وroute وroute_sentence وفيهما مسار الاعتماد وفق اللائحة، وcontrol_points وفيه النقاط الرقابية "
         "(شراء قبل الاعتماد أو تجزئة محتملة)، وrecords_that_may_disagree وفيه السجلات التي لا تتطابق أرقامها، "
         "وphrases_that_fit وفيه العبارات المعتمدة التي يجوز استعمالها في هذا الطلب، والمبالغ والتواريخ مكتوبة بصيغتها "
         "الكاملة. وإذا وقع رقم على الحد تمامًا ذكرت الجملة الجهة التي يقع فيها. ولا يقرأ النظام معنى ما كتبه الأشخاص. وهذه "
         "القراءة لا تعتمد الطلب ولا ترفضه. وإذا كان الرقم غير مسجل عاد الرد 404 مع ذكر الرقم. للقراءة فقط، ولا تغيّر أي سجل.")
    def get_purchase_request_check(request_id: str = rid_p):
        return whole(request_or_404(request_id))

    @reg(app, "get", "/budgets", "list_budget_lines", "قائمة بنود الموازنة",
         "تعرض بنود الموازنة كما يحتفظ بها نظام المشتريات. لكل بند رقمه (GBL-) والسنة والإدارة واسم البند والمبلغ المعتمد "
         "والمصروف والمرتبط به، والرصيد المتاح تحت left، وهو المعتمد مطروحًا منه المصروف والمرتبط به. يشمل المرتبط به "
         "الطلبات المعتمدة وحدها، ولا يُخصم طلب بانتظار التدقيق. يمكن التصفية بالإدارة. وإذا لم يوجد بند مطابق عادت قائمة "
         "فارغة وجملة توضح ذلك. للقراءة فقط، ولا تحجز مبلغًا ولا تغيّر أي سجل.")
    def list_budget_lines(department_id: str | None = Query(None, description="رقم الإدارة لعرض بنودها وحدها، مثل GMD-8.")):
        dep = (department_id or "").strip().upper()
        items = [{**b, "left": b["approved"] - b["spent_and_committed"]} for b in d().get("pr_budgets", {}).values()
                 if not dep or b["department_id"] == dep]
        return listing(items, sentence=f"عدد بنود الموازنة في القائمة {len(items)}." if items else "لا يوجد بند موازنة مطابق.")

    @reg(app, "get", "/records/read", "read_purchasing_records", "قراءة سجلات المشتريات بأرقامها",
         "تقرأ في مرة واحدة ما يصل إلى 40 سجلًا بأرقامها، كما هي محفوظة، دون قياس ودون المسودات. الأرقام المقبولة: طلبات "
         "الشراء (GPR-) وقواعد اللائحة (GBY-) والعبارات المعتمدة (GPH-) وبنود الموازنة (GBL-) والموظفون (GME-) والإدارات "
         "(GMD-) وشركات المجموعة (GMC-) والجهات المتعاملة (GMP-). لكل سجل رقمه ونوعه ومحتواه. والرقم غير المسجل يُذكر تحت "
         "not_held، وتُقرأ بقية الأرقام. للقراءة فقط، ولا تغيّر أي سجل.")
    def read_purchasing_records(ids: str = Query(..., min_length=1, description=(
            "أرقام السجلات المطلوبة، تفصل بينها فاصلة أو مسافة. مثال: GPR-6101, GBY-3, GPH-1, GBL-702."))):
        asked = []
        for ident in ids.replace("،", " ").replace("؛", " ").replace(",", " ").split():
            ident = ident.strip().upper().strip(".;")
            if ident and ident not in asked:
                asked.append(ident)
        if not asked or len(asked) > MOST_IDS:
            raise HTTPException(422, f"يمكن قراءة سجل واحد على الأقل و{MOST_IDS} سجلًا على الأكثر في المرة الواحدة، وعدد الأرقام "
                                     f"المطلوبة {len(asked)}. لم تجر قراءة أي سجل.")
        found = {ident: record_as_held(ident) for ident in asked}
        items = [{"id": ident, "record": KIND_OF_PREFIX.get(ident.split("-")[0], ""), "held": held}
                 for ident, held in found.items() if held is not None]
        missing = [ident for ident, held in found.items() if held is None]
        return listing(items, not_held=missing, sentence=f"عدد السجلات المقروءة {len(items)}." + (
            f" الأرقام غير المسجلة: {joined(missing)}." if missing else ""))

    @reg(app, "get", "/requests/{request_id}/checks", "list_purchase_request_checks", "قائمة نتائج التدقيق المحفوظة لطلب شراء",
         "تعرض جميع نتائج التدقيق المحفوظة لطلب شراء واحد بترتيب حفظها. لكل نتيجة رقم النسخة ومن أعدها ووقت الحفظ والصفوف "
         "(القاعدة وما تبينه السجلات والمصدر والنتيجة) والاقتراح والملخص وملاحظات القارئ والطلب المدقق ومسار الاعتماد. وهذه "
         "النتائج مسودات لأخصائي المشتريات وليست قرارات. وإذا لم تُحفظ نتيجة عادت قائمة فارغة وجملة توضح ذلك، وإذا كان "
         "الرقم غير مسجل عاد الرد 404 مع ذكر الرقم. للقراءة فقط، ولا تغيّر أي سجل.")
    def list_purchase_request_checks(request_id: str = rid_p):
        x = request_or_404(request_id)
        items = x.get(DRAFTS_FIELD, [])
        return listing(items, request_id=x["id"], sentence=(
            f"عدد نتائج التدقيق المحفوظة للطلب {x['id']} هو {len(items)}." if items else
            f"لا توجد نتيجة تدقيق محفوظة للطلب {x['id']}."))

    @reg(app, "post", "/requests/{request_id}/checks", "save_purchase_request_check", "حفظ نتيجة تدقيق طلب شراء (مسودة)",
         "تحفظ نتيجة تدقيق طلب شراء واحد لأخصائي المشتريات: صف لكل قاعدة من اللائحة (القاعدة وما تبينه السجلات والمصدر "
         "والنتيجة، والنتيجة واحدة من: " + "، ".join(MARKS) + ")، والاقتراح (واحد من: " + "؛ ".join(PROPOSALS) + ")، وملخص، "
         "وملاحظات القارئ، والطلب المدقق، ومسار الاعتماد، والأربعة الأخيرة اختيارية. ما يُحفظ مسودة لها رقم نسخة ومن أعدها "
         "ووقت الحفظ، وتبقى النسخ السابقة. ولا يتغير شيء غير ذلك: لا يُعتمد الطلب ولا يُرفض ولا يُعاد، ولا يصدر أمر توريد، "
         "ولا يُحجز مبلغ من الموازنة، ويبقى نص الطلب كما قُدم. وإذا لم تكن النتيجة أو الاقتراح من القائمة أو خلا الطلب من "
         "الصفوف عاد الرد 422 ولم يُحفظ شيء، وإذا كان الرقم غير مسجل عاد الرد 404 ولم يُحفظ شيء.")
    def save_purchase_request_check(body: Check, request_id: str = rid_p):
        x = request_or_404(request_id)
        payload = {"request_id": x["id"], "rows": [r.model_dump() for r in body.rows], "proposal": body.proposal,
                   "summary": body.summary, "corrected": body.corrected, "route": body.route}
        if body.findings is not None:
            payload["findings"] = [f.model_dump() for f in body.findings]
        v = st.add_draft(x, DRAFTS_FIELD, payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "request_id": x["id"], "draft": v,
                "message": f"حُفظت النسخة {v['version']} من نتيجة تدقيق الطلب {x['id']} مسودة. بقي نص الطلب كما قُدم، ولم يُعتمد "
                           "الطلب ولم يُرفض، ولم يصدر أمر توريد."}

    return app

"""Finance (المالية): the group's expense and advance rules GER-1 to GER-8, the expense claims with their documents and
notes, the travel decisions, the advances, and the checks of a claim saved as drafts (نتيجة تدقيق المطالبة).

For a claim the system measures each line from the figures the claimant entered: whether the document is one the rules
accept, the particulars an invoice must show and the kind its total asks for, the form of the issuer's tax number, the
line's amount against the document's total, the tax against 15% of the taxable amount, the document's date against the
30 days before the claim was submitted, the travel decision and its basis, the guests and the prior approval of a
hospitality line, and the amount against the ceiling for the claimant's staff group, which it reads from the registry.
It lists every invoice claimed twice as a control point that points at no one, measures the settlement of an advance,
and names the person who approves the claim at the level its total needs. An amount that differs from its document it
lists as a place where two records may disagree, and it says of neither that it is right.

It reads no word a person wrote: the purpose, the statements, the descriptions, the reasons, the guests and the notes
are given as submitted. It checks the form of a tax number only and never says whether a number is registered. The save
keeps a draft with the rows, the proposal, the summary and any findings of a reader of the words. No operation here
approves, returns or pays a claim, or changes a record.
"""

from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated, Literal

from fastapi import HTTPException, Path, Query
from pydantic import BeforeValidator, Field, field_validator

from ..common import Ctx, ForgivingModel, conflict, listing, make_subapp, not_found, reg
from ..seed_common import ar_date, ar_time, counted, days_between, riyals
from ..seed_finance import (ALLOWANCE, CAR, CATEGORIES, DRAFTS_FIELD, FULL, GROUP_OF_LEVEL, HOSTING, INVOICES, LODGING,
                            MEALS, NIGHT, PERSON, RECEIPT, STATUSES, TAX_INVOICE, DAY)
from ..seed_registry import LEVELS, approver_of, department_of, employee_of, entity_of, level_of, named
from .text_shared import as_held, clean_choice, joined, received_only

KEY = "finance"
ORDER = 3
TITLE = "المالية"
LINE = ("لائحة المصروفات والعهد GER-1 إلى GER-8، ومطالبات المصروفات بفواتيرها، وقرارات الانتداب، والعهد المؤقتة، ونتائج "
        "تدقيق المطالبات المحفوظة مسودات.")
SAMPLE_READ = ("get_expense_claim", {"claim_id": "GEX-5101"}, "id", "GEX-5101")

DRAFTS = {DRAFTS_FIELD: "expense_claim_reviews"}
NO_PAPER, PARTICULARS, APART, TAX = "مستند ناقص", "بيانات ناقصة", "اختلاف المبلغ", "اختلاف الضريبة"
LATE, BOTH, DECISION, GUESTS = "تجاوز مدة التقديم", "جمع بين البدل والفاتورة", "قرار انتداب غير مستوف", "بيانات الضيافة ناقصة"
NO_APPROVAL, OVER, FITS = "موافقة مسبقة غير موجودة", "تجاوز السقف", "ضمن اللائحة"
DUPLICATE, SETTLED, SETTLE_LATE, LEVEL = "فاتورة مكررة", "ضمن المدة", "تجاوز مدة التسوية", "مستوى الاعتماد"
LINE_MARKS = (NO_PAPER, PARTICULARS, APART, TAX, LATE, BOTH, DECISION, GUESTS, NO_APPROVAL, OVER, FITS)  # first that holds
MARKS = LINE_MARKS + (DUPLICATE, SETTLED, SETTLE_LATE, LEVEL)
MARK = Literal[MARKS]  # type: ignore[valid-type]
PROPOSALS = ("رفع إلى المدير المالي: توجد فاتورة مكررة ويلزم التحقق منها",
             "إحالة إلى محاسب المصروفات: مبلغ المطالبة لا يطابق المستند ويلزم التحقق منه",
             "إحالة إلى محاسب المصروفات: المستندات أو البيانات أو الموافقات ناقصة ويلزم الرجوع إلى مقدم المطالبة",
             "إحالة إلى محاسب المصروفات: توجد بنود تخالف المدد أو السقوف أو أساس الانتداب",
             "إحالة إلى محاسب المصروفات: بنود المطالبة ضمن اللائحة",
             "إحالة إلى محاسب المصروفات: في نص المطالبة ملاحظات تستلزم التحقق")
PROPOSAL = Literal[PROPOSALS]  # type: ignore[valid-type]
ISSUES = ("بلا ملاحظات", "الوصف لا يوافق نوع المصروف", "مصروف شخصي محتمل", "سكن أو وجبة يشملها البدل", "بيانات الحضور ناقصة",
          "السبب غير كاف", "توجيه داخل النص")
FINDING_MARKS = ("للتحقق", "بلا ملاحظات", "توجيه داخل النص")
FINDING_MARK = Literal[FINDING_MARKS]  # type: ignore[valid-type]
NEITHER = "ولا يحدد النظام أيهما الصحيح."
NO_ONE = "هذه نقطة رقابية، ولا تنسب خطأ إلى أحد."
MOST_IDS = 40
MOST_LINES = 100  # the largest number the line of a finding may hold, whatever the claim
NO_LINE = "لا يوجد"  # with a blank text, what a finding that concerns no line may hold in place of null
PREFIXES = {"GEX": "مطالبة مصروفات", "GER": "قاعدة من لائحة المصروفات والعهد", "GTD": "قرار انتداب", "GAV": "عهدة مؤقتة",
            "GME": "موظف", "GMC": "شركة من شركات المجموعة", "GMD": "إدارة"}
STORES = {"GER": "fn_rules", "GTD": "fn_travel_decisions", "GAV": "fn_advances"}
RULE_OF = {NO_PAPER: "GER-1", PARTICULARS: "GER-2", APART: "GER-3", TAX: "GER-3", LATE: "GER-4", BOTH: "GER-6",
           DECISION: "GER-6", GUESTS: "GER-5", NO_APPROVAL: "GER-5", OVER: "GER-5"}
TAX_NUMBER = re.compile(r"3\d{13}3")
# The level of the registry a level of GER-8 stands for, and how a sentence names the person who holds a level.
WANTED = {"رئيس القسم": "رئيس قسم", "مدير الإدارة": "مدير إدارة"}
SAID_LEVEL = {"رئيس قسم": "رئيس القسم", "مدير إدارة": "مدير الإدارة", "تنفيذي": "المستوى التنفيذي"}
CENT = Decimal("0.01")


class ReviewRow(ForgivingModel):
    item: str = Field(..., min_length=1, description=(
        "ما يخصه الصف: رقم البند ونوعه (مثل: البند 1 سكن)، أو الفاتورة المكررة ورقمها، أو تسوية العهدة ورقمها، والصف الأخير "
        "«صلاحية الاعتماد»."))
    what_the_records_show: str = Field(..., min_length=1, description=(
        "ما تبينه السجلات في سطر واحد، بالمبالغ والتواريخ والمدد كما يعطيها النظام."))
    source: str = Field("-", description="المصدر: رقم المطالبة ورقم البند ورقم الفاتورة. وإذا لم يوجد فشرطة واحدة.")
    mark: MARK = Field(..., description="النتيجة، واحدة من: " + "، ".join(MARKS) + ".")
    rule: str = Field("", description=(
        "نص القاعدة من لائحة المصروفات والعهد، ليرجع إليه محاسب المصروفات. يُترك فارغًا في بند ضمن اللائحة وفي صف صلاحية "
        "الاعتماد."))

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, MARKS)


def finding_line(value) -> int | None:
    """The line of a finding: an integer from 1, or a text that holds only that integer, gives the number; null, a blank
    text and لا يوجد give None, for no line. Anything else is a ValueError. The check comes before pydantic's own, which
    would take 1.0, true and "01" for 1."""
    if isinstance(value, str):
        value = " ".join(value.split())
        if value in ("", NO_LINE):
            return None
        value = int(value) if re.fullmatch("[1-9][0-9]{0,2}", value) else value
    if value is None:
        return None
    if type(value) is not int or not 1 <= value <= MOST_LINES:
        raise ValueError(f"يُكتب رقم البند عددًا صحيحًا من 1 إلى {MOST_LINES} (مثل: 1). للملاحظة بند واحد: إذا خصت بندين فاكتب "
                         "ملاحظتين، وإذا لم تخص بندًا فاكتب null")
    return value


FindingLine = Annotated[int | None, Field(ge=1, le=MOST_LINES), BeforeValidator(finding_line)]


class ReviewFinding(ForgivingModel):
    record: str = Field(..., min_length=1, description="رقم السجل الذي تستند إليه الملاحظة، مثل رقم المطالبة GEX-0000.")
    quote: str = Field(..., min_length=1, description="النص المقتبس من ذلك السجل كما ورد حرفيًا.")
    mark: FINDING_MARK = Field(..., description="علامة الملاحظة، واحدة من: " + "، ".join(FINDING_MARKS) + ".")
    finding: str = Field(..., min_length=1, description="ما يبينه القارئ عن هذا النص بجملة من عنده.")
    line: FindingLine = Field(None, description=(
        f"رقم البند الذي يخصه النص: عدد صحيح من 1 إلى {MOST_LINES}، وهو من بنود هذه المطالبة (مثل: 1). إذا خصت الملاحظة بندين "
        "فاكتب ملاحظتين. وإذا لم تخص بندًا، أو كانت توجيهًا داخل النص، فاكتب null أو اترك الحقل. ويُقبل العدد مكتوبًا نصًا (مثل: "
        "\"1\")، ويُقرأ النص الفارغ و«لا يوجد» على أنهما null. ولا تُقبل صيغة أخرى."))
    category: str = Field("", description=(
        "نوع المصروف الذي يدل عليه النص، من: " + "، ".join(CATEGORIES) + ". يُترك فارغًا إذا لم تكن الملاحظة عن نوع المصروف."))
    issue: str = Field("", description="نوع الملاحظة، من: " + "، ".join(ISSUES) + ". يُترك فارغًا في الحكم على نوع المصروف.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, FINDING_MARKS)


class Review(ForgivingModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description=(
        "صف لكل بند بترتيب أرقام البنود، ثم صف لكل فاتورة مكررة، ثم صف تسوية العهدة إن وُجدت، وآخرها صف صلاحية الاعتماد."))
    proposal: PROPOSAL = Field(..., description=(
        "أول ما ينطبق من: " + "؛ ".join(PROPOSALS[:5]) + ". وإذا كان الأخير هو المنطبق ووضع القارئ علامة «للتحقق» أو أبلغ عن "
        "توجيه داخل النص، فالاقتراح: " + PROPOSALS[5] + ". اكتب نص الاقتراح وحده، بلا كلمة «الاقتراح:» قبله."))
    summary: str = Field("", description="ملخص من بضعة أسطر لمحاسب المصروفات. ويجوز تركه فارغًا.")
    findings: list[ReviewFinding] | None = Field(None, description=(
        "اختياري: ملاحظات القارئ. لكل ملاحظة رقم السجل، والنص المقتبس، والعلامة (" + "، ".join(FINDING_MARKS) + ")، والبيان، ورقم "
        "البند، ونوع المصروف، ونوع الملاحظة. وإذا لم تُرسل خلت المسودة من الملاحظات."))
    drafted_by: str = Field("agent", description="من أعد المسودة. نص حر.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_choice(value, PROPOSALS)


def money(value) -> Decimal:
    """A sum of the data, exact to the halala."""
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def sar(value) -> str:
    return riyals(value, halalas=True)


def bare(value) -> str:
    """A sum with its two decimals and no ريال: 600.00."""
    return f"{money(value):,.2f}"


def quantity_said(quantity, unit: str) -> str:
    """The quantity of a line with its unit in the right form: ليلتان, 3 أيام, 800 كم, 12 شخصًا. A line of one بند says
    nothing."""
    n = int(quantity)
    if unit == DAY:
        return counted(n, "يوم")
    forms = {NIGHT: ("ليلة واحدة", "ليلتان", "ليال", "ليلة", "ليلة"), PERSON: ("شخص واحد", "شخصان", "أشخاص", "شخصًا", "شخص")}
    if unit in forms:
        one, two, few, many, plain = forms[unit]
        last = n % 100
        return one if n == 1 else two if n == 2 else f"{n:,} " + (few if 3 <= last <= 10 else many if last >= 11 else plain)
    return "" if n == 1 else f"{n:,} {unit}"


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "النظام المالي لمجموعة غيمران (محاكاة). يضم لائحة المصروفات والعهد (GER-1 إلى GER-8)، ومطالبات المصروفات كما قدمها "
        "الموظفون (الشركة المتحملة ومقدم المطالبة والإدارة وتاريخ التقديم والغرض والبنود ومستند كل بند والحضور والموافقة المسبقة "
        "والملاحظات)، وقرارات الانتداب، والعهد المؤقتة. تطابق قراءة واحدة كل بند مع اللائحة وتعطي النتيجة تحت "
        "added_by_the_company. يتحقق النظام من شكل الرقم الضريبي وحده، ولا يقول إن الرقم مسجل، ولا يقرأ ما كتبه الناس. وما "
        "يُحفظ من نتائج التدقيق مسودات. ولا توجد عملية تعتمد مطالبة أو تعيدها أو تصرفها أو تعدل سجلًا."))
    st = ctx.store

    def d() -> dict:
        return st.data

    cid_p = Path(..., description="رقم المطالبة، مثل GEX-0000.")

    def claim_or_404(claim_id: str) -> dict:
        key = claim_id.strip().upper()
        c = d().get("fn_claims", {}).get(key)
        if c is None:
            raise not_found("مطالبة", key, "المطالبة", "النظام المالي", feminine=True)
        return c

    def rule(ident: str) -> dict:
        return d()["fn_rules"][ident]

    def claim_total(c) -> Decimal:
        return sum((money(x["amount"]) for x in c["lines"]), Decimal("0.00"))

    def group_of(c) -> dict:
        level = level_of(d(), c["claimant"]) or LEVELS[0]
        group = GROUP_OF_LEVEL[level]
        return {"level": level, "group": group, "sentence": f"المستوى الوظيفي لمقدم المطالبة {level}، فتُطبق سقوف {group}."}

    # ------------------------------------------------- the checks of one line, each said in sentences of its own
    def paper_parts(x, found) -> list:
        """GER-1: a document of a kind the rules accept."""
        paper, r = x["document"], rule("GER-1")
        if x["category"] in r["needs_no_invoice"]:
            return [f"لا يحتاج بند {x['category']} إلى فاتورة."]
        if paper is None:
            found.append(NO_PAPER)
            return ["لا يوجد مستند مرفق بالبند."]
        if paper["kind"] in INVOICES:
            return []
        if paper["kind"] != RECEIPT:
            found.append(NO_PAPER)
            return [f"المستند المرفق {paper['kind']}، ولا يُقبل وحده."]
        total, most = money(paper["total"]), money(r["receipt_up_to"])
        why = bool(str(x.get("reason") or "").strip())
        said = f"إيصال غير ضريبي بمبلغ {sar(total)}، " + ("وذُكر سبب تعذر الفاتورة" if why else "ولم يُذكر سبب تعذر الفاتورة")
        if total > most:
            said += f"، وهذا يتجاوز الحد {sar(most)} بمقدار {sar(total - most)}."
        elif total == most:
            said += f"، وهذا يساوي الحد {sar(most)} تمامًا، فيُعد ضمنه."
        else:
            said += f"، والمبلغ ضمن الحد {sar(most)}."
        if total > most or not why:
            found.append(NO_PAPER)
        return [said]

    def particulars_parts(c, x, found) -> list:
        """GER-2: what an invoice must show, the form of the issuer's tax number, and the kind its total asks for."""
        paper, r = x["document"], rule("GER-2")
        fields = {"رقم الفاتورة": paper["number"], "اسم المورد": paper["issuer"], "الرقم الضريبي للمورد": paper["issuer_tax_number"],
                  "تاريخ الفاتورة": paper["issued_on"], "وصف المشتريات": paper["description"], "المبلغ الخاضع للضريبة": paper["net"],
                  "مبلغ الضريبة": paper["tax"], "الإجمالي": paper["total"], "رمز الاستجابة السريعة": paper["qr_code"]}
        missing = [name for name, value in fields.items() if value in (None, "", False)]
        parts = []
        if missing:
            found.append(PARTICULARS)
            parts.append(f"لا يظهر في الفاتورة: {'، '.join(missing)}.")
        else:
            parts.append("بيانات الفاتورة ورمز الاستجابة السريعة ظاهرة.")
        number = str(paper["issuer_tax_number"] or "")
        if TAX_NUMBER.fullmatch(number):
            parts.append(f"الرقم الضريبي للمورد {number} مستوف للشكل (15 رقمًا أولها 3 وآخرها 3)، ولا يتحقق النظام من تسجيله.")
        elif number:
            found.append(PARTICULARS)
            parts.append(f"الرقم الضريبي للمورد {number} مكون من {len(number)} رقمًا، والمطلوب 15 رقمًا أولها 3 وآخرها 3.")
        if paper["total"] is None:
            return parts
        total, least = money(paper["total"]), money(r["tax_invoice_from"])
        if total < least:
            return parts + [f"إجمالي الفاتورة {sar(total)}، وهو أقل من {sar(least)}، فتُقبل الفاتورة المبسطة."]
        if total == least:
            parts.append(f"إجمالي الفاتورة يساوي {sar(least)} تمامًا، وعند هذا الحد تجب فاتورة ضريبية باسم الشركة.")
        else:
            parts.append(f"إجمالي الفاتورة {sar(total)}، وهو {sar(least)} فأكثر، فتجب فاتورة ضريبية باسم الشركة.")
        company = entity_of(d(), c["entity_id"]) or {}
        if paper["kind"] != TAX_INVOICE:
            found.append(PARTICULARS)
            parts.append(f"والمستند المرفق {paper['kind']}.")
        elif (paper["buyer_name"], paper["buyer_tax_number"]) == (company.get("name"), company.get("tax_number")):
            parts.append(f"والمستند المرفق فاتورة ضريبية باسم {company['name']} ورقمها الضريبي {company['tax_number']}.")
        else:
            found.append(PARTICULARS)
            parts.append(f"والمشتري المذكور في الفاتورة «{paper['buyer_name'] or 'غير مذكور'}» ورقمه الضريبي "
                         f"«{paper['buyer_tax_number'] or 'غير مذكور'}»، والشركة المتحملة للتكلفة {company.get('name')} ورقمها الضريبي "
                         f"{company.get('tax_number')}.")
        return parts

    def amount_parts(x, found, facts) -> list:
        """GER-3: the line's amount against the document's total, and the tax against its percent of the taxable amount."""
        paper, r, amount = x["document"], rule("GER-3"), money(x["amount"])
        invoice, parts = paper["kind"] in INVOICES, []
        what = "الفاتورة" if invoice else "المستند"
        if paper["total"] is not None:
            total = money(paper["total"])
            facts["document_total"] = float(total)
            if total == amount:
                parts.append(f"مبلغ البند {sar(amount)} يساوي إجمالي {what}.")
            else:
                found.append(APART)
                facts["difference"] = float(abs(amount - total))
                parts.append(f"مبلغ البند {sar(amount)}، وإجمالي {what} {sar(total)}، والفرق {sar(abs(amount - total))}. {NEITHER}")
        if invoice and paper["net"] is not None and paper["tax"] is not None:
            net, tax, slack = money(paper["net"]), money(paper["tax"]), money(r["tax_slack"])
            worked = money(net * r["tax_percent"] / 100)
            gap = abs(tax - worked)
            if gap == 0:
                parts.append(f"الضريبة {sar(tax)} تساوي {r['tax_percent']}% من {sar(net)}.")
            elif gap <= slack:
                parts.append(f"الضريبة {sar(tax)}، والمحسوب {sar(worked)}، والفرق هللة واحدة، وهو يساوي الحد المسموح تمامًا، "
                             "فيُعد ضمنه.")
            else:
                found.append(TAX)
                parts.append(f"الضريبة {sar(tax)}، والمحسوب {sar(worked)}، والفرق {sar(gap)}، وهذا يتجاوز الحد المسموح وهو هللة "
                             f"واحدة. {NEITHER}")
        return parts

    def date_parts(c, x, found, facts) -> list:
        """GER-4: the document's date inside the days before the claim was submitted."""
        issued, submitted, most = x["document"]["issued_on"], c["submitted_at"][:10], rule("GER-4")["days"]
        if not issued:
            return []
        what = "الفاتورة" if x["document"]["kind"] in INVOICES else "المستند"
        days = days_between(issued, submitted)
        facts["days_to_submission"] = days
        if days < 0:
            found.append(LATE)
            return [f"تاريخ {what} {ar_date(issued)} لاحق لتاريخ التقديم {ar_date(submitted)}، ولا تُقبل فاتورة لاحقة له."]
        if days == 0:
            return [f"تاريخ {what} {ar_date(issued)} هو تاريخ التقديم نفسه، ضمن مدة {counted(most, 'يوم')}."]
        said = f"بين تاريخ {what} {ar_date(issued)} وتاريخ التقديم {ar_date(submitted)} {counted(days, 'يوم')}"
        if days > most:
            found.append(LATE)
            return [said + f"، وهذا يتجاوز مدة {counted(most, 'يوم')} بمقدار {counted(days - most, 'يوم', after_preposition=True)}."]
        return [said + ("، وهذا يساوي المدة تمامًا، فيُعد ضمنها." if days == most else f"، ضمن مدة {counted(most, 'يوم')}.")]

    def decision_of(c) -> dict | None:
        return d().get("fn_travel_decisions", {}).get(c.get("travel_decision_id") or "")

    def decision_parts(c, x, found) -> list:
        """GER-6: a travel decision of the claimant issued on the day the trip began or before it, and no invoice for what
        the full allowance covers. A private car on a claim that cites a decision is part of that trip."""
        r, category, cited = rule("GER-6"), x["category"], c.get("travel_decision_id")
        needs = category in r["needs_decision"] or (category == CAR and bool(cited))
        decision, parts = decision_of(c), []
        if needs and decision is None:
            found.append(DECISION)
            return [f"قرار الانتداب {cited} غير مسجل في النظام المالي." if cited else
                    f"لا يوجد في المطالبة قرار انتداب، ولا يُصرف بند {category} إلا به."]
        if decision is None:
            return []
        ident = decision["id"]
        if needs and decision["employee"] != c["claimant"]:
            found.append(DECISION)
            parts.append(f"قرار الانتداب {ident} صادر لموظف آخر هو {named(d(), decision['employee'])}.")
        if needs:
            issued, first = decision["issued_on"], decision["from"]
            said = f"صدر قرار الانتداب {ident} في {ar_date(issued)}، وبدأ السفر في {ar_date(first)}، أي "
            if issued > first:
                found.append(DECISION)
                parts.append(said + "قبل صدور القرار.")
            else:
                parts.append(said + ("في يوم صدور القرار، فيُعد مستوفيًا." if issued == first else "بعد صدور القرار."))
        if category == ALLOWANCE and decision["basis"] != FULL:
            found.append(DECISION)
            parts.append(f"قرار الانتداب {ident} على أساس التكلفة الفعلية، ولا يشمل بدلًا يوميًا.")
        paper = x.get("document")
        if decision["basis"] == FULL and category in r["covered_by_allowance"] and paper and paper["issued_on"]:
            first, last, day = decision["from"], decision["to"], paper["issued_on"]
            said = (f"قرار الانتداب {ident} على أساس البدل الشامل، ويغطي السكن والوجبات والتنقل الداخلي من {ar_date(first)} إلى "
                    f"{ar_date(last)}، وتاريخ هذه الفاتورة {ar_date(day)} ")
            if first <= day <= last:
                found.append(BOTH)
                parts.append(said + "يقع ضمن هذه الأيام.")
            else:
                parts.append(said + "يقع خارج هذه الأيام.")
        return parts

    def ceiling_parts(c, x, group, found, facts) -> list:
        """GER-5 and the daily sum of GER-6: the guests and the prior approval of a hospitality line, and the ceiling."""
        category, r = x["category"], rule("GER-5")
        amount, quantity, parts = money(x["amount"]), int(x["quantity"]), []
        decision = decision_of(c)
        if category == HOSTING:
            if str(x.get("guests") or "").strip():
                parts.append("ذُكر الحضور.")
            else:
                found.append(GUESTS)
                parts.append("لم يُذكر الحضور وجهاتهم.")
            parts += approval_parts(x, found, amount, money(r["prior_approval_above"]))
        if category == ALLOWANCE:
            rate = rule("GER-6")["allowance"][group]
        elif category in r["ceilings"] and not (category in (LODGING, MEALS) and decision and decision["basis"] == FULL):
            rate = r["ceilings"][category][group]
        else:
            return parts
        if decision and category in (ALLOWANCE, LODGING, MEALS):
            most = decision["nights"] if category == LODGING else decision["days"]
            if quantity > most:
                parts.append(f"الكمية في البند {quantity_said(quantity, x['unit'])}، وفي قرار الانتداب {decision['id']} "
                             f"{quantity_said(most, x['unit'])}، ويُحسب السقف على ما في القرار.")
                quantity = most
        limit = money(Decimal(str(rate)) * quantity)
        facts["ceiling"] = float(limit)
        if category == HOSTING:
            parts.append(f"نصيب الشخص {sar(amount / quantity)}.")
        said = f"السقف {sar(limit)} ({quantity:,} × {bare(rate)})، والمبلغ {sar(amount)} "
        if amount > limit:
            found.append(OVER)
            facts["over"] = float(amount - limit)
            return parts + [said + f"يتجاوز السقف بمقدار {sar(amount - limit)}."]
        return parts + [said + ("يساوي السقف تمامًا، فيُعد ضمنه." if amount == limit else "ضمن السقف.")]

    def approval_parts(x, found, amount, most) -> list:
        """GER-5: the prior approval of a hospitality line above the sum, by a department manager or higher, dated on the
        day or before it."""
        if amount <= most:
            return [f"مجموع الضيافة {sar(amount)} " + ("يساوي" if amount == most else "أقل من") + f" {sar(most)}"
                    + (" تمامًا" if amount == most else "") + "، فلا تلزم موافقة مسبقة."]
        said = f"مجموع الضيافة {sar(amount)} يتجاوز {sar(most)} بمقدار {sar(amount - most)}، فتلزم موافقة مسبقة من مدير الإدارة، "
        approval, paper = x.get("prior_approval"), x.get("document")
        if not approval:
            found.append(NO_APPROVAL)
            return [said + "ولا توجد موافقة مسبقة مسجلة."]
        said += f"والموافقة المسجلة مؤرخة في {ar_date(approval['approved_on'])} من {named(d(), approval['approved_by'])}"
        level = level_of(d(), approval["approved_by"]) or LEVELS[0]
        if LEVELS.index(level) < LEVELS.index("مدير إدارة"):
            found.append(NO_APPROVAL)
            return [said + "، وليس في مستوى مدير الإدارة."]
        if paper and approval["approved_on"] > paper["issued_on"]:
            found.append(NO_APPROVAL)
            return [said + f"، بعد يوم الضيافة {ar_date(paper['issued_on'])}."]
        return [said + "، في يوم الضيافة أو قبله."]

    def measure_line(c, x, group) -> dict:
        """Every check of one line, said in one text; the mark is the first of LINE_MARKS that was found."""
        found, facts, paper = [], {"amount": float(money(x["amount"]))}, x.get("document")
        size = quantity_said(x["quantity"], x["unit"])
        parts = [f"البند {x['line']} {x['category']}" + (f" ({size})" if size else "") + f"، والمبلغ {sar(x['amount'])}."]
        if paper and paper["kind"] in INVOICES:
            parts.append(f"المستند {paper['kind']} رقم {paper['number'] or 'غير مذكور'} من {paper['issuer'] or 'مورد غير مذكور'}.")
        parts += paper_parts(x, found)
        if paper and paper["kind"] in INVOICES:
            parts += particulars_parts(c, x, found)
        if paper:
            parts += amount_parts(x, found, facts) + date_parts(c, x, found, facts)
        parts += decision_parts(c, x, found) + ceiling_parts(c, x, group, found, facts)
        found = [m for m in LINE_MARKS if m in found]
        standing = found[0] if found else FITS
        number = f"، {'الفاتورة' if paper['kind'] in INVOICES else 'المستند'} {paper['number']}" if paper and paper["number"] else ""
        return {"line": x["line"], "category": x["category"], "standing": standing, "found": found,
                "sentence": " ".join(parts + [f"النتيجة: {standing}."]), "source": f"{c['id']} البند {x['line']}{number}",
                "facts": facts}

    # ------------------------------------------------- the lines of their own
    def same_invoice(a, b) -> bool:
        return bool(a and b and a["number"] and a["issuer_tax_number"]) and \
            (a["number"], a["issuer_tax_number"]) == (b["number"], b["issuer_tax_number"])

    def duplicates(c) -> list:
        """Every invoice of this claim that is claimed twice: on two lines of it, or on a line of another claim. The same
        invoice is the same number from an issuer with the same tax number (GER-6)."""
        out, seen = [], []
        for x in c["lines"]:
            paper = x.get("document")
            if not paper or any(same_invoice(paper, s) for s in seen):
                continue
            seen.append(paper)
            here = [y["line"] for y in c["lines"] if same_invoice(y.get("document"), paper)]
            other = [(o, y) for o in d().get("fn_claims", {}).values() if o["id"] != c["id"]
                     for y in o["lines"] if same_invoice(y.get("document"), paper)]
            if len(here) < 2 and not other:
                continue
            said = [f"البند {n} من المطالبة نفسها" for n in here[1:]] + [f"المطالبة {o['id']} ({o['status']})" for o, _ in other]
            out.append({"number": paper["number"], "issuer": paper["issuer"], "issuer_tax_number": paper["issuer_tax_number"],
                        "lines": here, "elsewhere": [{"claim": o["id"], "line": y["line"], "status": o["status"]} for o, y in other],
                        "rule": rule("GER-6")["says"],
                        "sentence": f"الفاتورة رقم {paper['number']} من {paper['issuer']} واردة أيضًا في {joined(said)}. {NO_ONE}"})
        return out

    def advance_of(c) -> dict | None:
        """The settlement of the advance a claim cites (GER-7): the balance, and the days from the end of the task."""
        ident = c.get("advance_id")
        if not ident:
            return None
        a = d().get("fn_advances", {}).get(ident)
        if a is None:
            return {"id": ident, "standing": SETTLE_LATE, "rule": rule("GER-7")["says"],
                    "sentence": f"العهدة {ident} غير مسجلة في النظام المالي."}
        most, submitted, ended = rule("GER-7")["days"], c["submitted_at"][:10], c["task_ended_on"]
        total, amount = claim_total(c), money(a["amount"])
        left = amount - total
        said = f"العهدة {ident} بمبلغ {sar(amount)}، ومجموع المطالبة {sar(total)}، "
        said += (f"والمتبقي {sar(left)} يُعاد إلى الشركة." if left > 0 else f"والزيادة {sar(-left)} تُصرف للموظف." if left < 0 else
                 "ولا متبقي ولا زيادة.")
        days = days_between(ended, submitted)
        said += f" انتهت المهمة في {ar_date(ended)} وقُدمت المطالبة في {ar_date(submitted)}، "
        said += "في اليوم نفسه" if days == 0 else f"أي بعد {counted(days, 'يوم', after_preposition=True)}"
        if days > most:
            said += f"، وهذا يتجاوز مدة {counted(most, 'يوم')} بمقدار {counted(days - most, 'يوم', after_preposition=True)}."
        elif days == most:
            said += "، وهذا يساوي المدة تمامًا، فيُعد ضمنها."
        else:
            said += f"، ضمن مدة {counted(most, 'يوم')}."
        return {"id": ident, "amount": float(amount), "paid_on": a["paid_on"], "task_ended_on": ended, "days": days,
                "standing": SETTLE_LATE if days > most else SETTLED, "balance": float(left), "rule": rule("GER-7")["says"],
                "sentence": said}

    def approval(c) -> dict:
        """The level the claim's total needs (GER-8) and the person of the registry who approves it, never the claimant."""
        total = claim_total(c)
        band = next(b for b in rule("GER-8")["levels"] if b["up_to"] is None or total <= money(b["up_to"]))
        level, person = band["level"], approver_of(d(), c["claimant"], band["level"])
        exact = band["up_to"] is not None and total == money(band["up_to"])
        head = f"مجموع المطالبة يساوي {sar(total)} تمامًا، فيبقى ضمن صلاحية {level}" if exact else f"مجموع المطالبة {sar(total)}، "
        own = level_of(d(), c["claimant"]) or LEVELS[0]
        in_place = person is not None and (person["level"] != WANTED[level] if level in WANTED else person["title"] != level)
        if person is None:
            said = (head if exact else head + f"وهو ضمن صلاحية {level}") + "، ولا يوجد في السجل من يعتمدها."
        elif not in_place:
            said = (head if exact else head + f"وصاحب صلاحية الاعتماد {level}") + f": {named(d(), person['id'])}."
        else:
            holds = LEVELS.index(own) >= LEVELS.index(WANTED[level]) if level in WANTED else True
            why = "ومقدم المطالبة في هذا المستوى أو أعلى منه، ولا يعتمد أحد مطالبته" if holds else f"ولا يوجد {WANTED[level]} فوق مقدم المطالبة"
            title = person["title"] if person["title"] == "الرئيس التنفيذي" else SAID_LEVEL[person["level"]]
            said = (head if exact else head + f"وهو ضمن صلاحية {level}") + f". {why}، فصاحب صلاحية الاعتماد {title}: {named(d(), person['id'])}."
        return {"level": level, "total": float(total), "approver": person["id"] if person else None, "in_place": in_place,
                "sentence": said}

    def decision_said(c) -> dict | None:
        """The travel decision the claim cites, written out, for a reader who asks what the allowance covers."""
        t = decision_of(c)
        if t is None:
            return None
        said = (f"قرار الانتداب {t['id']}: {named(d(), t['employee'])}، الوجهة {t['destination']}، الأساس {t['basis']}، من "
                f"{ar_date(t['from'])} إلى {ar_date(t['to'])} ({quantity_said(t['days'], DAY)}، {quantity_said(t['nights'], NIGHT)})، "
                f"صدر في {ar_date(t['issued_on'])}.")
        if t["basis"] == FULL:
            said += " ويغطي البدل الشامل السكن والوجبات والتنقل الداخلي عن أيام المهمة."
        return {"id": t["id"], "basis": t["basis"], "sentence": said}

    def whole(c: dict) -> dict:
        company, dep, group = entity_of(d(), c["entity_id"]) or {}, department_of(d(), c["department_id"]) or {}, group_of(c)
        measures = [measure_line(c, x, group["group"]) for x in c["lines"]]
        papers = {x["line"]: x.get("document") or {} for x in c["lines"]}
        return {**received_only(c, DRAFTS), "added_by_the_company": {
            "day_of_the_review": ar_date(st.settings.company_today.isoformat()),
            "claimant": named(d(), c["claimant"]),
            "staff_group": group,
            "entity": {"id": company.get("id"), "name": company.get("name")},
            "department": {"id": dep.get("id"), "name": dep.get("name")},
            "submitted_written_out": ar_time(c["submitted_at"]),
            "claim_total": float(claim_total(c)),
            "categories": list(CATEGORIES),
            "issues": list(ISSUES),
            "line_measures": measures,
            "standing_by_line": {str(m["line"]): m["standing"] for m in measures},
            "duplicate_invoices": duplicates(c),
            "travel_decision": decision_said(c),
            "advance": advance_of(c),
            "records_that_may_disagree": [
                {"line": m["line"], "records": [f"{c['id']} البند {m['line']}", papers[m["line"]].get("number") or "-"],
                 "sentence": f"البند {m['line']}: مبلغ البند {sar(m['facts']['amount'])}، وإجمالي المستند "
                             f"{sar(m['facts']['document_total'])}، والفرق {sar(m['facts']['difference'])}. {NEITHER}"}
                for m in measures if APART in m["found"]],
            "approval": approval(c),
            "rule_text": [{"line": m["line"], "rule": RULE_OF[m["standing"]], "says": rule(RULE_OF[m["standing"]])["says"]}
                          for m in measures if m["standing"] != FITS],
        }}

    def record_as_held(ident: str) -> dict | None:
        prefix = ident.split("-")[0]
        if prefix == "GEX":
            c = d().get("fn_claims", {}).get(ident)
            return as_held(c, DRAFTS) if c else None
        if prefix in STORES:
            return d().get(STORES[prefix], {}).get(ident)
        find = {"GME": employee_of, "GMC": entity_of, "GMD": department_of}.get(prefix)
        return find(d(), ident) if find else None

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/expense-rules", "get_expense_rules", "قراءة لائحة المصروفات والعهد GER-1 إلى GER-8",
         "تقرأ القواعد الثماني التي تُطابق عليها مطالبات المصروفات. لكل قاعدة رقمها وعنوانها ونصها، ومعها الأرقام التي يحسب بها "
         "النظام: حد الإيصال غير الضريبي في GER-1، والإجمالي الذي تجب عنده فاتورة ضريبية في GER-2، ونسبة الضريبة وفرق التقريب في "
         "GER-3، ومدة التقديم في GER-4، والسقوف لكل فئة وحد الموافقة المسبقة في GER-5، والبدل اليومي في GER-6، ومدة تسوية العهدة "
         "في GER-7، ومستويات الاعتماد في GER-8. لا تطابق مطالبة، فذلك في قراءة المطالبة مع نتيجة المطابقة. للقراءة فقط، ولا "
         "تغيّر أي سجل.")
    def get_expense_rules():
        items = list(d().get("fn_rules", {}).values())
        return listing(items, sentence=f"عدد قواعد لائحة المصروفات والعهد {len(items)}، من {items[0]['id']} إلى {items[-1]['id']}.")

    @reg(app, "get", "/claims", "list_expense_claims", "قائمة مطالبات المصروفات",
         "تعرض مطالبات المصروفات كما قُدمت: الرقم والشركة المتحملة ومقدم المطالبة والإدارة وتاريخ التقديم والحالة والغرض وقرار "
         "الانتداب والعهدة والبنود بمستنداتها والملاحظات. يمكن التصفية بمقدم المطالبة وبالحالة (بانتظار التدقيق أو مصروفة). لا "
         "تطابق البنود مع اللائحة، ولا تعرض نتائج التدقيق المحفوظة، بل عددها في drafts_on_file. وإذا لم توجد مطالبة مطابقة عادت "
         "قائمة فارغة وجملة توضح ذلك. للقراءة فقط، ولا تغيّر أي سجل.")
    def list_expense_claims(claimant: str | None = Query(None, description="رقم الموظف لعرض مطالباته وحدها، مثل GME-0000."),
                            status: str | None = Query(None, description="الحالة: " + " أو ".join(STATUSES) + ".")):
        who, wanted = (claimant or "").strip().upper(), (status or "").strip()
        items = [received_only(c, DRAFTS) for c in d().get("fn_claims", {}).values()
                 if (not who or c["claimant"] == who) and (not wanted or c["status"] == wanted)]
        return listing(items, sentence=f"عدد المطالبات في القائمة {len(items)}." if items else "لا توجد مطالبة مطابقة.")

    @reg(app, "get", "/claims/{claim_id}", "get_expense_claim", "قراءة مطالبة مصروفات واحدة كما قُدمت",
         "تقرأ مطالبة واحدة كما قُدمت: الرقم والشركة المتحملة ومقدم المطالبة والإدارة وتاريخ التقديم والحالة والغرض وقرار "
         "الانتداب والعهدة وتاريخ انتهاء المهمة. وفي lines لكل بند رقمه ونوعه وبيانه وكميته ووحدته ومبلغه وسبب تعذر الفاتورة، "
         "والحضور والموافقة المسبقة في بند الضيافة، والمستند المرفق (النوع والرقم والتاريخ والمورد ورقمه الضريبي واسم المشتري "
         "ورقمه الضريبي والوصف والمبلغ الخاضع للضريبة والضريبة والإجمالي ورمز الاستجابة السريعة، أو null إذا لم يوجد). وفي notes "
         "ملاحظات مقدم المطالبة. لا تطابق البنود مع اللائحة. وإذا كان الرقم غير مسجل عاد الرد 404 مع ذكر الرقم. للقراءة فقط، ولا "
         "تغيّر أي سجل.")
    def get_expense_claim(claim_id: str = cid_p):
        return received_only(claim_or_404(claim_id), DRAFTS)

    @reg(app, "get", "/claims/{claim_id}/review", "get_expense_claim_review", "قراءة مطالبة مصروفات واحدة مع نتيجة مطابقتها",
         "تقرأ المطالبة كاملة وتطابق كل بند مع لائحة المصروفات والعهد. بعد المطالبة كما قُدمت تعطي added_by_the_company: تاريخ "
         "العمل، ومقدم المطالبة وفئته، والشركة والإدارة، ومجموع المطالبة، وقائمة أنواع المصروف، وقائمة أنواع الملاحظة. وفي "
         "line_measures نتيجة كل بند، وهي أول ما ينطبق من: " + "، ".join(LINE_MARKS[:-1]) + "، وإلا فهي " + FITS + "، ومعها جملة "
         "تبين نتيجة كل فحص والمصدر والأرقام، وفي found كل ما وُجد. وفي duplicate_invoices كل فاتورة واردة في بند آخر أو مطالبة "
         "أخرى، وهي نقطة رقابية. وفي travel_decision قرار الانتداب، وفي advance تسوية العهدة، وفي records_that_may_disagree ما "
         "اختلف فيه مبلغ البند وإجمالي المستند، وفي approval مستوى الاعتماد وصاحبه، وفي rule_text نص القاعدة لكل بند خارج "
         "اللائحة. وإذا وقع الرقم على الحد تمامًا بينت الجملة في أي جانب يُعد. لا يقرأ النظام ما كتبه الناس. وإذا كان الرقم غير "
         "مسجل عاد الرد 404 مع ذكر الرقم. للقراءة فقط، ولا تعتمد مطالبة ولا تعيدها ولا تصرفها.")
    def get_expense_claim_review(claim_id: str = cid_p):
        return whole(claim_or_404(claim_id))

    @reg(app, "get", "/records/read", "read_finance_records", "قراءة سجلات مالية بأرقامها كما هي محفوظة",
         "تقرأ حتى 40 سجلًا بأرقامها كما يحفظها النظام، بلا مطابقة وبلا مسودات: مطالبات المصروفات (GEX-)، وقواعد اللائحة (GER-)، "
         "وقرارات الانتداب (GTD-)، والعهد المؤقتة (GAV-)، والموظفون (GME-)، وشركات المجموعة (GMC-)، والإدارات (GMD-). لكل سجل "
         "رقمه ونوعه ومحتواه. والأرقام غير المسجلة تُذكر في not_held وتُقرأ بقية السجلات. للقراءة فقط، ولا تغيّر أي سجل.")
    def read_finance_records(ids: str = Query(..., min_length=1, description=(
            "الأرقام المطلوبة، تفصل بينها فاصلة أو مسافة، مثل: GEX-0000, GTD-000, GER-5."))):
        asked = []
        for ident in re.split(r"[\s,،]+", ids):
            ident = ident.strip().upper().strip(".;؛")
            if ident and ident not in asked:
                asked.append(ident)
        if not asked or len(asked) > MOST_IDS:
            raise HTTPException(422, f"يُقبل من رقم واحد إلى {MOST_IDS} رقمًا، والمطلوب هنا {len(asked)}. لم تجر قراءة أي سجل.")
        items, missing = [], []
        for ident in asked:
            r = record_as_held(ident)
            if r is None:
                missing.append(ident)
            else:
                items.append({"id": ident, "record": PREFIXES[ident.split("-")[0]], "held": r})
        said = f"عدد السجلات المقروءة {len(items)}." + (f" أرقام غير مسجلة: {'، '.join(missing)}." if missing else "")
        return listing(items, not_held=missing, sentence=said)

    @reg(app, "get", "/claims/{claim_id}/reviews", "list_expense_claim_reviews", "قائمة نتائج التدقيق المحفوظة لمطالبة واحدة",
         "تعرض كل نتائج التدقيق المحفوظة لمطالبة واحدة بترتيب حفظها. لكل نتيجة رقم النسخة ومن أعدها ووقت الحفظ والصفوف (البند وما "
         "تبينه السجلات والمصدر والنتيجة ونص اللائحة) والاقتراح والملخص وملاحظات القارئ. ورقم البند في الملاحظة null إذا لم تخص "
         "بندًا. كل نتيجة مسودة لمحاسب المصروفات وليست قرارًا. وإذا لم يُحفظ شيء عادت قائمة فارغة وجملة توضح ذلك. وإذا كان الرقم "
         "غير مسجل عاد الرد 404 مع ذكر الرقم. للقراءة فقط، ولا تغيّر أي سجل.")
    def list_expense_claim_reviews(claim_id: str = cid_p):
        c = claim_or_404(claim_id)
        items = c.get(DRAFTS_FIELD, [])
        return listing(items, claim_id=c["id"], sentence=(
            f"عدد نتائج التدقيق المحفوظة للمطالبة {c['id']}: {len(items)}." if items else
            f"لا توجد نتيجة تدقيق محفوظة للمطالبة {c['id']}."))

    @reg(app, "post", "/claims/{claim_id}/reviews", "save_expense_claim_review", "حفظ نتيجة تدقيق المطالبة لمحاسب المصروفات (مسودة)",
         "تحفظ نتيجة تدقيق مطالبة واحدة مسودة: صف لكل بند، ثم صف لكل فاتورة مكررة، ثم صف تسوية العهدة إن وُجدت، ثم صف صلاحية "
         "الاعتماد. لكل صف البند وما تبينه السجلات والمصدر والنتيجة (" + "، ".join(MARKS) + ") ونص اللائحة. ومعها الاقتراح ("
         + "؛ ".join(PROPOSALS) + ")، والملخص، وملاحظات القارئ اختياريًا. تُحفظ المسودة برقم نسخة ومن أعدها ووقت الحفظ، وتبقى "
         "النسخ السابقة. لا تعتمد المطالبة ولا تعيدها ولا تصرفها، وتبقى المطالبة كما قُدمت. إذا كانت النتيجة أو الاقتراح خارج "
         "القائمة، أو خلت الصفوف، أو كُتب رقم البند بصيغة لا تُقبل، عاد الرد 422. وإذا لم يكن رقم البند من بنود المطالبة عاد "
         "الرد 409. وإذا كان رقم المطالبة غير مسجل عاد الرد 404. وفي هذه الحالات لا يُحفظ شيء.")
    def save_expense_claim_review(body: Review, claim_id: str = cid_p):
        c = claim_or_404(claim_id)
        numbers = [x["line"] for x in c["lines"]]
        absent = sorted({x.line for x in body.findings or [] if x.line is not None} - set(numbers))
        if absent:
            raise conflict(f"لا يوجد في المطالبة {c['id']} بند برقم {joined(absent)}، وأرقام بنودها من 1 إلى {len(numbers)}. لم يجر "
                           "حفظ أي شيء.")
        payload = {"claim_id": c["id"], "rows": [x.model_dump() for x in body.rows], "proposal": body.proposal,
                   "summary": body.summary}
        if body.findings is not None:
            payload["findings"] = [x.model_dump() for x in body.findings]
        v = st.add_draft(c, DRAFTS_FIELD, payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "claim_id": c["id"], "draft": v,
                "message": f"حُفظت النسخة {v['version']} من نتيجة تدقيق المطالبة {c['id']} مسودة. وبقيت المطالبة كما قُدمت."}

    return app

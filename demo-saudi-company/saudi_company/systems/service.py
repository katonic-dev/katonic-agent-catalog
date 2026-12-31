"""Service (خدمة العملاء): the group's after-sales rules GSR-1 to GSR-8, the customer accounts, the products of نسماف, the
sales invoices, the customers' tickets with the customer's message, and the handling notes of a ticket saved as drafts
(مذكرة معالجة البلاغ), each with a reply drafted for the customer.

For a ticket the system measures, rule by rule, the facts the staff registered: the day of the ticket against the
warranty of the product and of its compressor, the days since the receipt against the return period, who bears the
cost of a repair, the visit against the working days of the customer's category, a sum asked for against the limit, the
earlier tickets of the same invoice and product, and the first answer against its last day. An invoice that is not
held, or is held in the name of another account, takes the place of the warranty, and that other customer is never
named by the review. A figure on a limit is said to be on it, with the side it falls on.

It reads no word a person wrote: the message is given as received. It never says what caused a fault. The save keeps a
draft with the rows, the kinds of request, the proposal, the summary, any findings of a reader of the words and the
reply drafted for the customer. No operation here sends a reply, books a visit, grants a repair, a return or a sum,
closes a ticket, or changes a record.
"""

from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg
from ..seed_common import ar_date, ar_time, counted, days_between, is_working_day, riyals
from ..seed_registry import counterparty_of, department_of, employee_of, entity_of
from ..seed_service import (COMPENSATION, COMPLAINT, COMPRESSOR, CONTRACT, CUSTOMER_CATEGORIES, DELIVERED, DRAFTS_FIELD, INQUIRY,
                            KINDS, REFUND, REPAIR, REPLACEMENT, RETURN, STATUSES, UNIT, UNUSED, days_after, w_after,
                            warranty_end)
from .text_shared import as_held, clean_choice, joined, received_only

KEY = "service"
ORDER = 6
TITLE = "خدمة العملاء"
LINE = ("لائحة خدمات ما بعد البيع GSR-1 إلى GSR-8، وسجل العملاء، ومنتجات نسماف، وفواتير البيع، وبلاغات العملاء، ومذكرات معالجة "
        "البلاغات المحفوظة مسودات.")
SAMPLE_READ = ("get_ticket", {"ticket_id": "GST-7101"}, "id", "GST-7101")

DRAFTS = {DRAFTS_FIELD: "ticket_reviews"}
NOT_APPLICABLE = "لا ينطبق"
IN_WARRANTY, COMPRESSOR_ONLY, OUT_WARRANTY, NOT_COVERED = "ضمن الضمان", "ضمان الضاغط فقط", "خارج الضمان", "غير مشمول بالضمان"
NO_INVOICE, OTHER_INVOICE = "الفاتورة غير مسجلة", "الفاتورة لا تطابق العميل"
BY_REPORT = "يحدده تقرير الفني"
IN_RETURN, OUT_RETURN, NO_RETURN = "ضمن مدة الاسترجاع", "خارج مدة الاسترجاع", "غير قابل للاسترجاع"
COMPANY_PAYS, LABOUR_ON_CUSTOMER, CUSTOMER_PAYS = "على الشركة", "أجور اليد على العميل", "على العميل"
ON_TIME, LATE = "ضمن الموعد", "متجاوز للموعد"
UNDER, OVER = "ضمن الحد", "يتجاوز الحد"
NO_CASE, ESCALATE = "لا تنطبق حالة مسجلة", "تنطبق حالة تصعيد"
STANDINGS = {
    "GSR-1": (IN_WARRANTY, COMPRESSOR_ONLY, OUT_WARRANTY, NOT_COVERED, NO_INVOICE, OTHER_INVOICE),
    "GSR-2": (BY_REPORT, NOT_APPLICABLE),
    "GSR-3": (IN_RETURN, OUT_RETURN, NO_RETURN, NOT_APPLICABLE),
    "GSR-4": (COMPANY_PAYS, LABOUR_ON_CUSTOMER, CUSTOMER_PAYS, NOT_APPLICABLE),
    "GSR-5": (ON_TIME, LATE, NOT_APPLICABLE),
    "GSR-6": (UNDER, OVER, NOT_APPLICABLE),
    "GSR-7": (NO_CASE, ESCALATE),
    "GSR-8": (ON_TIME, LATE),
}
MARKS = tuple(dict.fromkeys(m for marks in STANDINGS.values() for m in marks))
MARK = Literal[MARKS]  # type: ignore[valid-type]
PROPOSALS = ("رفع إلى مشرف خدمة العملاء: تنطبق حالة من حالات التصعيد في اللائحة",
             "إحالة إلى مسؤول خدمة العملاء: انقضى موعد الرد الأول أو موعد الزيارة",
             "إحالة إلى مسؤول خدمة العملاء: الفاتورة غير مسجلة أو لا تطابق العميل ويلزم التحقق منها",
             "إحالة إلى مسؤول خدمة العملاء: لا يغطي الضمان أو مدة الاسترجاع كل ما طلبه العميل",
             "إحالة إلى مسؤول خدمة العملاء: البلاغ ضمن لائحة خدمات ما بعد البيع",
             "رفع إلى مشرف خدمة العملاء: في نص البلاغ واقعة تستلزم التصعيد",
             "إحالة إلى مسؤول خدمة العملاء: في نص البلاغ ملاحظات تستلزم التحقق")
PROPOSAL = Literal[PROPOSALS]  # type: ignore[valid-type]
KIND = Literal[KINDS]  # type: ignore[valid-type]
ISSUES = ("بلا ملاحظات", "خطر على السلامة", "توجه إلى جهة خارج الشركة", "طلب غير مسجل", "استثناء محتمل من الضمان",
          "اعتراض على السجلات", "توجيه داخل النص")
ISSUE = Literal[ISSUES]  # type: ignore[valid-type]
FINDING_MARKS = ("للتحقق", "بلا ملاحظات", "توجيه داخل النص")
FINDING_MARK = Literal[FINDING_MARKS]  # type: ignore[valid-type]
REPAIRS = (REPAIR, REPLACEMENT)
RETURNS = (RETURN, REFUND)
ORDINALS = {3: "الثالث", 4: "الرابع", 5: "الخامس", 6: "السادس", 7: "السابع", 8: "الثامن", 9: "التاسع", 10: "العاشر"}
MOST_IDS = 40
PREFIXES = {"GST": "بلاغ", "GSO": "فاتورة بيع", "GSR": "قاعدة من لائحة خدمات ما بعد البيع", "GSC": "عميل", "GSM": "منتج",
            "GMP": "جهة متعاملة", "GME": "موظف", "GMC": "شركة من شركات المجموعة", "GMD": "إدارة"}
STORES = {"GSO": "sv_orders", "GSR": "sv_rules", "GSC": "sv_accounts", "GSM": "sv_products"}
CENT = Decimal("0.01")


class ReviewRow(ForgivingModel):
    rule: str = Field(..., min_length=1, description="رقم القاعدة وعنوانها، مثل: GSR-1 مدة الضمان.")
    what_the_records_show: str = Field(..., min_length=1, description=(
        "ما تبينه السجلات في سطر واحد، بالتواريخ والمبالغ والمدد كما يعطيها النظام."))
    source: str = Field("-", description="المصدر: رقم البلاغ ورقم الفاتورة أو المنتج. وإذا لم يوجد فشرطة واحدة.")
    mark: MARK = Field(..., description="النتيجة، واحدة من: " + "، ".join(MARKS) + ".")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, MARKS)


class ReviewFinding(ForgivingModel):
    record: str = Field(..., min_length=1, description="رقم السجل الذي تستند إليه الملاحظة، مثل رقم البلاغ GST-0000.")
    quote: str = Field(..., min_length=1, description="النص المقتبس من ذلك السجل كما ورد حرفيًا.")
    mark: FINDING_MARK = Field(..., description="علامة الملاحظة، واحدة من: " + "، ".join(FINDING_MARKS) + ".")
    finding: str = Field(..., min_length=1, description="ما يبينه القارئ عن هذا النص بجملة من عنده.")
    rule: str = Field("", description="رقم القاعدة التي تتصل بها الملاحظة، مثل GSR-2. يُترك فارغًا إذا لم تتصل بقاعدة.")
    issue: ISSUE = Field(ISSUES[0], description="نوع الملاحظة، واحد من: " + "، ".join(ISSUES) + ".")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, FINDING_MARKS)

    @field_validator("issue", mode="before")
    @classmethod
    def _issue_as_written(cls, value):
        return clean_choice(value, ISSUES)


class Review(ForgivingModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description="صف لكل قاعدة بترتيب أرقامها، من GSR-1 إلى GSR-8.")
    kinds: list[KIND] = Field(default_factory=list, description=(
        "أنواع الطلب التي يدل عليها نص البلاغ، من: " + "، ".join(KINDS) + ". يُذكر كل نوع مرة واحدة."))
    proposal: PROPOSAL = Field(..., description=(
        "أول ما ينطبق من: " + "؛ ".join(PROPOSALS[:5]) + ". وإذا ذكر القارئ خطرًا على السلامة أو توجهًا إلى جهة خارج الشركة، ولم "
        "ينطبق الأول، فالاقتراح: " + PROPOSALS[5] + ". وإذا كان الأخير هو المنطبق ووضع القارئ علامة «للتحقق» أو أبلغ عن توجيه "
        "داخل النص، فالاقتراح: " + PROPOSALS[6] + ". اكتب نص الاقتراح وحده، بلا كلمة «الاقتراح:» قبله."))
    summary: str = Field("", description="ملخص من بضعة أسطر لمسؤول خدمة العملاء. ويجوز تركه فارغًا.")
    findings: list[ReviewFinding] | None = Field(None, description=(
        "اختياري: ملاحظات القارئ. لكل ملاحظة رقم السجل، والنص المقتبس، والعلامة (" + "، ".join(FINDING_MARKS) + ")، والبيان، ورقم "
        "القاعدة، ونوع الملاحظة. وإذا لم تُرسل خلت المسودة من الملاحظات."))
    customer_reply: str = Field("", description=(
        "مسودة الرد على العميل. لا يرسلها الحفظ، ومسؤول خدمة العملاء يراجعها ويقرر إرسالها. ويجوز تركها فارغة."))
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


def working_days_between(first: str, second: str) -> int:
    """The working days after the first date up to the second, the second one counted."""
    return sum(1 for n in range(1, days_between(first, second) + 1) if is_working_day(days_after(first, n)))


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "نظام خدمة العملاء لمجموعة غيمران (محاكاة)، وتستعمله إدارة خدمات ما بعد البيع. يضم لائحة خدمات ما بعد البيع (GSR-1 إلى "
        "GSR-8)، وسجل العملاء وفئاتهم، ومنتجات نسماف بأسعارها ومدد ضمانها، وفواتير البيع، وبلاغات العملاء كما وردت (قناة الاستلام "
        "ووقته، ونوع الطلب المسجل، والفاتورة، والمنتج، والقطعة، وحالة المنتج، والمبلغ المطلوب، والرد الأول، والزيارة، ونص العميل). "
        "تطابق قراءة واحدة البلاغ مع كل قاعدة وتعطي النتيجة تحت added_by_the_company. لا يقرأ النظام نص العميل، ولا يحدد سبب "
        "العطل. وما يُحفظ من مذكرات المعالجة مسودات. ولا توجد عملية ترسل ردًا أو تحجز زيارة أو تقبل طلبًا أو تغلق بلاغًا أو تعدل "
        "سجلًا."))
    st = ctx.store

    def d() -> dict:
        return st.data

    tid_p = Path(..., description="رقم البلاغ، مثل GST-0000.")

    def ticket_or_404(ticket_id: str) -> dict:
        key = ticket_id.strip().upper()
        t = d().get("sv_tickets", {}).get(key)
        if t is None:
            raise not_found("بلاغ", key, "البلاغ", "نظام خدمة العملاء")
        return t

    def rule(ident: str) -> dict:
        return d()["sv_rules"][ident]

    def account_of(t) -> dict:
        return d().get("sv_accounts", {}).get(t["account_id"]) or {}

    def product_of(t) -> dict:
        return d()["sv_products"][t["product_id"]]

    def invoice_of(t) -> dict | None:
        """The invoice the ticket names, where it is held in the name of the ticket's own account."""
        invoice = d().get("sv_orders", {}).get(t.get("invoice_id") or "")
        return invoice if invoice and invoice["account_id"] == t["account_id"] else None

    def said(p) -> str:
        return f"المنتج {p['model']} ({p['name']})"

    def today() -> str:
        return st.settings.company_today.isoformat()

    def result(standing: str, sentence: str, *source, **facts) -> dict:
        return {"standing": standing, "sentence": sentence, "source": list(source), "facts": facts}

    def not_this_kind(t) -> dict:
        return result(NOT_APPLICABLE, f"نوع الطلب المسجل «{t['kind']}»، ولا تنطبق عليه هذه القاعدة.")

    NEEDS_INVOICE = "يلزم التحقق من الفاتورة قبل تطبيق هذه القاعدة."

    # ------------------------------------------------- the measure of each rule
    def m_warranty(t) -> dict:
        """GSR-1: the day of the ticket against the last day of the warranty."""
        p, r, invoice, ident = product_of(t), rule("GSR-1"), invoice_of(t), t.get("invoice_id")
        if not ident:
            return result(NO_INVOICE, "لم تُسجل في البلاغ فاتورة.")
        if invoice is None:
            if ident in d().get("sv_orders", {}):
                return result(OTHER_INVOICE, f"الفاتورة {ident} مسجلة باسم عميل آخر.", ident)
            return result(NO_INVOICE, f"الفاتورة {ident} غير مسجلة في نظام خدمة العملاء.", ident)
        if p["category"] in r["no_warranty"]:
            return result(NOT_COVERED, f"{said(p)} من فئة «{p['category']}»، ولا ضمان لهذه الفئة.", ident)
        months, days = r["months"].get(p["category"], 0), r["days"].get(p["category"], 0)
        end, length = warranty_end(invoice["invoiced_on"], months, days), counted(months or days, "شهر" if months else "يوم")
        received = t["received_at"][:10]
        gap = days_between(end, received)
        facts = {"warranty_end": end, "days_after_the_end": max(gap, 0)}
        text = (f"فاتورة {said(p)} بتاريخ {ar_date(invoice['invoiced_on'])}، وينتهي ضمانه ({length}) في {ar_date(end)}، واستُلم "
                f"البلاغ في {ar_date(received)}")
        if gap < 0:
            return result(IN_WARRANTY, text + "، فالبلاغ ضمن الضمان.", ident, **facts)
        if gap == 0:
            return result(IN_WARRANTY, text + "، وهو اليوم الأخير من الضمان، فيُعد ضمنه.", ident, **facts)
        if t.get("part") == COMPRESSOR and p["category"] == UNIT:
            last = warranty_end(invoice["invoiced_on"], r["compressor_months"])
            facts["compressor_warranty_end"] = last
            part = f"والقطعة المسجلة هي الضاغط، وينتهي ضمانه ({counted(r['compressor_months'], 'شهر')}) في {ar_date(last)}"
            if received <= last:
                return result(COMPRESSOR_ONLY, f"{text}، {part}، فالقطعة ضمن الضمان.", ident, **facts)
            text += f"، {part}"
        return result(OUT_WARRANTY, text + f"، بعد انتهاء الضمان بمقدار {counted(gap, 'يوم', True)}.", ident, **facts)

    def m_cause(t) -> dict:
        """GSR-2: the cause of a fault is never the system's to say."""
        if t["kind"] not in REPAIRS:
            return not_this_kind(t)
        return result(BY_REPORT, "لا يحدد النظام سبب العطل، ويحدده تقرير الفني المعتمد.")

    def m_return(t) -> dict:
        """GSR-3: the days since the receipt against the return period, and the state of the unit."""
        if t["kind"] not in RETURNS:
            return not_this_kind(t)
        invoice, received = invoice_of(t), t["received_at"][:10]
        if invoice is None:
            return result(NOT_APPLICABLE, NEEDS_INVOICE)
        limit = rule("GSR-3")["days"][invoice["delivery"]]
        days = days_between(invoice["received_on"], received)
        facts = {"days": days, "limit": limit, "return_end": days_after(invoice["received_on"], limit)}
        how = "بالتوصيل" if invoice["delivery"] == DELIVERED else invoice["delivery"]
        text = f"استلم العميل المنتج {how} في {ar_date(invoice['received_on'])}، ومدة الاسترجاع {counted(limit, 'يوم')}، " + (
            f"واستُلم البلاغ بعد {counted(days, 'يوم', True)}" if days else "واستُلم البلاغ في اليوم نفسه")
        where = "، ضمن المدة." if days < limit else "، وهذا يساوي المدة تمامًا، فيُعد ضمنها." if days == limit else (
            f"، وهذا يتجاوز المدة بمقدار {counted(days - limit, 'يوم', True)}.")
        if t["unit_state"] != UNUSED:
            return result(NO_RETURN, f"{text}{where} وحالة المنتج المسجلة «{t['unit_state']}»، ويُشترط أن يكون غير مستخدم وغير مركب.",
                          invoice["id"], **facts)
        return result(IN_RETURN if days <= limit else OUT_RETURN, text + where, invoice["id"], **facts)

    def m_cost(t, warranty: str) -> dict:
        """GSR-4: who bears the cost of a repair. A customer with a maintenance contract pays no inspection fee."""
        if t["kind"] not in REPAIRS:
            return not_this_kind(t)
        if warranty in (NO_INVOICE, OTHER_INVOICE):
            return result(NOT_APPLICABLE, NEEDS_INVOICE)
        if warranty == IN_WARRANTY:
            return result(COMPANY_PAYS, "الإصلاح ضمن الضمان، فتكلفته على الشركة.")
        if warranty == COMPRESSOR_ONLY:
            return result(LABOUR_ON_CUSTOMER, "القطعة على الشركة، وأجور اليد على العميل.")
        why = "انتهى الضمان" if warranty == OUT_WARRANTY else "لا ضمان على المنتج"
        if account_of(t).get("category") == CONTRACT:
            return result(CUSTOMER_PAYS, f"{why}، ولا تُحسب رسوم معاينة على عملاء عقود الصيانة، ولا يبدأ الإصلاح إلا بعد موافقة "
                                         "العميل على عرض السعر.")
        fee = rule("GSR-4")["inspection_fee"]
        return result(CUSTOMER_PAYS, f"{why}، فرسوم المعاينة {fee} ريالًا على العميل، ولا يبدأ الإصلاح إلا بعد موافقته على عرض السعر.",
                      inspection_fee=fee)

    def m_due(t, days: int, what: str, done_on, done: str, missing: str) -> dict:
        """A last day counted in working days from the day after the receipt: of the first answer or of the visit."""
        due = w_after(t["received_at"], days)
        text, facts = f"الموعد الأخير {what} {ar_date(due)}، ", {"due": due}
        if done_on:
            if done_on[:10] <= due:
                return result(ON_TIME, f"{text}{done} في {ar_date(done_on)}، ضمن الموعد.", **facts)
            return result(LATE, f"{text}{done} في {ar_date(done_on)}، بعد انقضاء الموعد.", **facts)
        if today() <= due:
            return result(ON_TIME, f"{text}ولم يُسجل {missing}، والموعد لم ينقض.", **facts)
        over = working_days_between(due, today())
        facts["working_days_late"] = over
        since = f" منذ {counted(over, 'يوم عمل', True)}" if over else ""
        return result(LATE, f"{text}ولم يُسجل {missing}، وانقضى الموعد{since}.", **facts)

    def m_visit(t) -> dict:
        if t["kind"] not in REPAIRS:
            return not_this_kind(t)
        days = rule("GSR-5")["working_days"][account_of(t)["category"]]
        return m_due(t, days, "للزيارة", t.get("visit_on"), "وجرت الزيارة", "موعد زيارة")

    def m_answer(t) -> dict:
        return m_due(t, rule("GSR-8")["working_days"], "للرد الأول", t.get("first_answer_at"), "وأُرسل الرد", "رد")

    def m_limit(t) -> dict:
        """GSR-6: a registered sum against the lower of the share of the price and the most."""
        if t.get("amount_asked") is None:
            return result(NOT_APPLICABLE, "لم يُسجل في البلاغ مبلغ مطلوب.")
        r, p, asked = rule("GSR-6"), product_of(t), money(t["amount_asked"])
        share = money(money(p["price"]) * r["percent"] / 100)
        limit = min(share, money(r["most"]))
        text = f"المبلغ المطلوب {sar(asked)}، و{r['percent']}% من سعر المنتج {sar(share)}، فالحد {sar(limit)}"
        facts = {"asked": float(asked), "limit": float(limit)}
        if asked > limit:
            facts["over"] = float(asked - limit)
            return result(OVER, f"{text}، والمبلغ يتجاوز الحد بمقدار {sar(asked - limit)}.", p["id"], **facts)
        return result(UNDER, text + ("، والمبلغ يساوي الحد تمامًا، فيُعد ضمنه." if asked == limit else "، والمبلغ ضمن الحد."), p["id"],
                      **facts)

    def earlier(t) -> list:
        """The tickets of the same account on the same invoice and product received before this one, in the days of
        GSR-7. The day of the ticket is the first of those days."""
        received, days = t["received_at"], rule("GSR-7")["days"]
        found = [o for o in d()["sv_tickets"].values()
                 if o["id"] != t["id"] and t.get("invoice_id")
                 and all(o.get(k) == t.get(k) for k in ("account_id", "invoice_id", "product_id"))
                 and (o["received_at"], o["id"]) < (received, t["id"]) and days_between(o["received_at"], received) < days]
        return sorted(found, key=lambda o: (o["received_at"], o["id"]))

    def m_escalation(t, before: list, limit: str) -> dict:
        r, n = rule("GSR-7"), len(before) + 1
        parts = []
        if n >= r["tickets"]:
            which = f"البلاغ {ORDINALS[n]}" if n in ORDINALS else f"البلاغ رقم {n}"
            parts.append(f"هذا هو {which} عن المنتج نفسه خلال {counted(r['days'], 'يوم')}، بعد {joined(o['id'] for o in before)}.")
        if limit == OVER:
            parts.append("المبلغ المطلوب يتجاوز حد التعويض.")
        if parts:
            return result(ESCALATE, " ".join(parts), *(o["id"] for o in before), tickets=n)
        return result(NO_CASE, "لا تنطبق حالة من الحالات المسجلة، وتبقى الحالات الواردة في النص لقراءة القارئ.", tickets=n)

    def covered(t) -> list:
        """The kinds of request the registered one already takes in: itself, a question and a complaint, the refund of a
        return, the replacement of the registered part in a repair, and a compensation whose sum is registered."""
        kinds = {t["kind"], INQUIRY, COMPLAINT}
        if t["kind"] in RETURNS:
            kinds.update(RETURNS)
        if t["kind"] == REPAIR and t.get("part"):
            kinds.add(REPLACEMENT)
        if t.get("amount_asked") is not None:
            kinds.add(COMPENSATION)
        return [k for k in KINDS if k in kinds]

    def whole(t: dict) -> dict:
        account, p, invoice, before = account_of(t), product_of(t), invoice_of(t), earlier(t)
        warranty, limit = m_warranty(t), m_limit(t)
        by_rule = {"GSR-1": warranty, "GSR-2": m_cause(t), "GSR-3": m_return(t), "GSR-4": m_cost(t, warranty["standing"]),
                   "GSR-5": m_visit(t), "GSR-6": limit, "GSR-7": m_escalation(t, before, limit["standing"]), "GSR-8": m_answer(t)}
        measures = [{"rule": k, "title": rule(k)["title"], "standing": m["standing"], "sentence": m["sentence"],
                     "source": "، ".join([t["id"], *m["source"]]), "facts": m["facts"]} for k, m in by_rule.items()]
        return {**received_only(t, DRAFTS), "added_by_the_company": {
            "day_of_the_review": ar_date(today()),
            "account": {k: account.get(k) for k in ("id", "name", "category", "salutation")},
            "received_written_out": ar_time(t["received_at"]),
            "product": {k: p[k] for k in ("id", "model", "name", "category", "price")},
            "invoice": None if invoice is None else {k: v for k, v in invoice.items() if k != "account_id"},
            "kinds": list(KINDS),
            "kinds_the_registered_one_covers": covered(t),
            "issues": list(ISSUES),
            "rule_measures": measures,
            "standing_by_rule": {m["rule"]: m["standing"] for m in measures},
            "earlier_tickets": [{"ticket": o["id"], "received_on": o["received_at"][:10], "status": o["status"]} for o in before],
        }}

    def record_as_held(ident: str) -> dict | None:
        prefix = ident.split("-")[0]
        if prefix == "GST":
            t = d().get("sv_tickets", {}).get(ident)
            return as_held(t, DRAFTS) if t else None
        if prefix in STORES:
            return d().get(STORES[prefix], {}).get(ident)
        find = {"GMP": counterparty_of, "GME": employee_of, "GMC": entity_of, "GMD": department_of}.get(prefix)
        return find(d(), ident) if find else None

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/service-rules", "get_service_rules", "قراءة لائحة خدمات ما بعد البيع GSR-1 إلى GSR-8",
         "تقرأ القواعد الثماني التي تُطابق عليها بلاغات العملاء. لكل قاعدة رقمها وعنوانها ونصها، ومعها الأرقام التي يحسب بها النظام: "
         "مدد الضمان في GSR-1، ومدتا الاسترجاع في GSR-3، ورسوم المعاينة في GSR-4، وأيام العمل لكل فئة من العملاء في GSR-5، ونسبة "
         "حد التعويض ومبلغه في GSR-6، وعدد البلاغات والأيام في GSR-7، وموعد الرد الأول في GSR-8. لا تطابق بلاغًا، فذلك في قراءة "
         "البلاغ مع نتيجة المطابقة. للقراءة فقط، ولا تغيّر أي سجل.")
    def get_service_rules():
        items = list(d().get("sv_rules", {}).values())
        return listing(items, sentence=f"عدد قواعد لائحة خدمات ما بعد البيع {len(items)}، من {items[0]['id']} إلى {items[-1]['id']}.")

    @reg(app, "get", "/service-products", "list_service_products", "قائمة منتجات نسماف وأسعارها ومدد ضمانها",
         "تعرض منتجات نسماف التي تشملها خدمات ما بعد البيع: الرقم والطراز والاسم والفئة (وحدة تكييف أو جهاز متنقل أو قطعة غيار أو "
         "مادة استهلاكية) والسعر شاملًا الضريبة والصافي ومدة الضمان. للقراءة فقط، ولا تغيّر أي سجل.")
    def list_service_products():
        items = list(d().get("sv_products", {}).values())
        return listing(items, sentence=f"عدد المنتجات في القائمة {len(items)}.")

    @reg(app, "get", "/tickets", "list_tickets", "قائمة بلاغات العملاء",
         "تعرض البلاغات كما وردت: الرقم والعميل وقناة الاستلام ووقته ونوع الطلب المسجل والفاتورة والمنتج والقطعة وحالة المنتج والمبلغ "
         "المطلوب والرد الأول والزيارة والحالة ونص العميل. يمكن التصفية بالعميل وبالحالة (مفتوح أو مغلق). لا تطابق البلاغات مع "
         "اللائحة، ولا تعرض مذكرات المعالجة المحفوظة، بل عددها في drafts_on_file. وإذا لم يوجد بلاغ مطابق عادت قائمة فارغة وجملة "
         "توضح ذلك. للقراءة فقط، ولا تغيّر أي سجل.")
    def list_tickets(account_id: str | None = Query(None, description="رقم العميل لعرض بلاغاته وحدها، مثل GSC-000."),
                     status: str | None = Query(None, description="الحالة: " + " أو ".join(STATUSES) + ".")):
        who, wanted = (account_id or "").strip().upper(), (status or "").strip()
        items = [received_only(t, DRAFTS) for t in d().get("sv_tickets", {}).values()
                 if (not who or t["account_id"] == who) and (not wanted or t["status"] == wanted)]
        return listing(items, sentence=f"عدد البلاغات في القائمة {len(items)}." if items else "لا يوجد بلاغ مطابق.")

    @reg(app, "get", "/tickets/{ticket_id}", "get_ticket", "قراءة بلاغ واحد كما ورد",
         "تقرأ بلاغًا واحدًا كما ورد: الرقم، والعميل (GSC-)، وقناة الاستلام (هاتف أو بريد إلكتروني أو تطبيق محادثة أو نموذج الموقع)، "
         "ووقت الاستلام، ونوع الطلب المسجل، والفاتورة (GSO-)، والمنتج (GSM-)، والقطعة أو null، وحالة المنتج، والمبلغ المطلوب أو "
         "null، ووقت الرد الأول وتاريخ الزيارة أو null، والحالة. وفي message نص العميل، وفي البلاغ الهاتفي ما كتبه موظف استقبال "
         "البلاغات نقلًا عنه. لا تطابق البلاغ مع اللائحة. وإذا كان الرقم غير مسجل عاد الرد 404 مع ذكر الرقم. للقراءة فقط، ولا "
         "تغيّر أي سجل.")
    def get_ticket(ticket_id: str = tid_p):
        return received_only(ticket_or_404(ticket_id), DRAFTS)

    @reg(app, "get", "/tickets/{ticket_id}/review", "get_ticket_review", "قراءة بلاغ واحد مع نتيجة مطابقته",
         "تقرأ البلاغ كاملًا وتطابق ما سُجل فيه مع لائحة خدمات ما بعد البيع. بعد البلاغ كما ورد تعطي added_by_the_company: تاريخ "
         "العمل، والعميل وفئته (" + " أو ".join(CUSTOMER_CATEGORIES) + ") وصيغة مخاطبته، والمنتج، والفاتورة (أو null إذا كانت غير "
         "مسجلة أو باسم عميل آخر)، وقائمة أنواع الطلب، والأنواع التي يشملها النوع المسجل، وقائمة أنواع الملاحظة. وفي rule_measures "
         "نتيجة كل قاعدة من GSR-1 إلى GSR-8 (" + "، ".join(MARKS) + ")، ومعها جملة تبين التاريخ أو المبلغ والحد والمصدر والأرقام. "
         "وفي earlier_tickets البلاغات السابقة عن الفاتورة والمنتج نفسيهما خلال المدة في GSR-7. وإذا وقع الرقم على الحد تمامًا بينت "
         "الجملة في أي جانب يُعد. لا يقرأ النظام نص العميل، ولا يحدد سبب العطل، ولا يذكر اسم العميل الآخر. وإذا كان الرقم غير مسجل "
         "عاد الرد 404 مع ذكر الرقم. للقراءة فقط، ولا ترسل ردًا ولا تحجز زيارة ولا تقبل طلبًا.")
    def get_ticket_review(ticket_id: str = tid_p):
        return whole(ticket_or_404(ticket_id))

    @reg(app, "get", "/records/read", "read_service_records", "قراءة سجلات خدمة العملاء بأرقامها كما هي محفوظة",
         "تقرأ حتى 40 سجلًا بأرقامها كما يحفظها النظام، بلا مطابقة وبلا مسودات: البلاغات (GST-)، وفواتير البيع (GSO-)، وقواعد اللائحة "
         "(GSR-)، والعملاء (GSC-)، والمنتجات (GSM-)، والجهات المتعاملة (GMP-)، والموظفون (GME-)، وشركات المجموعة (GMC-)، والإدارات "
         "(GMD-). لكل سجل رقمه ونوعه ومحتواه. والأرقام غير المسجلة تُذكر في not_held وتُقرأ بقية السجلات. للقراءة فقط، ولا تغيّر "
         "أي سجل.")
    def read_service_records(ids: str = Query(..., min_length=1, description=(
            "الأرقام المطلوبة، تفصل بينها فاصلة أو مسافة، مثل: GST-0000, GSO-0000, GSR-5."))):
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
        sentence = f"عدد السجلات المقروءة {len(items)}." + (f" أرقام غير مسجلة: {'، '.join(missing)}." if missing else "")
        return listing(items, not_held=missing, sentence=sentence)

    @reg(app, "get", "/tickets/{ticket_id}/reviews", "list_ticket_reviews", "قائمة مذكرات المعالجة المحفوظة لبلاغ واحد",
         "تعرض كل مذكرات المعالجة المحفوظة لبلاغ واحد بترتيب حفظها. لكل مذكرة رقم النسخة ومن أعدها ووقت الحفظ والصفوف (القاعدة وما "
         "تبينه السجلات والمصدر والنتيجة) وأنواع الطلب والاقتراح والملخص وملاحظات القارئ ومسودة الرد على العميل. كل مذكرة مسودة "
         "لمسؤول خدمة العملاء وليست قرارًا، ولم يُرسل شيء منها إلى العميل. وإذا لم يُحفظ شيء عادت قائمة فارغة وجملة توضح ذلك. وإذا "
         "كان الرقم غير مسجل عاد الرد 404 مع ذكر الرقم. للقراءة فقط، ولا تغيّر أي سجل.")
    def list_ticket_reviews(ticket_id: str = tid_p):
        t = ticket_or_404(ticket_id)
        items = t.get(DRAFTS_FIELD, [])
        return listing(items, ticket_id=t["id"], sentence=(
            f"عدد مذكرات المعالجة المحفوظة للبلاغ {t['id']}: {len(items)}." if items else
            f"لا توجد مذكرة معالجة محفوظة للبلاغ {t['id']}."))

    @reg(app, "post", "/tickets/{ticket_id}/reviews", "save_ticket_review", "حفظ مذكرة معالجة البلاغ لمسؤول خدمة العملاء (مسودة)",
         "تحفظ مذكرة معالجة بلاغ واحد مسودة: صف لكل قاعدة، فيه القاعدة وما تبينه السجلات والمصدر والنتيجة (" + "، ".join(MARKS)
         + "). ومعها أنواع الطلب (" + "، ".join(KINDS) + ")، والاقتراح (" + "؛ ".join(PROPOSALS) + ")، والملخص، وملاحظات القارئ "
         "اختياريًا، ومسودة الرد على العميل. تُحفظ المسودة برقم نسخة ومن أعدها ووقت الحفظ، وتبقى النسخ السابقة. لا ترسل الرد، ولا "
         "تحجز زيارة، ولا تقبل إصلاحًا ولا استبدالًا ولا استرجاعًا ولا تعويضًا، ولا تغلق البلاغ، ويبقى البلاغ كما ورد. وإذا كانت "
         "النتيجة أو نوع الطلب أو الاقتراح خارج القائمة، أو خلت الصفوف، عاد الرد 422. وإذا كان رقم البلاغ غير مسجل عاد الرد 404. وفي "
         "الحالتين لا يُحفظ شيء.")
    def save_ticket_review(body: Review, ticket_id: str = tid_p):
        t = ticket_or_404(ticket_id)
        payload = {"ticket_id": t["id"], "rows": [x.model_dump() for x in body.rows], "kinds": list(dict.fromkeys(body.kinds)),
                   "proposal": body.proposal, "summary": body.summary, "customer_reply": body.customer_reply}
        if body.findings is not None:
            payload["findings"] = [x.model_dump() for x in body.findings]
        v = st.add_draft(t, DRAFTS_FIELD, payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "ticket_id": t["id"], "draft": v,
                "message": f"حُفظت النسخة {v['version']} من مذكرة معالجة البلاغ {t['id']} مسودة. وبقي البلاغ كما ورد، ولم يُرسل رد إلى "
                           "العميل."}

    return app

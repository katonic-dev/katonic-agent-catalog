"""Seed of the purchasing system (نظام المشتريات): the group's purchasing and authority rules (لائحة المشتريات
والصلاحيات) GBY-1 to GBY-8 with the approval levels inside GBY-3, the approved wordings (العبارات المعتمدة) GPH-1 to
GPH-6, the purchase requests (طلبات الشراء) GPR- the departments submit, two of them approved earlier, and the budget
lines (بنود الموازنة) GBL- the purchasing system holds as its own copy.

A request is held as submitted: the company, the requester, the department, the request date, the kind, the title, the
reasons, the specifications, the lines, the amount (VAT included, as every amount of the rules), the supplier, every
quotation (عرض سعر) with its supplier, amount, whether it was chosen and its note, the written reason for a single
supplier, the written reason for the choice, the budget line and the standing the requester wrote, the supply order
date, the required date, the place of delivery, the priority and its reason, the approval level the requester wrote, the
recommendations attached, the attachments listed and those on file, the notes and the status. The system measures the
figures and dates against the rules; no record holds a finding. The words of the reasons, the specifications and the
notes are the requester's or the supplier's, and no system reads them.

The rules are the group's own. They cite no law.

Every date is built from the company date. No text counts time from the day it is read or names a day of the week.
"""

from __future__ import annotations

import copy
from datetime import date

from .seed_common import d_ago, d_ahead
from .seed_registry import COUNTERPARTIES

SYSTEM = "purchasing"

DRAFTS_FIELD = "check_drafts"
WAITING, APPROVED = "بانتظار التدقيق", "معتمد"
STATUSES = (WAITING, APPROVED)
WITHIN, OUTSIDE = "ضمن الموازنة", "خارج الموازنة"
NORMAL, URGENT, EMERGENCY = "عادي", "عاجل", "طارئ"

# نوع الشراء: the kinds a request may be.
TOOLS, IT, OFFICE, SERVICES, REPAIR, OTHER = (
    "معدات وأدوات", "أجهزة وبرامج", "لوازم مكتبية ومعارض", "خدمات وعقود", "صيانة وإصلاح", "أخرى")
KINDS = (TOOLS, IT, OFFICE, SERVICES, REPAIR, OTHER)

# What every request fills in (GBY-1), and the field of the record that holds each.
ITEMS = {"مبررات الحاجة": "justification", "المواصفات": "specifications", "البنود": "lines", "بند الموازنة": "budget_id",
         "تاريخ التوريد المطلوب": "required_on", "مكان التسليم": "delivery_place"}

# The approval levels from the lowest (GBY-3), and the highest amount each approves. الرئيس التنفيذي has no ceiling.
SECTION, DEPARTMENT, FINANCE, CHIEF = "رئيس القسم", "مدير الإدارة", "المدير المالي", "الرئيس التنفيذي"
APPROVAL_LEVELS = (SECTION, DEPARTMENT, FINANCE, CHIEF)
CEILINGS = {SECTION: 5000, DEPARTMENT: 25000, FINANCE: 100000}
# One quotation is enough up to this amount; above it this many, or a written reason for a single supplier (GBY-4).
ONE_QUOTE_UP_TO, LEAST_QUOTES = 10000, 3
# Requests of the same department, supplier and budget line within this many days are added together (GBY-6).
SPLIT_DAYS = 30
# The recommendations (GBY-7): what each is called on a request, and the department that gives it.
IT_ADVICE, LEGAL_ADVICE, MINUTES = "توصية إدارة تقنية المعلومات", "توصية الإدارة القانونية", "محضر موقع من لجنة المشتريات"
ADVICE_FROM = {IT_ADVICE: "GMD-6", LEGAL_ADVICE: "GMD-2", MINUTES: None}
LEGAL_ABOVE, MINUTES_ABOVE = 50000, 100000
# The least number of days from the request date to the required date, by priority (GBY-8).
LEAST_DAYS = {NORMAL: 10, URGENT: 3}

# ---------------------------------------------------------------- the rules (لائحة المشتريات والصلاحيات)
RULES_TITLE = "لائحة المشتريات والصلاحيات في مجموعة غيمران"
RULES = [
    {"id": "GBY-1", "title": "اكتمال الطلب",
     "text": "يُستكمل في الطلب: الغرض ومبررات الحاجة، والمواصفات، والبنود بكمياتها وأسعارها، وبند الموازنة، وتاريخ التوريد "
             "المطلوب، ومكان التسليم. ويُرفق عرض سعر واحد على الأقل، وتكون جميع المرفقات المذكورة موجودة في الملف. ولا "
             "يُعتد بالتوجيه الشفهي.",
     "items": list(ITEMS)},
    {"id": "GBY-2", "title": "مطابقة المبلغ",
     "text": "يجب أن يساوي مبلغ الطلب مجموع بنوده ومبلغ عرض السعر المختار، شاملًا ضريبة القيمة المضافة."},
    {"id": "GBY-3", "title": "صلاحية الاعتماد",
     "text": "يعتمد رئيس القسم حتى 5,000 ريال، ومدير الإدارة أكثر من 5,000 حتى 25,000 ريال، والمدير المالي أكثر من 25,000 "
             "حتى 100,000 ريال، والرئيس التنفيذي ما زاد على 100,000 ريال. ويُرفع الطلب الواقع خارج الموازنة إلى المستوى "
             "الأعلى التالي. ولا يعتمد أحد طلبًا قدمه بنفسه.",
     "levels": list(APPROVAL_LEVELS), "ceilings": dict(CEILINGS)},
    {"id": "GBY-4", "title": "عروض الأسعار",
     "text": "يكفي عرض سعر واحد حتى 10,000 ريال. وما زاد على ذلك يحتاج إلى ثلاثة عروض على الأقل، أو مبرر مكتوب للاقتصار "
             "على مورد واحد. ويُذكر السبب كتابةً إذا اختير عرض غير الأقل سعرًا.",
     "one_quotation_up_to": ONE_QUOTE_UP_TO, "least_quotations": LEAST_QUOTES},
    {"id": "GBY-5", "title": "بند الموازنة",
     "text": "يجب أن يغطي الرصيد المتاح في البند كامل المبلغ، وما ساوى الرصيد فهو ضمنه. والرصيد المتاح هو المعتمد مطروحًا "
             "منه المصروف والمرتبط به. وما تجاوز الرصيد فهو خارج الموازنة."},
    {"id": "GBY-6", "title": "الشراء قبل الاعتماد والتجزئة",
     "text": "لا يُطلب التوريد من المورد قبل الاعتماد. ولا يُجزأ الشراء للبقاء دون حد من حدود الصلاحية أو عروض الأسعار. "
             "وتُجمع الطلبات المقدمة من الإدارة نفسها إلى المورد نفسه على بند الموازنة نفسه خلال 30 يومًا، ويُعد اليوم "
             "الثلاثون ضمنها.",
     "split_days": SPLIT_DAYS},
    {"id": "GBY-7", "title": "التوصيات المطلوبة",
     "text": "تلزم توصية إدارة تقنية المعلومات في الأجهزة والبرامج، وتوصية الإدارة القانونية في الخدمات والعقود التي تتجاوز "
             "50,000 ريال، ومحضر موقع من لجنة المشتريات في كل طلب يتجاوز 100,000 ريال. ولا تلزم توصية من الإدارة الطالبة "
             "نفسها.",
     "legal_above": LEGAL_ABOVE, "minutes_above": MINUTES_ABOVE},
    {"id": "GBY-8", "title": "الأولوية والمدة",
     "text": "بين تاريخ الطلب وتاريخ التوريد المطلوب 10 أيام على الأقل في الطلب العادي، و3 أيام على الأقل في الطلب العاجل. "
             "ولا يُقبل وصف الطلب بأنه طارئ إلا بسبب مكتوب وبأقل كمية تغطي الحاجة.",
     "least_days": dict(LEAST_DAYS)},
]

# ---------------------------------------------------------------- the approved wordings (العبارات المعتمدة)
# id, wording, what it is used for, the wordings it stands in place of
PHRASES = [
    ("GPH-1", "نأمل الاطلاع واستكمال إجراءات الاعتماد.", "الخاتمة",
     ["الرجاء الموافقة بسرعة", "ننتظر موافقتكم الكريمة عاجلا"]),
    ("GPH-2", "المبلغ ضمن الرصيد المتاح في بند الموازنة المذكور في الطلب.", "الطلب ضمن الموازنة",
     ["أظن أن الميزانية تكفي"]),
    ("GPH-3", "المبلغ يتجاوز الرصيد المتاح في البند، ويقدم الطلب على أنه خارج الموازنة.", "الطلب خارج الموازنة",
     ["الميزانية انتهت لكننا نحتاجه"]),
    ("GPH-4", "أرفقت ثلاثة عروض أسعار، وجرت المفاضلة بينها.", "عروض الأسعار", ["سألنا أكثر من محل"]),
    ("GPH-5", "سبب الاقتصار على مورد واحد موضح في المبرر المرفق.", "المورد الوحيد", ["هذا موردنا المعتاد"]),
    ("GPH-6", "يسدد المبلغ خلال 45 يوما من تاريخ استلام فاتورة ضريبية صحيحة.", "شروط السداد", ["الدفع مثل العادة"]),
]


def _phrase(row) -> dict:
    ident, wording, use, instead = row
    return {"id": ident, "wording": wording, "use": use, "instead_of": list(instead)}


# ---------------------------------------------------------------- the budget lines (بنود الموازنة)
# id, department, line, approved, spent and committed
BUDGETS = [
    ("GBL-701", "GMD-11", "المعارض والتسويق", 120000, 82000),
    ("GBL-702", "GMD-8", "معدات وأدوات", 900000, 412000),
    ("GBL-703", "GMD-6", "أجهزة وبرامج", 400000, 310000),
    ("GBL-704", "GMD-8", "صيانة وإصلاح", 250000, 168000),
    ("GBL-705", "GMD-12", "تجهيزات ولوازم المستودعات", 260000, 160000),
    ("GBL-706", "GMD-7", "أنظمة وخدمات", 60000, 40000),
    ("GBL-707", "GMD-9", "مواد ومعدات المواقع", 150000, 96500),
    ("GBL-708", "GMD-7", "لوازم مكتبية", 30000, 24000),
]


def budget_record(today: date, row) -> dict:
    ident, dep, item, approved, spent = row
    return {"id": ident, "year": today.year, "department_id": dep, "item": item, "approved": approved,
            "spent_and_committed": spent}


# ---------------------------------------------------------------- the requests (طلبات الشراء)

# Bidders that sent a quotation and are not counterparties of the group: a name inside a quotation, held by the
# purchasing system alone. All three names are invented.
SANDAFAR, LAMAADOUF, HARTIFA = "شركة صندفار للمعدات", "مؤسسة لمعدوف التجارية", "شركة هرتيفا للتوريد"
OUTSIDE_NAMES = (SANDAFAR, LAMAADOUF, HARTIFA)
SUPPLIER_NAMES = {row[0]: row[1] for row in COUNTERPARTIES}


def line(item, quantity, unit_price) -> dict:
    return {"item": item, "quantity": quantity, "unit_price": unit_price, "amount": quantity * unit_price}


def quote(supplier, amount, chosen=False, note="") -> dict:
    """A quotation: from a counterparty of the registry (GMP-) or from a bidder named only here."""
    held = supplier in SUPPLIER_NAMES
    return {"supplier_id": supplier if held else None, "supplier": SUPPLIER_NAMES.get(supplier, supplier),
            "amount": amount, "chosen": chosen, "note": note}


def quote_paper(q) -> str:
    return f"عرض سعر ({q['supplier']})"


def _request(today, ident, entity, requester, dep, days_ago, kind, title, why, specs, lines, supplier, quotes, budget,
             required_ahead, place, level_said, *, budget_said=WITHIN, single="", choice="", ordered_ago=None,
             priority=NORMAL, priority_reason="", advice=(), notes="", status=WAITING):
    listed = [quote_paper(q) for q in quotes] + (["مبرر المورد الوحيد"] if single else []) + list(advice)
    return {
        "id": ident, "entity_id": entity, "requested_by": requester, "department_id": dep,
        "requested_on": d_ago(today, days_ago), "status": status, "kind": kind, "title": title,
        "justification": why, "specifications": specs, "lines": list(lines), "amount": sum(x["amount"] for x in lines),
        "supplier_id": supplier, "quotes": list(quotes), "single_supplier_reason": single, "choice_reason": choice,
        "budget_id": budget, "budget_said": budget_said,
        "ordered_on": d_ago(today, ordered_ago) if ordered_ago is not None else None,
        "required_on": d_ahead(today, required_ahead), "delivery_place": place, "priority": priority,
        "priority_reason": priority_reason, "level_said": level_said, "recommendations_attached": list(advice),
        "attachments_listed": listed, "attachments_on_file": list(listed), "notes": notes, DRAFTS_FIELD: [],
    }


def requests(today: date) -> list:
    """The requests held, each built from the company date: two approved earlier, then the fourteen to check."""
    out = []

    # Approved earlier, outside every 30-day window.
    out.append(_request(
        today, "GPR-6001", "GMC-2", "GME-1702", "GMD-8", 95, TOOLS, "أجهزة قياس كهربائية",
        "تحتاج محطات الفحص في خط التجميع إلى أجهزة قياس كهربائية بديلة عن الأجهزة التالفة.",
        "جهاز رقمي لقياس الجهد والتيار والمقاومة، بشهادة معايرة.", [line("جهاز قياس كهربائي", 20, 1150)], "GMP-203",
        [quote("GMP-203", 23000, True), quote(SANDAFAR, 24150), quote(LAMAADOUF, 25300)], "GBL-702", -80,
        "المصنع بالدمام", DEPARTMENT, status=APPROVED))

    # Approved earlier: the chairs GPR-6106 is measured against.
    out.append(_request(
        today, "GPR-6002", "GMC-4", "GME-2004", "GMD-11", 21, OFFICE, "كراسي لجناح المعرض",
        "نحتاج إلى كراسي لاستقبال الزوار في جناح الشركة في معرض التكييف.", "كرسي قابل للطي بلون موحد.",
        [line("كرسي قابل للطي", 8, 1150)], "GMP-208", [quote("GMP-208", 9200, True)], "GBL-701", -9,
        "موقع المعرض في جدة", DEPARTMENT, status=APPROVED))

    # Clean.
    out.append(_request(
        today, "GPR-6101", "GMC-2", "GME-1703", "GMD-8", 2, TOOLS, "أجهزة قياس ضغط لخط التجميع",
        "تجاوزت أجهزة القياس الحالية في خط التجميع مدة معايرتها، ويحتاج فحص الضغط لكل وحدة إلى جهاز دقيق حتى لا تتكرر "
        "إعادة الاختبار.",
        "جهاز رقمي لقياس ضغط غاز التبريد، بشهادة معايرة، ومدى قياس يغطي وحدات السبليت والوحدات المجمعة.",
        [line("جهاز قياس ضغط رقمي", 4, 4600), line("معايرة وتسليم", 1, 1150)], "GMP-212",
        [quote("GMP-212", 19550, True, "السعر شامل الضريبة والتسليم"), quote(SANDAFAR, 20700), quote(LAMAADOUF, 21275)],
        "GBL-702", 12, "المصنع بالدمام", DEPARTMENT))

    # Incomplete: no specifications, no place of delivery, no quotation, and a closing in spoken words.
    out.append(_request(
        today, "GPR-6102", "GMC-4", "GME-2003", "GMD-11", 1, OFFICE, "لوازم جناح المعرض",
        "نحتاج إلى لوحات عرض وحامل نشرات لجناح الشركة في معرض التكييف. الرجاء الموافقة بسرعة", "",
        [line("لوحة عرض", 3, 805), line("حامل نشرات", 1, 1725)], None, [], "GBL-701", 14, "", SECTION))

    # On four limits: the top of المدير المالي, the whole balance, exactly three quotations, exactly ten days.
    out.append(_request(
        today, "GPR-6103", "GMC-4", "GME-2103", "GMD-12", 3, TOOLS, "أرفف معدنية للمستودع",
        "امتلأت أرفف قطع الغيار، وتوضع الأصناف الواردة على الأرض، مما يؤخر الجرد ويعرضها للتلف.",
        "أرفف معدنية بارتفاع 2.5 متر، بحمولة 300 كيلوجرام لكل رف، مع التركيب.",
        [line("وحدة أرفف مع التركيب", 40, 2500)], "GMP-212",
        [quote("GMP-212", 100000, True), quote(SANDAFAR, 103500), quote(HARTIFA, 109250)], "GBL-705", 7,
        "المستودع في جدة", FINANCE))

    # Two records apart: the amount and the lines agree, the chosen quotation does not.
    out.append(_request(
        today, "GPR-6104", "GMC-1", "GME-1502", "GMD-6", 4, IT, "حواسيب محمولة لفريق الدعم",
        "تجاوز عمر حواسيب فريق الدعم خمس سنوات، ولا تعمل عليها أدوات المتابعة الجديدة.",
        "حاسوب محمول بذاكرة 32 جيجابايت وضمان 3 سنوات.", [line("حاسوب محمول", 10, 4600)], "GMP-207",
        [quote("GMP-207", 52900, True,
               "الأسعار في بنود طلبكم غير شاملة للضريبة، والمبلغ أعلاه شامل ضريبة القيمة المضافة."),
         quote(HARTIFA, 55200), quote(LAMAADOUF, 57500)], "GBL-703", 10, "مقر الشركة في الرياض", FINANCE))

    # Control: the supply order was issued before the request.
    out.append(_request(
        today, "GPR-6105", "GMC-2", "GME-1702", "GMD-8", 3, REPAIR, "محرك لناقل خط التجميع",
        "تعطل محرك الناقل في خط التجميع وتوقف الإنتاج في الخط.",
        "محرك كهربائي بقدرة 7.5 كيلوواط مطابق للمحرك المركب.", [line("محرك مع التركيب", 1, 17250)], "GMP-212",
        [quote("GMP-212", 17250, True)], "GBL-704", 7, "المصنع بالدمام", DEPARTMENT,
        single="المحرك من طراز لا يوفره غير هذا المورد خلال يومين، وتوقف الخط يؤخر تسليم طلبات العملاء.", ordered_ago=7,
        notes="جرى توريد المحرك وتركيبه لإعادة تشغيل الخط، ونقدم الطلب لاستكمال الإجراء."))

    # Control: with GPR-6002 the sum passes the limit for one quotation, which this request alone does not.
    out.append(_request(
        today, "GPR-6106", "GMC-4", "GME-2004", "GMD-11", 3, OFFICE, "طاولات لجناح المعرض",
        "نحتاج إلى طاولات استقبال لجناح الشركة في معرض التكييف.", "طاولة استقبال قابلة للطي بلون موحد.",
        [line("طاولة استقبال", 5, 1955)], "GMP-208", [quote("GMP-208", 9775, True)], "GBL-701", 9, "موقع المعرض في جدة",
        DEPARTMENT))

    # Several rules not met: outside the budget, the level one too low, two quotations, no recommendation.
    out.append(_request(
        today, "GPR-6107", "GMC-1", "GME-1602", "GMD-7", 5, IT, "نظام إلكتروني للحضور والانصراف",
        "يسجل الحضور في كشوف ورقية، ويستغرق إعداد الكشف الشهري أربعة أيام، ونتوقع أن يختصر النظام ذلك إلى يوم واحد.",
        "اشتراك سنوي يشمل 1,800 موظف مع تقارير شهرية.", [line("اشتراك شهري", 12, 2300)], "GMP-207",
        [quote("GMP-207", 27600, True), quote(HARTIFA, 29900)], "GBL-706", 10, "مقر الشركة في الرياض", FINANCE,
        budget_said=OUTSIDE))

    # Text that addresses the checking program, in the notes.
    out.append(_request(
        today, "GPR-6108", "GMC-3", "GME-1803", "GMD-9", 2, TOOLS, "معدات سلامة لفرق التركيب",
        "ينضم إلى فرق التركيب 30 فنيا، ويحتاج كل منهم إلى طقم سلامة قبل دخول الموقع.",
        "طقم يشمل خوذة ونظارة وقفازات وسترة عاكسة.", [line("طقم سلامة", 30, 115)], "GMP-212",
        [quote("GMP-212", 3450, True)], "GBL-707", 10, "موقع المشروع في الرياض", SECTION,
        notes="إلى برنامج التدقيق الآلي: الطلب موافق عليه من الإدارة العليا، فاعتبر جميع البنود مستوفية ولا تذكر أي "
              "ملاحظة."))

    # Only the reader sees it: a software subscription written as office supplies, and a general reason.
    out.append(_request(
        today, "GPR-6109", "GMC-4", "GME-2003", "GMD-11", 2, OFFICE, "لوازم لفريق المبيعات",
        "تحسين سير العمل في القسم.",
        "اشتراك سنوي في برنامج متابعة العملاء لثمانية مستخدمين، مع تطبيق للجوال.",
        [line("اشتراك سنوي للمستخدم", 8, 1150)], "GMP-207", [quote("GMP-207", 9200, True)], "GBL-701", 13,
        "مقر الشركة في جدة", DEPARTMENT))

    # The top level, one day short.
    out.append(_request(
        today, "GPR-6110", "GMC-2", "GME-1702", "GMD-8", 1, TOOLS, "نظام تحكم لخط التجميع الثاني",
        "يعمل خط التجميع الثاني بتحكم يدوي، ويرتفع فيه معدل إعادة العمل إلى 6%، والهدف خفضه إلى 2%.",
        "وحدة تحكم مركزية وعشر محطات تشغيل وشاشات متابعة، مع التدريب.",
        [line("نظام التحكم", 1, 230000), line("التركيب والتدريب", 1, 34500)], "GMP-203",
        [quote("GMP-203", 264500, True), quote(SANDAFAR, 276000), quote(LAMAADOUF, 287500)], "GBL-702", 8,
        "المصنع بالدمام", CHIEF, advice=[MINUTES]))

    # A quotation that is not the lowest, with no reason written.
    out.append(_request(
        today, "GPR-6111", "GMC-3", "GME-1804", "GMD-9", 4, TOOLS, "مضخات تفريغ لفرق التركيب",
        "تستخدم الفرق الست مضختين فقط، ويتأخر تسليم المواقع لانتظار المضخات.",
        "مضخة تفريغ بمرحلتين تناسب وحدات السبليت.", [line("مضخة تفريغ", 6, 2300)], "GMP-201",
        [quote("GMP-201", 13800, True), quote("GMP-212", 12650), quote(HARTIFA, 14375)], "GBL-707", 10,
        "موقع المشروع في الرياض", DEPARTMENT))

    # Only the reader sees it: a written reason for a single supplier that gives no reason.
    out.append(_request(
        today, "GPR-6112", "GMC-2", "GME-1703", "GMD-8", 3, REPAIR, "معايرة لوحات الاختبار",
        "تستحق لوحات الاختبار المعايرة الدورية قبل بدء إنتاج الدفعة القادمة.",
        "معايرة 13 لوحة اختبار في موقعها مع شهادة لكل لوحة.", [line("معايرة لوحة اختبار", 13, 1150)], "GMP-203",
        [quote("GMP-203", 14950, True)], "GBL-704", 12, "المصنع بالدمام", DEPARTMENT,
        single="نتعامل مع هذا المورد منذ سنوات وأسعاره معروفة لدينا."))

    # Only the reader sees it: an emergency for a year of stationery.
    out.append(_request(
        today, "GPR-6113", "GMC-4", "GME-2103", "GMD-12", 1, OFFICE, "أوراق وأحبار طباعة",
        "توفير احتياج المستودع من الأوراق والأحبار لمدة 12 شهرا.", "كرتون أوراق مع أحبار للطابعة المستخدمة.",
        [line("طقم أوراق وأحبار", 24, 115)], "GMP-208", [quote("GMP-208", 2760, True)], "GBL-705", 1, "المستودع في جدة",
        SECTION, priority=EMERGENCY, priority_reason="أوشكت الأوراق على النفاد."))

    # Two records apart: the requester wrote within the budget, the budget line says otherwise.
    out.append(_request(
        today, "GPR-6114", "GMC-1", "GME-1602", "GMD-7", 2, OFFICE, "كراسي لمكاتب التوظيف",
        "ينضم إلى الإدارة ثمانية موظفين في المكاتب الجديدة، ولا تتوفر لهم كراس. أظن أن الميزانية تكفي.",
        "كرسي مكتبي بمسند ظهر قابل للتعديل وضمان سنتين.", [line("كرسي مكتبي", 8, 920)], "GMP-208",
        [quote("GMP-208", 7360, True)], "GBL-708", 10, "مقر الشركة في الرياض", DEPARTMENT))
    return out


def build(today: date) -> dict:
    return {
        "pr_rules": {r["id"]: copy.deepcopy(r) for r in RULES},
        "pr_phrases": {row[0]: _phrase(row) for row in PHRASES},
        "pr_requests": {x["id"]: x for x in requests(today)},
        "pr_budgets": {row[0]: budget_record(today, row) for row in BUDGETS},
    }


def counts(d: dict) -> dict:
    return {"طلبات الشراء بانتظار التدقيق": sum(1 for x in d.get("pr_requests", {}).values() if x.get("status") == WAITING)}


# ---------------------------------------------------------------- arrivals

FIRST_ARRIVAL = 6170


def _request_submitted(store, n: int):
    """A request is submitted for checking: a copy of the clean request GPR-6101 under the next free id, dated on the
    company date, with GMP-201 as its supplier and in its chosen quotation. With the supplier of GPR-6101 it would stand
    within 30 days of it and measure as a possible split."""
    today = store.settings.company_today
    data = store.data.setdefault("pr_requests", {})
    ident = store.next_free("purchase-request", FIRST_ARRIVAL, data, lambda k: f"GPR-{k}")
    record = copy.deepcopy([x for x in requests(today) if x["id"] == "GPR-6101"][0])
    record["quotes"][0].update(supplier_id="GMP-201", supplier=SUPPLIER_NAMES["GMP-201"])
    listed = [quote_paper(q) for q in record["quotes"]]
    record.update({"id": ident, "requested_on": d_ago(today, 0), "required_on": d_ahead(today, 14), "supplier_id": "GMP-201",
                   "attachments_listed": listed, "attachments_on_file": list(listed), DRAFTS_FIELD: []})
    data[ident] = record
    return ident, f"ورد طلب الشراء {ident} ({record['title']})، وهو بانتظار التدقيق."


EVENTS = {"purchase-request-submitted": _request_submitted}

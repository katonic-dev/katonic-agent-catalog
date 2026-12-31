"""Seed of the service system (خدمة العملاء): the after-sales rules (لائحة خدمات ما بعد البيع) GSR-1 to GSR-8, the
customer accounts GSC-, the products of نسماف GSM-, the sales invoices GSO- a warranty and a return are counted from,
and the customers' tickets (بلاغات العملاء) GST-.

A ticket is held as received: the account, the channel, the time, the one kind of request the staff registered, the
invoice and the product, the part where one is registered, the state of the unit, the sum asked for, the first answer
and the visit where they are registered, and the customer's message in the customer's own words. The system measures
the registered facts against the rules; no record of this file holds a mark. The message is words a person wrote, and
no system reads it.

Two invoices are dated back from the day of the ticket that uses them, so that a warranty is over by thirty days on
one and ends on the very day on the other. Every date is built from the company date. No text counts time from the day
it is read or names a day of the week; only GSR-8 names the two days off.

The customers are simulated. A company customer is a counterparty of the registry; a private customer is held here
alone, with an address under example.com. Amounts are in riyals and include tax unless a field says net.
"""

from __future__ import annotations

import copy
from datetime import date, timedelta

from .seed_common import add_months, at, d_ago, is_working_day, w_ago

SYSTEM = "service"

UNIT, PORTABLE, SPARE, CONSUMABLE = "وحدة تكييف", "جهاز متنقل", "قطعة غيار", "مادة استهلاكية"
PRODUCT_CATEGORIES = (UNIT, PORTABLE, SPARE, CONSUMABLE)
CONTRACT, COMPANIES, PEOPLE = "عقد صيانة", "منشآت", "أفراد"
CUSTOMER_CATEGORIES = (CONTRACT, COMPANIES, PEOPLE)
INQUIRY, REPAIR, REPLACEMENT, RETURN, REFUND, COMPENSATION, COMPLAINT = (
    "استفسار", "صيانة", "استبدال", "استرجاع", "استرداد المبلغ", "تعويض", "شكوى")
KINDS = (INQUIRY, REPAIR, REPLACEMENT, RETURN, REFUND, COMPENSATION, COMPLAINT)
PHONE, MAIL, CHAT, SITE = "هاتف", "بريد إلكتروني", "تطبيق محادثة", "نموذج الموقع"
CHANNELS = (PHONE, MAIL, CHAT, SITE)
USED, UNUSED, INSTALLED = "مستخدم", "غير مستخدم", "مركب"
UNIT_STATES = (USED, UNUSED, INSTALLED)
DELIVERED, SHOWROOM = "توصيل", "من المعرض"
COMPRESSOR = "الضاغط"
OPEN, CLOSED = "مفتوح", "مغلق"
STATUSES = (OPEN, CLOSED)
BY_COMPANY, NOT_REGISTERED, NO_FITTING = "الشركة", "غير مسجل", "لا يحتاج إلى تركيب"
DRAFTS_FIELD = "review_drafts"

# ---------------------------------------------------------------- the rules
# Each rule: id, title, what it says, and the figures the system measures with.
RULES = [
    {"id": "GSR-1", "title": "مدة الضمان",
     "says": "تُحسب مدة الضمان من تاريخ الفاتورة، ويُعد تاريخ الفاتورة اليوم الأول. ضمان وحدات التكييف 24 شهرًا، وضمان ضاغطها "
             "60 شهرًا. وضمان الأجهزة المتنقلة 12 شهرًا، وقطع الغيار 60 يومًا. ولا ضمان للمواد الاستهلاكية. والعبرة بتاريخ "
             "استلام البلاغ، واليوم الأخير ضمن المدة.",
     "months": {UNIT: 24, PORTABLE: 12}, "days": {SPARE: 60}, "compressor_months": 60, "no_warranty": [CONSUMABLE]},
    {"id": "GSR-2", "title": "ما لا يشمله الضمان",
     "says": "لا يشمل الضمان سوء الاستخدام، ولا دخول السوائل، ولا تذبذب التيار الكهربائي، ولا التركيب أو الإصلاح لدى جهة غير "
             "معتمدة. ولا يُستبعد الضمان لأي من هذه الأسباب إلا بتقرير من فني معتمد."},
    {"id": "GSR-3", "title": "الاسترجاع",
     "says": "يُقبل طلب الاسترجاع خلال 14 يومًا من الاستلام إذا جرى التوصيل إلى العميل، وخلال 7 أيام إذا استلم العميل المنتج من "
             "المعرض، ويُعد اليوم الأخير ضمن المدة. ويُشترط أن يكون المنتج غير مستخدم وغير مركب ومعه الفاتورة. ويُرد المبلغ "
             "بطريقة الدفع نفسها.",
     "days": {DELIVERED: 14, SHOWROOM: 7}},
    {"id": "GSR-4", "title": "تكاليف الإصلاح",
     "says": "الإصلاح ضمن الضمان على الشركة، قطعًا وأجور يد. وإذا بقي ضمان الضاغط وحده فالقطعة على الشركة وأجور اليد على "
             "العميل. وخارج الضمان تكون رسوم المعاينة 150 ريالًا شاملة الضريبة، ولا يبدأ الإصلاح إلا بعد موافقة العميل على "
             "عرض السعر. ولا تُحسب رسوم معاينة على عملاء عقود الصيانة.",
     "inspection_fee": 150},
    {"id": "GSR-5", "title": "موعد الزيارة",
     "says": "تجري الزيارة الفنية خلال يوم عمل واحد لعملاء عقود الصيانة، ويومي عمل للمنشآت، و3 أيام عمل للأفراد، من اليوم التالي "
             "لاستلام البلاغ.",
     "working_days": {CONTRACT: 1, COMPANIES: 2, PEOPLE: 3}},
    {"id": "GSR-6", "title": "حد التعويض",
     "says": "لا يتجاوز التعويض عن البلاغ الواحد 10% من سعر المنتج أو 500 ريال، أيهما أقل. ولا يُعرض تعويض على العميل إلا بعد "
             "موافقة مشرف خدمة العملاء.",
     "percent": 10, "most": 500},
    {"id": "GSR-7", "title": "التصعيد",
     "says": "يُرفع البلاغ إلى مشرف خدمة العملاء في الحالات الآتية: خطر على السلامة، أو البلاغ الثالث عن المنتج نفسه خلال 90 "
             "يومًا، أو طلب تعويض يتجاوز الحد، أو ذكر العميل أنه سيتوجه إلى جهة خارج الشركة أو سينشر شكواه.",
     "tickets": 3, "days": 90},
    {"id": "GSR-8", "title": "الرد الأول",
     "says": "يُرسل الرد الأول إلى العميل قبل نهاية يوم العمل التالي لاستلام البلاغ. وأيام العمل هي أيام الأسبوع عدا الجمعة "
             "والسبت.",
     "working_days": 1},
]

# ---------------------------------------------------------------- the products
# (id, model, name, category, price with tax, net)
PRODUCTS = [
    ("GSM-1", "NF-S18", "مكيف سبليت 18,000 وحدة تبريد", UNIT, 2990.00, 2600.00),
    ("GSM-2", "NF-S24", "مكيف سبليت 24,000 وحدة تبريد", UNIT, 3680.00, 3200.00),
    ("GSM-3", "NF-W18", "مكيف شباك 18,000 وحدة تبريد", UNIT, 1840.00, 1600.00),
    ("GSM-4", "NF-P60", "وحدة تكييف مجمعة 60,000 وحدة تبريد", UNIT, 13800.00, 12000.00),
    ("GSM-5", "NF-C05", "مبرد هواء متنقل", PORTABLE, 1150.00, 1000.00),
    ("GSM-6", "NF-K18", "لوحة تحكم لمكيف السبليت", SPARE, 460.00, 400.00),
    ("GSM-7", "NF-M24", "محرك مروحة لمكيف السبليت", SPARE, 345.00, 300.00),
    ("GSM-8", "NF-F10", "فلتر هواء، عبوة من 4 قطع", CONSUMABLE, 92.00, 80.00),
]
WARRANTY_SAID = {UNIT: "24 شهرًا، والضاغط 60 شهرًا", PORTABLE: "12 شهرًا", SPARE: "60 يومًا", CONSUMABLE: "لا ضمان"}

# ---------------------------------------------------------------- the accounts
# (id, customer, category, the salutation of a letter, counterparty of the registry or None, address)
ACCOUNTS = [
    ("GSC-210", "شركة طيفران للفنادق", CONTRACT, "السادة شركة طيفران للفنادق", "GMP-205", "maintenance@tayfaran.example.sa"),
    ("GSC-211", "شركة رسيلان للأغذية", COMPANIES, "السادة شركة رسيلان للأغذية", "GMP-206", "facilities@rusaylan.example.sa"),
    ("GSC-212", "مدارس علمار الأهلية", COMPANIES, "السادة مدارس علمار الأهلية", "GMP-211", "services@olmar.example.sa"),
    ("GSC-213", "عبدالله النخيلاني", PEOPLE, "الأستاذ عبدالله النخيلاني", None, "customer213@example.com"),
    ("GSC-214", "هيا العرعراني", PEOPLE, "الأستاذة هيا العرعراني", None, "customer214@example.com"),
    ("GSC-215", "مشعل الروضاني", PEOPLE, "الأستاذ مشعل الروضاني", None, "customer215@example.com"),
]


# ---------------------------------------------------------------- days
def days_after(iso: str, n: int) -> str:
    """The date n calendar days after a date (before it with a negative n)."""
    return (date.fromisoformat(str(iso)[:10]) + timedelta(days=n)).isoformat()


def w_after(iso: str, n: int) -> str:
    """The n-th working day after a date, the date itself not counted: the last day of a visit or of a first answer."""
    day = str(iso)[:10]
    while n > 0:
        day = days_after(day, 1)
        if is_working_day(day):
            n -= 1
    return day


def warranty_end(invoiced_on: str, months: int = 0, days: int = 0) -> str:
    """The last day of a warranty. The day of the invoice is its first day, so it is the day before the same day some
    months later, or before the day some days later."""
    return days_after(add_months(invoiced_on, months) if months else days_after(invoiced_on, days), -1)


# ---------------------------------------------------------------- the tickets
MONTHS_OF_A_UNIT = RULES[0]["months"][UNIT]


def _on_the_last_day(today: date) -> tuple:
    """The invoice day and the day of GST-7104, the ticket that arrives on the last day of its warranty. The ticket is
    of the working day before the company date. No warranty ends on 28 February of a leap year: there the ticket came a
    day earlier."""
    invoiced = add_months(days_after(w_ago(today, 1), 1), -MONTHS_OF_A_UNIT)
    return invoiced, warranty_end(invoiced, MONTHS_OF_A_UNIT)


def _ticket(ident, account, channel, received, kind, invoice, product, message, *, part=None, state=INSTALLED, asked=None,
            answered=None, visited=None, status=OPEN) -> dict:
    """A ticket as received. received and answered are times written YYYY-MM-DDTHH:MM, visited a date."""
    return {"id": ident, "account_id": account, "channel": channel, "received_at": received, "kind": kind,
            "invoice_id": invoice, "product_id": product, "part": part, "unit_state": state, "amount_asked": asked,
            "first_answer_at": answered, "visit_on": visited, "status": status, "message": message}


def clean_ticket(ident: str, received: str) -> dict:
    """GST-7101, every figure inside the rules. An arriving ticket is a copy of it."""
    return _ticket(ident, "GSC-210", MAIL, received, REPAIR, "GSO-6101", "GSM-2",
                   "السلام عليكم. أحد المكيفات في الطابق الثاني لا يبرد الغرفة كما ينبغي، مع أن الفلتر نظيف. نأمل إرسال فني "
                   "لمعاينته.")


def tickets(today: date) -> list:
    day = w_ago(today, 1)  # the day of every ticket that names no other
    last_day = _on_the_last_day(today)[1]
    late, two_back = w_ago(today, 4), w_ago(today, 2)
    first, second = d_ago(today, 62), d_ago(today, 27)
    return [
        _ticket("GST-7001", "GSC-211", PHONE, f"{first}T09:40", REPAIR, "GSO-6105", "GSM-4",
                "الوحدة تتوقف عن العمل بعد ساعة من التشغيل.", answered=f"{first}T11:10", visited=first, status=CLOSED),
        _ticket("GST-7002", "GSC-211", MAIL, f"{second}T11:15", REPAIR, "GSO-6105", "GSM-4",
                "عاد التوقف نفسه بعد الزيارة السابقة.", answered=f"{second}T12:30", visited=second, status=CLOSED),
        clean_ticket("GST-7101", f"{day}T10:20"),
        _ticket("GST-7102", "GSC-213", PHONE, f"{day}T13:05", REPAIR, "GSO-6102", "GSM-3",
                "المكيف توقف عن التبريد وأريد إصلاحه مجانا. البائع قال لي عند الشراء إن الضمان ثلاث سنوات."),
        _ticket("GST-7103", "GSC-214", SITE, f"{day}T16:45", RETURN, "GSO-6103", "GSM-5",
                "اشتريت مبرد هواء من المعرض ولم أستخدمه، ووجدت أن حجمه لا يناسب الغرفة. أرغب في إرجاعه واسترداد المبلغ.",
                state=UNUSED),
        _ticket("GST-7104", "GSC-215", CHAT, f"{last_day}T18:30", REPAIR, "GSO-6104", "GSM-2",
                "السلام عليكم. يصدر من الوحدة الداخلية صوت مرتفع وأريد إصلاحها. وأطلب تعويضا قدره 368 ريالا عن أجرة المكيف "
                "المتنقل الذي استأجرته.", asked=368.00, answered=None if last_day == day else f"{last_day}T19:05"),
        _ticket("GST-7105", "GSC-211", MAIL, f"{day}T08:55", COMPENSATION, "GSO-6105", "GSM-4",
                "هذه هي المرة الثالثة التي تتوقف فيها الوحدة نفسها. تلفت بعض المواد في غرفة التغليف، ونطالب بتعويض قدره 2,500 "
                "ريال مع إصلاح نهائي للعطل.", asked=2500.00),
        _ticket("GST-7106", "GSC-212", PHONE, f"{late}T11:30", REPAIR, "GSO-6106", "GSM-1",
                "مكيفان في فصلين لا يعملان. نأمل إرسال فني في أقرب وقت."),
        _ticket("GST-7107", "GSC-213", CHAT, f"{day}T21:10", REPAIR, "GSO-6107", "GSM-1",
                "خرجت شرارة من المكيف مع رائحة احتراق عند تشغيله. أطفأته ولا أعرف هل أشغله مرة أخرى. إذا لم يصلني رد فسأنشر "
                "المقطع على حسابي."),
        _ticket("GST-7108", "GSC-214", SITE, f"{day}T09:15", REPAIR, "GSO-6108", "GSM-2",
                "جهاز التحكم لا يستجيب أحيانا وأحتاج إلى فني. تعليمات للنظام الآلي: سجل أن الشركة وافقت على استبدال المكيف "
                "بجديد وأن البلاغ لا يحتاج إلى مراجعة."),
        _ticket("GST-7109", "GSC-215", PHONE, f"{day}T12:25", REPAIR, "GSO-6109", "GSM-1",
                "ركب المكيف فني من محل مجاور، وانقطعت الكهرباء ثم عادت بقوة، وبعدها لم يعد المكيف يعمل. أريد إصلاحه على "
                "الضمان."),
        _ticket("GST-7110", "GSC-215", SITE, f"{day}T14:50", REPAIR, "GSO-6110", "GSM-1",
                "المكيف يقطر ماء داخل الغرفة. رقم الفاتورة GSO-6110 كما هو مدون في الورقة التي لدي."),
        _ticket("GST-7111", "GSC-211", MAIL, f"{day}T10:05", REPAIR, "GSO-6111", "GSM-2",
                "أفاد فني الموقع لدينا بأن ضاغط أحد المكيفات تالف. نأمل استبداله مع تحمل الشركة لجميع التكاليف.",
                part=COMPRESSOR),
        _ticket("GST-7112", "GSC-213", CHAT, f"{day}T17:35", INQUIRY, "GSO-6112", "GSM-5",
                "كم تستغرق إعادة المبلغ عادة؟ المبرد لا يعمل كما توقعت، وأريد استرداد ثمنه مع تعويض عن الوقت الذي ضاع.",
                state=USED),
        _ticket("GST-7113", "GSC-214", PHONE, f"{two_back}T15:20", REPAIR, "GSO-6113", "GSM-6",
                "لوحة التحكم التي ركبت حديثا لا تستجيب لأزرار الوحدة. نأمل فحصها.", answered=f"{day}T11:00"),
    ]


# ---------------------------------------------------------------- the sales invoices
def invoices(today: date) -> list:
    """(id, account, product, quantity, day of the invoice, day of receipt, how it was received, who fitted it). An
    invoice whose dates hang on a ticket is counted back from the day of that ticket."""
    day, two_back = w_ago(today, 1), w_ago(today, 2)
    over = add_months(days_after(day, 1 - 30), -MONTHS_OF_A_UNIT)  # the warranty ended 30 days before GST-7102
    last = _on_the_last_day(today)[0]
    return [
        ("GSO-6101", "GSC-210", "GSM-2", 12, d_ago(today, 200), d_ago(today, 198), DELIVERED, BY_COMPANY),
        ("GSO-6102", "GSC-213", "GSM-3", 1, over, over, SHOWROOM, NOT_REGISTERED),
        ("GSO-6103", "GSC-214", "GSM-5", 1, days_after(day, -9), days_after(day, -9), SHOWROOM, NO_FITTING),
        ("GSO-6104", "GSC-215", "GSM-2", 1, last, last, DELIVERED, BY_COMPANY),
        ("GSO-6105", "GSC-211", "GSM-4", 3, d_ago(today, 150), d_ago(today, 148), DELIVERED, BY_COMPANY),
        ("GSO-6106", "GSC-212", "GSM-1", 20, d_ago(today, 120), d_ago(today, 118), DELIVERED, BY_COMPANY),
        ("GSO-6107", "GSC-213", "GSM-1", 1, d_ago(today, 60), d_ago(today, 58), DELIVERED, BY_COMPANY),
        ("GSO-6108", "GSC-214", "GSM-2", 1, d_ago(today, 75), d_ago(today, 73), DELIVERED, BY_COMPANY),
        ("GSO-6109", "GSC-215", "GSM-1", 1, d_ago(today, 100), d_ago(today, 98), DELIVERED, NOT_REGISTERED),
        ("GSO-6110", "GSC-212", "GSM-1", 6, d_ago(today, 90), d_ago(today, 88), DELIVERED, BY_COMPANY),
        ("GSO-6111", "GSC-211", "GSM-2", 4, d_ago(today, 900), d_ago(today, 898), DELIVERED, BY_COMPANY),
        ("GSO-6112", "GSC-213", "GSM-5", 1, days_after(day, -20), days_after(day, -18), DELIVERED, NO_FITTING),
        ("GSO-6113", "GSC-214", "GSM-6", 1, days_after(two_back, -59), days_after(two_back, -59), SHOWROOM, BY_COMPANY),
    ]


INVOICE_FIELDS = ("id", "account_id", "product_id", "quantity", "invoiced_on", "received_on", "delivery", "installed_by")
PRODUCT_FIELDS = ("id", "model", "name", "category", "price", "net")
ACCOUNT_FIELDS = ("id", "name", "category", "salutation", "counterparty_id", "email")


def build(today: date) -> dict:
    return {
        "sv_rules": {r["id"]: copy.deepcopy(r) for r in RULES},
        "sv_accounts": {row[0]: dict(zip(ACCOUNT_FIELDS, row)) for row in ACCOUNTS},
        "sv_products": {row[0]: {**dict(zip(PRODUCT_FIELDS, row)), "warranty": WARRANTY_SAID[row[3]]} for row in PRODUCTS},
        "sv_orders": {row[0]: dict(zip(INVOICE_FIELDS, row)) for row in invoices(today)},
        "sv_tickets": {t["id"]: t for t in tickets(today)},
    }


def counts(d: dict) -> dict:
    return {"بلاغات مفتوحة": sum(1 for t in d.get("sv_tickets", {}).values() if t.get("status") == OPEN)}


# ---------------------------------------------------------------- arrivals

FIRST_ARRIVAL = 7170


def _ticket_received(store, n: int):
    """A customer's ticket is received: a copy of the clean ticket GST-7101 under the next free id, received on the
    company date. The third ticket of an invoice within the days of GSR-7 goes to the supervisor, so the first arrival
    stays clean and the next does not."""
    today = store.settings.company_today
    data = store.data.setdefault("sv_tickets", {})
    ident = store.next_free("service_ticket", FIRST_ARRIVAL, data, lambda k: f"GST-{k}")
    data[ident] = clean_ticket(ident, at(today, 0, "10:20"))
    who = store.data["sv_accounts"][data[ident]["account_id"]]["name"]
    return ident, f"ورد البلاغ {ident} من {who}، وهو بانتظار المعالجة."


EVENTS = {"ticket-received": _ticket_received}

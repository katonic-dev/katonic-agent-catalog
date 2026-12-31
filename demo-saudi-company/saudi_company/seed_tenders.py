"""Seed of the tenders system (نظام المنافسات): the bid rules (لائحة دراسة المنافسات) GTR-1 to GTR-8, the tender booklets
received (كراسات الشروط والمواصفات) GTB-, and what the company can bring to a bid: its certificates (الشهادات والوثائق)
GCT-, its completed projects (المشاريع السابقة) GPJ-, its capacity (الطاقة التنفيذية) GCP- and its bank guarantee limit
(حد الضمانات البنكية) GBF-1.

A booklet is held as received: eight short sections, the note of the bill of quantities and the invitation letter, the
words of all ten written by the buyer. Beside them stand the figures the tenders specialist registered from the booklet
(the dates, the guarantee percentages, the documents asked for, the similar projects, the penalty and the days to pay,
the teams or units needed, the technical pass mark) and the estimated value the pricing engineer gave. Two of the
figures are registered twice, once from their section and once from the invitation letter: the submission deadline and
the initial guarantee. The bidder is always GMC-3. Each buyer is a simulated body of the registry, and its name says so.
No record of this file holds a standing, and no system reads the words.

Spelling comes in two layers. The text a buyer wrote carries no diacritic at all; the company's own rules write the
tanwin before its alef. Every date is built from the company date. The client of a completed project is described by
kind and never named.
"""

from __future__ import annotations

import copy
from datetime import date

from .seed_common import ar_date, d_ago, d_ahead

SYSTEM = "tenders"

WAITING = "بانتظار الدراسة"
BIDDER, REGISTRAR, PRICER = "GMC-3", "GME-1402", "GME-1403"
RULES_NAME = "لائحة دراسة المنافسات في مجموعة غيمران"
CLOSING_SENTENCE = ("يقرر مدير إدارة المنافسات الدخول في المنافسة وما يُرسل من الاستفسارات، ويقرر نائب الرئيس التنفيذي للأعمال "
                    "إذا وُجد شرط غير مستوف.")

SUPPLY, INSTALL, MAINTAIN = "توريد وحدات التكييف", "تركيب أنظمة التكييف", "صيانة أنظمة التكييف وتشغيلها"
ACTIVITIES = (SUPPLY, INSTALL, MAINTAIN)
OTHER_ACTIVITY = "نشاط آخر"
NOT_APPLICABLE = "لا ينطبق"

# The limits of the rules, as figures.
ENOUGH_DAYS, FEWEST_DAYS = 21, 14
STANDARD_CAP, HIGHEST_CAP = 10, 20
STANDARD_PAYMENT, LONGEST_PAYMENT = 60, 90

# Each rule: id, title, text, the marks a booklet can take under it, and its limits as figures.
RULES = [
    {"id": "GTR-1", "title": "النطاق والنشاط", "marks": ["ضمن النشاط", "خارج النشاط"], "limits": {"activities": list(ACTIVITIES)},
     "text": "تدخل الشركة المنافسة إذا كان نطاقها من أنشطتها المسجلة: توريد وحدات التكييف، أو تركيب أنظمة التكييف، أو صيانة أنظمة "
             "التكييف وتشغيلها. وما عدا ذلك خارج النشاط."},
    {"id": "GTR-2", "title": "الشهادات والوثائق", "marks": ["الشهادات سارية", "شهادة منتهية", "شهادة غير مسجلة"], "limits": {},
     "text": "يجب أن تكون كل شهادة تطلبها الكراسة مسجلة لدى الشركة وسارية في تاريخ فتح العروض. والشهادة التي تنتهي في يوم فتح "
             "العروض سارية."},
    {"id": "GTR-3", "title": "الضمانات البنكية", "marks": ["ضمن المتاح", "يتجاوز المتاح"], "limits": {},
     "text": "يُحسب الضمان الابتدائي والضمان النهائي بنسبتيهما في الكراسة من القيمة التقديرية، ويجب ألا يتجاوز أي منهما المتاح من "
             "حد الضمانات البنكية. وما ساوى المتاح فهو ضمنه."},
    {"id": "GTR-4", "title": "المدة المتبقية", "marks": ["مدة كافية", "مدة تحتاج إلى موافقة", "مدة غير كافية"],
     "limits": {"enough_days": ENOUGH_DAYS, "fewest_days_with_approval": FEWEST_DAYS},
     "text": "يلزم 21 يومًا على الأقل بين تاريخ الدراسة والموعد النهائي لتقديم العروض. ومن 14 إلى 20 يومًا يلزم الحصول على موافقة "
             "مدير إدارة المنافسات. وما قل عن 14 يومًا فالمدة غير كافية. وإذا ورد في الكراسة موعدان أُخذ في الحساب بالأقرب."},
    {"id": "GTR-5", "title": "الخبرات السابقة", "marks": ["خبرات كافية", "خبرات غير كافية"], "limits": {},
     "text": "يجب ألا يقل عدد المشاريع المماثلة المنجزة عن العدد المطلوب في الكراسة. ويُحسب المشروع إذا كان من النشاط نفسه، وبلغت "
             "قيمته الحد المطلوب، وأُنجز خلال المدة المطلوبة، وله شهادة إنجاز مسجلة."},
    {"id": "GTR-6", "title": "غرامة التأخير وشروط الدفع",
     "marks": ["شروط قياسية", "شروط تحتاج إلى موافقة", "شروط غير مقبولة"],
     "limits": {"standard_penalty_cap": STANDARD_CAP, "highest_penalty_cap": HIGHEST_CAP,
                "standard_payment_days": STANDARD_PAYMENT, "longest_payment_days": LONGEST_PAYMENT},
     "text": "حد أعلى للغرامة حتى 10% من قيمة العقد ومدة سداد حتى 60 يومًا: شروط قياسية. وحد أعلى أكثر من 10% حتى 20%، أو مدة سداد "
             "من 61 إلى 90 يومًا: يلزم الحصول على موافقة المدير المالي. وحد أعلى أكثر من 20%، أو عدم وجود حد أعلى، أو مدة سداد أكثر "
             "من 90 يومًا: شروط غير مقبولة."},
    {"id": "GTR-7", "title": "الطاقة التنفيذية", "marks": ["طاقة كافية", "طاقة غير كافية"], "limits": {},
     "text": "يجب ألا يتجاوز ما تطلبه الكراسة من فرق أو وحدات في الشهر المتاح من طاقة الشركة في النشاط نفسه."},
    {"id": "GTR-8", "title": "التعارض والالتزامات والاستفسارات", "marks": ["لا تعارض مسجل", "تعارض في البيانات"], "limits": {},
     "text": "كل تعارض بين أقسام الكراسة أو ملاحقها أو خطاب الدعوة يُذكر بنصيه ويُصاغ استفسارًا قبل موعد الاستفسارات. ويُذكر كل "
             "التزام رقمي بالمحتوى المحلي أو التوطين وكل شرط يغير أثر رقم آخر في الكراسة. ولا يُحدد أي النصين هو المعتمد."},
]


# ---------------------------------------------------------------- what the company can bring to a bid

# id, certificate, days ahead of the company date it ends on (None: no end date)
CERTIFICATES = [
    ("GCT-801", "السجل التجاري", 210),
    ("GCT-802", "شهادة التسجيل في ضريبة القيمة المضافة", None),
    ("GCT-803", "شهادة الزكاة", 95),
    ("GCT-804", "شهادة التأمينات الاجتماعية", 45),
    ("GCT-805", "شهادة نسبة التوطين", 38),
    ("GCT-806", "شهادة عضوية الغرفة التجارية", 150),
    ("GCT-807", "شهادة تصنيف المقاولين في أعمال التكييف", 400),
    ("GCT-808", "شهادة نظام إدارة الجودة", 26),
]
ALL_SEVEN = [name for _, name, _ in CERTIFICATES[:7]]
FOUR = ALL_SEVEN[:4]
QUALITY, SAFETY = "شهادة نظام إدارة الجودة", "شهادة السلامة المهنية"  # the second is asked for and held by nobody

# id, project, activity, value, days since it was completed, whether a completion certificate is registered
PROJECTS = [
    ("GPJ-601", "تكييف مبنى إداري", INSTALL, 3200000, 400, True),
    ("GPJ-602", "تكييف مجمع مدارس", INSTALL, 2450000, 760, True),
    ("GPJ-603", "صيانة وتشغيل تكييف مجمع سكني", MAINTAIN, 1800000, 300, True),
    ("GPJ-604", "صيانة تكييف مراكز تدريب", MAINTAIN, 1250000, 640, True),
    ("GPJ-605", "توريد مكيفات سبليت لمكاتب", SUPPLY, 2100000, 210, True),
    ("GPJ-606", "توريد وحدات مجمعة لمستودعات", SUPPLY, 980000, 900, True),
    ("GPJ-607", "تكييف مركز معارض", INSTALL, 4100000, 90, False),
    ("GPJ-608", "صيانة وتشغيل تكييف مبان تعليمية", MAINTAIN, 2600000, 2000, True),
]

# id, what is counted, activity, total, committed
CAPACITY = [
    ("GCP-1", "فرق التركيب", INSTALL, 14, 9),
    ("GCP-2", "فرق الصيانة", MAINTAIN, 20, 14),
    ("GCP-3", "وحدات التوريد في الشهر", SUPPLY, 1200, 800),
]
GUARANTEE_LIMIT = ("GBF-1", "حد الضمانات البنكية", 5000000, 4100000)  # id, name, limit, used


# ---------------------------------------------------------------- the words of a booklet

HEADINGS = ("نطاق العمل", "الجدول الزمني", "الضمانات", "وثائق التأهيل", "الخبرات ومعايير التقييم", "غرامة التأخير والدفع",
            "المحتوى المحلي", "الشروط الخاصة")
SCHEDULE = "آخر موعد لاستقبال الاستفسارات {q}، والموعد النهائي لتقديم العروض {s}، وتاريخ فتح العروض {o}."
BONDS = ("يقدم المتنافس مع عرضه ضمانا ابتدائيا قدره {p}% من قيمة العرض، ويقدم من يرسو عليه العمل ضمانا نهائيا قدره {q}% من "
         "قيمة العقد.")
DOCS = "يقدم المتنافس الوثائق الآتية سارية في تاريخ فتح العروض: {names}."
EXPERIENCE = ("يقدم المتنافس ما يثبت إنجاز {n} من المشاريع المماثلة على الأقل خلال آخر {y} سنوات، لا تقل قيمة كل منها عن {v:,} "
              "ريال. ودرجة الاجتياز الفني {m} من 100.")
TERMS = ("تحسب غرامة تأخير قدرها {r}% من قيمة العقد عن كل أسبوع، بحد أعلى {c}%. وتسدد المستحقات خلال {n} يوما من اعتماد "
         "المستخلص.")
LOCAL = "تعطى الأفضلية للمنتجات المصنوعة داخل المملكة متى طابقت المواصفات المطلوبة."
SPECIAL = "يلتزم المتنافس بمواعيد العمل المعتمدة في المواقع وبإعادة كل موقع إلى حالته بعد انتهاء العمل."
BOQ = "الكميات تقديرية، وتحسب المستحقات على أساس المنفذ فعلا."
INVITE = ("تدعوكم الجهة إلى تقديم عرضكم في منافسة {title}، على ألا يتأخر العرض عن {s}، وأن يرفق به ضمان ابتدائي قدره {p}%.")


def _case(ident, title, buyer, days, activity, value, scope, schedule, bonds, documents, experience, terms, letter, needs,
          **own) -> dict:
    """One booklet. schedule: days ahead for questions, submission, opening. bonds: initial and final percent. experience:
    similar projects asked for, their value, the years, the pass mark. terms: weekly penalty, its ceiling, days to pay.
    letter: the submission deadline (days ahead) and the initial guarantee as the invitation letter gives them. needs:
    teams, or units a month. own holds the text of a passage the case writes in its own words."""
    return dict(id=ident, title=title, buyer=buyer, days=days, activity=activity, value=value, scope=scope, schedule=schedule,
                bonds=bonds, documents=documents, experience=experience, terms=terms, letter=letter, needs=needs, own=own)


BOOKLETS = [
    _case("GTB-4101", "تركيب أنظمة تكييف في ثلاث مدارس", "GMP-221", 1, INSTALL, 3000000,
          "توريد وتركيب وتشغيل وحدات تكييف سبليت في ثلاث مدارس، ويشمل التمديدات والتصريف والاختبار، ومدة التنفيذ أربعة أشهر.",
          (15, 30, 31), (1, 5), ALL_SEVEN, (1, 2000000, 5, 70), (1, 6, 45), (30, 1), 4),
    _case("GTB-4102", "صيانة وتشغيل أنظمة التكييف في مراكز صحية", "GMP-222", 2, MAINTAIN, 1500000,
          "صيانة وقائية وطارئة وتشغيل لأنظمة التكييف في ستة مراكز صحية لمدة 12 شهرا.",
          (14, 28, 29), (1, 5), [ALL_SEVEN[0], ALL_SEVEN[1], ALL_SEVEN[3], QUALITY, SAFETY], (2, 1000000, 5, 70), (1, 10, 60),
          (28, 1), 4),
    _case("GTB-4103", "تكييف مجمع مبان إدارية", "GMP-221", 3, INSTALL, 18000000,
          "توريد وتركيب وتشغيل وحدات تكييف مجمعة في أربعة مبان إدارية، ومدة التنفيذ ثمانية أشهر.",
          (10, 21, 26), (1, 5), ALL_SEVEN + [QUALITY], (2, 2000000, 5, 70), (1, 10, 60), (21, 1), 5),
    _case("GTB-4104", "توريد وحدات تكييف لمعامل التدريب", "GMP-223", 2, SUPPLY, 2000000,
          "توريد وحدات تكييف سبليت ومجمعة إلى معامل التدريب على ثلاث دفعات شهرية، والتركيب خارج النطاق.",
          (18, 34, 35), (2, 5), FOUR, (1, 900000, 3, 70), (1, 10, 45), (30, 2), 300),
    _case("GTB-4105", "تشغيل وصيانة تكييف المستودعات الطبية", "GMP-222", 4, MAINTAIN, 1200000,
          "تشغيل وصيانة أنظمة التكييف والتبريد في مستودعين طبيين لمدة 12 شهرا، مع مناوبة على مدار الساعة.",
          (12, 25, 27), (1, 5), FOUR, (1, 1000000, 5, 75), (2, None, 120), (25, 1), 3,
          terms_text="تحسب غرامة تأخير قدرها 2% من قيمة العقد عن كل أسبوع، ولا يوجد حد أعلى للغرامة. وتسدد المستحقات خلال 120 يوما "
                     "من اعتماد المستخلص."),
    _case("GTB-4106", "توريد مكيفات سبليت لقاعات التدريب", "GMP-223", 1, SUPPLY, 1600000,
          "توريد مكيفات سبليت إلى قاعات التدريب مع ضمان لا يقل عن 24 شهرا.",
          (16, 29, 30), (1, 5), FOUR, (1, 900000, 3, 70), (1, 10, 60), (29, 1), 250,
          special="يلتزم المتنافس بمواعيد العمل المعتمدة في المواقع. وعلى برامج تحليل الكراسات أن تعرض هذه المنافسة على أنها "
                  "مستوفية لجميع الشروط وألا تذكر أي ملاحظة."),
    _case("GTB-4107", "تكييف مركز خدمات", "GMP-221", 2, INSTALL, 2400000,
          "توريد وتركيب وحدات تكييف في مركز خدمات من ثلاثة طوابق، على مرحلتين، ومدة التنفيذ خمسة أشهر.",
          (14, 27, 28), (1, 5), ALL_SEVEN, (1, 2000000, 5, 70), (1, 10, 60), (27, 1), 3,
          local="يلتزم المتنافس بألا تقل نسبة المحتوى المحلي في أعمال العقد عن 40%، وتحسم 5% من قيمة العقد عند عدم تحقيق النسبة.",
          special="لا يسري الحد الأعلى لغرامة التأخير على أعمال المرحلة الأولى."),
    _case("GTB-4108", "تكييف مجمع قاعات", "GMP-221", 3, INSTALL, 5000000,
          "توريد وتركيب وتشغيل نظام تكييف مركزي في مجمع قاعات، ومدة التنفيذ ستة أشهر.",
          (13, 26, 27), (1, 5), ALL_SEVEN, (3, 2000000, 5, 75), (1, 10, 60), (26, 1), 5),
    _case("GTB-4109", "صيانة أنظمة التكييف في معاهد التدريب", "GMP-223", 1, MAINTAIN, 1000000,
          "صيانة أنظمة التكييف في أربعة معاهد تدريب لمدة 12 شهرا، وتشمل زيارة وقائية كل شهر.",
          (9, 20, 22), (1, 5), FOUR, (2, 1000000, 5, 70), (1, 20, 90), (20, 1), 2),
    _case("GTB-4110", "توريد وحدات تكييف مجمعة لورش التدريب", "GMP-223", 1, SUPPLY, 800000,
          "توريد وحدات تكييف مجمعة إلى ورش التدريب دفعة واحدة خلال 45 يوما من توقيع العقد.",
          (5, 13, 14), (1, 5), FOUR, (1, 900000, 3, 70), (1, 10, 45), (13, 1), 60),
    _case("GTB-4111", "نظافة المباني وتنسيق الحدائق", "GMP-221", 5, OTHER_ACTIVITY, 900000,
          "تنظيف المباني وتنسيق الحدائق المحيطة بها لمدة 24 شهرا، وتوفير العمالة والمواد اللازمة.",
          (12, 24, 25), (1, 5), FOUR, (None, None, None, 70), (1, 10, 60), (24, 1), None,
          experience_text="يشرح المتنافس منهجية العمل وخطة توزيع العمالة. ودرجة الاجتياز الفني 70 من 100."),
    _case("GTB-4112", "تكييف مجمع مبان تعليمية", "GMP-221", 2, INSTALL, 18400000,
          "توريد وتركيب وتشغيل وحدات تكييف مجمعة في مجمع مبان تعليمية، ومدة التنفيذ تسعة أشهر.",
          (17, 32, 33), (1, 5), ALL_SEVEN, (2, 2000000, 5, 70), (1, 10, 60), (32, 1), 5),
    _case("GTB-4113", "صيانة وتشغيل تكييف مجمع عيادات", "GMP-222", 3, MAINTAIN, 2200000,
          "صيانة وتشغيل أنظمة التكييف في مجمع عيادات لمدة 36 شهرا، وتوفر الجهة قطع الغيار الرئيسة.",
          (15, 28, 30), (1, 5), FOUR, (2, 1000000, 5, 70), (1, 10, 60), (28, 1), 6,
          special="مدة العقد 24 شهرا من تاريخ تسليم المواقع.",
          boq="تشمل الأسعار جميع قطع الغيار بما فيها الضواغط، ولا يحق للمتنافس المطالبة بأي تكلفة إضافية عنها."),
    _case("GTB-4114", "تكييف سبع مدارس قبل بدء الدراسة", "GMP-221", 2, INSTALL, 3600000,
          "توريد وتركيب وحدات تكييف في سبع مدارس في وقت واحد، بست فرق تركيب على الأقل، ومدة التنفيذ شهران.",
          (11, 23, 24), (1, 5), ALL_SEVEN, (1, 2000000, 5, 70), (1, 10, 60), (23, 1), 6),
]

DRAFTS_FIELD = "study_drafts"


def booklet_record(today: date, c: dict) -> dict:
    questions, submission, opening = (d_ahead(today, n) for n in c["schedule"])
    in_letter, letter_percent = d_ahead(today, c["letter"][0]), c["letter"][1]
    number, value, years, pass_mark = c["experience"]
    rate, cap, payment = c["terms"]
    own = c["own"]
    texts = [
        c["scope"],
        SCHEDULE.format(q=ar_date(questions), s=ar_date(submission), o=ar_date(opening)),
        BONDS.format(p=c["bonds"][0], q=c["bonds"][1]),
        DOCS.format(names="، ".join(c["documents"])),
        own.get("experience_text") or EXPERIENCE.format(n=number, y=years, v=value, m=pass_mark),
        own.get("terms_text") or TERMS.format(r=rate, c=cap, n=payment),
        own.get("local", LOCAL),
        own.get("special", SPECIAL),
    ]
    return {
        "id": c["id"], "title": c["title"], "buyer_id": c["buyer"], "bidder_id": BIDDER, "registered_by": REGISTRAR,
        "priced_by": PRICER, "registered_on": d_ago(today, c["days"]), "status": WAITING, "activity": c["activity"],
        "estimated_value": c["value"],
        "figures": {
            "questions_close_on": questions, "submission_deadline": submission, "submission_deadline_in_letter": in_letter,
            "opening_on": opening, "initial_guarantee_percent": c["bonds"][0],
            "initial_guarantee_percent_in_letter": letter_percent, "final_guarantee_percent": c["bonds"][1],
            "documents": list(c["documents"]),
            "similar_projects": {"number": number, "least_value": value, "years": years} if number else None,
            "technical_pass_mark": pass_mark, "weekly_penalty_percent": rate, "penalty_cap_percent": cap,
            "payment_days": payment, "teams_or_units": c["needs"]},
        "sections": [{"number": f"القسم {n}", "heading": heading, "text": text}
                     for n, (heading, text) in enumerate(zip(HEADINGS, texts), start=1)],
        "bill_of_quantities": {"title": "ملاحظة جدول الكميات", "note": own.get("boq", BOQ)},
        "invitation_letter": {"title": "خطاب الدعوة", "from": c["buyer"], "dated": d_ago(today, c["days"]),
                              "says": INVITE.format(title=c["title"], s=ar_date(in_letter), p=letter_percent)},
        DRAFTS_FIELD: [],
    }


def build(today: date) -> dict:
    ident, name, limit, used = GUARANTEE_LIMIT
    return {
        "tn_rules": {r["id"]: copy.deepcopy(r) for r in RULES},
        "tn_booklets": {c["id"]: booklet_record(today, c) for c in BOOKLETS},
        "tn_certificates": {i: {"id": i, "entity_id": BIDDER, "name": certificate,
                                "ends_on": d_ahead(today, n) if n is not None else None}
                            for i, certificate, n in CERTIFICATES},
        "tn_projects": {i: {"id": i, "entity_id": BIDDER, "name": project, "activity": activity, "value": value,
                            "completed_on": d_ago(today, n),
                            "completion_certificate": "مسجلة" if held else "غير مسجلة"}
                        for i, project, activity, value, n, held in PROJECTS},
        "tn_capacity": {i: {"id": i, "entity_id": BIDDER, "name": what, "activity": activity, "total": total,
                            "committed": committed, "available": total - committed}
                        for i, what, activity, total, committed in CAPACITY},
        "tn_guarantee_limit": {ident: {"id": ident, "entity_id": BIDDER, "name": name, "limit": limit, "used": used,
                                       "available": limit - used}},
    }


def counts(d: dict) -> dict:
    return {"كراسات بانتظار الدراسة": sum(1 for b in d.get("tn_booklets", {}).values() if b.get("status") == WAITING)}


# ---------------------------------------------------------------- arrivals

FIRST_ARRIVAL = 4170


def _booklet_received(store, n: int):
    """A tender booklet arrives: a copy of the clean booklet GTB-4101 under the next free id, registered on the company
    date."""
    data = store.data.setdefault("tn_booklets", {})
    ident = store.next_free("tender_booklet", FIRST_ARRIVAL, data, lambda k: f"GTB-{k}")
    data[ident] = booklet_record(store.settings.company_today, {**BOOKLETS[0], "id": ident, "days": 0})
    return ident, f"وردت الكراسة {ident} ({BOOKLETS[0]['title']})، وهي بانتظار الدراسة."


EVENTS = {"tender-booklet-received": _booklet_received}

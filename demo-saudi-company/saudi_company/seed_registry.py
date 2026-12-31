"""Seed of the registry system: the group's companies (شركات المجموعة), departments (الإدارات), the staff the records
name (الموظفون) and the counterparties (الجهات المتعاملة) the group buys from, sells to and bids to.

مجموعة غيمران has about 1,800 staff. The register holds the people the records of the systems name, not every member of
staff. Every system reads the register and none changes it. A date is built from the company date, so every date moves
with it.

Every tax number and commercial register number is simulated and follows a fixed scheme, so that none can be taken for a
real one: a tax number is 3999, then 00000, then five digits, then 3 (15 digits), and a commercial register number is
9999 and six digits. No public rule for a check digit was found, so none is claimed. tests/test_api.py holds every
number of the data to the scheme.

Each employee carries a المستوى الوظيفي (level), one of four, highest first: تنفيذي, مدير إدارة, رئيس قسم, موظف. A system
reads the level from here and never from a title. The helpers at the end are what the systems import: employee_of,
named, counterparty_of, entity_of, department_of, and for the rules that name an approver by level, level_of,
managers_of and approver_of.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

SYSTEM = "registry"

LEVELS = ("موظف", "رئيس قسم", "مدير إدارة", "تنفيذي")  # المستوى الوظيفي, from the lowest
CHIEF_EXECUTIVE = "GME-1000"  # الرئيس التنفيذي in a rule of the group is this person
FINANCE_MANAGER = "GME-1201"  # المدير المالي in a rule of the group is this person
# How a rule names an approver: the level to look for up the line, or one named person.
LEVEL_NAMES = {"رئيس قسم": "رئيس قسم", "رئيس القسم": "رئيس قسم", "مدير إدارة": "مدير إدارة", "مدير الإدارة": "مدير إدارة",
               "تنفيذي": "تنفيذي"}
NAMED_APPROVERS = {"المدير المالي": FINANCE_MANAGER, "الرئيس التنفيذي": CHIEF_EXECUTIVE}

# company id, name, English name, city, staff, tax number, commercial register, what it does
ENTITIES = [
    ("GMC-1", "شركة غيمران القابضة", "Ghaymaran Holding", "الرياض", 130, "399900000001013", "9999000101",
     "الشركة القابضة للمجموعة، وفيها الإدارة العليا والإدارة القانونية والمالية والمشتريات والمنافسات وتقنية المعلومات والموارد البشرية"),
    ("GMC-2", "مصنع غيمران لأجهزة التكييف", "Ghaymaran Air Conditioning Factory", "الدمام", 620, "399900000001023", "9999000102",
     "مصنع المجموعة، ينتج مكيفات نسماف وقطع غيارها"),
    ("GMC-3", "غيمران للمقاولات والصيانة", "Ghaymaran Contracting and Maintenance", "الرياض", 820, "399900000001033", "9999000103",
     "تركيب أنظمة التكييف وصيانتها وتشغيلها وخدمات ما بعد البيع"),
    ("GMC-4", "غيمران التجارية", "Ghaymaran Trading", "جدة", 230, "399900000001043", "9999000104",
     "بيع مكيفات نسماف وقطع الغيار للمنشآت والأفراد"),
]

# department id, name, company, head
DEPARTMENTS = [
    ("GMD-1", "الإدارة العليا", "GMC-1", "GME-1000"),
    ("GMD-2", "الإدارة القانونية", "GMC-1", "GME-1101"),
    ("GMD-3", "الإدارة المالية", "GMC-1", "GME-1201"),
    ("GMD-4", "إدارة المشتريات", "GMC-1", "GME-1301"),
    ("GMD-5", "إدارة المنافسات", "GMC-1", "GME-1401"),
    ("GMD-6", "إدارة تقنية المعلومات", "GMC-1", "GME-1501"),
    ("GMD-7", "إدارة الموارد البشرية", "GMC-1", "GME-1601"),
    ("GMD-8", "إدارة الإنتاج", "GMC-2", "GME-1701"),
    ("GMD-9", "إدارة المشاريع", "GMC-3", "GME-1801"),
    ("GMD-10", "إدارة خدمات ما بعد البيع", "GMC-3", "GME-1901"),
    ("GMD-11", "إدارة المبيعات", "GMC-4", "GME-2001"),
    ("GMD-12", "إدارة المستودعات", "GMC-4", "GME-2101"),
]

# employee id, name, title, department, manager, level, days since joining (counted back from the company date)
EMPLOYEES = [
    ("GME-1000", "سلمان الوسماني", "الرئيس التنفيذي", "GMD-1", None, "تنفيذي", 5200),
    ("GME-1010", "هند الخزاماني", "نائبة الرئيس التنفيذي للخدمات المشتركة", "GMD-1", "GME-1000", "تنفيذي", 3900),
    ("GME-1020", "ماجد العرفجاني", "نائب الرئيس التنفيذي للأعمال", "GMD-1", "GME-1000", "تنفيذي", 4100),
    ("GME-1101", "نورة الغضياني", "مديرة الإدارة القانونية", "GMD-2", "GME-1010", "مدير إدارة", 3300),
    ("GME-1102", "عبدالرحمن السدراوي", "أخصائي عقود", "GMD-2", "GME-1101", "موظف", 1500),
    ("GME-1103", "لمى الرحيباوي", "أخصائية عقود", "GMD-2", "GME-1101", "موظف", 700),
    ("GME-1201", "خالد المزيداني", "المدير المالي", "GMD-3", "GME-1000", "مدير إدارة", 3700),
    ("GME-1202", "ريم الدويحاني", "رئيسة قسم الحسابات الدائنة", "GMD-3", "GME-1201", "رئيس قسم", 2400),
    ("GME-1203", "تركي النفلاوي", "محاسب المصروفات", "GMD-3", "GME-1202", "موظف", 1100),
    ("GME-1301", "بندر السمرواني", "مدير إدارة المشتريات", "GMD-4", "GME-1010", "مدير إدارة", 2900),
    ("GME-1302", "منيرة الرمثاني", "رئيسة قسم الشراء", "GMD-4", "GME-1301", "رئيس قسم", 1900),
    ("GME-1303", "سعود القيصوماني", "أخصائي مشتريات", "GMD-4", "GME-1302", "موظف", 900),
    ("GME-1401", "وليد الشيحاوي", "مدير إدارة المنافسات", "GMD-5", "GME-1020", "مدير إدارة", 2600),
    ("GME-1402", "أمل الأقحواني", "أخصائية منافسات", "GMD-5", "GME-1401", "موظف", 1300),
    ("GME-1403", "ناصر البختراني", "مهندس تسعير", "GMD-5", "GME-1401", "موظف", 1000),
    ("GME-1501", "فيصل الحوذاني", "مدير إدارة تقنية المعلومات", "GMD-6", "GME-1010", "مدير إدارة", 2300),
    ("GME-1502", "دانة السبطاوي", "أخصائية دعم أنظمة", "GMD-6", "GME-1501", "موظف", 600),
    ("GME-1601", "عبير الربلاني", "مديرة إدارة الموارد البشرية", "GMD-7", "GME-1010", "مدير إدارة", 2800),
    ("GME-1602", "يزيد الكحيلاني", "أخصائي موارد بشرية", "GMD-7", "GME-1601", "موظف", 800),
    ("GME-1701", "إبراهيم العوسجاني", "مدير إدارة الإنتاج", "GMD-8", "GME-1020", "مدير إدارة", 3500),
    ("GME-1702", "صالح الغافاني", "رئيس قسم خطوط التجميع", "GMD-8", "GME-1701", "رئيس قسم", 2700),
    ("GME-1703", "مشاعل المرخاني", "مهندسة إنتاج", "GMD-8", "GME-1702", "موظف", 1200),
    ("GME-1704", "عادل الحنبزاني", "مشرف سلامة", "GMD-8", "GME-1702", "موظف", 1600),
    ("GME-1801", "يوسف الضمراني", "مدير إدارة المشاريع", "GMD-9", "GME-1020", "مدير إدارة", 3100),
    ("GME-1802", "هشام الرغلاني", "رئيس قسم التركيبات", "GMD-9", "GME-1801", "رئيس قسم", 2200),
    ("GME-1803", "أحمد القطفاني", "مهندس موقع", "GMD-9", "GME-1802", "موظف", 950),
    ("GME-1804", "جواهر الخطماني", "منسقة مشاريع", "GMD-9", "GME-1802", "موظف", 650),
    ("GME-1901", "سامي الحرملاوي", "مدير إدارة خدمات ما بعد البيع", "GMD-10", "GME-1020", "مدير إدارة", 2500),
    ("GME-1902", "غادة العلنداوي", "مشرفة خدمة العملاء", "GMD-10", "GME-1901", "رئيس قسم", 1700),
    ("GME-1903", "بدر النصياني", "مسؤول خدمة العملاء", "GMD-10", "GME-1902", "موظف", 850),
    ("GME-1904", "شهد الروثاني", "موظفة استقبال البلاغات", "GMD-10", "GME-1902", "موظف", 450),
    ("GME-1905", "طلال السحماني", "فني معتمد", "GMD-10", "GME-1902", "موظف", 1400),
    ("GME-2001", "نايف الحماطي", "مدير إدارة المبيعات", "GMD-11", "GME-1020", "مدير إدارة", 3000),
    ("GME-2002", "مها الذعلوقي", "رئيسة قسم مبيعات المنشآت", "GMD-11", "GME-2001", "رئيس قسم", 2000),
    ("GME-2003", "راشد المكناني", "مندوب مبيعات", "GMD-11", "GME-2002", "موظف", 750),
    ("GME-2004", "عهود الرقروقي", "أخصائية تسويق", "GMD-11", "GME-2002", "موظف", 500),
    ("GME-2101", "حمد النقداني", "مدير إدارة المستودعات", "GMD-12", "GME-1020", "مدير إدارة", 2450),
    ("GME-2102", "سارة الوبراني", "رئيسة قسم قطع الغيار", "GMD-12", "GME-2101", "رئيس قسم", 1450),
    ("GME-2103", "ماهر السليلاني", "أمين مستودع", "GMD-12", "GME-2102", "موظف", 1050),
]

# counterparty id, name, role, what the group deals in with it, tax number, commercial register, days since the first
# deal (counted back)
COUNTERPARTIES = [
    ("GMP-201", "شركة سدفان للضواغط والتبريد", "مورد", "ضواغط ومكونات التبريد", "399900000002013", "9999000201", 2100),
    ("GMP-202", "مصنع لوذمار لأنابيب النحاس", "مورد", "أنابيب ووصلات النحاس", "399900000002023", "9999000202", 1900),
    ("GMP-203", "شركة وشيمار لأنظمة التحكم", "مورد", "لوحات التحكم والحساسات", "399900000002033", "9999000203", 1600),
    ("GMP-204", "مؤسسة حزمران للنقل", "مورد", "نقل الأجهزة بين المصنع والمستودعات", "399900000002043", "9999000204", 1300),
    ("GMP-205", "شركة طيفران للفنادق", "عميل", "شراء مكيفات نسماف وصيانتها", "399900000002053", "9999000205", 1500),
    ("GMP-206", "شركة رسيلان للأغذية", "عميل", "وحدات تكييف للمستودعات والمعامل", "399900000002063", "9999000206", 1250),
    ("GMP-207", "شركة ديمافا لتقنية المعلومات", "مورد", "الأجهزة والبرامج والاشتراكات", "399900000002073", "9999000207", 1150),
    ("GMP-208", "مؤسسة قرنوفا للتجهيزات المكتبية", "مورد", "الأثاث واللوازم المكتبية وتجهيز المعارض", "399900000002083", "9999000208", 980),
    ("GMP-209", "شركة ندفار للأعمال الكهروميكانيكية", "مورد", "أعمال الصيانة من الباطن", "399900000002093", "9999000209", 890),
    ("GMP-210", "شركة بلسمار للرعاية الصحية", "عميل", "تكييف العيادات", "399900000002103", "9999000210", 760),
    ("GMP-211", "مدارس علمار الأهلية", "عميل", "تكييف الفصول", "399900000002113", "9999000211", 640),
    ("GMP-212", "شركة مشكوران للعدد الصناعية", "مورد", "العدد والمعدات والأرفف", "399900000002123", "9999000212", 1700),
    ("GMP-213", "شركة ركنوفا العقارية", "عميل", "توريد وتركيب وحدات التكييف المجمعة", "399900000002133", "9999000213", 830),
    ("GMP-221", "هيئة مرافق زيمران (جهة حكومية، محاكاة)", "جهة طارحة", "منافسات تكييف المباني والمدارس", "399900000002213", "9999000221", 1400),
    ("GMP-222", "مركز نقفار للخدمات الصحية (جهة حكومية، محاكاة)", "جهة طارحة", "منافسات الصيانة والتشغيل", "399900000002223", "9999000222", 900),
    ("GMP-223", "معهد سلودان للتدريب التقني (جهة حكومية، محاكاة)", "جهة طارحة", "منافسات توريد الوحدات", "399900000002233", "9999000223", 520),
]


def build(today: date) -> dict:
    return {
        "rg_entities": {e: {"id": e, "name": n, "name_en": en, "city": city, "staff_count": staff, "tax_number": tax,
                            "commercial_register": register, "what_it_does": w}
                        for e, n, en, city, staff, tax, register, w in ENTITIES},
        "rg_departments": {d: {"id": d, "name": n, "entity_id": e, "head_id": h} for d, n, e, h in DEPARTMENTS},
        "rg_employees": {e: {"id": e, "name": n, "title": t, "department_id": dep, "manager_id": m, "level": level,
                             "joined_on": d_ago(today, days)}
                         for e, n, t, dep, m, level, days in EMPLOYEES},
        "rg_counterparties": {c: {"id": c, "name": n, "role": role, "deals_in": deals, "tax_number": tax,
                                  "commercial_register": register, "first_deal_on": d_ago(today, days)}
                              for c, n, role, deals, tax, register, days in COUNTERPARTIES},
    }


def counts(d: dict) -> dict:
    return {"الجهات المتعاملة": len(d.get("rg_counterparties", {}))}


# ---------------------------------------------------------------- what the systems import

def employee_of(d: dict, ident) -> dict | None:
    return d.get("rg_employees", {}).get(str(ident or "").strip().upper())


def named(d: dict, ident) -> str:
    """An employee as a sentence names them: عبدالرحمن السدراوي (GME-1102، أخصائي عقود)."""
    e = employee_of(d, ident)
    return f"{e['name']} ({e['id']}، {e['title']})" if e else str(ident)


def counterparty_of(d: dict, ident) -> dict | None:
    return d.get("rg_counterparties", {}).get(str(ident or "").strip().upper())


def entity_of(d: dict, ident) -> dict | None:
    return d.get("rg_entities", {}).get(str(ident or "").strip().upper())


def department_of(d: dict, ident) -> dict | None:
    return d.get("rg_departments", {}).get(str(ident or "").strip().upper())


def level_of(d: dict, ident) -> str | None:
    """The المستوى الوظيفي of an employee: تنفيذي, مدير إدارة, رئيس قسم or موظف."""
    e = employee_of(d, ident)
    return e["level"] if e else None


def managers_of(d: dict, ident) -> list:
    """The people above an employee, nearest first: the manager, the manager's manager, and so on."""
    out, seen = [], {str(ident or "").strip().upper()}
    person = employee_of(d, ident)
    while person and person.get("manager_id") and person["manager_id"] not in seen:
        seen.add(person["manager_id"])
        person = employee_of(d, person["manager_id"])
        if person:
            out.append(person)
    return out


def approver_of(d: dict, ident, level: str) -> dict | None:
    """Who approves for this employee where a rule names a level (رئيس القسم, مدير الإدارة, تنفيذي) or a person (المدير
    المالي, الرئيس التنفيذي).

    For a level: the first person above the employee who holds it or a higher one. So nobody approves their own claim
    or request, and where the line holds no one of the level (إدارة تقنية المعلومات has no رئيس قسم) the next person above
    does. For a named person: that person, or the first person above them where they are the employee. None where the
    employee is not in the register or has no one above them.
    """
    above = managers_of(d, ident)
    if not above:
        return None
    if level in NAMED_APPROVERS:
        person = employee_of(d, NAMED_APPROVERS[level])
        return above[0] if person["id"] == employee_of(d, ident)["id"] else person
    wanted = LEVELS.index(LEVEL_NAMES[level])
    return next((p for p in above if LEVELS.index(p["level"]) >= wanted), None)

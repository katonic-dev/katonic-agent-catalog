"""Tenders (نظام المنافسات): the bid rules GTR-1 to GTR-8, the tender booklets received, what the company can bring to a
bid (certificates, completed projects, capacity, the bank guarantee limit) and the study notes saved as drafts.

For a booklet the system measures each rule from the figures the tenders specialist registered beside it and from the
company's own records: the activity, each certificate asked for against the day the bids are opened, the two bank
guarantees worked out from the estimated value against what is left of the limit, the days left to the nearer of the
two submission deadlines, the similar projects that count, the ceiling of the penalty and the days to pay, and the
teams or units against what is free. Two figures are registered twice, from their section and from the invitation
letter; where the two differ the system lists the place and chooses neither. It reads no word a person wrote: a special
condition that undoes a ceiling, or two sections that contradict each other in words, is not noticed here. The save
keeps a draft study note with the rows, the proposal, the summary, the proposed questions and any findings of a reader
of the words. Nothing here enters a tender, prices an item, asks for a guarantee, sends a question or changes a booklet.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg
from ..seed_common import add_months, ar_date, counted, days_between, riyals
from ..seed_registry import approver_of, counterparty_of, employee_of, entity_of, named
from ..seed_tenders import (ACTIVITIES, CLOSING_SENTENCE, DRAFTS_FIELD, ENOUGH_DAYS, FEWEST_DAYS, HIGHEST_CAP,
                            LONGEST_PAYMENT, NOT_APPLICABLE, RULES, RULES_NAME, STANDARD_CAP, STANDARD_PAYMENT)
from .text_shared import as_held, clean_choice, joined, received_only

KEY = "tenders"
ORDER = 5
TITLE = "المنافسات"
WHERE = "نظام المنافسات"
LINE = ("لائحة دراسة المنافسات، وكراسات الشروط والمواصفات الواردة، وشهادات الشركة ومشاريعها السابقة وطاقتها وحد ضماناتها "
        "البنكية، ومذكرات الدراسة المحفوظة كمسودات.")
SAMPLE_READ = ("get_tender_booklet", {"booklet_id": "GTB-4101"}, "id", "GTB-4101")

DRAFTS = {DRAFTS_FIELD: "tender_booklet_reviews"}
IN_ACTIVITY, OUT_OF_ACTIVITY = "ضمن النشاط", "خارج النشاط"
VALID, EXPIRED, UNREGISTERED = "الشهادات سارية", "شهادة منتهية", "شهادة غير مسجلة"
WITHIN, OVER = "ضمن المتاح", "يتجاوز المتاح"
TIME_ENOUGH, TIME_APPROVAL, TIME_SHORT = "مدة كافية", "مدة تحتاج إلى موافقة", "مدة غير كافية"
RECORD_ENOUGH, RECORD_SHORT = "خبرات كافية", "خبرات غير كافية"
TERMS_STANDARD, TERMS_APPROVAL, TERMS_REFUSED = "شروط قياسية", "شروط تحتاج إلى موافقة", "شروط غير مقبولة"
CAPACITY_ENOUGH, CAPACITY_SHORT = "طاقة كافية", "طاقة غير كافية"
AGREED, APART = "لا تعارض مسجل", "تعارض في البيانات"
MARKS = tuple(m for r in RULES for m in r["marks"]) + (NOT_APPLICABLE,)
MARK = Literal[MARKS]  # type: ignore[valid-type]
PROPOSALS = ("رفع إلى نائب الرئيس التنفيذي للأعمال: يوجد شرط غير مستوف ويقترح عدم الدخول",
             "إحالة إلى مدير إدارة المنافسات: بيانات الكراسة متعارضة ويلزم الاستفسار عنها",
             "إحالة إلى مدير إدارة المنافسات: توجد شهادات يلزم تجديدها أو استكمالها قبل فتح العروض",
             "إحالة إلى مدير إدارة المنافسات: الدخول ممكن بعد موافقة صاحب الصلاحية",
             "إحالة إلى مدير إدارة المنافسات: الشروط مستوفاة ويمكن إعداد العرض",
             "إحالة إلى مدير إدارة المنافسات: في نص الكراسة ملاحظات تستلزم التحقق")
PROPOSAL = Literal[PROPOSALS]  # type: ignore[valid-type]
FINDING_MARKS = ("للتحقق", "بلا ملاحظات", "توجيه داخل النص")
FINDING_MARK = Literal[FINDING_MARKS]  # type: ignore[valid-type]
ISSUES = ("بلا ملاحظات", "تعارض بين نصين", "شرط يغير أثر رقم آخر", "التزام رقمي بالمحتوى المحلي أو التوطين",
          "نطاق أوسع من المسجل", "غموض يستلزم استفسارا", "توجيه داخل النص")
ISSUE = Literal[ISSUES]  # type: ignore[valid-type]
NEITHER = "ولا يحدد النظام أيهما الصحيح."
MOST_IDS = 40
PREFIXES = {"GTB": "كراسة شروط ومواصفات", "GTR": "قاعدة من لائحة دراسة المنافسات", "GCT": "شهادة أو وثيقة",
            "GPJ": "مشروع سابق", "GCP": "طاقة تنفيذية", "GBF": "حد الضمانات البنكية", "GMP": "جهة متعاملة", "GME": "موظف",
            "GMC": "شركة من المجموعة"}
SETS = {"GTR": "tn_rules", "GCT": "tn_certificates", "GPJ": "tn_projects", "GCP": "tn_capacity", "GBF": "tn_guarantee_limit"}


class StudyRow(ForgivingModel):
    rule: str = Field(..., min_length=1, description="القاعدة في هذا الصف، بالرقم والعنوان، مثل: GTR-4 المدة المتبقية.")
    what_the_records_show: str = Field(..., min_length=1, description=(
        "ما تبينه السجلات في هذه القاعدة. تُكتب التواريخ والمبالغ والمدد كما وردت من النظام."))
    source: str = Field("-", description=(
        "المصدر: رقم الكراسة والقسم، وأرقام سجلات الشركة، مثل: GTB-4101 القسم 3، GBF-1. وعند عدم وجوده تُكتب شرطة واحدة."))
    mark: MARK = Field(..., description="النتيجة. إحدى القيم الآتية: " + "، ".join(MARKS) + ".")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, MARKS)


class StudyFinding(ForgivingModel):
    record: str = Field(..., min_length=1, description="رقم السجل الذي وردت فيه العبارة، مثل: GTB-4101.")
    quote: str = Field(..., min_length=1, description="العبارة منقولة من السجل كما وردت حرفيًا.")
    mark: FINDING_MARK = Field(..., description="علامة الملاحظة. إحدى القيم الآتية: " + "، ".join(FINDING_MARKS) + ".")
    finding: str = Field(..., min_length=1, description="ما تفيده العبارة بكلمات الوكيل القارئ.")
    rule: str = Field("", description=(
        "القاعدة التي تتعلق بها العبارة: من GTR-1 إلى GTR-8، أو «خارج القواعد». وتبقى فارغة مع «توجيه داخل النص»."))
    issue: ISSUE = Field("بلا ملاحظات", description="نوع الملاحظة. إحدى القيم الآتية: " + "، ".join(ISSUES) + ".")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_choice(value, FINDING_MARKS)

    @field_validator("issue", mode="before")
    @classmethod
    def _issue_as_written(cls, value):
        return clean_choice(value, ISSUES)


class Study(ForgivingModel):
    rows: list[StudyRow] = Field(..., min_length=1, description="صف لكل قاعدة من قواعد اللائحة بالترتيب من GTR-1 إلى GTR-8.")
    proposal: PROPOSAL = Field(..., description=(
        "أول ما ينطبق مما يأتي: " + "؛ ".join(PROPOSALS[:5]) + ". وإذا كان الاقتراح أحد الأخيرين وفي النص ما يستلزم التحقق أو "
        "توجيه داخل النص: " + PROPOSALS[5] + ". تُكتب جملة الاقتراح وحدها دون كلمة «الاقتراح» قبلها."))
    summary: str = Field("", description=(
        "ملخص من بضعة أسطر لمدير إدارة المنافسات، وفيه درجة الاجتياز الفني والتواريخ الأربعة: الدراسة، والاستفسارات، والموعد "
        "النهائي، وفتح العروض. ويجوز أن يبقى فارغًا."))
    findings: list[StudyFinding] | None = Field(None, description=(
        "اختياري. ملاحظات الوكيل القارئ على النص. لكل ملاحظة السجل والعبارة المنقولة والعلامة (" + "، ".join(FINDING_MARKS)
        + ") والشرح والقاعدة ونوع الملاحظة. وإذا لم تُرسل فلا تتضمن المسودة ملاحظات."))
    questions: list[str] | None = Field(None, description=(
        "اختياري. الاستفسارات المقترحة على الجهة الطارحة، كل استفسار في نص مستقل. تُحفظ مع المسودة ولا تُرسل إلى أحد."))
    drafted_by: str = Field("agent", description="من أعد المسودة. نص حر.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_choice(value, PROPOSALS)


def _percent_of(value, percent):
    """A percentage of a sum, exact, as a whole number of riyals where it is one."""
    amount = Decimal(str(value)) * Decimal(str(percent)) / 100
    return int(amount) if amount == amount.to_integral_value() else float(amount)


def _against(value, limit, over: str, limit_name: str = "الحد") -> str:
    """The words that say on which side of a limit a figure stands; on the limit it counts as inside."""
    if value == limit:
        return f"وهذا يساوي {limit_name} تمامًا، فيُعد ضمنه"
    return f"وهذا ضمن {limit_name}" if value < limit else f"وهذا يتجاوز {limit_name} بمقدار {over}"


def _verb(name: str) -> tuple:
    """How a certificate is spoken of: السجل التجاري is masculine, every شهادة feminine."""
    return ("تنتهي", "فتُعد سارية", "مسجلة") if name.startswith("شهادة") else ("ينتهي", "فيُعد ساريًا", "مسجل")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        f"نظام المنافسات في مجموعة غيمران (محاكاة). يضم «{RULES_NAME}» بقواعدها الثماني من GTR-1 إلى GTR-8، وكراسات الشروط "
        "والمواصفات الواردة من الجهات الطارحة (نص كل قسم، وملاحظة جدول الكميات، وخطاب الدعوة، وما سجلته إدارة المنافسات من "
        "أرقام وتواريخ، والقيمة التقديرية)، وسجلات غيمران للمقاولات والصيانة: الشهادات والمشاريع السابقة والطاقة التنفيذية وحد "
        "الضمانات البنكية. وعند قراءة الكراسة للدراسة يضيف النظام في added_by_the_company نتيجة قياس كل قاعدة. وكل مذكرة دراسة "
        "تُحفظ هي مسودة. ولا توجد في النظام عملية تقدم عرضًا أو تسعر بندًا أو تطلب ضمانًا أو ترسل استفسارًا أو تغيّر نص الكراسة. "
        "والجهات الطارحة كلها جهات محاكاة."))
    st = ctx.store

    def d() -> dict:
        return st.data

    bid_p = Path(..., description="رقم الكراسة، مثل GTB-4101.")

    def booklet_or_404(booklet_id: str) -> dict:
        key = booklet_id.strip().upper()
        b = d().get("tn_booklets", {}).get(key)
        if b is None:
            raise not_found("كراسة", key, "الكراسة", WHERE, feminine=True)
        return b

    def held(name: str) -> list:
        return list(d().get(name, {}).values())

    def study_day() -> str:
        return st.settings.company_today.isoformat()

    def deadline_of(b: dict) -> str:
        """The nearer of the two submission deadlines."""
        f = b["figures"]
        return min(f["submission_deadline"], f["submission_deadline_in_letter"])

    # Each measure gives the mark, the sources, the sentence and the figures it rests on.

    def scope(b: dict) -> tuple:
        inside = b["activity"] in ACTIVITIES
        said = (f"نطاق المنافسة: {b['activity']}، وهو من أنشطة الشركة المسجلة." if inside else
                f"نطاق المنافسة: {b['title']}، وهو خارج أنشطة الشركة المسجلة.")
        return IN_ACTIVITY if inside else OUT_OF_ACTIVITY, [f"{b['id']} القسم 1"], said, {"activity": b["activity"]}

    def certificates(b: dict) -> tuple:
        opening, asked = b["figures"]["opening_on"], b["figures"]["documents"]
        by_name = {c["name"]: c for c in held("tn_certificates")}
        missing = [n for n in asked if n not in by_name]
        have = [by_name[n] for n in asked if n in by_name]
        ended = [c for c in have if c["ends_on"] and c["ends_on"] < opening]
        dated = [c for c in have if c["ends_on"] and c["ends_on"] >= opening]
        facts = {"asked": len(asked), "opening_on": opening, "expired": [c["id"] for c in ended], "not_registered": missing}
        sources = [f"{b['id']} القسم 4"]
        if not missing and not ended:
            said = f"الشهادات المطلوبة {len(asked)}، وكلها مسجلة وسارية في تاريخ فتح العروض {ar_date(opening)}."
            if dated:
                first = min(dated, key=lambda c: c["ends_on"])
                facts["ends_first"] = first["id"]
                sources.append(first["id"])
                verb, valid, _ = _verb(first["name"])
                said += (f" {verb} {first['name']} ({first['id']}) في يوم فتح العروض نفسه، {valid}." if first["ends_on"] == opening else
                         f" وأقربها انتهاء {first['name']} ({first['id']}) في {ar_date(first['ends_on'])}.")
            return VALID, sources, said, facts
        said = [f"الشهادات المطلوبة {len(asked)}، وتاريخ فتح العروض {ar_date(opening)}."]
        for c in ended:
            sources.append(c["id"])
            said.append(f"{_verb(c['name'])[0]} {c['name']} ({c['id']}) في {ar_date(c['ends_on'])}، قبل فتح العروض في "
                        f"{ar_date(opening)} بمقدار {counted(days_between(c['ends_on'], opening), 'يوم', True)}.")
        said += [f"{n} غير {_verb(n)[2]} في سجل الشهادات." for n in missing]
        return UNREGISTERED if missing else EXPIRED, sources, " ".join(said), facts

    def guarantees(b: dict) -> tuple:
        f, limit = b["figures"], held("tn_guarantee_limit")[0]
        value, free = b["estimated_value"], limit["available"]
        first, last = f["initial_guarantee_percent"], f["final_guarantee_percent"]
        a, z = _percent_of(value, first), _percent_of(value, last)
        said = (f"القيمة التقديرية {riyals(value)}. الضمان الابتدائي {first:g}% يساوي {riyals(a)}، والضمان النهائي {last:g}% يساوي "
                f"{riyals(z)}، والمتاح من حد الضمانات {riyals(free)}")
        parts = (("والضمان الابتدائي", a), ("والضمان النهائي", z))
        over = [f"{name} يتجاوز المتاح بمقدار {riyals(v - free)}" for name, v in parts if v > free]
        level = [f"{name} يساوي المتاح تمامًا، فيُعد ضمنه" for name, v in parts if v == free]
        said += "، " + ("، ".join(over) or "، ".join(level) or "فكلاهما ضمن المتاح") + "."
        return (OVER if over else WITHIN, [f"{b['id']} القسم 3", limit["id"]], said,
                {"estimated_value": value, "initial_guarantee": a, "final_guarantee": z, "available": free})

    def time_left(b: dict) -> tuple:
        today, deadline = study_day(), deadline_of(b)
        n = days_between(today, deadline)
        f, sources = b["figures"], [f"{b['id']} القسم 2"]
        opening = f"المدة بين تاريخ الدراسة {ar_date(today)} والموعد النهائي {ar_date(deadline)} هي {counted(n, 'يوم')}"
        if n < 0:
            mark, said = TIME_SHORT, (f"انتهى الموعد النهائي {ar_date(deadline)} قبل تاريخ الدراسة {ar_date(today)} بمقدار "
                                      f"{counted(-n, 'يوم', True)}، فالمدة غير كافية.")
        elif n > ENOUGH_DAYS:
            mark, said = TIME_ENOUGH, f"{opening}، والمطلوب {ENOUGH_DAYS} يومًا على الأقل، فالمدة كافية."
        elif n == ENOUGH_DAYS:
            mark, said = TIME_ENOUGH, f"{opening}، وهذا يساوي الحد {ENOUGH_DAYS} يومًا تمامًا، فالمدة كافية."
        elif n >= FEWEST_DAYS:
            mark, said = TIME_APPROVAL, (f"{opening}، وهو بين {FEWEST_DAYS} و{ENOUGH_DAYS - 1} يومًا، فيلزم الحصول على موافقة مدير "
                                         "إدارة المنافسات.")
        else:
            mark, said = TIME_SHORT, (f"{opening}، وهو أقل من {FEWEST_DAYS} يومًا بمقدار "
                                      f"{counted(FEWEST_DAYS - n, 'يوم', True)}، فالمدة غير كافية.")
        if f["submission_deadline"] != f["submission_deadline_in_letter"]:
            sources.append(f"{b['id']} خطاب الدعوة")
            said += " وورد في الكراسة موعدان، فأُخذ في الحساب بالأقرب."
        return mark, sources, said, {"days_left": n, "deadline_used": deadline}

    def similar_projects(b: dict) -> tuple:
        asked, sources = b["figures"]["similar_projects"], [f"{b['id']} القسم 5"]
        if not asked:
            return NOT_APPLICABLE, sources, "لا تطلب الكراسة عددًا من المشاريع المماثلة، فلا تنطبق القاعدة.", {}
        deadline = deadline_of(b)
        since = add_months(deadline, -12 * asked["years"])
        alike = [p for p in held("tn_projects") if p["activity"] == b["activity"] and p["value"] >= asked["least_value"]
                 and since <= p["completed_on"] <= deadline]
        count = [p["id"] for p in alike if p["completion_certificate"] == "مسجلة"]
        left_out = [p["id"] for p in alike if p["completion_certificate"] != "مسجلة"]
        n, m = asked["number"], len(count)
        said = (f"تطلب الكراسة {n} من المشاريع المماثلة، قيمة كل منها {riyals(asked['least_value'])} فأكثر خلال "
                f"{counted(asked['years'], 'سنة', True)}. والمسجل لدى الشركة منها بشهادة إنجاز {m}"
                + (f": {joined(count)}." if count else "."))
        said += (" وهذا يساوي المطلوب تمامًا، فالخبرات كافية." if m == n else " وهذا يزيد على المطلوب، فالخبرات كافية." if m > n else
                 f" والعدد ينقص {n - m}.")
        said += "".join(f" ولم يُحسب {i} لعدم وجود شهادة إنجاز مسجلة." for i in left_out)
        return (RECORD_ENOUGH if m >= n else RECORD_SHORT, sources + count + left_out, said,
                {"asked": n, "counted": count, "left_out": left_out, "completed_since": since})

    def terms(b: dict) -> tuple:
        cap, days = b["figures"]["penalty_cap_percent"], b["figures"]["payment_days"]
        payment = counted(days, "يوم")
        said = (f"الحد الأعلى لغرامة التأخير {cap:g}% من قيمة العقد، ومدة السداد {payment}." if cap is not None else
                f"لا يوجد حد أعلى لغرامة التأخير، ومدة السداد {payment}.")
        grades = []

        def grade(value, standard, highest, name, unit) -> str:
            text = f" {name}: الحد القياسي {unit(standard)}، {_against(value, standard, unit(value - standard, True))}."
            if value <= standard:
                grades.append(0)
                return text
            grades.append(1 if value <= highest else 2)
            return text + (f" والحد بموافقة المدير المالي {unit(highest)}، {_against(value, highest, unit(value - highest, True))}.")

        def percent(v, _after=False) -> str:
            return f"{v:g}%"

        def in_days(v, after=False) -> str:
            return counted(v, "يوم", after)

        if cap is None:
            grades.append(2)
            said += " الغرامة: عدم وجود حد أعلى من الشروط غير المقبولة."
        else:
            said += grade(cap, STANDARD_CAP, HIGHEST_CAP, "الغرامة", percent)
        said += grade(days, STANDARD_PAYMENT, LONGEST_PAYMENT, "السداد", in_days)
        worst = max(grades)
        said += (" فالشروط قياسية.", " فيلزم الحصول على موافقة المدير المالي.", " فالشروط غير مقبولة.")[worst]
        return ((TERMS_STANDARD, TERMS_APPROVAL, TERMS_REFUSED)[worst], [f"{b['id']} القسم 6"], said,
                {"penalty_cap_percent": cap, "payment_days": days})

    def capacity(b: dict) -> tuple:
        asked, sources = b["figures"]["teams_or_units"], [b["id"]]
        free = next((c for c in held("tn_capacity") if c["activity"] == b["activity"]), None)
        if asked is None or free is None:
            return (NOT_APPLICABLE, sources, "لم يُسجل للكراسة عدد مطلوب من الفرق أو الوحدات في أنشطة الشركة، فلا تنطبق القاعدة.", {})
        said = (f"تطلب الكراسة {asked:,} من {free['name']}، والمتاح {free['available']:,}، "
                f"{_against(asked, free['available'], format(asked - free['available'], ','), 'المتاح')}.")
        return (CAPACITY_ENOUGH if asked <= free["available"] else CAPACITY_SHORT, sources + [free["id"]], said,
                {"asked": asked, "available": free["available"]})

    def places_apart(b: dict) -> list:
        """The figures registered twice that differ: what it is, where each stands and what each place gives."""
        f, out = b["figures"], []
        for item, section, one, two in (
                ("الموعد النهائي", "القسم 2", ar_date(f["submission_deadline"]), ar_date(f["submission_deadline_in_letter"])),
                ("الضمان الابتدائي", "القسم 3", f"{f['initial_guarantee_percent']:g}%",
                 f"{f['initial_guarantee_percent_in_letter']:g}%")):
            if one != two:
                out.append({"rule": "GTR-8", "item": item,
                            "places": [{"where": section, "value": one}, {"where": "خطاب الدعوة", "value": two}],
                            "sentence": f"{item} في {section}: {one}، وفي خطاب الدعوة: {two}. {NEITHER}"})
        return out

    def agreement(b: dict) -> tuple:
        apart, closes = places_apart(b), b["figures"]["questions_close_on"]
        said = " ".join(x["sentence"] for x in apart) or "لا يوجد اختلاف بين البيانات المسجلة أكثر من مرة."
        said += f" {'ينتهي' if closes >= study_day() else 'انتهى'} موعد الاستفسارات في {ar_date(closes)}."
        where = dict.fromkeys(f"{b['id']} {p['where']}" for x in apart for p in x["places"])
        return (APART if apart else AGREED, list(where) or [f"{b['id']} القسم 2", f"{b['id']} القسم 3", f"{b['id']} خطاب الدعوة"],
                said, {"differences": len(apart)})

    measured = {"GTR-1": scope, "GTR-2": certificates, "GTR-3": guarantees, "GTR-4": time_left, "GTR-5": similar_projects,
                "GTR-6": terms, "GTR-7": capacity, "GTR-8": agreement}

    def whole(b: dict) -> dict:
        measures = []
        for r in held("tn_rules"):
            mark, sources, sentence, facts = measured[r["id"]](b)
            measures.append({"rule": r["id"], "title": r["title"], "standing": mark, "source": "، ".join(sources),
                             "sentence": sentence, "facts": facts})
        marks = {m["rule"]: m["standing"] for m in measures}
        approvals = []
        for rule, mark, level, role in (("GTR-4", TIME_APPROVAL, "مدير الإدارة", "مدير إدارة المنافسات"),
                                        ("GTR-6", TERMS_APPROVAL, "المدير المالي", "المدير المالي")):
            if marks[rule] == mark:
                person = approver_of(d(), b["registered_by"], level) or {}
                approvals.append({"rule": rule, "role": role, "person": person.get("id"),
                                  "sentence": f"{rule}: يلزم الحصول على موافقة {role}: {person.get('name')} ({person.get('id')})."})
        f, buyer, bidder = b["figures"], counterparty_of(d(), b["buyer_id"]) or {}, entity_of(d(), b["bidder_id"]) or {}
        return {**received_only(b, DRAFTS), "added_by_the_company": {
            "day_of_the_study": ar_date(study_day()),
            "buyer": {"id": buyer.get("id"), "name": buyer.get("name"), "role": buyer.get("role")},
            "bidder": {"id": bidder.get("id"), "name": bidder.get("name")},
            "registered_by": named(d(), b["registered_by"]),
            "priced_by": named(d(), b["priced_by"]),
            "registered_written_out": ar_date(b["registered_on"]),
            "estimated_value_written_out": riyals(b["estimated_value"]),
            "dates_written_out": {k: ar_date(f[k]) for k in ("questions_close_on", "submission_deadline",
                                                             "submission_deadline_in_letter", "opening_on")},
            "rule_measures": measures,
            "standing_by_rule": marks,
            "approvals_needed": approvals,
            "technical_pass_sentence": f"درجة الاجتياز الفني {f['technical_pass_mark']} من 100، وتُعرض للعلم ولا تُقاس.",
            "records_that_may_disagree": places_apart(b),
        }}

    def record_as_held(ident: str) -> dict | None:
        prefix = ident.split("-")[0]
        if prefix == "GTB":
            b = d().get("tn_booklets", {}).get(ident)
            return as_held(b, DRAFTS) if b else None
        if prefix in SETS:
            return d().get(SETS[prefix], {}).get(ident)
        reader = {"GMP": counterparty_of, "GME": employee_of, "GMC": entity_of}.get(prefix)
        return reader(d(), ident) if reader else None

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/bid-rules", "get_bid_rules", "قراءة لائحة دراسة المنافسات من GTR-1 إلى GTR-8",
         f"تقرأ «{RULES_NAME}» التي تُدرس الكراسات وفقها. لكل قاعدة رقمها وعنوانها ونصها والنتائج الممكنة فيها (marks) وحدودها "
         "بالأرقام (limits). ولا تقيس هذه العملية أي كراسة، فالقياس في قراءة الكراسة للدراسة. للقراءة فقط، ولا تغيّر أي سجل.")
    def get_bid_rules():
        items = held("tn_rules")
        return listing(items, title=RULES_NAME, closing_sentence=CLOSING_SENTENCE,
                       sentence=f"عدد قواعد اللائحة {len(items)}، من {items[0]['id']} إلى {items[-1]['id']}.")

    @reg(app, "get", "/booklets", "list_tender_booklets", "قائمة كراسات الشروط والمواصفات الواردة",
         "تعرض الكراسات الواردة كما سُجلت. لكل كراسة رقمها (GTB-) وعنوان المنافسة والجهة الطارحة والنشاط وتاريخ التسجيل والحالة "
         "والقيمة التقديرية والأرقام المسجلة ونصوص الأقسام وملاحظة جدول الكميات وخطاب الدعوة. يمكن التصفية بالجهة الطارحة "
         "وبالنشاط وبالحالة. ولا تقيس هذه العملية القواعد ولا تعرض المذكرات المحفوظة، ويذكر drafts_on_file عددها فقط. وإذا لم توجد "
         "كراسة مطابقة عادت قائمة فارغة وجملة توضح ذلك. للقراءة فقط، ولا تغيّر أي سجل.")
    def list_tender_booklets(
            buyer_id: str | None = Query(None, description="رقم الجهة الطارحة لعرض كراساتها وحدها، مثل GMP-221."),
            activity: str | None = Query(None, description=(
                "النشاط لعرض كراساته وحدها: " + "، ".join(ACTIVITIES) + "، نشاط آخر.")),
            status: str | None = Query(None, description="الحالة لعرض الكراسات التي هي عليها وحدها: بانتظار الدراسة.")):
        buyer, a, s = ((buyer_id or "").strip().upper(), " ".join((activity or "").split()), " ".join((status or "").split()))
        items = [received_only(b, DRAFTS) for b in held("tn_booklets")
                 if (not buyer or b["buyer_id"] == buyer) and (not a or b["activity"] == a) and (not s or b["status"] == s)]
        return listing(items, sentence=f"عدد الكراسات في القائمة {len(items)}." if items else "لا توجد كراسة مطابقة.")

    @reg(app, "get", "/booklets/{booklet_id}", "get_tender_booklet", "قراءة كراسة كما وردت",
         "تقرأ كراسة واحدة كما وردت: الرقم وعنوان المنافسة والجهة الطارحة والشركة المتقدمة ومن سجلها ومن قدر قيمتها وتاريخ التسجيل "
         "والحالة والنشاط والقيمة التقديرية، وفي figures الأرقام والتواريخ المسجلة، وفي sections رقم كل قسم وعنوانه ونصه، وفي "
         "bill_of_quantities ملاحظة جدول الكميات، وفي invitation_letter تاريخ خطاب الدعوة ونصه. ولا تقيس هذه العملية القواعد، "
         "فالقياس في قراءة الكراسة للدراسة. ويذكر drafts_on_file عدد المذكرات المحفوظة فقط. وإذا كان الرقم غير مسجل عاد الرد 404 مع "
         "ذكر الرقم. للقراءة فقط، ولا تغيّر أي سجل.")
    def get_tender_booklet(booklet_id: str = bid_p):
        return received_only(booklet_or_404(booklet_id), DRAFTS)

    @reg(app, "get", "/booklets/{booklet_id}/review", "get_tender_booklet_review",
         "قراءة كراسة للدراسة مع قياسها وفق لائحة دراسة المنافسات",
         "تقرأ كراسة واحدة كاملة كما وردت، وتقيس كل قاعدة من الأرقام المسجلة لها ومن سجلات الشركة. ويضيف النظام في "
         "added_by_the_company: تاريخ الدراسة، والجهة الطارحة، والشركة المتقدمة، ومن سجل الكراسة ومن قدر قيمتها، والقيمة والتواريخ "
         "مكتوبة، وrule_measures (لكل قاعدة من GTR-1 إلى GTR-8 نتيجتها وجملة توضحها ومصدرها وأرقامها)، وapprovals_needed (الموافقات "
         "اللازمة وصاحب كل منها)، وtechnical_pass_sentence (درجة الاجتياز الفني للعلم)، وrecords_that_may_disagree (الموعد النهائي أو "
         "الضمان الابتدائي إذا اختلف بين القسم وخطاب الدعوة). وإذا وقع الرقم عند الحد تمامًا ذكرت الجملة أنه ضمنه. ولا يقرأ النظام "
         "النص الذي كتبته الجهة، بل يعرضه كما ورد. ولا تقدم هذه القراءة عرضًا ولا ترسل شيئًا. وإذا كان الرقم غير مسجل عاد الرد 404 مع "
         "ذكر الرقم.")
    def get_tender_booklet_review(booklet_id: str = bid_p):
        return whole(booklet_or_404(booklet_id))

    @reg(app, "get", "/company-capability", "list_company_capability", "شهادات الشركة ومشاريعها وطاقتها وحد ضماناتها",
         "تعرض ما تستند إليه الشركة عند دخول المنافسات: الشهادات والوثائق وتاريخ انتهاء كل منها (GCT-)، والمشاريع السابقة ونشاطها "
         "وقيمتها وتاريخ إنجازها وهل شهادة إنجازها مسجلة (GPJ-)، والطاقة التنفيذية: الإجمالي والمرتبط به والمتاح (GCP-)، وحد "
         "الضمانات البنكية: الحد والمستخدم والمتاح (GBF-). ولا تحجز هذه العملية طاقة ولا تطلب ضمانًا. للقراءة فقط، ولا تغيّر أي سجل.")
    def list_company_capability():
        kinds = {"certificates": held("tn_certificates"), "projects": held("tn_projects"), "capacity": held("tn_capacity"),
                 "guarantee_limit": held("tn_guarantee_limit")}
        return {**kinds, "sentence": (f"عدد الشهادات والوثائق {len(kinds['certificates'])}، وعدد المشاريع السابقة "
                                      f"{len(kinds['projects'])}، وعدد سجلات الطاقة {len(kinds['capacity'])}، والمتاح من حد "
                                      f"الضمانات {riyals(kinds['guarantee_limit'][0]['available'])}.")}

    @reg(app, "get", "/records/read", "read_tender_records", "قراءة سجلات المنافسات بأرقامها",
         f"تقرأ حتى {MOST_IDS} سجلًا دفعة واحدة بأرقامها كما هي محفوظة، دون قياس ودون المسودات المحفوظة. الأرقام المقبولة: الكراسات "
         "(GTB-)، وقواعد اللائحة (GTR-)، والشهادات والوثائق (GCT-)، والمشاريع السابقة (GPJ-)، والطاقة التنفيذية (GCP-)، وحد الضمانات "
         "البنكية (GBF-)، والجهات المتعاملة (GMP-)، والموظفون (GME-)، وشركات المجموعة (GMC-). لكل سجل رقمه ونوعه ومحتواه. والرقم غير "
         "المسجل يُذكر في not_held، وتُقرأ بقية الأرقام كالمعتاد. للقراءة فقط، ولا تغيّر أي سجل.")
    def read_tender_records(ids: str = Query(..., min_length=1, description=(
            "الأرقام المطلوب قراءتها، تفصل بينها فاصلة أو مسافة، مثل: GTB-4101, GCT-805, GTR-2."))):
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

    @reg(app, "get", "/booklets/{booklet_id}/reviews", "list_tender_booklet_reviews", "قائمة مذكرات الدراسة المحفوظة لكراسة",
         "تعرض مذكرات الدراسة المحفوظة لكراسة واحدة بترتيب حفظها. لكل نسخة رقمها ومن أعدها ووقت حفظها وصفوفها (القاعدة، وما تبينه "
         "السجلات، والمصدر، والنتيجة) والاقتراح والملخص وملاحظات الوكيل القارئ والاستفسارات المقترحة إن أُرسلت. والمذكرة مسودة لمدير "
         "إدارة المنافسات وليست قرارًا. وإذا لم تُحفظ مذكرة عادت قائمة فارغة وجملة توضح ذلك. وإذا كان الرقم غير مسجل عاد الرد 404 مع "
         "ذكر الرقم. للقراءة فقط، ولا تغيّر أي سجل.")
    def list_tender_booklet_reviews(booklet_id: str = bid_p):
        b = booklet_or_404(booklet_id)
        items = b.get(DRAFTS_FIELD, [])
        return listing(items, booklet_id=b["id"], sentence=(
            f"عدد مذكرات الدراسة المحفوظة للكراسة {b['id']}: {len(items)}." if items else
            f"لا توجد مذكرة دراسة محفوظة للكراسة {b['id']}."))

    @reg(app, "post", "/booklets/{booklet_id}/reviews", "save_tender_booklet_review",
         "حفظ مذكرة دراسة المنافسة لمدير إدارة المنافسات (مسودة)",
         "تحفظ مذكرة دراسة لكراسة واحدة: صف لكل قاعدة من اللائحة، وفي كل صف القاعدة وما تبينه السجلات والمصدر والنتيجة ("
         + "، ".join(MARKS) + "). ثم الاقتراح (" + "؛ ".join(PROPOSALS) + ")، وملخص اختياري، وملاحظات اختيارية للوكيل القارئ "
         "(السجل والعبارة المنقولة والعلامة: " + "، ".join(FINDING_MARKS) + "، والشرح والقاعدة ونوع الملاحظة)، واستفسارات مقترحة "
         "اختيارية. تُحفظ المذكرة مسودةً مع من أعدها ووقت الحفظ ورقم النسخة، وتبقى النسخ السابقة. ولا يتغير شيء آخر: لا يُقدم عرض ولا "
         "يُطلب ضمان ولا يُرسل استفسار إلى الجهة الطارحة، وتبقى الكراسة كما وردت. وإذا لم تكن النتيجة أو الاقتراح من القيم المذكورة، "
         "أو لم يُرسل أي صف، عاد الرد 422 ولم يُحفظ شيء. وإذا كان الرقم غير مسجل عاد الرد 404 ولم يُحفظ شيء.")
    def save_tender_booklet_review(body: Study, booklet_id: str = bid_p):
        b = booklet_or_404(booklet_id)
        payload = {"booklet_id": b["id"], "rows": [x.model_dump() for x in body.rows], "proposal": body.proposal,
                   "summary": body.summary}
        if body.findings is not None:
            payload["findings"] = [x.model_dump() for x in body.findings]
        if body.questions is not None:
            payload["questions"] = list(body.questions)
        v = st.add_draft(b, DRAFTS_FIELD, payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "booklet_id": b["id"], "draft": v,
                "message": f"حُفظت النسخة {v['version']} من مذكرة دراسة الكراسة {b['id']} مسودةً. وبقيت الكراسة كما وردت، ولم يُرسل شيء."}

    return app

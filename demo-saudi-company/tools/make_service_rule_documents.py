"""Write the after-sales rules (لائحة خدمات ما بعد البيع لمكيفات نسماف) of the saudi pack as documents, from the service
system's own records.

    python tools/make_service_rule_documents.py           write saudi/library/service-rules/
    python tools/make_service_rule_documents.py --check   write nothing; exit 1 if a document differs

The rules GSR-1 to GSR-8 are held by the service system of demo-saudi-company (saudi_company/seed_service.py). They are
written here as one Markdown file for each rule, for a knowledge source a person can search. So the documents cannot
drift from the records: change the seed and run the script.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVICE = HERE.parent
sys.path.insert(0, str(SERVICE))

from saudi_company.seed_common import counted, riyals  # noqa: E402
from saudi_company.seed_service import COMPRESSOR, DELIVERED, PRODUCT_CATEGORIES, RULES, SHOWROOM  # noqa: E402

OUT = SERVICE.parent / "saudi" / "library" / "service-rules"
NOTICE = ("> مجموعة غيمران مجموعة شركات افتراضية، ونسماف علامتها الافتراضية، وهذه الوثيقة بيانات محاكاة، ولا تصف شركة قائمة ولا "
          "منتجًا ولا جهة. واللائحة سياسة داخلية للمجموعة، ولا تنقل نص أي نظام.")


def file_name(r: dict) -> str:
    return "gsr-%02d.md" % int(r["id"].split("-")[1])


def warranty(r: dict, category: str) -> str:
    if category in r["no_warranty"]:
        return "لا ضمان"
    return counted(r["months"][category], "شهر") if category in r["months"] else counted(r["days"][category], "يوم")


def figures(r: dict) -> list:
    """What the system measures with, beside the text of the rule, with the side a figure on the limit falls on."""
    if r["id"] == "GSR-1":
        rows = [f"| {c} | {warranty(r, c)} |" for c in PRODUCT_CATEGORIES]
        return ["\n".join(["| فئة المنتج | مدة الضمان |", "|---|---|", *rows,
                           f"| {COMPRESSOR} في وحدة التكييف | {counted(r['compressor_months'], 'شهر')} |"]),
                "مثال: فاتورة بتاريخ 30 نوفمبر 2024 ومدة 24 شهرًا، فاليوم الأخير من الضمان 29 نوفمبر 2026، والبلاغ المستلم في ذلك "
                f"اليوم ضمن الضمان. ولا يُنظر في ضمان الضاغط إلا إذا كانت القطعة المسجلة في البلاغ هي {COMPRESSOR}."]
    if r["id"] == "GSR-2":
        return ["لا يحدد النظام سبب العطل. وما يذكره العميل عن تركيب أو إصلاح أو سوائل أو تيار كهربائي يُعرض على مسؤول خدمة العملاء "
                "للتحقق، ولا يكفي وحده لاستبعاد الضمان."]
    if r["id"] == "GSR-3":
        return ["\n".join(["| طريقة الاستلام | مدة الاسترجاع |", "|---|---|",
                           *(f"| {how} | {counted(r['days'][how], 'يوم')} |" for how in (DELIVERED, SHOWROOM))]),
                "تُحسب الأيام من تاريخ استلام المنتج إلى تاريخ استلام البلاغ."]
    if r["id"] == "GSR-4":
        return [f"رسوم المعاينة خارج الضمان {riyals(r['inspection_fee'], halalas=True)} شاملة الضريبة."]
    if r["id"] == "GSR-5":
        rows = [f"| {c} | {counted(n, 'يوم عمل')} |" for c, n in r["working_days"].items()]
        return ["\n".join(["| فئة العميل | موعد الزيارة |", "|---|---|", *rows]),
                "يوم استلام البلاغ لا يُعد، واليوم الأخير ضمن الموعد."]
    if r["id"] == "GSR-6":
        return [f"يُحسب الحد من سعر المنتج شاملًا الضريبة. والمبلغ الذي يساوي الحد تمامًا ضمنه. مثال: سعر المنتج 3,680.00 ريال، و{r['percent']}% "
                "منه 368.00 ريال، فالحد 368.00 ريال."]
    if r["id"] == "GSR-7":
        return [f"يعد النظام البلاغات عن الفاتورة والمنتج نفسيهما خلال {counted(r['days'], 'يوم')} تنتهي بيوم استلام البلاغ، والبلاغ "
                "نفسه منها. ويقيس المبلغ المطلوب المسجل. أما الخطر على السلامة وذكر جهة خارج الشركة فيُعرفان من نص العميل."]
    return ["يوم استلام البلاغ لا يُعد، ويوم العمل التالي ضمن الموعد حتى نهايته."]


def document(r: dict) -> str:
    parts = [f"# {r['id']} {r['title']} (محاكاة)", "قاعدة من لائحة خدمات ما بعد البيع لمكيفات نسماف في مجموعة غيمران.", NOTICE,
             f"**{r['id']} {r['title']}.** {r['says']}", *figures(r),
             "يطابق نظام خدمة العملاء كل بلاغ مع هذه اللائحة. ومذكرة المعالجة مسودة، ومسؤول خدمة العملاء هو من يقرر الخطوة التالية."]
    return "\n\n".join(parts) + "\n"


def index() -> str:
    rows = [f"| {r['id']} {r['title']} | [{file_name(r)}]({file_name(r)}) |" for r in RULES]
    parts = ["# لائحة خدمات ما بعد البيع لمكيفات نسماف (محاكاة)",
             "**In English.** The after-sales rules for the Nasmaf air conditioners of Ghaymaran Group, a simulated cooling and "
             "air-conditioning group in Saudi Arabia: eight rules, GSR-1 to GSR-8, on the warranty period, what the warranty does "
             "not cover, returns, the cost of a repair, the day of a visit, the limit of a compensation, escalation and the first "
             "answer. The service system holds the same records and measures a customer's ticket against them. These documents are "
             "written from those records by `demo-saudi-company/tools/make_service_rule_documents.py`. Nothing here describes a "
             "real company, product, rule or law.",
             "تضم هذه الوثائق لائحة خدمات ما بعد البيع لمكيفات نسماف في مجموعة غيمران، وهي مجموعة شركات افتراضية، ولكل قاعدة ملف. يحفظ "
             "نظام خدمة العملاء السجلات نفسها ويطابق عليها كل بلاغ. ويكتب هذه الملفات "
             "`demo-saudi-company/tools/make_service_rule_documents.py` من تلك السجلات، وتصلح مصدر معرفة يبحث فيه الموظفون.",
             "\n".join(["| القاعدة | الملف |", "|---|---|", *rows])]
    return "\n\n".join(parts) + "\n"


def wanted() -> dict:
    return {OUT / "README.md": index(), **{OUT / file_name(r): document(r) for r in RULES}}


def main(check: bool) -> int:
    differ = []
    for path, text in wanted().items():
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != text:
                differ.append(path.name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
    extra = sorted(p.name for p in OUT.glob("*.md") if p not in wanted()) if OUT.is_dir() else []
    for name in differ + extra:
        print("differs:" if name in differ else "not written by this script:", name)
    return 1 if differ or extra else 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv[1:]))

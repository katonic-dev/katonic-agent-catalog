"""Write the expense and advance rules (لائحة المصروفات والعهد) of the saudi pack as documents, from the finance
system's own records.

    python tools/make_expense_rule_documents.py           write saudi/library/expense-rules/
    python tools/make_expense_rule_documents.py --check   write nothing; exit 1 if a document differs

The rules GER-1 to GER-8 are held by the finance system of demo-saudi-company (saudi_company/seed_finance.py). They are
written here as one Markdown file for each rule, for a knowledge source a person can search. So the documents cannot
drift from the records: change the seed and run the script.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVICE = HERE.parent
sys.path.insert(0, str(SERVICE))

from saudi_company.seed_common import counted, riyals  # noqa: E402
from saudi_company.seed_finance import CAR, GROUPS, HOSTING, LODGING, MEALS, RULES  # noqa: E402

OUT = SERVICE.parent / "saudi" / "library" / "expense-rules"
NOTICE = ("> مجموعة غيمران مجموعة شركات افتراضية، وهذه الوثيقة بيانات محاكاة، ولا تصف شركة قائمة ولا نظامًا ولا جهة. واللائحة سياسة "
          "داخلية للمجموعة، ولا تنقل نص أي نظام. وكل رقم ضريبي في السجلات رقم محاكاة يبدأ بالأرقام 3999 ثم 00000.")
PER = {LODGING: "لليلة", MEALS: "في اليوم", CAR: "للكيلومتر", HOSTING: "للشخص"}


def money(value) -> str:
    return riyals(value, halalas=True)


def file_name(r: dict) -> str:
    return "ger-%02d.md" % int(r["id"].split("-")[1])


def figures(r: dict) -> list:
    """What the system measures with, beside the text of the rule, with the side a figure on the limit falls on."""
    if r["id"] == "GER-1":
        most = money(r["receipt_up_to"])
        return [f"حد الإيصال غير الضريبي {most}، والإيصال الذي مبلغه {most} تمامًا ضمن الحد. والبنود التي لا تحتاج إلى فاتورة: "
                + " و".join(r["needs_no_invoice"]) + "."]
    if r["id"] == "GER-2":
        least = money(r["tax_invoice_from"])
        return [f"الفاتورة التي إجماليها {least} تمامًا تجب أن تكون فاتورة ضريبية باسم الشركة. ولا يقول النظام إن رقمًا ضريبيًا مسجل."]
    if r["id"] == "GER-3":
        return [f"تُحسب الضريبة بضرب المبلغ الخاضع للضريبة في {r['tax_percent']}%، وتُقرب إلى أقرب هللة. والفرق الذي يساوي هللة واحدة "
                "تمامًا مقبول."]
    if r["id"] == "GER-5":
        lines = ["| نوع المصروف | " + " | ".join(GROUPS) + " |", "|---|---|---|"]
        for category, limits in r["ceilings"].items():
            lines.append(f"| {category} | " + " | ".join(f"{money(limits[g])} {PER[category]}" for g in GROUPS) + " |")
        return ["\n".join(lines), "الفئة الأولى: موظف ورئيس قسم. والفئة الثانية: مدير إدارة وتنفيذي. ويُقرأ المستوى الوظيفي من السجل "
                "الموحد للمجموعة. والسقف هو المبلغ المحدد للوحدة مضروبًا في كمية البند. والضيافة التي مجموعها "
                f"{money(r['prior_approval_above'])} تمامًا لا تحتاج إلى موافقة مسبقة."]
    if r["id"] == "GER-6":
        return ["يذكر كل قرار انتداب أحد أساسين. «بدل شامل»: مبلغ ثابت عن كل يوم يغطي السكن والوجبات والتنقل الداخلي، وتُصرف التذاكر "
                "والسيارة الخاصة على حدة. و«تكلفة فعلية»: لا بدل يوميًا، ويُصرف السكن والوجبات بالفواتير ضمن السقوف في GER-5.",
                "البدل اليومي: " + "، و".join(f"{money(r['allowance'][g])} ل{g[1:]}" for g in GROUPS) + "."]
    if r["id"] == "GER-8":
        lines, low = ["| مجموع المطالبة | صاحب صلاحية الاعتماد |", "|---|---|"], None
        for band in r["levels"]:
            top = band["up_to"]
            span = f"حتى {money(top)}" if low is None else f"ما زاد على {money(low)}" + (f" حتى {money(top)}" if top else "")
            lines.append(f"| {span} | {band['level']} |")
            low = top
        return ["\n".join(lines), "إذا كان مقدم المطالبة في مستوى صاحب الصلاحية، أو لم يوجد في إدارته رئيس قسم، انتقل الاعتماد إلى "
                "المستوى الذي يليه."]
    return [f"المدة {counted(r['days'], 'يوم')}، واليوم الأخير ضمنها."]


def document(r: dict) -> str:
    parts = [f"# {r['id']} {r['title']} (محاكاة)", "قاعدة من لائحة المصروفات والعهد في مجموعة غيمران.", NOTICE,
             f"**{r['id']} {r['title']}.** {r['says']}", *figures(r),
             "يطابق النظام المالي كل مطالبة مع هذه اللائحة. ونتيجة التدقيق مسودة، ومحاسب المصروفات هو من يقرر الخطوة التالية."]
    return "\n\n".join(parts) + "\n"


def index() -> str:
    rows = [f"| {r['id']} {r['title']} | [{file_name(r)}]({file_name(r)}) |" for r in RULES]
    parts = ["# لائحة المصروفات والعهد في مجموعة غيمران (محاكاة)",
             "**In English.** The expense and advance rules of Ghaymaran Group, a simulated cooling and air-conditioning group "
             "in Saudi Arabia: eight rules, GER-1 to GER-8, on the document behind every line, what an invoice must show, the "
             "amount and the tax, the days to submit a claim, the ceilings and prior approval, the travel decision and paying "
             "nothing twice, the settlement of an advance, and who approves. The finance system holds the same records and "
             "measures a claim against them. These documents are written from those records by "
             "`demo-saudi-company/tools/make_expense_rule_documents.py`. Nothing here describes a real company, rule or law.",
             "تضم هذه الوثائق لائحة المصروفات والعهد في مجموعة غيمران، وهي مجموعة شركات افتراضية، ولكل قاعدة ملف. يحفظ النظام المالي "
             "السجلات نفسها ويطابق عليها كل مطالبة. ويكتب هذه الملفات `demo-saudi-company/tools/make_expense_rule_documents.py` من تلك "
             "السجلات، وتصلح مصدر معرفة يبحث فيه الموظفون.",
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

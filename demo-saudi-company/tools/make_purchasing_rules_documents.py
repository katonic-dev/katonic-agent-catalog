"""Write the group's purchasing and authority rules (لائحة المشتريات والصلاحيات) and the approved wordings (العبارات
المعتمدة) of the saudi pack as documents, from the purchasing system's own records.

    python tools/make_purchasing_rules_documents.py           write saudi/library/purchasing-rules/
    python tools/make_purchasing_rules_documents.py --check   write nothing; exit 1 if a document differs

The rules GBY-1 to GBY-8 and the approved wordings GPH-1 to GPH-6 are held by the purchasing system of demo-saudi-company
(saudi_company/seed_purchasing.py). The same rules are written here as one Markdown file for each rule, and the wordings
as one file, for a knowledge source a person can search. So the documents cannot drift from the records: change the seed
and run the script.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVICE = HERE.parent
sys.path.insert(0, str(SERVICE))

from saudi_company.seed_common import counted, riyals  # noqa: E402
from saudi_company.seed_purchasing import (APPROVAL_LEVELS, CEILINGS, EMERGENCY, IT_ADVICE, LEAST_DAYS,  # noqa: E402
                                           LEGAL_ABOVE, LEGAL_ADVICE, MINUTES, MINUTES_ABOVE, PHRASES, RULES, RULES_TITLE)

OUT = SERVICE.parent / "saudi" / "library" / "purchasing-rules"
GROUP = "مجموعة غيمران (محاكاة)"
NOTICE = ("> مجموعة غيمران مجموعة شركات افتراضية، وهذه الوثيقة بيانات محاكاة. لا تمثل منشأة أو لائحة أو جهة حقيقية. واللائحة من "
          "وضع المجموعة، ولا تستند إلى نص نظامي.")


def file_name(r: dict) -> str:
    return "gby-%02d.md" % int(r["id"].split("-")[1])


def band(level: str) -> str:
    at = APPROVAL_LEVELS.index(level)
    if at == 0:
        return f"حتى {riyals(CEILINGS[level])}"
    above = f"أكثر من {riyals(CEILINGS[APPROVAL_LEVELS[at - 1]])}"
    return f"{above} حتى {riyals(CEILINGS[level])}" if level in CEILINGS else above


def document(r: dict) -> str:
    lines = [f"# {r['id']} {r['title']}", "", GROUP, "", f"قاعدة من {RULES_TITLE}. جميع المبالغ شاملة ضريبة القيمة المضافة.",
             "", f"**{r['id']} {r['title']}.** {r['text']}"]
    if r["id"] == "GBY-1":
        lines += ["", "| البيان المطلوب |", "|---|"] + [f"| {item} |" for item in r["items"] + ["عرض السعر"]]
    if r["id"] == "GBY-3":
        lines += ["", "| مستوى الاعتماد | مبلغ الطلب |", "|---|---|"] + [f"| {lv} | {band(lv)} |" for lv in APPROVAL_LEVELS]
    if r["id"] == "GBY-4":
        lines += ["", f"الطلب الذي يساوي {riyals(r['one_quotation_up_to'])} تمامًا يكفيه عرض واحد، والعروض الثلاثة تمامًا كافية "
                      "لما زاد على ذلك."]
    if r["id"] == "GBY-6":
        lines += ["", "أمر التوريد الصادر في يوم الطلب نفسه لا يُعد قبله. والطلب الذي لا يُذكر فيه مورد لا يُقارن بغيره."]
    if r["id"] == "GBY-7":
        lines += ["", "| التوصية | متى تلزم |", "|---|---|", f"| {IT_ADVICE} | الأجهزة والبرامج |",
                  f"| {LEGAL_ADVICE} | الخدمات والعقود التي تتجاوز {riyals(LEGAL_ABOVE)} |",
                  f"| {MINUTES} | كل طلب يتجاوز {riyals(MINUTES_ABOVE)} |"]
    if r["id"] == "GBY-8":
        lines += ["", "| الأولوية | أقل مدة بين الطلب والتوريد المطلوب |", "|---|---|"]
        lines += [f"| {priority} | {counted(days, 'يوم')} |" for priority, days in LEAST_DAYS.items()]
        lines += [f"| {EMERGENCY} | لا حد أدنى، ويلزم سبب مكتوب |", "", "المدة التي تساوي الحد تمامًا كافية."]
    lines += ["", "يقيس نظام المشتريات بيانات كل طلب على هذه اللائحة. ونتيجة التدقيق مسودة لأخصائي المشتريات، والاعتماد لصاحب "
                  "الصلاحية وحده.", "", NOTICE, ""]
    return "\n".join(lines)


def phrases() -> str:
    lines = ["# العبارات المعتمدة في طلبات الشراء", "", GROUP, "",
             "لا يحل في الطلب المدقق محل عبارة كتبها مقدم الطلب إلا عبارة من هذه القائمة.", "",
             "| الرقم | العبارة | الاستعمال | أمثلة لما تحل محله |", "|---|---|---|---|"]
    lines += [f"| {ident} | {wording} | {use} | " + "، ".join(f"«{x}»" for x in instead) + " |"
              for ident, wording, use, instead in PHRASES]
    return "\n".join(lines + ["", NOTICE, ""])


def index() -> str:
    lines = [f"# {RULES_TITLE}", "", GROUP, "",
             "**In English.** The purchasing and authority rules of Ghaymaran Group, a simulated cooling and air-conditioning "
             "group in Saudi Arabia: eight rules, GBY-1 to GBY-8, on what a purchase request must hold, the amount, the "
             "approval levels, the quotations, the budget line, a purchase before approval and a split purchase, the "
             "recommendations a request needs, and the priority and the days, with the six approved wordings GPH-1 to GPH-6 "
             "a checked request may use. The purchasing system holds the same records and measures a request against them. "
             "These documents are written from those records by "
             "`demo-saudi-company/tools/make_purchasing_rules_documents.py`. Nothing here describes a real company, rule or "
             "law.", "",
             "لكل قاعدة من اللائحة وثيقة، وللعبارات المعتمدة وثيقة واحدة. يحتفظ نظام المشتريات بالسجلات نفسها ويقيس بها طلبات "
             "الشراء. وتُكتب هذه الوثائق من تلك السجلات بالأداة `demo-saudi-company/tools/make_purchasing_rules_documents.py`، "
             "ويمكن استعمالها مصدر معرفة يبحث فيه الموظفون.", "",
             "| القاعدة | الوثيقة |", "|---|---|"]
    lines += [f"| {r['id']} {r['title']} | [{file_name(r)}]({file_name(r)}) |" for r in RULES]
    lines += [f"| {PHRASES[0][0]} إلى {PHRASES[-1][0]} العبارات المعتمدة | [phrases.md](phrases.md) |", ""]
    for n, r in enumerate(RULES, 1):
        lines += [f"{n}. **{r['id']} {r['title']}.** {r['text']}"]
    return "\n".join(lines + ["", NOTICE, ""])


def wanted() -> dict:
    out = {OUT / "README.md": index()}
    out.update({OUT / file_name(r): document(r) for r in RULES})
    out[OUT / "phrases.md"] = phrases()
    return out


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
    if check and not differ + extra:
        print(f"{OUT.name}: {len(wanted())} documents are what the script writes")
    return 1 if differ or extra else 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv[1:]))

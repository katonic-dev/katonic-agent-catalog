"""Write the bid rules (لائحة دراسة المنافسات) of the saudi pack as documents, from the tenders system's own records.

    python tools/make_bid_rule_documents.py           write saudi/library/bid-rules/
    python tools/make_bid_rule_documents.py --check   write nothing; exit 1 if a document differs

The rules GTR-1 to GTR-8 are held by the tenders system of demo-saudi-company (saudi_company/seed_tenders.py). They are
written here as one Markdown file for each rule, for a knowledge source a person can search. So the documents cannot
drift from the records: change the seed and run the script.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVICE = HERE.parent
sys.path.insert(0, str(SERVICE))

from saudi_company.seed_tenders import CLOSING_SENTENCE, NOT_APPLICABLE, RULES, RULES_NAME  # noqa: E402

OUT = SERVICE.parent / "saudi" / "library" / "bid-rules"
NOTICE = ("> مجموعة غيمران مجموعة شركات افتراضية، وهذه الوثيقة بيانات محاكاة. لا تصف شركة حقيقية ولا نظامًا رسميًا ولا جهة قائمة، "
          "وحدود اللائحة قواعد داخلية للمجموعة.")
READER_RULE = ("يقيس نظام المنافسات من هذه القاعدة الموعد النهائي ونسبة الضمان الابتدائي وحدهما، لأن كلًا منهما مسجل من القسم ومن خطاب "
               "الدعوة. أما التعارض بين نصين والالتزام الرقمي والشرط الذي يغير أثر رقم آخر فلا تظهر إلا بقراءة نص الكراسة.")


def file_name(r: dict) -> str:
    return "gtr-%02d.md" % int(r["id"].split("-")[1])


def document(r: dict) -> str:
    lines = [f"# {r['id']} {r['title']} (محاكاة)", "", f"إحدى قواعد «{RULES_NAME}».", "", NOTICE, "",
             f"**{r['id']} {r['title']}.** {r['text']}", "",
             f"النتائج الممكنة في مذكرة الدراسة: {'، '.join(r['marks'])}. وإذا لم تنطبق القاعدة على الكراسة كُتب «{NOT_APPLICABLE}»."]
    if r["id"] == "GTR-8":
        lines += ["", READER_RULE]
    return "\n".join(lines + ["", CLOSING_SENTENCE, ""])


def index() -> str:
    lines = [f"# {RULES_NAME} (محاكاة)", "",
             "**In English.** The bid rules of Ghaymaran Group, a simulated air-conditioning group in Saudi Arabia: eight "
             "rules, GTR-1 to GTR-8, that say when a tender may be entered: activity, certificates, bank guarantees, days "
             "left, similar projects, penalty and payment terms, capacity, and contradictions in the booklet. The tenders "
             "system holds the same records and measures a booklet against them. These documents are written from those "
             "records by `demo-saudi-company/tools/make_bid_rule_documents.py`. Nothing here describes a real company, rule "
             "or law.", "",
             f"«{RULES_NAME}» في ثمانية ملفات، لكل قاعدة ملف. يحفظ نظام المنافسات السجلات نفسها ويقيس الكراسات وفقها. تكتب الأداة "
             "`demo-saudi-company/tools/make_bid_rule_documents.py` هذه الملفات من تلك السجلات، وتصلح مصدر معرفة يبحث فيه "
             "الموظفون.", "", NOTICE, "",
             "| القاعدة | النتائج الممكنة | الملف |", "|---|---|---|"]
    lines += [f"| {r['id']} {r['title']} | {'، '.join(r['marks'])} | [{file_name(r)}]({file_name(r)}) |" for r in RULES]
    return "\n".join(lines + ["", CLOSING_SENTENCE, ""])


def wanted() -> dict:
    out = {OUT / "README.md": index()}
    out.update({OUT / file_name(r): document(r) for r in RULES})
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
    if check and not differ and not extra:
        print("saudi/library/bid-rules is what the script writes")
    return 1 if differ or extra else 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv[1:]))

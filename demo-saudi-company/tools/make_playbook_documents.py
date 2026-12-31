"""Write the contract review standard (معيار مراجعة العقود) of the saudi pack as documents, from the legal system's own
records.

    python tools/make_playbook_documents.py           write saudi/library/playbook/
    python tools/make_playbook_documents.py --check   write nothing; exit 1 if a document differs

The standard GCS-1 to GCS-8 is held by the legal system of demo-saudi-company (saudi_company/seed_legal.py). It is written
here as one Markdown file for each topic, for a knowledge source a person can search. So the documents cannot drift from
the records: change the seed and run the script.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVICE = HERE.parent
sys.path.insert(0, str(SERVICE))

from saudi_company.seed_legal import (ACCEPTABLE, CLOSING_SENTENCE, PLAYBOOK, PURCHASE, SALE, STANDARD,  # noqa: E402
                                      STANDARD_NAME, band_text)

OUT = SERVICE.parent / "saudi" / "library" / "playbook"
NOTICE = ("> مجموعة غيمران مجموعة شركات افتراضية، وهذه الوثيقة بيانات محاكاة. لا تصف شركة حقيقية ولا نظامًا رسميًا ولا جهة قائمة، "
          "وتصنيفات المعيار قواعد داخلية للمجموعة.")


def file_name(p: dict) -> str:
    return "gcs-%02d.md" % int(p["id"].split("-")[1])


def document(p: dict) -> str:
    lines = [f"# {p['id']} {p['title']} (محاكاة)", "", f"أحد بنود «{STANDARD_NAME}».", "", NOTICE, "",
             f"**{p['id']} {p['title']} ({p['requirement']}).** {p['text']}"]
    if p.get("bands"):
        lines += ["", "تسجل الإدارة القانونية رقم هذا البند في العقد، ويصنفه نظام العقود وفق الجدول الآتي. يدخل طرفا النطاق فيه ما لم "
                      "يرد «أكثر من» أو «أقل من»، وما لا يقع في أي من النطاقين خارج المعيار.", "",
                  "| نوع العقد | الرقم المقيس | النطاق القياسي | النطاق المقبول |", "|---|---|---|---|"]
        for kind in (PURCHASE, SALE):
            for f in p["figures"]:
                bands = p["bands"][f["figure"]][kind]
                lines.append(f"| {kind} | {f['name']} | {band_text(bands[STANDARD], f['unit'])} | "
                             f"{band_text(bands[ACCEPTABLE], f['unit'])} |")
    if p.get("choices"):
        lines += ["", "| ما يسجل للبند | التصنيف |", "|---|---|"] + [f"| {k} | {v} |" for k, v in p["choices"].items()]
    lines += ["", "الصياغة القياسية، يستعين بها أخصائي العقود في الرد على الطرف الآخر إذا لم يكن البند قياسيًا:", "",
              f"- {PURCHASE}: {p['wording'][PURCHASE]}", f"- {SALE}: {p['wording'][SALE]}", "", CLOSING_SENTENCE, ""]
    return "\n".join(lines)


def index() -> str:
    lines = [f"# {STANDARD_NAME} (محاكاة)", "",
             "**In English.** The contract review standard of Ghaymaran Group, a simulated air-conditioning group in Saudi "
             "Arabia: eight topics, GCS-1 to GCS-8, each with its standard and acceptable bands, what is beyond the standard, "
             "and its standard wording for a purchase contract and a sales contract. The legal system holds the same records "
             "and measures a contract against them. These documents are written from those records by "
             "`demo-saudi-company/tools/make_playbook_documents.py`. Nothing here describes a real company, rule or law.", "",
             f"«{STANDARD_NAME}» في ثمانية ملفات، لكل بند ملف. يحفظ نظام العقود السجلات نفسها ويقيس العقود وفقها. تكتب الأداة "
             "`demo-saudi-company/tools/make_playbook_documents.py` هذه الملفات من تلك السجلات، وتصلح مصدر معرفة يبحث فيه "
             "الموظفون.", "", NOTICE, "",
             "| البند | الإلزام | الملف |", "|---|---|---|"]
    lines += [f"| {p['id']} {p['title']} | {p['requirement']} | [{file_name(p)}]({file_name(p)}) |" for p in PLAYBOOK]
    return "\n".join(lines + ["", CLOSING_SENTENCE, ""])


def wanted() -> dict:
    out = {OUT / "README.md": index()}
    out.update({OUT / file_name(p): document(p) for p in PLAYBOOK})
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
        print("saudi/library/playbook is what the script writes")
    return 1 if differ or extra else 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv[1:]))

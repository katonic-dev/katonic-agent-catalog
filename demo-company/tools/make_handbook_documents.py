"""Write the employee handbook as documents in ../hr/library/handbook: one Markdown file for each section HB-1 to HB-40,
and a README.

The text comes from the company's own data, so a section read as a document says exactly what the people system returns.
That holds for what the data keeps on purpose as well: HB-18 gives 20 working days for a written decision on a flexible
working request and HB-19 gives 4 weeks for a written reply, neither corrected; HB-9 says nothing about buying leave; HB-14
gives no rule or limit for a taxi, which the expense policy holds. The documents are written for the company date
2026-11-30, the date the right answers hold for (PB-1, which HB-5 restates, gives an example built from that date).
Run from the demo-company folder:  python tools/make_handbook_documents.py
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from company_demo.seed_people_handbook import sections  # noqa: E402

COMPANY_DATE = date(2026, 11, 30)
OUT = Path(__file__).resolve().parents[2] / "hr" / "library" / "handbook"
NOTICE = ("Tarnwell Group is simulated, and so is this document. It is written for demonstration. Nothing here describes a "
          "real company, a real rule, a real law or a real country.")
SECTIONS = sections(COMPANY_DATE)


def file_of(section_id: str, title: str) -> str:
    slug = "".join(c if c.isalnum() else "-" for c in title.lower())
    while "--" in slug:
        slug = slug.replace("--", "-")
    return f"hb-{int(section_id.split('-')[1]):02d}-{slug.strip('-')}"


FILES = {sid: file_of(sid, title) for sid, title, _ in SECTIONS}


def markdown(section: tuple[str, str, str]) -> str:
    sid, title, text = section
    return "\n".join([
        f"# {sid} {title} (simulated)", "",
        "Tarnwell Group (simulated). A section of the employee handbook.", "",
        f"> {NOTICE}", "",
        f"**{sid} {title}.** {text}", "",
        "The employee handbook is the forty sections HB-1 to HB-40 and nothing else. A matter that no section speaks of is "
        "one the handbook does not say. A question about your own case goes to your line manager or the HR team (HB-3).", ""])


README = """# The employee handbook (simulated)

The employee handbook of Tarnwell Group, a simulated group of three companies, as documents: one Markdown file for each of the forty numbered sections on contracts and grades, probation, working hours, overtime, time sheets, annual leave, sick and family care leave, expenses, pay, flexible and part-time working, conduct, grievances, discipline, harassment, personal data, resigning and the last day, training, driving for work, pension and the other matters an employee asks about. Nothing here describes a real company, a real rule or a real country.

| Section | File |
|---|---|
{rows}

## Why they are here

The simulated company serves each section as a numbered record through its people system (`search_handbook`, `get_handbook_section`), so that an agent can be tried before any document store is connected. A real company keeps its handbook as documents. These files are the same texts as documents, for trying the Handbook Q&A agent with a knowledge source.

Some things in the texts are kept on purpose. HB-18 says a written decision on a flexible working request comes within 20 working days, and HB-19 says a written reply on a part-time request comes within 4 weeks; neither is corrected, so an answer states both. HB-9 says how annual leave builds up, carries over and may fall below zero, and nothing about buying leave; HB-14 gives no rule or limit for a taxi, which the expense policy holds; so a question the handbook does not answer, or answers in part, has a real case. Several sections restate the rules of the company's systems word for word: HB-5 the probation rules PB-1 to PB-4 and PB-7, HB-24, HB-25 and HB-27 the grievance rules GR-1 to GR-5, HB-32 and HB-33 the leaving rules OB-1 to OB-5 and OB-7, HB-14 the expense rules EX-2, EX-4 and EX-7, and HB-6, HB-7, HB-9, HB-10, HB-12, HB-13 and HB-15 the leave, time and payroll rules of the pay and time desk. No section names a day of the week: the working week is written as the first five days of the week.

The files are written from the company's own data by [`demo-company/tools/make_handbook_documents.py`](../../../demo-company/tools/make_handbook_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
"""


def readme() -> str:
    rows = "\n".join(f"| {sid} {title} | [{FILES[sid]}.md]({FILES[sid]}.md) |" for sid, title, _ in SECTIONS)
    return README.format(rows=rows)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "README.md").write_text(readme(), encoding="utf-8", newline="\n")
    for section in SECTIONS:
        (OUT / f"{FILES[section[0]]}.md").write_text(markdown(section), encoding="utf-8", newline="\n")
    print(f"wrote {len(SECTIONS)} sections as Markdown and a README in {OUT}")


if __name__ == "__main__":
    main()

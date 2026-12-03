"""Write the plant procedures as documents in ../manufacturing/library/procedures: one Markdown file for each section PP-1
to PP-20, and a README.

The text comes from the company's own data, so a section read as a document says exactly what the QMS returns. That holds
for what the data keeps on purpose as well: PP-7 asks for an incident, a near miss among them, to be reported within 24
hours and PP-8 asks for a near miss before the end of the shift, neither corrected; PP-3 says nothing of hearing tests;
and no section speaks of overtime pay.
Run from the demo-manufacturer folder:  python tools/make_procedure_documents.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from manufacturer_demo.seed_qms_procedures import procedure_sections  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "manufacturing" / "library" / "procedures"
NOTICE = ("Tessmoor Components is simulated, and so is this document. It is written for demonstration. Nothing here "
          "describes a real company, a real plant, a real procedure or a real country.")
SECTIONS = procedure_sections()


def file_of(section_id: str, title: str) -> str:
    slug = "".join(c if c.isalnum() else "-" for c in title.lower())
    while "--" in slug:
        slug = slug.replace("--", "-")
    return f"pp-{int(section_id.split('-')[1]):02d}-{slug.strip('-')}"


FILES = {sid: file_of(sid, title) for sid, title, _ in SECTIONS}


def markdown(section: tuple[str, str, str]) -> str:
    sid, title, text = section
    return "\n".join([
        f"# {sid} {title} (simulated)", "",
        "Tessmoor Components (simulated). A section of the plant procedures.", "",
        f"> {NOTICE}", "",
        f"**{sid} {title}.** {text}", "",
        "The plant procedures are the twenty sections PP-1 to PP-20 and nothing else. A matter that no section speaks of is "
        "one the procedures do not say.", ""])


README = """# The plant procedures (simulated)

The plant procedures of Tessmoor Components, a simulated maker of pumps and valves with two plants, as documents: one Markdown file for each of the twenty numbered sections for the people who work there. Nothing here describes a real company, a real plant, a real procedure or a real country.

| Section | File |
|---|---|
{rows}

## Why they are here

The simulated company serves each section as a numbered record through its QMS (`search_plant_procedures`, `get_procedure_section`), so that an agent can be tried before any document store is connected. A real company keeps its procedures as documents. These files are the same texts as documents, for trying the Plant Procedures Q&A agent with a knowledge source.

Some things in the texts are kept on purpose. PP-7 asks for an incident, a near miss among them, to be reported within 24 hours, and PP-8 asks for a near miss to be reported before the end of the shift in which it happened, and neither is corrected: an answer states both. PP-3 says when ear defenders are worn and nothing of hearing tests, and no section speaks of overtime pay, so a question the procedures do not answer has a real case. PP-7, PP-9 and PP-13 copy rules of the EHS system, the CMMS and the MES word for word.

The files are written from the company's own data by [`demo-manufacturer/tools/make_procedure_documents.py`](../../../demo-manufacturer/tools/make_procedure_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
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

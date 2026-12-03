"""Write the student handbook as documents in ../education/library/handbook: one Markdown file for each section HB-1 to
HB-20, and a README.

The text comes from the university's own data, so a section read as a document says exactly what the student support
system returns. That holds for what the data keeps on purpose as well: HB-9 gives 10 working days to appeal a decision
and HB-10 gives 15, neither corrected; HB-15 on parking says nothing of a charge; and no section says anything of pets.
Run from the demo-university folder:  python tools/make_handbook_documents.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from uni_demo.seed_welfare import HANDBOOK  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "education" / "library" / "handbook"
NOTICE = ("Corrowdale University is simulated, and so is this document. It is written for demonstration. Nothing here "
          "describes a real university, a real service, a real fee or a real country.")
SECTIONS = HANDBOOK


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
        "Corrowdale University (simulated). A section of the student handbook.", "",
        f"> {NOTICE}", "",
        f"**{sid} {title}.** {text}", "",
        "The student handbook is the twenty sections HB-1 to HB-20 and nothing else. A matter that no section speaks of is "
        "one the handbook does not say.", ""])


README = """# The student handbook (simulated)

The student handbook of Corrowdale University, a simulated university, as documents: one Markdown file for each of the twenty numbered sections. Nothing here describes a real university, a real service, a real fee or a real country.

| Section | File |
|---|---|
{rows}

## Why they are here

The simulated university serves each section as a numbered record through its student support system (`search_student_handbook`, `get_handbook_section`), so that an agent can be tried before any document store is connected. A real university keeps its handbook as documents. These files are the same texts as documents, for trying the Student Handbook Q&A agent with a knowledge source.

Some things in the texts are kept on purpose. HB-9 gives 10 working days to appeal a decision and HB-10 gives 15, and neither is corrected: an answer states both. HB-15 says how to get a parking permit and nothing of a charge, and no section says anything of pets in halls, so a question the handbook does not answer has a real case. HB-4 and HB-11 copy the rules of the records system in plain words.

The files are written from the university's own data by [`demo-university/tools/make_handbook_documents.py`](../../../demo-university/tools/make_handbook_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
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

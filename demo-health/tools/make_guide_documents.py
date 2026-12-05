"""Write the patient and staff guide as documents in ../healthcare/library/guide: one Markdown file for each section GS-1 to
GS-40, and a README.

The text comes from the organisation's own data, so a section read as a document says exactly what the quality system
returns. That holds for what the data keeps on purpose as well: GS-5 asks for an interpreter at least 48 hours before an
appointment and GS-6 at least 24 hours before it, neither corrected; GS-8 says nothing of any parking concession; and no
section says how to raise a concern without giving a name.
Run from the demo-health folder:  python tools/make_guide_documents.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from health_demo.seed_quality_guide import guide_sections  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "healthcare" / "library" / "guide"
NOTICE = ("Halverne Health is simulated, and so is this document. It is written for demonstration. Nothing here describes a "
          "real hospital, a real service, a real charge or a real country.")
SECTIONS = guide_sections()


def file_of(section_id: str, title: str) -> str:
    slug = "".join(c if c.isalnum() else "-" for c in title.lower())
    while "--" in slug:
        slug = slug.replace("--", "-")
    return f"gs-{int(section_id.split('-')[1]):02d}-{slug.strip('-')}"


FILES = {sid: file_of(sid, title) for sid, title, _ in SECTIONS}


def markdown(section: tuple[str, str, str]) -> str:
    sid, title, text = section
    return "\n".join([
        f"# {sid} {title} (simulated)", "",
        "Halverne Health (simulated). A section of the patient and staff guide.", "",
        f"> {NOTICE}", "",
        f"**{sid} {title}.** {text}", "",
        "The patient and staff guide is the forty sections GS-1 to GS-40 and nothing else. A matter that no section speaks of is "
        "one the guide does not say.", ""])


README = """# The patient and staff guide (simulated)

The patient and staff guide of Halverne Health, a simulated hospital and clinic network, as documents: one Markdown file for each of the forty numbered sections for patients, visitors and staff. Nothing here describes a real hospital, a real service, a real charge or a real country.

| Section | File |
|---|---|
{rows}

## Why they are here

The simulated organisation serves each section as a numbered record through its quality system (`search_patient_guide`, `get_guide_section`), so that an agent can be tried before any document store is connected. A real organisation keeps its guide as documents. These files are the same texts as documents, for trying the Patient and Staff Guide Q&A agent with a knowledge source.

Some things in the texts are kept on purpose. GS-5 asks for an interpreter at least 48 hours before an appointment and GS-6 at least 24 hours before it, and neither is corrected: an answer states both. GS-8 gives the parking charges and says nothing of any concession, and no section says how to raise a safety concern without giving a name, so a question the guide does not answer has a real case. GS-30, GS-31 and GS-33 copy rules of the revenue system word for word.

The files are written from the organisation's own data by [`demo-health/tools/make_guide_documents.py`](../../../demo-health/tools/make_guide_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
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

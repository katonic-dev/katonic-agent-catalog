"""Write the service guide as documents in ../government/library/service-guide: one Markdown file for each section SG-1 to
SG-40, and a README.

The text comes from the authority's own data, so a section read as a document says exactly what the case system returns.
That holds for what the data keeps on purpose as well: SG-7 gives the price of a book of visitor permits as USD 15.00 and
SG-8 gives USD 12.00, neither corrected; and SG-4 says nothing of any reduction of the bulky waste fee.
Run from the demo-municipality folder:  python tools/make_service_guide_documents.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from municipality_demo.seed_cases_guide import service_guide_sections  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "government" / "library" / "service-guide"
NOTICE = ("Port Ilvane Municipality is simulated, and so is this document. It is written for demonstration. Nothing here "
          "describes a real authority, a real service, a real fee or a real country.")
SECTIONS = service_guide_sections()


def file_of(section_id: str, title: str) -> str:
    slug = "".join(c if c.isalnum() else "-" for c in title.lower())
    while "--" in slug:
        slug = slug.replace("--", "-")
    return f"sg-{int(section_id.split('-')[1]):02d}-{slug.strip('-')}"


FILES = {sid: file_of(sid, title) for sid, title, _ in SECTIONS}


def markdown(section: tuple[str, str, str]) -> str:
    sid, title, text = section
    return "\n".join([
        f"# {sid} {title} (simulated)", "",
        "Port Ilvane Municipality (simulated). A section of the service guide.", "",
        f"> {NOTICE}", "",
        f"**{sid} {title}.** {text}", "",
        "The service guide is the forty sections SG-1 to SG-40 and nothing else. A matter that no section speaks of is one "
        "the guide does not say.", ""])


README = """# The service guide (simulated)

The service guide of Port Ilvane Municipality, a simulated city authority, as documents: one Markdown file for each of the forty numbered sections about the city's services, fees and procedures. Nothing here describes a real authority, a real service, a real fee or a real country.

| Section | File |
|---|---|
{rows}

## Why they are here

The simulated authority serves each section as a numbered record through its case system (`search_service_guide`, `get_guide_section`), so that an agent can be tried before any document store is connected. A real authority keeps its guide as documents. These files are the same texts as documents, for trying the Service and Policy Q&A agent with a knowledge source.

Two things in the texts are kept on purpose. SG-7 gives the price of a book of visitor parking permits as USD 15.00 and SG-8 gives it as USD 12.00, and neither is corrected: an answer states both. And SG-4 gives the bulky waste fees and says nothing of any reduction, while SG-25 to SG-27 say nothing of bulky waste, so a question the guide does not answer has a real case.

The files are written from the authority's own data by [`demo-municipality/tools/make_service_guide_documents.py`](../../../demo-municipality/tools/make_service_guide_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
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

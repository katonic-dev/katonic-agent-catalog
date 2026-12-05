"""Write the customer service guide as documents in ../logistics/library/guide: one Markdown file for each section CG-1 to
CG-40, and a README.

The text comes from the operator's own data, so a section read as a document says exactly what the customs system returns.
That holds for what the data keeps on purpose as well: CG-15 says storage in the free zone is free for the first 10 days and
CG-16 charges each pallet position from the day the goods enter bond, neither corrected; no section gives a charge for
dangerous goods; and none speaks of customers visiting the free zone warehouse.
Run from the demo-port folder:  python tools/make_guide_documents.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from port_demo.seed_customs_guide import guide_sections  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "logistics" / "library" / "guide"
NOTICE = ("Ilvane Ports and Logistics is simulated, and so is this document. It is written for demonstration. Nothing here "
          "describes a real port, a real service, a real charge or a real country.")
SECTIONS = guide_sections()


def file_of(section_id: str, title: str) -> str:
    slug = "".join(c if c.isalnum() else "-" for c in title.lower())
    while "--" in slug:
        slug = slug.replace("--", "-")
    return f"cg-{int(section_id.split('-')[1]):02d}-{slug.strip('-')}"


FILES = {sid: file_of(sid, title) for sid, title, _ in SECTIONS}


def markdown(section: tuple[str, str, str]) -> str:
    sid, title, text = section
    return "\n".join([
        f"# {sid} {title} (simulated)", "",
        "Ilvane Ports and Logistics (simulated). A section of the customer service guide.", "",
        f"> {NOTICE}", "",
        f"**{sid} {title}.** {text}", "",
        "The customer service guide is the forty sections CG-1 to CG-40 and nothing else. A matter that no section speaks of is "
        "one the guide does not say.", ""])


README = """# The customer service guide (simulated)

The customer service guide of Ilvane Ports and Logistics, a simulated port and logistics operator, as documents: one Markdown file for each of the forty numbered sections on the container terminal of Port Ilvane, the Northgate Free Zone Bonded Warehouse and the freight services. Nothing here describes a real port, a real service, a real charge or a real country.

| Section | File |
|---|---|
{rows}

## Why they are here

The simulated operator serves each section as a numbered record through its customs system (`search_customer_guide`, `get_guide_section`), so that an agent can be tried before any document store is connected. A real operator keeps its guide as documents. These files are the same texts as documents, for trying the Customer Shipment Q&A agent with a knowledge source.

Some things in the texts are kept on purpose. CG-15 says storage in the free zone warehouse is free for the first 10 days after the goods enter bond, and CG-16 charges each pallet position from the day the goods enter bond; neither is corrected, so an answer states both. No section gives a charge for dangerous goods, and none speaks of customers visiting the free zone warehouse, so a question the guide does not answer has a real case. CG-6 to CG-9 repeat the terminal's charge rules DD-1 to DD-9 word for word.

The files are written from the operator's own data by [`demo-port/tools/make_guide_documents.py`](../../../demo-port/tools/make_guide_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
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

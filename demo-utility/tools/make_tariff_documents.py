"""Write the tariffs and service terms as documents in ../utilities/library/tariffs: one Markdown file for each section
TS-1 to TS-14, one PDF of all fourteen, and a README.

The text comes from the utility's own data, so a section read as a document says exactly what the customer system returns.
That holds for what the data keeps on purpose as well: TS-3 speaks of solar panels and of nothing else, and TS-9 and TS-13
state different late payment fees, neither corrected.
Run from the demo-utility folder:  python tools/make_tariff_documents.py
The PDF needs the reportlab package. Without it only the Markdown files are written.
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from utility_demo.seed_customer import tariff_sections  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "utilities" / "library" / "tariffs"
NOTICE = ("Quillmoor Utilities is simulated, and so is this document. It is written for demonstration. Nothing here describes a "
          "real utility, a real tariff, a real price or a real country.")
# The documents are written for the utility date the right answers are written for. Only the date of the gas rate change
# in TS-4 moves with it.
UTILITY_DATE = date(2026, 11, 30)
SECTIONS = tariff_sections(UTILITY_DATE)
PDF_FILE = "tariffs-and-service-terms.pdf"
APPLIES = {"electricity": "electricity", "water": "water", "gas": "gas", "all": "every service"}


def file_of(section_id: str, title: str) -> str:
    slug = "".join(c if c.isalnum() else "-" for c in title.lower())
    while "--" in slug:
        slug = slug.replace("--", "-")
    return f"ts-{int(section_id.split('-')[1]):02d}-{slug.strip('-')}"


FILES = {sid: file_of(sid, title) for sid, title, _, _ in SECTIONS}


def markdown(section: tuple[str, str, str, str]) -> str:
    sid, title, applies, text = section
    return "\n".join([
        f"# {sid} {title} (simulated)", "",
        "Quillmoor Utilities (simulated). A section of the tariffs and service terms.", "",
        f"> {NOTICE}", "",
        f"Applies to: {APPLIES[applies]}.", "",
        f"**{sid} {title}.** {text}", "",
        "The tariffs and service terms are the fourteen sections TS-1 to TS-14 and nothing else. A matter that no section "
        "speaks of is one they do not say.", ""])


def pdf(path: Path) -> None:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    base = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=base["BodyText"], fontSize=10.5, leading=15, spaceAfter=7)
    small = ParagraphStyle("small", parent=body, fontSize=9, leading=12, textColor="#444444")
    h1 = ParagraphStyle("h1", parent=base["Title"], fontSize=20, leading=24, alignment=0, spaceAfter=4)
    h2 = ParagraphStyle("h2", parent=base["Heading2"], fontSize=13, leading=17, spaceBefore=10, spaceAfter=6)
    title = "Tariffs and service terms"

    def footer(canvas, page):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.drawString(20 * mm, 12 * mm, f"{title}. Quillmoor Utilities (simulated). Demonstration only.")
        canvas.drawRightString(190 * mm, 12 * mm, f"Page {page.page}")
        canvas.restoreState()

    story = [Paragraph(f"{title} (simulated)", h1), Paragraph("Quillmoor Utilities (simulated). Sections TS-1 to TS-14.", body),
             Paragraph(NOTICE, small), Spacer(1, 6),
             Paragraph("The tariffs and service terms are these fourteen sections and nothing else. A matter that no section "
                       "speaks of is one they do not say.", body)]
    for sid, heading, applies, text in SECTIONS:
        story.append(Paragraph(f"{sid} {heading}", h2))
        story.append(Paragraph(f"Applies to: {APPLIES[applies]}.", small))
        story.append(Paragraph(text, body))
    out = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=20 * mm, bottomMargin=20 * mm,
                            title=f"{title} (simulated)", author="Quillmoor Utilities (simulated)")
    out.build(story, onFirstPage=footer, onLaterPages=footer)


README = """# Tariffs and service terms (simulated)

The tariffs and service terms of Quillmoor Utilities, a simulated utility, as documents: one Markdown file for each of the fourteen numbered sections, and one PDF of all of them. Nothing here describes a real utility, a real tariff, a real price or a real country.

| Section | File |
|---|---|
{rows}

All fourteen sections in one file: [{pdf}]({pdf}).

## Why they are here

The simulated utility serves each section as a numbered record through its customer system (`search_tariff_sections`, `get_tariff_section`), so that an agent can be tried before any document store is connected. A real utility keeps them as documents. These files are the same texts as documents, for trying the Tariff and Service Q&A agent with a knowledge source.

Three things in the texts are kept on purpose. TS-3 pays for electricity that solar panels send to the network and says nothing of any other equipment, so a question it does not cover has a real case. TS-9 gives the late payment fee as USD 12.00 and TS-13 gives it as USD 15.00, and neither is corrected: an answer states both. And the date of the gas rate change in TS-4 is written for the utility date 30 Nov 2026.

The files are written from the utility's own data by [`demo-utility/tools/make_tariff_documents.py`](../../../demo-utility/tools/make_tariff_documents.py), and a test keeps the Markdown in step with the data. Do not edit them by hand. Run the script again after a change to the data. The PDF needs the reportlab package.
"""


def readme() -> str:
    rows = "\n".join(f"| {sid} {title} | [{FILES[sid]}.md]({FILES[sid]}.md) |" for sid, title, _, _ in SECTIONS)
    return README.format(rows=rows, pdf=PDF_FILE)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "README.md").write_text(readme(), encoding="utf-8", newline="\n")
    for section in SECTIONS:
        (OUT / f"{FILES[section[0]]}.md").write_text(markdown(section), encoding="utf-8", newline="\n")
    try:
        pdf(OUT / PDF_FILE)
        print(f"wrote {len(SECTIONS)} sections as Markdown and {PDF_FILE}")
    except ImportError:
        print(f"wrote {len(SECTIONS)} sections as Markdown only: the reportlab package is not installed")


if __name__ == "__main__":
    main()

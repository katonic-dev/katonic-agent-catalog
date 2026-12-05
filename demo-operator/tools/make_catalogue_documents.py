"""Write the catalogue as documents: one Markdown file and one PDF each, in ../telecom/library/catalogue.

Three documents: the published terms, the plans with their add-ons, and the roaming zones with their rates. The text comes from
the operator's own data, so a clause or a plan read as a document says exactly what the catalogue system returns. That holds for
what the data keeps on purpose as well: the withdrawn plan is in the document as withdrawn, and the minimum term in the record of
Home Fibre 1000 is printed as the record gives it.
Run from the demo-operator folder:  python tools/make_catalogue_documents.py
The PDF needs the reportlab package. Without it only the Markdown files are written.
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from operator_demo.seed_catalogue import build_catalogue  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "telecom" / "library" / "catalogue"
NOTICE = ("Larkstone Telecom is simulated, and so is this document. It is written for demonstration. Nothing here describes a real "
          "operator, a real plan, a real price or a real country.")
# The documents are written for the operator date the right answers are written for. Only the date a plan was withdrawn moves with it.
OPERATOR_DATE = date(2026, 11, 28)
DATA = build_catalogue(OPERATOR_DATE)


def _records(record_set: str, heading_key: str, only=None) -> list[tuple[str, str, str]]:
    """Each record as (id, heading, text)."""
    return [(r["id"], r[heading_key], r["text"]) for r in DATA[record_set].values() if only is None or only(r)]


DOCUMENTS = {
    "PUBLISHED-TERMS": {
        "id": "PUBLISHED-TERMS", "title": "The published terms", "file": "published-terms",
        "about": "The twelve numbered clauses of the terms Larkstone Telecom publishes for its customers. The terms are these twelve "
                 "clauses and nothing else: a matter that no clause speaks of is one the terms do not say.",
        "parts": [("The clauses", _records("ca_terms", "title"))],
    },
    "PLANS-AND-ADD-ONS": {
        "id": "PLANS-AND-ADD-ONS", "title": "Plans and add-ons", "file": "plans-and-add-ons",
        "about": "The eight plans and the five add-ons of the catalogue, each as its own record gives it, with its monthly fee or price in "
                 "USD. A plan that is withdrawn is listed as withdrawn and is not on sale. An add-on is added to a line by a member of "
                 "staff.",
        "parts": [("The plans", _records("ca_plans", "name")), ("The add-ons", _records("ca_add_ons", "name"))],
    },
    "ROAMING": {
        "id": "ROAMING", "title": "Roaming zones and rates", "file": "roaming-zones-and-rates",
        "about": "The three roaming zones with their countries and rates, and the one calling zone for calls made from Meridia to "
                 "another country. Every country is simulated. A country that no zone lists is in no zone, and no rate is given for it.",
        "parts": [("The roaming zones", _records("ca_zones", "name", lambda z: z["kind"] == "roaming zone")),
                  ("The calling zone", _records("ca_zones", "name", lambda z: z["kind"] == "calling zone"))],
    },
}
FILES = {doc_id: doc["file"] for doc_id, doc in DOCUMENTS.items()}


def rule_line(rule: tuple[str, str, str]) -> str:
    ident, heading, text = rule
    return f"**{ident} {heading}.** {text}"


def markdown(doc: dict) -> str:
    lines = [f"# {doc['title']} (simulated)", "", "Larkstone Telecom (simulated). A document of the catalogue.", "", f"> {NOTICE}", "",
             "## What this document is", "", doc["about"], ""]
    for heading, rules in doc["parts"]:
        lines += [f"## {heading}", ""]
        for rule in rules:
            lines += [rule_line(rule), ""]
    return "\n".join(lines).rstrip() + "\n"


def pdf(doc: dict, path: Path) -> None:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    base = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=base["BodyText"], fontSize=10.5, leading=15, spaceAfter=7)
    small = ParagraphStyle("small", parent=body, fontSize=9, leading=12, textColor="#444444")
    h1 = ParagraphStyle("h1", parent=base["Title"], fontSize=20, leading=24, alignment=0, spaceAfter=4)
    h2 = ParagraphStyle("h2", parent=base["Heading2"], fontSize=13, leading=17, spaceBefore=10, spaceAfter=6)

    def footer(canvas, page):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.drawString(20 * mm, 12 * mm, f"{doc['title']}. Larkstone Telecom (simulated). Demonstration only.")
        canvas.drawRightString(190 * mm, 12 * mm, f"Page {page.page}")
        canvas.restoreState()

    story = [Paragraph(f"{doc['title']} (simulated)", h1), Paragraph("Larkstone Telecom (simulated). A document of the catalogue.", body),
             Paragraph(NOTICE, small), Spacer(1, 6), Paragraph("What this document is", h2), Paragraph(doc["about"], body)]
    for heading, rules in doc["parts"]:
        story.append(Paragraph(heading, h2))
        for ident, title, text in rules:
            story.append(Paragraph(f"<b>{ident} {title}.</b> {text}", body))
    out = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=20 * mm, bottomMargin=20 * mm,
                            title=f"{doc['title']} (simulated)", author="Larkstone Telecom (simulated)")
    out.build(story, onFirstPage=footer, onLaterPages=footer)


README = """# Catalogue documents (simulated)

The published terms, the plans with their add-ons, and the roaming zones and rates of Larkstone Telecom, a simulated operator, as documents. Nothing here describes a real operator, a real plan, a real price or a real country.

| Document | Files |
|---|---|
{rows}

## Why they are here

The simulated operator serves each of these texts as numbered records through its catalogue system, so that an agent can be tried before any document store is connected. A real operator keeps them as documents. These files are the same texts as documents, for trying an agent with the terms, and then the catalogue too, in a knowledge source.

Three things in the texts are kept on purpose. The plan Mobile Classic is withdrawn and is listed as withdrawn. The record of Home Fibre 1000 gives a minimum term that differs from the clause on minimum terms, and neither is corrected. And the texts say nothing about some ordinary matters, so that "the documents do not say" has real cases. A cost is not in any document: the catalogue system works a roaming cost out.

The files are written from the operator's own data by [`demo-operator/tools/make_catalogue_documents.py`](../../../demo-operator/tools/make_catalogue_documents.py), and a test keeps the Markdown in step with the data. Do not edit them by hand. Run the script again after a change to the data. The PDF files need the reportlab package.
"""


def readme() -> str:
    rows = "\n".join(f"| {doc['title']} | [Markdown]({doc['file']}.md), [PDF]({doc['file']}.pdf) |" for doc in DOCUMENTS.values())
    return README.format(rows=rows)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "README.md").write_text(readme(), encoding="utf-8", newline="\n")
    for doc in DOCUMENTS.values():
        (OUT / f"{doc['file']}.md").write_text(markdown(doc), encoding="utf-8", newline="\n")
        try:
            pdf(doc, OUT / f"{doc['file']}.pdf")
            print("wrote", doc["file"], "as Markdown and PDF")
        except ImportError:
            print("wrote", doc["file"], "as Markdown only: the reportlab package is not installed")


if __name__ == "__main__":
    main()

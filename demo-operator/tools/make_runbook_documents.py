"""Write the operator's runbooks and equipment manuals as documents: one Markdown file and one PDF each, in ../telecom/library/runbooks.

The text comes from the operator's own data, so a runbook read as a document says exactly what the performance system returns.
Run from the demo-operator folder:  python tools/make_runbook_documents.py
The PDF needs the reportlab package. Without it only the Markdown files are written.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from operator_demo.seed_performance import library  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "telecom" / "library" / "runbooks"
NOTICE = ("Larkstone Telecom is simulated, and so is this document. It is written for demonstration. Nothing here describes a real "
          "operator, a real network or real equipment, and nothing here is an instruction for real equipment.")
INTERRUPTS = "Marked in the record: this step interrupts a service."
DOCUMENTS = library()


def file_name(doc: dict) -> str:
    """RB-11-loss-of-signal-on-a-link, MAN-21-core-router-lr-9."""
    title = doc["title"].split(": ", 1)[-1]
    words = "".join(c.lower() if c.isalnum() else " " for c in title).split()
    return f"{doc['id']}-{'-'.join(words)}"


FILES = {doc_id: file_name(doc) for doc_id, doc in DOCUMENTS.items()}


def kind_line(doc: dict) -> str:
    kind = "Runbook" if doc["kind"] == "runbook" else "Equipment manual"
    return f"Larkstone Telecom (simulated). {kind} {doc['id']}, version {doc['version']}."


def opening(doc: dict) -> list[tuple[str, str]]:
    """The headed paragraphs before the sections."""
    if doc["kind"] == "runbook":
        return [("When this runbook applies", doc["applies_when"]),
                ("The alarms it is written for", "Specific problems: " + ", ".join(doc["written_for"]) + ".")]
    return [("What this manual describes", doc["about"]), ("The model", doc["model"] + ".")]


def section_line(s: dict) -> str:
    return f"**{s['number']} {s['heading']}.** {s['text']}" + (f" {INTERRUPTS}" if s["interrupts_service"] else "")


def markdown(doc: dict) -> str:
    lines = [f"# {doc['id']} {doc['title']} (simulated)", "", kind_line(doc), "", f"> {NOTICE}", ""]
    for heading, text in opening(doc):
        lines += [f"## {heading}", "", text, ""]
    lines += ["## Sections", ""]
    for s in doc["sections"]:
        lines += [section_line(s), ""]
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
        canvas.drawString(20 * mm, 12 * mm, f"{doc['id']} version {doc['version']}. Larkstone Telecom (simulated). Demonstration only.")
        canvas.drawRightString(190 * mm, 12 * mm, f"Page {page.page}")
        canvas.restoreState()

    story = [Paragraph(f"{doc['id']} {doc['title']} (simulated)", h1), Paragraph(kind_line(doc), body), Paragraph(NOTICE, small),
             Spacer(1, 6)]
    for heading, text in opening(doc):
        story += [Paragraph(heading, h2), Paragraph(text, body)]
    story.append(Paragraph("Sections", h2))
    for s in doc["sections"]:
        tail = f" {INTERRUPTS}" if s["interrupts_service"] else ""
        story.append(Paragraph(f"<b>{s['number']} {s['heading']}.</b> {s['text']}{tail}", body))
    out = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=20 * mm, bottomMargin=20 * mm,
                            title=f"{doc['id']} {doc['title']} (simulated)", author="Larkstone Telecom (simulated)")
    out.build(story, onFirstPage=footer, onLaterPages=footer)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for doc_id, name in FILES.items():
        doc = DOCUMENTS[doc_id]
        (OUT / f"{name}.md").write_text(markdown(doc), encoding="utf-8", newline="\n")
        try:
            pdf(doc, OUT / f"{name}.pdf")
            print("wrote", name, "as Markdown and PDF")
        except ImportError:
            print("wrote", name, "as Markdown only: the reportlab package is not installed")


if __name__ == "__main__":
    main()

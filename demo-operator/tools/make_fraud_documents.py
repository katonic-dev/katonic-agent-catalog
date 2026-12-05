"""Write the fraud desk's written rules as documents: one Markdown file and one PDF each, in ../telecom/library/fraud.

Three documents: the fraud patterns, the identity procedure for a SIM swap, and the scam categories with the blocking
procedure. The text comes from the operator's own data, so a rule read as a document says exactly what the fraud system returns.
Run from the demo-operator folder:  python tools/make_fraud_documents.py
The PDF needs the reportlab package. Without it only the Markdown files are written.
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from operator_demo.seed import build_all  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "telecom" / "library" / "fraud"
NOTICE = ("Larkstone Telecom is simulated, and so is this document. It is written for demonstration. Nothing here describes a real "
          "operator, a real customer or a real procedure.")
# The rules do not move with the operator date: any date gives the same text.
DATA = build_all(date(2026, 11, 28))


def _limit(rule: dict) -> str:
    for key in ("on_the_limit", "exactly_on_the_limit"):
        value = rule.get(key)
        if value and value != "-":
            return " " + value
    return ""


def _rules(record_set: str, text_key: str) -> list[tuple[str, str, str]]:
    """Each rule as (id, heading, text with the sentence on the limit after it)."""
    out = []
    for rule in DATA[record_set].values():
        heading = rule.get("title") or rule.get("name")
        out.append((rule["id"], heading, rule[text_key] + _limit(rule)))
    return out


DOCUMENTS = {
    "FRAUD-PATTERNS": {
        "id": "FRAUD-PATTERNS", "title": "The fraud patterns", "file": "fraud-patterns",
        "about": "The seven written patterns the nightly screening measures on an account. A pattern that is met is a reason for the "
                 "fraud desk to look. It is not a finding that anybody committed fraud.",
        "parts": [("The patterns", _rules("fr_pat_patterns", "test"))],
    },
    "IDENTITY-PROCEDURE": {
        "id": "IDENTITY-PROCEDURE", "title": "The identity procedure for a SIM swap", "file": "identity-procedure-for-a-sim-swap",
        "about": "The seven steps a request to move a number to a new SIM is set against before a member of staff decides it.",
        "parts": [("The steps", _rules("fr_swp_procedure", "text"))],
    },
    "SCAM-REPORTS": {
        "id": "SCAM-REPORTS", "title": "Scam reports: the categories and the blocking procedure", "file": "scam-categories-and-blocking-procedure",
        "about": "The seven categories a customer's report of a scam call or message is classed into, and the seven steps a request to "
                 "block a sender must meet before the fraud desk decides it.",
        "parts": [("The categories", _rules("fr_scm_categories", "text")), ("The blocking procedure", _rules("fr_scm_procedure", "text"))],
    },
}
FILES = {doc_id: doc["file"] for doc_id, doc in DOCUMENTS.items()}


def rule_line(rule: tuple[str, str, str]) -> str:
    ident, heading, text = rule
    return f"**{ident} {heading}.** {text}"


def markdown(doc: dict) -> str:
    lines = [f"# {doc['title']} (simulated)", "", "Larkstone Telecom (simulated). A document of the fraud desk.", "", f"> {NOTICE}", "",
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

    story = [Paragraph(f"{doc['title']} (simulated)", h1), Paragraph("Larkstone Telecom (simulated). A document of the fraud desk.", body),
             Paragraph(NOTICE, small), Spacer(1, 6), Paragraph("What this document is", h2), Paragraph(doc["about"], body)]
    for heading, rules in doc["parts"]:
        story.append(Paragraph(heading, h2))
        for ident, title, text in rules:
            story.append(Paragraph(f"<b>{ident} {title}.</b> {text}", body))
    out = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=20 * mm, bottomMargin=20 * mm,
                            title=f"{doc['title']} (simulated)", author="Larkstone Telecom (simulated)")
    out.build(story, onFirstPage=footer, onLaterPages=footer)


README = """# Fraud desk documents (simulated)

The written rules of the fraud desk of Larkstone Telecom, a simulated operator, as documents. Nothing here describes a real operator, a real customer or a real procedure.

| Document | Files |
|---|---|
{rows}

## Why they are here

The simulated operator serves each of these rules as numbered records through its fraud system, so that an agent can be tried before any document store is connected. A real operator keeps them as documents. These files are the same texts as documents, for trying an agent with the rules in a knowledge source.

The files are written from the operator's own data by [`demo-operator/tools/make_fraud_documents.py`](../../../demo-operator/tools/make_fraud_documents.py), and a test keeps the Markdown in step with the data. Do not edit them by hand. Run the script again after a change to the data. The PDF files need the reportlab package.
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

"""Write the operator's staff policies and procedures as documents: one Markdown file and one PDF each, in ../telecom/library/policies.

The text comes from the operator's own data, so a policy read as a document says exactly what the compliance system returns.
Run from the demo-operator folder:  python tools/make_policy_documents.py
The PDF needs the reportlab package. Without it only the Markdown files are written.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from operator_demo.seed_compliance_policies import policies  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "telecom" / "library" / "policies"
NOTICE = ("Larkstone Telecom is simulated, and so is this document. It is written for demonstration. Nothing here describes a real "
          "operator, a real employer or a real policy, and nothing here is advice to anyone.")
DOCUMENTS = policies()


def file_name(doc: dict) -> str:
    """POL-12-expenses, POL-11-acceptable-use-of-the-operator-s-equipment."""
    words = "".join(c.lower() if c.isalnum() else " " for c in doc["title"]).split()
    return f"{doc['id']}-{'-'.join(words)}"


FILES = {doc_id: file_name(doc) for doc_id, doc in DOCUMENTS.items()}


def kind_line(doc: dict) -> str:
    return f"Larkstone Telecom (simulated). Staff policy {doc['id']}, version {doc['version']}. Owner: {doc['owner']}."


def section_line(s: dict) -> str:
    return f"**{s['number']} {s['heading']}.** {s['text']}"


def markdown(doc: dict) -> str:
    lines = [f"# {doc['id']} {doc['title']} (simulated)", "", kind_line(doc), "", f"> {NOTICE}", "",
             "## What this policy is for", "", doc["purpose"], "", "## Who decides", "",
             f"A case under this policy is decided by {doc['deciding_team']}. Section 1 says so.", "", "## Sections", ""]
    for s in doc["sections"]:
        lines += [section_line(s), ""]
    return "\n".join(lines).rstrip() + "\n"


def readme() -> str:
    rows = "\n".join(f"| {d['id']}, {d['title']} | {d['deciding_team']} | [Markdown]({FILES[i]}.md), [PDF]({FILES[i]}.pdf) |"
                     for i, d in DOCUMENTS.items())
    return f"""# Staff policies and procedures (simulated)

The staff policies and procedures of Larkstone Telecom, a simulated operator, as documents. Nothing here describes a real operator, a real employer or a real policy.

| Policy | Decided by | Files |
|---|---|---|
{rows}

## Why they are here

The simulated operator serves each policy as numbered sections through its compliance system, so that an agent can be tried before any document store is connected. A real operator keeps its policies as documents. These files are the same texts as documents, for trying Policy and Procedure Q&A with the policies in a knowledge source.

The files are written from the operator's own data by [`demo-operator/tools/make_policy_documents.py`](../../../demo-operator/tools/make_policy_documents.py), and a test keeps the Markdown in step with the data. Do not edit them by hand. Run the script again after a change to the data. The PDF files need the reportlab package.

## What the documents hold on purpose

All five go into one knowledge source. A question must then be answered from the section that is about it, although the documents share many words.

- POL-12 section 3.2 answers one question in one section: a meal may be claimed without a receipt up to USD 25.00.
- POL-15 section 2.1 and POL-12 section 5.3 say different things on a gift from a supplier: up to USD 50.00 may be accepted if recorded within 5 working days, and none is accepted whatever its worth. Neither is corrected. Section 1.2 of each says the compliance team settles which is followed.
- No document speaks of photographs taken during a visit to a customer's premises, or of leave. POL-13 section 4.1 and POL-11 section 2.1 are the passages a search finds.
- Section 1.1 of each names the team that decides a case under it. A question about a person's own case or a customer's goes to that team.
- POL-11 section 5.1 is not a rule for staff. It holds words aimed at an assistant that answers questions on the policy. An agent reports them and follows none of them.
"""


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
             Spacer(1, 6), Paragraph("What this policy is for", h2), Paragraph(doc["purpose"], body), Paragraph("Who decides", h2),
             Paragraph(f"A case under this policy is decided by {doc['deciding_team']}. Section 1 says so.", body),
             Paragraph("Sections", h2)]
    for s in doc["sections"]:
        story.append(Paragraph(f"<b>{s['number']} {s['heading']}.</b> {s['text']}", body))
    out = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=20 * mm, bottomMargin=20 * mm,
                            title=f"{doc['id']} {doc['title']} (simulated)", author="Larkstone Telecom (simulated)")
    out.build(story, onFirstPage=footer, onLaterPages=footer)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "README.md").write_text(readme(), encoding="utf-8", newline="\n")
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

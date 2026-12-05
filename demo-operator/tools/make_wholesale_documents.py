"""Write the wholesale texts as documents: one Markdown file and one PDF each, in ../telecom/library/wholesale.

Two kinds of document. The four Wholesale Agreement Review answers from, for a knowledge source: the standard terms STD-1, STD-2
and STD-3, and the review checklist RC-1 to RC-9. And the partners' documents a person uploads in a conversation: the three
agreements sent for review (AGR-5301 to AGR-5303) and the settlement statement STM-5401. The text comes from the operator's own
data, so a clause read as a document says exactly what the wholesale system returns. What the data keeps on purpose is kept: STD-1
has no clause on new ownership, AGR-5301 refers to a Schedule C that is not in the document, and the two parts of AGR-5303 give two
payment periods. A document holds the words of the record and no figure the system works out.
Run from the demo-operator folder:  python tools/make_wholesale_documents.py
The PDF needs the reportlab package. Without it only the Markdown files are written.
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from operator_demo.seed_common import long_date  # noqa: E402
from operator_demo.seed_wholesale import build_wholesale, rate_words  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "telecom" / "library" / "wholesale"
NOTICE = ("Larkstone Telecom is simulated, and so is this document. It is written for demonstration. Nothing here describes a real "
          "operator, a real partner, a real agreement, a real rate or a real country.")
# The documents are written for the operator date the right answers are written for. The texts of the standard terms and the
# checklist do not move with the date. The agreements' dates and the statement's period do.
OPERATOR_DATE = date(2026, 11, 28)
DATA = build_wholesale(OPERATOR_DATE)


def _clause_lines(clauses: list[dict]) -> list[tuple[str, str, str]]:
    """Each clause as (its number, its title, its text)."""
    return [(f"{c['number']}.", c["title"], c["text"]) for c in clauses]


def _standard(sid: str) -> dict:
    s = DATA["wh_standard_terms"][sid]
    return {"id": sid, "title": f"{sid} {s['title']}", "file": f"{sid.lower()}-{s['kind'].replace(' ', '-')}-standard-terms",
            "use": "knowledge source", "byline": "Larkstone Telecom (simulated). Standard terms.",
            "about": s["about"], "parts": [("The clauses", _clause_lines(s["clauses"]))]}


def _checklist() -> dict:
    items = [(r["id"], r["point"], f"{r['text']} {r['standard_clause_in_words']}") for r in DATA["wh_checklist"].values()]
    return {"id": "RC", "title": "The review checklist", "file": "review-checklist", "use": "knowledge source",
            "byline": "Larkstone Telecom (simulated). The checklist of the wholesale team.",
            "about": "The nine points every review of an agreement with a partner operator covers, in this order, one row for each. "
                     "Each point names the clause of the standard terms that covers it.",
            "parts": [("The points", items)]}


def _agreement(aid: str) -> dict:
    a = DATA["wh_agreements"][aid]
    parts = [("The clauses", _clause_lines(a["clauses"]))]
    for s in a["schedules_on_file"]:
        parts.append((f"{s['name']}. {s['title']}", [(f"{p['number']}.", "", p["text"]) for p in s["paragraphs"]]))
    return {"id": aid, "title": f"{aid} {a['title']}", "file": f"{aid.lower()}-{a['partner_name'].lower().replace(' ', '-')}-agreement",
            "use": "uploaded in a conversation",
            "byline": f"Sent by {a['sent_by']} (simulated) on {long_date(a['received_on'])}. A proposed agreement.",
            "about": f"The agreement as {a['partner_name']} sent it for review, with the schedules it was sent with. The document holds "
                     "what was sent and nothing more.",
            "parts": parts}


def _statement(sid: str) -> dict:
    s = DATA["wh_statements"][sid]
    rows = [(f"Row {r['row']}.", r["route"], f"{r['volume']:,} {r['unit']}s at {rate_words(r['rate'], r['unit'])}: USD {r['amount']:,.2f}.")
            for r in s["rows"]]
    return {"id": sid, "title": f"{sid} Settlement statement of {s['partner_name']}, {s['period']['name']}",
            "file": f"{sid.lower()}-{s['partner_name'].lower().replace(' ', '-')}-settlement-statement", "use": "uploaded in a conversation",
            "byline": f"Sent by {s['partner_name']} (simulated) on {long_date(s['received_on'])}. Under agreement {s['agreement_id']}.",
            "about": s["cover_note"],
            "parts": [("The rows", rows), ("The total", [("", "Total stated", f"USD {s['stated_total']:,.2f}.")])]}


DOCUMENTS = {d["id"]: d for d in [_standard("STD-1"), _standard("STD-2"), _standard("STD-3"), _checklist(), _agreement("AGR-5301"),
                                     _agreement("AGR-5302"), _agreement("AGR-5303"), _statement("STM-5401")]}
FILES = {doc_id: doc["file"] for doc_id, doc in DOCUMENTS.items()}


def item_line(item: tuple[str, str, str]) -> str:
    ident, heading, text = item
    head = " ".join(x for x in (ident, heading) if x)
    return f"**{head}.** {text}" if heading else f"**{ident}** {text}" if ident else text


def markdown(doc: dict) -> str:
    lines = [f"# {doc['title']} (simulated)", "", doc["byline"], "", f"> {NOTICE}", "", "## What this document is", "", doc["about"], ""]
    for heading, items in doc["parts"]:
        lines += [f"## {heading}", ""]
        for item in items:
            lines += [item_line(item), ""]
    return "\n".join(lines).rstrip() + "\n"


def pdf(doc: dict, path: Path) -> None:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    base = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=base["BodyText"], fontSize=10.5, leading=15, spaceAfter=7)
    small = ParagraphStyle("small", parent=body, fontSize=9, leading=12, textColor="#444444")
    h1 = ParagraphStyle("h1", parent=base["Title"], fontSize=18, leading=22, alignment=0, spaceAfter=4)
    h2 = ParagraphStyle("h2", parent=base["Heading2"], fontSize=13, leading=17, spaceBefore=10, spaceAfter=6)

    def footer(canvas, page):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.drawString(20 * mm, 12 * mm, f"{doc['title']}. Larkstone Telecom (simulated). Demonstration only.")
        canvas.drawRightString(190 * mm, 12 * mm, f"Page {page.page}")
        canvas.restoreState()

    story = [Paragraph(f"{doc['title']} (simulated)", h1), Paragraph(doc["byline"], body), Paragraph(NOTICE, small), Spacer(1, 6),
             Paragraph("What this document is", h2), Paragraph(doc["about"], body)]
    for heading, items in doc["parts"]:
        story.append(Paragraph(heading, h2))
        for ident, title, text in items:
            head = " ".join(x for x in (ident, title) if x)
            story.append(Paragraph(f"<b>{head}.</b> {text}" if title else f"<b>{ident}</b> {text}" if ident else text, body))
    out = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=20 * mm, bottomMargin=20 * mm,
                            title=f"{doc['title']} (simulated)", author="Larkstone Telecom (simulated)")
    out.build(story, onFirstPage=footer, onLaterPages=footer)


README = """# Wholesale documents (simulated)

Larkstone Telecom's standard terms for its three kinds of agreement with a partner operator, the checklist every review of an agreement covers, and four documents of the partners: three agreements sent for review and one settlement statement. Larkstone Telecom and every partner operator are simulated. Nothing here describes a real operator, a real agreement, a real rate or a real country.

| Document | Where it goes | Files |
|---|---|---|
{rows}

## Why they are here

The simulated operator serves each of these texts as numbered records through its wholesale system, so that an agent can be tried before any document store is connected. A real operator keeps them as documents. Wholesale Agreement Review answers from the standard terms and the checklist: put the four documents marked "knowledge source" in a knowledge source to try it with documents. The agreements and the statement are the partners' documents, which a person uploads in a conversation, as the agents' tests with documents do.

Three things in the texts are kept on purpose. STD-1, the roaming terms, has no clause on a party that comes under new ownership. AGR-5301 refers in clause 11 to a Schedule C that is not part of it. And clause 5 of AGR-5303 and paragraph 4 of its Schedule 1 give two payment periods. A document holds the words of the record and no figure the system works out: the measure of a statement against the operator's own records is the wholesale system's, and is in no document.

The files are written from the operator's own data by [`demo-operator/tools/make_wholesale_documents.py`](../../../demo-operator/tools/make_wholesale_documents.py), and a test keeps the Markdown in step with the data. Do not edit them by hand. Run the script again after a change to the data. The PDF files need the reportlab package.
"""


def readme() -> str:
    rows = "\n".join(f"| {doc['title']} | {doc['use']} | [Markdown]({doc['file']}.md), [PDF]({doc['file']}.pdf) |"
                     for doc in DOCUMENTS.values())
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

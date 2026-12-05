"""Write the documents of the service assurance and field area: one Markdown file and one PDF each.

Into ../telecom/library/site-manuals: the three site manuals SM-11, SM-12 and SM-13, each page with its number, heading and the
date of its last revision. Into ../telecom/library/service-assurance: the diagnosis procedure DG-1 to DG-7 and the fault
history FLT-01 to FLT-13. The text comes from the operator's own data at the operator date 2026-11-28, so a page read as a
document says exactly what the field and assurance systems return for that date.
Run from the demo-operator folder:  python tools/make_site_manual_documents.py
The PDF needs the reportlab package. Without it only the Markdown files are written.
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from operator_demo.seed import build_all  # noqa: E402
from operator_demo.seed_common import long_date  # noqa: E402

LIBRARY = Path(__file__).resolve().parents[2] / "telecom" / "library"
OUT = LIBRARY / "site-manuals"
OUT_ASSURANCE = LIBRARY / "service-assurance"
NOTICE = ("Larkstone Telecom is simulated, and so is this document. It is written for demonstration. Nothing here describes a real "
          "operator, a real site or real equipment, and nothing here is an instruction for real work on site.")
DATA = build_all(date(2026, 11, 28))   # the dates of revision are written for the operator date 28 Nov 2026
MANUALS = DATA["fd_site_manuals"]
FILES = {mid: f"{mid}-" + "-".join("".join(c.lower() if c.isalnum() else " " for c in m["title"].split(": ", 1)[-1]).split())
         for mid, m in MANUALS.items()}
ASSURANCE_FILES = {"procedure": "diagnosis-procedure", "faults": "fault-history"}


def page_line(p: dict) -> str:
    return f"**Page {p['number']}. {p['heading']}.** {p['text']} (Revised {long_date(p['revised'])}.)"


def markdown(m: dict) -> str:
    site = DATA["inv_sites"][m["site_id"]]
    lines = [f"# {m['id']} {m['title']} (simulated)", "", f"Larkstone Telecom (simulated). Site manual {m['id']}, for {site['name']}, "
             f"{m['site_id']}, in the {m['zone']} zone of the {site['region']} region.", "", f"> {NOTICE}", "", "## Pages", ""]
    for p in m["pages"]:
        lines += [page_line(p), ""]
    return "\n".join(lines).rstrip() + "\n"


def procedure_markdown() -> str:
    lines = ["# The diagnosis procedure for a customer's fault (simulated)", "",
             "Larkstone Telecom (simulated). The diagnosis procedure DG-1 to DG-7, for a customer's fault on a home broadband line.",
             "", f"> {NOTICE}", "", "## Steps", ""]
    for s in DATA["as_diagnosis_procedure"].values():
        lines += [f"**{s['id']} {s['title']}.** {s['text']}", ""]
    lines += ["The support engineer decides every step. A line test that interrupts the service and a visit each wait for the "
              "support engineer's approval.", ""]
    return "\n".join(lines).rstrip() + "\n"


def fault_markdown() -> str:
    names = {"lowest_optical_power_dbm": ("lowest optical power", "dBm"), "highest_temperature_c": ("highest temperature", "degrees C"),
             "lowest_battery_voltage_v": ("lowest battery voltage", "V"), "battery_age_months": ("battery age", "months"),
             "errors_a_day": ("errors on the port", "a day")}
    lines = ["# The fault history of the network equipment (simulated)", "",
             "Larkstone Telecom (simulated). The past faults FLT-01 to FLT-13, each with the model it was on, what failed, its date, "
             "and the readings of the 14 days before it as the performance system summarised them then.", "", f"> {NOTICE}", "",
             "## Past faults", ""]
    for f in DATA["pf_fault_history"].values():
        before = "; ".join(f"{names[k][0]} {v:,} {names[k][1]}" for k, v in f["readings_in_the_14_days_before"].items())
        lines += [f"**{f['id']}, {long_date(f['date'])}.** Model {f['model_code']} ({f['model']}), {f['was_on']}: {f['what_failed']}. "
                  f"The 14 days before: {before}.", ""]
    return "\n".join(lines).rstrip() + "\n"


def pdf(title: str, intro: str, heading: str, paragraphs: list[str], path: Path, footer_id: str) -> None:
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
        canvas.drawString(20 * mm, 12 * mm, f"{footer_id}. Larkstone Telecom (simulated). Demonstration only.")
        canvas.drawRightString(190 * mm, 12 * mm, f"Page {page.page}")
        canvas.restoreState()

    story = [Paragraph(title, h1), Paragraph(intro, body), Paragraph(NOTICE, small), Spacer(1, 6), Paragraph(heading, h2)]
    for text in paragraphs:
        story.append(Paragraph(_bold(text), body))
    out = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=20 * mm, bottomMargin=20 * mm,
                            title=title, author="Larkstone Telecom (simulated)")
    out.build(story, onFirstPage=footer, onLaterPages=footer)


def _bold(text: str) -> str:
    """The Markdown **...** at the start of a paragraph as the PDF's bold."""
    if text.startswith("**") and text.count("**") >= 2:
        head, rest = text[2:].split("**", 1)
        return f"<b>{head}</b>{rest}"
    return text


def write(folder: Path, name: str, text: str) -> None:
    """The Markdown file, and a PDF of the same text where reportlab is installed."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.md").write_text(text, encoding="utf-8", newline="\n")
    lines = text.splitlines()
    title = lines[0][2:]
    intro = lines[2]
    heading_at = next(i for i, x in enumerate(lines) if x.startswith("## "))
    paragraphs = [x for x in lines[heading_at + 1:] if x.strip()]
    try:
        pdf(title, intro, lines[heading_at][3:], paragraphs, folder / f"{name}.pdf", title.split(" (simulated)")[0])
        print("wrote", name, "as Markdown and PDF")
    except ImportError:
        print("wrote", name, "as Markdown only: the reportlab package is not installed")


def main() -> None:
    for mid, name in FILES.items():
        write(OUT, name, markdown(MANUALS[mid]))
    write(OUT_ASSURANCE, ASSURANCE_FILES["procedure"], procedure_markdown())
    write(OUT_ASSURANCE, ASSURANCE_FILES["faults"], fault_markdown())


if __name__ == "__main__":
    main()

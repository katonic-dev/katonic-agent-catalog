"""Write the safety procedures as documents in ../energy/library/procedures: one Markdown file for each procedure SP-1 to
SP-24, and a README.

The text comes from the company's own data, so a procedure read as a document says exactly what the HSE system returns.
That holds for what the data keeps on purpose as well: SP-4 asks for everyone to be accounted for at muster within 15
minutes of the alarm and SP-12 within 10 minutes at a drill, neither corrected; SP-6 copies the control of work rule CW-2
word for word; and no procedure says anything of mobile phones on the process decks.
Run from the demo-energy folder:  python tools/make_procedure_documents.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from energy_demo.seed_hse import procedures  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "energy" / "library" / "procedures"
NOTICE = ("Varrowby Energy is simulated, and so is this document. It is written for demonstration. Nothing here describes a "
          "real company, a real installation, a real procedure or a real country.")
PROCEDURES = procedures()


def file_of(procedure_id: str, title: str) -> str:
    slug = "".join(c if c.isalnum() else "-" for c in title.lower())
    while "--" in slug:
        slug = slug.replace("--", "-")
    return f"sp-{int(procedure_id.split('-')[1]):02d}-{slug.strip('-')}"


FILES = {pid: file_of(pid, title) for pid, title, _ in PROCEDURES}


def markdown(procedure: tuple[str, str, str]) -> str:
    pid, title, text = procedure
    return "\n".join([
        f"# {pid} {title} (simulated)", "",
        "Varrowby Energy (simulated). A safety procedure.", "",
        f"> {NOTICE}", "",
        f"**{pid} {title}.** {text}", "",
        "The safety procedures are the twenty-four procedures SP-1 to SP-24 and nothing else. A matter that no procedure "
        "speaks of is one the procedures do not say.", ""])


README = """# The safety procedures (simulated)

The safety procedures of Varrowby Energy, a simulated oil, gas and energy company, as documents: one Markdown file for each of the twenty-four numbered procedures for its Tolland Alpha installation and its Brackwater terminal. Nothing here describes a real company, a real installation, a real procedure or a real country.

| Procedure | File |
|---|---|
{rows}

## Why they are here

The simulated company serves each procedure as a numbered record through its HSE system (`search_safety_procedures`, `get_safety_procedure`), so that an agent can be tried before any document store is connected. A real company keeps its procedures as documents. These files are the same texts as documents, for trying the Safety Procedures Q&A agent with a knowledge source.

Some things in the texts are kept on purpose. SP-4 asks for everyone to be accounted for at muster within 15 minutes of the alarm and SP-12 within 10 minutes at a drill, and neither is corrected: an answer about muster time states both. No procedure says anything of mobile phones on the process decks, so a question the procedures do not answer has a real case. SP-6 copies the control of work rule CW-2 of the operations system word for word.

The files are written from the company's own data by [`demo-energy/tools/make_procedure_documents.py`](../../../demo-energy/tools/make_procedure_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
"""


def readme() -> str:
    rows = "\n".join(f"| {pid} {title} | [{FILES[pid]}.md]({FILES[pid]}.md) |" for pid, title, _ in PROCEDURES)
    return README.format(rows=rows)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "README.md").write_text(readme(), encoding="utf-8", newline="\n")
    for procedure in PROCEDURES:
        (OUT / f"{FILES[procedure[0]]}.md").write_text(markdown(procedure), encoding="utf-8", newline="\n")
    print(f"wrote {len(PROCEDURES)} procedures as Markdown and a README in {OUT}")


if __name__ == "__main__":
    main()

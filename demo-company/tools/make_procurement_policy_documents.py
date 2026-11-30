"""Write the procurement policy as documents in ../procurement/library/policy: one Markdown file for each section PP-1 to
PP-40, and a README.

The text comes from the company's own data, so a section read as a document says exactly what the procurement system
returns. That holds for what the data keeps on purpose as well: PP-16 gives each purchasing card transaction at most
USD 2,500.00 and PP-17 says the most for one purchase on a purchasing card is USD 3,000.00, neither corrected; and no section
speaks of paying a supplier before the goods arrive. Sections held by their title only say so.
Run from the demo-company folder:  python tools/make_procurement_policy_documents.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from company_demo.seed_procurement_contracts import policy_sections  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "procurement" / "library" / "policy"
NOTICE = ("Tarnwell Group is invented, and so is this document. It is written for demonstration. Nothing here describes a "
          "real company, a real rule, a real law or a real country.")
SECTIONS = policy_sections()


def file_of(section_id: str, title: str) -> str:
    slug = "".join(c if c.isalnum() else "-" for c in title.lower())
    while "--" in slug:
        slug = slug.replace("--", "-")
    return f"pp-{int(section_id.split('-')[1]):02d}-{slug.strip('-')}"


FILES = {sid: file_of(sid, title) for sid, title, _ in SECTIONS}


def markdown(section: tuple[str, str, str]) -> str:
    sid, title, text = section
    return "\n".join([
        f"# {sid} {title} (invented)", "",
        "Tarnwell Group (invented). A section of the procurement policy.", "",
        f"> {NOTICE}", "",
        f"**{sid} {title}.** {text}", "",
        "The procurement policy is the forty sections PP-1 to PP-40 and nothing else. A matter that no section speaks of is "
        "one the policy does not say.", ""])


README = """# The procurement policy (invented)

The procurement policy of Tarnwell Group, an invented group of three companies, as documents: one Markdown file for each of the forty numbered sections on who decides, requisitions, approval limits, quotes, requests for quotation, sole source, purchase orders and their changes, purchasing cards, purchases with no purchase order, contracts, off-contract spend, new suppliers, supplier performance and risk, payment terms, signing contracts, the standard clause library, contract terms, notice dates and price reviews. Nothing here describes a real company, a real rule or a real country.

| Section | File |
|---|---|
{rows}

## Why they are here

The invented company serves each section as a numbered record through its procurement system (`search_procurement_policy`, `get_procurement_policy_section`), so that an agent can be tried before any document store is connected. A real company keeps its policy as documents. These files are the same texts as documents, for trying the Procurement Policy Q&A agent with a knowledge source.

Some things in the texts are kept on purpose. PP-16 says each purchasing card transaction is at most USD 2,500.00, and PP-17 says the most for one purchase on a purchasing card is USD 3,000.00, and a purchase up to that amount may be made on the card with no purchase order; neither is corrected, so an answer states both. PP-27 gives payment at least 30 calendar days after a correct invoice, and no section speaks of paying a supplier before the goods arrive, so a question the policy does not answer has a real case. Several sections restate the rules of the company's systems word for word (PP-8 restates the requisition rule PU-4, PP-12 the sole-source rules SS-1 to SS-6, PP-32 the contract rules CT-2 and CT-3, PP-4 the approval matrix rows AL-1 to AL-6 and AL-8, and so on). Sections held by their title only say so and give no rule.

The files are written from the company's own data by [`demo-company/tools/make_procurement_policy_documents.py`](../../../demo-company/tools/make_procurement_policy_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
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

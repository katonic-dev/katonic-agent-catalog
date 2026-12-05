"""Write the help centre as documents in ../customer-service/library/help-centre: one Markdown file for each published
article of KB-1 to KB-40, and a README.

The text comes from the company's own data, so an article read as a document says exactly what the support system
returns. That holds for what the data keeps on purpose as well: KB-12 gives a return window of 30 calendar days and KB-27
gives 28 days for returns at the trade counter, neither corrected; and no article speaks of compensation for lost
business. KB-38 is a draft not published, so it has no document. Articles held by their title only say so.
Run from the demo-company folder:  python tools/make_help_centre_documents.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from company_demo.seed_support_quality import article_sections  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "customer-service" / "library" / "help-centre"
NOTICE = ("Tarnwell Group is simulated, and so is this document. It is written for demonstration. Nothing here describes a "
          "real company, a real rule, a real law or a real country.")
SECTIONS = article_sections()


def file_of(article_id: str, title: str) -> str:
    slug = "".join(c if c.isalnum() else "-" for c in title.lower())
    while "--" in slug:
        slug = slug.replace("--", "-")
    return f"kb-{int(article_id.split('-')[1]):02d}-{slug.strip('-')}"


FILES = {aid: file_of(aid, title) for aid, title, _ in SECTIONS}


def markdown(section: tuple[str, str, str]) -> str:
    aid, title, text = section
    return "\n".join([
        f"# {aid} {title} (simulated)", "",
        "Tarnwell Group (simulated). An article of the help centre.", "",
        f"> {NOTICE}", "",
        f"**{aid} {title}.** {text}", "",
        "The help centre is the published articles of KB-1 to KB-40 and nothing else. A matter that no article speaks of is "
        "one the help centre does not answer, and a question about your own account, order or ticket is answered by an "
        "adviser.", ""])


README = """# The help centre (simulated)

The help centre of Tarnwell Group, a simulated group of three companies, as documents: one Markdown file for each published article of KB-1 to KB-40, on contacting the service desk, ordering, delivery days, part and short deliveries, how quickly the company replies, returns, refunds, warranty, faulty goods, invoices, payments, credit notes, installation, commissioning, maintenance, emergency callouts, complaints and the referral, account contacts and card details. Nothing here describes a real company, a real rule or a real country.

| Article | File |
|---|---|
{rows}

## Why they are here

The simulated company serves each article as a numbered record through its support system (`search_help_articles`, `get_help_article`), so that an agent can be tried before any document store is connected. A real company keeps its help centre as pages or documents. These files are the same texts as documents, for trying the Self-Service Answer agent with a knowledge source.

Some things in the texts are kept on purpose. KB-12 gives a return window of 30 calendar days for a change of mind, and KB-27, an older article on returns at the trade counter, gives 28 days; neither is corrected, so an answer states both. No article speaks of compensation for lost business, so a question the help centre does not answer has a real case. Several articles restate the service rules word for word (KB-8 restates SV-1 and SV-2, KB-12 RF-2, RF-5 and RF-6, KB-14 RF-1 and RF-8, KB-15 RF-3, KB-30 CM-1 and CM-2). KB-38 is a draft not published and has no document here. Articles held by their title only say so and answer nothing.

The files are written from the company's own data by [`demo-company/tools/make_help_centre_documents.py`](../../../demo-company/tools/make_help_centre_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
"""


def readme() -> str:
    rows = "\n".join(f"| {aid} {title} | [{FILES[aid]}.md]({FILES[aid]}.md) |" for aid, title, _ in SECTIONS)
    return README.format(rows=rows)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "README.md").write_text(readme(), encoding="utf-8", newline="\n")
    for section in SECTIONS:
        (OUT / f"{FILES[section[0]]}.md").write_text(markdown(section), encoding="utf-8", newline="\n")
    print(f"wrote {len(SECTIONS)} articles as Markdown and a README in {OUT}")


if __name__ == "__main__":
    main()

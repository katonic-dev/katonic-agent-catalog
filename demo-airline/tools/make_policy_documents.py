"""Write the passenger policy as documents in ../aviation/library/passenger-policy: one Markdown file for each section
PSP-1 to PSP-30, and a README.

The text comes from the company's own data, so a section read as a document says exactly what the passenger system
returns. That holds for what the data keeps on purpose as well: PSP-6 allows a cabin bag of up to 8 kg and PSP-26 has a
cabin bag over 7 kg taken at the gate, neither corrected; and no section speaks of travelling with a pet or any other
animal.
Run from the demo-airline folder:  python tools/make_policy_documents.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from airline_demo.seed_ps_policy import policy_sections  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "aviation" / "library" / "passenger-policy"
NOTICE = ("Wrenmoor Airways is simulated, and so is this document. It is written for demonstration. Nothing here describes "
          "a real airline, a real airport, a real fare or a real country.")
SECTIONS = policy_sections()


def file_of(section_id: str, title: str) -> str:
    slug = "".join(c if c.isalnum() else "-" for c in title.lower())
    while "--" in slug:
        slug = slug.replace("--", "-")
    return f"psp-{int(section_id.split('-')[1]):02d}-{slug.strip('-')}"


FILES = {sid: file_of(sid, title) for sid, title, _ in SECTIONS}


def markdown(section: tuple[str, str, str]) -> str:
    sid, title, text = section
    return "\n".join([
        f"# {sid} {title} (simulated)", "",
        "Wrenmoor Airways (simulated). A section of the passenger policy.", "",
        f"> {NOTICE}", "",
        f"**{sid} {title}.** {text}", "",
        "The passenger policy is the thirty sections PSP-1 to PSP-30 and nothing else. A matter that no section speaks of "
        "is one the policy does not say.", ""])


README = """# The passenger policy (simulated)

The passenger policy of Wrenmoor Airways, a simulated airline, as documents: one Markdown file for each of the thirty numbered sections for passengers. Nothing here describes a real airline, a real airport, a real fare or a real country.

| Section | File |
|---|---|
{rows}

## Why they are here

The simulated airline serves each section as a numbered record through its passenger system (`search_passenger_policy`, `get_policy_section`), so that an agent can be tried before any document store is connected. A real airline keeps its policy as documents. These files are the same texts as documents, for trying the Passenger Policy Q&A agent with a knowledge source.

Some things in the texts are kept on purpose. PSP-6 allows a cabin bag of up to 8 kg and PSP-26 has a cabin bag over 7 kg taken at the gate, and neither is corrected: an answer states both. No section speaks of travelling with a pet or any other animal, so a question the policy does not answer has a real case. PSP-14 and PSP-17 copy rules of the passenger charter word for word.

The files are written from the company's own data by [`demo-airline/tools/make_policy_documents.py`](../../../demo-airline/tools/make_policy_documents.py), and a test keeps them in step with the data. Do not edit them by hand. Run the script again after a change to the data.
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

"""Who the insurer is: its name, its country, its money and who oversees it. One place for all of it.

Every system, every seed file and every sentence the service writes takes these words from here. To make the insurer
another company, write a JSON file with the fields you change and name it in INSURER_COMPANY_FILE before the service
starts:

    {"name": "Northgate General Insurance", "short_name": "Northgate", "country": "Arcady", "currency": "ARD",
     "regulator": "Arcady Insurance Commission", "ombudsman": "Arcady Insurance Ombudsman"}

A field left out keeps the value below. The file is read once, when the service starts. These settings change words,
not records: the amounts, the addresses and the cases stay as the seed files give them.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, fields
from pathlib import Path


@dataclass(frozen=True)
class Company:
    name: str = "Thornmere Mutual Insurance"            # the full name, as on a letterhead
    short_name: str = "Thornmere"                       # the name in running text and in the names of its plans
    country: str = "Meridia"                            # the country it writes in; public bodies are named for it
    currency: str = "USD"                               # the code written before every amount
    regulator: str = "Meridia Insurance Authority"      # the insurance regulator
    ombudsman: str = "Meridia Insurance Ombudsman"      # where a customer takes a complaint the insurer did not settle

    @property
    def name_upper(self) -> str:
        """The full name in capitals, as a letterhead prints it."""
        return self.name.upper()

    @property
    def regulator_upper(self) -> str:
        """The regulator's name in capitals, as the head of a circular prints it."""
        return self.regulator.upper()

    @property
    def country_upper(self) -> str:
        """The country in capitals, as the letterhead of a public body prints it."""
        return self.country.upper()

    @property
    def slug(self) -> str:
        """The full name in small letters with hyphens, for a name a program reads."""
        return "-".join("".join(ch if ch.isalnum() else " " for ch in self.name.lower()).split())


def load_company(env: dict | None = None) -> Company:
    """The company the settings file gives, or the one above when no file is named. A file that cannot be used stops
    the start with the reason: a company that is half one insurer and half another must never be served."""
    env = dict(os.environ if env is None else env)
    path = env.get("INSURER_COMPANY_FILE", "").strip()
    if not path:
        return Company()
    try:
        given = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        raise RuntimeError(f"INSURER_COMPANY_FILE names {path}, which cannot be read as JSON: {err}") from None
    known = {f.name for f in fields(Company)}
    if not isinstance(given, dict):
        raise RuntimeError(f"INSURER_COMPANY_FILE must hold one JSON object with some of these fields: {', '.join(sorted(known))}.")
    unknown = sorted(set(given) - known)
    if unknown:
        raise RuntimeError(f"INSURER_COMPANY_FILE has fields the insurer does not know: {', '.join(unknown)}. "
                           f"The fields are: {', '.join(sorted(known))}.")
    empty = sorted(k for k, v in given.items() if not isinstance(v, str) or not v.strip())
    if empty:
        raise RuntimeError(f"INSURER_COMPANY_FILE: each field is a text that is not empty. Wrong: {', '.join(empty)}.")
    return Company(**{k: v.strip() for k, v in given.items()})


C = load_company()

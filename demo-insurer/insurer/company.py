"""Who the insurer is: its name, its country, its money and who oversees it. One place for all of it.

Every system, every seed file and every sentence the service writes takes these words from here. To make the insurer
another company, write a JSON file with the fields you change and name it in INSURER_COMPANY_FILE before the service
starts:

    {"name": "Northgate General Insurance", "short_name": "Northgate", "country": "Arcady", "currency": "ARD",
     "regulator": "Arcady Insurance Commission", "ombudsman": "Arcady Insurance Ombudsman", "grouping": "lakh",
     "complaint_final_days": 14}

A field left out keeps the value below. The file is read once, when the service starts. The words and the grouping
change how a record reads, not the record: the amounts, the addresses and the cases stay as the seed files give them.
The counts of days are rules. A changed count moves every date worked out from it, and the answers that rest on it.

obligations restates rows of the obligations register, by id: {"OBL-05": {"text": "...", "source": "..."}}. A row keeps
its id and its owner. An id the register does not hold stops the start.

publications restates a publication of a regulator, by id: its reference, its title, its text and the note made when
it was noted. It keeps its kind, its status and its dates. In a text, {published}, {effective}, {comments_close} and
{payment_due} are written as the publication's own dates.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, fields
from pathlib import Path

GROUPINGS = ("thousands", "lakh")


@dataclass(frozen=True)
class Company:
    name: str = "Thornmere Mutual Insurance"            # the full name, as on a letterhead
    short_name: str = "Thornmere"                       # the name in running text and in the names of its plans
    country: str = "Meridia"                            # the country it writes in; public bodies are named for it
    currency: str = "USD"                               # the code written before every amount
    regulator: str = "Meridia Insurance Authority"      # the insurance regulator
    ombudsman: str = "Meridia Insurance Ombudsman"      # where a customer takes a complaint the insurer did not settle
    grouping: str = "thousands"                         # how the digits of an amount are grouped: thousands or lakh
    complaint_ack_working_days: int = 3                 # a complaint is acknowledged within this many working days
    complaint_final_days: int = 30                      # the final response to a complaint is due within this many days
    complaint_final_days_vulnerable: int = 15           # the same, for a customer marked as possibly vulnerable
    cooling_off_days: int = 14                          # a new customer may cancel and get the premium back within this
    loss_notice_days: int = 30                          # a loss must be reported within this many days of its date
    obligations: dict = field(default_factory=dict)     # rows of the obligations register to restate, by obligation id
    publications: dict = field(default_factory=dict)    # publications of the regulators to restate, by publication id
    data_protection_office: str = ""                    # the data protection regulator; empty, it is named for the country

    @property
    def data_office(self) -> str:
        """The data protection regulator."""
        return self.data_protection_office or f"{self.country} Data Protection Office"

    def n(self, amount, places: int | None = None) -> str:
        """A number with its digits grouped: 1,500,000.00 by thousands, 15,00,000.00 by lakh."""
        text = format(amount, "," if places is None else f",.{places}f")
        if self.grouping != "lakh":
            return text
        sign = "-" if text.startswith("-") else ""
        whole, dot, rest = text.lstrip("-").replace(",", "").partition(".")
        head, tail = whole[:-3], whole[-3:]
        pairs = []
        while head:
            pairs.insert(0, head[-2:])
            head = head[:-2]
        return sign + ",".join(pairs + [tail]) + dot + rest

    def money(self, amount, places: int | None = 2) -> str:
        """An amount as the insurer writes it: the currency code, a space, the grouped number."""
        return f"{self.currency} {self.n(amount, places)}"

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
    days = {f.name for f in fields(Company) if f.type == "int"}
    restated = {}
    for key, parts in (("obligations", ("heading", "text", "source", "lines_of_business")),
                       ("publications", ("reference", "title", "text", "note"))):
        rows = restated[key] = given.pop(key, {})
        if not isinstance(rows, dict) or any(
                not isinstance(row, dict) or not row or set(row) - set(parts) or any(not isinstance(v, str) or not v.strip() for v in row.values())
                for row in rows.values()):
            raise RuntimeError(f"INSURER_COMPANY_FILE: {key} is an object of ids, each with some of "
                               f"{', '.join(parts)}, each a text that is not empty.")
    empty = sorted(k for k, v in given.items() if k not in days and (not isinstance(v, str) or not v.strip()))
    if empty:
        raise RuntimeError(f"INSURER_COMPANY_FILE: each field is a text that is not empty. Wrong: {', '.join(empty)}.")
    wrong = sorted(k for k, v in given.items() if k in days and (type(v) is not int or v < 1))
    if wrong:
        raise RuntimeError(f"INSURER_COMPANY_FILE: a count of days is a whole number of 1 or more. Wrong: {', '.join(wrong)}.")
    company = Company(**{k: v if k in days else v.strip() for k, v in given.items()}, **restated)
    if company.complaint_final_days_vulnerable > company.complaint_final_days:
        raise RuntimeError("INSURER_COMPANY_FILE: complaint_final_days_vulnerable cannot be more than complaint_final_days.")
    if company.grouping not in GROUPINGS:
        raise RuntimeError(f"INSURER_COMPANY_FILE: grouping is one of {', '.join(GROUPINGS)}. Given: {company.grouping}.")
    return company


C = load_company()

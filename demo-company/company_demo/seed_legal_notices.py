"""Legal, Contract Expiry and Notice Watch: the register of term contracts LCT-5101 to LCT-5107 (lg_term_contracts), with
the rules CE-1 to CE-9. Every record is simulated: no law, regulator, court, registry or person here is real. Every date
is written as it reads for 30 Nov 2026 and built the same number of days from the company date, so the data moves with
the company date."""

from __future__ import annotations

from datetime import date

from .seed_legal_common import w

CE_RULES = [
    ("CE-1", "The register of term contracts holds each contract's end date, whether it renews automatically, and, where "
             "it does, the notice period in calendar days and the party notice goes to."),
    ("CE-2", "The last day to give notice is the end date less the notice period, in calendar days."),
    ("CE-3", "Notice due: the last day to give notice is on or after today and on or before today plus 90 days. Exactly 90 "
             "days ahead is due; 91 is not."),
    ("CE-4", "Notice day passed: the last day to give notice is before today and no notice is recorded. The contract "
             "renews on its terms."),
    ("CE-5", "Expires: a contract that ends without renewing, with its end date on or before today plus 90 days. No notice "
             "is needed; its owner plans for the end."),
    ("CE-6", "Notice given: a notice recorded as given, with its date. Nothing more is due."),
    ("CE-7", "A contract that renews automatically with no end date or no notice period recorded: the last day to give "
             "notice cannot be told. Not recorded."),
    ("CE-8", "The run for today lists each contract with a notice due, a notice day passed, an expiry within 90 days or a "
             "record not recorded, in the order of its date (the last day to give notice, or the end date), those with "
             "no date last."),
    ("CE-9", "The watch lists; the contract's owner and commercial counsel decide whether notice goes out. Nothing is "
             "sent."),
]
RULES = CE_RULES


def term_contracts(today: date) -> dict:
    def c(cid, title, party, entity, owner, end, renews, notice_days=None, notice_to=None, given=None):
        return {"id": cid, "title": title, "counterparty": party, "entity_id": entity, "owner_id": owner,
                "end_date": w(today, end) if end else None, "renews_automatically": renews,
                "renewal_term": "12 months" if renews else None, "notice_days": notice_days, "notice_to": notice_to,
                "notice_given_on": w(today, given) if given else None, "state": "in force"}

    rows = [
        c("LCT-5101", "lease of the Northgate annex offices", "Halberd Estates", "ENT-1", "EMP-3002", "28 Feb 2027", True,
          60, "Halberd Estates, by registered letter"),
        c("LCT-5102", "licence of the plant scheduling software", "Kelsall Software Licensing (VEN-527)", "ENT-1",
          "EMP-3018", "31 Mar 2027", True, 30, "Kelsall Software Licensing, by email to its contracts team"),
        c("LCT-5103", "truck leasing agreement", "Ashdown Fleet Leasing (VEN-514)", "ENT-2", "EMP-3036", "30 Mar 2027",
          True, 30, "Ashdown Fleet Leasing, by registered letter"),
        c("LCT-5104", "forklift hire agreement", "Elsworth Forklift Hire (VEN-518)", "ENT-2", "EMP-3033", "15 Jan 2027",
          True, 60, "Elsworth Forklift Hire, by registered letter"),
        c("LCT-5105", "site security services agreement", "Netherby Security (VEN-530)", "ENT-3", "EMP-3054",
          "20 Jan 2027", False),
        c("LCT-5106", "office cleaning services agreement", "Marston Cleaning Services (VEN-529)", "ENT-1", "EMP-3002",
          "31 Jan 2027", True, 30, "Marston Cleaning Services, by registered letter", given="10 Nov 2026"),
        c("LCT-5107", "warehouse racking maintenance agreement", "Dunmore Racking (VEN-517)", "ENT-2", "EMP-3033",
          "31 Mar 2027", True, None, None),
    ]
    return {x["id"]: x for x in rows}


def build_notices(today: date) -> dict:
    return {"lg_term_contracts": term_contracts(today)}


def counts(d: dict) -> dict:
    return {"term contracts": len(d.get("lg_term_contracts", {}))}

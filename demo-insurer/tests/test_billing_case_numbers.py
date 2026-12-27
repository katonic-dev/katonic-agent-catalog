"""The numbers of the billing accounts: the build stops when two accounts have one number, two invoices have one number,
two delinquencies have one number or two accounts bill one policy, and the plain accounts are numbered after the highest
case number."""

from datetime import date
from pathlib import Path

import pytest

from conftest import TODAY
from insurer import seed_billing
from insurer.seed_billing import build_billing
from insurer.seed_policy import build_policies

DAY = date.fromisoformat(TODAY)


def build(monkeypatch, change):
    """Build billing with the case BA-9110 (POL-2012, annual, paid in full) changed by `change`, which is given the
    arguments of its row and the row as built, and gives the row to add."""
    as_built = seed_billing._account

    def row(today, policies, number, policy_id, *args, **kwargs):
        if number != 9110:
            return as_built(today, policies, number, policy_id, *args, **kwargs)
        return change(lambda n=number, p=policy_id: as_built(today, policies, n, p, *args, **kwargs))

    monkeypatch.setattr(seed_billing, "_account", row)
    return build_billing(DAY, build_policies(DAY))


def test_the_accounts_as_built_keep_their_numbers():
    built = build_billing(DAY, build_policies(DAY))
    accounts = built["bl_accounts"]
    assert list(accounts) == [f"BA-{n}" for n in range(9101, 9181)]
    assert accounts["BA-9113"]["billing_method"] == "agency_bill" and accounts["BA-9114"]["billing_method"] == "direct_bill"
    assert accounts["BA-9149"]["policy_id"] == "POL-2822"
    assert built["bl_invoices"]["INV-9149-13"]["for_endorsement"] == "END-2822-1"
    assert len({a["policy_id"] for a in accounts.values()}) == 80
    assert all(i["account_id"] == "BA-" + i["invoice_id"][4:8] for i in built["bl_invoices"].values())


def test_the_build_stops_when_two_accounts_have_one_number(monkeypatch):
    with pytest.raises(ValueError) as stop:
        build(monkeypatch, lambda row: row(n=9109))
    assert str(stop.value) == ("Account BA-9109 for POL-2012 has the number of the account already built for POL-2011. Every "
                               "account has a number of its own. A case is added before the loop that builds the plain "
                               "accounts, with the next number after the highest case number.")


def test_the_build_stops_when_two_accounts_bill_one_policy(monkeypatch):
    with pytest.raises(ValueError) as stop:
        build(monkeypatch, lambda row: row(p="POL-2011"))
    assert str(stop.value) == ("Account BA-9110 bills POL-2011, which account BA-9109 bills already. Every policy has one "
                               "billing account. A case is added before the loop that builds the plain accounts, on a policy "
                               "no other case bills.")



def test_the_build_stops_when_two_invoices_have_one_number(monkeypatch):
    def change(row):
        account, invoices, payments = row()
        return account, {"INV-9109-01": dict(invoices["INV-9110-01"], invoice_id="INV-9109-01")}, payments

    with pytest.raises(ValueError) as stop:
        build(monkeypatch, change)
    assert str(stop.value) == ("Invoice INV-9109-01 of account BA-9110 for POL-2012 has the number of an invoice already built "
                               "on account BA-9109. Every invoice has a number of its own: number it after the account it is on.")


def test_the_build_stops_when_two_delinquencies_have_one_number(monkeypatch):
    """A case copied with its delinquency number left as it was: DLQ-9302 of BA-9103 is given the number of DLQ-9301."""
    as_built = seed_billing._delinquency

    def numbered(today, number, *args, **kwargs):
        return as_built(today, 9301 if number == 9302 else number, *args, **kwargs)

    monkeypatch.setattr(seed_billing, "_delinquency", numbered)
    with pytest.raises(ValueError) as stop:
        build_billing(DAY, build_policies(DAY))
    assert str(stop.value) == ("Delinquency DLQ-9301 of account BA-9103 for POL-2005 has the number of the delinquency already "
                               "built on account BA-9102. Every delinquency has a number of its own: give it the next number "
                               "after the highest one.")


def test_the_plain_accounts_are_numbered_after_the_highest_case_number(monkeypatch):
    """A case numbered above the others is not written over by a plain account: the plain accounts start after it."""
    built = build(monkeypatch, lambda row: row(n=9120))
    accounts = built["bl_accounts"]
    cases = [f"BA-{n}" for n in (*range(9101, 9110), 9120, *range(9111, 9114))]   # in the order they are built
    assert list(accounts) == cases + [f"BA-{n}" for n in range(9121, 9188)]
    assert accounts["BA-9120"]["policy_id"] == "POL-2012" and accounts["BA-9120"]["payment_method"] == "bank_transfer"
    assert accounts["BA-9121"]["policy_id"] == "POL-2002"
    assert sorted(a["policy_id"] for a in accounts.values()) == sorted(build_policies(DAY))
    assert {i["account_id"] for i in built["bl_invoices"].values()} == set(accounts)
    assert all(i["account_id"] == "BA-" + i["invoice_id"][4:8] for i in built["bl_invoices"].values())


def test_the_guide_says_how_a_billing_case_is_added():
    guide = (Path(__file__).resolve().parent.parent / "docs" / "make-it-your-own.md").read_text(encoding="utf-8")
    row = next(line for line in guide.splitlines() if line.startswith("| Billing, customers, documents sent"))
    for words in ("`_account(...)`", "after the highest case number", '`billing_method="agency_bill"`',
                  '`method="broker_statement"`', "`broker_id=PLACED_BY[policy_id]`", "the keys of `PLACED_BY`",
                  "The build stops and names both", "two delinquencies have one number", "9311 for the first one you add",
                  "Those listed after it keep their number", "As a plain account, POL-2019 is always paid once a year (`ANNUAL_ONLY`)",
                  "a case on POL-2019 takes the plan its row gives", "BA-9119 on POL-2019", "BA-9149 on POL-2822",
                  "INV-9149-13", "BA-9151 to BA-9180", "the 67 plain accounts", "the 10 accounts with something past due",
                  "The general ledger posts every billing payment", "the count of journal entries"):
        assert words in row, words

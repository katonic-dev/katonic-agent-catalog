"""Who may decide what: the register of staff, the rules MTB-AUTH-01 to MTB-AUTH-10, the two reads of them, and what every
change that needs an authority shares (SCENARIOS.md, Who may decide)."""

import copy
import json
from datetime import date
from pathlib import Path

import pytest
from fastapi import HTTPException

from bank.seed import build_all
from bank.seed_authority import build_authority
from bank.systems.authority import credit_account, draft_named, find_staff, limit_for, names_id, require, signed, wrote
from conftest import H, TODAY

ROOT = Path(__file__).resolve().parent.parent
DATA = build_authority()
RULES = DATA["bank_authorities"]
OFFICER, LEAD, HEAD = "Caspian Thurlbeck", "Rowena Maddock-Pyle", "Auberon Leitch-Varley"


def get(client, path, expect=200, **params):
    r = client.get("/core" + path, headers=H, params=params or None)
    assert r.status_code == expect, (path, r.status_code, r.text[:300])
    return r.json()


def refusal(call, *args, status=409, **kw):
    with pytest.raises(HTTPException) as e:
        call(*args, **kw)
    assert e.value.status_code == status and e.value.detail.endswith("Nothing was changed."), e.value.detail
    return e.value.detail


# ---------------------------------------------------------------- the register and the rules

def test_every_name_and_id_of_the_register_is_one_person_and_every_role_of_a_rule_is_held():
    staff = DATA["bank_staff"].values()
    assert len(staff) == 23 and len({p["name"].casefold() for p in staff}) == 23
    roles = {p["role"] for p in staff}
    for rule in RULES.values():
        for row in rule["limits"]:
            assert {row["role"], *row["also"]} <= roles, rule["rule_id"]
    assert list(RULES) == [f"MTB-AUTH-{n:02d}" for n in range(1, 11)]


def test_the_limits_of_a_case_rise_and_the_last_has_none():
    for rule in RULES.values():
        for case in {r["case"] for r in rule["limits"]}:
            tops = [r["up_to"] for r in rule["limits"] if r["case"] == case]
            assert tops[-1] is None and None not in tops[:-1] and tops[:-1] == sorted(tops[:-1]), (rule["rule_id"], case)


def test_no_name_of_the_register_is_a_customer():
    data = build_all(date.fromisoformat(TODAY))
    assert not {p["name"] for p in data["bank_staff"].values()} & {c["name"] for c in data["customers"].values()}


@pytest.mark.parametrize("day", ["2026-11-24", "2027-02-28", "2028-02-29"])
def test_the_register_and_the_rules_are_the_same_on_every_date(day):
    data = build_all(date.fromisoformat(day))
    assert {k: data[k] for k in DATA} == DATA


# ---------------------------------------------------------------- the two reads

def test_the_staff_can_be_read_by_role_and_by_team(client):
    everyone = get(client, "/staff")
    assert everyone["count"] == 23 and everyone["read_on"] == TODAY
    assert set(everyone["items"][0]) == {"staff_id", "name", "role", "team", "rule_ids"}
    assert [p["name"] for p in get(client, "/staff", role="SERVICING OFFICER")["items"]] == ["Idony Fairweather-Croll", OFFICER]
    lending = get(client, "/staff", team="business lending")["items"]
    assert [(p["name"], p["rule_ids"]) for p in lending] == [("Corisande Halloway", ["MTB-AUTH-02", "MTB-AUTH-05"])]
    assert get(client, "/staff", role="Governor")["count"] == 0


def test_an_amount_names_the_role_that_is_needed(client):
    for amount, role, also in ((50.00, "Servicing officer", ["Servicing team lead", "Head of Retail Banking"]),
                               (50.01, "Servicing team lead", ["Head of Retail Banking"]),
                               (2000.00, "Servicing team lead", ["Head of Retail Banking"]), (2000.01, "Head of Retail Banking", []),
                               (1e300, "Head of Retail Banking", [])):
        item, = get(client, "/authorities", subject="refunds", amount=amount)["items"]
        needed, = item["needed"]
        assert item["rule_id"] == "MTB-AUTH-01" and (needed["role"], needed["also"]) == (role, also), amount
    credit, = get(client, "/authorities", subject="credit", amount=100000)["items"]
    assert {n["case"]: n["role"] for n in credit["needed"]} == {
        "personal_loan": "Credit Committee chair", "business_loan_small": "Business lending manager", "outside_a_ratio": "Credit Committee chair"}


def test_a_rule_without_limits_in_money_has_nothing_needed_for_an_amount(client):
    every = get(client, "/authorities", amount=10)["items"]
    assert len(every) == 10
    assert {r["rule_id"] for r in every if "needed" in r} == {"MTB-AUTH-01", "MTB-AUTH-03", "MTB-AUTH-05", "MTB-AUTH-09"}
    assert not any("needed" in r for r in get(client, "/authorities")["items"])


def test_a_subject_or_an_amount_the_bank_cannot_read_is_refused(client):
    said = get(client, "/authorities", expect=422, subject="write_offs")["detail"]
    assert all(r["subject"] in said for r in RULES.values())
    for amount in ("0", "-5", "NaN", "inf", "ten"):
        get(client, "/authorities", expect=422, subject="refunds", amount=amount)


def test_the_reads_change_nothing(client):
    get(client, "/staff")
    get(client, "/authorities", amount=75)
    assert client.get("/admin/changes", headers=H).json()["record_sets"] == {}


# ---------------------------------------------------------------- who may decide

def test_a_name_is_found_as_written_or_by_its_id_and_never_when_blank():
    for name in (LEAD, "rowena  maddock-pyle ", "Rowena\u00a0Maddock-Pyle", "\u200bRowena Maddock-Pyle", "stf-103"):
        assert find_staff(DATA, name)["staff_id"] == "STF-103", name
    for name in ("", " ", "\t", "\u00a0", "\u200b", "Rowena", "Servicing team lead", "Rowena Maddock-Pyle, Head of Retail Banking"):
        assert find_staff(DATA, name) is None, name


def test_the_authority_goes_by_the_register_and_a_limit_is_met_exactly():
    assert require(DATA, OFFICER, "MTB-AUTH-01", 50.00)["role"] == "Servicing officer"
    assert require(DATA, LEAD, "MTB-AUTH-01", 1070.00)["name"] == LEAD and require(DATA, HEAD, "MTB-AUTH-01", 1.00)["name"] == HEAD
    assert refusal(require, DATA, OFFICER, "MTB-AUTH-01", 1070.00) == (
        "A refund of USD 1,070.00 needs the Servicing team lead or the Head of Retail Banking under MTB-AUTH-01. Caspian Thurlbeck is on "
        "the register as Servicing officer. Nothing was changed.")
    refusal(require, DATA, OFFICER, "MTB-AUTH-01", 50.01)
    refusal(require, DATA, LEAD, "MTB-AUTH-01", 2000.01)
    assert "EUR 60.00" in refusal(require, DATA, OFFICER, "MTB-AUTH-01", 60, currency="EUR")
    assert "not on the bank's register" in refusal(require, DATA, "Servicing team lead", "MTB-AUTH-01", 10)


def test_a_case_goes_to_its_own_role():
    assert require(DATA, "Hesper Quarmby", "MTB-AUTH-02", case="person")
    assert "needs the Business lending manager" in refusal(require, DATA, "Hesper Quarmby", "MTB-AUTH-02", case="company")
    assert require(DATA, "R. Teague", "MTB-AUTH-07", case="medium")
    assert "needs the Head of Financial Crime" in refusal(require, DATA, "R. Teague", "MTB-AUTH-07", case="high")
    refusal(require, DATA, "Corisande Halloway", "MTB-AUTH-05", 90000, case="outside_a_ratio")


def test_a_case_or_an_amount_the_code_forgot_is_an_error_and_not_a_yes():
    with pytest.raises(ValueError):
        limit_for(RULES["MTB-AUTH-01"])
    with pytest.raises(ValueError):
        limit_for(RULES["MTB-AUTH-02"], case="ship")


@pytest.mark.parametrize("drafted_by", ["R. Teague", "Analyst R. Teague", "r. teague, monitoring", "STF-115", "_R. Teague_", "STF\u2011115"])
def test_the_person_who_wrote_the_draft_does_not_decide_it(drafted_by):
    assert "under MTB-AUTH-10" in refusal(require, DATA, "R. Teague", "MTB-AUTH-07", case="low", drafted_by=drafted_by)
    assert require(DATA, "M. Okonjo-Vale", "MTB-AUTH-07", case="low", drafted_by=drafted_by)


@pytest.mark.parametrize("dash", ["\u2010", "\u2011", "\u2013", "\u2212"])
def test_the_kind_of_dash_in_a_name_does_not_count(dash):
    name = f"M. Okonjo{dash}Vale"
    assert find_staff(DATA, name)["name"] == "M. Okonjo-Vale"
    assert "under MTB-AUTH-10" in refusal(require, DATA, "M. Okonjo-Vale", "MTB-AUTH-07", case="low", drafted_by=f"Analyst {name}")


@pytest.mark.parametrize("text, named", [
    ("CBK-5005", True), ("_CBK-5005_", True), ("**cbk-5005**", True), ("CBK\u20115005", True), ("CBK\u20135005.", True), ("CBK\u22125005", True),
    ("(CBK-5005)", True), ("CBK-5005\u2014which we lost", True), ("CBK-5005 - paid", True), ("CBK-\u200b5005", True),
    ("CBK-50051", False), ("XCBK-5005", False), ("CBK-5005-E1", False), ("CBK-5005\u2011E1", False), ("A-CBK-5005", False), ("CBK 5006", False), ("", False)])
def test_an_id_in_a_text_is_read_whole_and_however_it_is_written(text, named):
    assert names_id(text, "CTX-2004-016", "CBK-5005") is named


def test_a_draft_by_an_agent_or_by_a_like_name_is_somebody_elses():
    person = find_staff(DATA, "R. Teague")
    assert not any(wrote(person, x) for x in ("agent", "", "R. Teaguely", "XR. Teague"))


# ---------------------------------------------------------------- the draft, the signature and the money

def test_a_change_names_the_version_it_acts_on():
    holder = {"drafts": [{"version": 1, "x": "a"}, {"version": 2, "x": "b"}]}
    assert draft_named(holder, "drafts", 1, "refund claim on mandate DDM-4001")["x"] == "a"
    assert refusal(draft_named, holder, "drafts", 3, "refund claim on mandate DDM-4001") == (
        "There is no refund claim on mandate DDM-4001 with version 3. The versions on file: 1, 2. Nothing was changed.")
    for empty in (None, {}, {"drafts": []}):
        assert "No version is on file" in refusal(draft_named, empty, "drafts", 1, "refund claim on mandate DDM-4001")


def test_the_signature_carries_the_person_the_rule_and_the_banks_date(store):
    s = signed(store, find_staff(DATA, "stf-103"), "approved", "MTB-AUTH-01")
    assert s.pop("approved_at") and s == {"approved_by": LEAD, "staff_id": "STF-103", "role": "Servicing team lead",
                                          "authority": "MTB-AUTH-01", "approved_on": TODAY}


def test_money_paid_to_an_account_is_an_entry_and_the_same_rise_of_the_balance(client, store):
    before = store.data["accounts"]["ACC-1009-01"]["balance"]
    one = credit_account(store, "ACC-1009-01", 12.0, "fee_refund", "Refund of TXN-100901-0019")
    two = credit_account(store, "ACC-1009-01", 0.01, "refund", "One cent")
    assert (one["transaction_id"], two["transaction_id"]) == ("TXN-100901-R001", "TXN-100901-R002") and one["date"] == TODAY
    account = get(client, "/accounts/ACC-1009-01")
    assert account["balance"] == round(before + 12.01, 2)
    assert store.data["transactions"]["TXN-100901-R001"] == one
    fees = get(client, "/accounts/ACC-1009-01/fees")
    assert "TXN-100901-R001" in json.dumps(fees) and "TXN-100901-R002" not in json.dumps(fees), "a fee_refund is read as a refund of a fee"


def test_money_that_cannot_be_paid_changes_nothing(store):
    before = copy.deepcopy(store.data)
    refusal(credit_account, store, "ACC-9999-01", 12.0, "refund", "x", status=404)
    for amount in (0, 0.004, -12.0, float("nan"), float("inf")):
        refusal(credit_account, store, "ACC-1009-01", amount, "refund", "x")
    assert store.data == before and "redress" not in store.counters
    store.data["accounts"]["ACC-1009-01"]["status"] = "closed"
    assert "is closed" in refusal(credit_account, store, "ACC-1009-01", 12.0, "refund", "x")


# ---------------------------------------------------------------- the pages

def test_the_pages_name_every_rule_every_person_and_no_history():
    scenarios = (ROOT / "SCENARIOS.md").read_text(encoding="utf-8")
    section = scenarios.split("## Who may decide (system: core)")[1].split("\n## ")[0]
    for rule in RULES.values():
        assert rule["rule_id"] in section and f"`{rule['subject']}`" in section
    for person in DATA["bank_staff"].values():
        assert person["name"] in section, person["name"]
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "`list_bank_staff`" in readme and "`get_decision_authorities`" in readme
    assert chr(0x2014) not in json.dumps(DATA, ensure_ascii=False) + section

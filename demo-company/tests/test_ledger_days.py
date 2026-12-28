"""Ledger on other company dates: each case is placed on a working day or a month end, so it keeps the answer it has on
30 Nov 2026, and no record is dated after the company date."""
import re
from datetime import date, timedelta
from pathlib import Path

import pytest

from company_demo.seed import build_all
from company_demo.seed_common import is_working_day
from company_demo.seed_ledger import build_ledger
from company_demo.seed_ledger_days import last_day, last_month_closed, period_whose_window_holds, working_day_of
from company_demo.seed_ledger_intercompany import build_intercompany
from company_demo.seed_ledger_journals import build_journals
from conftest import H

PINNED = date(2026, 11, 30)
# a holiday, week ends, the first days of a month and of a year, the last days of a month, 29 Feb and a plain day
DAYS = [date(2026, 12, 25), date(2027, 1, 1), date(2027, 1, 2), date(2027, 1, 10), date(2027, 2, 28), date(2027, 3, 9), date(2027, 5, 3),
        date(2027, 7, 6), date(2027, 8, 31), date(2028, 2, 29), date(2028, 6, 21), date(2028, 11, 7), date(2028, 12, 31)]


EVERY_DAY = [date(2026, 12, 25) + timedelta(days=n) for n in range((date(2028, 12, 31) - date(2026, 12, 25)).days + 1)]


def back(today, k):
    n = today.year * 12 + today.month - 1 - k
    return f"{n // 12}-{n % 12 + 1:02d}"


def answers(client, store, today):
    def read(path):
        r = client.get("/ledger" + path, headers=H)
        assert r.status_code == 200, (today, path, r.text)
        return r.json()["added_by_the_company"]

    def rows(a, named=False):
        return [a["proposal_the_rules_give"]] + [(x["item"] if named else "", x["standing"]) for x in a["rule_measures"]]

    out = {j: rows(read(f"/journals/{j}/review")) for j in store.data["gl_journals"]}
    for line in ("BSL-8201", "BSL-8211", "BSL-8221", "BSL-8232", "BSL-8241", "BSL-8251"):
        x = store.data["gl_statement_lines"][line]
        out[line] = rows(read(f"/bank-accounts/{x['account']}/reconciliation?statement_date={x['date']}"), named=True)
    for acct in (1010, 1015, 1030, 1035, 1040):
        out[f"the latest statement of {acct}"] = rows(read(f"/bank-accounts/{acct}/reconciliation"), named=True)
    for k in range(1, 7):
        a = read(f"/intercompany/reconciliation?month={back(today, k)}")
        out[f"intercompany {k}"] = [*rows(a), *(x["facts"].get("unexplained_cell") for x in a["rule_measures"])]
    for k in range(1, 6):
        if back(today, k) != period_whose_window_holds(today):  # the open month's answer depends on the day of the window
            out[f"close {k}"] = rows(read(f"/close-checklists/review?month={back(today, k)}"), named=True)
    return out


@pytest.fixture(scope="module")
def on_the_pinned_date():
    from fastapi.testclient import TestClient
    from company_demo.app import create_app
    from conftest import make_env
    app = create_app(make_env())
    return answers(TestClient(app), app.state.ctx.store, PINNED)


def test_each_case_keeps_its_answer_on_other_company_dates(client, store, on_the_pinned_date):
    for today in DAYS:
        store.settings.company_today, store.data = today, build_all(today)
        for case, answer in answers(client, store, today).items():
            assert answer == on_the_pinned_date[case], (today.isoformat(), case)


@pytest.mark.parametrize("today", [date(2026, 12, 25), date(2026, 12, 26), date(2027, 1, 2)] + [
    date(2026, 12, 25) + timedelta(days=17 * n) for n in range(1, 44)], ids=str)
def test_the_records_stand_on_days_that_can_be(today):
    d, now = build_ledger(today), today.isoformat()
    for s in d["gl_statements"].values():
        assert is_working_day(date.fromisoformat(s["date"])) and s["date"] < now, s["id"]
        assert s["date"] < s["received_at"][:10] <= now, s["id"]
    for x in d["gl_statement_lines"].values():
        assert x["id"] in d["gl_statements"][f"ST-{x['account']}-{x['date']}"]["line_ids"], x["id"]
    for j in d["gl_journals"].values():
        assert max(j["posting_date"], j["entered_at"][:10], j["approved_at"][:10]) <= now, j["id"]
        assert j["entered_at"] <= j["approved_at"], j["id"]
        assert is_working_day(date.fromisoformat(j["approved_at"][:10])), j["id"]
        assert is_working_day(date.fromisoformat(j["entered_at"][:10])) or j["id"] in ("JE-8101", "JE-8104"), j["id"]
        if j["id"] >= "JE-8115" and j["posting_date"] != now:
            assert is_working_day(date.fromisoformat(j["posting_date"])), j["id"]
    for x in d["gl_close_tasks"].values():
        assert all((t["done_at"] or "")[:10] <= now for t in x["tasks"]), x["period"]
    lock = d["gl_lock_dates"]
    for x in lock.values():
        assert (date.fromisoformat(x["date"]) + timedelta(days=1)).day == 1, x
        assert x["date"] < x["set_at"][:10] <= now, x
    assert lock["year"]["date"][5:] == "12-31" and int(lock["tax"]["date"][5:7]) % 3 == 0
    closed = d["gl_close_tasks"][f"CLK-{lock['month']['date'][:7]}"]["tasks"][-1]
    assert closed["state"] == "done" and closed["done_at"] == lock["month"]["set_at"]


def off(day):
    return not is_working_day(date.fromisoformat(day[:10]))


def names(ids):
    ids = sorted(ids)
    return ", ".join(ids[:-1]) + " and " + ids[-1]


def dates_in(x, field=""):
    """Every date a record holds, with the name of its field."""
    if isinstance(x, dict):
        for k, v in x.items():
            yield from dates_in(v, k)
    elif isinstance(x, list):
        for v in x:
            yield from dates_in(v, field)
    elif isinstance(x, str) and re.fullmatch(r"\d{4}-\d\d-\d\d(T.*)?", x):
        yield field, x[:10]


def test_the_page_names_every_journal_with_a_date_on_a_day_off():
    """The names are worked out from the journals of every company date; the page's sentences must hold just those."""
    entered, on_the_company_date, at_a_month_end, all_ids = set(), None, None, set()
    early, others_off = set(), set()
    for today in EVERY_DAY:
        now = today.isoformat()
        journals = {**build_journals(today), **build_intercompany(today)["journals"]}
        all_ids |= set(journals)
        entered |= {i for i, j in journals.items() if off(j["entered_at"])}
        for i, j in journals.items():
            assert not off(j["approved_at"]), (now, i)
            assert not any(off(day) for part in ("delegation", "note") for _, day in dates_in(j.get(part))), (now, i)
        posted = {i: j["posting_date"] for i, j in journals.items()}
        same = {i for i, day in posted.items() if day == now}
        ends = {i for i, day in posted.items() if day == last_day(last_month_closed(today)).isoformat()}
        on_the_company_date = same if on_the_company_date is None else on_the_company_date & same
        at_a_month_end = ends if at_a_month_end is None else at_a_month_end & ends
        if now <= working_day_of(back(today, 1), "WD2"):
            assert {"JE-8132", "JE-8134"} <= same, now
        else:
            assert not {"JE-8132", "JE-8134"} & same, now
        early |= same
        others_off |= {i for i, day in posted.items() if off(day)}
    early -= on_the_company_date
    assert early == {"JE-8132", "JE-8134"}
    assert others_off == on_the_company_date | early | at_a_month_end
    page = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
    for sentence in (
            f"Every journal is approved on a working day. Every journal is entered on a working day but {names(entered)}, ",
            f"{names(on_the_company_date)} have the company date as posting date, whatever day it is, and so has each journal "
            "that arrives.",
            "JE-8132, with its bank ledger item, and JE-8134 have it up to and on the second working day of a month.",
            f"{names(at_a_month_end)} have the last day of a month as posting date. Every other journal has a working "
            "day as posting date."):
        assert sentence in page, sentence


def test_the_page_names_the_other_records_with_a_date_on_a_day_off():
    can_be_off = set()
    for today in EVERY_DAY[::17] + DAYS:
        d, now = build_ledger(today), today.isoformat()
        for name in ("gl_statements", "gl_statement_lines", "gl_ledger_items", "gl_matches", "gl_close_tasks", "gl_lock_dates",
                     "gl_accrual_worksheets", "gl_capital_invoices", "gl_cash_forecasts"):
            for rid, x in d[name].items():
                for field, day in dates_in(x):
                    if not off(day) or date.fromisoformat(day) == last_day(day[:7]) and name in ("gl_close_tasks", "gl_lock_dates"):
                        continue
                    if name == "gl_statements":
                        assert field == "received_at" and day == now, (now, rid, field)
                    elif name == "gl_ledger_items":
                        assert x["journal_id"] == "JE-8132" and day == now, (now, rid, field)
                    else:
                        can_be_off.add((name, field))
        last = max(s["date"] for s in d["gl_statements"].values())
        assert {s["received_at"] for s in d["gl_statements"].values() if s["date"] == last} == {f"{now}T06:00"}
        open_month = back(today, 1) if now <= working_day_of(back(today, 1), "WD5") else now[:7]
        assert max(x["period"] for x in d["gl_close_tasks"].values()) == open_month == period_whose_window_holds(today), now
    can_be_off -= {("gl_accrual_worksheets", "month_end")}
    assert can_be_off == {("gl_accrual_worksheets", "received_on"), ("gl_accrual_worksheets", "confirmed_on"),
                          ("gl_capital_invoices", "invoice_date"), ("gl_cash_forecasts", "due_date")}
    page = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
    for sentence in (
            "Every bank statement is of a working day. The last one before the company date is received by 06:00 on the company "
            "date, whatever day it is.",
            "The receipts and confirmations of the accrual worksheets, the dates of the capital invoices and the due dates of "
            "the cash forecasts can be days off too.",
            "Up to and on the fifth working day of a month the close of the month before is still open"):
        assert sentence in page, sentence


def test_a_journal_that_arrives_on_a_day_off(client, store):
    today = store.settings.company_today = date(2027, 1, 2)
    store.data = build_all(today)
    held = set(store.data["gl_journals"])
    for _ in range(3):
        client.post("/admin/simulate/manual-journal", headers=H)
    new = [j for i, j in store.data["gl_journals"].items() if i not in held]
    assert len(new) == 3 and {j["posting_date"] for j in new} == {"2027-01-02"}
    assert not any(off(j[k]) for j in new for k in ("entered_at", "approved_at"))


def test_the_open_month_in_the_first_working_days_of_the_next(client, store):
    store.settings.company_today = date(2027, 1, 4)
    store.data = build_all(date(2027, 1, 4))
    out = client.get("/ledger/close-checklists/review", headers=H).json()
    assert out["month"] == "2026-12" and store.data["gl_lock_dates"]["month"]["date"] == "2026-11-30"
    r = client.get("/ledger/close-checklists/review?month=2027-01", headers=H)
    assert r.status_code == 404 and "opens" in r.json()["detail"], r.text


def test_the_arrivals_pass_over_the_ids_that_are_not_held(client, store):
    for _ in range(31):
        client.post("/admin/simulate/manual-journal", headers=H)
        client.post("/admin/simulate/payroll-change-submitted", headers=H)
    assert {"JE-8198", "JE-8200"} <= set(store.data["gl_journals"]) and "JE-8199" not in store.data["gl_journals"]
    assert {"PCH-6198", "PCH-6200"} <= set(store.data["py_payroll_changes"]) and "PCH-6199" not in store.data["py_payroll_changes"]

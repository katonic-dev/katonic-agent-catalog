"""The identity system where no one agent's tests look: arrivals that agree with the directory, and dates that hold on
every company date.
"""
from datetime import date, timedelta

from company_it import seed_identity_joiners
from company_it.seed import build_all
from company_it.seed_common import working_days_after
from company_it.seed_identity import accounts
from company_it.seed_register import build_register
from conftest import H, TODAY

DAY = date.fromisoformat(TODAY)


def test_an_arrived_joiner_request_names_the_accounts_the_directory_holds(client):
    for arrived, seeded in (("JNR-6901", "JNR-6105"), ("JNR-6902", "JNR-6106"), ("JNR-6903", "JNR-6103")):
        assert client.post("/admin/simulate/joiner-request", headers=H).json()["item_id"] == arrived
        new, first = (client.get(f"/identity/joiner-requests/{rid}/review", headers=H).json() for rid in (arrived, seeded))
        for field in ("employee_id", "hiring_manager_id", "account_id", "earlier_account_id"):
            assert new[field] == first[field], (arrived, field)
        standing, was = (r["added_by_the_company"]["standing_by_item"] for r in (new, first))
        assert (standing["IT-JN-1"], standing["IT-JN-5"]) == (was["IT-JN-1"], was["IT-JN-5"]), arrived
        assert new["devices_set_aside"] == []


def test_the_account_on_the_limit_is_made_five_working_days_before_the_start_on_every_date():
    for n in range(800):
        day = DAY + timedelta(days=n)
        held = seed_identity_joiners.build(day)
        made = held["id_accounts_joiners"]["USR-3131"]["created_on"]
        start = build_register(day)["rg_employees"]["EMP-3131"]["start_date"]
        assert working_days_after(made, start) == 5 and made <= day.isoformat(), day
        assert made >= held["id_joiner_requests"]["JNR-6103"]["received_at"][:10], day


def test_no_password_is_set_before_its_account_is_made():
    for day in (DAY, date(2027, 3, 2), date(2028, 2, 29)):
        early = [a["id"] for a in accounts(build_all(day))
                 if a.get("created_on") and a.get("password_last_set") and a["password_last_set"] < a["created_on"]]
        assert not early, (day, early)

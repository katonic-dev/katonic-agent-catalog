"""Customer, part 2: accounts proposed for disconnection for arrears, and the protection rules DR-1 to DR-4.

A proposal names the account holder, the premises, the arrears, the notices sent and the proposed date, and carries what
the customer system holds on the protections: whether the premises is registered for life support (or that the register
has not answered yet), any payment arrangement with the instalments missed, and any dispute on the arrears. Nothing here
disconnects anyone, sends a notice or changes an account.

Every customer named here is simulated.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago, d_ahead, long_time

RULES = [  # id, title, what is checked
    ("DR-1", "No disconnection of a premises registered for life support",
     "A premises registered for life support is protected. Where the register has not answered, it cannot be told."),
    ("DR-2", "No disconnection while a payment arrangement is kept",
     "An arrangement with no instalment missed is protected. An arrangement with an instalment missed is broken and protects nothing."),
    ("DR-3", "No disconnection while the arrears are in dispute",
     "An open dispute on the arrears is protected. A closed dispute protects nothing."),
    ("DR-4", "A reminder and a final notice, the final notice at least 14 days before",
     "A reminder and a final notice were sent, and the final notice at least 14 days before the proposed date."),
]
NOTICE_DAYS = 14


def _proposal(today, pid, holder, premises, service, arrears, arrears_days, reminder_days, final_days, in_days, *,
              life_support=False, arrangement=None, dispute=None):
    notices = []
    if reminder_days is not None:
        notices.append({"kind": "reminder", "sent_on": d_ago(today, reminder_days)})
    if final_days is not None:
        notices.append({"kind": "final notice", "sent_on": d_ago(today, final_days)})
    return {"id": pid, "status": "proposed", "account_holder": holder, "premises": premises, "service": service,
            "customer_class": "residential", "arrears_usd": arrears, "arrears_since": d_ago(today, arrears_days),
            "proposed_on": d_ago(today, 1), "proposed_disconnection_date": d_ahead(today, in_days), "notices": notices,
            "life_support_registered": life_support,
            "payment_arrangement": None if arrangement is None else {"agreed_on": d_ago(today, arrangement[0]),
                                                                       "instalments_due": arrangement[1], "instalments_missed": arrangement[2]},
            "dispute": None if dispute is None else {"opened_on": d_ago(today, dispute[0]), "status": dispute[1], "about": dispute[2]}}


def build_customer_disconnection(today: date) -> dict:
    rows = [
        _proposal(today, "DCN-4101", "Harlan Petch", "44 Tanner Row, Marlow Reach", "electricity", 412.60, 120, 40, 25, 3,
                  arrangement=(90, 4, 2)),
        _proposal(today, "DCN-4102", "Wenna Coyle", "12 Ferry Lane, Port Ilvane", "electricity", 288.15, 100, 38, 21, 3, life_support=True),
        _proposal(today, "DCN-4103", "Olan Breck", "7 Lockgate, Marlow Reach", "electricity", 530.00, 110, 42, 24, 3,
                  dispute=(9, "open", "an estimated bill the customer says was read wrongly")),
        _proposal(today, "DCN-4104", "Petra Lusk", "19 Orchard Gate, Tallowby", "water", 176.40, 95, 30, 8, 3),
        _proposal(today, "DCN-4105", "Ansel Moye", "5 Beacon Hill, Port Ilvane", "electricity", 342.75, 105, 39, 22, 3, life_support=None),
    ]
    rules = {i: {"id": i, "title": t, "what_is_checked": w} for i, t, w in RULES}
    return {"cu_disconnection_proposals": {r["id"]: r for r in rows}, "cu_disconnection_rules": rules}


def counts(d: dict) -> dict:
    return {"disconnection proposals": len(d.get("cu_disconnection_proposals", {}))}


def _register_answer(store, n: int) -> tuple[str, str]:
    """The life support register answers for DCN-4105: the premises is not registered. Sent again, the answer is the same."""
    p = store.data["cu_disconnection_proposals"]["DCN-4105"]
    when = at(store.settings.utility_today, 0, "09:10")
    p["life_support_registered"] = False
    answers = p.setdefault("register_answers", [])
    answers.append({"answer": len(answers) + 1, "answered_at": when, "answered_by": "the life support register", "registered": False})
    return p["id"], (f"The life support register answered for disconnection proposal {p['id']} on {long_time(when)}: {p['premises']} "
                     "is not registered for life support.")


# The arrivals of this part: kind -> maker. seed_customer lists them with its own.
EVENTS = {"register-answer": _register_answer}

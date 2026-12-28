"""Ledger, part 3: the intercompany balances IC-<period>-<pair> at each month end from May to October of the company year,
the intercompany journals JE-8131 to JE-8145 with their links, and the intercompany rules IR-1 to IR-7.

Cases (agent 3): the six months before the company's month. A month is counted back
from the company date's month, so the six months move with the date, and each journal is dated from the month end of the
balance it explains (seed_ledger_days.intercompany_days), so each month keeps its answer. The rates the currency charges are translated at
are the ledger's (seed_ledger_journals.build_rates).
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import at, d_ago
from .seed_ledger_days import ago, intercompany_days, last_working_day, month_back
from .seed_ledger_journals import doc, journal, line

IR_RULES = [
    ("IR-1", "For each pair, the balance each entity holds on the other at the month end: the receivable on 1200 in one "
             "entity, the payable on 2200 in the other. The difference is the larger less the smaller, given with the side "
             "that is higher. The system works it out."),
    ("IR-2", "In transit: a settlement that the paying entity posted on or before the month end and its bank shows leaving "
             "on or before the month end, and that the receiving entity posted after it. It explains its amount."),
    ("IR-3", "Booked in a different month: a charge whose two linked journals post in different months. It explains its "
             "amount. A settlement is never this item."),
    ("IR-4", "Currency difference: a charge in a foreign currency, translated by each entity at the system's rate on its own "
             "posting date. The system works out the difference: the amount in the foreign currency times the difference "
             "between the two rates, to the cent. It explains that amount."),
    ("IR-5", "Unexplained: the difference less the items of IR-2 to IR-4, with its side. At most USD 100.00 is within the "
             "tolerance; exactly USD 100.00 is within it. A larger amount is an unexplained difference."),
    ("IR-6", "Each journal on 1200 or 2200 carries a link to its other side. A journal with no link is named as a control "
             "point, in a row of its own. It explains nothing."),
    ("IR-7", "Where two records give different facts about an item, both stand, and the system works the pair out each way. "
             "These rules cover settlements, charges and currency. A charge one entity disputes and has not booked, or any "
             "other item: the rules hold nothing."),
]
PAIRS = {"12": ("ENT-1", "ENT-2"), "13": ("ENT-1", "ENT-3"), "23": ("ENT-2", "ENT-3")}  # receivable side, payable side
TOLERANCE = 100.00

# months back from the company's month -> pair -> (the receivable side's balance on 1200, the payable side's on 2200)
BALANCES = {
    1: {"12": (214350.00, 148790.00), "13": (96240.50, 96240.50), "23": (58915.00, 57995.00)},
    2: {"12": (175620.00, 175620.00), "13": (81300.00, 90150.00), "23": (42180.00, 42030.00)},
    3: {"12": (230500.00, 170500.00), "13": (88120.00, 88120.00), "23": (27450.00, 27450.00)},
    4: {"12": (158300.00, 158300.00), "13": (112600.00, 94000.00), "23": (29875.00, 29875.00)},
    5: {"12": (164880.00, 164880.00), "13": (77415.25, 77415.25), "23": (31060.00, 31060.00)},
    6: {"12": (149200.00, 149200.00), "13": (70350.00, 69100.00), "23": (25600.00, 25600.00)},
}
FIRST_MONTH_BACK = 6


def _ic(jid, entity, kind, text, day, pair, lines, link, today, *, bank_line=None, foreign=None, note=None,
        prep="EMP-3151", appr="EMP-3011"):
    worked = ago(today, last_working_day(today - timedelta(days=day)))  # the day itself, except where the day is ahead of WD1
    j = journal(jid, entity, kind, text, day, (prep, worked, "10:30"), (appr, worked, "14:00"), lines,
                [doc(f"ICN-{jid[3:]}", "intercompany notice", sum(x["debit"] for x in lines), text)], state="posted",
                today=today)
    j.update({"pair": pair, "link": link, "bank_line_id": bank_line, "foreign_amount": foreign, "note": note})
    return j


def build_intercompany(today: date) -> dict:
    on = {name: ago(today, day) for name, day in intercompany_days(today).items()}
    j = {}
    j["JE-8131"] = _ic("JE-8131", "ENT-2", "settlement", "settle the balance due to Tarnwell Manufacturing", on["JE-8131"], "12",
                       [line(1, "2200", 45000.00, text="intercompany payable, ENT-1"),
                        line(2, "1030", credit=45000.00, text="operating account")], "JE-8132", today, bank_line="BSL-8263")
    j["JE-8132"] = _ic("JE-8132", "ENT-1", "settlement", "receive the settlement from Tarnwell Distribution", on["JE-8132"], "12",
                       [line(1, "1015", 45000.00, text="receipts account"),
                        line(2, "1200", credit=45000.00, text="intercompany receivable, ENT-2")], "JE-8131", today,
                       bank_line="BSL-8264" if on["JE-8132"] else None)  # no statement holds the company date's lines
    j["JE-8133"] = _ic("JE-8133", "ENT-1", "charge", "finished goods transfer to Tarnwell Distribution", on["JE-8133"], "12",
                       [line(1, "1200", 20460.00, text="intercompany receivable, ENT-2"),
                        line(2, "4000", credit=20460.00, text="sales")], "JE-8134", today)
    j["JE-8134"] = _ic("JE-8134", "ENT-2", "charge", "finished goods from Tarnwell Manufacturing", on["JE-8134"], "12",
                       [line(1, "1500", 20460.00, text="inventory"),
                        line(2, "2200", credit=20460.00, text="intercompany payable, ENT-1")], "JE-8133", today)
    j["JE-8135"] = _ic("JE-8135", "ENT-2", "charge",
                       "test instruments from Castleton Instruments (VEN-540) recharged at cost to Tarnwell Services", on["JE-8135"],
                       "23", [line(1, "1200", 19600.00, text="intercompany receivable, ENT-3"),
                              line(2, "1500", credit=19600.00, text="inventory")], "JE-8136", today,
                       foreign={"currency": "OSM", "amount": 80000.00})
    j["JE-8136"] = _ic("JE-8136", "ENT-3", "charge", "test instruments recharged at cost by Tarnwell Distribution", on["JE-8136"], "23",
                       [line(1, "5000", 19280.00, cc="CC-125", text="cost of sales"),
                        line(2, "2200", credit=19280.00, text="intercompany payable, ENT-2")], "JE-8135", today,
                       foreign={"currency": "OSM", "amount": 80000.00})
    j["JE-8137"] = _ic("JE-8137", "ENT-3", "charge", "installation materials from Tarnwell Manufacturing", on["JE-8137"], "13",
                       [line(1, "5000", 8850.00, cc="CC-123", text="cost of sales"),
                        line(2, "2200", credit=8850.00, text="intercompany payable, ENT-1")], "JE-8138", today)
    j["JE-8138"] = _ic("JE-8138", "ENT-1", "charge", "installation materials to Tarnwell Services", on["JE-8138"], "13",
                       [line(1, "1200", 8850.00, text="intercompany receivable, ENT-3"),
                        line(2, "4000", credit=8850.00, text="sales")], "JE-8137", today)
    j["JE-8139"] = _ic("JE-8139", "ENT-2", "charge", "spare instruments recharged at cost to Tarnwell Services", on["JE-8139"], "23",
                       [line(1, "1200", 12400.00, text="intercompany receivable, ENT-3"),
                        line(2, "1500", credit=12400.00, text="inventory")], "JE-8140", today,
                       foreign={"currency": "OSM", "amount": 50000.00})
    j["JE-8140"] = _ic("JE-8140", "ENT-3", "charge", "spare instruments recharged at cost by Tarnwell Distribution", on["JE-8140"], "23",
                       [line(1, "5000", 12250.00, cc="CC-125", text="cost of sales"),
                        line(2, "2200", credit=12250.00, text="intercompany payable, ENT-2")], "JE-8139", today,
                       foreign={"currency": "OSM", "amount": 50000.00})
    j["JE-8141"] = _ic("JE-8141", "ENT-2", "settlement", "settle the balance due to Tarnwell Manufacturing", on["JE-8141"], "12",
                       [line(1, "2200", 60000.00, text="intercompany payable, ENT-1"),
                        line(2, "1030", credit=60000.00, text="operating account")], "JE-8142", today, bank_line="BSL-8261")
    j["JE-8142"] = _ic("JE-8142", "ENT-1", "settlement", "receive the settlement from Tarnwell Distribution", on["JE-8142"], "12",
                       [line(1, "1015", 60000.00, text="receipts account"),
                        line(2, "1200", credit=60000.00, text="intercompany receivable, ENT-2")], "JE-8141", today,
                       bank_line="BSL-8262")
    j["JE-8143"] = _ic("JE-8143", "ENT-1", "charge", "IT cost recharge to Tarnwell Services", on["JE-8143"], "13",
                       [line(1, "1200", 18600.00, text="intercompany receivable, ENT-3"),
                        line(2, "6550", credit=18600.00, cc="CC-105", text="software licences")], None, today,
                       note={"text": "allocation key not agreed; not booked", "recorded_by": "EMP-3046",
                             "recorded_at": at(today, on["the note on JE-8143"], "11:40"), "entity_id": "ENT-3", "disputes_the_charge": True})
    j["JE-8145"] = _ic("JE-8145", "ENT-3", "correction", "correction", on["JE-8145"], "13",
                       [line(1, "2200", 1250.00, text="intercompany payable, ENT-1"),
                        line(2, "2900", credit=1250.00, text="suspense")], None, today)
    balances = {}
    for k, pairs in BALANCES.items():
        period = month_back(today, k)
        for pair, (recv, pay) in pairs.items():
            r_ent, p_ent = PAIRS[pair]
            iid = f"IC-{period}-{pair}"
            balances[iid] = {"id": iid, "period": period, "pair": pair, "receivable_entity": r_ent,
                             "payable_entity": p_ent, "receivable_balance_1200": recv, "payable_balance_2200": pay}
    return {"journals": j, "gl_intercompany": balances,
            "gl_intercompany_rules": {rid: {"id": rid, "text": text} for rid, text in IR_RULES}}


__all__ = ["IR_RULES", "PAIRS", "TOLERANCE", "month_back", "build_intercompany", "FIRST_MONTH_BACK", "d_ago"]

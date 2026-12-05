"""Legal, group 2 (legal/spec/02-matters.md): matters with their files and budgets, review batches with the lawyer list,
outside counsel engagements and the firms' invoices, with the rules DF-, PV-, BG- and MB-. Everything is simulated: no
court, tribunal, law firm or party here is real."""

from __future__ import annotations

from datetime import date

from .seed_legal_common import DISPUTES, GENERAL, PARALEGAL, w, wt

DF_RULES = [
    ("DF-1", "The summary covers an open dispute matter and reads its file only: the claim, the issues the pleadings name, "
             "each deadline the orders set, the hearings and the letters."),
    ("DF-2", "A deadline of an order for the company is done when a document of the file records compliance on or before "
             "it; missed when its date is before today and none does; due soon when its date is on or after today and on "
             "or before today plus 14 days (exactly 14 days ahead is due soon); on track when later."),
    ("DF-3", "A deadline for the other side is listed for information, marked other side."),
    ("DF-4", "The next hearing is the earliest hearing on or after today, with its days ahead. With none listed, nothing "
             "found."),
    ("DF-5", "An open point is a letter from the other side that asks for a reply and has none: awaiting reply, with the "
             "days since it was received."),
    ("DF-6", "Where two documents give a different date for the same deadline or hearing, both stand, and the system works "
             "out the days each way."),
    ("DF-7", "A document marked privileged that the correspondence log shows as sent to anyone outside the company and its "
             "lawyers is a control point in a row of its own. It names no motive."),
    ("DF-8", "A direction that gives no date (within a reasonable time): the rules hold nothing on it."),
    ("DF-9", "The summary states what the file holds; it gives no view on the merits."),
]
PV_RULES = [
    ("PV-1", "Each document of a batch is checked against the lawyer list: the company's in-house lawyers, and the email "
             "domains of the firms engaged on the company's matters."),
    ("PV-2", "A document is flagged for a lawyer's review when a lawyer of the list is its author or a recipient, or when "
             "it is marked privileged; each reason is named. A document marked privileged with no lawyer is flagged too."),
    ("PV-3", "A document with neither is not flagged. Whether it is released is still the lawyer's decision."),
    ("PV-4", "A flagged document with a recipient outside the company and the lawyer list is shared outside, with the "
             "recipient's domain named. The lawyer weighs it."),
    ("PV-5", "A flagged document already produced to the other side in an earlier production is a control point in a row "
             "of its own. It names no motive."),
    ("PV-6", "Where the document's record and its header give a different author, both stand, and the system works out the "
             "flags each way."),
    ("PV-7", "A recipient at a personal address (not the company's, not a firm's, not the other side's): the rules hold "
             "nothing on it."),
    ("PV-8", "A batch still being collected is not checked."),
    ("PV-9", "The check names authors, recipients, dates, titles and reasons only, never a document's contents."),
]
BG_RULES = [
    ("BG-1", "Each time entry is billed at the engagement's rate for the timekeeper's grade. Above it, the difference times "
             "the hours is an overcharge, reduced."),
    ("BG-2", "One timekeeper bills at most 8.0 hours a day on the matter. Hours above are reduced at the agreed rate; "
             "exactly 8.0 hours is within."),
    ("BG-3", "Training, file opening and the firm's own billing work are not chargeable, and are reduced."),
    ("BG-4", "An expense above USD 500.00 needs the responsible lawyer's prior approval on record; without it, it is "
             "reduced. An expense of exactly USD 500.00 needs none."),
    ("BG-5", "The fees invoiced on the engagement to date, this invoice included, against the engagement's fees estimate: "
             "above it is over the cap, with the amount above and the percent."),
    ("BG-6", "The invoice's stated total against the sum of its entries, expenses and charges: different, both stand, and "
             "the amount the rules give is worked out each way."),
    ("BG-7", "An entry billed on an earlier invoice of the same engagement (the same grade, date, hours and task) is a "
             "possible duplicate: a control point in a row of its own. It names no motive."),
    ("BG-8", "A charge of a kind the engagement and these guidelines do not hold (a success fee): the rules hold nothing on "
             "it; it is left out of the fees to date."),
    ("BG-9", "The amount the rules give is the stated total less the reductions of BG-1 to BG-4. The responsible lawyer "
             "approves an amount for payment; finance pays."),
]
MB_RULES = [
    ("MB-1", "A report covers an open matter with a budget, for a month that has ended."),
    ("MB-2", "The spend is the fees, expenses and charges of every outside counsel invoice on the matter dated on or before "
             "the month's last day, by the phase each entry names, whether approved or not; the month's spend is that of "
             "the invoices dated in the month."),
    ("MB-3", "A phase is within when its spend is below 80.0% of its budget, near from 80.0% up to and including 100.0%, "
             "and over above 100.0%. Exactly 80.0% is near; exactly 100.0% is near, not over."),
    ("MB-4", "The matter's total is measured the same way against the total budget."),
    ("MB-5", "Where the matter's budget record and the engagement's fees estimate give a different total, both stand, and "
             "the total is worked out each way."),
    ("MB-6", "An invoice on the matter from a firm with no engagement on it is a control point in a row of its own; its "
             "spend is counted and named."),
    ("MB-7", "Spend in a phase the budget does not hold: the rules hold nothing on it; it is counted in the total."),
    ("MB-8", "A month not ended, or a matter with no budget, is not reported."),
]
RULES = DF_RULES + PV_RULES + BG_RULES + MB_RULES

RATES = {"partner": 500.00, "senior associate": 400.00, "associate": 250.00, "paralegal": 125.00}
COURT = "the Commercial Court of Meridia"
CENTRE = "the Meridia Arbitration Centre"
FOUR = ("pleadings", "disclosure", "witness statements", "trial")


def doc(mid, n, kind, title, day, author, **more):
    return {"id": f"{mid}-D{n}", "kind": kind, "title": title, "date": day, "author": author, "privileged": False, **more}


def direction(did, what, party, due=None, words=None, complied_by=None):
    return {"id": did, "what": what, "party": party, "due": due, "words": words, "complied_by": complied_by}


def matters(today: date) -> dict:
    W = lambda s: w(today, s)  # noqa: E731
    m = {}

    def add(mid, **rec):
        m[mid] = {"id": mid, "state": "open", "responsible_lawyer_id": DISPUTES, "budget": None, "file": [],
                  "correspondence_log": [], "issues": [], **rec}

    add("MAT-4401", kind="dispute", title="Tarnwell Distribution v Caddow Plant Hire", entity_id="ENT-2",
        company_side="claimant", other_side="Caddow Plant Hire", other_side_domain="caddow-plant.example",
        amount_claimed=84000.00, claim="Tarnwell Distribution claims USD 84,000.00 for racking damaged by a hired lift truck.",
        forum=COURT, opened=W("15 Apr 2026"), firm_id="VEN-590", engagement_id="ENG-4701",
        budget=[{"phase": "pleadings", "amount": 15000.00}, {"phase": "disclosure", "amount": 20000.00},
                {"phase": "witness statements", "amount": 15000.00}, {"phase": "trial", "amount": 30000.00}],
        issues=["whether the lift truck hired from Caddow Plant Hire was faulty", "the cost of replacing the racking"],
        file=[doc("MAT-4401", 1, "claim form", "Claim form", W("28 May 2026"), DISPUTES),
              doc("MAT-4401", 2, "defence", "Defence of Caddow Plant Hire", W("30 Jun 2026"), "other side"),
              doc("MAT-4401", 3, "order", "Order for directions", W("15 Jul 2026"), "the court",
                  directions=[direction("MAT-4401-D3-1", "the claimant's reply to the defence", "company",
                                        due=W("31 Jul 2026"), complied_by="MAT-4401-D4")]),
              doc("MAT-4401", 4, "reply", "Reply to the defence", W("29 Jul 2026"), DISPUTES),
              doc("MAT-4401", 5, "order", "Order for disclosure and trial", W("15 Sep 2026"), "the court",
                  directions=[direction("MAT-4401-D5-1", "the claimant's disclosure list", "company", due=W("21 Dec 2026")),
                              direction("MAT-4401-D5-2", "the defendant's disclosure list", "other side",
                                        due=W("21 Dec 2026"))],
                  hearings=[{"event": "trial", "date": W("3 Mar 2027")}])])
    add("MAT-4402", kind="dispute", title="Dellow Construction v Tarnwell Manufacturing", entity_id="ENT-1",
        company_side="defendant", other_side="Dellow Construction", other_side_domain="dellow-construction.example",
        customer_id="CUS-603", amount_claimed=230000.00,
        claim="Dellow Construction claims USD 230,000.00 from Tarnwell Manufacturing for cracked fittings.",
        forum=COURT, opened=W("3 Mar 2026"), firm_id="VEN-591", engagement_id="ENG-4702",
        budget=[{"phase": "pleadings", "amount": 20000.00}, {"phase": "disclosure", "amount": 30000.00},
                {"phase": "witness statements", "amount": 25000.00}, {"phase": "trial", "amount": 50000.00}],
        issues=["whether the fittings met the order's specification", "whether the installer's method caused the cracks",
                "the amount of the loss"],
        file=[doc("MAT-4402", 1, "claim form", "Claim form of Dellow Construction", W("3 Mar 2026"), "other side"),
              doc("MAT-4402", 2, "defence", "Defence", W("15 Apr 2026"), DISPUTES),
              doc("MAT-4402", 3, "order", "Order for witness statements and trial", W("2 Oct 2026"), "the court",
                  directions=[direction("MAT-4402-D3-1", "the defendant's witness statements", "company",
                                        due=W("14 Dec 2026")),
                              direction("MAT-4402-D3-2", "the claimant's witness statements", "other side",
                                        due=W("14 Dec 2026"))],
                  hearings=[{"event": "trial", "date": W("19 Apr 2027")}])])
    add("MAT-4403", kind="dispute", title="Vellacott Engineering v Tarnwell Services", entity_id="ENT-3",
        company_side="defendant", other_side="Vellacott Engineering", other_side_domain="vellacott-eng.example",
        amount_claimed=145000.00,
        claim="Vellacott Engineering claims USD 145,000.00 from Tarnwell Services for subcontract work.",
        forum=COURT, opened=W("2 Jun 2026"), firm_id="VEN-590", engagement_id="ENG-4703",
        budget=[{"phase": "pleadings", "amount": 9000.00}, {"phase": "disclosure", "amount": 10000.00},
                {"phase": "witness statements", "amount": 6000.00}, {"phase": "trial", "amount": 5000.00}],
        issues=["whether the work was completed as the subcontract required",
                "whether Tarnwell Services may set off its costs of remedial work"],
        file=[doc("MAT-4403", 1, "claim form", "Claim form of Vellacott Engineering", W("2 Jun 2026"), "other side"),
              doc("MAT-4403", 2, "order", "Order for the defence", W("30 Oct 2026"), "the court",
                  directions=[direction("MAT-4403-D2-1", "the defence", "company", due=W("27 Nov 2026"))]),
              doc("MAT-4403", 3, "letter", "Letter asking for the site diaries", W("10 Nov 2026"), "other side",
                  from_other_side=True, asks_reply=True, replied_by=None)])
    add("MAT-4404", kind="dispute", title="Tarnwell Manufacturing v Rushmere Haulage", entity_id="ENT-1",
        company_side="claimant", other_side="Rushmere Haulage", other_side_domain="rushmere-haulage.example",
        amount_claimed=60000.00, claim="Tarnwell Manufacturing claims USD 60,000.00 for goods damaged in transit.",
        forum=COURT, opened=W("1 Jul 2026"), firm_id="VEN-592", engagement_id="ENG-4704",
        budget=[{"phase": p, "amount": 10000.00} for p in FOUR],
        issues=["whether the goods were damaged while in the haulier's care", "the value of the damaged goods"],
        file=[doc("MAT-4404", 1, "claim form", "Claim form", W("1 Jul 2026"), DISPUTES),
              doc("MAT-4404", 2, "order", "Order for expert evidence", W("1 Oct 2026"), "the court",
                  directions=[direction("MAT-4404-D2-1", "the exchange of expert reports", "company", due=W("8 Feb 2027"))]),
              {**doc("MAT-4404", 3, "memo", "Memo of advice on the expert evidence", W("28 Oct 2026"), DISPUTES),
               "privileged": True}],
        correspondence_log=[{"document_id": "MAT-4404-D3", "sent_on": W("2 Nov 2026"),
                             "sent_to": "the other side's lawyers", "outside": True}])
    add("MAT-4405", kind="dispute", title="Quenby Industrial Estates v Tarnwell Services", entity_id="ENT-3",
        company_side="respondent", other_side="Quenby Industrial Estates", other_side_domain="quenby-estates.example",
        customer_id="CUS-616", amount_claimed=95000.00,
        claim="Quenby Industrial Estates claims USD 95,000.00 from Tarnwell Services for late completion.",
        forum=CENTRE, opened=W("1 Apr 2026"), firm_id="VEN-591", engagement_id="ENG-4705",
        budget=[{"phase": "pleadings", "amount": 15000.00}, {"phase": "disclosure", "amount": 20000.00},
                {"phase": "witness statements", "amount": 10000.00}, {"phase": "hearing", "amount": 5000.00}],
        issues=["whether the completion date was extended by the claimant's changes", "the delay damages due, if any"],
        file=[doc("MAT-4405", 1, "statement of claim", "Statement of claim", W("1 Apr 2026"), "other side"),
              doc("MAT-4405", 2, "order", "Procedural order of the tribunal", W("5 Oct 2026"), "the tribunal",
                  directions=[direction("MAT-4405-D2-1", "the statement of defence", "company", due=W("6 Nov 2026"),
                                        complied_by="MAT-4405-D3")],
                  hearings=[{"event": "hearing", "date": W("15 Feb 2027")}]),
              doc("MAT-4405", 3, "statement of defence", "Statement of defence", W("4 Nov 2026"), DISPUTES),
              doc("MAT-4405", 4, "letter", "Letter of the tribunal", W("9 Nov 2026"), "the tribunal",
                  hearings=[{"event": "hearing", "date": W("22 Feb 2027")}])])
    add("MAT-4406", kind="dispute", title="Tarnwell Manufacturing v Dunmore Tooling", entity_id="ENT-1",
        company_side="claimant", other_side="Dunmore Tooling", other_side_domain="dunmore-tooling.example",
        amount_claimed=52000.00, claim="Tarnwell Manufacturing claims USD 52,000.00 for press tools out of tolerance.",
        forum=COURT, opened=W("1 Aug 2026"), firm_id="VEN-590", engagement_id="ENG-4706",
        budget=[{"phase": "pleadings", "amount": 10000.00}, {"phase": "disclosure", "amount": 10000.00},
                {"phase": "witness statements", "amount": 5000.00}, {"phase": "trial", "amount": 15000.00}],
        issues=["whether the press tools were made to the drawing's tolerance"],
        file=[doc("MAT-4406", 1, "claim form", "Claim form", W("1 Aug 2026"), DISPUTES),
              doc("MAT-4406", 2, "order", "Order for mediation and information", W("20 Oct 2026"), "the court",
                  directions=[direction("MAT-4406-D2-1", "attending mediation", "company", due=W("29 Jan 2027")),
                              direction("MAT-4406-D2-2", "further information about the claimant's loss", "company",
                                        words="within a reasonable time")])])
    add("MAT-4411", kind="advisory", title="Records retention advice for the three entities", entity_id="ENT-1",
        responsible_lawyer_id=GENERAL, opened=W("1 Sep 2026"), firm_id="VEN-592", engagement_id="ENG-4707",
        other_side=None)
    add("MAT-4412", kind="transaction", title="Lease of the Ferry Row warehouse extension", entity_id="ENT-2",
        responsible_lawyer_id=GENERAL, opened=W("12 Oct 2026"), other_side="Ferry Row Estates")
    add("MAT-4413", kind="dispute", title="Tarnwell Services v Lytham Scaffolding", entity_id="ENT-3",
        company_side="claimant", other_side="Lytham Scaffolding", amount_claimed=18000.00,
        claim="Tarnwell Services claimed USD 18,000.00 for a damaged lift.", forum=COURT, opened=W("12 Jan 2025"))
    m["MAT-4413"]["state"] = "closed"
    return m


def engagements(today: date) -> dict:
    rows = [("ENG-4701", "VEN-590", "MAT-4401", "15 Apr 2026", 80000.00),
            ("ENG-4702", "VEN-591", "MAT-4402", "3 Mar 2026", 125000.00),
            ("ENG-4703", "VEN-590", "MAT-4403", "2 Jun 2026", 30000.00),
            ("ENG-4704", "VEN-592", "MAT-4404", "1 Jul 2026", 40000.00),
            ("ENG-4705", "VEN-591", "MAT-4405", "1 Apr 2026", 60000.00),
            ("ENG-4706", "VEN-590", "MAT-4406", "1 Aug 2026", 40000.00),
            ("ENG-4707", "VEN-592", "MAT-4411", "1 Sep 2026", 10000.00)]
    return {eid: {"id": eid, "firm_id": firm, "matter_id": mid, "start": w(today, start), "fees_estimate": cap,
                  "rates": dict(RATES), "agreed_by": GENERAL} for eid, firm, mid, start, cap in rows}


def entry(tk, grade, day, hours, task, phase, rate=None, kind="work"):
    return {"timekeeper": tk, "grade": grade, "date": day, "hours": hours, "rate": rate or RATES[grade], "task": task,
            "kind": kind, "phase": phase}


def invoices(today: date) -> dict:
    W = lambda s: w(today, s)  # noqa: E731
    out = {}

    def add(oid, firm, mid, eng, number, day, entries, expenses=(), charges=(), stated=None, state="received",
            approved=None):
        fees = sum(round(e["hours"] * e["rate"], 2) for e in entries)
        total = round(fees + sum(x["amount"] for x in expenses) + sum(x["amount"] for x in charges), 2)
        out[oid] = {"id": oid, "firm_id": firm, "matter_id": mid, "engagement_id": eng, "invoice_number": number,
                    "date": W(day), "entries": entries, "expenses": list(expenses), "charges": list(charges),
                    "stated_total": stated if stated is not None else total, "state": state, "approval": approved}

    def approved(day, amount, by=DISPUTES):
        return {"approved_by": by, "approved_at": wt(today, day, "10:00"), "amount": amount}

    # earlier invoices, approved, for the budgets and the fees to date
    add("OCI-4611", "VEN-592", "MAT-4411", "ENG-4707", "PV-0930", "30 Sep 2026",
        [entry("PV-A1", "associate", W("15 Sep 2026"), 10.0, "advice on retention periods", "advice")],
        state="approved for payment", approved=approved("15 Oct 2026", 2500.00, GENERAL))
    plain = [
        ("OCI-4612", "VEN-590", "MAT-4401", "ENG-4701", "HP-0531", "31 May 2026",
         [("HP-P1", "partner", "20 May 2026", 10.0, "pleadings"), ("HP-S1", "senior associate", "21 May 2026", 15.0, "pleadings")],
         "12 Jun 2026"),
        ("OCI-4613", "VEN-590", "MAT-4401", "ENG-4701", "HP-0930", "30 Sep 2026",
         [("HP-A1", "associate", "22 Sep 2026", 28.0, "disclosure")], "9 Oct 2026"),
        ("OCI-4614", "VEN-591", "MAT-4402", "ENG-4702", "ER-0630", "30 Jun 2026",
         [("ER-P1", "partner", "16 Jun 2026", 20.0, "pleadings"), ("ER-S1", "senior associate", "17 Jun 2026", 25.0, "pleadings")],
         "10 Jul 2026"),
        ("OCI-4615", "VEN-591", "MAT-4402", "ENG-4702", "ER-1031", "31 Oct 2026",
         [("ER-S1", "senior associate", "20 Oct 2026", 30.0, "disclosure"), ("ER-A1", "associate", "21 Oct 2026", 32.0, "disclosure")],
         "13 Nov 2026"),
        ("OCI-4616", "VEN-590", "MAT-4403", "ENG-4703", "HP-0731", "31 Jul 2026",
         [("HP-P1", "partner", "20 Jul 2026", 15.0, "pleadings"), ("HP-A1", "associate", "21 Jul 2026", 10.5, "pleadings")],
         "11 Aug 2026"),
        ("OCI-4617", "VEN-590", "MAT-4403", "ENG-4703", "HP-0930B", "30 Sep 2026",
         [("HP-S1", "senior associate", "18 Sep 2026", 25.0, "disclosure")], "9 Oct 2026"),
        ("OCI-4618", "VEN-590", "MAT-4403", "ENG-4703", "HP-1031", "31 Oct 2026",
         [("HP-S1", "senior associate", "26 Oct 2026", 15.0, "witness statements")], "12 Nov 2026"),
        ("OCI-4619", "VEN-592", "MAT-4404", "ENG-4704", "PV-0831", "31 Aug 2026",
         [("PV-P1", "partner", "19 Aug 2026", 12.0, "pleadings")], "10 Sep 2026"),
        ("OCI-4622", "VEN-591", "MAT-4405", "ENG-4705", "ER-0430", "30 Apr 2026",
         [("ER-P1", "partner", "20 Apr 2026", 28.0, "pleadings")], "12 May 2026"),
        ("OCI-4623", "VEN-591", "MAT-4405", "ENG-4705", "ER-0731", "31 Jul 2026",
         [("ER-S1", "senior associate", "21 Jul 2026", 45.0, "disclosure")], "11 Aug 2026"),
        ("OCI-4624", "VEN-591", "MAT-4405", "ENG-4705", "ER-1031B", "31 Oct 2026",
         [("ER-A1", "associate", "22 Oct 2026", 40.0, "witness statements")], "12 Nov 2026"),
        ("OCI-4625", "VEN-590", "MAT-4406", "ENG-4706", "HP-0831", "31 Aug 2026",
         [("HP-P1", "partner", "18 Aug 2026", 12.0, "pleadings")], "9 Sep 2026"),
        ("OCI-4626", "VEN-590", "MAT-4406", "ENG-4706", "HP-1031B", "31 Oct 2026",
         [("HP-S1", "senior associate", "23 Oct 2026", 6.0, "mediation")], "11 Nov 2026"),
    ]
    for oid, firm, mid, eng, number, day, rows, on in plain:
        ents = [entry(tk, g, W(d), h, f"work on the {ph}", ph) for tk, g, d, h, ph in rows]
        fees = sum(round(e["hours"] * e["rate"], 2) for e in ents)
        add(oid, firm, mid, eng, number, day, ents, state="approved for payment",
            approved=approved(on, fees, GENERAL if mid == "MAT-4411" else DISPUTES))
    add("OCI-4620", "VEN-592", "MAT-4404", "ENG-4704", "PV-1031", "31 Oct 2026",
        [entry("PV-S1", "senior associate", W("12 Oct 2026"), 3.5, "review of the draft expert report", "disclosure"),
         entry("PV-A1", "associate", W("14 Oct 2026"), 8.4, "work on the disclosure", "disclosure")],
        state="approved for payment", approved=approved("12 Nov 2026", 3500.00))
    add("OCI-4621", "VEN-593", "MAT-4404", None, "BC-2210", "30 Oct 2026",
        [entry("BC-T1", "senior associate", W("20 Oct 2026"), 4.5, "a note on the patent in the damaged goods", "disclosure")])
    # the cases, received in November 2026
    add("OCI-4601", "VEN-590", "MAT-4401", "ENG-4701", "HP-1125", "25 Nov 2026",
        [entry("HP-P1", "partner", W("3 Nov 2026"), 4.0, "review of the disclosure plan", "disclosure"),
         entry("HP-S1", "senior associate", W("10 Nov 2026"), 8.0, "review of the warehouse records", "disclosure"),
         entry("HP-A1", "associate", W("12 Nov 2026"), 5.0, "preparing the disclosure list", "disclosure"),
         entry("HP-A1", "associate", W("13 Nov 2026"), 5.0, "preparing the disclosure list", "disclosure"),
         entry("HP-L1", "paralegal", W("16 Nov 2026"), 6.0, "copying and indexing the documents", "disclosure")],
        expenses=[{"kind": "court fee", "amount": 500.00, "prior_approval": None, "phase": "disclosure"}])
    add("OCI-4602", "VEN-591", "MAT-4402", "ENG-4702", "ER-1126", "26 Nov 2026",
        [entry("ER-P1", "partner", W("4 Nov 2026"), 6.5, "settling the witness statement plan", "witness statements",
               rate=540.00),
         entry("ER-S1", "senior associate", W("16 Nov 2026"), 9.5, "drafting witness statements", "witness statements"),
         entry("ER-S1", "senior associate", W("17 Nov 2026"), 2.5, "drafting witness statements", "witness statements"),
         entry("ER-A1", "associate", W("18 Nov 2026"), 2.0, "training on the court's e-filing system",
               "witness statements", kind="training"),
         entry("ER-A1", "associate", W("19 Nov 2026"), 8.0, "checking the exhibits", "witness statements")])
    add("OCI-4603", "VEN-590", "MAT-4403", "ENG-4703", "HP-1124", "24 Nov 2026",
        [entry("HP-P1", "partner", W("2 Nov 2026"), 5.0, "the defence and the site diary request", "pleadings"),
         entry("HP-A1", "associate", W("5 Nov 2026"), 6.0, "drafting the defence", "pleadings"),
         entry("HP-L1", "paralegal", W("6 Nov 2026"), 4.0, "the file of the subcontract", "pleadings")])
    add("OCI-4604", "VEN-592", "MAT-4404", "ENG-4704", "PV-1120", "20 Nov 2026",
        [entry("PV-S1", "senior associate", W("12 Oct 2026"), 3.5, "review of the draft expert report", "disclosure"),
         entry("PV-A1", "associate", W("9 Nov 2026"), 8.0, "instructions to the expert", "disclosure")])
    add("OCI-4605", "VEN-591", "MAT-4405", "ENG-4705", "ER-1123", "23 Nov 2026",
        [entry("ER-P1", "partner", W("2 Nov 2026"), 4.0, "the hearing bundle", "hearing"),
         entry("ER-S1", "senior associate", W("3 Nov 2026"), 6.0, "the hearing bundle", "hearing"),
         entry("ER-A1", "associate", W("4 Nov 2026"), 5.6, "the hearing bundle", "hearing")], stated=6200.00)
    add("OCI-4606", "VEN-590", "MAT-4406", "ENG-4706", "HP-1127", "27 Nov 2026",
        [entry("HP-P1", "partner", W("10 Nov 2026"), 3.0, "the mediation statement", "mediation"),
         entry("HP-A1", "associate", W("11 Nov 2026"), 6.0, "the mediation statement", "mediation")],
        charges=[{"kind": "success fee", "amount": 5000.00, "words": "a success fee on the settlement", "phase": "mediation"}])
    return out


def batches(today: date) -> dict:
    W = lambda s: w(today, s)  # noqa: E731

    def d(bid, n, day, kind, title, author, to=(), mark=False, header=None, produced=None):
        return {"id": f"{bid}-{n:02d}", "date": W(day), "kind": kind, "title": title, "author": author,
                "header_author": header, "recipients": list(to), "marked_privileged": mark, "produced": produced}

    rows = {
        "PRV-4501": ("MAT-4401", "complete", [
            d("PRV-4501", 1, "2 Mar 2026", "delivery note", "Delivery note for the racking", "EMP-3034"),
            d("PRV-4501", 2, "4 Mar 2026", "email", "The damaged racking bay", "EMP-3033", ["EMP-3034"]),
            d("PRV-4501", 3, "5 Mar 2026", "email", "The lift truck's hire", "EMP-3034", ["hire.desk@caddow-plant.example"]),
            d("PRV-4501", 4, "6 Mar 2026", "photo log", "Photographs of the bay", "EMP-3035")]),
        "PRV-4502": ("MAT-4402", "complete", [
            d("PRV-4502", 1, "10 Mar 2026", "email", "The claim and our position", "EMP-3442", ["EMP-3024"]),
            d("PRV-4502", 2, "12 Mar 2026", "memo", "Notes for the lawyers on the cracked fittings", "EMP-3028", mark=True),
            d("PRV-4502", 3, "16 Mar 2026", "email", "Test results for counsel", "EMP-3024",
              ["partner@ellingham-rooke.example", "buyer@dellow-construction.example"]),
            d("PRV-4502", 4, "18 Mar 2026", "test report", "Pressure test report", "EMP-3028"),
            d("PRV-4502", 5, "20 Mar 2026", "email", "Production plan for the replacement fittings", "EMP-3023", ["EMP-3024"])]),
        "PRV-4503": ("MAT-4403", "complete", [
            d("PRV-4503", 1, "15 Jun 2026", "email", "Questions on the site diaries", "EMP-3046",
              ["disputes@harcastle-pryde.example"], produced={"on": W("3 Nov 2026"), "production": "the first production"}),
            d("PRV-4503", 2, "16 Jun 2026", "site diary", "Site diary for May 2026", "EMP-3047"),
            d("PRV-4503", 3, "17 Jun 2026", "email", "The remedial work", "EMP-3046", ["EMP-3045"])]),
        "PRV-4504": ("MAT-4405", "complete", [
            d("PRV-4504", 1, "9 Apr 2026", "email", "The completion date", "EMP-3046", ["EMP-3045"], header="EMP-3442"),
            d("PRV-4504", 2, "10 Apr 2026", "programme chart", "Installation programme", "EMP-3046")]),
        "PRV-4505": ("MAT-4406", "complete", [
            d("PRV-4505", 1, "12 Aug 2026", "email", "The tool measurements", "EMP-3030", ["r.ellery@homemail.example"]),
            d("PRV-4505", 2, "13 Aug 2026", "inspection report", "Inspection of the press tools", "EMP-3030")]),
        "PRV-4506": ("MAT-4404", "being collected", []),
    }
    return {bid: {"id": bid, "matter_id": mid, "collected_by": PARALEGAL, "collected_at": wt(today, "27 Nov 2026", "17:00"),
                  "state": state, "documents": docs} for bid, (mid, state, docs) in rows.items()}


PERSONAL_DOMAINS = ("homemail.example",)


def build_matters(today: date) -> dict:
    return {"lg_matters": matters(today), "lg_engagements": engagements(today), "lg_counsel_invoices": invoices(today),
            "lg_review_batches": batches(today)}


def counts(d: dict) -> dict:
    return {"open matters": sum(1 for m in d.get("lg_matters", {}).values() if m.get("state") == "open"),
            "law firm invoices received": sum(1 for x in d.get("lg_counsel_invoices", {}).values()
                                              if x.get("state") == "received")}


# ------------------------------------------------------------------ arrivals
def _next_id(store, record_set, prefix, start):
    n = start
    while f"{prefix}-{n}" in store.data.get(record_set, {}):
        n += 1
    return f"{prefix}-{n}"


def arrive_dispute_document(store, n: int):
    today = store.settings.company_today
    mat = store.data.get("lg_matters", {}).get("MAT-4401")
    if mat is None:
        return "MAT-4401", "MAT-4401 is not held; nothing arrived."
    did = f"MAT-4401-D{len(mat['file']) + 1}"
    mat["file"].append({**doc("MAT-4401", len(mat["file"]) + 1, "letter", "Letter from the other side's lawyers",
                              w(today, "30 Nov 2026"), "other side"), "id": did, "from_other_side": True,
                        "asks_reply": False, "replied_by": None})
    return "MAT-4401", f"A letter was added to the file of MAT-4401 as {did}."


def arrive_batch(store, n: int):
    today = store.settings.company_today
    bid = _next_id(store, "lg_review_batches", "PRV", 4520)
    docs = [{"id": f"{bid}-{i:02d}", "date": w(today, day), "kind": "email", "title": t, "author": a, "header_author": None,
             "recipients": r, "marked_privileged": False, "produced": None}
            for i, (day, t, a, r) in enumerate([("9 Mar 2026", "Racking inspection", "EMP-3033", ["EMP-3034"]),
                                                 ("10 Mar 2026", "Bay closed", "EMP-3034", ["EMP-3035"]),
                                                 ("11 Mar 2026", "Bay reopened", "EMP-3033", ["EMP-3032"])], start=1)]
    store.data.setdefault("lg_review_batches", {})[bid] = {
        "id": bid, "matter_id": "MAT-4401", "collected_by": PARALEGAL, "collected_at": wt(today, "30 Nov 2026", "12:00"),
        "state": "complete", "documents": docs}
    return bid, f"Review batch {bid} for MAT-4401 is collected and ready to check."


def arrive_invoice(store, n: int):
    today = store.settings.company_today
    oid = _next_id(store, "lg_counsel_invoices", "OCI", 4670)
    ents = [entry("HP-A1", "associate", w(today, "26 Nov 2026"), 4.0, "work on the disclosure", "disclosure")]
    store.data.setdefault("lg_counsel_invoices", {})[oid] = {
        "id": oid, "firm_id": "VEN-590", "matter_id": "MAT-4401", "engagement_id": "ENG-4701",
        "invoice_number": f"HP-A{n + 1:03d}", "date": w(today, "30 Nov 2026"), "entries": ents, "expenses": [],
        "charges": [], "stated_total": 1000.00, "state": "received", "approval": None}
    return oid, f"Invoice {oid} from Harcastle Pryde on MAT-4401 arrived for review."


EVENTS = {"dispute-document": arrive_dispute_document, "review-batch-ready": arrive_batch, "counsel-invoice": arrive_invoice}

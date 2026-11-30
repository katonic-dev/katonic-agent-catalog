"""The receivables rules, as finance/spec/03-receivables-and-planning.md writes them: the credit rules CR-1 to CR-9, the
collections rules DN-1 to DN-9 and the budget rules BV-1 to BV-7. The finance policy of the ledger restates some of them
word for word (seed_ledger_policy)."""

from __future__ import annotations

CR_RULES = [
    ("CR-1", "Exposure is the open balance of every invoice not paid, disputed or not, plus every open order not yet "
             "invoiced, less any prepayment received against an order. An order prepaid in full counts nothing. The exposure "
             "is at most the limit asked; equal meets the rule. The headroom is the limit asked less the exposure."),
    ("CR-2", "Days sales outstanding is the open invoice balance divided by the sales invoiced in the 90 days up to and "
             "including today (invoices dated day 0 to day 89), times 90, to one decimal. It is at most the customer's terms "
             "plus 15 days; equal meets the rule. With no sales in the 90 days it cannot be told."),
    ("CR-3", "Late payments: invoices paid in the 12 months up to today (paid on day 0 to day 364) one day or more after "
             "their due date. Fewer than 3 meets the rule; 3 or more does not. An invoice paid on its due date is not late."),
    ("CR-4", "No open invoice is more than 60 days past its due date. An invoice exactly 60 days past due meets the rule."),
    ("CR-5", "The approver named holds credit authority of at least the limit asked: the credit controller (POS-2012) up to "
             "and including USD 50,000.00; the finance controller (POS-2002) up to and including USD 250,000.00; the chief "
             "financial officer (POS-2001) with no upper limit. The approver is not the person who asked. An approver over "
             "their authority, or the person who asked, is a control point."),
    ("CR-6", "A customer whose account opened less than 6 months before today is new; from the day 6 months after the "
             "opening date it is not. A new customer's limit is at most USD 20,000.00."),
    ("CR-7", "Where the customer's credit insurance gives a cap, the limit asked is at most the cap; equal meets the rule. A "
             "customer with no cover: the rule does not apply."),
    ("CR-8", "Where a statement of account the customer attached gives an open balance other than the system's, both stand, "
             "and the system works out CR-1, CR-2 and CR-4 each way."),
    ("CR-9", "These rules cover setting or raising a standing limit. A request for a temporary limit for a period: the rules "
             "hold nothing on it (the system's sentence), and the system gives the other checks against the figure asked."),
]

DN_RULES = [
    ("DN-1", "An invoice is past due from the day after its due date; its days past due are the calendar days after the due "
             "date up to and including the list's day. The due date is the invoice date plus the customer's terms in the "
             "register and is not moved for a weekend or a public holiday. Buckets: 1 to 30, 31 to 60, 61 to 90, over 90 "
             "days. Where the invoice prints other terms, both stand, and the system works out the due date and every figure "
             "each way."),
    ("DN-2", "Left out of the list and of any letter, each named in a row of its own: an invoice disputed in whole; an "
             "invoice under a live promise to pay; and every invoice of a customer whose receipt is held and matched to no "
             "invoice (its payer or reference names the customer), until it is matched. A customer with nothing left to "
             "count takes an excluded row."),
    ("DN-3", "A promise to pay is live from the day it is recorded up to and including its promise date, while the invoice "
             "is unpaid. It is broken when the promise date has passed and the invoice was not paid by it."),
    ("DN-4", "The score: ageing points by the oldest invoice counted (1 to 30 days 10; 31 to 60 days 20; 61 to 90 days 30; "
             "over 90 days 40); amount points by the amount counted (under USD 10,000.00 none; USD 10,000.00 up to USD "
             "49,999.99 10; USD 50,000.00 or more 20); history points (3 or more late payments in the 12 months, counted as "
             "CR-3, 10); promise points (10 for each promise broken in the 12 months, at most 20). Accounts are ordered by "
             "score, high first; a tie by the amount counted, high first; then by customer id. Where two records or the "
             "rules give an account two amounts, the system gives the score each way, and the order uses the higher "
             "amount."),
    ("DN-5", "The stage due, from the latest unresolved letter on the account: with none, a first reminder once the oldest "
             "invoice counted is 15 days or more past due; a first reminder sent 14 days or more before, a second reminder; "
             "a second reminder sent 14 days or more before, a final notice; after a final notice, no further letter under "
             "the rules, and the account is the credit controller's. 14 days past due, or a letter 13 days old, is not yet. "
             "A letter is unresolved until every invoice it named is paid (resolved) or the credit controller cancels it."),
    ("DN-6", "A letter names every invoice counted with its due date and balance, the earlier letters with their dates, the "
             "fee for its stage (first reminder none; second reminder USD 25.00; final notice USD 50.00), the total now due, "
             "and a pay-by date (14 calendar days after the letter for a reminder, 7 for a final notice). It asks the "
             "customer to send a payment reference if it has paid and to say which invoice it disputes and why. It threatens "
             "nothing and promises no waiver, credit or extension."),
    ("DN-7", "A payment that falls short of its invoice by USD 5.00 or less is treated as paid in full; the shortfall is the "
             "credit controller's to write off. USD 5.00 short is within. The tolerance never applies to an overpayment, "
             "which stays as a credit on account. An invoice paid short within the tolerance takes a row, so the shortfall "
             "is seen."),
    ("DN-8", "A credit note against an invoice counts only once the credit controller or the finance controller has approved "
             "it. One with no approval recorded is a control point, and the system gives the amount counted with and "
             "without it."),
    ("DN-9", "These rules cover an invoice disputed in whole. An invoice with a stated part disputed: the rules hold nothing "
             "on it (the system's sentence), and the system gives the figures with the invoice counted in full and with the "
             "disputed part left out."),
]

BV_RULES = [
    ("BV-1", "The variance of a line is its actual less its budget; positive is over budget, negative under. The percent is "
             "the variance over the budget, to one decimal. The cost centre total adds every line, an account with no budget "
             "line included."),
    ("BV-2", "A line is commented when its variance, either way, is more than 10.0% of its budget and more than USD "
             "2,000.00. A variance of exactly 10.0%, or of exactly USD 2,000.00, is not commented."),
    ("BV-3", "An explanation part names its kind (accrual, timing, price, volume), its amount with the variance's sign, and "
             "the record it rests on. The system adds the parts. A line is explained only when its parts add up to its "
             "variance; the remainder, either way, is written as unexplained."),
    ("BV-4", "Each line carries a budget action. Stop: a posting that takes the line over budget is held until the finance "
             "controller records an override; an actual over budget on a stop line is a control point, naming the override "
             "record and who recorded it, or that none is held. Warn: the line follows BV-2. Ignore: the line's variance is "
             "given and it is not commented."),
    ("BV-5", "A budget revision takes effect when it is entered on the budget line. A revision memo held and not entered: "
             "both stand, and the system works out the line and the totals each way."),
    ("BV-6", "The commentary covers a closed month (its close task CL-20 done). A month not closed has no commentary."),
    ("BV-7", "An account with an actual and no budget line: the rules hold nothing on it (the system's sentence); its "
             "percent cannot be told."),
]

ALL_RULES = dict(CR_RULES + DN_RULES + BV_RULES)

## Table row (the water balance part of the network system; add its count to the network row)

| network (water balances) | /network | The monthly water balance of five district metered areas, with the inflow of each district meter, the volume billed and the unbilled use authorised, and the loss rules LL-1 to LL-4 | 4 (list_water_balances, get_water_balance, list_loss_reviews, save_loss_review) |

## Things to know

- The balances held are of the four whole months before the month of the utility date. A month is read as 2026-10, Oct 2026 or October 2026.
- The read works out for each district the allowance for meter under-registration (2% of the volume billed), the unexplained loss and its share of the inflow, and the one loss rule that applies. Use more than the inflow gives no loss; data missing on more than 3 days gives no inflow.
- A loss review is a draft; nothing raises a leak job or changes a bill.

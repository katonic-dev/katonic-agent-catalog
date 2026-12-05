## Table row (the reliability part of the outage system; add its count to the outage row)

| outage (reliability return) | /outage | Quarterly reliability returns to the Meridia Energy and Water Commission (simulated) with the regulator's format of 12 lines, and the interruption records of the quarters the outages do not cover | 4 (list_reliability_returns, get_reliability_return, list_reliability_return_drafts, save_reliability_return) |

## Things to know

- A quarter is the three whole months that end on the last day of the last full month before the utility date (1 Aug 2026 to 31 Oct 2026 for 30 Nov 2026). Its interruptions are the electricity outages whose start falls in it, the first and last days included, from the outages of the outage system and the interruption records of the return.
- An interruption with no end time or no customer count cannot be counted, whatever its kind; otherwise a planned one is reported on its own line; otherwise one shorter than 3 minutes is momentary. Exactly 3 minutes is not momentary. Every other interruption counts.
- Customer minutes are summed over the restoration steps. SAIDI, SAIFI and CAIDI are given to two decimals, a half rounded away from zero. CAIDI is worked out before SAIDI and SAIFI are rounded (customer minutes over customer interruptions).
- The interruption records (OUT-7013 to OUT-7021, record set `ou_interruptions`) are not outages of the first part: the outage list, its counts and every read of the first part are unchanged. Their dates count from the first day of their quarter. The arrival of a new outage still starts at OUT-7051.
- The return covers the electricity network; water and gas outages of the quarter are listed apart.
- A draft holds one row for each of the 12 lines, stored in line order; a line may be sent by number or title. Nothing files a return. No arrival: a clock starts the return each quarter.

## Table row

The meter row of the service README becomes:

| meter | /meter | Meters, one for each usage point of the network model, and their events (last gasp, power restored, power present, and continuous flow for water meters); the reads behind every bill; the read exceptions the validation run held back, in batches, each with its measure worked out | 8 (3, and the 5 of the readings) |

## Things to know

- `get_read_exception_batch` gives a whole batch in one call: each exception with the reads before it, the daily average, the use since the read before and since the last actual read with the times the daily average, whether the reads before explain a high read, the work orders on the meter or the usage point, the accounts on the usage point with their move-in and move-out dates, and whether the records disagree.
- RX-6107 (RXB-613) is the case for the action estimate: a read day with no value (the reader recorded no access, no read came from the meter) and no later read, so `no_read_can_be_used` is true.
- High read: more than 3 times the daily average; exactly 3 times is not high. A held-back read is not counted in the daily average.
- MTR-5116 stays on UP-4116 and MTR-5199 is not a meter the meter system holds; the read of RX-6104 is held under MTR-5199 as the reader wrote it, and WO-9010 records the exchange. The three disagree on purpose.
- A review is a draft; nothing accepts, estimates or edits a read or sends anyone. `save_read_exception_review` is the meter system's only POST.
- No arrival: the batch is started by a clock each morning.

## Where the built service differs from the spec

- utilities/spec/02-customer-care-and-billing.md, RX-6101: "MTR-5101, high: 3.4 times the daily average (34.0 against 10.0 kWh a day); the two reads before were estimated at 4.0 kWh a day; measured from the last actual read the use is 1.0 times the daily average."
- RX-6102: "MTR-5108, the read 8,670 is 90 kWh lower than the last actual read 8,760."
- RX-6103: the move-in is ACC-3013 on 30 Sep 2026 (day 61), after ACC-3012 moved out on 13 Jul 2026; no use for 139 days, 60 of them since the move-in.
- Added: RXB-612, a settled plain batch (RX-6105, RX-6106), and RXB-613 (RX-6107, estimate; RX-6108, send a reader), now a row of the area file's table for agent 7.
- scenarios/meter.md and tests/test_meter.py (helper A's files) still say the meter system holds 17 events, only reads, and has no readings. With this part: 58 events (MEV-5501 to MEV-5517 and MEV-5551 to MEV-5591), one draft operation, and readings. The lines that need changing are given in the hand-over message.

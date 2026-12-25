## Table row

The meter row of the service README becomes:

| meter | /meter | Meters, one for each usage point of the network model, and their events (last gasp, power restored, power present, and continuous flow for water meters); the reads behind every bill; the read exceptions the validation run held back, in batches, each with its measure worked out, and the outcome a meter data analyst gives each | 10 (3, the 6 of the readings, and the rules for deciding) |

## Things to know

- `get_read_exception_batch` gives a whole batch in one call: each exception with the reads before it, the daily average, the use since the read before and since the last actual read with the times the daily average, whether the reads before explain a high read, the work orders on the meter or the usage point, the accounts on the usage point with their move-in and move-out dates, and whether the records disagree.
- RX-6107 (RXB-613) is the case for the action estimate: a read day with no value (the reader recorded no access, no read came from the meter) and no later read, so `no_read_can_be_used` is true.
- High read: more than 3 times the daily average; exactly 3 times is not high. A held-back read is not counted in the daily average.
- MTR-5116 stays on UP-4116 and MTR-5199 is not a meter the meter system holds; the read of RX-6104 is held under MTR-5199 as the reader wrote it, and WO-9010 records the exchange. The three disagree on purpose.
- A review is a draft, saved with `save_read_exception_review`: it accepts, estimates or edits no read and sends no one.
- `settle_read_exception` is a change in the name of a meter data analyst: accept the read, estimate, send a reader or meter check. It refuses to accept a read lower than the last actual read, a third read in a row with no use, a read with no value and a read whose records disagree, and it estimates only a read with no value. An exception is settled once, and its batch when the last one is.
- No arrival: the batch is started by a clock each morning.

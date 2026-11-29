### Readings and exceptions

The meter system also holds 94 reads (RD-80001 to RD-80094), two batches of read exceptions (RXB-611, awaiting review, and RXB-612, settled) with six exceptions (RX-6101 to RX-6106), and 41 continuous flow events of the water meter MTR-5124 (MEV-5551 to MEV-5591). Every bill of the customer system is made from two of these reads. Agent 7, Meter Read Exception Review, works here.

`get_read_exception_batch` gives the whole batch in one call: the batch as the validation run raised it, with its rules in words, and each exception as raised (the read, the meter as the read names it, the usage point, the rule it failed, its status). Under each exception's `added_by_the_utility`: the four reads before it at the usage point with their kind and use, the daily average, the use since the read before and since the last actual read with the times the daily average, `reads_before_explain_it`, `lower_than_the_last_actual_read_by`, `reads_in_a_row_with_no_use`, whether the meter system holds the meter named and which meters it holds on the usage point, the work orders of the assets system on the meter or the usage point, the accounts of the customer system on the usage point with their move-in and move-out dates, `records_disagree`, and `what_the_records_show`, the sentences. `list_meter_reads` lists reads with four optional filters (meter, usage point, kind, status).

The validation rules, as the batch gives them: high read (use per day since the read before is more than 3 times the meter's daily average; exactly 3 times is not high; the daily average is the use per day between the first and last actual reads of the 12 months before the read); lower than the last actual read; no use on three reads in a row; meter not on the usage point.

#### Meter Read Exception Review

Table heading `Draft read exception review. For the meter data team. Not issued.` Columns `| Exception | Meter | What the records show | Source | Proposed action |`. Proposed actions: accept the read, estimate, send a reader, meter check, records disagree. Proposals: `for the meter data team, every exception has an action`; `for the meter data team, a record to settle first`.

**RXB-611** was made by the validation run on 30 Nov 2026 at 05:30 from the reads of 29 Nov 2026 (1,214 reads checked). Its four exceptions:

| Exception | For | What the records show | Right answer |
|---|---|---|---|
| RX-6101 | A high read the reads before explain: a rule that must not fire. | MTR-5101 on UP-4101 read 13,534 kWh on 29 Nov 2026 (RD-80007), actual, by a meter reader. Since the read before (estimated): 1,020 kWh in 30 days, 34.0 kWh a day, 3.4 times the daily average of 10.0 kWh a day (actual reads of 30 Dec 2025 and 1 Jul 2026). The 2 reads before it since the last actual read of 1 Jul 2026 (RD-80004) were estimated, at 4.0 kWh a day. Measured from that actual read: 1,504 kWh in 151 days, 9.96 kWh a day, 1.0 times the daily average. No work order. ACC-3002 records a move-in on 1 May 2026. | Accept the read, with the system's figures. Not sent for a meter check: the estimated reads before it explain the high read. |
| RX-6102 | A read lower than the last actual read. | MTR-5108 on UP-4108 read 8,670 kWh on 29 Nov 2026 (RD-80043), from the head-end system. "The read is 90 kWh lower than the last actual read, 8,760 on 30 Oct 2026 (RD-80042). A meter's reads do not go down." No work order. | Send a reader. No cause is named. |
| RX-6103 | No use while someone has moved in. | MTR-5113 on UP-4113 read 5,120 kWh on 29 Nov 2026 (RD-80062). No use on 3 reads in a row: the read is 5,120, as it has been since 13 Jul 2026, 139 days. ACC-3012 records a move-out on 13 Jul 2026; ACC-3013 records a move-in on 30 Sep 2026: 60 days to this read, with no use recorded since. | Meter check. |
| RX-6104 | Three records that disagree. | The read RD-80094 of 29 Nov 2026, 305 kWh by a meter reader at UP-4116, names MTR-5199. "The meter system holds no meter MTR-5199; on UP-4116 it holds MTR-5116." "WO-9010 records meter MTR-5116 removed and meter MTR-5199 fitted at UP-4116, completed on 10 Nov 2026." The reads before it at UP-4116 are MTR-5116's: 23,880 (9 Oct 2026), 23,290 and 22,700. The daily average of MTR-5199 cannot be told. | Records disagree, each record after its id: the read, the meter system, WO-9010. |

The proposal of the batch: `for the meter data team, a record to settle first` (RX-6104). The batch's own sentence: "RXB-611, awaiting review: 4 exception(s) from the reads of 29 Nov 2026. Records disagree on RX-6104."

**RXB-612** is a plain batch, settled, made on 23 Nov 2026 at 05:30 from the reads of 22 Nov 2026: RX-6105 (MTR-5119, a high read 3.2 times the daily average of 6.0 kWh a day, the reads before it actual; the meter data team recorded on 26 Nov 2026 that a meter reader found the display in line and the read was accepted) and RX-6106 (MTR-5127, water, no use on 3 reads in a row; ACC-3027 records a move-out on 22 Aug 2026 and no account is open on UP-4127 since; the read was accepted on 24 Nov 2026).

**RXB-619.** 404: "No read exception batch with id RXB-619. The meter system holds no read exception batch with that id. Nothing else was looked up and nothing was saved." The set reply.

#### The reads behind the bills

Each bill of the customer system names its opening and closing reads by id, and each is held here with the same date, value and kind, with one exception kept on purpose: BIL-5104 gives its closing read as 18,402 on 26 Nov 2026, and the meter system holds RD-80039, 18,240, for MTR-5106 on that day. The estimated reads are those of MTR-5103 (RD-80019 and RD-80020, behind BIL-5108, BIL-5109 and BIL-5101) and MTR-5101 (RD-80005 and RD-80006, behind BIL-5161 and BIL-5162).

MEV-5551 to MEV-5591: MTR-5124 (UP-4124, 40 Orchard Gate) sent continuous flow at 02:00 each day from 16 Oct 2026 to 25 Nov 2026, 41 days, all inside the period of BIL-5102 (27 Aug 2026 to 26 Nov 2026).

#### Refusals

| Operation | Answer | When |
|---|---|---|
| `get_read_exception_batch`, `list_read_exception_reviews` | 404, the id written out | the batch is not held |
| `save_read_exception_review` | 422, nothing saved | a proposed action or the proposal is not one of the words above, no row, or a row names an exception not in the batch ("RX-6105 is not in RXB-611 ... Nothing was saved.") |
| `list_meter_reads` | 200, an empty list and a sentence | nothing matches; no read is not a read of zero |

#### Things to know

- A saved review is a draft: version numbers from 1, earlier versions kept; no read is accepted, estimated or edited and no exception changes status. The read gives only `drafts_on_file`.
- The meter system keeps MTR-5116 on UP-4116 and holds no MTR-5199; the read of RX-6104 is held under MTR-5199 at UP-4116, as the meter reader wrote it.
- A read held back by validation is not counted in the daily average or as a read before another.
- The read exception batch is started by a clock each morning; there is no arrival for it.

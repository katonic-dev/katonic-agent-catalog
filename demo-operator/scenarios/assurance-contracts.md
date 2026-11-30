### The tickets and outages of the business contracts

The business customers area adds to the assurance system the tickets and outages of its service level cases: TT-6801 to TT-6808 and OUT-7801 to OUT-7807, all in the last whole month before the operator date, October 2026. They are ordinary tickets and outages and every read of the assurance system gives them. Two fields are added to them only: a ticket the customer raised carries `first_response` (the time, by whom, how), and a planned outage carries `notice_to_the_customer` (the day the notice was sent, and how). A planned outage here names no change request: `get_outage` says "It was planned." The business system's `get_service_level_month` reads them for a contract and a month.

| Outage | Service | When | Minutes | Planned | Ticket | What the records say of the cause |
|---|---|---|---|---|---|---|
| OUT-7801 | SVC-3550 | 7 Oct 2026, 09:10 to 09:40 | 30 | no | TT-6801 | Note 1 (service desk agent, 09:12): the site had power throughout. Note 3 (access engineer, 09:40): a failed line card of RES-2561, Larkstone's switch. |
| OUT-7802 | SVC-3550 | 21 Oct 2026, 10:05 to 11:40 | 95 | no | TT-6802 | Note 3 (field technician, 10:40): the customer's own power supply to the rack was switched off, confirmed on site by the customer's facilities contact. |
| OUT-7803 | SVC-3551 | 14 Oct 2026, 01:00 to 03:00 | 120 | yes, notice sent 6 Oct 2026 (8 days before) | TT-6803 | Planned work on RES-2562. |
| OUT-7804 | SVC-3551 | 27 Oct 2026, 02:00 to 03:00 | 60 | yes, notice sent 15 Oct 2026 (12 days before) | - | Planned work on RES-2562. |
| OUT-7805 | SVC-3552 | 12 Oct 2026, 14:02 to 14:24 | 22 | no | TT-6804 | Note 3 (access engineer, 14:24): port 5 of RES-2562 had failed. |
| OUT-7806 | SVC-3553 | 19 Oct 2026, 08:15 to 09:05 | 50 | no | TT-6807 | Note 3 (field technician, 08:58): road works of a contractor working for the town cut the cable. |
| OUT-7807 | SVC-3554 | 23 Oct 2026, 15:00 to 16:10 | 70 | no | TT-6808 | Note 3 (service desk agent, 15:20): the dairy's own power failed. Note 4 (field technician, 16:05): the power unit that failed was Larkstone's own. |

| Ticket | Service | Raised | First response | Minutes |
|---|---|---|---|---|
| TT-6801 | SVC-3550 | 7 Oct 2026 at 09:12 | 09:26, a call back | 14 |
| TT-6802 | SVC-3550 | 21 Oct 2026 at 10:07 | 10:48, a call back | 41 |
| TT-6803 | SVC-3551 | 14 Oct 2026 at 01:20 | 01:29, a call back | 9 |
| TT-6804 | SVC-3552 | 12 Oct 2026 at 14:05 | 14:17, a call back | 12 |
| TT-6805 | SVC-3552 | 19 Oct 2026 at 09:00 | 09:30, a call back | 30 |
| TT-6806 | SVC-3552 | 26 Oct 2026 at 16:10 | 16:28, an email | 18 |
| TT-6807 | SVC-3553 | 19 Oct 2026 at 08:20 | 08:36, a call back | 16 |
| TT-6808 | SVC-3554 | 23 Oct 2026 at 15:05 | 15:16, a call back | 11 |

All eight tickets are closed. None carries a closure record, so none is matched as a similar past ticket of a ticket of the first area.

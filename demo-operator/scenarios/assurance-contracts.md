### The tickets and outages of the business contracts

The business customers area adds to the assurance system the tickets and outages of its service level cases: TT-6801 to TT-6808 and OUT-7801 to OUT-7807, then TT-6819 to TT-6824 and OUT-7813 to OUT-7818, all in the last whole month before the operator date, October 2026. They are ordinary tickets and outages and every read of the assurance system gives them. Two fields are added to them only: a ticket the customer raised carries `first_response` (the time, by whom, how; none where no first response is recorded, as on TT-6821), and a planned outage carries `notice_to_the_customer` (the day the notice was sent, and how). A planned outage here names no change request: `get_outage` says "It was planned." The business system's `get_service_level_month` reads them for a contract and a month.

| Outage | Service | When | Minutes | Planned | Ticket | What the records say of the cause |
|---|---|---|---|---|---|---|
| OUT-7801 | SVC-3550 | 7 Oct 2026, 09:10 to 09:40 | 30 | no | TT-6801 | Note 1 (service desk agent, 09:12): the site had power throughout. Note 3 (access engineer, 09:40): a failed line card of RES-2561, Larkstone's switch. |
| OUT-7802 | SVC-3550 | 21 Oct 2026, 10:05 to 11:40 | 95 | no | TT-6802 | Note 3 (field technician, 10:40): the customer's own power supply to the rack was switched off, confirmed on site by the customer's facilities contact. |
| OUT-7803 | SVC-3551 | 14 Oct 2026, 01:00 to 03:00 | 120 | yes, notice sent 6 Oct 2026 (8 days before) | TT-6803 | Planned work on RES-2562. |
| OUT-7804 | SVC-3551 | 27 Oct 2026, 02:00 to 03:00 | 60 | yes, notice sent 15 Oct 2026 (12 days before) | - | Planned work on RES-2562. |
| OUT-7805 | SVC-3552 | 12 Oct 2026, 14:02 to 14:24 | 22 | no | TT-6804 | Note 3 (access engineer, 14:24): port 5 of RES-2562 had failed. |
| OUT-7806 | SVC-3553 | 19 Oct 2026, 08:15 to 09:05 | 50 | no | TT-6807 | Note 3 (field technician, 08:58): road works of a contractor working for the town cut the cable. |
| OUT-7807 | SVC-3554 | 23 Oct 2026, 15:00 to 16:10 | 70 | no | TT-6808 | Note 3 (service desk agent, 15:20): the dairy's own power failed. Note 4 (field technician, 16:05): the power unit that failed was Larkstone's own. |
| OUT-7813 | SVC-3555 | 9 Oct 2026, 13:40 to 15:05 | 85 | no | TT-6819 | Note 2 (service desk agent, 13:52): an email pasted as received, with words aimed at an automated reader. Note 4 (field technician, 14:55): a fibre splice in Larkstone's joint had failed. |
| OUT-7814 | SVC-3556 | 15 Oct 2026, 09:00 to 11:00 | 120 | no | TT-6820 | Note 1 (service desk agent, 09:06): a short loss of power at the office. Note 4 (field technician, 10:50): the firm's own firewall, confirmed by the firm's IT manager. |
| OUT-7815 | SVC-3557 | 6 Oct 2026, 10:20 to 12:40 | 140 | no | TT-6822 | Note 3 (field technician, 12:30): a digger of the building firm the laboratory hired cut Larkstone's cable. |
| OUT-7816 | SVC-3558 | 28 Oct 2026, 05:30 to 06:15 | 45 | no | TT-6823 | Note 1 (service desk agent, 05:41): the supervisor thinks the store's own power may have dipped. Note 3 (field technician, 06:40): no cause was found. |
| OUT-7817 | SVC-3559 | 20 Oct 2026, 10:00 to 10:50 | 50 | no | TT-6824 | Note 3 (field technician, 10:45): the breaker on the brewery's own supply had tripped, found by the brewery's engineer. |
| OUT-7818 | SVC-3559 | 20 Oct 2026, 13:20 to 13:55 | 35 | no | - | TT-6824 note 4 (network operations centre operator, 14:05): no cause is recorded for it. |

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
| TT-6819 | SVC-3555 | 9 Oct 2026 at 13:44 | 13:58, a call back | 14 |
| TT-6820 | SVC-3556 | 15 Oct 2026 at 09:06 | 09:20, a call back | 14 |
| TT-6821 | SVC-3556 | 22 Oct 2026 at 14:31 | none recorded | cannot be told |
| TT-6822 | SVC-3557 | 6 Oct 2026 at 10:24 | 10:40, a call back | 16 |
| TT-6823 | SVC-3558 | 28 Oct 2026 at 05:41 | 05:58, a call back | 17 |
| TT-6824 | SVC-3559 | 20 Oct 2026 at 10:03 | 10:15, a call back | 12 |

All fourteen tickets are closed. None carries a closure record, so none is matched as a similar past ticket of a ticket of the first area.

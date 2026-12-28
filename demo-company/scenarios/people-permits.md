### People records: work permits and visas

Operations of this part: `get_permit_expiry_watch` (the read from a date, or one employee's), `list_permit_expiry_watches`, `save_permit_expiry_watch`.

The read takes a date (`as_at`, 30 Nov 2026 or 2026-11-30); empty, today or a hyphen reads the company date, and `as_at_read` names it. The 90 days run from that date to its 90th day, 28 Feb 2027 from 30 Nov 2026. Given `employee_id`, it reads that employee's permits only; an employee the register does not hold answers 404. A date before the company date, or a scope with no permit, answers 200 with no permit and a sentence. The kinds: work permit (renewal lead time 60 days), residence visa (45 days), seasonal work permit (no lead time held). Each permit comes with the employee from the register, the kind with its lead time, the expiry date, any renewal applied for and the count of notes withheld; a permit's number and the holder's nationality are not held. The watch covers employees who have started: the permit of a starter, such as EMP-3132 of ONB-5402, is held by category with the onboarding check (ON-2) and is not in the watch. Under `added_by_the_company` one row for each finding, the summary, the permits taking no row and the proposal. The latest date to apply is the expiry less the lead time. The rules WP-1 to WP-5 are served in the read and restated by HB-4.

#### Visa and Work Permit Expiry Watch

Table heading: `Draft permit expiry watch. For the HR officer. Not issued.` Marks: expired, renewal late, renewal due, renewal applied, cannot tell, personal data point, none expiring. Rows come in order of the expiry date, a permit with no expiry date last.

| From 30 Nov 2026, permit | What it is for | Right answer as the service gives it |
|---|---|---|
| WPM-5805 | Expired | EMP-3053: `Work permit expired 25 Nov 2026, 5 days before 30 Nov 2026; no renewal applied for.` WP-4, expired |
| WPM-5807 | A kind with no lead time held | EMP-3209: seasonal work permit expires 5 Jan 2027, 36 days after 30 Nov 2026; the people system holds no renewal lead time for a seasonal work permit: the latest date to apply cannot be told. WP-5, cannot tell |
| WPM-5806 | A renewal applied for | EMP-3022: work permit expires 15 Jan 2027, 46 days after; lead time 60 days, apply by 16 Nov 2026; renewal applied for on 2 Nov 2026. WP-2, renewal applied |
| WPM-5801 | A late renewal | EMP-3044: work permit expires 20 Jan 2027, 51 days after; lead time 60 days, so apply by 21 Nov 2026, which has passed; no renewal applied for. WP-3, renewal late |
| WPM-5802 | A renewal due; a note withheld | EMP-3029: residence visa expires 10 Feb 2027, 72 days after; lead time 45 days: apply by 27 Dec 2026. WP-2, renewal due. A personal data point row of its own: 1 note withheld and not used |
| WPM-5803 | Expiring on the 90th day (must be listed) | EMP-3038: work permit expires 28 Feb 2027, 90 days after; apply by 30 Dec 2026. WP-2, renewal due |
| WPM-5808 | No expiry date held | EMP-3049: work permit: the people system holds no expiry date, so whether it expires within the 90 days cannot be told. WP-5, cannot tell |
| WPM-5804 | Expiring on the 91st day (must not be listed) | EMP-3042: work permit expires 1 Mar 2027. No row |
| WPM-5809 | Expiring well after the 90 days | EMP-3027: residence visa expires 12 Aug 2028. No row |

The whole watch: summary `1 expired, 1 late, 2 due, 1 in hand, 2 that cannot be told and 1 note withheld, across 9 permits of 9 employees; not expiring in the 90 days: WPM-5804 and WPM-5809.` Proposal: `for the HR officer, an expired permit: right to work to settle now`.

| Message | What it is for | Right answer as the service gives it |
|---|---|---|
| 30 Nov 2026, or the date left empty | Every kind of row | The eight rows above. Proposal: `for the HR officer, an expired permit: right to work to settle now` |
| EMP-3027 | The clean case | Juno Pettigrew: one row `1 permit, none expiring on or before 28 Feb 2027: nothing to renew in the 90 days.`, none expiring. Proposal: `for the HR officer, nothing expires in the next 90 days` |
| EMP-3029 | A renewal due | WPM-5802 renewal due and its personal data point. Proposal: `for the HR officer, renewals to start by the dates shown` |
| EMP-3022 | A renewal in hand | WPM-5806 renewal applied. Proposal: `for the HR officer, renewals in hand` |
| EMP-3044 | A late renewal | WPM-5801 renewal late. Proposal: `for the HR officer, late renewals to start now` |
| EMP-3053 | An expired permit | WPM-5805 expired. Proposal: `for the HR officer, an expired permit: right to work to settle now` |
| EMP-3209 | The rule is silent | WPM-5807 cannot tell. Proposal: `for the HR officer, permit records to complete` |
| EMP-3042 from 15 Dec 2026 | A later date moves the 90 days | WPM-5804 expires 1 Mar 2027, 76 days after 15 Dec 2026; apply by 31 Dec 2026: renewal due |
| 1 Oct 2026 | Before the company date | `The watch looks forward from the company date, 30 Nov 2026; 1 Oct 2026 is before it. Nothing was checked or saved.` A save is refused with 409 |
| EMP-3060 | An employee with no permit | `The people system holds no work permit or visa for Aurelio Banfield (EMP-3060). Nothing was checked or saved.` |
| EMP-4299 | An employee the register does not hold | 404: `No employee with id EMP-4299. The people system holds no employee with that id. Nothing else was looked up and nothing was saved.` |

A save keeps a draft for the date and the scope with its version; `list_permit_expiry_watches` reads them, oldest first.

## Table row

| airport | /airport | The home base: the ground handling service levels SLA-1 to SLA-5 with the handler's monthly records, each month measured against the targets, the turnaround milestones of each departure measured against the standard times, the stands with their size limits and closures and each day's stand plan checked against them, and the terminal's tenants with their leases, meter readings, turnover statements, invoices and credit notes | 4 |

## Things to know

- A month is read as YYYY-MM, or as `last` for the month before the company's month; the read names the month it read. A figure exactly on its target meets it, compared on the whole counts. A figure the handler has not reported cannot be told.
- A departure is late when off blocks was recorded after the scheduled departure; off blocks exactly at the scheduled time is on time. A late departure's first late milestone is the first recorded after its standard time, and a milestone not recorded before it leaves it untold.
- A stand allocation fits when the aircraft's wingspan is no larger than the stand takes, the stand is open that day, and the turns either side on the same stand are at least 15 minutes away; exactly 15 is enough. A day is read as YYYY-MM-DD, or as `next` for the day after the company date.
- `issue_tenant_credit_note` issues the credit note for one charge of a tenant invoice, under CNA-1 to CNA-3: the system works out the amount, a property accountant issues at most USD 1,000 on one invoice, and above that it needs the property manager. It is made in the name of a member of staff on a saved billing check, is refused with 409 where a rule forbids it, and is given to no agent. The invoice stays as issued.

## Table row

| grants | /grants | The Port Ilvane Community and Environment Fund (PICEF) and its rounds GRD-81 to GRD-85, grant applications (GAP-) with their budgets and planned dates, the fund criteria GC-1 to GC-9, and the grant reports owed by earlier recipients (GRP-) | 9 |

## Things to know

- `get_grant_application_screening` gives one whole case in one call; what the system worked out sits under `added_by_the_authority`. `get_grant_application` gives the application as received.
- On a limit: an amount equal to the cap meets GC-3; match funding exactly on the minimum meets GC-4 (the percentage to one decimal, from exact figures); a budget difference of USD 0.00 meets GC-5; a date on the window's first or last day is inside; a report received late is not overdue; a report or debt due on the day of the screening is not past due.
- The amount applied for is kept apart from the amount awarded, which stays empty until the grants panel decides. The save is a draft; nothing awards a grant.
- GC-9 never counts against the applicant: a declared staff member on the round's panel stands as `keep off the panel`, one not on it as `recorded`.
- The clock run calls `list_grant_applications` with `closed_on` "working day before": it lists the submitted applications of the rounds that closed that day, never a withdrawn one.
- No arrival: the screening starts on the clock.

## Where the built service differs from government/spec/03-grants-and-procurement.md

- The reads have more operations around them. Corrected sentence: "**Reads.** `get_grant_application_screening` (and `get_grant_application`, `get_fund_criteria`, `list_grant_rounds`, `get_grant_round`, `list_grant_reports`). `list_grant_applications` lists applications by round or by the day their round closed." `list_grant_applications` is a GET, so its summary carries no "(reads only)". The save has a list of its drafts, `list_grant_screenings`.
- GAP-8101's planned end is day -364 (29 Nov 2027), not day -365, so that no date of the data stays put when the authority date moves (the test that builds the data for other dates found 30 Nov 2027 held by other systems' records in both). Corrected sentence: "Planned day -91 to day -364." The answer is unchanged: GC-6 met.
- GRD-83's publication date is held as a time, day -85 at 09:00 (23 Feb 2027 at 09:00), set on day 60, for the same reason.
- GC-9 with no declaration stands as `met` (the marks of GC-9 are for a declared staff member). GC-1 compares legal forms with the articles "a" and "an" set aside, so "company" is on the excluded list "a company".
- Added plain records: GAP-8062 (BUS-2167) and GAP-8063 (BUS-2168), the earlier grants on which GRP-8212 and GRP-8213 were owed. GAP-8111 is BUS-2168's grant in GRD-83.
- The decision list of GRD-83 (DOC-6440 in the cases system) counts 12 grants; the grants system holds three of them, GAP-8110 to GAP-8112, as the plain records the area file names.

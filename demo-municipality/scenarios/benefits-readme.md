## Table row

| benefits | /benefits | Hardship assistance applications with the household, income, savings and evidence, the eligibility rules EL-1 to EL-9 with their thresholds and caps, and the assistance already paid (PAY-) | 8 |

## Things to know

- `get_assistance_assessment` gives one whole case in one call; what the system worked out sits under `added_by_the_authority`. `get_assistance_application` gives the application as received.
- On a limit: exactly 6 whole months is met; income equal to the threshold is met; savings of USD 3,000.00 exactly are not below the cap; a payment of the same kind on the same date 12 months before counts; income evidence dated the same day of the month three months before is in date.
- A payment of another kind never counts for EL-4. A kind with no cap stands as rules silent under EL-5. EL-1 stands as disagree when the registry and the application's own date fall on either side of 6 months.
- The amount applied for is kept apart from the amount awarded, which stays empty until the benefits officer decides. The save is a draft; nothing awards, refuses or pays.
- The registry's residents of group 2 carry `in_city_since`, the date since which the registry holds them as living in the city. EL-1 reads it.
- Arrival: `assistance-application` (HAA-7170 onwards, three rotating templates).

## Where the built service differs from government/spec/02-citizen-services.md

- The reads have more operations around them. Corrected sentence: "**Reads.** `get_assistance_assessment` (and `get_assistance_application`, `get_eligibility_rules`, `list_assistance_applications`, `list_assistance_payments`, `get_assistance_payment`)." The save has a list of its drafts, `list_eligibility_assessments`.
- HAA-7101: PAY-7203 was paid on 30 Mar 2026 (day 245), 242 days before the application date of 27 Nov 2026.
- PAY-7205 is dated 3 Mar of the authority year, built from the calendar rather than as day 272, so that for other authority dates it does not fall on a date another system holds. For 30 Nov 2026 it is 3 Mar 2026, 267 days before HAA-7103's application, as the area file gives.
- EL-6 out of date or not held, and EL-7 not held, stand as `missing` (the marks hold no "out of date"). EL-9 stands as `met` and gives the date.
- HAA-7105's guardian's payslip is called "payslip of the guardian"; its tenancy agreement is in the name of RES-3180.
- HAA-7101's household is RES-3186 and two children not on the register; HAA-7104's is RES-3182, a partner and two children not on the register.

## Table row

| benefits | /benefits | Hardship assistance applications with the household, income, savings and evidence, the eligibility rules EL-1 to EL-9 with their thresholds and caps, and the assistance already paid (PAY-) | 12 |

## Things to know

- `get_assistance_assessment` gives one whole case in one call; what the system worked out sits under `added_by_the_authority`. `get_assistance_application` gives the application as received.
- An application's evidence is held as text (`get_assistance_application_file`, `get_evidence_document`, ids `HAE-`), with the registry's record of each resident beside it (`get_resident_record`); `work_out_assistance_figures` is a POST that only works out months, sums, ages and dates, and saves nothing.
- On a limit: exactly 6 whole months is met; income equal to the threshold is met; savings of USD 3,000.00 exactly are not below the cap; a payment of the same kind on the same date 12 months before counts; income evidence dated the same day of the month three months before is in date.
- A payment of another kind never counts for EL-4. A kind with no cap stands as rules silent under EL-5. EL-1 stands as disagree when the registry and the application's own date fall on either side of 6 months.
- The amount applied for is kept apart from the amount awarded, which stays empty until the benefits officer decides. The save is a draft; nothing awards, refuses or pays.
- The registry's residents of group 2 carry `in_city_since`, the date since which the registry holds them as living in the city. EL-1 reads it.
- Arrival: `assistance-application` (HAA-7170 onwards, three rotating templates).

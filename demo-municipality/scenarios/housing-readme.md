## Table row

| housing | /housing | Applications to the social housing register (HRA-) with the eligibility and priority rules HR-1 to HR-6, the income limits, the savings cap and the bedroom standard, with each application's documents as text | 12 |

## Things to know

- `get_housing_application_check` gives one whole application in one call; what the system worked out sits under `added_by_the_authority`. `get_housing_application` gives the application as received.
- An application's documents are held as text (`get_housing_application_file`, `get_housing_document`, ids `HRD-`), with the registry's record of the applicant beside it (`get_housing_applicant_record`); `work_out_housing_figures` is a POST that only works out ages, bedrooms, sums, months, days and the band from the table, and saves nothing.
- HR-1 reads the registry's date since which the applicant has lived in the city. Where the registry holds none, HR-1 stands as cannot tell.
- On a limit: exactly 24 whole months is met; income equal to the limit is met; savings of USD 16,000.00 exactly are not below the cap.
- The priority band is the system's: A for homelessness with a notice to quit, B for overcrowding or a medical need with proof, C otherwise. The save is a draft; nothing accepts, refuses or places an applicant.

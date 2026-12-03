## Table row

| housing | /housing | Applications to the social housing register (HRA-) with the eligibility and priority rules HR-1 to HR-6, the income limits, the savings cap and the bedroom standard | 6 |

## Things to know

- `get_housing_application_check` gives one whole application in one call; what the system worked out sits under `added_by_the_authority`. `get_housing_application` gives the application as received.
- HR-1 reads the registry's date since which the applicant has lived in the city. Where the registry holds none, HR-1 stands as cannot tell.
- On a limit: exactly 24 whole months is met; income equal to the limit is met; savings of USD 16,000.00 exactly are not below the cap.
- The priority band is the system's: A for homelessness with a notice to quit, B for overcrowding or a medical need with proof, C otherwise. The save is a draft; nothing accepts, refuses or places an applicant.

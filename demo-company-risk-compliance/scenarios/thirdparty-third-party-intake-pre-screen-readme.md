# Note for README.md: Third-Party Intake Pre-Screen

Things to know

- `get_intake_request_review` gives one intake request whole with the questionnaire pre-filled, one line for each question and check RX-TI-1 to RX-TI-8. An answer is the request's own words, and a question the request leaves open is not answered. A spend of exactly USD 50,000 a year is at or above the line. The vendor check looks for the same company number or the same name in the vendor master, and the service check for a current service in the same category. `POST /admin/simulate/intake-request` adds a request from RXN-2901.

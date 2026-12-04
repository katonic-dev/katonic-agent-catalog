# Note for README.md: Risky Sign-In Investigation

Things to know

- `get_sign_in_investigation_risk` gives one investigation whole with each rule SE-RS-1 to SE-RS-5 measured on the account's sign-ins in the window: risk found, not enough records where a place is not located, or no risk found. Exactly 900 km an hour is not a risk; exactly three prompts and ten failures are. `save_investigation_note` saves a draft for the identity security engineer and changes nothing else. `POST /admin/simulate/sign-in-risk` adds an investigation from SERI-8901.

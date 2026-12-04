# Note for README.md: Containment Request Preparation

Things to know

- `get_containment_ask_request` gives one ask whole with each containment rule checked, ready or not ready, and the request prepared where every rule is ready. Exactly two pieces of evidence is enough. `save_containment_request` saves a draft for the security operations lead and changes nothing else. `POST /admin/simulate/containment-asked` adds an ask from SECQ-9891.

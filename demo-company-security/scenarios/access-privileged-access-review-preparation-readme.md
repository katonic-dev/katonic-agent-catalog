# Note for README.md: Privileged Access Review Preparation

Things to know

- `get_privileged_review_proposals` gives one review whole with a proposal for each assignment of the role: propose remove, owner to confirm for a service account, or propose keep. Exactly 90 days unused counts; exactly 30 days never used does not. `save_privileged_review_pack` saves a draft for the role's owner and changes nothing else. `POST /admin/simulate/privileged-review` adds a review from SEPV-8901.

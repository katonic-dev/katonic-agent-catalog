## Table row (the rollout part of the meter data system; add its count to the meter row)

| meter (rollout batches) | /meter | The weekly batches of the smart meter rollout with each failed installation as the installer recorded it, and the rollout rules SM-1 to SM-5 | 4 (list_rollout_batches, get_rollout_batch, list_rollout_exception_reviews, save_rollout_exception_review) |

## Things to know

- The read of a batch groups the failed installations by the cause the installer recorded, in the order of the rules, and says for each whether a revisit is needed and what it needs. A cause not recorded cannot be told.
- An exception review is a draft; nothing books a revisit or contacts a customer.

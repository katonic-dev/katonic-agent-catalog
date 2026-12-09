## Table row

| cases | /cases | The post: items the post room scans and the shared mailboxes receive (PST-), the kinds of paper and the urgency rules, a search of the cases of every system, the figures worked out for what a reader finds in an item, and triages saved as drafts, a part of the case system | 10 |

## Things to know

- `get_post_item` gives an item as it arrived, with the reference the sender quotes as written, and nothing more: no kind, no case, no urgency. Reading it is the reader's work.
- `search_authority_cases` and `get_authority_case` read the cases of every system, open and closed, by reference, by name and by address: id, system, kind, party's name and address and status, and no more. They read the same seed as the other systems.
- `work_out_post_figures` takes the kind, the cases and the dates a reader found, and gives each date read, the working days from the day of the check, the urgency rule it meets, the teams, whether each case is open and the registry flags. It reads only.
- The save is a draft; it refuses a quote not in the item and an id the authority does not hold. Nothing is filed.
- The right answers of the nineteen items are kept with the seed (`seed_cases_post.right_answers`) and served by no operation.
- Arrival: `post-item` (PST-7370 onwards, three rotating templates).

## Table row

| cases | /cases | The post: items the post room scans and the shared mailboxes receive (PST-), the kinds of paper and the urgency rules, a search of the cases of every system, the figures worked out for what a reader finds in an item, and triages saved as drafts, a part of the case system | 10 |

## Things to know

- `get_post_item` gives an item the post room scanned or a shared mailbox received as it arrived, with the reference the sender quotes as written, and nothing more: no kind, no case, no urgency. Reading it is the reader's work.
- `search_authority_cases` searches the cases of every system (benefits, housing, licensing, parking and the case system's own) by reference, by name and by address, open and closed, and gives each case's id, system, kind, party's name and address and status, and no more. `get_authority_case` reads one case's header. They read the same seed the other systems serve.
- `get_post_kinds` gives the kinds of paper PK-1 to PK-13 with the team of each, and `get_post_urgency_rules` the urgency rules UR-1 to UR-3. `get_case_business` reads a business of the register.
- `work_out_post_figures` takes the kind, the cases and the dates a reader found, and gives each date read and written out, the working days from the day of the check, the urgency rule it meets, the team of the kind and of each case, whether each case is open, and the registry flag of each resident named. It reads only.
- The save is a draft; it refuses a quote not in the item and an id the authority does not hold. Nothing is filed.
- The right answers of the nineteen items are kept with the seed (`seed_cases_post.right_answers`) and served by no operation.
- Arrival: `post-item` (PST-7370 onwards, three rotating templates).

### Shutdown Scope Review

Planned shutdowns, each with a freeze date and a work list of items with their justifications. One read, `get_scope_review_case`, gives the planned shutdown whole with every rule measured; `save_scope_review` saves a draft and `list_scope_reviews` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| SS-1 | a late addition | An item added after the freeze date with no approved scope change is a late addition. An item added on the freeze date is not late, and an item added after it with an approved scope change keeps to the rule; the row says so. |
| SS-2 | the justification | An item that names no justification is marked no justification. |
| SS-3 | a justification that stands | An inspection finding must be a failed record of the item's asset, and a change an approved change of the operations system. One that is not is marked query, with what the record is. |
| SS-4 | the category | An item whose category the scope rules do not cover is marked rules silent. |
| SS-1, SS-2, SS-3 | an item that keeps to the rules | An item that keeps to all three has one row, marked met, with when it was added and the justification that stands. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `TAR-7101` | Every item kept to the rules, one added on the freeze date | SS-1, SS-2, SS-3 met; SS-1, SS-2, SS-3 met; SS-1, SS-2, SS-3 met | for the shutdown manager, scope in line with the rules |
| `TAR-7102` | A late addition and an item with no justification | SS-1, SS-2, SS-3 met; SS-1 late addition; SS-2 no justification | for the shutdown manager, items to challenge |
| `TAR-7103` | A change that is not approved, and a late addition with an approved scope change | SS-3 query; SS-1, SS-2, SS-3 met; SS-1, SS-2, SS-3 met | for the shutdown manager, items to challenge |
| `TAR-7104` | An item of a category the rules do not cover | SS-1, SS-2, SS-3 met; SS-4 rules silent | for the shutdown manager, the scope rules are silent |
| `TAR-7199` | Not held | The read answers 404: "No planned shutdown with id TAR-7199. The integrity system holds no planned shutdown with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/shutdown-scope-review/tests.yaml) give the least a right reply holds.

The change `MOC-3102` behind the queried item of `TAR-7103` is decided on the operations system. Once it is approved there, every item of `TAR-7103` is met and the proposal is "for the shutdown manager, scope in line with the rules". If it is rejected, the row stays a query and says that the change is rejected.

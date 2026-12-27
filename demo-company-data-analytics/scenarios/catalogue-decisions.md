### Who decides in the data catalogue system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_catalogue_authority_rules` gives the rules of who decides, each with the person who holds it. DT-AU-1, nobody decides on their own request, stands for every change and is in the section of the data warehouse.

| Rule | What it says | Who holds it |
|---|---|---|
| DT-AU-61 | The description of a table: The data steward of a table publishes its description. (DTPL-2) | data steward: as the record names |
| DT-AU-62 | Certifying a table: The data governance lead certifies a table once its steward has described it, a quality check covers it and no scanned column of it is still to be classified. (DTPL-3, DTPL-5) | data governance lead: Sidony Polwhele (EMP-3723) |

Every change names the member of staff in `decided_by`. A refusal of 409 or 404 gives the reason and changes nothing. The right answers hold on every company date.

#### Publish the description of a table

`publish_table_description` (change) writes a queued table's description, in the name of its data steward. It takes the saved draft (`draft_version`), the picks the draft was measured with (`picks`), the description, and what each column holds that the column dictionary has no entry for (`columns`). The business term and the grain must both be proposed when the picks are measured again, and the draft must name them. A description is one sentence at least (DTSD-4): three words or more, with a full stop at the end. No words on a column name a column that neither the table nor a table it is built from holds (DT-TD-3).

DTDR-405 is the request for DTT-25 support.CallbackRequests. Its picks: business term DTG-8 from "the customer to call", and grain "one row per CallbackId" from "One row per callback". CallbackId, ContactName, ContactPhone and RequestedDate have no entry in the column dictionary; Region has one.

| Request | Call | Right answer |
|---|---|---|
| DTDR-405 | EMP-3737 publishes, with the four columns described. | Published: the table, the request and the review hold the description and its date. |
| DTDR-405 | EMP-3737 publishes, with CallbackId, ContactName and ContactPhone described. | 409: "RequestedDate has no entry in the column dictionary and no words were sent for it. Every column is described (DT-TD-3). Nothing was published." |
| DTDR-405 | EMP-3737 publishes with the grain "one row per Region", from "GROUP BY Region", in the draft and in the picks. | 409: "the sample of 3 rows holds 2 rows with Region North, so the grain does not hold. The grain is not settled (DT-TD-2). Nothing was published." |
| DTDR-405 | EMP-3723 publishes. | 409: "By DT-AU-61 it is held by the data steward, Cubert Trewartha (EMP-3737). Nothing was published." |

`get_table` shows the description, its date and the words on each column (`column_descriptions`); `get_table_doc_review` shows the decision. The column dictionary is unchanged. Every other request for the same table gives the published description as the one the catalogue holds. Once the privacy steward has decided on ServicePhone of the scan DTPF-404, DTT-25 holds that column too, and it is described as well.

#### Certify a table

`certify_table` (change) marks a table certified, with who signed and when. The catalogue must hold a description of it, a quality check must cover it, and the privacy steward must have decided on every scanned column that matches a personal data pattern (DTPL-3, DTPL-5). What is missing is listed all at once. No agent drafts it, so it names no draft.

| Table | What is in the records | Call | Right answer |
|---|---|---|---|
| DTT-24 support.CaseContacts | Described, covered by DTN-5, no column to classify. | EMP-3723 certifies. | Certified. |
| DTT-24 support.CaseContacts | The same. | EMP-3737 certifies. | 409: "By DT-AU-62 it is held by the data governance lead, Sidony Polwhele (EMP-3723). Nothing was certified." |
| DTT-25 support.CallbackRequests | None of the three. | EMP-3723 certifies. | 409: "the catalogue holds no description of it, which its data steward, Cubert Trewartha (EMP-3737), publishes; no quality check covers it; in DTPF-404 the privacy steward has yet to classify ContactName, ContactPhone and ServicePhone. Nothing was certified." It is certified once the columns are confirmed, a check covers it and its description is published. |
| DTT-21 sales.RegionTargets | No description and no quality check. | EMP-3723 certifies. | 409, with both named. |
| DTT-14 sales.DailyRevenue | Certified at the start. | EMP-3723 certifies. | 409: "DTT-14 sales.DailyRevenue is certified already. Nothing was certified." |

`get_table` shows `certified` and, in `certification`, who signed and when.

#### One table from internal to certified

The changes of three systems meet on DTT-25 support.CallbackRequests. It starts internal, with columns to classify, no quality check and no description, and `certify_table` is refused until each step below is done. Steps 1 to 3 can be made in any order; made in this one, the description covers six columns.

| Step | Change | Who decides | What it leaves |
|---|---|---|---|
| 1 | `confirm_field_classification` on DTPF-404: ContactName and ContactPhone personal, ServicePhone not personal, with a reason. | EMP-3731 | DTT-25 is classified personal and holds ServicePhone. The access request DTY-809, checked before, needs a new check: the policy for personal data judges it. |
| 2 | `decide_check_proposal` on DTQ-505, ContactPhone: approve. | EMP-3043 | The monitor DTN-91 covers DTT-25. |
| 3 | `publish_table_description` on DTDR-405, with ContactName, ContactPhone, CallbackId, RequestedDate and ServicePhone described. | EMP-3737 | DTT-25 is described. |
| 4 | `certify_table` on DTT-25. | EMP-3723 | DTT-25 is certified, on the check DTN-91. `POST /admin/reset` gives the start back. |

#### What a decision moves

- A description published from DTDR-401 to DTDR-404 is the one every other request for that table gives, and a table certified is certified for every reader. Put the data back before an agent's case is marked.

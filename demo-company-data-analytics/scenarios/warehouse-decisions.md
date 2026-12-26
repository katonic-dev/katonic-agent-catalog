### Who decides in the data warehouse system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_warehouse_authority_rules` gives the rules of who decides, each with the person who holds it. DT-AU-1 stands for every change of every data and analytics system.

| Rule | What it says | Who holds it |
|---|---|---|
| DT-AU-1 | Nobody decides on their own request: Nobody decides on their own request, their own proposal or their own access. Their line manager does, or the next manager up where the line manager already decides on it in another role. This stands for every change of every data and analytics system. | Nobody. |
| DT-AU-11 | Access to a table: The data owner of the table approves an access request or declines it. (DTPL-1, DT-AR-4) | data owner: as the record names |
| DT-AU-12 | Access to a restricted or personal table: Access to a restricted table is approved by the data governance lead as well as the data owner, and access to a personal table by the privacy steward as well. Each may decline it. (DT-AR-4, DTPL-6) | data governance lead: Sidony Polwhele (EMP-3723), when the table is restricted; privacy steward: Delen Trezise (EMP-3731), when the table is personal |
| DT-AU-13 | Access the policy does not allow: Access for a department the access policy does not list is an exception. The data governance lead approves it as well, and every approval of it gives a reason. (DT-AR-1) | data governance lead: Sidony Polwhele (EMP-3723) |
| DT-AU-14 | A grant under recertification: The data owner keeps or revokes each grant of a recertification. Keeping a grant that is unused, or whose holder's role has changed, needs a reason. A grant held by a person whose department the access policy does not list is revoked. (DT-RA-4) | data owner: as the record names |
| DT-AU-15 | Whether a column is personal data: The privacy steward of a field scan confirms whether a column that matches a pattern is personal data. (DT-PD-3) | privacy steward: as the record names |

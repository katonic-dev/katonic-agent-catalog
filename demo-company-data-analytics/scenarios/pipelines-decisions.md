### Who decides in the pipelines and data quality system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_pipelines_authority_rules` gives the rules of who decides, each with the person who holds it. DT-AU-1, nobody decides on their own request, stands for every change and is in the section of the data warehouse.

| Rule | What it says | Who holds it |
|---|---|---|
| DT-AU-21 | A schema change: The data governance lead approves a schema change or sends it back. An asset that breaks with no owner on file has one named before the change is approved. (DT-SI-3) | data governance lead: Sidony Polwhele (EMP-3723) |
| DT-AU-22 | A change notice: The person who proposed the change sends its notice. A notice goes out 7 days or more before the change takes effect, exactly 7 included. (DT-CN-4) | change owner: as the record names |
| DT-AU-23 | A proposed quality check: The data owner of the table approves, changes or declines a check proposed for a column. A limit looser than the one proposed, or set where the history is unsettled, needs a reason. (DT-QR-2, DT-QR-4) | data owner: as the record names |
| DT-AU-24 | Closing a quality incident: The owner of the pipeline the monitor watches closes a quality incident, once the monitor's latest reading is within its limit. Where the cause is not on file, the owner gives it. (DT-QI-1, DT-QI-2) | pipeline owner: as the record names |

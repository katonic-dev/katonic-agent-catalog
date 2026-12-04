# Note for README.md: AI System Inventory Record

Things to know

- `get_inventory_record_question` gives the passages of a system's sources: procurement lines Q, registry entries G, project documents J and survey answers V. `get_inventory_record_review` takes an answer with a pick for each of purpose, owner, data and vendor (or none) and measures each: proposed, check the words, not a choice or none found; it checks the owner against the register, personal data against the processing records and the vendor against the third-party register. `POST /admin/simulate/ai-system-found` adds a system from RXAD-9901.

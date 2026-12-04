| erp | /erp | Master data: plants, lines, work centres, people with their skills, items, suppliers, customers; and the planning records | 0 |

Things to know

- The master data is fixed. `list_lines`, `list_people` (by role, plant or skill), `get_person`, `list_items`, `get_item` (the MCP read), `list_suppliers` and `get_supplier` read it.
- Planning groups PLG-6101 to PLG-6105 each plan made items at one plant; `get_shortage_outlook` sets out the components their open orders need in the next ten working days against stock and open purchase orders (`list_purchase_orders`).

## Table row

| registry | /registry | The fixed register both packs read: the three entities, 15 departments with 30 cost centres, the grades G1 to G7, 118 employees (EMP-3001 to EMP-3060, EMP-3150 to EMP-3153, EMP-3170, HR group 1's EMP-3100 to EMP-3137, HR group 2's EMP-3200 to EMP-3220 and HR group 3's EMP-3240 to EMP-3267 as named) with their positions, the positions with no holder, entity, grade, manager, start date and the approval limits each holds, 40 vendors (VEN-501 to VEN-540) with country, email domain, terms and the non-PO list, 25 customers (CUS-601 to CUS-620, CUS-640 to CUS-644), the invented banks and countries, and the approval matrix AL-1 to AL-9 | 8 |

## Things to know

- The register is fixed: no operation writes. Later groups add employees by appending rows to `EMPLOYEE_ROWS` (or a list of their own added to `EMPLOYEE_PARTS`) in `seed_registry.py`, each with a written start date that the service moves with the company date; vendors from VEN-550 go in `VENDOR_PARTS` the same way.
- Positions with no holder are rows of `POSITION_PARTS` (HR group 1's vacant and new seats POS-2102, POS-2104, POS-2110 to POS-2115 and POS-2140 to POS-2149), each with its entity, department, cost centre and grade; a held position takes its holder's grade and cost centre.
- The limits an employee holds are worked out from the grade (AL-1 to AL-5), the position (AL-6 POS-2001, AL-7 POS-2002, AL-8 POS-2060) and the department (AL-9: grade G5 or above in DEP-11, the finance controller, the chief financial officer). A new employee row needs no limits of its own.
- `approver_limit(d, employee_id, kind, on)` gives the highest limit an employee holds for a kind of approval (purchase orders, expense claims, requisitions, offers, payments, manual journals) on a date, and `covers(limit, amount)` whether it covers an amount; an amount equal to the limit is within it, and an employee holds nothing before the start date. `get_approval_matrix` gives the same through the service.
- The head of each department is the manager of its two cost centres (`manager_id`), the person who approves an invoice with no purchase order within their limit.

## Where the built service differs from finance/spec/01-payables.md

- The area file does not name a cost centre's manager (AP-8). The register gives each department a head, the manager of both its cost centres: DEP-11 EMP-3001, DEP-12 EMP-3014, DEP-13 EMP-3018, DEP-14 EMP-3020, DEP-15 EMP-3023, DEP-16 EMP-3028, DEP-17 EMP-3030, DEP-18 EMP-3032, DEP-19 EMP-3036, DEP-20 EMP-3039, DEP-21 EMP-3043, DEP-22 EMP-3045, DEP-23 EMP-3050, DEP-24 EMP-3054, DEP-25 EMP-3060.
- The register adds the invented countries as records (Meridia QM, Ostrenia QO, Calvaro QV) and the four banks as records BNK-1 to BNK-4; the area file names them only.

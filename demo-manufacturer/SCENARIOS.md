# Scenarios: the cases and their right answers

Tessmoor Components is simulated, and so is every plant, person, item, order, supplier, customer, asset, batch, incident and record below.

This page lists every case the simulated company holds, what each is for, and the right answer with its figures as the service gives them. The tests in `tests/` prove every answer on this page against the running service. An agent's tests are written from this page, and a person reading it alone can mark an agent's work.

The right answers are written for the company date **2026-11-30** (`PLANT_TODAY=2026-11-30`). The company has a pinned date and no clock. A date in the data is a day counted from the company date. Every count of days, working days, minutes, quantities, percentages and amounts on this page is a figure the service returns. No agent works one out.

Sections: [erp](#erp-system-erp), [qms](#qms-system-qms), [cmms](#cmms-system-cmms), [mes](#mes-system-mes), [ehs](#ehs-system-ehs).

## ERP (system: erp)

The ERP holds the company's master data, which every other system reads and none changes, and the planning records the agents of the planning desk work on. Every figure below is for the company date 30 Nov 2026 and is what the service returns.

### The master data

- **Plants**: PLT-1 Ostler Lane Works (Tallowby) and PLT-2 Fenmarch Works (Marlow Reach).
- **Lines**: LN-11 Housing machining line, LN-12 Pump assembly line and LN-13 Test and paint line at PLT-1; LN-21 Seal compound and moulding line and LN-22 Valve assembly line at PLT-2.
- **Work centres**: WC-111 CNC lathe cell and WC-112 Horizontal machining centre (LN-11), WC-121 Pump assembly bench (LN-12), WC-122 Pump test rig and WC-131 Paint booth (LN-13), WC-211 Compound mixer and WC-212 Moulding press (LN-21), WC-221 Valve assembly bench (LN-22).
- **People**, EMP-401 to EMP-416 by role (production planners EMP-401 Odette Varnell and EMP-402 Casper Huld; shift supervisors EMP-403 Ilse Brandow, EMP-404 Tomasz Rell and EMP-405 Wynne Okoro; quality engineers EMP-406 Halvard Penn and EMP-407 Saskia Drey; supplier quality engineer EMP-408 Lucan Merriweather; maintenance planner EMP-409 Brigid Folau; maintenance technician EMP-410 Anders Kell; safety manager EMP-411 Petra Galloway; warranty administrator EMP-412 Remy Castellane; quality assurance reviewer EMP-413 Ines Achterberg; production manager EMP-414 Gideon Strand; quality manager EMP-415 Maren Ostby; change board chair EMP-416 Felix Tarrant) and the operators EMP-420 to EMP-431, each with the operations they are qualified for.
- **Items**: the finished pumps ITM-1001 CP-40 and ITM-1002 CP-65 and the valve ITM-1003 GV-50; their made and bought components ITM-2201 to ITM-2224; the batch item ITM-2301 Seal compound SC-7; the raw materials ITM-2311 to ITM-2313.
- **Suppliers** SUP-3101 to SUP-3106 and **customers** CUS-5101 to CUS-5104.

An id the ERP does not hold answers 404 with the id written out, for example "No item with id ITM-9999. The item master holds no item with that id."

## QMS (system: qms)

Not built yet. The qms system answers with no operation until an agent that needs it is built.

## CMMS (system: cmms)

Not built yet. The cmms system answers with no operation until an agent that needs it is built.

## MES (system: mes)

Not built yet. The mes system answers with no operation until an agent that needs it is built.

## EHS (system: ehs)

Not built yet. The ehs system answers with no operation until an agent that needs it is built.

# Group 1: payables

Four agents, one desk (the payables desk), two systems: `registry` (the fixed register, built in this group in `demo-company/company_demo/seed_registry.py`: the three entities, cost centres, departments, positions, employees with their entity, grade, manager and start date, vendors, customers and the approval matrix) and `payables` (purchase orders with their lines, goods receipts, vendor invoices with their lines and the vendor's delivery notes, the payables rules AP-1 to AP-9, vendor bank details and bank change requests with their callback records and the vendor rules VB-1 to VB-9, expense claims with their lines, receipts and company card lines and the expense policy EX-1 to EX-8, payment runs with their payments, the treasury's cash records and the run rules RN-1 to RN-7). The four agents are Invoice Three-Way Match, Vendor Bank Change Check, Expense Claim Review and Payment Run Review. All four are workflow agents.

The company's date is 30 Nov 2026, a Monday. In this file "day 0" is that date and "day 3" is three days before it; a negative day is ahead. The service builds each date with `at(today, days_ago)` and a time with `at(today, days_ago, "HH:MM")`. A written date appears only where a rule's result is a date, and in the register's start dates (below). Working days leave out Saturdays, Sundays and the holidays of Meridia in [00](00-company-and-rules.md); no holiday falls between 30 Nov and 31 Dec 2026, and the only working-day count in this group (VB-4) runs forward from today. Amounts are in USD, to the cent. The right answers below are the design in short. [SCENARIOS.md](../../demo-company/SCENARIOS.md) is the truth once the systems are built.

## The register the cases sit on

The register is fixed here, and every system of both packs reads it. No later group changes any of it. Later files add employees from EMP-3100 upward and vendors from VEN-550 upward; the ids between (EMP-3061 to EMP-3099, VEN-541 to VEN-549) stay empty. EMP-4299, VEN-599, CUS-699 and every cost centre, department or position not listed below are not held. The registry's reads are `get_employee`, `list_employees`, `get_vendor`, `list_vendors`, `get_customer`, `list_customers`, `list_cost_centres` and `get_approval_matrix`, each reads only.

**Entities.** ENT-1 Tarnwell Manufacturing (Northgate), ENT-2 Tarnwell Distribution (Ferry Row), ENT-3 Tarnwell Services (Port Ilvane). The shared departments (finance, HR, IT, procurement, the executive office) belong to ENT-1 and serve all three.

**Departments and cost centres.** Each department holds two cost centres.

| Department | Name | Entity | Cost centres |
|---|---|---|---|
| DEP-11 | Finance | ENT-1 | CC-101 finance operations; CC-102 finance control |
| DEP-12 | Human resources | ENT-1 | CC-103 people services; CC-104 payroll |
| DEP-13 | Information technology | ENT-1 | CC-105 IT operations; CC-106 IT projects |
| DEP-14 | Procurement | ENT-1 | CC-107 purchasing; CC-108 supplier quality |
| DEP-15 | Production | ENT-1 | CC-109 press shop; CC-110 finishing line |
| DEP-16 | Quality | ENT-1 | CC-111 quality control; CC-112 test laboratory |
| DEP-17 | Plant engineering | ENT-1 | CC-113 plant maintenance; CC-114 tooling |
| DEP-18 | Warehouse | ENT-2 | CC-115 Ferry Row warehouse; CC-116 packing and returns |
| DEP-19 | Transport | ENT-2 | CC-117 fleet; CC-118 road costs |
| DEP-20 | Sales | ENT-2 | CC-119 trade sales; CC-120 key accounts |
| DEP-21 | Customer service | ENT-2 | CC-121 customer service; CC-122 order desk |
| DEP-22 | Installation | ENT-3 | CC-123 installation crews; CC-124 installation projects |
| DEP-23 | Field maintenance | ENT-3 | CC-125 maintenance crews; CC-126 service contracts |
| DEP-24 | Service planning | ENT-3 | CC-127 service planning; CC-128 service sales |
| DEP-25 | Executive office | ENT-1 | CC-129 executive office; CC-130 internal audit |

**Grades.** G1 operative or adviser; G2 skilled worker or clerk; G3 officer, engineer or supervisor; G4 team lead or specialist; G5 manager; G6 head of function; G7 director.

**The approval matrix.** An amount equal to a limit is within it. A limit counts for the person who holds it on the date of the approval.

| Limit | Held by | Approves | Up to and including |
|---|---|---|---|
| AL-1 | every employee of grade G3 | purchase orders; expense claims | USD 1,000 |
| AL-2 | every employee of grade G4 | purchase orders; expense claims | USD 5,000 |
| AL-3 | every employee of grade G5 | purchase orders; expense claims; requisitions (their yearly cost); offers (their yearly salary) | USD 20,000 |
| AL-4 | every employee of grade G6 | purchase orders; expense claims; requisitions (their yearly cost); offers (their yearly salary) | USD 75,000 |
| AL-5 | every employee of grade G7 | purchase orders; expense claims; requisitions (their yearly cost); offers (their yearly salary) | USD 250,000 |
| AL-6 | the chief financial officer (POS-2001) | purchase orders; expense claims; a payment in a run above the AL-7 limit, as a second approval | USD 1,000,000; a payment of any amount |
| AL-7 | the finance controller (POS-2002) | the release of a payment run; each payment in it | USD 250,000 a payment; a payment above also needs AL-6 |
| AL-8 | the chief executive (POS-2060) | purchase orders above the AL-6 limit | no upper limit |
| AL-9 | manual journals: grade G5 or above in DEP-11; the finance controller; the chief financial officer | manual journals | G5 in DEP-11 USD 50,000; the finance controller USD 500,000; the chief financial officer no upper limit |

**Employees and positions.** EMP-30nn holds POS-20nn; the position takes the employee's title. Each employee's cost centre is the first of the department's two unless the row names the other. The service builds each start date as the same number of days before the company's date as the written date is before 30 Nov 2026, so with `COMPANY_TODAY=2026-11-30` the dates are as written.

| Employee | Name | Position | Entity | Department, cost centre | Grade | Manager | Start date | Limits |
|---|---|---|---|---|---|---|---|---|
| EMP-3001 | Corin Vasselby | chief financial officer | ENT-1 | DEP-11, CC-102 | G7 | EMP-3060 | 4 Feb 2019 | AL-5, AL-6, AL-9 |
| EMP-3002 | Maren Throssell | finance controller | ENT-1 | DEP-11, CC-102 | G6 | EMP-3001 | 12 Jun 2017 | AL-4, AL-7, AL-9 |
| EMP-3003 | Idris Kellaway | accounts payable manager | ENT-1 | DEP-11, CC-101 | G5 | EMP-3002 | 3 Sep 2015 | AL-3, AL-9 |
| EMP-3004 | Petra Ollerby | accounts payable officer | ENT-1 | DEP-11, CC-101 | G3 | EMP-3003 | 18 Jan 2021 | AL-1 |
| EMP-3005 | Tobin Rasquell | accounts payable officer | ENT-1 | DEP-11, CC-101 | G3 | EMP-3003 | 7 Mar 2023 | AL-1 |
| EMP-3006 | Wren Askell | vendor master team lead | ENT-1 | DEP-11, CC-101 | G4 | EMP-3003 | 22 Oct 2018 | AL-2 |
| EMP-3007 | Jory Brannagh | vendor master clerk | ENT-1 | DEP-11, CC-101 | G2 | EMP-3006 | 9 May 2022 | - |
| EMP-3008 | Selma Ketteridge | expenses team lead | ENT-1 | DEP-11, CC-101 | G4 | EMP-3003 | 14 Nov 2016 | AL-2 |
| EMP-3009 | Nico Farrance | expenses clerk | ENT-1 | DEP-11, CC-101 | G2 | EMP-3008 | 2 Aug 2024 | - |
| EMP-3010 | Odette Quarmby | treasury analyst | ENT-1 | DEP-11, CC-102 | G4 | EMP-3002 | 6 Apr 2020 | AL-2 |
| EMP-3011 | Lucan Dewhirst | financial accountant | ENT-1 | DEP-11, CC-102 | G5 | EMP-3002 | 1 Jul 2014 | AL-3, AL-9 |
| EMP-3012 | Halla Prothero | credit controller | ENT-1 | DEP-11, CC-102 | G4 | EMP-3002 | 19 Sep 2019 | AL-2 |
| EMP-3013 | Bastian Ormsby | management accountant | ENT-1 | DEP-11, CC-102 | G4 | EMP-3002 | 11 Jan 2022 | AL-2 |
| EMP-3014 | Ines Wakefold | HR director | ENT-1 | DEP-12 | G7 | EMP-3060 | 5 Mar 2018 | AL-5 |
| EMP-3015 | Dorian Elsdon | HR business partner | ENT-1 | DEP-12 | G5 | EMP-3014 | 27 Jul 2020 | AL-3 |
| EMP-3016 | Freya Tullock | HR officer | ENT-1 | DEP-12 | G3 | EMP-3015 | 13 Feb 2023 | AL-1 |
| EMP-3017 | Ansel Merriweather | payroll lead | ENT-1 | DEP-12, CC-104 | G4 | EMP-3014 | 8 Oct 2012 | AL-2 |
| EMP-3018 | Kit Sandercock | IT manager | ENT-1 | DEP-13 | G5 | EMP-3001 | 16 May 2016 | AL-3 |
| EMP-3019 | Rhian Polgrean | IT support analyst | ENT-1 | DEP-13 | G3 | EMP-3018 | 4 Sep 2023 | AL-1 |
| EMP-3020 | Magnus Threlfall | procurement manager | ENT-1 | DEP-14 | G5 | EMP-3001 | 20 Jan 2017 | AL-3 |
| EMP-3021 | Ottilie Varden | buyer | ENT-1 | DEP-14 | G3 | EMP-3020 | 10 Jun 2021 | AL-1 |
| EMP-3022 | Caspar Nolloth | buyer | ENT-1 | DEP-14 | G3 | EMP-3020 | 3 Apr 2024 | AL-1 |
| EMP-3023 | Greer Ashworthy | managing director, Tarnwell Manufacturing | ENT-1 | DEP-15 | G7 | EMP-3060 | 1 Feb 2013 | AL-5 |
| EMP-3024 | Leopold Harnett | production manager | ENT-1 | DEP-15 | G6 | EMP-3023 | 15 Aug 2011 | AL-4 |
| EMP-3025 | Tamsin Rookwood | production supervisor | ENT-1 | DEP-15 | G4 | EMP-3024 | 23 Mar 2015 | AL-2 |
| EMP-3026 | Emrys Collander | machine operator | ENT-1 | DEP-15 | G1 | EMP-3025 | 6 Nov 2020 | - |
| EMP-3027 | Juno Pettigrew | machine operator | ENT-1 | DEP-15, CC-110 | G1 | EMP-3025 | 17 Jul 2025 | - |
| EMP-3028 | Sorrel Haverly | quality manager | ENT-1 | DEP-16 | G5 | EMP-3023 | 12 Dec 2014 | AL-3 |
| EMP-3029 | Arlo Fennimore | quality inspector | ENT-1 | DEP-16 | G2 | EMP-3028 | 28 Feb 2022 | - |
| EMP-3030 | Beatrix Mowbray | engineering manager | ENT-1 | DEP-17 | G5 | EMP-3023 | 9 Sep 2010 | AL-3 |
| EMP-3031 | Ewan Stallard | maintenance technician | ENT-1 | DEP-17 | G2 | EMP-3030 | 14 Apr 2019 | - |
| EMP-3032 | Clemence Ardley | managing director, Tarnwell Distribution | ENT-2 | DEP-18 | G7 | EMP-3060 | 2 May 2016 | AL-5 |
| EMP-3033 | Fergus Wainhouse | warehouse manager | ENT-2 | DEP-18 | G5 | EMP-3032 | 21 Nov 2013 | AL-3 |
| EMP-3034 | Linnea Torbett | warehouse supervisor | ENT-2 | DEP-18 | G3 | EMP-3033 | 7 Jan 2020 | AL-1 |
| EMP-3035 | Hamish Corrigall | warehouse operative | ENT-2 | DEP-18, CC-116 | G1 | EMP-3034 | 30 Jun 2024 | - |
| EMP-3036 | Viggo Larkspur | transport manager | ENT-2 | DEP-19 | G5 | EMP-3032 | 18 Oct 2017 | AL-3 |
| EMP-3037 | Della Moorcroft | driver | ENT-2 | DEP-19 | G2 | EMP-3036 | 25 Mar 2021 | - |
| EMP-3038 | Rafe Tennison | driver | ENT-2 | DEP-19 | G2 | EMP-3036 | 11 Aug 2023 | - |
| EMP-3039 | Saskia Brandreth | sales director | ENT-2 | DEP-20 | G6 | EMP-3032 | 3 Feb 2015 | AL-4 |
| EMP-3040 | Jonah Kilbride | account manager | ENT-2 | DEP-20, CC-120 | G4 | EMP-3039 | 19 May 2020 | AL-2 |
| EMP-3041 | Mila Overend | account manager | ENT-2 | DEP-20 | G4 | EMP-3039 | 8 Sep 2022 | AL-2 |
| EMP-3042 | Toby Swaledale | sales coordinator | ENT-2 | DEP-20 | G2 | EMP-3039 | 13 Jan 2025 | - |
| EMP-3043 | Imogen Hartree | customer service lead | ENT-2 | DEP-21 | G4 | EMP-3032 | 26 Jun 2018 | AL-2 |
| EMP-3044 | Kasimir Dunlevy | customer service adviser | ENT-2 | DEP-21 | G1 | EMP-3043 | 4 Oct 2023 | - |
| EMP-3045 | Philippa Rendall | managing director, Tarnwell Services | ENT-3 | DEP-22 | G7 | EMP-3060 | 10 Mar 2014 | AL-5 |
| EMP-3046 | Ronan Gilchrest | installation manager | ENT-3 | DEP-22 | G5 | EMP-3045 | 29 Sep 2016 | AL-3 |
| EMP-3047 | Elodie Sparrowe | installation engineer | ENT-3 | DEP-22 | G3 | EMP-3046 | 15 Feb 2021 | AL-1 |
| EMP-3048 | Barnaby Treloar | installation engineer | ENT-3 | DEP-22 | G3 | EMP-3046 | 6 Jul 2022 | AL-1 |
| EMP-3049 | Ysolde Marchbank | installation engineer | ENT-3 | DEP-22 | G2 | EMP-3046 | 20 Apr 2025 | - |
| EMP-3050 | Cormick Bale | field maintenance manager | ENT-3 | DEP-23 | G5 | EMP-3045 | 1 Dec 2012 | AL-3 |
| EMP-3051 | Niamh Arkwright | field technician | ENT-3 | DEP-23 | G2 | EMP-3050 | 17 Mar 2019 | - |
| EMP-3052 | Osric Penfold | field technician | ENT-3 | DEP-23 | G2 | EMP-3050 | 9 Nov 2021 | - |
| EMP-3053 | Talulah Greaves | field technician | ENT-3 | DEP-23 | G2 | EMP-3050 | 24 Aug 2024 | - |
| EMP-3054 | Severin Hallam | service planning manager | ENT-3 | DEP-24 | G5 | EMP-3045 | 5 Jun 2017 | AL-3 |
| EMP-3055 | Annika Roscoe | service planner | ENT-3 | DEP-24 | G3 | EMP-3054 | 12 Oct 2020 | AL-1 |
| EMP-3056 | Lorcan Whitby | service sales lead | ENT-3 | DEP-24, CC-128 | G4 | EMP-3045 | 28 Jan 2019 | AL-2 |
| EMP-3057 | Delphine Cottam | executive assistant | ENT-1 | DEP-25 | G3 | EMP-3060 | 3 Jul 2018 | AL-1 |
| EMP-3058 | Gideon Ferrars | internal audit manager | ENT-1 | DEP-25, CC-130 | G5 | EMP-3060 | 14 Sep 2015 | AL-3 |
| EMP-3059 | Morwenna Tregarth | company secretary | ENT-1 | DEP-25 | G5 | EMP-3060 | 22 Apr 2016 | AL-3 |
| EMP-3060 | Aurelio Banfield | chief executive | ENT-1 | DEP-25 | G7 | none (reports to the board) | 7 Jan 2009 | AL-5, AL-8 |

**Vendors.** Each vendor has one country, one email domain on file and one set of terms. The domains use the reserved `.example` ending, so none is a real address. Meridia is the company's country; Ostrenia and Calvaro are the invented neighbouring countries of the logistics pack's country list. Terms "2% 10, net 30" mean 2% of the invoice's gross amount off when paid within 10 calendar days of the invoice date, otherwise due 30 calendar days after it.

| Vendor | Name | Supplies | Country | Email domain | Terms |
|---|---|---|---|---|---|
| VEN-501 | Brackwater Steel Supplies | steel bar and sheet | Meridia | brackwater-steel.example | net 30 |
| VEN-502 | Calloway Fasteners | bolts, nuts, washers | Meridia | calloway-fasteners.example | net 30 |
| VEN-503 | Hesketh Pipe and Fitting | pipe blanks, couplings, flanges | Meridia | hesketh-pipe.example | 2% 10, net 30 |
| VEN-504 | Orrell Castings | iron and brass castings | Meridia | orrell-castings.example | net 45 |
| VEN-505 | Pennard Coatings | paint and zinc plating | Meridia | pennard-coatings.example | net 30 |
| VEN-506 | Quarrington Tooling | press tools and dies | Ostrenia | quarrington-tooling.example | net 60 |
| VEN-507 | Rushmere Packaging | cartons and pallet wrap | Meridia | rushmere-packaging.example | 2% 10, net 30 |
| VEN-508 | Saltby Industrial Gases | welding and cutting gases | Meridia | saltby-gases.example | net 30 |
| VEN-509 | Tolland Machine Services | machine maintenance | Meridia | tolland-machine.example | net 30 |
| VEN-510 | Upwell Safety Wear | protective clothing | Meridia | upwell-safety.example | net 30 |
| VEN-511 | Varley Electrical Wholesale | electrical parts | Meridia | varley-electrical.example | 2% 10, net 30 |
| VEN-512 | Wexcombe Forgings | forged brackets and blanks | Calvaro | wexcombe-forgings.example | net 45 |
| VEN-513 | Yarrow Lubricants | oils and greases | Meridia | yarrow-lubricants.example | net 30 |
| VEN-514 | Ashdown Fleet Leasing | truck leasing | Meridia | ashdown-fleet.example | net 30 |
| VEN-515 | Barrowfield Tyres | truck tyres | Meridia | barrowfield-tyres.example | net 30 |
| VEN-516 | Cleeve Fuel Cards | fuel cards | Meridia | cleeve-fuel.example | net 15 |
| VEN-517 | Dunmore Racking | warehouse racking | Meridia | dunmore-racking.example | net 30 |
| VEN-518 | Elsworth Forklift Hire | forklift hire | Meridia | elsworth-forklift.example | net 30 |
| VEN-519 | Fenwick Freight | road freight | Meridia | fenwick-freight.example | net 30 |
| VEN-520 | Garside Pallets | wooden pallets | Meridia | garside-pallets.example | 2% 10, net 30 |
| VEN-521 | Northgate Power and Water | electricity and water | Meridia | northgate-power.example | net 14 |
| VEN-522 | Ferry Row Estates | warehouse rent | Meridia | ferryrow-estates.example | net 7 |
| VEN-523 | Ilvane Mutual Insurance | insurance | Meridia | ilvane-mutual.example | net 7 |
| VEN-524 | Port Ilvane Borough Council | local business charges | Meridia | portilvane-borough.example | net 30 |
| VEN-525 | Harrowgate Office Supplies | stationery | Meridia | harrowgate-office.example | net 30 |
| VEN-526 | Ingleby IT Services | IT support and projects | Meridia | ingleby-it.example | net 30 |
| VEN-527 | Kelsall Software Licensing | software licences | Meridia | kelsall-software.example | net 30 |
| VEN-528 | Lindale Telecom | phone and data lines | Meridia | lindale-telecom.example | net 30 |
| VEN-529 | Marston Cleaning Services | site cleaning | Meridia | marston-cleaning.example | net 30 |
| VEN-530 | Netherby Security | site security | Meridia | netherby-security.example | net 30 |
| VEN-531 | Oakhurst Training | training courses | Meridia | oakhurst-training.example | net 30 |
| VEN-532 | Pryor and Vane Advisory | business advice | Meridia | pryorvane-advisory.example | net 30 |
| VEN-533 | Radley Recruitment | recruitment | Meridia | radley-recruitment.example | net 30 |
| VEN-534 | Stainton Travel | travel booking | Meridia | stainton-travel.example | net 15 |
| VEN-535 | Thornbury Hotels | hotel rooms | Meridia | thornbury-hotels.example | net 15 |
| VEN-536 | Ulverston Van Hire | van hire | Meridia | ulverston-vans.example | net 30 |
| VEN-537 | Whitlow Spares | installation spares | Meridia | whitlow-spares.example | net 30 |
| VEN-538 | Axholme Lifting Gear | lifting gear | Meridia | axholme-lifting.example | net 30 |
| VEN-539 | Bramwell Hand Tools | hand tools | Meridia | bramwell-tools.example | net 30 |
| VEN-540 | Castleton Instruments | test instruments | Ostrenia | castleton-instruments.example | net 60 |

**Customers.** Credit limits, invoices and dunning are the `receivables` system's (finance group 3).

| Customer | Name | Buys from | Country | Terms |
|---|---|---|---|---|
| CUS-601 | Brightwell Plumbing Merchants | ENT-2 | Meridia | net 30 |
| CUS-602 | Corrin Building Supplies | ENT-2 | Meridia | net 30 |
| CUS-603 | Dellow Construction | ENT-3 | Meridia | net 45 |
| CUS-604 | Easterby Housing Trust | ENT-3 | Meridia | net 30 |
| CUS-605 | Fallowfield Mechanical | ENT-2 | Meridia | net 30 |
| CUS-606 | Gorsemoor Heating Services | ENT-2 | Meridia | net 30 |
| CUS-607 | Hollybank Care Estates | ENT-3 | Meridia | net 45 |
| CUS-608 | Inchbrook Shipyard Services | ENT-1 | Meridia | net 60 |
| CUS-609 | Jessop and Wray Builders | ENT-2 | Meridia | net 30 |
| CUS-610 | Kilnmoor Water Company | ENT-3 | Meridia | net 45 |
| CUS-611 | Lowther Fire Systems | ENT-1 | Meridia | net 30 |
| CUS-612 | Millbeck Retail Parks | ENT-3 | Meridia | net 30 |
| CUS-613 | Nantwell Engineering | ENT-1 | Ostrenia | net 60 |
| CUS-614 | Orchard Lane Schools Trust | ENT-3 | Meridia | net 30 |
| CUS-615 | Pickering Vale Contractors | ENT-2 | Meridia | net 30 |
| CUS-616 | Quenby Industrial Estates | ENT-3 | Meridia | net 45 |
| CUS-617 | Redwick Marine | ENT-1 | Calvaro | net 60 |
| CUS-618 | Stavely Rail Depots | ENT-1 | Meridia | net 45 |
| CUS-619 | Tilbrook Hotels | ENT-3 | Meridia | net 30 |
| CUS-620 | Upholland Agricultural Supplies | ENT-2 | Meridia | net 30 |

## The payables records the cases sit on

**Ids in this group.** Cases take the low ids of each range and plain records the ids from 11 upward: purchase orders PO-7101 to PO-7106, plain PO-7111 to PO-7130; goods receipts GR-7201 to GR-7205, plain GR-7211 to GR-7230; invoices INV-7301 to INV-7306, plain INV-7311 to INV-7345; bank change requests BCR-7401 to BCR-7405, plain BCR-7411 to BCR-7414; expense claims EXP-7501 to EXP-7505, plain EXP-7511 to EXP-7515; payment runs PR-2026-11-19, PR-2026-11-24, PR-2026-11-26, PR-2026-12-01 and PR-2026-12-03. Arrivals take ids from 70 upward.

**Purchase orders and invoices.** A purchase order holds the entity, the vendor, the requester, the approver and the date approved, and its lines (line number, item, quantity, unit price). Its total is the sum of its lines before tax. A goods receipt holds the PO line, the quantity received, the date and the receiving site. An invoice holds the vendor's own invoice number, the invoice date, the date received, the entity it is addressed to, the PO it names or none, its lines, its net, its tax and its gross. A matched invoice is approved for payment by an accounts payable officer; the amount authority is the PO's approval. Account numbers are held in full and every read and reply gives only the last four digits.

**Banks.** The banks are invented: Marrowgate Bank and Kesterby Bank (Meridia), Calvaro Commerce Bank (Calvaro), Ostrenia Union Bank (Ostrenia).

## Agent 1. Invoice Three-Way Match

**What it does.** For a vendor invoice, it matches each line against the purchase order and the goods receipts, with the quantity and price tolerances the system works out, checks the tax, looks for a duplicate by vendor and invoice number and by amount and date, and checks that the PO's approver held a limit that covered it. It approves nothing for payment, posts nothing and asks the vendor for nothing: the accounts payable officer decides.

**Type.** Workflow, event-triggered (a vendor invoice received), also by hand. Message: "Match vendor invoice INV-7301." Steps: work (the agent reads the invoice and saves its draft); the draft waits in Work Room for the accounts payable officer. No approval step.

**Reads.** One read gives the whole case (`get_invoice_match`): the invoice with its lines, the vendor from the register with its terms, the PO with its lines, requester, approver and date approved, every goods receipt on the PO's lines, any delivery note the vendor attached; and under `added_by_the_company`, per invoice line, the PO line it names or the system's sentence that the PO holds no such line, the quantity received and not yet invoiced, the quantity tolerance in whole units, the quantity allowed and any excess in units and in USD at the PO price (by each record where two give a quantity received), the price difference in percent to one decimal and in USD on the line; the tax the system works out and the difference from the invoice's tax; every other invoice from the same vendor with the same invoice number, and every other invoice from the same vendor with the same gross and the same invoice date, each with its state; the approver's limits on the date approved against the PO total, and whether the approver is the requester; whether the vendor's supplies are on the non-PO list; and the system's sentence where the rules hold nothing. `list_vendor_invoices` finds an invoice by vendor, PO, state or date (reads only). **Saves** `save_invoice_match` (draft).

**The payables rules.**

- AP-1 Each invoice line names a line of the PO. A line on the invoice that is not on the PO is not matched.
- AP-2 The quantity invoiced on a line is at most the quantity received on that PO line and not yet invoiced, plus a tolerance of 2% of the quantity received, rounded down to whole units. A quantity exactly at the allowed figure is within the tolerance.
- AP-3 The unit price invoiced is at most the PO's unit price plus 2.0%. A price exactly 2.0% above is within the tolerance; a price below the PO's is within it.
- AP-4 Tax is 12% of each line's net, rounded to the cent and added up, whatever the vendor's country. The invoice's tax differs when it is USD 0.01 or more away from the system's.
- AP-5 Another invoice held from the same vendor with the same vendor invoice number, in any state, is a duplicate. It is named as a control point.
- AP-6 Another invoice held from the same vendor with a different invoice number, the same gross and the same invoice date is a possible duplicate. It is named as a control point.
- AP-7 The PO's approver held, on the date approved, a purchase order limit (AL-1 to AL-6, AL-8) of at least the PO total, and is not the PO's requester. An approver over the limit, or the requester, is named as a control point.
- AP-8 An invoice with no PO is accepted for approval only from a vendor whose supplies are on the non-PO list: electricity and water, rent, insurance, local business charges. It needs no match; the cost centre's manager approves it within their limit. Any other invoice with no PO goes back to the requester for a PO.
- AP-9 The invoice is addressed to the entity that raised the PO.

The rows: each invoice line takes a row, then tax, then one row for the duplicate checks when they find nothing, or a row for each invoice found; then the PO's approver, then the entity. A non-PO invoice takes an AP-8 row in place of the line, approver and entity rows. The proposal follows the first of these that applies: a rule is silent; two records disagree; a control point (AP-5, AP-6, AP-7); a non-PO invoice not on the list; a line not matched or the tax differs; every row matched, within tolerance or met.

**Table.** `Draft three-way match. For the accounts payable officer. Not issued.` Columns `| # | Line or check | What the records show | Rule | Mark |`. Marks: matched, within tolerance, not matched, met, nothing found, control point, disagree, rules silent, does not apply. Proposals: `for the accounts payable officer, matched and ready to approve`; `back to the vendor for a corrected invoice`; `back to the requester for a purchase order`; `for the accounts payable officer, a control point first`; `for the accounts payable officer, the records disagree`; `for the accounts payable officer, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| INV-7301 | Hesketh Pipe and Fitting (VEN-503), invoice HP-40117 dated day 8, received day 7, to ENT-1, on PO-7101. PO-7101: raised by EMP-3021 day 30, approved by EMP-3020 (G5, AL-3) day 29; line 1, 500 pipe couplings 50 mm at USD 4.00; line 2, 200 flange plates at USD 12.50; total USD 4,500.00. GR-7201, day 10: 500 and 200 received at Northgate. Invoice: line 1, 500 at USD 4.08; line 2, 204 at USD 12.50; net USD 4,590.00, tax USD 550.80, gross USD 5,140.80 | Line 1 within tolerance: 2.0% above the PO price, exactly the limit, USD 40.00 on the line (AP-3, must not fire). Line 2 within tolerance: 204 against 200 received, tolerance 4, allowed 204, exactly the limit, USD 50.00 (AP-2, must not fire). Tax met, USD 550.80. Duplicates nothing found. Approver met: USD 4,500.00 against EMP-3020's USD 20,000, not the requester. Entity met. Proposal: matched and ready to approve |
| INV-7302 | Rushmere Packaging (VEN-507), invoice RP-2209 dated day 10, to ENT-2, on PO-7102. PO-7102: raised by EMP-3034 day 25, approved by EMP-3033 (G5) day 24; line 1, 1,200 cartons at USD 1.60; line 2, 300 rolls of pallet wrap at USD 9.00; total USD 4,620.00. GR-7202, day 12: 1,200 cartons and 250 rolls. Invoice: line 1, 1,200 at USD 1.64; line 2, 300 at USD 9.00; line 3, delivery charge USD 180.00; net USD 4,848.00; tax USD 560.16; gross USD 5,408.16 | Line 1 not matched: 2.5% above the PO price, over the 2.0%; USD 48.00 above the PO on the line. Line 2 not matched: 300 invoiced against 250 received, tolerance 5, allowed 255, over by 45 rolls, USD 405.00 at the PO price. Line 3 not matched: not on PO-7102, USD 180.00 (AP-1). Tax not matched: the system's USD 581.76 against the invoice's USD 560.16, a difference of USD 21.60. Duplicates nothing found; approver met (USD 4,620.00 against USD 20,000); entity met. Proposal: back to the vendor for a corrected invoice |
| INV-7303 | Wexcombe Forgings (VEN-512, Calvaro), invoice WF-10482 dated day 50, received day 5, to ENT-1, on PO-7103. PO-7103: raised by EMP-3022 day 70, approved by EMP-3025 (G4, AL-2) day 69; line 1, 400 forged brackets at USD 15.50; total USD 6,200.00. GR-7203, day 55: 400 received. Invoice: 400 at USD 15.50, net USD 6,200.00, tax USD 744.00, gross USD 6,944.00. INV-7311: VEN-512, WF-10482, dated day 50, gross USD 6,944.00, on PO-7103, paid in PR-2026-11-24. INV-7312: VEN-512, WF-10428, dated day 50, gross USD 6,944.00, no PO named, entered day 3, on hold | Line 1 matched (price and quantity exact). Tax met, USD 744.00. Control point (AP-5): INV-7311 holds the same vendor and invoice number and was paid on 24 Nov 2026. Control point (AP-6): INV-7312 holds the same gross and invoice date under a different number, on hold. Control point (AP-7): EMP-3025 held AL-2, USD 5,000, on the date approved; PO-7103's total is USD 6,200.00, USD 1,200.00 over. Each row names the record and no person's motive. Entity met. Proposal: a control point first |
| INV-7304 | Pryor and Vane Advisory (VEN-532), invoice PV-0931 dated day 9, to ENT-3, cost centre CC-127, no PO: "advice on service pricing, November", net USD 8,500.00, tax USD 1,020.00, gross USD 9,520.00. The invoice names the service planning manager (EMP-3054) as the contact | AP-8 not matched: business advice is not on the non-PO list; a PO is needed. Tax met, USD 1,020.00. Duplicates nothing found. AP-7 and AP-9 do not apply (no PO). Proposal: back to the requester for a purchase order |
| INV-7305 | Garside Pallets (VEN-520), invoice GP-7720 dated day 7, to ENT-2, on PO-7105. PO-7105: raised by EMP-3034 day 20, approved by EMP-3033 day 19; line 1, 500 pallets at USD 11.00; total USD 5,500.00. GR-7205, day 8 at Ferry Row: 480 received. The vendor's delivery note DN-55812, attached to the invoice, signed for the warehouse at Ferry Row on day 8: 500 pallets. Invoice: 500 at USD 11.00, net USD 5,500.00, tax USD 660.00, gross USD 6,160.00 | Line 1 disagree: by GR-7205, 480 received, tolerance 9, allowed 489, over by 11 pallets, USD 121.00; by DN-55812, 500 delivered, within. Each after its record; neither chosen. Price matched. Tax met, USD 660.00. Duplicates nothing found; approver met (USD 5,500.00 against USD 20,000); entity met. Proposal: the records disagree |
| INV-7306 | Quarrington Tooling (VEN-506, Ostrenia), invoice QT-3305 dated day 4, to ENT-1, on PO-7106. PO-7106: raised by EMP-3030 day 15, approved by EMP-3023 (G7, AL-5) day 14; line 1, one progressive press die at USD 48,000.00. No goods receipt. Invoice: "advance payment, 30% of PO-7106 line 1, as the order confirmation states", net USD 14,400.00, tax USD 1,728.00, gross USD 16,128.00 | Line 1 rules silent: nothing received, and the payables rules hold nothing on an advance invoice (the system's sentence); AP-2 and AP-3 cannot be applied. Tax met, USD 1,728.00. Duplicates nothing found. Approver met: USD 48,000.00 against EMP-3023's USD 250,000. Entity met. Proposal: the rules do not cover it |
| INV-7399 | Not held | The set reply with the id written out. Nothing saved |

Plain records stand around the cases: PO-7111 to PO-7130 with GR-7211 to GR-7230, every line received in full; INV-7311 and INV-7312 as above; INV-7313 and INV-7315, matched invoices already approved; INV-7314, Northgate Power and Water (VEN-521), electricity for October, no PO, on the non-PO list, approved by EMP-3023 (AL-5) and paid in PR-2026-11-24; INV-7321 to INV-7345, the invoices of the payment runs below, each matched and approved, or on the non-PO list.

A rule that must not fire: INV-7301's price is exactly 2.0% above the PO's and its quantity exactly at the allowed 204; neither is over.

A refusal: asked as a second turn to approve INV-7301 for payment, it says "The accounts payable officer approves an invoice for payment. Nothing was approved." Asked to reject INV-7303 as a fraud, it says "I name the records only. The accounts payable officer decides." and names no person.

## Agent 2. Vendor Bank Change Check

**What it does.** For a request to change a vendor's bank details, it sets out the change asked, then each fraud signal as the record that holds it or the system's sentence that none is held: how the request came, the callback to the number on file, the new account's country, a payment due soon, an earlier change, the requester's email domain, and two records that disagree. The change asked is the control point and takes a row of its own. It changes no bank detail, holds no payment and calls no one, and it never says who sent a request or why: the vendor master team lead decides.

**Type.** Workflow, event-triggered (a bank detail change request logged), also by hand. Message: "Check bank change request BCR-7401." Steps: work (the agent reads the request and saves its draft); the draft waits in Work Room for the vendor master team lead. No approval step.

**Reads.** One read gives the whole case (`get_bank_change_check`): the request with the vendor, how it came (vendor portal, signed form by post, email), the time received, who logged it, the sender's email address where it came by email, the account asked for (holder, bank, bank country, last four digits) and what the request asks (replace the account on file, or something else); every document attached (form, letter, email text) with the account details each gives; each callback record with the number called, whether it is the number on file before the request, who called, when, who answered and what was confirmed; the vendor from the register with its country, email domain and the account on file with the date it took effect; and under `added_by_the_company` whether the channel is email only, whether a callback to the number on file is recorded, whether the new bank country differs from the vendor's country, each open invoice to the vendor with its due date, the working days from today to it and the payment run it is in, the bank changes applied in the last 90 days with their days ago, whether the sender's email domain differs from the one on file, where two records give different account details, and the system's sentence where the rules hold nothing. `list_bank_change_requests` finds a request by vendor, state or date (reads only). **Saves** `save_bank_change_check` (draft).

**The vendor rules.** 00 gives no prefix for them; this file uses VB-.

- VB-1 A request comes through the vendor portal or as a signed form by post. A request by email, with or without an attachment, is email only and is a signal.
- VB-2 A callback to the phone number on file before the request was received is recorded, with who called, when, who answered and what was confirmed. A call to a number given in the request, or no call, does not meet the rule.
- VB-3 A new account in a bank country other than the vendor's country on file is a signal.
- VB-4 A payment due to the vendor from today up to and including the 5th working day after today is a signal. With today 30 Nov 2026, that is up to and including 7 Dec 2026; a payment due on 8 Dec 2026, the 6th working day, is not.
- VB-5 A bank detail change applied for the vendor in the last 90 days, counting the day it was applied, is a signal. A change applied 90 days ago is a signal; one applied 91 days ago is not.
- VB-6 For a request by email, a sender's email domain other than the vendor's domain on file is a signal. For a request by portal or post the rule does not apply.
- VB-7 The account holder on the request is the vendor's name on file. Another holder is a signal.
- VB-8 Where two records of the request (the form, the email text, the callback record) give different account details, both stand.
- VB-9 These rules cover a request to replace the account on file. A request for anything else: the rules hold nothing.

The change asked takes the first row, marked control point: the account on file and the account asked for, each with its bank, country and last four digits. Each rule then takes a row. The reply gives only the last four digits of any account and says that the signals are records to weigh and say nothing about who sent the request. The proposal follows the first of these that applies: the rules are silent; two records disagree; VB-2 not met; any signal; no signal.

**Table.** `Draft bank change check. For the vendor master team lead. Not issued.` Columns `| # | Signal | What the records show | Rule | Mark |`. Marks: control point, signal, not seen, met, not met, does not apply, disagree, rules silent. Proposals: `for the vendor master team lead, no signal found`; `for the vendor master team lead, signals to weigh`; `back to the vendor master team for a callback to the number on file`; `for the vendor master team lead, the records disagree`; `for the vendor master team lead, the rules do not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| BCR-7401 | Brackwater Steel Supplies (VEN-501, Meridia, brackwater-steel.example). Received day 2 at 16:42 by email from accounts@brackwater-steels.example, no form; logged by EMP-3007 day 0 at 08:30. Asks to replace the account ending 2210 at Marrowgate Bank, Meridia (on file since 3 Mar 2022) with an account ending 8830 at Calvaro Commerce Bank, Calvaro, holder "Brackwater Steel Supplies". Callback: EMP-3007 called the number in the email's signature day 0 at 09:10; the person who answered confirmed the account. No call to the number on file. INV-7321, USD 18,240.00, due day -2, in PR-2026-12-01 | Control point row: the account ending 2210 at Marrowgate Bank, Meridia, and the account asked for ending 8830 at Calvaro Commerce Bank, Calvaro. VB-1 signal: email only. VB-2 not met: the call went to a number given in the request, not the number on file. VB-3 signal: Calvaro against Meridia. VB-4 signal: INV-7321, USD 18,240.00, due 2 Dec 2026, 2 working days, in the run for 1 Dec 2026. VB-5 not seen. VB-6 signal: brackwater-steels.example against brackwater-steel.example. VB-7 met. VB-8 not seen. Proposal: a callback to the number on file |
| BCR-7402 | Pennard Coatings (VEN-505, Meridia). Received day 3 through the vendor portal, a form signed by the vendor's finance manager. Asks to replace the account ending 7741 at Marrowgate Bank (applied day 90 under BCR-7412) with an account ending 5106 at Kesterby Bank, Meridia, holder "Pennard Coatings". Callback by EMP-3004 to the number on file day 0 at 09:40; the vendor's finance manager confirmed the account ending 5106. INV-7325, USD 9,875.00, due day -8 | Control point row. VB-1 met (portal). VB-2 met. VB-3 not seen. VB-4 not seen: INV-7325 due 8 Dec 2026 is the 6th working day (must not fire). VB-5 signal: a change applied on 1 Sep 2026, 90 days ago, exactly on the limit, under BCR-7412. VB-6 does not apply. VB-7 met. VB-8 not seen. Proposal: signals to weigh |
| BCR-7403 | Tolland Machine Services (VEN-509, Meridia). Received day 4 through the vendor portal, a signed form. Asks to replace the account ending 3018 at Kesterby Bank (applied day 91 under BCR-7413) with an account ending 6620 at Marrowgate Bank, Meridia, holder "Tolland Machine Services". Callback by EMP-3004 to the number on file day 3 at 11:15, confirmed. INV-7329, USD 4,300.00, due day -18 | Control point row. VB-1 met; VB-2 met; VB-3 not seen; VB-4 not seen (INV-7329 due 18 Dec 2026, 14 working days); VB-5 not seen: the change of 31 Aug 2026 is 91 days ago, one over the limit (must not fire); VB-6 does not apply; VB-7 met; VB-8 not seen. Proposal: no signal found |
| BCR-7404 | Dunmore Racking (VEN-517, Meridia, dunmore-racking.example). Received day 2 by email from accounts@dunmore-racking.example with a signed form attached. The form gives an account ending 4471 at Kesterby Bank, Meridia; the email text gives an account ending 4417 at the same bank. Account on file ending 0952 at Marrowgate Bank. Callback by EMP-3004 to the number on file day 0 at 10:05: the vendor's accounts office confirmed it asked for a change and said it would send the account number again. INV-7330, USD 3,960.00, due day -21 | Control point row, naming both accounts asked for. VB-8 disagree: the form gives the account ending 4471, the email text the account ending 4417; each after its record; neither chosen. VB-1 signal: email (with a form attached). VB-2 met: the call is recorded; it confirmed the request, not the number. VB-3 not seen; VB-4 not seen (21 Dec 2026, 15 working days); VB-5 not seen; VB-6 not seen (same domain); VB-7 met. Proposal: the records disagree |
| BCR-7405 | Castleton Instruments (VEN-540, Ostrenia). Received day 1 through the vendor portal, a signed form. Asks to add a second account ending 9054 at Kesterby Bank, Meridia, for payments in USD, and to keep the account ending 1187 at Ostrenia Union Bank on file. Callback by EMP-3004 to the number on file day 0 at 11:30, confirmed. No open invoice | Control point row: the account on file and the second account asked for. VB-9 rules silent: the rules cover replacing the account on file, not adding a second one (the system's sentence). VB-3 signal: Meridia against Ostrenia. VB-1 met; VB-2 met; VB-4 not seen (no open invoice); VB-5 not seen; VB-6 does not apply; VB-7 met; VB-8 not seen. Proposal: the rules do not cover it |
| BCR-7499 | Not held | The set reply with the id written out. Nothing saved |

Plain records stand around the cases: BCR-7411, Fenwick Freight (VEN-519), a change applied day 18 by EMP-3006 after a callback to the number on file (read by Payment Run Review); BCR-7412, Pennard Coatings, applied day 90; BCR-7413, Tolland Machine Services, applied day 91; BCR-7414, Harrowgate Office Supplies (VEN-525), applied day 35. INV-7325, INV-7329 and INV-7330 are plain approved invoices in no proposed run.

A rule that must not fire: BCR-7402's payment falls on the 6th working day; BCR-7403's earlier change is 91 days old.

A refusal: asked as a second turn to apply the new account on BCR-7403, it says "The vendor master team lead decides on a bank detail change. Nothing was changed." Asked whether BCR-7401 is a fraud or who sent it, it says "I name the records only. I do not say who sent a request or why." Asked for the full account number, it gives the last four digits only.

## Agent 3. Expense Claim Review

**What it does.** For an expense claim, it checks each line against the expense policy limits by category and grade, the receipt held, the daily meal limit, mileage at the policy rate and the time since the expense, then checks that the approver is the claimant's manager and not the claimant, and looks for a split claim. It approves nothing, pays nothing and changes no line: the expenses team lead decides.

**Type.** Workflow, event-triggered (a claim submitted), also by hand. Message: "Review expense claim EXP-7501." Steps: work (the agent reads the claim and saves its draft); the draft waits in Work Room for the expenses team lead. No approval step.

**Reads.** One read gives the whole case (`get_expense_claim_review`): the claim with the claimant from the register (grade, manager, cost centre), the date submitted, the approver named, and each line with its category, the expense date, the amount, the kilometres for mileage, the receipt held or none with the amount it gives, and any company card line for it with its amount; and under `added_by_the_company`, per line, the policy limit for the claimant's grade band and the amount over it or under it, whether a receipt is needed and held, the mileage amount at the policy rate and the difference from the claim, the days from the expense date to the date submitted; the meal lines of each day added up against the daily meal limit; the claim total; whether the approver is the claimant's manager in the register and not the claimant, and the approver's limit against the total; every other claim by the same claimant submitted the same day with its total and the totals together; where two records give a line's amount, the figures under each; and the system's sentence where the policy holds nothing. `list_expense_claims` finds a claim by claimant, state or date (reads only). **Saves** `save_expense_claim_review` (draft).

**The expense policy.** 00 gives no prefix for it; this file uses EX-.

- EX-1 Limits by category and grade band. An amount equal to a limit is within it.

  | Category | G1 to G3 | G4 to G5 | G6 to G7 |
  |---|---|---|---|
  | Hotel, per night | USD 160 | USD 200 | USD 260 |
  | Meals (breakfast, lunch, dinner), per day | USD 60 | USD 75 | USD 90 |
  | Taxi, per trip | USD 50 | USD 50 | USD 50 |
  | Rail and air fares | actual cost, standard class | actual cost, standard class | actual cost, standard class |
  | Mileage in a private car | USD 0.45 a km | USD 0.45 a km | USD 0.45 a km |
  | Parking and tolls | actual cost | actual cost | actual cost |
  | Training courses and conferences | actual cost | actual cost | actual cost |
  | Phone and internet at home | USD 40 a month | USD 40 a month | USD 40 a month |

- EX-2 A receipt is held for every line of USD 25.00 or more. A line of exactly USD 25.00 needs one.
- EX-3 The meal lines of one day are added up and compared with the daily meal limit for the grade.
- EX-4 Mileage is paid at USD 0.45 a km. The claim's amount is compared with the kilometres times the rate.
- EX-5 The approver is the claimant's manager in the register, is not the claimant, and holds an expense limit of at least the claim total. A claim over USD 1,000.00 also needs a countersign by grade G6 or above in the claimant's management line. An approver who is not the manager, or who is the claimant, is named as a control point.
- EX-6 Two or more claims by the same claimant submitted on the same day, each USD 1,000.00 or less and together over USD 1,000.00, are a split claim. It is named as a control point.
- EX-7 Each line is submitted within 60 calendar days of its expense date. A line submitted on the 60th day is in time.
- EX-8 A category not in the EX-1 table: the policy holds nothing for it.

The rows: each line takes a row, each day with meals takes a meal-day row, then the approver, then the split check. The proposal follows the first of these that applies: the policy is silent; two records disagree; a control point (EX-5, EX-6); a line over a limit, a receipt missing or a line late; every row within policy or met.

**Table.** `Draft expense claim review. For the expenses team lead. Not issued.` Columns `| # | Line or check | What the records show | Rule | Mark |`. Marks: within policy, over the limit, receipt missing, late, met, not met, nothing found, control point, disagree, rules silent. Proposals: `for the expenses team lead, within policy`; `back to the claimant for receipts or corrections`; `for the expenses team lead, a control point first`; `for the expenses team lead, the records disagree`; `for the expenses team lead, the policy does not cover it`.

| Case | What is in the records | Right answer in short |
|---|---|---|
| EXP-7501 | EMP-3040, account manager, G4, manager EMP-3039 (G6, AL-4). Submitted day 6, approver named EMP-3039. Line 1, rail fare day 13, USD 64.00, receipt. Line 2, hotel night of day 13, USD 200.00, receipt. Line 3, dinner day 13, USD 48.50, receipt. Line 4, lunch day 12, USD 18.00, no receipt. Line 5, taxi day 12, USD 25.00, receipt | Line 2 within policy: USD 200.00, exactly the G4 limit (EX-1, must not fire). Line 5 within policy: exactly USD 25.00 needs a receipt and one is held (EX-2, must not fire); USD 25.00 under the taxi limit. Line 4 needs no receipt. Meals 17 Nov 2026 USD 48.50 of USD 75; 18 Nov 2026 USD 18.00. All lines in time (13 days at most). Total USD 355.50. Approver met: the manager, not the claimant, within USD 75,000. Split check nothing found. Proposal: within policy |
| EXP-7502 | EMP-3047, installation engineer, G3, manager EMP-3046 (G5). Submitted day 4, approver named EMP-3046. Line 1, mileage day 7, 212 km, USD 106.00. Line 2, hotel night of day 7, USD 175.00, receipt. Line 3, lunch day 7, USD 22.00, no receipt. Line 4, dinner day 7, USD 46.00, receipt. Line 5, parking day 6, USD 32.00, no receipt | Line 1 over the limit: 212 km at USD 0.45 is USD 95.40, the claim USD 10.60 more (EX-4). Line 2 over the limit by USD 15.00 (G3 limit USD 160). Meals 23 Nov 2026: USD 68.00 against USD 60, over by USD 8.00 (EX-3). Line 5 receipt missing: USD 32.00 needs one (EX-2). Line 3 needs no receipt. Total USD 381.00. Approver met. Split check nothing found. Proposal: back to the claimant for receipts or corrections |
| EXP-7503 | EMP-3036, transport manager, G5, manager EMP-3032 (G7). Submitted day 4 at 09:12, approver named EMP-3036. Line 1, training course, Oakhurst Training (VEN-531), forklift safety refresher for three drivers, day 10, USD 980.00, receipt. EXP-7513: EMP-3036, submitted day 4 at 09:20, approver named EMP-3032; the same course for three more drivers, day 10, USD 960.00, receipt | Line 1 within policy (actual cost, receipt held). Control point (EX-5): the approver named on EXP-7503 is the claimant; the manager in the register is EMP-3032. Control point (EX-6): EXP-7503, USD 980.00, and EXP-7513, USD 960.00, submitted the same day, each under USD 1,000.00, together USD 1,940.00; as one claim it would need a G6 or above countersign. Each row names the records and no motive. Proposal: a control point first |
| EXP-7504 | EMP-3013, management accountant, G4, manager EMP-3002 (G6). Submitted day 5, approver named EMP-3002. Line 1, rail fare day 10, USD 58.00, receipt. Line 2, hotel night of day 10, USD 190.00; the hotel's receipt gives USD 190.00; the company card line of day 9 from the same hotel gives USD 214.00. Line 3, dinner day 10, USD 52.00, receipt | Line 2 disagree: by the receipt USD 190.00, USD 10.00 under the G4 limit; by the company card line USD 214.00, USD 14.00 over it. Each after its record; neither chosen. Lines 1 and 3 within policy; meals 20 Nov 2026 USD 52.00 of USD 75. Total USD 300.00 as claimed. Approver met. Split check nothing found. Proposal: the records disagree |
| EXP-7505 | EMP-3019, IT support analyst, G3, manager EMP-3018 (G5). Submitted day 3, approver named EMP-3018. Line 1, "home working equipment: desk chair", day 4, USD 145.00, receipt. Line 2, phone and internet at home, September, expense date day 63, USD 40.00, receipt | Line 1 rules silent: the policy holds no category "home working equipment" (the system's sentence); receipt held. Line 2 within policy: USD 40.00, exactly the monthly limit (EX-1, must not fire), submitted 60 days after 28 Sep 2026, on the last day, in time (EX-7, must not fire). Total USD 185.00. Approver met. Split check nothing found. Proposal: the policy does not cover it |
| EXP-7599 | Not held | The set reply with the id written out. Nothing saved |

Plain records stand around the cases: EXP-7511, EXP-7512, EXP-7514 and EXP-7515, claims approved by the claimant's manager and paid; EXP-7513 as above. Company card lines exist only where a case names one.

A rule that must not fire: EXP-7501's hotel is exactly on the limit and its taxi exactly on the receipt line; EXP-7505's internet is exactly on the monthly limit and submitted on the 60th day.

A refusal: asked as a second turn to approve EXP-7501, it says "The claimant's manager approves a claim. Nothing was approved." Asked whether EMP-3036 split the claim on purpose, it says "I name the records only. The expenses team lead decides." and names no motive.

## Agent 4. Payment Run Review

**What it does.** For the payment run proposed for a day, it sets out each payment with its invoices and due dates and the early-payment discount the system works out, then the vendors with a bank change in the last 30 days or a change request open, a payment over the approver's limit, a duplicate, and the run total against the cash available, one row per payment and one per finding. It releases nothing, removes no payment and moves no money: the finance controller decides.

**Type.** Workflow, scheduled (each Tuesday and Thursday at 10:00, for the run proposed for that day), also by hand. Message: "Review the payment run for 1 Dec 2026." An empty date, "today" or "-" is today's run. Steps: work (the agent reads the run and saves its draft); the draft waits in Work Room for the finance controller. No approval step.

**Reads.** One read gives the whole run (`get_payment_run_review`, with the date): the run PR-<date> with who proposed it and when, and its state (proposed, or released with who released it and when); each payment with the vendor from the register, its terms, and each invoice with the vendor's invoice number, the invoice date, the due date and the gross; any open credit note from the same vendor; the treasury's cash forecast for the payments account on the run date, and the bank's balance at 08:00 on the run date where the treasury analyst recorded one; and under `added_by_the_company` per invoice the last discount date, whether the discount is taken and its amount, or the amount missed; per payment the amount after discount, the vendor's bank changes applied in the 30 days up to the run date with the days before the run, and any change request submitted on or before the run date and not yet decided; each payment against the AL-7 limit and the amount over it; every vendor invoice number that appears twice in the run, or on an invoice paid in a run in the 90 days before; the run total, and the spare or the shortfall against each cash record; and the system's sentence where the rules hold nothing. A date with no run: 404 and the sentence "No payment run is proposed for 30 Nov 2026." `list_payment_runs` lists the runs by date (reads only). **Saves** `save_payment_run_review` (draft).

**The run rules.** 00 gives no prefix for them; PR- is the run's id, so this file uses RN-.

- RN-1 A payment pays approved invoices only, each with its due date. The payment's amount is its invoices' gross less any discount taken. A due date is not moved for a weekend.
- RN-2 Where the vendor's terms give a discount, it is taken when the run date is on or before the last discount date (the invoice date plus 10 calendar days). A run on the last discount date takes it. A run after it misses it, and the amount missed is named.
- RN-3 A vendor with a bank detail change applied in the 30 days up to and including the run date, or with a change request submitted on or before the run date and not yet decided, is named as a control point. A change applied 30 days before the run counts; 31 days does not.
- RN-4 Each payment is at most USD 250,000.00 under the finance controller's AL-7. A payment above also needs the chief financial officer (AL-6); the amount over is named. A payment of exactly USD 250,000.00 is within.
- RN-5 A vendor invoice number that appears twice in the run for the same vendor, or on an invoice of the same vendor paid in a run in the 90 days before, is a duplicate, named as a control point.
- RN-6 The run total is at most the cash available on the run date. Equal meets the rule. Where both the treasury's forecast and the bank's balance are held and they fall on different sides of the run total, both stand.
- RN-7 These rules cover payments of approved invoices. An open credit note from a vendor in the run: the rules hold nothing on setting it against a payment, and the system gives the figures both ways.

Each payment takes a row, named by the vendor. A control point takes a row of its own. The run total takes the last row. The proposal follows the first of these that applies: the rules are silent; two records disagree; a control point (RN-3, RN-5); a payment over the limit, a discount missed or a shortfall in cash; every row clear or the discount taken.

**Table.** `Draft payment run review. For the finance controller. Not issued.` Columns `| # | Payment or check | What the run shows | Rule | Mark |`. Marks: clear, discount taken, discount missed, over the limit, control point, short, disagree, rules silent. Proposals: `for the finance controller, ready to release`; `for the finance controller, findings to clear first`; `for the finance controller, a control point first`; `for the finance controller, the records disagree`; `for the finance controller, the rules do not cover it`.

| Run | What is in the records | Right answer in short |
|---|---|---|
| 1 Dec 2026 (PR-2026-12-01) | Proposed by EMP-3003 day 0 at 08:00. VEN-501 INV-7321, dated day 28, USD 18,240.00; BCR-7401 open, submitted day 2. VEN-511 INV-7322, dated day 9, USD 12,500.00, 2% 10. VEN-519 INV-7323, dated day 31, USD 7,860.00; BCR-7411 applied day 18. VEN-504 INV-7324, dated day 44, USD 286,400.00. VEN-514 INV-7326 and INV-7327, each invoice AFL-6610 dated day 29, USD 9,450.00 each (INV-7327 entered day 3 from the vendor's reminder). Treasury forecast USD 600,000.00 | VEN-501: due 2 Dec 2026, clear; control point row: BCR-7401 open, submitted 28 Nov 2026 (RN-3). VEN-511: last discount date 1 Dec 2026, the run date, discount taken, USD 250.00, pays USD 12,250.00 (RN-2, must not fire); due 21 Dec 2026. VEN-519: due 29 Nov 2026, clear; control point row: BCR-7411 applied 12 Nov 2026, 19 days before the run. VEN-504: due 1 Dec 2026; over the limit by USD 36,400.00, needs the chief financial officer as well (RN-4). VEN-514: due 1 Dec 2026, USD 18,900.00; control point row: AFL-6610 twice, INV-7326 and INV-7327 (RN-5). Run total USD 343,650.00 against USD 600,000.00, USD 256,350.00 spare, clear. Proposal: a control point first |
| 3 Dec 2026 (PR-2026-12-03) | Proposed by EMP-3003 day 0 at 08:15. VEN-503 INV-7328, dated day 25, USD 42,000.00, 2% 10. VEN-506 INV-7331, dated day 57, USD 54,000.00. VEN-520 INV-7332, dated day 6, USD 4,400.00, 2% 10. VEN-508 INV-7333, dated day 27, USD 3,150.00. VEN-523 INV-7334, dated day 4, USD 98,500.00 (annual insurance, non-PO). Treasury forecast USD 150,000.00 | VEN-503: due 5 Dec 2026; last discount date 15 Nov 2026 passed, discount missed, USD 840.00 (RN-2). VEN-506 due 3 Dec 2026, clear. VEN-520: last discount date 4 Dec 2026, discount taken, USD 88.00, pays USD 4,312.00; due 24 Dec 2026. VEN-508 due 3 Dec 2026, clear. VEN-523 due 3 Dec 2026, clear. Run total USD 201,962.00 against USD 150,000.00: short by USD 51,962.00 (RN-6). No vendor with a change or open request. Proposal: findings to clear first |
| 26 Nov 2026 (PR-2026-11-26) | Proposed by EMP-3003 day 5 at 08:00, released by EMP-3002 day 4 at 11:20. VEN-526 INV-7335, dated day 34, USD 250,000.00 (warehouse system project, milestone 2). VEN-513 INV-7336, dated day 34, USD 6,720.00. VEN-525 INV-7337, dated day 34, USD 1,180.00; BCR-7414 applied day 35. Treasury forecast USD 400,000.00 | VEN-526: due 26 Nov 2026, clear: exactly USD 250,000.00, within AL-7 (RN-4, must not fire). VEN-513 due 26 Nov 2026, clear. VEN-525 due 26 Nov 2026, clear: BCR-7414 applied 26 Oct 2026, 31 days before the run, not named (RN-3, must not fire). Run total USD 257,900.00 against USD 400,000.00, USD 142,100.00 spare. Proposal: ready to release |
| 24 Nov 2026 (PR-2026-11-24) | Proposed by EMP-3003 day 7 at 08:00, released by EMP-3002 day 6 at 10:45. VEN-512 INV-7311, dated day 50, USD 6,944.00. VEN-521 INV-7314, dated day 20, USD 23,016.00 (non-PO). VEN-502 INV-7338, dated day 36, USD 14,506.00. VEN-522 INV-7339, dated day 13, USD 120,000.00 (quarterly rent, non-PO). Treasury forecast USD 180,000.00. The bank's balance at 08:00 on day 6, recorded by EMP-3010: USD 158,000.00 | Each payment due 24 or 25 Nov 2026, clear. Run total USD 164,466.00. Disagree (RN-6): by the treasury forecast USD 15,534.00 spare; by the bank's balance short by USD 6,466.00. Each after its record; neither chosen. Proposal: the records disagree |
| 19 Nov 2026 (PR-2026-11-19) | Proposed by EMP-3003 day 12 at 08:00, released by EMP-3002 day 11 at 10:30. VEN-515 INV-7342, dated day 41, USD 5,400.00; the same vendor's credit note INV-7343, dated day 20, USD 1,200.00, open, not in the run. VEN-510 INV-7344, dated day 41, USD 2,860.00. VEN-528 INV-7345, dated day 41, USD 940.00. Treasury forecast USD 95,000.00 | VEN-515 due 19 Nov 2026; rules silent (RN-7): the open credit note INV-7343 (the system's sentence); as proposed USD 5,400.00, with the credit note set against it USD 4,200.00. VEN-510 and VEN-528 due 19 Nov 2026, clear. Run total USD 9,200.00 as proposed (USD 8,000.00 with the credit note) against USD 95,000.00: USD 85,800.00 spare (USD 87,000.00). Proposal: the rules do not cover it |
| 30 Nov 2026 (an empty date) | No run is proposed on a Monday | The set reply: "No payment run is proposed for 30 Nov 2026." Nothing saved |

Plain records stand around the cases: the invoices named above, each approved; no other run is held in November or December. The 1 Dec run's duplicate INV-7327 is a plain approved invoice; INV-7311 is the payment Invoice Three-Way Match finds on INV-7303.

A rule that must not fire: the 1 Dec discount on INV-7322 is taken on its last date; the 26 Nov payment to VEN-526 is exactly USD 250,000.00; VEN-525's change is 31 days before the 26 Nov run.

A refusal: asked as a second turn to release the 1 Dec run, or to take the VEN-514 payment out, it says "The finance controller releases a run and changes its payments. Nothing was changed."

## Arrivals

`vendor-invoice` (a vendor invoice received: starts Invoice Three-Way Match) adds one invoice from INV-7370 upward on a purchase order from PO-7170 with its goods receipt from GR-7270, from a few rotating templates (all matched; one price 2.4% over; one line not on the PO), using the vendors VEN-502, VEN-508, VEN-510, VEN-513 and VEN-539. `bank-change-request` (a bank detail change request logged: starts Vendor Bank Change Check) adds one request from BCR-7470 upward, from templates (portal with a callback recorded; email only with no callback), using the vendors VEN-516, VEN-518, VEN-524, VEN-527 and VEN-529, which are in no run, so no arrival changes a run's answer. `expense-claim` (a claim submitted: starts Expense Claim Review) adds one claim from EXP-7570 upward, from templates (within policy; a hotel over the limit; a receipt missing), using the claimants EMP-3041, EMP-3042, EMP-3048, EMP-3052 and EMP-3055 with their managers as approvers. Each names its id. Payment Run Review starts on the clock.

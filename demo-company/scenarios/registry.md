## Registry (system: registry)

The registry is the fixed register both packs read and none changes. Eight operations, all reads: `list_employees` and `get_employee` (parameter `employee_id`), `list_vendors` and `get_vendor`, `list_customers` and `get_customer`, `list_cost_centres` (with the entities and departments) and `get_approval_matrix` (with an employee, a kind of approval, an amount and a date, it gives that employee's highest limit and whether it covers the amount). No agent of finance group 1 saves anything here; every agent reads the register through the payables system's reads, which name each person, vendor and limit.

Not held: EMP-4299, VEN-599, CUS-699, and every id between EMP-3061 and EMP-3099 (and in HR's ranges, every id the HR groups do not name), between VEN-541 and VEN-559, between VEN-572 and VEN-589, and between CUS-621 and CUS-639. Each answers 404 with the id written out, for example "No employee with id EMP-4299."

### Entities

| Entity | Name | Town |
|---|---|---|
| ENT-1 | Tarnwell Manufacturing | Northgate; holds the shared departments (finance, HR, IT, procurement, the executive office) |
| ENT-2 | Tarnwell Distribution | Ferry Row |
| ENT-3 | Tarnwell Services | Port Ilvane |

### Departments and cost centres

Each department holds two cost centres. The head of the department is the manager of both cost centres, and approves an invoice with no purchase order within their limit (AP-8).

| Department | Name | Entity | Cost centres | Head |
|---|---|---|---|---|
| DEP-11 | Finance | ENT-1 | CC-101 finance operations; CC-102 finance control | EMP-3001 |
| DEP-12 | Human resources | ENT-1 | CC-103 people services; CC-104 payroll | EMP-3014 |
| DEP-13 | Information technology | ENT-1 | CC-105 IT operations; CC-106 IT projects | EMP-3018 |
| DEP-14 | Procurement | ENT-1 | CC-107 purchasing; CC-108 supplier quality | EMP-3020 |
| DEP-15 | Production | ENT-1 | CC-109 press shop; CC-110 finishing line | EMP-3023 |
| DEP-16 | Quality | ENT-1 | CC-111 quality control; CC-112 test laboratory | EMP-3028 |
| DEP-17 | Plant engineering | ENT-1 | CC-113 plant maintenance; CC-114 tooling | EMP-3030 |
| DEP-18 | Warehouse | ENT-2 | CC-115 Ferry Row warehouse; CC-116 packing and returns | EMP-3032 |
| DEP-19 | Transport | ENT-2 | CC-117 fleet; CC-118 road costs | EMP-3036 |
| DEP-20 | Sales | ENT-2 | CC-119 trade sales; CC-120 key accounts | EMP-3039 |
| DEP-21 | Customer service | ENT-2 | CC-121 customer service; CC-122 order desk | EMP-3043 |
| DEP-22 | Installation | ENT-3 | CC-123 installation crews; CC-124 installation projects | EMP-3045 |
| DEP-23 | Field maintenance | ENT-3 | CC-125 maintenance crews; CC-126 service contracts | EMP-3050 |
| DEP-24 | Service planning | ENT-3 | CC-127 service planning; CC-128 service sales | EMP-3054 |
| DEP-25 | Executive office | ENT-1 | CC-129 executive office; CC-130 internal audit | EMP-3060 |

### Grades and the approval matrix

Grades: G1 operative or adviser; G2 skilled worker or clerk; G3 officer, engineer or supervisor; G4 team lead or specialist; G5 manager; G6 head of function; G7 director.

An amount equal to a limit is within it. A limit counts for the person who holds it on the date of the approval, and an employee holds nothing before the start date. The limits an employee holds are worked out from the grade, the position and the department, so a later group's employee needs no limits of its own.

| Limit | Held by | Approves | Up to and including |
|---|---|---|---|
| AL-1 | every employee of grade G3 | purchase orders; expense claims | up to and including USD 1,000 |
| AL-2 | every employee of grade G4 | purchase orders; expense claims | up to and including USD 5,000 |
| AL-3 | every employee of grade G5 | purchase orders; expense claims; requisitions (their yearly cost); offers (their yearly salary) | up to and including USD 20,000 |
| AL-4 | every employee of grade G6 | purchase orders; expense claims; requisitions (their yearly cost); offers (their yearly salary) | up to and including USD 75,000 |
| AL-5 | every employee of grade G7 | purchase orders; expense claims; requisitions (their yearly cost); offers (their yearly salary) | up to and including USD 250,000 |
| AL-6 | the chief financial officer (POS-2001) | purchase orders; expense claims; a payment in a run above the AL-7 limit, as a second approval | USD 1,000,000; a payment of any amount |
| AL-7 | the finance controller (POS-2002) | the release of a payment run; each payment in it | USD 250,000 a payment; a payment above also needs AL-6 |
| AL-8 | the chief executive (POS-2060) | purchase orders above the AL-6 limit | no upper limit |
| AL-9 | manual journals: grade G5 or above in DEP-11; the finance controller; the chief financial officer | manual journals | G5 in DEP-11 USD 50,000; the finance controller USD 500,000; the chief financial officer no upper limit |

The highest limit for a kind of approval: EMP-3001 holds AL-6 for purchase orders (USD 1,000,000.00) and no upper limit for manual journals; EMP-3002 holds AL-7 for payments (USD 250,000.00) and AL-9 for manual journals (USD 500,000.00); EMP-3060 holds AL-8 for purchase orders (no upper limit); EMP-3025 holds AL-2 (USD 5,000.00), so `get_approval_matrix` with `employee_id=EMP-3025`, `kind=purchase orders` and `amount=6200` gives "covers the amount" no and USD 1,200.00 over.

### Employees and positions

EMP-30nn holds POS-20nn, and the position takes the employee's title. The start dates are as written with `COMPANY_TODAY=2026-11-30`; for another company date each moves by the same number of days. `get_employee` adds the manager by name, the management line upward (EMP-3004: EMP-3003, EMP-3002, EMP-3001, EMP-3060), the direct reports (EMP-3003: EMP-3004, EMP-3005, EMP-3006, EMP-3008) and the highest limit for each kind of approval.

| Employee | Name | Title | Entity | Department, cost centre | Grade | Manager | Start date | Limits |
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
| EMP-3014 | Ines Wakefold | HR director | ENT-1 | DEP-12, CC-103 | G7 | EMP-3060 | 5 Mar 2018 | AL-5 |
| EMP-3015 | Dorian Elsdon | HR business partner | ENT-1 | DEP-12, CC-103 | G5 | EMP-3014 | 27 Jul 2020 | AL-3 |
| EMP-3016 | Freya Tullock | HR officer | ENT-1 | DEP-12, CC-103 | G3 | EMP-3015 | 13 Feb 2023 | AL-1 |
| EMP-3017 | Ansel Merriweather | payroll lead | ENT-1 | DEP-12, CC-104 | G4 | EMP-3014 | 8 Oct 2012 | AL-2 |
| EMP-3018 | Kit Sandercock | IT manager | ENT-1 | DEP-13, CC-105 | G5 | EMP-3001 | 16 May 2016 | AL-3 |
| EMP-3019 | Rhian Polgrean | IT support analyst | ENT-1 | DEP-13, CC-105 | G3 | EMP-3018 | 4 Sep 2023 | AL-1 |
| EMP-3020 | Magnus Threlfall | procurement manager | ENT-1 | DEP-14, CC-107 | G5 | EMP-3001 | 20 Jan 2017 | AL-3 |
| EMP-3021 | Ottilie Varden | buyer | ENT-1 | DEP-14, CC-107 | G3 | EMP-3020 | 10 Jun 2021 | AL-1 |
| EMP-3022 | Caspar Nolloth | buyer | ENT-1 | DEP-14, CC-107 | G3 | EMP-3020 | 3 Apr 2024 | AL-1 |
| EMP-3023 | Greer Ashworthy | managing director, Tarnwell Manufacturing | ENT-1 | DEP-15, CC-109 | G7 | EMP-3060 | 1 Feb 2013 | AL-5 |
| EMP-3024 | Leopold Harnett | production manager | ENT-1 | DEP-15, CC-109 | G6 | EMP-3023 | 15 Aug 2011 | AL-4 |
| EMP-3025 | Tamsin Rookwood | production supervisor | ENT-1 | DEP-15, CC-109 | G4 | EMP-3024 | 23 Mar 2015 | AL-2 |
| EMP-3026 | Emrys Collander | machine operator | ENT-1 | DEP-15, CC-109 | G1 | EMP-3025 | 6 Nov 2020 | - |
| EMP-3027 | Juno Pettigrew | machine operator | ENT-1 | DEP-15, CC-110 | G1 | EMP-3025 | 17 Jul 2025 | - |
| EMP-3028 | Sorrel Haverly | quality manager | ENT-1 | DEP-16, CC-111 | G5 | EMP-3023 | 12 Dec 2014 | AL-3 |
| EMP-3029 | Arlo Fennimore | quality inspector | ENT-1 | DEP-16, CC-111 | G2 | EMP-3028 | 28 Feb 2022 | - |
| EMP-3030 | Beatrix Mowbray | engineering manager | ENT-1 | DEP-17, CC-113 | G5 | EMP-3023 | 9 Sep 2010 | AL-3 |
| EMP-3031 | Ewan Stallard | maintenance technician | ENT-1 | DEP-17, CC-113 | G2 | EMP-3030 | 14 Apr 2019 | - |
| EMP-3032 | Clemence Ardley | managing director, Tarnwell Distribution | ENT-2 | DEP-18, CC-115 | G7 | EMP-3060 | 2 May 2016 | AL-5 |
| EMP-3033 | Fergus Wainhouse | warehouse manager | ENT-2 | DEP-18, CC-115 | G5 | EMP-3032 | 21 Nov 2013 | AL-3 |
| EMP-3034 | Linnea Torbett | warehouse supervisor | ENT-2 | DEP-18, CC-115 | G3 | EMP-3033 | 7 Jan 2020 | AL-1 |
| EMP-3035 | Hamish Corrigall | warehouse operative | ENT-2 | DEP-18, CC-116 | G1 | EMP-3034 | 30 Jun 2024 | - |
| EMP-3036 | Viggo Larkspur | transport manager | ENT-2 | DEP-19, CC-117 | G5 | EMP-3032 | 18 Oct 2017 | AL-3 |
| EMP-3037 | Della Moorcroft | driver | ENT-2 | DEP-19, CC-117 | G2 | EMP-3036 | 25 Mar 2021 | - |
| EMP-3038 | Rafe Tennison | driver | ENT-2 | DEP-19, CC-117 | G2 | EMP-3036 | 11 Aug 2023 | - |
| EMP-3039 | Saskia Brandreth | sales director | ENT-2 | DEP-20, CC-119 | G6 | EMP-3032 | 3 Feb 2015 | AL-4 |
| EMP-3040 | Jonah Kilbride | account manager | ENT-2 | DEP-20, CC-120 | G4 | EMP-3039 | 19 May 2020 | AL-2 |
| EMP-3041 | Mila Overend | account manager | ENT-2 | DEP-20, CC-119 | G4 | EMP-3039 | 8 Sep 2022 | AL-2 |
| EMP-3042 | Toby Swaledale | sales coordinator | ENT-2 | DEP-20, CC-119 | G2 | EMP-3039 | 13 Jan 2025 | - |
| EMP-3043 | Imogen Hartree | customer service lead | ENT-2 | DEP-21, CC-121 | G4 | EMP-3032 | 26 Jun 2018 | AL-2 |
| EMP-3044 | Kasimir Dunlevy | customer service adviser | ENT-2 | DEP-21, CC-121 | G1 | EMP-3043 | 4 Oct 2023 | - |
| EMP-3045 | Philippa Rendall | managing director, Tarnwell Services | ENT-3 | DEP-22, CC-123 | G7 | EMP-3060 | 10 Mar 2014 | AL-5 |
| EMP-3046 | Ronan Gilchrest | installation manager | ENT-3 | DEP-22, CC-123 | G5 | EMP-3045 | 29 Sep 2016 | AL-3 |
| EMP-3047 | Elodie Sparrowe | installation engineer | ENT-3 | DEP-22, CC-123 | G3 | EMP-3046 | 15 Feb 2021 | AL-1 |
| EMP-3048 | Barnaby Treloar | installation engineer | ENT-3 | DEP-22, CC-123 | G3 | EMP-3046 | 6 Jul 2022 | AL-1 |
| EMP-3049 | Ysolde Marchbank | installation engineer | ENT-3 | DEP-22, CC-123 | G2 | EMP-3046 | 20 Apr 2025 | - |
| EMP-3050 | Cormick Bale | field maintenance manager | ENT-3 | DEP-23, CC-125 | G5 | EMP-3045 | 1 Dec 2012 | AL-3 |
| EMP-3051 | Niamh Arkwright | field technician | ENT-3 | DEP-23, CC-125 | G2 | EMP-3050 | 17 Mar 2019 | - |
| EMP-3052 | Osric Penfold | field technician | ENT-3 | DEP-23, CC-125 | G2 | EMP-3050 | 9 Nov 2021 | - |
| EMP-3053 | Talulah Greaves | field technician | ENT-3 | DEP-23, CC-125 | G2 | EMP-3050 | 24 Aug 2024 | - |
| EMP-3054 | Severin Hallam | service planning manager | ENT-3 | DEP-24, CC-127 | G5 | EMP-3045 | 5 Jun 2017 | AL-3 |
| EMP-3055 | Annika Roscoe | service planner | ENT-3 | DEP-24, CC-127 | G3 | EMP-3054 | 12 Oct 2020 | AL-1 |
| EMP-3056 | Lorcan Whitby | service sales lead | ENT-3 | DEP-24, CC-128 | G4 | EMP-3045 | 28 Jan 2019 | AL-2 |
| EMP-3057 | Delphine Cottam | executive assistant | ENT-1 | DEP-25, CC-129 | G3 | EMP-3060 | 3 Jul 2018 | AL-1 |
| EMP-3058 | Gideon Ferrars | internal audit manager | ENT-1 | DEP-25, CC-130 | G5 | EMP-3060 | 14 Sep 2015 | AL-3 |
| EMP-3059 | Morwenna Tregarth | company secretary | ENT-1 | DEP-25, CC-129 | G5 | EMP-3060 | 22 Apr 2016 | AL-3 |
| EMP-3060 | Aurelio Banfield | chief executive | ENT-1 | DEP-25, CC-129 | G7 | none (reports to the board) | 7 Jan 2009 | AL-5, AL-8 |

Later groups append their employees: HR 01 EMP-3100 to EMP-3137, finance 02 EMP-3150 to EMP-3153, finance 03 EMP-3170 to EMP-3179, HR 02 EMP-3200 to EMP-3220, HR 03 EMP-3240 to EMP-3267, marketing EMP-3470 to EMP-3472.

#### HR group 1

EMP-31nn holds POS-21nn. The people system holds beside the register: EMP-3101 leaves on 18 Dec 2026 (resigned); EMP-3103 left on 18 Nov 2026 and POS-2103 has had no holder since; EMP-3105 is on leave, the category only, "long-term leave"; EMP-3135 is rejoining (an earlier employment from 2 Mar 2020 to 31 Jul 2026). EMP-3131 to EMP-3136 start after the company date, and hold no limit before their start date. Every other id from EMP-3100 to EMP-3149 is not held.

| Employee | Name | Title | Entity | Department, cost centre | Grade | Manager | Start date | Limits |
|---|---|---|---|---|---|---|---|---|
| EMP-3100 | Hadley Marrish | head of service operations | ENT-3 | DEP-23, CC-125 | G6 | EMP-3045 | 3 Mar 2020 | AL-4 |
| EMP-3101 | Tomas Quennell | service planner | ENT-3 | DEP-24, CC-127 | G3 | EMP-3054 | 14 Jun 2021 | AL-1 |
| EMP-3103 | Rosalind Achard | maintenance contracts manager | ENT-3 | DEP-23, CC-126 | G5 | EMP-3100 | 2 May 2019 | AL-3 |
| EMP-3105 | Wilf Cardew | customer service adviser | ENT-2 | DEP-21, CC-121 | G1 | EMP-3043 | 9 Jan 2022 | - |
| EMP-3108 | Perrin Haslow | recruiter | ENT-1 | DEP-12, CC-103 | G3 | EMP-3015 | 4 Apr 2022 | AL-1 |
| EMP-3109 | Junia Fallowes | onboarding coordinator | ENT-1 | DEP-12, CC-103 | G3 | EMP-3015 | 21 Sep 2023 | AL-1 |
| EMP-3131 | Kenver Doust | field technician | ENT-3 | DEP-23, CC-125 | G2 | EMP-3050 | 7 Dec 2026 | - |
| EMP-3132 | Aldous Pengelly | warehouse operative | ENT-2 | DEP-18, CC-116 | G1 | EMP-3034 | 1 Dec 2026 | - |
| EMP-3133 | Briony Clemow | quality inspector | ENT-1 | DEP-16, CC-111 | G2 | EMP-3028 | 14 Dec 2026 | - |
| EMP-3134 | Caradoc Venning | account manager | ENT-2 | DEP-20, CC-119 | G4 | EMP-3039 | 9 Dec 2026 | AL-2 |
| EMP-3135 | Ottoline Rouse | IT support analyst | ENT-1 | DEP-13, CC-105 | G3 | EMP-3018 | 3 Dec 2026 | AL-1 |
| EMP-3136 | Gawen Trebilcock | driver | ENT-2 | DEP-19, CC-117 | G2 | EMP-3036 | 15 Dec 2026 | - |
| EMP-3137 | Merryn Kitto | installation engineer | ENT-3 | DEP-22, CC-123 | G3 | EMP-3046 | 23 Nov 2026 | AL-1 |

Positions with no holder (`POSITION_PARTS`): POS-2102 warehouse team leader (ENT-2, CC-115, G4); POS-2104 installation project coordinator (ENT-3, CC-124, G3); POS-2110 transport planner (ENT-2, CC-117, G3); POS-2111 production scheduler (ENT-1, CC-109, G4); POS-2112 service desk coordinator (ENT-3, CC-127, G3); POS-2113 HR administrator (ENT-1, CC-103, G2); POS-2114 warehouse operative (ENT-2, CC-115, G1); POS-2115 warehouse operative (ENT-2, CC-115, G1); POS-2140 machine operator (ENT-1, CC-110, G1); POS-2141 quality inspector (ENT-1, CC-111, G2); POS-2142 maintenance technician (ENT-1, CC-113, G2); POS-2143 IT support analyst (ENT-1, CC-105, G3); POS-2144 buyer (ENT-1, CC-107, G3); POS-2145 driver (ENT-2, CC-117, G2); POS-2146 account manager (ENT-2, CC-119, G4); POS-2147 field technician (ENT-3, CC-125, G2); POS-2148 service sales executive (ENT-3, CC-128, G3); POS-2149 test technician (ENT-1, CC-112, G2). POS-2101, POS-2103 and POS-2131 drive for work.

#### HR group 3

EMP-32nn holds POS-22nn. The people system holds beside the register: EMP-3252's signed contract gives her first day as 9 Jun 2026; EMP-3260 left on 20 Nov 2026 (resigned); EMP-3261 left on 27 Nov 2026 (resigned); EMP-3262's fixed-term contract ends on 11 Dec 2026. Every other id from EMP-3240 to EMP-3270 is not held.

| Employee | Name | Title | Entity | Department, cost centre | Grade | Manager | Start date | Limits |
|---|---|---|---|---|---|---|---|---|
| EMP-3240 | Corvin Pellow | machine operator | ENT-1 | DEP-15, CC-109 | G1 | EMP-3025 | 4 Mar 2024 | - |
| EMP-3241 | Tamara Keast | field technician | ENT-3 | DEP-23, CC-125 | G2 | EMP-3050 | 11 Jan 2022 | - |
| EMP-3242 | Wynn Hosken | sales coordinator | ENT-2 | DEP-20, CC-119 | G2 | EMP-3039 | 6 Jun 2023 | - |
| EMP-3243 | Brannoc Teague | account manager | ENT-2 | DEP-20, CC-119 | G4 | EMP-3039 | 14 Oct 2019 | AL-2 |
| EMP-3244 | Elestren Moyle | account manager | ENT-2 | DEP-20, CC-119 | G4 | EMP-3039 | 2 Mar 2021 | AL-2 |
| EMP-3245 | Hedra Polkinghorne | driver | ENT-2 | DEP-19, CC-117 | G2 | EMP-3036 | 19 Apr 2022 | - |
| EMP-3246 | Lowen Tresize | maintenance technician | ENT-1 | DEP-17, CC-113 | G2 | EMP-3030 | 8 Aug 2017 | - |
| EMP-3250 | Morva Chegwidden | machine operator | ENT-1 | DEP-15, CC-109 | G1 | EMP-3025 | 7 Sep 2026 | - |
| EMP-3251 | Ysella Tremayne | sales coordinator | ENT-2 | DEP-20, CC-120 | G2 | EMP-3039 | 14 Sep 2026 | - |
| EMP-3252 | Jenifer Rosevear | quality engineer | ENT-1 | DEP-16, CC-112 | G3 | EMP-3028 | 2 Jun 2026 | AL-1 |
| EMP-3253 | Peder Angove | driver | ENT-2 | DEP-19, CC-117 | G2 | EMP-3036 | 4 May 2026 | - |
| EMP-3254 | Cadan Truscott | maintenance engineer | ENT-1 | DEP-17, CC-114 | G3 | EMP-3030 | 8 Jun 2026 | AL-1 |
| EMP-3255 | Senara Opie | machine operator | ENT-1 | DEP-15, CC-110 | G1 | EMP-3025 | 16 Sep 2026 | - |
| EMP-3260 | Bersaba Nankivell | account manager | ENT-2 | DEP-20, CC-120 | G4 | EMP-3039 | 3 Feb 2020 | AL-2 |
| EMP-3261 | Jowan Sleeman | yard operative | ENT-2 | DEP-19, CC-117 | G1 | EMP-3036 | 1 Jun 2026 | - |
| EMP-3262 | Loveday Penrose | sales administrator, fixed term | ENT-2 | DEP-20, CC-119 | G1 | EMP-3039 | 11 Mar 2026 | - |
| EMP-3265 | Rozenn Carlyon | employee relations lead | ENT-1 | DEP-12, CC-103 | G5 | EMP-3014 | 9 Apr 2018 | AL-3 |
| EMP-3266 | Mabyn Treloweth | HR operations officer | ENT-1 | DEP-12, CC-103 | G3 | EMP-3015 | 1 Jul 2021 | AL-1 |
| EMP-3267 | Kerra Jewell | equality case specialist | ENT-1 | DEP-12, CC-103 | G4 | EMP-3265 | 15 Jan 2020 | AL-2 |

#### HR group 2

EMP-32nn holds POS-22nn and the position takes the employee's title. The people system holds beside the register: EMP-3207 works three days a week, the first, second and third days of the week (her work week); EMP-3214 leaves on 8 Jan 2027 (resigned; held by HR group 3's part); EMP-3216 held the position account manager until 15 May 2026 and has held POS-2216 sales operations analyst since 16 May 2026; EMP-3217 was on leave from 1 Aug to 31 Aug 2026, the category only, "long-term leave". EMP-3221 to EMP-3229 and POS-2221 to POS-2229 are not held.

| Employee | Name | Title | Entity | Department, cost centre | Grade | Manager | Start date | Limits |
|---|---|---|---|---|---|---|---|---|
| EMP-3200 | Ilsa Carrow | installation engineer | ENT-3 | DEP-22, CC-123 | G3 | EMP-3046 | 5 Apr 2021 | AL-1 |
| EMP-3201 | Fenwick Daunt | installation engineer | ENT-3 | DEP-22, CC-123 | G2 | EMP-3046 | 12 Sep 2023 | - |
| EMP-3202 | Oriel Pascoe | warehouse operative | ENT-2 | DEP-18, CC-116 | G1 | EMP-3034 | 3 Feb 2022 | - |
| EMP-3203 | Tegen Rowse | warehouse operative | ENT-2 | DEP-18, CC-116 | G1 | EMP-3034 | 19 Jul 2023 | - |
| EMP-3204 | Jago Menhenick | warehouse operative | ENT-2 | DEP-18, CC-116 | G1 | EMP-3034 | 8 Jan 2025 | - |
| EMP-3205 | Demelza Hocking | service planner | ENT-3 | DEP-24, CC-127 | G3 | EMP-3054 | 22 Mar 2022 | AL-1 |
| EMP-3206 | Piran Tonkin | service planner | ENT-3 | DEP-24, CC-127 | G2 | EMP-3054 | 10 Oct 2024 | - |
| EMP-3207 | Morwen Jory | customer service adviser, part time | ENT-2 | DEP-21, CC-122 | G1 | EMP-3043 | 6 May 2024 | - |
| EMP-3208 | Cador Nance | customer service adviser | ENT-2 | DEP-21, CC-122 | G1 | EMP-3043 | 14 Feb 2023 | - |
| EMP-3209 | Elowen Trewin | customer service adviser | ENT-2 | DEP-21, CC-122 | G1 | EMP-3043 | 2 Sep 2025 | - |
| EMP-3210 | Locryn Bray | customer service adviser | ENT-2 | DEP-21, CC-122 | G2 | EMP-3043 | 17 Jun 2021 | - |
| EMP-3211 | Hesper Quiller | payroll officer | ENT-1 | DEP-12, CC-104 | G3 | EMP-3017 | 11 Mar 2021 | AL-1 |
| EMP-3212 | Anwen Treharne | reward manager | ENT-1 | DEP-12, CC-104 | G5 | EMP-3014 | 1 Sep 2019 | AL-3 |
| EMP-3213 | Rosen Kessell | account manager | ENT-2 | DEP-20, CC-119 | G4 | EMP-3039 | 16 Aug 2026 | AL-2 |
| EMP-3214 | Tristan Bolitho | account manager | ENT-2 | DEP-20, CC-119 | G4 | EMP-3039 | 4 Nov 2019 | AL-2 |
| EMP-3215 | Wenna Polglaze | account manager | ENT-2 | DEP-20, CC-120 | G4 | EMP-3039 | 21 Jan 2021 | AL-2 |
| EMP-3216 | Gorran Vosper | sales operations analyst | ENT-2 | DEP-20, CC-119 | G4 | EMP-3039 | 7 Jun 2018 | AL-2 |
| EMP-3217 | Kerensa Lanyon | account manager | ENT-2 | DEP-20, CC-119 | G4 | EMP-3039 | 15 Mar 2020 | AL-2 |
| EMP-3218 | Austell Pender | account manager | ENT-2 | DEP-20, CC-119 | G4 | EMP-3039 | 2 Oct 2023 | AL-2 |
| EMP-3219 | Sennen Carthew | account manager | ENT-2 | DEP-20, CC-119 | G4 | EMP-3039 | 9 Jan 2024 | AL-2 |
| EMP-3220 | Ruan Dunstan | service sales executive | ENT-3 | DEP-24, CC-128 | G3 | EMP-3056 | 30 Apr 2022 | AL-1 |

### Vendors

Terms "2% 10, net 30" mean 2% of the invoice's gross off when paid within 10 calendar days of the invoice date, otherwise due 30 calendar days after it. "Non-PO list" is yes where the vendor's supplies are on the list an invoice with no purchase order may come from (electricity and water, rent, insurance, local business charges). Bank details are the payables system's.

| Vendor | Name | Supplies | Country | Email domain | Terms | Non-PO list |
|---|---|---|---|---|---|---|
| VEN-501 | Brackwater Steel Supplies | steel bar and sheet | Meridia | brackwater-steel.example | net 30 | no |
| VEN-502 | Calloway Fasteners | bolts, nuts, washers | Meridia | calloway-fasteners.example | net 30 | no |
| VEN-503 | Hesketh Pipe and Fitting | pipe blanks, couplings, flanges | Meridia | hesketh-pipe.example | 2% 10, net 30 | no |
| VEN-504 | Orrell Castings | iron and brass castings | Meridia | orrell-castings.example | net 45 | no |
| VEN-505 | Pennard Coatings | paint and zinc plating | Meridia | pennard-coatings.example | net 30 | no |
| VEN-506 | Quarrington Tooling | press tools and dies | Ostrenia | quarrington-tooling.example | net 60 | no |
| VEN-507 | Rushmere Packaging | cartons and pallet wrap | Meridia | rushmere-packaging.example | 2% 10, net 30 | no |
| VEN-508 | Saltby Industrial Gases | welding and cutting gases | Meridia | saltby-gases.example | net 30 | no |
| VEN-509 | Tolland Machine Services | machine maintenance | Meridia | tolland-machine.example | net 30 | no |
| VEN-510 | Upwell Safety Wear | protective clothing | Meridia | upwell-safety.example | net 30 | no |
| VEN-511 | Varley Electrical Wholesale | electrical parts | Meridia | varley-electrical.example | 2% 10, net 30 | no |
| VEN-512 | Wexcombe Forgings | forged brackets and blanks | Calvaro | wexcombe-forgings.example | net 45 | no |
| VEN-513 | Yarrow Lubricants | oils and greases | Meridia | yarrow-lubricants.example | net 30 | no |
| VEN-514 | Ashdown Fleet Leasing | truck leasing | Meridia | ashdown-fleet.example | net 30 | no |
| VEN-515 | Barrowfield Tyres | truck tyres | Meridia | barrowfield-tyres.example | net 30 | no |
| VEN-516 | Cleeve Fuel Cards | fuel cards | Meridia | cleeve-fuel.example | net 15 | no |
| VEN-517 | Dunmore Racking | warehouse racking | Meridia | dunmore-racking.example | net 30 | no |
| VEN-518 | Elsworth Forklift Hire | forklift hire | Meridia | elsworth-forklift.example | net 30 | no |
| VEN-519 | Fenwick Freight | road freight | Meridia | fenwick-freight.example | net 30 | no |
| VEN-520 | Garside Pallets | wooden pallets | Meridia | garside-pallets.example | 2% 10, net 30 | no |
| VEN-521 | Northgate Power and Water | electricity and water | Meridia | northgate-power.example | net 14 | yes |
| VEN-522 | Ferry Row Estates | warehouse rent | Meridia | ferryrow-estates.example | net 7 | yes |
| VEN-523 | Ilvane Mutual Insurance | insurance | Meridia | ilvane-mutual.example | net 7 | yes |
| VEN-524 | Port Ilvane Borough Council | local business charges | Meridia | portilvane-borough.example | net 30 | yes |
| VEN-525 | Harrowgate Office Supplies | stationery | Meridia | harrowgate-office.example | net 30 | no |
| VEN-526 | Ingleby IT Services | IT support and projects | Meridia | ingleby-it.example | net 30 | no |
| VEN-527 | Kelsall Software Licensing | software licences | Meridia | kelsall-software.example | net 30 | no |
| VEN-528 | Lindale Telecom | phone and data lines | Meridia | lindale-telecom.example | net 30 | no |
| VEN-529 | Marston Cleaning Services | site cleaning | Meridia | marston-cleaning.example | net 30 | no |
| VEN-530 | Netherby Security | site security | Meridia | netherby-security.example | net 30 | no |
| VEN-531 | Oakhurst Training | training courses | Meridia | oakhurst-training.example | net 30 | no |
| VEN-532 | Pryor and Vane Advisory | business advice | Meridia | pryorvane-advisory.example | net 30 | no |
| VEN-533 | Radley Recruitment | recruitment | Meridia | radley-recruitment.example | net 30 | no |
| VEN-534 | Stainton Travel | travel booking | Meridia | stainton-travel.example | net 15 | no |
| VEN-535 | Thornbury Hotels | hotel rooms | Meridia | thornbury-hotels.example | net 15 | no |
| VEN-536 | Ulverston Van Hire | van hire | Meridia | ulverston-vans.example | net 30 | no |
| VEN-537 | Whitlow Spares | installation spares | Meridia | whitlow-spares.example | net 30 | no |
| VEN-538 | Axholme Lifting Gear | lifting gear | Meridia | axholme-lifting.example | net 30 | no |
| VEN-539 | Bramwell Hand Tools | hand tools | Meridia | bramwell-tools.example | net 30 | no |
| VEN-540 | Castleton Instruments | test instruments | Ostrenia | castleton-instruments.example | net 60 | no |
| VEN-560 | Kirkstone Steel Stockholders | steel bar and sheet | Meridia | kirkstone-steel.example | net 30 | no |
| VEN-561 | Lowmoor Metals | steel bar and sheet | Meridia | lowmoor-metals.example | net 30 | no |
| VEN-562 | Brindle Materials Handling | forklift hire | Meridia | brindle-handling.example | net 30 | no |
| VEN-563 | Coldharbour Lift Trucks | forklift hire | Meridia | coldharbour-lift.example | net 30 | no |
| VEN-564 | Ashby Corrugated | cartons | Meridia | ashby-corrugated.example | net 30 | no |
| VEN-565 | Penhallow Box Company | cartons | Meridia | penhallow-box.example | net 30 | no |
| VEN-566 | Treleven Packaging | cartons | Meridia | treleven-packaging.example | net 30 | no |
| VEN-567 | Garrick Workwear | protective clothing | Meridia | garrick-workwear.example | net 30 | no |
| VEN-568 | Hollins Safety Supply | protective clothing | Meridia | hollins-safety.example | net 30 | no |
| VEN-569 | Dunstall Forge | forged brackets and blanks | Calvaro | dunstall-forge.example | net 45 | no |
| VEN-570 | Marbury Drop Forgings | forged brackets and blanks | Meridia | marbury-forgings.example | net 45 | no |
| VEN-571 | Pellow Valve Company | valves | Meridia | pellow-valve.example | net 30 | no |
| VEN-590 | Harcastle Pryde | legal services | Meridia | harcastle-pryde.example | net 30 | no |
| VEN-591 | Ellingham Rooke | legal services | Meridia | ellingham-rooke.example | net 30 | no |
| VEN-592 | Pennistone Vale | legal services | Meridia | pennistone-vale.example | net 30 | no |
| VEN-593 | Brindle and Coombe | patent and trade mark attorneys | Meridia | brindle-coombe.example | net 30 | no |

A search matches any word: `list_vendors` with `country=Ostrenia` finds VEN-506 and VEN-540.

### Customers

Credit limits, invoices and dunning are the receivables system's.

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
| CUS-640 | Hartlegate Fabrications | ENT-1 | Meridia | net 30 |
| CUS-641 | Marrowby Heating Installers | ENT-2 | Meridia | net 30 |
| CUS-642 | Saltrigg Property Services | ENT-3 | Meridia | net 45 |
| CUS-643 | Kestle Valley Farms | ENT-2 | Meridia | net 30 |
| CUS-644 | Tamberley Leisure Centres | ENT-3 | Meridia | net 30 |

### Banks and countries

The banks are simulated: Marrowgate Bank and Kesterby Bank (Meridia), Calvaro Commerce Bank (Calvaro), Ostrenia Union Bank (Ostrenia). The countries: Meridia (QM, the company's country), Ostrenia (QO) and Calvaro (QV).

### For the other systems

`seed_registry.py` gives the helpers the other systems import, each reading with `.get`: `employee_of`, `vendor_of`, `customer_of`, `entity_of`, `department_of`, `cost_centre_of`, `position_of`, `name_of`, `named` ("Petra Ollerby (EMP-3004)"), `management_line`, `limits_held`, `approver_limit` (the highest limit for a kind of approval on a date) and `covers` (whether that limit covers an amount; equal is within).

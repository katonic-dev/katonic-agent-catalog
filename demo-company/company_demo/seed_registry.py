"""Seed of the registry: the fixed register every system of both packs reads and none changes.

The register of: the three entities, the departments with two cost centres each, the grades,
the approval matrix AL-1 to AL-9, the employees EMP-3001 to EMP-3060 with their positions POS-2001 to POS-2060, the vendors
VEN-501 to VEN-540, the customers CUS-601 to CUS-620, the simulated banks and the countries.

A later group adds its employees by appending rows to EMPLOYEE_ROWS (or to a list of its own named in EMPLOYEE_PARTS):
HR 01 EMP-3100 to EMP-3137, finance 02 EMP-3150 to EMP-3153, finance 03 EMP-3170 to EMP-3179, HR 02 EMP-3200 to EMP-3220,
HR 03 EMP-3240 to EMP-3267, marketing EMP-3470 to EMP-3472. A position with no holder is a row of POSITION_PARTS (HR 01 adds its vacant and new seats
there). Each row gives the employee's written start date; the service builds the date as the same number
of days before the company date as the written date is before 30 Nov 2026, so every date moves with the company date. An
employee's position is POS-2nnn for EMP-3nnn and takes the employee's title. The limits an employee holds are worked out
from the grade, the position and the department, as the approval matrix says, so a new row needs no limits of its own.

The helpers at the end (employee_of, vendor_of, customer_of, entity_of, department_of, cost_centre_of, name_of, named,
management_line, limits_held, approver_limit, covers) are what the other systems import. Each reads with .get, so it works
while a record set is empty.
"""

from __future__ import annotations

from datetime import date, timedelta

PINNED = date(2026, 11, 30)  # the date the area files write their start dates against; never a date of the data
MONTH_NO = {m: i + 1 for i, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"))}


def written_to_date(today: date, written: str) -> str:
    """'4 Feb 2019' -> the date as many days before the company date as 4 Feb 2019 is before 30 Nov 2026, as YYYY-MM-DD."""
    day, month, year = written.split()
    back = (PINNED - date(int(year), MONTH_NO[month], int(day))).days
    return (today - timedelta(days=back)).isoformat()


# ------------------------------------------------------------------ entities, departments, cost centres, grades
ENTITIES = [
    ("ENT-1", "Tarnwell Manufacturing", "Northgate", "makes metal fittings; holds the shared departments"),
    ("ENT-2", "Tarnwell Distribution", "Ferry Row", "warehouses and delivers the fittings"),
    ("ENT-3", "Tarnwell Services", "Port Ilvane", "installs and maintains the fittings"),
]

# department, name, entity, (first cost centre, name), (second cost centre, name), the department's head
DEPARTMENTS = [
    ("DEP-11", "Finance", "ENT-1", ("CC-101", "finance operations"), ("CC-102", "finance control"), "EMP-3001"),
    ("DEP-12", "Human resources", "ENT-1", ("CC-103", "people services"), ("CC-104", "payroll"), "EMP-3014"),
    ("DEP-13", "Information technology", "ENT-1", ("CC-105", "IT operations"), ("CC-106", "IT projects"), "EMP-3018"),
    ("DEP-14", "Procurement", "ENT-1", ("CC-107", "purchasing"), ("CC-108", "supplier quality"), "EMP-3020"),
    ("DEP-15", "Production", "ENT-1", ("CC-109", "press shop"), ("CC-110", "finishing line"), "EMP-3023"),
    ("DEP-16", "Quality", "ENT-1", ("CC-111", "quality control"), ("CC-112", "test laboratory"), "EMP-3028"),
    ("DEP-17", "Plant engineering", "ENT-1", ("CC-113", "plant maintenance"), ("CC-114", "tooling"), "EMP-3030"),
    ("DEP-18", "Warehouse", "ENT-2", ("CC-115", "Ferry Row warehouse"), ("CC-116", "packing and returns"), "EMP-3032"),
    ("DEP-19", "Transport", "ENT-2", ("CC-117", "fleet"), ("CC-118", "road costs"), "EMP-3036"),
    ("DEP-20", "Sales", "ENT-2", ("CC-119", "trade sales"), ("CC-120", "key accounts"), "EMP-3039"),
    ("DEP-21", "Customer service", "ENT-2", ("CC-121", "customer service"), ("CC-122", "order desk"), "EMP-3043"),
    ("DEP-22", "Installation", "ENT-3", ("CC-123", "installation crews"), ("CC-124", "installation projects"), "EMP-3045"),
    ("DEP-23", "Field maintenance", "ENT-3", ("CC-125", "maintenance crews"), ("CC-126", "service contracts"), "EMP-3050"),
    ("DEP-24", "Service planning", "ENT-3", ("CC-127", "service planning"), ("CC-128", "service sales"), "EMP-3054"),
    ("DEP-25", "Executive office", "ENT-1", ("CC-129", "executive office"), ("CC-130", "internal audit"), "EMP-3060"),
]

GRADES = [
    ("G1", "operative or adviser"), ("G2", "skilled worker or clerk"), ("G3", "officer, engineer or supervisor"),
    ("G4", "team lead or specialist"), ("G5", "manager"), ("G6", "head of function"), ("G7", "director"),
]
GRADE_RANK = {g: i + 1 for i, (g, _) in enumerate(GRADES)}

# ------------------------------------------------------------------ the approval matrix
# id, held by (in words), approves (in words), the limits by kind (None: no upper limit), and who holds it
PO, EXPENSES, REQUISITIONS, OFFERS = "purchase orders", "expense claims", "requisitions", "offers"
PAYMENTS, RUN_RELEASE, JOURNALS = "payments", "payment run release", "manual journals"
APPROVAL_LIMITS = [
    ("AL-1", "every employee of grade G3", "purchase orders; expense claims", "up to and including USD 1,000",
     {PO: 1000.0, EXPENSES: 1000.0}, {"grade": "G3"}),
    ("AL-2", "every employee of grade G4", "purchase orders; expense claims", "up to and including USD 5,000",
     {PO: 5000.0, EXPENSES: 5000.0}, {"grade": "G4"}),
    ("AL-3", "every employee of grade G5", "purchase orders; expense claims; requisitions (their yearly cost); offers (their "
     "yearly salary)", "up to and including USD 20,000",
     {PO: 20000.0, EXPENSES: 20000.0, REQUISITIONS: 20000.0, OFFERS: 20000.0}, {"grade": "G5"}),
    ("AL-4", "every employee of grade G6", "purchase orders; expense claims; requisitions (their yearly cost); offers (their "
     "yearly salary)", "up to and including USD 75,000",
     {PO: 75000.0, EXPENSES: 75000.0, REQUISITIONS: 75000.0, OFFERS: 75000.0}, {"grade": "G6"}),
    ("AL-5", "every employee of grade G7", "purchase orders; expense claims; requisitions (their yearly cost); offers (their "
     "yearly salary)", "up to and including USD 250,000",
     {PO: 250000.0, EXPENSES: 250000.0, REQUISITIONS: 250000.0, OFFERS: 250000.0}, {"grade": "G7"}),
    ("AL-6", "the chief financial officer (POS-2001)", "purchase orders; expense claims; a payment in a run above the AL-7 "
     "limit, as a second approval", "USD 1,000,000; a payment of any amount",
     {PO: 1000000.0, EXPENSES: 1000000.0, PAYMENTS: None}, {"position": "POS-2001"}),
    ("AL-7", "the finance controller (POS-2002)", "the release of a payment run; each payment in it",
     "USD 250,000 a payment; a payment above also needs AL-6", {RUN_RELEASE: None, PAYMENTS: 250000.0},
     {"position": "POS-2002"}),
    ("AL-8", "the chief executive (POS-2060)", "purchase orders above the AL-6 limit", "no upper limit", {PO: None},
     {"position": "POS-2060"}),
    ("AL-9", "manual journals: grade G5 or above in DEP-11; the finance controller; the chief financial officer",
     "manual journals", "G5 in DEP-11 USD 50,000; the finance controller USD 500,000; the chief financial officer no upper "
     "limit", {JOURNALS: 50000.0}, {"journals": True}),
]
JOURNAL_LIMITS = {"POS-2001": None, "POS-2002": 500000.0}  # AL-9 for these two positions; any other holder USD 50,000

# ------------------------------------------------------------------ employees
# employee, name, title, entity, department, cost centre (None: the department's first), grade, manager, start date as written
EMPLOYEE_ROWS = [
    ("EMP-3001", "Corin Vasselby", "chief financial officer", "ENT-1", "DEP-11", "CC-102", "G7", "EMP-3060", "4 Feb 2019"),
    ("EMP-3002", "Maren Throssell", "finance controller", "ENT-1", "DEP-11", "CC-102", "G6", "EMP-3001", "12 Jun 2017"),
    ("EMP-3003", "Idris Kellaway", "accounts payable manager", "ENT-1", "DEP-11", "CC-101", "G5", "EMP-3002", "3 Sep 2015"),
    ("EMP-3004", "Petra Ollerby", "accounts payable officer", "ENT-1", "DEP-11", "CC-101", "G3", "EMP-3003", "18 Jan 2021"),
    ("EMP-3005", "Tobin Rasquell", "accounts payable officer", "ENT-1", "DEP-11", "CC-101", "G3", "EMP-3003", "7 Mar 2023"),
    ("EMP-3006", "Wren Askell", "vendor master team lead", "ENT-1", "DEP-11", "CC-101", "G4", "EMP-3003", "22 Oct 2018"),
    ("EMP-3007", "Jory Brannagh", "vendor master clerk", "ENT-1", "DEP-11", "CC-101", "G2", "EMP-3006", "9 May 2022"),
    ("EMP-3008", "Selma Ketteridge", "expenses team lead", "ENT-1", "DEP-11", "CC-101", "G4", "EMP-3003", "14 Nov 2016"),
    ("EMP-3009", "Nico Farrance", "expenses clerk", "ENT-1", "DEP-11", "CC-101", "G2", "EMP-3008", "2 Aug 2024"),
    ("EMP-3010", "Odette Quarmby", "treasury analyst", "ENT-1", "DEP-11", "CC-102", "G4", "EMP-3002", "6 Apr 2020"),
    ("EMP-3011", "Lucan Dewhirst", "financial accountant", "ENT-1", "DEP-11", "CC-102", "G5", "EMP-3002", "1 Jul 2014"),
    ("EMP-3012", "Halla Prothero", "credit controller", "ENT-1", "DEP-11", "CC-102", "G4", "EMP-3002", "19 Sep 2019"),
    ("EMP-3013", "Bastian Ormsby", "management accountant", "ENT-1", "DEP-11", "CC-102", "G4", "EMP-3002", "11 Jan 2022"),
    ("EMP-3014", "Ines Wakefold", "HR director", "ENT-1", "DEP-12", None, "G7", "EMP-3060", "5 Mar 2018"),
    ("EMP-3015", "Dorian Elsdon", "HR business partner", "ENT-1", "DEP-12", None, "G5", "EMP-3014", "27 Jul 2020"),
    ("EMP-3016", "Freya Tullock", "HR officer", "ENT-1", "DEP-12", None, "G3", "EMP-3015", "13 Feb 2023"),
    ("EMP-3017", "Ansel Merriweather", "payroll lead", "ENT-1", "DEP-12", "CC-104", "G4", "EMP-3014", "8 Oct 2012"),
    ("EMP-3018", "Kit Sandercock", "IT manager", "ENT-1", "DEP-13", None, "G5", "EMP-3001", "16 May 2016"),
    ("EMP-3019", "Rhian Polgrean", "IT support analyst", "ENT-1", "DEP-13", None, "G3", "EMP-3018", "4 Sep 2023"),
    ("EMP-3020", "Magnus Threlfall", "procurement manager", "ENT-1", "DEP-14", None, "G5", "EMP-3001", "20 Jan 2017"),
    ("EMP-3021", "Ottilie Varden", "buyer", "ENT-1", "DEP-14", None, "G3", "EMP-3020", "10 Jun 2021"),
    ("EMP-3022", "Caspar Nolloth", "buyer", "ENT-1", "DEP-14", None, "G3", "EMP-3020", "3 Apr 2024"),
    ("EMP-3023", "Greer Ashworthy", "managing director, Tarnwell Manufacturing", "ENT-1", "DEP-15", None, "G7", "EMP-3060",
     "1 Feb 2013"),
    ("EMP-3024", "Leopold Harnett", "production manager", "ENT-1", "DEP-15", None, "G6", "EMP-3023", "15 Aug 2011"),
    ("EMP-3025", "Tamsin Rookwood", "production supervisor", "ENT-1", "DEP-15", None, "G4", "EMP-3024", "23 Mar 2015"),
    ("EMP-3026", "Emrys Collander", "machine operator", "ENT-1", "DEP-15", None, "G1", "EMP-3025", "6 Nov 2020"),
    ("EMP-3027", "Juno Pettigrew", "machine operator", "ENT-1", "DEP-15", "CC-110", "G1", "EMP-3025", "17 Jul 2025"),
    ("EMP-3028", "Sorrel Haverly", "quality manager", "ENT-1", "DEP-16", None, "G5", "EMP-3023", "12 Dec 2014"),
    ("EMP-3029", "Arlo Fennimore", "quality inspector", "ENT-1", "DEP-16", None, "G2", "EMP-3028", "28 Feb 2022"),
    ("EMP-3030", "Beatrix Mowbray", "engineering manager", "ENT-1", "DEP-17", None, "G5", "EMP-3023", "9 Sep 2010"),
    ("EMP-3031", "Ewan Stallard", "maintenance technician", "ENT-1", "DEP-17", None, "G2", "EMP-3030", "14 Apr 2019"),
    ("EMP-3032", "Clemence Ardley", "managing director, Tarnwell Distribution", "ENT-2", "DEP-18", None, "G7", "EMP-3060",
     "2 May 2016"),
    ("EMP-3033", "Fergus Wainhouse", "warehouse manager", "ENT-2", "DEP-18", None, "G5", "EMP-3032", "21 Nov 2013"),
    ("EMP-3034", "Linnea Torbett", "warehouse supervisor", "ENT-2", "DEP-18", None, "G3", "EMP-3033", "7 Jan 2020"),
    ("EMP-3035", "Hamish Corrigall", "warehouse operative", "ENT-2", "DEP-18", "CC-116", "G1", "EMP-3034", "30 Jun 2024"),
    ("EMP-3036", "Viggo Larkspur", "transport manager", "ENT-2", "DEP-19", None, "G5", "EMP-3032", "18 Oct 2017"),
    ("EMP-3037", "Della Moorcroft", "driver", "ENT-2", "DEP-19", None, "G2", "EMP-3036", "25 Mar 2021"),
    ("EMP-3038", "Rafe Tennison", "driver", "ENT-2", "DEP-19", None, "G2", "EMP-3036", "11 Aug 2023"),
    ("EMP-3039", "Saskia Brandreth", "sales director", "ENT-2", "DEP-20", None, "G6", "EMP-3032", "3 Feb 2015"),
    ("EMP-3040", "Jonah Kilbride", "account manager", "ENT-2", "DEP-20", "CC-120", "G4", "EMP-3039", "19 May 2020"),
    ("EMP-3041", "Mila Overend", "account manager", "ENT-2", "DEP-20", None, "G4", "EMP-3039", "8 Sep 2022"),
    ("EMP-3042", "Toby Swaledale", "sales coordinator", "ENT-2", "DEP-20", None, "G2", "EMP-3039", "13 Jan 2025"),
    ("EMP-3043", "Imogen Hartree", "customer service lead", "ENT-2", "DEP-21", None, "G4", "EMP-3032", "26 Jun 2018"),
    ("EMP-3044", "Kasimir Dunlevy", "customer service adviser", "ENT-2", "DEP-21", None, "G1", "EMP-3043", "4 Oct 2023"),
    ("EMP-3045", "Philippa Rendall", "managing director, Tarnwell Services", "ENT-3", "DEP-22", None, "G7", "EMP-3060",
     "10 Mar 2014"),
    ("EMP-3046", "Ronan Gilchrest", "installation manager", "ENT-3", "DEP-22", None, "G5", "EMP-3045", "29 Sep 2016"),
    ("EMP-3047", "Elodie Sparrowe", "installation engineer", "ENT-3", "DEP-22", None, "G3", "EMP-3046", "15 Feb 2021"),
    ("EMP-3048", "Barnaby Treloar", "installation engineer", "ENT-3", "DEP-22", None, "G3", "EMP-3046", "6 Jul 2022"),
    ("EMP-3049", "Ysolde Marchbank", "installation engineer", "ENT-3", "DEP-22", None, "G2", "EMP-3046", "20 Apr 2025"),
    ("EMP-3050", "Cormick Bale", "field maintenance manager", "ENT-3", "DEP-23", None, "G5", "EMP-3045", "1 Dec 2012"),
    ("EMP-3051", "Niamh Arkwright", "field technician", "ENT-3", "DEP-23", None, "G2", "EMP-3050", "17 Mar 2019"),
    ("EMP-3052", "Osric Penfold", "field technician", "ENT-3", "DEP-23", None, "G2", "EMP-3050", "9 Nov 2021"),
    ("EMP-3053", "Talulah Greaves", "field technician", "ENT-3", "DEP-23", None, "G2", "EMP-3050", "24 Aug 2024"),
    ("EMP-3054", "Severin Hallam", "service planning manager", "ENT-3", "DEP-24", None, "G5", "EMP-3045", "5 Jun 2017"),
    ("EMP-3055", "Annika Roscoe", "service planner", "ENT-3", "DEP-24", None, "G3", "EMP-3054", "12 Oct 2020"),
    ("EMP-3056", "Lorcan Whitby", "service sales lead", "ENT-3", "DEP-24", "CC-128", "G4", "EMP-3045", "28 Jan 2019"),
    ("EMP-3057", "Delphine Cottam", "executive assistant", "ENT-1", "DEP-25", None, "G3", "EMP-3060", "3 Jul 2018"),
    ("EMP-3058", "Gideon Ferrars", "internal audit manager", "ENT-1", "DEP-25", "CC-130", "G5", "EMP-3060", "14 Sep 2015"),
    ("EMP-3059", "Morwenna Tregarth", "company secretary", "ENT-1", "DEP-25", None, "G5", "EMP-3060", "22 Apr 2016"),
    ("EMP-3060", "Aurelio Banfield", "chief executive", "ENT-1", "DEP-25", None, "G7", None, "7 Jan 2009"),
]

# Finance group 2: EMP-3150 to EMP-3153. EMP-3154 to EMP-3169 stay free.
FINANCE_2_ROWS = [
    ("EMP-3150", "Sabine Ottery", "treasury accountant", "ENT-1", "DEP-11", "CC-102", "G4", "EMP-3002", "14 Apr 2021"),
    ("EMP-3151", "Rufus Haldane", "group reporting accountant", "ENT-1", "DEP-11", "CC-102", "G5", "EMP-3002", "6 Feb 2019"),
    ("EMP-3152", "Yara Pendlebury", "general ledger accountant", "ENT-1", "DEP-11", "CC-102", "G3", "EMP-3011", "21 Jun 2022"),
    ("EMP-3153", "Corvin Fairleigh", "fixed assets accountant", "ENT-1", "DEP-11", "CC-102", "G4", "EMP-3011", "10 Jan 2020"),
]
# Finance group 3: EMP-3170. EMP-3171 to EMP-3179 stay free.
FINANCE_3_ROWS = [
    ("EMP-3170", "Wynne Calderbrook", "finance business partner", "ENT-1", "DEP-11", "CC-102", "G5", "EMP-3002", "2 Mar 2020"),
]

# HR group 1: EMP-3100 to EMP-3137 as named; every other id from EMP-3100 to
# EMP-3149 stays free. The people system holds the leaving dates and the leave category beside the register.
HR_1_ROWS = [
    ("EMP-3100", "Hadley Marrish", "head of service operations", "ENT-3", "DEP-23", "CC-125", "G6", "EMP-3045", "3 Mar 2020"),
    ("EMP-3101", "Tomas Quennell", "service planner", "ENT-3", "DEP-24", "CC-127", "G3", "EMP-3054", "14 Jun 2021"),
    ("EMP-3103", "Rosalind Achard", "maintenance contracts manager", "ENT-3", "DEP-23", "CC-126", "G5", "EMP-3100", "2 May 2019"),
    ("EMP-3105", "Wilf Cardew", "customer service adviser", "ENT-2", "DEP-21", "CC-121", "G1", "EMP-3043", "9 Jan 2022"),
    ("EMP-3108", "Perrin Haslow", "recruiter", "ENT-1", "DEP-12", "CC-103", "G3", "EMP-3015", "4 Apr 2022"),
    ("EMP-3109", "Junia Fallowes", "onboarding coordinator", "ENT-1", "DEP-12", "CC-103", "G3", "EMP-3015", "21 Sep 2023"),
    ("EMP-3131", "Kenver Doust", "field technician", "ENT-3", "DEP-23", "CC-125", "G2", "EMP-3050", "7 Dec 2026"),
    ("EMP-3132", "Aldous Pengelly", "warehouse operative", "ENT-2", "DEP-18", "CC-116", "G1", "EMP-3034", "1 Dec 2026"),
    ("EMP-3133", "Briony Clemow", "quality inspector", "ENT-1", "DEP-16", "CC-111", "G2", "EMP-3028", "14 Dec 2026"),
    ("EMP-3134", "Caradoc Venning", "account manager", "ENT-2", "DEP-20", "CC-119", "G4", "EMP-3039", "9 Dec 2026"),
    ("EMP-3135", "Ottoline Rouse", "IT support analyst", "ENT-1", "DEP-13", "CC-105", "G3", "EMP-3018", "3 Dec 2026"),
    ("EMP-3136", "Gawen Trebilcock", "driver", "ENT-2", "DEP-19", "CC-117", "G2", "EMP-3036", "15 Dec 2026"),
    ("EMP-3137", "Merryn Kitto", "installation engineer", "ENT-3", "DEP-22", "CC-123", "G3", "EMP-3046", "23 Nov 2026"),
]
# HR group 3: EMP-3240 to EMP-3246, EMP-3250 to EMP-3255, EMP-3260 to EMP-3262 and
# EMP-3265 to EMP-3267. Every other id from EMP-3240 to EMP-3270 stays free.
HR_3_ROWS = [
    ("EMP-3240", "Corvin Pellow", "machine operator", "ENT-1", "DEP-15", "CC-109", "G1", "EMP-3025", "4 Mar 2024"),
    ("EMP-3241", "Tamara Keast", "field technician", "ENT-3", "DEP-23", "CC-125", "G2", "EMP-3050", "11 Jan 2022"),
    ("EMP-3242", "Wynn Hosken", "sales coordinator", "ENT-2", "DEP-20", "CC-119", "G2", "EMP-3039", "6 Jun 2023"),
    ("EMP-3243", "Brannoc Teague", "account manager", "ENT-2", "DEP-20", "CC-119", "G4", "EMP-3039", "14 Oct 2019"),
    ("EMP-3244", "Elestren Moyle", "account manager", "ENT-2", "DEP-20", "CC-119", "G4", "EMP-3039", "2 Mar 2021"),
    ("EMP-3245", "Hedra Polkinghorne", "driver", "ENT-2", "DEP-19", "CC-117", "G2", "EMP-3036", "19 Apr 2022"),
    ("EMP-3246", "Lowen Tresize", "maintenance technician", "ENT-1", "DEP-17", "CC-113", "G2", "EMP-3030", "8 Aug 2017"),
    ("EMP-3250", "Morva Chegwidden", "machine operator", "ENT-1", "DEP-15", "CC-109", "G1", "EMP-3025", "7 Sep 2026"),
    ("EMP-3251", "Ysella Tremayne", "sales coordinator", "ENT-2", "DEP-20", "CC-120", "G2", "EMP-3039", "14 Sep 2026"),
    ("EMP-3252", "Jenifer Rosevear", "quality engineer", "ENT-1", "DEP-16", "CC-112", "G3", "EMP-3028", "2 Jun 2026"),
    ("EMP-3253", "Peder Angove", "driver", "ENT-2", "DEP-19", "CC-117", "G2", "EMP-3036", "4 May 2026"),
    ("EMP-3254", "Cadan Truscott", "maintenance engineer", "ENT-1", "DEP-17", "CC-114", "G3", "EMP-3030", "8 Jun 2026"),
    ("EMP-3255", "Senara Opie", "machine operator", "ENT-1", "DEP-15", "CC-110", "G1", "EMP-3025", "16 Sep 2026"),
    ("EMP-3260", "Bersaba Nankivell", "account manager", "ENT-2", "DEP-20", "CC-120", "G4", "EMP-3039", "3 Feb 2020"),
    ("EMP-3261", "Jowan Sleeman", "yard operative", "ENT-2", "DEP-19", "CC-117", "G1", "EMP-3036", "1 Jun 2026"),
    ("EMP-3262", "Loveday Penrose", "sales administrator, fixed term", "ENT-2", "DEP-20", "CC-119", "G1", "EMP-3039",
     "11 Mar 2026"),
    ("EMP-3265", "Rozenn Carlyon", "employee relations lead", "ENT-1", "DEP-12", "CC-103", "G5", "EMP-3014", "9 Apr 2018"),
    ("EMP-3266", "Mabyn Treloweth", "HR operations officer", "ENT-1", "DEP-12", "CC-103", "G3", "EMP-3015", "1 Jul 2021"),
    ("EMP-3267", "Kerra Jewell", "equality case specialist", "ENT-1", "DEP-12", "CC-103", "G4", "EMP-3265", "15 Jan 2020"),
]

# HR group 2: EMP-3200 to EMP-3220. EMP-3221 to EMP-3229 stay free. The people system holds
# beside the register EMP-3207's work week, EMP-3216's earlier position and EMP-3217's leave category; EMP-3214's leaving
# date is held by HR group 3's part.
HR_2_ROWS = [
    ("EMP-3200", "Ilsa Carrow", "installation engineer", "ENT-3", "DEP-22", "CC-123", "G3", "EMP-3046", "5 Apr 2021"),
    ("EMP-3201", "Fenwick Daunt", "installation engineer", "ENT-3", "DEP-22", "CC-123", "G2", "EMP-3046", "12 Sep 2023"),
    ("EMP-3202", "Oriel Pascoe", "warehouse operative", "ENT-2", "DEP-18", "CC-116", "G1", "EMP-3034", "3 Feb 2022"),
    ("EMP-3203", "Tegen Rowse", "warehouse operative", "ENT-2", "DEP-18", "CC-116", "G1", "EMP-3034", "19 Jul 2023"),
    ("EMP-3204", "Jago Menhenick", "warehouse operative", "ENT-2", "DEP-18", "CC-116", "G1", "EMP-3034", "8 Jan 2025"),
    ("EMP-3205", "Demelza Hocking", "service planner", "ENT-3", "DEP-24", "CC-127", "G3", "EMP-3054", "22 Mar 2022"),
    ("EMP-3206", "Piran Tonkin", "service planner", "ENT-3", "DEP-24", "CC-127", "G2", "EMP-3054", "10 Oct 2024"),
    ("EMP-3207", "Morwen Jory", "customer service adviser, part time", "ENT-2", "DEP-21", "CC-122", "G1", "EMP-3043",
     "6 May 2024"),
    ("EMP-3208", "Cador Nance", "customer service adviser", "ENT-2", "DEP-21", "CC-122", "G1", "EMP-3043", "14 Feb 2023"),
    ("EMP-3209", "Elowen Trewin", "customer service adviser", "ENT-2", "DEP-21", "CC-122", "G1", "EMP-3043", "2 Sep 2025"),
    ("EMP-3210", "Locryn Bray", "customer service adviser", "ENT-2", "DEP-21", "CC-122", "G2", "EMP-3043", "17 Jun 2021"),
    ("EMP-3211", "Hesper Quiller", "payroll officer", "ENT-1", "DEP-12", "CC-104", "G3", "EMP-3017", "11 Mar 2021"),
    ("EMP-3212", "Anwen Treharne", "reward manager", "ENT-1", "DEP-12", "CC-104", "G5", "EMP-3014", "1 Sep 2019"),
    ("EMP-3213", "Rosen Kessell", "account manager", "ENT-2", "DEP-20", "CC-119", "G4", "EMP-3039", "16 Aug 2026"),
    ("EMP-3214", "Tristan Bolitho", "account manager", "ENT-2", "DEP-20", "CC-119", "G4", "EMP-3039", "4 Nov 2019"),
    ("EMP-3215", "Wenna Polglaze", "account manager", "ENT-2", "DEP-20", "CC-120", "G4", "EMP-3039", "21 Jan 2021"),
    ("EMP-3216", "Gorran Vosper", "sales operations analyst", "ENT-2", "DEP-20", "CC-119", "G4", "EMP-3039", "7 Jun 2018"),
    ("EMP-3217", "Kerensa Lanyon", "account manager", "ENT-2", "DEP-20", "CC-119", "G4", "EMP-3039", "15 Mar 2020"),
    ("EMP-3218", "Austell Pender", "account manager", "ENT-2", "DEP-20", "CC-119", "G4", "EMP-3039", "2 Oct 2023"),
    ("EMP-3219", "Sennen Carthew", "account manager", "ENT-2", "DEP-20", "CC-119", "G4", "EMP-3039", "9 Jan 2024"),
    ("EMP-3220", "Ruan Dunstan", "service sales executive", "ENT-3", "DEP-24", "CC-128", "G3", "EMP-3056", "30 Apr 2022"),
]

# Later groups append their own lists here, each of rows shaped as EMPLOYEE_ROWS.
EMPLOYEE_PARTS: list[list[tuple]] = [EMPLOYEE_ROWS, FINANCE_2_ROWS, FINANCE_3_ROWS, HR_1_ROWS, HR_3_ROWS, HR_2_ROWS]

# Positions with no holder: position, title, entity, department, cost centre, grade. A position an employee holds is built
# from the employee's row; its grade and cost centre are the holder's. HR group 1 adds the vacant and new seats it names.
HR_1_POSITIONS = [
    ("POS-2102", "warehouse team leader", "ENT-2", "DEP-18", "CC-115", "G4"),
    ("POS-2104", "installation project coordinator", "ENT-3", "DEP-22", "CC-124", "G3"),
    ("POS-2110", "transport planner", "ENT-2", "DEP-19", "CC-117", "G3"),
    ("POS-2111", "production scheduler", "ENT-1", "DEP-15", "CC-109", "G4"),
    ("POS-2112", "service desk coordinator", "ENT-3", "DEP-24", "CC-127", "G3"),
    ("POS-2113", "HR administrator", "ENT-1", "DEP-12", "CC-103", "G2"),
    ("POS-2114", "warehouse operative", "ENT-2", "DEP-18", "CC-115", "G1"),
    ("POS-2115", "warehouse operative", "ENT-2", "DEP-18", "CC-115", "G1"),
    ("POS-2140", "machine operator", "ENT-1", "DEP-15", "CC-110", "G1"),
    ("POS-2141", "quality inspector", "ENT-1", "DEP-16", "CC-111", "G2"),
    ("POS-2142", "maintenance technician", "ENT-1", "DEP-17", "CC-113", "G2"),
    ("POS-2143", "IT support analyst", "ENT-1", "DEP-13", "CC-105", "G3"),
    ("POS-2144", "buyer", "ENT-1", "DEP-14", "CC-107", "G3"),
    ("POS-2145", "driver", "ENT-2", "DEP-19", "CC-117", "G2"),
    ("POS-2146", "account manager", "ENT-2", "DEP-20", "CC-119", "G4"),
    ("POS-2147", "field technician", "ENT-3", "DEP-23", "CC-125", "G2"),
    ("POS-2148", "service sales executive", "ENT-3", "DEP-24", "CC-128", "G3"),
    ("POS-2149", "test technician", "ENT-1", "DEP-16", "CC-112", "G2"),
]
POSITION_PARTS: list[list[tuple]] = [HR_1_POSITIONS]

# ------------------------------------------------------------------ vendors, customers, banks, countries
# vendor, name, supplies, country, email domain, terms
VENDOR_ROWS = [
    ("VEN-501", "Brackwater Steel Supplies", "steel bar and sheet", "Meridia", "brackwater-steel.example", "net 30"),
    ("VEN-502", "Calloway Fasteners", "bolts, nuts, washers", "Meridia", "calloway-fasteners.example", "net 30"),
    ("VEN-503", "Hesketh Pipe and Fitting", "pipe blanks, couplings, flanges", "Meridia", "hesketh-pipe.example", "2% 10, net 30"),
    ("VEN-504", "Orrell Castings", "iron and brass castings", "Meridia", "orrell-castings.example", "net 45"),
    ("VEN-505", "Pennard Coatings", "paint and zinc plating", "Meridia", "pennard-coatings.example", "net 30"),
    ("VEN-506", "Quarrington Tooling", "press tools and dies", "Ostrenia", "quarrington-tooling.example", "net 60"),
    ("VEN-507", "Rushmere Packaging", "cartons and pallet wrap", "Meridia", "rushmere-packaging.example", "2% 10, net 30"),
    ("VEN-508", "Saltby Industrial Gases", "welding and cutting gases", "Meridia", "saltby-gases.example", "net 30"),
    ("VEN-509", "Tolland Machine Services", "machine maintenance", "Meridia", "tolland-machine.example", "net 30"),
    ("VEN-510", "Upwell Safety Wear", "protective clothing", "Meridia", "upwell-safety.example", "net 30"),
    ("VEN-511", "Varley Electrical Wholesale", "electrical parts", "Meridia", "varley-electrical.example", "2% 10, net 30"),
    ("VEN-512", "Wexcombe Forgings", "forged brackets and blanks", "Calvaro", "wexcombe-forgings.example", "net 45"),
    ("VEN-513", "Yarrow Lubricants", "oils and greases", "Meridia", "yarrow-lubricants.example", "net 30"),
    ("VEN-514", "Ashdown Fleet Leasing", "truck leasing", "Meridia", "ashdown-fleet.example", "net 30"),
    ("VEN-515", "Barrowfield Tyres", "truck tyres", "Meridia", "barrowfield-tyres.example", "net 30"),
    ("VEN-516", "Cleeve Fuel Cards", "fuel cards", "Meridia", "cleeve-fuel.example", "net 15"),
    ("VEN-517", "Dunmore Racking", "warehouse racking", "Meridia", "dunmore-racking.example", "net 30"),
    ("VEN-518", "Elsworth Forklift Hire", "forklift hire", "Meridia", "elsworth-forklift.example", "net 30"),
    ("VEN-519", "Fenwick Freight", "road freight", "Meridia", "fenwick-freight.example", "net 30"),
    ("VEN-520", "Garside Pallets", "wooden pallets", "Meridia", "garside-pallets.example", "2% 10, net 30"),
    ("VEN-521", "Northgate Power and Water", "electricity and water", "Meridia", "northgate-power.example", "net 14"),
    ("VEN-522", "Ferry Row Estates", "warehouse rent", "Meridia", "ferryrow-estates.example", "net 7"),
    ("VEN-523", "Ilvane Mutual Insurance", "insurance", "Meridia", "ilvane-mutual.example", "net 7"),
    ("VEN-524", "Port Ilvane Borough Council", "local business charges", "Meridia", "portilvane-borough.example", "net 30"),
    ("VEN-525", "Harrowgate Office Supplies", "stationery", "Meridia", "harrowgate-office.example", "net 30"),
    ("VEN-526", "Ingleby IT Services", "IT support and projects", "Meridia", "ingleby-it.example", "net 30"),
    ("VEN-527", "Kelsall Software Licensing", "software licences", "Meridia", "kelsall-software.example", "net 30"),
    ("VEN-528", "Lindale Telecom", "phone and data lines", "Meridia", "lindale-telecom.example", "net 30"),
    ("VEN-529", "Marston Cleaning Services", "site cleaning", "Meridia", "marston-cleaning.example", "net 30"),
    ("VEN-530", "Netherby Security", "site security", "Meridia", "netherby-security.example", "net 30"),
    ("VEN-531", "Oakhurst Training", "training courses", "Meridia", "oakhurst-training.example", "net 30"),
    ("VEN-532", "Pryor and Vane Advisory", "business advice", "Meridia", "pryorvane-advisory.example", "net 30"),
    ("VEN-533", "Radley Recruitment", "recruitment", "Meridia", "radley-recruitment.example", "net 30"),
    ("VEN-534", "Stainton Travel", "travel booking", "Meridia", "stainton-travel.example", "net 15"),
    ("VEN-535", "Thornbury Hotels", "hotel rooms", "Meridia", "thornbury-hotels.example", "net 15"),
    ("VEN-536", "Ulverston Van Hire", "van hire", "Meridia", "ulverston-vans.example", "net 30"),
    ("VEN-537", "Whitlow Spares", "installation spares", "Meridia", "whitlow-spares.example", "net 30"),
    ("VEN-538", "Axholme Lifting Gear", "lifting gear", "Meridia", "axholme-lifting.example", "net 30"),
    ("VEN-539", "Bramwell Hand Tools", "hand tools", "Meridia", "bramwell-tools.example", "net 30"),
    ("VEN-540", "Castleton Instruments", "test instruments", "Ostrenia", "castleton-instruments.example", "net 60"),
]
# Later groups append vendors from VEN-550 upward here, each row shaped as VENDOR_ROWS.
VENDOR_PARTS: list[list[tuple]] = [VENDOR_ROWS]

# The supplies an invoice with no purchase order may be accepted for (AP-8).
NON_PO_SUPPLIES = ("electricity and water", "warehouse rent", "insurance", "local business charges")
NON_PO_LIST_WORDS = "electricity and water, rent, insurance, local business charges"

CUSTOMER_ROWS = [
    ("CUS-601", "Brightwell Plumbing Merchants", "ENT-2", "Meridia", "net 30"),
    ("CUS-602", "Corrin Building Supplies", "ENT-2", "Meridia", "net 30"),
    ("CUS-603", "Dellow Construction", "ENT-3", "Meridia", "net 45"),
    ("CUS-604", "Easterby Housing Trust", "ENT-3", "Meridia", "net 30"),
    ("CUS-605", "Fallowfield Mechanical", "ENT-2", "Meridia", "net 30"),
    ("CUS-606", "Gorsemoor Heating Services", "ENT-2", "Meridia", "net 30"),
    ("CUS-607", "Hollybank Care Estates", "ENT-3", "Meridia", "net 45"),
    ("CUS-608", "Inchbrook Shipyard Services", "ENT-1", "Meridia", "net 60"),
    ("CUS-609", "Jessop and Wray Builders", "ENT-2", "Meridia", "net 30"),
    ("CUS-610", "Kilnmoor Water Company", "ENT-3", "Meridia", "net 45"),
    ("CUS-611", "Lowther Fire Systems", "ENT-1", "Meridia", "net 30"),
    ("CUS-612", "Millbeck Retail Parks", "ENT-3", "Meridia", "net 30"),
    ("CUS-613", "Nantwell Engineering", "ENT-1", "Ostrenia", "net 60"),
    ("CUS-614", "Orchard Lane Schools Trust", "ENT-3", "Meridia", "net 30"),
    ("CUS-615", "Pickering Vale Contractors", "ENT-2", "Meridia", "net 30"),
    ("CUS-616", "Quenby Industrial Estates", "ENT-3", "Meridia", "net 45"),
    ("CUS-617", "Redwick Marine", "ENT-1", "Calvaro", "net 60"),
    ("CUS-618", "Stavely Rail Depots", "ENT-1", "Meridia", "net 45"),
    ("CUS-619", "Tilbrook Hotels", "ENT-3", "Meridia", "net 30"),
    ("CUS-620", "Upholland Agricultural Supplies", "ENT-2", "Meridia", "net 30"),
]
# Finance group 3: the customers the credit limit request arrival uses. They hold no case and no overdue invoice.
FINANCE_3_CUSTOMERS = [
    ("CUS-640", "Hartlegate Fabrications", "ENT-1", "Meridia", "net 30"),
    ("CUS-641", "Marrowby Heating Installers", "ENT-2", "Meridia", "net 30"),
    ("CUS-642", "Saltrigg Property Services", "ENT-3", "Meridia", "net 45"),
    ("CUS-643", "Kestle Valley Farms", "ENT-2", "Meridia", "net 30"),
    ("CUS-644", "Tamberley Leisure Centres", "ENT-3", "Meridia", "net 30"),
]
CUSTOMER_PARTS: list[list[tuple]] = [CUSTOMER_ROWS, FINANCE_3_CUSTOMERS]

COUNTRIES = [("QM", "Meridia", "the company's country"), ("QO", "Ostrenia", "a neighbouring country"),
             ("QV", "Calvaro", "a neighbouring country")]
BANKS = [("BNK-1", "Marrowgate Bank", "Meridia"), ("BNK-2", "Kesterby Bank", "Meridia"),
         ("BNK-3", "Calvaro Commerce Bank", "Calvaro"), ("BNK-4", "Ostrenia Union Bank", "Ostrenia")]


def read_terms(text: str) -> dict:
    """'2% 10, net 30' -> discount 2.0 percent within 10 calendar days, otherwise net 30 calendar days."""
    out = {"discount_percent": None, "discount_days": None, "net_days": None}
    for part in text.split(","):
        part = part.strip()
        if part.startswith("net "):
            out["net_days"] = int(part[4:])
        elif "%" in part:
            pct, days = part.split("%")
            out["discount_percent"], out["discount_days"] = float(pct), int(days)
    return out


def terms_in_words(text: str) -> str:
    t = read_terms(text)
    net = f"due {t['net_days']} calendar days after the invoice date"
    if t["discount_percent"]:
        return (f"{t['discount_percent']:g}% of the gross off when paid within {t['discount_days']} calendar days of the "
                f"invoice date, otherwise {net}")
    return net


# ------------------------------------------------------------------ the builders
def limits_of(emp: dict) -> list[str]:
    """The limits an employee holds, worked out from the grade, the position and the department."""
    out = []
    for lid, _, _, _, _, holder in APPROVAL_LIMITS:
        if holder.get("grade") and emp.get("grade") == holder["grade"]:
            out.append(lid)
        elif holder.get("position") and emp.get("position_id") == holder["position"]:
            out.append(lid)
        elif holder.get("journals") and (emp.get("position_id") in JOURNAL_LIMITS or
                                         (GRADE_RANK.get(emp.get("grade"), 0) >= 5 and emp.get("department_id") == "DEP-11")):
            out.append(lid)
    return out


def employee_records(today: date) -> list[dict]:
    first_cc = {dep: cc1[0] for dep, _, _, cc1, _, _ in DEPARTMENTS}
    out = []
    for rows in EMPLOYEE_PARTS:
        for eid, name, title, ent, dep, cc, grade, manager, started in rows:
            emp = {"id": eid, "name": name, "title": title, "position_id": f"POS-{int(eid[4:]) - 1000}", "entity_id": ent,
                   "department_id": dep, "cost_centre_id": cc or first_cc.get(dep), "grade": grade, "manager_id": manager,
                   "start_date": written_to_date(today, started)}
            emp["limits"] = limits_of(emp)
            out.append(emp)
    return out


def build_registry(today: date) -> dict:
    employees = employee_records(today)
    vendors = {}
    for rows in VENDOR_PARTS:
        for vid, name, supplies, country, domain, terms in rows:
            vendors[vid] = {"id": vid, "name": name, "supplies": supplies, "country": country, "email_domain": domain,
                            "terms": terms, **read_terms(terms), "on_the_non_po_list": supplies in NON_PO_SUPPLIES}
    customers = {}
    for rows in CUSTOMER_PARTS:
        for cid, name, buys_from, country, terms in rows:
            customers[cid] = {"id": cid, "name": name, "buys_from": buys_from, "country": country, "terms": terms,
                              **read_terms(terms)}
    departments, cost_centres = {}, {}
    for dep, name, ent, cc1, cc2, head in DEPARTMENTS:
        departments[dep] = {"id": dep, "name": name, "entity_id": ent, "cost_centres": [cc1[0], cc2[0]], "head_id": head}
        for cc, cc_name in (cc1, cc2):
            cost_centres[cc] = {"id": cc, "name": cc_name, "department_id": dep, "entity_id": ent, "manager_id": head}
    return {
        "rg_entities": {e: {"id": e, "name": n, "town": t, "what_it_does": w} for e, n, t, w in ENTITIES},
        "rg_departments": departments,
        "rg_cost_centres": cost_centres,
        "rg_grades": {g: {"id": g, "meaning": m} for g, m in GRADES},
        "rg_approval_limits": {lid: {"id": lid, "held_by": held, "approves": what, "up_to": up_to,
                                     "limits_by_kind": dict(kinds), **({"amounts_by_holder": [
                                         {"holder": "grade G5 or above in DEP-11", "up_to": 50000.0},
                                         {"holder": "the finance controller (POS-2002)", "up_to": 500000.0},
                                         {"holder": "the chief financial officer (POS-2001)", "up_to": None}]}
                                        if lid == "AL-9" else {})}
                               for lid, held, what, up_to, kinds, _ in APPROVAL_LIMITS},
        "rg_employees": {e["id"]: e for e in employees},
        "rg_positions": {e["position_id"]: {"id": e["position_id"], "title": e["title"], "employee_id": e["id"],
                                            "department_id": e["department_id"], "entity_id": e["entity_id"]}
                         for e in employees} | {
            pid: {"id": pid, "title": title, "employee_id": None, "department_id": dep, "entity_id": ent,
                  "cost_centre_id": cc, "grade": grade}
            for rows in POSITION_PARTS for pid, title, ent, dep, cc, grade in rows},
        "rg_vendors": vendors,
        "rg_customers": customers,
        "rg_countries": {c: {"code": c, "name": n, "note": note} for c, n, note in COUNTRIES},
        "rg_banks": {b: {"id": b, "name": n, "country": c} for b, n, c in BANKS},
    }


def counts(d: dict) -> dict:
    return {"employees": len(d.get("rg_employees", {})), "vendors": len(d.get("rg_vendors", {})),
            "customers": len(d.get("rg_customers", {}))}


EVENTS: dict = {}


# ------------------------------------------------------------------ helpers other systems import
def _key(any_id) -> str:
    return str(any_id or "").strip().upper()


def employee_of(d: dict, employee_id) -> dict | None:
    return d.get("rg_employees", {}).get(_key(employee_id))


def vendor_of(d: dict, vendor_id) -> dict | None:
    return d.get("rg_vendors", {}).get(_key(vendor_id))


def customer_of(d: dict, customer_id) -> dict | None:
    return d.get("rg_customers", {}).get(_key(customer_id))


def entity_of(d: dict, entity_id) -> dict | None:
    return d.get("rg_entities", {}).get(_key(entity_id))


def department_of(d: dict, department_id) -> dict | None:
    return d.get("rg_departments", {}).get(_key(department_id))


def cost_centre_of(d: dict, cost_centre_id) -> dict | None:
    return d.get("rg_cost_centres", {}).get(_key(cost_centre_id))


def position_of(d: dict, position_id) -> dict | None:
    return d.get("rg_positions", {}).get(_key(position_id))


def bank_named(d: dict, name) -> dict | None:
    return next((b for b in d.get("rg_banks", {}).values() if b.get("name") == name), None)


def name_of(d: dict, any_id) -> str | None:
    """The name of an employee, vendor, customer, entity, department or cost centre, or None when the register holds none."""
    for rec in (employee_of(d, any_id), vendor_of(d, any_id), customer_of(d, any_id), entity_of(d, any_id),
                department_of(d, any_id), cost_centre_of(d, any_id)):
        if rec:
            return rec.get("name")
    return None


def named(d: dict, any_id) -> str:
    """'Petra Ollerby (EMP-3004)', or the id alone when the register holds no name for it."""
    name = name_of(d, any_id)
    return f"{name} ({_key(any_id)})" if name else str(any_id)


def management_line(d: dict, employee_id) -> list[dict]:
    """The employee's managers upward, nearest first, to the one who reports to no one."""
    out, seen = [], set()
    emp = employee_of(d, employee_id)
    while emp and emp.get("manager_id") and emp["manager_id"] not in seen:
        seen.add(emp["manager_id"])
        emp = employee_of(d, emp["manager_id"])
        if emp:
            out.append(emp)
    return out


def limits_held(d: dict, employee_id, on: str | None = None) -> list[dict]:
    """The limits an employee holds, each as held on the date given (an employee holds nothing before the start date)."""
    emp = employee_of(d, employee_id)
    if not emp or (on and emp.get("start_date", "") > on[:10]):
        return []
    table = d.get("rg_approval_limits", {})
    return [table[lid] for lid in emp.get("limits", []) if lid in table]


def approver_limit(d: dict, employee_id, kind: str, on: str | None = None) -> dict:
    """The highest limit the employee holds for a kind of approval (purchase orders, expense claims, requisitions, offers,
    payments, manual journals) on a date. up_to is the amount in USD; no_upper_limit is True where the limit has none.
    An amount equal to the limit is within it."""
    emp = employee_of(d, employee_id)
    cands = []
    for lim in limits_held(d, employee_id, on):
        by_kind = lim.get("limits_by_kind", {})
        if kind not in by_kind:
            continue
        amount = by_kind[kind]
        if lim["id"] == "AL-9" and emp:
            amount = JOURNAL_LIMITS.get(emp.get("position_id"), 50000.0)
        cands.append({"limit_id": lim["id"], "up_to": amount, "no_upper_limit": amount is None})
    open_ended = [c for c in cands if c["no_upper_limit"]]
    best = open_ended[0] if open_ended else (max(cands, key=lambda c: c["up_to"]) if cands else None)
    who = named(d, employee_id)
    if best is None:
        return {"employee_id": _key(employee_id), "kind": kind, "limit_id": None, "up_to": 0.0, "no_upper_limit": False,
                "sentence": f"{who} holds no limit for {kind}" + (f" on {_written(on)}." if on else ".")}
    amount = "no upper limit" if best["no_upper_limit"] else f"USD {best['up_to']:,.2f}"
    return {"employee_id": _key(employee_id), "kind": kind, **best,
            "sentence": f"{who} holds {best['limit_id']} for {kind}, {amount}" + (f", on {_written(on)}." if on else ".")}


def covers(limit: dict, amount: float) -> bool:
    """Whether a limit from approver_limit covers an amount. An amount equal to the limit is within it."""
    return bool(limit.get("limit_id")) and (limit.get("no_upper_limit") or round(amount, 2) <= round(limit.get("up_to") or 0.0, 2))


def _written(iso: str | None) -> str:
    if not iso:
        return ""
    day = date.fromisoformat(iso[:10])
    return f"{day.day} {list(MONTH_NO)[day.month - 1]} {day.year}"


# ------------------------------------------------------------------ procurement group 1
# Procurement group 1: EMP-3300 to EMP-3302 and VEN-560 to VEN-571.
# EMP-3303 to EMP-3324 stay free for group 1; groups 2 and 3 take theirs from EMP-3325 and VEN-572.
PROCUREMENT_1_ROWS = [
    ("EMP-3300", "Imelda Garrow", "category manager, direct materials", "ENT-1", "DEP-14", "CC-107", "G5", "EMP-3020",
     "14 Apr 2019"),
    ("EMP-3301", "Fenella Wyke", "category manager, indirect goods and services", "ENT-1", "DEP-14", "CC-107", "G5",
     "EMP-3020", "2 Sep 2021"),
    ("EMP-3302", "Tobias Rennard", "buyer", "ENT-1", "DEP-14", "CC-107", "G3", "EMP-3301", "6 Jan 2025"),
]
PROCUREMENT_1_VENDORS = [
    ("VEN-560", "Kirkstone Steel Stockholders", "steel bar and sheet", "Meridia", "kirkstone-steel.example", "net 30"),
    ("VEN-561", "Lowmoor Metals", "steel bar and sheet", "Meridia", "lowmoor-metals.example", "net 30"),
    ("VEN-562", "Brindle Materials Handling", "forklift hire", "Meridia", "brindle-handling.example", "net 30"),
    ("VEN-563", "Coldharbour Lift Trucks", "forklift hire", "Meridia", "coldharbour-lift.example", "net 30"),
    ("VEN-564", "Ashby Corrugated", "cartons", "Meridia", "ashby-corrugated.example", "net 30"),
    ("VEN-565", "Penhallow Box Company", "cartons", "Meridia", "penhallow-box.example", "net 30"),
    ("VEN-566", "Treleven Packaging", "cartons", "Meridia", "treleven-packaging.example", "net 30"),
    ("VEN-567", "Garrick Workwear", "protective clothing", "Meridia", "garrick-workwear.example", "net 30"),
    ("VEN-568", "Hollins Safety Supply", "protective clothing", "Meridia", "hollins-safety.example", "net 30"),
    ("VEN-569", "Dunstall Forge", "forged brackets and blanks", "Calvaro", "dunstall-forge.example", "net 45"),
    ("VEN-570", "Marbury Drop Forgings", "forged brackets and blanks", "Meridia", "marbury-forgings.example", "net 45"),
    ("VEN-571", "Pellow Valve Company", "valves", "Meridia", "pellow-valve.example", "net 30"),
]
EMPLOYEE_PARTS.append(PROCUREMENT_1_ROWS)
VENDOR_PARTS.append(PROCUREMENT_1_VENDORS)

# ------------------------------------------------------------------ procurement group 2
# Procurement group 2: EMP-3325 to EMP-3328, the supplier desk. No vendor is added.
PROCUREMENT_2_ROWS = [
    ("EMP-3325", "Tamsyn Arbery", "supplier onboarding officer", "ENT-1", "DEP-14", "CC-107", "G3", "EMP-3020", "12 May 2022"),
    ("EMP-3326", "Oswin Pellingham", "supplier quality engineer", "ENT-1", "DEP-14", "CC-108", "G3", "EMP-3020", "3 Oct 2021"),
    ("EMP-3327", "Linnet Graveney", "supplier risk analyst", "ENT-1", "DEP-14", "CC-108", "G4", "EMP-3020", "17 Feb 2020"),
    ("EMP-3328", "Ambrose Kettlewell", "catalogue and price analyst", "ENT-1", "DEP-14", "CC-107", "G3", "EMP-3020",
     "8 Aug 2023"),
]
EMPLOYEE_PARTS.append(PROCUREMENT_2_ROWS)

# ------------------------------------------------------------------ sales group 1
# Sales group 1 (sales/spec/01-leads-and-accounts.md): EMP-3350 to EMP-3358, the sales team the sales pack's cases name.
SALES_ROWS = [
    ("EMP-3350", "Wilhelmina Corrow", "sales operations manager", "ENT-2", "DEP-20", "CC-119", "G5", "EMP-3039", "6 Mar 2019"),
    ("EMP-3351", "Dorian Halsey", "account executive", "ENT-2", "DEP-20", "CC-119", "G4", "EMP-3039", "14 Jun 2021"),
    ("EMP-3352", "Perpetua Venn", "account executive", "ENT-2", "DEP-20", "CC-120", "G4", "EMP-3039", "2 Oct 2020"),
    ("EMP-3353", "Rollo Fenwick", "account executive", "ENT-2", "DEP-20", "CC-119", "G4", "EMP-3039", "9 Jan 2023"),
    ("EMP-3354", "Anouk Treharne", "sales development lead", "ENT-2", "DEP-20", "CC-119", "G4", "EMP-3350", "17 Apr 2022"),
    ("EMP-3355", "Barnaby Coote", "partner manager", "ENT-2", "DEP-20", "CC-120", "G5", "EMP-3039", "5 Sep 2018"),
    ("EMP-3356", "Cressida Holm", "deal desk manager", "ENT-2", "DEP-20", "CC-120", "G5", "EMP-3039", "21 Nov 2017"),
    ("EMP-3357", "Lorcan Pryce", "renewals manager", "ENT-3", "DEP-24", "CC-128", "G5", "EMP-3054", "11 Feb 2020"),
    ("EMP-3358", "Ysolde Marr", "sales development representative", "ENT-2", "DEP-20", "CC-119", "G2", "EMP-3354", "3 Mar 2025"),
]
EMPLOYEE_PARTS.append(SALES_ROWS)

# ------------------------------------------------------------------ customer service group 1
# Customer service group 1 (customer-service/spec/01-contacts.md): EMP-3380 to EMP-3391, the customer service team in
# DEP-21 of Tarnwell Distribution that the customer service pack's cases name.
CUSTOMER_SERVICE_ROWS = [
    ("EMP-3380", "Wendeline Asquith", "team leader, orders and deliveries", "ENT-2", "DEP-21", "CC-122", "G3", "EMP-3043", "4 Mar 2019"),
    ("EMP-3381", "Corwen Lattimer", "team leader, installation and maintenance", "ENT-2", "DEP-21", "CC-121", "G3", "EMP-3043", "11 Sep 2020"),
    ("EMP-3382", "Philomena Garrard", "complaints handler", "ENT-2", "DEP-21", "CC-121", "G3", "EMP-3043", "2 May 2018"),
    ("EMP-3383", "Ruairi Stannard", "refunds and credits officer", "ENT-2", "DEP-21", "CC-121", "G3", "EMP-3043", "19 Jan 2021"),
    ("EMP-3384", "Bryony Lisle", "customer service adviser, orders and deliveries", "ENT-2", "DEP-21", "CC-122", "G1", "EMP-3380", "7 Jun 2022"),
    ("EMP-3385", "Cosmo Allerdyce", "customer service adviser, orders and deliveries", "ENT-2", "DEP-21", "CC-122", "G1", "EMP-3380", "15 Feb 2024"),
    ("EMP-3386", "Henrietta Vosper", "customer service adviser, installation and maintenance", "ENT-2", "DEP-21", "CC-121", "G2", "EMP-3381", "23 Aug 2019"),
    ("EMP-3387", "Lucius Marchetti", "customer service adviser, installation and maintenance", "ENT-2", "DEP-21", "CC-121", "G1", "EMP-3381", "16 Jan 2025"),
    ("EMP-3388", "Agathe Rowntree", "customer service adviser, accounts and invoices", "ENT-2", "DEP-21", "CC-121", "G2", "EMP-3043", "30 Oct 2017"),
    ("EMP-3389", "Isadora Quint", "knowledge base owner", "ENT-2", "DEP-21", "CC-121", "G3", "EMP-3043", "12 Apr 2021"),
    ("EMP-3390", "Ptolemy Garnett", "quality and training lead", "ENT-2", "DEP-21", "CC-121", "G3", "EMP-3043", "5 Jul 2018"),
    ("EMP-3391", "Marigold Fenn", "customer service adviser, returns and refunds", "ENT-2", "DEP-21", "CC-121", "G1", "EMP-3383", "14 Mar 2023"),
]
EMPLOYEE_PARTS.append(CUSTOMER_SERVICE_ROWS)

# ------------------------------------------------------------------ legal group 1
# Legal group 1 (legal/spec/01-contracts.md): the in-house legal team EMP-3440 to EMP-3446 and the law firms VEN-590 to
# VEN-593 the legal pack's cases name.
LEGAL_ROWS = [
    ("EMP-3440", "Ottilie Brackenbury", "general counsel", "ENT-1", "DEP-25", "CC-129", "G7", "EMP-3060", "2 May 2017"),
    ("EMP-3441", "Casimir Leathley", "senior legal counsel, commercial", "ENT-1", "DEP-25", "CC-129", "G6", "EMP-3440",
     "11 Sep 2019"),
    ("EMP-3442", "Henrietta Quarrendon", "legal counsel, disputes", "ENT-1", "DEP-25", "CC-129", "G5", "EMP-3440",
     "4 Jan 2021"),
    ("EMP-3443", "Ptolemy Ashcombe", "legal counsel, privacy", "ENT-1", "DEP-25", "CC-129", "G5", "EMP-3440", "7 Jun 2022"),
    ("EMP-3444", "Wilfreda Hambling", "legal operations manager", "ENT-1", "DEP-25", "CC-129", "G5", "EMP-3440",
     "15 Mar 2020"),
    ("EMP-3445", "Jessamy Kerrow", "paralegal", "ENT-1", "DEP-25", "CC-129", "G3", "EMP-3444", "9 Oct 2023"),
    ("EMP-3446", "Leopold Strickney", "legal counsel, intellectual property and corporate", "ENT-1", "DEP-25", "CC-129",
     "G5", "EMP-3440", "1 Feb 2021"),
]
LEGAL_VENDORS = [
    ("VEN-590", "Harcastle Pryde", "legal services", "Meridia", "harcastle-pryde.example", "net 30"),
    ("VEN-591", "Ellingham Rooke", "legal services", "Meridia", "ellingham-rooke.example", "net 30"),
    ("VEN-592", "Pennistone Vale", "legal services", "Meridia", "pennistone-vale.example", "net 30"),
    ("VEN-593", "Brindle and Coombe", "patent and trade mark attorneys", "Meridia", "brindle-coombe.example", "net 30"),
]
EMPLOYEE_PARTS.append(LEGAL_ROWS)
VENDOR_PARTS.append(LEGAL_VENDORS)

# ------------------------------------------------------------------ marketing
# The marketing team EMP-3470 to EMP-3472 the marketing system's records name, in DEP-20 of Tarnwell Distribution.
MARKETING_ROWS = [
    ("EMP-3470", "Clemency Harbridge", "marketing manager", "ENT-2", "DEP-20", "CC-119", "G5", "EMP-3039", "8 May 2019"),
    ("EMP-3471", "Lysander Moult", "content and communications executive", "ENT-2", "DEP-20", "CC-119", "G3", "EMP-3470",
     "14 Feb 2022"),
    ("EMP-3472", "Marisa Thornalley", "market research analyst", "ENT-2", "DEP-20", "CC-119", "G3", "EMP-3470", "2 Sep 2023"),
]
EMPLOYEE_PARTS.append(MARKETING_ROWS)

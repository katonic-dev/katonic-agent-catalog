## Customer (system: customer)

The customer system holds the people: customers, their accounts, their lines and the contacts each has had with the operator. It has three parts. The first, on this page down to "Things to know", gives the people. The second gives the contact history with transcripts and cases. The third gives the measures behind a subscriber leaving.

No agent of the fraud and security group holds an operation of this first part. Every read of the fraud system returns the account, the customer and the lines it concerns, and its longer lists give them in the fields an agent uses. The whole records are read here, so a person can look one up.

### What it holds

| Record | Ids | What it carries |
|---|---|---|
| Customer | `CUS-10xx`, `CUS-11xx` | the name, whether a person or a business, the date of birth and the identity document the operator holds for a person, whether the customer may be contacted for marketing |
| Account | `ACC-11xx`, `ACC-12xx` | the customer, the service address, the billing address, the contact number, the people recorded as authorised, the notes (each with its author's role and its date), the changes made on the account (each with what changed, the channel and the date), and a business's own block of numbers where it has one |
| Line | `LIN-12xx` to `LIN-14xx` | the phone number, the kind, the plan, the status, the date it was opened, the record of how it was opened (the identity document number and the service address given then), and the SIM with the date and time it last changed |

Who is in it, by the area that gave them:

| Area | Customers | Accounts | Lines |
|---|---|---|---|
| The operator's own two plain customers | CUS-1190, CUS-1191 | ACC-1190, ACC-1191 | LIN-1290, LIN-1291 |
| Fraud patterns | CUS-1101 to CUS-1108 | ACC-1101 to ACC-1108 | LIN-1301 to LIN-1315, without LIN-1310 |
| SIM swap requests | CUS-1031 to CUS-1038 | ACC-1131 to ACC-1138 | LIN-1231 to LIN-1238 |
| Scam reports | CUS-1109 and the customers who reported, from CUS-1140 | ACC-1109 and from ACC-1201 | LIN-1310 and from LIN-1401 |
| Complaints | CUS-1021 to CUS-1027 | ACC-1321 to ACC-1327 | LIN-1221 to LIN-1227 |
| Transcripts and cases | CUS-1121 to CUS-1126 | ACC-1331 to ACC-1336 | LIN-1331 to LIN-1337 |
| Signs of leaving | CUS-1111 to CUS-1119 | ACC-1311 to ACC-1319 | LIN-1321 to LIN-1329 |
| Bills and disputes | CUS-1040 to CUS-1052 | from ACC-1140 | from LIN-1240 |

Phone numbers start `+999 555`, a country code no real country uses. A SIM's id has the operator's own form, `LKS-SIM-...`. An identity document number has the form `MID-...`.

### The reads

- `get_account` gives one account with its customer and every line whole, in one call.
- `get_customer` gives one customer with every account and line.
- `get_line` gives one line with its account and its customer.
- `search_customers` matches any one word of a name, or a whole phone number with or without spaces. With nothing sent it lists every customer.

### A record the system does not hold

`get_account` for ACC-1139, `get_customer` for CUS-1999 and `get_line` for LIN-1999 each answer 404 with the id written out. A search that finds nothing answers 200 with an empty list and a sentence that says what was looked for.

### Things to know

- A note on an account is text as a member of staff wrote it. The system does not read it.
- The record of how a line was opened may differ from what the account holds. Both are returned, each under its own name, and neither is corrected.
- Every operation of this part reads. Nothing here changes a customer, an account or a line.
- A contact is given to the customer system by the area whose case it belongs to, like a person. The contact history is read through the second part.
- An account's tenure in months is worked out from the date it was opened: a month counts once its day of the month is reached.

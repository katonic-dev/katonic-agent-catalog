# The Salesforce door of the sales system

This door gives the company's sales records the tool list of Salesforce's own hosted MCP servers for records. An
agent built for that product can be pointed at it and tested on the simulated company.

It plays the product for a simulated company. It is not the product, and it is not affiliated with or endorsed by
its vendor. It calls nothing outside this service. The "org" is the company's own sales records, shown in the
product's shape: the same accounts, contacts, leads, deals, quotes and people that the plain door of the sales
system reads (`sales/mcp`).

The nine rules every named door keeps to are in `../README.md`. The recorded tool list is `../specs/salesforce.json`,
read from the vendor's public pages on 27 December 2026.

## Addresses

The vendor serves four servers for records. The door serves the same four, under the vendor's own paths:

| Server | Address here | Tools |
|---|---|---|
| SObject All | `sales/salesforce/platform/mcp/v1/platform/sobject-all` (also `sales/salesforce/mcp`) | all eleven |
| SObject Reads | `sales/salesforce/platform/mcp/v1/platform/sobject-reads` | `getObjectSchema`, `soqlQuery`, `find`, `getUserInfo`, `listRecentSobjectRecords`, `getRelatedRecords` |
| SObject Mutations | `sales/salesforce/platform/mcp/v1/platform/sobject-mutations` | `getObjectSchema`, `soqlQuery`, `find`, `createSobjectRecord`, `updateSobjectRecord`, `updateRelatedRecord` |
| SObject Deletes | `sales/salesforce/platform/mcp/v1/platform/sobject-deletes` | `getObjectSchema`, `soqlQuery`, `find`, `deleteSobjectRecord`, `deleteRelatedRecord` |

Each address takes streamable HTTP; add `/sse` for SSE. `?effects=read` on any of them lists and runs only the
tools that read. `GET sales/salesforce` says what the door is. The key is the company's own key. The product signs
people in with OAuth; the door does not play that part.

## Before the first call

- **Who the door acts as.** The product acts as the signed-in user. Here the address names the user:
  `?user=EMP-3351`. Without it the door acts as `EMP-3351`, Dorian Halsey, an account executive. Any employee of
  the company can be named. Anyone else is refused on every tool with `INVALID_SESSION_ID`.
- **Ids.** An id has 15 or 18 characters. The company's own key (`ACC-1204`) is not an id. Every object has the
  field `External_Id__c` with the company's key: `WHERE External_Id__c = 'ACC-1204'` finds the record.
- **Read `getObjectSchema` before a query.** The company holds no email or phone of a contact, no email of an
  employee and no phone of an account. Those fields are not there, and a query that names them is refused with
  `INVALID_FIELD`. So a usual first query for the product (`SELECT Id, Name, Email FROM Contact`) is refused here.
- **The company's own words.** Stage names, statuses and lead sources are the company's: `qualify`, `propose`,
  `negotiate`, `on hold`, `closed won`, `closed lost`. A stage name of another org finds nothing and is not an
  error. Text is compared without regard to case.
- **Today is the company's date**, not the clock of the machine. The company has a date and no clock.
- **An argument a tool does not have is refused**, never ignored. `soqlQuery` takes `query`, `find` takes `search`,
  `getObjectSchema` takes `object-name`, and the other tools take `sobject-name`.

## The objects

| Object | Key prefix | The company's record set | Access |
|---|---|---|---|
| User | 005 | `rg_employees` | read only |
| Account | 001 | `sl_accounts` | read and write |
| Contact | 003 | `sl_contacts` | read and write |
| Lead | 00Q | `sl_leads` | read and write |
| Opportunity | 006 | `sl_opportunities` | read and write |
| OpportunityLineItem | 00k | the lines of an opportunity | read and write |
| OpportunityContactRole | 00K | the primary contact of an opportunity | read only: write `Opportunity.ContactId` |
| OpportunityHistory | 008 | the stage history of an opportunity | read only |
| Product2 | 01t | `sl_products` | read only |
| Pricebook2 | 01s | none: one fixed price book | read only |
| PricebookEntry | 01u | `sl_price_book` | read only |
| Quote | 0Q0 | `sl_quotes` | read and write |
| QuoteLineItem | 0QL | the lines of a quote | read and write |
| Task | 00T | `sl_activities`: calls and emails | read and write |
| Event | 00U | `sl_activities`: meetings and site visits; and `sl_calendar_meetings` | read and write; a calendar meeting takes only `WhatId` and `ActivityDate` |
| Note | 002 | `sl_meeting_notes` | read and write |
| Case | 500 | `sl_support_cases` | read and write |
| Order | 801 | `sl_booked_orders` | read and write |
| Territory__c, Partner__c, Deal_Registration__c, Subscription__c, Order_Form__c, Deal_Approval__c, Customer_Reference__c, Reference_Request__c, Request_Document__c | a01 to a09 | `sl_territories`, `sl_partners`, `sl_deal_registrations`, `sl_subscriptions`, `sl_order_forms`, `sl_deal_approvals`, `sl_references`, `sl_reference_requests`, `sl_request_documents` | read only |

Seven record sets of the sales system are not shown as objects: quotas, forecast calls, commission plans,
commission statements, and the company's written sales rules, policy and proposal rules (`sl_quotas`,
`sl_forecast_calls`, `sl_commission_plans`, `sl_commission_statements`, `sl_rules`, `sl_policy`,
`sl_proposal_rules`). The plain door of the sales system reads them.

**An id** is the key prefix and twelve digits made from the company's key, so it can be turned back into the
record without a table: `ACC-1201` is `001000000001201`, and `001000000001201AAA` in its 18-character form. A line
keeps both numbers of its key: the second takes the last three digits.

### Fields that are worked out

- `External_Id__c` is the company's key. For a line it is the parent's key, a hyphen and the number of the line.
- `Account.Type` is customer when the account has a customer key, else prospect.
- `Opportunity.IsClosed`, `IsWon` and `State__c` follow the stage. `CreatedDate` is the date of the first stage.
  `LastStageChangeDate` is the date the present stage began, where the stage history reaches that stage. Where the
  history stops short (23 of the 56 deals of the starting data) it is null, because the company does not hold it.
- `Order.EffectiveDate` is the date an order starts, when one was written through this door; otherwise it is the
  day the order was booked. `Order.CreatedDate` is always the day it was booked, and cannot be written.
- `LastModifiedDate` is the latest date the record carries. It is left out where the company has no such date.
  A change through this door moves it only when the company's record holds a date for that change: the company
  records no other change. So `WHERE LastModifiedDate = TODAY` does not find every record changed today.
- `TotalPrice` of a line is quantity times price. `Quote.Subtotal`, `Discount` and `TotalPrice` come from the
  company's own figures. There is no `GrandTotal`, because the company holds no tax.
- `PricebookEntry.IsActive`: in force on the company's date. `Product2.IsActive`: not discontinued by that date.
  `User.IsActive`: the start date has come.
- `Task.Status` and `IsClosed` follow the date: ahead is Not Started, else Completed.
- `Task.Subject` and `Event.Subject` are the kind of the activity. `Note.Title` is worked out. `Quote.Name` is
  worked out. These are read only, because the company has no place for free text there. A call that writes one is
  refused, not dropped.
- For a task or an event, `AccountId` is the account, or the account of the opportunity. `WhatId` is the
  opportunity if there is one, else the account. `Account.Tasks` and `Account.Events` list only what points at the
  account itself: filter by `AccountId` for everything.
- A nested value that has no child object is shown as JSON text in a custom field.
- Null means that nothing is held. An opportunity amount of 0 shows as null on a deal without lines, and as 0.0
  on a deal that has lines: a line at no charge makes a true total of nothing. A lead with 0 employees shows null.

### Names, and values that go together

- The company holds one name of a person. The last word is `LastName` and the rest `FirstName`, and writing
  joins them with a space. A last name of several words written through this door (van Dyke) stays whole: the door
  keeps it beside the name. If the company's own system renames the person later, a kept last name that no longer
  fits is ignored, and the next write through this door takes it away.
- Money is held in whole cents. A value with a third decimal is refused with `INVALID_TYPE_ON_FIELD_IN_RECORD`,
  and the message gives the value to send. Nothing is rounded for the caller.
- `Event.Kind__c` ends in `, planned` while the date of the event is still ahead. A kind written with that word on
  an event that is not dated ahead is refused with `FIELD_INTEGRITY_EXCEPTION`.
- `Account.Website`, the `OwnerId` of a Task, an Event, a Note and an Order, and `Event.Kind__c` may be left out
  of a new record, but cannot be given as null or emptied.
- `Website` is held as the bare web domain: the scheme, `www.` and the path are taken off when it is written.
- `NextStep` goes with `Next_Step_Date__c`, `Consent_Given__c` with its date and place, `Competitor__c` with
  `Close_Reason__c`. Half of a pair is refused.
- The company's times name no zone and are shown as UTC. A date shown as a time is midnight.

## The tools that read

- **`getObjectSchema`.** Without an argument: `{"objects": [...]}`, one short entry per object with its key prefix,
  what can be done with it, and the names of its parent and child relationships. With `object-name`: the describe
  layout (`fields`, `childRelationships`, and `guidance` in our words). Case does not matter in the name. An empty
  name is read as left out. An unknown object is refused with `NOT_FOUND` and the names that are close in spelling.
- **`soqlQuery`**: `{"totalSize", "done", "records"}`. Every record starts with `attributes` (the type and a url of
  API version v67.0). A parent path is a nested record or null. A child subquery is a result of its own, or null
  when there are no children. `COUNT()` gives `totalSize` and no records.
- **`find`**: `{"searchRecords": [...]}`. Each record has `attributes` and the fields asked for, or `Id` when none
  are named. A search that finds nothing gives an empty list.
- **`getUserInfo`**: one object on the employee the door acts as. From the company's records: `user_id`, `name`,
  `title`, `department`, `role`, `manager`, `organization_name`, `is_active`, `external_id` and `record` (the whole
  User record). Set by the door, because the company holds none: `username` is the employee key, `profile` is
  "Standard User", `timezone` is "UTC", `locale` is "en_US", `organization_id` is one fixed id, and `local_time` is
  the start of the company's date. `email` is left out: the company's record of an employee holds none.
- **`listRecentSobjectRecords`**: a query result with every field, at most 200 records. The company keeps no log
  of what a person looked at. So "recent" means the records the user owns or wrote on, newest first by the latest
  date the record carries that is not after the company's date.
  - Owning is `OwnerId` or `CreatedById`. Writing on a record is, for example, qualifying a lead, recording why a
    deal closed or closing a case. Being named as the approver of a quote does not count.
  - A record without an owner of its own (a contact, a case, a line, a deal registration) belongs to whoever owns
    the record it hangs on.
  - Products, price books and prices are nobody's: the answer is empty. For User: the user and the people who
    report to them.
  - A record you made or changed through this door and do not own is not in your list: the company's records
    hold no name of who made a lead or a case.
- **`getRelatedRecords`**: a query result with every field of the records reached. A step is the name of a child
  relationship (`Contacts` on an Account) or of a parent relationship (`Account` on a Contact). A path has one to
  five steps with `/` or `.` between them. Every step but the last must reach exactly one record. An empty
  reference as the last step gives an empty result.

## SOQL understood here

- `SELECT` with fields, parent paths of up to five relationships, child subqueries, `FIELDS(ALL)`,
  `FIELDS(STANDARD)`, `FIELDS(CUSTOM)` (ALL and CUSTOM need a `LIMIT` of at most 200), `COUNT()`, `COUNT(f)`,
  `COUNT_DISTINCT(f)`, `SUM`, `AVG`, `MIN`, `MAX`, with or without an alias.
- `FROM` one object, with or without an alias.
- Child subqueries inside child subqueries, five levels in all with the main query as the first. Each level has
  its own `WHERE`, `ORDER BY` and `LIMIT`.
- `WHERE` with `=`, `!=`, `<>`, `<`, `<=`, `>`, `>=`, `LIKE`, `IN`, `NOT IN`, `INCLUDES`, `EXCLUDES`, `AND`, `OR`,
  `NOT` and brackets. Values are text in single quotes, numbers, `true`, `false`, `null`, dates, datetimes and date
  literals. `IN` and `NOT IN` take a list or a subquery.
- `CALENDAR_YEAR`, `CALENDAR_QUARTER`, `CALENDAR_MONTH`, `DAY_IN_MONTH` and `DAY_ONLY`.
- `GROUP BY`, `HAVING`, `ORDER BY` with `ASC`, `DESC`, `NULLS FIRST` and `NULLS LAST`, `LIMIT`, `OFFSET`.

| Code | When a query is refused |
|---|---|
| `MALFORMED_QUERY` | The text cannot be read, or a part stands where it may not. Also the parts that are not played, each named in the message: `TYPEOF`, `WITH`, `USING SCOPE`, `FOR VIEW`, `FOR REFERENCE`, `FOR UPDATE`, `UPDATE TRACKING`, `ALL ROWS`, `GROUP BY ROLLUP`, `GROUP BY CUBE`, `GROUPING`, `toLabel`, `FORMAT`, `convertCurrency`, `convertTimezone`, `DISTANCE`, `GEOLOCATION`, the other date functions, `OFFSET` in a subquery |
| `INVALID_FIELD` | A field or a parent relationship the object does not have, a field selected twice, a field that cannot be filtered, a value or an operator that does not fit the field's type |
| `INVALID_TYPE` | An object or a child relationship the org does not have |
| `INVALID_QUERY_FILTER_OPERATOR` | Text that is not an id, compared with an id or a reference |
| `NUMBER_OUTSIDE_VALID_RANGE` | `OFFSET` above 2,000 |
| `QUERY_TOO_COMPLICATED` | The query would cost too much work. The cost is counted, not timed, so the same query on the same records always gets the same answer |

A message about an unknown name offers the names that are close in spelling. When none is close it says so and
points to `getObjectSchema`.

Limits: 100,000 characters, brackets 50 deep, 30 characters in a number, 32 fields in `ORDER BY`, 55 parent
relationships, 20 child subqueries.

## SOSL understood here

`FIND {...}` with words, phrases in double quotes, `AND`, `OR`, `AND NOT`, brackets, `*` and `?`; `IN ALL`, `NAME`,
`EMAIL` or `PHONE FIELDS`; `RETURNING` with one or more objects, each with a list of fields and with `WHERE`,
`ORDER BY` and `LIMIT` inside the brackets; a closing `LIMIT`. At most 2,000 records. Without `RETURNING` every
searchable object is searched and gives its `Id`.

Refused with `MALFORMED_SEARCH`: everything that cannot be read, `IN SIDEBAR FIELDS`, `WITH`, `UPDATE`, `OFFSET`
or `USING` in RETURNING, a function or a parent path among the fields, an object named twice, fewer than two
letters or digits, a wildcard at the start of a word or in a phrase, a search that would cost too much. An unknown
object or one that is not searched gives `INVALID_TYPE`, an unknown field `INVALID_FIELD`.

## Changing records

A change through this door is a real change of the company's records. `GET /admin/changes` shows it and
`POST /admin/reset/sales` puts everything back, the counters included. A change is applied unless:

1. the call is malformed (the product's own refusals: an unknown field, a wrong type, a read-only field, a missing
   required field, an id of another object);
2. the company's own code could not read the record afterwards; or
3. the change brings in a break of a written rule of the company that is a plain condition on the record.

A refusal changes nothing and uses no number. The company's own checks are asked before and after the change. A
rule stands against a change only when its row is "not met" after the change, and either was not so before or
rests on a value the call wrote. A break that was there before does not stand against a change of another field.

### What can be created, changed and deleted

| Object | Create | Change | Delete |
|---|---|---|---|
| Account | yes. `Name` is needed | yes. `Name` and `Website` cannot be emptied | only when nothing in sales or marketing points at it |
| Contact | yes. `LastName`, `AccountId` | yes | not the primary contact of a deal, the signer of an order form, or the only decision maker a deal at negotiate needs |
| Lead | yes. `LastName`, `Company`, `LeadSource`, `Source_Reference__c` | yes | yes |
| Opportunity | yes, at qualify. `Name`, `AccountId`, `StageName`, `CloseDate`, `ContactId`, `LeadSource` | yes | only when nothing points at it. Its lines go with it |
| OpportunityLineItem | yes. `OpportunityId`, `Product2Id`, `Quantity`, `UnitPrice` | `Quantity`, `UnitPrice` | not the last line of a deal at propose, at negotiate or closed won |
| Quote | yes. `OpportunityId`, `ExpirationDate` | yes, not `OpportunityId` | not when an order form or an approval names it, nor the only sent quote a deal needs |
| QuoteLineItem | yes. `QuoteId`, `Product2Id`, `Quantity`, `UnitPrice` | `Quantity`, `UnitPrice`, `ListPrice`, `Note__c` | not the last line with a price |
| Task, Event | yes. `WhatId`, and `TaskSubtype` for a Task | yes | yes |
| Event of the calendar | no | `WhatId` and `ActivityDate` only | no |
| Note | yes. `ParentId`, `Body` | `Body`, `OwnerId` | yes |
| Case | yes. `AccountId`, `Subject` | yes | yes |
| Order | yes. `AccountId`, `Description` | yes | yes |
| User, Product2, Pricebook2, PricebookEntry, OpportunityHistory, OpportunityContactRole, every custom object | no | no | no |

The user the door acts as is written as the owner of a new account or deal, as the one who prepared a quote,
recorded an activity, wrote a note, booked an order, closed a case, qualified a lead, and changed an owner or a
close date. A field given as null goes back to what a new record starts with.

### The company's rules the door applies

The error code is `FIELD_CUSTOM_VALIDATION_EXCEPTION` unless another is named. A rule that stands against a delete
gives `DELETE_FAILED`. The message starts with the rule's id.

| Rule | Object | When | What is refused |
|---|---|---|---|
| SLP-3 | Lead | create; `LeadSource` or `Source_Reference__c` written | a lead without its channel or its reference |
| QL-2, QL-3, QL-4, QL-5, QL-6, QL-9 | Lead | `Status` becomes sales-ready; a field of these rules written on a sales-ready lead | a country not served; fewer than 20 employees; an industry not served; no consent; a contact not on the company's own web domain; under 80 points |
| QL-5 | Lead | consent removed | taking the consent from a lead that is sales-ready or with owner |
| RT-8, SLP-6 | Lead | `OwnerId` or `Status` written; create | an owner for a lead that was never sales-ready; with owner without an owner; new or sales-ready with an owner |
| RT-1, RT-2, RT-3, QL-8 | Lead | the owner changes | an owner the routing does not name. An owner named by any way the records can be read is accepted. Where the rules name no one, nothing is refused |
| RT-4 | Lead | the owner changes | an owner who already holds 25 open leads |
| DU-2 | Account | create; `Website`, `Registration_Number__c` or `ParentId` written | an account the company's own duplicate check then calls a duplicate of another: the same web domain or registration number, unless their registration numbers differ (DU-7) or one is the parent of the other (DU-9). Taking away the number or the parent that kept two accounts apart is refused too. A duplicate of the starting data takes a change of another field. Code `DUPLICATES_DETECTED` |
| RC-1 | Opportunity, OpportunityLineItem, Quote, Contact | create; `StageName` written; any change or delete that takes away what the stage needs | a deal without the fields of its stage |
| RC-2 | Opportunity | create; `CloseDate` written on an open deal | a close date in the past |
| RC-3 | Opportunity | `Amount` written while there are lines | an amount other than the total of the lines |
| RC-4 | Opportunity | create; `StageName` written | a stage out of order (see the stages below) |
| RC-5 | Opportunity | `StageName` becomes negotiate; `NextStep` or `Next_Step_Date__c` written there | no next step, or one dated in the past |
| RC-6 | Opportunity | create; `OwnerId` written | an owner outside sales and service planning, or none |
| FO-3 | Opportunity | `ForecastCategoryName` or `StageName` written | commit at any stage but negotiate |
| SLP-25 | Opportunity | `ForecastCategoryName` written | closed on an open deal |
| WL-2, WL-4 | Opportunity | the deal closes; `Close_Reason__c` emptied | a closed deal without one of the six reasons |
| QC-1, QC-2 | Quote, QuoteLineItem | a line created or changed; a new quote | a list price other than the price book's on the quote's date; a product no longer sold |
| QC-6 | Quote | create; `ExpirationDate` written | more than 30 days |
| QC-7 | Quote | create; `Payment_Terms__c` written | terms longer than the customer's (net 30 for a prospect), or not written as net and a number |
| QC-4, QC-8, DQ-3 | Quote | `Approver__c` written with a value | an approver the matrix does not name for the discount. The one who prepared the quote is no approver unless the matrix names that person. Where a quote counts in more than one way (its record and the document sent differ, or a line is at no charge) each way stands, and the approver of any of them is taken |
| DA-6 | QuoteLineItem | a line created, changed or deleted | any change of the lines of a quote with a recorded approval |
| SLP-16 | Quote | `Status` becomes accepted | no order form names the quote |
| OFC-1, OFC-3, OFC-4, OFC-5, OFC-6 | Quote, QuoteLineItem, Contact | a change of a quote an order form names, or of the contact who signed one | a change that puts the order form out of order |
| SLP-14, OFC-1 to OFC-7 | Order | create; `AccountId` changed | an account with no order form that is in order |

### Rules the door looks at and never refuses by

- A control point: a named person looks first, it is not a ban. QL-7, SLP-7, RT-6, DU-6, TC-4, RC-7, WL-5, DQ-4,
  DA-5, SLP-15, SD-5, AN-6, and the second half of OFC-7.
- The rules name who decides, and the record cannot show it. RT-5, SLP-2, SLP-17, SLP-30, SLP-23, and DU-4 and
  DU-5 (they speak of merges).
- A further approver is asked, the figure is not banned. QC-5 with DA-3 (margin) and DA-4 (terms).
- No fixed condition the company measures. SLP-9, SLP-18.
- The other rules of the company bind no direct change of a record: scope and silence on leads, duplicates that
  are only possible, partner registrations, forecasts and quotas, stalled lists, subscriptions, account plans,
  commission statements, win and loss reviews, territory coverage, references, proposal decks, and policy sections
  that state facts.

The door still writes what lets the company's own checks see a control point: the owner history of an account
(TC-4), the close date history of a deal (RC-7), the date and the person of a close reason (WL-5), and the day an
activity was recorded (SD-5).

### Keys of new records

New keys start at 9001: `ACC`, `CON`, `LD`, `OPP`, `QUO`, `ACT` (shared by Task and Event), `MTN`, `CASE`, `BKO`. A
number is not given twice, also after a delete. A reset of sales takes every change away and starts the counters
again.

### Keys the door adds to a record

The company's records have no place for four things the product holds, so the door keeps them on the record under
keys of its own. The company's own code does not read them, and a reset of sales takes them away.

| Key | On | Holds |
|---|---|---|
| `last_name` | a contact; the contact inside a lead | a last name of several words, so that it reads back whole |
| `starts_on` | a booked order | the `EffectiveDate` written, when it is not the day of booking |
| `line_numbers`, `line_numbers_next` | a deal, a quote | the numbers of its lines, from the first line added or deleted here |

### Lines

The id of a line never moves to another line. While a deal or a quote has had no line added or deleted here, the
number of a line is its place. From the first add or delete the parent holds `line_numbers` and
`line_numbers_next`; a new line takes the next number, and a deleted line's number is not given again. One parent
gives at most 999 numbers. Any change of a deal's lines sets `Amount` to their total; with no line left the amount
stays. The total of the lines of a deal or of a quote is at most 1,000,000,000. A new quote copies the lines of its deal, each with the price book's price on the quote's date, and always
keeps one line with a price above zero.

### Stages

A new deal starts at qualify. From an open stage it goes to the next stage, to closed won, to closed lost, or to
on hold. From on hold it goes back to the stage it held before, to the one after that, or to a closed stage. Going
back, skipping a stage and changing the stage of a closed deal are refused (RC-4). A deal can close as won from any
open stage, but RC-1 then asks for all that negotiate needs. Every move is added to the stage history. Where a deal
of the starting data has a history that stops short of its present stage, the door first adds that stage, dated the
company's date. Closing leaves the close date as it is unless the call gives one, and sets the forecast category
to closed.

### The two tools that follow a path

`updateRelatedRecord` and `deleteRelatedRecord` follow a path of one to five steps, up to a parent or down to a
child. The path must reach exactly one record. None gives `NOT_FOUND`. Several give `INVALID_OPERATION` with the
number and at most ten ids.

## Where the door is stricter than the product

- Nothing another record points at is deleted. There is no cascade beyond a record's own lines, and no way to
  bring a deleted record back.
- The company's rules above are asked on every change.
- A new Task or Event needs `WhatId`. A new quote needs its opportunity and copies its lines.
- `Website` of an account cannot be emptied. `Website` and `Email` must have the form of a web domain and of an
  address. Payment terms are written as net and a number.
- Negative numbers, and numbers above 1,000,000,000, are refused. Picklist values must be spelled as listed.
- A closed deal keeps its stage. Its forecast category is always closed.
- A read-only field is refused, never ignored.
- A refusal repeats at most the first 80 characters of a text the caller sent, and says how long the text was.
- A text that holds half of a character pair (an emoji cut in two) is refused on every tool.

## Where the door is looser than the product, or different

- A control point is applied without a warning in the answer. The company's own checks show it.
- A quote may be changed after it was sent.
- No permission is asked: any employee can change any record, and every field is visible to every user.
- Of several faults in one call the first is reported. Several rules broken at once are reported together.
- Four changes are applied that a careful person might question, because no written rule of the company stands
  against them. A lead that is sales-ready or with owner can have its qualifier emptied (RT-6 is a control point).
  An opportunity moved to another account keeps its quotes, its activities and its order form. A changed line can
  move a quote into another discount band while its approver stays; the company's check then says not met. An
  expiration date before the quote's own date is taken (QC-6 asks only for at most 30 days).

## How the product is read here

From the vendor's reference of the query languages (our notes of it are with the research, not in this repository):

- An empty field is not equal to `'x'`: `!=` and `NOT IN` return the records whose field is empty. `<`, `<=`, `>`,
  `>=` and `LIKE` do not.
- A boolean is never null in a filter: null counts as false, also when it is reached through a parent that is not
  there. `Parent.Field = null` is true when the parent is not there.
- Brackets are needed where `AND`, `OR` and `NOT` are mixed.
- A subquery after `IN` or `NOT IN`: at most two in one `WHERE`; not under `OR` or `NOT`, not in `HAVING`, not
  inside another subquery. It reads another object than the main query, and never Task, Event or Note.
- `=` with a date literal means inside the range. The last n days take in today; the next n days start tomorrow.
- Through a reference to several kinds of object (`What`, and `Parent` of a Note) only `Id`, `Name`, `Type`,
  `FirstName`, `LastName`, `Title`, `Email` and `Phone` can be read.

Our own reading, where the vendor's pages say nothing or we could not check:

- `(NOT f = 'x')` is the same as `f != 'x'`. NOT turns every condition round, so `(NOT f < 5)` takes in the empty
  fields. `f != null` finds the filled fields only.
- An empty text is no value and is shown as null. `INCLUDES` and `EXCLUDES` do not hold for an empty field.
- `LAST_N_YEARS:n` is the n whole years before this one.
- A date literal with a number (`LAST_N_DAYS:n`, `NEXT_N_MONTHS:n`, ...) needs a whole number from 1. Our notes of
  the vendor's reference do not say what 0 does in the product, so 0 is refused here.
- A week starts on Sunday. Fiscal quarters and years are the calendar ones. Days begin at midnight UTC.
- A picklist is sorted by the order of its values in the schema. Nulls come first in both directions unless
  `NULLS LAST` is given.
- 32 fields in `ORDER BY`, the limits on length, depth and digits, and the refusal of a query that costs too much.
- SOSL: a word finds a whole word of a field, and words may be found in different fields of the record. `AND` and
  `AND NOT` bind closer than `OR`. Text fields, picklists, addresses and phone numbers are searched; ids, numbers,
  dates and check boxes are not. A closing `LIMIT` is shared out evenly among the objects.
- "Recent" in `listRecentSobjectRecords`, as described above: the company keeps no log of what a person viewed.

## What the vendor does not publish, and what is not played

- The vendor publishes no server name, version or protocol version for its hosted servers: the values served here
  are ours. It gives a table of argument, type and required flag for each tool and no JSON Schema: the schemas
  here are built from those tables. It describes each result in a sentence: the layouts here follow the product's
  public API.
- A fifth server of the vendor, in beta, runs any operation of the product by its address. It is recorded in the
  spec and not played in this version.
- Sign-in, permissions, sharing, field-level access, triggers, flows, the recycle bin and record types are not
  played.

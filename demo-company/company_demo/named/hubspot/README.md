# The HubSpot door of the sales system

This door gives the company's sales records the tool list of HubSpot's own local MCP server. An agent built for that
product can be pointed at it and tested on the simulated company.

It plays the product for a simulated company. It is not the product, and it is not affiliated with or endorsed by its
vendor. It calls nothing outside this service. The "account" is the company's own sales records, shown in the
product's shape: the same accounts, contacts, enquiries, deals, quotes and people that the plain door of the sales
system reads (`sales/mcp`) and that the Salesforce door shows in its own way.

The nine rules every named door keeps to are in `../README.md`. The recorded tool list is `../specs/hubspot.json`,
read from the vendor's public pages and its public package on 28 December 2026.

## What is played, and what is not

- **Played: the local server.** The vendor publishes the package `@hubspot/mcp-server`, version 0.4.0, a beta. A
  person runs it on their own machine with the access token of a private app. All 21 of its tools are here, in its
  order: 14 read and 7 change something.
- **Not played: the hosted server** (`mcp.hubspot.com`), the vendor's current one, with 49 tools. The vendor publishes
  the names of its tools and not their arguments, so it cannot be played tool for tool.
- **Not played: the developer server** in the vendor's command line tool. It helps to build apps and does not work on
  the records of an account.

## Addresses

| Server | The vendor's address | Address here | Tools |
|---|---|---|---|
| HubSpot MCP Server (local) | none: it is a program on the user's machine | `sales/hubspot/mcp` | all 21 |

The address takes streamable HTTP; `sales/hubspot/sse` is for SSE. `?effects=read` lists and runs only the 14 tools
that read. `GET sales/hubspot` says what the door is. The key is the company's own key. The product takes the token of
a private app; the door does not play that part.

## Before the first call

- **Who the door acts as.** The product acts as the user who made the private app. Here the address names the user:
  `?user=EMP-3351`. Without it the door acts as `EMP-3351`, Dorian Halsey, an account executive. All 156 employees of
  the company are users of the account and owners in it. Anyone else is refused on every tool.
- **Call `hubspot-get-user-details` first.** It gives the owner id of the user, the account id, the domain for links
  and the scopes of the app.
- **Ids are digits written as text.** The company's own key (`ACC-1201`) is not an id. See "Ids" below.
- **Every property value is text, or null.** A number is `"4655"`, yes is `"true"`, a day is `"2026-11-30"`.
- **`contacts` holds two kinds of people.** 38 are people at an account. 120 are the persons of an enquiry, which
  other products call leads. `contact_kind` tells them apart. The type `leads` is not read here.
- **A stage is an id.** Read `dealstage` of deals and `hs_pipeline_stage` of tickets with `hubspot-get-property` to
  see which id has which name. The ids are the account's own: `closedwon` finds nothing here.
- **Today is the company's date**, not the clock of the machine. The company has a date and no clock.
- **An argument a tool does not have is refused**, never ignored.

Before the first change:

- **A call is applied whole or not at all.** One bad input refuses the call, and nothing is written.
- **Give a contact its company in the same call** (association type 1), or it becomes an enquiry and stays one. Give a
  line item its deal (type 20). Every other link can be made later.
- **A person at an account has no email address and no telephone number here**, only a name, a role and whether the
  person signs. Calls, emails and meetings hold no text: write a note.
- **The company's records are smaller than the product's.** A property they have no place for is refused, and so is a
  second link where they have one place. The refusal says what they hold.
- **No sales rule of the company holds a write back.** Its own checks show what a write broke.

See "What a change does".

## The account

`hubspot-get-user-details` answers with three texts. For the default user they hold:

| Text | Fields |
|---|---|
| Token Info | `userId` 123351, `hubId` 990300417, `appId` 990300852, `scopes` (see below) |
| OwnerInfo | `id` `113351`, `type` `PERSON`, `firstName` `Dorian`, `lastName` `Halsey`, `userId` and `userIdIncludingInactive` 123351, `createdAt` and `updatedAt` `2021-06-14T00:00:00.000Z` (the first day of work), `archived` false, `teams`: one, `1320` `Sales`, the department, primary |
| AccountInfo | `portalId` 990300417, `accountType` `STANDARD`, `timeZone` `UTC`, `companyCurrency` `USD`, `additionalCurrencies` [], `utcOffset` `+00:00`, `utcOffsetMilliseconds` 0, `uiDomain` `crm.tarnwell.example`, `dataHostingLocation` `na1` |

- `userId` and the owner `id` are two different numbers. Every property of the type `owner id` in the tables below
  holds the owner id.
- There is no `email` in OwnerInfo: the company holds no email address of an employee.
- The account id, the app id, the domain and the other constants are ours. Nothing is hosted at that domain, and `na1`
  is only the product's word for a place: nothing is hosted there either.

### The scopes of the app, and what follows from them

The private app has 19 scopes:

`oauth`, `crm.objects.owners.read`, `crm.objects.companies.read`, `crm.objects.companies.write`,
`crm.objects.contacts.read`, `crm.objects.contacts.write`, `crm.objects.deals.read`, `crm.objects.deals.write`,
`tickets`, `crm.objects.line_items.read`, `crm.objects.line_items.write`, `crm.objects.products.read`,
`crm.objects.quotes.read`, `crm.objects.orders.read`, `crm.objects.custom.read`, `crm.schemas.custom.read`,
`crm.schemas.contacts.read`, `crm.schemas.companies.read`, `crm.schemas.deals.read`.

| Object types | Read | What a read answers |
|---|---|---|
| `companies`, `contacts`, `deals`, `tickets`, `products`, `line_items`, `quotes`, `orders` | yes | the records |
| `notes`, `calls`, `emails`, `meetings` | yes, under the contacts scope | the records |
| `tasks`, `postal_mail`, `communications` | yes, under the contacts scope | nothing: the company holds none |
| the 10 custom objects | yes, under `crm.objects.custom.read` | the records |
| `appointments`, `courses`, `leads`, `listings`, `marketing_events`, `services`, `subscriptions`, `users`, `carts`, `invoices` | no | refused; the answer names the scope, for example `crm.objects.leads.read` |
| `discounts`, `feedback_submissions`, `fees`, `goals`, `payments`, `projects`, `taxes` | no | refused; the vendor prints no scope for them, so none is named |

The list has no scope to write a product, a quote, an order or a custom object, and none to write the definition of a
property.

## Ids

An id is made from the company's key by a fixed rule, so it can be turned back without a table: two digits that say
which record set it is, then the number of the key. A key with two numbers keeps the second as three more digits. No
two records of the account share an id, also when their types differ.

| Record | The company's key | The id here | First digits |
|---|---|---|---|
| a company | `ACC-1201` | `201201` | 20 |
| a contact at an account | `CON-1301` | `211301` | 21 |
| the contact of an enquiry | `LD-1001` | `221001` | 22 |
| a deal | `OPP-1501` | `231501` | 23 |
| a line item of a deal | `OPP-1501-1` | `241501001` | 24 |
| a ticket | `CASE-4510` | `254510` | 25 |
| a product | `PRD-1701` | `261701` | 26 |
| a quote | `QUO-1801` | `281801` | 28 |
| a line item of a quote | `QUO-1801-1` | `291801001` | 29 |
| a note | `MTN-2801` | `302801` | 30 |
| a call, an email or a meeting | `ACT-1601` | `311601` | 31 |
| a meeting of the calendar | `CAL-4412` | `324412` | 32 |
| an order | `BKO-2401` | `332401` | 33 |
| custom object `territory` | `TER-2601` | `402601` | 40 |
| custom object `partner` | `PRT-2101` | `412101` | 41 |
| custom object `dealregistration` | `DR-2201` | `422201` | 42 |
| custom object `maintenancesubscription` | `SUB-2301` | `432301` | 43 |
| custom object `orderform` | `ORF-1901` | `441901` | 44 |
| custom object `dealapproval` | `DAP-1833` | `451833` | 45 |
| custom object `customerreference` | `CRF-2701` | `462701` | 46 |
| custom object `referencerequest` | `RRQ-2701` | `472701` | 47 |
| custom object `requestdocument` | `RQD-2901` | `482901` | 48 |
| custom object `pricebookentry` | `PBL-1701-1` | `491701001` | 49 |

To find a record by the company's key, make its id by this rule. A custom object also holds the key in `external_id`.

The owner id of `EMP-3351` is `113351`, its user id `123351`. The team id of `DEP-20` is `1320`.

**How a type is named in a call.** By its plural (`deals`), its singular (`deal`) or its type id (`0-3`), in any
letter case. A custom object by its name (`territory`), its type id (`2-40000000`) or its full name
(`p990300417_territory`).

## Pipelines and stages

No tool of the product reads a pipeline. The options of these properties carry the ids:

| Type | Property | Id | Name in the company's words | Records in it |
|---|---|---|---|---|
| `deals` | `pipeline` | `900100` | Tarnwell sales pipeline | 56 |
| `deals` | `dealstage` | `900101` | qualify | 2 |
| `deals` | `dealstage` | `900102` | propose | 12 |
| `deals` | `dealstage` | `900103` | negotiate | 20 |
| `deals` | `dealstage` | `900104` | on hold | 1 |
| `deals` | `dealstage` | `900105` | closed won | 16 |
| `deals` | `dealstage` | `900106` | closed lost | 5 |
| `tickets` | `hs_pipeline` | `900200` | Tarnwell support cases | 9 |
| `tickets` | `hs_pipeline_stage` | `900201` | open | 7 |
| `tickets` | `hs_pipeline_stage` | `900202` | closed | 2 |

## The records

Every record has `id`, `properties`, `createdAt`, `updatedAt` and `archived`, which is always false. The names in
`properties` are in the order of the alphabet.

- **Which properties come back.** Those asked for, and always the record id and the two dates. With none asked for,
  the usual few of the type, named under each table. A name the type does not have is left out without a word. A name
  is taken in its exact letter case: `Amount` is no property of a deal.
- **No value** is null.
- **Numbers** are plain decimals. **Days** are `YYYY-MM-DD`. **Times** are ISO 8601 with milliseconds and `Z`, in UTC.
  Where the company holds only a day for a time, it is the first second of that day.
- **A record without a created date in the company's records** has `createdAt` and `updatedAt`
  `1970-01-01T00:00:00.000Z`, and null in its two date properties. The table below counts them. Three custom objects
  of this kind hold a day of their own in another property: a deal approval in `approved_on` and `recorded_at`, a
  reference request in `requested_on`, a request document in `received_on`.
- **`updatedAt`** is the date of the latest change the company dates (for a deal: a stage, a moved close date, a close
  reason, a reopening). A planned or closing day in a property does not count. Where the company dates no change, it
  is the created date. So a change of a value the company keeps no date of, such as a city, does not move it.
- **Dates ahead of the company's date.** Six owners (`113131` to `113136`) have not started work yet. Their two dates
  are their first day of work, so they lie ahead.
- **JSON.** Where the company holds a list or a document, the property holds it as JSON in a text. Inside it the
  company's own keys stay as they are.

| Object type | Type id | The company's record set | Records | Without a created date | Properties |
|---|---|---|---|---|---|
| `companies` | `0-2` | `sl_accounts` | 77 | 0 | 22 |
| `contacts` | `0-1` | `sl_contacts` and `sl_leads` | 158 | 38 | 42 |
| `deals` | `0-3` | `sl_opportunities` | 56 | 0 | 28 |
| `tickets` | `0-5` | `sl_support_cases` | 9 | 0 | 17 |
| `products` | `0-7` | `sl_products`, the price from `sl_price_book` | 9 | 9 | 16 |
| `line_items` | `0-8` | the lines of `sl_opportunities` and of `sl_quotes` | 95 | 95 | 24 |
| `quotes` | `0-14` | `sl_quotes` | 29 | 0 | 82 |
| `notes` | `0-46` | `sl_meeting_notes` | 7 | 0 | 8 |
| `calls` | `0-48` | `sl_activities` of the kind call | 16 | 0 | 23 |
| `emails` | `0-49` | `sl_activities` of the kind email | 1 | 0 | 21 |
| `meetings` | `0-47` | `sl_activities` of the kinds meeting and site visit, and `sl_calendar_meetings` | 17 | 1 | 18 |
| `tasks` | `0-27` | none | 0 | 0 | 12 |
| `orders` | `0-123` | `sl_booked_orders` | 13 | 0 | 9 |
| `postal_mail` | `0-116` | none | 0 | 0 | 3 |
| `communications` | `0-18` | none | 0 | 0 | 3 |
| `territory` | `2-40000000` | `sl_territories` | 5 | 5 | 7 |
| `partner` | `2-41000000` | `sl_partners` | 4 | 4 | 8 |
| `dealregistration` | `2-42000000` | `sl_deal_registrations` | 6 | 0 | 16 |
| `maintenancesubscription` | `2-43000000` | `sl_subscriptions` | 5 | 5 | 21 |
| `orderform` | `2-44000000` | `sl_order_forms` | 5 | 0 | 17 |
| `dealapproval` | `2-45000000` | `sl_deal_approvals` | 4 | 4 | 12 |
| `customerreference` | `2-46000000` | `sl_references` | 5 | 5 | 13 |
| `referencerequest` | `2-47000000` | `sl_reference_requests` | 5 | 5 | 11 |
| `requestdocument` | `2-48000000` | `sl_request_documents` | 4 | 4 | 8 |
| `pricebookentry` | `2-49000000` | `sl_price_book` | 10 | 10 | 10 |

540 records in all.

In the tables below:

- **Made by** is `HubSpot` for a name of the product and `account` for one this account added. The group of the
  account's own properties is `tarnwell`.
- **Type** gives `type` and `fieldType` of the definition. `owner id` is an enumeration that lists no options and
  takes the id of an owner (`externalOptions` true, `referencedObjectType` `OWNER`).
- **Comes from** names the field of the Salesforce door that holds the same value (`../salesforce/README.md`), or says
  that this door works the value out.
- **On** is the number of records that have a value.
- **Read-only** is the mark `readOnlyValue` in the definition of the property: "no" is what can be written through
  this door, see "What a change does". A property the company holds nothing for is marked read-only too, and a write
  of it is refused.

### `companies`: 77 records

Every account of the company, customers and prospects alike.

| Property | Type | Made by | What it holds | Comes from | On | Read-only |
|---|---|---|---|---|---|---|
| `name` | string, text | HubSpot | The name of the account, as the company's sales records hold it | `Account.Name` | 77 | no |
| `domain` | string, text | HubSpot | The web domain of the account, without https:// or a path | `Account.Website` | 77 | no |
| `city` | string, text | HubSpot | The town of the account | `Account.BillingCity` | 77 | no |
| `country` | string, text | HubSpot | The country of the account | `Account.BillingCountry` | 77 | no |
| `hubspot_owner_id` | owner id | HubSpot | The employee who owns the account, as an owner id | `Account.OwnerId` | 71 | no |
| `lifecyclestage` | enumeration, select | HubSpot | Worked out: customer when the company's register of customers holds the account, else opportunity. Options: `subscriber`, `lead`, `marketingqualifiedlead`, `salesqualifiedlead`, `opportunity`, `customer`, `evangelist` | worked out from `Account.Type` | 77 | yes |
| `hs_object_id` | number, number | HubSpot | The id of the record, which is made from the company's own key | the key of the record | 77 | yes |
| `createdate` | datetime, date | HubSpot | When the record was created, without a value where the company's record names no created date | `CreatedDate` | 77 | yes |
| `hs_lastmodifieddate` | datetime, date | HubSpot | The latest change the company dates, without a value where the company's record names no created date | `LastModifiedDate`, else the created date | 77 | yes |
| `registration_number` | string, text | account | The number of the account in the public company register | `Account.Registration_Number__c` | 76 | no |
| `account_type` | enumeration, select | account | Customer when the company's register of customers holds the account, else prospect. Options: `customer`, `prospect` | `Account.Type` | 77 | yes |
| `customer_key` | string, text | account | The key of the account in the company's register of customers | `Account.Customer_Key__c` | 10 | yes |
| `record_state` | string, text | account | The state of the account's record in the company's sales records | `Account.State__c` | 77 | yes |
| `territory_id` | string, text | account | The id of the territory record the account belongs to | `Account.Territory__c` | 11 | no |
| `partner_id` | string, text | account | The id of the record of the partner that looks after the account | `Account.Partner__c` | 1 | no |
| `phone`, `state`, `website`, `hs_additional_domains`, `industry`, `annualrevenue`, `hs_pinned_engagement_id` | | HubSpot | Nothing: the company's records hold nothing for them | none | 0 | yes |

With no property asked for: `createdate`, `domain`, `hs_lastmodifieddate`, `hs_object_id`, `name`. `query` looks into:
`website`, `phone`, `name`, `domain`.

### `contacts`: 158 records

Two kinds of people in one type: 38 at an account (`Contact` of the Salesforce door) and 120 of an enquiry (`Lead`). A
property that belongs to one kind has no value on the other and cannot be written there; its words say so in brackets.
`lifecyclestage` can be written on an enquiry and is read-only on a person at an account.

| Property | Type | Made by | What it holds | Comes from | On | Read-only |
|---|---|---|---|---|---|---|
| `firstname` | string, text | HubSpot | The person's first name, one word: the first word of the one name the company holds | the first word of the name in `Contact` and `Lead` | 158 | no |
| `lastname` | string, text | HubSpot | The person's last name: what follows the first word of the one name the company holds, so it stands only behind a firstname | the rest of the same name | 158 | no |
| `email` | string, text | HubSpot | The email address of the person of an enquiry; the company holds none of a person at an account (written on an enquiry only) | `Lead.Email` | 120 | no |
| `jobtitle` | string, text | HubSpot | The person's role, for example buyer or decision maker | `Contact.Title`, `Lead.Title` | 158 | no |
| `company` | string, text | HubSpot | The name of the account of a person at an account, or the company an enquiry names in words (written on an enquiry only) | `Lead.Company`; worked out for the others | 158 | no |
| `website` | string, text | HubSpot | The web domain an enquiry gives (written on an enquiry only) | `Lead.Website` | 120 | no |
| `city` | string, text | HubSpot | The town an enquiry gives (written on an enquiry only) | `Lead.City` | 120 | no |
| `country` | string, text | HubSpot | The country an enquiry gives (written on an enquiry only) | `Lead.Country` | 120 | no |
| `hubspot_owner_id` | owner id | HubSpot | The employee an enquiry was given to, as an owner id; a person at an account has no owner of their own (written on an enquiry only) | `Lead.OwnerId` | 109 | no |
| `lifecyclestage` | enumeration, select | HubSpot | For a person at an account that of the company, for an enquiry lead while it is new and salesqualifiedlead once it is sales-ready or with an owner (written on an enquiry only). Options: `subscriber`, `lead`, `marketingqualifiedlead`, `salesqualifiedlead`, `opportunity`, `customer`, `evangelist` | worked out | 158 | no |
| `hs_object_id` | number, number | HubSpot | The id of the record, which is made from the company's own key | the key of the record | 158 | yes |
| `createdate` | datetime, date | HubSpot | When the record was created, without a value where the company's record names no created date | `CreatedDate` | 120 | yes |
| `lastmodifieddate` | datetime, date | HubSpot | The latest change the company dates, without a value where the company's record names no created date | `LastModifiedDate`, else the created date | 120 | yes |
| `contact_kind` | enumeration, select | account | Whether the person is a contact at an account or the person of an enquiry. Options: `account contact`, `enquiry` | worked out | 158 | yes |
| `signatory` | bool, booleancheckbox | account | Whether a person at an account may sign an order form (written on a person at an account only) | `Contact.Signatory__c` | 38 | no |
| `enquiry_state` | enumeration, select | account | How far the company's work on the enquiry is: new, sales-ready or with an owner (written on an enquiry only). Options: `new`, `sales-ready`, `with owner` | `Lead.Status` | 120 | no |
| `enquiry_text` | string, textarea | account | The enquiry in the sender's words (written on an enquiry only) | `Lead.Description` | 120 | no |
| `enquiry_kind` | enumeration, select | account | What the sender asks for: to buy for own use, to resell, or services only (written on an enquiry only). Options: `end customer`, `request to resell`, `services only` | `Lead.Kind__c` | 120 | no |
| `enquiry_channel` | enumeration, select | account | How the enquiry reached the company (written on an enquiry only). Options: `web form`, `trade show list`, `call` | `Lead.LeadSource` | 120 | no |
| `enquiry_industry` | string, text | account | The industry of the company that enquires, in words (written on an enquiry only) | `Lead.Industry` | 120 | no |
| `enquiry_employees` | number, number | account | How many employees the company that enquires has, where it is known (written on an enquiry only) | `Lead.NumberOfEmployees` | 120 | no |
| `enquiry_source_reference` | string, text | account | The reference of the form, the call or the list the enquiry came from (written on an enquiry only) | `Lead.Source_Reference__c` | 120 | no |
| `budget_stated` | string, text | account | The budget an enquiry states, in the sender's words (written on an enquiry only) | `Lead.Budget_Stated__c` | 7 | no |
| `timing_date` | date, date | account | The day by which the sender of an enquiry needs the goods (written on an enquiry only) | `Lead.Timing_Date__c` | 8 | no |
| `consent_given` | bool, booleancheckbox | account | Whether the person of an enquiry agreed to be contacted (written on an enquiry only) | `Lead.Consent_Given__c` | 120 | no |
| `consent_date` | date, date | account | The day the consent to be contacted was given (written on an enquiry only) | `Lead.Consent_Date__c` | 119 | no |
| `consent_where` | string, text | account | Where the consent to be contacted was given, for example the web form (written on an enquiry only) | `Lead.Consent_Where__c` | 119 | no |
| `qualified_by` | owner id | account | The employee who qualified the enquiry, as an owner id (written on an enquiry only) | `Lead.Qualified_By__c` | 114 | no |
| `qualified_at` | datetime, date | account | When the enquiry was qualified | `Lead.Qualified_At__c` | 114 | yes |
| `register_extract` | string, textarea | account | What the public company register says of the company that enquires, as JSON, where the company holds it | `Lead.Register_Extract__c` | 2 | yes |
| `phone`, `mobilephone`, `fax`, `address`, `state`, `zip`, `hs_lead_status`, `hs_additional_emails`, `hs_timezone`, `hs_buying_role`, `hs_marketable_until_renewal`, `hs_pinned_engagement_id` | | HubSpot | Nothing: the company's records hold nothing for them | none | 0 | yes |

With no property asked for: `createdate`, `email`, `firstname`, `hs_object_id`, `lastmodifieddate`, `lastname`.
`query` looks into: `firstname`, `lastname`, `email`, `phone`, `hs_additional_emails`, `fax`, `mobilephone`,
`company`, `hs_marketable_until_renewal`.

### `deals`: 56 records

| Property | Type | Made by | What it holds | Comes from | On | Read-only |
|---|---|---|---|---|---|---|
| `dealname` | string, text | HubSpot | The name of the opportunity | `Opportunity.Name` | 56 | no |
| `amount` | number, number | HubSpot | The value of the deal in US dollars, without a value where it is not known yet | `Opportunity.Amount` | 56 | no |
| `closedate` | datetime, date | HubSpot | The day the deal is expected to close, or closed, as the first second of that day | `Opportunity.CloseDate` | 56 | no |
| `pipeline` | enumeration, select | HubSpot | The one deal pipeline of the account. Options: see "Pipelines and stages" | worked out | 56 | no |
| `dealstage` | enumeration, select | HubSpot | The stage of the deal, as the id of the stage; the label of each option is the company's word for it. Options: see "Pipelines and stages" | worked out from `Opportunity.StageName` | 56 | no |
| `hubspot_owner_id` | owner id | HubSpot | The employee who owns the deal, as an owner id | `Opportunity.OwnerId` | 56 | no |
| `hs_object_id` | number, number | HubSpot | The id of the record, which is made from the company's own key | the key of the record | 56 | yes |
| `createdate` | datetime, date | HubSpot | When the record was created, without a value where the company's record names no created date | `CreatedDate` | 56 | yes |
| `hs_lastmodifieddate` | datetime, date | HubSpot | The latest change the company dates, without a value where the company's record names no created date | `LastModifiedDate`, else the created date | 56 | yes |
| `deal_state` | string, text | account | Open, closed won or closed lost, which follows from the stage | `Opportunity.State__c` | 56 | yes |
| `forecast_category` | enumeration, select | account | How the deal counts in the company's sales forecast. Options: `pipeline`, `best case`, `commit`, `closed` | `Opportunity.ForecastCategoryName` | 56 | no |
| `lead_source` | enumeration, select | account | How the deal came to the company. Options: `web form`, `call`, `trade show`, `referral` | `Opportunity.LeadSource` | 56 | no |
| `next_step` | string, text | account | What happens next on the deal, held together with its date | `Opportunity.NextStep` | 19 | no |
| `next_step_date` | date, date | account | The day of the next step | `Opportunity.Next_Step_Date__c` | 19 | no |
| `term_years` | number, number | account | How many years a deal over several years runs | `Opportunity.Term_Years__c` | 1 | no |
| `delivery_days` | number, number | account | How many days pass from the order to the delivery | `Opportunity.Delivery_Days__c` | 7 | no |
| `close_reason` | enumeration, select | account | Why the deal was won or lost. Options: `price`, `product fit`, `relationship`, `timing`, `a competitor`, `no decision` | `Opportunity.Close_Reason__c` | 15 | no |
| `competitor` | string, text | account | The competitor named with the reason a deal closed | `Opportunity.Competitor__c` | 2 | no |
| `close_reason_recorded_on` | date, date | account | The day the reason was recorded | `Opportunity.Close_Reason_Date__c` | 15 | yes |
| `close_reason_recorded_by` | owner id | account | The employee who recorded the reason, as an owner id | `Opportunity.Close_Reason_By__c` | 15 | yes |
| `reopened_on` | date, date | account | The day a closed deal was opened again | `Opportunity.Reopened_On__c` | 1 | yes |
| `split_with` | owner id | account | The employee the deal is shared with, as an owner id | `Opportunity.Split_With__c` | 1 | yes |
| `split_percent` | number, number | account | The share of the deal, in percent, that belongs to the employee it is shared with | `Opportunity.Split_Percent__c` | 1 | yes |
| `last_stage_change` | datetime, date | account | When the deal entered its present stage, without a value where the company holds no date for it | `Opportunity.LastStageChangeDate` | 33 | yes |
| `dealtype`, `description`, `hs_all_collaborator_owner_ids`, `hs_pinned_engagement_id` | | HubSpot | Nothing: the company's records hold nothing for them | none | 0 | yes |

With no property asked for: `amount`, `closedate`, `createdate`, `dealname`, `dealstage`, `hs_lastmodifieddate`,
`hs_object_id`, `pipeline`. `query` looks into: `dealname`, `pipeline`, `dealstage`, `description`, `dealtype`.

### `tickets`: 9 records

The support cases that the sales system holds. The tickets of the company's customer service are in another system.

| Property | Type | Made by | What it holds | Comes from | On | Read-only |
|---|---|---|---|---|---|---|
| `subject` | string, text | HubSpot | What the support case is about | `Case.Subject` | 9 | no |
| `hs_pipeline` | enumeration, select | HubSpot | The one ticket pipeline of the account. Options: see "Pipelines and stages" | worked out | 9 | no |
| `hs_pipeline_stage` | enumeration, select | HubSpot | The state of the support case, open or closed, as the id of the stage; the label of each option is the company's word for it. Options: see "Pipelines and stages" | worked out from `Case.Status` | 9 | no |
| `hs_ticket_id` | number, number | HubSpot | The id of the record, the same as hs_object_id | worked out | 9 | yes |
| `hs_object_id` | number, number | HubSpot | The id of the record, which is made from the company's own key | the key of the record | 9 | yes |
| `createdate` | datetime, date | HubSpot | When the record was created, without a value where the company's record names no created date | `CreatedDate` | 9 | yes |
| `hs_lastmodifieddate` | datetime, date | HubSpot | The latest change the company dates, without a value where the company's record names no created date | `LastModifiedDate`, else the created date | 9 | yes |
| `closed_on` | datetime, date | account | When the support case was closed | `Case.ClosedDate` | 2 | yes |
| `closed_by` | owner id | account | The employee who closed the support case, as an owner id | `Case.Closed_By__c` | 2 | yes |
| `content`, `hs_ticket_priority`, `hs_ticket_category`, `hs_pinned_engagement_id`, `hs_helpdesk_sort_timestamp`, `hs_last_message_from_visitor`, `hs_object_source`, `hs_object_source_label` | | HubSpot | Nothing: the company's records hold nothing for them | none | 0 | yes |

With no property asked for: `content`, `createdate`, `hs_lastmodifieddate`, `hs_object_id`, `hs_pipeline`,
`hs_pipeline_stage`, `hs_ticket_category`, `hs_ticket_priority`, `subject`. `query` looks into: `subject`, `content`,
`hs_pipeline_stage`, `hs_ticket_category`, `hs_ticket_id`.

### `products`: 9 records

| Property | Type | Made by | What it holds | Comes from | On | Read-only |
|---|---|---|---|---|---|---|
| `name` | string, text | HubSpot | The name of the product or the service | `Product2.Name` | 9 | yes |
| `hs_sku` | string, text | HubSpot | The company's own key of the product | `Product2.ProductCode` | 9 | yes |
| `price` | number, number | HubSpot | The list price in US dollars that is in force on the company's date, without a value where none is | worked out | 9 | yes |
| `hs_cost_of_goods_sold` | number, number | HubSpot | What one unit costs the company, in US dollars, which is not for customers | `Product2.Cost__c` | 9 | yes |
| `hs_object_id` | number, number | HubSpot | The id of the record, which is made from the company's own key | the key of the record | 9 | yes |
| `createdate` | datetime, date | HubSpot | When the record was created, without a value where the company's record names no created date | `CreatedDate` | 0 | yes |
| `hs_lastmodifieddate` | datetime, date | HubSpot | The latest change the company dates, without a value where the company's record names no created date | `LastModifiedDate`, else the created date | 0 | yes |
| `product_family` | enumeration, select | account | Whether the company sells it as goods or as a service. Options: `goods`, `service` | `Product2.Family` | 9 | yes |
| `active` | bool, booleancheckbox | account | Whether the product is sold on the company's date | `Product2.IsActive` | 9 | yes |
| `discontinued_from` | date, date | account | The day from which the product is no longer sold | `Product2.Discontinued_From__c` | 1 | yes |
| `description`, `hs_folder`, `hs_recurring_billing_period`, `hs_pricing_model`, `hs_tier_ranges`, `hs_tier_prices` | | HubSpot | Nothing: the company's records hold nothing for them | none | 0 | yes |

With no property asked for: `createdate`, `description`, `hs_lastmodifieddate`, `hs_object_id`, `name`, `price`.
`query` looks into: `name`, `description`, `price`, `hs_sku`.

### `line_items`: 95 records

The lines of a deal (59) and of a quote (36). A line belongs to one or the other: its association says which.

| Property | Type | Made by | What it holds | Comes from | On | Read-only |
|---|---|---|---|---|---|---|
| `name` | string, text | HubSpot | The name of the product on the line | worked out | 95 | yes |
| `hs_product_id` | string, text | HubSpot | The id of the product on the line | `OpportunityLineItem.Product2Id`, `QuoteLineItem.Product2Id` | 95 | no |
| `hs_sku` | string, text | HubSpot | The company's own key of the product on the line | worked out | 95 | yes |
| `quantity` | number, number | HubSpot | How many units the line has | `OpportunityLineItem.Quantity`, `QuoteLineItem.Quantity` | 95 | no |
| `price` | number, number | HubSpot | The price of one unit on the line, in US dollars | `OpportunityLineItem.UnitPrice`, `QuoteLineItem.UnitPrice` | 95 | no |
| `amount` | number, number | HubSpot | The quantity times the price, in US dollars | `OpportunityLineItem.TotalPrice`, `QuoteLineItem.TotalPrice` | 95 | yes |
| `hs_line_item_currency_code` | string, text | HubSpot | The currency of the line, always US dollars | worked out | 95 | yes |
| `hs_object_id` | number, number | HubSpot | The id of the record, which is made from the company's own key | the key of the record | 95 | yes |
| `createdate` | datetime, date | HubSpot | When the record was created, without a value where the company's record names no created date | `CreatedDate` | 0 | yes |
| `hs_lastmodifieddate` | datetime, date | HubSpot | The latest change the company dates, without a value where the company's record names no created date | `LastModifiedDate`, else the created date | 0 | yes |
| `list_price` | number, number | account | The list price written on the line of a quote, in US dollars | `QuoteLineItem.ListPrice` | 36 | yes |
| `line_note` | string, text | account | A note on the line of a quote | `QuoteLineItem.Note__c` | 1 | yes |
| `line_number` | number, number | account | The number of the line in its deal or its quote | worked out | 95 | yes |
| `description`, `hs_tax_rate_group_id`, `hs_recurring_billing_period`, `hs_recurring_billing_start_date`, `hs_recurring_billing_end_date`, `hs_pricing_model`, `hs_tier_ranges`, `hs_tier_prices`, `recurringbillingfrequency`, `hs_recurring_billing_terms`, `hs_recurring_billing_number_of_payments` | | HubSpot | Nothing: the company's records hold nothing for them | none | 0 | yes |

With no property asked for: `amount`, `createdate`, `hs_lastmodifieddate`, `hs_object_id`, `price`, `quantity`.
`query` looks into: `name`, `hs_sku`.

### `quotes`: 29 records

`hs_status` is the product's own approval state. The company keeps none of that kind, so it has no value.
`quote_state` holds the company's word.

| Property | Type | Made by | What it holds | Comes from | On | Read-only |
|---|---|---|---|---|---|---|
| `hs_title` | string, text | HubSpot | The company's own key of the quote, since the company gives a quote no title | `Quote.Name` | 29 | yes |
| `hs_expiration_date` | date, date | HubSpot | The last day on which the quote stands | `Quote.ExpirationDate` | 29 | yes |
| `hs_quote_number` | string, text | HubSpot | The company's own key of the quote | `Quote.QuoteNumber` | 29 | yes |
| `hs_quote_amount` | number, number | HubSpot | The total of the lines of the quote, in US dollars | `Quote.TotalPrice` | 29 | yes |
| `hs_object_id` | number, number | HubSpot | The id of the record, which is made from the company's own key | the key of the record | 29 | yes |
| `hs_createdate` | datetime, date | HubSpot | When the record was created, without a value where the company's record names no created date | `CreatedDate` | 29 | yes |
| `hs_lastmodifieddate` | datetime, date | HubSpot | The latest change the company dates, without a value where the company's record names no created date | `LastModifiedDate`, else the created date | 29 | yes |
| `quote_state` | enumeration, select | account | How far the quote is in the company's own words: draft, sent or accepted. Options: `draft`, `sent`, `accepted` | `Quote.Status` | 29 | yes |
| `quote_date` | date, date | account | The date the quote carries | `Quote.Quote_Date__c` | 29 | yes |
| `subtotal` | number, number | account | The lines of the quote at the list prices in force on its date, in US dollars | `Quote.Subtotal` | 29 | yes |
| `discount_percent` | number, number | account | The subtotal less the total, in percent of the subtotal | `Quote.Discount` | 29 | yes |
| `prepared_by` | owner id | account | The employee who prepared the quote, as an owner id | `Quote.CreatedById` | 29 | yes |
| `approver` | owner id | account | The approver named on the quote, as an owner id, which does not show that a discount was approved | `Quote.Approver__c` | 14 | yes |
| `payment_terms` | string, text | account | The payment terms of the quote, for example net 30 | `Quote.Payment_Terms__c` | 29 | yes |
| `rebate` | string, textarea | account | A rebate promised beside the quote, in words | `Quote.Rebate__c` | 1 | yes |
| `special_terms` | string, textarea | account | The terms the quote adds, as JSON | `Quote.Special_Terms__c` | 29 | yes |
| `document_sent` | string, textarea | account | The quote document as it was sent, as JSON | `Quote.Document__c` | 2 | yes |
| `hs_status`, `hs_public_url_key`, `hs_proposal_slug`, `hs_slug`, `hs_domain`, `hs_quote_link`, `hs_pdf_download_link`, `hs_template_type`, `hs_payment_type`, `hs_allowed_payment_methods`, `hs_payment_status`, `hs_esign_enabled`, `hs_payment_enabled`, `hs_collect_billing_address`, `hs_collect_shipping_address`, `hs_locked`, `hs_expired`, `hs_terms`, `hs_comments`, `hs_sender_firstname`, `hs_sender_lastname`, `hs_sender_email`, `hs_sender_phone`, `hs_sender_jobtitle`, `hs_sender_company_name`, `hs_sender_company_domain`, `hs_purchase_order_number`, `hs_deal_name`, `hs_currency`, `hs_language`, `hs_locale`, `hs_timezone`, `hs_quote_total_preference`, `hs_quote_status`, `hs_quote_esign_status`, `hs_quote_progression_status`, `hs_created_by_user_id`, `hs_updated_by_user_id`, `hs_merged_object_ids`, `hs_object_source_label`, `hs_object_source_detail_1`, `hs_object_source_detail_2`, `hs_object_source_detail_3`, `hubspot_team_id`, `hs_fees_total`, `hs_quote_amount_in_home_currency`, `hs_tcv`, `hs_total_discount`, `hs_total_discount_percent`, `hs_quote_activity_count`, `hs_quote_view_count`, `hs_esign_num_signers_completed`, `hs_esign_num_signers_required`, `num_contacted_notes`, `num_notes`, `hs_accepted_date`, `hs_esign_date`, `hs_payment_date`, `hs_last_buyer_interaction_date`, `hs_last_published_date`, `hs_last_sent_date`, `notes_last_contacted`, `notes_last_updated`, `hs_quote_owner_id`, `hubspot_owner_id` | | HubSpot | Nothing: the company's records hold nothing for them | none | 0 | yes |

With no property asked for: `hs_createdate`, `hs_expiration_date`, `hs_lastmodifieddate`, `hs_object_id`,
`hs_public_url_key`, `hs_status`, `hs_title`. `query` looks into: `hs_sender_firstname`, `hs_sender_lastname`,
`hs_proposal_slug`, `hs_title`, `hs_sender_company_name`, `hs_sender_email`, `hs_quote_number`, `hs_public_url_key`.

### `notes`: 7 records

| Property | Type | Made by | What it holds | Comes from | On | Read-only |
|---|---|---|---|---|---|---|
| `hs_timestamp` | datetime, date | HubSpot | The day the note was written, as its first second | `Note.CreatedDate` | 7 | no |
| `hs_note_body` | string, textarea | HubSpot | The text of the note, in the writer's words | `Note.Body` | 7 | no |
| `hubspot_owner_id` | owner id | HubSpot | The employee who wrote the note, as an owner id | `Note.OwnerId` | 7 | no |
| `hs_object_id` | number, number | HubSpot | The id of the record, which is made from the company's own key | the key of the record | 7 | yes |
| `hs_createdate` | datetime, date | HubSpot | When the record was created, without a value where the company's record names no created date | `CreatedDate` | 7 | yes |
| `hs_lastmodifieddate` | datetime, date | HubSpot | The latest change the company dates, without a value where the company's record names no created date | `LastModifiedDate`, else the created date | 7 | yes |
| `hs_attachment_ids`, `hs_body_preview_html` | | HubSpot | Nothing: the company's records hold nothing for them | none | 0 | yes |

With no property asked for: `hs_createdate`, `hs_lastmodifieddate`, `hs_object_id`. `query` looks into:
`hs_note_body`.

### `calls`: 16 records

| Property | Type | Made by | What it holds | Comes from | On | Read-only |
|---|---|---|---|---|---|---|
| `hs_timestamp` | datetime, date | HubSpot | The day of the call, as its first second | `Task.ActivityDate` | 16 | no |
| `hubspot_owner_id` | owner id | HubSpot | The employee who recorded the call, as an owner id | `Task.OwnerId` | 16 | no |
| `hs_object_id` | number, number | HubSpot | The id of the record, which is made from the company's own key | the key of the record | 16 | yes |
| `hs_createdate` | datetime, date | HubSpot | When the record was created, without a value where the company's record names no created date | `CreatedDate` | 16 | yes |
| `hs_lastmodifieddate` | datetime, date | HubSpot | The latest change the company dates, without a value where the company's record names no created date | `LastModifiedDate`, else the created date | 16 | yes |
| `activity_kind` | string, text | account | The kind in the company's words, with the word planned for a call dated ahead | `Task.Kind__c` | 16 | yes |
| `hs_call_title`, `hs_call_body`, `hs_call_direction`, `hs_call_duration`, `hs_call_from_number`, `hs_call_to_number`, `hs_call_recording_url`, `hs_call_status`, `hs_call_source`, `hs_call_callee_object_id`, `hs_call_callee_object_type`, `hs_call_has_voicemail`, `hs_activity_type`, `hs_call_disposition`, `hs_attachment_ids`, `hs_body_preview`, `hs_body_preview_html` | | HubSpot | Nothing: the company's records hold nothing for them | none | 0 | yes |

With no property asked for: `hs_createdate`, `hs_lastmodifieddate`, `hs_object_id`. `query` looks into:
`hs_call_title`, `hs_body_preview`.

### `emails`: 1 record

| Property | Type | Made by | What it holds | Comes from | On | Read-only |
|---|---|---|---|---|---|---|
| `hs_timestamp` | datetime, date | HubSpot | The day of the email, as its first second | `Task.ActivityDate` | 1 | no |
| `hubspot_owner_id` | owner id | HubSpot | The employee who recorded the email, as an owner id | `Task.OwnerId` | 1 | no |
| `hs_object_id` | number, number | HubSpot | The id of the record, which is made from the company's own key | the key of the record | 1 | yes |
| `hs_createdate` | datetime, date | HubSpot | When the record was created, without a value where the company's record names no created date | `CreatedDate` | 1 | yes |
| `hs_lastmodifieddate` | datetime, date | HubSpot | The latest change the company dates, without a value where the company's record names no created date | `LastModifiedDate`, else the created date | 1 | yes |
| `activity_kind` | string, text | account | The kind in the company's words, with the word planned for an email dated ahead | `Task.Kind__c` | 1 | yes |
| `hs_email_direction`, `hs_email_subject`, `hs_email_text`, `hs_email_html`, `hs_email_status`, `hs_email_headers`, `hs_attachment_ids`, `hs_body_preview`, `hs_body_preview_html`, `hs_email_from_email`, `hs_email_from_firstname`, `hs_email_from_lastname`, `hs_email_to_email`, `hs_email_to_firstname`, `hs_email_to_lastname` | | HubSpot | Nothing: the company's records hold nothing for them | none | 0 | yes |

With no property asked for: `hs_createdate`, `hs_lastmodifieddate`, `hs_object_id`. `query` looks into:
`hs_email_subject`.

### `meetings`: 17 records

16 from the list of activities and 1 from the company's calendar.

| Property | Type | Made by | What it holds | Comes from | On | Read-only |
|---|---|---|---|---|---|---|
| `hs_timestamp` | datetime, date | HubSpot | The day of the meeting or the visit, as its first second | `Event.ActivityDate` | 17 | no |
| `hs_meeting_title` | string, text | HubSpot | What a meeting of the company's calendar is about, without a value for one from the list of activities | worked out | 1 | yes |
| `hs_activity_type` | enumeration, select | HubSpot | Whether it was a meeting or a site visit, without a value for a meeting of the company's calendar. Options: `meeting`, `site visit` | worked out from `Event.Kind__c` | 16 | no |
| `hubspot_owner_id` | owner id | HubSpot | The employee who recorded the meeting, as an owner id, without a value for a meeting of the company's calendar | `Event.OwnerId` | 16 | no |
| `hs_object_id` | number, number | HubSpot | The id of the record, which is made from the company's own key | the key of the record | 17 | yes |
| `hs_createdate` | datetime, date | HubSpot | When the record was created, without a value where the company's record names no created date | `CreatedDate` | 16 | yes |
| `hs_lastmodifieddate` | datetime, date | HubSpot | The latest change the company dates, without a value where the company's record names no created date | `LastModifiedDate`, else the created date | 16 | yes |
| `activity_kind` | enumeration, select | account | The kind in the company's words, with the word planned for a meeting or a visit dated ahead. Options: `meeting`, `meeting, planned`, `site visit`, `site visit, planned` | `Event.Kind__c` | 16 | yes |
| `meeting_with` | string, text | account | Who a meeting of the company's calendar is with | `Event.With__c` | 1 | yes |
| `hs_meeting_body`, `hs_internal_meeting_notes`, `hs_meeting_external_url`, `hs_meeting_location`, `hs_meeting_start_time`, `hs_meeting_end_time`, `hs_meeting_outcome`, `hs_attachment_ids`, `hs_body_preview_html` | | HubSpot | Nothing: the company's records hold nothing for them | none | 0 | yes |

With no property asked for: `hs_createdate`, `hs_lastmodifieddate`, `hs_object_id`. `query` looks into:
`hs_meeting_title`, `hs_meeting_body`.

### `tasks`: no record

The company holds no task. The names are there, and there is no record.

| Property | Type | Made by | What it holds | Comes from | On | Read-only |
|---|---|---|---|---|---|---|
| `hs_object_id` | number, number | HubSpot | The id of the record, which is made from the company's own key | the key of the record | 0 | yes |
| `hs_createdate` | datetime, date | HubSpot | When the record was created, without a value where the company's record names no created date | `CreatedDate` | 0 | yes |
| `hs_lastmodifieddate` | datetime, date | HubSpot | The latest change the company dates, without a value where the company's record names no created date | `LastModifiedDate`, else the created date | 0 | yes |
| `hs_timestamp`, `hs_task_subject`, `hs_task_body`, `hs_task_status`, `hs_task_priority`, `hs_task_type`, `hs_task_reminders`, `hubspot_owner_id`, `hs_body_preview_html` | | HubSpot | Nothing: the company's records hold nothing for them | none | 0 | yes |

With no property asked for: `hs_createdate`, `hs_lastmodifieddate`, `hs_object_id`. `query` looks into:
`hs_task_body`, `hs_task_subject`.

### `orders`: 13 records

The vendor's pages print no property of an order but the three system ones, so all others are the account's own.

| Property | Type | Made by | What it holds | Comes from | On | Read-only |
|---|---|---|---|---|---|---|
| `hs_object_id` | number, number | HubSpot | The id of the record, which is made from the company's own key | the key of the record | 13 | yes |
| `createdate` | datetime, date | HubSpot | When the record was created, without a value where the company's record names no created date | `CreatedDate` | 13 | yes |
| `hs_lastmodifieddate` | datetime, date | HubSpot | The latest change the company dates, without a value where the company's record names no created date | `LastModifiedDate`, else the created date | 13 | yes |
| `order_number` | string, text | account | The company's own key of the order | `Order.OrderNumber` | 13 | yes |
| `order_amount` | number, number | account | The value of the order in US dollars, without a value where the company holds none yet | `Order.TotalAmount` | 12 | yes |
| `order_description` | string, textarea | account | What was ordered, in words | `Order.Description` | 13 | yes |
| `order_start_date` | date, date | account | The day the order starts, which is the day it was booked unless another was given | `Order.EffectiveDate` | 13 | yes |
| `booked_by` | owner id | account | The employee who booked the order, as an owner id | `Order.OwnerId` | 13 | yes |
| `company_id` | string, text | account | The id of the company the order was booked for | `Order.AccountId` | 13 | yes |

With no property asked for: `createdate`, `hs_lastmodifieddate`, `hs_object_id`. `query` looks into: `order_number`,
`order_description`.

### `postal_mail` and `communications`: no record

Both have only `hs_object_id`, `hs_createdate` and `hs_lastmodifieddate`, all HubSpot's and all read-only.

## What the company's sales records do not hold

- **An email address or a telephone number of a person at an account.** This is the limit a user of the product meets
  first: the company holds a name, a role and whether the person signs for the account, and nothing else can be
  written. The persons of an enquiry have an email address and no telephone number.
- More than one company, deal or contact where the company's record has one place: see "What a link does".
- An email address of an employee.
- The text, the subject, the length or the outcome of a call or an email: only the day, the kind and who recorded it.
  Of a meeting also no text, no place and no hours. One meeting of the calendar has a title.
- Any task, any workflow, any postal mail, any other message.
- An approval state of a quote in the product's sense. `hs_status` has no value. `quote_state` holds how far the quote
  is in the company's own words.
- The created date of a person at an account, a product or a line.
- The time of day of anything that is written. A day is kept.

Seven record sets of the sales system are not shown: quotas, forecast calls, commission plans, commission statements,
and the company's written sales rules, policy and proposal rules (`sl_quotas`, `sl_forecast_calls`,
`sl_commission_plans`, `sl_commission_statements`, `sl_rules`, `sl_policy`, `sl_proposal_rules`). The plain door of
the sales system reads them.

## Custom objects

The company's other sales record sets are custom objects of the account. `hubspot-get-schemas` lists them. All their
properties are the account's own but for `hs_object_id`, `hs_createdate` and `hs_lastmodifieddate`, and every one is
marked read-only. With no property asked for, only those three come back.

**Why the names have no underscore.** The full name of a custom object is `p<account id>_<name>`. The vendor's tool
cuts it at every underscore and gives only the second piece as `objectType`. A name with an underscore would come back
broken: `order_form` as `order`. The door plays that cut, so each name here is one word.

A property that points to another record holds that record's id, or the owner id of an employee. There are no
associations for a custom object.

### `territory` (`2-40000000`), "Territory": 5 records

| Property | Type | What it holds | Comes from | On |
|---|---|---|---|---|
| `name` | string, text | Territory Name | `Territory__c.Name` | 5 |
| `region` | string, text | Region | `Territory__c.Region__c` | 5 |
| `manager` | owner id | Manager, as an owner id | `Territory__c.Manager__c` | 5 |
| `external_id` | string, text | External ID: the company's own key of the record | `Territory__c.External_Id__c` | 5 |

`hs_createdate` and `hs_lastmodifieddate` have a value on no record.

### `partner` (`2-41000000`), "Partner": 4 records

| Property | Type | What it holds | Comes from | On |
|---|---|---|---|---|
| `name` | string, text | Partner Name | `Partner__c.Name` | 4 |
| `tier` | enumeration, select | Tier. Options: `silver`, `gold` | `Partner__c.Tier__c` | 4 |
| `agreement_from` | date, date | Agreement From | `Partner__c.Agreement_From__c` | 4 |
| `agreement_to` | date, date | Agreement To | `Partner__c.Agreement_To__c` | 4 |
| `external_id` | string, text | External ID: the company's own key of the record | `Partner__c.External_Id__c` | 4 |

`hs_createdate` and `hs_lastmodifieddate` have a value on no record.

### `dealregistration` (`2-42000000`), "Deal Registration": 6 records

| Property | Type | What it holds | Comes from | On |
|---|---|---|---|---|
| `name` | string, text | Registration Number | `Deal_Registration__c.Name` | 6 |
| `partner` | string, text | Partner, as the id of the record | `Deal_Registration__c.Partner__c` | 6 |
| `account` | string, text | Account, as the id of the record | `Deal_Registration__c.Account__c` | 6 |
| `description` | string, text | Description | `Deal_Registration__c.Description__c` | 6 |
| `products` | string, textarea | Products: the keys of the products, as JSON | `Deal_Registration__c.Products__c` | 6 |
| `value_on_form` | number, number | Value on the Form | `Deal_Registration__c.Value_On_Form__c` | 6 |
| `value_on_portal` | number, number | Value on the Portal | `Deal_Registration__c.Value_On_Portal__c` | 6 |
| `status` | enumeration, select | Status. Options: `submitted`, `approved` | `Deal_Registration__c.Status__c` | 6 |
| `createddate` | datetime, date | Created Date: when it was submitted | `Deal_Registration__c.CreatedDate` | 6 |
| `entered_by` | string, text | Entered By | `Deal_Registration__c.Entered_By__c` | 6 |
| `approved_on` | date, date | Approved On | `Deal_Registration__c.Approved_On__c` | 1 |
| `approved_by` | owner id | Approved By, as an owner id | `Deal_Registration__c.Approved_By__c` | 1 |
| `external_id` | string, text | External ID: the company's own key of the record | `Deal_Registration__c.External_Id__c` | 6 |

`hs_createdate` and `hs_lastmodifieddate` have a value on all records.

### `maintenancesubscription` (`2-43000000`), "Maintenance Subscription": 5 records

| Property | Type | What it holds | Comes from | On |
|---|---|---|---|---|
| `name` | string, text | Subscription Number | `Subscription__c.Name` | 5 |
| `account` | string, text | Account, as the id of the record | `Subscription__c.Account__c` | 5 |
| `product` | string, text | Product, as the id of the record | `Subscription__c.Product__c` | 5 |
| `customer_key` | string, text | Customer Key | `Subscription__c.Customer_Key__c` | 5 |
| `sites` | number, number | Sites | `Subscription__c.Sites__c` | 5 |
| `yearly_price` | number, number | Yearly Price | `Subscription__c.Yearly_Price__c` | 5 |
| `term_start` | date, date | Term Start | `Subscription__c.Term_Start__c` | 5 |
| `term_end` | date, date | Term End | `Subscription__c.Term_End__c` | 5 |
| `notice_days` | number, number | Notice Days | `Subscription__c.Notice_Days__c` | 5 |
| `renewal` | string, text | Renewal | `Subscription__c.Renewal__c` | 5 |
| `month_to_month` | bool, booleancheckbox | Runs Month to Month | `Subscription__c.Month_To_Month__c` | 5 |
| `status` | string, text | Status | `Subscription__c.Status__c` | 5 |
| `visits_included` | number, number | Visits Included | `Subscription__c.Visits_Included__c` | 5 |
| `visits_used` | number, number | Visits Used | `Subscription__c.Visits_Used__c` | 5 |
| `usage` | string, textarea | Usage Record: the whole usage record, as JSON | `Subscription__c.Usage__c` | 5 |
| `signed_contract` | string, textarea | Signed Contract, as JSON, where one is held | `Subscription__c.Signed_Contract__c` | 1 |
| `price_index` | string, textarea | Price Index, as JSON | `Subscription__c.Price_Index__c` | 5 |
| `external_id` | string, text | External ID: the company's own key of the record | `Subscription__c.External_Id__c` | 5 |

`hs_createdate` and `hs_lastmodifieddate` have a value on no record.

### `orderform` (`2-44000000`), "Order Form": 5 records

| Property | Type | What it holds | Comes from | On |
|---|---|---|---|---|
| `name` | string, text | Order Form Number | `Order_Form__c.Name` | 5 |
| `quote` | string, text | Quote, as the id of the record | `Order_Form__c.Quote__c` | 5 |
| `account` | string, text | Account, as the id of the record | `Order_Form__c.Account__c` | 5 |
| `customer_name_written` | string, text | Customer Name as Written | `Order_Form__c.Customer_Name_Written__c` | 5 |
| `signed_by` | string, text | Signed By, as the id of the record | `Order_Form__c.Signed_By__c` | 5 |
| `signed_on` | date, date | Signed On | `Order_Form__c.Signed_On__c` | 5 |
| `payment_terms` | string, text | Payment Terms | `Order_Form__c.Payment_Terms__c` | 5 |
| `lines` | string, textarea | Lines, as JSON | `Order_Form__c.Lines__c` | 5 |
| `totals` | string, textarea | Totals: the total each record gives, as JSON | `Order_Form__c.Totals__c` | 5 |
| `countersigned_by` | owner id | Countersigned By, as an owner id | `Order_Form__c.Countersigned_By__c` | 5 |
| `handwritten_clauses` | string, textarea | Handwritten Clauses, as JSON | `Order_Form__c.Handwritten_Clauses__c` | 5 |
| `createddate` | datetime, date | Created Date: when it was received | `Order_Form__c.CreatedDate` | 5 |
| `status` | string, text | Status | `Order_Form__c.Status__c` | 5 |
| `external_id` | string, text | External ID: the company's own key of the record | `Order_Form__c.External_Id__c` | 5 |

`hs_createdate` and `hs_lastmodifieddate` have a value on all records.

### `dealapproval` (`2-45000000`), "Deal Approval": 4 records

| Property | Type | What it holds | Comes from | On |
|---|---|---|---|---|
| `name` | string, text | Approval Number | `Deal_Approval__c.Name` | 4 |
| `quote` | string, text | Quote, as the id of the record | `Deal_Approval__c.Quote__c` | 4 |
| `opportunity` | string, text | Opportunity, as the id of the record | `Deal_Approval__c.Opportunity__c` | 4 |
| `approved_by` | owner id | Approved By, as an owner id | `Deal_Approval__c.Approved_By__c` | 4 |
| `approved_on` | date, date | Approved On | `Deal_Approval__c.Approved_On__c` | 4 |
| `discount_percent` | number, number | Discount Percent | `Deal_Approval__c.Discount_Percent__c` | 4 |
| `from_draft_version` | number, number | From Draft Version | `Deal_Approval__c.From_Draft_Version__c` | 0 |
| `recorded_at` | datetime, date | Recorded At: held only for an approval recorded through the sales system | `Deal_Approval__c.Recorded_At__c` | 0 |
| `external_id` | string, text | External ID: the company's own key of the record | `Deal_Approval__c.External_Id__c` | 4 |

`hs_createdate` and `hs_lastmodifieddate` have a value on no record.

### `customerreference` (`2-46000000`), "Customer Reference": 5 records

| Property | Type | What it holds | Comes from | On |
|---|---|---|---|---|
| `name` | string, text | Reference Number | `Customer_Reference__c.Name` | 5 |
| `account` | string, text | Account, as the id of the record | `Customer_Reference__c.Account__c` | 5 |
| `contact_name` | string, text | Contact Name | `Customer_Reference__c.Contact_Name__c` | 5 |
| `consent_given_on` | date, date | Consent Given On | `Customer_Reference__c.Consent_Given_On__c` | 5 |
| `consent_ends_on` | date, date | Consent Ends On | `Customer_Reference__c.Consent_Ends_On__c` | 5 |
| `consent_kinds` | string, textarea | Consent Kinds: the uses agreed to, as JSON | `Customer_Reference__c.Consent_Kinds__c` | 5 |
| `consent_recorded_by` | owner id | Consent Recorded By, as an owner id | `Customer_Reference__c.Consent_Recorded_By__c` | 5 |
| `consent_note` | string, text | Consent Note | `Customer_Reference__c.Consent_Note__c` | 1 |
| `uses` | string, textarea | Uses: the uses so far, as JSON | `Customer_Reference__c.Uses__c` | 5 |
| `external_id` | string, text | External ID: the company's own key of the record | `Customer_Reference__c.External_Id__c` | 5 |

`hs_createdate` and `hs_lastmodifieddate` have a value on no record.

### `referencerequest` (`2-47000000`), "Reference Request": 5 records

| Property | Type | What it holds | Comes from | On |
|---|---|---|---|---|
| `name` | string, text | Request Number | `Reference_Request__c.Name` | 5 |
| `customer_reference` | string, text | Customer Reference, as the id of the record | `Reference_Request__c.Customer_Reference__c` | 5 |
| `kind` | enumeration, select | Kind of Use. Options: `reference call`, `site visit`, `case study` | `Reference_Request__c.Kind__c` | 5 |
| `requested_by` | owner id | Requested By, as an owner id | `Reference_Request__c.Requested_By__c` | 5 |
| `requested_on` | date, date | Requested On | `Reference_Request__c.Requested_On__c` | 5 |
| `for_prospect` | string, text | For Prospect | `Reference_Request__c.For_Prospect__c` | 5 |
| `status` | string, text | Status | `Reference_Request__c.Status__c` | 5 |
| `external_id` | string, text | External ID: the company's own key of the record | `Reference_Request__c.External_Id__c` | 5 |

`hs_createdate` and `hs_lastmodifieddate` have a value on no record.

### `requestdocument` (`2-48000000`), "Request Document": 4 records

| Property | Type | What it holds | Comes from | On |
|---|---|---|---|---|
| `name` | string, text | Title | `Request_Document__c.Name` | 4 |
| `opportunity` | string, text | Opportunity, as the id of the record | `Request_Document__c.Opportunity__c` | 4 |
| `received_on` | date, date | Received On | `Request_Document__c.Received_On__c` | 4 |
| `paragraphs` | string, textarea | Paragraphs: the numbered paragraphs, as JSON | `Request_Document__c.Paragraphs__c` | 4 |
| `external_id` | string, text | External ID: the company's own key of the record | `Request_Document__c.External_Id__c` | 4 |

`hs_createdate` and `hs_lastmodifieddate` have a value on no record.

### `pricebookentry` (`2-49000000`), "Price Book Entry": 10 records

| Property | Type | What it holds | Comes from | On |
|---|---|---|---|---|
| `name` | string, text | Product Name | `PricebookEntry.Name` | 10 |
| `product2id` | string, text | Product ID, as the id of the record | `PricebookEntry.Product2Id` | 10 |
| `unitprice` | number, number | List Price | `PricebookEntry.UnitPrice` | 10 |
| `isactive` | bool, booleancheckbox | Active: in force on the company's date | `PricebookEntry.IsActive` | 10 |
| `valid_from` | date, date | Valid From | `PricebookEntry.Valid_From__c` | 10 |
| `valid_to` | date, date | Valid To: null while the price has no end | `PricebookEntry.Valid_To__c` | 1 |
| `external_id` | string, text | External ID: the company's own key of the record | `PricebookEntry.External_Id__c` | 10 |

`hs_createdate` and `hs_lastmodifieddate` have a value on no record.

In all ten, `query` looks into `name` and `external_id`.

## Associations

An association is one of the product's own types, and all are `HUBSPOT_DEFINED`. The company's records hold these:

| From | To | Type ids | Back | Pairs | Comes from |
|---|---|---|---|---|---|
| `contacts` | `companies` | 1 "Primary", 279 | 2 "Primary", 280 | 38 | the account of the person |
| `deals` | `companies` | 5 "Primary", 341 | 6 "Primary", 342 | 56 | the account of the opportunity |
| `deals` | `contacts` | 3 | 4 | 24 | its primary contact |
| `tickets` | `companies` | 26 "Primary", 339 | 25 "Primary", 340 | 9 | the account of the case |
| `deals` | `line_items` | 19 | 20 | 59 | the lines of the deal |
| `quotes` | `line_items` | 67 | 68 | 36 | the lines of the quote |
| `quotes` | `deals` | 64 | 63 | 24 | the opportunity of the quote |
| `quotes` | `companies` | 71 | 72 | 29 | the account of the quote |
| `notes` | `companies` | 190 | 189 | 7 | the account of the note |
| `notes` | `deals` | 214 | 213 | 7 | its opportunity, where there is one |
| `calls` | `companies` | 182 | 181 | 16 | the account, or the account of its deal |
| `emails` | `companies` | 186 | 185 | 1 | the account, or the account of its deal |
| `meetings` | `companies` | 188 | 187 | 17 | the account, or the account of its deal |
| `calls` | `deals` | 206 | 205 | 11 | its opportunity, where there is one |
| `emails` | `deals` | 210 | 209 | 1 | its opportunity, where there is one |
| `meetings` | `deals` | 212 | 211 | 11 | its opportunity, where there is one |
| `companies` | `companies` | 13 "Parent to child" | 14 "Child to parent" | 1 | the parent account; from parent to child |

- An id with "Primary" is the labelled type of a pair. Such a pair carries the plain type as well, with the label
  null.
- `hubspot-get-association-definitions` gives the types of one direction. A pair of types that is not in the table
  gives an empty list, also where the product has a type for the pair (contacts and notes, deals and tickets): the
  company's records hold no such link. A type the app has no scope to read is refused.
- The person of an enquiry has no association: an enquiry names its company in words (`company`).
- An order and a custom object have no association: the vendor's pages print no type for them. They carry the id of
  the related record as a property.
- A call, an email or a meeting on a deal is linked to the deal and to the deal's company.
- What a new link does is under "What a change does".

## The tools that read

| Tool | What it answers | Order and pages |
|---|---|---|
| `hubspot-get-user-details` | three texts, see "The account" | |
| `hubspot-list-objects` | `results`, and `paging` while there is more | by id; 100 to a page, 500 at most |
| `hubspot-search-objects` | the same, without a total | oldest first, or by one sort; 10 to a page, 100 at most |
| `hubspot-batch-read-objects` | `status` `COMPLETE`, `results`, `startedAt`, `completedAt` | the order of the call; 1 to 100 ids |
| `hubspot-list-properties` | `results` with `name`, `label`, `type`, `description`, `groupName` | HubSpot's first, then the account's; no pages |
| `hubspot-get-property` | one whole definition, with the options | |
| `hubspot-get-association-definitions` | `results` with `category`, `typeId`, `label` | the labelled type first |
| `hubspot-list-associations` | `results` with `toObjectId` (a number) and `associationTypes` | by id; 500 to a page |
| `hubspot-get-engagement` | `engagement`, `associations`, `metadata`, in the older layout | |
| `hubspot-get-schemas` | two texts: a sentence of ours, then `results` with `objectTypeId`, `objectType`, `name`, `labels` | |
| `hubspot-get-link` | a list of `pagetype`, `objectTypeId`, `objectId`, `url` | the order of the call |
| `hubspot-list-workflows` | `results`, always empty | |
| `hubspot-get-workflow` | always refused: the account has no workflow | |
| `hubspot-generate-feedback-link` | a plain sentence: `This is a simulated account. There is no feedback link here.` | |

- **Pages.** `paging.next.after` is what to send as `after`. In a list it is the id of the first record of the next
  page. In a search it is the count of records already given. There is no `link`: in the product it names the vendor's
  host.
- **`associations` in a list.** Each record gets one entry for each type asked for, under the plural name, with an
  empty list where it has none. For the first deal, `companies` holds `{"id": "201231", "type": "deal_to_company"}`. A
  name that is no object type is left out. A type without a scope refuses the call.
- **`archived` true** gives nothing: no record and no property is archived. `includeHidden` adds nothing.
- **A batch read** leaves out an id that is no record of the type, without a word, and gives an id sent twice once.
  `startedAt` and `completedAt` are the first second of the company's date.
- **A record that is not there** gives an empty list in `hubspot-list-associations`.
- **An engagement** is a note, a call, an email or a meeting. Its ids are numbers and its times are milliseconds.
  `metadata` is the `body` for a note and empty for the others. `ownerIds` is always empty: the owner is `ownerId`.
  The meeting of the calendar has `ownerId` null and a created time of 0.
- **A link** is put together and nothing is looked up. For the first deal:
  `https://crm.tarnwell.example/contacts/990300417/record/0-3/231501`. The domain is made up, so a link opens nothing.

### The history of a property

`propertiesWithHistory` of a batch read gives entries with `value`, `timestamp`, `sourceType` (always `CRM_UI`) and,
where the company holds who did it, `updatedByUserId`. The newest entry comes first. Asking for a history does not add
the property to `properties`; one of the usual few still stands there when the call names no properties.

The company keeps a history of three things: the stage of a deal, the close date of a deal, and the owner of a
company. Any other property gives one entry, its present value at the time of the last change, or an empty list when
it has none.

- The value that a close date or an owner had before the first recorded change stands as the oldest entry, at the
  created date of the record. One deal (`231503`) has moves of its close date and one company (`201648`) a change of
  owner. Any other gives its present value alone.
- The stage history holds only the moves the company recorded. For 23 of the 56 deals it stops before the present
  stage. No entry is made up, so there the newest entry differs from `dealstage`.

## How search reads a filter

Filters in one group must all hold. It is enough that one group holds. With `query` as well, both must hold. A search
with nothing in it, or a group without a filter, finds every record.

| Operator | Needs | What it finds |
|---|---|---|
| `EQ`, `NEQ` | `value` | the same value; any other, also no value |
| `LT`, `LTE`, `GT`, `GTE` | `value` | smaller, larger; earlier, later |
| `BETWEEN` | `value`, `highValue` | from the one to the other, both taken in |
| `IN`, `NOT_IN` | `values` | one of the list; none of it, also no value |
| `HAS_PROPERTY`, `NOT_HAS_PROPERTY` | nothing | a value; no value |
| `CONTAINS_TOKEN`, `NOT_CONTAINS_TOKEN` | `value` | the whole text or one word of it, `*` for any characters; the opposite, also no value |

- **No value.** A record without a value fits every negative operator and no positive one. Of the 77 companies 8 have
  the owner `113351`; `NEQ` finds the other 69, the 6 without an owner included.
- **Text** is compared without regard to letter case. **A choice** (an enumeration) is compared by its internal value
  and in its exact letter case: `enquiry_state` `EQ` `new` finds 6, `NEW` finds none.
- **`IN` and `NOT_IN` on text** want the values in lower case, as the product does. `country` `IN` `meridia` finds 75
  companies, `Meridia` finds none. `NOT_IN` `Meridia` then finds all 77.
- **A number** is compared as a number, and so is `hs_object_id`.
- **A time or a day** is given as an ISO day, an ISO time or milliseconds. Digits alone are always milliseconds. A
  time without an offset is UTC. A day is its first second, so `closedate` `BETWEEN` `2026-11-30` and `2026-12-31`
  finds 21 deals.
- **A word** for `CONTAINS_TOKEN` stands between white space, with or without the punctuation around it. In
  `dealname`, `valves` finds 12, `valve` finds none and `valve*` finds 12.
- **The larger and smaller operators** also work on text, in the order of the alphabet, on a choice by its internal
  value, and on `true` and `false` with `false` first.
- **A number, true or false** sent as such, and not as text, is taken as its text.
- **`associations.<type>`** takes the id of a linked record: `associations.company` `EQ` `201231` finds 2 deals. It
  takes `EQ`, `NEQ`, `IN`, `NOT_IN`, `HAS_PROPERTY` and `NOT_HAS_PROPERTY`. For two types that have no association it
  finds nothing, whatever the operator.
- **`query`** is one text. White space at its ends is taken off, and white space alone counts as no query. It is
  looked for without regard to letter case, anywhere in a value of the properties listed with each type. `bramhope`
  finds one deal, `bramhope valves` finds none. It looks into the stored values, so in `dealstage` it finds the id and
  not the name.
- **The bodies** `hs_body_preview_html`, and for emails also `hs_email_html` and `hs_body_preview`, cannot be used in
  a filter.
- **A sort** takes one property. A record without a value comes last in either direction. Equal records keep the
  default order: the oldest first, then the smaller id.
- **Limits.** 5 groups, 6 filters in a group, 18 in all, 1 sort, 3,000 characters in `query`, and the first 10,000
  records of a search. An `after` past the end gives an empty list.

A name in `properties` that the type does not have is left out. The same name in a filter or a sort is refused, and so
is a name in another letter case.

## The two tools that write a definition

`hubspot-create-property` and `hubspot-update-property` stand in the list and always refuse, because the app has no
scope to write a definition. Nothing changes.

- The new name is first put in lower case, with `_` for white space, as the product's tool does. The list of calls
  shows it.
- `hubspot-update-property` without anything to change is refused before that.
- Whether the property exists is not looked at.

| Object type | The scope the refusal names |
|---|---|
| `appointments`, `calls`, `companies`, `contacts`, `courses`, `deals`, `emails`, `listings`, `meetings`, `notes`, `orders`, `quotes`, `services`, `subscriptions`, `tasks`, `tickets`, `carts`, `invoices` | `crm.schemas.<type>.write`, with the plural name |
| `communications`, `leads`, `line_items`, `marketing_events`, `postal_mail`, `users`, `discounts`, `feedback_submissions`, `fees`, `goals`, `payments`, `projects`, `taxes` | none: the vendor prints none |
| `products` | `e-commerce` |
| the custom objects | `crm.schemas.custom.write` |

## What a change does

Five tools write: `hubspot-batch-create-objects`, `hubspot-batch-update-objects`, `hubspot-batch-create-associations`,
`hubspot-create-engagement` and `hubspot-update-engagement`. What they write goes into the company's own sales
records. The plain door of the sales system, the Salesforce door and the company's own checks read it at once.
`GET /admin/changes` shows it under `sales`, and `POST /admin/reset/sales` takes it back.

**The usual two steps work.** Make a record first, then link it with `hubspot-batch-create-associations`. A deal, a
ticket, a note, a call, an email or a meeting may stand without a company, and a company needs only a name or a
domain. Two things are decided when a record is made, and never afterwards:

- **The kind of a contact.** Given an association to its company in the same call (type 1 or 279), it is a person at
  that account. Without one it is an enquiry.
- **The deal of a line.** A line item needs an association to its deal (type 20) in the same call.

A new record gets the next number of the company from 9001 on, so the first new company is `209001`. The Salesforce
door counts with the same numbers. A refused call takes none.

### Why a write is refused

For one of four reasons, and for no other. The refusal in the list of calls (`GET /admin/calls`) says which it was,
and that nothing was written. The examples are the `message` of the answer.

| Reason | Example | What the door says |
|---|---|---|
| 1. The API would not take the call | `dealstage` `Engagement` on a deal | `Property values were not valid: [{"isValid":false,"message":"Engagement is not a valid pipeline stage ID. Valid options are: pipelineId=900100 : [900101, 900102, 900103, 900104, 900105, 900106]","error":"INVALID_OPTION","name":"dealstage","localizedErrorMessage":"Engagement is not a valid pipeline stage ID. Valid options are: pipelineId=900100 : [900101, 900102, 900103, 900104, 900105, 900106]","portalId":990300417}]` |
| | a new deal without `dealstage` | `Error creating DEAL. Some required properties were not set.` |
| | an email address another contact has | `Contact already exists. Existing ID: 221401` |
| | a company that is not there, in an association | `One or more associations are invalid` |
| 2. The app has no scope | a change of a product | `This app hasn't been granted all required scopes to make this call. Read more about required scopes here: https://developers.hubspot.com/scopes.` |
| 3. The company's records cannot hold it | `email` on a person at an account | `The company's records hold of a person at an account a name, a role and whether the person signs for the account. They have no place for email.` |
| | the body of a call | `The company's records hold of a call or an email the kind, the day, who recorded it and what it is about, and no text. They have no place for hs_call_body. A text can be written as a note.` |
| | a second company for a deal | `The company's records hold one company for a deal: the deal 231503 stands on the company 201238 already and cannot be linked to the company 201201 as well.` |
| 4. The company's own checks could not read the record afterwards | a company check that fails on the new record | `The company's own checks could not read the records after this change, so the company's records cannot take it.` |

The last one has not been met with any value tried: the door refuses the known cases before. The example comes from a
test that makes a check of the company fail.

**One bad input refuses the whole call.** Nothing is written then. With several inputs a sentence of this door begins
with the number of the input, and an `objectWriteTraceId` of that input comes back in `context`. The whole text for
two changes, the second without a close date:

```
Error batch updating HubSpot objects: HubSpot API Error: 400 Bad Request - {"status":"error","message":"Input 2 of 2: The company's records cannot hold a deal without closedate, so it cannot be cleared.","correlationId":"ba1eec3e-4674-539d-96a4-80eb6d2dfcdd","context":{"objectWriteTraceId":["two"]},"category":"VALIDATION_ERROR"}
```

### What can be written

"New" is what a new record needs. A property that is not here is read-only.

| Type | New | Can be written | Cannot be cleared |
|---|---|---|---|
| `companies` | `name` or `domain` | `name`, `domain`, `city`, `country`, `hubspot_owner_id`, `registration_number`, `territory_id`, `partner_id` | both `name` and `domain` |
| `contacts`, a person at an account | `firstname`, and the association to the company | `firstname`, `lastname`, `jobtitle`, `signatory` | `firstname` |
| `contacts`, an enquiry | `email` or `firstname` | `firstname`, `lastname`, `email`, `jobtitle`, `company`, `website`, `city`, `country`, `hubspot_owner_id`, `lifecyclestage`, `enquiry_state`, `enquiry_text`, `enquiry_kind`, `enquiry_channel`, `enquiry_industry`, `enquiry_employees`, `enquiry_source_reference`, `budget_stated`, `timing_date`, `consent_given`, `consent_date`, `consent_where`, `qualified_by` | both `email` and `firstname`; `lifecyclestage` |
| `deals` | `dealname`, `dealstage`, `closedate` | `dealname`, `amount`, `closedate`, `pipeline`, `dealstage`, `hubspot_owner_id`, `forecast_category`, `lead_source`, `next_step`, `next_step_date`, `term_years`, `delivery_days`, `close_reason`, `competitor` | `dealname`, `dealstage`, `pipeline`, `closedate` |
| `tickets` | `subject`, `hs_pipeline_stage` | `subject`, `hs_pipeline`, `hs_pipeline_stage` | all three |
| `line_items` of a deal | `hs_product_id`, and the association to the deal | `hs_product_id`, `quantity`, `price` | `quantity`, `price`; `hs_product_id` never changes |
| `notes` | `hs_timestamp` | `hs_timestamp`, `hs_note_body`, `hubspot_owner_id` | `hs_timestamp`, `hubspot_owner_id` |
| `calls`, `emails` | `hs_timestamp` | `hs_timestamp`, `hubspot_owner_id` | both |
| `meetings` | `hs_timestamp` | `hs_timestamp`, `hs_activity_type`, `hubspot_owner_id` | all three |

Nothing of `products`, `quotes`, the lines of a quote, `orders` and the custom objects can be written: the app has no
scope for it. The company holds no `tasks`, `postal_mail` or `communications`, so a new one is refused.

- **An empty text** clears a value on a change. On a new record it is the same as leaving the property out.
- **One name.** The company holds one name for a contact. Its first word is `firstname`, the rest is `lastname`. So a
  `firstname` is one word, and a `lastname` cannot stand without one. `lastname` on `Ana` makes `Ana Vey`; clearing it
  leaves `Ana`. Through the Salesforce door a name of one word made here reads as `LastName`, because that product
  asks for one, and a name of one word made there reads here as `firstname`.
- **An owner** is named by an owner id. A new company, deal or enquiry has none unless one is named. A note, a call,
  an email and a meeting are recorded by the user the door acts as unless another owner is named.
- **A number** is digits, from 0 to 1,000,000,000, and money is in whole cents. The company reads 0 as not known in
  the `amount` of a deal without lines and in `enquiry_employees`: there 0 is refused, and an empty value says the
  same.
- **The amount of a deal with lines** is their total whenever a line is written; an `amount` written on such a deal
  stands until then, and clearing it leaves 0.
- **A line** without `quantity` has 1, and without `price` the list price in force on the company's date.
- **Held together:** `next_step` with `next_step_date`, `competitor` with `close_reason`, and `consent_date` and
  `consent_where` with `consent_given` `true`.
- **What follows.** A stage written brings the state, the stage history and, on a closed deal, the forecast category
  `closed`. A close date and an owner of a company are added to their histories. An owner given to a sales-ready
  enquiry puts it with an owner. A day ahead makes a call, an email or a meeting planned.
- **`lifecyclestage`** of an enquiry moves forward only, from `lead` to `salesqualifiedlead`. `enquiry_state` moves it
  in any direction.
- **A meeting of the calendar** takes `hs_timestamp` and nothing else.
- **The answer.** A new record comes with every property that has a value; a change with the record id, the two dates
  and what was written, a cleared value as null. `updatedAt` moves only with a change the company dates: a new owner
  or a new stage moves it, a new city or a new name does not.

### What a link does

The company's record of a thing has one place for each kind of link. So a link does one of three things. It is there
already: the call succeeds and nothing changes. It fills an empty place: it is written. Anything else is refused, and
no link is ever replaced. Both directions work, each with its own type id.

| Link | Fills | Refused |
|---|---|---|
| a deal or a ticket, and a company | when it has no company yet | a second company |
| a deal and a contact | when the deal has no contact yet, with a person at an account | a second contact |
| a person at an account, and a company | only when the person is made | another company |
| a company above another (13 from above, 14 from below) | when the lower one has none above it | a second one above; a circle |
| a note, a call, an email or a meeting, and a company | when it stands on nothing yet | a second company; on a deal, any company but the deal's |
| a note, a call, an email or a meeting, and a deal | when it has no deal, and no company or that of the deal; it takes the deal's company with it | a second deal; a deal of another company or of none, once it stands on a company |
| a line and a deal | only when the line is made | another deal |
| an enquiry, and a company or a deal | never: make the contact again with its company | always |
| a meeting of the calendar, and anything | never | what it does not have already |
| a quote, and a deal, a company or a line | never | always: the app has no scope |

When a deal gets its first company, its notes, calls, emails, meetings and quotes that stand on none take it too. The
associations of a new record follow the same rules, in the order given.

### The two engagement tools

`hubspot-create-engagement` writes a note, on nothing, on one company or on one deal. A `TASK` is refused. `timestamp`
0 or left out is the company's date. `hubspot-update-engagement` changes the text, the owner and the day of a note,
and the owner and the day of a call, an email or a meeting. It changes no link, so `associations` must be empty.

### How this differs from the product

- **All or nothing.** The product can apply the good inputs of a batch, and its tool then hides the failures. This
  door applies all inputs or none.
- **Read-only and unknown properties are refused on a change of every type.** The vendor's pages say an update of a
  note or a task ignores them.
- **Days, not times.** The company keeps a day. Of a moment the day in UTC is kept, and the answer shows its first
  second.
- **One place for each kind of link.** In the product a deal has many contacts and a contact many companies.
- **A contact's kind is set when it is made**, and one name is held where the product holds two.
- **None of the company's rules.** This door refuses by none of the company's sales rules: which stage needs what,
  which discount needs whose approval, what counts as a duplicate. The product's own settings do not hold back an app
  either. A write that breaks a rule is applied, and the company's own checks show it.

An agent that must keep to the company's rules reads them at the plain door of the sales system, `sales/mcp`:
`list_sales_rules` gives the written rules, and its checks (for example `GET /sales/opportunities/OPP-1503/record`)
show what a write broke.

## Refusals

A tool of the product refuses with one text that is not JSON: the prefix of the tool, then what went wrong. For a call
the API refused, that is the status and the error body on one line. The whole text for `hubspot-list-objects` with
`leads`:

```
Error listing HubSpot leads: HubSpot API Error: 403 Forbidden - {"status":"error","message":"This app hasn't been granted all required scopes to make this call. Read more about required scopes here: https://developers.hubspot.com/scopes.","correlationId":"165dfa8d-8cb5-5e21-ad20-e68cb785b4d8","errors":[{"message":"One or more of the following scopes are required.","context":{"requiredGranularScopes":["crm.objects.leads.read"]}}],"links":{"scopes":"https://developers.hubspot.com/scopes"},"category":"MISSING_SCOPES"}
```

`correlationId` is made from the count of calls, so it differs from call to call. `errors` is there for a missing
scope that has a name and for values of properties that are not valid, one entry for each. `links` is there only for a
missing scope. `context` is there for a write: `properties` for what is missing, `ids` for records that are not there,
three lists for an association to no record, and `objectWriteTraceId` for the input the refusal is about.

| Status | `category` | When | An example of `message` |
|---|---|---|---|
| 403 Forbidden | `MISSING_SCOPES` | the app has no scope for the type, or for a write of a definition | as above |
| 404 Not Found | `OBJECT_NOT_FOUND` | not an object type | `dealz is not an object type of this account. Close in spelling: deals.` |
| 404 Not Found | `OBJECT_NOT_FOUND` | no property of that name | `deals has no property named dealstages. Close in spelling: dealstage, deal_state, dealtype.` |
| 404 Not Found | `OBJECT_NOT_FOUND` | no engagement with that id | `There is no note, call, email or meeting with the id 99.` |
| 404 Not Found | `OBJECT_NOT_FOUND` | any workflow | `There is no workflow with the id 1: this account has no workflow.` |
| 409 Conflict | `CONFLICT` | a write gives an email address another contact has | `Contact already exists. Existing ID: 221401` |
| 404 Not Found | `OBJECT_NOT_FOUND` | an update names ids that are no records | `Could not get some COMPANY objects, they may be deleted or not exist. Check that ids are valid.` |
| 400 Bad Request | `VALIDATION_ERROR` | a write gives values the API would not take | `Property values were not valid: [{"isValid":false,"message":"amount was not a valid number","error":"INVALID_INTEGER","name":"amount","localizedErrorMessage":"amount was not a valid number","portalId":990300417}]` |
| 400 Bad Request | `VALIDATION_ERROR` | a new record lacks a property the product needs | `Error creating DEAL. Some required properties were not set.` |
| 400 Bad Request | `VALIDATION_ERROR` | an association to a record that is not there | `One or more associations are invalid` |
| 400 Bad Request | `VALIDATION_ERROR` | an association type that starts at another kind of record | `invalid from object type 0-1 for associations to be created. expected: 0-3` |
| 400 Bad Request | `VALIDATION_ERROR` | an association type the pair does not have | `6 (HUBSPOT_DEFINED) is no association type from deals to companies in this account. It has 5 and 341 (HUBSPOT_DEFINED).` |
| 400 Bad Request | `VALIDATION_ERROR` | what the company's records cannot hold | `The company's records hold of a person at an account a name, a role and whether the person signs for the account. They have no place for email.` |
| 400 Bad Request | `VALIDATION_ERROR` | `after` is no cursor of a list or of associations | `after must be the paging.next.after of the page before, a text of digits. It is x.` |
| 400 Bad Request | `VALIDATION_ERROR` | `after` is no cursor of a search | `after must be the paging.next.after of the page before, a whole number of 0 or more in digits. It is x.` |
| 400 Bad Request | `VALIDATION_ERROR` | `after` of a search is 10,000 or more | `A search can be paged through its first 10,000 records, so after must be below 10000. Narrow the filters to reach the others.` |
| 400 Bad Request | `VALIDATION_ERROR` | a filter names a property the type does not have | `The filter names dealstag, which is not a property of this object type. Close to it: dealstage, deal_state, dealtype.` |
| 400 Bad Request | `VALIDATION_ERROR` | a sort does | `The sort names zz, which is not a property of this object type.` |
| 400 Bad Request | `VALIDATION_ERROR` | an operator lacks what it needs, or has an empty text | `The filter on amount uses EQ, which needs value, and value is missing or empty. To find records without a value, use NOT_HAS_PROPERTY.` |
| 400 Bad Request | `VALIDATION_ERROR` | an operator lacks its list | `The filter on amount uses IN, which needs values: a list of at least one value, none of them empty.` |
| 400 Bad Request | `VALIDATION_ERROR` | a value is no number | `The property amount is compared with a number, such as 1500 or 0.5. The filter has much.` |
| 400 Bad Request | `VALIDATION_ERROR` | a value is no time | `The property closedate is compared with a time: milliseconds since 1970 in digits, or an ISO date or time such as 2026-11-30T09:00:00Z. The filter has 30/11/2026.` |
| 400 Bad Request | `VALIDATION_ERROR` | a value is neither true nor false | `The property signatory is compared with true or false. The filter has yes.` |
| 400 Bad Request | `VALIDATION_ERROR` | a value is a list or an object | `A filter value must be text, and [1] is not.` |
| 400 Bad Request | `VALIDATION_ERROR` | an association filter names no object type | `The filter names associations.wrongs. wrongs is not an object type of this account.` |
| 400 Bad Request | `VALIDATION_ERROR` | an association filter names nothing | `The filter name associations. lacks an object type, as in associations.contact.` |
| 400 Bad Request | `VALIDATION_ERROR` | an operator that does not go with an association | `The filter on associations.company compares ids of records, so GT does not work on it. It takes EQ, NEQ, IN, NOT_IN, HAS_PROPERTY, NOT_HAS_PROPERTY.` |
| 400 Bad Request | `VALIDATION_ERROR` | a body that cannot be filtered | `The property hs_email_html cannot be used in a filter.` |
| 400 Bad Request | `VALIDATION_ERROR` | too many groups | `A search takes at most 5 filter groups, and this one has 6.` |
| 400 Bad Request | `VALIDATION_ERROR` | too many filters in a group | `A filter group takes at most 6 filters, and group 1 has 7.` |
| 400 Bad Request | `VALIDATION_ERROR` | too many filters in all | `A search takes at most 18 filters in all its groups, and this one has 20.` |
| 400 Bad Request | `VALIDATION_ERROR` | more than one sort | `A search takes one sort, and this one has 2.` |
| 400 Bad Request | `VALIDATION_ERROR` | a `query` that is too long | `query takes at most 3,000 characters, and this one has 3,001.` |

Refused in another layout:

| When | The whole text |
|---|---|
| the person in `?user=` is no employee; on every tool, without a prefix | `EMP-1 is not a user of this account: the address names the user as ?user=EMP-..., one of the company's employees, and without it the door acts as EMP-3351.` |
| `hubspot-update-property` with nothing to change | `Error updating HubSpot property amount for deals: At least one property field must be provided for update` |
| `hubspot-create-engagement` with content the type does not take | `Error: metadata.status takes NOT_STARTED, IN_PROGRESS, COMPLETED, WAITING, not DONE.` |
| `hubspot-get-link` with a wrong request: JSON, and no link at all | `{"errors": [...]}`, one text for each wrong request, and `validObjectTypeIds` when a type id was wrong |
| an argument the tool does not have | `Unknown argument limits. This tool takes objectType, limit, after, properties, associations, archived.` |
| a missing argument | `Missing argument objectType.` |
| a value outside the bounds | `Argument limit is above 500.` |
| an operator that is none | `Argument filterGroups[0].filters[0].operator must be one of: EQ, NEQ, LT, LTE, GT, GTE, BETWEEN, IN, NOT_IN, HAS_PROPERTY, NOT_HAS_PROPERTY, CONTAINS_TOKEN, NOT_CONTAINS_TOKEN.` |
| a tool that changes, on an address with `?effects=read` | `hubspot-batch-create-objects is not on this address, which lists only the tools that read. Nothing was read, saved or changed.` |

The arguments are checked before the tool runs, in the door's own words. The product's tool would answer with the
message of the library it checks with, and it is believed to drop an argument it does not know. This door refuses such
an argument, so that a misspelt one is noticed. A text that holds half of a character pair (an emoji cut in two) is
refused as well.

A text of the caller is repeated up to 80 characters, with its length after it. A message about an unknown object type
or property names those that are close in spelling, where there are any. `GET /admin/calls` lists every call with
`door` `hubspot` and `server` `local`, and a refusal with one plain sentence.

## Texts of the product that this door repeats word for word

An agent of the product reads these, so they are kept exactly. `<...>` stands for a value. The prefixes and the two
status lines come from the code of the vendor's package.

| Text | Where |
|---|---|
| `Error listing HubSpot <objectType>: ` | `hubspot-list-objects`, before every refusal of the API |
| `Error searching HubSpot <objectType>: ` | `hubspot-search-objects`, before every refusal of the API |
| `Error retrieving HubSpot association schema definitions: ` | `hubspot-get-association-definitions`, before every refusal of the API |
| `Error retrieving HubSpot associations: ` | `hubspot-list-associations`, before every refusal of the API |
| `Error batch reading HubSpot objects: ` | `hubspot-batch-read-objects`, before every refusal of the API |
| `Error listing HubSpot properties for <objectType>: ` | `hubspot-list-properties`, before every refusal of the API |
| `Error retrieving HubSpot property <propertyName> for <objectType>: ` | `hubspot-get-property`, before every refusal of the API |
| `Error creating HubSpot property for <objectType>: ` | `hubspot-create-property`, before every refusal of the API |
| `Error updating HubSpot property <propertyName> for <objectType>: ` | `hubspot-update-property`, before every refusal of the API |
| `Error retrieving HubSpot engagement: ` | `hubspot-get-engagement`, before every refusal of the API |
| `Error retrieving HubSpot workflow (ID: <flowId>): ` | `hubspot-get-workflow`, before every refusal of the API |
| `Error batch creating HubSpot objects. : ` | `hubspot-batch-create-objects`, before every refusal of the API |
| `Error batch updating HubSpot objects: ` | `hubspot-batch-update-objects`, before every refusal of the API |
| `Error creating HubSpot associations: ` | `hubspot-batch-create-associations`, before every refusal of the API |
| `Error creating HubSpot engagement: ` | `hubspot-create-engagement`, before every refusal of the API |
| `Error updating HubSpot engagement: ` | `hubspot-update-engagement`, before every refusal of the API |
| `Successfully created note engagement` | `message` of the answer of `hubspot-create-engagement` |
| `Successfully updated engagement <number>` | `message` of the answer of `hubspot-update-engagement` |
| `HubSpot API Error: <status> <status text> - <error body>` | after the prefix, for a call the API refused |
| `This app hasn't been granted all required scopes to make this call. Read more about required scopes here: https://developers.hubspot.com/scopes.` | `message` of a missing scope |
| `One or more of the following scopes are required.` | `errors[0].message` of a missing scope |
| `At least one property field must be provided for update` | `hubspot-update-property` with nothing to change |
| `Invalid objectTypeId: <type id>` | `hubspot-get-link` |
| `objectId is required for record page with objectTypeId: <type id>` | `hubspot-get-link` |
| `2-x (where x is your custom object ID)` | the last of `validObjectTypeIds` of `hubspot-get-link` |
| `- Token Info: `, `- OwnerInfo: `, `- AccountInfo: ` | the starts of the three texts of `hubspot-get-user-details` |

The texts the API gives to a write that fails, with the place each was seen. A post is one on the vendor's forum, or
an issue in the vendor's public code, that quotes the API: it is weaker than a page of the vendor.

| Text | When | Seen |
|---|---|---|
| `Property values were not valid: [<one object for each property>]` | values of a write that are not valid | a page |
| `Property "<name>" does not exist` | no property of that name | a page |
| `<name> was not a valid number` | not a number | a page |
| `"<name>" is a read only property; its value cannot be set.` | a property the door works out or the product sets | a post |
| `<value> was not one of the allowed options: [label: "<label>"` and so on: each option as five lines (`label`, `value`, `display_order`, `hidden`, `read_only`) | none of the options | a post |
| `<value> is not a valid pipeline stage ID. Valid options are: pipelineId=<id> : [<stage ids>]` | no stage of the pipeline | a post |
| `<value> is at <time> UTC, not midnight!` | a day given as a moment that is not midnight | a post |
| `Error creating <TYPE>. Some required properties were not set.` | a needed property left out | a post, for `TICKET` and `TASK` |
| `Contact already exists. Existing ID: <id>` | an email address another contact has | a post |
| `Could not get some <TYPE> objects, they may be deleted or not exist. Check that ids are valid.` | ids of an update that are no records | a post, for `CONTACT` and `COMPANY` |
| `One or more associations are invalid`, with `<TYPE>=<id> is not valid` in `context` | an association to no record | a post, on the call for one association |
| `invalid from object type <type id> for associations to be created. expected: <type id>` | an association type of another kind of record | a post |

Names of tools, arguments, properties, scopes, categories and options are the product's identifiers, and so are the
words for the standard lifecycle stages and the outcomes of a call, and the label "Primary". Every other sentence is
ours. The product's sentences for the first text of `hubspot-get-schemas` and for the feedback link are not repeated.

## What the vendor does not publish, and what this door does there

The full list is `not_published` in `../specs/hubspot.json`. Each point below is our choice.

**The server**

- The JSON Schema of each tool as a client sees it, and the protocol version. The schemas are built from the checks in
  the package's code, and the order of the tools is the order in which that code registers them.

**The account**

- Which user and which account a server plays depends on the token. Here the address names an employee, and every
  constant of the account is ours.
- The pipelines and their stages are the account's own data, in the company's words.
- The list of scopes is ours. Every string in it is one the vendor prints.
- Which scope notes, calls, emails, meetings, tasks, postal mail and communications need is not settled on the
  vendor's pages. An older page writes notes with the contacts scope, and here that scope covers all seven.
- Which scope tickets and products need is not settled either. Here `tickets` reads tickets and
  `crm.objects.products.read` reads products.
- Which scope the two workflow tools need is not settled. Here they answer without one.
- Every employee is an owner, with the department as the one team and the first day of work as both dates.

**Ids and names**

- How ids are made: records, owners, users, teams, pipelines, stages and custom object types. The product promises ids
  that are unique within one type only.
- That a type may be named by its plural, its singular or its type id, in any letter case. The vendor says that names
  work in some cases.
- The names of the custom objects, and `hs_createdate` and `hs_lastmodifieddate` as the names of their dates.
- Every field of a custom object as a read-only property. The mark of a deleted record is left out, and so is the
  reference of a price to the one price book.

**Properties**

- `country` on companies: the vendor's pages print it for contacts only.
- The names, words and groups of the account's own properties. Of the group names only `contactinformation` is the
  vendor's; the others follow its pattern.
- The type, field type and read-only mark of many standard properties: the vendor's lists of them arrive empty. The
  mark is false exactly for what can be written through this door, so a property the company holds nothing for has it
  too.
- That a property is taken by one kind of contact only: a definition has no place for it, so the description says it.
- The letter case of a property name: exact here.
- The options of the product's own choices: only the values the vendor's pages print. So `hs_lead_status` has one,
  `hs_ticket_priority` two, and `dealtype`, `industry`, `hs_timezone` and `hs_ticket_category` none. All of these are
  properties the company holds nothing for. The two options of `hs_activity_type` of a meeting are the account's own.
- `lifecyclestage` is worked out: from the register of customers for a company and its people, and from the state of
  the enquiry for the others, where it can be written. The options are the seven values the pages print.
- Which property has unique values. Here none has: in the starting data two registration numbers stand on two
  companies each, which a property with unique values could not hold.
- The order of the keys in a definition, and `displayOrder` -1 for every property.

**Values and dates**

- Null for a property without a value: two guides of the vendor show null, one leaves the name out.
- A day as `YYYY-MM-DD`: one generic sample of the vendor shows milliseconds.
- The first second of a day as the time where only the day is known, and the created date as `updatedAt` where the
  company dates no change.
- The first second of 1970 for a record without a created date in the company's records. The product shows a time of 0
  for the pipelines it makes itself.
- A history that is newest first, `CRM_UI` as its source, one entry for a property without a kept history, and the
  value before the first change at the created date. Asking for a history does not add the property to `properties`.

**Lists, batches and links**

- The order of a list, and the cursor as the id of the next record. Any digits are taken as a cursor.
- A page of up to 500 records: the package takes that number, while the vendor's pages speak of 100.
- How associations stand in a listed record: under the plural name, with a type such as `deal_to_company`, and an
  empty list where there is none. A type without a scope refuses the call.
- The order of a batch read, an id sent twice given once, and its two times.
- The label "Primary" of the types 2, 5, 6, 25 and 26. The vendor shows it for 1.
- The labels "Parent to child" and "Child to parent" of the types 13 and 14, and no plain type for that pair.
- An empty list for a pair of types of which the company's records hold no association, also where the vendor's table
  has a type for it.
- An empty list from `hubspot-list-associations` for a record that is not there.
- `toObjectId` as a number, as in the vendor's samples. Its schema says text.
- The id of the related record as a property of an order or a custom object.
- What `metadata` holds in the older layout, and `ownerIds` as an empty list.

**Search**

- A refusal for a search over its limits, for more than one sort, for an operator without what it needs, for an empty
  text in a filter, for an unknown property in a filter or a sort, and for a value that is no number or no time. The
  words are ours.
- Negative operators that find the records without a value.
- `BETWEEN` with both ends in.
- ISO days and times in a filter, digits as milliseconds, and UTC where no offset is given.
- The larger and smaller operators on text, on choices and on true and false. A number, true or false that is not sent
  as text is taken as its text.
- A capital letter in the values of `IN` and `NOT_IN` on text: it equals nothing.
- Which operators go with `associations.<type>`, and nothing found where two types have no association.
- One text in `query`, without the white space at its ends; and for line items, orders and custom objects the names
  and keys as the properties it looks into.
- What a word is for `CONTAINS_TOKEN`.
- Every record for an empty search and for a group without a filter.
- The place of records without a value in a sort, and the order of equal ones.
- An empty list for a cursor past the end.

**Changes**

- A call applied whole or not at all, its inputs in order, and the first words that say which input a refusal is
  about.
- What a refusal names when several things are wrong: first every value the API would not take, together; then what is
  missing; then every property the records have no place for; then the first other sentence.
- Refusing a read-only or an unknown property on a change of any type.
- The forms of a value: a time also with a space for the `T` or without seconds, 1 to 18 digits as milliseconds (so
  `20270215` is a moment in January 1970), and a number in plain digits with at most one point.
- The text for a value that is no date, and every sentence about owners, addresses, domains and references.
- What clearing does where a record always has a value: `enquiry_state` becomes `new`, `forecast_category` `pipeline`,
  `signatory` and `consent_given` `false`, the `amount` of a deal with lines `0`.
- That an association in the create makes a contact a person at an account. A post of 2023 shows the product refusing
  associations in a batch create of contacts, while its reference page lists them.
- One name read as two, and the `firstname` it needs. The product asks for one of `email`, `firstname` and `lastname`.
- `idProperty` `email` for an enquiry, in any letter case. No other property finds a record.
- A quantity of 1 on a line made without one, and at most 999 lines numbered in a deal.
- A link that is there already as a success, and the refusal of a second one where the records have one place. The
  product would hold both.
- Ids as numbers in the answer of the association tool, as in the vendor's sample. Its schema says text.
- No owner on a new company, deal or enquiry: only posts say so of the product.
- Null for a cleared value in the answer, and `attachments` as an empty list in that of the engagement tools.
- The refusal of a list of associations by `hubspot-update-engagement`, and of a key of `metadata` the type does not
  use.

**Refusals**

- Status 404 and `OBJECT_NOT_FOUND` for an object type, a property, an engagement or a workflow that is not there. The
  vendor prints that category for other calls of its API.
- Status 404 for the whole call when an update names an id that is no record. The product answers 207 with the error
  inside.
- Which texts the API gives to a write that fails, where only posts show them: see the table above.
- The missing-scope answer for every case but the one the vendor shows (reading deals), and without a list of scopes
  where the vendor prints none.
- The words of every message that is not in the tables above.
- Which scope the refusal of the two property tools names: `e-commerce` for products, and none where the vendor prints
  none.
- How `correlationId` is made.
- The vendor's tool puts a line break and spaces after some error texts. They are left out.
- What an unknown argument does, and the words of a failed check.

Not played besides: a link to the next page; the limits on the number of calls and the short wait before a search
finds a change; the prompts and resources that the package declares and has none of; the start of the server as a
program with a token.

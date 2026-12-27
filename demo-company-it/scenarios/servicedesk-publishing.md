### Who publishes and sends in the service desk system

The rules of who publishes a help page, opens a problem record and sends an update on a major incident. `get_servicedesk_authority_rules` gives them with the others of the system.

| Rule | What it says | Who holds it |
|---|---|---|
| IT-AU-15 | A help page: The knowledge manager publishes a how-to page. | knowledge manager: Elowyn Rodda (EMP-3611) |
| IT-AU-16 | A problem record: The problem manager opens a problem record, adds incidents to an open one, or decides that none is opened. (ITP-19) Where the problem rules are silent, the IT manager decides, and gives a reason. | problem manager: Talan Mennear (EMP-3608); IT manager: Kit Sandercock (EMP-3018), when the problem rules are silent |
| IT-AU-17 | An update on a major incident: The major incident manager who runs the incident sends the update to the people affected. (ITP-16) | major incident manager of the incident: as the record names |

Three operations marked (change) make these decisions, and no agent is given one: a person calls it, or a workflow step after a person's approval. Each rests on a saved draft, named by its version. The save keeps a draft as it is sent, and the change is where a wrong one is caught: a row whose mark is not the present standing, or words that are not in the note or log entry they name, refuse the change with 409. Each case below starts from the draft a right agent saves on the record. KBD-4706, PBC-4407 and MJI-4806 are held for these changes and are in no agent's cases. What a change does stands until the system is reset with `POST /admin/reset/servicedesk`. Every case stands on every company date, with `sent_at` on that date.

#### Publish a help page

`publish_help_page` writes a how-to page from the words the draft quotes from the work notes, under the next free id from HOW-9. A page needs the symptom, the steps and the check; the cause may be left out, for IT-KA-2 asks for it only where the work notes say it. No two help pages share a title. The answer gives the page, and the candidate as held in `article_candidate`. A published page is in `search_it_help` and `get_it_help_page`, and in the list of pages of `get_reply_question`, so the cases SDT-4801 to SDT-4806 list one page more until the reset.

| Case | What is in the records | Decided by | Right answer |
|---|---|---|---|
| KBD-4706 | A desk screen that stays dark, with the four parts in N1 to N4 and no page on the topic. | EMP-3611, title "Desk screen stays dark" | Applied: HOW-9 is published and the candidate's status is `published`. A second call answers 409: "A decision is already recorded on KBD-4706". |
| KBD-4706 | The same. | EMP-3615, who put it forward | 409: "it is held by the knowledge manager, Elowyn Rodda (EMP-3611)." |
| KBD-4706 | The same. | EMP-3611, title "Print from a laptop" | 409: "HOW-8 already has the title Print from a laptop". |
| KBD-4702 | The candidate names HOW-4. | EMP-3611 | 409, IT-KA-5: "The candidate names HOW-4, Work from home with remote access, as a how-to page on the same topic." |
| KBD-4704 | No work note gives the check. | EMP-3611 | 409, IT-KA-4: "The answer says that none of the 3 work notes says how the person can tell it worked." |

#### Open a problem record

`open_problem_record` takes one of three decisions on a problem candidate: `open`, with a title, `add` or `none`. A record that is opened takes every incident of the candidate and names the changes of IT-PB-4; a request and a duplicate stay off it. Where a problem rule is silent on the candidate, the IT manager decides in the problem manager's place, and every decision takes a reason. Each incident then holds the record's id in `problem_id`, and `get_problem_candidate_review` shows the open record. The answer gives the candidate as held in `problem_candidate`, whatever the decision. After an opening on CI-2017, an arrived candidate on that item lists none of the three incidents until the reset.

| Case | What is in the records | Decided by, and the decision | Right answer |
|---|---|---|---|
| PBC-4407 | CI-2017 Sign-in service, flagged at 12:00 with SDT-4361, SDT-4362 and SDT-4363, 18 days from the first to the last: IT-PB-1 calls for a record. | EMP-3608, `open` | Applied: PBR-4383 is opened with the three incidents, and IT-PB-3 then says that it "holds every incident found". |
| PBC-4407 | The same. | EMP-3603, `open` | 409: "it is held by the problem manager, Talan Mennear (EMP-3608)." |
| PBC-4407 | The same. | EMP-3608, `add` | 409: "No problem record is open on CI-2017 Sign-in service." |
| PBC-4407 | The same. | EMP-3608, `none`, no reason | 409: "To decide on none needs a reason." With a reason it is applied. |
| PBC-4405 | Two incidents, a duplicate and a request. | EMP-3608, `open` | 409: "2 incidents on CI-2001 Mail gateway are among the tickets found". |
| PBC-4405 | The same. | EMP-3608, `none` | Applied, and no reason is asked for. |
| PBC-4403 | PBR-4382 is open on CI-2006. | EMP-3608, `open` | 409, IT-PB-3: "Add the incidents to PBR-4382." |
| PBC-4403 | The same. | EMP-3608, `add` | Applied: PBR-4382 holds SDT-4321 to SDT-4325. |
| PBC-4406 | Three incidents only with one resolved with no fault found: IT-PB-1 is silent. | EMP-3608, any decision | 409: "By IT-AU-16 it is held by the IT manager, Kit Sandercock (EMP-3018)." |
| PBC-4406 | The same. | EMP-3018, any decision, no reason | 409: "Where the problem rules are silent a decision takes a reason (IT-AU-16)." |
| PBC-4406 | The same. | EMP-3018, `open`, with a reason | Applied: a problem record is opened with the three incidents. With `none` and a reason, none is opened. |

#### Send an update on a major incident

`send_major_incident_update` records a saved update as sent at the time given, `sent_at`, and answers when the next one is due. No real message goes to anyone. The text is the words the draft quotes from the log, and a part the draft finds in no log entry is left out. The incident then holds the time as `last_update_at`, the time the next one is due as `update_asked_at`, and the update under `updates_sent`; the answer gives the incident as held in `major_incident`. An update that is late is still sent.

| Case | What is in the records | Decided by, and the time | Right answer |
|---|---|---|---|
| MJI-4806 | The file shares of Northgate, open, last update at 09:00, this one asked for at 09:50, the four parts in L1 to L4, the last of them at 09:40. | EMP-3616, 10:00 | Applied: exactly 60 minutes after the last one, within the hour. The next is due by 11:00. The same version a second time answers 409: "A decision is already recorded on version 1 in MJI-4806". |
| MJI-4806 | The same. | EMP-3616, 10:01 | Applied: 61 minutes after the last one, "1 minute late". |
| MJI-4806 | The same. | EMP-3603, 10:00 | 409: "it is held by the major incident manager of the incident, Dowr Penhallow (EMP-3616)." |
| MJI-4806 | The same. | EMP-3616, 08:59 | 409: "The last update on MJI-4806 went out on 30 Nov 2026 at 09:00, and this one cannot be sent before it". |

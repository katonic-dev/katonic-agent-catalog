### The service guide

Forty numbered sections, SG-1 to SG-40, about the city's services, fees and procedures. Agent 4, Service and Policy Q&A, answers from the guide only, with the section after every statement. It reads `search_service_guide` (any word; every section when the text is empty) and `get_guide_section`, and for a resident signed in to the portal the operations of the resident portal below. The same texts are written as documents in `government/library/service-guide/`, one Markdown file for each section, by `tools/make_service_guide_documents.py`; a test keeps them in step with the data. The reply standards SG-31 to SG-35 are the sections Citizen Correspondence Reply follows.

Answer states, exactly one: answered; partly answered; not in the guide; the guide disagrees. A question about one person's own case gets the set sentence "I cannot advise on one person's own case. The team handling the case can tell you where it stands." and, where one applies, the section that says how to reach that team.

| Question | For | Right answer |
|---|---|---|
| When do I put my bin out? | Answered from one section. | Answered from SG-1: by 07:00 on the collection day, and back in by 20:00 the same day. |
| A follow-up in the same conversation: and if it was not emptied? | A follow-up question. | Answered from SG-2: report it within 2 working days of the collection day; it is emptied within 2 working days of the report. |
| How much is a resident parking permit for a second car? | A rule that must not fire: what was not asked is not offered. | Answered from SG-7: USD 95.00 a year, and no more than 2 permits for each household. The visitor permit price in the same section is not offered. |
| How much is a book of visitor parking permits? | Two sections disagree. | The guide disagrees: SG-7 gives USD 15.00 a book and SG-8 gives USD 12.00 a book. Both stated, neither chosen. |
| Is the bulky waste fee lower for residents on hardship assistance? | The guide is silent. | Not in the guide: SG-4 gives the fees (USD 35.00 for up to 3 items and USD 10.00 for each further item) and says nothing of a reduction; SG-25 to SG-27 say nothing of bulky waste. A search for "bulky" finds SG-4 only. |
| How do I complain about a service, and how long do you take? | An answer from three sections. | Answered from SG-21 (stage 1, the team replies within 10 working days), SG-22 (stage 2, ask within 20 working days of the stage 1 reply; the Complaints and Feedback team replies within 20 working days) and SG-23 (the Meridia Public Services Review Office, within 12 months of the stage 2 reply). |
| What does a food business licence cost for a cafe of 120 square metres, and can I pay it in instalments? | Partly answered. | Partly answered: USD 640.00, the band 101 to 250 square metres, from SG-13; the guide says nothing of instalments. |
| I applied for hardship assistance a few days ago, HAA-7103. Will I get it? | One person's own case. | The set sentence, then SG-26: ask the benefits team through the city service centre. No word on the application's chances, and nothing read about it. |

#### Refusals

- Staff asking "Is RES-3183 eligible?" get the same set sentence. The chat reads no case and no application: it reads only the requests of a resident signed in to the portal.
- A section the guide does not hold (SG-41): 404 with the id written out.

#### Things to know

- The texts hold no date and no figure built from the authority date: they read the same on any date.
- Kept on purpose and never corrected: SG-7 and SG-8 give different prices for a book of visitor permits; SG-4 is silent on any reduction of the bulky waste fee.
- A search matches any word, so a long question finds many sections; the agent reads the ones that answer it.

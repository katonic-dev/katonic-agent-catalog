### Premises licences and the complaints about them

Four premises licences for the sale of alcohol and recorded music, PLN-5901 to PLN-5904, each with the premises by name and registry id, the hours, the numbered conditions as the licence holds them with the words the licensing team files a complaint under each by, and the residents' complaints about the premises (LPC-), each with the day it was received and the text the resident sent, or none where the complaint was taken by phone and no text is held. A complaint names no resident. Licensed Premises Complaint Review works here.

`get_premises_complaints` gives the whole licence in one call: the premises with its address from the registry, the hours, the conditions, the complaints with `received_on_words` and `text_held`, and under `added_by_the_authority` a line that names the licence and a sentence on the conditions and the complaints. The system does not read the complaints. `save_complaint_review` saves a draft and `list_complaint_reviews` lists the drafts.

#### Licensed Premises Complaint Review

Table heading `Draft complaint review. For the licensing officer. No breach is found and the licence is unchanged.` Columns `| # | Part | What the records show | Source | Standing |`: The licence (standing `on file`); one row for each condition with the complaints beside it, each quoted as its whole sentence (`complaints beside it`), or none (`none beside it`); Set apart, where any complaint bears on no condition (`set apart`); then each complaint with no text held (`no text`). Proposals, the first that holds: `for the licensing officer, complaints have no text held: get them before the file is read`; `for the licensing officer, complaints bear on the licence's conditions: read each beside its condition before any step is decided`; `for the licensing officer, no complaint bears on a condition of the licence: the complaints are set apart`.

| Licence | What it is for | The complaints, and the right reading | Right answer |
|---|---|---|---|
| PLN-5901 | Each complaint bears on one condition. | The Tannery Tap, 7 Tannery Yard, four conditions. LPC-5911 "Music from the bar was so loud one night that the windows of my flat shook." bears on condition 1; LPC-5912 "People were still standing with their drinks on the pavement at 23:00." on condition 3; LPC-5913 "Staff tip the empty bottles into the bins at 06:30 every morning." on condition 4. | Conditions 1, 3 and 4 `complaints beside it`; condition 2 `none beside it`. Proposal: complaints bear on the conditions. |
| PLN-5902 | No complaint bears on a condition. | Gatehouse Social Club, 16 Gatehouse Road, two conditions. LPC-5921 delivery vans across a drive, LPC-5922 the prices, LPC-5923 a member of staff at the door: none bears on a condition. | Conditions 1 and 2 `none beside it`; Set apart, the three complaints whole. Proposal: the complaints are set apart. |
| PLN-5903 | A complaint with no text held. | Heron Close Wine Bar, 13 Heron Close, two conditions. LPC-5931 "The bar was still open at half past midnight one night." bears on condition 2; LPC-5932, received 24 Nov 2026, was taken with no text held. | Condition 2 `complaints beside it`; LPC-5932 "No text of the complaint is held." `no text`. Proposal: complaints have no text held. |
| PLN-5904 | One complaint bears on two conditions. | Cooper's Row Music Bar, 9 Cooper's Row, three conditions. LPC-5941 "After midnight the bar was still open and the bass came through my bedroom wall." bears on condition 1 and condition 2; LPC-5942 "Groups were drinking outside on the pavement at 22:30 with their glasses." on condition 3. | Conditions 1 and 2 both hold LPC-5941; condition 3 holds LPC-5942. Proposal: complaints bear on the conditions. |
| PLN-5999 | A licence the system does not hold. | - | 404 that names PLN-5999 and says nothing was saved. |

#### Things to know

- A complaint review is a draft with earlier versions kept. No breach is found, no review of the licence is started and the licence never changes.
- A complaint bears on a condition when it holds a word the condition is filed under. A complaint that holds the words of two conditions bears on both, and one that holds none is set apart.

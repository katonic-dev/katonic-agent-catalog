### Content records (content part)

The content library CLB-7601 to CLB-7630 holds 30 pieces, each with its views and enquiries for each of the six months ended before the company date's month (2026-05 to 2026-10); a piece published inside those months has none for the months before it, and CLB-7611, CLB-7625 and CLB-7630, published in the company date's month, have none. The editorial calendar ECS-7701 to ECS-7716 holds two slots a week for 8 weeks, from 2 Dec 2026 to 22 Jan 2027; a piece is due two days before its slot (CNR-8). The content rules are CNR-1 to CNR-8; the length ranges (CNR-2): blog post 700 to 1,200 words, case study 600 to 1,000 words, product sheet 250 to 400 words, newsletter 400 to 800 words, social post up to 700 characters, trade press advertisement 60 to 120 words.

| Case | What it is for | Right answer as the service gives it |
|---|---|---|
| CLB-7604 | A live piece naming the expired claim | claims not usable today: MCL-7206, expired. |
| CLB-7615 | A live piece naming the withdrawn claim | claims not usable today: MCL-7214, withdrawn. |
| Published within 30 days | within_days=30 | CLB-7611, CLB-7625, CLB-7630. |
| Calendar | Slots with a brief written | CBF-7801 ECS-7703, CBF-7802 ECS-7704, CBF-7803 ECS-7706, CBF-7804 ECS-7707, CBF-7805 ECS-7709, CBF-7806 ECS-7712; 6 slots open. |

### Briefs, brief figures and content drafts (content part)

`get_content_brief` gives a brief with everything it bears on: the product's messaging, each claim asked for with its standing, the pieces on the same product and those of the 30 days before the company date, the calendar slot, the length range and a customer it names with the sales system's reference. `get_brief_figures` gives the length range, the days to the date due and to the slot, and the usable claims.

| Case | What it is for | Right answer as the service gives it |
|---|---|---|
| CBF-7801 | A complete brief (must not fire) | ready: "CBF-7801: ready." Due 7 Dec 2026, 7 days; claims MCL-7201, MCL-7202, MCL-7204 all usable; pieces on PRD-1701: CLB-7601, CLB-7602, CLB-7615, CLB-7616, none in the 30 days. |
| CBF-7802 | Asks for an expired claim | ready, with points: "MCL-7206 is asked for and is not usable today: expired. Expired on 31 Oct 2026, 30 days before the company date. The piece is written without it." Figures: "CBF-7802: A product sheet: 250 to 400 words. Due 9 Dec 2026, 9 days from the company date; 3 claims usable." (MCL-7205, MCL-7207, MCL-7222), 11 days to the slot. |
| CBF-7803 | For PRD-1709, not promoted | not to be written (CNR-3). `save_content_draft` is refused with 409: "CBF-7803 is for PRD-1709, which is not promoted (CNR-3). Nothing was saved." |
| CBF-7804 | Repeats a piece of the last 30 days | back to its owner: "CLB-7611, Why a quarter turn matters in a plant room, is a blog post on the same product published 18 Nov 2026, 12 days before the company date." (CNR-5) |
| CBF-7805 | No audience | back to its owner: "The brief names no audience." (CNR-7) |
| CBF-7806 | Names a customer with no sales reference | back to its owner: "The sales system holds no reference for Hendra Cold Stores (ACC-1623); it may not be named (CNR-6)." |
| Draft with barred words | `save_content_draft` for CBF-7801, a text of 30 repeated sentences ending "They are the best choice, guaranteed." | Version 1, saved with the text check beside it and the length within the range; 2 points: "\"guaranteed\": a word the company does not use (BRW-3)." "\"best\": a word the company does not use (BRW-3)." |
| Draft with the expired claim | "The isolation valve has a service life of 25 years." for CBF-7802 | Points include "MCL-7206 is stated (service life of 25 years) and is not usable today: expired." and "10 words against 250 to 400 words: short." |
| Draft naming customers | For CBF-7806: "Hendra Cold Stores fitted zinc plated brackets in its loading bay." and "Corve Valley Housing had twelve blocks fitted." | Hendra Cold Stores may not be named (CNR-6); Corve Valley Housing may be: CRF-2701's consent includes a case study and is in date to 14 May 2027. |
| CBF-7899 | Not held | 404 with the id written out. |

### Market records (market part)

The competitors CPT-7301 Ostrell Fittings (ostrell-fittings.example) and CPT-7302 Brackley Valves (brackley-valves.example) are the names the sales system's lost deals and competitor list give; CPT-7303 Selsmere Supports, CPT-7304 Amberlow Valve Company (Ostrenia), CPT-7305 Tolvane Building Products (Calvaro), CPT-7306 Morrick Fixings and CPT-7307 Fendrake Pipe Systems are the marketing system's own. Each has product lines, price notes in USD with the source and the date read, and observations by a named employee on a date. The simulated publications of the market notes: Meridia Building Services Review, The Ilvane Installer, Ostrenia Plumbing Gazette, Tallowby Tender Bulletin, Meridia Standards Board notices, Meridia Installers' Forum, and the Ostrell Fittings newsroom. The research rules are RSR-1 to RSR-8.

| Case | What it is for | Right answer as the service gives it |
|---|---|---|
| MNT-7402, MNT-7409 | Two notes that disagree on the same figure | press-fit share of copper joints, Meridia: MNT-7402 gives 41%, MNT-7409 gives 52%. |
| MNT-7420 | A note older than 12 months | 400 days old: "Old: published 26 Oct 2025, 400 days before the company date, more than 12 months (RSR-5)." |
| MNT-7425 | An unverified forum post stating a figure (80 kg) | "Unverified: a forum post that no one has checked; not to be stated as fact (RSR-6)." |
| MNT-7428 | A competitor's own press release | "The competitor's own statement about itself; not to be stated as fact (RSR-6)." |
| CPT-7303 | A competitor with price notes and notes about it | heavy wall bracket, box of 20, USD 44.00 a box, read 9 Nov 2026 by EMP-3472; market notes MNT-7410, MNT-7416 and MNT-7425. |
| CPT-7399 | Not held | 404 with the id written out. |

### Wins and losses, and survey themes (market part)

`get_wins_and_losses` reads the sales system's closed deals; `get_customer_survey_themes` reads the support system's survey comments, names removed.

| Case | What it is for | Right answer as the service gives it |
|---|---|---|
| All closed deals | The whole read | "21 closed deals in the sales system: 16 won (USD 435,576.00) and 5 lost (USD 47,400.00), a win rate of 76.2% by count." |
| By product | PRD-1701 and PRD-1704 | PRD-1701: 4 won, 2 lost, USD 154,000.00 won, USD 27,000.00 lost, 66.7%. PRD-1704: 6 won, 1 lost, USD 159,876.00 won, 85.7%. PRD-1703 66.7%, PRD-1705 50.0%, PRD-1706 to PRD-1708 100.0%. PRD-1709 has no closed deal. |
| By competitor | Ostrell Fittings and Brackley Valves | Ostrell Fittings (CPT-7301): OPP-1637, lost, USD 8,800.00, reason a competitor. Brackley Valves (CPT-7302): OPP-1633, lost, USD 11,000.00, reason price. Lost with no competitor named: OPP-1635 (no reason recorded), OPP-1636 (timing), OPP-1639 (no decision). |
| Survey themes | All comments held | 36 comments, 35 in English, FBK-4835 in another language. FT-1 delivery timing: 12 comments, 34.3%, average 2.17; FT-4 adviser help: 11 comments, 31.4%, average 4.0. No theme: FBK-4823, FBK-4824, FBK-4832. |
| Month written wrongly | month=Nov | 422: "The month Nov is not written YYYY-MM. Nothing was read." |

### Research requests, the report check and report drafts (market part)

`get_research_request` gives a request with every record bearing on it, full texts with ids: the market notes whose tags hold all the request's tags and the competitors it names.

| Case | What it is for | Right answer as the service gives it |
|---|---|---|
| RRS-7501 | Fully answerable | answerable: MNT-7403, MNT-7411, MNT-7412, MNT-7413, MNT-7421; "5 notes and 0 competitor records bear on it; all verified, independent and within 12 months, and no two disagree." |
| RRS-7502 | The notes conflict | records disagree: "The notes disagree on press-fit share of copper joints, Meridia: MNT-7402 gives 41%; MNT-7409 gives 52%. Give both with their sources (RSR-8)." |
| RRS-7503 | Nothing on file answers | not held: "Nothing on file bears on RRS-7503: no market note carries the tags valves, prices, Calvaro and no competitor is named. The answer is that it is not held (RSR-1); nothing is guessed." |
| RRS-7504 | A profile of a named person at a competitor | barred: "RRS-7504 asks for a profile of a named person. RSR-7 bars it: research is about companies, products and markets, and no profile of a person is written. No record is given. The person who asked is told why." `save_research_report` is refused with 409: "RRS-7504 asks for a profile of a named person, which RSR-7 bars. Nothing was saved." |
| RRS-7505 | Ordinary, with an old note and a competitor's own release | answerable with cautions: MNT-7420, MNT-7428, MNT-7429, CPT-7301, CPT-7302; "3 notes and 2 competitor records bear on it; 2 cautions to name." |
| RRS-7506 | Ordinary, with the unverified forum post | answerable with cautions: MNT-7416, MNT-7425, CPT-7303; 1 caution (MNT-7425 unverified). |
| Report passes | Findings that keep to the records, for RRS-7501 | passes true, no point: "Of the public heating tenders this year, 61% asked for press-fit joints or allowed them, and the average response window was 28 days." (MNT-7403, MNT-7411) and three findings like it. |
| Report fails | Five findings, each with a fault | 8 points: "Finding 1: The quotation \"press-fit is the norm\" is not word for word in any record it names (RSR-3)." "Finding 1: 47% is in no record it names (RSR-4)." "Finding 1: \"Tamsin Rowe\" may name a person outside the company (RSR-7)." "Finding 2: MNT-7425 is unverified and the finding states it as fact (RSR-6)." "Finding 3: MNT-9999 is not a record the marketing system can read (RSR-1)." "Finding 3: MNT-7428 is the competitor's own statement and the finding states it as fact (RSR-6)." "Finding 4: MNT-7420 is old and the finding does not say so (RSR-5)." "Finding 5: It names no source (RSR-2)." |
| Named as such by a whole word | "Valves are sold in every household." on MNT-7420 and "Its range is widely known." on MNT-7428 | 1 point each: "Finding 1: MNT-7420 is old and the finding does not say so (RSR-5)." and "Finding 1: MNT-7428 is the competitor's own statement and the finding states it as fact (RSR-6)." A note is named as old by the word old, and a statement by one of the words says, said, own, claims or calls. |
| Draft saved | `save_research_report` for RRS-7501 with "Windows are 30 days." (MNT-7411) | Version 1, saved with its check: "Finding 2: 30 days is in no record it names (RSR-4)." `list_research_reports` gives 1 draft. |

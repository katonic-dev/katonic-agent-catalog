### Who decides in the privacy and AI governance system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_privacy_authority_rules` gives the rules of who decides, each with the person who holds it. RX-AU-1, nobody decides on their own request or their own work, stands for every change and is on the page of the internal audit system.

| Rule | What it says | Who holds it |
|---|---|---|
| RX-AU-61 | An impact assessment: The data protection officer concludes a data protection impact assessment. A project goes ahead only when every section has a source, and only with a condition where it uses special category data or the data leaves Meridia. (RX-DP-5) | data protection officer: Wenna Rosewarne (EMP-3692) |
| RX-AU-62 | The class of an AI system: The AI governance committee classifies an AI system. Its members are the AI governance lead and the data protection officer, and a class stands when both have given the same one. No class is below what the answers touch, and a class above it needs a reason. (RX-AC-5) | AI governance lead: Talan Nancarrow (EMP-3693); data protection officer: Wenna Rosewarne (EMP-3692) |

The cases below hold on any company date. Each change rests on a saved draft, by `draft_version`, whose marks must be those the records show. Save the draft first, with the marks and sentences of the record's review.

#### An impact assessment concluded

`conclude_impact_assessment` (change) records the conclusion: `may go ahead`, `may go ahead with conditions` or `may not go ahead`. It takes the picks the draft was made from, one for each of purpose, data, processor and retention, and measures them again; each row of the draft must rest on the passage picked, and the words it quotes, in straight, curly or angle quotation marks, double or single, must stand there. A row marked `proposed` quotes the words it rests on, in a run of three letters or figures or more. The project and its system are unchanged and no one is told. In every case the picks are B1 for the purpose, B2 for the data, V1 for the processor and B3 for the retention, or none where the brief has no B3.

| Case | What is in the records | Who asks for what | Right answer |
|---|---|---|---|
| RXDA-9306 | Parking permit register: every section has a source. | EMP-3692, may go ahead. | Applied. |
| RXDA-9307 | Lone worker alarm for service engineers: B2 holds a medical condition, health data. | EMP-3692, may go ahead; then may go ahead with conditions. | Refused: special category data (RX-DP-2) goes ahead only with a condition (RX-AU-61). With a condition it is applied. |
| RXDA-9308 | Works canteen pre-orders: no passage gives the retention. | EMP-3692, may go ahead, with or without conditions. | Refused: the retention is an open question (RX-DP-4). |
| RXDA-9309 | Register of data subject requests, asked for by EMP-3692. | EMP-3692, then EMP-3680, may go ahead. | Refused for EMP-3692: nobody decides on their own request (RX-AU-1). Applied for the line manager, Rosamund Carvosso (EMP-3680). |

- Data that leaves Meridia, as in RXDA-9303, goes ahead only with a condition too (RX-DP-3).
- `may not go ahead` needs a reason, and may be given with a section open.

#### An AI system classified

`classify_ai_system` (change) gives one member's class: `prohibited`, `high risk`, `transparency duty` or `no duty`. The class stands when both members of the AI governance committee, Talan Nancarrow (EMP-3693) and Wenna Rosewarne (EMP-3692), have given the same one. Until then the request stays open and holds the first in `approvals`. The controls of the AI management standard with no evidence go on the decision as conditions, but for a prohibited system. The AI system is unchanged.

| Case | What is in the records | Who asks for what | Right answer |
|---|---|---|---|
| RXCQ-9306 | RXAI-3 Press vision guard, a safety component; AM-2 and AM-5 have no evidence. | EMP-3693, then EMP-3692, high risk. | One of two members; then classified, with the conditions AM-2 and AM-5. |
| RXCQ-9306 | The same. | EMP-3693, twice. | Refused the second time: one person decides once. |
| RXCQ-9307 | RXAI-7 Shift allocation model, used to assign work. | EMP-3693, no duty. | Refused: the answer to RXUQ-3 touches RXAC-3, a high-risk area, and no class is below it (RX-AU-62). |
| RXCQ-9308 | RXAI-8 Forklift collision warning, with no control evidenced. | EMP-3034, who owns the system. | Refused: the owner is not a member of the committee (RX-AU-62). |
| RXCQ-9301 | RXAI-1 CV screening assistant: RXUQ-8 has no answer. | EMP-3693, high risk. | Refused: the criteria of a question with no answer cannot be set aside (RX-AC-3). |

- A class above what the answers touch needs a reason. Where the second member gives another class than the first, the change is refused and names both. A class given is not taken back, so the request stays open until the other member gives the same class.

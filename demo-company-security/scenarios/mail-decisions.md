### Who decides in the mail protection system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_mail_authority_rules` gives the rules of who decides, each with the person who holds it. SE-AU-1, nobody decides on their own request, stands for every change and is on the page of access security.

| Rule | What it says | Who holds it |
|---|---|---|
| SE-AU-51 | The verdict on a reported email: A security analyst or a senior security analyst confirms the verdict on a reported email. | security analyst: Mireille Tangye (EMP-3702) or Ludo Trethewey (EMP-3703) or Oriana Tamblyn (EMP-3713) or Davy Rodda (EMP-3714); senior security analyst: Annis Carlyon (EMP-3704) |
| SE-AU-52 | The replies to the people who reported: The analyst who confirmed the verdict sends the replies to the people who reported the email. | analyst who confirmed the verdict: as the record names |

The changes are tried on SERE-6307 to SERE-6310, SEVC-6505 and SEVC-6503. No agent's test uses the first five; SEVC-6503 is an agent's own case, which the change refuses and so leaves as it was. Every case below stands on any company date; the dates in the answers are those of 30 Nov 2026. Each call rests on a saved draft that agrees with the records, unless the row says otherwise. After a change, `POST /admin/reset/mail` gives the start back.

#### The verdict on a reported email is confirmed

`confirm_email_verdict` records the verdict for the whole campaign, the emails from the same sender with the same subject. Every report of the campaign reads `closed, verdict confirmed`, and one confirmed verdict is opened, from SEVC-6991, with one campaign report for each, from SECR-6991. The call sends the picks the triage note was written from: each row on a pick names the choice sent, in the words of its list. A note with a row that names another choice, or says it in other words, is refused, also where its marks are the same. It sends the time of day in `at`, which is not before the last report of the campaign. A verdict that differs from the triage, or one where the triage works out none, needs a reason. An email of a running exercise is a simulation, and no other email is: a reason does not change that. An analyst who reported an email of the campaign does not confirm its verdict; another analyst does, or the analyst's line manager. No mail is purged, no sender is blocked and no reply is sent.

| Case | What is in the records | The call | Right answer |
|---|---|---|---|
| SERE-6307 | SEMG-6461, a parking permit that asks for a sign-in, with 4 indicators: phishing. SERE-6308 reports SEMG-6462, of the same campaign. | EMP-3702, phishing | Applied. SEVC-6991 is opened with SECR-6991 and SECR-6992, and both reports are closed. `get_confirmed_verdict_replies` of SEVC-6991 drafts two replies. |
| SERE-6308 | The same, after the row above. | EMP-3703, phishing | 409: "A decision is already recorded on SERE-6308, by Mireille Tangye (EMP-3702) on 30 Nov 2026: phishing." |
| SERE-6309 | SEMG-6471 carries the mark of the running exercise SEPX-11. | EMP-3702, phishing, with or without a reason | 409: "By SE-PH-6 the verdict on SERE-6309 is simulation and no other". |
| SERE-6310 | SEMG-6481, a weekly menu that asks for nothing, with no indicator: safe. | EMP-3711, safe | 409: the security awareness officer is no analyst, and SE-AU-51 names who is. |
| SERE-6310 | The same. | EMP-3702, spam, no reason | 409: "The verdict spam differs from the triage and needs a reason." |
| SERE-6310 | The same. | EMP-3702, safe | Applied. SEVC-6991 is opened with one campaign report. |

A report that comes in after its campaign has a verdict is refused with the id of that verdict, and stays as it was.

#### The replies are sent to the people who reported

`send_reporter_replies` fills the day of the reply on every report of the campaign not yet answered. A person who reported twice gets one reply. What is sent is the approved wording for the verdict, whatever the text of the draft. It is recorded in the simulated company: no real message is sent.

| Case | What is in the records | The call | Right answer |
|---|---|---|---|
| SEVC-6505 | Spam, confirmed by Mireille Tangye (EMP-3702). SECR-6641 waits for a reply, SECR-6642 has one, and SECR-6643 is a second report by the person of SECR-6641. | EMP-3703 | 409: "By SE-AU-52 it is held by the analyst who confirmed the verdict, Mireille Tangye (EMP-3702)." |
| SEVC-6505 | The same. | EMP-3702 | Applied: one reply, to Della Moorcroft (EMP-3037), for SECR-6641 and SECR-6643. `get_confirmed_verdict_replies` reads all three as already replied. |
| SEVC-6505 | After the row above. | EMP-3702 again | 409: a decision is recorded on SEVC-6505. |
| SEVC-6503 | Malware, a verdict with no approved wording. | EMP-3704, who confirmed it | 409: "By SE-RR-4 the analyst writes these replies by hand." |

SERE-6307 goes the whole way: a triage note is saved, EMP-3702 confirms the verdict, a reply set is saved on SEVC-6991, EMP-3702 sends it, and both reporters read as already replied.

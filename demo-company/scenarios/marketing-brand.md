## Marketing (system: marketing)

The marketing system is the marketing team's own system, record sets starting `mk_`. It reads the register, the sales system's products, accounts, opportunities and customer references, the support system's tickets and survey comments and the legal system's IP register through the store, and changes none of them. Nothing in it publishes, posts, schedules, sends or exports anything, and nothing changes a budget or a consent record. Every save is a draft; there is no change operation. This section has nine parts: the brand, the market, the content, the campaigns, the audience, the launch part (what is checked, briefed and packed before a launch), the competitive part (answer visibility and battlecards), the channels part (paid media, channel variants and lifecycle email sequences) and the demand part (search queries and account signals).

Operations (73): `list_marketing_rules`, `get_brand_guide`, `list_brand_register`, `list_product_messaging`, `get_product_messaging`, `list_claims`, `get_claim`, `check_marketing_text`, `list_competitors`, `get_competitor`, `list_market_notes`, `get_wins_and_losses`, `get_customer_survey_themes`, `list_research_requests`, `get_research_request`, `check_research_report`, `list_research_reports`, `save_research_report`, `list_content_library`, `list_editorial_calendar`, `list_content_briefs`, `get_content_brief`, `get_brief_figures`, `list_content_drafts`, `save_content_draft`, `list_campaigns`, `get_campaign_totals`, `get_campaign`, `list_campaign_summaries`, `save_campaign_summary`, `list_audience_sources`, `get_audience_figures`, `list_audience_segments`, `get_audience_segment`, `count_audience_cohort`, `list_audience_cohorts`, `save_audience_cohort`, `get_content_trends`, `get_account_profile`, `list_draft_assets`, `get_draft_asset`, `save_asset_check`, `list_campaign_requests`, `get_campaign_request`, `save_campaign_brief`, `list_launches`, `get_launch`, `save_messaging_pack`, `list_tracked_questions`, `get_tracked_question`, `get_answer_visibility`, `save_visibility_report`, `list_battlecards`, `get_battlecard`, `save_battlecard_update`, `list_paid_campaigns`, `get_paid_campaign`, `save_paid_media_review`, `list_variant_channels`, `list_source_assets`, `get_source_asset`, `save_channel_variants`, `list_lifecycle_stages`, `list_sequence_requests`, `get_sequence_request`, `save_email_sequence`, `list_search_queries`, `get_search_query`, `get_search_content_review`, `save_search_content_plan`, `list_target_accounts`, `get_account_signals`, `save_account_signal_digest`.

Fourteen operations save, each a draft: `save_research_report`, `save_content_draft`, `save_campaign_summary`, `save_audience_cohort`, `save_asset_check`, `save_campaign_brief`, `save_messaging_pack`, `save_visibility_report`, `save_battlecard_update`, `save_paid_media_review`, `save_channel_variants`, `save_email_sequence`, `save_search_content_plan` and `save_account_signal_digest`. Two POSTs read only: `check_marketing_text` and `check_research_report`. Every other operation is a GET. Every figure on this page is one the service returns; percentages are to one decimal and the cost for each lead to two decimals, rounded half up. A count of profiles under 50 is never given as a number.

Staff added to the register: EMP-3470 Clemency Harbridge, marketing manager (G5, reports to the sales director EMP-3039 Saskia Brandreth); EMP-3471 Lysander Moult, content and communications executive (G3); EMP-3472 Marisa Thornalley, market research analyst (G3); all of Tarnwell Distribution (ENT-2), DEP-20 and CC-119. Claims are also approved by the register's own EMP-3028 Sorrel Haverly (quality manager), EMP-3046 Ronan Gilchrest (installation manager) and EMP-3054 Severin Hallam (service planning manager); the legal sign-off of MCL-7223 is by EMP-3441 Casimir Leathley.

### Brand guide and brand register (brand part)

`get_brand_guide` gives the rules BRW-1 to BRW-12 (BRW-3 the words the company does not use: guaranteed, guarantee, best, number one, world-class, leading, unbeatable, revolutionary, cheapest, never leaks, maintenance-free; BRW-6 the units read as figures; BRW-8 the UK spellings), the colours VIC-1 Tarnwell Slate #2F3E4C, VIC-2 Ferry Blue #1F6FA8, VIC-3 Brass #B8872E, VIC-4 Chalk #F4F1EA and VIC-5 Signal Red #C0392B, the logo files LGF-1 to LGF-4 as file names and rules, and the channels: blog post 1,200 words, case study 1,000 words, product sheet 400 words, newsletter 800 words, social post 700 characters, trade press advertisement 120 words. `list_brand_register` reads the dates and holder of each row the legal system's IP register holds from `lg_ip_rights`.

| Case | What it is for | Right answer as the service gives it |
|---|---|---|
| BNR-7105 | A domain renewing within 30 days, read from legal's IPR-4902 | renewal within 30 days: "Renewal due 20 Dec 2026, 20 days ahead, within 30 days." Holder Tarnwell Services (ENT-3); dates from "the legal system's IP register, IPR-4902". |
| BNR-7108 | A lapsed domain, held by marketing alone | lapsed: "The renewal date 2 Oct 2026 passed 59 days before the company date; lapsed." |
| BNR-7106 | A domain held by a person, read from legal's IPR-4904 | registered, 197 days to renewal; holder "Rhian Polgrean (EMP-3019), a person and not an entity of the group". |
| BNR-7104 | A trade name with no renewal date (IPR-4906) | no renewal date: "No renewal date is held." |
| BNR-7101 | The word mark (IPR-4901) | registered: "Renewal due 28 Feb 2027, 90 days ahead." |

### Product messaging and the claims register (brand part)

`list_claims` and `get_claim` (parameter `claim_id`, the MCP read) work out each claim's standing for the company date. 18 of the 24 claims are usable today. `get_product_messaging` takes a product id or a messaging id.

| Case | What it is for | Right answer as the service gives it |
|---|---|---|
| MCL-7206 | An expired claim still named by messaging (PMS-1703, proof point 2) | expired, not usable today: "Expired on 31 Oct 2026, 30 days before the company date." PMS-1703's points to look at: "Proof point 2, MCL-7206: expired. Expired on 31 Oct 2026, 30 days before the company date." |
| MCL-7214 | A withdrawn claim | withdrawn: "Withdrawn on 2 Jun 2026: an absolute claim that no test can support; BRW-3 bars the words." |
| MCL-7213 | A comparative claim with no legal sign-off | needs legal sign-off: "It names Ostrell Fittings, a competitor; no legal sign-off is recorded (BRW-7)." Legal sign-off: none recorded. |
| MCL-7208 | A claim whose figure differs from its source (PMS-1704, proof point 1) | approved and not usable today: "The claim states 120 kg; SRC-7257 records 100 kg." |
| MCL-7223 | A comparative claim with sign-off (must not fire) | approved, usable today; legal sign-off "Casimir Leathley (EMP-3441) on 16 Nov 2026". |
| MCL-7218, MCL-7224 | Claims waiting for approval | waiting for approval: "Waiting for approval since 6 Jul 2026; no approver is recorded." and "since 20 Nov 2026". |
| MCL-7216 | A customer claim resting on a sales reference | approved; source SRC-7265 names CRF-2701, Corve Valley Housing, consent to a reference call, a site visit and a case study until 14 May 2027; the contact is not given. |
| PMS-1709 | The product that is not promoted | promoted false: "PRD-1709 is not promoted. The product is discontinued and sold to existing customers only, from the price book's own list. Nothing is written to promote it." |
| PMS-1701 | Messaging with every proof point usable (must not fire) | "Every proof point names a claim usable today." |
| MCL-7299 | Not held | 404: "No claim with id MCL-7299. The marketing system holds no claim with that id. Nothing else was looked up and nothing was saved." |

### Text check (brand part)

`check_marketing_text` takes `text`, `channel` and, optionally, `product_id`. It reads only and saves nothing.

| Case | What it is for | Right answer as the service gives it |
|---|---|---|
| Every point | The text "The heavy wall bracket holds 120 kg per fixing and is zinc plated. It is the best bracket on the market, guaranteed for 25 years, in any color. Our isolation valve is rated to 20 bar, as is the legacy valve 15 mm. Brackets save 15% on site.", social post, PRD-1704 | Claims stated MCL-7207, MCL-7208 (not usable) and MCL-7209; figures not held 120 kg, 25 years, 15%; barred words guaranteed, best, color; PRD-1709 named; 240 characters, within. 9 points: "MCL-7208 is stated (120 kg per fixing) and is not usable today: its figure differs from its source." "120 kg is held by no usable claim (MCL-7208 holds it, its figure differs from its source)." "25 years is held by no usable claim (MCL-7206 holds it, expired)." "15% is held by no usable claim." "\"guaranteed\": a word the company does not use (BRW-3)." "\"best\": a word the company does not use (BRW-3)." "\"color\": not UK spelling; the company writes colour (BRW-8)." "PRD-1709 is not promoted (BRW-5); found: legacy valve 15 mm." "MCL-7207 is a claim for another product, not PRD-1704." |
| Clean | "Tarnwell press-fit elbows are rated to 16 bar working pressure, and each joint is made in under 10 seconds.", social post, PRD-1701 (must not fire) | Nothing to correct; 16 bar held by MCL-7201 and 10 seconds by MCL-7202; 107 characters, within. |
| Comparative | "Our elbows are fitted 30% faster than Ostrell Fittings' elbows.", trade press advertisement | 2 points: "MCL-7213 is stated (30% faster) and is not usable today: needs legal sign-off." "30% is held by no usable claim (MCL-7213 holds it, needs legal sign-off)." |
| On the limit | 700 characters, social post | "700 characters against the social post limit of 700 characters: within, exactly the limit." 701 characters is 1 over. |
| Refused | A channel not held (billboard) | 422: "No channel named billboard. Use one of: blog post, case study, product sheet, newsletter, social post, trade press advertisement. Nothing was checked." |

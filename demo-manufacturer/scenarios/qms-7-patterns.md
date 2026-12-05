### Repeat Non-Conformance Pattern List

Quality review areas QRA-7801 to QRA-7804, each with its work centres; QRA-7899 is not held. The specifications SPC-8221 to SPC-8225 and the non-conformance reports NCR-7811 to NCR-7841 are added beside the reports of Quality Non-Conformance Review; some record the supplier of the material, NCR-7814 falls the day before the window, and NCR-7831 names SPC-8299, which is not held, on purpose. `get_pattern_list` gives the whole case in one call; `get_pattern_rules` gives RN-1 to RN-5 and `list_review_areas` lists the areas.

| Rule | What is worked out |
|---|---|
| RN-1 | The reports raised at the area's work centres in the 90 days up to the company date; the first day counts. |
| RN-2 | By specification: three or more reports are a pattern; a specification not held cannot be told. |
| RN-3 | By work centre: four or more reports are a pattern. |
| RN-4 | By supplier, for reports that record one: three or more reports are a pattern. |
| RN-5 | The proposal: corrective actions to propose; otherwise cannot tell, records missing; otherwise no pattern over the counts. |

Table heading `Draft repeat non-conformance pattern list. For the quality manager. No corrective action opened.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `pattern`, `below the count`, `cannot tell`, `none`. Proposals, the first that applies: `for the quality manager, corrective actions to propose: patterns over the count`; `for the quality manager, cannot tell: records missing`; `for the quality manager, no pattern over the counts`. Saved with `save_pattern_list` (draft); `list_pattern_lists` lists the drafts; `get_review_area` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| QRA-7801 | a pattern by characteristic, by work centre and by supplier, with reports outside the window | 15 rows. characteristic SPC-8221 (RN-2) pattern: SPC-8221 shaft runout of ITM-2213 CP-65 drive shaft: 3 reports in the 90 days (NCR-7813 raised 1 Sep 2026, NCR-7812 raised 30 Oct 2026, NCR-7811 raised 20 Nov 2026), at or over the count of 3.; characteristic SPC-8299 (RN-2) cannot tell: NCR-7831 names the specification SPC-8299, which the QMS does not hold, so the characteristic cannot be told.; work centre WC-111 (RN-3) pattern: WC-111 CNC lathe cell: 6 reports in the 90 days (NCR-7813 raised 1 Sep 2026, NCR-8111 raised 18 Oct 2026, NCR-7812 raised 30 Oct 2026, NCR-7811 raised 20 Nov 2026, NCR-8101 raised 27 Nov 2026, NCR-8102 raised 28 Nov 2026), at or over the count of 4.; supplier SUP-3105 (RN-4) pattern: SUP-3105 Quarrendon Impellers: 3 reports in the 90 days (NCR-7823 raised 15 Oct 2026, NCR-7822 raised 12 Nov 2026, NCR-7821 raised 25 Nov 2026), at or over the count of 3. | for the quality manager, corrective actions to propose: patterns over the count |
| QRA-7802 | repeats under every count | 3 rows. Every row below the count | for the quality manager, no pattern over the counts |
| QRA-7803 | a report naming a specification the QMS does not hold | 4 rows. characteristic SPC-8299 (RN-2) cannot tell: NCR-7831 names the specification SPC-8299, which the QMS does not hold, so the characteristic cannot be told. | for the quality manager, cannot tell: records missing |
| QRA-7804 | an area with no report in the 90 days | 1 rows. Every row none | for the quality manager, no pattern over the counts |
| QRA-7899 | not held | `get_pattern_list` answers 404: "No quality review area with id QRA-7899. The QMS holds no quality review area with that id. Nothing else was looked up and nothing was saved." | nothing saved |

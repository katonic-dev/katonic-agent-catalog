### Material Compliance Declaration Gap List

Compliance scopes MCG-9001 to MCG-9003, each a set of finished items; MCG-9099 is not held. The restricted substance list RSL-9001 to RSL-9005, each substance with its limit in parts per million, and the substance declarations MDC-9011 to MDC-9036 held for the components, each from its supplier with the day it runs out and a result for each substance; no declaration is held for ITM-2212, MDC-9014 has run out, MDC-9033 reports cadmium over its limit, and MDC-9034 and MDC-9035 give no result for one substance, on purpose. The components come from the released bills of materials of the ERP. `get_declaration_gaps` gives the whole case in one call; `get_declaration_rules` gives MC-1 to MC-5, `list_restricted_substances` lists the substances and `list_declarations` the declarations.

| Rule | What is worked out |
|---|---|
| MC-1 | The components of a finished item are the lines of its released bill of materials. |
| MC-2 | A component with no declaration held is missing. |
| MC-3 | A declaration that ran out before the company date is expired. |
| MC-4 | A substance at or over its limit is failing; a substance with no result cannot be told. |
| MC-5 | The item takes its first gap: failing, expired, missing, cannot tell; else declared. The proposal follows. |

Table heading `Draft declaration gap list. For the quality manager. Nothing sent to a supplier.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `failing`, `expired`, `missing`, `cannot tell`, `declared`. Proposals, the first that applies: `for the quality manager, finished items with a declaration failing, expired or missing to follow up`; `for the quality manager, cannot tell: declarations incomplete`; `for the quality manager, every finished item declared`. Saved with `save_declaration_gap_list` (draft); `list_declaration_gap_lists` lists the drafts; `get_compliance_scope` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| MCG-9001 | a declaration expired and a component with none | 2 rows. item ITM-1001 (MC-5) expired: ITM-1001 CP-40 centrifugal pump, bill C: 7 components; expired: ITM-2204 Mechanical seal, 32 mm (MDC-9014, valid to 20 Nov 2026).; item ITM-1002 (MC-5) missing: ITM-1002 CP-65 centrifugal pump, bill B: 6 components; missing: ITM-2212 CP-65 impeller (no declaration held). | for the quality manager, finished items with a declaration failing, expired or missing to follow up |
| MCG-9002 | a substance over its limit and a result not given | 1 rows. item ITM-1003 (MC-5) failing: ITM-1003 GV-50 gate valve, bill A: 4 components; failing: ITM-2223 GV-50 stem seal ring (MDC-9033, cadmium 150 ppm, limit 100 ppm); cannot tell: ITM-2224 Handwheel, 200 mm (MDC-9034 gives no result for DEHP). | for the quality manager, finished items with a declaration failing, expired or missing to follow up |
| MCG-9003 | an incomplete declaration and an item fully declared | 2 rows. item ITM-2201 (MC-5) cannot tell: ITM-2201 CP-40 pump housing, bill D: 1 component; cannot tell: ITM-2312 Housing casting, CP-40, grey iron (MDC-9035 gives no result for hexavalent chromium). | for the quality manager, cannot tell: declarations incomplete |
| MCG-9099 | not held | `get_declaration_gaps` answers 404: "No compliance scope with id MCG-9099. The QMS holds no compliance scope with that id. Nothing else was looked up and nothing was saved." | nothing saved |

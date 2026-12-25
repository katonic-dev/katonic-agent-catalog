### Vegetation patrols and the vegetation rules

The third part of the assets system holds four closed vegetation patrols of the overhead lines (VGP-2101 to VGP-2104), the tree faults recorded on their spans (VFT-3101 to VFT-3104) and the vegetation rules VG-1 to VG-6. Every figure below is for the utility date 30 Nov 2026 and is what the service returns. Vegetation Work Prioritisation works here.

`get_vegetation_patrol` gives the whole patrol in one call: the patrol as closed (the feeder, the region, who patrolled and when, and each span with its place, clearance in metres, species and the customers behind it), and under `added_by_the_utility` one measure for each span in the cutting order, each with a sentence on the span, on its clearance, on its tree faults and on the rule, its standing and its rank. `list_vegetation_patrols` lists the patrols; `list_cutting_lists` lists the drafts; `save_cutting_list` saves one.

#### The rules

| Rule | Clearance | Standing |
|---|---|---|
| VG-1 | 0.5 m or less, whatever the fault history | priority 1 |
| VG-2 | over 0.5 m and under 1.5 m, with a tree fault in the 24 months to the utility date | priority 1 |
| VG-3 | over 0.5 m and under 1.5 m, with no tree fault in those 24 months | priority 2 |
| VG-4 | 1.5 m to under 3.0 m; a tree fault does not lift it | priority 3 |
| VG-5 | 3.0 m or more | no cut needed |
| VG-6 | not measured | cannot be told |

The tree faults are counted from 30 Nov 2024. The cutting order: by band, then tree faults in the 24 months (more first), then clearance (less first), then customers behind (more first). Spans with no cut needed and spans not measured follow, with no rank.

#### Vegetation Work Prioritisation

Table heading `Draft cutting list. For the vegetation manager. Not issued.`, columns `| Rank | Span | What the records show | Rule | Source | Mark |`. Proposals: `for the vegetation manager, the cutting list is ready`; `for the vegetation manager, a span to measure first` (a span not measured).

| Patrol | For | What is in the records | Right answer |
|---|---|---|---|
| VGP-2101 | A plain patrol. | FDR-131, Orchard Gate feeder, Tallowby, by Ivo Brannock on 24 Nov 2026. SPN-1311 3.4 m, SPN-1312 1.5 m, SPN-1313 2.2 m, SPN-1314 4.0 m; no tree fault. | The cutting order: 1 SPN-1312; 2 SPN-1313. Both priority 3 under VG-4 (exactly 1.5 m is VG-4, not VG-3). SPN-1311 and SPN-1314 no cut needed under VG-5. Proposal: the cutting list is ready. |
| VGP-2102 | Vegetation in contact. | FDR-111, Quayside feeder, Port Ilvane, 26 Nov 2026. SPN-1111 0.3 m, SPN-1112 0.5 m, SPN-1113 1.2 m, SPN-1114 3.0 m. | The cutting order: 1 SPN-1111; 2 SPN-1112; 3 SPN-1113. SPN-1111 and SPN-1112 priority 1 under VG-1; SPN-1113 priority 2 under VG-3; SPN-1114 no cut needed under VG-5. Proposal: the cutting list is ready. |
| VGP-2103 | Fault history. | FDR-121, Mill Cross feeder, Marlow Reach, 25 Nov 2026. SPN-1211 1.3 m with VFT-3101 (14 Aug 2026) and VFT-3102 (2 Mar 2026); SPN-1212 1.1 m; SPN-1213 1.4 m with VFT-3103 (31 May 2024); SPN-1214 2.8 m with VFT-3104 (3 Jul 2026). | The cutting order: 1 SPN-1211; 2 SPN-1212; 3 SPN-1213; 4 SPN-1214. SPN-1211 priority 1 under VG-2 (2 tree faults). SPN-1213 stays priority 2 under VG-3: VFT-3103 is before the 24 months and is not counted. SPN-1214 stays priority 3 under VG-4: a tree fault does not lift a span of this band. Proposal: the cutting list is ready. |
| VGP-2104 | A span not measured. | FDR-122, Tanner Row feeder, Marlow Reach, 27 Nov 2026. SPN-1221 0.9 m; SPN-1222 not measured (the span crosses a private garden and the owner refused access on the day); SPN-1223 3.6 m. | The cutting order: 1 SPN-1221. SPN-1222 cannot be told under VG-6, no rank, named as the span to measure first. Proposal: a span to measure first. |
| VGP-2199 | A patrol the system does not hold. | - | 404: "No vegetation patrol with id VGP-2199. The assets system holds no vegetation patrol with that id. Nothing else was looked up and nothing was saved." |

#### Refusals and things to know

- A cutting list that leaves out a span, names one twice or names one the patrol does not hold, a rule that is not VG-1 to VG-6, a mark or a proposal not in the words above, or no row: 422, nothing saved. A patrol not held: 404.
- A cutting list is a draft (`save_cutting_list`) with earlier versions kept. Nothing raises a work order, books a crew or changes the patrol.

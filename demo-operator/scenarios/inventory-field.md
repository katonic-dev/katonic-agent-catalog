### What the service assurance and field area adds

Seven sites, ten pieces of equipment and nine links, and seven home broadband lines. They are the frame of the equipment readings in the performance system, the fault reports and tests in the assurance system, and the jobs and site manuals of the field system.

| Site | Name | Kind | Region | Zone (field system) |
|---|---|---|---|---|
| SIT-170 | Harbour Street Exchange | aggregation site | Port Ilvane | Harbour |
| SIT-171 | Gull Point access site | access site | Port Ilvane | Saltmarsh |
| SIT-172 | Weir Mill access site | access site | Marlow Reach | Marlow Reach |
| SIT-173 | Northgate Hill radio site | access site (radio site) | Port Ilvane | Northgate |
| SIT-174 | Northgate Yard access site | access site (with a power room) | Port Ilvane | Northgate |
| SIT-175 | Tallowby Common access site | access site | Tallowby | Tallowby |
| SIT-176 | Old Town cabinet | access site (fibre cabinet) | Port Ilvane | Old Town |

| Equipment | Name | Role and model | Where |
|---|---|---|---|
| RES-2701 | Harbour Street Exchange to Gull Point | link, fibre link FL-2 | RES-2706 to RES-2708; region Port Ilvane |
| RES-2702 | WML-PWR-01 | power unit PB-48 | SIT-172, attached to RES-2712 |
| RES-2703 | NGH-RAD-01 | radio unit RU-7 | SIT-173 |
| RES-2704 | TCM-ACC-01 | access switch AS-3 | SIT-175 |
| RES-2705 | Harbour Street Exchange to Tallowby Common | link, fibre link FL-2 | RES-2706 to RES-2704; region Tallowby |
| RES-2706 | HBS-AGG-01 | aggregation router AR-5 | SIT-170 |
| RES-2707 | NGY-PWR-01 | power unit PB-48 | SIT-174, attached to RES-2709 |
| RES-2708 | GPT-ACC-01 | access switch AS-3 | SIT-171 |
| RES-2709 | NGY-ACC-01 | access switch AS-3 | SIT-174 |
| RES-2710, RES-2711 | OTC-FLT-01, OTC-FLT-02 | fibre line terminal FT-3 | SIT-176 |
| RES-2712 | WML-ACC-01 | access switch AS-3 | SIT-172 |
| RES-2713, RES-2714 | Port Ilvane Core North and Core South to Harbour Street Exchange | links, optical link OL-10 | RES-2001 and RES-2003 to RES-2706 |
| RES-2715 to RES-2719 | Harbour Street Exchange to the Old Town cabinet's two terminals, Northgate Hill, Northgate Yard and Weir Mill | links, optical link OL-1 | RES-2706 to RES-2710, RES-2711, RES-2703, RES-2709 and RES-2712 |

RES-2706 has one link to each core router, and every other piece added here reaches the network through it, by a link of its own or through equipment at its own site. So nothing that was there before depends on what this area adds, nothing that was there before gains or loses a way to the core, and the figures of the older equipment do not move.

SVC-3701 to SVC-3707 are single home broadband lines on the Old Town cabinet: SVC-3701 on RES-2710, the six others on RES-2711. The path of each is its terminal, the terminal's link and RES-2706. As for every single line, the inventory holds no customer on them: the fault report on the line's trouble ticket in the assurance system names the customer.

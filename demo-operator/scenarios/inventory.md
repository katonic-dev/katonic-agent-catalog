## Inventory (system: inventory)

The inventory holds the network and works out what depends on what. No agent of the first group has a case that lives in the inventory alone. Its figures are the ground the cases of the other systems stand on, so they are written here once.

### The network

Three regions: Port Ilvane (the core), Marlow Reach and Tallowby. Twelve sites, 17 pieces of equipment, 17 links, 18 services.

| Site | Name | Region | Kind | Equipment |
|---|---|---|---|---|
| SIT-101 | Port Ilvane Core North | Port Ilvane | core site | RES-2001 core router, RES-2002 log collection server |
| SIT-102 | Port Ilvane Core South | Port Ilvane | core site | RES-2003 core router |
| SIT-103 | Port Ilvane East Exchange | Port Ilvane | aggregation site | RES-2011 aggregation router |
| SIT-104 | Marlow Reach Exchange | Marlow Reach | aggregation site | RES-2021 aggregation router |
| SIT-105 | Tallowby Exchange | Tallowby | aggregation site | RES-2051 aggregation router |
| SIT-106 | Marlow Reach South Exchange | Marlow Reach | aggregation site | RES-2022 aggregation router |
| SIT-107 | Kestrel Hill radio site | Marlow Reach | access site (radio site) | RES-2041 access switch, RES-2042 radio unit |
| SIT-108 | Fenwick Lane cabinet | Marlow Reach | access site (fibre cabinet) | RES-2043 access switch, RES-2044 fibre line terminal |
| SIT-109 | Tallowby Down radio site | Tallowby | access site (radio site) | RES-2061 access switch, RES-2062 radio unit |
| SIT-110 | Orchard Road cabinet | Tallowby | access site (fibre cabinet) | RES-2063 fibre line terminal |
| SIT-111 | Lantern Wharf radio site | Port Ilvane | access site (radio site) | RES-2012 access switch, RES-2013 radio unit |
| SIT-112 | Saltmarsh Lane cabinet | Port Ilvane | access site (fibre cabinet) | RES-2014 fibre line terminal |

Models are invented and named by role: core router LR-9, aggregation router AR-4, access switch AS-2, radio unit RU-7, fibre line terminal FT-3, log collection server LS-2, optical link OL-10 (10 Gbit/s) and OL-1 (1 Gbit/s).

| Link | From | To |
|---|---|---|
| RES-2101 | RES-2001 core North | RES-2021 Marlow Reach |
| RES-2102 | RES-2001 core North | RES-2051 Tallowby |
| RES-2103 | RES-2003 core South | RES-2022 Marlow Reach South |
| RES-2104 | RES-2021 Marlow Reach | RES-2041 Kestrel Hill |
| RES-2105 | RES-2051 Tallowby | RES-2061 Tallowby Down |
| RES-2106 | RES-2003 core South | RES-2051 Tallowby |
| RES-2107 | RES-2003 core South | RES-2021 Marlow Reach |
| RES-2108 | RES-2001 core North | RES-2022 Marlow Reach South |
| RES-2109 | RES-2001 core North | RES-2011 Port Ilvane East |
| RES-2110 | RES-2003 core South | RES-2011 Port Ilvane East |
| RES-2111 | RES-2001 core North | RES-2003 core South |
| RES-2112 | RES-2022 Marlow Reach South | RES-2043 Fenwick Lane |
| RES-2113 | RES-2051 Tallowby | RES-2063 Orchard Road |
| RES-2114 | RES-2011 Port Ilvane East | RES-2012 Lantern Wharf |
| RES-2115 | RES-2012 Lantern Wharf | RES-2014 Saltmarsh Lane |
| RES-2116 | RES-2011 Port Ilvane East | the premises of Ilvane Cold Stores |
| RES-2117 | RES-2051 Tallowby | the premises of Downland Freight |

Every aggregation router has one link to each core router. Saltmarsh Lane is reached only through Lantern Wharf, so the one link RES-2114 carries two sites.

### The services

| Service | Kind | Customer | Contract | Lines | Path, from the customer's end to the core |
|---|---|---|---|---|---|
| SVC-3001 | business site-to-site connection | CUS-1127 Garnock Marine Supplies | CTR-4811 | - | RES-2012, RES-2114, RES-2011, RES-2109, RES-2001 |
| SVC-3002 | business internet access | CUS-1128 Ilvane Cold Stores | CTR-4812 | - | the same, with a second way in to RES-2011 by RES-2116 |
| SVC-3003 | mobile cell coverage | - | - | 1,840 mobile | RES-2013, RES-2012, RES-2114, RES-2011, RES-2109, RES-2001 |
| SVC-3004 | block of home broadband lines | - | - | 96 home | RES-2014, RES-2115, RES-2012, RES-2114, RES-2011, RES-2109, RES-2001 |
| SVC-3005 | mobile cell coverage | - | - | 2,260 mobile | RES-2042, RES-2041, RES-2104, RES-2021, RES-2101, RES-2001 |
| SVC-3006 | business internet access | CUS-1129 Kestrel Print Works | CTR-4813 | - | RES-2041, RES-2104, RES-2021, RES-2101, RES-2001 |
| SVC-3007 | block of home broadband lines | - | - | 212 home | RES-2044, RES-2043, RES-2112, RES-2022, RES-2103, RES-2003 |
| SVC-3008 | business site-to-site connection | CUS-1130 Marlow Reach Dairy Cooperative | CTR-4814 | - | RES-2021, RES-2101, RES-2001 |
| SVC-3009 | business internet access | CUS-1131 Fenwick Lane Veterinary Group | CTR-4815 | - | RES-2043, RES-2112, RES-2022, RES-2103, RES-2003 |
| SVC-3010 | business site-to-site connection | CUS-1132 Reach Valley Timber | none held | - | RES-2022, RES-2103, RES-2003 |
| SVC-3011 | business internet access | CUS-1133 Orchard Road Surgery | CTR-4816 | - | RES-2063, RES-2113, RES-2051, RES-2102, RES-2001 |
| SVC-3012 | business internet access | CUS-1134 Tallowby Seed Merchants | CTR-4817 | - | RES-2063, RES-2113, RES-2051, RES-2102, RES-2001 |
| SVC-3013 | block of home broadband lines | - | - | 140 home | RES-2063, RES-2113, RES-2051, RES-2102, RES-2001 |
| SVC-3014 | mobile cell coverage | - | - | 1,480 mobile | RES-2062, RES-2061, RES-2105, RES-2051, RES-2102, RES-2001 |
| SVC-3015 | business site-to-site connection | CUS-1135 Downland Freight | CTR-4818 | - | RES-2061, RES-2105, RES-2051, RES-2102, RES-2001, with a second way in to RES-2051 by RES-2117 |
| SVC-3016 | business internet access | CUS-1136 Quayside Chambers | CTR-4819 | - | RES-2011, RES-2109, RES-2001 |
| SVC-3017 | business internet access | CUS-1137 Tallowby Agricultural College | none held | - | RES-2051, RES-2102, RES-2001 |
| SVC-3018 | block of home broadband lines | - | - | 64 home | RES-2042, RES-2041, RES-2104, RES-2021, RES-2101, RES-2001 |

### What depends on what: the figures other cases rest on

`get_resource` gives these. An agent uses them as given and counts nothing.

| Equipment or link | Right answer |
|---|---|
| RES-2114 (link to Lantern Wharf) | Four services rest on it. SVC-3001, SVC-3003 and SVC-3004 have no second path. SVC-3002 has a second path through RES-2116. Two business customers: CUS-1127 Garnock Marine Supplies and CUS-1128 Ilvane Cold Stores. 96 home lines and 1,840 mobile lines. Equipment that loses every way to the core: RES-2012, RES-2013, RES-2014 and the link RES-2115. Two sites lose every way to the core: SIT-111 and SIT-112. |
| RES-2044 (line terminal, Fenwick Lane) | One service, SVC-3007, with no second path. 212 home lines. No business customer. Nothing downstream. |
| RES-2063 (line terminal, Orchard Road) | Three services, none with a second path: SVC-3011 (CUS-1133 Orchard Road Surgery), SVC-3012 (CUS-1134 Tallowby Seed Merchants) and SVC-3013 with 140 home lines. |
| RES-2021 (aggregation router, Marlow Reach) | Four services, none with a second path: SVC-3005, SVC-3006, SVC-3008, SVC-3018. Two business customers. 64 home lines and 2,260 mobile lines. Downstream: RES-2041, RES-2042, RES-2104, and the site SIT-107. |
| RES-2101 (core North to Marlow Reach) | The same four services, each with a second path through RES-2107. No site is cut off. |
| RES-2102 (core North to Tallowby) | Every service on it has a second path through RES-2106. |
| RES-2117 (second way in of Downland Freight) | One service, SVC-3015, which keeps its first path through RES-2105. Losing RES-2117 cuts nothing: it takes away the second path. |
| RES-2105 (Tallowby to Tallowby Down) | SVC-3014 has no second path. SVC-3015 has a second path through RES-2117. |
| RES-2002 (log collection server) | No service rests on it. |

`get_service` gives the path with each part named and, for each part, what happens to the service if that part fails. For SVC-3001: no second path for RES-2012, RES-2114 and RES-2011; a second path through RES-2110 for RES-2109 and RES-2001.

### A record the inventory does not hold

`get_resource` for RES-2999, `get_service` for SVC-3999 and `get_site` for SIT-199 each answer 404 with the id written out. A search that finds nothing answers 200 with an empty list and a sentence that says what was looked for.

### Things to know

- To depend on equipment is not to be affected by a fault on it. The inventory says what rests on what. Whether a service is down is for the alarms, the outages and the tickets of the assurance system to show.
- A block of home lines gives a count of lines, never a list of people. A mobile cell gives the count of mobile lines it carries.
- The region of a link is the region of its end farther from the core.
- A site is listed as losing every way to the core only when everything at it is cut off. The site of the failed equipment itself is not listed.
- The inventory holds the customer's id and name and the contract's id for a business service. The customer's record and the contract are for the customer and business systems, which later groups build.
- Every operation of the inventory reads. The first group saves nothing in it.

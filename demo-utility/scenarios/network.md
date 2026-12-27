## Network (system: network)

The network model is fixed: no case and no operation changes it, and it holds no date. The network system saves two drafts, a connection check (`save_connection_check`) and a loss review (`save_loss_review`), and makes one change, the decision on a connection application (`decide_connection_application`), all in the parts below; none of them changes the model. It holds the normal state of each device. A device opened or closed during an outage or for planned work is a record of the outage system.

### The electricity network

| Feeder | Substation | Region | Devices, top down | Transformers (customers behind each) |
|---|---|---|---|---|
| FDR-111 Quayside | SUB-11 | Port Ilvane | CB-111; REC-1111; FUS-1112 | TX-611 (98), TX-612 (40) behind REC-1111; TX-613 (77) behind FUS-1112 |
| FDR-112 Saltings | SUB-11 | Port Ilvane | CB-112; FUS-1121; FUS-1122 | TX-641 (38) behind FUS-1121; TX-642 (55) behind FUS-1122 |
| FDR-121 Mill Cross | SUB-12 | Marlow Reach | CB-121; REC-1211 with FUS-1212 and FUS-1213 below it; SEC-1214 with the tie switch TS-701 below it | TX-621 (120), TX-622 (146) behind FUS-1212; TX-623 (146) behind FUS-1213; TX-624 (88) behind SEC-1214 |
| FDR-122 Tanner Row | SUB-12 | Marlow Reach | CB-122; REC-1221; FUS-1222 | TX-631 (74), TX-632 (52) behind REC-1221; TX-633 (61) behind FUS-1222 |
| FDR-131 Orchard Gate | SUB-13 | Tallowby | CB-131; REC-1311; FUS-1312 | TX-651 (63), TX-652 (49) behind REC-1311; TX-653 (70) behind FUS-1312 |

The utility has 1,177 electricity customers. TS-701 is normally open and feeds nothing while it is open.

### The figures the cases rely on

| Device | Customers behind it, as `get_network_device` gives them | Life-support usage points behind it |
|---|---|---|
| REC-1211 | 412 (TX-621, TX-622, TX-623) | UP-4105, UP-4117 |
| CB-121 | 500 (the 412 and TX-624's 88) | UP-4105, UP-4117 |
| SEC-1214 | 88 (TX-624) | none |
| FUS-1121 | 38 (TX-641) | UP-4112 |
| FUS-1222 | 61 (TX-633) | none |
| REC-1311 | 112 (TX-651, TX-652) | none |
| TS-701 | 0: "TS-701 is a normally open switch and feeds nothing while it is open." | none |

Transformer headroom for group 3 (rating less peak load, in kVA): TX-651 315 less 166 is 149; TX-612 315 less 235 is 80; TX-653 315 less 201 is 114.

### Usage points, water and gas

UP-4101 to UP-4128 are the named premises, each with its meter (MTR-5101 to MTR-5128). Registered for life support (electricity): UP-4105 (31 Kiln Street), UP-4112 (8 Saltings Road), UP-4117 (19 Cooper's Yard). A priority water customer: UP-4121 (31 Kiln Street, water). Water zones WZ-21 (Marlow Reach high zone, 1,240 properties) and WZ-22 (Tallowby zone, 860), with mains WM-801 to WM-805; WM-804 is cast iron, 100 mm, laid 1958, under Kiln Street. Gas: GZ-31 (Port Ilvane low pressure area, 2,100 properties) with governors GOV-901 and GOV-902.

### Refusals and things to know

- An id the model does not hold (for example TX-699 or UP-4199) answers 404 with the id written out.
- The operations of this part only read. The model is the same for every utility date.

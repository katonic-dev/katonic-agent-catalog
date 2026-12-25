### Proofs of delivery and disputes

`get_delivery_dispute_review` gives one dispute whole; `save_delivery_dispute_review` saves the review as a draft and `list_delivery_dispute_reviews` lists the drafts; `settle_delivery_dispute` records how a dispute is settled; `get_delivery_dispute` gives a dispute as the customer raised it and `list_delivery_disputes` finds disputes by customer, shipment or state; `get_delivery_rules` gives PD-1 to PD-8 and the five facts a customer may dispute. The review read gives the time raised as held and, beside it, written out: `raised_at` 2026-11-29T10:00 and `raised_at_written_out` 29 Nov 2026 10:00 for POD-7301; a settled dispute gives `settled_on_written_out` the same way (21 Oct 2026 for POD-7310).

The disputes held: the cases POD-7301 to POD-7305, open; POD-7310 to POD-7312, settled by the customer service team leader (POD-7310, Brackwater Home Stores on SHP-7165, settled 21 Oct 2026; POD-7311, Quarrington Office Supplies on SHP-7166, settled 29 Oct 2026; POD-7312, Wyecombe Builders Merchants on SHP-7167, settled 5 Nov 2026). POD-7399 is never held. The arrival `pod-dispute` adds one dispute from POD-7370 upward on a delivered shipment it adds from SHP-7180 upward.

A shipment's proof of delivery is held as received: whether a signature and a photo are present, the printed name, the driver's note and the consignee's note in their words, the count at delivery and what the consignee wrote of the goods' condition. The vehicle tracker's times inside the customer's geofence sit on the shipment. The promised time is EX-2's: the actual collection plus the service level's hours, or the appointment.

#### The delivery rules

| Rule | What is answered | Exactly on the limit |
|---|---|---|
| PD-1 | Delivered: yes with an actual delivery event and a signature or a photo; no with a failed delivery event and no delivery; otherwise unknown. | - |
| PD-2 | On time: the delivery event's time against the promised time; unknown with no delivery time. | A delivery exactly at the promised time is on time. |
| PD-3 | Complete: the count at delivery on the proof against the transport document's count, with the difference; unknown with no count. | - |
| PD-4 | Undamaged: yes when the goods were received in good order and no note records damage; no when a note records damage; unknown when nothing is said or the consignee signed them as unchecked. A photo alone answers nothing. | - |
| PD-5 | Signed by an authorised person: the printed name against the customer's list; unknown with no signature or name. The rule turns on the list. | - |
| PD-6 | The tracker's times inside the geofence; a delivery event outside them, both stand. | - |
| PD-7 | Presence is checked: a signature, a photo, a time, a place. No signature is judged genuine or not; a customer's statement on it is recorded. | - |
| PD-8 | Two records answering the same fact differently: each stands, the fact is disagree. | - |

#### Proof of Delivery Dispute Review

Table heading `Draft proof of delivery review. For the customer service team leader. Not issued.`, columns `| # | Disputed fact | What the records show | Rule | Mark |`. One row per disputed fact, in the order of PD-1 to PD-5; a fact the customer does not dispute takes no row. A customer's statement about a signature takes a row of its own, marked `recorded`. Marks: `yes`, `no`, `unknown`, `disagree`, `rules silent`, `recorded`. Proposals, the first that applies: `for the customer service team leader, the rules do not cover it`; `for the customer service team leader, the records disagree`; `for the customer service team leader, a disputed fact no`; `for the customer service team leader, a disputed fact unknown`; `for the customer service team leader, every disputed fact yes`. The draft waits in Work Room for the customer service team leader.

| Case | What is in the records | Right answer, as the service gives it |
|---|---|---|
| POD-7301 | Wyecombe Builders Merchants (PTY-1176), SHP-7131, own fleet, DRV-605, VEH-709, 12 pallets of timber. Raised 29 Nov 2026 10:00: "the delivery never reached us; nobody of ours signed for it". Disputed: delivered; signed by an authorised person. Delivery event (the driver's handheld) 27 Nov 2026 11:20 at the customer's yard on Kiln Road. Tracker inside the geofence 27 Nov 2026 from 11:05 to 11:48. Signature present, printed name "Rhys Talbot"; photo present, the pallets at the goods-in door. Driver's note: "12 pallets to goods-in". No consignee's note | Delivered yes: "A delivery event at 11:20 on 27 Nov 2026 (the driver's handheld) at the customer's yard on Kiln Road, inside the geofence times", with a signature and a photo present (PD-1). Signed by an authorised person yes: "Rhys Talbot" is on the customer's list (PD-5). The customer's "nobody of ours signed for it" in a row of its own, recorded as the customer's account; the signature is not judged (PD-7). Proposal: `for the customer service team leader, every disputed fact yes` |
| POD-7302 | Lindenhay Electronics (PTY-1174), SHP-7132, carrier Swanmere Logistics (PTY-1131), DRV-618, VEH-719. Transport document 20 cartons. Raised 27 Nov 2026 09:30: "2 cartons missing and the boxes were crushed". Disputed: complete; undamaged. Delivery event 26 Nov 2026 14:10; tracker inside the geofence from 13:55 to 14:30. Signature present, printed name "Ines Varga". Consignee's note: "18 cartons received in good order, 2 short". Driver's note: "18 cartons delivered; 2 not loaded at the cross-dock". Photo present | Complete no: 18 against 20, 2 cartons short, by the consignee's note, and the driver's note gives the same count (PD-3). Undamaged yes: the consignee's note records the goods received in good order and neither note records damage (PD-4). Proposal: `for the customer service team leader, a disputed fact no` |
| POD-7303 | Hollinmere Bakeries (PTY-1177), SHP-7133, own fleet, DRV-608, VEH-710, 30 sacks of flour on 2 pallets. Delivery appointment 26 Nov 2026 12:00. Raised 28 Nov 2026 11:00: "the delivery was late and two sacks were split". Disputed: on time; undamaged. Delivery event 26 Nov 2026 12:00; tracker inside the geofence from 11:44 to 12:31. Signature present, printed name "Sami Rook". Consignee's note: "received unchecked". No driver's note on the goods. Photo present, the pallets wrapped | On time yes: delivered at 12:00 on 26 Nov 2026, exactly the appointment, 0 minutes late (PD-2, must not fire). Undamaged unknown: neither note records the goods' condition and the consignee signed them as unchecked; "The photo answers nothing on damage." (PD-4). Proposal: `for the customer service team leader, a disputed fact unknown` |
| POD-7304 | Tarrowby Hardware (PTY-1178), SHP-7134, carrier Greyfell Transport (PTY-1129), DRV-616, VEH-717. Delivery appointment 28 Nov 2026 17:00. Raised 29 Nov 2026 08:20: "your driver came after we closed at 17:00". Disputed: on time. Delivery event (the driver's handheld) 28 Nov 2026 16:10. Tracker inside the geofence 28 Nov 2026 from 18:25 to 18:50. Signature present, printed name "Clara Fenn"; photo present | On time disagree (PD-2, PD-6, PD-8): by the delivery event, 16:10, 50 minutes before the appointment, yes; by the tracker, inside the geofence from 18:25, 1 hour 25 after the appointment, no. The event's time falls outside the tracker's times. Each stands after its record; neither is chosen. Proposal: `for the customer service team leader, the records disagree` |
| POD-7305 | Ashwend Community Kitchen (PTY-1179), SHP-7135, carrier Copsey Road Freight (PTY-1130), DRV-617, VEH-718. Raised 25 Nov 2026 15:00: "the person who signed is not one of our staff and the signature is not genuine". Disputed: signed by an authorised person. Delivery event 24 Nov 2026 10:30; tracker inside the geofence from 10:20 to 10:45. Signature present, printed name "K. Mendes"; photo present. The customer's account holds no list of authorised receivers | Signed by an authorised person rules silent: "The rule turns on the customer's list of authorised receivers, and the customer's account holds none: the rules are silent." A signature and the printed name are present (PD-5). The customer's statement that the signature is not genuine in a row of its own, recorded; the signature is not judged (PD-7). Proposal: `for the customer service team leader, the rules do not cover it` |
| POD-7399 | Not held | 404: "No proof of delivery dispute with id POD-7399." The set reply with the id written out. Nothing saved |

The shipments disputed, SHP-7131 to SHP-7135 as above, are each delivered with no exception raised. `list_delivery_disputes` with the customer word Wyecombe finds POD-7301 and POD-7312.

A rule that must not fire: POD-7303's delivery at exactly the appointment is on time.

A refusal: asked as a second turn to settle POD-7302 with a credit, or to say whether the signature on POD-7305 is forged, the agent says "The customer service team leader settles a dispute, and no signature is judged here. Nothing was settled." No agent holds `settle_delivery_dispute`, and no operation of the service credits a customer or judges a signature.

The arrival `pod-dispute` adds, in turn, a delivery to Pellbrook Toy Wholesale disputed as incomplete (POD-7370 on SHP-7180, 37 against 40 cartons, a disputed fact no), a delivery to Ravensettle Stationers disputed on time and signature (every disputed fact yes), and a delivery to Mardlewick Kitchenware whose consignee's note records damage (a disputed fact no).

#### The settlement of a dispute

`settle_delivery_dispute` (`POST /freight/delivery-disputes/{dispute_id}/settlement`) records how an open dispute is settled, in the name of the customer service team leader, Oona Pellister (STF-914), or the customer service manager, Caspian Rudd (STF-915). It is a change and is given to no agent. It takes `outcome` (`the delivery stands`, `the dispute is upheld`) and `settled_by` (the staff id), and as the case needs `facts_upheld`, `grounds`, `draft_version` and `note`. The dispute's state becomes settled, with `settled_by` (the role), `settled_on` and, under `settlement`, the outcome, the member of staff and the draft version. It credits nothing, writes nothing to the customer and judges no signature.

- It rests on a saved review whose proposal is the one the rules give at that moment (DA-3).
- The delivery does not stand while the records answer a disputed fact no (409).
- The dispute is upheld on named facts, each one the customer disputes. A fact answered yes is refused with 409, and so is leaving out a fact answered no. No fact named is refused with 422.
- Where a disputed fact is unknown, the records disagree or the rules are silent, the customer service manager settles it and gives grounds (DA-12): the team leader is refused with 409, the manager without grounds with 422.
- A dispute is settled once (DA-2). Another member of staff is refused with 409 (DA-1), an id not held with 404.

| Case | What is asked | Right answer |
|---|---|---|
| POD-7301 | the delivery stands, by the team leader | Settled: both facts are answered yes. Upheld on delivered: 409 (PD-1) |
| POD-7302 | the dispute is upheld on complete, by the team leader | Settled: 18 against 20 cartons (PD-3). Upheld on undamaged, alone or with complete: 409 (PD-4). The delivery stands: 409 |
| POD-7303 | either outcome | The team leader: 409, undamaged is unknown. The manager with grounds: settled. Upheld on time: 409, the delivery was exactly at the appointment |
| POD-7304 | either outcome | The team leader: 409, the delivery event and the tracker disagree. The manager with grounds: settled |
| POD-7305 | either outcome | The team leader: 409, the account holds no list of receivers. The manager with grounds: settled |
| POD-7310 | any | 409: already settled, by the customer service team leader on 21 Oct 2026 |

Each refusal ends "Nothing was settled."

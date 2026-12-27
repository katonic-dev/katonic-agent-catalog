"""Freight, part 3: proofs of delivery, the customers' disputes and the delivery rules PD-1 to PD-8 (Proof of Delivery Dispute
Review), registered on the freight app by freight.build.

For each disputed fact the system answers yes, no or unknown from the records, with the record each answer rests on: the
delivery event and the vehicle tracker's times inside the customer's geofence, the delivery time against the promised time
(EX-2) by each record where the two differ, the count at delivery against the transport document, what the notes say of the
goods' condition, and the printed name against the customer's list of authorised receivers. A customer's statement about a
signature is recorded as the customer's account and never judged. The review is saved as a draft. The settlement a member of
staff decides is recorded on the dispute, gated on the same review. Nothing here credits a customer or writes to one.
"""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, listing, not_found, reg
from ..seed_authority import SERVICE_MANAGER, SERVICE_TEAM_LEADER
from ..seed_common import clock, long_date
from ..seed_freight_pod import FACTS, TEAM_LEADER
from ..seed_registry import OWN_FLEET, named, party_of
from . import decisions as dc
from .freight_shared import actual, against_promise, contract_of, hm, promised_of, unit_for, when, with_written_out
from .terminal_shared import DraftModel, clean_proposal, flat, join, looked_for, measure, plural, received_only, standings_sentence, words

DRAFTS = {"review_drafts": "delivery_dispute_reviews"}
MARK = Literal["yes", "no", "unknown", "disagree", "rules silent", "recorded"]
ALL_YES = "for the customer service team leader, every disputed fact yes"
A_NO = "for the customer service team leader, a disputed fact no"
UNKNOWN = "for the customer service team leader, a disputed fact unknown"
DISAGREE = "for the customer service team leader, the records disagree"
SILENT = "for the customer service team leader, the rules do not cover it"
PROPOSAL = Literal["for the customer service team leader, every disputed fact yes",
                   "for the customer service team leader, a disputed fact no",
                   "for the customer service team leader, a disputed fact unknown",
                   "for the customer service team leader, the records disagree",
                   "for the customer service team leader, the rules do not cover it"]
RULE_OF = {"delivered": "PD-1", "on time": "PD-2", "complete": "PD-3", "undamaged": "PD-4",
           "signed by an authorised person": "PD-5"}
FACT = Literal["delivered", "on time", "complete", "undamaged", "signed by an authorised person"]
STANDS, UPHELD = "the delivery stands", "the dispute is upheld"
NOT_SETTLED = "Nothing was settled."


class ReviewRow(DraftModel):
    disputed_fact: str = Field(..., min_length=1, description=(
        "The disputed fact: delivered, on time, complete, undamaged, signed by an authorised person, or the customer's "
        "statement about the signature. Never a hyphen."))
    what_the_records_show: str = Field(..., min_length=1, description=(
        "What the records show, in one line, with the times and counts as the system gave them, each after the record that "
        "gives it. Where nothing is held, say so in plain words, for example: no count at delivery is recorded."))
    rule: str = Field("-", description="The delivery rule, PD-1 to PD-8. A hyphen when there is none.")
    mark: MARK = Field(..., description="One of: yes, no, unknown, disagree, rules silent, recorded.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class DisputeReview(DraftModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description=(
        "One row per disputed fact in the order delivered, on time, complete, undamaged, signed by an authorised person; a "
        "fact the customer does not dispute takes no row. A customer's statement about a signature takes a row of its own, "
        "marked recorded."))
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the customer service team leader, the rules do not cover it; the records disagree; a "
        "disputed fact no; a disputed fact unknown; every disputed fact yes. Send the words without the word Proposal in "
        "front."))
    summary: str = Field("", description="The few lines of summary for the customer service team leader. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text. Left blank, it is agent.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


class Settlement(dc.DecisionModel):
    outcome: Literal["the delivery stands", "the dispute is upheld"] = Field(..., description=(
        "the delivery stands: no disputed fact is upheld. the dispute is upheld: the customer is right on the facts named."))
    facts_upheld: list[FACT] = Field(default_factory=list, description=(
        "The disputed facts the customer is right on, when the dispute is upheld: delivered, on time, complete, undamaged, "
        "signed by an authorised person. Every fact the records answer no is among them. Leave empty when the delivery stands."))
    grounds: str = Field("", description=(
        "What the settlement rests on. Needed where a disputed fact is unknown, the records disagree or the rules are silent. "
        "It judges no signature."))
    draft_version: int | None = dc.version_field()
    note: str = dc.note_field()
    settled_by: str = dc.staff_field("customer service team leader, or customer service manager where the records or the rules "
                                     "give no answer")

    @field_validator("facts_upheld", mode="before")
    @classmethod
    def _facts_as_written(cls, value):
        return [clean_proposal(v, FACTS) for v in value] if isinstance(value, list) else value


def short_time(iso: str) -> str:
    return f"{clock(iso)} on {long_date(iso)}"


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    pod_p = Path(..., description="The dispute's id, for example POD-7301.")

    def dispute_or_404(dispute_id: str) -> dict:
        x = d().get("fr_delivery_disputes", {}).get(dispute_id.strip().upper())
        if x is None:
            raise not_found("proof of delivery dispute", dispute_id.strip().upper(),
                            "The freight system holds no proof of delivery dispute with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return x

    # ------------------------------------------------------------ the facts
    def review_of(x: dict) -> dict:
        s = d().get("fr_shipments", {}).get(x.get("shipment_id") or "", {})
        pr = s.get("proof_of_delivery") or {}
        contract = contract_of(d(), x.get("customer_id")) or {}
        prom = promised_of(d(), s) if s else {"promised": None, "sentence": "The shipment is not held."}
        promised = prom["promised"]
        what_promised = "the appointment" if prom.get("basis") == "delivery appointment" else "the promised time"
        deliveries = actual(s, "delivered")
        failed = actual(s, "delivery failed")
        e = deliveries[-1] if deliveries else None
        tr = s.get("tracker_geofence")
        inside = None
        if e and tr:
            inside = tr["entered"] <= e["at"] <= tr["left"]
        tracker_words = (f"the tracker inside the geofence from {clock(tr['entered'])} to {clock(tr['left'])} on "
                         f"{long_date(tr['entered'])}" if tr else "no tracker times held")
        facts: list[dict] = []
        wanted = [f for f in FACTS if f in [flat(y) for y in x.get("disputed_facts", [])]]
        timing = None

        for fact in wanted:
            rule = RULE_OF[fact]
            if fact == "delivered":
                proof_present = pr.get("signature_present") or pr.get("photo_present")
                if e and proof_present:
                    present = join([w for w, ok in (("a signature", pr.get("signature_present")),
                                                     ("a photo", pr.get("photo_present"))) if ok])
                    where = ("inside the geofence times" if inside else "outside the geofence times" if inside is False
                             else "with no tracker times held")
                    ans, text = "yes", (f"A delivery event at {short_time(e['at'])} ({e.get('record')}) at {e.get('place')}, "
                                        f"{where} ({tracker_words}), with {present} present.")
                elif failed and not deliveries:
                    ans, text = "no", f"A failed delivery event at {short_time(failed[-1]['at'])} and no delivery event."
                else:
                    ans, text = "unknown", ("A delivery event is held with no signature and no photo." if e else
                                            "No delivery event and no failed delivery event is held.")
                facts.append({"fact": fact, "rule": rule, "answer": ans, "sentence": text})
            elif fact == "on time":
                if not e or not promised:
                    facts.append({"fact": fact, "rule": rule, "answer": "unknown",
                                  "sentence": "No actual delivery time is held." if not e else prom["sentence"]})
                    continue
                m_ev, w_ev = against_promise(promised, e["at"])
                by_event = "yes" if m_ev <= 0 else "no"
                ev_text = (f"by the delivery event ({e.get('record')}), {short_time(e['at'])}, "
                           + ("exactly " + what_promised if m_ev == 0 else
                              f"{hm(m_ev)} before {what_promised}" if m_ev < 0 else f"{hm(m_ev)} after {what_promised}")
                           + f", {by_event}")
                timing = {"promised": promised, "by_the_delivery_event": {"at": e["at"], "minutes_late": m_ev,
                                                                          "answer": by_event}}
                if tr and inside is False:
                    m_tr, _ = against_promise(promised, tr["entered"])
                    by_tracker = "yes" if m_tr <= 0 else "no"
                    tr_text = (f"by the tracker, inside the geofence from {short_time(tr['entered'])}, "
                               + ("exactly " + what_promised if m_tr == 0 else
                                  f"{hm(m_tr)} before {what_promised}" if m_tr < 0 else f"{hm(m_tr)} after {what_promised}")
                               + f", {by_tracker}")
                    timing["by_the_tracker"] = {"entered": tr["entered"], "left": tr["left"], "minutes_late": m_tr,
                                                "answer": by_tracker}
                    if by_tracker != by_event:
                        facts.append({"fact": fact, "rule": "PD-2; PD-6; PD-8", "answer": "disagree",
                                      "sentence": f"{what_promised.capitalize()} {when(promised)}: {ev_text}; {tr_text}. The "
                                                  "event's time falls outside the tracker's times. Each stands after its "
                                                  "record; neither is chosen."})
                        continue
                    ev_text += f"; {tr_text}; the event's time falls outside the tracker's times and both stand"
                facts.append({"fact": fact, "rule": rule, "answer": by_event,
                              "sentence": f"{what_promised.capitalize()} {when(promised)}: {ev_text}."})
            elif fact == "complete":
                on_td = (s.get("goods") or {}).get("count")
                unit = (s.get("goods") or {}).get("unit", "")
                counted, by_driver = pr.get("count_at_delivery"), pr.get("driver_count")
                if counted is None:
                    facts.append({"fact": fact, "rule": rule, "answer": "unknown",
                                  "sentence": "No count at delivery is recorded on the proof."})
                    continue
                if by_driver is not None and by_driver != counted:
                    facts.append({"fact": fact, "rule": "PD-3; PD-8", "answer": "disagree",
                                  "sentence": f"The consignee's note gives {counted} {unit} and the driver's note {by_driver} "
                                              f"against {on_td} on the transport document. Each stands after its record."})
                    continue
                same = (f"; the driver's note gives the same count" if by_driver is not None else "")
                if counted >= on_td:
                    facts.append({"fact": fact, "rule": rule, "answer": "yes", "count_on_the_transport_document": on_td,
                                  "count_at_delivery": counted,
                                  "sentence": f"{counted} {unit} at delivery by {pr.get('count_at_delivery_by')} against {on_td} "
                                              f"on the transport document{same}."})
                else:
                    facts.append({"fact": fact, "rule": rule, "answer": "no", "count_on_the_transport_document": on_td,
                                  "count_at_delivery": counted, "short_by": on_td - counted,
                                  "sentence": f"{counted} against {on_td}, {on_td - counted} {unit_for(on_td - counted, unit)} "
                                              f"short, by {pr.get('count_at_delivery_by')} (\"{pr.get('consignee_note')}\"){same}."})
            elif fact == "undamaged":
                drv, con = pr.get("damage_noted_by_driver"), pr.get("damage_noted_by_consignee")
                cond = flat(pr.get("goods_condition"))
                notes = "; ".join(f"{w}: \"{n}\"" for w, n in (("the driver's note", pr.get("driver_note")),
                                                                ("the consignee's note", pr.get("consignee_note"))) if n) or \
                    "no note on the goods"
                photo = " The photo answers nothing on damage." if pr.get("photo_present") else ""
                if (drv or con) and cond == "received in good order":
                    facts.append({"fact": fact, "rule": "PD-4; PD-8", "answer": "disagree",
                                  "sentence": f"One note records damage and the proof records the goods received in good "
                                              f"order ({notes}). Each stands after its record."})
                elif drv or con:
                    facts.append({"fact": fact, "rule": rule, "answer": "no",
                                  "sentence": f"Damage at delivery is recorded ({notes})."})
                elif cond == "received in good order":
                    facts.append({"fact": fact, "rule": rule, "answer": "yes",
                                  "sentence": f"The consignee's note records the goods received in good order and neither "
                                              f"note records damage ({notes})."})
                else:
                    why = ("the consignee signed them as unchecked" if cond == "received unchecked" else
                           "neither note says anything of the goods' condition")
                    facts.append({"fact": fact, "rule": rule, "answer": "unknown",
                                  "sentence": f"Neither note records the goods' condition and {why} ({notes}).{photo}"
                                  if cond == "received unchecked" else f"{why[0].upper()}{why[1:]} ({notes}).{photo}"})
            else:
                sig, name = pr.get("signature_present"), pr.get("printed_name")
                receivers = contract.get("authorised_receivers")
                if not sig or not name:
                    facts.append({"fact": fact, "rule": rule, "answer": "unknown",
                                  "sentence": "No signature is held." if not sig else "No printed name is held."})
                elif not receivers:
                    facts.append({"fact": fact, "rule": rule, "answer": "rules silent",
                                  "sentence": f"A signature and the printed name \"{name}\" are present. The rule turns on the "
                                              "customer's list of authorised receivers, and the customer's account holds "
                                              "none: the rules are silent."})
                elif flat(name) in [flat(r) for r in receivers]:
                    facts.append({"fact": fact, "rule": rule, "answer": "yes",
                                  "sentence": f"A signature is present and the printed name \"{name}\" is on the customer's "
                                              f"list ({join(receivers)})."})
                else:
                    facts.append({"fact": fact, "rule": rule, "answer": "no",
                                  "sentence": f"A signature is present and the printed name \"{name}\" is not on the customer's "
                                              f"list ({join(receivers)})."})
        rows = [measure(f["rule"], f["answer"], f["sentence"], "the shipment's delivery records and the customer's contract",
                        item=f["fact"]) for f in facts]
        if x.get("statement_on_the_signature"):
            rows.append(measure("PD-7", "recorded",
                                f"The customer's account: \"{x['statement_on_the_signature']}\". Recorded as the customer's "
                                "account; the review checks that a signature, a photo, a time and a place are present and "
                                "never says whether a signature is genuine.", "the dispute",
                                item="the customer's statement about the signature"))
        answers = [f["answer"] for f in facts]
        proposal = (SILENT if "rules silent" in answers else DISAGREE if "disagree" in answers else A_NO if "no" in answers
                    else UNKNOWN if "unknown" in answers else ALL_YES)
        return {"shipment": s, "proof": pr, "contract": contract, "promised": prom, "delivery": e, "tracker": tr,
                "inside": inside, "facts": facts, "timing": timing, "rows": rows, "proposal": proposal}

    def whole(x: dict) -> dict:
        m = review_of(x)
        s, c = m["shipment"], m["contract"]
        silent = [r["sentence"] for r in m["rows"] if r["standing"] == "rules silent"]
        return {**with_written_out(received_only(x, DRAFTS), "raised_at", "settled_on"), "added_by_the_operator": {
            "customer": party_of(d(), x.get("customer_id")),
            "shipment": {"id": s.get("id"), "carrier": ("the operator's own fleet" if s.get("carrier_id") == OWN_FLEET
                                                        else named(d(), s.get("carrier_id"))),
                         "driver_id": s.get("driver_id"), "vehicle_id": s.get("vehicle_id"), "goods": s.get("goods"),
                         "delivery_appointment": s.get("delivery_appointment"), "events": s.get("events")} if s else None,
            "promised_time": m["promised"],
            "delivery_event": m["delivery"],
            "tracker_geofence": m["tracker"],
            "delivery_event_inside_the_geofence_times": m["inside"],
            "proof_of_delivery": m["proof"],
            "authorised_receivers": c.get("authorised_receivers"),
            "authorised_receivers_sentence": ("The customer's account holds no list of authorised receivers."
                                              if not c.get("authorised_receivers") else
                                              f"Authorised receivers: {join(c['authorised_receivers'])}."),
            "delivery_against_the_promise": m["timing"],
            "facts_worked_out": m["facts"],
            "rule_measures": m["rows"],
            "standings_sentence": standings_sentence(m["rows"]) if m["rows"] else "No fact is disputed.",
            "rules_silent_sentence": " ".join(silent) if silent else "The rules hold something for every disputed fact.",
            "proposal_the_rules_give": m["proposal"],
            "note": "This read settles nothing, credits nothing and writes nothing to the customer, and never judges whether a "
                    f"signature is genuine. {TEAM_LEADER[0].upper()}{TEAM_LEADER[1:]} decides.",
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/delivery-rules", "get_delivery_rules", "Get the delivery rules PD-1 to PD-8",
         "Read the delivery rules PD-1 to PD-8, each with its id and text, and the five facts a customer may dispute "
         "(delivered, on time, complete, undamaged, signed by an authorised person). A delivery exactly at the promised time or "
         "the appointment is on time. It reads only.")
    def get_delivery_rules():
        return listing(list(d().get("fr_delivery_rules", {}).values()), facts=FACTS)

    @reg(app, "get", "/delivery-disputes", "list_delivery_disputes", "List or search the proof of delivery disputes",
         "List the customers' disputes of a delivery as held: id, customer_id, shipment_id, raised_at, the customer's account in "
         "its words, the facts it disputes, any statement about the signature, and state (open, or settled with who settled it "
         "and when, and the settlement where one is recorded). "
         "Filters, all optional: a customer (party id or words of the name), a shipment id and a state. A search "
         "that finds nothing answers 200 with an empty list and a sentence. Saved reviews are not listed: drafts_on_file counts "
         "them. It works nothing out and changes nothing.")
    def list_delivery_disputes(customer: str | None = Query(None, description="A party id such as PTY-1176, or words of the "
                                                                              "name."),
                               shipment: str | None = Query(None, description="A shipment id, for example SHP-7131."),
                               state: str | None = Query(None, description="open or settled.")):
        cw = set(words(customer))

        def hit(x):
            if customer and x.get("customer_id") != customer.strip().upper() and not (
                    cw & set(words((party_of(d(), x.get("customer_id")) or {}).get("name")))):
                return False
            if shipment and x.get("shipment_id") != shipment.strip().upper():
                return False
            return not state or flat(state) == flat(x.get("state"))

        items = [received_only(x, DRAFTS) for x in d().get("fr_delivery_disputes", {}).values() if hit(x)]
        what = looked_for(set(), customer=customer, shipment=shipment, state=state)
        return listing(items, sentence=(f"Looked for: {what}. Found {plural(len(items), 'dispute')}." if items else
                                        f"Looked for: {what}. The freight system holds no dispute that matches."))

    @reg(app, "get", "/delivery-disputes/{dispute_id}", "get_delivery_dispute", "Get one proof of delivery dispute as held",
         "Read one dispute as the customer raised it, with the fields the list gives. Under added_by_the_operator: the customer "
         "by name. Nothing is answered here: the review read does that. Saved reviews are not part of this read: drafts_on_file "
         "only counts them. An id the freight system does not hold answers 404 with the id written out.")
    def get_delivery_dispute(dispute_id: str = pod_p):
        x = dispute_or_404(dispute_id)
        return {**received_only(x, DRAFTS), "added_by_the_operator": {"customer": named(d(), x.get("customer_id"))}}

    @reg(app, "get", "/delivery-disputes/{dispute_id}/review", "get_delivery_dispute_review",
         "Get one proof of delivery dispute with every disputed fact answered from the records",
         "Read one dispute whole, in one call. First the dispute as held: the customer, the shipment, the time raised, the "
         "customer's account in its words and the facts it disputes. Then, under added_by_the_operator: the customer from the "
         "register; the shipment with its carrier, driver, vehicle, goods and the count on the transport document; the promised "
         "time (EX-2: the actual collection plus the service level's hours, or the appointment); the delivery event with its "
         "time, place and record; the vehicle tracker's times inside the customer's geofence and whether the event's time falls "
         "inside them; the proof of delivery as held (signature present, printed name, photo present, the driver's note, the "
         "consignee's note and count, the goods' condition); the customer's authorised receivers, or the sentence that none is "
         "held; delivery_against_the_promise, the minutes late (negative when early) by the delivery event and, where the event "
         "falls outside the tracker's times, by the tracker's entry into the geofence (a delivery exactly at the promised time "
         "is on time); facts_worked_out, each disputed fact in the order delivered, on time, complete, undamaged, signed by an "
         "authorised person, answered yes, no, unknown, disagree or rules silent with a sentence naming the record it rests on; "
         "rule_measures, one row per disputed fact and a row marked recorded for a customer's statement about the signature, "
         "each with an item, the rule, a standing, a sentence and a source; proposal_the_rules_give. A photo alone answers "
         "nothing on damage. It never judges whether a signature is genuine, settles nothing and writes nothing to the "
         "customer. An id the freight system does not hold answers 404 with the id written out.")
    def get_delivery_dispute_review(dispute_id: str = pod_p):
        return whole(dispute_or_404(dispute_id))

    @reg(app, "get", "/delivery-disputes/{dispute_id}/reviews", "list_delivery_dispute_reviews",
         "List the proof of delivery reviews saved on a dispute",
         "Read every review saved on one dispute, oldest first, each with its version number, who wrote it and when, its rows, "
         "its proposal and its summary. A saved review settles nothing. With none saved the list is empty and a sentence says "
         "so. An id the freight system does not hold answers 404 with the id written out.")
    def list_delivery_dispute_reviews(dispute_id: str = pod_p):
        x = dispute_or_404(dispute_id)
        items = x.get("review_drafts", [])
        return listing(items, dispute_id=x["id"], sentence=(f"{plural(len(items), 'review')} saved on {x['id']}." if items else
                                                            f"No review is saved on {x['id']}."))

    @reg(app, "post", "/delivery-disputes/{dispute_id}/reviews", "save_delivery_dispute_review",
         "Save a proof of delivery dispute review for the customer service team leader (draft)",
         "Save the review of one dispute: one row per disputed fact in the order delivered, on time, complete, undamaged, signed "
         "by an authorised person, and a row for a customer's statement about the signature, each with the disputed fact, what "
         "the records show, the rule and a mark (yes, no, unknown, disagree, rules silent, recorded), then the proposal (for the "
         "customer service team leader, every disputed fact yes; a disputed fact no; a disputed fact unknown; the records "
         "disagree; the rules do not cover it) and an optional summary. This is a draft: stored with who wrote it, a time and a "
         "version number, earlier versions kept. It settles nothing, credits nothing and writes nothing to the customer. "
         "Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above or no row is sent. An "
         "id the freight system does not hold answers 404 and nothing is saved.")
    def save_delivery_dispute_review(body: DisputeReview, dispute_id: str = pod_p):
        x = dispute_or_404(dispute_id)
        v = st.add_draft(x, "review_drafts", {"dispute_id": x["id"], "rows": [r.model_dump() for r in body.rows],
                                              "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "dispute_id": x["id"], "draft": v,
                "message": f"Review version {v['version']} is saved on {x['id']}. Nothing was settled or credited and nothing "
                           "was sent to the customer."}

    @reg(app, "post", "/delivery-disputes/{dispute_id}/settlement", "settle_delivery_dispute",
         "Settle a proof of delivery dispute (change)",
         "Record how one open dispute is settled: the delivery stands, or the dispute is upheld on the facts named. This is a "
         "change made in the name of the customer service team leader or the customer service manager. It rests on a saved review, "
         "the latest or the version named, whose proposal must be the one the rules give at that moment. It sets the dispute to "
         "settled and keeps the settlement with who settled it, the day and the draft version. It credits nothing, writes nothing "
         "to the customer and judges no signature. Answers 404 when the dispute or the member of staff is not held. Refused with "
         "409 when the person has neither role (DA-1); when the dispute is already settled (DA-2); when no review is saved, none "
         "has the version named or the rules give another proposal (DA-3); when a disputed fact is unknown, the records disagree or "
         "the rules are silent and the person is not the customer service manager (DA-12); when the delivery stands and the records "
         "answer a disputed fact no; and when the dispute is upheld on a fact the records answer yes, on a fact the customer does "
         "not dispute, or without a fact the records answer no (PD-1 to PD-8). Refused with 422 when the customer service manager "
         "gives no grounds where the records or the rules give no answer, when the dispute is upheld with no fact named, when a "
         "fact is named and the delivery stands, or when a field is missing, blank, unknown or not one of its words. After a "
         "refusal nothing is changed.")
    def settle_delivery_dispute(body: Settlement, dispute_id: str = pod_p):
        with st.lock:
            x = d().get("fr_delivery_disputes", {}).get(dispute_id.strip().upper())
            if x is None:
                raise not_found("proof of delivery dispute", dispute_id.strip().upper(),
                                f"The freight system holds no proof of delivery dispute with that id. {NOT_SETTLED}")
            person = dc.holder(d(), body.settled_by, (SERVICE_TEAM_LEADER, SERVICE_MANAGER), NOT_SETTLED)
            dc.once(x["id"], x.get("settlement"), "settled", NOT_SETTLED)
            if x.get("state") == "settled":  # a dispute of the starting data: a role settled it, no member of staff is named
                raise dc.refused(f"{x['id']} is already settled, by {x['settled_by']} on {long_date(x['settled_on'])} (DA-2).",
                                 NOT_SETTLED)
            m = review_of(x)
            draft = dc.standing_draft(x["id"], x.get("review_drafts", []), body.draft_version, m["proposal"],
                                      "proof of delivery review", NOT_SETTLED)
            answers = {f["fact"]: f for f in m["facts"]}

            def said(facts) -> str:
                return " ".join(f"{f['fact'].capitalize()} is answered {f['answer']} ({f['rule']}): {f['sentence']}" for f in facts)

            open_facts = [f for f in answers.values() if f["answer"] not in ("yes", "no")]
            if open_facts and person["role"] != SERVICE_MANAGER:
                raise dc.refused(f"{said(open_facts)} This belongs to the {SERVICE_MANAGER}, who gives grounds (DA-12).", NOT_SETTLED)
            against = [f for f in answers.values() if f["answer"] == "no"]
            upheld = [f for f in FACTS if f in body.facts_upheld]
            if body.outcome == STANDS:
                if upheld:
                    raise HTTPException(422, f"facts_upheld names {join(upheld)}, and the outcome is that the delivery stands: "
                                             f"send one or the other. {NOT_SETTLED}")
                if against:
                    raise dc.refused(f"The delivery cannot stand on {x['id']}. {said(against)}", NOT_SETTLED)
            else:
                if not upheld:
                    raise HTTPException(422, f"facts_upheld is needed when the dispute is upheld: {join(answers)} disputed on "
                                             f"{x['id']}. {NOT_SETTLED}")
                strange = [f for f in upheld if f not in answers]
                if strange:
                    raise dc.refused(f"The customer does not dispute {join(strange)} on {x['id']}; disputed: {join(answers)}.",
                                     NOT_SETTLED)
                proved = [answers[f] for f in upheld if answers[f]["answer"] == "yes"]
                if proved:
                    raise dc.refused(f"{x['id']} is not upheld on a fact the records answer yes. {said(proved)}", NOT_SETTLED)
                left_out = [f for f in against if f["fact"] not in upheld]
                if left_out:
                    raise dc.refused(f"facts_upheld leaves out {join(f['fact'] for f in left_out)}. {said(left_out)}", NOT_SETTLED)
            if open_facts:
                dc.needed(body.grounds, f"{said(open_facts)} Grounds are needed (DA-12).", NOT_SETTLED)
            today = st.settings.port_today.isoformat()
            x["state"], x["settled_by"], x["settled_on"] = "settled", f"the {person['role']}", today
            x["settlement"] = dc.signed(person, "settled", today, outcome=body.outcome, facts_upheld=upheld or None,
                                        grounds=body.grounds, draft_version=draft["version"], note=body.note)
            st.save()
            on = f" ({join(upheld)})" if upheld else ""
            return {"applied": True, "kind": "change", "dispute_id": x["id"], "settlement": x["settlement"],
                    "message": f"{x['id']} is settled by {dc.person_text(person)}: {body.outcome}{on}. Nothing was credited and "
                               "nothing was sent to the customer."}

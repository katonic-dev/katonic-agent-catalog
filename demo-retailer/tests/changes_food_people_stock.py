"""The changes of the foodsafety, people and stock systems that rest on a rule, and a valid call of each. change_tables.py says what each
table holds and joins them for the tests of the whole service."""
from conftest import H, TODAY

PERIOD = "2026-10"
UNIT = f"/foodsafety/reviews/R-047/{PERIOD}"
SHIFT = "/people/rosters/RS-261130-R014/shifts/SH-R014-39"
BATCH = "/stock/batches/BT-90001"  # the first batch that arrives as recalled: two stores, the centre and two orders

OPERATIONS = {"foodsafety": {"record_unit_decision": "change"}, "people": {"record_shift_change": "change"},
              "stock": {"record_recall_count": "change", "approve_recall_closure": "change"}}
CALLS = {
    "record_unit_decision": ("post", f"{UNIT}/unit-decisions", {
        "unit": "hot_holding_cabinet", "decision": "take_out_of_use", "draft_version": 1,
        "reason": "Four readings below the limit in one month.", "decided_by": "F. Safety"}),
    "record_shift_change": ("post", SHIFT, {
        "start": "16:00", "end": "23:00", "break_minutes": 30, "reason": "The shift had no break.", "changed_by": "N. Manager"}),
    "record_recall_count": ("post", f"{BATCH}/recall-counts", {
        "place": "S-103", "units_held_apart": 38, "counted_on": TODAY, "counted_by": "S. Counter"}),
    "approve_recall_closure": ("post", f"{BATCH}/recall-closure", {
        "approved_by": "K. Quality", "differences_explained": "Two bottles were broken on the shelf at S-108."}),
}
PEOPLE = {"decided_by", "changed_by", "counted_by", "approved_by"}
WORDS = {"reason"}
DECIMALS = []
WHOLE = [("record_unit_decision", "draft_version"), ("record_shift_change", "break_minutes"),
         ("record_recall_count", "units_held_apart")]


def make(client, path, body=None):
    r = client.post(path, json=body, headers=H)
    assert r.status_code == 200, (path, r.status_code, r.text[:300])
    return r.json()


def check_body(unit="Hot holding cabinet", section="3.2", limit="63.0 °C or hotter"):
    return {"rows": [{"unit_or_check": unit, "plan_section": section, "limit": limit, "mark": "repeated_deviation"}],
            "proposed_next_step": "refer_to_food_safety_lead"}


def pack_of(batch):
    """A recall pack that lists every store and every order of a batch."""
    text = f"{batch['name']}, batch {batch['batch_id']}, best before {batch['best_before']}."
    return {"stores": [{"site_id": s["site_id"], "units_delivered": s["units_delivered"]} for s in batch["stores"]],
            "orders": [o["order_number"] for o in batch["online_orders"]], "store_instruction": text, "customer_notice": text}


def issue(client, path):
    """Save the pack of a recalled batch and issue its notice."""
    make(client, f"{path}/recall-pack", pack_of(client.get(path, headers=H).json()))
    make(client, f"{path}/recall-notice/issue", {"issued_by": "K. Quality"})


def first(client):
    """Save or change what the calls of this file rest on."""
    make(client, f"{UNIT}/checks", check_body())
    assert make(client, "/admin/simulate/recalled-batch")["item_id"] == BATCH.rsplit("/", 1)[1]
    issue(client, BATCH)
    for place, units in (("S-108", 29), ("fulfilment_centre", 117)):
        make(client, f"{BATCH}/recall-counts", {"place": place, "units_held_apart": units, "counted_on": TODAY,
                                                "counted_by": "S. Counter"})

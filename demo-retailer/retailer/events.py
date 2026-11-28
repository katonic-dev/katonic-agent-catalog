"""Events: simulate new items and tell subscribers with a plain-language message."""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request

from .seed_care_desk import sim_complaint, sim_review, sim_ticket
from .seed_catalogue import sim_new_product
from .seed_food import sim_records
from .seed_orders import sim_flagged, sim_return
from .seed_pricing import sim_promotion
from .seed_purch import sim_invoice
from .seed_purch_more import sim_note, sim_question
from .seed_shifts import sim_incident, sim_shift_end
from .seed_stock import sim_count, sim_recall
from .seed_visits import sim_visit
from .store import Store, now_iso
from .webhook_check import refuse_reason

KINDS = ["supplier-invoice", "food-safety-records", "site-visit", "customer-ticket", "return-request", "complaint",
         "public-review", "flagged-order", "delivery-note", "supplier-question",
         "new-product", "promotion-ended", "recalled-batch", "stock-count",
         "shift-end", "incident-account"]
SYSTEM_OF = {"supplier-invoice": "purchasing", "food-safety-records": "foodsafety", "site-visit": "stores",
             "customer-ticket": "care", "return-request": "orders", "complaint": "care", "public-review": "care",
             "flagged-order": "orders", "delivery-note": "purchasing", "supplier-question": "purchasing",
             "new-product": "catalogue", "promotion-ended": "pricing", "recalled-batch": "stock", "stock-count": "stock",
             "shift-end": "stores", "incident-account": "stores"}
TIMEOUT = 10


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect is not followed: it could lead from an allowed address to one that is not."""

    def redirect_request(self, *args, **kwargs):
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)

# ----------------------------------------------------------------- sending

def _post(store: Store, sub: dict, payload: dict, event_id: str) -> None:
    started = now_iso()
    outcome = {"event_id": event_id, "subscription_id": sub["subscription_id"], "url": sub["url"],
               "sent_at": started, "status": "failed", "http_status": None, "error": ""}
    reason = refuse_reason(sub["url"], store.settings.webhook_hosts, store.settings.on_cluster, resolve=True)
    if reason:
        outcome["error"] = f"Not sent. {reason}"
        with store.lock:
            store.events.append(outcome)
        return
    try:
        headers = {"Content-Type": "application/json"}
        if sub.get("header_name"):
            headers[sub["header_name"]] = sub.get("secret_value", "")
        req = urllib.request.Request(sub["url"], data=json.dumps(payload).encode(), headers=headers, method="POST")
        with _OPENER.open(req, timeout=TIMEOUT) as resp:
            outcome["http_status"] = resp.status
            outcome["status"] = "delivered" if 200 <= resp.status < 300 else "failed"
    except urllib.error.HTTPError as exc:
        outcome["http_status"] = exc.code
        outcome["error"] = f"HTTP {exc.code}"
    except Exception as exc:  # never fails the caller
        outcome["error"] = f"{type(exc).__name__}: {exc}"
    with store.lock:
        store.events.append(outcome)


def dispatch(store: Store, kind: str, item_id: str, message: str, wait: bool = False) -> list[dict]:
    """Send to every matching subscription in the background. Returns what was queued."""
    event_id = f"EVT-{store.next_number('event', 1):04d}"
    payload = {"message": message, "event_type": kind, "item_id": item_id, "system": SYSTEM_OF[kind], "demo_data": True}
    queued, threads = [], []
    with store.lock:
        subs = [s for s in store.subscriptions if s["event_kind"] in ("*", kind)]
        store.events.append({"event_id": event_id, "subscription_id": None, "url": None, "sent_at": now_iso(),
                             "status": "created", "http_status": None, "error": "", "event_type": kind,
                             "item_id": item_id, "subscribers": len(subs)})
    for s in subs:
        t = threading.Thread(target=_post, args=(store, s, payload, event_id), daemon=True)
        t.start()
        threads.append(t)
        queued.append({"subscription_id": s["subscription_id"], "status": "queued"})
    if wait:
        for t in threads:
            t.join(TIMEOUT + 2)
    return queued


# ----------------------------------------------------------------- simulate

def _invoice(store: Store, n: int) -> tuple[str, str]:
    d, today = store.data, store.settings.retailer_today
    po = store.next_free("sim_po", 1, d["purchase_orders"], lambda k: f"PO-{450200 + k}")
    receipt = store.next_free("sim_gr", 1, d["goods_receipts"], lambda k: f"GR-{60200 + k}")
    number = store.next_free("sim_inv", 1, d["supplier_invoices"], lambda k: f"INV-{4400 + k}")
    return sim_invoice(d, today, n % 4, po, receipt, number)


def _records(store: Store, n: int) -> tuple[str, str]:
    return sim_records(store.data, store.settings.retailer_today, n % 4, store.next_number("sim_fsr", 1))


def _visit(store: Store, n: int) -> tuple[str, str]:
    d, today = store.data, store.settings.retailer_today
    month = f"{today.year % 100:02d}{today.month:02d}"
    visit_id = store.next_free("sim_visit", 1, d["site_visits"], lambda k: f"SV-{month}-{k:02d}")
    return sim_visit(d, today, n % 4, visit_id)


def _month(store: Store) -> str:
    today = store.settings.retailer_today
    return f"{today.year % 100:02d}{today.month:02d}"


def _ticket(store: Store, n: int) -> tuple[str, str]:
    d, month = store.data, _month(store)
    ticket_id = store.next_free("sim_ticket", 1, d["tickets"], lambda k: f"CT-{month}-{100 + k}")
    return sim_ticket(d, store.settings.retailer_today, n % 4, ticket_id)


def _complaint(store: Store, n: int) -> tuple[str, str]:
    d, month = store.data, _month(store)
    complaint_id = store.next_free("sim_complaint", 1, d["complaints"], lambda k: f"CM-{month}-{50 + k}")
    return sim_complaint(d, store.settings.retailer_today, n % 4, complaint_id)


def _review(store: Store, n: int) -> tuple[str, str]:
    d, month = store.data, _month(store)
    review_id = store.next_free("sim_review", 1, d["public_reviews"], lambda k: f"PR-{month}-{50 + k}")
    return sim_review(d, store.settings.retailer_today, n % 4, review_id)


def _return(store: Store, n: int) -> tuple[str, str]:
    d, month = store.data, _month(store)
    order = store.next_free("sim_return_order", 1, d["orders"], lambda k: f"RM-{59000 + k}")
    request_id = store.next_free("sim_return", 1, d["return_requests"], lambda k: f"RR-{month}-{50 + k}")
    return sim_return(d, store.settings.retailer_today, n % 4, order, request_id)


def _flagged(store: Store, n: int) -> tuple[str, str]:
    d = store.data
    order = store.next_free("sim_flagged", 1, d["orders"], lambda k: f"RM-{59500 + k}")
    return sim_flagged(d, store.settings.retailer_today, n % 4, order)


def _note(store: Store, n: int) -> tuple[str, str]:
    d = store.data
    po = store.next_free("sim_note_po", 1, d["purchase_orders"], lambda k: f"PO-{450300 + k}")
    receipt = store.next_free("sim_note_gr", 1, d["goods_receipts"], lambda k: f"GR-{60300 + k}")
    note = store.next_free("sim_note", 1, d["delivery_notes"], lambda k: f"DN-{4500 + k}")
    return sim_note(d, store.settings.retailer_today, n % 4, po, receipt, note)


def _question(store: Store, n: int) -> tuple[str, str]:
    d, month = store.data, _month(store)
    question_id = store.next_free("sim_question", 1, d["supplier_questions"], lambda k: f"SQ-{month}-{50 + k}")
    return sim_question(d, store.settings.retailer_today, n % 4, question_id)


def _new_product(store: Store, n: int) -> tuple[str, str]:
    d = store.data
    sku = store.next_free("sim_product", 1, d["catalogue_products"], lambda k: f"NP-{9000 + k}")
    return sim_new_product(d, store.settings.retailer_today, n % 4, sku)


def _promotion(store: Store, n: int) -> tuple[str, str]:
    d = store.data
    promo_id = store.next_free("sim_promotion", 1, d["promotions"], lambda k: f"PM-{3200 + k}")
    return sim_promotion(d, store.settings.retailer_today, n % 4, promo_id)


def _recall(store: Store, n: int) -> tuple[str, str]:
    d = store.data
    batch_id = store.next_free("sim_batch", 1, d["batches"], lambda k: f"BT-{90000 + k}")
    return sim_recall(d, store.settings.retailer_today, n % 4, batch_id)


def _count(store: Store, n: int) -> tuple[str, str]:
    d, month = store.data, _month(store)
    cid = store.next_free("sim_count", 1, d["stock_counts"], lambda k: f"SC-{month}-{k:02d}")
    return sim_count(d, store.settings.retailer_today, n % 4, cid)


def _shift_end(store: Store, n: int) -> tuple[str, str]:
    # four sites in turn for the retailer date, then the same four for the day before, and so on
    return sim_shift_end(store.data, store.settings.retailer_today, n % 4, n // 4)


def _incident(store: Store, n: int) -> tuple[str, str]:
    d, month = store.data, _month(store)
    account_id = store.next_free("sim_incident", 1, d["incident_accounts"], lambda k: f"IA-{month}-{50 + k}")
    return sim_incident(d, store.settings.retailer_today, n % 4, account_id)


MAKERS = {"supplier-invoice": _invoice, "food-safety-records": _records, "site-visit": _visit, "customer-ticket": _ticket,
          "return-request": _return, "complaint": _complaint, "public-review": _review, "flagged-order": _flagged,
          "delivery-note": _note, "supplier-question": _question,
          "new-product": _new_product, "promotion-ended": _promotion, "recalled-batch": _recall, "stock-count": _count,
          "shift-end": _shift_end, "incident-account": _incident}


def simulate(store: Store, kind: str, wait: bool = False) -> dict:
    with store.lock:
        n = store.simulated.get(kind, 0)
        store.simulated[kind] = n + 1
        item_id, message = MAKERS[kind](store, n)
        store.save()
    queued = dispatch(store, kind, item_id, message, wait=wait)
    return {"event_type": kind, "item_id": item_id, "system": SYSTEM_OF[kind], "message": message, "deliveries": queued}

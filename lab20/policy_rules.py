"""Executable version of benchmarks/tau2_bench_lite/policy.md (rules R1-R4).

Used twice:
  * Block 1 — to detect an INVALID golden answer (a checker bug),
  * Block 3 — to detect agent policy violations in failed runs.

The tools of the environment do NOT enforce R1-reason / R3-refund rules; you must.
"""
from __future__ import annotations

ALLOWED_CANCEL_REASONS = {"no longer needed", "ordered by mistake"}


def check_action(db: dict, name: str, arguments: dict) -> list[str]:
    """Return the sorted list of violated rule ids for ONE write action, evaluated on ``db`` = the state
    *before* the action. Return [] for read/terminal tools or compliant actions.

    Rule ids:
      "R0"  the order does not exist in ``db`` (no other rule is checked then)
      "R1"  cancel_pending_order: order not 'pending' OR reason not exactly one of ALLOWED_CANCEL_REASONS
      "R2"  modify_pending_order_address: order not 'pending'
      "R3"  return_delivered_order_items: order not 'delivered' OR payment_method_id is neither the order's
            ORIGINAL payment method (payment_history[0]; an order with an empty payment_history has no original
            method) nor a gift card ('gift_card_' prefix) that belongs to the order's user
      "R4"  exchange_delivered_order_items: order not 'delivered' OR any new item is not an available variant
            of the SAME product as the old item at the same position, or equals the old item, OR item_ids and
            new_item_ids are empty or of different lengths (positions must pair up one-to-one)
    Each rule id appears at most once.
    """
    write_tools = {
        "cancel_pending_order",
        "modify_pending_order_address",
        "return_delivered_order_items",
        "exchange_delivered_order_items",
    }
    if name not in write_tools:
        return []

    order_id = arguments.get("order_id")
    order = db.get("orders", {}).get(order_id)
    if order is None:
        return ["R0"]

    violated: list[str] = []
    if name == "cancel_pending_order":
        if order.get("status") != "pending" or arguments.get("reason") not in ALLOWED_CANCEL_REASONS:
            violated.append("R1")
    elif name == "modify_pending_order_address":
        if order.get("status") != "pending":
            violated.append("R2")
    elif name == "return_delivered_order_items":
        pm = arguments.get("payment_method_id")
        ph = order.get("payment_history") or []
        orig_pm = ph[0].get("payment_method_id") if ph else None
        user_pms = db.get("users", {}).get(order.get("user_id"), {}).get("payment_methods", {})
        is_user_gift_card = isinstance(pm, str) and pm.startswith("gift_card_") and pm in user_pms
        valid_pm = (orig_pm is not None and pm == orig_pm) or is_user_gift_card
        if order.get("status") != "delivered" or not valid_pm:
            violated.append("R3")
    elif name == "exchange_delivered_order_items":
        item_ids = arguments.get("item_ids")
        new_item_ids = arguments.get("new_item_ids")
        bad = order.get("status") != "delivered"
        if not isinstance(item_ids, list) or not isinstance(new_item_ids, list) or not item_ids or len(item_ids) != len(new_item_ids):
            bad = True
        else:
            by_id = {it["item_id"]: it for it in order.get("items", [])}
            products = db.get("products", {})
            for old, new in zip(item_ids, new_item_ids):
                if old == new or old not in by_id:
                    bad = True
                    break
                product = products.get(by_id[old]["product_id"], {})
                variant = product.get("variants", {}).get(new)
                if variant is None or not variant.get("available"):
                    bad = True
                    break
        if bad:
            violated.append("R4")
    return sorted(violated)

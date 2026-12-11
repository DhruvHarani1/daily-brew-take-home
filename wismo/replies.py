# replies.py: a suggested reply for a ticket, based on the customer's latest order status.
# Support edits it before sending, so it only has to be a good first draft.
from datetime import datetime

TEMPLATES = {
    "packed": ("Hi {first}, your order {order_id} ({items}) is packed and will be handed to the "
               "courier within 1–2 business days. We'll message you the tracking number as soon as it ships."),
    "shipped": ("Hi {first}, your order {order_id} shipped with {courier}{shipped_on} "
                "(tracking number {awb}). Delivery usually takes 3–7 business days to pin code {pincode}."),
    "shipped_stuck": ("Hi {first}, I'm sorry your order {order_id} is taking longer than usual. It shipped "
                      "with {courier}{shipped_on} (tracking number {awb}). I've raised it with "
                      "{courier} and we'll update you as soon as we hear back."),
    "delivered": ("Hi {first}, our records show order {order_id} was delivered to pin code {pincode}. "
                  "If you haven't received it, reply here and we'll open a missing-package check with "
                  "{courier} right away."),
    "returned": ("Hi {first}, order {order_id} came back to us from {courier}. We can send it again or "
                 "refund ₹{total} to your original payment method within 5–7 business days. "
                 "Which would you prefer?"),
}
NO_ORDER = "Hi, we couldn't find an order on this number. Could you share your order ID?"


def suggest_reply(order, stuck=False):
    if order is None:
        return NO_ORDER
    key = "shipped_stuck" if order["status"] == "shipped" and stuck else order["status"]
    if key not in TEMPLATES:
        return f"Hi {order['customer_name'].split()[0]}, thanks for reaching out. Let me check order {order['order_id']} and get back to you."
    # The 4 sample orders have no shipped_at: then we leave the date out rather than guess it.
    shipped_on = (" on " + datetime.fromisoformat(order["shipped_at"]).strftime("%d %b")
                  if order["shipped_at"] else "")
    return TEMPLATES[key].format(first=order["customer_name"].split()[0], shipped_on=shipped_on,
                                 **{k: order[k] for k in order.keys()})

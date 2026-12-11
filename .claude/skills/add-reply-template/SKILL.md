---
name: add-reply-template
description: "Add or change a suggested reply in the Part C Where-is-my-order tool (wismo/replies.py). Use for a new order status or new wording."
---

# add-reply-template

1. Read `wismo/replies.py` and `tests/test_wismo.py::test_reply_for_each_status`.
2. Write the test first: one `assertIn` for the new status or wording. Run it and see it fail.
3. Add the template to `TEMPLATES`. Use only fields that exist in `orders.csv` (plus `first` and `shipped_on`). Indian formats: ₹, "27 Nov", pin code.
4. Facts in a reply (days, refund time) must match `/kb`. Don't promise what the KB doesn't say.
5. Run all tests, then check it on the page: `python wismo/web.py`.

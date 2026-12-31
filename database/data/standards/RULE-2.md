# RULE-2: Check ownership on the server

Any request handler that reads or changes a customer's record must check, on the server, that the signed-in user owns the record or has a support role. Being signed in is not enough. A hidden button or a hard to guess ID is not a check.

Exceptions:
- Public catalog data (products, categories, store opening hours) needs no ownership check.
- Internal batch jobs have no signed-in user, so this rule does not apply to them.

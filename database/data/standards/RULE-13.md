# RULE-13: Mask personal data in logs

Names, email addresses, phone numbers and postal addresses must be masked before they are written to a log, for example `n***@example.com`. Internal numeric IDs such as `customer_id` may be logged in full. The audit log is an exception: it has restricted access and must keep the full email address of the staff member who acted.

For API keys, tokens and passwords, RULE-12 applies, and masking is not enough.

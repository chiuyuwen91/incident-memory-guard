# RULE-16: Message broker consumers

Acknowledge a message only after its work is finished and saved. After 5 failed deliveries, move the message to the dead letter queue and raise an alert. Never put a failed message back without a delivery limit.

In-process queues (for example Python's `queue.Queue`) are not a message broker. They have no acknowledgement or redelivery, so this rule does not apply to them.

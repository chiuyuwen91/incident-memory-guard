# RULE-8: Retry at one layer only

If a client library or a lower function already retries a call, do not wrap it in another retry loop. Attempts multiply: 3 inside 4 is 12 calls, not 7. Pick one layer and turn retries off in the others.

Exception: a message broker may deliver a failed job again even if the job retried a network call itself, because broker deliveries have their own limit (see RULE-16).

RULE-7 still sets the limit and the delay for the one layer that does retry.

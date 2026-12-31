# RULE-18: Money and time formats

Money: store and calculate with integer cents or `Decimal`. Never use floating point for an amount that is charged, refunded or reported.

Time: store timestamps in UTC with a time zone, and schedule jobs in UTC. Convert to local time only for display.

Exceptions: charts and rough estimates may use floats if the number is never charged. A job that must follow store opening hours may use local time, but it must handle the two days a year when the clocks change.

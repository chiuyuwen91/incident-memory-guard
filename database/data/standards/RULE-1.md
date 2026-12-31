# RULE-1: No database query per row inside a loop

Do not run one query for each item of a list. Load the rows with a single query (a join, or `WHERE id IN (...)` with bound parameters) and then loop over the result in memory.

Exception: one-time admin scripts, and loops over a fixed list of 10 items or fewer that is written in the code.

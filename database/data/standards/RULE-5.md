# RULE-5: Remove or rename a column in two releases

During a deploy, old and new code run at the same time. First release: add the new column, write to both, and stop reading the old one. Second release, at least one day later: drop the old column.

This does not apply to a column that no released code has ever read or written.

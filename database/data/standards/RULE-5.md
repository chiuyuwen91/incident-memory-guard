# RULE-5: Remove or rename a column in two releases

During a deploy, old and new code run at the same time.

1. First release: add the new column, write to both, and keep reading the old one.
2. Copy the old values into the new column (see RULE-4 for large tables).
3. Second release, at least one day later: use only the new column.
4. Drop the old column after every server runs the second release.

This does not apply to a column that no released code has ever read or written.

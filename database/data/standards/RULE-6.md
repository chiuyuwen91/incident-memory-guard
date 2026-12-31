# RULE-6: Treat every uploaded file as untrusted

- Check the size before reading the file into memory. The limit is 10 MB unless the endpoint documents a different one.
- Check the type from the file content, not from the file name.
- Never use the name sent by the client as a path on our disk. Generate a new name.

Files produced by our own build pipeline are not uploads and are not covered.

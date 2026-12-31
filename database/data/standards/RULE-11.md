# RULE-11: Close what you open

Connections, sessions and streams that our code opens must be closed on every path, including the error path. Use a `with` block or `finally`.

Not covered:
- One shared client or pool that is created at startup and lives as long as the process.
- One-line helper calls such as `requests.get(...)`, which close their own session. A call with `stream=True` is covered, because it stays open until it is read or closed.

# RULE-17: Check settings at startup

A service must read all required settings when it starts, convert them to the right type, and refuse to start if one is missing or invalid. Do not fall back to a test value. The text "false" is not the boolean false, so parse it.

Exception: an optional setting may have a default if the default is documented and the service logs a warning when it is used. Never log the value of a secret setting (RULE-12).

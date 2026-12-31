# RULE-14: Changes to shared data must be atomic

Do not read a shared value, decide in code, and then write it back as separate steps. Two requests can read the same value. Use one conditional statement (`UPDATE ... SET stock = stock - 1 WHERE stock >= 1`), a row lock, or a unique constraint.

A scheduled job that is deployed on more than one server must take a lock before it runs.

Not covered: values that only one thread writes, such as a stop flag set by a signal handler.

# RULE-10: Cache entries need an expiry time and a complete key

Every cache entry must have an expiry time. If the cached value belongs to one customer, the cache key must contain the customer ID.

Exception to the expiry part: data that only changes with a new release, such as the list of country codes.

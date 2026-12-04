# Security boundaries

Pass in parsed JSON-shaped records before handing output to serializers, loggers, providers or queues. Convert ORM values, rows, request wrappers and model instances explicitly. Bind a policy to each approved destination. Untrusted configuration can define placement and masking behavior, so authorize policy changes like code changes.

Node rejects JavaScript proxies with a built-in predicate and inspects own data descriptors. Apply the engine in a process where global intrinsics and dependencies are trusted. Python rejects dictionary subclasses, nonexact containers, non-string keys and executable values in JSON payloads. Trusted strategy options and callback references should originate in local application code.

A failed transformation returns a typed error. On HTTP use the application's error response. On queue retries keep the original in the already approved source system. In logs emit a controlled event and the error code. When a required check fails, avoid fallback to a raw record. Limits apply after decoding, so enforce separate body sizes and parser limits at ingress.

Diagnostics contain policy and rule IDs from configuration. Keep identifying data out of those fields. Exposing or retaining reports is an application decision. The engine cannot erase the original input or process memory. A custom callable may access any privileges available to application code.

# Agent Retry Planner

A pure Python decision core for deciding whether an agent tool call should be retried, stopped, or reconciled. It demonstrates attempt budgets, bounded exponential backoff, server `Retry-After` minimums and deadline-aware planning without executing external actions.

```python
from retry_planner import Outcome, Policy, decide
result = decide(Outcome.RATE_LIMIT, attempts=2, idempotent=True,
                elapsed=3, deadline=30, policy=Policy(), retry_after=5)
assert (result.action, result.delay) == ('retry', 5)
```

`attempts` includes the initial call. The caller supplies elapsed time and deadline relative to the same monotonic origin. A retry must start strictly before the deadline. Server-specified `retry_after` is a minimum and can exceed the local backoff cap. Unknown outcomes are always marked for reconciliation; non-idempotent retryable operations are also routed to reconciliation. The caller is responsible for classifying outcomes and establishing idempotency; a timeout alone cannot establish failure. Invalid numeric values are rejected.

Try `python -m retry_planner rate_limit --attempts 2 --idempotent --elapsed 3 --deadline 30 --retry-after 5` and `python -m unittest discover -s tests -v`.

## Boundaries

This is a deterministic planning library, not an HTTP client, persistent queue, distributed rate limiter, exactly-once guarantee or tool executor. No jitter is included; real deployments need appropriate jitter, transport timeouts, durable state, observability, and provider-specific semantics. A decision to reconcile is not proof that an action failed or succeeded.

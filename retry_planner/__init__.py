"""Pure retry decisions: no I/O, no sleeping, no tool execution."""
from dataclasses import dataclass
from enum import Enum
import math


class Outcome(str, Enum):
    TRANSIENT = 'transient'
    RATE_LIMIT = 'rate_limit'
    PERMANENT = 'permanent'
    UNKNOWN = 'unknown'


@dataclass(frozen=True)
class Policy:
    max_attempts: int = 4  # includes the initial call
    base_delay: float = 1.0
    max_delay: float = 30.0

    def __post_init__(self):
        if type(self.max_attempts) is not int or self.max_attempts < 1:
            raise ValueError('max_attempts must be a positive integer')
        if not all(math.isfinite(x) and x >= 0 for x in (self.base_delay, self.max_delay)):
            raise ValueError('delays must be finite and nonnegative')
        if self.base_delay > self.max_delay:
            raise ValueError('base_delay cannot exceed max_delay')


@dataclass(frozen=True)
class Decision:
    action: str
    reason: str
    delay: float | None = None


def decide(outcome: Outcome, *, attempts: int, idempotent: bool, elapsed: float,
           deadline: float, policy: Policy, retry_after: float | None = None) -> Decision:
    """Choose retry / stop / reconcile without sending a request.

    elapsed and deadline use the same caller-supplied monotonic time origin; deadlines
    cap when the next attempt may start, not when the operation is expected to finish.
    """
    if not isinstance(outcome, Outcome):
        raise ValueError('outcome must be an Outcome')
    if type(attempts) is not int or attempts < 1:
        raise ValueError('attempts must include at least the first attempt')
    if type(idempotent) is not bool:
        raise ValueError('idempotent must be boolean')
    if not all(math.isfinite(v) and v >= 0 for v in (elapsed, deadline)):
        raise ValueError('times must be finite and nonnegative')
    if retry_after is not None and (not math.isfinite(retry_after) or retry_after < 0):
        raise ValueError('retry_after must be finite and nonnegative')
    if outcome is Outcome.UNKNOWN:
        return Decision('reconcile', 'outcome_unknown')
    if outcome is Outcome.PERMANENT:
        return Decision('stop', 'permanent_failure')
    if not idempotent:
        return Decision('reconcile', 'non_idempotent_operation')
    if attempts >= policy.max_attempts:
        return Decision('stop', 'attempt_limit')
    # Limit exponent before exponentiation; avoid overflow even with extreme attempt counts.
    exponent = min(attempts - 1, 1023)
    try:
        delay = min(policy.max_delay, math.ldexp(policy.base_delay, exponent))
    except OverflowError:
        delay = policy.max_delay
    if outcome is Outcome.RATE_LIMIT and retry_after is not None:
        delay = max(delay, retry_after)  # honor server minimum, even over configured backoff cap
    if elapsed + delay >= deadline:
        return Decision('stop', 'deadline_exhausted')
    return Decision('retry', 'retryable', delay)

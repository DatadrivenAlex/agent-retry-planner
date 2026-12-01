import argparse
import json
from dataclasses import asdict
from . import Outcome, Policy, decide


def main():
    p = argparse.ArgumentParser(description='Plan a safe next retry; does not execute tools')
    p.add_argument('outcome', choices=[x.value for x in Outcome])
    p.add_argument('--attempts', type=int, required=True)
    p.add_argument('--idempotent', action='store_true')
    p.add_argument('--elapsed', type=float, required=True)
    p.add_argument('--deadline', type=float, required=True)
    p.add_argument('--retry-after', type=float)
    args = p.parse_args()
    try:
        result = decide(Outcome(args.outcome), attempts=args.attempts, idempotent=args.idempotent,
                        elapsed=args.elapsed, deadline=args.deadline, policy=Policy(), retry_after=args.retry_after)
    except ValueError as exc:
        p.error(str(exc))
    print(json.dumps(asdict(result)))


if __name__ == '__main__':
    main()

"""Fit an anchored panel or enumerate its population risk in a synthetic world."""

import argparse
import json
from pathlib import Path

from .model import dependence, fit
from .study import study


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    train = sub.add_parser(
        "fit", help="Infer held-back outcomes from a vote matrix and partial references"
    )
    train.add_argument("input", type=Path)
    train.add_argument("--ignore-abstentions", action="store_true")
    train.add_argument(
        "--dependence",
        action="store_true",
        help="Report within-class acceptance covariance for fully assigned panels",
    )
    trial = sub.add_parser("study", help="Reproduce the selective review experiment")
    trial.add_argument("--seed", type=int, default=409)
    trial.add_argument("--repeats", type=int, default=48)
    trial.add_argument("--size", type=int, default=1000)
    args = parser.parse_args()
    try:
        if args.command == "fit":
            pairs = json.loads(args.input.read_text())
            if not isinstance(pairs, dict) or set(pairs) not in (
                {"votes", "labels"},
                {"votes", "labels", "inclusion"},
            ):
                raise ValueError("Input must contain votes and labels")
            inclusion = pairs.pop("inclusion", None)
            if inclusion is not None and not args.dependence:
                raise ValueError(
                    "Inclusion probabilities are used by --dependence only"
                )
            model = fit(**pairs, ignore_abstentions=args.ignore_abstentions)
            result = model.report(**pairs)
            if args.dependence:
                result["raw_dependence"] = dependence(**pairs)
                if inclusion is not None:
                    result["weighted_dependence"] = dependence(
                        **pairs, inclusion=inclusion
                    )
        else:
            result = study(seed=args.seed, size=args.size, repeats=args.repeats)
        print(json.dumps(result, allow_nan=False, indent=2))
    except (ArithmeticError, ValueError, TypeError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

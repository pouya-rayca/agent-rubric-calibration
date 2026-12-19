"""Estimate false alarms and sensitivity under planted position bias."""

import json

import numpy as np

from .audit import audit


def trial(rng, p, tasks):
    rows = []
    for t in range(tasks):
        winner = int(rng.random() >= p)
        flip = int(rng.integers(2))
        for j in range(2):
            rows.append(
                {
                    "task": t,
                    "identifier": str(j ^ flip),
                    "position": j,
                    "correct": int(j == winner),
                }
            )
    return rows


def experiment():
    rng = np.random.default_rng(42)
    out = []
    for p in [0.5, 0.75, 1.0]:
        counts = {"initial": 0, "position": 0, "either": 0}
        for _ in range(30):
            data = {
                "rows": trial(rng, p, 16),
                "seed": int(rng.integers(100000)),
                "draws": 199,
            }
            results = audit(data, {})
            flagged = [k for k, r in results.items() if r["adjusted_p"] <= 0.05]
            for key in flagged:
                counts[key] += 1
            counts["either"] += int(bool(flagged))
        out.append({"first_correct_probability": p, "trials": 30, "rejections": counts})
    return out


if __name__ == "__main__":
    print(json.dumps(experiment(), sort_keys=True, allow_nan=False, indent=2))

"""Treat the first identifier character and exact position as categorical predictors. Center correctness within each task and measure how much residual variation each predictor explains. Permute labels within tasks and compare both statistics to the maximum null statistic in each draw. Small adjusted p-values warrant inspection for confounding or leaked labels."""

from collections import defaultdict

import numpy as np


def audit(data, result):
    rows = data["rows"]
    tasks = defaultdict(list)
    for i, r in enumerate(rows):
        tasks[r["task"]].append(i)
    y = np.array([r["correct"] for r in rows], float)
    for ix in tasks.values():
        y[ix] -= y[ix].mean()
    if not np.any(y):
        return {"status": "no within-task variation"}
    codes = [
        np.unique(vals, return_inverse=True)[1]
        for vals in ([r["identifier"][0] for r in rows], [r["position"] for r in rows])
    ]

    def stats(z):
        return np.array(
            [
                np.sum(np.bincount(c, weights=z) ** 2 / np.bincount(c)) / (z @ z)
                for c in codes
            ]
        )

    observed = stats(y)
    rng = np.random.default_rng(data.get("seed", 0))
    n = data.get("draws", 1000)
    count = np.ones(2)
    for _ in range(n):
        perm = y.copy()
        for ix in tasks.values():
            perm[ix] = rng.permutation(y[ix])
        count += stats(perm).max() >= observed - 1e-12
    return {
        name: {"explained": float(s), "adjusted_p": float(c / (n + 1))}
        for name, s, c in zip(["initial", "position"], observed, count)
    }

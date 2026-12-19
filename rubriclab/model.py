"""Within-submission regrading and task-level uncertainty."""

from collections import defaultdict

import numpy as np


def grade(rubric, scores, visible):
    total = sum(rubric.values())
    accessible = sum(w for k, w in rubric.items() if k in visible)
    full = sum(w * scores[k] for k, w in rubric.items()) / total
    partial = sum(w * scores[k] for k, w in rubric.items() if k in visible)
    return {
        "score": full,
        "visible_score": partial / accessible if accessible else None,
        "hidden_weight": 1 - accessible / total,
    }


def validate(d):
    keys = set()
    for rubric in [d["old"], d["new"]]:
        if not rubric or any(not np.isfinite(w) or w <= 0 for w in rubric.values()):
            raise ValueError("invalid rubric")
        keys.update(rubric)
    positions = set()
    ids = set()
    for row in d["rows"]:
        if not keys <= row["scores"].keys() or any(
            not 0 <= v <= 1 for v in row["scores"].values()
        ):
            raise ValueError("missing or invalid score")
        if not isinstance(row["visible"], list) or not set(row["visible"]) <= keys:
            raise ValueError("unknown criterion")
        key = row["task"], row["position"]
        identity = row["task"], row["identifier"]
        if (
            key in positions
            or identity in ids
            or not isinstance(identity[1], str)
            or not identity[1]
            or type(key[1]) != int
            or row["correct"] not in (0, 1)
        ):
            raise ValueError("invalid row metadata")
        positions.add(key)
        ids.add(identity)
    n = d.get("draws", 1000)
    if type(n) != int or not 1 <= n <= 100000 or not positions:
        raise ValueError("check rows and draws")


def analyze(data):
    validate(data)
    records = []
    grouped = defaultdict(list)
    for r in data["rows"]:
        a, b = [grade(data[k], r["scores"], r["visible"]) for k in ("old", "new")]
        delta = b["score"] - a["score"]
        grouped[r["task"]].append(delta)
        records.append(
            {
                "task": r["task"],
                "identifier": r["identifier"],
                "old": a,
                "new": b,
                "delta": delta,
            }
        )
    means = np.array([np.mean(v) for v in grouped.values()])
    rng = np.random.default_rng(data.get("seed", 0))
    samples = [
        rng.choice(means, size=len(means)).mean()
        for _ in range(data.get("draws", 1000))
    ]
    return {
        "submissions": records,
        "tasks": len(means),
        "mean_delta": float(means.mean()),
        "interval": np.quantile(samples, [0.025, 0.975]).tolist(),
    }

"""Finite-world population risk under selective review of four judges."""

from dataclasses import dataclass
from itertools import product

import numpy as np

from .model import Model, dependence, fit, supervised


@dataclass(frozen=True)
class World:
    judge: Model
    common_flip: float

    def __post_init__(self):
        if not 0 <= self.common_flip <= 1 or self.judge.confusion.shape[2] != 3:
            raise ValueError("Invalid common flip rate or vote alphabet")

    def enumerate(self):
        """Return P(Y=y, V=v) over every possible complete vote vector."""
        j = self.judge.confusion.shape[1]
        if j > 10:
            raise ValueError("Enumeration is intended for small panels")
        votes = np.array(list(product(range(3), repeat=j)))
        conditional = np.prod(self.judge.confusion[:, np.arange(j), votes], axis=2)
        mixed = (1 - self.common_flip) * conditional + self.common_flip * conditional[
            ::-1
        ]
        mass = mixed * self.judge.prior[:, None]
        return votes, mass


def generate(informative=True, common_flip=0.0):
    # Rows are conditional on a shared perceived class, after any common flip.
    correct = np.array([[0.91, 0.73, 0.77, 0.66], [0.82, 0.81, 0.65, 0.79]])
    abstain = np.array([[0.04, 0.05, 0.06, 0.12], [0.44, 0.47, 0.29, 0.12]])
    if not informative:
        abstain[:] = abstain.mean(axis=0)
    positive = correct.copy()
    positive[0] = 1 - positive[0]
    table = np.stack(
        [(1 - positive) * (1 - abstain), positive * (1 - abstain), abstain], axis=2
    )
    return World(Model(0.36, table), common_flip)


def selection(votes):
    """Review candidates with disagreement or multiple abstentions more often."""
    split = (votes == 0).any(axis=1) & (votes == 1).any(axis=1)
    return np.where(split | ((votes == 2).sum(axis=1) >= 2), 0.55, 0.04)


def majority(votes):
    """Tie and all-abstain cases get a fair coin."""
    margin = (votes == 1).sum(axis=1) - (votes == 0).sum(axis=1)
    return 0.5 + 0.5 * np.sign(margin)


def risk(mass, probabilities):
    """Misclassification counts random tie breaking in expectation."""
    m = np.asarray(mass)
    p = np.asarray(probabilities)
    if p.ndim != 1 or m.shape != (2, len(p)) or not np.all((0 <= p) & (p <= 1)):
        raise ValueError("Expected one probability per vote pattern")
    if (m < 0).any() or not np.isclose(m.sum(), 1):
        raise ValueError("Population mass must sum to one")
    choose_one = 0.5 + 0.5 * np.sign(p - 0.5)
    brier = m[0] @ p**2 + m[1] @ (1 - p) ** 2
    error = m[0] @ choose_one + m[1] @ (1 - choose_one)
    bias = m.sum(axis=0) @ p - m[1].sum()
    return np.array([brier, error, bias], float)


def _summarize(values):
    mean = values.mean(axis=0)
    standard_error = values.std(axis=0, ddof=1) / np.sqrt(len(values))
    return {"mean": mean.tolist(), "mcse": standard_error.tolist()}


def _condition(world, rng, repeats, size):
    patterns, mass = world.enumerate()
    propensity = selection(patterns)
    # All estimators see exactly the same sampled items and reference decisions.
    estimates = {
        k: []
        for k in ("majority", "anchors", "weighted", "silent", "anchored_em", "oracle")
    }
    counts = []
    diagnostics = []
    covariances = []
    for _ in range(repeats):
        ids = rng.choice(mass.size, p=mass.ravel(), size=size)
        truth, pattern = np.divmod(ids, len(patterns))
        votes = patterns[pattern]
        inclusion = propensity[pattern]
        labeled = rng.random(size) < inclusion
        labels = np.where(labeled, truth, -1)
        if len(np.unique(truth[labeled])) != 2:
            raise ValueError(
                "Training sample missed a reference class. Increase --size"
            )
        counts.append([labeled.sum(), truth[labeled].mean()])
        full = fit(votes, labels)
        silent = fit(votes, labels, ignore_abstentions=True)
        if not full.converged or not silent.converged:
            raise ArithmeticError("An EM fit failed to converge")
        diagnostic = np.max(
            np.abs(full.model.confusion[1, :, 2] - full.model.confusion[0, :, 2])
        )
        diagnostics.append([len(full.objective) - 1, diagnostic])
        raw = dependence(votes, labels)
        weighted = dependence(votes, labels, inclusion)
        covariances.append([d["mean_accept_covariance"] for d in raw + weighted])
        predictions = {
            "majority": majority(patterns),
            "anchors": supervised(votes, labels).predict(patterns),
            "weighted": supervised(votes, labels, inclusion=inclusion).predict(
                patterns
            ),
            "silent": silent.model.predict(patterns),
            "anchored_em": full.model.predict(patterns),
            "oracle": mass[1] / mass.sum(axis=0),
        }
        for name, p in predictions.items():
            estimates[name].append(risk(mass, p))
    arrays = {name: np.asarray(rows) for name, rows in estimates.items()}
    full = arrays["anchored_em"]
    return {
        "common_flip": world.common_flip,
        "true_confusion_given_perceived_class": world.judge.confusion.tolist(),
        "expected_reference_fraction": float(mass.sum(axis=0) @ propensity),
        "expected_positive_fraction_among_references": float(
            (mass[1] @ propensity) / (mass.sum(axis=0) @ propensity)
        ),
        "reference_count_and_positive_fraction": _summarize(np.array(counts)),
        "em_steps_and_max_estimated_abstention_gap": _summarize(np.array(diagnostics)),
        "mean_accept_covariance_raw_0_raw_1_weighted_0_weighted_1": _summarize(
            np.array(covariances)
        ),
        "metrics": {name: _summarize(rows) for name, rows in arrays.items()},
        "paired_em_minus_baseline": {
            name: _summarize(full - rows)
            for name, rows in arrays.items()
            if name != "anchored_em"
        },
    }


def study(*, seed=409, repeats=48, size=1000):
    if type(repeats) != int or repeats < 2 or type(size) != int or size < 10:
        raise ValueError("Need at least two repeats and ten items")
    scenarios = [
        ("neutral_abstention", generate(False)),
        ("informative_abstention", generate()),
        ("common_error", generate(True, 0.2)),
    ]
    streams = np.random.SeedSequence(seed).spawn(len(scenarios))
    return {
        "seed": seed,
        "repeats": repeats,
        "size": size,
        "pass_prevalence": 0.36,
        "metric_order": [
            "brier",
            "classification_error",
            "mean_prediction_minus_prevalence",
        ],
        "scenarios": {
            name: _condition(world, np.random.default_rng(stream), repeats, size)
            for (name, world), stream in zip(scenarios, streams, strict=True)
        },
    }

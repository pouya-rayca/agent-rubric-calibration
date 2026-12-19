"""Conditional-independence latent model, with observed labels clamped in EM."""

from dataclasses import dataclass

import numpy as np


def _codes(values, dimensions, allowed):
    x = np.asarray(values)
    if x.ndim != dimensions or not x.size or x.dtype.kind not in "iu":
        raise ValueError(f"Expected nonempty {dimensions}-dimensional integer input")
    if not np.isin(x, allowed).all():
        raise ValueError(f"Expected codes from {allowed}")
    return x.astype(int)


def _votes(values, classes):
    votes = _codes(values, 2, [-1, 0, 1, 2])
    if classes == 2:
        votes[votes == 2] = -1
    # A missing vote contributes zero to every sufficient statistic.
    return (
        (votes[:, :, None] == np.arange(classes)).astype(float).reshape(len(votes), -1)
    )


def _training(votes, labels, ignore_abstentions):
    y = _codes(labels, 1, [-1, 0, 1])
    classes = 2 if ignore_abstentions else 3
    x = _votes(votes, classes)
    if len(x) != len(y):
        raise ValueError("Provide one reference status per item")
    if not all(np.any(y == label) for label in (0, 1)):
        raise ValueError("Anchor at least one item in each class")
    return x, y, classes


@dataclass(frozen=True)
class Model:
    """The last axis contains reject, accept and optionally abstain."""

    prevalence: float
    confusion: np.ndarray

    def __post_init__(self):
        a = np.array(self.confusion, dtype=float, copy=True)
        if not 0 < self.prevalence < 1:
            raise ValueError("Prevalence must lie in (0,1)")
        if a.ndim != 3 or a.shape[0] != 2 or not a.shape[1] or a.shape[2] not in (2, 3):
            raise ValueError("Expected confusion[truth,judge,outcome]")
        if (a <= 0).any() or not np.allclose(a.sum(axis=2), 1, atol=1e-12, rtol=0):
            raise ValueError(
                "Expected positive categorical probabilities summing to one"
            )
        a.flags.writeable = False
        object.__setattr__(self, "confusion", a)

    @property
    def prior(self):
        return np.array([1 - self.prevalence, self.prevalence])

    def _joint(self, x):
        if x.shape[1] != self.confusion[0].size:
            raise ValueError("Judge count differs from fitted panel")
        return np.log(self.prior) + x @ np.log(self.confusion.reshape(2, -1)).T

    def predict(self, votes):
        """Posterior pass probabilities using only the supplied votes."""
        joint = self._joint(_votes(votes, self.confusion.shape[2]))
        return np.exp(joint[:, 1] - np.logaddexp(joint[:, 0], joint[:, 1]))


def _maximize(x, weights, classes, smoothing):
    if not np.isfinite(smoothing) or smoothing <= 0:
        raise ValueError("Use finite positive smoothing")
    counts = (weights.T @ x).reshape(2, -1, classes) + smoothing
    priors = weights.sum(axis=0) + smoothing
    return Model(
        float(priors[1] / priors.sum()), counts / counts.sum(axis=2, keepdims=True)
    )


def _reference_weights(y):
    return (y[:, None] == np.arange(2)).astype(float)


def _inclusion(y, inclusion):
    p = np.asarray(inclusion, dtype=float) if inclusion is not None else np.ones(len(y))
    if p.shape != y.shape or not np.all((0 < p) & (p <= 1)):
        raise ValueError("Require one inclusion probability in (0,1] per row")
    if np.min(p) <= len(y) / np.finfo(float).max:
        raise ValueError("Inverse inclusion weights exceed numeric range")
    return p


def supervised(votes, labels, *, inclusion=None, smoothing=0.5):
    """Fit on references alone, optionally with inverse inclusion weights."""
    x, y, classes = _training(votes, labels, False)
    weights = _reference_weights(y)
    weights /= _inclusion(y, inclusion)[:, None]
    return _maximize(x, weights, classes, smoothing)


@dataclass(frozen=True)
class Fit:
    model: Model
    objective: tuple[float, ...]
    converged: bool

    def report(self, votes, labels):
        _, y, _ = _training(votes, labels, self.model.confusion.shape[2] == 2)
        p = self.model.predict(votes)
        return {
            "prevalence": self.model.prevalence,
            "confusion": self.model.confusion.tolist(),
            "steps": len(self.objective) - 1,
            "converged": self.converged,
            "penalized_log_likelihood": self.objective[-1],
            "anchor_counts": np.bincount(y[y >= 0], minlength=2).tolist(),
            "unknown_predictions": [
                {"index": int(i), "pass_probability": float(p[i])}
                for i in np.flatnonzero(y < 0)
            ],
        }


def fit(
    votes,
    labels,
    *,
    ignore_abstentions=False,
    smoothing=0.5,
    tolerance=1e-10,
    max_steps=500,
):
    """Run EM from an anchor-only fit. Return the complete objective trace."""
    if (
        type(max_steps) is not int
        or max_steps < 1
        or not np.isfinite(tolerance)
        or tolerance <= 0
    ):
        raise ValueError("Positive step limit and finite tolerance required")
    x, y, classes = _training(votes, labels, ignore_abstentions)
    anchored = y >= 0
    weights = _reference_weights(y)
    model = _maximize(x, weights, classes, smoothing)
    objective = []
    for step in range(max_steps + 1):
        joint = model._joint(x)
        normalizer = np.logaddexp(joint[:, 0], joint[:, 1])
        observed = normalizer.copy()
        observed[anchored] = joint[anchored, y[anchored]]
        regularizer = smoothing * (
            np.log(model.confusion).sum() + np.log(model.prior).sum()
        )
        value = float(observed.sum() + regularizer)
        objective.append(value)
        if step:
            gain = value - objective[-2]
            scale = max(1.0, abs(objective[-2]))
            if gain < -1e-12 * scale:
                raise ArithmeticError("Penalized likelihood decreased")
            if gain <= tolerance * scale:
                return Fit(model, tuple(objective), True)
        if step < max_steps:
            weights[~anchored] = np.exp(joint[~anchored] - normalizer[~anchored, None])
            model = _maximize(x, weights, classes, smoothing)
    return Fit(model, tuple(objective), False)


def dependence(votes, labels, inclusion=None):
    """Mean within-class covariance between pairs of accept indicators.

    Return the weighted plug-in statistic and effective sample size by class.
    Complete panels are needed to distinguish abstentions from unassigned judges.
    """
    codes = _codes(votes, 2, [-1, 0, 1, 2])
    _, y, _ = _training(codes, labels, False)
    if np.any(codes < 0) or codes.shape[1] < 2:
        raise ValueError(
            "Dependence check requires complete panels of at least two judges"
        )
    p = _inclusion(y, inclusion)
    output = []
    for cls in (0, 1):
        keep = y == cls
        weights = 1 / p[keep]
        weights /= weights.sum()
        v = (codes[keep] == 1).astype(float)
        centered = v - weights @ v
        cov = (centered.T * weights) @ centered
        output.append(
            {
                "class": cls,
                "mean_accept_covariance": float(
                    cov[np.triu_indices(len(cov), 1)].mean()
                ),
                "effective_count": float(1 / (weights @ weights)),
            }
        )
    return output

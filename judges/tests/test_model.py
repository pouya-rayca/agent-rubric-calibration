"""Small problems with independently calculated probabilities and objectives."""

import math
from itertools import product

import numpy as np
import pytest

from judges import Model, fit, supervised
from judges.model import dependence

V = [[0, 0], [0, 2], [1, 1], [1, 2], [1, -1], [0, 1], [2, 2]]
Y = [0, 0, 1, 1, -1, -1, -1]


def test_clamped_likelihood_by_full_assignment_enumeration():
    result = fit(V, Y)
    model = result.model
    # Sum all 8 complete-data likelihoods directly in probability space.
    probability = 0
    for extra in product([0, 1], repeat=3):
        mass = 1
        for label, row in zip(Y[:4] + list(extra), V, strict=True):
            mass *= model.prevalence if label else 1 - model.prevalence
            for j, response in enumerate(row):
                if response != -1:
                    mass *= model.confusion[label, j, response]
        probability += mass
    posterior = math.log(probability) + 0.5 * math.log(
        model.prevalence * (1 - model.prevalence) * model.confusion.prod()
    )
    assert result.objective[-1] == pytest.approx(posterior, abs=1e-12)
    assert result.converged
    assert min(np.diff(result.objective)) >= -1e-10


def test_supervised_hand_counts():
    model = supervised(V, Y)
    assert model.prevalence == 0.5
    np.testing.assert_allclose(model.confusion[0, 0], [5 / 7, 1 / 7, 1 / 7])
    np.testing.assert_allclose(model.confusion[1, 1], [1 / 7, 3 / 7, 3 / 7])


def test_inverse_sampling_matches_replication():
    weighted = supervised(V, Y, inclusion=[0.5, 1, 0.25, 1, 1, 1, 1])
    ids = [0, 0, 1, 2, 2, 2, 2, 3]
    direct = supervised([V[i] for i in ids], [Y[i] for i in ids])
    assert weighted.prevalence == direct.prevalence
    np.testing.assert_allclose(weighted.confusion, direct.confusion)


def test_all_anchored_converges_immediately():
    result = fit(V[:4], Y[:4])
    assert len(result.objective) == 2
    np.testing.assert_allclose(result.model.confusion, supervised(V, Y).confusion)


def test_row_and_column_permutations():
    base = fit(V, Y).model
    perm = fit(np.array(V)[::-1, ::-1], Y[::-1]).model
    np.testing.assert_allclose(perm.predict(np.array(V)[:, ::-1]), base.predict(V))


def test_absent_judge_and_abstention_are_distinct():
    model = Model(0.3, np.array([[[0.6, 0.3, 0.1]], [[0.1, 0.4, 0.5]]]))
    np.testing.assert_allclose(model.predict([[-1], [2]]), [0.3, 0.15 / (0.15 + 0.07)])
    binary = fit(V, Y, ignore_abstentions=True).model
    assert binary.predict([[2, 2]])[0] == pytest.approx(binary.prevalence)


def test_log_space_extreme_panel():
    table = np.repeat(np.array([[[0.9, 0.1]], [[0.1, 0.9]]]), 2000, axis=1)
    p = Model(0.2, table).predict([[1, 0] * 1000, [1] * 2000, [0] * 2000])
    np.testing.assert_allclose(p, [0.2, 1, 0])


def test_model_freezes_private_copy():
    source = np.array([[[0.5, 0.5]], [[0.5, 0.5]]])
    model = Model(0.5, source)
    source[0, 0, 0] = 0
    assert model.confusion[0, 0, 0] == 0.5
    with pytest.raises(ValueError):
        model.confusion[0, 0, 0] = 0


def test_step_limit_is_explicit():
    result = fit(V, Y, max_steps=1)
    assert not result.converged
    assert result.report(V, Y)["steps"] == 1


@pytest.mark.parametrize(
    "votes,labels",
    [
        ([], []),
        ([[1.0], [0.0]], [0, 1]),
        ([[True], [False]], [0, 1]),
        ([[3], [0]], [0, 1]),
        (V, Y[:-1]),
        (V, [0] * 7),
        (V, [1] * 7),
        (V, [0, 1, 2, 1, 0, 1, 0]),
    ],
)
def test_bad_training_panel(votes, labels):
    with pytest.raises(ValueError):
        fit(votes, labels)


def test_covariance_in_both_classes():
    rows = [[0, 0], [1, 1], [0, 1], [1, 0]]
    stats = dependence(rows, [0, 0, 1, 1], [0.5, 1, 1, 1])
    assert stats[0]["mean_accept_covariance"] == pytest.approx(2 / 9)
    assert stats[0]["effective_count"] == pytest.approx(9 / 5)
    assert stats[1]["mean_accept_covariance"] == -0.25


@pytest.mark.parametrize("bad", [0, float("nan"), 1.1])
def test_invalid_propensities(bad):
    with pytest.raises(ValueError):
        supervised(V, Y, inclusion=[bad] * len(Y))


def test_cli_dependence(tmp_path, monkeypatch, capsys):
    import json

    from judges.__main__ import main

    path = tmp_path / "panel.json"
    path.write_text(
        json.dumps({"votes": V[:4], "labels": Y[:4], "inclusion": [0.5, 0.5, 0.5, 1]})
    )
    monkeypatch.setattr("sys.argv", ["judges", "fit", str(path), "--dependence"])
    main()
    result = json.loads(capsys.readouterr().out)
    assert result["weighted_dependence"][1]["effective_count"] == pytest.approx(1.8)
    assert result["raw_dependence"][1]["effective_count"] == 2

import numpy as np
import pytest

from judges.study import generate, majority, risk, selection, study


@pytest.mark.parametrize("flip", [0, 0.2, 0.5, 1])
def test_exact_joint_mass(flip):
    w = generate(common_flip=flip)
    votes, mass = w.enumerate()
    assert len(set(map(tuple, votes))) == 81
    np.testing.assert_allclose(mass.sum(axis=1), [0.64, 0.36])
    for y in range(2):
        for j in range(4):
            observed = mass[y, votes[:, j] == 1].sum() / mass[y].sum()
            table = w.judge.confusion
            expected = (1 - flip) * table[y, j, 1] + flip * table[1 - y, j, 1]
            assert observed == pytest.approx(expected)


def test_chance_perception_erases_information():
    _, mass = generate(common_flip=0.5).enumerate()
    np.testing.assert_allclose(mass[1] / mass.sum(axis=0), 0.36)


def test_majority_and_selection_distinguish_abstentions():
    votes = np.array([[0, 1, 2, 2], [2, 2, 2, 2], [0, 0, 0, 2], [1, 2, 1, 2]])
    np.testing.assert_array_equal(majority(votes), [0.5, 0.5, 0, 1])
    np.testing.assert_array_equal(selection(votes), [0.55, 0.55, 0.04, 0.55])


def test_risk_by_manual_weighting():
    mass = np.array([[0.25, 0.25], [0.1, 0.4]])
    brier, error, bias = risk(mass, [0.5, 1])
    assert brier == pytest.approx(0.35 * 0.25 + 0.25)
    assert error == pytest.approx(0.35 * 0.5 + 0.25)
    assert bias == pytest.approx(0.35 * 0.5 + 0.65 - 0.5)


def test_seeded_replay_and_oracle_bound():
    first = study(seed=7, size=300, repeats=3)
    assert first == study(seed=7, size=300, repeats=3)
    for condition in first["scenarios"].values():
        scores = condition["metrics"]
        for method in scores.values():
            assert np.all(
                np.asarray(method["mean"][:2]) >= scores["oracle"]["mean"][:2]
            )

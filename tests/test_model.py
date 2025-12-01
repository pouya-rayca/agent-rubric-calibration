import pytest

from rubriclab.model import analyze, grade


def test_inaccessible():
    r = grade({"a": 1, "b": 3}, {"a": 1, "b": 0}, ["a"])
    assert r == dict(score=0.25, visible_score=1, hidden_weight=0.75)
    assert grade({"a": 1}, {"a": 0}, [])["visible_score"] is None


def row(t, i, a):
    return dict(
        task=t,
        position=i,
        identifier=str(i),
        correct=1,
        visible=[],
        scores={"a": a, "b": 1 - a},
    )


def test_equal_task_weights():
    r = analyze(
        dict(
            old={"a": 1},
            new={"b": 1},
            rows=[row("x", 0, 1), row("x", 1, 1), row("y", 0, 0)],
            draws=50,
        )
    )
    assert r["mean_delta"] == 0


@pytest.mark.parametrize("rows", [[], [row("x", 0, 2)], [row("x", 0, 0)] * 2])
def test_bad_row(rows):
    with pytest.raises(ValueError):
        analyze(dict(old={"a": 1}, new={"b": 1}, rows=rows))

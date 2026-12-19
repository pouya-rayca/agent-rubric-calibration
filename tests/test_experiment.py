import numpy as np

from rubriclab.audit import audit
from rubriclab.experiment import trial


def test_planted_position():
    rows = trial(np.random.default_rng(88), 1, 16)
    assert all(r["correct"] == 1 - r["position"] for r in rows)
    assert audit({"rows": rows, "draws": 199}, {})["position"]["adjusted_p"] <= 0.05

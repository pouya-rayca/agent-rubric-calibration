from rubriclab.audit import audit


def test_leak():
    rows = [
        {"task": i, "correct": j, "position": j, "identifier": str(j)}
        for i in range(10)
        for j in [0, 1]
    ]
    r = audit({"rows": rows, "draws": 200}, {})
    assert r["initial"] == r["position"]
    assert r["position"]["adjusted_p"] < 0.05
    assert r["initial"]["explained"] == 1


def test_constant():
    assert "status" in audit({"rows": [{"task": 1, "correct": 1}]}, {})

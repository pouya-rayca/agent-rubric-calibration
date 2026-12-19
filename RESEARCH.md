# Why does a zero-width bootstrap interval leave room for disagreement?

[Project overview](README.md) · [Baseline report](examples/report.json) · [Method notes](docs/methods.md) · [Model tests](tests/test_model.py)

## Hold the submissions fixed

Each task in the [fixture](examples/input.json) has two submissions. The old rubric gives equal weight to state and ledger. The revision assigns weights 1, 3 and 1 to state, ledger and note. A missing note can therefore account for one fifth of a submission’s revised score.

Only six of the twelve notes are hidden. Replace all six by a common hypothetical score and keep every visible judgment unchanged.

| Hidden note score | Mean change | Task bootstrap interval |
|---:|---:|---:|
| 0 | −0.200 | [−0.233, −0.167] |
| 0.5 | −0.150 | [−0.150, −0.150] |
| 1 | −0.100 | [−0.133, −0.067] |

The largest possible shift between the first and last scenarios is 0.5 × 0.2 = 0.1. Equal task sizes make the submission and task weights coincide in this fixture. With uneven submission counts, compute the hidden weight within each task first.

## Reproduce the comparison

After [installing the project](README.md#run-the-study), run this block from the repository root. It works on copies of the synthetic fixture and leaves the original files unchanged.

```sh
python - <<'PYTHON'
import json
from copy import deepcopy
from pathlib import Path
from rubriclab.model import analyze

data = json.loads(Path("examples/input.json").read_text())
for value in (0, 0.5, 1):
    d = deepcopy(data)
    count = 0
    for row in d["rows"]:
        if "note" not in row["visible"]:
            row["scores"]["note"] = value
            count += 1
    result = analyze(d)
    print(value, count, result["mean_delta"], result["interval"])
PYTHON
```

## What each uncertainty statement covers

At the midpoint scenario, each task has the same paired change. Resampling those six task means reproduces that number on every draw. Varying a score that the reviewer could not verify is a separate operation. Combining the scenario endpoints with the bootstrap endpoints mechanically would lack a stated coverage interpretation.

Here all hidden notes have positive coefficients in the new-minus-old score. Setting them all to the same endpoint reaches the extremes. In a revision with both positive and negative weight changes, the extremes can require opposite assignments. Use the [general bounds calculation](docs/advanced-engine.md) for that case.

The [shortcut audit](rubriclab/audit.py) also checks whether position or identifier initial predicts correctness. Treat a flag as a reason to inspect task construction before drawing conclusions about the submissions.

## Trace the calculation

[Model](rubriclab/model.py) · [Audit](rubriclab/audit.py) · [Audit tests](tests/test_audit.py) · [Controlled experiment](rubriclab/experiment.py)

## Related experiment

[Latent labels, judge reliability and selective adjudication](judges/README.md)

In the [simulation](judges/results.json), modeling abstentions that depended on the underlying label reduced classification error from 13.85% to 7.05% compared with ignoring those abstentions. Correlated errors among judges still damaged calibration.

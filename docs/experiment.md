# Experimental protocol

**Estimate false alarms and sensitivity under planted position bias**

Generate independent tasks containing two attempts with exactly one correct answer. Randomize identifier initials independently of correctness. Vary the chance that the first attempt is correct. Count how often the maximum-statistic permutation test flags either feature at the 5% level. This small simulation is a smoke test with substantial sampling error.

## Reproduction

```sh
python -m rubriclab.experiment > reproduced.json
python -m pytest -q tests/test_experiment.py tests/test_audit.py
```

Run these commands from the repository root. The study constructs its own cases in [experiment.py](../rubriclab/experiment.py). Editing the CLI example changes a separate run. Keep both inputs when reporting a discrepancy.

## Recorded observation

With the first position always correct, the permutation audit flagged position in 30 of 30 runs. With a first-position success probability of 0.75, it flagged position in 8 of 30 runs.

[Inspect the recorded values](../examples/experiment.json). The numbers describe one scripted experiment. Signal strength, sampling scheme and input distribution constrain any extrapolation.

## A falsification exercise

Duplicate a task’s attempts under fresh identifiers and positions while holding all scores fixed. The equal-task mean should remain unchanged. The leakage probes can change because they use the metadata.

Keep the original file unchanged and write the altered data to `alternative.json`. Run the following comparison before inspecting any aggregate metric.

```sh
rubric-lab examples/input.json > baseline.json
rubric-lab alternative.json > alternative-report.json
diff -u baseline.json alternative-report.json
```

A nonzero diff exit status is expected when the output changes. Check which fields moved, whether the change propagated to the audit and whether it is consistent with the mechanism above.

## What to record in a replication

Include the exact Git revision, input, Python version, dependencies, random seed where applicable and both reports. Describe any excluded cases, changed denominators or unavailable metrics. Record a null result as carefully as a positive one.

Inspect each criterion’s evidence access before changing weights. The permutation audit centers labels by task and reassigns them only among that task’s attempts. A positive result can arise from ordering by difficulty or reviewer processes. Investigate the source before labeling it leakage.

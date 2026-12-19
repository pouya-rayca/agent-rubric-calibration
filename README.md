# Auditing rubric revisions and shortcuts in agent evaluation

An evaluation may appear to improve because one task received more attempts or because answer order revealed the label. This project separates paired changes in score from signals that may be visible before solving the task.

[Replicate the comparison](RESEARCH.md) · [Run locally](#run-the-study) · [Methods](docs/methods.md) · [Verification](docs/verification.md) · [Service guide](docs/operations.md)

## Why does a zero-width bootstrap interval leave room for disagreement?

At the recorded hidden scores, every task has the same mean change. Changing just six unavailable notes moves the overall revision effect from **−0.20 to −0.10** across the two extreme scenarios. [See the sensitivity analysis →](RESEARCH.md)

## What can an abstention tell us about the label?

In the [simulation](judges/results.json), modeling abstentions that depended on the underlying label reduced classification error from 13.85% to 7.05% compared with ignoring those abstentions. Correlated errors among judges still damaged calibration.

[Latent labels, judge reliability and selective adjudication](judges/README.md) · [Study implementation](judges/)

```mermaid
flowchart LR
    A["Fixed submissions"]
    B["Old and new weights"]
    C["Within-task differences"]
    D["Task bootstrap"]
    E["Conditional leakage probes"]
    A --> B --> C --> D --> E
```

## Run the study

Use Python 3.11 or 3.12 from the repository root.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test,service]'
rubric-lab examples/input.json
python -m rubriclab.experiment
python -m pytest -q
```

The first command after installation reads [this input](examples/input.json) and writes a JSON report to standard output. The second runs the [controlled study](rubriclab/experiment.py). Compare your output with the [reference report](examples/report.json) and [recorded experiment](examples/experiment.json). Minor floating-point differences can occur across numerical libraries.

## What to look for

With the first position always correct, the permutation audit flagged position in 30 of 30 runs. With a first-position success probability of 0.75, it flagged position in 8 of 30 runs.

Inspect each criterion’s evidence access before changing weights. The permutation audit centers labels by task and reassigns them only among that task’s attempts. A positive result can arise from ordering by difficulty or reviewer processes. Investigate the source before labeling it leakage.

## [Partial identification of a rubric revision](docs/advanced-engine.md)

A reported score can depend on a criterion whose supporting evidence was invisible. The [Go audit](engines/main.go) asks whether the direction of a score change survives every possible reassessment of the hidden evidence.

```sh
go run ./engines < examples/input.json
```

[Go implementation](engines/main.go) · [Test cases](engines/main_test.go) · [Example result](engines/result.json)

## Read the implementation

| Question | Start here |
| --- | --- |
| Which assumptions drive the result? | [Derivation, worked example and failure modes](docs/methods.md) |
| What does the estimator actually compute? | [Core implementation](rubriclab/model.py) and [audit](rubriclab/audit.py) |
| Which checks are independent? | [Verification protocol](docs/verification.md) and [Rust computation](native/check.rs) |
| How are runs stored and compared? | [Architecture and transaction model](docs/architecture.md) |
| How do I replay a batch? | [Operator guide](docs/operations.md) |
| How do I challenge the assumptions? | [Tests](tests) and [experiment design](docs/experiment.md) |

## Scope and provenance

The visible-only score is a diagnostic. Automatically dropping criteria could change the construct being measured. A small number of tasks makes bootstrap intervals unstable. The example uses synthetic data. Its results are a check on the implementation and carry no empirical performance claim.

This research prototype includes AI-assisted code and documentation. The model, audit, experiment and Rust calculation are specific to this project. The local run service, Go client and Java comparison utility follow a shared implementation across the portfolio so each repository can run independently.

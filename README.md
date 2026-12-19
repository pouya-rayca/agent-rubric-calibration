# Auditing rubric revisions and shortcuts in agent evaluation

[![Tracked source bytes by language, including tests](docs/source-bytes.svg)](#implementation-map)

An evaluation may appear to improve because one task received more attempts or because answer order revealed the label. This project separates paired changes in score from signals that may be visible before solving the task.

Audit changes in agent scores with evidence-aware criteria and paired task resampling. The package runs as a Python command or as a local experiment service. The included study uses synthetic examples.

```mermaid
flowchart LR
    A["Fixed submissions"]
    B["Old and new weights"]
    C["Within-task differences"]
    D["Task bootstrap"]
    E["Conditional leakage probes"]
    A --> B --> C --> D --> E
```

## Additional analysis

**[Partial identification of a rubric revision](docs/advanced-engine.md)**

A reported score can depend on a criterion whose supporting evidence was invisible. The [Go audit](engines/main.go) asks whether the direction of a score change survives every possible reassessment of the hidden evidence.

```sh
go run ./engines < examples/input.json
```

[Go implementation](engines/main.go) · [Test cases](engines/main_test.go) · [Example result](engines/result.json)

## Implementation map

The chart counts bytes in tracked source and test files by extension. It excludes data, documentation, lockfiles and workflow configuration. Rebuild it from the repository root with `python scripts/source_bytes.py` after staging new files. GitHub Linguist uses its own classification rules.

| Language | Module | Responsibility |
| --- | --- | --- |
| Python | [Model](rubriclab/model.py) · [FastAPI](rubriclab/service.py) | Research computation and experiment API |
| Go | [Batch client](cmd/batch/batch.go) | Concurrent submissions with ordered receipts |
| Rust | [Independent calculation](native/check.rs) | Recompute selected measurements from tabular observations |
| Java | [Comparison utility](native/Compare.java) | Validate keys and numerical tolerances |
| SQL | [SQLite schema](rubriclab/schema.sql) | Transactional storage and windowed comparisons |
| Shell | [Verification script](scripts/check.sh) | Build and run the cross-language checks |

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

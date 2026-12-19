# Rubric Lab

Audit changes in agent scores with evidence-aware criteria and paired task resampling.

## Research question

How much do unchanged submissions move under a rubric revision? Score each submission twice with fixed denominator weights. Separately compute the score restricted to criteria whose evidence an agent could access. Average paired changes within tasks before resampling task means so tasks with more attempts have no extra influence.

## Run an experiment

Use Python 3.11 or 3.12. The example runs locally without API keys or a network connection after installation.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test]'
rubric-lab examples/input.json
python -m pytest -q
```

[Input fixture](examples/input.json) · [Example output](examples/report.json) · [Implementation](rubriclab/model.py)

## Data and interpretation

Rubrics map criterion names to positive weights. Supply scores in [0,1] for the union of criteria, the visible criterion list, a task key, an identifier, a unique within-task position and a binary reference label. The inaccessible weight fraction measures evidence risk. A null visible score means no criterion was observable.

## Scope

The visible-only score is a diagnostic. Automatically dropping criteria could change the construct being measured. A small number of tasks makes bootstrap intervals unstable. The example uses synthetic data. Its results are a check on the implementation and carry no empirical performance claim.

## Validation study

Probe identifier and position leakage with conditional permutation tests. Treat the first identifier character and exact position as categorical predictors. Center correctness within each task and measure how much residual variation each predictor explains. Permute labels within tasks and compare both statistics to the maximum null statistic in each draw. Small adjusted p-values warrant inspection for confounding or leaked labels.

See the [analysis](rubriclab/audit.py) and [regression cases](tests/test_audit.py). The command includes these results under `audit`.

## Reproduce the experiment

**Estimate false alarms and sensitivity under planted position bias**

Generate independent tasks containing two attempts with exactly one correct answer. Randomize identifier initials independently of correctness. Vary the chance that the first attempt is correct. Count how often the maximum-statistic permutation test flags either feature at the 5% level. This small simulation is a smoke test with substantial sampling error.

```sh
python -m rubriclab.experiment
```

[Experiment code](rubriclab/experiment.py) · [Recorded results](examples/experiment.json) · [Checks](tests/test_experiment.py)

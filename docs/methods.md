# Auditing rubric revisions and shortcuts in agent evaluation

How much do unchanged submissions move under a rubric revision? Score each submission twice with fixed denominator weights. Separately compute the score restricted to criteria whose evidence an agent could access. Average paired changes within tasks before resampling task means so tasks with more attempts have no extra influence.

## Mathematical model

$$
\widehat\Delta=\frac{1}{G}\sum_{g=1}^G\frac{1}{n_g}\sum_{i\in g}(s_{i,new}-s_{i,old})
$$

One task has three submissions that each gain 0.2. A second has one submission that loses 0.2. The equal-task change is zero. Pooling submissions instead gives 0.1. The estimators answer different questions, so choose the reporting unit before looking at the result.

## Input contract

Rubrics map criterion names to positive weights. Supply scores in [0,1] for the union of criteria, the visible criterion list, a task key, an identifier, a unique within-task position and a binary reference label. The inaccessible weight fraction measures evidence risk. A null visible score means no criterion was observable.

Read the [complete JSON fixture](../examples/input.json) alongside the [input handling code](../rubriclab/model.py). Keep the fixture order when comparing the saved output. If a data transformation changes units, document the conversion before fitting or replaying the model.

## Why this validation design

Treat the first identifier character and exact position as categorical predictors. Center correctness within each task and measure how much residual variation each predictor explains. Permute labels within tasks and compare both statistics to the maximum null statistic in each draw. Small adjusted p-values warrant inspection for confounding or leaked labels.

Inspect each criterion’s evidence access before changing weights. The permutation audit centers labels by task and reassigns them only among that task’s attempts. A positive result can arise from ordering by difficulty or reviewer processes. Investigate the source before labeling it leakage.

## Cost and failure modes

Within-task permutations require exchangeability under the null. Task groups with a single label contribute no within-task information. The two probes cover exact position and identifier initial only. They do not rule out more complex shortcuts.

The visible-only score is a diagnostic. Automatically dropping criteria could change the construct being measured. A small number of tasks makes bootstrap intervals unstable. The example uses synthetic data. Its results are a check on the implementation and carry no empirical performance claim.

[Study protocol](experiment.md) · [Cross-language verification](verification.md)

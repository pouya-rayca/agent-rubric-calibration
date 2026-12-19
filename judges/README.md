# What does an AI judge mean when it abstains?

Four judges review the same agent output. Two decline to decide and the others disagree. Does a coin flip give a reasonable verdict? An abstention can carry information if the judge declines more often on successful attempts than on failed ones. The decision to send this particular case for human review can also distort the estimated reliability of every judge.

This study separates those effects by simulating an entire evaluation population. The reference label is visible for a selectively reviewed subset during fitting. Scoring uses the exact probability of every possible panel outcome, including unanimous abstention.

[Recorded study](results.json) · [Inference](model.py) · [Population and scoring](study.py) · [Validation](tests)

## Start with eight adjudication records

From the repository root, use Python 3.11 or later with NumPy and pytest.

```sh
python -m judges fit judges/example.json
python -m judges fit judges/example.json --ignore-abstentions
python -m judges study --seed 409 --size 1000 --repeats 48 > study.json
python -m pytest -q judges/tests
```

[The example](example.json) is a small input check. Each row represents one attempt. Columns must name the same judges in the same order throughout a run. Negative one has a different meaning on the two axes.

| Code | Entry in `votes` | Entry in `labels` |
|---:|---|---|
| −1 | No assigned judgment | No reference verdict |
| 0 | Reject | Reference fail |
| 1 | Accept | Reference pass |
| 2 | Explicit abstention | Invalid |

The report returns pass probabilities for rows without a reference verdict, using zero-based indices. Row 5 contains four abstentions. Row 7 has four unassigned judges. The latter receives the fitted prevalence. When abstentions are ignored these two rows are indistinguishable. A few labeled rows suffice to exercise the API but give little basis for deployment.

## Three populations with the same 36% pass rate

Each condition has 48 independent training samples of 1,000 attempts. Within a sample, all estimators share the same votes and reviewed cases. A review happens with probability 0.55 when the judges split or at least two abstain. Otherwise it happens with probability 0.04. A reviewed case receives the true binary outcome.

1. **Neutral abstention.** Each judge has the same abstention rate on both classes.
2. **Informative abstention.** The first judge abstains on 4% of failures and 44% of passes. The second and third follow similar patterns. The fourth remains neutral.
3. **Common error.** A hidden event reverses the class perceived by all four judges on 20% of attempts. This makes votes dependent even after conditioning on truth. Abstention rates follow the perceived class as in condition two.

```mermaid
flowchart LR
    Y[True outcome] --> T[Shared perception]
    T --> V[Four independent draws given perception]
    V --> R[Review lottery]
    R --> A[Revealed references]
    Y --> A
    A --> F[Fit estimators]
    V --> F
    F --> E[Score all 81 vote patterns]
    Y --> E
```

The simulator draws training data from the joint distribution of the label and four votes. The scoring code sums over its 162 cells directly. This removes variation from a finite test set. Sampling variation in model fitting remains.

## Classification error in the recorded run

Lower values indicate fewer incorrect verdicts. A tie contributes half an error. Models threshold their pass probabilities at one half.

| Method | Neutral | Informative | Common error |
|---|---:|---:|---:|
| Majority of decisive votes | 15.55% | 14.94% | 28.69% |
| References alone | 14.18% | 8.07% | 24.74% |
| References weighted by inverse review probability | 12.91% | 7.39% | 24.58% |
| Anchored EM ignoring abstention | 12.53% | 13.85% | 27.09% |
| Anchored EM modeling abstention | 12.60% | 7.05% | 23.94% |
| Oracle with known population law | 12.43% | 6.94% | 23.73% |

In the informative condition the paired reduction from modeling abstention was **6.79 percentage points** with a Monte Carlo standard error of 0.067 percentage points. In the neutral condition modeling abstention raised error by 0.07 points. The extra parameters cost precision when the responses convey no class information.

The third condition illustrates a different failure. The full model's classification error came close to the oracle's, yet its Brier score was **0.1964** against the oracle's **0.1692**. The simpler reference-only model scored 0.1793. A good binary decision can coexist with poor probability estimates.

The [machine-readable results](results.json) list Brier score, classification error and signed mean probability error in that order. Each Monte Carlo standard error is the sample standard deviation over training repetitions divided by the square root of 48. Paired comparisons subtract metrics within each repetition before aggregation. These errors describe the simulated experiment only. Majority uses probabilities zero, one half and one, so its Brier score evaluates a hard decision rule.

## Estimation and selection

Let π be the pass prevalence and θ(y,j,k) the probability of response k from judge j given true class y. The model multiplies the prior for y by the judge response probabilities over assigned columns. The implementation uses log probabilities to keep long panels numerically stable.

- For reviewed rows, use the joint probability of the revealed label and the votes. The latent class stays fixed throughout optimization.
- For unreviewed rows, sum the two joint probabilities. Their normalized contributions are the class weights for the next update.
- Reestimate every categorical row from weighted counts with a 0.5 pseudocount per outcome. Apply the same rule to the two prevalence counts. This maximizes the corresponding expected complete log likelihood with a symmetric Dirichlet prior of concentration 1.5 per category.
- Initialize from references alone. Require both classes in the reviewed subset. Stop when relative improvement in the penalized objective is at most 1e−10 or after 500 updates. Inspect `converged` before using a fit.

The review probability depends on observed votes alone. Conditional on the full vote pattern, selection introduces a factor independent of the model parameters. The full likelihood can therefore omit that factor. Training on the reviewed subset alone changes the distribution of vote patterns. Inverse inclusion weights can correct its counts in expectation when review probabilities are known and strictly positive.

If reviewers also see private evidence linked to correctness, that omission may be unjustified. Likewise, treating assigned abstentions as unassigned discards evidence. The binary ablation specifically tests this choice. The procedure assumes unassigned judgments carry no additional information about the true class.

## A diagnostic that can change sign

For fully assigned panels, run `python -m judges fit panel.json --dependence`. Supply an optional `inclusion` vector of known review probabilities, one per row, to obtain weighted and raw estimates together. Inclusion probabilities affect this diagnostic only in the fit command.

Within each true class, turn every vote into an acceptance indicator and calculate the mean covariance across distinct pairs of judges. Normalize inverse review weights within class. The reported effective count is the reciprocal of the sum of squared normalized weights.

In the common-error population, the average raw covariance among reviewed failures was −0.0305. Weighting gave **+0.0156**. Oversampling disagreement concealed positive dependence. Under informative abstention without a common error, the corresponding values were −0.0337 and −0.00055. These plug-in estimates can be noisy and biased in small samples. Opposing pairwise effects can cancel in the mean.

## Independent checks and limitations

[Model tests](tests/test_model.py) sum every assignment of three hidden labels directly, verify the penalized objective, and compare weighted fitting with literal row replication. [Population tests](tests/test_study.py) reconstruct the vote marginals analytically and check that a 50% shared flip erases all information about truth.

EM can converge to a local optimum. Sparse anchors, changing judge versions, clustered attempts and errors in the reference verdicts all require separate study. The conditional independence model can attribute agreement to reliability when several judges share a blind spot. The oracle uses the simulator's true probabilities and is unavailable in real evaluations. No live language model or human review service was used.

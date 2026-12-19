# What changed when the grader changed?

**A field guide to auditing agent rubrics, hidden evidence and judge disagreement**

The evaluation team adds a requirement to a rubric. Scores fall by 15 percentage points, and the bootstrap interval has zero width. The team has six tasks, twelve submissions and a problem. Half the submissions refer to notes that reviewers cannot inspect.

How much of the decline survives if every unavailable note receives full credit? Could someone predict which answer wins from its position alone? What should happen when an automated judge declines to give a verdict?

This repository works through those questions with small enough examples to check by hand. The first audit regrades fixed submissions. A separate simulation studies how panels of judges behave when only contested cases tend to get reviewed. Both use synthetic data.

[Run the study](#run-the-study) · [Trace a submission](#one-task-two-verdicts) · [Bound the revision](#the-six-hidden-notes) · [Investigate shortcuts](#a-test-for-answer-order) · [Study judge panels](#when-the-judge-abstains) · [Operate the service](docs/operations.md)

## Read the evidence first

| Finding in the supplied run | What the finding establishes | Where to investigate |
|---|---|---|
| Every task loses 0.15 | Identical task means reproduce the same value on every bootstrap draw | [Paired report](examples/report.json) |
| The average change ranges from −0.20 to −0.10 | The direction survives all allowed completions of the hidden scores | [Bounds by task](engines/result.json) |
| Position and initial each explain all within-task variation | The same answer can be identified through either field in this fixture | [Permutation audit](rubriclab/audit.py) |
| Modeling informative abstention cuts classification error from 13.85% to 7.05% | A refusal can carry evidence about the simulated class | [Judge study](judges/results.json) |

```mermaid
flowchart TD
    A["Fixed submissions"] --> B["Score each attempt twice"]
    B --> C["Average changes by task"]
    C --> D["Resample task means"]
    A --> E["Inspect evidence visibility"]
    E --> F["Vary unavailable scores"]
    F --> G["Bound the average change"]
    A --> H["Keep metadata and correctness"]
    H --> I["Permute labels within tasks"]
    I --> J["Investigate shortcuts"]
```

Read these outputs independently. A bootstrap interval addresses variation across sampled tasks. A feasible range addresses discretion over missing evidence. The permutation audit asks whether a grader could have learned a shortcut from how examples were assembled. Combining the numbers into one confidence score would obscure all three questions.

## Run the study

Use Python 3.11 or 3.12. Start in the repository root. The editable install includes the test and service dependencies so you can run the entire Python suite.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test,service]'
rubric-lab examples/input.json > report.json
python -m rubriclab.experiment > position-study.json
python -m pytest -q
```

Start with [the input](examples/input.json). Compare your report with [the recorded submission scores](examples/report.json) and your experiment with [the recorded rejection counts](examples/experiment.json). The report includes full precision. Read `0.19999999999999996` as 0.20 when comparing by eye. For automated comparisons use a documented numerical tolerance.

The independent bounds calculation requires Go 1.22 or later. It reads a plain JSON document from standard input.

```sh
go run ./engines < examples/input.json
go test ./engines
```

For the additional panel experiment, use the same Python environment.

```sh
python -m judges fit judges/example.json
python -m judges fit judges/example.json --ignore-abstentions
python -m judges study --seed 409 --size 1000 --repeats 48 > panel-study.json
```

## One task, two verdicts

Open task `t0`. Its two submissions share a perfect state score. Submission `a0` also gets the ledger right. Submission `b0` misses the ledger. Both have a recorded note score of 0.5. Neither note appears among the evidence a reviewer can see.

The old rubric gives equal weight to state and ledger. The revision triples the ledger weight and introduces the note with unit weight. Divide by the total weight of each rubric separately.

| Submission | Old calculation | New calculation | Paired change |
|---|---:|---:|---:|
| `a0` | (1 + 1) / 2 = 1.00 | (1 + 3 + 0.5) / 5 = 0.90 | −0.10 |
| `b0` | (1 + 0) / 2 = 0.50 | (1 + 0 + 0.5) / 5 = 0.30 | −0.20 |

Their task mean is −0.15. Now examine `visible_score` for `b0`. Removing the inaccessible note leaves a denominator of four and a numerator of one. The visible score is 0.25, below the recorded 0.30. For `a0` it rises to 1.00. The same missing evidence can move the diagnostic in either direction.

```mermaid
flowchart LR
    A["Submission b0"] --> B["State 1"]
    A --> C["Ledger 0"]
    A --> D["Hidden note 0.5"]
    B --> E["Visible weighted sum 1"]
    C --> E
    E --> F["Visible score 1 / 4"]
    E --> G["Recorded sum 1.5"]
    D --> G
    G --> H["Recorded score 1.5 / 5"]
```

The [scoring function](rubriclab/model.py) returns `null` for the visible score when no weighted evidence is accessible. Treat that as a reason to inspect the review packet. Coding it as zero silently converts a lack of evidence into an adverse verdict.

### Why aggregate by task?

Imagine two submissions to task X, each losing one point, and one submission to task Y gaining one. Averaging the three changes gives −1/3. Averaging within task first gives zero. The [equal-weight test](tests/test_model.py) fixes this distinction in code. The scientific question here concerns a task drawn with equal probability from the set of tasks. A system that allocates extra attempts to difficult tasks should not automatically change their contribution to this measurement.

The bootstrap draws as many task means as there are tasks, with replacement. It reports the 2.5th and 97.5th percentiles. All six means happen to be equal here. The interval therefore collapses even though the number of tasks is small and the evidence is incomplete.

## The six hidden notes

Write each criterion’s contribution to the change as its score times the difference between its new and old normalized weights. The state coefficient falls from 0.5 to 0.2. The ledger coefficient rises from 0.5 to 0.6. The note contributes 0.2 times its score.

For `t0` the recorded mean is −0.15. Replacing both hidden note scores by zero moves it to −0.25. Awarding both notes full credit moves it to −0.05. Three other facts finish the calculation.

1. Tasks `t2` and `t4` have the same uncertainty.
2. All notes in the remaining three tasks are visible, keeping their changes at −0.15.
3. Each task carries one sixth of the final average.

The resulting bounds are −0.20 and −0.10. The decline survives even the most favorable reassessment allowed by the model. The [replication notebook in Markdown](RESEARCH.md) includes a runnable sensitivity sweep and the conditional bootstrap intervals for each scenario.

```mermaid
flowchart TD
    A["Criterion in either rubric"] --> B{"Evidence visible?"}
    B -->|Yes| C["Keep its recorded value"]
    B -->|No| D{"Sign of new share minus old share"}
    D -->|Positive| E["Minimum at zero"]
    D -->|Negative| F["Minimum at one"]
    D -->|Zero| G["No contribution to change"]
    C --> H["Sum within submission"]
    E --> H
    F --> H
    G --> H
    H --> I["Average by task then across tasks"]
```

The [Go implementation](engines/main.go) generalizes this calculation to revisions that decrease some weights. One hidden criterion may need a high score while another needs a low one to reach the lower endpoint. If two criteria describe the same fact, independent extreme assignments might be impossible. Document such constraints before using the endpoints to adjudicate an appeal. See [the derivation](docs/advanced-engine.md) and [boundary tests](engines/main_test.go).

### What would one more review buy?

The bounds calculation ranks evidence by how much uncertainty it could remove. In this example `evidence_priority` contains only `note`. One missing note accounts for 0.2 of one submission’s score. With two submissions per task and six equally weighted tasks, resolving it removes 0.2 / 2 / 6 = 0.0167 from the width of the feasible range. Recovering a note in a task with ten submissions would have less influence on this average.

The review priority changes with the decision. For an appeal by `a0` alone, the missing note can move its new score from 0.8 to 1.0, enough to erase its recorded decline. For `b0` even full credit leaves a new score of 0.4 against the old score of 0.5. The task average remains lower in either case. An audit memo should say whether its conclusion concerns one submission, one task or the whole benchmark.

## A test for answer order

The `correct` field supplies the binary outcome for this audit. It is separate from the criterion scores. Within each task, subtract its own mean correctness from every attempt. For a task with one correct answer and one incorrect answer the centered outcomes are +0.5 and −0.5.

The audit groups these residuals twice, once by the first character of `identifier` and once by exact `position`. Each statistic measures the fraction of residual variation explained by its grouping. The supplied case always places the correct answer first and assigns it an identifier starting with `a`. Both statistics equal one.

For every permutation, shuffle outcomes **within each task** and record the larger of the two statistics. Compare each original statistic to that shared maximum. The implementation adds one to the exceedance count and one to the number of draws. With 999 draws and seed 71, both adjusted p-values are 0.026. These two flags point to the same ordering pattern.

### What to look for

The [controlled experiment](rubriclab/experiment.py) randomizes the relationship between identifier and answer position. Each trial contains 16 tasks with two attempts each. Thirty trials per condition use 199 permutations apiece.

| Probability that the first attempt wins | Position flags | Initial flags | Trials with either flag |
|---:|---:|---:|---:|
| 0.50 | 0 | 0 | 0 |
| 0.75 | 8 | 1 | 9 |
| 1.00 | 30 | 0 | 30 |

Moderate position bias often went undetected. A clean audit offers limited reassurance here. Trace the order in which answers were sampled, displayed, reviewed and exported. Difficulty sorting or a reviewer’s escalation process could also produce dependence. The randomization argument requires exchangeable labels under the null within each task. If every attempt in every task has the same correctness as its peers, the audit reports that no within-task variation is available.

## When the judge abstains

The [panel study](judges/README.md) considers a different design. Four judges may reject, accept or abstain. A disputed submission, or one with at least two abstentions, receives a reference verdict with probability 0.55. Other submissions receive one with probability 0.04. A naive evaluation of the reviewed cases would preferentially count difficult decisions.

![Modeling abstention has little effect in the neutral case and halves classification error in the informative case.](figures/abstention-errors.svg)

```mermaid
sequenceDiagram
    participant P as Panel
    participant R as Review lottery
    participant A as Adjudicator
    participant M as Latent model
    P->>R: Four votes
    P->>M: Complete vote pattern
    alt Selected for review
        R->>A: Request reference
        A->>M: Fix known class
    else No reference
        R->>M: Keep class uncertain
    end
    M->>M: Update judge probabilities and prevalence
```

The [estimator](judges/model.py) fits separate response probabilities by judge and class. Unreviewed attempts contribute fractional counts. The [simulator](judges/study.py) then evaluates all 81 possible vote patterns against a known population. When abstention depended on the underlying class, the full model made fewer classification errors than the model that discarded refusals. When all judges shared a mistaken perception on 20% of attempts, its Brier score deteriorated to 0.1964 against an oracle score of 0.1692. Several judges can confidently repeat one mistake.

## Verification and operating notes

- **A zero-width interval surprised you.** Inspect task means before increasing the number of bootstrap draws. Run [the model tests](tests/test_model.py) and compare the bound calculation.
- **The shortcut statistic is missing.** Check task sizes and within-task variation in `correct`. [Audit tests](tests/test_audit.py) exercise perfect dependence and the constant-outcome case.
- **A replacement dataset fails validation.** Supply scores in [0, 1] for every criterion in either rubric. Within each task use unique positions and nonempty unique identifiers. Evidence visibility and the availability of a recorded score are separate fields.
- **A replay disagrees with a prior run.** Recover the original input, seed and draw count. Follow [the local service guide](docs/operations.md) for run IDs and retries. The [architecture notes](docs/architecture.md) describe how the database stores a run.

With Rust, Java and Go available, `bash scripts/check.sh` exports a tabular projection, repeats the grouping in [Rust](native/check.rs) and compares the numerical results. This check covers aggregation. Separate tests exercise visibility, the permutation procedure and the judge likelihood. Further reading includes [methods](docs/methods.md), [experiment design](docs/experiment.md), [the verification protocol](docs/verification.md) and [all tests](tests).

## Scope and provenance

This research prototype includes AI-assisted code and documentation. Its scoring model, audit, experiments and Rust calculation are specific to this project. The local run service, Go client and Java comparison utility share an implementation pattern across the portfolio so each repository can run independently. The examples validate calculations on constructed data. Assessing a real grader requires a documented review process and independent evidence about the tasks it will encounter.

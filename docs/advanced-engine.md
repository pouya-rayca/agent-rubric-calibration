# Partial identification of a rubric revision

A reported score can depend on a criterion whose supporting evidence was invisible. The [Go audit](../engines/main.go) asks whether the direction of a score change survives every possible reassessment of the hidden evidence.

```sh
go run ./engines -tolerance 0.01 < examples/input.json
go test ./engines
```

In the demonstration, the task-weighted recorded change is −0.15. Allowing every hidden score to vary independently between zero and one gives an interval from −0.20 to −0.10. The negative direction survives even though its magnitude remains uncertain.

## Why the paired interval is tighter

Let a and b denote old and new weights, each normalized to sum to one. The change for one submission is the sum of (bᵢ − aᵢ)sᵢ. The same score sᵢ enters both rubrics. If it is hidden, the minimum contribution is min(0, bᵢ − aᵢ) and the maximum is max(0, bᵢ − aᵢ). If it is visible, the contribution is fixed.

Suppose a hidden criterion has weight 0.4 under both versions. Bounding each rubric separately and subtracting the endpoints would suggest a possible change of ±0.4. The paired contribution is exactly zero for every possible score.

```mermaid
flowchart TD
    A[Normalize both rubrics] --> B[Signed change in each share]
    B --> C[Visible contribution]
    B --> D[Hidden endpoints]
    C --> E[Submission interval]
    D --> E
    E --> F[Within-task average]
    F --> G[Equal-task average]
    D --> H[Rank evidence by removable width]
```

## Interpretation and caveats

The attribution table averages contributions with the same task weights as the overall result. The evidence priority list ranks criteria by the interval width that would disappear if their hidden scores became known. It ignores collection costs. Equal widths break ties alphabetically.

All task IDs and submission identifiers must be nonempty strings. A submission must supply every score in the union of both rubrics, even when a score was assigned without visible evidence. These bounds are deterministic sensitivity intervals. They assume the hidden scores may vary independently and that each unchanged submission retains the same latent score across revisions. Joint constraints or new evidence generated after regrading would require another model.

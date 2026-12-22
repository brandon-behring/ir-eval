# Drift Detection

Drift detection identifies regressions by comparing a current evaluation run against a pinned baseline using paired statistical tests.

## Setting a Baseline

Pin an evaluation run as the baseline:

```bash
# Run evaluation and save
ir-eval evaluate results.json --golden golden.json --output run.json

# Set as baseline
ir-eval baseline set run.json --notes "v1.2 release candidate"
```

**Python API:**

```python
from pathlib import Path

from ir_eval import EvalRun
from ir_eval.drift.baseline import BaselineStore

eval_run = EvalRun.from_json(Path("run.json"))
store = BaselineStore()
store.set_baseline(eval_run, set_by="ci", notes="v1.2 release")
```

Baselines are stored in `.ir-eval/baselines/` as JSON files, keyed by golden set name.

## Detecting Drift

The CLI evaluates a registered adapter on the same golden set. Replace `research-kb` with your installed adapter.

```bash
# CLI
ir-eval drift golden.json --adapter research-kb --exit-code

# Include the confidence intervals in JSON
ir-eval drift golden.json --adapter research-kb --format json
```

For two saved runs, load the new run from `current.json` and use the Python API.

```python
from pathlib import Path

from ir_eval import EvalRun
from ir_eval.drift.baseline import BaselineStore
from ir_eval.drift.detector import DriftDetector

current_run = EvalRun.from_json(Path("current.json"))

store = BaselineStore()
baseline = store.get_baseline(current_run.golden_set_name)
if baseline is None:
    raise ValueError("Set a baseline for this golden set first")

detector = DriftDetector(ci_confidence=0.95, n_bootstrap=10_000)
results = detector.detect(baseline.run, current_run)
if not results:
    raise ValueError("The runs have no queries in common")

for r in results:
    print(f"{r.metric_name}: {r.delta:+.3f} ({r.severity})")
```

## Severity Classification

The detector pairs queries by text and measures relative drops from the baseline.

| Relative drop | p < 0.05 | 0.05 ≤ p < 0.10 | p ≥ 0.10 |
|---------------|----------|------------------|----------|
| Above 10% | CRITICAL | WARNING | INFO |
| Above 5% through 10% | WARNING | WARNING | INFO |
| At most 5% or any increase | INFO | INFO | INFO |

If the p-value is unavailable, only a drop above 10% triggers a warning. A zero baseline gives a relative change of zero.

## CI/CD Integration

Use `--exit-code` to fail CI pipelines on CRITICAL drift:

```yaml
# GitHub Actions
- name: Check for retrieval regression
  run: ir-eval drift golden.json --adapter my-system --exit-code
```

The `ExitCodeAlert` exits with code 1 if any metric has CRITICAL severity.

## Statistical Tests Used

| Metric | Paired test | Bootstrap interval |
|--------|-------------|--------------------|
| Hit rate | McNemar's test | None |
| MRR and NDCG | Randomly swap labels within each query pair | Mean of per-query changes |

The report labels the permutation test `paired_bootstrap`. Fisher's exact test is available separately.

## Viewing Baselines

```bash
# Show current baseline
ir-eval baseline show my-golden-set

# Show baseline metadata
ir-eval history my-golden-set
```

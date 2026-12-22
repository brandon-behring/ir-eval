# ir-eval

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)

Statistical retrieval evaluation framework with golden-set metrics and drift detection.

Score saved search results against known relevant document IDs. When you change your retriever, compare runs on the same queries and flag regressions in CI.

## Why ir-eval?

This comparison covers built-in retrieval features of the open-source packages checked on 2026-12-20. “Not found” means we found no documented built-in for that task in the indicated release. Custom extensions and hosted services are outside the comparison.

| Retrieval task | [ir-eval 0.1.0](pyproject.toml) | [Ragas 0.4.4](https://pypi.org/project/ragas/0.4.4/) | [DeepEval 4.3.7](https://pypi.org/project/deepeval/4.3.7/) | [ranx 0.3.21](https://pypi.org/project/ranx/0.3.21/) |
|---|---|---|---|---|
| Score retrieved IDs without an LLM | Yes | ID-based [precision](https://github.com/vibrantlabsai/ragas/blob/v0.4.4/src/ragas/metrics/_context_precision.py) and [recall](https://github.com/vibrantlabsai/ragas/blob/v0.4.4/src/ragas/metrics/_context_recall.py) | Not found. [Contextual precision](https://deepeval.com/docs/metrics-contextual-precision) judges text, by default with an LLM | Yes |
| Evaluate saved results without rerunning retrieval | [Results JSON](src/ir_eval/runner.py) | Saved samples with IDs or texts | [Prefilled test cases](https://deepeval.com/docs/evaluation-test-cases) | [Qrels and Run](https://github.com/AmenRa/ranx) |
| Paired statistical tests on query scores | [Permutation and McNemar](src/ir_eval/drift/detector.py) | Not found | Not found | [Paired t-test and Fisher randomization](https://github.com/AmenRa/ranx#statistical-tests) |
| Bootstrap confidence intervals | [MRR and NDCG changes](src/ir_eval/metrics/confidence.py) | Not found | Not found | Not found |
| Regression severity | Info, warning, critical | [Baseline pass/fail](https://github.com/vibrantlabsai/ragas/blob/v0.4.4/src/ragas/cli.py) | [Metric pass/fail thresholds](https://deepeval.com/docs/metrics-introduction) | Not found |
| Nonzero CLI exit on a failed quality check | [`drift --exit-code`](src/ir_eval/cli/main.py) | Not found | [`deepeval test run`](https://deepeval.com/docs/faq) | Not found |
| Direct base dependency on torch or scikit-learn | No | No | No | No |

The dependency row uses package metadata and excludes optional extras and transitive dependencies.

## Installation

Use Python 3.11 or newer and Git in a fresh virtual environment. Install from Git while the PyPI release is pending.

```bash
pip install git+https://github.com/brandon-behring/ir-eval.git
```

For optional SciPy support in Fisher's exact test, use this command instead.

```bash
pip install "ir-eval[scipy] @ git+https://github.com/brandon-behring/ir-eval.git"
```

## Quick Start — Saved Results

The sample files live in the repository. Clone it once, then run the examples from its root.

```bash
git clone https://github.com/brandon-behring/ir-eval.git
cd ir-eval
```

```bash
ir-eval validate tests/fixtures/golden_small.json
ir-eval evaluate examples/sample_results.json --golden tests/fixtures/golden_small.json --output run.json
ir-eval baseline set run.json --notes "sample"
ir-eval baseline show small-test-set
```

The ten queries give an MRR of 0.833 and a hit rate of 100% at k = 10.
The last two commands save and display a local baseline for `small-test-set`.

For your own data, match each query to its golden set entry. Here is a sample `results.json`.

```json
{
    "name": "my-rag-v2",
    "results": [
        {
            "query": "instrumental variables",
            "retrieved": [
                {"id": "chunk_123", "rank": 1, "score": 0.95},
                {"id": "chunk_456", "rank": 2, "score": 0.82}
            ]
        }
    ]
}
```

## Quick Start — Adapter (Live Evaluation)

For a runnable offline adapter demo, use `python examples/quickstart.py`. To adapt the template below, provide your own `golden.json` and `my_search` function.

```python
from pathlib import Path

from ir_eval import GoldenSet, RetrievedItem
from ir_eval.runner import run_evaluation

# 1. Load your golden set
golden = GoldenSet.from_file(Path("golden.json"))


# 2. Implement the adapter protocol (2 methods)
class MyAdapter:
    @property
    def name(self) -> str:
        return "my-rag-system"

    def retrieve(self, query: str, top_k: int = 10) -> list[RetrievedItem]:
        results = my_search(query, limit=top_k)
        return [RetrievedItem(id=r.id, rank=i + 1, score=r.score) for i, r in enumerate(results)]


# 3. Run evaluation
run = run_evaluation(golden, MyAdapter(), top_k=10)
print(f"Hit Rate: {run.metrics['hit_rate']:.1%}")
print(f"MRR:      {run.metrics['mrr']:.3f}")
print(f"NDCG@k:   {run.metrics['ndcg_at_k']:.3f}")
```

## Metrics

### Ranking Metrics
- **MRR** (Mean Reciprocal Rank): Average of 1/rank of first relevant document
- **NDCG@k**: Normalized Discounted Cumulative Gain (supports graded relevance)
- **Hit Rate@k**: Fraction of queries with at least one relevant result in top-k
- **Precision@k**: Fraction of top-k results that are relevant
- **MAP** (Mean Average Precision): Area under precision-recall curve

### Statistical Tests
- **Bootstrap CI**: Non-parametric confidence intervals for any metric
- **Paired permutation test**: Compare two systems on the same queries
- **Fisher's exact test**: 2x2 contingency for small samples (n < 50)
- **McNemar's test**: Paired binary outcomes (hit/miss changes)

### Drift Detection
- Compares current run against a stored baseline
- **CRITICAL** for a drop greater than 10% with p < 0.05
- **WARNING** for other drops greater than 5% with p < 0.10
- **INFO** otherwise when a p-value is available

## For Statisticians

The detector pairs results by query text. For MRR and NDCG it estimates two-sided p-values by randomly swapping system labels within pairs, assuming exchangeability under the null. It bootstraps the paired differences for confidence intervals. For hit rate it uses McNemar's test. Fisher's exact test is available separately.

## Architecture

```
Results JSON ─→ Runner ─→ EvalRun ─→ Reporter
Golden Set ──┘              │
                            ├─→ Baseline Store
                            └─→ Drift Detector ─→ Alerts (exit codes)
```

Two evaluation paths:
- **Results-first** (primary): Load pre-computed results from JSON — no infrastructure needed
- **Adapter** (live): Implement a 2-method Protocol for live retrieval

See [docs/design.md](docs/design.md) for details.

## CI Integration

The `drift` command runs a registered adapter against a stored baseline for the same golden set. Install your adapter and restore the baseline in CI before this step.

```yaml
- name: Check for drift
  run: ir-eval drift golden.json --adapter my-adapter --exit-code
```

With `--exit-code`, critical drift exits 1. A missing baseline or adapter also fails the command. Ensure the runs share query text, since an empty comparison can exit 0.

## CLI Reference

```bash
ir-eval evaluate results.json --golden golden.json   # Primary: evaluate pre-computed results
ir-eval run golden.json --adapter name               # Live: evaluate via adapter
ir-eval validate golden.json                          # Validate golden set structure
ir-eval compare run_a.json run_b.json                 # Compare two runs side-by-side
ir-eval drift golden.json --adapter name --exit-code  # Detect regression from baseline
ir-eval baseline set run.json --notes "v1.0"          # Set baseline for drift detection
ir-eval baseline show golden-set-name                 # Show current baseline
ir-eval history golden-set-name                       # Show current baseline metadata
```

## Ecosystem

Part of the **Rigorous AI Engineering** ecosystem:

| Project | Description |
|---------|-------------|
| **ir-eval** (this repo) | Statistical retrieval evaluation with drift detection |
| [temporalcv](https://github.com/brandon-behring/temporalcv) | Temporal cross-validation with leakage detection |
| [research-kb](https://github.com/brandon-behring/research-kb) | Graph-boosted semantic search for research literature |

ir-eval ships with a 177-query golden set converted from research-kb's evaluation corpus, covering 14 research domains. See `examples/research_kb_eval.py` for the integration demo.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup and guidelines.

## License

MIT

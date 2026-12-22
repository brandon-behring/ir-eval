# Getting Started

## Installation

Use Python 3.11 or newer and Git in a fresh virtual environment. Install from Git while the PyPI release is pending.

```bash
pip install git+https://github.com/brandon-behring/ir-eval.git
```

For optional SciPy support in Fisher's exact test, use this command instead.

```bash
pip install "ir-eval[scipy] @ git+https://github.com/brandon-behring/ir-eval.git"
```

The sample files live in the repository. Clone it once, then run the examples from its root.

```bash
git clone https://github.com/brandon-behring/ir-eval.git
cd ir-eval
```

For development, install the editable package with its test dependencies from the repository root.

```bash
pip install -e ".[dev]"
```

## Evaluate saved results

The bundled example runs offline. It scores ten queries with an MRR of 0.833 and a hit rate of 100%.

```python
from pathlib import Path

from ir_eval import GoldenSet, ResultSet
from ir_eval.runner import evaluate_from_results

golden = GoldenSet.from_file(Path("tests/fixtures/golden_small.json"))
results = ResultSet.from_json(Path("examples/sample_results.json"))
run = evaluate_from_results(golden, results, top_k=10)

print(f"MRR: {run.metrics['mrr']:.3f}")
print(f"Hit Rate@10: {run.metrics['hit_rate']:.1%}")
```

## Try an adapter

Run an adapter that returns a fixed document for each query.

```bash
python examples/quickstart.py
```

To connect your retriever, implement the `RetrievalAdapter` protocol in {doc}`user-guide/custom-adapters`.

## Golden Set Format

A golden set is a JSON file mapping queries to their relevant document IDs:

```json
{
  "name": "my-golden-set",
  "version": "1.0",
  "queries": [
    {
      "query": "What is causal inference?",
      "relevant_ids": ["doc_001", "doc_042"],
      "difficulty": "easy"
    },
    {
      "query": "Explain the backdoor criterion",
      "relevant_ids": ["doc_015"],
      "difficulty": "hard",
      "relevance_grades": {"doc_015": 3}
    }
  ]
}
```

## CLI Quick Start

```bash
ir-eval validate tests/fixtures/golden_small.json
ir-eval evaluate examples/sample_results.json --golden tests/fixtures/golden_small.json --output run.json
ir-eval baseline set run.json --notes "sample"
ir-eval baseline show small-test-set
```

The ten queries give an MRR of 0.833 and a hit rate of 100% at k = 10.
The last two commands save and display a local baseline for `small-test-set`.

## Next Steps

- {doc}`user-guide/golden-sets` — Creating and managing golden sets
- {doc}`user-guide/evaluation` — Running evaluations in detail
- {doc}`user-guide/drift-detection` — Setting up regression detection
- {doc}`cli` — Full CLI reference

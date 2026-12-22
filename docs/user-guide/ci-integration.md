# CI/CD Integration

ir-eval is designed for CI/CD pipelines. This guide covers GitHub Actions setup, output formats, and exit code handling.

## GitHub Actions Workflow

Provide `golden.json` and `results.json` for the saved-results report. The drift step runs a fresh retrieval. Install the adapter registered as `my-system` and restore a baseline for the same golden set before that step.

```yaml
name: Retrieval Evaluation
on:
  pull_request:
    branches: [main]

jobs:
  eval:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Install
        run: pip install git+https://github.com/brandon-behring/ir-eval.git

      - name: Run evaluation
        run: |
          ir-eval evaluate results.json \
            --golden golden.json \
            --format markdown \
            > eval_report.md

      - name: Check for regression
        run: |
          ir-eval drift golden.json \
            --adapter my-system \
            --exit-code \
            --format markdown \
            > drift_report.md

      - name: Comment on PR
        if: always()
        uses: marocchino/sticky-pull-request-comment@v2
        with:
          path: eval_report.md
```

## Output Formats for CI

### JSON (machine-readable)

```bash
ir-eval evaluate results.json --golden golden.json --format json
```

Parse in downstream steps:

```bash
MRR=$(ir-eval evaluate results.json --golden golden.json --format json | jq '.metrics.mrr')
```

### Markdown (PR comments)

```bash
ir-eval evaluate results.json --golden golden.json --format markdown
```

Produces a table of the metrics and a list of the missed queries, suitable for GitHub PR comments.

## Exit Codes

| Code | Meaning |
|------|---------|
| 0 | No critical drift with `--exit-code`. Also possible if no queries overlap. |
| 1 | Critical drift with `--exit-code`, missing adapter or missing baseline |

## Baseline Management in CI

Use a reviewed run to set the baseline and restore the resulting `.ir-eval/baselines/` directory on each CI run. The files can contain queries and retrieved content, so inspect them first: commit or cache them only if they hold nothing private, because a pull request can read the cache of its base branch. Otherwise fetch them from private storage.

```bash
ir-eval evaluate results.json --golden golden.json --output run.json
ir-eval baseline set run.json --notes "reviewed reference"
```

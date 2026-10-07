<div align="center">

# Arbiter

### Autonomous, distributed intelligence for codebase analysis and verification

[![Tests](https://github.com/Parul2007/Arbiter/actions/workflows/arbiter_pipeline.yml/badge.svg?branch=main)](https://github.com/Parul2007/Arbiter/actions/workflows/arbiter_pipeline.yml)
[![Python](https://img.shields.io/badge/Python-%E2%89%A53.11-355C4B)](https://python.org/)
[![LangGraph](https://img.shields.io/badge/Graph-LangGraph-4A6274)](https://langchain-ai.github.io/langgraph/)
[![License: MIT](https://img.shields.io/badge/license-MIT-665474)](LICENSE)

[Abstract](#abstract) · [Architecture](#architecture) · [Local execution](#local-execution) · [GitHub Actions](#github-actions-integration) · [Library usage](#programmatic-api) · [Evaluation](#evaluated-learning)

</div>

## Abstract

Code review requires more than static linting: it demands a deep contextual understanding of intended logic, security boundaries, and architectural patterns. **Arbiter** brings a team of specialized AI agents directly into your repository. It connects structural analysis, vulnerability scanning, and testing verification into a single, cohesive intelligence report.

Arbiter runs locally on **Python 3.11+** and coordinates via **LangGraph**. The system leverages Claude to parallelize discrete analysis tasks, rejecting noise and resolving contradictions before presenting the final verdict. It does not replace the developer; rather, it durably records authorized observations, highlights unfinished logic, and rejects pull requests when the required security or structural evidence is missing.

> **Execution status.** Arbiter strictly enforces a `temperature=0` environment for deterministic analysis. It processes context boundaries safely through dynamic diff chunking, ensuring that large-scale modifications do not result in context-window collapse. The implementation includes executable regression tests and a baseline evaluation path.

## Architecture

<p align="center">

```mermaid
graph TD
    CR[Core Router] -->|Parallel Execution| LE[Logic & Anomaly Engine]
    CR -->|Parallel Execution| VS[Vulnerability Scanner]
    CR -->|Parallel Execution| SA[Structural Analyst]
    CR -->|Parallel Execution| RV[Reliability Verifier]
    
    LE --> SM[Synthesis Module]
    VS --> SM
    SA --> SM
    RV --> SM
    
    style CR fill:#1a1a1a,stroke:#555,stroke-width:1px,color:#fff
    style SM fill:#1a1a1a,stroke:#555,stroke-width:1px,color:#fff
    style LE fill:#2d3436,stroke:#777,color:#fff
    style VS fill:#2d3436,stroke:#777,color:#fff
    style SA fill:#2d3436,stroke:#777,color:#fff
    style RV fill:#2d3436,stroke:#777,color:#fff
```

</p>

<p align="center"><em>Figure 1. The development lifecycle shares durable state; task execution and verification have separate evidence requirements. The Core Router dynamically provisions specialized engines based on the modification footprint.</em></p>

| Layer | Responsibility | Analytical Focus |
| :--- | :--- | :--- |
| **Core Router** | Analyzes the modification footprint, selects appropriate specialists, and provides routing rationale. | Differential slicing, execution graph pruning |
| **Logic & Anomaly** | Detects off-by-one miscalculations, null pointer references, infinite recursions, and incorrect returns. | State mutations, control flow, mathematical boundaries |
| **Vulnerability** | Identifies injection vectors, hardcoded credentials, insecure deserialization, and authentication flaws. | Data sanitization, cryptographic misuse, IAM |
| **Structural** | Evaluates naming conventions, complexity thresholds, code duplication, and adherence to style paradigms. | Cyclomatic complexity, duplication, idiomatic standards |
| **Reliability** | Highlights untested branching logic, edge cases, regression vulnerabilities, and recommends test scenarios. | Branch coverage, negative testing, mocked states |
| **Synthesis** | Aggregates reports into a unified intelligence brief, resolving contradictions across engines. | Consolidation, severity escalation, contradiction resolution |

The canonical entry point is `arbiter`. The system natively generates `review.md` as its primary output artifact, while raw execution traces are durably recorded in the ignored `logs/review.log` directory.

### Context boundaries and limitations

Arbiter is explicitly designed to handle realistic, large-scale pull requests without hallucinating or overflowing context windows. 

Massive diffs are intercepted by `src/chunker.py`. It partitions data structurally by file (`diff --git` blocks) and enforces token boundaries (`MAX_DIFF_CHARS`, configurable in `src/config.py`). When a diff exceeds this threshold, the chunker trims the block proportionally and prepends a contextual warning to the LLM. This explicitly informs the specialized engines that the context is incomplete, preventing them from making assumptions about truncated code.

## Local execution

Arbiter exposes a small, agent-agnostic CLI that operates identically whether on your local machine or in an automated pipeline. It never writes state to your source code and never runs arbitrary commands against your working directory.

### 1. Global Installation

You can install Arbiter directly from this repository to use it anywhere on your system.

```sh
pip install git+https://github.com/Parul2007/Arbiter.git
export ANTHROPIC_API_KEY=sk-ant-...
```

### 2. Querying the diff

Once installed, the `arbiter` command connects to your local git repository. Every answer carries where it came from.

```sh
arbiter                        # reviews staged changes (default)
arbiter --unstaged             # reviews unstaged working tree changes
arbiter --branch main          # reviews all changes on current branch vs main
arbiter --commit abc1234       # reviews a specific commit hash
arbiter --file patch.diff      # reviews a raw unified diff file
```

For automation, pipe the output directly to a file:

```sh
arbiter --branch main --output analysis.md
```

If multiple engines flag the same code block—for instance, the Logic Engine flags a dangerous loop and the Vulnerability Scanner flags it as a Denial of Service vector—the **Synthesis Module** unifies the alert and automatically escalates the severity to the highest observed tier.

```
$ arbiter --file scenario.diff
## Arbiter Intelligence Report

### Critical Alerts (Block Merge)
1. [CRITICAL] Injection vector identified in fetch_user() — direct string concatenation bypassing parameterized queries.

### Enhancements (Recommended)
1. transfer_funds() lacks boundary constraints — negative transfers are mathematically possible.

### Final Verdict
REQUEST CHANGES — Resolution of critical vulnerabilities is mandatory prior to integration.
```

## GitHub Actions integration

Long-running coding work needs more than a local conversation history: it needs a durable account inside the repository. You can configure Arbiter to act as an automated reviewer on all your pull requests.

### Configuration

Add the workflow file to your repository and it will post an AI review as a comment on every PR automatically.

**1. Pull the workflow into your repository:**
```sh
mkdir -p .github/workflows
curl -o .github/workflows/arbiter_pipeline.yml \
  https://raw.githubusercontent.com/Parul2007/Arbiter/main/.github/workflows/arbiter_pipeline.yml
```

**2. Authorize execution:**
Navigate to your repository on GitHub: `Settings → Secrets and variables → Actions → New repository secret`:
- **Name:** `ANTHROPIC_API_KEY`
- **Value:** Your Anthropic API key

When a pull request is opened or synchronized, the pipeline triggers `arbiter --file pr.diff --output review.md`, reads the generated intelligence report, and injects it securely into the pull request conversation.

## Programmatic API

Arbiter is not only drawn as a CLI; it can be asked programmatic questions. After installing (`pip install -e .` or `pip install git+https://github.com/Parul2007/Arbiter.git`), you can invoke the execution graph directly in Python.

```python
from arbiter import run_review

# Pass a unified diff string (e.g., extracted from `git diff` or an API)
diff_payload = """
diff --git a/core/auth.py b/core/auth.py
--- a/core/auth.py
+++ b/core/auth.py
@@ -1,5 +1,6 @@
...
"""

# Supply the specific files modified to aid graph pruning
targets = ["core/auth.py", "core/db.py"]

# Execute the graph and capture the synthesis
analysis = run_review(diff_payload, targets)
print(analysis)
```

## Running the synthetic demo

Two panels ship with Arbiter. While you can run it against your own code, the repository includes an isolated synthetic project designed to trigger every specialist engine simultaneously.

The `examples/sample_diff.py` utility contains a realistic financial transfer feature laced with logic flaws, security loopholes, and structural issues.

```sh
# 1. Clone the repository locally
git clone https://github.com/Parul2007/Arbiter.git
cd Arbiter
pip install -r requirements.txt
pip install -e .

# 2. Run the isolated synthetic project
python -m src.main
```

The system will dissect the hidden flaws (e.g., arbitrary command execution via `subprocess.run`, insecure deserialization, negative fund transfers) and persist the trace to `logs/review.log`.

## Evaluated learning

The implementation includes executable regression tests and a baseline/candidate evaluation path. Before deploying Arbiter into a production environment, you can verify its analytical accuracy against a known truth set.

```sh
python -m evals.run_eval
```

The evaluation suite tests four specific vectors:
1. **SQL Injection:** Verifies the Vulnerability Scanner catches unescaped concatenation.
2. **Hardcoded Secrets:** Verifies the detection of committed credentials.
3. **Off-by-one errors:** Verifies the Logic Engine catches array boundary faults.
4. **Clean Code:** Verifies the system does not hallucinate false positives on a perfect baseline.

The harness uses keyword assertion to prove detection reliability. It exits with code `0` only if the system accurately captures all targeted anomalies without false positives. This provides a repeatable regression check when upgrading the underlying `claude-haiku` model in `src/config.py`.

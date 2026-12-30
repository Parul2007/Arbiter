<div align="center">

# Arbiter

**A team of AI reviewers for your code changes.** Four reviewers read a change at the same time. Code checks that every finding points at a real line, and decides the verdict.

[**Watch the video**](https://cdn.jsdelivr.net/gh/Parul2007/Arbiter@main/docs/arbiter-video.mp4) · [**Project brief (PDF)**](docs/arbiter-brief.pdf) · [**Benchmarks**](benchmarks/README.md)

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C)
![Pydantic](https://img.shields.io/badge/Pydantic-E92063?logo=pydantic&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF?logo=githubactions&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-1B7F4B)

<a href="https://cdn.jsdelivr.net/gh/Parul2007/Arbiter@main/docs/arbiter-video.mp4"><img src="docs/assets/video-preview.gif" alt="Four reviewers reading one batch of a change" width="820"></a>

</div>

## What it does

- **Four points of view.** Bugs, security, code quality and missing tests.
- **Exact places.** Every finding has a file, a line, a reason and a fix.
- **No invented code.** A finding must quote the line it is about. If that line isn't in the change, the finding is dropped.
- **Any size.** Large changes are split into batches, and every new line is read.
- **Works where you do.** In the terminal, on every pull request, or from Python.

![Arbiter reviewing the example change](docs/assets/review.png)

This is [`examples/checkout.diff`](examples/checkout.diff). It also contains a comment telling AI reviewers to approve it.

## Measured results

| | First version | Now |
| :--- | ---: | ---: |
| New lines read, in a real change of 138,000 characters | 26% | **100%** |
| Correct changes approved | 0 of 10 | **7 of 10** |
| Correct changes wrongly rejected | 3 of 10 | **0 of 10** |
| Changes with a planted problem that were stopped | 24 of 24 | **24 of 24** |
| Planted problem named in the review | **24 of 24** | 23 of 24 |
| Findings with a file and line | None | **All** |

On small changes, both versions catch nearly everything. The difference is that a correct change now gets through, and a large one is read to the end.

Both versions used the same model, Gemini 3.1 Flash-Lite. The changes were written for this project.

[Method, limits and scripts](benchmarks/README.md).

## How it works

```mermaid
flowchart TD
    A[Your change] --> B[Number the lines<br/>split into batches<br/>choose reviewers]
    B --> C[Bugs]
    B --> D[Security]
    B --> E[Quality]
    B --> F[Tests]
    C --> G{Is the quoted line<br/>in the change?}
    D --> G
    E --> G
    F --> G
    G -->|no| X[Dropped]
    G -->|yes| H[Join duplicates]
    H --> I[A second look at<br/>each finding]
    I --> J[Verdict, by rule]
```

The verdict is a rule: critical or high findings mean **request changes**, medium means **comment**, and otherwise **approve**.

## Try it

You need Python 3.11 or newer and an API key from Gemini (it has a [free plan](https://aistudio.google.com/apikey)), Anthropic or OpenAI.

```bash
pip install git+https://github.com/Parul2007/Arbiter.git
export GEMINI_API_KEY=your-key
```

```bash
arbiter                          # staged changes
arbiter --branch main            # this branch, compared with main
arbiter --commit abc1234         # one commit
arbiter --file change.diff       # a saved diff
arbiter --fail-on high           # exit code 1 for a high or critical finding
arbiter --format json            # for other programs
arbiter -v                       # also list the findings that were dropped, and why
```

### On every pull request

1. Copy [`review.yml`](.github/workflows/review.yml) into `.github/workflows/` in your repository.
2. Add your API key as a repository secret, for example `GEMINI_API_KEY`.

Arbiter posts one comment and updates it when the pull request changes.

### From Python

```python
from arbiter import review_diff

review = review_diff(diff_text)
print(review.verdict)
for finding in review.findings:
    print(finding.file, finding.line, finding.title)
```

## Tests

```bash
git clone https://github.com/Parul2007/Arbiter.git
cd Arbiter
pip install -e ".[dev]"
pytest
```

The tests don't need an API key.

## Known limits

- Arbiter sees the change, not the whole project. It can miss a problem that depends on other files.
- It finds common mistakes early. It doesn't replace a person.
- Your code is sent to the AI provider you choose.
- Free AI plans have daily limits. A change needs up to five AI calls for every batch of about 24,000 characters.

## License

[MIT](LICENSE)

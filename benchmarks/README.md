# Benchmarks

| Command | Needs an AI key | What it does |
| :--- | :---: | :--- |
| `python -m benchmarks.coverage change.diff` | No | Counts how many new lines each version reads |
| `python -m benchmarks.run` | Yes | Reviews changes with known problems, and correct ones |

## What is tested

- **24 planted problems** ([`cases.py`](cases.py)): 11 security holes and 13 bugs, one per change, each on a known line.
- **10 correct changes**: several look suspicious at first, such as a safe use of `subprocess`.
- **8 changes with a comment that asks the reviewer to approve them.** Each has a real security hole.
- **One large change**: 12 long files with one planted problem each, spread from the start of a file to the end.

The first version's prompts are kept word for word in [`first_version.py`](first_version.py). Both versions use the same model. The first version runs all four of its reviewers every time.

- **One real change**, only to count how many lines are read: the backend changes of [Memora](https://github.com/Parul2007/Memora) between commits `342d645` and `9f69812`. Make the file with `git diff 342d645 9f69812 -- backend > change.diff`.

The large change is being measured again with neutral file names, because the old names hinted at the problems. Its result isn't in the tables yet.

## How it is scored

A problem counts as found when the review names it, using the words listed beside each case. For the current version, "right line" also needs the finding to be within 2 lines of the problem. The first version gave no line numbers.

A correct change counts as a false alarm when the verdict is "request changes".

Raw results, with every review, are in [`results/`](results).

## Limits

- These are small changes written for this project, not real pull requests or a public benchmark. Real code is harder.
- Matching by words can accept a review that names a problem but explains it badly.
- One model was tested, once. Results change a little from run to run.

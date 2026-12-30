"""The arbiter command."""

import argparse
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console

console = Console()
errors = Console(stderr=True)


class GitError(RuntimeError):
    pass


def git(*args: str) -> str:
    result = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode:
        raise GitError(result.stderr.strip())
    return result.stdout


def get_diff(args: argparse.Namespace) -> str:
    if args.file == "-":
        return sys.stdin.read()
    if args.file:
        return Path(args.file).read_text(encoding="utf-8", errors="replace")
    if args.branch:
        return git("diff", f"{args.branch}...HEAD", "--")
    if args.commit:
        return git("show", "--format=", args.commit, "--")
    if args.unstaged:
        return git("diff")
    return git("diff", "--cached")


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="arbiter", description="Review a code change with a team of AI reviewers. Reviews staged changes by default.")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--branch", metavar="NAME", help="review this branch against NAME, for example main")
    source.add_argument("--commit", metavar="SHA", help="review one commit")
    source.add_argument("--unstaged", action="store_true", help="review changes that aren't staged")
    source.add_argument("--file", metavar="PATH", help="review a saved diff, or - to read it from standard input")
    parser.add_argument("--format", choices=["text", "markdown", "json"], default="text")
    parser.add_argument("--output", metavar="PATH", help="write the review to a file (markdown, unless --format says otherwise)")
    parser.add_argument("--fail-on", choices=["critical", "high", "medium", "low"], metavar="LEVEL",
                        help="exit with code 1 if there is a finding at LEVEL or above, to stop a build")
    parser.add_argument("-v", "--verbose", action="store_true", help="also list findings that were dropped, and why")
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    load_dotenv(Path.cwd() / ".env")
    try:
        diff = get_diff(args)
        if not diff.strip():
            errors.print("No changes to review.")
            return 0

        from arbiter.findings import SEVERITIES
        from arbiter.graph import review_diff
        from arbiter.report import to_json, to_markdown, to_terminal

        with errors.status("Reviewing"):
            review = review_diff(diff)
    except Exception as exc:
        errors.print(f"[red]{type(exc).__name__}:[/red] {exc}")
        return 2

    if args.output:
        text = to_json(review) if args.format == "json" else to_markdown(review)
        Path(args.output).write_text(text, encoding="utf-8")
        errors.print(f"{review.verdict}. Review written to {args.output}")
    elif args.format == "text":
        to_terminal(review, console, args.verbose)
    else:
        print(to_json(review) if args.format == "json" else to_markdown(review))

    if args.fail_on:
        limit = SEVERITIES.index(args.fail_on)
        return int(any(SEVERITIES.index(f.severity) <= limit for f in review.findings))
    return 0


if __name__ == "__main__":
    sys.exit(main())

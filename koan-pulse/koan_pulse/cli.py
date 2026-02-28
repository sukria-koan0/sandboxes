"""CLI — point it at any git repo, see its heartbeat."""

import argparse
import os
import sys
from pathlib import Path

from .pulse import read_git_log, analyze
from .render import render_full


def main():
    parser = argparse.ArgumentParser(
        prog="pulse",
        description="See the heartbeat of a git repository.",
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Path to a git repository (default: current directory)",
    )
    parser.add_argument(
        "-n", "--max-commits",
        type=int,
        default=5000,
        help="Maximum commits to analyze (default: 5000)",
    )
    parser.add_argument(
        "-w", "--width",
        type=int,
        default=0,
        help="Heartbeat width in characters (default: terminal width)",
    )

    args = parser.parse_args()
    repo = Path(args.path).resolve()

    if not (repo / ".git").exists():
        print(f"  Not a git repository: {repo}", file=sys.stderr)
        sys.exit(1)

    width = args.width
    if width <= 0:
        try:
            width = os.get_terminal_size().columns - 4
        except OSError:
            width = 60

    commits = read_git_log(repo, max_commits=args.max_commits)
    vitals = analyze(commits)
    print(render_full(vitals, width=width))


if __name__ == "__main__":
    main()

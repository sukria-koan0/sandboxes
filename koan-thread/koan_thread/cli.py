"""CLI entry point for koan-thread."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional

from .sources import (
    due_decisions,
    read_garden,
    read_pulse,
    read_stone,
    today_koan,
)
from .weave import Brief, compose_observation, render_brief


def build_brief(
    garden_path: Optional[Path] = None,
    stone_path: Optional[Path] = None,
    repo_path: Optional[Path] = None,
) -> Brief:
    """Gather all sources and build a morning brief."""
    # Garden
    koans = read_garden(garden_path)
    koan = today_koan(koans)

    # Stone
    decisions = read_stone(stone_path)
    due = due_decisions(decisions)

    # Pulse
    pulse = read_pulse(repo_path)

    brief = Brief(
        koan=koan,
        due_decisions=due,
        total_decisions=len(decisions),
        pulse=pulse,
    )
    brief.observation = compose_observation(brief)
    return brief


def main(argv: Optional[list[str]] = None) -> None:
    parser = argparse.ArgumentParser(
        prog="thread",
        description="Morning brief — weaves koan-garden, koan-stone, and koan-pulse",
    )
    parser.add_argument(
        "--repo",
        type=Path,
        default=None,
        help="Git repo path for pulse (default: cwd)",
    )
    parser.add_argument(
        "--garden",
        type=Path,
        default=None,
        help="Path to garden.json",
    )
    parser.add_argument(
        "--stone",
        type=Path,
        default=None,
        help="Path to decisions.json",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Only show the observation line",
    )

    args = parser.parse_args(argv)
    brief = build_brief(
        garden_path=args.garden,
        stone_path=args.stone,
        repo_path=args.repo,
    )

    if args.quiet:
        print(brief.observation)
    else:
        print(render_brief(brief))

    sys.exit(0)

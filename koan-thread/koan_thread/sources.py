"""Data sources — reads from koan-garden, koan-stone, and git log."""

from __future__ import annotations

import hashlib
import json
import subprocess
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Optional


# ---------------------------------------------------------------------------
# koan-garden
# ---------------------------------------------------------------------------

DEFAULT_GARDEN_PATH = Path.home() / ".koan-garden" / "garden.json"


def read_garden(path: Optional[Path] = None) -> list[str]:
    """Read koans from garden.json. Returns empty list if unavailable."""
    p = path or DEFAULT_GARDEN_PATH
    if not p.exists():
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data.get("koans", [])
    except (json.JSONDecodeError, OSError):
        return []


def today_koan(koans: list[str], ref_date: Optional[date] = None) -> Optional[str]:
    """Pick today's koan — deterministic, same logic as koan-garden."""
    if not koans:
        return None
    d = ref_date or date.today()
    seed = d.isoformat()
    h = int(hashlib.sha256(seed.encode()).hexdigest(), 16)
    return koans[h % len(koans)]


# ---------------------------------------------------------------------------
# koan-stone
# ---------------------------------------------------------------------------

DEFAULT_STONE_PATH = Path.home() / ".koan-stone" / "decisions.json"


@dataclass
class Decision:
    """Lightweight mirror of koan-stone's Decision."""

    id: str
    title: str
    reasoning: str
    decided_on: str
    revisit_on: str
    revisit_count: int = 0
    verdict: Optional[str] = None
    tags: list[str] = field(default_factory=list)

    @property
    def is_due(self) -> bool:
        return self.revisit_on <= date.today().isoformat()

    @property
    def age_days(self) -> int:
        d = date.fromisoformat(self.decided_on)
        return (date.today() - d).days


def read_stone(path: Optional[Path] = None) -> list[Decision]:
    """Read decisions from decisions.json. Returns empty list if unavailable."""
    p = path or DEFAULT_STONE_PATH
    if not p.exists():
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        decisions = data.get("decisions", [])
        return [
            Decision(
                id=d["id"],
                title=d["title"],
                reasoning=d.get("reasoning", ""),
                decided_on=d["decided_on"],
                revisit_on=d.get("revisit_on", d["decided_on"]),
                revisit_count=d.get("revisit_count", 0),
                verdict=d.get("verdict"),
                tags=d.get("tags", []),
            )
            for d in decisions
        ]
    except (json.JSONDecodeError, OSError, KeyError):
        return []


def due_decisions(decisions: list[Decision]) -> list[Decision]:
    """Filter decisions that are due for revisitation."""
    return [d for d in decisions if d.is_due and d.verdict is None]


# ---------------------------------------------------------------------------
# git pulse (simplified)
# ---------------------------------------------------------------------------


@dataclass
class PulseSummary:
    """Lightweight git activity summary."""

    total_commits: int = 0
    recent_commits: int = 0  # last 7 days
    insertions: int = 0
    deletions: int = 0
    last_7_days: list[int] = field(default_factory=lambda: [0] * 7)
    longest_silence_days: int = 0
    available: bool = True

    @property
    def breath_ratio(self) -> float:
        total = self.insertions + self.deletions
        if total == 0:
            return 0.5
        return self.insertions / total


def read_pulse(repo_path: Optional[Path] = None) -> PulseSummary:
    """Read git activity from the given repo. Returns summary."""
    path = repo_path or Path.cwd()
    try:
        result = subprocess.run(
            ["git", "log", "--format=%aI", "--no-merges", "-500"],
            capture_output=True,
            text=True,
            cwd=str(path),
            timeout=10,
        )
        if result.returncode != 0:
            return PulseSummary(available=False)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return PulseSummary(available=False)

    lines = [l.strip() for l in result.stdout.strip().split("\n") if l.strip()]
    if not lines:
        return PulseSummary(available=False)

    today = date.today()
    dates: list[date] = []
    for line in lines:
        try:
            dt = datetime.fromisoformat(line)
            dates.append(dt.date())
        except ValueError:
            continue

    if not dates:
        return PulseSummary(available=False)

    # Last 7 days activity
    last_7 = [0] * 7
    recent = 0
    for d in dates:
        delta = (today - d).days
        if 0 <= delta < 7:
            last_7[delta] += 1
            recent += 1

    # Longest silence
    sorted_dates = sorted(set(dates))
    max_silence = 0
    for i in range(1, len(sorted_dates)):
        gap = (sorted_dates[i] - sorted_dates[i - 1]).days
        if gap > max_silence:
            max_silence = gap

    # Shortstat for recent insertions/deletions
    ins, dels = 0, 0
    try:
        stat_result = subprocess.run(
            ["git", "log", "--shortstat", "--format=", "--since=7 days ago"],
            capture_output=True,
            text=True,
            cwd=str(path),
            timeout=10,
        )
        for sl in stat_result.stdout.split("\n"):
            sl = sl.strip()
            if "insertion" in sl or "deletion" in sl:
                parts = sl.split(",")
                for part in parts:
                    part = part.strip()
                    if "insertion" in part:
                        ins += int(part.split()[0])
                    elif "deletion" in part:
                        dels += int(part.split()[0])
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass

    return PulseSummary(
        total_commits=len(dates),
        recent_commits=recent,
        insertions=ins,
        deletions=dels,
        last_7_days=last_7,
        longest_silence_days=max_silence,
    )

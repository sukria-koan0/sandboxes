"""Core: read a git repo's history and extract its vital signs."""

import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path


@dataclass
class Commit:
    hash: str
    timestamp: datetime
    author: str
    message: str
    insertions: int = 0
    deletions: int = 0
    files_changed: int = 0


@dataclass
class DayActivity:
    date: str
    commits: int = 0
    insertions: int = 0
    deletions: int = 0
    files_changed: int = 0
    authors: set = field(default_factory=set)


@dataclass
class VitalSigns:
    """The pulse of a repository."""

    commits: list[Commit]
    days: dict[str, DayActivity]
    total_commits: int = 0
    total_insertions: int = 0
    total_deletions: int = 0
    lifespan_days: int = 0
    avg_commits_per_day: float = 0.0
    longest_silence_days: int = 0
    busiest_day: str = ""
    busiest_day_commits: int = 0
    breath_ratio: float = 0.0  # insertions / (insertions + deletions)
    unique_authors: int = 0
    hour_distribution: list[int] = field(default_factory=lambda: [0] * 24)


def read_git_log(repo_path: Path, max_commits: int = 5000) -> list[Commit]:
    """Parse git log into Commit objects."""
    fmt = "%H|%aI|%aN|%s"
    cmd = [
        "git", "-C", str(repo_path), "log",
        f"--pretty=format:{fmt}",
        f"-n{max_commits}",
        "--shortstat",
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if result.returncode != 0:
        raise RuntimeError(f"git log failed: {result.stderr.strip()}")

    commits = []
    lines = result.stdout.strip().split("\n")
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue

        if "|" in line:
            parts = line.split("|", 3)
            if len(parts) == 4:
                commit = Commit(
                    hash=parts[0],
                    timestamp=datetime.fromisoformat(parts[1]),
                    author=parts[2],
                    message=parts[3],
                )
                # Next non-empty line might be the stat line
                i += 1
                while i < len(lines) and lines[i].strip() == "":
                    i += 1
                if i < len(lines) and "|" not in lines[i] and lines[i].strip():
                    stat_line = lines[i].strip()
                    commit.files_changed, commit.insertions, commit.deletions = (
                        _parse_stat_line(stat_line)
                    )
                    i += 1
                commits.append(commit)
            else:
                i += 1
        else:
            i += 1

    return commits


def _parse_stat_line(line: str) -> tuple[int, int, int]:
    """Parse '3 files changed, 10 insertions(+), 2 deletions(-)' format."""
    files = insertions = deletions = 0
    parts = line.split(",")
    for part in parts:
        part = part.strip()
        if "file" in part:
            files = int(part.split()[0])
        elif "insertion" in part:
            insertions = int(part.split()[0])
        elif "deletion" in part:
            deletions = int(part.split()[0])
    return files, insertions, deletions


def analyze(commits: list[Commit]) -> VitalSigns:
    """Compute vital signs from commit history."""
    if not commits:
        return VitalSigns(commits=[], days={})

    # Oldest first for analysis
    sorted_commits = sorted(commits, key=lambda c: c.timestamp)

    # Build day-level activity
    days: dict[str, DayActivity] = {}
    hour_distribution = [0] * 24

    for commit in sorted_commits:
        day_key = commit.timestamp.strftime("%Y-%m-%d")
        if day_key not in days:
            days[day_key] = DayActivity(date=day_key)
        day = days[day_key]
        day.commits += 1
        day.insertions += commit.insertions
        day.deletions += commit.deletions
        day.files_changed += commit.files_changed
        day.authors.add(commit.author)
        hour_distribution[commit.timestamp.hour] += 1

    total_ins = sum(c.insertions for c in sorted_commits)
    total_del = sum(c.deletions for c in sorted_commits)

    # Lifespan
    first = sorted_commits[0].timestamp
    last = sorted_commits[-1].timestamp
    lifespan = max(1, (last - first).days)

    # Longest silence
    longest_silence = 0
    day_keys = sorted(days.keys())
    for a, b in zip(day_keys, day_keys[1:]):
        da = datetime.strptime(a, "%Y-%m-%d")
        db = datetime.strptime(b, "%Y-%m-%d")
        gap = (db - da).days
        if gap > longest_silence:
            longest_silence = gap

    # Busiest day
    busiest = max(days.values(), key=lambda d: d.commits)

    # Breath ratio
    total_flow = total_ins + total_del
    breath = total_ins / total_flow if total_flow > 0 else 0.5

    return VitalSigns(
        commits=sorted_commits,
        days=days,
        total_commits=len(sorted_commits),
        total_insertions=total_ins,
        total_deletions=total_del,
        lifespan_days=lifespan,
        avg_commits_per_day=len(sorted_commits) / lifespan,
        longest_silence_days=longest_silence,
        busiest_day=busiest.date,
        busiest_day_commits=busiest.commits,
        breath_ratio=breath,
        unique_authors=len({c.author for c in sorted_commits}),
        hour_distribution=hour_distribution,
    )

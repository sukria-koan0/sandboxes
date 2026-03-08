"""Core storage and logic for decision journaling."""

import hashlib
import json
import os
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional


# Revisit intervals: each time you revisit, the next interval grows
REVISIT_SCHEDULE = [7, 30, 90, 365]  # days


@dataclass
class Decision:
    """A recorded decision with its context."""

    id: str
    title: str
    reasoning: str
    decided_on: str  # ISO date
    revisit_on: str  # ISO date — next revisit
    revisit_count: int = 0
    verdict: Optional[str] = None  # "held", "wrong", "evolved"
    reflections: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)

    @staticmethod
    def generate_id(title: str, decided_on: str) -> str:
        raw = f"{title}:{decided_on}"
        return hashlib.sha256(raw.encode()).hexdigest()[:8]

    @classmethod
    def create(
        cls,
        title: str,
        reasoning: str,
        tags: list[str] | None = None,
        decided_on: date | None = None,
        revisit_days: int | None = None,
    ) -> "Decision":
        d = decided_on or date.today()
        decided_str = d.isoformat()
        revisit_delta = revisit_days if revisit_days is not None else REVISIT_SCHEDULE[0]
        revisit_str = (d + timedelta(days=revisit_delta)).isoformat()
        return cls(
            id=cls.generate_id(title, decided_str),
            title=title,
            reasoning=reasoning,
            decided_on=decided_str,
            revisit_on=revisit_str,
            tags=tags or [],
        )

    def next_revisit(self) -> str:
        """Compute the next revisit date based on the schedule."""
        idx = min(self.revisit_count, len(REVISIT_SCHEDULE) - 1)
        delta = REVISIT_SCHEDULE[idx]
        return (date.today() + timedelta(days=delta)).isoformat()

    def record_revisit(self, reflection: str, verdict: str) -> None:
        """Record a revisit: add reflection, advance schedule."""
        self.reflections.append(f"[{date.today().isoformat()}] {reflection}")
        self.verdict = verdict
        self.revisit_count += 1
        self.revisit_on = self.next_revisit()

    @property
    def age_days(self) -> int:
        d = date.fromisoformat(self.decided_on)
        return (date.today() - d).days

    @property
    def is_due(self) -> bool:
        return date.fromisoformat(self.revisit_on) <= date.today()


class Stone:
    """The decision journal — reads and writes a JSON store."""

    DEFAULT_PATH = Path.home() / ".koan-stone" / "decisions.json"

    def __init__(self, path: Path | None = None):
        self.path = path or self.DEFAULT_PATH
        self._decisions: dict[str, Decision] = {}
        self._load()

    def _load(self) -> None:
        if self.path.exists():
            with open(self.path) as f:
                data = json.load(f)
            for entry in data:
                d = Decision(**entry)
                self._decisions[d.id] = d

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "w") as f:
            json.dump(
                [asdict(d) for d in self._decisions.values()],
                f,
                indent=2,
                ensure_ascii=False,
            )

    def record(self, decision: Decision) -> Decision:
        """Record a new decision."""
        self._decisions[decision.id] = decision
        self._save()
        return decision

    def get(self, decision_id: str) -> Decision | None:
        """Get a decision by ID (supports prefix match)."""
        if decision_id in self._decisions:
            return self._decisions[decision_id]
        matches = [d for did, d in self._decisions.items() if did.startswith(decision_id)]
        return matches[0] if len(matches) == 1 else None

    def all(self) -> list[Decision]:
        """All decisions, newest first."""
        return sorted(
            self._decisions.values(),
            key=lambda d: d.decided_on,
            reverse=True,
        )

    def due(self) -> list[Decision]:
        """Decisions due for revisiting."""
        return sorted(
            [d for d in self._decisions.values() if d.is_due],
            key=lambda d: d.revisit_on,
        )

    def by_tag(self, tag: str) -> list[Decision]:
        """Filter decisions by tag."""
        return [d for d in self._decisions.values() if tag in d.tags]

    def by_verdict(self, verdict: str) -> list[Decision]:
        """Filter by verdict (held, wrong, evolved)."""
        return [d for d in self._decisions.values() if d.verdict == verdict]

    def stats(self) -> dict:
        """Summary statistics."""
        all_d = list(self._decisions.values())
        revisited = [d for d in all_d if d.revisit_count > 0]
        verdicts = {}
        for d in revisited:
            if d.verdict:
                verdicts[d.verdict] = verdicts.get(d.verdict, 0) + 1
        return {
            "total": len(all_d),
            "due": len(self.due()),
            "revisited": len(revisited),
            "verdicts": verdicts,
            "oldest_days": max((d.age_days for d in all_d), default=0),
        }

    def remove(self, decision_id: str) -> bool:
        """Remove a decision by ID."""
        d = self.get(decision_id)
        if d and d.id in self._decisions:
            del self._decisions[d.id]
            self._save()
            return True
        return False

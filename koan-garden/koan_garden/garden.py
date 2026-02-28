"""Core logic: store, retrieve, and contemplate koans."""

import hashlib
import json
import random
from datetime import date
from pathlib import Path

from .seeds import SEEDS

DEFAULT_GARDEN_PATH = Path.home() / ".koan-garden" / "garden.json"


class Garden:
    """A collection of koans, stored as a simple JSON file."""

    def __init__(self, path: Path | None = None):
        self.path = path or DEFAULT_GARDEN_PATH
        self._koans: list[str] = []
        self._load()

    def _load(self):
        if self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self._koans = data.get("koans", [])
        else:
            self._koans = list(SEEDS)
            self._save()

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = {"koans": self._koans}
        self.path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    @property
    def koans(self) -> list[str]:
        return list(self._koans)

    def __len__(self) -> int:
        return len(self._koans)

    def random(self) -> str:
        """Return a random koan."""
        return random.choice(self._koans)

    def today(self) -> str:
        """Return the koan of the day — deterministic per calendar day."""
        day_hash = hashlib.sha256(str(date.today()).encode()).hexdigest()
        index = int(day_hash, 16) % len(self._koans)
        return self._koans[index]

    def add(self, koan: str) -> bool:
        """Add a koan. Returns False if it already exists."""
        if koan in self._koans:
            return False
        self._koans.append(koan)
        self._save()
        return True

    def remove(self, index: int) -> str:
        """Remove a koan by index (0-based). Returns the removed koan."""
        koan = self._koans.pop(index)
        self._save()
        return koan

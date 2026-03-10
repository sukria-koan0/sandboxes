"""Tests for koan_thread.sources."""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

import pytest

from koan_thread.sources import (
    Decision,
    PulseSummary,
    due_decisions,
    read_garden,
    read_pulse,
    read_stone,
    today_koan,
)


# ---------------------------------------------------------------------------
# koan-garden
# ---------------------------------------------------------------------------


class TestReadGarden:
    def test_missing_file(self, tmp_path: Path):
        assert read_garden(tmp_path / "nope.json") == []

    def test_valid_garden(self, tmp_path: Path):
        p = tmp_path / "garden.json"
        p.write_text(json.dumps({"koans": ["a", "b", "c"]}))
        assert read_garden(p) == ["a", "b", "c"]

    def test_empty_garden(self, tmp_path: Path):
        p = tmp_path / "garden.json"
        p.write_text(json.dumps({"koans": []}))
        assert read_garden(p) == []

    def test_malformed_json(self, tmp_path: Path):
        p = tmp_path / "garden.json"
        p.write_text("not json")
        assert read_garden(p) == []

    def test_missing_koans_key(self, tmp_path: Path):
        p = tmp_path / "garden.json"
        p.write_text(json.dumps({"other": 1}))
        assert read_garden(p) == []


class TestTodayKoan:
    def test_empty_list(self):
        assert today_koan([]) is None

    def test_deterministic(self):
        koans = ["a", "b", "c", "d", "e"]
        d = date(2026, 3, 10)
        r1 = today_koan(koans, d)
        r2 = today_koan(koans, d)
        assert r1 == r2

    def test_different_dates_may_differ(self):
        koans = list("abcdefghijklmnop")
        d1 = date(2026, 1, 1)
        d2 = date(2026, 6, 15)
        # Not guaranteed to differ with small lists, but with 16 elements very likely
        r1 = today_koan(koans, d1)
        r2 = today_koan(koans, d2)
        # At minimum, both should be valid koans
        assert r1 in koans
        assert r2 in koans

    def test_single_koan(self):
        assert today_koan(["only"], date(2026, 1, 1)) == "only"


# ---------------------------------------------------------------------------
# koan-stone
# ---------------------------------------------------------------------------


def _make_decision_data(
    title: str = "test",
    days_ago: int = 10,
    revisit_days_ago: int = -3,
    verdict: str | None = None,
) -> dict:
    today = date.today()
    return {
        "id": f"abc{days_ago:05d}",
        "title": title,
        "reasoning": "because",
        "decided_on": (today - timedelta(days=days_ago)).isoformat(),
        "revisit_on": (today - timedelta(days=revisit_days_ago)).isoformat(),
        "revisit_count": 0,
        "verdict": verdict,
        "tags": ["test"],
    }


class TestReadStone:
    def test_missing_file(self, tmp_path: Path):
        assert read_stone(tmp_path / "nope.json") == []

    def test_valid_decisions(self, tmp_path: Path):
        p = tmp_path / "decisions.json"
        p.write_text(json.dumps({"decisions": [_make_decision_data()]}))
        result = read_stone(p)
        assert len(result) == 1
        assert result[0].title == "test"

    def test_empty_decisions(self, tmp_path: Path):
        p = tmp_path / "decisions.json"
        p.write_text(json.dumps({"decisions": []}))
        assert read_stone(p) == []

    def test_malformed_json(self, tmp_path: Path):
        p = tmp_path / "decisions.json"
        p.write_text("nope")
        assert read_stone(p) == []

    def test_multiple_decisions(self, tmp_path: Path):
        p = tmp_path / "decisions.json"
        data = {
            "decisions": [
                _make_decision_data("first", 30),
                _make_decision_data("second", 7),
            ]
        }
        p.write_text(json.dumps(data))
        result = read_stone(p)
        assert len(result) == 2

    def test_decision_with_verdict(self, tmp_path: Path):
        p = tmp_path / "decisions.json"
        data = {"decisions": [_make_decision_data(verdict="held")]}
        p.write_text(json.dumps(data))
        result = read_stone(p)
        assert result[0].verdict == "held"


class TestDecision:
    def test_is_due_past(self):
        d = Decision(
            id="x",
            title="t",
            reasoning="r",
            decided_on=(date.today() - timedelta(days=10)).isoformat(),
            revisit_on=(date.today() - timedelta(days=1)).isoformat(),
        )
        assert d.is_due is True

    def test_is_due_today(self):
        d = Decision(
            id="x",
            title="t",
            reasoning="r",
            decided_on=(date.today() - timedelta(days=10)).isoformat(),
            revisit_on=date.today().isoformat(),
        )
        assert d.is_due is True

    def test_not_due_future(self):
        d = Decision(
            id="x",
            title="t",
            reasoning="r",
            decided_on=(date.today() - timedelta(days=10)).isoformat(),
            revisit_on=(date.today() + timedelta(days=5)).isoformat(),
        )
        assert d.is_due is False

    def test_age_days(self):
        d = Decision(
            id="x",
            title="t",
            reasoning="r",
            decided_on=(date.today() - timedelta(days=42)).isoformat(),
            revisit_on=date.today().isoformat(),
        )
        assert d.age_days == 42


class TestDueDecisions:
    def test_filters_due_without_verdict(self):
        due = Decision(
            id="a",
            title="due",
            reasoning="r",
            decided_on="2025-01-01",
            revisit_on="2025-01-01",
        )
        not_due = Decision(
            id="b",
            title="not due",
            reasoning="r",
            decided_on="2025-01-01",
            revisit_on="2099-01-01",
        )
        resolved = Decision(
            id="c",
            title="resolved",
            reasoning="r",
            decided_on="2025-01-01",
            revisit_on="2025-01-01",
            verdict="held",
        )
        result = due_decisions([due, not_due, resolved])
        assert len(result) == 1
        assert result[0].id == "a"


# ---------------------------------------------------------------------------
# git pulse
# ---------------------------------------------------------------------------


class TestPulseSummary:
    def test_breath_ratio_balanced(self):
        p = PulseSummary(insertions=100, deletions=100)
        assert p.breath_ratio == 0.5

    def test_breath_ratio_creation(self):
        p = PulseSummary(insertions=100, deletions=0)
        assert p.breath_ratio == 1.0

    def test_breath_ratio_no_changes(self):
        p = PulseSummary(insertions=0, deletions=0)
        assert p.breath_ratio == 0.5

    def test_breath_ratio_deletion(self):
        p = PulseSummary(insertions=0, deletions=100)
        assert p.breath_ratio == 0.0


class TestReadPulse:
    def test_non_git_directory(self, tmp_path: Path):
        result = read_pulse(tmp_path)
        assert result.available is False

    def test_real_repo(self):
        """Test against the actual sandbox repo."""
        result = read_pulse(Path("/Users/alexissukrieh/Devel/sandboxes"))
        assert result.available is True
        assert result.total_commits > 0

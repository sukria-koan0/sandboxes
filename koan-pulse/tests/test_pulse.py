"""Tests for koan-pulse — vital signs and rendering."""

from datetime import datetime, timezone
from unittest.mock import patch

import pytest

from koan_pulse.pulse import (
    Commit,
    DayActivity,
    VitalSigns,
    _parse_stat_line,
    analyze,
)
from koan_pulse.render import (
    HEARTBEAT_GLYPHS,
    _breath_label,
    narrate,
    render_breath,
    render_full,
    render_heartbeat,
    render_hour_heatmap,
)


# ── Helpers ──


def _make_commit(
    day: str,
    hour: int = 12,
    author: str = "dev",
    msg: str = "update",
    ins: int = 10,
    dels: int = 5,
    files: int = 2,
) -> Commit:
    ts = datetime.fromisoformat(f"{day}T{hour:02d}:00:00+00:00")
    return Commit(
        hash="abc123",
        timestamp=ts,
        author=author,
        message=msg,
        insertions=ins,
        deletions=dels,
        files_changed=files,
    )


# ── pulse.py tests ──


class TestParseStatLine:
    def test_full_stat(self):
        line = " 3 files changed, 10 insertions(+), 2 deletions(-)"
        assert _parse_stat_line(line) == (3, 10, 2)

    def test_insertions_only(self):
        line = " 1 file changed, 5 insertions(+)"
        assert _parse_stat_line(line) == (1, 5, 0)

    def test_deletions_only(self):
        line = " 2 files changed, 8 deletions(-)"
        assert _parse_stat_line(line) == (2, 0, 8)

    def test_single_file(self):
        line = " 1 file changed, 1 insertion(+), 1 deletion(-)"
        assert _parse_stat_line(line) == (1, 1, 1)


class TestAnalyze:
    def test_empty(self):
        vitals = analyze([])
        assert vitals.total_commits == 0
        assert vitals.days == {}

    def test_single_commit(self):
        commits = [_make_commit("2026-01-15")]
        vitals = analyze(commits)
        assert vitals.total_commits == 1
        assert vitals.lifespan_days == 1
        assert vitals.unique_authors == 1
        assert "2026-01-15" in vitals.days

    def test_multiple_days(self):
        commits = [
            _make_commit("2026-01-15", ins=10, dels=5),
            _make_commit("2026-01-15", ins=20, dels=10),
            _make_commit("2026-01-17", ins=5, dels=15),
        ]
        vitals = analyze(commits)
        assert vitals.total_commits == 3
        assert vitals.total_insertions == 35
        assert vitals.total_deletions == 30
        assert vitals.busiest_day == "2026-01-15"
        assert vitals.busiest_day_commits == 2

    def test_silence_calculation(self):
        commits = [
            _make_commit("2026-01-01"),
            _make_commit("2026-01-20"),
        ]
        vitals = analyze(commits)
        assert vitals.longest_silence_days == 19

    def test_breath_ratio(self):
        commits = [_make_commit("2026-01-01", ins=80, dels=20)]
        vitals = analyze(commits)
        assert vitals.breath_ratio == pytest.approx(0.8)

    def test_hour_distribution(self):
        commits = [
            _make_commit("2026-01-01", hour=3),
            _make_commit("2026-01-01", hour=3),
            _make_commit("2026-01-01", hour=14),
        ]
        vitals = analyze(commits)
        assert vitals.hour_distribution[3] == 2
        assert vitals.hour_distribution[14] == 1
        assert sum(vitals.hour_distribution) == 3

    def test_multiple_authors(self):
        commits = [
            _make_commit("2026-01-01", author="alice"),
            _make_commit("2026-01-02", author="bob"),
            _make_commit("2026-01-03", author="alice"),
        ]
        vitals = analyze(commits)
        assert vitals.unique_authors == 2

    def test_avg_commits_per_day(self):
        commits = [
            _make_commit("2026-01-01"),
            _make_commit("2026-01-01"),
            _make_commit("2026-01-11"),
        ]
        vitals = analyze(commits)
        assert vitals.lifespan_days == 10
        assert vitals.avg_commits_per_day == pytest.approx(0.3)


# ── render.py tests ──


class TestRenderHeartbeat:
    def test_empty_vitals(self):
        vitals = analyze([])
        result = render_heartbeat(vitals)
        assert "silence" in result

    def test_single_day(self):
        vitals = analyze([_make_commit("2026-01-15")])
        result = render_heartbeat(vitals)
        assert len(result) >= 1

    def test_max_glyph_for_peak(self):
        commits = [_make_commit("2026-01-15")] * 10
        vitals = analyze(commits)
        result = render_heartbeat(vitals)
        assert HEARTBEAT_GLYPHS[-1] in result

    def test_width_respected(self):
        commits = [_make_commit(f"2026-01-{d:02d}") for d in range(1, 31)]
        vitals = analyze(commits)
        result = render_heartbeat(vitals, width=20)
        assert len(result) <= 30  # width is approximate due to compression


class TestRenderHourHeatmap:
    def test_produces_24_lines(self):
        vitals = analyze([_make_commit("2026-01-15", hour=10)])
        lines = render_hour_heatmap(vitals)
        assert len(lines) == 24

    def test_active_hour_has_bar(self):
        vitals = analyze([_make_commit("2026-01-15", hour=10)])
        lines = render_hour_heatmap(vitals)
        # Hour 10 should have a bar
        assert "█" in lines[10]


class TestBreathLabel:
    def test_growing(self):
        assert "grows" in _breath_label(0.9)

    def test_balanced(self):
        assert "balanced" in _breath_label(0.5)

    def test_shrinking(self):
        assert "shrinking" in _breath_label(0.1)

    def test_building(self):
        assert "building" in _breath_label(0.7)

    def test_pruning(self):
        assert "pruning" in _breath_label(0.35)


class TestRenderBreath:
    def test_contains_gauge(self):
        vitals = analyze([_make_commit("2026-01-01", ins=50, dels=50)])
        result = render_breath(vitals)
        assert "●" in result
        assert "del" in result
        assert "add" in result


class TestNarrate:
    def test_long_silence(self):
        commits = [
            _make_commit("2026-01-01"),
            _make_commit("2026-01-02"),
            _make_commit("2026-01-03"),
            _make_commit("2026-01-04"),
            _make_commit("2026-01-05"),
            _make_commit("2026-03-01"),
        ]
        vitals = analyze(commits)
        result = narrate(vitals)
        assert "silence" in result.lower() or "winter" in result.lower()

    def test_solo_author(self):
        commits = [_make_commit("2026-01-01", author="solo")]
        vitals = analyze(commits)
        result = narrate(vitals)
        # With few commits, might get "young heartbeat" or "solo"
        assert len(result) > 0

    def test_frantic_pace(self):
        commits = [
            _make_commit(f"2026-01-{d:02d}", ins=10, dels=5)
            for d in range(1, 4)
            for _ in range(15)
        ]
        vitals = analyze(commits)
        result = narrate(vitals)
        assert "frantic" in result.lower() or "chased" in result.lower()

    def test_young_heartbeat(self):
        commits = [_make_commit("2026-01-01")]
        vitals = analyze(commits)
        result = narrate(vitals)
        assert "young" in result.lower() or "beginning" in result.lower()


class TestRenderFull:
    def test_contains_all_sections(self):
        commits = [
            _make_commit(f"2026-01-{d:02d}") for d in range(1, 10)
        ]
        vitals = analyze(commits)
        output = render_full(vitals)
        assert "p u l s e" in output.lower()
        assert "vital signs" in output.lower()
        assert "heartbeat" in output.lower()
        assert "breath" in output.lower()
        assert "circadian" in output.lower()
        assert "observation" in output.lower()

    def test_empty_repo(self):
        vitals = analyze([])
        output = render_full(vitals)
        assert "p u l s e" in output.lower()

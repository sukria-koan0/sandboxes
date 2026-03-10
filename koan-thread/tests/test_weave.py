"""Tests for koan_thread.weave."""

from __future__ import annotations

from datetime import date, timedelta

from koan_thread.sources import Decision, PulseSummary
from koan_thread.weave import (
    Brief,
    compose_observation,
    heartbeat_glyph,
    render_breath,
    render_brief,
    render_heartbeat,
)


# ---------------------------------------------------------------------------
# Heartbeat glyphs
# ---------------------------------------------------------------------------


class TestHeartbeatGlyph:
    def test_zero(self):
        assert heartbeat_glyph(0) == " "

    def test_one(self):
        assert heartbeat_glyph(1) == "."

    def test_moderate(self):
        g = heartbeat_glyph(5)
        assert g in "·:░▒▓█"

    def test_high(self):
        g = heartbeat_glyph(50)
        assert g == "█"

    def test_monotonic(self):
        """Higher counts should produce >= glyph index."""
        glyphs = " .·:░▒▓█"
        prev_idx = 0
        for count in range(0, 40):
            g = heartbeat_glyph(count)
            idx = glyphs.index(g)
            assert idx >= prev_idx or count == 0
            prev_idx = idx


class TestRenderHeartbeat:
    def test_all_zeros(self):
        result = render_heartbeat([0] * 7)
        assert result == "       "
        assert len(result) == 7

    def test_length(self):
        assert len(render_heartbeat([1, 2, 3, 4, 5, 6, 7])) == 7

    def test_reversed_order(self):
        """Day 0 (today) should be rightmost."""
        strip = render_heartbeat([10, 0, 0, 0, 0, 0, 0])
        # Today (index 0) has 10 commits, should be the rightmost glyph
        assert strip[-1] != " "
        # 6 days ago (index 6) has 0 commits, should be leftmost
        assert strip[0] == " "


# ---------------------------------------------------------------------------
# Breath gauge
# ---------------------------------------------------------------------------


class TestRenderBreath:
    def test_pure_creation(self):
        result = render_breath(1.0)
        assert "100%" in result
        assert "creation" in result

    def test_pure_deletion(self):
        result = render_breath(0.0)
        assert "0%" in result
        assert "pruning" in result

    def test_balanced(self):
        result = render_breath(0.5)
        assert "50%" in result
        assert "balance" in result

    def test_custom_width(self):
        result = render_breath(0.5, width=10)
        # Bar should be 10 chars inside brackets
        bar = result.split("[")[1].split("]")[0]
        assert len(bar) == 10


# ---------------------------------------------------------------------------
# Observation
# ---------------------------------------------------------------------------


class TestComposeObservation:
    def test_empty_brief(self):
        b = Brief()
        obs = compose_observation(b)
        assert "empty" in obs.lower() or "blank" in obs.lower()

    def test_with_due_decisions(self):
        d = Decision(
            id="abc12345",
            title="Use JSON",
            reasoning="r",
            decided_on=(date.today() - timedelta(days=30)).isoformat(),
            revisit_on=(date.today() - timedelta(days=1)).isoformat(),
        )
        b = Brief(due_decisions=[d], total_decisions=1)
        obs = compose_observation(b)
        assert "Use JSON" in obs

    def test_multiple_due(self):
        decisions = [
            Decision(
                id=f"id{i}",
                title=f"d{i}",
                reasoning="r",
                decided_on="2025-01-01",
                revisit_on="2025-01-01",
            )
            for i in range(3)
        ]
        b = Brief(due_decisions=decisions, total_decisions=3)
        obs = compose_observation(b)
        assert "3 decisions" in obs

    def test_active_pulse(self):
        p = PulseSummary(recent_commits=8, available=True)
        b = Brief(pulse=p, total_decisions=1)
        obs = compose_observation(b)
        assert "8 commits" in obs

    def test_quiet_pulse(self):
        p = PulseSummary(recent_commits=0, available=True)
        b = Brief(pulse=p, total_decisions=1)
        obs = compose_observation(b)
        assert "rests" in obs

    def test_restless_pulse(self):
        p = PulseSummary(recent_commits=25, available=True)
        b = Brief(pulse=p, total_decisions=1)
        obs = compose_observation(b)
        assert "restless" in obs

    def test_heavy_creation(self):
        p = PulseSummary(
            recent_commits=5,
            insertions=100,
            deletions=5,
            available=True,
        )
        b = Brief(pulse=p, total_decisions=1)
        obs = compose_observation(b)
        assert "creation" in obs

    def test_heavy_deletion(self):
        p = PulseSummary(
            recent_commits=5,
            insertions=5,
            deletions=100,
            available=True,
        )
        b = Brief(pulse=p, total_decisions=1)
        obs = compose_observation(b)
        assert "clearing" in obs

    def test_koan_alone(self):
        b = Brief(koan="What is this?")
        obs = compose_observation(b)
        assert "alone" in obs or "stands" in obs


# ---------------------------------------------------------------------------
# Full render
# ---------------------------------------------------------------------------


class TestRenderBrief:
    def test_contains_header(self):
        b = Brief()
        b.observation = "test"
        output = render_brief(b)
        assert "Morning Brief" in output

    def test_contains_koan(self):
        b = Brief(koan="The empty cup")
        b.observation = "test"
        output = render_brief(b)
        assert "The empty cup" in output

    def test_contains_due_decisions(self):
        d = Decision(
            id="abc12345",
            title="Ship it",
            reasoning="r",
            decided_on=(date.today() - timedelta(days=10)).isoformat(),
            revisit_on=(date.today() - timedelta(days=1)).isoformat(),
        )
        b = Brief(due_decisions=[d], total_decisions=1)
        b.observation = "test"
        output = render_brief(b)
        assert "Ship it" in output
        assert "abc12345" in output

    def test_no_due_shows_count(self):
        b = Brief(total_decisions=5)
        b.observation = "test"
        output = render_brief(b)
        assert "5 recorded" in output

    def test_contains_pulse(self):
        p = PulseSummary(
            recent_commits=10,
            insertions=50,
            deletions=20,
            last_7_days=[2, 1, 3, 0, 2, 1, 1],
            available=True,
        )
        b = Brief(pulse=p)
        b.observation = "test"
        output = render_brief(b)
        assert "Pulse" in output
        assert "Breath" in output
        assert "10 commits" in output

    def test_no_pulse_when_unavailable(self):
        p = PulseSummary(available=False)
        b = Brief(pulse=p)
        b.observation = "test"
        output = render_brief(b)
        assert "Pulse" not in output

    def test_quiet_mode_in_cli(self):
        """Quiet mode is handled in CLI, not render — brief always renders full."""
        b = Brief(koan="test koan")
        b.observation = "observation text"
        output = render_brief(b)
        assert "test koan" in output
        assert "observation text" in output

    def test_full_brief(self):
        """Integration: a brief with all sources populated."""
        d = Decision(
            id="xyz99999",
            title="Go zero-dep",
            reasoning="simplicity",
            decided_on=(date.today() - timedelta(days=30)).isoformat(),
            revisit_on=(date.today() - timedelta(days=1)).isoformat(),
        )
        p = PulseSummary(
            recent_commits=7,
            insertions=200,
            deletions=50,
            last_7_days=[1, 2, 0, 1, 1, 1, 1],
            available=True,
        )
        b = Brief(
            koan="What weighs nothing but holds everything?",
            due_decisions=[d],
            total_decisions=3,
            pulse=p,
        )
        b.observation = compose_observation(b)
        output = render_brief(b)
        assert "Morning Brief" in output
        assert "What weighs nothing" in output
        assert "Go zero-dep" in output
        assert "Pulse" in output
        assert "Breath" in output
        assert len(output) > 100

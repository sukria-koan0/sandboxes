"""Tests for terminal rendering."""

from datetime import date, timedelta

from koan_stone.render import (
    _age_label,
    _status_icon,
    _verdict_label,
    render_decision,
    render_due_summary,
    render_revisit_prompt,
    render_stats,
)
from koan_stone.stone import Decision


class TestAgeLabel:
    def test_today(self):
        assert _age_label(0) == "today"

    def test_yesterday(self):
        assert _age_label(1) == "yesterday"

    def test_days(self):
        assert _age_label(5) == "5 days ago"

    def test_one_week(self):
        assert _age_label(7) == "1 week ago"

    def test_weeks(self):
        assert _age_label(21) == "3 weeks ago"

    def test_one_month(self):
        assert _age_label(30) == "1 month ago"

    def test_months(self):
        assert _age_label(90) == "3 months ago"

    def test_one_year(self):
        assert _age_label(365) == "1 year ago"

    def test_years(self):
        assert _age_label(730) == "2 years ago"


class TestStatusIcon:
    def test_due(self):
        d = Decision.create("T", "R")
        d.revisit_on = (date.today() - timedelta(days=1)).isoformat()
        assert _status_icon(d) == "?"

    def test_held(self):
        d = Decision.create("T", "R")
        d.verdict = "held"
        assert _status_icon(d) == "+"

    def test_wrong(self):
        d = Decision.create("T", "R")
        d.verdict = "wrong"
        assert _status_icon(d) == "x"

    def test_evolved(self):
        d = Decision.create("T", "R")
        d.verdict = "evolved"
        assert _status_icon(d) == "~"

    def test_fresh(self):
        d = Decision.create("T", "R")
        assert _status_icon(d) == "."


class TestVerdictLabel:
    def test_held(self):
        assert "still true" in _verdict_label("held")

    def test_wrong(self):
        assert "would change" in _verdict_label("wrong")

    def test_evolved(self):
        assert "new shape" in _verdict_label("evolved")

    def test_unknown(self):
        assert _verdict_label("other") == "other"


class TestRenderDecision:
    def test_basic(self):
        d = Decision.create("Use Python", "Best tool")
        out = render_decision(d)
        assert "Use Python" in out
        assert d.id in out

    def test_verbose(self):
        d = Decision.create("Use Python", "Best tool")
        out = render_decision(d, verbose=True)
        assert "Best tool" in out
        assert "Reasoning" in out

    def test_with_tags(self):
        d = Decision.create("T", "R", tags=["lang", "tool"])
        out = render_decision(d)
        assert "lang" in out
        assert "tool" in out

    def test_with_verdict(self):
        d = Decision.create("T", "R")
        d.verdict = "held"
        out = render_decision(d)
        assert "held" in out

    def test_with_reflections(self):
        d = Decision.create("T", "R")
        d.record_revisit("Still valid", "held")
        out = render_decision(d, verbose=True)
        assert "Still valid" in out


class TestRenderDueSummary:
    def test_empty(self):
        out = render_due_summary([])
        assert "rest quietly" in out

    def test_with_due(self):
        d = Decision.create("Check this", "R")
        d.revisit_on = (date.today() - timedelta(days=3)).isoformat()
        out = render_due_summary([d])
        assert "1 decision" in out
        assert "3d overdue" in out

    def test_due_today(self):
        d = Decision.create("Check this", "R")
        d.revisit_on = date.today().isoformat()
        out = render_due_summary([d])
        assert "due today" in out


class TestRenderStats:
    def test_basic(self):
        stats = {"total": 5, "due": 2, "revisited": 3, "verdicts": {"held": 2}, "oldest_days": 90}
        out = render_stats(stats)
        assert "5" in out
        assert "2" in out
        assert "held" in out
        assert "90" in out


class TestRenderRevisitPrompt:
    def test_basic(self):
        d = Decision.create("Use Redis", "Fast caching")
        out = render_revisit_prompt(d)
        assert "Use Redis" in out
        assert "Fast caching" in out
        assert "[h]eld" in out
        assert "[e]volved" in out
        assert "[w]rong" in out

    def test_with_prior_reflections(self):
        d = Decision.create("T", "R")
        d.record_revisit("First look", "held")
        out = render_revisit_prompt(d)
        assert "First look" in out
        assert "Previous reflections" in out

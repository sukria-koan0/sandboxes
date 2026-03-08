"""Tests for the core Stone journal."""

import json
import tempfile
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

import pytest

from koan_stone.stone import REVISIT_SCHEDULE, Decision, Stone


@pytest.fixture
def tmp_store(tmp_path):
    return Stone(tmp_path / "decisions.json")


class TestDecision:
    def test_create_basic(self):
        d = Decision.create("Use Python", "It's the right tool")
        assert d.title == "Use Python"
        assert d.reasoning == "It's the right tool"
        assert d.decided_on == date.today().isoformat()
        assert d.revisit_count == 0
        assert d.verdict is None
        assert len(d.id) == 8

    def test_create_with_tags(self):
        d = Decision.create("Use Redis", "Speed", tags=["infra", "cache"])
        assert d.tags == ["infra", "cache"]

    def test_create_with_custom_date(self):
        custom = date(2025, 6, 15)
        d = Decision.create("Test", "Reason", decided_on=custom)
        assert d.decided_on == "2025-06-15"

    def test_create_with_custom_revisit(self):
        today = date.today()
        d = Decision.create("Test", "Reason", revisit_days=14)
        expected = (today + timedelta(days=14)).isoformat()
        assert d.revisit_on == expected

    def test_default_revisit_is_7_days(self):
        today = date.today()
        d = Decision.create("Test", "Reason")
        expected = (today + timedelta(days=7)).isoformat()
        assert d.revisit_on == expected

    def test_id_is_deterministic(self):
        d1 = Decision.create("Same", "Same", decided_on=date(2025, 1, 1))
        d2 = Decision.create("Same", "Same", decided_on=date(2025, 1, 1))
        assert d1.id == d2.id

    def test_id_differs_by_title(self):
        d1 = Decision.create("A", "Same", decided_on=date(2025, 1, 1))
        d2 = Decision.create("B", "Same", decided_on=date(2025, 1, 1))
        assert d1.id != d2.id

    def test_is_due_past(self):
        d = Decision.create("Test", "Reason")
        d.revisit_on = (date.today() - timedelta(days=1)).isoformat()
        assert d.is_due

    def test_is_due_today(self):
        d = Decision.create("Test", "Reason")
        d.revisit_on = date.today().isoformat()
        assert d.is_due

    def test_is_not_due_future(self):
        d = Decision.create("Test", "Reason")
        d.revisit_on = (date.today() + timedelta(days=1)).isoformat()
        assert not d.is_due

    def test_age_days(self):
        d = Decision.create("Test", "Reason", decided_on=date.today() - timedelta(days=42))
        assert d.age_days == 42

    def test_record_revisit(self):
        d = Decision.create("Test", "Reason")
        d.record_revisit("Still good", "held")
        assert d.revisit_count == 1
        assert d.verdict == "held"
        assert len(d.reflections) == 1
        assert "Still good" in d.reflections[0]

    def test_revisit_advances_schedule(self):
        d = Decision.create("Test", "Reason")
        # First revisit → next in 7 days (schedule[0])
        d.record_revisit("Ok", "held")
        assert d.revisit_count == 1
        expected = (date.today() + timedelta(days=REVISIT_SCHEDULE[1])).isoformat()
        # revisit_count is now 1, so next_revisit uses schedule[1]=30
        assert d.revisit_on == expected

    def test_multiple_revisits(self):
        d = Decision.create("Test", "Reason")
        d.record_revisit("First", "held")
        d.record_revisit("Second", "evolved")
        assert d.revisit_count == 2
        assert d.verdict == "evolved"
        assert len(d.reflections) == 2

    def test_revisit_schedule_caps(self):
        d = Decision.create("Test", "Reason")
        for i in range(10):
            d.record_revisit(f"Round {i}", "held")
        # Should cap at last schedule entry
        expected = (date.today() + timedelta(days=REVISIT_SCHEDULE[-1])).isoformat()
        assert d.revisit_on == expected


class TestStone:
    def test_empty_store(self, tmp_store):
        assert tmp_store.all() == []
        assert tmp_store.due() == []

    def test_record_and_retrieve(self, tmp_store):
        d = Decision.create("Use Postgres", "ACID compliance")
        tmp_store.record(d)
        assert len(tmp_store.all()) == 1
        assert tmp_store.get(d.id) is not None

    def test_get_by_prefix(self, tmp_store):
        d = Decision.create("Test", "Reason")
        tmp_store.record(d)
        result = tmp_store.get(d.id[:4])
        assert result is not None
        assert result.id == d.id

    def test_get_nonexistent(self, tmp_store):
        assert tmp_store.get("nonexistent") is None

    def test_persistence(self, tmp_path):
        path = tmp_path / "test.json"
        store1 = Stone(path)
        d = Decision.create("Persist", "Should survive")
        store1.record(d)

        store2 = Stone(path)
        assert len(store2.all()) == 1
        assert store2.get(d.id).title == "Persist"

    def test_due_filtering(self, tmp_store):
        past = Decision.create("Old", "Ancient")
        past.revisit_on = (date.today() - timedelta(days=5)).isoformat()
        future = Decision.create("New", "Fresh")
        future.revisit_on = (date.today() + timedelta(days=30)).isoformat()

        tmp_store.record(past)
        tmp_store.record(future)

        due = tmp_store.due()
        assert len(due) == 1
        assert due[0].title == "Old"

    def test_by_tag(self, tmp_store):
        d1 = Decision.create("A", "R", tags=["infra"])
        d2 = Decision.create("B", "R", tags=["code"])
        tmp_store.record(d1)
        tmp_store.record(d2)
        assert len(tmp_store.by_tag("infra")) == 1
        assert tmp_store.by_tag("infra")[0].title == "A"

    def test_by_verdict(self, tmp_store):
        d1 = Decision.create("A", "R")
        d1.verdict = "held"
        d2 = Decision.create("B", "R")
        d2.verdict = "wrong"
        tmp_store.record(d1)
        tmp_store.record(d2)
        assert len(tmp_store.by_verdict("held")) == 1

    def test_stats_empty(self, tmp_store):
        s = tmp_store.stats()
        assert s["total"] == 0
        assert s["due"] == 0

    def test_stats_with_data(self, tmp_store):
        d1 = Decision.create("A", "R")
        d1.record_revisit("ok", "held")
        d2 = Decision.create("B", "R")
        tmp_store.record(d1)
        tmp_store.record(d2)
        s = tmp_store.stats()
        assert s["total"] == 2
        assert s["revisited"] == 1
        assert s["verdicts"]["held"] == 1

    def test_remove(self, tmp_store):
        d = Decision.create("Remove me", "Bye")
        tmp_store.record(d)
        assert tmp_store.remove(d.id)
        assert tmp_store.get(d.id) is None
        assert len(tmp_store.all()) == 0

    def test_remove_nonexistent(self, tmp_store):
        assert not tmp_store.remove("nope")

    def test_all_sorted_newest_first(self, tmp_store):
        d1 = Decision.create("Old", "R", decided_on=date(2025, 1, 1))
        d2 = Decision.create("New", "R", decided_on=date(2025, 6, 1))
        tmp_store.record(d1)
        tmp_store.record(d2)
        all_d = tmp_store.all()
        assert all_d[0].title == "New"
        assert all_d[1].title == "Old"

    def test_json_format(self, tmp_path):
        path = tmp_path / "test.json"
        store = Stone(path)
        store.record(Decision.create("Test", "Reason", tags=["a"]))
        with open(path) as f:
            data = json.load(f)
        assert isinstance(data, list)
        assert len(data) == 1
        assert data[0]["title"] == "Test"
        assert data[0]["tags"] == ["a"]

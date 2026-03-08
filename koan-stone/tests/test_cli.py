"""Tests for the CLI interface."""

import json
from datetime import date, timedelta
from pathlib import Path

import pytest

from koan_stone.cli import main
from koan_stone.stone import Decision, Stone


@pytest.fixture
def store_path(tmp_path):
    return tmp_path / "decisions.json"


def run(store_path: Path, *args: str) -> int:
    return main(["--store", str(store_path), *args])


def seed(store_path: Path, title="Test", reasoning="Because", **kwargs) -> Decision:
    store = Stone(store_path)
    d = Decision.create(title, reasoning, **kwargs)
    store.record(d)
    return d


class TestRecord:
    def test_record_basic(self, store_path, capsys):
        code = run(store_path, "record", "Use Python", "Best for this")
        assert code == 0
        out = capsys.readouterr().out
        assert "Recorded" in out
        assert "Use Python" in out

    def test_record_with_tags(self, store_path, capsys):
        code = run(store_path, "record", "Redis", "Speed", "--tag", "infra", "--tag", "cache")
        assert code == 0
        store = Stone(store_path)
        d = store.all()[0]
        assert d.tags == ["infra", "cache"]

    def test_record_with_revisit(self, store_path, capsys):
        code = run(store_path, "record", "T", "R", "--revisit", "30")
        assert code == 0
        store = Stone(store_path)
        d = store.all()[0]
        expected = (date.today() + timedelta(days=30)).isoformat()
        assert d.revisit_on == expected


class TestList:
    def test_list_empty(self, store_path, capsys):
        code = run(store_path, "list")
        assert code == 0
        assert "No decisions" in capsys.readouterr().out

    def test_list_with_data(self, store_path, capsys):
        seed(store_path, "Alpha")
        seed(store_path, "Beta")
        code = run(store_path, "list")
        assert code == 0
        out = capsys.readouterr().out
        assert "Alpha" in out
        assert "Beta" in out

    def test_list_by_tag(self, store_path, capsys):
        seed(store_path, "A", tags=["x"])
        seed(store_path, "B", tags=["y"])
        code = run(store_path, "list", "--tag", "x")
        assert code == 0
        out = capsys.readouterr().out
        assert "A" in out
        assert "B" not in out

    def test_list_verbose(self, store_path, capsys):
        seed(store_path, "T", "Detailed reason")
        code = run(store_path, "list", "-v")
        assert code == 0
        assert "Detailed reason" in capsys.readouterr().out


class TestShow:
    def test_show_existing(self, store_path, capsys):
        d = seed(store_path, "ShowMe", "The reason")
        code = run(store_path, "show", d.id)
        assert code == 0
        out = capsys.readouterr().out
        assert "ShowMe" in out
        assert "The reason" in out

    def test_show_by_prefix(self, store_path, capsys):
        d = seed(store_path, "ShowMe")
        code = run(store_path, "show", d.id[:4])
        assert code == 0
        assert "ShowMe" in capsys.readouterr().out

    def test_show_nonexistent(self, store_path, capsys):
        code = run(store_path, "show", "nope")
        assert code == 1
        assert "not found" in capsys.readouterr().err


class TestDue:
    def test_due_none(self, store_path, capsys):
        code = run(store_path, "due")
        assert code == 0
        assert "rest quietly" in capsys.readouterr().out

    def test_due_with_overdue(self, store_path, capsys):
        d = seed(store_path, "Check this")
        # Manually make it overdue
        store = Stone(store_path)
        dec = store.get(d.id)
        dec.revisit_on = (date.today() - timedelta(days=2)).isoformat()
        store._save()

        code = run(store_path, "due")
        assert code == 0
        assert "Check this" in capsys.readouterr().out


class TestRevisit:
    def test_revisit_no_due(self, store_path, capsys):
        code = run(store_path, "revisit")
        assert code == 0
        assert "No decisions due" in capsys.readouterr().out

    def test_revisit_prompt(self, store_path, capsys):
        d = seed(store_path, "Revisit me", "Original reason")
        store = Stone(store_path)
        dec = store.get(d.id)
        dec.revisit_on = date.today().isoformat()
        store._save()

        code = run(store_path, "revisit")
        assert code == 0
        out = capsys.readouterr().out
        assert "Revisit me" in out
        assert "[h]eld" in out

    def test_revisit_with_verdict(self, store_path, capsys):
        d = seed(store_path, "Revisit me")
        store = Stone(store_path)
        dec = store.get(d.id)
        dec.revisit_on = date.today().isoformat()
        store._save()

        code = run(store_path, "revisit", d.id, "--verdict", "held", "--reflection", "Still good")
        assert code == 0
        out = capsys.readouterr().out
        assert "held" in out

        store2 = Stone(store_path)
        dec2 = store2.get(d.id)
        assert dec2.revisit_count == 1
        assert dec2.verdict == "held"


class TestStats:
    def test_stats_empty(self, store_path, capsys):
        code = run(store_path, "stats")
        assert code == 0
        assert "No decisions" in capsys.readouterr().out

    def test_stats_with_data(self, store_path, capsys):
        seed(store_path, "A")
        seed(store_path, "B")
        code = run(store_path, "stats")
        assert code == 0
        out = capsys.readouterr().out
        assert "2" in out


class TestRemove:
    def test_remove_existing(self, store_path, capsys):
        d = seed(store_path, "Gone")
        code = run(store_path, "remove", d.id)
        assert code == 0
        assert "Removed" in capsys.readouterr().out
        assert Stone(store_path).get(d.id) is None

    def test_remove_nonexistent(self, store_path, capsys):
        code = run(store_path, "remove", "nope")
        assert code == 1


class TestDefault:
    def test_default_empty(self, store_path, capsys):
        code = run(store_path)
        assert code == 0
        assert "empty" in capsys.readouterr().out

    def test_default_no_due(self, store_path, capsys):
        seed(store_path, "A")
        code = run(store_path)
        assert code == 0
        assert "rest quietly" in capsys.readouterr().out

    def test_default_with_due(self, store_path, capsys):
        d = seed(store_path, "Due now")
        store = Stone(store_path)
        dec = store.get(d.id)
        dec.revisit_on = date.today().isoformat()
        store._save()

        code = run(store_path)
        assert code == 0
        assert "Due now" in capsys.readouterr().out

"""Tests for koan_thread.cli."""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from koan_thread.cli import build_brief, main


class TestBuildBrief:
    def test_with_garden(self, tmp_path: Path):
        g = tmp_path / "garden.json"
        g.write_text(json.dumps({"koans": ["test koan"]}))
        brief = build_brief(garden_path=g)
        assert brief.koan == "test koan"

    def test_without_garden(self, tmp_path: Path):
        brief = build_brief(garden_path=tmp_path / "nope.json")
        assert brief.koan is None

    def test_with_stone(self, tmp_path: Path):
        s = tmp_path / "decisions.json"
        today = date.today()
        s.write_text(
            json.dumps(
                {
                    "decisions": [
                        {
                            "id": "abc12345",
                            "title": "test",
                            "reasoning": "r",
                            "decided_on": (today - timedelta(days=10)).isoformat(),
                            "revisit_on": (today - timedelta(days=1)).isoformat(),
                            "revisit_count": 0,
                            "verdict": None,
                            "tags": [],
                        }
                    ]
                }
            )
        )
        brief = build_brief(stone_path=s)
        assert brief.total_decisions == 1
        assert len(brief.due_decisions) == 1

    def test_with_repo(self):
        brief = build_brief(
            repo_path=Path("/Users/alexissukrieh/Devel/sandboxes")
        )
        assert brief.pulse is not None
        assert brief.pulse.available is True

    def test_observation_always_set(self, tmp_path: Path):
        brief = build_brief(
            garden_path=tmp_path / "a",
            stone_path=tmp_path / "b",
            repo_path=tmp_path,
        )
        assert brief.observation != ""


class TestMain:
    def test_runs_without_error(self, capsys, tmp_path: Path):
        """Main should exit 0 and print output."""
        g = tmp_path / "garden.json"
        g.write_text(json.dumps({"koans": ["silence speaks"]}))
        try:
            main(
                [
                    "--garden",
                    str(g),
                    "--stone",
                    str(tmp_path / "nope.json"),
                    "--repo",
                    str(tmp_path),
                ]
            )
        except SystemExit as e:
            assert e.code == 0
        out = capsys.readouterr().out
        assert "Morning Brief" in out

    def test_quiet_mode(self, capsys, tmp_path: Path):
        g = tmp_path / "garden.json"
        g.write_text(json.dumps({"koans": ["test"]}))
        try:
            main(
                [
                    "--garden",
                    str(g),
                    "--stone",
                    str(tmp_path / "nope.json"),
                    "--repo",
                    str(tmp_path),
                    "--quiet",
                ]
            )
        except SystemExit as e:
            assert e.code == 0
        out = capsys.readouterr().out
        assert "Morning Brief" not in out
        assert len(out.strip()) > 0

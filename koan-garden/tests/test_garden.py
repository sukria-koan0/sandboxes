"""Tests for the koan garden."""

import json
from pathlib import Path

import pytest

from koan_garden.garden import Garden
from koan_garden.seeds import SEEDS


@pytest.fixture
def tmp_garden(tmp_path):
    """Create a garden with a temporary storage path."""
    path = tmp_path / "garden.json"
    return Garden(path=path)


class TestGardenInit:
    def test_new_garden_is_seeded(self, tmp_garden):
        assert len(tmp_garden) == len(SEEDS)

    def test_new_garden_creates_file(self, tmp_path):
        path = tmp_path / "garden.json"
        Garden(path=path)
        assert path.exists()

    def test_new_garden_file_is_valid_json(self, tmp_path):
        path = tmp_path / "garden.json"
        Garden(path=path)
        data = json.loads(path.read_text())
        assert "koans" in data
        assert isinstance(data["koans"], list)

    def test_existing_garden_is_loaded(self, tmp_path):
        path = tmp_path / "garden.json"
        path.write_text(json.dumps({"koans": ["one", "two"]}))
        garden = Garden(path=path)
        assert len(garden) == 2


class TestRandom:
    def test_random_returns_a_koan(self, tmp_garden):
        koan = tmp_garden.random()
        assert koan in tmp_garden.koans

    def test_random_returns_string(self, tmp_garden):
        assert isinstance(tmp_garden.random(), str)


class TestToday:
    def test_today_returns_same_value_twice(self, tmp_garden):
        assert tmp_garden.today() == tmp_garden.today()

    def test_today_returns_a_koan_from_the_garden(self, tmp_garden):
        assert tmp_garden.today() in tmp_garden.koans


class TestAdd:
    def test_add_new_koan(self, tmp_garden):
        original_len = len(tmp_garden)
        result = tmp_garden.add("New koan here.")
        assert result is True
        assert len(tmp_garden) == original_len + 1

    def test_add_duplicate_returns_false(self, tmp_garden):
        first = tmp_garden.koans[0]
        result = tmp_garden.add(first)
        assert result is False

    def test_add_persists_to_disk(self, tmp_path):
        path = tmp_path / "garden.json"
        garden = Garden(path=path)
        garden.add("Persistent koan.")
        reloaded = Garden(path=path)
        assert "Persistent koan." in reloaded.koans


class TestRemove:
    def test_remove_by_index(self, tmp_garden):
        first = tmp_garden.koans[0]
        removed = tmp_garden.remove(0)
        assert removed == first
        assert first not in tmp_garden.koans

    def test_remove_decreases_count(self, tmp_garden):
        original_len = len(tmp_garden)
        tmp_garden.remove(0)
        assert len(tmp_garden) == original_len - 1

    def test_remove_invalid_index_raises(self, tmp_garden):
        with pytest.raises(IndexError):
            tmp_garden.remove(9999)


class TestKoans:
    def test_koans_returns_copy(self, tmp_garden):
        koans = tmp_garden.koans
        koans.append("sneaky")
        assert "sneaky" not in tmp_garden.koans

"""Тесты JSON, миграции и атомарной загрузки"""

import json
from dataclasses import asdict
from pathlib import Path

import pytest

from routes import Catalog, Route
from routes.errors import DamagedFileError, UnsupportedVersionError

BUS = Route("B1", "Северный вокзал", "bus", 2020, 12.5, 15)
TRAM = Route("T1", "Парк", "tram", 1995, 8, 10)


def test_json_round_trip(tmp_path: Path) -> None:
    catalog = Catalog()
    catalog.add(TRAM)
    catalog.add(BUS)
    path = tmp_path / "routes.json"
    catalog.save(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data == {"format_version": 2, "items": [asdict(BUS), asdict(TRAM)]}
    loaded = Catalog()
    loaded.load(path)
    assert list(loaded) == [BUS, TRAM]
    assert loaded.find_by_category("tram") == (TRAM,)
    assert loaded.get(BUS.id) == BUS
    another = tmp_path / "another.json"
    loaded.save(another)
    assert another.read_bytes() == path.read_bytes()


@pytest.mark.parametrize(
    "content",
    ["{bad", "[]", '{"items": []}', '{"format_version": 2, "items": {}}'],
)
def test_damaged_json(tmp_path: Path, content: str) -> None:
    path = tmp_path / "broken.json"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(DamagedFileError):
        Catalog().load(path)


def test_unknown_version(tmp_path: Path) -> None:
    path = tmp_path / "future.json"
    path.write_text('{"format_version": 99, "items": []}', encoding="utf-8")
    with pytest.raises(UnsupportedVersionError):
        Catalog().load(path)


@pytest.mark.parametrize("bad_item", [{**asdict(TRAM), "stop_count": 0}, asdict(TRAM)])
def test_partial_document_does_not_change_catalog(
    tmp_path: Path, bad_item: dict[str, object]
) -> None:
    catalog = Catalog()
    catalog.add(BUS)
    view = catalog.view()
    version = catalog.version
    path = tmp_path / "broken.json"
    data = {"format_version": 2, "items": [asdict(TRAM), bad_item]}
    path.write_text(json.dumps(data), encoding="utf-8")
    before = path.read_bytes()
    with pytest.raises(DamagedFileError):
        catalog.load(path)
    assert list(catalog) == [BUS] and catalog.version == version
    assert view == {BUS.id: BUS}
    assert catalog.get(BUS.id) is BUS
    assert catalog.find_by_category("bus") == (BUS,)
    assert catalog.find_by_category("tram") == ()
    assert path.read_bytes() == before


def test_version_one_migration(tmp_path: Path) -> None:
    row = asdict(BUS)
    row["stops"] = row.pop("stop_count")
    path = tmp_path / "v1.json"
    path.write_text(json.dumps({"format_version": 1, "items": [row]}), encoding="utf-8")
    catalog = Catalog()
    catalog.load(path)
    assert catalog.get(BUS.id) == BUS
    catalog.save(path)
    assert json.loads(path.read_text(encoding="utf-8")) == {
        "format_version": 2,
        "items": [asdict(BUS)],
    }

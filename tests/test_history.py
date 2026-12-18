"""Тесты отмены, истории версий и транзакций"""

from dataclasses import replace
from pathlib import Path

import pytest

from routes import Catalog, Route
from routes.errors import CatalogError, DuplicateIdError

BUS = Route("B1", "Вокзал", "bus", 2020, 12.5, 15)
TRAM = Route("T1", "Парк", "tram", 1995, 8, 10)


def test_undo_and_versions() -> None:
    catalog = Catalog()
    catalog.add(BUS)
    catalog.add(TRAM)
    catalog.remove(BUS.id)
    catalog.undo()
    assert catalog.find_by_category("bus") == (BUS,)
    assert catalog.items_at(0) == ()
    assert catalog.items_at(1) == (BUS,)
    assert catalog.items_at(2) == (BUS, TRAM)
    assert catalog.items_at(3) == (TRAM,)
    assert catalog.version == 4
    assert catalog.items_at(4) == (BUS, TRAM)
    catalog.undo()
    assert TRAM.id not in catalog
    catalog.undo()
    assert not catalog
    with pytest.raises(CatalogError, match="nothing to undo"):
        catalog.undo()
    with pytest.raises(CatalogError, match="unknown catalog version"):
        catalog.items_at(100)


def test_transaction_commit_and_rollback() -> None:
    catalog = Catalog()
    catalog.add(BUS)
    with pytest.raises(DuplicateIdError), catalog.transaction():
        catalog.remove(BUS.id)
        catalog.add(TRAM)
        catalog.add(TRAM)
    assert list(catalog) == [BUS]
    assert catalog.version == 1
    assert catalog.find_by_category("tram") == ()
    with catalog.transaction():
        catalog.remove(BUS.id)
        catalog.add(TRAM)
    assert catalog.version == 2
    assert list(catalog) == [TRAM]
    catalog.undo()
    assert catalog.find_by_category("bus") == (BUS,)
    assert catalog.find_by_category("tram") == ()


def test_load_replaces_indexes_and_is_undoable(tmp_path: Path) -> None:
    catalog = Catalog()
    catalog.add(BUS)
    catalog.add(TRAM)
    new = Catalog()
    changed = replace(BUS, category="electric bus")
    new.add(changed)
    path = tmp_path / "new.json"
    new.save(path)
    view = catalog.view()
    catalog.load(path)
    assert catalog.find_by_category("bus") == ()
    assert catalog.find_by_category("electric bus") == (changed,)
    assert TRAM.id not in view
    catalog.undo()
    assert catalog.find_by_category("bus") == (BUS,)
    assert catalog.find_by_category("tram") == (TRAM,)
    assert view == {BUS.id: BUS, TRAM.id: TRAM}

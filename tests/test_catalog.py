"""Тесты модели, операций и поиска"""

from dataclasses import FrozenInstanceError, replace

import pytest

from routes import Catalog, Route
from routes.errors import DuplicateIdError, InvalidRouteError, ItemNotFoundError

BUS = Route("B2", "Северный вокзал", "bus", 2020, 12.5, 15)
TRAM = Route("T1", "Центральный вокзал", "tram", 1995, 8, 10)
OTHER = Route("B1", "Парк", "bus", 2022, 5, 6)


def test_valid_route() -> None:
    assert BUS.id == "B2"
    assert BUS.distance_km == 12.5
    with pytest.raises(FrozenInstanceError):
        BUS.id = "another"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("id", ""),
        ("name", "  "),
        ("category", None),
        ("year", 0),
        ("year", True),
        ("distance_km", -1),
        ("distance_km", float("nan")),
        ("distance_km", float("inf")),
        ("distance_km", "12"),
        ("stop_count", 1),
        ("stop_count", 2.5),
    ],
)
def test_invalid_route(field: str, value: object) -> None:
    with pytest.raises(InvalidRouteError):
        replace(BUS, **{field: value})


def test_catalog_operations_and_errors() -> None:
    catalog = Catalog()
    assert catalog.add(BUS) is None
    assert catalog.get(BUS.id) is BUS
    assert len(catalog) == 1 and BUS.id in catalog
    with pytest.raises(DuplicateIdError):
        catalog.add(replace(BUS, name="Другой"))
    with pytest.raises(InvalidRouteError):
        catalog.add("invalid")
    assert catalog.get(BUS.id) is BUS
    assert catalog.remove(BUS.id) is BUS
    assert len(catalog) == 0 and BUS.id not in catalog
    with pytest.raises(ItemNotFoundError):
        catalog.get(BUS.id)
    with pytest.raises(ItemNotFoundError):
        catalog.remove(BUS.id)


def test_search_iteration_and_indexes() -> None:
    catalog = Catalog()
    for item in (TRAM, BUS, OTHER):
        catalog.add(item)
    assert list(catalog) == list(catalog) == [OTHER, BUS, TRAM]
    assert catalog.find_by_name("ВОКЗАЛ") == (BUS, TRAM)
    assert catalog.find_by_name("вокзал") == (BUS, TRAM)
    assert catalog.find_by_name("missing") == ()
    found = catalog.find_by_category("bus")
    assert found == (OTHER, BUS)
    assert catalog.find_by_category("unknown") == ()
    with pytest.raises(AttributeError):
        found.append(TRAM)
    catalog.remove(BUS.id)
    assert found == (OTHER, BUS)
    assert catalog.find_by_category("bus") == (OTHER,)
    catalog.remove(OTHER.id)
    assert catalog.find_by_category("bus") == ()
    catalog.add(BUS)
    assert catalog.find_by_category("bus") == (BUS,)


def test_read_only_view() -> None:
    catalog = Catalog()
    view = catalog.view()
    catalog.add(BUS)
    assert view[BUS.id] is BUS
    with pytest.raises(TypeError):
        view[TRAM.id] = TRAM
    catalog.remove(BUS.id)
    assert not view

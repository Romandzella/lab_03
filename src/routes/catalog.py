"""Каталог маршрутов и история операций"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from types import MappingProxyType

from routes.errors import (
    CatalogError,
    DuplicateIdError,
    InvalidRouteError,
    ItemNotFoundError,
)
from routes.models import Route
from routes.storage import read_routes, write_routes

type Change = tuple[Route | None, Route | None]
type Operation = tuple[Change, ...]


class Catalog:
    """Каталог со словарными индексами и итерацией по возрастанию ID"""

    def __init__(self) -> None:
        self._items: dict[str, Route] = {}
        self._categories: dict[str, set[str]] = {}
        self._history: list[Operation] = []
        self._undo: list[Operation] = []
        self._pending: list[Change] | None = None

    def add(self, item: Route) -> None:
        if not isinstance(item, Route):
            raise InvalidRouteError("expected a Route")
        if item.id in self._items:
            raise DuplicateIdError(f"duplicate ID: {item.id}")
        self._record(((None, item),))

    def get(self, item_id: str) -> Route:
        try:
            return self._items[item_id]
        except KeyError:
            raise ItemNotFoundError(f"unknown ID: {item_id}") from None

    def remove(self, item_id: str) -> Route:
        item = self.get(item_id)
        self._record(((item, None),))
        return item

    def find_by_category(self, category: str) -> tuple[Route, ...]:
        ids = sorted(self._categories.get(category, ()))
        return tuple(self._items[item_id] for item_id in ids)

    def find_by_name(self, query: str) -> tuple[Route, ...]:
        query = query.casefold()
        found = [item for item in self._items.values() if query in item.name.casefold()]
        return tuple(sorted(found, key=lambda item: item.id))

    def __len__(self) -> int:
        return len(self._items)

    def __iter__(self) -> Iterator[Route]:
        return iter(tuple(self._items[item_id] for item_id in sorted(self._items)))

    def __contains__(self, item_id: str) -> bool:
        return item_id in self._items

    def save(self, path: str | Path) -> None:
        write_routes(path, self)

    def load(self, path: str | Path) -> None:
        """Заменяет содержимое только после успешной проверки всего файла"""
        items = read_routes(path)
        changes: list[Change] = []
        for item_id, old in self._items.items():
            new = items.get(item_id)
            if old != new:
                changes.append((old, new))
        for item_id, new in items.items():
            if item_id not in self._items:
                changes.append((None, new))
        self._record(tuple(changes))

    def _apply(self, changes: Operation) -> None:
        """Применяет изменения к обоим индексам"""
        for old, new in changes:
            if old is not None:
                del self._items[old.id]
                ids = self._categories[old.category]
                ids.remove(old.id)
                if not ids:
                    del self._categories[old.category]
            if new is not None:
                self._items[new.id] = new
                self._categories.setdefault(new.category, set()).add(new.id)

    def _record(self, changes: Operation) -> None:
        """Применяет операцию и записывает только изменившиеся маршруты"""
        if not changes:
            return
        self._apply(changes)
        if self._pending is not None:
            self._pending.extend(changes)
        else:
            self._history.append(changes)
            self._undo.append(changes)

    @staticmethod
    def _inverse(changes: Operation) -> Operation:
        return tuple((new, old) for old, new in reversed(changes))

    def undo(self) -> None:
        """Отменяет последнюю ещё не отменённую операцию"""
        if self._pending is not None:
            raise CatalogError("undo is unavailable inside a transaction")
        if not self._undo:
            raise CatalogError("nothing to undo")
        changes = self._inverse(self._undo.pop())
        self._apply(changes)
        self._history.append(changes)

    def view(self) -> Mapping[str, Route]:
        """Возвращает живое представление словаря только для чтения"""
        return MappingProxyType(self._items)

    @contextmanager
    def transaction(self) -> Iterator[Catalog]:
        """Объединяет операции в одну и откатывает их при исключении"""
        if self._pending is not None:
            raise CatalogError("nested transactions are not supported")
        self._pending = []
        try:
            yield self
        except BaseException:
            self._apply(self._inverse(tuple(self._pending)))
            raise
        else:
            if self._pending:
                changes = tuple(self._pending)
                self._history.append(changes)
                self._undo.append(changes)
        finally:
            self._pending = None

    @property
    def version(self) -> int:
        """Номер последней зафиксированной версии"""
        return len(self._history)

    def items_at(self, version: int) -> tuple[Route, ...]:
        """Восстанавливает содержимое каталога на указанной версии"""
        if type(version) is not int or not 0 <= version <= self.version:
            raise CatalogError(f"unknown catalog version: {version}")
        items: dict[str, Route] = {}
        for operation in self._history[:version]:
            for old, new in operation:
                if old is not None:
                    del items[old.id]
                if new is not None:
                    items[new.id] = new
        return tuple(items[item_id] for item_id in sorted(items))

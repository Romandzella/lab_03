"""Чтение и запись каталога в JSON"""

import json
from collections.abc import Iterable
from dataclasses import asdict
from pathlib import Path

from routes.errors import (
    CatalogError,
    DamagedFileError,
    DuplicateIdError,
    InvalidRouteError,
    UnsupportedVersionError,
)
from routes.models import Route

FORMAT_VERSION = 2


def read_routes(path: str | Path) -> dict[str, Route]:
    """Проверяет документ целиком и возвращает новый словарь маршрутов"""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(data, dict) or type(data.get("format_version")) is not int:
            raise DamagedFileError("missing or invalid format_version")
        version = data["format_version"]
        if version not in (1, FORMAT_VERSION):
            raise UnsupportedVersionError(f"unsupported format version: {version}")
        if not isinstance(data.get("items"), list):
            raise DamagedFileError("items must be a list")

        items: dict[str, Route] = {}
        for number, row in enumerate(data["items"], 1):
            try:
                if not isinstance(row, dict):
                    raise ValueError("item must be an object")
                if version == 1:
                    if "stop_count" in row:
                        raise ValueError(
                            "version 1 requires stops instead of stop_count"
                        )
                    row["stop_count"] = row.pop("stops")
                item = Route(**row)
                if item.id in items:
                    raise DuplicateIdError(f"duplicate ID: {item.id}")
            except (
                TypeError,
                ValueError,
                KeyError,
                InvalidRouteError,
                DuplicateIdError,
            ) as exc:
                raise DamagedFileError(f"item {number}: {exc}") from exc
            items[item.id] = item
        return items
    except (OSError, ValueError) as exc:
        raise DamagedFileError(f"{path}: {exc}") from exc


def write_routes(path: str | Path, items: Iterable[Route]) -> None:
    """Сохраняет все поля маршрутов в текущей версии формата"""
    data = {"format_version": FORMAT_VERSION, "items": [asdict(item) for item in items]}
    try:
        content = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        Path(path).write_text(content, encoding="utf-8")
    except (OSError, ValueError) as exc:
        raise CatalogError(f"cannot save {path}: {exc}") from exc

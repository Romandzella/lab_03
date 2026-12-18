"""Исключения каталога"""


class CatalogError(Exception):
    """Базовая ошибка каталога"""


class InvalidRouteError(CatalogError):
    """Неверные данные маршрута"""


class DuplicateIdError(CatalogError):
    """Маршрут с таким ID уже есть"""


class ItemNotFoundError(CatalogError):
    """Маршрут не найден"""


class UnsupportedVersionError(CatalogError):
    """Версия формата не поддерживается"""


class DamagedFileError(CatalogError):
    """Не удалось прочитать каталог из файла"""

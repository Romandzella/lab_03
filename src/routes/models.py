"""Предметная модель транспортного маршрута"""

from dataclasses import dataclass
from math import isfinite

from routes.errors import InvalidRouteError


@dataclass(frozen=True)
class Route:
    """Маршрут с проверкой полей при создании"""

    id: str
    name: str
    category: str
    year: int
    distance_km: float
    stop_count: int

    def __post_init__(self) -> None:
        for field in ("id", "name", "category"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise InvalidRouteError(f"{field} must be a nonempty string")
        if type(self.year) is not int or not 1 <= self.year <= 9999:
            raise InvalidRouteError("year must be an integer from 1 to 9999")
        if (
            type(self.distance_km) not in (int, float)
            or self.distance_km <= 0
            or (isinstance(self.distance_km, float) and not isfinite(self.distance_km))
        ):
            raise InvalidRouteError("distance_km must be a positive finite number")
        if type(self.stop_count) is not int or self.stop_count < 2:
            raise InvalidRouteError("stop_count must be an integer of at least 2")

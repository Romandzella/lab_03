# Каталог транспортных маршрутов

Пакет `routes` хранит маршруты городского транспорта. У каждого маршрута есть ID, название, вид транспорта, год открытия, длина в километрах и число остановок

Маршруты можно добавлять, удалять, искать по категории или части названия, сохранять в JSON и загружать обратно

## Установка

Нужен Python 3.12 или новее и `uv`

```bash
uv sync
```

## Использование

Работа с каталогом через Python

```python
from routes import Catalog, Route

catalog = Catalog()
catalog.add(Route("B1", "Северный вокзал", "bus", 2020, 12.5, 15))
catalog.add(Route("T1", "Центральный парк", "tram", 1995, 8, 10))

print(catalog.get("B1"))
print(catalog.find_by_category("bus"))
print(catalog.find_by_name("ВОКЗАЛ"))
print(len(catalog), "T1" in catalog)

catalog.save("routes.json")
loaded = Catalog()
loaded.load("routes.json")
loaded.remove("T1")
```

- ID, название и категория — непустые строки
- Год — целое число от 1 до 9999
- Длина — положительное конечное число, число остановок — целое число от 2
- Категория сравнивается точно, название — по подстроке без учёта регистра
- Итерация и поиск возвращают маршруты в порядке возрастания строкового ID
- `load` полностью заменяет содержимое каталога после проверки документа

JSON второй версии выглядит так

```json
{
  "format_version": 2,
  "items": [
    {
      "id": "B1",
      "name": "Северный вокзал",
      "category": "bus",
      "year": 2020,
      "distance_km": 12.5,
      "stop_count": 15
    }
  ]
}
```

## Ошибки

Все предметные исключения находятся в `routes.errors` и наследуются от `CatalogError`

- `InvalidRouteError` — невалидные поля или передали не маршрут при добавлении
- `DuplicateIdError` — ID уже занят
- `ItemNotFoundError` — ID отсутствует при получении или удалении
- `UnsupportedVersionError` — неизвестная версия формата
- `DamagedFileError` — файл недоступен, JSON повреждён или данные маршрута в нём неверны

При ошибке загрузки каталог, индексы и история остаются в прежнем состоянии. Исключения можно перехватить через `try/except CatalogError`

## Как устроен проект

```text
src/routes/
    __init__.py
    models.py
    catalog.py
    storage.py
    errors.py
tests/
    test_catalog.py
    test_storage.py
    test_history.py
```

В `models.py` находится неизменяемый dataclass `Route`. Проверки проходят в `__post_init__`, поэтому в каталог может попасть только корректный маршрут, а его ID и категория не меняются после добавления

В `catalog.py` маршруты хранятся в словаре по ID, а второй словарь связывает категорию с множеством ID. Методы поиска возвращают кортежи. Все изменения проходят через `_apply`, который обновляет оба индекса

`storage.py` читает JSON во временный словарь и проверяет каждую запись. Только после этого метод `load` применяет изменения к каталогу

## Дополнительные задания

- Индекс по категории обновляется при добавлении, удалении, загрузке и отмене
- `catalog.undo()` отменяет последнюю успешную операцию
- `catalog.view()` — живое представление словаря, которое можно читать через ID
- В формате версии 1 число остановок хранится в поле `stops`. При загрузке оно переименовывается в `stop_count`, при сохранении используется версия 2
- `with catalog.transaction()` объединяет операции в одну. Исключение откатывает все изменения в блоке. Вложенные транзакции и `undo` внутри блока запрещены
- `catalog.version` и `catalog.items_at(version)` позволяют посмотреть содержимое на любой зафиксированной версии. В истории хранятся пары старого и нового значения только изменённых маршрутов. Версия 0 соответствует пустому каталогу, отмена создаёт новую версию. История хранится в памяти

## Для защиты

### Установка и проверки

```bash
uv sync
uv run python -m pytest -v
uv run ruff check .
```

### Модель, каталог и поиск

```bash
uv run python - <<'PY'
from routes import Catalog, Route
from routes.errors import CatalogError

catalog = Catalog()
bus = Route('B2', 'Северный вокзал', 'bus', 2020, 12.5, 15)
catalog.add(bus)
catalog.add(Route('B1', 'Центральный вокзал', 'bus', 2022, 8, 10))
print(catalog.get('B2'))
print(len(catalog), 'B2' in catalog)
for _ in range(2):
    print([item.id for item in catalog])
print(catalog.find_by_name('ВОКЗАЛ'))
print(catalog.find_by_name('вокзал') == catalog.find_by_name('ВОКЗАЛ'))
print(type(catalog.find_by_category('bus')))
for operation in (
    lambda: Route('', 'Парк', 'bus', 2020, 5, 6),
    lambda: catalog.add(bus),
    lambda: catalog.remove('unknown'),
):
    try:
        operation()
    except CatalogError as error:
        print(type(error).__name__, error)
catalog.remove('B1')
print(catalog.find_by_category('bus'))
PY
```

В обоих проходах порядок ID будет `B1`, `B2`, результат поиска — `tuple`, после удаления в категории останется только `B2`. Сложность поиска ID можно проверить по телу метода `get` в `catalog.py`

### JSON и атомарность загрузки

```bash
uv run python - <<'PY'
import json
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
from routes import Catalog, Route
from routes.errors import CatalogError

with TemporaryDirectory() as directory:
    path = Path(directory) / 'routes.json'
    catalog = Catalog()
    bus = Route('B1', 'Вокзал', 'bus', 2020, 12.5, 15)
    catalog.add(bus)
    catalog.save(path)
    print(path.read_text(encoding='utf-8'))
    loaded = Catalog()
    loaded.load(path)
    print(list(loaded) == list(catalog))
    tram = asdict(Route('T1', 'Парк', 'tram', 1995, 8, 10))
    for data in (
        {'format_version': 99, 'items': []},
        {'format_version': 2, 'items': [tram, {**tram, 'stop_count': 0}]},
    ):
        path.write_text(json.dumps(data), encoding='utf-8')
        try:
            loaded.load(path)
        except CatalogError as error:
            print(type(error).__name__, error)
        print(list(loaded) == [bus], loaded.find_by_category('tram') == ())
PY
```

После обеих ошибок в каталоге остаётся исходный автобус, а в индексе трамваев ничего нет

### Дополнительные задания

```bash
uv run python -m pytest tests/test_catalog.py::test_read_only_view -v
uv run python -m pytest tests/test_storage.py::test_version_one_migration -v
uv run python -m pytest tests/test_history.py -v
```

Тесты показывают запрет записи через `view`, миграцию старого JSON, отмену операций, восстановление прошлых версий и откат транзакции

### Заметки по пунктам защиты

1. Добавим, например `interval_minutes: int = 10`, в dataclass `Route` в `models.py`. В `__post_init__` проверим, что оно целое и больше нуля. В `test_catalog.py` добавим проверку с нулевым интервалом. JSON автоматически получит поле через `asdict`, а значение по умолчанию позволит загрузить старые записи
2. `get` в `catalog.py` обращается к словарю по ключу, в среднем O(1). `find_by_name` проходит по всем n маршрутам и сортирует k совпадений по ID, поэтому при ограниченной длине строк сложность O(n + k log k)
3. В `tests/test_storage.py` есть `test_partial_document_does_not_change_catalog`. Добавим к параметрам ещё один неверный объект, например `{**asdict(TRAM), "distance_km": -4}`. Проверка уже убеждается, что после ошибки сохранились данные, версия и индексы каталога

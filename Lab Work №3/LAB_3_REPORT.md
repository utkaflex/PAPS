# Лабораторная работа №3. Принципы проектирования на уровне методов и классов
## Титульный блок
| Поле | Значение |
|---|---|
| **Учащийся** | Осока Варвара Максимовна |
| **Группа** | РИС-23-3 |
| **Вариант** | Свой. «Планирование доставки строительных материалов» |
| **Ссылка на работу №1** | [Ссылка](https://github.com/utkaflex/PAPS/tree/lab-1/Lab%20Work%20%E2%84%961) |
| **Ссылка на работу №2** | [Ссылка](https://github.com/utkaflex/PAPS/tree/lab-1/Lab%20Work%20%E2%84%962) |
| **Хранилище** | [Исходный код]() |
| **Выбранный вариант использования** | Свой. [FR-21] Назначение рейса диспетчером |

**Тема:** Использование принципов проектирования на уровне методов и классов.
**Цель:** Получить опыт проектирования и реализации модулей с использованием принципов KISS, YAGNI, DRY, SOLID и других.

---
## Краткое описание выбранного варианта использования
Выбран вариант использования «Назначение рейса диспетчером», поскольку он содержит наиболее сложную бизнес-логику системы. При назначении рейса выполняются расчёт временных интервалов, проверка доступности слота приёмки, склада и транспортного средства с учётом установленных ограничений. В реализации сценария участвуют компоненты «Планирование рейсов», «Управление ресурсами» и «Настройки планирования».

---
## Оглавление
1. [Диаграмма контейнеров](#1-диаграмма-контейнеров)
2. [Диаграмма компонентов](#2-диаграмма-компонентов)
3. [Диаграмма последовательностей](#3-диаграмма-последовательностей)
4. [Модель базы данных](#4-модель-базы-данных)
5. [Применение основных принципов разработки](#5-применение-основных-принципов-разработки)
---
## 1. Диаграмма контейнеров
На диаграмме контейнеров из лабораторной работы №2 выделен контейнер «Серверное API», в котором реализуется бизнес-логика выбранного варианта использования.

![Диаграмма контейнеров](./docs/c4/02-containers_3.png)

**Детализируемый контейнер:** Серверное API (Python 3.13, FastAPI).

---
## 2. Диаграмма компонентов
На диаграмме компонентов серверного API из лабораторной работы №2 выделены функциональные модули, участвующие в назначении рейса.

![Диаграмма компонентов](./docs/c4/03-components-api_3.png)

| № | Компонент | Роль | Функциональное требование | Файл с кодом |
|---|---|---|---|---|
| [1] | Планирование рейсов | Функциональный модуль | FR-17, FR-18, FR-19, FR-20, FR-21 | `src/scheduling/` |
| [2] | Управление ресурсами | Функциональный модуль | FR-02, FR-03, FR-04, FR-05 | `src/resources/` |
| [3] | Настройки планирования | Функциональный модуль | FR-06, FR-07, FR-08, FR-09 | `src/planning_settings/` |
---
## 3. Диаграмма последовательности
На диаграмме представлена последовательность взаимодействия компонентов системы при назначении рейса диспетчером (FR-21).
```mermaid
sequenceDiagram
    actor D as Диспетчер
    participant UI as Клиент (Swagger UI)
    participant API as Scheduling Router
    participant S as AssignmentService
    participant R as SqlSlotRepository
    participant RR as ResourceRepository
    participant PS as PlanningSettings
    participant V as Rules
    participant DB as База данных

    D->>UI: Выбирает слот, материал, склад и машину
    UI->>API: POST /slots/{slot_id}/assign

    API->>R: lock_assignments()
    R->>DB: Блокировка транзакций назначения
    DB-->>R: Блокировка установлена
    R-->>API: OK

    API->>PS: get_settings()
    PS-->>API: PlanningSettings

    API->>S: assign(slot_id, payload)
    S->>R: get_slot(slot_id)
    R->>DB: SELECT Slot
    DB-->>R: Данные слота
    R-->>S: Slot или None

    S->>V: object_working_hours_availability(slot, object)
    V-->>S: Availability
    S->>V: is_slot_blocked_by_object_break(slot, object)
    V-->>S: bool

    S->>RR: get_resources(material_id, warehouse_id, vehicle_id)
    RR->>DB: SELECT Material, Warehouse, Vehicle
    DB-->>RR: Данные ресурсов
    RR-->>S: material, warehouse, vehicle

    S->>R: planned_slots()
    R->>DB: SELECT slots WHERE status = planned
    DB-->>R: Назначенные рейсы
    R-->>S: list[Slot]

    loop Для каждого правила проверки
        S->>V: check(slot, material, warehouse, vehicle, existing, settings)
        V-->>S: Availability
    end

    alt Все проверки пройдены
        S->>S: Заполнение данных слота, status = planned
        S->>R: save(slot)
        R->>DB: UPDATE slots (flush)
        DB-->>R: OK
        R-->>S: OK
        S-->>API: Slot
        API->>DB: commit()
        DB-->>API: OK
        API-->>UI: HTTP 200, SlotRead
        UI-->>D: Рейс успешно назначен
    else Слот или ресурс недоступен
        S-->>API: AssignmentError
        API->>DB: rollback()
        DB-->>API: OK
        API-->>UI: HTTP 404 или 409, причина отказа
        UI-->>D: Сообщение об ошибке
    end
```
**Пояснения к сценарию:**
Диспетчер выбирает слот приёмки, материал, склад и транспортное средство, после чего клиент отправляет запрос на сервер. Сервер получает параметры планирования, данные слота, выбранных ресурсов и ранее назначенных рейсов. Сервис назначения рейсов проверяет доступность слота, склада и транспортного средства с учётом временных ограничений. При успешном прохождении проверок назначение сохраняется в базе данных, а клиент получает обновлённые данные слота. При нарушении ограничений транзакция отменяется, а клиенту возвращается причина отказа.

---

## 4. Модель базы данных

![ER диаграмма](./docs/er_diagram.png)

**Ограничения целостности:**
- Первичные ключи всех таблиц обязательны и уникальны.
- `vehicle_types.name` имеет ограничение уникальности.
- Для таблицы `slots` задано составное ограничение уникальности: `UNIQUE(date, construction_object_id, start_time)`.
- Внешние ключи обеспечивают ссылочную целостность данных.

**Пояснения:**
Центральной сущностью модели является слот приёмки (`slots`), в котором хранятся данные о назначенном рейсе. Каждый слот обязательно относится к одному строительному объекту, при этом материал, склад и транспортное средство могут отсутствовать до назначения рейса. Один строительный объект, склад, материал или транспортное средство может быть связан с несколькими слотами. Справочник типов транспортных средств используется для определения типа машины и требований к перевозке материала.

---
## 5. Применение основных принципов разработки

### 5.1 KISS — «делай проще»
**Где:** `src/scheduling/rules.py`, функция `overlaps()`.
```python
def overlaps(start1: datetime, end1: datetime, start2: datetime, end2: datetime) -> bool:
    return start1 < end2 and start2 < end1
```
**Что даёт:** проверка пересечения двух временных интервалов выполняется одним логическим выражением.


### 5.2 YAGNI — «не понадобится — не делай»

**Где:** модуль `src/scheduling/`.
В системе сознательно не реализован механизм автоматического формирования и глобальной оптимизации расписания рейсов. Согласно требованиям, решение о назначении рейса принимает диспетчер, а система обеспечивает расчёт временных интервалов и проверку доступности ресурсов.

**Что даёт:** исключение затрат на разработку, тестирование и сопровождение сложных алгоритмов оптимизации, не требуемых для решения поставленных задач.

### 5.3 DRY — «не повторяйся»

**Где:** `src/scheduling/rules.py`, функции `loading_interval()` и `vehicle_busy_interval()`.
```python
def loading_interval(slot: Slot, construction_object: ConstructionObject, warehouse: Warehouse) -> Interval:
    loading_end = combine(slot.date, slot.start_time) - timedelta(minutes=construction_object.travel_time_minutes)
    loading_start = loading_end - timedelta(minutes=warehouse.loading_time_minutes)
    return Interval(loading_start, loading_end)

def vehicle_busy_interval(slot: Slot, construction_object: ConstructionObject, warehouse: Warehouse) -> Interval:
    load = loading_interval(slot, construction_object, warehouse)
    busy_end = combine(slot.date, slot.start_time) + timedelta(minutes=construction_object.unload_time_minutes + construction_object.travel_time_minutes)
    return Interval(load.start, busy_end)
```
**Что даёт:** логика расчёта времени начала погрузки реализована в одном месте и повторно используется при определении интервала занятости транспортного средства. При изменении правил расчёта погрузки достаточно изменить одну функцию, что снижает риск возникновения несогласованности в расчётах.


### 5.4 SRP — принцип единственной ответственности
**Где:** `src/scheduling/router.py`, `src/scheduling/service.py`, `src/scheduling/repository.py`.
```python
# router.py
slot = service.assign(slot_id, payload)
result = SlotRead.model_validate(slot)
db.commit()
return result
```

```python
# service.py
for rule in self.rules:
    result = rule.check(slot, material, warehouse, vehicle, existing, self.settings)
    if not result.available:
        raise AssignmentError(result.reason_code, result.reason)
```
Ответственность разделена между тремя слоями:
- `router.py` отвечает за обработку HTTP-запросов и формирование ответов;
- `service.py` отвечает за бизнес-логику назначения рейса;
- `repository.py` отвечает за получение и сохранение данных.

**Что даёт:** изменение бизнес-правил назначения рейса не требует изменения механизма обработки HTTP-запросов или хранения данных. Разделение ответственности упрощает сопровождение и независимое тестирование компонентов.

### 5.5 OCP — принцип открытости/закрытости

**Где:** `src/scheduling/service.py`, классы `Rule`, `WarehouseRule`, `VehicleRule`, `AssignmentService`.
```python
class Rule(Protocol):
    def check(self, slot, material, warehouse, vehicle, existing, settings) -> Availability: ...

class WarehouseRule:
    def check(self, slot, material, warehouse, vehicle, existing, settings):
        return warehouse_availability(slot, slot.construction_object, warehouse, existing)

class VehicleRule:
    def check(self, slot, material, warehouse, vehicle, existing, settings):
        return vehicle_availability(slot, slot.construction_object, warehouse, material, vehicle, existing, settings.threshold_minutes, settings.break_minutes)
```

В методе `AssignmentService.assign()`:

```python
for rule in self.rules:
    result = rule.check(slot, material, warehouse, vehicle, existing, self.settings)
    if not result.available:
        raise AssignmentError(result.reason_code, result.reason)
```
**Что даёт:** добавление новых правил проверки доступности ресурсов возможно без изменения логики метода назначения рейса. Достаточно реализовать новый класс, соответствующий протоколу `Rule`, и включить его в набор проверок.
### 5.6 LSP — принцип подстановки Барбары Лисков
**Где:** `src/scheduling/service.py`, классы `Rule`, `WarehouseRule`, `VehicleRule`.
```python
class Rule(Protocol):
    def check(self, slot, material, warehouse, vehicle, existing, settings) -> Availability: ...

class WarehouseRule:
    def check(self, slot, material, warehouse, vehicle, existing, settings):
        return warehouse_availability(slot, slot.construction_object, warehouse, existing)

class VehicleRule:
    def check(self, slot, material, warehouse, vehicle, existing, settings):
        return vehicle_availability(slot, slot.construction_object, warehouse, material, vehicle, existing, settings.threshold_minutes, settings.break_minutes)
```
Обе реализации соблюдают контракт протокола `Rule`: принимают одинаковый набор параметров и возвращают результат типа `Availability`. Сервис назначения рейса работает с ними единообразно, независимо от конкретной реализации проверки.

**Что даёт:** возможность использовать различные реализации правил через общий интерфейс без нарушения корректности работы вызывающего кода и дополнительных проверок типов.

### 5.7 ISP — принцип разделения интерфейсов

**Где:** `src/scheduling/repository.py`, интерфейсы `SlotReader`, `SlotWriter`, `SlotRepository`.
```python
class SlotReader(Protocol):
    def get_slot(self, slot_id: int) -> Slot | None: ...
    def planned_slots(self) -> list[Slot]: ...

class SlotWriter(Protocol):
    def save(self, slot: Slot) -> None: ...

class SlotRepository(SlotReader, SlotWriter, Protocol):
    pass
```
Интерфейсы чтения и записи данных разделены. Компоненты, которым необходимо только получение информации о рейсах, могут зависеть от `SlotReader`, не имея зависимости от методов изменения данных.

**Что даёт:** уменьшение связанности компонентов, исключение зависимости от неиспользуемых методов и упрощение тестирования.

### 5.8 DIP — принцип инверсии зависимостей
**Где:** `src/scheduling/service.py`, `src/scheduling/repository.py`, `src/scheduling/router.py`.
```python
# service.py
class AssignmentService:
    def __init__(self, slots: SlotRepository, resources: ResourceRepository, settings: PlanningSettings, rules: tuple[Rule, ...]):
        self.slots, self.resources, self.settings, self.rules = slots, resources, settings, rules
```
```python
# router.py
repository = SqlSlotRepository(db)
```
Сервис назначения рейсов зависит от абстрактного интерфейса `SlotRepository`, а конкретная реализация `SqlSlotRepository` создаётся вне сервиса и передаётся ему через конструктор.

**Что даёт:** снижение зависимости бизнес-логики от способа хранения данных, возможность замены реализации репозитория без изменения сервиса и упрощение тестирования с использованием тестовых репозиториев.

## 6. Проверка работоспособности

Проверка работоспособности реализованного сценария выполнена
с помощью Swagger UI.

### 6.1 Успешное назначение рейса

При выполнении всех условий доступности ресурсов сервер
возвращает HTTP 200 OK. Слот получает статус `planned`,
сохраняются идентификаторы материала, склада и транспортного
средства.

![Успешное назначение рейса](./docs/successful_assignment.png)

### 6.2 Назначение рейса в недоступный слот

При попытке назначения рейса в недоступный слот сервер
возвращает HTTP 409 Conflict с кодом ошибки
`INVALID_SLOT_STATE`.

![Недоступный слот](./docs/invalid_slot.png)

### 6.3 Конфликт занятости транспортного средства

При пересечении временных интервалов занятости транспортного
средства сервер возвращает HTTP 409 Conflict с кодом ошибки
`VEHICLE_BUSY` и указанием конфликтующих интервалов рейсов.

![Конфликт занятости транспорта](./docs/vehicle_busy.png)

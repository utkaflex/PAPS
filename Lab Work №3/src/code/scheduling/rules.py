from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from src.resources.models import ConstructionObject, Material, Vehicle, Warehouse
from src.scheduling.models import Slot
from src.reason_codes import ReasonCode

WORKDAY_START = time(8, 0)
WORKDAY_END = time(17, 0)
SLOT_MINUTES = 30


@dataclass(frozen=True)
class Interval:
    start: datetime
    end: datetime


@dataclass(frozen=True)
class Availability:
    available: bool
    reason_code: ReasonCode | None = None
    reason: str | None = None


def overlaps(start1: datetime, end1: datetime, start2: datetime, end2: datetime) -> bool:
    return start1 < end2 and start2 < end1


def intervals_overlap(start1: datetime, end1: datetime, start2: datetime, end2: datetime) -> bool:
    return overlaps(start1, end1, start2, end2)


def combine(day: date, value: time) -> datetime:
    return datetime.combine(day, value)


def format_interval(interval: Interval) -> str:
    return f"{interval.start:%H:%M}-{interval.end:%H:%M}"


def interval_inside_working_hours(day: date, interval: Interval, work_start: time, work_end: time) -> bool:
    return combine(day, work_start) <= interval.start and interval.end <= combine(day, work_end)


def work_start_of(item: object) -> time:
    return getattr(item, "work_start", None) or WORKDAY_START


def work_end_of(item: object) -> time:
    return getattr(item, "work_end", None) or WORKDAY_END


def loading_interval(slot: Slot, construction_object: ConstructionObject, warehouse: Warehouse) -> Interval:
    loading_end = combine(slot.date, slot.start_time) - timedelta(minutes=construction_object.travel_time_minutes)
    loading_start = loading_end - timedelta(minutes=warehouse.loading_time_minutes)
    return Interval(loading_start, loading_end)


def vehicle_busy_interval(slot: Slot, construction_object: ConstructionObject, warehouse: Warehouse) -> Interval:
    load = loading_interval(slot, construction_object, warehouse)
    busy_end = combine(slot.date, slot.start_time) + timedelta(minutes=construction_object.unload_time_minutes + construction_object.travel_time_minutes)
    return Interval(load.start, busy_end)


def violates_vehicle_break_rule(proposed: Interval, existing_intervals: list[Interval], threshold_minutes: int = 300, break_minutes: int = 60) -> bool:
    intervals = sorted([*existing_intervals, proposed], key=lambda item: item.start)
    if not intervals:
        return False

    first_start = intervals[0].start
    if max(i.end for i in intervals) - first_start <= timedelta(minutes=threshold_minutes):
        return False

    for previous, current in zip(intervals, intervals[1:]):
        if current.start - previous.end >= timedelta(minutes=break_minutes):
            return False
    return True


def interval_intersects_break(day: date, interval: Interval, break_start: time, break_end: time) -> bool:
    return overlaps(interval.start, interval.end, combine(day, break_start), combine(day, break_end))


def is_slot_blocked_by_object_break(slot: Slot, construction_object: ConstructionObject) -> bool:
    interval = Interval(combine(slot.date, slot.start_time), combine(slot.date, slot.end_time))
    return interval_intersects_break(slot.date, interval, construction_object.break_start, construction_object.break_end)


def object_working_hours_availability(slot: Slot, construction_object: ConstructionObject) -> Availability:
    interval = Interval(combine(slot.date, slot.start_time), combine(slot.date, slot.end_time))
    work_start = work_start_of(construction_object)
    work_end = work_end_of(construction_object)
    if interval_inside_working_hours(slot.date, interval, work_start, work_end):
        return Availability(True)
    reason = (
        f"Слот {format_interval(interval)} выходит за рабочее время объекта "
        f"{work_start:%H:%M}-{work_end:%H:%M}."
    )
    return Availability(False, ReasonCode.OBJECT_OUT_OF_WORKING_HOURS, reason)


def is_slot_blocked_by_object_working_hours(slot: Slot, construction_object: ConstructionObject) -> bool:
    return not object_working_hours_availability(slot, construction_object).available


def generate_slot_times(day: date) -> list[tuple[datetime, datetime]]:
    current = combine(day, WORKDAY_START)
    end = combine(day, WORKDAY_END)
    result: list[tuple[datetime, datetime]] = []
    while current < end:
        next_time = current + timedelta(minutes=SLOT_MINUTES)
        result.append((current, next_time))
        current = next_time
    return result


def warehouse_availability(
    slot: Slot,
    construction_object: ConstructionObject,
    warehouse: Warehouse,
    existing_slots: list[Slot],
) -> Availability:
    if warehouse.is_active is False:
        return Availability(False, ReasonCode.WAREHOUSE_BREAK_INTERSECTION, "Склад отключен.")

    interval = loading_interval(slot, construction_object, warehouse)
    work_start = work_start_of(warehouse)
    work_end = work_end_of(warehouse)
    if not interval_inside_working_hours(slot.date, interval, work_start, work_end):
        reason = (
            f"Погрузка {format_interval(interval)} выходит за рабочее время склада "
            f"{work_start:%H:%M}-{work_end:%H:%M}."
        )
        return Availability(False, ReasonCode.WAREHOUSE_OUT_OF_WORKING_HOURS, reason)

    if interval_intersects_break(slot.date, interval, warehouse.break_start, warehouse.break_end):
        reason = (
            f"Склад {warehouse.name} недоступен: погрузка {format_interval(interval)} "
            f"пересекается с перерывом склада {warehouse.break_start:%H:%M}-{warehouse.break_end:%H:%M}."
        )
        return Availability(False, ReasonCode.WAREHOUSE_BREAK_INTERSECTION, reason)

    events = []
    for existing in existing_slots:
        if existing.id == slot.id or existing.warehouse_id != warehouse.id or not existing.warehouse:
            continue
        existing_interval = loading_interval(existing, existing.construction_object, existing.warehouse)
        if overlaps(interval.start, interval.end, existing_interval.start, existing_interval.end):
            events.extend([(max(interval.start, existing_interval.start), 1), (min(interval.end, existing_interval.end), -1)])

    parallel_count = peak = 0
    for _, delta in sorted(events):
        parallel_count += delta
        peak = max(peak, parallel_count)
    if peak >= warehouse.max_parallel_loading:
        reason = (
            f"Склад {warehouse.name} недоступен: на интервал {format_interval(interval)} "
            f"достигнут лимит одновременных погрузок ({warehouse.max_parallel_loading})."
        )
        return Availability(False, ReasonCode.WAREHOUSE_CAPACITY_EXCEEDED, reason)

    return Availability(True)


def vehicle_availability(
    slot: Slot,
    construction_object: ConstructionObject,
    warehouse: Warehouse,
    material: Material,
    vehicle: Vehicle,
    existing_slots: list[Slot],
    threshold_minutes: int = 300,
    break_minutes: int = 60,
) -> Availability:
    if vehicle.is_active is False:
        return Availability(False, ReasonCode.VEHICLE_BUSY, "Транспорт отключен.")

    if (material.required_vehicle_type_id is not None and vehicle.vehicle_type_id != material.required_vehicle_type_id) or (material.required_vehicle_type_id is None and material.required_vehicle_type and vehicle.vehicle_type != material.required_vehicle_type):
        reason = (
            f"Машина {vehicle.name} недоступна: нужен тип {material.required_vehicle_type}, "
            f"а у машины тип {vehicle.vehicle_type}."
        )
        return Availability(False, ReasonCode.VEHICLE_TYPE_MISMATCH, reason)

    interval = vehicle_busy_interval(slot, construction_object, warehouse)
    existing_vehicle_intervals: list[Interval] = []
    for existing in existing_slots:
        if (
            existing.id == slot.id
            or existing.vehicle_id != vehicle.id
            or not existing.warehouse
            or not existing.construction_object
        ):
            continue
        existing_interval = vehicle_busy_interval(existing, existing.construction_object, existing.warehouse)
        if existing.date == slot.date:
            existing_vehicle_intervals.append(existing_interval)
        if overlaps(interval.start, interval.end, existing_interval.start, existing_interval.end):
            reason = (
                f"Машина {vehicle.name} недоступна: рейс {format_interval(interval)} "
                f"пересекается с рейсом {format_interval(existing_interval)}."
            )
            return Availability(False, ReasonCode.VEHICLE_BUSY, reason)

    if violates_vehicle_break_rule(interval, existing_vehicle_intervals, threshold_minutes, break_minutes):
        reason = (
            f"Машина {vehicle.name} недоступна: за день нет свободного окна {break_minutes} мин "
            f"для перерыва после начала первого рейса."
        )
        return Availability(False, ReasonCode.VEHICLE_BREAK_REQUIRED, reason)

    return Availability(True)

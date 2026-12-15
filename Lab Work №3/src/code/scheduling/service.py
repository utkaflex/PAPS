from typing import Protocol
from src.scheduling.repository import SlotRepository
from src.resources.repository import ResourceRepository
from src.planning_settings.service import PlanningSettings
from src.scheduling.schemas import AssignmentRequest
from src.scheduling.rules import (Availability, object_working_hours_availability,
    is_slot_blocked_by_object_break, warehouse_availability, vehicle_availability)
from src.reason_codes import ReasonCode

class AssignmentError(Exception):
    def __init__(self, code, message, status=409):
        self.code, self.message, self.status = code, message, status

class Rule(Protocol):
    def check(self, slot, material, warehouse, vehicle, existing, settings) -> Availability: ...

class WarehouseRule:
    def check(self, slot, material, warehouse, vehicle, existing, settings):
        return warehouse_availability(slot, slot.construction_object, warehouse, existing)

class VehicleRule:
    def check(self, slot, material, warehouse, vehicle, existing, settings):
        return vehicle_availability(slot, slot.construction_object, warehouse, material, vehicle, existing, settings.threshold_minutes, settings.break_minutes)

class AssignmentService:
    def __init__(self, slots: SlotRepository, resources: ResourceRepository, settings: PlanningSettings, rules: tuple[Rule, ...]):
        self.slots, self.resources, self.settings, self.rules = slots, resources, settings, rules

    def assign(self, slot_id: int, payload: AssignmentRequest):
        slot = self.slots.get_slot(slot_id)
        if slot is None:
            raise AssignmentError(ReasonCode.SLOT_NOT_FOUND, "Слот не найден", 404)
        if slot.status != "empty" or slot.manual_blocked:
            raise AssignmentError(ReasonCode.INVALID_SLOT_STATE, "Слот недоступен")
        if not slot.construction_object.is_active:
            raise AssignmentError(ReasonCode.INVALID_SLOT_STATE, "Объект отключен")
        result = object_working_hours_availability(slot, slot.construction_object)
        if not result.available:
            raise AssignmentError(result.reason_code, result.reason)
        if is_slot_blocked_by_object_break(slot, slot.construction_object):
            raise AssignmentError(ReasonCode.OBJECT_BREAK_INTERSECTION, "Перерыв объекта")
        material, warehouse, vehicle = self.resources.get_resources(payload.material_id, payload.warehouse_id, payload.vehicle_id)
        for resource, code in ((material, ReasonCode.MATERIAL_NOT_FOUND), (warehouse, ReasonCode.WAREHOUSE_NOT_FOUND), (vehicle, ReasonCode.VEHICLE_NOT_FOUND)):
            if resource is None:
                raise AssignmentError(code, "Ресурс не найден", 404)
        if not material.is_active:
            raise AssignmentError(ReasonCode.INVALID_SLOT_STATE, "Материал отключен")
        existing = self.slots.planned_slots()
        for rule in self.rules:
            result = rule.check(slot, material, warehouse, vehicle, existing, self.settings)
            if not result.available:
                raise AssignmentError(result.reason_code, result.reason)
        slot.material_id, slot.warehouse_id, slot.vehicle_id = material.id, warehouse.id, vehicle.id
        slot.comment, slot.status = payload.comment, "planned"
        self.slots.save(slot)
        return slot

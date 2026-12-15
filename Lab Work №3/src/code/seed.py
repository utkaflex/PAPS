from datetime import date, time
from sqlalchemy import select
from src.resources.models import ConstructionObject, Warehouse, VehicleType, Vehicle, Material
from src.scheduling.models import Slot

def seed(db):
    if db.scalar(select(Slot.id).limit(1)) is not None:
        return
    hours = dict(work_start=time(8), work_end=time(17), break_start=time(12), break_end=time(13))
    obj = ConstructionObject(name="Объект 1", address="Тестовый адрес", travel_time_minutes=30, unload_time_minutes=30, **hours)
    wh = Warehouse(name="Склад 1", loading_time_minutes=30, max_parallel_loading=2, **hours)
    typ = VehicleType(name="Самосвал")
    db.add_all([obj, wh, typ]); db.flush()
    db.add_all([Vehicle(name="Машина 1", vehicle_type=typ.name, vehicle_type_id=typ.id, capacity="10 т"), Material(name="Песок", unit="т", required_vehicle_type=typ.name, required_vehicle_type_id=typ.id)])
    for hour, minute in [(10,0),(10,30),(14,30)]:
        db.add(Slot(date=date(2026,12,16), construction_object_id=obj.id, start_time=time(hour,minute), end_time=time(hour+(minute==30), (minute+30)%60)))
    db.commit()

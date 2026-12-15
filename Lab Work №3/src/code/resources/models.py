from datetime import time
from sqlalchemy import Boolean, ForeignKey, Integer, String, Text, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.database import Base

class ConstructionObject(Base):
    __tablename__ = "construction_objects"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    address: Mapped[str] = mapped_column(String(500), nullable=False)
    travel_time_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    unload_time_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    break_start: Mapped[time] = mapped_column(Time, nullable=False)
    break_end: Mapped[time] = mapped_column(Time, nullable=False)
    work_start: Mapped[time] = mapped_column(Time, default=time(8, 0), nullable=False)
    work_end: Mapped[time] = mapped_column(Time, default=time(17, 0), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    slots: Mapped[list["Slot"]] = relationship(back_populates="construction_object")



class Warehouse(Base):
    __tablename__ = "warehouses"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    break_start: Mapped[time] = mapped_column(Time, nullable=False)
    break_end: Mapped[time] = mapped_column(Time, nullable=False)
    work_start: Mapped[time] = mapped_column(Time, default=time(8, 0), nullable=False)
    work_end: Mapped[time] = mapped_column(Time, default=time(17, 0), nullable=False)
    loading_time_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    max_parallel_loading: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    slots: Mapped[list["Slot"]] = relationship(back_populates="warehouse")



class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    vehicle_type: Mapped[str] = mapped_column(String(100), nullable=False)
    vehicle_type_id: Mapped[int | None] = mapped_column(ForeignKey("vehicle_types.id"))
    license_plate: Mapped[str | None] = mapped_column(String(32))
    capacity: Mapped[str] = mapped_column(String(100), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    slots: Mapped[list["Slot"]] = relationship(back_populates="vehicle")
    type_ref: Mapped["VehicleType | None"] = relationship(back_populates="vehicles")



class Material(Base):
    __tablename__ = "materials"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    unit: Mapped[str] = mapped_column(String(50), nullable=False)
    required_vehicle_type: Mapped[str | None] = mapped_column(String(100))
    required_vehicle_type_id: Mapped[int | None] = mapped_column(ForeignKey("vehicle_types.id"))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    slots: Mapped[list["Slot"]] = relationship(back_populates="material")
    required_vehicle_type_ref: Mapped["VehicleType | None"] = relationship()



class VehicleType(Base):
    __tablename__ = "vehicle_types"
    __table_args__ = (UniqueConstraint("name", name="uq_vehicle_types_name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    vehicles: Mapped[list[Vehicle]] = relationship(back_populates="type_ref")


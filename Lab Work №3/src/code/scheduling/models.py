from datetime import date, time
from sqlalchemy import Boolean, Date, ForeignKey, Index, String, Text, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.database import Base
from src.resources.models import ConstructionObject, Warehouse, Vehicle, Material

class Slot(Base):
    __tablename__ = "slots"
    __table_args__ = (
        Index("ix_slots_date_object", "date", "construction_object_id"),
        Index("ix_slots_date_warehouse", "date", "warehouse_id"),
        Index("ix_slots_date_vehicle", "date", "vehicle_id"),
        UniqueConstraint("date", "construction_object_id", "start_time", name="uq_slot_date_object_start"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    construction_object_id: Mapped[int] = mapped_column(ForeignKey("construction_objects.id"), nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    material_id: Mapped[int | None] = mapped_column(ForeignKey("materials.id"))
    warehouse_id: Mapped[int | None] = mapped_column(ForeignKey("warehouses.id"))
    vehicle_id: Mapped[int | None] = mapped_column(ForeignKey("vehicles.id"))
    comment: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(50), default="empty", nullable=False)
    manual_blocked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    manual_block_reason: Mapped[str | None] = mapped_column(Text)

    construction_object: Mapped[ConstructionObject] = relationship(back_populates="slots")
    material: Mapped[Material | None] = relationship(back_populates="slots")
    warehouse: Mapped[Warehouse | None] = relationship(back_populates="slots")
    vehicle: Mapped[Vehicle | None] = relationship(back_populates="slots")



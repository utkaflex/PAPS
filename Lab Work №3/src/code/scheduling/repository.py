from typing import Protocol
from sqlalchemy import select, text
from sqlalchemy.orm import Session
from src.scheduling.models import Slot

class SlotReader(Protocol):
    def get_slot(self, slot_id: int) -> Slot | None: ...
    def planned_slots(self) -> list[Slot]: ...

class SlotWriter(Protocol):
    def save(self, slot: Slot) -> None: ...

class SlotRepository(SlotReader, SlotWriter, Protocol):
    pass

class SqlSlotRepository:
    def __init__(self, db: Session):
        self.db = db

    def lock_assignments(self):
        # Serialize assignment transactions; all writers in this demo use this lock.
        if self.db.bind.dialect.name == "postgresql":
            self.db.execute(text("LOCK TABLE slots IN SHARE ROW EXCLUSIVE MODE"))
        else:
            self.db.execute(text("BEGIN IMMEDIATE"))

    def get_slot(self, slot_id: int) -> Slot | None:
        return self.db.get(Slot, slot_id)

    def planned_slots(self) -> list[Slot]:
        return list(self.db.scalars(select(Slot).where(Slot.status == "planned")))

    def save(self, slot: Slot) -> None:
        self.db.add(slot)
        self.db.flush()

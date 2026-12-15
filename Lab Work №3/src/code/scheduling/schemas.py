from pydantic import BaseModel, Field, ConfigDict
from datetime import date, time

class AssignmentRequest(BaseModel):
    material_id: int = Field(gt=0)
    warehouse_id: int = Field(gt=0)
    vehicle_id: int = Field(gt=0)
    comment: str | None = None

class SlotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    date: date
    start_time: time
    end_time: time
    status: str
    material_id: int | None
    warehouse_id: int | None
    vehicle_id: int | None

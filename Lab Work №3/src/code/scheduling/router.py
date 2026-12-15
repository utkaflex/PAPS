from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from src.database import get_db
from src.resources.repository import ResourceRepository
from src.planning_settings.service import get_settings
from src.scheduling.repository import SqlSlotRepository
from src.scheduling.schemas import AssignmentRequest, SlotRead
from src.scheduling.service import AssignmentService, AssignmentError, WarehouseRule, VehicleRule

router = APIRouter(prefix="/slots", tags=["Scheduling"])

@router.post("/{slot_id}/assign", response_model=SlotRead)
def assign_slot(slot_id: int, payload: AssignmentRequest, db: Session = Depends(get_db)):
    repository = SqlSlotRepository(db)
    try:
        repository.lock_assignments()
        service = AssignmentService(repository, ResourceRepository(db), get_settings(), (WarehouseRule(), VehicleRule()))
        slot = service.assign(slot_id, payload)
        result = SlotRead.model_validate(slot)
        db.commit()
        return result
    except AssignmentError as error:
        db.rollback()
        raise HTTPException(error.status, detail={"reason_code": error.code, "reason_text": error.message}) from error

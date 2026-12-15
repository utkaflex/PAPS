from sqlalchemy.orm import Session
from src.resources.models import Material, Warehouse, Vehicle

class ResourceRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_resources(self, material_id: int, warehouse_id: int, vehicle_id: int):
        return (self.db.get(Material, material_id), self.db.get(Warehouse, warehouse_id), self.db.get(Vehicle, vehicle_id))

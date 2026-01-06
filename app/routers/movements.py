from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.models.inventory_movement import InventoryMovement
from app.schemas.movement import MovementOut

router = APIRouter(prefix="/movements", tags=["audit"])

@router.get("", response_model=list[MovementOut])
def list_movements(
    db: Session = Depends(get_db),
    batch_id: int | None = Query(default=None),
    order_id: int | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
):
    q = db.query(InventoryMovement).order_by(InventoryMovement.created_at.desc())
    if batch_id is not None:
        q = q.filter(InventoryMovement.batch_id == batch_id)
    if order_id is not None:
        q = q.filter(InventoryMovement.ref_order_id == order_id)
    return q.limit(limit).all()

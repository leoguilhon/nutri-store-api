from datetime import date, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.models.batch import Batch

router = APIRouter(prefix="/inventory", tags=["inventory"])

@router.get("/expired")
def list_expired_batches(db: Session = Depends(get_db)):
    today = date.today()
    batches = (
        db.query(Batch)
        .filter(Batch.expiry_date < today)
        .order_by(Batch.expiry_date.asc())
        .all()
    )
    return [
        {
            "batch_id": b.id,
            "product_id": b.product_id,
            "batch_code": b.batch_code,
            "expiry_date": b.expiry_date,
            "qty_available": int(b.qty_available),
        }
        for b in batches
    ]

@router.get("/expiring")
def list_expiring_batches(
    db: Session = Depends(get_db),
    days: int = Query(default=30, ge=1, le=365),
):
    today = date.today()
    limit_date = today + timedelta(days=days)

    batches = (
        db.query(Batch)
        .filter(Batch.expiry_date >= today, Batch.expiry_date <= limit_date)
        .order_by(Batch.expiry_date.asc())
        .all()
    )
    return [
        {
            "batch_id": b.id,
            "product_id": b.product_id,
            "batch_code": b.batch_code,
            "expiry_date": b.expiry_date,
            "qty_available": int(b.qty_available),
            "days_to_expire": (b.expiry_date - today).days,
        }
        for b in batches
    ]

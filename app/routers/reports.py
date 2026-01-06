from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.models.batch import Batch
from app.models.product import Product

router = APIRouter(prefix="/reports", tags=["reports"])

@router.get("/stock-summary")
def stock_summary(db: Session = Depends(get_db)):
    rows = (
        db.query(
            Product.id.label("product_id"),
            Product.sku.label("sku"),
            Product.name.label("name"),
            func.coalesce(func.sum(Batch.qty_available), 0).label("qty_available_total"),
            func.count(Batch.id).label("batches_count"),
        )
        .outerjoin(Batch, Batch.product_id == Product.id)
        .group_by(Product.id, Product.sku, Product.name)
        .order_by(Product.name.asc())
        .all()
    )

    return [
        {
            "product_id": r.product_id,
            "sku": r.sku,
            "name": r.name,
            "qty_available_total": int(r.qty_available_total),
            "batches_count": int(r.batches_count),
        }
        for r in rows
    ]

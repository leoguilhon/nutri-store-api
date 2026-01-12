from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query, status, Response
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.models.batch import Batch
from app.models.product import Product
from app.schemas.batch import BatchCreate, BatchOut

router = APIRouter(tags=["batches"])

@router.post("/products/{product_id}/batches", response_model=BatchOut, status_code=201)
def create_batch(product_id: int, payload: BatchCreate, db: Session = Depends(get_db)):
    p = db.query(Product).filter(Product.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Product not found")

    b = Batch(
        product_id=product_id,
        batch_code=payload.batch_code,
        expiry_date=payload.expiry_date,
        received_at=payload.received_at,
        qty_total=payload.qty_total,
        qty_available=payload.qty_total,
        supplier_name=payload.supplier_name,
    )
    db.add(b)
    db.commit()
    db.refresh(b)
    return b

@router.get("/products/{product_id}/batches", response_model=list[BatchOut])
def list_batches_for_product(
    product_id: int,
    db: Session = Depends(get_db),
    valid_only: bool = Query(default=False),
):
    q = db.query(Batch).filter(Batch.product_id == product_id)
    if valid_only:
        q = q.filter(Batch.expiry_date >= date.today())
    return q.order_by(Batch.expiry_date.asc()).all()

@router.delete("/{batch_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_batch(batch_id: int, db: Session = Depends(get_db)):
    b = db.query(Batch).filter(Batch.id == batch_id).first()
    if not b:
        raise HTTPException(status_code=404, detail="Batch not found")

    db.delete(b)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)

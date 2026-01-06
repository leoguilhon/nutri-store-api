from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, selectinload

from app.core.db import get_db
from app.models.customer import Customer
from app.models.order import Order
from app.models.order_item import OrderItem
from app.schemas.order import OrderCreate, OrderOut
from app.services.inventory import (
    reserve_stock_fefo,
    release_reserved_stock,
    fulfill_order,
)

router = APIRouter(prefix="/orders", tags=["orders"])


def _get_order(db: Session, order_id: int) -> Order | None:
    return (
        db.query(Order)
        .options(
            selectinload(Order.items).selectinload(OrderItem.allocations)
        )
        .filter(Order.id == order_id)
        .first()
    )


# ---------------------------------------------------------------------
# LISTAGEM DE PEDIDOS (com filtros)
# ---------------------------------------------------------------------
@router.get("", response_model=list[OrderOut])
def list_orders(
    db: Session = Depends(get_db),
    status: str | None = Query(default=None, description="PENDING, CONFIRMED, SHIPPED, CANCELLED"),
    customer_id: int | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
):
    query = (
        db.query(Order)
        .options(
            selectinload(Order.items).selectinload(OrderItem.allocations)
        )
    )

    if status:
        query = query.filter(Order.status == status.strip().upper())

    if customer_id is not None:
        query = query.filter(Order.customer_id == customer_id)

    return (
        query
        .order_by(Order.created_at.desc())
        .limit(limit)
        .all()
    )


# ---------------------------------------------------------------------
# CRIAR PEDIDO
# ---------------------------------------------------------------------
@router.post("", response_model=OrderOut, status_code=201)
def create_order(payload: OrderCreate, db: Session = Depends(get_db)):
    customer = db.query(Customer).filter(Customer.id == payload.customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    order = Order(
        customer_id=payload.customer_id,
        status="PENDING",
        total_amount=0,
    )

    total = 0.0
    for item in payload.items:
        subtotal = float(item.qty) * float(item.unit_price)
        total += subtotal

        order.items.append(
            OrderItem(
                product_id=item.product_id,
                qty=int(item.qty),
                unit_price=float(item.unit_price),
                subtotal=subtotal,
            )
        )

    order.total_amount = total

    db.add(order)
    db.commit()
    db.refresh(order)

    order_full = _get_order(db, order.id)
    return order_full  # type: ignore


# ---------------------------------------------------------------------
# OBTER PEDIDO POR ID
# ---------------------------------------------------------------------
@router.get("/{order_id}", response_model=OrderOut)
def get_order(order_id: int, db: Session = Depends(get_db)):
    order = _get_order(db, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


# ---------------------------------------------------------------------
# CONFIRMAR PEDIDO (RESERVA FEFO)
# ---------------------------------------------------------------------
@router.post("/{order_id}/confirm", response_model=OrderOut)
def confirm_order(order_id: int, db: Session = Depends(get_db)):
    order = _get_order(db, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    reserve_stock_fefo(db, order)

    order = _get_order(db, order_id)
    return order  # type: ignore


# ---------------------------------------------------------------------
# EXPEDIR PEDIDO (FULFILL / BAIXA DEFINITIVA)
# ---------------------------------------------------------------------
@router.post("/{order_id}/ship", response_model=OrderOut)
def ship_order(order_id: int, db: Session = Depends(get_db)):
    order = _get_order(db, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    fulfill_order(db, order)

    order = _get_order(db, order_id)
    return order  # type: ignore


# ---------------------------------------------------------------------
# CANCELAR PEDIDO
# ---------------------------------------------------------------------
@router.post("/{order_id}/cancel", response_model=OrderOut)
def cancel_order(order_id: int, db: Session = Depends(get_db)):
    order = _get_order(db, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    release_reserved_stock(db, order)

    order = _get_order(db, order_id)
    return order  # type: ignore

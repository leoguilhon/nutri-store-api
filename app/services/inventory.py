from datetime import date, datetime
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.batch import Batch
from app.models.order import Order
from app.models.order_allocation import OrderAllocation
from app.models.inventory_movement import InventoryMovement


def reserve_stock_fefo(db: Session, order: Order) -> None:
    """
    Reserva estoque por FEFO (vence primeiro).
    - Trava linhas de batches com FOR UPDATE para evitar corrida.
    - Cria allocations por lote.
    - Cria movimentos de auditoria (RESERVE).
    - Confirma o pedido.
    """
    if order.status != "PENDING":
        raise HTTPException(status_code=409, detail="Only PENDING orders can be confirmed")

    today = date.today()

    try:
        db.refresh(order)

        for item in order.items:
            remaining = int(item.qty)

            stmt = (
                select(Batch)
                .where(
                    Batch.product_id == item.product_id,
                    Batch.expiry_date >= today,
                    Batch.qty_available > 0,
                )
                .order_by(Batch.expiry_date.asc(), Batch.id.asc())
                .with_for_update()
            )

            batches = list(db.execute(stmt).scalars().all())

            if not batches:
                raise HTTPException(
                    status_code=409,
                    detail=f"No stock available for product_id={item.product_id}",
                )

            for b in batches:
                if remaining <= 0:
                    break

                available = int(b.qty_available)
                take = min(remaining, available)

                if take <= 0:
                    continue

                # baixa qty_available (reserva)
                b.qty_available = available - take

                # allocation
                db.add(
                    OrderAllocation(
                        order_item_id=item.id,
                        batch_id=b.id,
                        qty_reserved=take,
                        qty_fulfilled=0,
                    )
                )

                # auditoria
                db.add(
                    InventoryMovement(
                        batch_id=b.id,
                        type="RESERVE",
                        qty=-take,
                        reason=f"Order {order.id} confirmed (FEFO reserve)",
                        ref_order_id=order.id,
                    )
                )

                remaining -= take

            if remaining > 0:
                raise HTTPException(
                    status_code=409,
                    detail=f"Insufficient stock for product_id={item.product_id}. Missing qty={remaining}",
                )

        order.status = "CONFIRMED"
        order.confirmed_at = datetime.utcnow()

        db.add(order)
        db.commit()

    except Exception:
        db.rollback()
        raise


def release_reserved_stock(db: Session, order: Order) -> None:
    """
    Cancela o pedido e libera reserva.
    - Se PENDING: só cancela
    - Se CONFIRMED: devolve qty_reserved ao qty_available e cria movements RELEASE
    - Se SHIPPED: bloqueia
    """
    if order.status == "SHIPPED":
        raise HTTPException(status_code=409, detail="Shipped orders cannot be cancelled")

    if order.status not in ("CONFIRMED", "PENDING"):
        raise HTTPException(status_code=409, detail="Only PENDING/CONFIRMED orders can be cancelled")

    try:
        db.refresh(order)

        if order.status == "PENDING":
            order.status = "CANCELLED"
            order.cancelled_at = datetime.utcnow()
            db.add(order)
            db.commit()
            return

        # CONFIRMED: devolve allocations
        for item in order.items:
            for alloc in item.allocations:
                b = db.get(Batch, alloc.batch_id)
                if not b:
                    continue

                b.qty_available = int(b.qty_available) + int(alloc.qty_reserved)

                db.add(
                    InventoryMovement(
                        batch_id=b.id,
                        type="RELEASE",
                        qty=int(alloc.qty_reserved),
                        reason=f"Order {order.id} cancelled (release reserve)",
                        ref_order_id=order.id,
                    )
                )

        order.status = "CANCELLED"
        order.cancelled_at = datetime.utcnow()

        db.add(order)
        db.commit()

    except Exception:
        db.rollback()
        raise


def fulfill_order(db: Session, order: Order) -> None:
    """
    Expede/baixa definitivamente.
    - Atualiza qty_fulfilled nas allocations
    - Cria movements FULFILL
    - Marca pedido como SHIPPED
    Observação: qty_available já foi reduzido na reserva (confirm).
    """
    if order.status != "CONFIRMED":
        raise HTTPException(status_code=409, detail="Only CONFIRMED orders can be shipped")

    try:
        db.refresh(order)

        for item in order.items:
            for alloc in item.allocations:
                remaining_to_fulfill = int(alloc.qty_reserved) - int(alloc.qty_fulfilled)
                if remaining_to_fulfill <= 0:
                    continue

                alloc.qty_fulfilled = int(alloc.qty_fulfilled) + remaining_to_fulfill

                db.add(
                    InventoryMovement(
                        batch_id=alloc.batch_id,
                        type="FULFILL",
                        qty=-remaining_to_fulfill,
                        reason=f"Order {order.id} shipped (fulfill)",
                        ref_order_id=order.id,
                    )
                )

        order.status = "SHIPPED"
        db.add(order)
        db.commit()

    except Exception:
        db.rollback()
        raise

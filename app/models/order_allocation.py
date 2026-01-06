from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, Integer, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

class OrderAllocation(Base):
    __tablename__ = "order_allocations"

    id: Mapped[int] = mapped_column(primary_key=True)

    order_item_id: Mapped[int] = mapped_column(ForeignKey("order_items.id"), index=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("batches.id"), index=True)

    qty_reserved: Mapped[int] = mapped_column(Integer)
    qty_fulfilled: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    order_item = relationship("OrderItem", back_populates="allocations")
    batch = relationship("Batch")

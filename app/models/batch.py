from datetime import date
from sqlalchemy import Date, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

class Batch(Base):
    __tablename__ = "batches"

    id: Mapped[int] = mapped_column(primary_key=True)

    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    product = relationship("Product")

    batch_code: Mapped[str] = mapped_column(String(80), index=True)
    expiry_date: Mapped[date] = mapped_column(Date, index=True)
    received_at: Mapped[date] = mapped_column(Date)

    qty_total: Mapped[int] = mapped_column(Integer)
    qty_available: Mapped[int] = mapped_column(Integer)

    supplier_name: Mapped[str | None] = mapped_column(String(160), nullable=True)

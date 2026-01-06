from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field

PositiveInt = Annotated[int, Field(ge=1)]

class OrderItemCreate(BaseModel):
    product_id: int
    qty: PositiveInt
    unit_price: float = Field(gt=0)

class OrderCreate(BaseModel):
    customer_id: int
    items: list[OrderItemCreate] = Field(min_length=1)

class AllocationOut(BaseModel):
    batch_id: int
    qty_reserved: int
    qty_fulfilled: int

    model_config = {"from_attributes": True}

class OrderItemOut(BaseModel):
    id: int
    product_id: int
    qty: int
    unit_price: float
    subtotal: float
    allocations: list[AllocationOut] = []

    model_config = {"from_attributes": True}

class OrderOut(BaseModel):
    id: int
    customer_id: int
    status: str
    total_amount: float
    created_at: datetime
    confirmed_at: datetime | None
    cancelled_at: datetime | None
    items: list[OrderItemOut] = []

    model_config = {"from_attributes": True}

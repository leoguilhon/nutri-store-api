from datetime import date
from pydantic import BaseModel, Field, conint

class BatchCreate(BaseModel):
    batch_code: str = Field(min_length=1, max_length=80)
    expiry_date: date
    received_at: date
    qty_total: conint(ge=1)
    supplier_name: str | None = Field(default=None, max_length=160)

class BatchOut(BaseModel):
    id: int
    product_id: int
    batch_code: str
    expiry_date: date
    received_at: date
    qty_total: int
    qty_available: int
    supplier_name: str | None

    model_config = {"from_attributes": True}

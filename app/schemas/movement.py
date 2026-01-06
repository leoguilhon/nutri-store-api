from pydantic import BaseModel
from datetime import datetime

class MovementOut(BaseModel):
    id: int
    batch_id: int
    type: str
    qty: int
    reason: str
    ref_order_id: int | None
    created_at: datetime

    model_config = {"from_attributes": True}

from pydantic import BaseModel, Field

class ProductCreate(BaseModel):
    sku: str = Field(min_length=2, max_length=60)
    name: str = Field(min_length=2, max_length=200)
    brand: str | None = Field(default=None, max_length=120)
    unit: str = Field(min_length=1, max_length=30)
    category_id: int
    active: bool = True

class ProductOut(BaseModel):
    id: int
    sku: str
    name: str
    brand: str | None
    unit: str
    active: bool
    category_id: int

    model_config = {"from_attributes": True}

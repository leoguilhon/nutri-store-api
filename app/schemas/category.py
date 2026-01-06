from pydantic import BaseModel, Field

class CategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)

class CategoryOut(BaseModel):
    id: int
    name: str

    model_config = {"from_attributes": True}

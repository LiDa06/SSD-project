from pydantic import BaseModel, ConfigDict


class OrderItemOutput(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    product_id: int
    quantity: int
    unit_price: int


class OrderOutput(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    status: str
    total_price: int
    items: list[OrderItemOutput]

from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class OrderLineInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    product_id: Annotated[int, Field(strict=True, gt=0, le=2_147_483_647)]
    quantity: Annotated[int, Field(strict=True, ge=1, le=1000)]


class OrderInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: Annotated[list[OrderLineInput], Field(min_length=1, max_length=50)]

    @model_validator(mode="after")
    def unique_products(self) -> Self:
        if len({item.product_id for item in self.items}) != len(self.items):
            raise ValueError("A product can appear only once")
        return self

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from app.auth import Database, Employee
from app.models import Product

router = APIRouter(prefix="/products", tags=["catalog"])
ProductId = Annotated[int, Path(gt=0, le=2_147_483_647)]


class ProductInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Annotated[str, Field(min_length=1, max_length=120)]
    description: Annotated[str, Field(max_length=500)] = ""
    price: Annotated[int, Field(strict=True, ge=1, le=100_000_000)]
    available: Annotated[bool, Field(strict=True)] = True


class ProductOutput(ProductInput):
    model_config = ConfigDict(from_attributes=True)
    id: int


@router.get("", response_model=list[ProductOutput])
def list_products(db: Database):
    return db.scalars(select(Product).where(Product.available.is_(True)).order_by(Product.id)).all()


@router.get("/management", response_model=list[ProductOutput])
def list_for_management(db: Database, user: Employee):
    return db.scalars(select(Product).order_by(Product.id)).all()


@router.post("", status_code=201, response_model=ProductOutput)
def add_product(data: ProductInput, db: Database, user: Employee):
    product = Product(**data.model_dump())
    db.add(product)
    db.commit()
    return product


@router.put("/{product_id}", response_model=ProductOutput)
def edit_product(product_id: ProductId, data: ProductInput, db: Database, user: Employee):
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(404, "Product not found")
    product.name = data.name
    product.description = data.description
    product.price = data.price
    product.available = data.available
    db.commit()
    return product

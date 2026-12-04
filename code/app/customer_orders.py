from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Response
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.auth import Customer, Database
from app.checkout import UnavailableProduct, create_order
from app.models import Order
from app.order_input import OrderInput
from app.order_state import cancel
from app.order_view import OrderOutput

router = APIRouter(prefix="/orders", tags=["customer orders"])
OrderId = Annotated[int, Path(gt=0, le=2_147_483_647)]


@router.post("", response_model=OrderOutput, status_code=201)
def checkout(data: OrderInput, db: Database, user: Customer):
    try:
        result = create_order(db, user.id, data)
    except UnavailableProduct as exc:
        raise HTTPException(422, str(exc)) from exc
    db.commit()
    return result


@router.get("", response_model=list[OrderOutput])
def list_orders(db: Database, user: Customer):
    return db.scalars(
        select(Order)
        .where(Order.owner_id == user.id)
        .options(selectinload(Order.items))
        .order_by(Order.id)
    ).all()


@router.get("/{order_id}", response_model=OrderOutput)
def get_order(order_id: OrderId, db: Database, user: Customer):
    order = db.scalar(select(Order).where(Order.id == order_id, Order.owner_id == user.id))
    if order is None:
        raise HTTPException(404, "Order not found")
    return order


@router.post("/{order_id}/cancel", status_code=204)
def cancel_order(order_id: OrderId, db: Database, user: Customer) -> Response:
    if not cancel(db, order_id, user.id):
        raise HTTPException(409, "Order cannot be cancelled")
    db.commit()
    return Response(status_code=204)

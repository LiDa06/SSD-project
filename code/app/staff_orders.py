from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Response
from sqlalchemy import or_, select
from sqlalchemy.orm import selectinload

from app.auth import Database, Employee
from app.models import Order
from app.order_state import accept, complete
from app.order_view import OrderOutput

router = APIRouter(prefix="/staff/orders", tags=["employee orders"])
OrderId = Annotated[int, Path(gt=0, le=2_147_483_647)]


@router.get("", response_model=list[OrderOutput])
def queue(db: Database, user: Employee):
    return db.scalars(
        select(Order)
        .where(or_(Order.status == "Created", Order.employee_id == user.id))
        .options(selectinload(Order.items))
        .order_by(Order.id)
    ).all()


@router.post("/{order_id}/accept", status_code=204)
def accept_order(order_id: OrderId, db: Database, user: Employee) -> Response:
    if not accept(db, order_id, user.id):
        raise HTTPException(409, "Order cannot be accepted")
    db.commit()
    return Response(status_code=204)


@router.post("/{order_id}/complete", status_code=204)
def complete_order(order_id: OrderId, db: Database, user: Employee) -> Response:
    if not complete(db, order_id, user.id):
        raise HTTPException(409, "Order cannot be completed")
    db.commit()
    return Response(status_code=204)

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models import Order


def accept(db: Session, order_id: int, employee_id: int) -> bool:
    return db.scalar(
        update(Order)
        .where(Order.id == order_id, Order.status == "Created", Order.employee_id.is_(None))
        .values(status="Processing", employee_id=employee_id)
        .returning(Order.id)
    ) is not None


def cancel(db: Session, order_id: int, owner_id: int) -> bool:
    return db.scalar(
        update(Order)
        .where(Order.id == order_id, Order.owner_id == owner_id, Order.status == "Created")
        .values(status="Cancelled")
        .returning(Order.id)
    ) is not None


def complete(db: Session, order_id: int, employee_id: int) -> bool:
    return db.scalar(
        update(Order)
        .where(
            Order.id == order_id,
            Order.employee_id == employee_id,
            Order.status == "Processing",
        )
        .values(status="Completed")
        .returning(Order.id)
    ) is not None

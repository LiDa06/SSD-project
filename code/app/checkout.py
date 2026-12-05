from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Order, OrderItem, Product
from app.order_input import OrderInput


class UnavailableProduct(ValueError):
    pass


def create_order(db: Session, owner_id: int, data: OrderInput) -> Order:
    product_ids = [line.product_id for line in data.items]
    products = {
        row.id: row
        for row in db.scalars(
            select(Product).where(Product.id.in_(product_ids), Product.available.is_(True))
        )
    }
    if len(products) != len(product_ids):
        raise UnavailableProduct("A selected product is unavailable")

    lines = [
        OrderItem(
            product_id=line.product_id,
            quantity=line.quantity,
            unit_price=products[line.product_id].price,
        )
        for line in data.items
    ]
    order = Order(
        owner_id=owner_id,
        total_price=sum(line.unit_price * line.quantity for line in lines),
        items=lines,
    )
    db.add(order)
    db.flush()
    return order

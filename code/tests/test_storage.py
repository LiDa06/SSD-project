import pytest
from app.models import Order, OrderItem, Product, User
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session


def test_database_rejects_non_positive_quantity_even_after_order_flush(engine):
    with pytest.raises(IntegrityError), Session(engine) as db, db.begin():
        owner = User(login="storage-customer", password_hash="unused", role="Customer")
        product = Product(name="Duck", description="", price=130, available=True)
        db.add_all([owner, product])
        db.flush()
        order = Order(owner_id=owner.id, total_price=130)
        db.add(order)
        db.flush()
        assert order.id is not None
        db.add(OrderItem(order_id=order.id, product_id=product.id, quantity=0, unit_price=130))
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(Order)) == 0
        assert db.scalar(select(func.count()).select_from(OrderItem)) == 0

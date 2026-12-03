import pytest
from app.checkout import UnavailableProduct, create_order
from app.models import Order, OrderItem, Product, User
from app.order_input import OrderInput
from sqlalchemy import event, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session


def order_input(*ids):
    return OrderInput(items=[{"product_id": product, "quantity": 2} for product in ids])


@pytest.fixture
def checkout_ids(engine):
    with Session(engine) as db, db.begin():
        owner = User(login="checkout-customer", password_hash="unused", role="Customer")
        product = Product(name="Duck", description="", price=130, available=True)
        hidden = Product(name="Hidden", description="", price=50, available=False)
        db.add_all([owner, product, hidden])
        db.flush()
        return owner.id, product.id, hidden.id


def counts(engine):
    with Session(engine) as db:
        return (
            db.scalar(select(func.count()).select_from(Order)),
            db.scalar(select(func.count()).select_from(OrderItem)),
        )


def test_order_keeps_snapshot_when_catalog_changes(engine, checkout_ids):
    owner_id, product_id, _ = checkout_ids
    with Session(engine) as db, db.begin():
        old_id = create_order(db, owner_id, order_input(product_id)).id
    with Session(engine) as db, db.begin():
        db.get(Product, product_id).price = 170
    with Session(engine) as db, db.begin():
        new_order = create_order(db, owner_id, order_input(product_id))
        old_order = db.get(Order, old_id)
        assert old_order.owner_id == owner_id
        assert (old_order.items[0].unit_price, old_order.total_price) == (130, 260)
        assert (new_order.items[0].unit_price, new_order.total_price) == (170, 340)


def test_one_unavailable_product_prevents_the_entire_order(engine, checkout_ids):
    owner_id, product_id, hidden_id = checkout_ids
    with pytest.raises(UnavailableProduct), Session(engine) as db, db.begin():
        create_order(db, owner_id, order_input(product_id, hidden_id))
    assert counts(engine) == (0, 0)


def test_item_write_failure_rolls_back_order(engine, checkout_ids):
    owner_id, product_id, _ = checkout_ids
    appeared_before_item_write = []

    def fail_at_item_write(mapper, connection, item):
        appeared_before_item_write.append(
            connection.scalar(select(func.count()).select_from(Order))
        )
        raise IntegrityError("injected item write failure", None, ValueError("test"))

    event.listen(OrderItem, "before_insert", fail_at_item_write)
    try:
        with pytest.raises(IntegrityError), Session(engine) as db, db.begin():
            create_order(db, owner_id, order_input(product_id))
    finally:
        event.remove(OrderItem, "before_insert", fail_at_item_write)

    assert appeared_before_item_write == [1]
    assert counts(engine) == (0, 0)
    with Session(engine) as db, db.begin():
        create_order(db, owner_id, order_input(product_id))
    assert counts(engine) == (1, 1)

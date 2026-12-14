import pytest
from app.models import Order, OrderItem, Product, User
from sqlalchemy import func, select
from sqlalchemy.orm import Session


@pytest.fixture
def product_id(engine):
    with Session(engine) as db, db.begin():
        product = Product(name="Duck", description="", price=130, available=True)
        db.add(product)
        db.flush()
        return product.id


@pytest.mark.parametrize("field", ["owner_id", "ownerId", "user_id", "userId", "total_price", "totalPrice"])
def test_http_checkout_rejects_forged_fields_without_writes(client, identity, engine, product_id, field):
    owner = identity("buyer", "Customer")
    identity("other-buyer", "Customer")
    with Session(engine) as db:
        other_id = db.scalar(select(User.id).where(User.login == "other-buyer"))
    payload = {"items": [{"product_id": product_id, "quantity": 2}], field: other_id}
    assert client.post("/orders", headers=owner, json=payload).status_code == 422
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(Order)) == 0
        assert db.scalar(select(func.count()).select_from(OrderItem)) == 0

    payload.pop(field)
    response = client.post("/orders", headers=owner, json=payload)
    assert response.status_code == 201
    with Session(engine) as db:
        order = db.get(Order, response.json()["id"])
        buyer_id = db.scalar(select(User.id).where(User.login == "buyer"))
        assert (order.owner_id, order.total_price) == (buyer_id, 260)


def test_unknown_token_cannot_create_an_order(client, identity, engine, product_id):
    owner = identity("buyer", "Customer")
    payload = {"items": [{"product_id": product_id, "quantity": 1}]}
    unknown = {"Authorization": "Bearer " + "x" * 43}
    assert client.get("/orders", headers=unknown).status_code == 401
    assert client.post("/orders", headers=unknown, json=payload).status_code == 401
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(Order)) == 0
    assert client.post("/orders", headers=owner, json=payload).status_code == 201


def test_existing_token_loses_staff_rights_after_role_change(client, identity, engine, product_id):
    staff = identity("employee", "Employee")
    path = f"/products/{product_id}"
    assert client.put(path, headers=staff, json={"name": "Duck", "price": 170}).status_code == 200
    with Session(engine) as db, db.begin():
        user = db.scalar(select(User).where(User.login == "employee"))
        user.role = "Customer"

    assert client.put(path, headers=staff, json={"name": "Duck", "price": 1}).status_code == 403
    assert client.get("/staff/orders", headers=staff).status_code == 403
    with Session(engine) as db:
        assert db.get(Product, product_id).price == 170
    assert client.get("/orders", headers=staff).status_code == 200

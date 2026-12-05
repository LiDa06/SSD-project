from app.models import Order, Product, User
from sqlalchemy import select
from sqlalchemy.orm import Session


def test_queue_and_completion_require_staff_and_current_assignment(client, identity, engine):
    owner = identity("buyer", "Customer")
    first = identity("first", "Employee")
    second = identity("second", "Employee")
    with Session(engine) as db, db.begin():
        product = Product(name="Duck", description="", price=130, available=True)
        db.add(product)
        db.flush()
        product_id = product.id
    created = client.post(
        "/orders", headers=owner, json={"items": [{"product_id": product_id, "quantity": 1}]}
    )
    assert created.status_code == 201
    order_id = created.json()["id"]
    path = f"/staff/orders/{order_id}"

    assert client.get("/staff/orders", headers=owner).status_code == 403
    assert client.post(f"{path}/accept", headers=owner).status_code == 403
    assert client.post(f"{path}/complete", headers=owner).status_code == 403
    assert client.get("/staff/orders", headers=first).json()[0]["id"] == order_id
    assert client.post(f"{path}/accept", headers=first).status_code == 204
    assert client.get("/staff/orders", headers=second).json() == []
    assert client.post(f"{path}/complete", headers=second).status_code == 409
    with Session(engine) as db:
        order = db.get(Order, order_id)
        assigned = db.scalar(select(User.id).where(User.login == "first"))
        assert (order.status, order.employee_id) == ("Processing", assigned)
    assert client.post(f"{path}/complete", headers=first).status_code == 204
    with Session(engine) as db:
        assert db.get(Order, order_id).status == "Completed"

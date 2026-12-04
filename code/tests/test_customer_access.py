from app.models import Order, Product
from sqlalchemy.orm import Session


def test_only_owner_can_read_list_or_cancel(client, identity, engine):
    owner = identity("owner", "Customer")
    outsider = identity("outsider", "Customer")
    employee = identity("catalog", "Employee")
    product = client.post("/products", headers=employee, json={"name": "Duck", "price": 130})
    assert product.status_code == 201
    item = {"product_id": product.json()["id"], "quantity": 2}
    created = client.post("/orders", headers=owner, json={"items": [item]})
    assert created.status_code == 201
    order_id = created.json()["id"]
    path = f"/orders/{order_id}"

    assert client.get("/orders", headers=outsider).json() == []
    assert client.get(path, headers=outsider).status_code == 404
    assert client.post(f"{path}/cancel", headers=outsider).status_code == 409
    with Session(engine) as db:
        assert db.get(Order, order_id).status == "Created"

    assert client.get(path, headers=owner).json()["total_price"] == 260
    assert client.get("/orders", headers=owner).json()[0]["id"] == order_id
    assert client.post(f"{path}/cancel", headers=owner).status_code == 204


def test_catalog_write_depends_on_stored_role(client, identity, engine):
    worker = identity("catalog", "Employee")
    client_role = identity("buyer", "Customer")
    created = client.post("/products", headers=worker, json={"name": "Duck", "price": 130})
    assert created.status_code == 201
    product_id = created.json()["id"]
    path = f"/products/{product_id}"
    updated = {"name": "Duck", "price": 170, "available": False}
    assert client.put(path, headers=client_role, json=updated).status_code == 403
    assert client.put(path, json=updated).status_code == 401
    with Session(engine) as db:
        product = db.get(Product, product_id)
        assert (product.price, product.available) == (130, True)

    assert client.put(path, headers=worker, json=updated).status_code == 200
    assert client.get("/products").json() == []
    assert client.get("/products/management", headers=worker).json()[0]["id"] == product_id

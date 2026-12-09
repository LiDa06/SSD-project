from http.client import HTTPConnection
from json import dumps, loads
from os import environ
from secrets import token_urlsafe
from uuid import uuid4


def record(*, through_zap: bool = False) -> dict:
    connection = HTTPConnection("127.0.0.1", 18090 if through_zap else 8000, timeout=15)
    base = "http://api:8000" if through_zap else ""
    results = []

    def request(method, path, status, *, route=None, data=None, token=None):
        headers = {}
        if data is not None:
            headers["Content-Type"] = "application/json"
        if token is not None:
            headers["Authorization"] = f"Bearer {token}"
        connection.request(method, base + path, dumps(data) if data is not None else None, headers)
        response = connection.getresponse()
        payload = response.read()
        label = route or path
        results.append(
            {
                "method": method,
                "route": label,
                "status": response.status,
                "authenticated": token is not None,
                "content_type": response.getheader("Content-Type"),
                "cache_control": response.getheader("Cache-Control"),
                "content_type_options": response.getheader("X-Content-Type-Options"),
            }
        )
        if response.status != status:
            raise RuntimeError(f"{method} {label}: expected {status}, got {response.status}")
        return loads(payload) if payload else None

    try:
        for path in ("/health", "/openapi.json"):
            request("GET", path, 200)
        worker = request(
            "POST",
            "/sessions",
            200,
            data={
                "login": environ["STAND_EMPLOYEE_LOGIN"],
                "password": environ["STAND_EMPLOYEE_PASSWORD"],
            },
        )["access_token"]
        account = {"login": f"review-{uuid4().hex}", "password": token_urlsafe(24)}
        request("POST", "/accounts", 201, data=account)
        buyer = request("POST", "/sessions", 200, data=account)["access_token"]
        product = request(
            "POST", "/products", 201, data={"name": "Учебный товар", "price": 130}, token=worker
        )
        request("GET", "/products", 200)
        request("GET", "/products/management", 200, token=worker)
        order = request(
            "POST",
            "/orders",
            201,
            data={"items": [{"product_id": product["id"], "quantity": 2}]},
            token=buyer,
        )
        order_id = order["id"]
        request("GET", "/orders", 200, token=buyer)
        request("GET", "/staff/orders", 200, token=worker)
        for action in ("accept", "complete"):
            request(
                "POST", f"/staff/orders/{order_id}/{action}", 204,
                route=f"/staff/orders/{{order_id}}/{action}", token=worker,
            )
        finished = request(
            "GET", f"/orders/{order_id}", 200, route="/orders/{order_id}", token=buyer
        )
        if finished["status"] != "Completed" or finished["total_price"] != 260:
            raise RuntimeError("The completed order did not retain the expected state and amount")

        request(
            "PUT", f"/products/{product['id']}", 200, route="/products/{product_id}",
            data={"name": "Учебный товар", "price": 170}, token=worker,
        )
        saved = request(
            "GET", f"/orders/{order_id}", 200, route="/orders/{order_id}", token=buyer
        )
        if saved["total_price"] != finished["total_price"]:
            raise RuntimeError("The completed order changed after a catalog update")

        next_order = request(
            "POST",
            "/orders",
            201,
            data={"items": [{"product_id": product["id"], "quantity": 1}]},
            token=buyer,
        )
        request(
            "POST", f"/orders/{next_order['id']}/cancel", 204,
            route="/orders/{order_id}/cancel", token=buyer,
        )
        return {"responses": results, "completed_total_price": finished["total_price"]}
    finally:
        connection.close()


if __name__ == "__main__":
    print(dumps(record(), indent=2))

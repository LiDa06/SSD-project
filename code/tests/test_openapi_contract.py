from app.main import app


def test_published_contract_marks_protected_operations():
    protected = {
        "/orders": {"get", "post"},
        "/orders/{order_id}": {"get"},
        "/orders/{order_id}/cancel": {"post"},
        "/products": {"post"},
        "/products/{product_id}": {"put"},
        "/products/management": {"get"},
        "/staff/orders": {"get"},
        "/staff/orders/{order_id}/accept": {"post"},
        "/staff/orders/{order_id}/complete": {"post"},
    }
    paths = app.openapi()["paths"]
    published = {
        (path, method)
        for path, operations in paths.items()
        for method, operation in operations.items()
        if operation.get("security")
    }
    expected = {(path, method) for path, methods in protected.items() for method in methods}
    assert published == expected
    for path, method in expected:
        assert paths[path][method]["security"] == [{"HTTPBearer": []}]

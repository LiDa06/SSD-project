from http.client import HTTPConnection
from json import dumps, loads


def check_stack() -> dict:
    connection = HTTPConnection("127.0.0.1", 8000, timeout=5)
    results = {}
    try:
        for path in ("/health", "/products", "/openapi.json"):
            connection.request("GET", path)
            response = connection.getresponse()
            body = loads(response.read())
            if response.status != 200:
                raise RuntimeError(f"{path}: HTTP {response.status}")
            results[path] = {"status": response.status}
            if path == "/health" and body != {"status": "ok", "database": "ok"}:
                raise RuntimeError("The database is not ready")
            if path == "/products" and not isinstance(body, list):
                raise RuntimeError("The catalog did not return a list")
            if path == "/openapi.json":
                if "/orders" not in body["paths"] or "/staff/orders" not in body["paths"]:
                    raise RuntimeError("The API does not expose the expected routes")
                results[path]["routes"] = sorted(body["paths"])
        return results
    finally:
        connection.close()


if __name__ == "__main__":
    print(dumps(check_stack(), indent=2))

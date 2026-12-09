def test_api_responses_instruct_browsers_to_keep_the_declared_type(client):
    for path, status in (("/openapi.json", 200), ("/orders", 401)):
        response = client.get(path)
        assert response.status_code == status
        assert response.headers["content-type"] == "application/json"
        assert response.headers["x-content-type-options"] == "nosniff"

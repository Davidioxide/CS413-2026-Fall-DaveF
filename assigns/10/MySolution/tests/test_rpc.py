def test_rpc_health_is_public(client):
    response = client.post(
        "/rpc",
        json={"jsonrpc": "2.0", "method": "service.health", "params": {}, "id": 1},
    )
    assert response.status_code == 200
    assert response.get_json()["result"]["status"] == "ok"


def test_rpc_rejects_invalid_params_without_database_access(client):
    response = client.post(
        "/rpc",
        json={"jsonrpc": "2.0", "method": "lambda.typecheck", "params": {}, "id": 2},
    )
    assert response.status_code == 200
    assert response.get_json()["error"]["code"] == -32602


def test_rpc_rejects_unknown_methods(client):
    response = client.post(
        "/rpc",
        json={"jsonrpc": "2.0", "method": "not.a.method", "params": {}, "id": 3},
    )
    assert response.get_json()["error"]["code"] == -32601

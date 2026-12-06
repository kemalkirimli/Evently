def test_index_loads(client):
    assert client.get("/").status_code == 200

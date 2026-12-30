from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

from fastapi.testclient import TestClient
from app import app, connect


def sign_in(client, role):
    assert client.post("/api/login", json={"name": role, "password": role+"-demo"}).status_code == 200


def test_permissions():
    with TestClient(app) as client:
        assert client.get("/api/items").status_code == 401
        assert client.post("/api/login", json={"name":"manager","password":"wrong"}).status_code == 401
        sign_in(client, "clerk")
        assert client.get("/api/report").status_code == 403
        assert client.post("/api/orders", json={"sku":"DE-01","qty":0}).status_code == 422
        client.post("/api/logout")
        assert client.get("/api/me").status_code == 401


def test_last_unit():
    sku = str(uuid4())
    with TestClient(app) as client:
        sign_in(client, "manager")
        before = client.get("/api/report").json()
        with connect() as db:
            db.execute("INSERT INTO items VALUES (%s,'Fixture',1,250)", (sku,))
        try:
            def buy(_):
                return client.post("/api/orders", json={"sku":sku,"qty":1}).status_code

            with ThreadPoolExecutor(2) as pool:
                assert sorted(pool.map(buy, range(2))) == [201,409]
            assert client.get("/api/items?q="+sku).json()[0]["stock"] == 0
            assert client.get("/api/report").json()["revenue"] == before["revenue"]+250
        finally:
            with connect() as db:
                db.execute("DELETE FROM orders WHERE sku=%s", (sku,))
                db.execute("DELETE FROM items WHERE sku=%s", (sku,))

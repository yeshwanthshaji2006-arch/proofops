from fastapi.testclient import TestClient

from demo_app.app import app, apply_discount

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_products_listed():
    names = [p["name"] for p in client.get("/products").json()]
    assert "ESP32 Dev Board" in names


def test_every_product_has_numeric_price():
    for p in client.get("/products").json():
        assert isinstance(p["price"], (int, float))


def test_cart_subtotal():
    r = client.post("/cart", json={"items": [{"product_id": 1, "qty": 2}]})
    assert r.json()["subtotal"] == 4998.0


def test_cart_unknown_product():
    r = client.post("/cart", json={"items": [{"product_id": 99}]})
    assert r.status_code == 404


def test_cart_all_products():
    items = [{"product_id": p["id"]} for p in client.get("/products").json()]
    assert client.post("/cart", json={"items": items}).status_code == 200


def test_checkout_without_discount():
    r = client.post("/checkout", json={"items": [{"product_id": 3}]})
    assert r.status_code == 200
    assert r.json()["total"] == 647.82


def test_checkout_with_discount():
    r = client.post("/checkout", json={"items": [{"product_id": 3}], "discount": 0.1})
    assert r.status_code == 200
    assert r.json()["total"] == 583.04


def test_apply_discount_none():
    assert apply_discount(100.0, None) == 100.0


def test_apply_discount_value():
    assert apply_discount(100.0, 0.25) == 75.0


def test_payment_id_format():
    r = client.post("/checkout", json={"items": [{"product_id": 2}]})
    assert r.json()["payment_id"].startswith("PAY-")

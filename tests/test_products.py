import json
from pathlib import Path
from fastapi.testclient import TestClient

from backend.main import app, load_all_products

client = TestClient(app)


def test_classic_and_hazelnut_products_loaded():
    products = load_all_products()
    ids = {p["id"] for p in products}
    assert "classic-cold-brew" in ids
    assert "hazelnut-cold-brew" in ids

    classic = next(p for p in products if p["id"] == "classic-cold-brew")
    assert classic["price"] == 540
    assert classic["mrp"] == 600
    assert classic["pack_size"] == "200 ml × 6 pack"
    assert len(classic["benefits"]) == 3
    assert len(classic["faqs"]) == 4


def test_api_products_endpoints():
    resp = client.get("/api/products")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["products"]) >= 2

    resp_classic = client.get("/api/products/classic-cold-brew")
    assert resp_classic.status_code == 200
    assert resp_classic.json()["price"] == 540

    resp_hazel = client.get("/api/products/hazelnut-cold-brew")
    assert resp_hazel.status_code == 200
    assert resp_hazel.json()["id"] == "hazelnut-cold-brew"


def test_missing_product_returns_404():
    resp = client.get("/api/products/non-existent-coffee")
    assert resp.status_code == 404


def test_invalid_product_json_handled_safely(tmp_path, monkeypatch):
    bad_file = tmp_path / "broken.json"
    bad_file.write_text("{bad json", encoding="utf-8")
    good_file = tmp_path / "good.json"
    good_file.write_text(json.dumps({"id": "sample", "name": "Sample"}), encoding="utf-8")

    monkeypatch.setattr("backend.main.PRODUCTS_DIR", Path(tmp_path))
    products = load_all_products()
    assert len(products) == 1
    assert products[0]["id"] == "sample"

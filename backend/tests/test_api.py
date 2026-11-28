def test_low_stock_lists_seeded_items(client):
    names = {i["product_name"] for i in client.get("/api/retailer/inventory/low-stock").json()}
    assert "Parle-G Biscuit 250g" in names
    assert "Tata Salt 1kg" in names
    assert "Britannia Good Day 200g" not in names


def test_inventory_flags_low_stock(client):
    items = client.get("/api/retailer/inventory").json()
    parle = next(i for i in items if i["product_name"].startswith("Parle-G"))
    assert parle["is_low_stock"] is True
    assert len(items) == 20


def test_supplier_search_sorted_cheapest_first(client):
    results = client.get("/api/retailer/suppliers/search", params={"query": "Parle", "quantity": 20}).json()
    assert [r["supplier_name"] for r in results] == ["ABC Distributors", "XYZ Wholesale"]
    assert results[0]["wholesale_price"] < results[1]["wholesale_price"]
    assert all(r["can_fulfill_quantity"] for r in results)


def test_search_respects_minimum_order_quantity(client):
    results = client.get("/api/retailer/suppliers/search", params={"query": "Parle", "quantity": 7}).json()
    by_name = {r["supplier_name"]: r for r in results}
    assert by_name["ABC Distributors"]["can_fulfill_quantity"] is False  # MOQ 10
    assert by_name["XYZ Wholesale"]["can_fulfill_quantity"] is True  # MOQ 5


def test_search_unknown_product_returns_empty(client):
    assert client.get("/api/retailer/suppliers/search", params={"query": "nonexistent"}).json() == []


def test_quote_flow_retailer_to_supplier_and_back(client):
    created = client.post(
        "/api/retailer/quote-requests",
        json={"retailer_id": 1, "product_id": 1, "requested_quantity": 50},
    ).json()
    request_id = created["request_id"]

    requests = client.get("/api/supplier/quote-requests", params={"supplier_id": 1}).json()
    assert [r["request_id"] for r in requests] == [request_id]
    assert requests[0]["status"] == "OPEN"

    resp = client.post(
        f"/api/supplier/quote-requests/{request_id}/quote",
        json={"supplier_id": 1, "offered_price_per_unit": 4.8, "min_order_quantity": 10},
    )
    assert resp.status_code == 200

    quotes = client.get("/api/retailer/quotes").json()
    assert quotes[0]["offered_price_per_unit"] == 4.8
    assert quotes[0]["supplier_name"] == "ABC Distributors"
    status = client.get("/api/supplier/quote-requests", params={"supplier_id": 1}).json()[0]["status"]
    assert status == "RESPONDED"


def test_targeted_request_hidden_from_other_suppliers(client):
    client.post(
        "/api/retailer/quote-requests",
        json={"retailer_id": 1, "product_id": 1, "requested_quantity": 10, "target_supplier_id": 2},
    )
    assert client.get("/api/supplier/quote-requests", params={"supplier_id": 1}).json() == []
    assert len(client.get("/api/supplier/quote-requests", params={"supplier_id": 2}).json()) == 1


def test_update_catalog_item_changes_only_given_fields(client):
    before = client.get("/api/supplier/catalog", params={"supplier_id": 1}).json()[0]
    resp = client.patch(f"/api/supplier/catalog/{before['item_id']}", json={"wholesale_price": 9.9})
    assert resp.status_code == 200
    after = client.get("/api/supplier/catalog", params={"supplier_id": 1}).json()[0]
    assert after["wholesale_price"] == 9.9
    assert after["available_stock"] == before["available_stock"]


def test_unknown_ids_return_404(client):
    assert client.patch("/api/supplier/catalog/9999", json={"wholesale_price": 1}).status_code == 404
    resp = client.post(
        "/api/supplier/quote-requests/9999/quote",
        json={"supplier_id": 1, "offered_price_per_unit": 1.0},
    )
    assert resp.status_code == 404

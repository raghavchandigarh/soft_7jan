from fastapi.testclient import TestClient
from main import app 

client = TestClient(app)

def test_full_sale_scenario():
    # 1. Start a Sale (FR6.1)
    # Corrected URL: added /api/v1
    response = client.post("/api/v1/sales/")
    assert response.status_code == 201
    sale_id = response.json()["id"]
    assert response.json()["status"] == "OPEN"

    # 2. Add a Product (FR6.2)
    product_barcode = "123456789012" # Milk
    response = client.post(f"/api/v1/sales/{sale_id}/items?barcode={product_barcode}&amount=2")
    assert response.status_code == 201

    # 3. Check the sale details
    response = client.get(f"/api/v1/sales/{sale_id}")
    data = response.json()
    assert len(data["lines"]) == 1
    assert data["lines"][0]["product_barcode"] == product_barcode
    assert data["lines"][0]["total_price"] == 21.0

    # 4. Close the Sale (FR6.10)
    response = client.patch(f"/api/v1/sales/{sale_id}/close")
    assert response.status_code == 200
    
    # Verify it is PENDING
    response = client.get(f"/api/v1/sales/{sale_id}")
    assert response.json()["status"] == "PENDING"

    # 5. Pay for the Sale (FR6.11 / FR7)
    response = client.patch(f"/api/v1/sales/{sale_id}/pay?cash_amount=25.0")
    assert response.status_code == 200
    assert response.json()["change"] == 4.0

    # 6. Check final status
    response = client.get(f"/api/v1/sales/{sale_id}")
    assert response.json()["status"] == "PAID"
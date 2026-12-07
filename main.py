from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Cloud E-Commerce Inventory API")

VALID_TOKEN = "Bearer secret-mtech-token-2026"

# Stateful in-memory warehouse database
inventory = {
    1: {"id": 1, "name": "Flagship Smartphone", "stock": 10, "price": 499.99}
}


class OrderRequest(BaseModel):
    product_id: int
    quantity: int


def verify_token(authorization: str | None):
    if authorization != VALID_TOKEN:
        raise HTTPException(status_code=401, detail="Unauthorized: Missing or invalid token")


@app.get("/products")
def get_products(authorization: str | None = Header(default=None)):
    verify_token(authorization)
    return list(inventory.values())


@app.post("/orders", status_code=201)
def create_order(order: OrderRequest, authorization: str | None = Header(default=None)):
    verify_token(authorization)
    product = inventory.get(order.product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    if order.quantity <= 0:
        raise HTTPException(status_code=400, detail="Quantity must be greater than zero")
    if order.quantity > product["stock"]:
        raise HTTPException(status_code=400, detail="Insufficient stock available")

    product["stock"] -= order.quantity
    return {
        "message": "Order confirmed",
        "product_id": order.product_id,
        "ordered_quantity": order.quantity,
        "remaining_stock": product["stock"],
    }


@app.post("/reset")
def reset_inventory(authorization: str | None = Header(default=None)):
    verify_token(authorization)
    inventory[1]["stock"] = 10
    return {"message": "Inventory reset to 10", "stock": inventory[1]["stock"]}
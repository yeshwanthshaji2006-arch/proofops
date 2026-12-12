"""Demo online shop: the 'production' service ProofOps protects."""
import json
import logging
from pathlib import Path

import yaml
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

BASE = Path(__file__).parent
log = logging.getLogger("shop")


def load_config() -> dict:
    return yaml.safe_load((BASE / "config.yaml").read_text())


def load_products() -> dict:
    return {p["id"]: p for p in json.loads((BASE / "products.json").read_text())}


def payment_service_charge(amount: float) -> str:
    """Stand-in for an external payment provider."""
    state = BASE / "env_state.json"
    if state.exists() and json.loads(state.read_text()).get("payment_down"):
        raise TimeoutError("payment service did not respond within 5s")
    return f"PAY-{int(amount * 100)}"


def apply_discount(subtotal: float, discount):
    if discount is None:
        return subtotal
    return round(subtotal * (1 - discount), 2)


class Item(BaseModel):
    product_id: int
    qty: int = 1


class Order(BaseModel):
    items: list[Item]
    discount: float | None = None


app = FastAPI(title="Demo Shop")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/products")
def products():
    return list(load_products().values())


def cart_total(items: list[Item]) -> float:
    catalog = load_products()
    total = 0.0
    for it in items:
        if it.product_id not in catalog:
            raise HTTPException(404, f"product {it.product_id} not found")
        total += catalog[it.product_id]["price"] * it.qty
    return round(total, 2)


@app.post("/cart")
def cart(order: Order):
    return {"subtotal": cart_total(order.items)}


@app.post("/checkout")
def checkout(order: Order):
    cfg = load_config()
    subtotal = apply_discount(cart_total(order.items), order.discount)
    total = round(subtotal * (1 + cfg["tax_rate"]), 2)
    payment_id = payment_service_charge(total)
    return {"total": total, "payment_id": payment_id}

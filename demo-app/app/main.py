"""Demo shop: the system under test.

Faults can be switched on at runtime so the triage system has failures
whose cause is known in advance (fault injection).
"""
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI(title="demo-app")

FAULTS = {"pricing_500": False, "cart_empty": False, "slow_user": False}

ITEMS = [{"sku": "A1", "name": "Keyboard", "qty": 1}, {"sku": "B2", "name": "Mouse", "qty": 2}]
PRICES = {"A1": 49.0, "B2": 19.5}


class FaultUpdate(BaseModel):
    pricing_500: bool | None = None
    cart_empty: bool | None = None
    slow_user: bool | None = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/__faults")
def get_faults():
    return FAULTS


@app.post("/__faults")
def set_faults(update: FaultUpdate):
    for key, value in update.model_dump(exclude_none=True).items():
        FAULTS[key] = value
    return FAULTS


@app.post("/__faults/reset")
def reset_faults():
    for key in FAULTS:
        FAULTS[key] = False
    return FAULTS


@app.get("/api/user")
async def user():
    if FAULTS["slow_user"]:
        import asyncio
        await asyncio.sleep(3)
    return {"id": "u1", "name": "Dana"}


@app.get("/api/cart")
def cart():
    return {"items": [] if FAULTS["cart_empty"] else ITEMS}


@app.get("/api/pricing")
def pricing():
    if FAULTS["pricing_500"]:
        raise HTTPException(status_code=500, detail="pricing service error")
    return {"currency": "USD", "prices": PRICES}


PAGE = """<!doctype html>
<html><head><meta charset="utf-8"><title>Demo shop</title></head>
<body>
  <h1>Checkout</h1>
  <p id="greeting">Loading...</p>
  <ul id="items"></ul>
  <p>Total: <span id="total">...</span></p>
  <p id="error" style="color:red"></p>
<script>
async function load() {
  try {
    const user = await (await fetch('/api/user')).json();
    document.getElementById('greeting').textContent = 'Hello, ' + user.name;
    const cart = await (await fetch('/api/cart')).json();
    const list = document.getElementById('items');
    cart.items.forEach(i => {
      const li = document.createElement('li');
      li.textContent = i.name + ' x' + i.qty;
      li.setAttribute('data-sku', i.sku);
      list.appendChild(li);
    });
    const res = await fetch('/api/pricing');
    if (!res.ok) throw new Error('pricing failed: ' + res.status);
    const pricing = await res.json();
    const total = cart.items.reduce((s, i) => s + pricing.prices[i.sku] * i.qty, 0);
    document.getElementById('total').textContent = '$' + total.toFixed(2);
  } catch (e) {
    document.getElementById('error').textContent = e.message;
  }
}
load();
</script>
</body></html>"""


@app.get("/", response_class=HTMLResponse)
def index():
    return PAGE

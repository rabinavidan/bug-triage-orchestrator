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
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Demo shop - checkout</title>
<style>
  :root { --bg:#f6f7fb; --card:#fff; --fg:#0f172a; --muted:#64748b; --line:#e2e8f0; --acc:#2563eb; --bad:#dc2626; --ok:#16a34a; --warn:#d97706; }
  * { box-sizing:border-box; }
  body { margin:0; font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif; background:var(--bg); color:var(--fg); }
  header { background:#0f172a; color:#fff; padding:14px 28px; display:flex; justify-content:space-between; align-items:center; }
  header b { font-size:17px; }
  #greeting { color:#cbd5e1; }
  .wrap { max-width:960px; margin:28px auto; padding:0 20px; display:grid; grid-template-columns:1fr 300px; gap:20px; }
  .card { background:var(--card); border:1px solid var(--line); border-radius:14px; padding:20px 22px; }
  h1 { font-size:22px; margin:0 0 14px; }
  h2 { font-size:15px; margin:0 0 4px; }
  #items { list-style:none; padding:0; margin:0; }
  #items li { display:flex; justify-content:space-between; padding:12px 0; border-bottom:1px solid var(--line); }
  #items li .qty { color:var(--muted); }
  .empty { color:var(--muted); padding:12px 0; }
  .total { display:flex; justify-content:space-between; font-size:18px; font-weight:600; margin-top:14px; }
  #error { color:var(--bad); background:#fef2f2; border:1px solid #fecaca; border-radius:8px; padding:10px 12px; margin-top:14px; }
  #error:empty { display:none; }
  button.pay { width:100%; margin-top:16px; padding:12px; border:0; border-radius:10px; background:var(--acc); color:#fff; font-size:15px; font-weight:600; cursor:pointer; }
  button.pay:disabled { background:#94a3b8; cursor:not-allowed; }
  .lab p { color:var(--muted); font-size:13px; margin:0 0 12px; }
  .fault { display:flex; justify-content:space-between; align-items:center; padding:10px 0; border-bottom:1px solid var(--line); }
  .fault small { display:block; color:var(--muted); }
  .switch { position:relative; width:40px; height:22px; flex:none; }
  .switch input { opacity:0; width:0; height:0; }
  .slider { position:absolute; inset:0; background:#cbd5e1; border-radius:22px; cursor:pointer; transition:.15s; }
  .slider:before { content:""; position:absolute; width:16px; height:16px; left:3px; top:3px; background:#fff; border-radius:50%; transition:.15s; }
  .switch input:checked + .slider { background:var(--bad); }
  .switch input:checked + .slider:before { transform:translateX(18px); }
  .lab button { margin-top:12px; width:100%; padding:8px; border:1px solid var(--line); background:#fff; border-radius:8px; cursor:pointer; }
  @media (max-width:760px) { .wrap { grid-template-columns:1fr; } }
</style></head>
<body>
<header><b>Demo shop</b><span id="greeting">Loading...</span></header>
<div class="wrap">
  <main class="card">
    <h1>Checkout</h1>
    <ul id="items"></ul>
    <div class="total"><span>Total</span><span id="total">...</span></div>
    <p id="error"></p>
    <button class="pay" id="pay" disabled>Pay</button>
  </main>
  <aside class="card lab">
    <h2>Fault lab</h2>
    <p>Inject a known fault, then rerun the tests. Each fault has a cause we know in advance.</p>
    <div id="faults"></div>
    <button id="reset">Reset all faults</button>
  </aside>
</div>
<script>
const FAULT_INFO = {
  pricing_500: '/api/pricing returns 500',
  cart_empty: '/api/cart returns no items',
  slow_user: '/api/user takes 3 seconds'
};
async function load() {
  const list = document.getElementById('items');
  list.innerHTML = '';
  document.getElementById('total').textContent = '...';
  document.getElementById('error').textContent = '';
  document.getElementById('pay').disabled = true;
  try {
    const user = await (await fetch('/api/user')).json();
    document.getElementById('greeting').textContent = 'Hello, ' + user.name;
    const cart = await (await fetch('/api/cart')).json();
    cart.items.forEach(i => {
      const li = document.createElement('li');
      li.setAttribute('data-sku', i.sku);
      const name = document.createElement('span'); name.textContent = i.name;
      const qty = document.createElement('span'); qty.className = 'qty'; qty.textContent = 'x' + i.qty;
      li.append(name, qty);
      list.appendChild(li);
    });
    if (!cart.items.length) {
      const empty = document.createElement('div'); empty.className = 'empty'; empty.textContent = 'Your cart is empty';
      list.after(empty);
    }
    const res = await fetch('/api/pricing');
    if (!res.ok) throw new Error('pricing failed: ' + res.status);
    const pricing = await res.json();
    const total = cart.items.reduce((s, i) => s + pricing.prices[i.sku] * i.qty, 0);
    document.getElementById('total').textContent = '$' + total.toFixed(2);
    document.getElementById('pay').disabled = !cart.items.length;
  } catch (e) {
    document.getElementById('error').textContent = e.message;
  }
}
async function loadFaults() {
  const state = await (await fetch('/__faults')).json();
  const box = document.getElementById('faults');
  box.innerHTML = '';
  Object.keys(FAULT_INFO).forEach(key => {
    const row = document.createElement('div'); row.className = 'fault';
    const text = document.createElement('div');
    const code = document.createElement('code'); code.textContent = key;
    const small = document.createElement('small'); small.textContent = FAULT_INFO[key];
    text.append(code, small);
    const label = document.createElement('label'); label.className = 'switch';
    const input = document.createElement('input'); input.type = 'checkbox'; input.checked = !!state[key];
    input.setAttribute('aria-label', key);
    input.addEventListener('change', async () => {
      await fetch('/__faults', {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify({[key]: input.checked})});
      document.querySelectorAll('.empty').forEach(e => e.remove());
      load();
    });
    const slider = document.createElement('span'); slider.className = 'slider';
    label.append(input, slider);
    row.append(text, label);
    box.appendChild(row);
  });
}
document.getElementById('reset').addEventListener('click', async () => {
  await fetch('/__faults/reset', {method: 'POST'});
  document.querySelectorAll('.empty').forEach(e => e.remove());
  await loadFaults(); load();
});
loadFaults();
load();
</script>
</body></html>"""


@app.get("/", response_class=HTMLResponse)
def index():
    return PAGE

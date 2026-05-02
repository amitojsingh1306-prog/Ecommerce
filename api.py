import sys
import json
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from cart_agent import run_cart_agent

app = FastAPI()

# Allow your HTML frontend to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # lock this down to your domain in production
    allow_methods=["*"],
    allow_headers=["*"],
)

CART_FILE = Path(__file__).parent.parent / "cart.json"


class CartRequest(BaseModel):
    user_id: str
    message: str


@app.post("/agent/cart")
async def cart_endpoint(req: CartRequest):
    result = await run_cart_agent(req.user_id, req.message)
    return {"reply": result}


@app.get("/cart")
async def get_cart(user_id: str = "user_42"):
    if not CART_FILE.exists():
        return []
    try:
        content = CART_FILE.read_text().strip()
        if not content:
            return []
        cart = json.loads(content)
        return [item for item in cart if item.get("user_id") == user_id]
    except:
        return []

@app.post("/cart/remove")
async def remove_from_cart(body: dict):
    user_id = body.get("user_id")
    product_id = body.get("product_id")
    if not CART_FILE.exists():
        return {"error": "No cart found"}
    cart = json.loads(CART_FILE.read_text())
    cart = [i for i in cart if not (i["user_id"] == user_id and i["product_id"] == product_id)]
    CART_FILE.write_text(json.dumps(cart, indent=2))
    return {"status": "removed"}

# ── Run with: uvicorn agents.api:app --reload --port 8000 ──
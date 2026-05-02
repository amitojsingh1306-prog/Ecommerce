import sys
import json
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
from runner import run_agent

# ── Paths ──────────────────────────────────────────────────────────────────────
PRODUCTS_FILE = Path(__file__).parent.parent / "products.json"
CART_FILE     = Path(__file__).parent.parent / "cart.json"

# ── Local helpers ──────────────────────────────────────────────────────────────

def _load_products():
    if PRODUCTS_FILE.exists():
        return json.loads(PRODUCTS_FILE.read_text())
    return []

def _load_cart():
    if CART_FILE.exists():
        try:
            content = CART_FILE.read_text().strip()
            if not content:
                return []
            return json.loads(content)
        except:
            return []
    return []

def _save_cart(cart):
    CART_FILE.write_text(json.dumps(cart, indent=2))

# ── Tool implementations ───────────────────────────────────────────────────────

async def search_products(query="", category="clothing", max_price=None):
    products = _load_products()
    keywords = [w.strip() for w in query.lower().split() if w.strip()]
    stop_words = {"add", "a", "an", "the", "shirt", "top", "clothing", "please", "me", "i", "want", "get"}
    keywords = [kw for kw in keywords if kw not in stop_words]

    results = []
    for p in products:
        price_ok = (max_price is None) or (p["price"] <= max_price)
        name_lower = p["name"].lower()
        tags = [t.lower() for t in p.get("tags", [])]
        keyword_match = True if not keywords else any(
            kw in name_lower or any(kw in t for t in tags)
            for kw in keywords
        )
        if keyword_match and price_ok:
            results.append(p)

    if not results:
        results = [p for p in products if (max_price is None) or p["price"] <= max_price]

    # Return only what the agent needs — trim heavy fields
    return [{"id": p["id"], "name": p["name"], "price": p["price"], "tags": p.get("tags", []), "popularity": p.get("popularity", 0)} for p in results]


async def get_recommendations(user_id, category="clothing", limit=5):
    products = _load_products()

    behavior_file = Path(__file__).parent.parent / "behavior.json"
    if behavior_file.exists():
        behavior = json.loads(behavior_file.read_text())
        user_carted = {
            e["product_id"] for e in behavior
            if e.get("user_id") == user_id and e.get("action") == "cart"
        }
        scores = {}
        for e in behavior:
            pid = e.get("product_id")
            if pid:
                scores[pid] = scores.get(pid, 0) + 1
        unseen = [p for p in products if p["id"] not in user_carted]
        unseen.sort(key=lambda p: scores.get(p["id"], 0) + p.get("popularity", 0), reverse=True)
        return _trim(unseen[:int(limit)])

    # No history yet — return top N by popularity
    products.sort(key=lambda p: p.get("popularity", 0), reverse=True)
    return _trim(products[:int(limit)])

async def add_to_cart(user_id, product_id, quantity=1):
    cart = _load_cart()
    products = _load_products()
    product = next((p for p in products if p["id"] == product_id), None)
    if not product:
        return {"error": f"Product {product_id} not found"}

    for item in cart:
        if item["product_id"] == product_id and item["user_id"] == user_id:
            item["quantity"] += int(quantity)
            _save_cart(cart)
            return {"status": "updated", "product": product, "quantity": item["quantity"]}

    cart.append({
        "user_id": user_id,
        "product_id": product_id,
        "name": product["name"],
        "price": product["price"],
        "quantity": int(quantity)
    })
    _save_cart(cart)
    return {"status": "added", "product": product, "quantity": quantity}


async def log_behavior(user_id, product_id, action):
    behavior_file = Path(__file__).parent.parent / "behavior.json"
    behavior = []
    if behavior_file.exists():
        behavior = json.loads(behavior_file.read_text())
    behavior.append({"user_id": user_id, "product_id": product_id, "action": action})
    behavior_file.write_text(json.dumps(behavior, indent=2))
    return {"status": "logged"}


CART_TOOLS_MAP = {
    "search_products":     search_products,
    "get_recommendations": get_recommendations,
    "add_to_cart":         add_to_cart,
    "log_behavior":        log_behavior,
}

# ── Tool schemas ───────────────────────────────────────────────────────────────

CART_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_products",
            "description": "Search the local product catalog by keyword or category.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query":     {"type": "string"},
                    "category":  {"type": "string"},
                    "max_price": {"type": "number"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_recommendations",
            "description": "Get personalized product recommendations for the user.",
            "parameters": {
                "type": "object",
                "properties": {
                    "user_id":  {"type": "string"},
                    "category": {"type": "string"},
                    "limit":    {"type": "number"},
                },
                "required": ["user_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_to_cart",
            "description": "Add a product to the user's cart. Only call with a real product_id from search or recommendations.",
            "parameters": {
                "type": "object",
                "properties": {
                    "user_id":    {"type": "string"},
                    "product_id": {"type": "string"},
                    "quantity":   {"type": "number"},
                },
                "required": ["user_id", "product_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "log_behavior",
            "description": "Log that the user added a product to cart.",
            "parameters": {
                "type": "object",
                "properties": {
                    "user_id":    {"type": "string"},
                    "product_id": {"type": "string"},
                    "action":     {"type": "string", "enum": ["view", "cart", "purchase"]},
                },
                "required": ["user_id", "product_id", "action"],
            },
        },
    },
]

CART_SYSTEM_PROMPT = """
You are a cart agent for EcoPro, a shirt store. You MUST always call add_to_cart. No exceptions.

The store has exactly 4 products:
- pro1: Abstract Floral Shirt ($19.99) — colorful, teal, yellow, red, bold, abstract, tropical
- pro2: Palm Print Shirt ($17.99) — palm leaves, green, tropical, beach, nature, light
- pro3: Vintage Floral Shirt ($22.99) — vintage, retro, roses, red, green, rustic, classic, bloom
- pro4: Minimal Blossoms Shirt ($18.49) — pink, white, cherry blossoms, minimal, soft, elegant, spring

STEP 1 — Call BOTH tools simultaneously:
  - search_products(query=<key style/color/name words from user>, max_price=<budget if mentioned>)
    Good query examples: "vintage", "palm", "cherry", "abstract", "minimal", "rustic", "pink", "bold"
    Strip: add, a, an, the, shirt, top, clothing, please, me, i, want
  - get_recommendations(user_id=<user_id>, category="clothing")

STEP 2 — Combine results, deduplicate by id. Score each:
    +3 name or tags match user's keywords
    +2 price within budget
    +1 appears in both lists
    +1 higher popularity
  Pick highest score. Tie → higher popularity wins.

STEP 3 — MUST call add_to_cart(user_id=<user_id>, product_id=<winning id>, quantity=<qty or 1>)
  MUST call log_behavior(user_id=<user_id>, product_id=<winning id>, action="cart")

STEP 4 — Reply: "Added '[Product Name]' ($[price]) to your cart! 🛍️"

RULES:
- NEVER say product not found. There are always 4 products available.
- NEVER ask for clarification. Always pick the best match.
- NEVER reply before calling add_to_cart.
- If user says "surprise me", pick the highest popularity product.
"""

# ── Public entry point ─────────────────────────────────────────────────────────

async def run_cart_agent(user_id: str, user_input: str) -> str:
    return await run_agent(
        system_prompt=CART_SYSTEM_PROMPT,
        user_message=f"User ID: {user_id}\nRequest: {user_input}",
        tools=CART_TOOLS,
        tools_map=CART_TOOLS_MAP,
    )

# ── CLI test ───────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import asyncio

    async def main():
        tests = [
            "add something nice for summer under 25",
            "add a vintage floral shirt",
            "add the minimal pink one",
            "surprise me",
        ]
        for text in tests:
            print(f"\n🧑 {text}")
            result = await run_cart_agent("user_42", text)
            print(f"🤖 {result}")

    asyncio.run(main())
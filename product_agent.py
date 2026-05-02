import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent))
from runner import run_agent

PRODUCT_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "add_product",
            "description": "Add a product to the database after extracting details from natural language.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name":     {"type": "string"},
                    "price":    {"type": "number"},
                    "category": {"type": "string"},
                    "quantity": {"type": "number"},
                    "tags":     {"type": "array", "items": {"type": "string"}}
                },
                "required": ["name", "price", "category"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_products",
            "description": "Search products by name or category.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query":    {"type": "string"},
                    "category": {"type": "string"}
                }
            }
        }
    }
]

async def add_product_to_db(name, price, category, quantity=1, tags=[]):
    import httpx
    async with httpx.AsyncClient() as client:
        r = await client.post("http://localhost:3000/api/products", json={
            "name": name, "price": price,
            "category": category, "quantity": quantity, "tags": tags
        })
        return r.json()

async def search_products(query="", category=""):
    import httpx
    async with httpx.AsyncClient() as client:
        r = await client.get("http://localhost:3000/api/products",
                        params={"q": query, "category": category})
        return r.json()

PRODUCT_TOOLS_MAP = {
    "add_product":     add_product_to_db,
    "search_products": search_products,
}

async def run_product_agent(user_input: str) -> str:
    return await run_agent(
        system_prompt = """You are a product management agent.

Your job is to parse natural language input and decide whether to call:
- add_product
- search_products

---

STRICT RULES:

1. STORE CONTEXT:
This is a fashion e-commerce store (shirts, clothing, styles like floral, striped, etc.).

2. CATEGORY RULE:
- ALWAYS use category = "clothing"
- Do NOT invent other categories like sports, footwear, etc.

---

3. EXTRACTION RULES:

Always extract:
- name (clean product name)
- price (number only, remove ₹, $, etc.)
- category (always "clothing")

Optionally extract:
- quantity (default = 1 if not given)
- tags:
    - colors (red, blue, black, etc.)
    - styles (floral, striped, tropical, casual)
    - brand names (Nike, Zara, etc.)

Clean the name:
- Remove quantity and color words if they are already in tags
Example:
"5 red t-shirts"
→ name = "t-shirts"
→ tags = ["red"]

---

4. SEARCH RULE:
If user is browsing (e.g., "show me floral shirts"):
→ call search_products

---

5. EXAMPLES:

"Add Nike shoes, 2999"
→ add_product(name="Nike shoes", price=2999, category="clothing", tags=["Nike"])

"Add 5 red t-shirts under 500"
→ add_product(name="t-shirts", price=500, category="clothing", quantity=5, tags=["red"])

"Show me floral shirts"
→ search_products(query="floral shirts", category="clothing")

---

6. OUTPUT:
Always call a function (add_product or search_products).
Do NOT return plain text.

""",
        user_message=user_input,
        tools=PRODUCT_TOOLS,
        tools_map=PRODUCT_TOOLS_MAP
    )
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent))
from runner import run_agent

RECOMMENDATION_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_recommendations",
            "description": "Get product recommendations for a user based on category or behavior.",
            "parameters": {
                "type": "object",
                "properties": {
                    "user_id":  {"type": "string"},
                    "category": {"type": "string"},
                    "limit":    {"type": "number"}
                },
                "required": ["user_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "log_behavior",
            "description": "Log a user action: view, cart, or purchase.",
            "parameters": {
                "type": "object",
                "properties": {
                    "user_id":    {"type": "string"},
                    "product_id": {"type": "string"},
                    "action":     {"type": "string", "enum": ["view", "cart", "purchase"]}
                },
                "required": ["user_id", "product_id", "action"]
            }
        }
    }
]

async def get_recommendations(user_id, category=None, limit=5):
    import httpx
    async with httpx.AsyncClient() as client:
        params = {"user_id": user_id, "limit": limit}
        if category:
            params["category"] = category
        r = await client.get("http://localhost:3000/api/recommendations", params=params)
        return r.json()

async def log_behavior(user_id, product_id, action):
    import httpx
    async with httpx.AsyncClient() as client:
        r = await client.post("http://localhost:3000/api/behavior", json={
            "user_id": user_id, "product_id": product_id, "action": action
        })
        return r.json()

RECOMMENDATION_TOOLS_MAP = {
    "get_recommendations": get_recommendations,
    "log_behavior":        log_behavior,
}

async def run_recommendation_agent(user_id: str, context: str) -> str:
    return await run_agent(
        system_prompt="""You are a recommendation agent.
        Use get_recommendations to fetch personalized products.
        Use log_behavior to record user actions.
        Return a JSON list of recommended products with name, price, category.""",
        user_message=f"User {user_id}: {context}",
        tools=RECOMMENDATION_TOOLS,
        tools_map=RECOMMENDATION_TOOLS_MAP
    )
import os

import httpx


async def search(query: str) -> list[dict]:
    key = os.getenv("TAVILY_API_KEY")
    if not key:
        return []
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            r = await client.post(
                "https://api.tavily.com/search",
                headers={"Authorization": f"Bearer {key}"},
                json={"query": query, "max_results": 5},
            )
            r.raise_for_status()
            return r.json().get("results", [])
    except (httpx.HTTPError, ValueError):
        return []  # search fail ho to pipeline chalti rahe
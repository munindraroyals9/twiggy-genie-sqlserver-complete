
import os
import httpx
from mcp.server.fastmcp import FastMCP, Context

API = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000"
)

mcp = FastMCP(
    "Twiggy Genie",
    stateless_http=True,
    host="0.0.0.0",
    port=int(os.getenv("PORT", "8000"))
)


def auth_headers(ctx: Context):
    request = ctx.request_context.request
    auth = request.headers.get("authorization", "")

    if not auth.lower().startswith("bearer "):
        raise ValueError("Bearer token required")

    return {
        "Authorization": auth,
        "Content-Type": "application/json"
    }


async def api(ctx: Context, method: str, path: str,
              body=None, params=None):

    async with httpx.AsyncClient(
        base_url=API,
        timeout=30
    ) as client:

        response = await client.request(
            method,
            path,
            headers=auth_headers(ctx),
            json=body,
            params=params
        )

        try:
            data = response.json()
        except ValueError:
            data = {"detail": response.text}

        if response.is_error:
            raise ValueError(
                data.get("detail", "API request failed")
            )

        return data


@mcp.tool()
async def search_restaurants(
    ctx: Context,
    city: str | None = None,
    cuisine: str | None = None,
    min_rating: float = 0,
    include_closed: bool = False
) -> dict:
    """Search restaurants by city, cuisine and rating."""

    params = {
        "min_rating": min_rating,
        "include_closed": include_closed
    }

    if city:
        params["city"] = city

    if cuisine:
        params["cuisine"] = cuisine

    result = await api(
        ctx,
        "GET",
        "/api/restaurants",
        params=params
    )

    return {"restaurants": result}


@mcp.tool()
async def get_menu(
    ctx: Context,
    restaurant_id: str
) -> dict:
    """Get the menu for a restaurant."""

    return await api(
        ctx,
        "GET",
        f"/api/restaurants/{restaurant_id}/menu"
    )


@mcp.tool()
async def add_to_cart(
    ctx: Context,
    dish_id: str,
    quantity: int = 1
) -> dict:
    """Add a dish to the user's cart when explicitly requested."""

    return await api(
        ctx,
        "POST",
        "/api/cart/items",
        body={
            "dish_id": dish_id,
            "quantity": quantity
        }
    )


@mcp.tool()
async def view_cart(ctx: Context) -> dict:
    """View the authenticated user's cart."""

    return await api(
        ctx,
        "GET",
        "/api/cart"
    )


@mcp.tool()
async def preview_order(
    ctx: Context,
    delivery_address: str | None = None
) -> dict:
    """Preview the cart without placing an order."""

    return await api(
        ctx,
        "POST",
        "/api/orders/preview",
        body={
            "delivery_address": delivery_address
        }
    )


@mcp.tool()
async def track_order(
    ctx: Context,
    order_id: int
) -> dict:
    """Track an order belonging to the authenticated user."""

    return await api(
        ctx,
        "GET",
        f"/api/orders/{order_id}"
    )


if __name__ == "__main__":
    mcp.run(transport="streamable-http")

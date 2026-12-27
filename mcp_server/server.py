
import contextvars
import requests
import uvicorn

from mcp.server.fastmcp import FastMCP

# User token is isolated for each incoming HTTP request.
current_token = contextvars.ContextVar("current_token", default=None)

API_URL = "http://127.0.0.1:8000"

mcp = FastMCP("Twiggy Genie")


class BearerAuthMiddleware:
    """Read the MCP HTTP Bearer token for each request."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))
        authorization = headers.get(b"authorization", b"").decode()

        if not authorization.startswith("Bearer "):
            body = b'{"detail":"Bearer token required"}'

            await send({
                "type": "http.response.start",
                "status": 401,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(body)).encode())
                ]
            })
            await send({
                "type": "http.response.body",
                "body": body
            })
            return

        token = current_token.set(
            authorization.replace("Bearer ", "", 1).strip()
        )

        try:
            await self.app(scope, receive, send)
        finally:
            current_token.reset(token)


def api_request(method: str, path: str, **kwargs):
    """Send an authenticated request to the commerce backend."""

    token = current_token.get()

    if not token:
        raise ValueError("User authentication token is missing")

    headers = kwargs.pop("headers", {})
    headers["Authorization"] = f"Bearer {token}"

    response = requests.request(
        method,
        f"{API_URL}{path}",
        headers=headers,
        timeout=30,
        **kwargs
    )

    response.raise_for_status()
    return response.json()


@mcp.tool()
def search_restaurants(
    city: str,
    cuisine: str = "",
    min_rating: float = 0
) -> dict:
    """Search open restaurants by city, cuisine and minimum rating."""

    params = {"city": city}

    if cuisine:
        params["cuisine"] = cuisine

    if min_rating > 0:
        params["min_rating"] = min_rating

    return api_request("GET", "/api/restaurants", params=params)


@mcp.tool()
def get_menu(restaurant_id: str) -> dict:
    """Get all menu items for a restaurant."""

    return api_request(
        "GET",
        f"/api/restaurants/{restaurant_id}/menu"
    )


@mcp.tool()
def add_to_cart(
    dish_id: str,
    quantity: int = 1
) -> dict:
    """Add a dish to the authenticated user's cart."""

    if quantity < 1:
        raise ValueError("Quantity must be at least 1")

    return api_request(
        "POST",
        "/api/cart/add",
        json={
            "dish_id": dish_id,
            "quantity": quantity
        }
    )


@mcp.tool()
def view_cart() -> dict:
    """View the authenticated user's shopping cart."""

    return api_request("GET", "/api/cart")


@mcp.tool()
def preview_order(
    confirm_high_value: bool = False
) -> dict:
    """Preview the cart and obtain an order confirmation ID."""

    return api_request(
        "POST",
        "/api/orders/preview",
        params={"confirm_high_value": confirm_high_value}
    )


@mcp.tool()
def place_order(confirmation_id: str) -> dict:
    """Place an order using its valid preview confirmation ID."""

    if not confirmation_id.strip():
        raise ValueError("Confirmation ID is required")

    return api_request(
        "POST",
        "/api/orders/place",
        json={"confirmation_id": confirmation_id}
    )


@mcp.tool()
def track_order(order_id: int) -> dict:
    """Track an order belonging to the authenticated user."""

    return api_request(
        "GET",
        f"/api/orders/{order_id}"
    )


@mcp.tool()
def cancel_order(order_id: int) -> dict:
    """Cancel an eligible order belonging to the authenticated user."""

    return api_request(
        "POST",
        f"/api/orders/{order_id}/cancel"
    )


if __name__ == "__main__":
    app = BearerAuthMiddleware(mcp.streamable_http_app())

    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8001
    )

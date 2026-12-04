from mcp.server.fastmcp import FastMCP

mcp = FastMCP("orders")

ORDERS = {"ord_000001": {"status": "shipped", "items": 2}}


@mcp.tool()
def orders_get_order(order_id: str) -> dict:
    """Get one order's status and item count. Use when the user asks about a specific order."""
    return ORDERS.get(order_id, {"error": "order not found", "order_id": order_id})


if __name__ == "__main__":
    mcp.run()

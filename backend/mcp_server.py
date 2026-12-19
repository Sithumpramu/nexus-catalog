"""Read-only MCP server that exposes live stock and price from the products table.

Run from the backend folder: python mcp_server.py
It talks over stdio, so it waits silently until an MCP client connects.
"""

from mcp.server.fastmcp import FastMCP

from app.db.session import SessionLocal
from app.models import product_document  # noqa: F401  (needed so Product's relationship resolves)
from app.models.product import Product

mcp = FastMCP("nexus-catalog", log_level="WARNING")


def find_products(name: str) -> list[Product]:
    """Return up to 10 products whose name contains the given text."""
    name = name.strip()
    if not name:
        return []
    with SessionLocal() as db:
        return (
            db.query(Product)
            # autoescape treats % and _ in the input as ordinary characters
            .filter(Product.name.icontains(name, autoescape=True))
            .order_by(Product.name)
            .limit(10)
            .all()
        )


@mcp.tool()
def get_stock(product_name: str) -> list[dict]:
    """Get the current stock quantity of products whose name matches."""
    return [{"name": p.name, "quantity": p.quantity} for p in find_products(product_name)]


@mcp.tool()
def get_price(product_name: str) -> list[dict]:
    """Get the current price in US dollars of products whose name matches."""
    return [{"name": p.name, "price": p.price} for p in find_products(product_name)]


if __name__ == "__main__":
    mcp.run()

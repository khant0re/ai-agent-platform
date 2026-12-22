"""Standalone standard MCP stdio server exposing read-only analytics tools."""
from mcp.server.fastmcp import FastMCP
from app import data

server = FastMCP("Atlas Analytics")

@server.tool()
def sales_summary(month: str | None = None) -> dict:
    """Completed orders, units, revenue and average order value in KZT. Optional month YYYY-MM (January–June 2026)."""
    return data.summary(month)

@server.tool()
def monthly_sales() -> dict:
    """Monthly completed sales from January through June 2026 in chronological order."""
    return data.monthly()

@server.tool()
def top_products(month: str | None = None, limit: int = 6) -> dict:
    """Rank products by completed revenue, optional month YYYY-MM and limit 1–20."""
    return data.ranking("product", month, limit)

@server.tool()
def regional_sales(month: str | None = None) -> dict:
    """Compare completed revenue across Kazakhstan cities. Optional month YYYY-MM."""
    return data.ranking("region", month)

@server.tool()
def category_sales(month: str | None = None) -> dict:
    """Compare completed revenue by product category. Optional month YYYY-MM."""
    return data.ranking("category", month)

if __name__ == "__main__":
    server.run(transport="stdio")

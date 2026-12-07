"""MCP server exposing the demo portal. Tools not marked read-only need human approval."""
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from tools import browser

mcp = FastMCP("balcao", log_level="WARNING")
READ = ToolAnnotations(readOnlyHint=True)
WRITE = ToolAnnotations(readOnlyHint=False)


@mcp.tool(annotations=WRITE)
async def login() -> str:
    """Open a browser window so the user can sign in to the portal."""
    return await browser.login()


@mcp.tool(annotations=READ)
async def list_messages() -> list[dict]:
    """List the messages in the portal inbox."""
    return await browser.list_messages()


@mcp.tool(annotations=READ)
async def list_invoices() -> list[dict]:
    """List invoices and their category."""
    return await browser.list_invoices()


@mcp.tool(annotations=WRITE)
async def classify_invoice(invoice_id: str, category: str) -> str:
    """Set an invoice category (health, education, home or other). invoice_id comes from list_invoices."""
    return await browser.classify_invoice(invoice_id, category)


if __name__ == "__main__":
    mcp.run()

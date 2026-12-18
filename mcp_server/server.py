"""Swiss Build MCP server (official MCP Python SDK, stdio transport).
Run:  MCP_ROLE=manager python mcp_server/server.py
Connect from Claude Desktop with the config shown in docs/MCP_INTEGRATION_GUIDE.md."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from typing import Annotated
from pydantic import Field
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
import core

mcp = MCPServer("swiss-build", instructions="Business tools for Swiss Build (Pty) Ltd. All data is synthetic demo data. "
                "Write-type tools only create approval requests; humans approve in the app.")
RO = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False)


@mcp.tool(annotations=RO)
def search_business_documents(query: Annotated[str, Field(min_length=2, max_length=200, description="Search text")],
                              limit: Annotated[int, Field(ge=1, le=20)] = 5) -> dict:
    """Search business documents by title or text. Only documents the caller's role may see are returned."""
    return core.search_business_documents(query=query, limit=limit)


@mcp.tool(annotations=RO)
def read_business_document(document_id: Annotated[int, Field(ge=1, description="Document id from search results")]) -> dict:
    """Read the full text of one business document, subject to classification permissions."""
    return core.read_business_document(document_id=document_id)


@mcp.tool(annotations=RO)
def get_supplier_information(supplier_name: Annotated[str, Field(max_length=120, description="Optional name filter")] = "") -> dict:
    """Get supplier performance scorecards (on-time %, fill rate, risk)."""
    return core.get_supplier_information(supplier_name=supplier_name)


@mcp.tool(annotations=RO)
def get_inventory_summary(low_stock_only: bool = False) -> dict:
    """Get stock levels and days of cover; optionally only items at or below reorder level."""
    return core.get_inventory_summary(low_stock_only=low_stock_only)


@mcp.tool(annotations=RO)
def get_sales_summary(period_days: Annotated[int, Field(ge=1, le=365)] = 30) -> dict:
    """Get sales revenue, margin, top products and regions for the last N days versus the previous N days."""
    return core.get_sales_summary(period_days=period_days)


@mcp.tool(annotations=RO)
def get_calendar_events(days: Annotated[int, Field(ge=1, le=31)] = 7) -> dict:
    """Get upcoming calendar events. Returns mock data (labelled) until Microsoft 365 credentials are configured."""
    return core.get_calendar_events(days=days)


@mcp.tool(annotations=WRITE)
def create_management_report(period_days: Annotated[int, Field(ge=1, le=365)] = 30) -> dict:
    """Generate and store a management report inside the Swiss Build app (internal record only)."""
    return core.create_management_report(period_days=period_days)


@mcp.tool(annotations=WRITE)
def create_meeting_event(subject: Annotated[str, Field(min_length=3, max_length=200)], start_iso: str, end_iso: str) -> dict:
    """Request a calendar event. This only QUEUES an approval request; a human must approve it before anything is created."""
    return core.create_meeting_event(subject=subject, start_iso=start_iso, end_iso=end_iso)


if __name__ == "__main__":
    mcp.run()

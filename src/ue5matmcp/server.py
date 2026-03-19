"""
Main MCP server — mounts all 6 tool sub-servers.
"""

from fastmcp import FastMCP

from ue5matmcp.tools.utility_tools import mcp as utility_mcp
from ue5matmcp.tools.material_tools import mcp as material_mcp
from ue5matmcp.tools.expression_tools import mcp as expression_mcp
from ue5matmcp.tools.connection_tools import mcp as connection_mcp
from ue5matmcp.tools.instance_tools import mcp as instance_mcp
from ue5matmcp.tools.query_tools import mcp as query_mcp

mcp = FastMCP("UE5MatMCP", instructions=(
    "UE5 Material MCP Server — build Unreal Engine 5 material graphs via Python Remote Execution. "
    "Use test_connection first to verify UE5 is reachable. Then create materials, add expression nodes, "
    "wire them together, and manage material instances. Each expression has a 'desc' label used as its identifier."
))

mcp.mount(utility_mcp)
mcp.mount(material_mcp)
mcp.mount(expression_mcp)
mcp.mount(connection_mcp)
mcp.mount(instance_mcp)
mcp.mount(query_mcp)

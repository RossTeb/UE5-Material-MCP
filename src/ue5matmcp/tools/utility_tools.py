"""Utility tools: connection test, expression class listing, raw Python execution."""

from fastmcp import FastMCP

from ue5matmcp.unreal_connection import get_connection
from ue5matmcp import script_builder

mcp = FastMCP("UE5 Utilities")


@mcp.tool()
async def test_connection() -> str:
    """Test the connection to UE5 Editor. Returns engine version and project info if connected."""
    conn = get_connection()
    script = script_builder.test_connection()
    return await conn.execute_and_return(script)


@mcp.tool()
async def list_expression_classes() -> str:
    """List all available material expression class names that can be used with create_expression."""
    conn = get_connection()
    script = script_builder.list_expression_classes()
    return await conn.execute_and_return(script)


@mcp.tool()
async def list_material_properties() -> str:
    """List all material property names that can be used with connect_to_material_property (BaseColor, Roughness, etc.)."""
    conn = get_connection()
    script = script_builder.list_material_properties()
    return await conn.execute_and_return(script)


@mcp.tool()
async def execute_python(code: str) -> str:
    """Execute arbitrary Python code in UE5. The code runs in the editor's Python environment with access to the 'unreal' module. Set a variable named 'result' to return a value."""
    conn = get_connection()
    script = script_builder.execute_python(code)
    return await conn.execute_and_return(script)
